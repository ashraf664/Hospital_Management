"""Tests for care-assignment UI actions without creating a Tk window."""

from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from ui.localization import LocalizationManager
from ui.screens.assignments import AssignmentScreen


class _MessageLabel:
    def __init__(self) -> None:
        self.options: dict[str, object] = {}

    def configure(self, **kwargs: object) -> None:
        self.options.update(kwargs)


class _Entry:
    def __init__(self, value: str) -> None:
        self.value = value

    def get(self) -> str:
        return self.value


class AssignmentScreenActionTests(unittest.TestCase):
    def _screen(self) -> AssignmentScreen:
        screen = AssignmentScreen.__new__(AssignmentScreen)
        screen.session = SimpleNamespace(session_token="admin-session-token")
        screen.localization = LocalizationManager()
        screen.assignment_service = Mock()
        screen.message = _MessageLabel()
        screen.end_message = _MessageLabel()
        screen.show_message = lambda label, message, *, error: label.configure(
            text=message,
            error=error,
        )
        screen.end_button = Mock()
        screen.selected_doctor_id = 12
        screen.selected_patient_id = 34
        screen.selected_assignment = None
        screen.end_reason = _Entry("  transfer completed  ")
        screen.reset_search = Mock()
        screen.refresh_assignments = Mock()
        return screen

    def test_assign_reports_success_only_after_service_returns(self) -> None:
        screen = self._screen()
        screen.assignment_service.assign.return_value = object()

        screen.assign_selected()

        screen.assignment_service.assign.assert_called_once_with(
            "admin-session-token",
            12,
            34,
        )
        self.assertEqual(
            screen.message.options["text"],
            screen.localization.t("assignments_created"),
        )
        self.assertEqual(screen.message.options["error"], False)
        screen.reset_search.assert_called_once()

    def test_assign_shows_service_error_without_success_feedback(self) -> None:
        screen = self._screen()
        screen.assignment_service.assign.side_effect = ValueError(
            "An active assignment already exists."
        )

        screen.assign_selected()

        self.assertEqual(
            screen.message.options["text"],
            "An active assignment already exists.",
        )
        self.assertEqual(screen.message.options["error"], True)
        screen.reset_search.assert_not_called()

    def test_end_requires_confirmation_and_trims_optional_reason(self) -> None:
        screen = self._screen()
        screen.selected_assignment = SimpleNamespace(
            assignment_id=81,
            ended_at=None,
        )
        screen._confirm_end = Mock(return_value=True)
        screen.assignment_service.end_assignment.return_value = object()

        screen.end_selected()

        screen.assignment_service.end_assignment.assert_called_once_with(
            "admin-session-token",
            81,
            "transfer completed",
        )
        self.assertEqual(
            screen.end_message.options["text"],
            screen.localization.t("assignments_ended_success"),
        )
        screen.refresh_assignments.assert_called_once()

    def test_cancelled_confirmation_does_not_end_assignment(self) -> None:
        screen = self._screen()
        screen.selected_assignment = SimpleNamespace(
            assignment_id=81,
            ended_at=None,
        )
        screen._confirm_end = Mock(return_value=False)

        screen.end_selected()

        screen.assignment_service.end_assignment.assert_not_called()
        screen.refresh_assignments.assert_not_called()


if __name__ == "__main__":
    unittest.main()
