"""Service-backed appointment schedule and management screen."""

from collections.abc import Callable
from datetime import datetime
import logging
import sqlite3

import customtkinter as ctk

from models import Appointment, UserRole
from services.appointment_service import AppointmentService
from services.session import AuthenticatedSession
from repositories.exceptions import PersistenceError
from ui.styles import (
    FONT_FAMILY,
    FONT_SIZES,
    THEME_COLORS,
    font,
    style_button,
    style_entry,
    style_panel,
)


_LOGGER = logging.getLogger(__name__)
_FONT = FONT_FAMILY
_STATUS_KEYS = {
    "Scheduled": "appointments_status_scheduled",
    "Confirmed": "appointments_status_confirmed",
    "Checked In": "appointments_status_checked_in",
    "In Progress": "appointments_status_in_progress",
    "Completed": "appointments_status_completed",
    "Cancelled": "appointments_status_cancelled",
    "No Show": "appointments_status_no_show",
}
class AppointmentScreen(ctk.CTkFrame):
    PAGE_SIZE = 25

    def __init__(
        self,
        master: ctk.CTk,
        session: AuthenticatedSession,
        service: AppointmentService,
        on_back: Callable[[], None],
    ) -> None:
        super().__init__(master, fg_color=THEME_COLORS["background"])
        self.session = session
        self.service = service
        self.on_back = on_back
        self.offset = 0
        self.total_count = 0
        self.selected_id: int | None = None
        self._rtl = self.master.localization.is_rtl
        self._anchor = "e" if self._rtl else "w"
        self._justify = "right" if self._rtl else "left"
        self._relayout_after_id: str | None = None
        self._build()
        self.after(
            50,
            lambda: self.refresh() if self.winfo_exists() else None,
        )

    def _build(self) -> None:
        header = ctk.CTkFrame(self, fg_color=THEME_COLORS["background"])
        header.pack(fill="x", padx=28, pady=(20, 10))
        back_button = ctk.CTkButton(
            header,
            text=self.master.localization.t("back_to_dashboard"),
            width=150,
            command=self.on_back,
        )
        back_button.pack(side="right" if self._rtl else "left")
        style_button(back_button, primary=False)
        ctk.CTkLabel(
            header,
            text=(
                self.master.localization.t("appointments_schedule_title")
                if self.session.role is UserRole.DOCTOR
                else self.master.localization.t("appointments_title")
            ),
            text_color=THEME_COLORS["text"],
            font=font(24, weight="bold"),
            anchor=self._anchor,
        ).pack(side="left" if self._rtl else "right")

        content = ctk.CTkFrame(self, fg_color=THEME_COLORS["background"])
        content.pack(fill="x", expand=False, padx=28, pady=(0, 24))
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
        self._appointment_content = content
        self._appointment_panels = (listing, editor)
        content.bind("<Configure>", self._schedule_relayout_panels, add="+")
        content.after_idle(self._relayout_panels)

        filters = ctk.CTkFrame(listing, fg_color="transparent")
        filters.pack(fill="x", padx=12, pady=12)
        self.patient_filter = self._entry(
            filters,
            self.master.localization.t("appointments_patient_id"),
        )
        self.patient_filter.pack(fill="x", pady=3)
        if self.session.role is not UserRole.DOCTOR:
            self.doctor_filter = self._entry(
                filters,
                self.master.localization.t("appointments_doctor_id"),
            )
            self.doctor_filter.pack(fill="x", pady=3)
        else:
            self.doctor_filter = None
        self.start_filter = self._entry(
            filters,
            self.master.localization.t("appointments_from_datetime"),
        )
        self.start_filter.pack(fill="x", pady=3)
        self.end_filter = self._entry(
            filters,
            self.master.localization.t("appointments_to_datetime"),
        )
        self.end_filter.pack(fill="x", pady=3)
        self.status_filter = self._entry(
            filters,
            self.master.localization.t("appointments_status_filter"),
        )
        self.status_filter.pack(fill="x", pady=3)
        ctk.CTkButton(
            filters,
            text=self.master.localization.t("appointments_search"),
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
            text=self.master.localization.t("appointments_previous"),
            width=90,
            command=self._previous_page,
        )
        self.previous_button.pack(side="right" if self._rtl else "left")
        self.page_label = ctk.CTkLabel(
            pagination,
            text=self.master.localization.t(
                "appointments_page_range",
                first=0,
                last=0,
                total=0,
            ),
        )
        self.page_label.pack(side="left", expand=True)
        self.next_button = ctk.CTkButton(
            pagination,
            text=self.master.localization.t("appointments_next"),
            width=90,
            command=self._next_page,
        )
        self.next_button.pack(side="left" if self._rtl else "right")

        ctk.CTkLabel(
            editor,
            text=self.master.localization.t("appointments_details"),
            font=font(FONT_SIZES["heading"], weight="bold"),
            anchor=self._anchor,
        ).pack(anchor=self._anchor, padx=16, pady=(16, 8))
        self.form = ctk.CTkFrame(editor, fg_color="transparent")
        self.form.pack(fill="x", padx=16)
        self.patient_id = self._entry(
            self.form,
            self.master.localization.t("appointments_patient_id"),
        )
        self.patient_id.pack(fill="x", pady=4)
        self.doctor_id = self._entry(
            self.form,
            self.master.localization.t("appointments_doctor_id"),
        )
        self.doctor_id.pack(fill="x", pady=4)
        self.scheduled_start = self._entry(
            self.form,
            self.master.localization.t("appointments_start_datetime"),
        )
        self.scheduled_start.pack(fill="x", pady=4)
        self.duration = self._entry(
            self.form,
            self.master.localization.t("appointments_duration"),
        )
        self.duration.insert(0, str(self.service.default_duration_minutes))
        self.duration.pack(fill="x", pady=4)
        self.cancellation_reason = self._entry(
            self.form,
            self.master.localization.t(
                "appointments_cancellation_reason",
                status=self._status_label("Cancelled"),
            ),
        )
        self.cancellation_reason.pack(fill="x", pady=4)
        self.message = ctk.CTkLabel(
            editor,
            text="",
            wraplength=340,
            justify=self._justify,
            anchor=self._anchor,
            text_color=THEME_COLORS["error"],
            font=font(FONT_SIZES["caption"]),
        )
        self.message.pack(fill="x", padx=16, pady=(8, 4))

        self.save_button: ctk.CTkButton | None = None
        self.status_menu: ctk.CTkOptionMenu | None = None
        self.status_button: ctk.CTkButton | None = None
        self.status_menu = ctk.CTkOptionMenu(
            self.form,
            values=[
                self.master.localization.t("appointments_select_status")
            ],
            height=36,
            anchor=self._anchor,
            font=font(FONT_SIZES["caption"]),
        )
        self.status_menu.pack(fill="x", pady=(10, 4))
        self.status_button = ctk.CTkButton(
            self.form,
            text=self.master.localization.t(
                "appointments_apply_status"
            ),
            command=self.update_status,
        )
        self.status_button.pack(fill="x", pady=4)
        if self.session.role is UserRole.DOCTOR:
            for entry in (
                self.patient_id,
                self.doctor_id,
                self.scheduled_start,
                self.duration,
                self.cancellation_reason,
            ):
                entry.configure(state="disabled")
        else:
            self.save_button = ctk.CTkButton(
                self.form,
                text=self.master.localization.t(
                    "appointments_create"
                ),
                command=self.save,
            )
            self.save_button.pack(fill="x", pady=(8, 4))

    def _schedule_relayout_panels(self, _event: object | None = None) -> None:
        if self._relayout_after_id is not None:
            self.after_cancel(self._relayout_after_id)
        self._relayout_after_id = self.after(50, self._run_relayout_panels)

    def _run_relayout_panels(self) -> None:
        self._relayout_after_id = None
        if self.winfo_exists():
            self._relayout_panels()

    def _relayout_panels(self) -> None:
        width = self._appointment_content.winfo_width()
        if width <= 1:
            return
        listing, editor = self._appointment_panels
        if width < 900:
            listing.grid_configure(row=0, column=0, padx=0, pady=(0, 10))
            editor.grid_configure(row=1, column=0, padx=0, pady=0)
            self._appointment_content.grid_columnconfigure(0, weight=1)
            self._appointment_content.grid_columnconfigure(1, weight=0)
        else:
            listing_column = 1 if self._rtl else 0
            editor_column = 0 if self._rtl else 1
            listing.grid_configure(
                row=0,
                column=listing_column,
                padx=(8, 0) if self._rtl else (0, 8),
                pady=0,
            )
            editor.grid_configure(
                row=0,
                column=editor_column,
                padx=(0, 8) if self._rtl else (8, 0),
                pady=0,
            )
            self._appointment_content.grid_columnconfigure(
                listing_column,
                weight=3,
            )
            self._appointment_content.grid_columnconfigure(
                editor_column,
                weight=2,
            )

    def _entry(
        self,
        master: ctk.CTkBaseClass,
        placeholder: str,
    ) -> ctk.CTkEntry:
        entry = ctk.CTkEntry(
            master,
            height=36,
            placeholder_text=placeholder,
            justify=self._justify,
            font=font(FONT_SIZES["caption"]),
        )
        style_entry(entry)
        return entry

    @staticmethod
    def _set_entry(entry: ctk.CTkEntry, value: str) -> None:
        disabled = str(entry.cget("state")) == "disabled"
        if disabled:
            entry.configure(state="normal")
        entry.delete(0, "end")
        entry.insert(0, value)
        if disabled:
            entry.configure(state="disabled")

    def reset_search(self) -> None:
        self.offset = 0
        self.refresh()

    def refresh(self) -> None:
        try:
            page = self.service.search(
                self.session.session_token,
                patient_id=self._optional_id(
                    self.patient_filter.get(),
                    "patient_id",
                ),
                doctor_id=(
                    self._optional_id(
                        self.doctor_filter.get(),
                        "doctor_id",
                    )
                    if self.doctor_filter is not None
                    else None
                ),
                start_from=self.start_filter.get().strip() or None,
                start_to=self.end_filter.get().strip() or None,
                status=self._internal_status(
                    self.status_filter.get().strip()
                )
                or None,
                limit=self.PAGE_SIZE,
                offset=self.offset,
            )
        except (ValueError, PermissionError) as error:
            self._show_message(self._error_message(error), error=True)
            return
        except (PersistenceError, sqlite3.Error):
            _LOGGER.exception("Appointment search failed.")
            self._show_message(
                self.master.localization.t("appointments_load_failed"),
                error=True,
            )
            return

        for child in self.list_frame.winfo_children():
            child.destroy()
        self.total_count = page.total_count
        self._update_pagination()
        for appointment in page.items:
            ctk.CTkButton(
                self.list_frame,
                text=(
                    f"#{appointment.appointment_id}  ·  "
                    f"{self.master.localization.t('appointments_patient_short')} "
                    f"{appointment.patient_id}  ·  "
                    f"{self.master.localization.t('appointments_doctor_short')} "
                    f"{appointment.doctor_id}\n"
                    f"{appointment.scheduled_start} – {appointment.scheduled_end}"
                    f"  ·  {self._status_label(appointment.status)}"
                ),
                anchor=self._anchor,
                justify=self._justify,
                height=58,
                fg_color="transparent",
                border_width=1,
                text_color=("gray10", "gray90"),
                command=lambda selected=appointment: self.select(selected),
            ).pack(fill="x", padx=4, pady=3)
        if not page.items:
            ctk.CTkLabel(
                self.list_frame,
                text=self.master.localization.t("appointments_no_results"),
                text_color=THEME_COLORS["muted"],
                anchor=self._anchor,
                justify=self._justify,
            ).pack(fill="x", padx=8, pady=12)

    def select(self, appointment: Appointment) -> None:
        self.selected_id = appointment.appointment_id
        self._set_entry(self.patient_id, str(appointment.patient_id))
        self._set_entry(self.doctor_id, str(appointment.doctor_id))
        self._set_entry(self.scheduled_start, appointment.scheduled_start)
        start = datetime.fromisoformat(
            appointment.scheduled_start.replace("Z", "+00:00")
        )
        end = datetime.fromisoformat(
            appointment.scheduled_end.replace("Z", "+00:00")
        )
        duration_minutes = int((end - start).total_seconds() // 60)
        self._set_entry(self.duration, str(duration_minutes))
        self._load_available_transitions()
        if self.save_button is not None:
            self.save_button.configure(
                text=self.master.localization.t(
                    "appointments_reschedule"
                )
            )
        self._show_message(
            self.master.localization.t(
                "appointments_selected",
                appointment_id=appointment.appointment_id,
            )
        )

    def save(self) -> None:
        is_reschedule = self.selected_id is not None
        try:
            patient_id = self._positive_id(
                self.patient_id.get(),
                "patient_id",
            )
            doctor_id = self._positive_id(
                self.doctor_id.get(),
                "doctor_id",
            )
            duration = self._positive_id(
                self.duration.get(),
                "duration",
            )
            if self.selected_id is None:
                self.service.create(
                    self.session.session_token,
                    patient_id,
                    doctor_id,
                    self.scheduled_start.get(),
                    duration_minutes=duration,
                )
                success = self.master.localization.t(
                    "appointments_created"
                )
            else:
                appointment = self.service.reschedule(
                    self.session.session_token,
                    self.selected_id,
                    self.scheduled_start.get(),
                    duration_minutes=duration,
                )
                if appointment is None:
                    self._show_message(
                        self.master.localization.t(
                            "appointments_not_found"
                        ),
                        error=True,
                    )
                    self.refresh()
                    return
                success = self.master.localization.t(
                    "appointments_rescheduled"
                )
        except (ValueError, PermissionError) as error:
            self._show_message(self._error_message(error), error=True)
            return
        except (PersistenceError, sqlite3.Error):
            _LOGGER.exception("Appointment save failed.")
            self._show_message(
                self.master.localization.t("appointments_save_failed"),
                error=True,
            )
            return
        if not is_reschedule:
            self._clear_selection()
        self._show_message(success)
        self.refresh()

    def update_status(self) -> None:
        if self.selected_id is None or self.status_menu is None:
            self._show_message(
                self.master.localization.t("appointments_select_first"),
                error=True,
            )
            return
        next_status = self._internal_status(self.status_menu.get())
        if next_status not in self.service.STATUSES:
            self._show_message(
                self.master.localization.t(
                    "appointments_select_transition"
                ),
                error=True,
            )
            return
        try:
            if next_status == "Cancelled":
                appointment = self.service.cancel(
                    self.session.session_token,
                    self.selected_id,
                    self.cancellation_reason.get(),
                )
            else:
                appointment = self.service.update_status(
                    self.session.session_token,
                    self.selected_id,
                    next_status,
                )
            if appointment is None:
                self._show_message(
                    self.master.localization.t(
                        "appointments_not_found"
                    ),
                    error=True,
                )
                self.refresh()
                return
        except (ValueError, PermissionError) as error:
            self._show_message(self._error_message(error), error=True)
            return
        except (PersistenceError, sqlite3.Error):
            _LOGGER.exception("Appointment status transition failed.")
            self._show_message(
                self.master.localization.t(
                    "appointments_transition_failed"
                ),
                error=True,
            )
            return
        self._clear_selection()
        self._show_message(
            self.master.localization.t(
                "appointments_status_changed",
                status=self._status_label(appointment.status),
            )
        )
        self.refresh()

    def _previous_page(self) -> None:
        self.offset = max(0, self.offset - self.PAGE_SIZE)
        self.refresh()

    def _next_page(self) -> None:
        if self.offset + self.PAGE_SIZE < self.total_count:
            self.offset += self.PAGE_SIZE
            self.refresh()

    def _update_pagination(self) -> None:
        first = self.offset + 1 if self.total_count else 0
        last = min(self.offset + self.PAGE_SIZE, self.total_count)
        self.page_label.configure(
            text=self.master.localization.t(
                "appointments_page_range",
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

    def _show_message(self, message: str, *, error: bool = False) -> None:
        self.message.configure(
            text=message,
            text_color=THEME_COLORS["error"] if error else THEME_COLORS["success"],
        )

    def _clear_selection(self) -> None:
        self.selected_id = None
        if self.save_button is not None:
            self.save_button.configure(
                text=self.master.localization.t("appointments_create")
            )
        if self.status_menu is not None:
            placeholder = self.master.localization.t(
                "appointments_select_status"
            )
            self.status_menu.configure(values=[placeholder], state="disabled")
            self.status_menu.set(placeholder)
        if self.status_button is not None:
            self.status_button.configure(state="disabled")

    def _load_available_transitions(self) -> None:
        if self.selected_id is None or self.status_menu is None:
            return
        try:
            transitions = self.service.available_transitions(
                self.session.session_token,
                self.selected_id,
            )
        except (ValueError, PermissionError) as error:
            self._show_message(self._error_message(error), error=True)
            transitions = ()
        except (PersistenceError, sqlite3.Error):
            _LOGGER.exception("Could not load appointment status transitions.")
            self._show_message(
                self.master.localization.t(
                    "appointments_transitions_load_failed"
                ),
                error=True,
            )
            transitions = ()
        values = tuple(
            self._status_label(status)
            for status in transitions
        ) or (
            self.master.localization.t(
                "appointments_no_transitions"
            ),
        )
        self.status_menu.configure(
            values=list(values),
            state="normal" if transitions else "disabled",
        )
        self.status_menu.set(values[0])
        if self.status_button is not None:
            self.status_button.configure(
                state="normal" if transitions else "disabled"
            )

    def _status_label(self, status: str) -> str:
        key = _STATUS_KEYS.get(status)
        return (
            self.master.localization.t(key)
            if key is not None
            else status
        )

    def _internal_status(self, display_status: str) -> str:
        for status in self.service.STATUSES:
            if display_status == status:
                return status
            translated_status = self._status_label(status)
            if translated_status != status and display_status == translated_status:
                return status
        return display_status

    def _error_message(self, error: ValueError | PermissionError) -> str:
        localization = self.master.localization
        message = str(error)
        if isinstance(error, PermissionError):
            return localization.t("appointments_permission_denied")

        for field_key in (
            "appointments_patient_id",
            "appointments_doctor_id",
            "appointments_duration",
        ):
            translated = localization.t(
                "appointments_positive_integer",
                field=localization.t(field_key),
            )
            if message == translated:
                return message

        exact_messages = {
            "start_from must be earlier than start_to.": "appointments_invalid_date_range",
            "The requested appointment duration is too large.": "appointments_duration_too_large",
            "A terminal appointment cannot be rescheduled; create a new appointment instead.": "appointments_terminal_reschedule",
            "cancellation_reason is required.": "appointments_cancellation_reason_required",
            "Use the cancellation workflow to cancel an appointment.": "appointments_cancel_workflow",
            "The selected patient does not exist.": "appointments_patient_not_found",
            "Appointments require an active patient.": "appointments_patient_inactive",
            "The selected doctor does not exist.": "appointments_doctor_not_found",
            "Appointments require an active doctor account.": "appointments_doctor_inactive",
            "The doctor already has an overlapping active appointment.": "appointments_overlap",
            "Appointment overlaps an active appointment for this doctor.": "appointments_overlap",
        }
        key = exact_messages.get(message)
        if key is not None:
            return localization.t(key)
        if "must be a valid ISO 8601 timestamp with a timezone." in message:
            field = message.split(" must be ", 1)[0]
            return localization.t(
                "appointments_invalid_datetime",
                field=self._field_label(field),
            )
        if "must include an explicit timezone." in message:
            field = message.split(" must include ", 1)[0]
            return localization.t(
                "appointments_timezone_required",
                field=self._field_label(field),
            )
        if message.endswith(" must not be empty."):
            field = message.split(" must not be empty.", 1)[0]
            return localization.t(
                "appointments_required_field",
                field=self._field_label(field),
            )
        if message.startswith("status must be one of:"):
            return localization.t("appointments_invalid_status")
        if message.startswith(
            "The current appointment status is not recognized:"
        ):
            return localization.t("appointments_unknown_status")
        return localization.t("appointments_invalid_request")

    def _field_label(self, field: str) -> str:
        field_keys = {
            "start_from": "appointments_from_datetime",
            "start_to": "appointments_to_datetime",
            "scheduled_start": "appointments_start_datetime",
            "status": "appointments_status_filter",
            "duration_minutes": "appointments_duration",
            "cancellation_reason": "appointments_cancellation_reason_label",
        }
        key = field_keys.get(field)
        return (
            self.master.localization.t(key)
            if key is not None
            else self.master.localization.t("appointments_field")
        )

    def _optional_id(self, value: str, field_key: str) -> int | None:
        return (
            self._positive_id(value, field_key)
            if value.strip()
            else None
        )

    def _positive_id(self, value: str, field_key: str) -> int:
        try:
            parsed = int(value.strip())
        except ValueError as error:
            raise ValueError(
                self.master.localization.t(
                    "appointments_positive_integer",
                    field=self.master.localization.t(field_key),
                )
            ) from error
        if parsed < 1:
            raise ValueError(
                self.master.localization.t(
                    "appointments_positive_integer",
                    field=self.master.localization.t(field_key),
                )
            )
        return parsed
