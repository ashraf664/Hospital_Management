"""Doctor-facing medical record management screen."""

from collections.abc import Callable
from datetime import date, datetime, time, timedelta, timezone
import logging

import customtkinter as ctk

from models import MedicalRecord, MedicalRecordVersion, Patient
from repositories.page import Page
from services.doctor_service import DoctorService
from services.medical_record_service import MedicalRecordService
from services.patient_service import PatientService
from services.session import AuthenticatedSession
from ui.localization import LocalizationManager
from ui.screens.directories import DirectoryScreen
from ui.styles import THEME_COLORS, font, style_button, style_entry


_LOGGER = logging.getLogger(__name__)
_PAGE_SIZE = 25
_PATIENT_LIMIT = 200
_RECORD_TYPE_KEYS = {
    "Diagnosis": "medical_records_type_diagnosis",
    "Progress note": "medical_records_type_progress_note",
    "Treatment plan": "medical_records_type_treatment_plan",
    "Prescription": "medical_records_type_prescription",
    "Lab result": "medical_records_type_lab_result",
    "Other": "medical_records_type_other",
}


class MedicalRecordScreen(DirectoryScreen):
    """Display and manage clinical records within a doctor's care scope."""

    PAGE_SIZE = _PAGE_SIZE

    def __init__(
        self,
        master: ctk.CTk,
        session: AuthenticatedSession,
        medical_record_service: MedicalRecordService,
        patient_service: PatientService,
        doctor_service: DoctorService,
        on_back: Callable[[], None],
        localization: LocalizationManager,
    ) -> None:
        super().__init__(
            master,
            localization.t("feature_medical_records_title"),
            on_back,
            back_label=localization.t("back_to_dashboard"),
        )

        self.session = session
        self.medical_record_service = medical_record_service
        self.patient_service = patient_service
        self.doctor_service = doctor_service
        self.localization = localization
        self.doctor_id: int | None = None
        self.selected_patient_id: int | None = None
        self.selected_record: MedicalRecord | None = None
        self._patients: dict[int, Patient] = {}
        self._patient_buttons: dict[int, ctk.CTkButton] = {}
        self._record_buttons: dict[int, ctk.CTkButton] = {}
        self._clinical_textboxes: list[ctk.CTkTextbox] = []
        self._history_textboxes: list[ctk.CTkTextbox] = []
        self._record_mode = "create"
        self.offset = 0
        self.total_count = 0
        self._build()
        self._defer_initial_load(self._load_initial_data)

    def _build(self) -> None:
        ctk.CTkLabel(
            self.body,
            text=self.localization.t("medical_records_description"),
            text_color=THEME_COLORS["muted"],
            justify=self._justify,
            anchor=self._anchor,
            wraplength=900,
            font=font(13, language=self.localization.language),
        ).pack(fill="x", pady=(0, 12))

        selectors, details = self._panels()
        self._build_patient_and_record_lists(selectors)
        self._build_record_editor(details)
        self._relayout_panels()

    def _relayout_panels(self, event: object | None = None) -> None:
        super()._relayout_panels(event)
        if not self._rtl or not hasattr(self, "_directory_panels"):
            return
        if self.body.winfo_width() < 900:
            return
        selectors, details = self._directory_panels
        selectors.grid_configure(row=0, column=1, padx=(8, 0))
        details.grid_configure(row=0, column=0, padx=(0, 8))
        self._panels_container.grid_columnconfigure(0, weight=2)
        self._panels_container.grid_columnconfigure(1, weight=3)

    def _build_patient_and_record_lists(self, panel: ctk.CTkFrame) -> None:
        ctk.CTkLabel(
            panel,
            text=self.localization.t("medical_records_patients"),
            text_color=THEME_COLORS["text"],
            anchor=self._anchor,
            font=font(16, weight="bold", language=self.localization.language),
        ).pack(fill="x", padx=14, pady=(14, 4))
        self.patient_search = self._entry(
            panel,
            self.localization.t("medical_records_patient_search"),
        )
        self.patient_search.configure(justify=self._justify)
        self.patient_search.pack(fill="x", padx=12, pady=4)
        self.patient_search.bind("<Return>", self._search_patients_event)
        search_patients_button = ctk.CTkButton(
            panel,
            text=self.localization.t("medical_records_search"),
            command=self.refresh_patients,
        )
        search_patients_button.pack(fill="x", padx=12, pady=(0, 4))
        style_button(search_patients_button)
        self.patient_list = ctk.CTkScrollableFrame(
            panel,
            height=130,
            corner_radius=10,
            fg_color=THEME_COLORS["card"],
            border_width=1,
            border_color=THEME_COLORS["border"],
        )
        self.patient_list.pack(fill="x", padx=12, pady=(0, 8))

        ctk.CTkLabel(
            panel,
            text=self.localization.t("medical_records_records"),
            text_color=THEME_COLORS["text"],
            anchor=self._anchor,
            font=font(16, weight="bold", language=self.localization.language),
        ).pack(fill="x", padx=14, pady=(8, 4))
        self.filter_type = ctk.CTkOptionMenu(
            panel,
            values=self._record_type_filter_values(),
            command=lambda _value: self.reset_search(),
        )
        self.filter_type.set(self.localization.t("medical_records_all_types"))
        self.filter_type.pack(fill="x", padx=12, pady=4)
        self.created_from = self._entry(
            panel,
            self.localization.t("medical_records_from_date"),
        )
        self.created_from.configure(justify=self._justify)
        self.created_from.pack(fill="x", padx=12, pady=4)
        self.created_to = self._entry(
            panel,
            self.localization.t("medical_records_to_date"),
        )
        self.created_to.configure(justify=self._justify)
        self.created_to.pack(fill="x", padx=12, pady=4)
        self.search_records_button = ctk.CTkButton(
            panel,
            text=self.localization.t("medical_records_search"),
            command=self.reset_search,
        )
        self.search_records_button.pack(fill="x", padx=12, pady=(0, 4))
        style_button(self.search_records_button)
        self.record_list = ctk.CTkScrollableFrame(
            panel,
            height=260,
            corner_radius=10,
            fg_color=THEME_COLORS["card"],
            border_width=1,
            border_color=THEME_COLORS["border"],
        )
        self.record_list.pack(fill="both", expand=True, padx=12, pady=(0, 8))
        self._build_pagination(panel)

    def _build_record_editor(self, panel: ctk.CTkFrame) -> None:
        self.selected_patient_label = ctk.CTkLabel(
            panel,
            text=self.localization.t("medical_records_select_patient"),
            text_color=THEME_COLORS["muted"],
            anchor=self._anchor,
            justify=self._justify,
            wraplength=520,
        )
        self.selected_patient_label.pack(fill="x", padx=16, pady=(14, 8))
        self.message = ctk.CTkLabel(
            panel,
            text="",
            text_color=THEME_COLORS["muted"],
            anchor=self._anchor,
            justify=self._justify,
            wraplength=520,
            font=font(12, language=self.localization.language),
        )
        self.message.pack(fill="x", padx=16, pady=(0, 8))

        ctk.CTkLabel(
            panel,
            text=self.localization.t("medical_records_viewer"),
            text_color=THEME_COLORS["text"],
            anchor=self._anchor,
            font=font(15, weight="bold", language=self.localization.language),
        ).pack(fill="x", padx=16, pady=(4, 4))
        self.viewer = ctk.CTkTextbox(
            panel,
            height=150,
            wrap="word",
            justify=self._justify,
        )
        self.viewer.pack(fill="x", padx=16, pady=(0, 8))
        self._clinical_textboxes.append(self.viewer)
        self.viewer.configure(state="disabled")

        self.new_record_button = ctk.CTkButton(
            panel,
            text=self.localization.t("medical_records_new"),
            command=self.begin_new_record,
        )
        self.new_record_button.pack(fill="x", padx=16, pady=(0, 6))
        style_button(self.new_record_button, primary=False)
        self.record_type = ctk.CTkOptionMenu(
            panel,
            values=self._record_type_values(),
        )
        self.record_type.set(self._record_type_values()[0])
        self.record_type.pack(fill="x", padx=16, pady=4)
        self.editor = ctk.CTkTextbox(
            panel,
            height=170,
            wrap="word",
            justify=self._justify,
        )
        self.editor.pack(fill="x", padx=16, pady=4)
        self._clinical_textboxes.append(self.editor)
        self.appointment_id = self._entry(
            panel,
            self.localization.t("medical_records_appointment_optional"),
        )
        self.appointment_id.configure(justify=self._justify)
        self.appointment_id.pack(fill="x", padx=16, pady=4)
        self.save_button = ctk.CTkButton(
            panel,
            text=self.localization.t("medical_records_create"),
            command=self.save_record,
        )
        self.save_button.pack(fill="x", padx=16, pady=(8, 4))
        style_button(self.save_button)
        self.amend_button = ctk.CTkButton(
            panel,
            text=self.localization.t("medical_records_amend"),
            command=self.begin_amendment,
            state="disabled",
        )
        self.amend_button.pack(fill="x", padx=16, pady=4)
        style_button(self.amend_button, primary=False)
        self.history_button = ctk.CTkButton(
            panel,
            text=self.localization.t("medical_records_history"),
            command=self.show_history,
            state="disabled",
        )
        self.history_button.pack(fill="x", padx=16, pady=4)
        style_button(self.history_button, primary=False)
        self.history_list = ctk.CTkScrollableFrame(
            panel,
            height=180,
            corner_radius=10,
            fg_color=THEME_COLORS["card"],
            border_width=1,
            border_color=THEME_COLORS["border"],
        )
        self.history_list.pack(fill="x", padx=16, pady=(6, 14))

    def _load_initial_data(self) -> None:
        try:
            doctor = self.doctor_service.find_my_profile(
                self.session.session_token
            )
            if doctor is None or doctor.doctor_id is None:
                self.show_message(
                    self.message,
                    self.localization.t("medical_records_permission_denied"),
                    error=True,
                )
                return
            self.doctor_id = doctor.doctor_id
            self.refresh_patients()
        except (ValueError, PermissionError) as error:
            self.show_message(
                self.message,
                self._safe_error_message(error),
                error=True,
            )
        except Exception:
            self._log_failure("initial load")
            self.show_message(
                self.message,
                self.localization.t("medical_records_load_failed"),
                error=True,
            )

    def refresh_patients(self) -> None:
        query = self.patient_search.get().strip() or None
        try:
            page = self.patient_service.search(
                self.session.session_token,
                query=query,
                is_active=True,
                limit=_PATIENT_LIMIT,
                offset=0,
            )
        except (ValueError, PermissionError) as error:
            self.show_message(
                self.message,
                self._safe_error_message(error),
                error=True,
            )
            return
        except Exception:
            self._log_failure("patient lookup")
            self.show_message(
                self.message,
                self.localization.t("medical_records_load_failed"),
                error=True,
            )
            return

        self._patients = {
            patient.patient_id: patient
            for patient in page.items
            if patient.patient_id is not None
        }
        self._render_patients()
        if self.selected_patient_id not in self._patients:
            self._clear_selection()
        self.show_message(
            self.message,
            self.localization.t("medical_records_ready"),
            error=False,
        )

    def _render_patients(self) -> None:
        self.replace_list(self.patient_list)
        self._patient_buttons = {}
        if not self._patients:
            self._show_state(
                self.patient_list,
                self.localization.t("medical_records_no_patients"),
            )
            return
        for patient in self._patients.values():
            button = ctk.CTkButton(
                self.patient_list,
                text=f"{patient.full_name} · {patient.patient_number}",
                anchor=self._anchor,
                command=lambda item=patient: self.select_patient(item),
                fg_color="transparent",
                text_color=THEME_COLORS["text"],
                hover_color=THEME_COLORS["card_hover"],
            )
            button.pack(fill="x", padx=4, pady=2)
            self._patient_buttons[patient.patient_id] = button
        self._highlight_selection(
            self._patient_buttons,
            self.selected_patient_id,
        )

    def select_patient(self, patient: Patient) -> None:
        if patient.patient_id is None:
            return
        if patient.patient_id != self.selected_patient_id:
            self._clear_content_widgets()
            self._reset_editor_mode()
            self.appointment_id.delete(0, "end")
            self.selected_record = None
            self._clear_history()
            self.selected_patient_id = patient.patient_id
            self.offset = 0
            self.total_count = 0
            self.amend_button.configure(state="disabled")
            self.history_button.configure(state="disabled")
            self.selected_patient_label.configure(
                text=self.localization.t(
                    "medical_records_selected_patient",
                    name=patient.full_name,
                    number=patient.patient_number,
                )
            )
            self._highlight_selection(
                self._patient_buttons,
                self.selected_patient_id,
            )
            self.refresh_records()

    def refresh_records(self) -> None:
        if self.selected_patient_id is None:
            self._show_state(
                self.record_list,
                self.localization.t("medical_records_select_patient"),
            )
            self.total_count = 0
            self._update_pagination()
            return
        try:
            created_from, created_to = self._date_filters()
            selected_filter = self.filter_type.get()
            record_type = self._record_type_from_label(selected_filter)
            page = self.medical_record_service.search(
                self.session.session_token,
                patient_id=self.selected_patient_id,
                record_type=record_type,
                created_from=created_from,
                created_to=created_to,
                limit=self.PAGE_SIZE,
                offset=self.offset,
            )
        except (ValueError, PermissionError) as error:
            self.total_count = 0
            self._update_pagination()
            self._show_state(
                self.record_list,
                self._safe_error_message(error),
                error=True,
            )
            return
        except Exception:
            self._log_failure("record search")
            self.total_count = 0
            self._update_pagination()
            self._show_state(
                self.record_list,
                self.localization.t("medical_records_load_failed"),
                error=True,
            )
            return
        self.total_count = page.total_count
        self._render_records(page)
        self._update_pagination()

    def _render_records(self, page: Page[MedicalRecord]) -> None:
        self.replace_list(self.record_list)
        self._record_buttons = {}
        if not page.items:
            self._show_state(
                self.record_list,
                self.localization.t("medical_records_no_records"),
            )
            return
        for record in page.items:
            if record.medical_record_id is None:
                continue
            amended = (
                f" · {self.localization.t('medical_records_amended_label')}"
                if record.is_amended
                else ""
            )
            text = (
                f"{self._record_type_label(record.record_type)} · "
                f"{self._date_only(record.created_at)}{amended}"
            )
            button = ctk.CTkButton(
                self.record_list,
                text=text,
                anchor=self._anchor,
                command=lambda item_id=record.medical_record_id: (
                    self.select_record(item_id)
                ),
                fg_color="transparent",
                text_color=THEME_COLORS["text"],
                hover_color=THEME_COLORS["card_hover"],
            )
            button.pack(fill="x", padx=4, pady=2)
            self._record_buttons[record.medical_record_id] = button
        self._highlight_selection(
            self._record_buttons,
            (
                self.selected_record.medical_record_id
                if self.selected_record is not None
                and self.selected_record.medical_record_id is not None
                else -1
            ),
        )

    def select_record(self, medical_record_id: int) -> None:
        self._clear_content_widgets()
        self._clear_history()
        self._reset_editor_mode()
        self.appointment_id.delete(0, "end")
        self.selected_record = None
        self.amend_button.configure(state="disabled")
        self.history_button.configure(state="disabled")
        try:
            record = self.medical_record_service.find_by_id(
                self.session.session_token,
                medical_record_id,
            )
        except (ValueError, PermissionError) as error:
            self.show_message(
                self.message,
                self._safe_error_message(error),
                error=True,
            )
            return
        except Exception:
            self._log_failure("record view")
            self.show_message(
                self.message,
                self.localization.t("medical_records_load_failed"),
                error=True,
            )
            return
        if record is None:
            self.show_message(
                self.message,
                self.localization.t("medical_records_record_unavailable"),
                error=True,
            )
            return
        self.selected_record = record
        self._set_textbox(self.viewer, record.record_content, readonly=True)
        self.record_type.set(self._record_type_label(record.record_type))
        is_author = self.doctor_id is not None and record.doctor_id == self.doctor_id
        self.amend_button.configure(state="normal" if is_author else "disabled")
        self.history_button.configure(state="normal")
        self._highlight_selection(self._record_buttons, medical_record_id)
        self.show_message(
            self.message,
            self.localization.t("medical_records_record_loaded"),
            error=False,
        )

    def begin_new_record(self) -> None:
        self._clear_editor()
        self._reset_editor_mode()
        self.record_type.set(self._record_type_values()[0])
        self.appointment_id.configure(state="normal")
        self.save_button.configure(
            text=self.localization.t("medical_records_create")
        )
        self.show_message(
            self.message,
            self.localization.t("medical_records_new_record_ready"),
            error=False,
        )

    def begin_amendment(self) -> None:
        record = self.selected_record
        if (
            record is None
            or self.doctor_id is None
            or record.doctor_id != self.doctor_id
        ):
            self.show_message(
                self.message,
                self.localization.t("medical_records_permission_denied"),
                error=True,
            )
            return
        self._clear_editor()
        self._record_mode = "amend"
        self.record_type.set(self._record_type_label(record.record_type))
        self._set_textbox(self.editor, record.record_content, readonly=False)
        self.appointment_id.configure(state="disabled")
        self.save_button.configure(
            text=self.localization.t("medical_records_save_amendment")
        )
        self.show_message(
            self.message,
            self.localization.t("medical_records_amendment_ready"),
            error=False,
        )

    def save_record(self) -> None:
        if self.selected_patient_id is None:
            self.show_message(
                self.message,
                self.localization.t("medical_records_select_patient"),
                error=True,
            )
            return
        record_type = self._record_type_from_label(self.record_type.get())
        content = self.editor.get("1.0", "end").strip()
        try:
            if self._record_mode == "amend":
                record = self.selected_record
                if record is None or record.medical_record_id is None:
                    self.show_message(
                        self.message,
                        self.localization.t(
                            "medical_records_record_unavailable"
                        ),
                        error=True,
                    )
                    return
                if not self._confirm_amendment():
                    return
                saved = self.medical_record_service.amend(
                    self.session.session_token,
                    record.medical_record_id,
                    record_type,
                    content,
                )
                success_key = "medical_records_amended"
            else:
                appointment_id = self._appointment_id()
                saved = self.medical_record_service.create(
                    self.session.session_token,
                    self.selected_patient_id,
                    record_type,
                    content,
                    appointment_id=appointment_id,
                )
                success_key = "medical_records_created"
        except (ValueError, PermissionError) as error:
            self.show_message(
                self.message,
                self._safe_error_message(error),
                error=True,
            )
            return
        except Exception:
            self._log_failure("record save")
            self.show_message(
                self.message,
                self.localization.t("medical_records_operation_failed"),
                error=True,
            )
            return
        self.selected_record = saved
        self._clear_editor()
        self._record_mode = "create"
        self.appointment_id.configure(state="normal")
        self.save_button.configure(
            text=self.localization.t("medical_records_create")
        )
        self.show_message(
            self.message,
            self.localization.t(success_key),
            error=False,
        )
        self.reset_search()
        if saved.medical_record_id is not None:
            self.select_record(saved.medical_record_id)

    def show_history(self) -> None:
        record = self.selected_record
        if record is None or record.medical_record_id is None:
            self.show_message(
                self.message,
                self.localization.t("medical_records_select_record"),
                error=True,
            )
            return
        self._clear_history()
        try:
            page = self.medical_record_service.list_versions(
                self.session.session_token,
                record.medical_record_id,
                limit=self.PAGE_SIZE,
                offset=0,
            )
        except (ValueError, PermissionError) as error:
            self.show_message(
                self.message,
                self._safe_error_message(error),
                error=True,
            )
            return
        except Exception:
            self._log_failure("history view")
            self.show_message(
                self.message,
                self.localization.t("medical_records_load_failed"),
                error=True,
            )
            return
        if not page.items:
            self._show_history_state(
                self.localization.t("medical_records_no_history")
            )
            return
        for version in page.items:
            self._add_history_version(version)
        self.show_message(
            self.message,
            self.localization.t("medical_records_history_loaded"),
            error=False,
        )

    def _add_history_version(self, version: MedicalRecordVersion) -> None:
        row = ctk.CTkFrame(
            self.history_list,
            fg_color=THEME_COLORS["card"],
            corner_radius=8,
        )
        row.pack(fill="x", padx=4, pady=4)
        ctk.CTkLabel(
            row,
            text=(
                f"{self._record_type_label(version.record_type_snapshot)} · "
                f"{version.modified_at}"
            ),
            text_color=THEME_COLORS["muted"],
            anchor=self._anchor,
            justify=self._justify,
        ).pack(fill="x", padx=8, pady=(6, 2))
        content = ctk.CTkTextbox(
            row,
            height=90,
            wrap="word",
            justify=self._justify,
        )
        content.pack(fill="x", padx=8, pady=(0, 8))
        self._clinical_textboxes.append(content)
        self._history_textboxes.append(content)
        self._set_textbox(
            content,
            version.record_content_snapshot,
            readonly=True,
        )

    def _show_history_state(self, message: str) -> None:
        ctk.CTkLabel(
            self.history_list,
            text=message,
            text_color=THEME_COLORS["muted"],
            justify=self._justify,
            anchor=self._anchor,
        ).pack(fill="x", padx=8, pady=8)

    def _date_filters(self) -> tuple[str | None, str | None]:
        from_text = self.created_from.get().strip()
        to_text = self.created_to.get().strip()
        try:
            start = date.fromisoformat(from_text) if from_text else None
            end = date.fromisoformat(to_text) if to_text else None
            if (start is not None and start.isoformat() != from_text) or (
                end is not None and end.isoformat() != to_text
            ):
                raise ValueError
            if start is not None and end is not None and start > end:
                raise ValueError
        except ValueError as error:
            raise ValueError(
                self.localization.t("medical_records_invalid_date")
            ) from error
        created_from = self._date_timestamp(start) if start is not None else None
        created_to = (
            self._date_timestamp(end + timedelta(days=1))
            if end is not None
            else None
        )
        return created_from, created_to

    @staticmethod
    def _date_timestamp(value: date) -> str:
        return datetime.combine(
            value,
            time.min,
            tzinfo=timezone.utc,
        ).isoformat(timespec="seconds").replace("+00:00", "Z")

    def _appointment_id(self) -> int | None:
        value = self.appointment_id.get().strip()
        if not value:
            return None
        try:
            parsed = int(value)
        except ValueError as error:
            raise ValueError(
                self.localization.t("medical_records_invalid_appointment_id")
            ) from error
        if parsed < 1:
            raise ValueError(
                self.localization.t("medical_records_invalid_appointment_id")
            )
        return parsed

    def _record_type_values(self) -> list[str]:
        return [
            self.localization.t(key)
            for key in _RECORD_TYPE_KEYS.values()
        ]

    def _record_type_filter_values(self) -> list[str]:
        return [
            self.localization.t("medical_records_all_types"),
            *self._record_type_values(),
        ]

    def _record_type_label(self, value: str) -> str:
        key = _RECORD_TYPE_KEYS.get(value)
        return self.localization.t(key) if key is not None else value

    def _record_type_from_label(self, label: str) -> str | None:
        if label == self.localization.t("medical_records_all_types"):
            return None
        for record_type, key in _RECORD_TYPE_KEYS.items():
            if label == self.localization.t(key):
                return record_type
        return label

    def _safe_error_message(self, error: Exception) -> str:
        if isinstance(error, PermissionError):
            return self.localization.t("medical_records_permission_denied")
        error_text = str(error)
        known_errors = {
            "record_type is not an allowed medical record type.": (
                "medical_records_invalid_type"
            ),
            "record_content must not be empty.": (
                "medical_records_content_required"
            ),
            "record_content must not exceed 10000 characters.": (
                "medical_records_content_too_long"
            ),
            "The medical record content is unchanged.": (
                "medical_records_unchanged"
            ),
            "The appointment must belong to this patient and doctor.": (
                "medical_records_appointment_mismatch"
            ),
            "created_from must be earlier than created_to.": (
                "medical_records_invalid_date_range"
            ),
        }
        if error_text in known_errors:
            return self.localization.t(known_errors[error_text])
        if error_text in {
            self.localization.t("medical_records_invalid_date"),
            self.localization.t("medical_records_invalid_appointment_id"),
        }:
            return error_text
        if error_text.startswith("created_from must be a valid ISO 8601"):
            return self.localization.t("medical_records_invalid_date")
        if error_text.startswith("created_to must be a valid ISO 8601"):
            return self.localization.t("medical_records_invalid_date")
        return self.localization.t("medical_records_invalid_input")

    def _clear_selection(self) -> None:
        self.selected_patient_id = None
        self.selected_record = None
        self._clear_content_widgets()
        self._reset_editor_mode()
        self.appointment_id.delete(0, "end")
        self._clear_history()
        self.selected_patient_label.configure(
            text=self.localization.t("medical_records_select_patient")
        )
        self._highlight_selection(self._patient_buttons, None)
        self.amend_button.configure(state="disabled")
        self.history_button.configure(state="disabled")
        self.total_count = 0
        self.offset = 0
        self._show_state(
            self.record_list,
            self.localization.t("medical_records_select_patient"),
        )
        self._update_pagination()

    def _clear_editor(self) -> None:
        self._set_textbox(self.editor, "", readonly=False)
        self.appointment_id.configure(state="normal")

    def _reset_editor_mode(self) -> None:
        self._record_mode = "create"
        self.save_button.configure(
            text=self.localization.t("medical_records_create")
        )
        if hasattr(self, "appointment_id"):
            self.appointment_id.configure(state="normal")

    def _clear_content_widgets(self) -> None:
        for textbox in self._clinical_textboxes:
            self._set_textbox(textbox, "", readonly=True)
        self._clinical_textboxes = [
            self.viewer,
            self.editor,
        ]
        self._set_textbox(self.editor, "", readonly=False)

    def _clear_history(self) -> None:
        for textbox in self._history_textboxes:
            self._set_textbox(textbox, "", readonly=True)
        self._history_textboxes = []
        if hasattr(self, "history_list"):
            self.replace_list(self.history_list)

    @staticmethod
    def _set_textbox(
        textbox: ctk.CTkTextbox,
        value: str,
        *,
        readonly: bool,
    ) -> None:
        textbox.configure(state="normal")
        textbox.delete("1.0", "end")
        if value:
            textbox.insert("1.0", value)
        textbox.configure(state="disabled" if readonly else "normal")

    @staticmethod
    def _highlight_selection(
        buttons: dict[int, ctk.CTkButton],
        selected_id: int | None,
    ) -> None:
        for item_id, button in buttons.items():
            button.configure(
                fg_color=(
                    THEME_COLORS["accent"]
                    if item_id == selected_id
                    else "transparent"
                )
            )

    def _show_state(
        self,
        frame: ctk.CTkScrollableFrame,
        message: str,
        *,
        error: bool = False,
    ) -> None:
        self.replace_list(frame)
        ctk.CTkLabel(
            frame,
            text=message,
            text_color=THEME_COLORS["error"] if error else THEME_COLORS["muted"],
            justify=self._justify,
            anchor=self._anchor,
            wraplength=360,
            font=font(12, language=self.localization.language),
        ).pack(fill="x", padx=8, pady=8)

    def _update_pagination(self) -> None:
        if not hasattr(self, "page_label"):
            return
        first = self.offset + 1 if self.total_count else 0
        last = min(self.offset + self.PAGE_SIZE, self.total_count)
        self.page_label.configure(
            text=self.localization.t(
                "medical_records_page_range",
                first=first,
                last=last,
                total=self.total_count,
            )
        )
        self.previous_button.configure(
            state="normal" if self.offset > 0 else "disabled"
        )
        self.next_button.configure(
            state=(
                "normal"
                if self.offset + self.PAGE_SIZE < self.total_count
                else "disabled"
            )
        )

    def _build_pagination(self, parent: ctk.CTkFrame) -> None:
        self.offset = 0
        self.total_count = 0
        controls = ctk.CTkFrame(parent, fg_color="transparent")
        controls.pack(fill="x", padx=12, pady=(0, 10))
        self.previous_button = ctk.CTkButton(
            controls,
            text=self.localization.t("medical_records_previous"),
            width=100,
            command=self._previous_page,
        )
        self.previous_button.pack(side="right" if self._rtl else "left")
        self.page_label = ctk.CTkLabel(
            controls,
            text=self.localization.t(
                "medical_records_page_range",
                first=0,
                last=0,
                total=0,
            ),
            text_color=THEME_COLORS["muted"],
        )
        self.page_label.pack(side="left", expand=True)
        self.next_button = ctk.CTkButton(
            controls,
            text=self.localization.t("medical_records_next"),
            width=100,
            command=self._next_page,
        )
        self.next_button.pack(side="left" if self._rtl else "right")
        self._update_pagination()

    def reset_search(self) -> None:
        self.offset = 0
        self.refresh_records()

    def _previous_page(self) -> None:
        self.offset = max(0, self.offset - self.PAGE_SIZE)
        self.refresh_records()

    def _next_page(self) -> None:
        if self.offset + self.PAGE_SIZE < self.total_count:
            self.offset += self.PAGE_SIZE
            self.refresh_records()

    def _search_patients_event(self, _event: object) -> str:
        self.refresh_patients()
        return "break"

    def _confirm_amendment(self) -> bool:
        dialog = ctk.CTkToplevel(self)
        dialog.title(self.localization.t("medical_records_confirm_title"))
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()
        result = {"confirmed": False}
        ctk.CTkLabel(
            dialog,
            text=self.localization.t("medical_records_confirm_amend"),
            wraplength=380,
            justify=self._justify,
        ).pack(padx=24, pady=(20, 12))
        buttons = ctk.CTkFrame(dialog, fg_color="transparent")
        buttons.pack(fill="x", padx=20, pady=(0, 18))

        def finish(confirmed: bool) -> None:
            result["confirmed"] = confirmed
            dialog.destroy()

        ctk.CTkButton(
            buttons,
            text=self.localization.t("medical_records_confirm_action"),
            command=lambda: finish(True),
        ).pack(side="right" if self._rtl else "left", padx=6)
        ctk.CTkButton(
            buttons,
            text=self.localization.t("medical_records_cancel"),
            command=lambda: finish(False),
        ).pack(side="left" if self._rtl else "right", padx=6)
        dialog.protocol("WM_DELETE_WINDOW", lambda: finish(False))
        self.wait_window(dialog)
        return result["confirmed"]

    @staticmethod
    def _date_only(value: str | None) -> str:
        return value[:10] if value else ""

    @staticmethod
    def _log_failure(operation: str) -> None:
        _LOGGER.error("Medical record %s failed.", operation)

    def destroy(self) -> None:
        if hasattr(self, "_clinical_textboxes"):
            self._clear_content_widgets()
            self._clear_history()
        super().destroy()
