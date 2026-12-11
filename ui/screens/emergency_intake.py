"""Administrative emergency intake screen backed by EmergencyCaseService."""

from collections.abc import Callable
import logging
import sqlite3

import customtkinter as ctk

from models.enums import UserRole
from repositories.exceptions import PersistenceError
from services.emergency_case_service import (
    EmergencyCaseService,
    EmergencyTriageView,
)
from services.session import AuthenticatedSession
from ui.styles import (
    FONT_SIZES,
    THEME_COLORS,
    font,
    style_button,
    style_panel,
)


_LOGGER = logging.getLogger(__name__)


class EmergencyIntakeScreen(ctk.CTkFrame):
    PAGE_SIZE = 25
    TRIAGE_CATEGORY_LABELS = {
        "RED": "RED — Critical",
        "ORANGE": "ORANGE — Very Urgent",
        "YELLOW": "YELLOW — Urgent",
        "GREEN": "GREEN — Less Urgent",
        "BLUE": "BLUE — Non-Urgent",
    }
    TRIAGE_CATEGORY_KEYS = {
        "RED": "emergency_triage_red",
        "ORANGE": "emergency_triage_orange",
        "YELLOW": "emergency_triage_yellow",
        "GREEN": "emergency_triage_green",
        "BLUE": "emergency_triage_blue",
    }
    OUTCOME_LABEL_KEYS = {
        "Discharged": "emergency_outcome_discharged",
        "Admitted": "emergency_outcome_admitted",
        "Transferred": "emergency_outcome_transferred",
        "Referred": "emergency_outcome_referred",
        "Deceased": "emergency_outcome_deceased",
        "Other": "emergency_outcome_other",
    }

    def __init__(
        self,
        master: ctk.CTk,
        session: AuthenticatedSession,
        service: EmergencyCaseService,
        on_back: Callable[[], None],
    ) -> None:
        super().__init__(master, fg_color=THEME_COLORS["background"])
        self.session = session
        self.service = service
        self.on_back = on_back
        self.offset = 0
        self.total_count = 0
        self.selected_case_id: int | None = None
        self.selected_case_closed = False
        self.triage_saving = False
        self.triage_refresh_pending = False
        self.triage_retry_loading = False
        self.outcome_saving = False
        self.closure_saving = False
        self.reopen_saving = False
        self.history_loading = False
        self.doctor_ids_by_label: dict[str, int] = {}
        self.is_doctor = session.role is UserRole.DOCTOR
        self._rtl = self.master.localization.is_rtl
        self._anchor = "e" if self._rtl else "w"
        self._justify = "right" if self._rtl else "left"
        self._relayout_after_id: str | None = None
        self._build()
        if not self.is_doctor:
            self.after(
                50,
                lambda: self._load_doctors() if self.winfo_exists() else None,
            )
        self.after(
            50,
            lambda: self.refresh() if self.winfo_exists() else None,
        )

    def _build(self) -> None:
        page = ctk.CTkScrollableFrame(
            self,
            fg_color=THEME_COLORS["background"],
        )
        page.pack(fill="both", expand=True)

        header = ctk.CTkFrame(page, fg_color=THEME_COLORS["background"])
        header.pack(fill="x", padx=24, pady=(18, 8))
        back_button = ctk.CTkButton(
            header,
            text=self.master.localization.t("directories_back_to_dashboard"),
            width=150,
            command=self.on_back,
        )
        back_button.pack(side="right" if self._rtl else "left")
        style_button(back_button, primary=False)
        ctk.CTkLabel(
            header,
            text=(
                self.master.localization.t("emergency_assigned_cases_title")
                if self.is_doctor
                else self.master.localization.t("emergency_title")
            ),
            text_color=THEME_COLORS["text"],
            font=font(24, weight="bold"),
            anchor=self._anchor,
            justify=self._justify,
        ).pack(side="left" if self._rtl else "right")

        content = ctk.CTkFrame(page, fg_color=THEME_COLORS["background"])
        content.pack(fill="x", padx=24, pady=(0, 12))
        listing_column = 1 if self._rtl else 0
        editor_column = 0 if self._rtl else 1
        content.grid_columnconfigure(listing_column, weight=3)
        content.grid_columnconfigure(editor_column, weight=2)

        listing = ctk.CTkFrame(content, corner_radius=14)
        style_panel(listing)
        listing.grid(
            row=0,
            column=listing_column,
            padx=(8, 0) if self._rtl else (0, 8),
            sticky="nsew",
        )
        editor = ctk.CTkScrollableFrame(
            content,
            corner_radius=14,
            fg_color=THEME_COLORS["panel"],
        )
        style_panel(editor)
        editor.grid(
            row=0,
            column=editor_column,
            padx=(0, 8) if self._rtl else (8, 0),
            sticky="nsew",
        )
        self._emergency_content = content
        self._emergency_panels = (listing, editor)
        content.bind("<Configure>", self._schedule_relayout_panels, add="+")
        content.after_idle(self._relayout_panels)

        filters = ctk.CTkFrame(listing, fg_color="transparent")
        filters.pack(fill="x", padx=12, pady=12)
        self.case_filter = self._entry(
            filters,
            self.master.localization.t("emergency_case_number"),
        )
        self.case_filter.pack(fill="x", pady=3)
        self.patient_filter = self._entry(
            filters,
            self.master.localization.t("emergency_patient_id"),
        )
        self.patient_filter.pack(fill="x", pady=3)
        self.arrival_filter = self._entry(
            filters,
            self.master.localization.t("emergency_arrival_date"),
        )
        self.arrival_filter.pack(fill="x", pady=3)
        self.status_filter = self._entry(
            filters,
            self.master.localization.t("emergency_status_filter"),
        )
        self.status_filter.pack(fill="x", pady=3)
        ctk.CTkButton(
            filters,
            text=self.master.localization.t("emergency_search"),
            command=self.reset_search,
        ).pack(
            fill="x",
            pady=(6, 0),
        )

        self.list_frame = ctk.CTkScrollableFrame(listing, corner_radius=12)
        self.list_frame.pack(fill="both", expand=True, padx=12, pady=(0, 8))
        pagination = ctk.CTkFrame(listing, fg_color="transparent")
        pagination.pack(fill="x", padx=12, pady=(0, 10))
        self.previous_button = ctk.CTkButton(
            pagination,
            text=self.master.localization.t("directories_previous"),
            width=90,
            command=self._previous_page,
        )
        self.previous_button.pack(side="right" if self._rtl else "left")
        self.page_label = ctk.CTkLabel(
            pagination,
            text=self.master.localization.t("directories_zero_results"),
        )
        self.page_label.pack(side="left" if self._rtl else "right", expand=True)
        self.next_button = ctk.CTkButton(
            pagination,
            text=self.master.localization.t("directories_next"),
            width=90,
            command=self._next_page,
        )
        self.next_button.pack(side="left" if self._rtl else "right")

        ctk.CTkLabel(
            editor,
            text=self.master.localization.t("emergency_case_intake"),
            font=font(
                18,
                weight="bold",
                language=self.master.localization.language,
            ),
            anchor=self._anchor,
            justify=self._justify,
        ).pack(anchor=self._anchor, padx=16, pady=(16, 8))
        if not self.is_doctor:
            self.new_patient_id = self._entry(
                editor,
                self.master.localization.t(
                    "emergency_new_case_patient_id_optional"
                ),
            )
            self.new_patient_id.pack(fill="x", padx=16, pady=4)
            self.patient_id = self._entry(
                editor,
                self.master.localization.t(
                    "emergency_selected_case_patient_id"
                ),
            )
            self.patient_id.pack(fill="x", padx=16, pady=4)
            self.doctor_choice = ctk.CTkOptionMenu(
                editor,
                values=[
                    self.master.localization.t(
                        "emergency_no_doctor_assigned"
                    )
                ],
            )
            self.doctor_choice.pack(fill="x", padx=16, pady=4)
        ctk.CTkLabel(
            editor,
            text=self.master.localization.t(
                "emergency_intake_notes_instructions"
            ),
            wraplength=310,
            anchor=self._anchor,
            justify=self._justify,
            font=font(12, language=self.master.localization.language),
        ).pack(anchor=self._anchor, padx=16, pady=(10, 4))
        self.intake_notes = ctk.CTkTextbox(editor, height=76)
        self.intake_notes.pack(fill="x", padx=16, pady=4)
        self.change_reason = self._entry(
            editor,
            self.master.localization.t("emergency_change_reason"),
        )
        self.change_reason.pack(fill="x", padx=16, pady=4)

        actions = ctk.CTkFrame(editor, fg_color="transparent")
        actions.pack(fill="x", padx=16, pady=6)
        if not self.is_doctor:
            ctk.CTkButton(
                actions,
                text=self.master.localization.t("emergency_create_case"),
                command=self._create_case,
            ).pack(fill="x", pady=3)
            ctk.CTkButton(
                actions,
                text=self.master.localization.t(
                    "emergency_link_patient"
                ),
                command=self._link_patient,
            ).pack(fill="x", pady=3)
            ctk.CTkButton(
                actions,
                text=self.master.localization.t(
                    "emergency_assign_doctor"
                ),
                command=self._assign_doctor,
            ).pack(fill="x", pady=3)
        ctk.CTkButton(
            actions,
            text=self.master.localization.t("emergency_update_notes"),
            command=self._update_notes,
        ).pack(fill="x", pady=3)

        ctk.CTkLabel(
            editor,
            text=self.master.localization.t(
                "emergency_selected_case_details"
            ),
            font=font(FONT_SIZES["heading"], weight="bold"),
            anchor=self._anchor,
            justify=self._justify,
        ).pack(anchor=self._anchor, padx=16, pady=(10, 3))
        self.details = ctk.CTkLabel(
            editor,
            text=self.master.localization.t(
                "emergency_select_case_admin_details"
            ),
            anchor=self._anchor,
            justify=self._justify,
            wraplength=330,
        )
        self.details.pack(fill="x", padx=16, pady=(0, 8))
        if self.is_doctor:
            ctk.CTkLabel(
                editor,
                text=self.master.localization.t(
                    "emergency_triage_history_title"
                ),
                font=font(FONT_SIZES["heading"], weight="bold"),
                anchor=self._anchor,
                justify=self._justify,
            ).pack(anchor=self._anchor, padx=16, pady=(8, 3))
            self.triage_history_frame = ctk.CTkFrame(
                editor,
                height=220,
                corner_radius=10,
            )
            self.triage_history_frame.pack(
                fill="x",
                expand=False,
                padx=16,
                pady=(0, 8),
            )
            self._show_triage_message(
                self.master.localization.t(
                    "emergency_select_case_triage_history"
                )
            )
            self.retry_triage_button = ctk.CTkButton(
                editor,
                text=self.master.localization.t(
                    "emergency_retry_history"
                ),
                command=self._retry_triage_history,
            )
            self.retry_triage_button.pack(fill="x", padx=16, pady=(0, 4))
            self.retry_triage_button.configure(state="disabled")
            self._build_clinical_controls(editor)
        elif self.session.role is UserRole.ADMIN:
            self._build_reopen_controls(editor)
        else:
            self._build_status_history(editor)
            self.triage_category_menu = ctk.CTkOptionMenu(
                editor,
                values=[
                    self._triage_category_label(category)
                    for category in self.TRIAGE_CATEGORY_LABELS
                ],
            )
            self.triage_category_menu.pack(fill="x", padx=16, pady=4)
            self.triage_category_menu.set(
                self._triage_category_label("RED")
            )
            self.triage_reason = ctk.CTkTextbox(editor, height=70)
            self.triage_reason.pack(fill="x", padx=16, pady=4)
            ctk.CTkLabel(
                editor,
                text=self.master.localization.t(
                    "emergency_triage_reason_required"
                ),
                anchor=self._anchor,
                justify=self._justify,
            ).pack(fill="x", padx=16, pady=(2, 2))
            self.save_triage_button = ctk.CTkButton(
                editor,
                text=self.master.localization.t(
                    "emergency_save_triage"
                ),
                command=self._save_triage,
            )
            self.save_triage_button.pack(fill="x", padx=16, pady=(2, 8))
            self._set_triage_form_state(False)
        self.feedback = ctk.CTkLabel(
            page,
            text="",
            anchor=self._anchor,
            justify=self._justify,
            text_color=THEME_COLORS["muted"],
        )
        self.feedback.pack(fill="x", padx=28, pady=(0, 12))

    def _schedule_relayout_panels(self, _event: object | None = None) -> None:
        if self._relayout_after_id is not None:
            self.after_cancel(self._relayout_after_id)
        self._relayout_after_id = self.after(50, self._run_relayout_panels)

    def _run_relayout_panels(self) -> None:
        self._relayout_after_id = None
        if self.winfo_exists():
            self._relayout_panels()

    def _relayout_panels(self) -> None:
        width = self._emergency_content.winfo_width()
        if width <= 1:
            return
        listing, editor = self._emergency_panels
        if width < 900:
            listing.grid_configure(row=0, column=0, padx=0, pady=(0, 10))
            editor.grid_configure(row=1, column=0, padx=0, pady=0)
            self._emergency_content.grid_columnconfigure(0, weight=1)
            self._emergency_content.grid_columnconfigure(1, weight=0)
        else:
            listing.grid_configure(
                row=0,
                column=1 if self._rtl else 0,
                padx=(8, 0) if self._rtl else (0, 8),
                pady=0,
            )
            editor.grid_configure(
                row=0,
                column=0 if self._rtl else 1,
                padx=(0, 8) if self._rtl else (8, 0),
                pady=0,
            )
            self._emergency_content.grid_columnconfigure(
                1 if self._rtl else 0,
                weight=3,
            )
            self._emergency_content.grid_columnconfigure(
                0 if self._rtl else 1,
                weight=2,
            )

    def _build_clinical_controls(self, editor) -> None:
        ctk.CTkLabel(
            editor,
            text=self.master.localization.t("emergency_outcome_title"),
            font=font(FONT_SIZES["heading"], weight="bold"),
            anchor=self._anchor,
            justify=self._justify,
        ).pack(anchor=self._anchor, padx=16, pady=(8, 3))
        self.outcome_code = ctk.CTkOptionMenu(
            editor,
            values=[
                self._outcome_label(code)
                for code in self.OUTCOME_LABEL_KEYS
            ],
            command=self._outcome_code_changed,
        )
        self.outcome_code.pack(fill="x", padx=16, pady=3)
        self.outcome_explanation = ctk.CTkTextbox(editor, height=60)
        self.outcome_explanation.pack(fill="x", padx=16, pady=3)
        self.outcome_explanation.configure(state="disabled")
        self.outcome_reason = self._entry(
            editor,
            self.master.localization.t(
                "emergency_outcome_reason_optional"
            ),
        )
        self.outcome_reason.pack(fill="x", padx=16, pady=3)
        self.save_outcome_button = ctk.CTkButton(
            editor,
            text=self.master.localization.t(
                "emergency_save_outcome"
            ),
            command=self._save_outcome,
        )
        self.save_outcome_button.pack(fill="x", padx=16, pady=3)
        self.outcome_history_frame = ctk.CTkFrame(
            editor,
            height=130,
            corner_radius=10,
        )
        self.outcome_history_frame.pack(fill="x", expand=False, padx=16, pady=3)

        ctk.CTkLabel(
            editor,
            text=self.master.localization.t("emergency_closure_title"),
            font=font(FONT_SIZES["heading"], weight="bold"),
            anchor=self._anchor,
            justify=self._justify,
        ).pack(anchor=self._anchor, padx=16, pady=(8, 3))
        self.closure_summary = ctk.CTkTextbox(editor, height=60)
        self.closure_summary.pack(fill="x", padx=16, pady=3)
        self.close_case_button = ctk.CTkButton(
            editor,
            text=self.master.localization.t("emergency_close_case"),
            command=self._close_case,
        )
        self.close_case_button.pack(fill="x", padx=16, pady=3)
        self.closure_history_frame = ctk.CTkFrame(
            editor,
            height=130,
            corner_radius=10,
        )
        self.closure_history_frame.pack(fill="x", expand=False, padx=16, pady=3)
        select_case = self.master.localization.t("emergency_select_case")
        self._show_history_message(self.outcome_history_frame, select_case)
        self._show_history_message(self.closure_history_frame, select_case)
        self._set_clinical_state(False)

    def _build_reopen_controls(self, editor) -> None:
        ctk.CTkLabel(
            editor,
            text=self.master.localization.t("emergency_reopen_closed_case"),
            font=font(FONT_SIZES["heading"], weight="bold"),
            anchor=self._anchor,
            justify=self._justify,
        ).pack(anchor=self._anchor, padx=16, pady=(8, 3))
        self.reopen_doctor_label = ctk.CTkLabel(
            editor,
            text=self.master.localization.t(
                "emergency_assigned_doctor_not_selected"
            ),
            anchor=self._anchor,
            justify=self._justify,
        )
        self.reopen_doctor_label.pack(fill="x", padx=16, pady=3)
        self.reopen_reason = ctk.CTkTextbox(editor, height=60)
        self.reopen_reason.pack(fill="x", padx=16, pady=3)
        self.reopen_button = ctk.CTkButton(
            editor,
            text=self.master.localization.t("emergency_reopen_case"),
            command=self._reopen_case,
        )
        self.reopen_button.pack(fill="x", padx=16, pady=3)
        self._set_reopen_state(False)
        self._build_status_history(editor)

    def _build_status_history(self, editor) -> None:
        ctk.CTkLabel(
            editor,
            text=self.master.localization.t(
                "emergency_status_history_title"
            ),
            font=font(FONT_SIZES["heading"], weight="bold"),
            anchor=self._anchor,
            justify=self._justify,
        ).pack(anchor=self._anchor, padx=16, pady=(8, 3))
        self.status_history_frame = ctk.CTkFrame(
            editor,
            height=250,
            corner_radius=10,
        )
        self.status_history_frame.pack(fill="x", expand=False, padx=16, pady=3)
        self._show_history_message(
            self.status_history_frame,
            self.master.localization.t("emergency_select_case"),
        )

    def _show_history_message(self, frame, message: str) -> None:
        for child in frame.winfo_children():
            child.destroy()
        ctk.CTkLabel(
            frame,
            text=message,
            anchor=self._anchor,
            justify=self._justify,
            wraplength=310,
        ).pack(
            fill="x",
            padx=8,
            pady=8,
            anchor=self._anchor,
        )

    def _outcome_code_changed(self, value: str) -> None:
        if not hasattr(self, "outcome_explanation"):
            return
        is_other = self._outcome_code_for_label(value) == "Other"
        self.outcome_explanation.configure(
            state="normal" if is_other else "disabled",
        )
        if not is_other:
            self.outcome_explanation.delete("1.0", "end")

    def _set_clinical_state(self, enabled: bool) -> None:
        if not self.is_doctor or not hasattr(self, "save_outcome_button"):
            return
        state = "normal" if enabled and not (
            self.outcome_saving or self.closure_saving
        ) else "disabled"
        self.outcome_code.configure(state=state)
        self.outcome_reason.configure(state=state)
        self.outcome_explanation.configure(
            state=state
            if self._outcome_code_for_label(self.outcome_code.get()) == "Other"
            else "disabled",
        )
        self.save_outcome_button.configure(state=state)
        self.close_case_button.configure(state=state)

    def _set_reopen_state(self, enabled: bool) -> None:
        if not hasattr(self, "reopen_button"):
            return
        state = "normal" if enabled and not self.reopen_saving else "disabled"
        self.reopen_reason.configure(state=state)
        self.reopen_button.configure(state=state)

    def _clear_clinical_data(self) -> None:
        if hasattr(self, "outcome_history_frame"):
            self._show_history_message(
                self.outcome_history_frame,
                self.master.localization.t(
                    "emergency_clinical_history_not_loaded"
                ),
            )
            self._show_history_message(
                self.closure_history_frame,
                self.master.localization.t(
                    "emergency_clinical_history_not_loaded"
                ),
            )
            self.outcome_explanation.delete("1.0", "end")
            self.outcome_reason.delete(0, "end")
            self.closure_summary.delete("1.0", "end")
            self._set_clinical_state(False)
        if hasattr(self, "reopen_reason"):
            self.reopen_reason.delete("1.0", "end")
            self.reopen_doctor_label.configure(
                text=self.master.localization.t(
                    "emergency_assigned_doctor_not_selected"
                )
            )
            self._set_reopen_state(False)
        if hasattr(self, "status_history_frame"):
            self._show_history_message(
                self.status_history_frame,
                self.master.localization.t(
                    "emergency_status_history_not_loaded"
                ),
            )

    def _load_clinical_history(self, case_id: int) -> None:
        try:
            outcomes = self.service.get_outcome_history(
                case_id,
                self.session.session_token,
            )
            closures = self.service.get_closure_history(
                case_id,
                self.session.session_token,
            )
        except PermissionError:
            self._clear_clinical_data()
            self._show_feedback(
                self.master.localization.t(
                    "emergency_clinical_history_unavailable"
                )
            )
            return
        except (PersistenceError, sqlite3.Error):
            _LOGGER.exception("Emergency clinical history could not be loaded.")
            self._clear_clinical_data()
            self._show_feedback(
                self.master.localization.t(
                    "emergency_clinical_history_load_failed"
                )
            )
            return
        self._render_outcome_history(outcomes or ())
        self._render_closure_history(closures or ())
        self._set_clinical_state(not self.selected_case_closed)

    def _load_status_history(self, case_id: int) -> None:
        if not hasattr(self, "status_history_frame"):
            return
        try:
            history = self.service.get_status_history(
                case_id,
                self.session.session_token,
            )
        except (PermissionError, PersistenceError, sqlite3.Error):
            _LOGGER.exception("Emergency status history could not be loaded.")
            self._show_history_message(
                self.status_history_frame,
                self.master.localization.t(
                    "emergency_status_history_unavailable"
                ),
            )
            return
        self._render_status_history(history or ())

    def _render_outcome_history(self, history) -> None:
        self._show_history_message(
            self.outcome_history_frame,
            self.master.localization.t(
                "emergency_no_outcomes_recorded"
            ),
        )
        if not history:
            return
        for record in sorted(history, key=lambda item: item.version_no):
            ctk.CTkLabel(
                self.outcome_history_frame,
                text=self.master.localization.t(
                    "emergency_outcome_history_record",
                    version=record.version_no,
                    outcome=self._outcome_label(record.outcome_code),
                    explanation=(
                        record.outcome_explanation
                        or self.master.localization.t(
                            "emergency_not_available"
                        )
                    ),
                    time=(
                        record.event_at
                        or self.master.localization.t(
                            "emergency_not_available"
                        )
                    ),
                ),
                anchor=self._anchor,
                justify=self._justify,
                wraplength=310,
            ).pack(fill="x", padx=8, pady=4)

    def _render_closure_history(self, history) -> None:
        self._show_history_message(
            self.closure_history_frame,
            self.master.localization.t(
                "emergency_no_closures_recorded"
            ),
        )
        if not history:
            return
        for record in sorted(
            history,
            key=lambda item: (item.closure_cycle, item.version_no),
        ):
            ctk.CTkLabel(
                self.closure_history_frame,
                text=self.master.localization.t(
                    "emergency_closure_history_record",
                    cycle=record.closure_cycle,
                    version=record.version_no,
                    summary=record.closure_summary,
                    closed_at=record.closed_at_snapshot,
                ),
                anchor=self._anchor,
                justify=self._justify,
                wraplength=310,
            ).pack(fill="x", padx=8, pady=4)

    def _render_status_history(self, history) -> None:
        self._show_history_message(
            self.status_history_frame,
            self.master.localization.t(
                "emergency_no_status_events"
            ),
        )
        if not history:
            return
        for record in sorted(history, key=lambda item: item.sequence_no):
            ctk.CTkLabel(
                self.status_history_frame,
                text=self.master.localization.t(
                    "emergency_status_history_record",
                    sequence=record.sequence_no,
                    previous=(
                        self._status_label(record.previous_status)
                        if record.previous_status
                        else self.master.localization.t(
                            "emergency_not_available"
                        )
                    ),
                    new=self._status_label(record.new_status),
                    transition=self._transition_label(
                        record.transition_type
                    ),
                    time=(
                        record.event_at
                        or self.master.localization.t(
                            "emergency_not_available"
                        )
                    ),
                ),
                anchor=self._anchor,
                justify=self._justify,
                wraplength=310,
            ).pack(fill="x", padx=8, pady=4)

    def refresh(self) -> None:
        try:
            page = self.service.search_cases(
                self.session.session_token,
                case_number=self.case_filter.get().strip() or None,
                patient_id=self._optional_integer(self.patient_filter.get()),
                arrival_date=self.arrival_filter.get().strip() or None,
                status=self._status_filter_value(
                    self.status_filter.get().strip()
                ),
                limit=self.PAGE_SIZE,
                offset=self.offset,
            )
        except (ValueError, PermissionError, PersistenceError, sqlite3.Error) as error:
            self._show_error(error)
            return

        self.total_count = page.total_count
        for child in self.list_frame.winfo_children():
            child.destroy()
        if not page.items:
            ctk.CTkLabel(
                self.list_frame,
                text=self.master.localization.t(
                    "emergency_no_cases_found"
                ),
                anchor=self._anchor,
                justify=self._justify,
            ).pack(
                anchor=self._anchor,
                padx=8,
                pady=8,
            )
        for case in page.items:
            patient = (
                str(case.patient_id)
                if case.patient_id is not None
                else self.master.localization.t("emergency_unlinked")
            )
            doctor = (
                str(case.assigned_doctor_id)
                if case.assigned_doctor_id is not None
                else self.master.localization.t("emergency_unassigned")
            )
            text = self.master.localization.t(
                "emergency_case_list_item",
                case_number=case.case_number,
                patient=patient,
                doctor=doctor,
                status=self._status_label(case.status),
                arrival=case.arrival_at,
            )
            ctk.CTkButton(
                self.list_frame,
                text=text,
                anchor=self._anchor,
                height=56,
                command=lambda case_id=case.emergency_case_id: self._select(case_id),
            ).pack(fill="x", padx=4, pady=3)

        start = self.offset + 1 if self.total_count else 0
        end = min(self.offset + len(page.items), self.total_count)
        self.page_label.configure(
            text=self.master.localization.t(
                "directories_page_range",
                first=start,
                last=end,
                total=self.total_count,
            )
        )
        self.previous_button.configure(state="normal" if self.offset else "disabled")
        self.next_button.configure(
            state=(
                "normal"
                if self.offset + len(page.items) < self.total_count
                else "disabled"
            )
        )

    def _load_doctors(self) -> None:
        try:
            doctors = self.service.active_doctors(self.session.session_token)
        except (PermissionError, PersistenceError, sqlite3.Error) as error:
            self._show_error(error)
            return
        no_doctor = self.master.localization.t(
            "emergency_no_doctor_assigned"
        )
        values = [no_doctor]
        for doctor in doctors:
            label = f"{doctor.doctor_id} — {doctor.full_name}"
            self.doctor_ids_by_label[label] = int(doctor.doctor_id)
            values.append(label)
        self.doctor_choice.configure(values=values)
        self.doctor_choice.set(values[0])

    def _select(self, case_id: int) -> None:
        self.selected_case_id = None
        self.selected_case_closed = False
        self.triage_refresh_pending = False
        self.triage_retry_loading = False
        self.details.configure(
            text=self.master.localization.t(
                "emergency_loading_case_details"
            )
        )
        self._reset_triage_form()
        self._set_triage_form_state(False)
        self._set_retry_triage_state(False)
        self._clear_clinical_data()
        if self.is_doctor:
            self._show_triage_message(
                self.master.localization.t(
                    "emergency_loading_triage_history"
                )
            )
        try:
            case = self.service.find_case(case_id, self.session.session_token)
        except PermissionError:
            if self.is_doctor:
                self._show_triage_message(
                    self.master.localization.t(
                        "emergency_triage_access_unavailable"
                    )
                )
            self._clear_selected_case()
            self._show_feedback(
                self.master.localization.t("emergency_case_unavailable")
            )
            return
        except (PersistenceError, sqlite3.Error) as error:
            if self.is_doctor:
                self._show_triage_message(
                    self.master.localization.t(
                        "emergency_case_load_failed"
                    )
                )
            self._clear_selected_case()
            self._show_error(error)
            return
        if case is None:
            if self.is_doctor:
                self._show_triage_message(
                    self.master.localization.t(
                        "emergency_no_triage_history"
                    )
                )
            self._clear_selected_case()
            self._show_feedback(
                self.master.localization.t("emergency_case_not_found")
            )
            self.refresh()
            return
        self.selected_case_id = case_id
        self.selected_case_closed = (
            case.status.strip().lower() == "closed"
            or getattr(case, "closed_at", None) is not None
        )
        if hasattr(self, "reopen_doctor_label"):
            self.reopen_doctor_label.configure(
                text=(
                    self.master.localization.t(
                        "emergency_assigned_doctor_verified",
                        doctor=(
                            case.assigned_doctor_id
                            or self.master.localization.t(
                                "emergency_unassigned"
                            )
                        ),
                    )
                )
            )
            self._set_reopen_state(self.selected_case_closed)
        if not self.is_doctor:
            self.patient_id.delete(0, "end")
            if case.patient_id is not None:
                self.patient_id.insert(0, str(case.patient_id))
        self.intake_notes.delete("1.0", "end")
        self.details.configure(
            text=self.master.localization.t(
                "emergency_case_details",
                case_number=case.case_number,
                patient_id=(
                    case.patient_id
                    or self.master.localization.t(
                        "emergency_not_linked"
                    )
                ),
                doctor_id=(
                    case.assigned_doctor_id
                    or self.master.localization.t(
                        "emergency_unassigned"
                    )
                ),
                status=self._status_label(case.status),
                arrival=case.arrival_at,
            )
        )
        if self.is_doctor:
            history_loaded = self._load_triage_history(case_id)
            self.triage_refresh_pending = not history_loaded
            if not history_loaded:
                self._set_retry_triage_state(True)
                return
            self._set_triage_form_state(
                history_loaded and not self.selected_case_closed
            )
            self._set_retry_triage_state(not history_loaded)
            if history_loaded and hasattr(self, "outcome_history_frame"):
                self._load_clinical_history(case_id)
        elif not self.is_doctor and hasattr(self, "status_history_frame"):
            self._load_status_history(case_id)
        self._show_feedback(
            self.master.localization.t(
                "emergency_case_selected",
                case_number=case.case_number,
            )
        )

    def _load_triage_history(self, case_id: int) -> bool:
        self._show_triage_message(
            self.master.localization.t(
                "emergency_loading_triage_history"
            )
        )
        try:
            history = self.service.get_triage_history(
                case_id,
                self.session.session_token,
            )
        except PermissionError:
            self._show_triage_message(
                self.master.localization.t(
                    "emergency_triage_access_unavailable"
                )
            )
            return False
        except (PersistenceError, sqlite3.Error):
            _LOGGER.exception("Emergency triage history could not be loaded.")
            self._show_triage_message(
                self.master.localization.t(
                    "emergency_triage_history_load_failed"
                )
            )
            return False
        except Exception:
            _LOGGER.exception("Unexpected emergency triage history failure.")
            self._show_triage_message(
                self.master.localization.t(
                    "emergency_triage_history_load_failed"
                )
            )
            return False

        if history is None:
            self._show_triage_message(
                self.master.localization.t(
                    "emergency_no_triage_history"
                )
            )
            return True
        self._render_triage_history(history)
        return True

    def _render_triage_history(
        self,
        history: tuple[EmergencyTriageView, ...],
    ) -> None:
        for child in self.triage_history_frame.winfo_children():
            child.destroy()
        ordered_history = sorted(history, key=lambda record: record.sequence_no)
        if not ordered_history:
            self._show_triage_message(
                self.master.localization.t(
                    "emergency_no_triage_history"
                )
            )
            return
        for record in ordered_history:
            card = ctk.CTkFrame(self.triage_history_frame, corner_radius=8)
            card.pack(fill="x", padx=2, pady=3)
            ctk.CTkLabel(
                card,
                text=self._format_triage_record(
                    record,
                ),
                anchor=self._anchor,
                justify=self._justify,
                wraplength=300,
            ).pack(fill="x", padx=10, pady=8)

    def _show_triage_message(self, message: str) -> None:
        for child in self.triage_history_frame.winfo_children():
            child.destroy()
        ctk.CTkLabel(
            self.triage_history_frame,
            text=message,
            anchor=self._anchor,
            justify=self._justify,
            wraplength=300,
        ).pack(fill="x", padx=8, pady=8, anchor=self._anchor)

    def _set_triage_form_state(self, enabled: bool) -> None:
        if not self.is_doctor or not hasattr(self, "save_triage_button"):
            return
        state = "normal" if enabled and not self.triage_saving else "disabled"
        self.triage_category_menu.configure(state=state)
        self.triage_reason.configure(state=state)
        self.save_triage_button.configure(state=state)

    def _set_retry_triage_state(self, enabled: bool) -> None:
        if not self.is_doctor or not hasattr(self, "retry_triage_button"):
            return
        state = (
            "normal"
            if (
                enabled
                and self.selected_case_id is not None
                and not self.triage_retry_loading
            )
            else "disabled"
        )
        self.retry_triage_button.configure(state=state)

    def _reset_triage_form(self) -> None:
        if not self.is_doctor or not hasattr(self, "triage_reason"):
            return
        self.triage_reason.delete("1.0", "end")
        self.triage_category_menu.set(self._triage_category_label("RED"))

    def _retry_triage_history(self) -> None:
        case_id = self.selected_case_id
        if (
            case_id is None
            or not self.triage_refresh_pending
            or self.triage_retry_loading
        ):
            return
        self.triage_retry_loading = True
        self._set_retry_triage_state(False)
        self._set_triage_form_state(False)
        try:
            history_loaded = self._load_triage_history(case_id)
        except Exception:
            _LOGGER.exception("Unexpected emergency triage retry failure.")
            history_loaded = False
            self._show_triage_message(
                self.master.localization.t(
                    "emergency_triage_history_load_failed"
                )
            )
        finally:
            self.triage_retry_loading = False
        if history_loaded:
            self.triage_refresh_pending = False
            self._set_retry_triage_state(False)
            self._set_triage_form_state(not self.selected_case_closed)
        else:
            self.triage_refresh_pending = True
            self._set_retry_triage_state(True)
            self._set_triage_form_state(False)

    def _clear_selected_case(self) -> None:
        self.selected_case_id = None
        self.selected_case_closed = False
        self.triage_refresh_pending = False
        self.triage_retry_loading = False
        self._reset_triage_form()
        self.details.configure(
            text=self.master.localization.t(
                "emergency_select_case_admin_details"
            )
        )
        self._set_triage_form_state(False)
        self._set_retry_triage_state(False)

    def _save_triage(self) -> None:
        if self.triage_saving:
            return
        case_id = self._require_selected_case()
        if case_id is None:
            return
        if self.selected_case_closed:
            self._show_feedback(
                self.master.localization.t(
                    "emergency_triage_closed_case"
                )
            )
            return
        reason = self.triage_reason.get("1.0", "end").strip()
        if not reason:
            self._show_feedback(
                self.master.localization.t(
                    "emergency_triage_reason_missing"
                )
            )
            return
        category_label = self.triage_category_menu.get()
        category = self._triage_category_for_label(category_label)
        if category is None:
            self._show_feedback(
                self.master.localization.t(
                    "emergency_invalid_triage_category"
                )
            )
            return

        self.triage_saving = True
        self._set_triage_form_state(False)
        save_confirmed = False
        try:
            self.service.update_triage(
                case_id,
                category,
                self.session.session_token,
                reason,
            )
            save_confirmed = True
            self.triage_reason.delete("1.0", "end")
            if not self._load_triage_history(case_id):
                self.triage_refresh_pending = True
                self._set_retry_triage_state(True)
                self._show_feedback(
                    self.master.localization.t(
                        "emergency_triage_saved_history_refresh_failed"
                    )
                )
                return
            self.triage_refresh_pending = False
            self._set_retry_triage_state(False)
        except PermissionError:
            self._show_feedback(
                self.master.localization.t(
                    "emergency_triage_access_unavailable"
                )
            )
            return
        except ValueError as error:
            self._show_feedback(self._error_message(error))
            return
        except (PersistenceError, sqlite3.Error):
            _LOGGER.exception("Emergency triage update could not be saved.")
            self._show_feedback(
                self.master.localization.t(
                    "emergency_triage_save_failed"
                )
            )
            return
        except Exception:
            _LOGGER.exception("Unexpected emergency triage save failure.")
            if not save_confirmed:
                self.triage_refresh_pending = True
                self._set_retry_triage_state(True)
                self._show_feedback(
                    self.master.localization.t(
                        "emergency_triage_result_unconfirmed"
                    )
                )
            else:
                self._show_feedback(
                    self.master.localization.t(
                        "emergency_triage_saved_display_failed"
                    )
                )
            return
        else:
            self._show_feedback(
                self.master.localization.t("emergency_triage_saved")
            )
        finally:
            self.triage_saving = False
            self._set_triage_form_state(
                self.selected_case_id == case_id
                and not self.selected_case_closed
                and not self.triage_refresh_pending
                and not self.triage_retry_loading
            )

    def _save_outcome(self) -> None:
        if self.outcome_saving:
            return
        case_id = self._require_selected_case()
        if case_id is None:
            return
        code = self._outcome_code_for_label(self.outcome_code.get().strip())
        explanation = self.outcome_explanation.get("1.0", "end").strip()
        if code == "Other" and not explanation:
            self._show_feedback(
                self.master.localization.t(
                    "emergency_other_outcome_explanation_required"
                )
            )
            return
        self.outcome_saving = True
        self._set_clinical_state(False)
        saved = False
        try:
            self.service.update_outcome(
                case_id,
                code,
                self.session.session_token,
                outcome_explanation=explanation or None,
                change_reason=self.outcome_reason.get().strip() or None,
            )
            saved = True
            self._load_clinical_history(case_id)
        except PermissionError:
            self._clear_clinical_data()
            self._show_feedback(
                self.master.localization.t(
                    "emergency_clinical_outcome_access_unavailable"
                )
            )
        except ValueError as error:
            self._show_feedback(self._error_message(error))
        except (PersistenceError, sqlite3.Error):
            _LOGGER.exception("Emergency outcome could not be saved.")
            self._show_feedback(
                self.master.localization.t(
                    "emergency_outcome_save_failed"
                )
            )
        except Exception:
            _LOGGER.exception("Unexpected emergency outcome save failure.")
            self._show_feedback(
                self.master.localization.t(
                    "emergency_outcome_result_unconfirmed"
                )
            )
        else:
            if saved:
                self.outcome_explanation.delete("1.0", "end")
                self.outcome_reason.delete(0, "end")
                self._show_feedback(
                    self.master.localization.t(
                        "emergency_outcome_saved"
                    )
                )
        finally:
            self.outcome_saving = False
            self._set_clinical_state(
                self.selected_case_id == case_id and not self.selected_case_closed
            )

    def _confirm(self, prompt: str) -> bool:
        token = self.master.localization.t("emergency_confirmation_token")
        instructions = self.master.localization.t(
            "emergency_confirmation_instruction",
            token=token,
        )
        dialog = ctk.CTkInputDialog(
            text=f"{prompt}\n{instructions}",
            title=self.master.localization.t("emergency_confirm_title"),
        )
        return (
            dialog.get_input().strip().casefold()
            == token.casefold()
        )

    def _close_case(self) -> None:
        if self.closure_saving:
            return
        case_id = self._require_selected_case()
        if case_id is None:
            return
        summary = self.closure_summary.get("1.0", "end").strip()
        if not summary:
            self._show_feedback(
                self.master.localization.t(
                    "emergency_closure_summary_required"
                )
            )
            return
        if self.selected_case_closed:
            self._show_feedback(
                self.master.localization.t(
                    "emergency_case_already_closed"
                )
            )
            return
        if not self._confirm(
            self.master.localization.t(
                "emergency_close_confirmation"
            )
        ):
            return
        self.closure_saving = True
        self._set_clinical_state(False)
        try:
            case = self.service.close_case(
                case_id,
                self.session.session_token,
                summary,
            )
            if case is None:
                self._show_feedback(
                    self.master.localization.t(
                        "emergency_case_unavailable"
                    )
                )
                return
            self._show_feedback(
                self.master.localization.t("emergency_case_closed")
            )
            self.refresh()
            self._select(case.emergency_case_id)
        except PermissionError:
            self._clear_clinical_data()
            self._show_feedback(
                self.master.localization.t(
                    "emergency_case_closure_access_unavailable"
                )
            )
        except ValueError as error:
            self._show_feedback(self._error_message(error))
        except (PersistenceError, sqlite3.Error):
            _LOGGER.exception("Emergency case could not be closed.")
            self._show_feedback(
                self.master.localization.t(
                    "emergency_case_close_failed"
                )
            )
        except Exception:
            _LOGGER.exception("Unexpected emergency case closure failure.")
            self._show_feedback(
                self.master.localization.t(
                    "emergency_case_closure_unconfirmed"
                )
            )
        finally:
            self.closure_saving = False
            self._set_clinical_state(False)

    def _reopen_case(self) -> None:
        if self.reopen_saving:
            return
        case_id = self._require_selected_case()
        if case_id is None:
            return
        reason = self.reopen_reason.get("1.0", "end").strip()
        if not reason:
            self._show_feedback(
                self.master.localization.t(
                    "emergency_reopen_reason_required"
                )
            )
            return
        if not self.selected_case_closed:
            self._show_feedback(
                self.master.localization.t(
                    "emergency_only_closed_case_reopen"
                )
            )
            return
        if not self._confirm(
            self.master.localization.t(
                "emergency_reopen_confirmation"
            )
        ):
            return
        self.reopen_saving = True
        self._set_reopen_state(False)
        try:
            case = self.service.reopen_case(
                case_id,
                self.session.session_token,
                reason,
            )
            if case is None:
                self._show_feedback(
                    self.master.localization.t(
                        "emergency_case_unavailable"
                    )
                )
                return
            self._show_feedback(
                self.master.localization.t("emergency_case_reopened")
            )
            self.refresh()
            self._select(case.emergency_case_id)
        except PermissionError:
            self._clear_clinical_data()
            self._show_feedback(
                self.master.localization.t(
                    "emergency_case_reopening_access_unavailable"
                )
            )
        except ValueError as error:
            self._show_feedback(self._error_message(error))
        except (PersistenceError, sqlite3.Error):
            _LOGGER.exception("Emergency case could not be reopened.")
            self._show_feedback(
                self.master.localization.t(
                    "emergency_case_reopen_failed"
                )
            )
        except Exception:
            _LOGGER.exception("Unexpected emergency case reopening failure.")
            self._show_feedback(
                self.master.localization.t(
                    "emergency_case_reopen_unconfirmed"
                )
            )
        finally:
            self.reopen_saving = False
            self._set_reopen_state(False)

    def _format_triage_category(self, category: str | None) -> str:
        if category is None:
            return self.master.localization.t("emergency_not_available")
        return self._triage_category_label(category)

    def _format_triage_origin(self, origin: str) -> str:
        if origin == "migration_baseline":
            return self.master.localization.t(
                "emergency_migration_baseline"
            )
        return self.master.localization.t("emergency_application_event")

    def _format_triage_record(self, record: EmergencyTriageView) -> str:
        localization = self.master.localization
        previous = self._format_triage_category(
            record.previous_triage_category
        )
        new = self._format_triage_category(record.new_triage_category)
        unavailable = localization.t("emergency_not_available")
        reason = record.change_reason or unavailable
        event_at = record.event_at or unavailable
        return localization.t(
            "emergency_triage_history_record",
            sequence=record.sequence_no,
            previous=previous,
            new=new,
            reason=reason,
            event_time=event_at,
            origin=self._format_triage_origin(record.record_origin),
        )

    def _triage_category_label(self, category: str) -> str:
        key = self.TRIAGE_CATEGORY_KEYS.get(category)
        if key is None:
            return self.master.localization.t("emergency_not_available")
        return self.master.localization.t(key)

    def _triage_category_for_label(self, label: str) -> str | None:
        for category, english_label in self.TRIAGE_CATEGORY_LABELS.items():
            if label in {english_label, self._triage_category_label(category)}:
                return category
        return None

    def _outcome_label(self, outcome: str) -> str:
        key = self.OUTCOME_LABEL_KEYS.get(outcome)
        if key is None:
            return self.master.localization.t("emergency_not_available")
        return self.master.localization.t(key)

    def _outcome_code_for_label(self, label: str) -> str:
        for code in self.OUTCOME_LABEL_KEYS:
            if label in {code, self._outcome_label(code)}:
                return code
        return label

    def _status_label(self, status: str | None) -> str:
        keys = {
            "Open": "emergency_status_open",
            "In Treatment": "emergency_status_in_treatment",
            "Closed": "emergency_status_closed",
        }
        key = keys.get(status)
        if key is None:
            return self.master.localization.t("emergency_status_unknown")
        return self.master.localization.t(key)

    def _status_filter_value(self, value: str) -> str | None:
        if not value:
            return None
        keys = {
            "Open": "emergency_status_open",
            "In Treatment": "emergency_status_in_treatment",
            "Closed": "emergency_status_closed",
        }
        for status, key in keys.items():
            if value == self.master.localization.t(key):
                return status
        return value

    def _transition_label(self, transition: str) -> str:
        keys = {
            "status_changed": "emergency_transition_status_changed",
            "reopened": "emergency_transition_reopened",
        }
        key = keys.get(transition, "emergency_transition_unknown")
        return self.master.localization.t(key)

    def _error_message(self, error: Exception) -> str:
        localization = self.master.localization
        message = str(error)
        if isinstance(error, PermissionError):
            permission_errors = {
                "An active doctor profile is required.": (
                    "emergency_active_doctor_profile_required"
                ),
                "Doctors may search only their own assigned cases.": (
                    "emergency_doctor_case_scope"
                ),
                "Only an Admin may reopen an emergency case.": (
                    "emergency_admin_reopen_permission_denied"
                ),
            }
            key = permission_errors.get(
                message,
                "emergency_permission_denied",
            )
            return localization.t(key)

        known_errors = {
            "The selected patient does not exist.": (
                "emergency_patient_not_found"
            ),
            "Intake notes cannot be updated after the case is closed.": (
                "emergency_notes_case_closed"
            ),
            "Triage can only be updated while the case is open.": (
                "emergency_triage_case_not_open"
            ),
            "The new triage category matches the current category.": (
                "emergency_triage_unchanged"
            ),
            "Unsupported emergency outcome code.": (
                "emergency_invalid_outcome"
            ),
            "Other outcomes require an explanation.": (
                "emergency_other_outcome_explanation_required"
            ),
            "Outcome cannot be updated for a closed case.": (
                "emergency_outcome_case_closed"
            ),
            "Only an open In Treatment case can be closed.": (
                "emergency_case_not_ready_to_close"
            ),
            "Only a closed emergency case can be reopened.": (
                "emergency_only_closed_case_reopen"
            ),
            "A responsible doctor is required to reopen a case.": (
                "emergency_reopen_requires_doctor"
            ),
            "case_number must not be empty.": (
                "emergency_case_number_required"
            ),
            "arrival_date must use YYYY-MM-DD.": (
                "emergency_invalid_arrival_date"
            ),
            "The selected doctor is not active.": (
                "emergency_selected_doctor_inactive"
            ),
            "The selected doctor's account is not active.": (
                "emergency_doctor_account_inactive"
            ),
            "triage_category must be one of RED, ORANGE, YELLOW, GREEN, or BLUE.": (
                "emergency_invalid_triage_category"
            ),
            "A non-empty change reason is required.": (
                "emergency_change_reason_required"
            ),
            "ID fields must contain a positive integer.": (
                "emergency_positive_integer"
            ),
            "Patient ID is required.": (
                "emergency_patient_id_required"
            ),
        }
        key = known_errors.get(message)
        if key is not None:
            if key == "emergency_positive_integer":
                return localization.t(
                    key,
                    field=localization.t("emergency_id_field"),
                )
            return localization.t(key)

        if message.endswith(" must be a positive integer."):
            field_name = message.removesuffix(
                " must be a positive integer."
            )
            fields = {
                "patient_id": "emergency_patient_id",
                "assigned_doctor_id": "emergency_doctor_id",
                "emergency_case_id": "emergency_case_id",
            }
            field_key = fields.get(field_name, "emergency_id_field")
            return localization.t(
                "emergency_positive_integer",
                field=localization.t(field_key),
            )
        return localization.t("emergency_operation_failed")

    def _create_case(self) -> None:
        try:
            patient_id = self._optional_integer(self.new_patient_id.get())
            doctor_id = self._selected_doctor_id()
            reason = self.change_reason.get().strip()
            case = self.service.create_case(
                self.session.session_token,
                patient_id=patient_id,
                intake_notes=self.intake_notes.get("1.0", "end").strip(),
                assigned_doctor_id=doctor_id,
                assignment_reason=reason if doctor_id is not None else None,
            )
        except (ValueError, PermissionError, PersistenceError, sqlite3.Error) as error:
            self._show_error(error)
            return
        self.selected_case_id = case.emergency_case_id
        self.offset = 0
        self.intake_notes.delete("1.0", "end")
        self._show_feedback(
            self.master.localization.t(
                "emergency_case_created",
                case_number=case.case_number,
            )
        )
        self.refresh()
        self._select(case.emergency_case_id)

    def _link_patient(self) -> None:
        try:
            patient_id = self._required_integer(self.patient_id.get(), "Patient ID")
        except ValueError as error:
            self._show_feedback(self._error_message(error))
            return
        case_id = self._require_selected_case()
        reason = self.change_reason.get().strip()
        if case_id is None:
            return
        try:
            case = self.service.link_patient(
                case_id,
                patient_id,
                self.session.session_token,
                reason,
            )
        except (ValueError, PermissionError, PersistenceError, sqlite3.Error) as error:
            self._show_error(error)
            return
        self._finish_write(
            case,
            self.master.localization.t("emergency_patient_linked"),
        )

    def _assign_doctor(self) -> None:
        case_id = self._require_selected_case()
        doctor_id = self._selected_doctor_id()
        reason = self.change_reason.get().strip()
        if case_id is None:
            return
        if doctor_id is None:
            self._show_feedback(
                self.master.localization.t(
                    "emergency_select_active_doctor"
                )
            )
            return
        try:
            case = self.service.assign_doctor(
                case_id,
                doctor_id,
                self.session.session_token,
                reason,
            )
        except (ValueError, PermissionError, PersistenceError, sqlite3.Error) as error:
            self._show_error(error)
            return
        self._finish_write(
            case,
            self.master.localization.t(
                "emergency_doctor_assignment_saved"
            ),
        )

    def _update_notes(self) -> None:
        case_id = self._require_selected_case()
        reason = self.change_reason.get().strip()
        if case_id is None:
            return
        try:
            case = self.service.update_intake_notes(
                case_id,
                self.intake_notes.get("1.0", "end").strip(),
                self.session.session_token,
                reason,
            )
        except (ValueError, PermissionError, PersistenceError, sqlite3.Error) as error:
            self._show_error(error)
            return
        self._finish_write(
            case,
            self.master.localization.t("emergency_intake_notes_updated"),
        )

    def _finish_write(self, case, message: str) -> None:
        if case is None:
            self._show_feedback(
                self.master.localization.t("emergency_case_not_found")
            )
            return
        self._show_feedback(message)
        self.refresh()
        self._select(case.emergency_case_id)

    def reset_search(self) -> None:
        self.offset = 0
        self.refresh()

    def _previous_page(self) -> None:
        self.offset = max(0, self.offset - self.PAGE_SIZE)
        self.refresh()

    def _next_page(self) -> None:
        if self.offset + self.PAGE_SIZE < self.total_count:
            self.offset += self.PAGE_SIZE
            self.refresh()

    def _require_selected_case(self) -> int | None:
        if self.selected_case_id is None:
            self._show_feedback(
                self.master.localization.t("emergency_select_case_first")
            )
            return None
        return self.selected_case_id

    def _selected_doctor_id(self) -> int | None:
        return self.doctor_ids_by_label.get(self.doctor_choice.get())

    @staticmethod
    def _optional_integer(value: str) -> int | None:
        cleaned = value.strip()
        if not cleaned:
            return None
        try:
            result = int(cleaned)
        except ValueError as error:
            raise ValueError("ID fields must contain a positive integer.") from error
        if result <= 0:
            raise ValueError("ID fields must contain a positive integer.")
        return result

    def _required_integer(self, value: str, label: str) -> int:
        result = self._optional_integer(value)
        if result is None:
            raise ValueError(f"{label} is required.")
        return result

    def _entry(self, master, placeholder: str) -> ctk.CTkEntry:
        return ctk.CTkEntry(
            master,
            placeholder_text=placeholder,
            height=34,
            justify=self._justify,
        )

    def _show_error(self, error: Exception) -> None:
        if isinstance(error, (PersistenceError, sqlite3.Error)):
            _LOGGER.error(
                "Emergency intake operation failed.",
                exc_info=(type(error), error, error.__traceback__),
            )
            self._show_feedback(
                self.master.localization.t(
                    "emergency_operation_failed"
                )
            )
        else:
            self._show_feedback(self._error_message(error))

    def _show_feedback(self, message: str) -> None:
        self.feedback.configure(text=message)
