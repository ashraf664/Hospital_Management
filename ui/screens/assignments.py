"""Admin UI for managing doctor-to-patient care assignments."""

import logging
import sqlite3
from collections.abc import Callable

import customtkinter as ctk

from models import Doctor, DoctorPatientAssignment, Patient
from repositories.exceptions import PersistenceError
from services.assignment_service import AssignmentService
from services.doctor_service import DoctorService
from services.patient_service import PatientService
from services.session import AuthenticatedSession
from ui.localization import LocalizationManager
from ui.screens.directories import DirectoryScreen
from ui.styles import THEME_COLORS, font, style_button, style_entry, style_panel


_LOGGER = logging.getLogger(__name__)
_PAGE_SIZE = 25
_LOOKUP_LIMIT = 200


class AssignmentScreen(DirectoryScreen):
    """Search active care participants and preserve assignment history."""

    PAGE_SIZE = _PAGE_SIZE

    def __init__(
        self,
        master: ctk.CTk,
        session: AuthenticatedSession,
        assignment_service: AssignmentService,
        doctor_service: DoctorService,
        patient_service: PatientService,
        on_back: Callable[[], None],
        localization: LocalizationManager,
    ) -> None:
        super().__init__(
            master,
            localization.t("feature_assignments_title"),
            on_back,
            back_label=localization.t("back_to_dashboard"),
        )
        self.session = session
        self.assignment_service = assignment_service
        self.doctor_service = doctor_service
        self.patient_service = patient_service
        self.localization = localization
        self.selected_doctor_id: int | None = None
        self.selected_patient_id: int | None = None
        self.selected_assignment: DoctorPatientAssignment | None = None
        self._selected_doctor_name = ""
        self._selected_patient_name = ""
        self._selected_assignment_names: tuple[str, str] = ("", "")
        self._doctor_buttons: dict[int, ctk.CTkButton] = {}
        self._patient_buttons: dict[int, ctk.CTkButton] = {}
        self.offset = 0
        self.total_count = 0
        self._build()
        self._defer_initial_load(self._load_initial_data)

    def _load_initial_data(self) -> None:
        self.refresh_doctors()
        self.refresh_patients()
        self.refresh_assignments()

    def _build(self) -> None:
        ctk.CTkLabel(
            self.body,
            text=self.localization.t("assignments_description"),
            text_color=THEME_COLORS["muted"],
            justify=self._justify,
            anchor=self._anchor,
            wraplength=900,
            font=font(13, language=self.localization.language),
        ).pack(fill="x", pady=(0, 12))

        selectors, assignment_form = self._panels()
        self._build_selectors(selectors)
        self._build_assignment_form(assignment_form)
        self._build_history()

    def _build_selectors(self, panel: ctk.CTkFrame) -> None:
        ctk.CTkLabel(
            panel,
            text=self.localization.t("assignments_doctors"),
            text_color=THEME_COLORS["text"],
            anchor=self._anchor,
            font=font(16, weight="bold", language=self.localization.language),
        ).pack(fill="x", padx=14, pady=(14, 4))
        self.doctor_search = self._entry(
            panel,
            self.localization.t("assignments_doctor_search"),
        )
        self.doctor_search.pack(fill="x", padx=12, pady=4)
        self.doctor_search.bind("<Return>", self._search_doctors_event)
        doctor_search_button = ctk.CTkButton(
            panel,
            text=self.localization.t("assignments_search"),
            command=self.refresh_doctors,
        )
        doctor_search_button.pack(fill="x", padx=12, pady=(0, 4))
        style_button(doctor_search_button)
        self.doctor_list = ctk.CTkScrollableFrame(
            panel,
            height=150,
            corner_radius=10,
            fg_color=THEME_COLORS["card"],
            border_width=1,
            border_color=THEME_COLORS["border"],
        )
        self.doctor_list.pack(fill="x", padx=12, pady=(0, 8))

        ctk.CTkLabel(
            panel,
            text=self.localization.t("assignments_patients"),
            text_color=THEME_COLORS["text"],
            anchor=self._anchor,
            font=font(16, weight="bold", language=self.localization.language),
        ).pack(fill="x", padx=14, pady=(8, 4))
        self.patient_search = self._entry(
            panel,
            self.localization.t("assignments_patient_search"),
        )
        self.patient_search.pack(fill="x", padx=12, pady=4)
        self.patient_search.bind("<Return>", self._search_patients_event)
        patient_search_button = ctk.CTkButton(
            panel,
            text=self.localization.t("assignments_search"),
            command=self.refresh_patients,
        )
        patient_search_button.pack(fill="x", padx=12, pady=(0, 4))
        style_button(patient_search_button)
        self.patient_list = ctk.CTkScrollableFrame(
            panel,
            height=150,
            corner_radius=10,
            fg_color=THEME_COLORS["card"],
            border_width=1,
            border_color=THEME_COLORS["border"],
        )
        self.patient_list.pack(fill="x", padx=12, pady=(0, 14))

    def _build_assignment_form(self, panel: ctk.CTkFrame) -> None:
        ctk.CTkLabel(
            panel,
            text=self.localization.t("assignments_assign"),
            text_color=THEME_COLORS["text"],
            anchor=self._anchor,
            font=font(17, weight="bold", language=self.localization.language),
        ).pack(fill="x", padx=18, pady=(18, 12))
        self.doctor_selection = ctk.CTkLabel(
            panel,
            text=self.localization.t("assignments_select_doctor"),
            text_color=THEME_COLORS["muted"],
            anchor=self._anchor,
            justify=self._justify,
            wraplength=340,
        )
        self.doctor_selection.pack(fill="x", padx=18, pady=5)
        self.patient_selection = ctk.CTkLabel(
            panel,
            text=self.localization.t("assignments_select_patient"),
            text_color=THEME_COLORS["muted"],
            anchor=self._anchor,
            justify=self._justify,
            wraplength=340,
        )
        self.patient_selection.pack(fill="x", padx=18, pady=5)
        self.message = ctk.CTkLabel(
            panel,
            text="",
            text_color=THEME_COLORS["muted"],
            anchor=self._anchor,
            justify=self._justify,
            wraplength=340,
            font=font(12, language=self.localization.language),
        )
        self.message.pack(fill="x", padx=18, pady=(12, 6))
        self.assign_button = ctk.CTkButton(
            panel,
            text=self.localization.t("assignments_assign"),
            command=self.assign_selected,
        )
        self.assign_button.pack(fill="x", padx=18, pady=(4, 18))
        style_button(self.assign_button)

    def _build_history(self) -> None:
        panel = ctk.CTkFrame(self.body, corner_radius=14)
        style_panel(panel)
        panel.pack(fill="x", pady=(14, 0))
        ctk.CTkLabel(
            panel,
            text=self.localization.t("assignments_history"),
            text_color=THEME_COLORS["text"],
            anchor=self._anchor,
            font=font(17, weight="bold", language=self.localization.language),
        ).pack(fill="x", padx=16, pady=(16, 8))

        filters = ctk.CTkFrame(panel, fg_color="transparent")
        filters.pack(fill="x", padx=12, pady=(0, 8))
        ctk.CTkLabel(
            filters,
            text=self.localization.t("assignments_status_filter"),
            text_color=THEME_COLORS["muted"],
            anchor=self._anchor,
        ).pack(side="right" if self._rtl else "left", padx=4, pady=3)
        self.status_values = {
            self.localization.t("assignments_filter_active"): True,
            self.localization.t("assignments_filter_ended"): False,
            self.localization.t("assignments_filter_all"): None,
        }
        self.status_filter = ctk.CTkOptionMenu(
            filters,
            values=list(self.status_values),
            command=lambda _value: self.reset_search(),
        )
        self.status_filter.set(self.localization.t("assignments_filter_active"))
        self.status_filter.pack(
            side="right" if self._rtl else "left",
            padx=4,
            pady=3,
        )
        self.filter_doctor_var = ctk.BooleanVar(master=self, value=False)
        self.filter_doctor = ctk.CTkCheckBox(
            filters,
            text=self.localization.t("assignments_filter_doctor"),
            variable=self.filter_doctor_var,
            command=self.reset_search,
        )
        self.filter_doctor.pack(
            side="right" if self._rtl else "left",
            padx=8,
            pady=3,
        )
        self.filter_patient_var = ctk.BooleanVar(master=self, value=False)
        self.filter_patient = ctk.CTkCheckBox(
            filters,
            text=self.localization.t("assignments_filter_patient"),
            variable=self.filter_patient_var,
            command=self.reset_search,
        )
        self.filter_patient.pack(
            side="right" if self._rtl else "left",
            padx=8,
            pady=3,
        )
        self.filter_doctor.configure(state="disabled")
        self.filter_patient.configure(state="disabled")

        self.assignment_list = ctk.CTkScrollableFrame(
            panel,
            height=250,
            corner_radius=10,
            fg_color=THEME_COLORS["card"],
            border_width=1,
            border_color=THEME_COLORS["border"],
        )
        self.assignment_list.pack(fill="x", padx=12, pady=(0, 8))
        self._create_pagination(panel)
        self.previous_button.configure(
            text=self.localization.t("assignments_previous")
        )
        self.next_button.configure(text=self.localization.t("assignments_next"))

        self.end_reason = self._entry(
            panel,
            self.localization.t("assignments_end_reason"),
        )
        self.end_reason.pack(fill="x", padx=12, pady=(0, 5))
        self.end_button = ctk.CTkButton(
            panel,
            text=self.localization.t("assignments_end"),
            state="disabled",
            command=self.end_selected,
        )
        self.end_button.pack(fill="x", padx=12, pady=(0, 6))
        self.end_message = ctk.CTkLabel(
            panel,
            text="",
            text_color=THEME_COLORS["muted"],
            anchor=self._anchor,
            justify=self._justify,
            wraplength=900,
            font=font(12, language=self.localization.language),
        )
        self.end_message.pack(fill="x", padx=12, pady=(0, 12))
        style_button(self.end_button)

    def refresh_doctors(self) -> None:
        self.replace_list(self.doctor_list)
        self._doctor_buttons.clear()
        try:
            page = self.doctor_service.search(
                self.session.session_token,
                full_name=self.doctor_search.get().strip() or None,
                is_active=True,
                limit=_LOOKUP_LIMIT,
            )
        except (ValueError, PermissionError) as error:
            self._show_state(self.doctor_list, str(error), error=True)
            self.show_message(self.message, str(error), error=True)
            return
        except PersistenceError as error:
            _LOGGER.exception("Active doctor selection could not be loaded.")
            self._show_state(self.doctor_list, str(error), error=True)
            self.show_message(self.message, str(error), error=True)
            return
        except sqlite3.Error:
            _LOGGER.exception("Active doctor selection could not be loaded.")
            self._show_state(
                self.doctor_list,
                self.localization.t("assignments_load_doctors_error"),
                error=True,
            )
            return
        if not page.items:
            self._show_state(
                self.doctor_list,
                self.localization.t("assignments_no_doctors"),
            )
            return
        for doctor in page.items:
            button = ctk.CTkButton(
                self.doctor_list,
                text=f"{doctor.full_name} · {doctor.specialty}",
                anchor=self._anchor,
                justify=self._justify,
                fg_color="transparent",
                hover_color=THEME_COLORS["card_hover"],
                text_color=THEME_COLORS["text"],
                command=lambda selected=doctor: self.select_doctor(selected),
            )
            button.pack(fill="x", padx=4, pady=2)
            self._doctor_buttons[doctor.doctor_id] = button

    def refresh_patients(self) -> None:
        self.replace_list(self.patient_list)
        self._patient_buttons.clear()
        try:
            page = self.patient_service.search(
                self.session.session_token,
                query=self.patient_search.get().strip() or None,
                is_active=True,
                limit=_LOOKUP_LIMIT,
            )
        except (ValueError, PermissionError) as error:
            self._show_state(self.patient_list, str(error), error=True)
            self.show_message(self.message, str(error), error=True)
            return
        except PersistenceError as error:
            _LOGGER.exception("Active patient selection could not be loaded.")
            self._show_state(self.patient_list, str(error), error=True)
            self.show_message(self.message, str(error), error=True)
            return
        except sqlite3.Error:
            _LOGGER.exception("Active patient selection could not be loaded.")
            self._show_state(
                self.patient_list,
                self.localization.t("assignments_load_patients_error"),
                error=True,
            )
            return
        if not page.items:
            self._show_state(
                self.patient_list,
                self.localization.t("assignments_no_patients"),
            )
            return
        for patient in page.items:
            button = ctk.CTkButton(
                self.patient_list,
                text=f"{patient.full_name} · {patient.patient_number}",
                anchor=self._anchor,
                justify=self._justify,
                fg_color="transparent",
                hover_color=THEME_COLORS["card_hover"],
                text_color=THEME_COLORS["text"],
                command=lambda selected=patient: self.select_patient(selected),
            )
            button.pack(fill="x", padx=4, pady=2)
            self._patient_buttons[patient.patient_id] = button

    def refresh_assignments(self) -> None:
        self.replace_list(self.assignment_list)
        status = self.status_values.get(self.status_filter.get())
        doctor_id = (
            self.selected_doctor_id
            if self.filter_doctor_var.get()
            else None
        )
        patient_id = (
            self.selected_patient_id
            if self.filter_patient_var.get()
            else None
        )
        try:
            page = self.assignment_service.search(
                self.session.session_token,
                doctor_id=doctor_id,
                patient_id=patient_id,
                is_active=status,
                limit=self.PAGE_SIZE,
                offset=self.offset,
            )
            rows = [
                self._assignment_row(assignment)
                for assignment in page.items
            ]
        except (ValueError, PermissionError) as error:
            self.total_count = 0
            self._update_pagination()
            self._show_state(self.assignment_list, str(error), error=True)
            self.show_message(self.end_message, str(error), error=True)
            return
        except PersistenceError as error:
            _LOGGER.exception("Assignment history could not be loaded.")
            self.total_count = 0
            self._update_pagination()
            self._show_state(self.assignment_list, str(error), error=True)
            self.show_message(self.end_message, str(error), error=True)
            return
        except sqlite3.Error:
            _LOGGER.exception("Assignment history could not be loaded.")
            self.total_count = 0
            self._update_pagination()
            message = self.localization.t("assignments_load_error")
            self._show_state(self.assignment_list, message, error=True)
            self.show_message(self.end_message, message, error=True)
            return

        self.total_count = page.total_count
        self._update_pagination()
        if not rows:
            self._show_state(
                self.assignment_list,
                self.localization.t("assignments_no_records"),
            )
            return
        for assignment, doctor, patient in rows:
            ended_at = (
                assignment.ended_at
                or self.localization.t("assignments_active_status")
            )
            row_text = (
                f"{self.localization.t('assignments_doctor_label')}: "
                f"{doctor.full_name}\n"
                f"{self.localization.t('assignments_patient_label')}: "
                f"{patient.full_name} · "
                f"{self.localization.t('assignments_patient_number')}: "
                f"{patient.patient_number}\n"
                f"{self.localization.t('assignments_assigned_date')}: "
                f"{assignment.assigned_at or '—'} · "
                f"{self.localization.t('assignments_ended_date')}: {ended_at}"
            )
            button = ctk.CTkButton(
                self.assignment_list,
                text=row_text,
                anchor=self._anchor,
                justify=self._justify,
                height=76,
                fg_color=THEME_COLORS["card"],
                hover_color=THEME_COLORS["card_hover"],
                text_color=THEME_COLORS["text"],
                border_width=1,
                border_color=THEME_COLORS["border"],
                command=lambda item=assignment, doc=doctor, pat=patient: (
                    self.select_assignment(item, doc, pat)
                ),
            )
            button.pack(fill="x", padx=5, pady=3)

    def refresh(self) -> None:
        self.refresh_assignments()

    def select_doctor(self, doctor: Doctor) -> None:
        self.selected_doctor_id = doctor.doctor_id
        self._selected_doctor_name = doctor.full_name
        self.doctor_selection.configure(
            text=self.localization.t(
                "assignments_selected_doctor",
                name=doctor.full_name,
            )
        )
        self.filter_doctor.configure(state="normal")
        self._highlight_selection(
            self._doctor_buttons,
            self.selected_doctor_id,
        )
        if self.filter_doctor_var.get():
            self.reset_search()

    def select_patient(self, patient: Patient) -> None:
        self.selected_patient_id = patient.patient_id
        self._selected_patient_name = patient.full_name
        self.patient_selection.configure(
            text=self.localization.t(
                "assignments_selected_patient",
                name=patient.full_name,
            )
        )
        self.filter_patient.configure(state="normal")
        self._highlight_selection(
            self._patient_buttons,
            self.selected_patient_id,
        )
        if self.filter_patient_var.get():
            self.reset_search()

    def select_assignment(
        self,
        assignment: DoctorPatientAssignment,
        doctor: Doctor,
        patient: Patient,
    ) -> None:
        self.selected_assignment = assignment
        self._selected_assignment_names = (doctor.full_name, patient.full_name)
        self.end_button.configure(
            state="normal" if assignment.ended_at is None else "disabled"
        )
        self.show_message(
            self.end_message,
            (
                self.localization.t("assignments_already_ended")
                if assignment.ended_at is not None
                else ""
            ),
            error=assignment.ended_at is not None,
        )

    def assign_selected(self) -> None:
        if self.selected_doctor_id is None or self.selected_patient_id is None:
            self.show_message(
                self.message,
                self.localization.t("assignments_select_both"),
                error=True,
            )
            return
        try:
            assignment = self.assignment_service.assign(
                self.session.session_token,
                self.selected_doctor_id,
                self.selected_patient_id,
            )
        except (ValueError, PermissionError, PersistenceError) as error:
            self.show_message(self.message, str(error), error=True)
            return
        except sqlite3.Error:
            _LOGGER.exception("Care assignment could not be created.")
            self.show_message(
                self.message,
                self.localization.t("assignments_storage_error"),
                error=True,
            )
            return
        if assignment is None:
            self.show_message(
                self.message,
                self.localization.t("assignments_create_failed"),
                error=True,
            )
            return
        self.show_message(
            self.message,
            self.localization.t("assignments_created"),
            error=False,
        )
        self.reset_search()

    def end_selected(self) -> None:
        assignment = self.selected_assignment
        if assignment is None:
            self.show_message(
                self.end_message,
                self.localization.t("assignments_select_record"),
                error=True,
            )
            return
        if assignment.ended_at is not None:
            self.show_message(
                self.end_message,
                self.localization.t("assignments_already_ended"),
                error=True,
            )
            return
        if assignment.assignment_id is None:
            self.show_message(
                self.end_message,
                self.localization.t("assignments_record_not_found"),
                error=True,
            )
            return
        if not self._confirm_end():
            return
        try:
            ended = self.assignment_service.end_assignment(
                self.session.session_token,
                assignment.assignment_id,
                self.end_reason.get().strip() or None,
            )
        except (ValueError, PermissionError, PersistenceError) as error:
            self.show_message(self.end_message, str(error), error=True)
            return
        except sqlite3.Error:
            _LOGGER.exception("Care assignment could not be ended.")
            self.show_message(
                self.end_message,
                self.localization.t("assignments_storage_error"),
                error=True,
            )
            return
        if ended is None:
            self.show_message(
                self.end_message,
                self.localization.t("assignments_record_not_found"),
                error=True,
            )
            self.refresh_assignments()
            return
        self.selected_assignment = None
        self.end_button.configure(state="disabled")
        self.show_message(
            self.end_message,
            self.localization.t("assignments_ended_success"),
            error=False,
        )
        self.refresh_assignments()

    def _confirm_end(self) -> bool:
        doctor_name, patient_name = self._selected_assignment_names
        dialog = ctk.CTkToplevel(self)
        dialog.title(self.localization.t("assignments_end_confirm_title"))
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()
        dialog.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            dialog,
            text=self.localization.t(
                "assignments_end_confirm",
                doctor=doctor_name,
                patient=patient_name,
            ),
            text_color=THEME_COLORS["text"],
            justify=self._justify,
            wraplength=420,
            font=font(13, language=self.localization.language),
        ).grid(row=0, column=0, padx=24, pady=(24, 16), sticky="ew")
        actions = ctk.CTkFrame(dialog, fg_color="transparent")
        actions.grid(row=1, column=0, padx=20, pady=(0, 20), sticky="ew")
        actions.grid_columnconfigure((0, 1), weight=1)
        result = {"confirmed": False}

        def confirm() -> None:
            result["confirmed"] = True
            dialog.destroy()

        cancel_button = ctk.CTkButton(
            actions,
            text=self.localization.t("assignments_cancel"),
            command=dialog.destroy,
        )
        cancel_button.grid(row=0, column=0, padx=4, sticky="ew")
        style_button(cancel_button, primary=False)
        confirm_button = ctk.CTkButton(
            actions,
            text=self.localization.t("assignments_confirm_action"),
            command=confirm,
        )
        confirm_button.grid(row=0, column=1, padx=4, sticky="ew")
        style_button(confirm_button)
        dialog.bind("<Return>", lambda _event: confirm())
        dialog.bind("<Escape>", lambda _event: dialog.destroy())
        self.wait_window(dialog)
        return result["confirmed"]

    def _assignment_row(
        self,
        assignment: DoctorPatientAssignment,
    ) -> tuple[DoctorPatientAssignment, Doctor, Patient]:
        doctor = self.doctor_service.find_by_id(
            self.session.session_token,
            assignment.doctor_id,
        )
        patient = self.patient_service.find_by_id(
            self.session.session_token,
            assignment.patient_id,
        )
        if doctor is None or patient is None:
            raise ValueError(
                self.localization.t("assignments_related_load_error")
            )
        return assignment, doctor, patient

    @staticmethod
    def _highlight_selection(
        buttons: dict[int, ctk.CTkButton],
        selected_id: int,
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
                "assignments_page_range",
                first=first,
                last=last,
                total=self.total_count,
            )
        )
        self.previous_button.configure(
            text=self.localization.t("assignments_previous"),
            state="normal" if self.offset > 0 else "disabled",
        )
        self.next_button.configure(
            text=self.localization.t("assignments_next"),
            state=(
                "normal"
                if self.offset + self.PAGE_SIZE < self.total_count
                else "disabled"
            ),
        )

    def _search_doctors_event(self, _event: object) -> str:
        self.refresh_doctors()
        return "break"

    def _search_patients_event(self, _event: object) -> str:
        self.refresh_patients()
        return "break"
