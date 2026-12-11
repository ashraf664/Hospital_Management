"""Tests for audit-log UI actions without creating a Tk window."""

from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from data_structures import DynamicArray
from models import AuditActorType, AuditLog
from repositories.page import Page
from ui.localization import LocalizationManager
from ui.screens.audit_log import AuditLogScreen


class _MessageLabel:
    def __init__(self) -> None:
        self.options: dict[str, object] = {}

    def configure(self, **kwargs: object) -> None:
        self.options.update(kwargs)


class _Entry:
    def __init__(self, value: str = "") -> None:
        self.value = value

    def get(self) -> str:
        return self.value

    def delete(self, _start: int, _end: str) -> None:
        self.value = ""


class _OptionMenu:
    def __init__(self, value: str) -> None:
        self.value = value

    def get(self) -> str:
        return self.value

    def set(self, value: str) -> None:
        self.value = value

    def configure(self, **kwargs: object) -> None:
        pass


class _BooleanVariable:
    def __init__(self, value: bool = True) -> None:
        self.value = value

    def get(self) -> bool:
        return self.value

    def set(self, value: bool) -> None:
        self.value = value


class _TextBox:
    def __init__(self) -> None:
        self.value = ""
        self.state = "disabled"

    def configure(self, **kwargs: object) -> None:
        if "state" in kwargs:
            self.state = str(kwargs["state"])

    def delete(self, _start: str, _end: str) -> None:
        self.value = ""

    def insert(self, _position: str, value: str) -> None:
        self.value = value


class AuditLogScreenTests(unittest.TestCase):
    def _screen(self, language: str = "en") -> AuditLogScreen:
        screen = AuditLogScreen.__new__(AuditLogScreen)
        screen.master = SimpleNamespace(
            localization=LocalizationManager(language)
        )
        screen.localization = screen.master.localization
        screen.session = SimpleNamespace(session_token="admin-session")
        screen.audit_service = Mock()
        screen._actions = ("authorization_granted", "patient_created")
        screen.offset = 0
        screen.total_count = 0
        screen.selected_entry = None
        screen._row_buttons = {}
        screen.action_filter = _OptionMenu(
            screen.master.localization.t("audit_all_actions")
        )
        screen.entity_type = _Entry("patient")
        screen.user_id = _Entry("12")
        screen.occurred_from = _Entry("2030-01-02")
        screen.occurred_to = _Entry("2030-01-02")
        screen.hide_routine_access = _BooleanVariable(True)
        screen.message = _MessageLabel()
        screen.selected_summary = _MessageLabel()
        screen.details = _TextBox()
        screen.entry_list = Mock()
        screen.page_label = Mock()
        screen.previous_button = Mock()
        screen.next_button = Mock()
        screen._render_entries = Mock()
        screen._show_entries_state = Mock()
        screen._show_feedback = Mock()
        return screen

    def test_search_converts_inclusive_dates_and_hides_routine_access(self) -> None:
        screen = self._screen()
        screen.action_filter.set("patient_created")
        screen.audit_service.search.return_value = Page(
            items=DynamicArray(),
            total_count=0,
            limit=25,
            offset=0,
        )

        screen.refresh_entries()

        screen.audit_service.search.assert_called_once_with(
            "admin-session",
            user_id=12,
            action="patient_created",
            entity_type="patient",
            occurred_from="2030-01-02T00:00:00Z",
            occurred_to="2030-01-03T00:00:00Z",
            hide_routine_access=True,
            limit=25,
            offset=0,
        )

    def test_permission_and_unknown_errors_use_translated_feedback(self) -> None:
        screen = self._screen(language="ar")
        screen.audit_service.search.side_effect = PermissionError(
            "The requested operation is not permitted."
        )

        screen.refresh_entries()

        screen._show_entries_state.assert_called_once_with(
            screen.master.localization.t("audit_permission_denied"),
            error=True,
        )

        screen.audit_service.search.side_effect = RuntimeError(
            "internal failure detail"
        )
        screen.refresh_entries()
        screen._show_entries_state.assert_called_with(
            screen.master.localization.t("audit_operation_failed"),
            error=True,
        )

    def test_invalid_user_and_non_ascii_date_digits_are_rejected_safely(self) -> None:
        screen = self._screen()
        screen.user_id = _Entry("0")
        with self.assertRaises(ValueError):
            screen._user_id_filter()
        screen.user_id = _Entry("")
        screen.occurred_from = _Entry("٢٠٣٠-01-02")
        with self.assertRaises(ValueError):
            screen._date_filters()

    def test_reset_restores_default_toggle_and_clears_filters(self) -> None:
        screen = self._screen()
        screen.refresh_entries = Mock()

        screen.reset_filters()

        self.assertEqual(
            screen.action_filter.get(),
            screen.master.localization.t("audit_all_actions"),
        )
        self.assertEqual(screen.entity_type.get(), "")
        self.assertEqual(screen.user_id.get(), "")
        self.assertTrue(screen.hide_routine_access.get())
        screen.refresh_entries.assert_called_once()

    def test_toggle_immediately_refreshes_the_audit_list(self) -> None:
        screen = self._screen()
        screen.refresh_entries = Mock()

        screen._toggle_hide_routine_access()

        screen.refresh_entries.assert_called_once()

    def test_initial_load_populates_actions_from_audit_service(self) -> None:
        screen = self._screen()
        screen.audit_service.list_actions.return_value = (
            "authorization_granted",
            "patient_created",
        )
        screen.refresh_entries = Mock()

        screen._load_initial_data()

        screen.audit_service.list_actions.assert_called_once_with(
            "admin-session"
        )
        self.assertEqual(
            screen._actions,
            ("authorization_granted", "patient_created"),
        )
        screen.refresh_entries.assert_called_once()

    def test_selecting_event_shows_details_and_highlights_row(self) -> None:
        screen = self._screen()
        button = Mock()
        screen._row_buttons = {9: button}
        entry = AuditLog(
            audit_log_id=9,
            actor_type=AuditActorType.USER,
            action="patient_created",
            entity_type="patient",
            user_id=12,
            entity_id="34",
            occurred_at="2030-01-02T10:00:00Z",
            details="Synthetic audit details",
        )

        screen.select_entry(entry)

        self.assertEqual(screen.details.value, "Synthetic audit details")
        self.assertEqual(screen.details.state, "disabled")
        button.configure.assert_called_once()


if __name__ == "__main__":
    unittest.main()
