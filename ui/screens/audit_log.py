"""Read-only, paginated audit log screen for administrators."""

from collections.abc import Callable
from datetime import date, datetime, time, timedelta, timezone
import logging
import re

import customtkinter as ctk

from models import AuditLog
from repositories.page import Page
from services.audit_service import AuditService
from services.session import AuthenticatedSession
from ui.localization import LocalizationManager
from ui.screens.directories import DirectoryScreen
from ui.styles import THEME_COLORS, font, style_button, style_entry


_LOGGER = logging.getLogger(__name__)
_PAGE_SIZE = 25
_DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$", re.ASCII)
_USER_ID_PATTERN = re.compile(r"^[0-9]+$", re.ASCII)


class AuditLogScreen(DirectoryScreen):
    """Search audit metadata without allowing edits or deletion."""

    PAGE_SIZE = _PAGE_SIZE

    def __init__(
        self,
        master: ctk.CTk,
        session: AuthenticatedSession,
        audit_service: AuditService,
        on_back: Callable[[], None],
        localization: LocalizationManager,
    ) -> None:
        super().__init__(
            master,
            master.localization.t("audit_title"),
            on_back,
            back_label=master.localization.t("audit_back_to_dashboard"),
        )
        self.session = session
        self.audit_service = audit_service
        self.localization = localization
        self._actions: tuple[str, ...] = ()
        self._row_buttons: dict[int, ctk.CTkButton] = {}
        self.selected_entry: AuditLog | None = None
        self.offset = 0
        self.total_count = 0
        self._build()
        self._defer_initial_load(self._load_initial_data)

    def _build(self) -> None:
        ctk.CTkLabel(
            self.body,
            text=self.master.localization.t("audit_description"),
            text_color=THEME_COLORS["muted"],
            justify=self._justify,
            anchor=self._anchor,
            wraplength=900,
            font=font(13, language=self.localization.language),
        ).pack(fill="x", pady=(0, 12))

        filters, details = self._panels()
        self._build_filters_and_list(filters)
        self._build_details(details)
        self._relayout_panels()

    def _relayout_panels(self, event: object | None = None) -> None:
        super()._relayout_panels(event)
        if not self._rtl or not hasattr(self, "_directory_panels"):
            return
        if self.body.winfo_width() < 900:
            return
        filters, details = self._directory_panels
        filters.grid_configure(row=0, column=1, padx=(8, 0))
        details.grid_configure(row=0, column=0, padx=(0, 8))
        self._panels_container.grid_columnconfigure(0, weight=2)
        self._panels_container.grid_columnconfigure(1, weight=3)

    def _build_filters_and_list(self, panel: ctk.CTkFrame) -> None:
        ctk.CTkLabel(
            panel,
            text=self.master.localization.t("audit_filters"),
            text_color=THEME_COLORS["text"],
            anchor=self._anchor,
            font=font(16, weight="bold", language=self.localization.language),
        ).pack(fill="x", padx=14, pady=(14, 4))

        ctk.CTkLabel(
            panel,
            text=self.master.localization.t("audit_action"),
            text_color=THEME_COLORS["muted"],
            anchor=self._anchor,
        ).pack(fill="x", padx=14, pady=(4, 0))
        self.action_filter = ctk.CTkOptionMenu(
            panel,
            values=[self.master.localization.t("audit_all_actions")],
        )
        self.action_filter.set(self.master.localization.t("audit_all_actions"))
        self.action_filter.pack(fill="x", padx=12, pady=4)
        self.entity_type = self._entry(
            panel,
            self.master.localization.t("audit_entity_type_placeholder"),
        )
        self.entity_type.configure(justify=self._justify)
        self.entity_type.pack(fill="x", padx=12, pady=4)
        self.user_id = self._entry(
            panel,
            self.master.localization.t("audit_user_id_placeholder"),
        )
        self.user_id.configure(justify="left")
        self.user_id.pack(fill="x", padx=12, pady=4)
        self.occurred_from = self._entry(
            panel,
            self.master.localization.t("audit_from_date"),
        )
        self.occurred_from.configure(justify="left")
        self.occurred_from.pack(fill="x", padx=12, pady=4)
        self.occurred_to = self._entry(
            panel,
            self.master.localization.t("audit_to_date"),
        )
        self.occurred_to.configure(justify="left")
        self.occurred_to.pack(fill="x", padx=12, pady=4)

        self.hide_routine_access = ctk.BooleanVar(value=True)
        toggle_row = ctk.CTkFrame(panel, fg_color="transparent")
        toggle_row.pack(fill="x", padx=12, pady=8)
        self.hide_routine_toggle = ctk.CTkSwitch(
            toggle_row,
            text="",
            variable=self.hide_routine_access,
            command=self._toggle_hide_routine_access,
            onvalue=True,
            offvalue=False,
        )
        self.hide_routine_toggle.pack(side="right" if self._rtl else "left")
        ctk.CTkLabel(
            toggle_row,
            text=self.master.localization.t("audit_hide_routine_access"),
            text_color=THEME_COLORS["text"],
            anchor=self._anchor,
            justify=self._justify,
        ).pack(
            side="left" if self._rtl else "right",
            fill="x",
            expand=True,
            padx=8,
        )

        buttons = ctk.CTkFrame(panel, fg_color="transparent")
        buttons.pack(fill="x", padx=12, pady=(2, 8))
        self.search_button = ctk.CTkButton(
            buttons,
            text=self.master.localization.t("audit_search"),
            command=self.reset_search,
        )
        self.search_button.pack(
            side="right" if self._rtl else "left",
            fill="x",
            expand=True,
            padx=(4, 2),
        )
        style_button(self.search_button)
        self.reset_button = ctk.CTkButton(
            buttons,
            text=self.master.localization.t("audit_reset"),
            command=self.reset_filters,
        )
        self.reset_button.pack(
            side="left" if self._rtl else "right",
            fill="x",
            expand=True,
            padx=(2, 4),
        )
        style_button(self.reset_button, primary=False)

        self.message = ctk.CTkLabel(
            panel,
            text="",
            text_color=THEME_COLORS["muted"],
            anchor=self._anchor,
            justify=self._justify,
            wraplength=500,
            font=font(12, language=self.localization.language),
        )
        self.message.pack(fill="x", padx=14, pady=(2, 6))
        self.entry_list = ctk.CTkScrollableFrame(
            panel,
            height=330,
            corner_radius=10,
            fg_color=THEME_COLORS["card"],
            border_width=1,
            border_color=THEME_COLORS["border"],
        )
        self.entry_list.pack(fill="both", expand=True, padx=12, pady=(0, 8))
        self._build_pagination(panel)

    def _build_details(self, panel: ctk.CTkFrame) -> None:
        ctk.CTkLabel(
            panel,
            text=self.master.localization.t("audit_selected_details"),
            text_color=THEME_COLORS["text"],
            anchor=self._anchor,
            font=font(16, weight="bold", language=self.localization.language),
        ).pack(fill="x", padx=16, pady=(16, 8))
        self.selected_summary = ctk.CTkLabel(
            panel,
            text=self.master.localization.t("audit_select_entry"),
            text_color=THEME_COLORS["muted"],
            anchor=self._anchor,
            justify=self._justify,
            wraplength=500,
        )
        self.selected_summary.pack(fill="x", padx=16, pady=(0, 8))
        self.details = ctk.CTkTextbox(
            panel,
            height=360,
            wrap="word",
            justify=self._justify,
        )
        self.details.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        self.details.configure(state="disabled")

    def _load_initial_data(self) -> None:
        try:
            self._actions = self.audit_service.list_actions(
                self.session.session_token
            )
        except PermissionError:
            self._show_feedback(
                self.master.localization.t("audit_permission_denied"),
                error=True,
            )
            return
        except ValueError as error:
            self._show_feedback(self._safe_error_message(error), error=True)
            return
        except Exception:
            _LOGGER.exception("Audit action filters could not be loaded.")
            self._show_feedback(
                self.master.localization.t("audit_operation_failed"),
                error=True,
            )
            return
        self._set_action_values()
        self.refresh_entries()

    def _set_action_values(self) -> None:
        all_actions = self.master.localization.t("audit_all_actions")
        self.action_filter.configure(
            values=[all_actions, *self._actions],
        )
        self.action_filter.set(all_actions)

    def refresh_entries(self) -> None:
        self._clear_selected_entry()
        try:
            user_id = self._user_id_filter()
            occurred_from, occurred_to = self._date_filters()
            selected_action = self.action_filter.get()
            action = (
                None
                if selected_action
                == self.master.localization.t("audit_all_actions")
                else selected_action
            )
            entity_type = self.entity_type.get().strip() or None
            page = self.audit_service.search(
                self.session.session_token,
                user_id=user_id,
                action=action,
                entity_type=entity_type,
                occurred_from=occurred_from,
                occurred_to=occurred_to,
                hide_routine_access=bool(self.hide_routine_access.get()),
                limit=self.PAGE_SIZE,
                offset=self.offset,
            )
        except (ValueError, PermissionError) as error:
            self.total_count = 0
            self._update_pagination()
            self._show_entries_state(self._safe_error_message(error), error=True)
            return
        except Exception:
            _LOGGER.exception("Audit log search failed.")
            self.total_count = 0
            self._update_pagination()
            self._show_entries_state(
                self.master.localization.t("audit_operation_failed"),
                error=True,
            )
            return
        self.total_count = page.total_count
        self._render_entries(page)
        self._update_pagination()
        self._show_feedback(
            self.master.localization.t("audit_loaded"),
            error=False,
        )

    def _render_entries(self, page: Page[AuditLog]) -> None:
        self.replace_list(self.entry_list)
        self._row_buttons = {}
        if not page.items:
            self._show_entries_state(
                self.master.localization.t("audit_no_entries")
            )
            return
        for entry in page.items:
            if entry.audit_log_id is None:
                continue
            button = ctk.CTkButton(
                self.entry_list,
                text=self._entry_summary(entry),
                anchor=self._anchor,
                justify=self._justify,
                command=lambda item=entry: self.select_entry(item),
                fg_color=(
                    THEME_COLORS["accent"]
                    if self.selected_entry is not None
                    and self.selected_entry.audit_log_id == entry.audit_log_id
                    else "transparent"
                ),
                text_color=THEME_COLORS["text"],
                hover_color=THEME_COLORS["card_hover"],
            )
            button.pack(fill="x", padx=4, pady=2)
            self._row_buttons[entry.audit_log_id] = button

    def select_entry(self, entry: AuditLog) -> None:
        self.selected_entry = entry
        self.selected_summary.configure(text=self._entry_summary(entry))
        self._set_details(entry.details)
        self._highlight_selection(entry.audit_log_id)

    def _clear_selected_entry(self) -> None:
        self.selected_entry = None
        if hasattr(self, "selected_summary"):
            self.selected_summary.configure(
                text=self.master.localization.t("audit_select_entry")
            )
        if hasattr(self, "details"):
            self._set_details("")

    def _entry_summary(self, entry: AuditLog) -> str:
        return self.master.localization.t(
            "audit_entry_summary",
            occurred_at=entry.occurred_at or "",
            user_id=(
                str(entry.user_id)
                if entry.user_id is not None
                else self.master.localization.t("audit_system_user")
            ),
            action=entry.action,
            entity_type=entry.entity_type,
            entity_id=entry.entity_id
            if entry.entity_id is not None
            else self.master.localization.t("audit_not_available"),
        )

    def _user_id_filter(self) -> int | None:
        value = self.user_id.get().strip()
        if not value:
            return None
        if not _USER_ID_PATTERN.fullmatch(value):
            raise ValueError(
                self.master.localization.t("audit_invalid_user_id")
            )
        parsed = int(value)
        if parsed < 1:
            raise ValueError(
                self.master.localization.t("audit_invalid_user_id")
            )
        return parsed

    def _date_filters(self) -> tuple[str | None, str | None]:
        from_text = self.occurred_from.get().strip()
        to_text = self.occurred_to.get().strip()
        try:
            start = self._parse_date(from_text) if from_text else None
            end = self._parse_date(to_text) if to_text else None
            if start is not None and end is not None and start > end:
                raise ValueError
        except ValueError as error:
            raise ValueError(
                self.master.localization.t("audit_invalid_date")
            ) from error
        return (
            self._date_timestamp(start) if start is not None else None,
            (
                self._date_timestamp(end + timedelta(days=1))
                if end is not None
                else None
            ),
        )

    @staticmethod
    def _parse_date(value: str) -> date:
        if not _DATE_PATTERN.fullmatch(value):
            raise ValueError("Invalid date format.")
        parsed = date.fromisoformat(value)
        if parsed.isoformat() != value:
            raise ValueError("Invalid date value.")
        return parsed

    @staticmethod
    def _date_timestamp(value: date) -> str:
        return datetime.combine(
            value,
            time.min,
            tzinfo=timezone.utc,
        ).isoformat(timespec="seconds").replace("+00:00", "Z")

    def _safe_error_message(self, error: Exception) -> str:
        if isinstance(error, PermissionError):
            return self.master.localization.t("audit_permission_denied")
        error_text = str(error)
        if error_text == self.master.localization.t("audit_invalid_user_id"):
            return error_text
        if error_text == self.master.localization.t("audit_invalid_date"):
            return error_text
        if (
            error_text.startswith("occurred_from must be")
            or error_text.startswith("occurred_to must be")
            or error_text.startswith("occurred_from must include")
            or error_text.startswith("occurred_to must include")
            or error_text == "occurred_from must be earlier than occurred_to."
        ):
            return self.master.localization.t("audit_invalid_date")
        if error_text.startswith("user_id must be"):
            return self.master.localization.t("audit_invalid_user_id")
        return self.master.localization.t("audit_invalid_input")

    def reset_filters(self) -> None:
        self.action_filter.set(self.master.localization.t("audit_all_actions"))
        self.entity_type.delete(0, "end")
        self.user_id.delete(0, "end")
        self.occurred_from.delete(0, "end")
        self.occurred_to.delete(0, "end")
        self.hide_routine_access.set(True)
        self.selected_entry = None
        self.selected_summary.configure(
            text=self.master.localization.t("audit_select_entry")
        )
        self._set_details("")
        self.reset_search()

    def reset_search(self) -> None:
        self.offset = 0
        self.refresh_entries()

    def _toggle_hide_routine_access(self) -> None:
        self.reset_search()

    def _show_feedback(self, message: str, *, error: bool) -> None:
        self.message.configure(
            text=message,
            text_color=(
                THEME_COLORS["error"] if error else THEME_COLORS["success"]
            ),
        )

    def _show_entries_state(self, message: str, *, error: bool = False) -> None:
        self.replace_list(self.entry_list)
        ctk.CTkLabel(
            self.entry_list,
            text=message,
            text_color=THEME_COLORS["error"] if error else THEME_COLORS["muted"],
            justify=self._justify,
            anchor=self._anchor,
            wraplength=520,
            font=font(12, language=self.localization.language),
        ).pack(fill="x", padx=8, pady=8)

    def _set_details(self, value: str) -> None:
        self.details.configure(state="normal")
        self.details.delete("1.0", "end")
        if value:
            self.details.insert("1.0", value)
        self.details.configure(state="disabled")

    def _highlight_selection(self, selected_id: int) -> None:
        for entry_id, button in self._row_buttons.items():
            button.configure(
                fg_color=(
                    THEME_COLORS["accent"]
                    if entry_id == selected_id
                    else "transparent"
                )
            )

    def _build_pagination(self, parent: ctk.CTkFrame) -> None:
        self.offset = 0
        self.total_count = 0
        controls = ctk.CTkFrame(parent, fg_color="transparent")
        controls.pack(fill="x", padx=12, pady=(0, 10))
        self.previous_button = ctk.CTkButton(
            controls,
            text=self.master.localization.t("audit_previous"),
            width=100,
            command=self._previous_page,
        )
        self.previous_button.pack(side="right" if self._rtl else "left")
        self.page_label = ctk.CTkLabel(
            controls,
            text=self.master.localization.t(
                "audit_page_range",
                first=0,
                last=0,
                total=0,
            ),
            text_color=THEME_COLORS["muted"],
        )
        self.page_label.pack(side="left", expand=True)
        self.next_button = ctk.CTkButton(
            controls,
            text=self.master.localization.t("audit_next"),
            width=100,
            command=self._next_page,
        )
        self.next_button.pack(side="left" if self._rtl else "right")
        self._update_pagination()

    def _update_pagination(self) -> None:
        if not hasattr(self, "page_label"):
            return
        first = self.offset + 1 if self.total_count else 0
        last = min(self.offset + self.PAGE_SIZE, self.total_count)
        self.page_label.configure(
            text=self.master.localization.t(
                "audit_page_range",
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

    def _previous_page(self) -> None:
        self.offset = max(0, self.offset - self.PAGE_SIZE)
        self.refresh_entries()

    def _next_page(self) -> None:
        if self.offset + self.PAGE_SIZE < self.total_count:
            self.offset += self.PAGE_SIZE
            self.refresh_entries()
