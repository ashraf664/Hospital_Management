"""Service-backed department, doctor, and patient directory screens."""

from collections.abc import Callable
import logging
import sqlite3

import customtkinter as ctk

from models import Department, Doctor, Patient, UserRole
from services.department_service import DepartmentService
from services.doctor_service import DoctorService
from services.patient_service import PatientService
from services import (
    AuthenticatedSession,
    PersistenceConflictError,
    PersistenceError,
)
from ui.styles import (
    COLORS,
    FONT_SIZES,
    THEME_COLORS,
    font,
    style_button,
    style_entry,
    style_panel,
)


_LOGGER = logging.getLogger(__name__)
class DirectoryScreen(ctk.CTkFrame):
    PAGE_SIZE = 25

    def __init__(
        self,
        master: ctk.CTk,
        title: str,
        on_back: Callable[[], None],
        *,
        back_label: str | None = None,
    ) -> None:
        super().__init__(master, fg_color=THEME_COLORS["background"])
        self.on_back = on_back
        self._rtl = bool(
            getattr(getattr(master, "localization", None), "is_rtl", False)
        )
        self._anchor = "e" if self._rtl else "w"
        self._justify = "right" if self._rtl else "left"
        self._relayout_after_id: str | None = None
        header = ctk.CTkFrame(self, fg_color=THEME_COLORS["background"])
        header.pack(fill="x", padx=32, pady=(24, 8))
        if back_label is None:
            back_label = self.master.localization.t(
                "directories_back_to_dashboard"
            )
        self.back_button = ctk.CTkButton(
            header,
            text=back_label,
            width=150,
            command=on_back,
        )
        self.back_button.pack(side="right" if self._rtl else "left")
        style_button(self.back_button, primary=False)
        ctk.CTkLabel(
            header,
            text=title,
            text_color=THEME_COLORS["text"],
            font=font(24, weight="bold"),
        ).pack(side="left" if self._rtl else "right")
        self.body = ctk.CTkScrollableFrame(
            self,
            fg_color=THEME_COLORS["background"],
            corner_radius=0,
        )
        self.body.pack(fill="both", expand=True, padx=32, pady=(8, 24))
        self.body.bind("<Configure>", self._schedule_relayout_panels, add="+")

    def _defer_initial_load(self, callback: Callable[[], None]) -> None:
        self.after(
            50,
            lambda: callback() if self.winfo_exists() else None,
        )

    def _schedule_relayout_panels(self, _event: object | None = None) -> None:
        if self._relayout_after_id is not None:
            self.after_cancel(self._relayout_after_id)
        self._relayout_after_id = self.after(50, self._run_relayout_panels)

    def _run_relayout_panels(self) -> None:
        self._relayout_after_id = None
        if self.winfo_exists():
            self._relayout_panels()

    def show_message(self, label: ctk.CTkLabel, message: str, *, error: bool) -> None:
        label.configure(
            text=message,
            text_color=THEME_COLORS["error"] if error else THEME_COLORS["success"],
        )

    @staticmethod
    def replace_list(frame: ctk.CTkScrollableFrame) -> None:
        for child in frame.winfo_children():
            child.destroy()

    def _panels(self) -> tuple[ctk.CTkFrame, ctk.CTkFrame]:
        panels = ctk.CTkFrame(self.body, fg_color="transparent")
        panels.pack(fill="x", expand=False)
        self._panels_container = panels
        panels.grid_columnconfigure(0, weight=3)
        panels.grid_columnconfigure(1, weight=2)
        panels.grid_rowconfigure(0, weight=1)
        left = ctk.CTkFrame(panels, corner_radius=14)
        style_panel(left)
        left.grid(row=0, column=0, padx=(0, 8), sticky="nsew")
        right = ctk.CTkScrollableFrame(
            panels,
            corner_radius=14,
            fg_color=THEME_COLORS["panel"],
        )
        style_panel(right)
        right.grid(row=0, column=1, padx=(8, 0), sticky="nsew")
        self._directory_panels = (left, right)
        return left, right

    def _relayout_panels(self, _event: object | None = None) -> None:
        if not hasattr(self, "_directory_panels"):
            return
        width = self.body.winfo_width()
        if width <= 1:
            return
        left, right = self._directory_panels
        compact = width < 900
        if compact:
            left.grid_configure(row=0, column=0, padx=0, pady=(0, 8))
            right.grid_configure(row=1, column=0, padx=0, pady=0)
            self._panels_container.grid_columnconfigure(0, weight=1)
            self._panels_container.grid_columnconfigure(1, weight=0)
        else:
            left.grid_configure(row=0, column=0, padx=(0, 8), pady=0)
            right.grid_configure(row=0, column=1, padx=(8, 0), pady=0)
            self._panels_container.grid_columnconfigure(0, weight=3)
            self._panels_container.grid_columnconfigure(1, weight=2)

    @staticmethod
    def _entry(master: ctk.CTkBaseClass, placeholder: str) -> ctk.CTkEntry:
        entry = ctk.CTkEntry(
            master,
            height=38,
            placeholder_text=placeholder,
            font=font(13),
        )
        style_entry(entry)
        return entry

    @staticmethod
    def _message(master: ctk.CTkBaseClass) -> ctk.CTkLabel:
        return ctk.CTkLabel(
            master,
            text="",
            wraplength=360,
            justify="left",
            text_color="#c2413b",
            font=font(12),
        )

    @staticmethod
    def _set_entry(entry: ctk.CTkEntry, value: str) -> None:
        was_disabled = str(entry.cget("state")) == "disabled"
        if was_disabled:
            entry.configure(state="normal")
        entry.delete(0, "end")
        entry.insert(0, value)
        if was_disabled:
            entry.configure(state="disabled")

    def _positive_int(self, value: str, field_name: str) -> int:
        field_keys = {
            "department ID": "directories_field_department_id",
            "user ID": "directories_field_user_id",
        }
        field_key = field_keys.get(field_name)
        field = (
            self.master.localization.t(field_key)
            if field_key is not None
            else field_name
        )
        message = self.master.localization.t(
            "directories_positive_integer",
            field=field,
        )
        try:
            parsed = int(value)
        except ValueError as error:
            raise ValueError(message) from error
        if parsed < 1:
            raise ValueError(message)
        return parsed

    def _create_pagination(self, parent: ctk.CTkFrame) -> None:
        self.offset = 0
        self.total_count = 0
        controls = ctk.CTkFrame(parent, fg_color="transparent")
        controls.pack(fill="x", padx=12, pady=(0, 10))
        self.previous_button = ctk.CTkButton(
            controls,
            text=self.master.localization.t("directories_previous"),
            width=100,
            command=self._previous_page,
        )
        self.previous_button.pack(side="left")
        self.page_label = ctk.CTkLabel(
            controls,
            text=self.master.localization.t("directories_zero_results"),
            text_color=THEME_COLORS["muted"],
        )
        self.page_label.pack(side="left", expand=True)
        self.next_button = ctk.CTkButton(
            controls,
            text=self.master.localization.t("directories_next"),
            width=100,
            command=self._next_page,
        )
        self.next_button.pack(side="right")
        self._update_pagination()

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

    def _update_pagination(self) -> None:
        first = self.offset + 1 if self.total_count else 0
        last = min(self.offset + self.PAGE_SIZE, self.total_count)
        self.page_label.configure(
            text=self.master.localization.t(
                "directories_page_range",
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


class DepartmentDirectoryScreen(DirectoryScreen):
    def __init__(
        self,
        master: ctk.CTk,
        session: AuthenticatedSession,
        service: DepartmentService,
        doctor_service: DoctorService,
        on_back: Callable[[], None],
    ) -> None:
        super().__init__(
            master,
            master.localization.t("departments_title"),
            on_back,
        )
        self.session = session
        self.service = service
        self.doctor_service = doctor_service
        self.selected_id: int | None = None
        self._build()
        self._defer_initial_load(self.refresh)

    def _build(self) -> None:
        left, right = self._panels()
        self.list_frame = ctk.CTkScrollableFrame(left, corner_radius=12)
        self.list_frame.pack(fill="both", expand=True, padx=12, pady=12)
        self._create_pagination(left)
        ctk.CTkLabel(
            right,
            text=self.master.localization.t("departments_details"),
            font=font(FONT_SIZES["heading"], weight="bold"),
            anchor=self._anchor,
            justify=self._justify,
        ).pack(anchor=self._anchor, padx=18, pady=(18, 8))
        self.search_entry = self._entry(
            left,
            self.master.localization.t("departments_exact_name"),
        )
        self.search_entry.configure(justify=self._justify)
        self.search_entry.pack(fill="x", padx=12, pady=(12, 4))
        ctk.CTkButton(
            left,
            text=self.master.localization.t("departments_search"),
            command=self.reset_search,
        ).pack(fill="x", padx=12, pady=(0, 4))
        self.name = self._entry(
            right,
            self.master.localization.t("departments_name"),
        )
        self.name.configure(justify=self._justify)
        self.name.pack(fill="x", padx=18, pady=6)
        self.description = self._entry(
            right,
            self.master.localization.t("departments_description"),
        )
        self.description.configure(justify=self._justify)
        self.description.pack(fill="x", padx=18, pady=6)
        ctk.CTkLabel(
            right,
            text=self.master.localization.t(
                "departments_associated_active_doctors"
            ),
            font=font(13, weight="bold"),
            anchor=self._anchor,
            justify=self._justify,
        ).pack(anchor=self._anchor, padx=18, pady=(10, 2))
        self.associated_doctors = self._message(right)
        self.associated_doctors.configure(
            anchor=self._anchor,
            justify=self._justify,
        )
        self.associated_doctors.pack(fill="x", padx=18, pady=(0, 6))
        self.message = self._message(right)
        self.message.configure(anchor=self._anchor, justify=self._justify)
        self.message.pack(fill="x", padx=18, pady=8)
        ctk.CTkButton(
            right,
            text=self.master.localization.t("departments_save"),
            command=self.save,
        ).pack(fill="x", padx=18, pady=5)
        self.toggle_button = ctk.CTkButton(
            right,
            text=self.master.localization.t("departments_deactivate_selected"),
            fg_color=("#b8433d", "#8e302b"),
            hover_color=("#9e3732", "#752722"),
            command=self.toggle_active,
        )
        self.toggle_button.pack(fill="x", padx=18, pady=5)
        ctk.CTkButton(
            right,
            text=self.master.localization.t("departments_clear_form"),
            fg_color="transparent",
            border_width=1,
            command=self.clear_form,
        ).pack(fill="x", padx=18, pady=(5, 16))

    def refresh(self) -> None:
        try:
            page = self.service.search(
                self.session.session_token,
                name=self.search_entry.get().strip() or None,
                limit=self.PAGE_SIZE,
                offset=self.offset,
            )
        except (ValueError, PermissionError) as error:
            self.show_message(
                self.message,
                self._error_message(error),
                error=True,
            )
            return
        except (PersistenceError, sqlite3.Error):
            _LOGGER.exception("Department search failed.")
            self.show_message(
                self.message,
                self.master.localization.t("departments_load_failed"),
                error=True,
            )
            return

        self.replace_list(self.list_frame)
        self.total_count = page.total_count
        self._update_pagination()
        ctk.CTkLabel(
            self.list_frame,
            text=self.master.localization.t(
                "departments_count",
                count=page.total_count,
            ),
            text_color=THEME_COLORS["muted"],
            anchor=self._anchor,
            justify=self._justify,
        ).pack(anchor=self._anchor, padx=8, pady=(4, 8))
        for department in page.items:
            state = self._department_status_label(department.is_active)
            ctk.CTkButton(
                self.list_frame,
                text=(
                    f"#{department.department_id}  ·  "
                    f"{department.name}  ·  {state}"
                ),
                anchor=self._anchor,
                justify=self._justify,
                fg_color="transparent",
                border_width=1,
                text_color=("gray10", "gray90"),
                command=lambda selected=department: self.select(selected),
            ).pack(fill="x", padx=4, pady=3)

    def select(self, department: Department) -> None:
        self.selected_id = department.department_id
        self._set_entry(self.name, department.name)
        self._set_entry(self.description, department.description)
        try:
            doctors = self.doctor_service.search(
                self.session.session_token,
                department_id=department.department_id,
                is_active=True,
                limit=200,
            )
        except (PersistenceError, sqlite3.Error):
            _LOGGER.exception("Associated department doctors could not be loaded.")
            self.show_message(
                self.associated_doctors,
                self.master.localization.t(
                    "departments_associated_doctors_load_failed"
                ),
                error=True,
            )
        else:
            names = [doctor.full_name for doctor in doctors.items]
            self.show_message(
                self.associated_doctors,
                (
                    ", ".join(names)
                    if names
                    else self.master.localization.t(
                        "departments_no_active_doctors"
                    )
                ),
                error=False,
            )
        self.toggle_button.configure(
            text=self.master.localization.t(
                "departments_deactivate_selected"
            )
            if department.is_active
            else self.master.localization.t(
                "departments_reactivate_selected"
            )
        )

    def save(self) -> None:
        try:
            if self.selected_id is None:
                self.service.create(
                    self.session.session_token,
                    self.name.get(),
                    self.description.get(),
                )
                message = self.master.localization.t(
                    "departments_created"
                )
            else:
                updated = self.service.update(
                    self.session.session_token,
                    self.selected_id,
                    self.name.get(),
                    self.description.get(),
                )
                if updated is None:
                    self.show_message(
                        self.message,
                        self.master.localization.t(
                            "departments_not_found"
                        ),
                        error=True,
                    )
                    self.refresh()
                    return
                message = self.master.localization.t(
                    "departments_updated"
                )
        except ValueError as error:
            self.show_message(
                self.message,
                self._error_message(error),
                error=True,
            )
            return
        except PermissionError as error:
            self.show_message(
                self.message,
                self._error_message(error),
                error=True,
            )
            return
        except PersistenceConflictError:
            self.show_message(
                self.message,
                self.master.localization.t(
                    "departments_duplicate_name"
                ),
                error=True,
            )
            return
        except (PersistenceError, sqlite3.Error):
            _LOGGER.exception("Department save failed.")
            self.show_message(
                self.message,
                self.master.localization.t("departments_save_failed"),
                error=True,
            )
            return
        self.show_message(self.message, message, error=False)
        self.refresh()

    def toggle_active(self) -> None:
        if self.selected_id is None:
            self.show_message(
                self.message,
                self.master.localization.t("departments_select_first"),
                error=True,
            )
            return
        try:
            department = self.service.find_by_id(
                self.session.session_token,
                self.selected_id,
            )
            if department is None:
                self.show_message(
                    self.message,
                    self.master.localization.t(
                        "departments_not_found"
                    ),
                    error=True,
                )
                self.refresh()
                return
            updated = self.service.set_active(
                self.session.session_token,
                self.selected_id,
                not department.is_active,
            )
            message = (
                self.master.localization.t("departments_reactivated")
                if department.is_active is False
                else self.master.localization.t("departments_deactivated")
            )
        except (ValueError, PermissionError) as error:
            self.show_message(
                self.message,
                self._error_message(error),
                error=True,
            )
            return
        except (PersistenceError, sqlite3.Error):
            _LOGGER.exception("Department status change failed.")
            self.show_message(
                self.message,
                self.master.localization.t(
                    "departments_status_change_failed"
                ),
                error=True,
            )
            return
        if updated is not None:
            self.show_message(self.message, message, error=False)
        self.refresh()

    def _error_message(self, error: ValueError | PermissionError) -> str:
        localization = self.master.localization
        message = str(error)
        if isinstance(error, PermissionError):
            return localization.t("departments_permission_denied")
        if message == "name must not be empty.":
            return localization.t("departments_name_required")
        if message == "department_id must be a positive integer.":
            return localization.t("departments_invalid_id")
        return localization.t("departments_operation_failed")

    def _department_status_label(self, is_active: bool) -> str:
        key = (
            "departments_status_active"
            if is_active
            else "departments_status_inactive"
        )
        return self.master.localization.t(key)

    def clear_form(self) -> None:
        self.selected_id = None
        self._set_entry(self.name, "")
        self._set_entry(self.description, "")
        self.toggle_button.configure(
            text=self.master.localization.t(
                "departments_deactivate_selected"
            )
        )


class DoctorDirectoryScreen(DirectoryScreen):
    def __init__(
        self,
        master: ctk.CTk,
        session: AuthenticatedSession,
        service: DoctorService,
        on_back: Callable[[], None],
        *,
        own_profile: bool = False,
    ) -> None:
        title = master.localization.t(
            "doctors_own_profile_title"
            if own_profile
            else "doctors_directory_title"
        )
        super().__init__(master, title, on_back)
        self.session = session
        self.service = service
        self.own_profile = own_profile
        self.can_manage = session.role in {UserRole.OWNER, UserRole.ADMIN}
        self.selected_id: int | None = None
        self._build()
        if own_profile:
            self._defer_initial_load(self.load_profile)
        else:
            self._defer_initial_load(self.refresh)

    def _build(self) -> None:
        left, right = self._panels()
        self.list_frame = ctk.CTkScrollableFrame(left, corner_radius=12)
        self.list_frame.pack(fill="both", expand=True, padx=12, pady=12)
        self._create_pagination(left)
        self.search_entry = self._entry(
            left,
            self.master.localization.t("doctors_search_placeholder"),
        )
        self.search_entry.configure(justify=self._justify)
        self.search_entry.pack(fill="x", padx=12, pady=(12, 4))
        ctk.CTkButton(
            left,
            text=self.master.localization.t("doctors_search"),
            command=self.reset_search,
        ).pack(fill="x", padx=12, pady=(0, 4))
        ctk.CTkLabel(
            right,
            text=self.master.localization.t("doctors_details"),
            font=font(FONT_SIZES["heading"], weight="bold"),
            anchor=self._anchor,
            justify=self._justify,
        ).pack(anchor=self._anchor, padx=18, pady=(18, 8))
        self.user_id = self._entry(
            right,
            self.master.localization.t("doctors_existing_account_id"),
        )
        self.department_id = self._entry(
            right,
            self.master.localization.t("doctors_active_department_id"),
        )
        self.full_name = self._entry(
            right,
            self.master.localization.t("doctors_full_name"),
        )
        self.specialty = self._entry(
            right,
            self.master.localization.t("doctors_specialty"),
        )
        self.phone = self._entry(
            right,
            self.master.localization.t("doctors_phone_optional"),
        )
        for entry in (
            self.user_id,
            self.department_id,
            self.full_name,
            self.specialty,
            self.phone,
        ):
            entry.configure(justify=self._justify)
            entry.pack(fill="x", padx=18, pady=5)
        self.message = self._message(right)
        self.message.configure(anchor=self._anchor, justify=self._justify)
        self.message.pack(fill="x", padx=18, pady=7)
        self.save_button = ctk.CTkButton(
            right,
            text=self.master.localization.t("doctors_save"),
            command=self.save,
        )
        self.save_button.pack(fill="x", padx=18, pady=5)
        self.toggle_button = ctk.CTkButton(
            right,
            text=self.master.localization.t(
                "doctors_deactivate_selected"
            ),
            fg_color=("#b8433d", "#8e302b"),
            hover_color=("#9e3732", "#752722"),
            command=self.toggle_active,
        )
        self.toggle_button.pack(fill="x", padx=18, pady=5)
        self.clear_button = ctk.CTkButton(
            right,
            text=self.master.localization.t("doctors_clear_form"),
            fg_color="transparent",
            border_width=1,
            command=self.clear_form,
        )
        self.clear_button.pack(fill="x", padx=18, pady=(5, 16))
        if not self.can_manage:
            for widget in (
                self.user_id,
                self.department_id,
                self.full_name,
                self.specialty,
                self.phone,
                self.save_button,
                self.toggle_button,
                self.clear_button,
            ):
                widget.configure(state="disabled")
        if self.own_profile:
            self.list_frame.pack_forget()
            self.previous_button.master.pack_forget()
            self.search_entry.pack_forget()

    def refresh(self) -> None:
        try:
            page = self.service.search(
                self.session.session_token,
                full_name=self.search_entry.get().strip() or None,
                limit=self.PAGE_SIZE,
                offset=self.offset,
            )
        except (ValueError, PermissionError) as error:
            self.show_message(
                self.message,
                self._error_message(error),
                error=True,
            )
            return
        except (PersistenceError, sqlite3.Error):
            _LOGGER.exception("Doctor directory search failed.")
            self.show_message(
                self.message,
                self.master.localization.t("doctors_load_failed"),
                error=True,
            )
            return

        self.replace_list(self.list_frame)
        self.total_count = page.total_count
        self._update_pagination()
        ctk.CTkLabel(
            self.list_frame,
            text=self.master.localization.t(
                "doctors_count",
                count=page.total_count,
            ),
            text_color=THEME_COLORS["muted"],
            anchor=self._anchor,
            justify=self._justify,
        ).pack(anchor=self._anchor, padx=8, pady=(4, 8))
        for doctor in page.items:
            state = self._doctor_status_label(doctor.is_active)
            ctk.CTkButton(
                self.list_frame,
                text=(
                    f"{doctor.full_name}  ·  {doctor.specialty}  ·  "
                    f"{self.master.localization.t('doctors_department_short')} "
                    f"{doctor.department_id}  ·  {state}"
                ),
                anchor=self._anchor,
                justify=self._justify,
                fg_color="transparent",
                border_width=1,
                text_color=("gray10", "gray90"),
                command=lambda selected=doctor: self.select(selected),
            ).pack(fill="x", padx=4, pady=3)

    def load_profile(self) -> None:
        try:
            doctor = self.service.find_my_profile(self.session.session_token)
        except (ValueError, PermissionError) as error:
            self.show_message(
                self.message,
                self._error_message(error),
                error=True,
            )
            return
        except (PersistenceError, sqlite3.Error):
            _LOGGER.exception("Doctor profile lookup failed.")
            self.show_message(
                self.message,
                self.master.localization.t("doctors_profile_load_failed"),
                error=True,
            )
            return
        if doctor is None:
            self.show_message(
                self.message,
                self.master.localization.t(
                    "doctors_profile_not_found"
                ),
                error=True,
            )
            return
        self.select(doctor)

    def select(self, doctor: Doctor) -> None:
        self.selected_id = doctor.doctor_id
        self._set_entry(self.user_id, str(doctor.user_id))
        self.user_id.configure(state="disabled")
        self._set_entry(self.department_id, str(doctor.department_id))
        self._set_entry(self.full_name, doctor.full_name)
        self._set_entry(self.specialty, doctor.specialty)
        self._set_entry(self.phone, doctor.phone or "")
        self.toggle_button.configure(
            text=self.master.localization.t(
                "doctors_deactivate_selected"
            )
            if doctor.is_active
            else self.master.localization.t(
                "doctors_reactivate_selected"
            )
        )

    def save(self) -> None:
        try:
            department_id = self._positive_int(
                self.department_id.get(),
                "department ID",
            )
            if self.selected_id is None:
                user_id = self._positive_int(self.user_id.get(), "user ID")
                self.service.create(
                    self.session.session_token,
                    user_id,
                    department_id,
                    self.full_name.get(),
                    self.specialty.get(),
                    self.phone.get(),
                )
                message = self.master.localization.t("doctors_created")
            else:
                doctor = self.service.update(
                    self.session.session_token,
                    self.selected_id,
                    department_id,
                    self.full_name.get(),
                    self.specialty.get(),
                    self.phone.get(),
                )
                if doctor is None:
                    self.show_message(
                        self.message,
                        self.master.localization.t("doctors_not_found"),
                        error=True,
                    )
                    self.refresh()
                    return
                message = self.master.localization.t("doctors_updated")
        except (ValueError, PermissionError) as error:
            self.show_message(
                self.message,
                self._error_message(error),
                error=True,
            )
            return
        except PersistenceConflictError:
            self.show_message(
                self.message,
                self.master.localization.t(
                    "doctors_account_already_linked"
                ),
                error=True,
            )
            return
        except (PersistenceError, sqlite3.Error):
            _LOGGER.exception("Doctor directory save failed.")
            self.show_message(
                self.message,
                self.master.localization.t("doctors_save_failed"),
                error=True,
            )
            return
        self.show_message(self.message, message, error=False)
        self.refresh()

    def clear_form(self) -> None:
        self.selected_id = None
        self._set_entry(self.user_id, "")
        self.user_id.configure(state="normal" if self.can_manage else "disabled")
        self._set_entry(self.department_id, "")
        self._set_entry(self.full_name, "")
        self._set_entry(self.specialty, "")
        self._set_entry(self.phone, "")
        self.toggle_button.configure(
            text=self.master.localization.t(
                "doctors_deactivate_selected"
            )
        )

    def toggle_active(self) -> None:
        if self.selected_id is None:
            self.show_message(
                self.message,
                self.master.localization.t("doctors_select_first"),
                error=True,
            )
            return
        try:
            current = self.service.find_by_id(
                self.session.session_token,
                self.selected_id,
            )
            if current is None:
                self.show_message(
                    self.message,
                    self.master.localization.t("doctors_not_found"),
                    error=True,
                )
                self.refresh()
                return
            updated = self.service.set_active(
                self.session.session_token,
                self.selected_id,
                not current.is_active,
            )
        except (ValueError, PermissionError) as error:
            self.show_message(
                self.message,
                self._error_message(error),
                error=True,
            )
            return
        except (PersistenceError, sqlite3.Error):
            _LOGGER.exception("Doctor activation change failed.")
            self.show_message(
                self.message,
                self.master.localization.t(
                    "doctors_status_change_failed"
                ),
                error=True,
            )
            return
        if updated is not None:
            self.show_message(
                self.message,
                self.master.localization.t("doctors_status_updated"),
                error=False,
            )
        self.refresh()

    def _doctor_status_label(self, is_active: bool) -> str:
        key = (
            "doctors_status_active"
            if is_active
            else "doctors_status_inactive"
        )
        return self.master.localization.t(key)

    def _error_message(self, error: ValueError | PermissionError) -> str:
        localization = self.master.localization
        message = str(error)
        if isinstance(error, PermissionError):
            if message == "Only a Doctor has a doctor profile.":
                return localization.t("doctors_profile_role_required")
            return localization.t("doctors_permission_denied")

        for field_key in (
            "directories_field_department_id",
            "directories_field_user_id",
        ):
            translated = localization.t(
                "directories_positive_integer",
                field=localization.t(field_key),
            )
            if message == translated:
                return message

        known_errors = {
            "full_name must not be empty.": "doctors_name_required",
            "specialty must not be empty.": "doctors_specialty_required",
            "A linked, active Doctor account is required.": (
                "doctors_linked_active_account_required"
            ),
            "This user already has a doctor profile.": (
                "doctors_account_already_linked"
            ),
            "An active department is required.": (
                "doctors_active_department_required"
            ),
        }
        key = known_errors.get(message)
        if key is not None:
            return localization.t(key)
        return localization.t("doctors_operation_failed")


class PatientDirectoryScreen(DirectoryScreen):
    def __init__(
        self,
        master: ctk.CTk,
        session: AuthenticatedSession,
        service: PatientService,
        on_back: Callable[[], None],
    ) -> None:
        title_key = (
            "patients_care_title"
            if session.role is UserRole.DOCTOR
            else "patients_title"
        )
        super().__init__(master, master.localization.t(title_key), on_back)
        self.session = session
        self.service = service
        self.can_create = session.role is not UserRole.DOCTOR
        self.selected_id: int | None = None
        self._build()
        self._defer_initial_load(self.refresh)

    def _build(self) -> None:
        left, right = self._panels()
        self.list_frame = ctk.CTkScrollableFrame(left, corner_radius=12)
        self.list_frame.pack(fill="both", expand=True, padx=12, pady=12)
        self._create_pagination(left)
        self.search_entry = self._entry(
            left,
            self.master.localization.t("patients_search_placeholder"),
        )
        self.search_entry.configure(justify=self._justify)
        self.search_entry.pack(fill="x", padx=12, pady=(12, 4))
        ctk.CTkButton(
            left,
            text=self.master.localization.t("patients_search"),
            command=self.reset_search,
        ).pack(fill="x", padx=12, pady=(0, 4))
        ctk.CTkLabel(
            right,
            text=self.master.localization.t("patients_details"),
            font=font(FONT_SIZES["heading"], weight="bold"),
            anchor=self._anchor,
            justify=self._justify,
        ).pack(anchor=self._anchor, padx=18, pady=(18, 8))
        self.patient_number = self._entry(
            right,
            self.master.localization.t("patients_number"),
        )
        self.patient_number.pack(fill="x", padx=18, pady=5)
        self.full_name = self._entry(
            right,
            self.master.localization.t("patients_full_name"),
        )
        self.full_name.pack(fill="x", padx=18, pady=5)
        self.date_of_birth = self._entry(
            right,
            self.master.localization.t("patients_date_of_birth"),
        )
        self.date_of_birth.pack(fill="x", padx=18, pady=5)
        self.sex = self._entry(
            right,
            self.master.localization.t("patients_sex_optional"),
        )
        self.sex.pack(fill="x", padx=18, pady=5)
        self.phone = self._entry(
            right,
            self.master.localization.t("patients_phone_optional"),
        )
        self.phone.pack(fill="x", padx=18, pady=5)
        self.address = self._entry(
            right,
            self.master.localization.t("patients_address_optional"),
        )
        self.address.pack(fill="x", padx=18, pady=5)
        self.emergency_contact = self._entry(
            right,
            self.master.localization.t("patients_emergency_contact_optional"),
        )
        self.emergency_contact.pack(fill="x", padx=18, pady=5)
        for entry in (
            self.patient_number,
            self.full_name,
            self.date_of_birth,
            self.sex,
            self.phone,
            self.address,
            self.emergency_contact,
        ):
            entry.configure(justify=self._justify)
        self.message = self._message(right)
        self.message.configure(anchor=self._anchor, justify=self._justify)
        self.message.pack(fill="x", padx=18, pady=7)
        self.save_button = ctk.CTkButton(
            right,
            text=self.master.localization.t("patients_save"),
            command=self.save,
        )
        self.save_button.pack(fill="x", padx=18, pady=5)
        self.toggle_button = ctk.CTkButton(
            right,
            text=self.master.localization.t(
                "patients_deactivate_selected"
            ),
            fg_color=("#b8433d", "#8e302b"),
            hover_color=("#9e3732", "#752722"),
            command=self.toggle_active,
        )
        self.toggle_button.pack(fill="x", padx=18, pady=5)
        ctk.CTkButton(
            right,
            text=self.master.localization.t("patients_clear_form"),
            fg_color="transparent",
            border_width=1,
            command=self.clear_form,
        ).pack(fill="x", padx=18, pady=(5, 16))
        if not self.can_create:
            self.patient_number.configure(state="disabled")
            self.save_button.configure(
                text=self.master.localization.t("patients_update_demographics")
            )

    def refresh(self) -> None:
        query = self.search_entry.get().strip()
        try:
            page = self.service.search(
                self.session.session_token,
                query=query or None,
                limit=self.PAGE_SIZE,
                offset=self.offset,
            )
        except (ValueError, PermissionError) as error:
            self.show_message(
                self.message,
                self._error_message(error),
                error=True,
            )
            return
        except (PersistenceError, sqlite3.Error):
            _LOGGER.exception("Patient search failed.")
            self.show_message(
                self.message,
                self.master.localization.t("patients_load_failed"),
                error=True,
            )
            return

        self.replace_list(self.list_frame)
        self.total_count = page.total_count
        self._update_pagination()
        ctk.CTkLabel(
            self.list_frame,
            text=self.master.localization.t(
                "patients_count",
                count=page.total_count,
            ),
            text_color=THEME_COLORS["muted"],
            anchor=self._anchor,
            justify=self._justify,
        ).pack(anchor=self._anchor, padx=8, pady=(4, 8))
        for patient in page.items:
            state = self._patient_status_label(patient.is_active)
            ctk.CTkButton(
                self.list_frame,
                text=(
                    f"{patient.patient_number}  ·  {patient.full_name}  ·  {state}"
                ),
                anchor=self._anchor,
                fg_color="transparent",
                border_width=1,
                text_color=("gray10", "gray90"),
                command=lambda selected=patient: self.select(selected),
            ).pack(fill="x", padx=4, pady=3)

    def select(self, patient: Patient) -> None:
        self.selected_id = patient.patient_id
        self._set_entry(self.patient_number, patient.patient_number)
        self._set_entry(self.full_name, patient.full_name)
        self._set_entry(self.date_of_birth, patient.date_of_birth)
        self._set_entry(self.sex, patient.sex or "")
        self._set_entry(self.phone, patient.phone or "")
        self._set_entry(self.address, patient.address or "")
        self._set_entry(self.emergency_contact, patient.emergency_contact or "")
        self.patient_number.configure(state="disabled")
        self.toggle_button.configure(
            text=self.master.localization.t(
                "patients_deactivate_selected"
            )
            if patient.is_active
            else self.master.localization.t(
                "patients_reactivate_selected"
            )
        )

    def save(self) -> None:
        try:
            if self.selected_id is None:
                if not self.can_create:
                    self.show_message(
                        self.message,
                        self.master.localization.t(
                            "patients_doctor_edit_care_only"
                        ),
                        error=True,
                    )
                    return
                self.service.create(
                    self.session.session_token,
                    self.patient_number.get(),
                    self.full_name.get(),
                    self.date_of_birth.get(),
                    sex=self.sex.get(),
                    phone=self.phone.get(),
                    address=self.address.get(),
                    emergency_contact=self.emergency_contact.get(),
                )
                message = self.master.localization.t("patients_created")
            else:
                updated = self.service.update_demographics(
                    self.session.session_token,
                    self.selected_id,
                    self.full_name.get(),
                    self.date_of_birth.get(),
                    sex=self.sex.get(),
                    phone=self.phone.get(),
                    address=self.address.get(),
                    emergency_contact=self.emergency_contact.get(),
                )
                if updated is None:
                    self.show_message(
                        self.message,
                        self.master.localization.t("patients_not_found"),
                        error=True,
                    )
                    self.refresh()
                    return
                message = self.master.localization.t("patients_updated")
        except (ValueError, PermissionError) as error:
            self.show_message(
                self.message,
                self._error_message(error),
                error=True,
            )
            return
        except PersistenceConflictError:
            self.show_message(
                self.message,
                self.master.localization.t("patients_duplicate_number"),
                error=True,
            )
            return
        except (PersistenceError, sqlite3.Error):
            _LOGGER.exception("Patient save failed.")
            self.show_message(
                self.message,
                self.master.localization.t("patients_save_failed"),
                error=True,
            )
            return
        self.show_message(self.message, message, error=False)
        self.clear_form()
        self.refresh()

    def toggle_active(self) -> None:
        if self.selected_id is None:
            self.show_message(
                self.message,
                self.master.localization.t("patients_select_first"),
                error=True,
            )
            return
        try:
            current = self.service.find_by_id(
                self.session.session_token,
                self.selected_id,
            )
            if current is None:
                self.show_message(
                    self.message,
                    self.master.localization.t("patients_not_found"),
                    error=True,
                )
                self.refresh()
                return
            updated = self.service.set_active(
                self.session.session_token,
                self.selected_id,
                not current.is_active,
            )
        except (ValueError, PermissionError) as error:
            self.show_message(
                self.message,
                self._error_message(error),
                error=True,
            )
            return
        except (PersistenceError, sqlite3.Error):
            _LOGGER.exception("Patient activation change failed.")
            self.show_message(
                self.message,
                self.master.localization.t(
                    "patients_status_change_failed"
                ),
                error=True,
            )
            return
        if updated is not None:
            self.show_message(
                self.message,
                self.master.localization.t("patients_status_updated"),
                error=False,
            )
        self.refresh()

    def clear_form(self) -> None:
        self.selected_id = None
        self._set_entry(self.patient_number, "")
        self._set_entry(self.full_name, "")
        self._set_entry(self.date_of_birth, "")
        self._set_entry(self.sex, "")
        self._set_entry(self.phone, "")
        self._set_entry(self.address, "")
        self._set_entry(self.emergency_contact, "")
        self.patient_number.configure(
            state="normal" if self.can_create else "disabled"
        )
        self.toggle_button.configure(
            text=self.master.localization.t(
                "patients_deactivate_selected"
            )
        )

    def _patient_status_label(self, is_active: bool) -> str:
        key = (
            "patients_status_active"
            if is_active
            else "patients_status_inactive"
        )
        return self.master.localization.t(key)

    def _error_message(self, error: ValueError | PermissionError) -> str:
        localization = self.master.localization
        message = str(error)
        permission_errors = {
            "The requested operation is not permitted.",
            "Patient access is not permitted.",
        }
        if message in permission_errors:
            return localization.t("patients_permission_denied")
        if message == "A Doctor directory profile is required for patient search.":
            return localization.t("patients_doctor_profile_required")
        if message == (
            "An active Doctor directory profile is required "
            "for patient search."
        ):
            return localization.t("patients_active_doctor_profile_required")

        known_errors = {
            "patient_number must not be empty.": (
                "patients_number_required"
            ),
            "full_name must not be empty.": "patients_name_required",
            "date_of_birth must not be empty.": (
                "patients_birth_date_required"
            ),
            "date_of_birth must use YYYY-MM-DD format.": (
                "patients_invalid_birth_date"
            ),
            "date_of_birth cannot be in the future.": (
                "patients_birth_date_in_future"
            ),
            "Patient is already deactivated.": (
                "patients_already_deactivated"
            ),
        }
        key = known_errors.get(message)
        if key is not None:
            return localization.t(key)
        return localization.t("patients_operation_failed")
