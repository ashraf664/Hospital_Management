"""Tests for the read-only emergency triage presentation helpers."""

import unittest
import sqlite3
from types import SimpleNamespace
from unittest.mock import patch
from unittest.mock import Mock

from services.emergency_case_service import EmergencyTriageView
from repositories.exceptions import PersistenceError
import ui.screens.emergency_intake as emergency_intake_module
from ui.screens.emergency_intake import EmergencyIntakeScreen
from ui.localization import LocalizationManager


class _FakeChild:
    def __init__(self, parent: "_FakeFrame", text: str = "") -> None:
        self.parent = parent
        self.text = text
        self.destroy_calls = 0
        parent.children.append(self)

    def destroy(self) -> None:
        self.destroy_calls += 1
        self.parent.children.remove(self)

    def pack(self, **kwargs: object) -> None:
        return None

    def configure(self, **kwargs: object) -> None:
        return None


class _FakeFrame:
    def __init__(self, parent: object | None = None, **kwargs: object) -> None:
        self.children: list[_FakeChild] = []
        self.parent = parent
        self.destroy_calls = 0
        if isinstance(parent, _FakeFrame):
            parent.children.append(self)  # type: ignore[arg-type]

    def winfo_children(self) -> list[object]:
        return list(self.children)

    def destroy(self) -> None:
        self.destroy_calls += 1
        if isinstance(self.parent, _FakeFrame) and self in self.parent.children:
            self.parent.children.remove(self)

    def pack(self, **kwargs: object) -> None:
        return None


class _FakeLabel(_FakeChild):
    def __init__(
        self,
        parent: _FakeFrame,
        text: str = "",
        **kwargs: object,
    ) -> None:
        super().__init__(parent, text)


class _FakeEntry:
    def __init__(self) -> None:
        self.states: list[str] = []

    def delete(self, *args: object) -> None:
        return None

    def insert(self, *args: object) -> None:
        return None

    def configure(self, **kwargs: object) -> None:
        if "state" in kwargs:
            self.states.append(str(kwargs["state"]))


class _FakeTextbox(_FakeEntry):
    def __init__(self, value: str = "") -> None:
        super().__init__()
        self.value = value
        self.deleted = 0

    def get(self, *args: object) -> str:
        return self.value

    def delete(self, *args: object) -> None:
        self.deleted += 1
        self.value = ""


class _FakeOptionMenu:
    def __init__(self, value: str) -> None:
        self.value = value
        self.states: list[str] = []

    def get(self) -> str:
        return self.value

    def set(self, value: str) -> None:
        self.value = value

    def configure(self, **kwargs: object) -> None:
        if "state" in kwargs:
            self.states.append(str(kwargs["state"]))


class _FakeButton(_FakeOptionMenu):
    pass


class _FakeDetails:
    def configure(self, **kwargs: object) -> None:
        return None


class _RecordingDetails:
    def __init__(self) -> None:
        self.last_text = ""

    def configure(self, **kwargs: object) -> None:
        self.last_text = str(kwargs["text"])


class EmergencyIntakeTriagePresentationTests(unittest.TestCase):
    def test_outcome_other_requires_explanation_and_clears_when_changed(self) -> None:
        screen = EmergencyIntakeScreen.__new__(EmergencyIntakeScreen)
        screen.master = SimpleNamespace(
            localization=LocalizationManager("en")
        )
        screen._rtl = False
        screen._anchor = "w"
        screen._justify = "left"
        screen.is_doctor = True
        screen.outcome_explanation = _FakeTextbox("clinical explanation")
        screen.outcome_code = _FakeOptionMenu("Other")

        screen._outcome_code_changed("Other")
        self.assertEqual(screen.outcome_explanation.states[-1], "normal")
        screen._outcome_code_changed("Discharged")
        self.assertEqual(screen.outcome_explanation.value, "")
        self.assertEqual(screen.outcome_explanation.states[-1], "disabled")

    def test_save_outcome_rejects_empty_other_without_service_call(self) -> None:
        service = Mock()
        screen = EmergencyIntakeScreen.__new__(EmergencyIntakeScreen)
        screen.master = SimpleNamespace(
            localization=LocalizationManager("en")
        )
        screen.service = service
        screen.session = Mock(session_token="current-token")
        screen.selected_case_id = 8
        screen.outcome_saving = False
        screen.outcome_code = _FakeOptionMenu("Other")
        screen.outcome_explanation = _FakeTextbox("")
        screen.outcome_reason = _FakeEntry()
        screen.feedback = Mock()

        screen._save_outcome()

        service.update_outcome.assert_not_called()
        screen.feedback.configure.assert_called_once_with(
            text="An explanation is required for Other."
        )

    def test_reopen_rejects_empty_reason_without_service_call(self) -> None:
        service = Mock()
        screen = EmergencyIntakeScreen.__new__(EmergencyIntakeScreen)
        screen.master = SimpleNamespace(
            localization=LocalizationManager("en")
        )
        screen.service = service
        screen.session = Mock(session_token="current-token")
        screen.selected_case_id = 8
        screen.selected_case_closed = True
        screen.reopen_saving = False
        screen.reopen_reason = _FakeTextbox("")
        screen.reopen_button = _FakeButton("Reopen")
        screen.feedback = Mock()

        screen._reopen_case()

        service.reopen_case.assert_not_called()
        screen.feedback.configure.assert_called_once_with(
            text="Reopening reason is required."
        )

    def test_clear_clinical_data_removes_previous_history(self) -> None:
        screen = EmergencyIntakeScreen.__new__(EmergencyIntakeScreen)
        screen.master = SimpleNamespace(
            localization=LocalizationManager("en")
        )
        screen._rtl = False
        screen._anchor = "w"
        screen._justify = "left"
        screen.is_doctor = True
        screen.outcome_history_frame = _FakeFrame()
        screen.closure_history_frame = _FakeFrame()
        screen.outcome_explanation = _FakeTextbox("old explanation")
        screen.outcome_reason = _FakeEntry()
        screen.closure_summary = _FakeTextbox("old summary")
        screen.save_outcome_button = _FakeButton("Save")
        screen.close_case_button = _FakeButton("Close")
        screen.outcome_code = _FakeOptionMenu("Other")
        screen.outcome_saving = False
        screen.closure_saving = False
        _FakeChild(screen.outcome_history_frame, "old outcome")
        _FakeChild(screen.closure_history_frame, "old closure")

        with patch.object(
            emergency_intake_module.ctk,
            "CTkLabel",
            _FakeLabel,
        ):
            screen._clear_clinical_data()

        self.assertIn(
            "Clinical history is not loaded.",
            screen.outcome_history_frame.winfo_children()[0].text,
        )
        self.assertIn(
            "Clinical history is not loaded.",
            screen.closure_history_frame.winfo_children()[0].text,
        )

    def test_triage_form_state_is_not_created_for_non_doctor(self) -> None:
        screen = EmergencyIntakeScreen.__new__(EmergencyIntakeScreen)
        screen.is_doctor = False

        screen._set_triage_form_state(True)

        self.assertFalse(hasattr(screen, "triage_category_menu"))
        self.assertFalse(hasattr(screen, "triage_reason"))
        self.assertFalse(hasattr(screen, "save_triage_button"))

    def test_formats_migration_baseline_with_missing_optional_values(self) -> None:
        record = EmergencyTriageView(
            triage_history_id=1,
            emergency_case_id=7,
            sequence_no=1,
            previous_triage_category=None,
            new_triage_category=None,
            change_reason=None,
            event_at=None,
            recorded_at="2026-01-01T10:00:00+00:00",
            record_origin="migration_baseline",
        )

        text = self._screen(Mock())._format_triage_record(record)

        self.assertIn("Sequence: 1", text)
        self.assertIn("Previous: Not available", text)
        self.assertIn("New: Not available", text)
        self.assertIn("Reason: Not available", text)
        self.assertIn("Event time: Not available", text)
        self.assertIn("Origin: Migration Baseline", text)

    def test_formats_application_event_without_exposing_audit_identity(self) -> None:
        record = EmergencyTriageView(
            triage_history_id=2,
            emergency_case_id=7,
            sequence_no=2,
            previous_triage_category="RED",
            new_triage_category="ORANGE",
            change_reason="Patient condition changed",
            event_at="2026-01-01T10:05:00+00:00",
            recorded_at="2026-01-01T10:05:00+00:00",
            record_origin="application_event",
        )

        text = self._screen(Mock())._format_triage_record(record)

        self.assertIn("Previous: RED — Critical", text)
        self.assertIn("New: ORANGE — Very Urgent", text)
        self.assertIn("Reason: Patient condition changed", text)
        self.assertIn("Event time: 2026-01-01T10:05:00+00:00", text)
        self.assertIn("Origin: Application Event", text)
        self.assertNotIn("actor_user_id", text)
        self.assertNotIn("audit_log_id", text)

    def _screen(self, service: Mock) -> EmergencyIntakeScreen:
        screen = EmergencyIntakeScreen.__new__(EmergencyIntakeScreen)
        screen.master = SimpleNamespace(
            localization=LocalizationManager("en")
        )
        screen._rtl = False
        screen._anchor = "w"
        screen._justify = "left"
        screen.is_doctor = True
        screen.service = service
        screen.session = Mock(session_token="current-token")
        screen.triage_history_frame = _FakeFrame()
        _FakeChild(screen.triage_history_frame, "old clinical record")
        screen.selected_case_closed = False
        screen.details = _FakeDetails()
        screen.intake_notes = _FakeEntry()
        screen.refresh = Mock()
        screen.feedback = Mock()
        screen.triage_category_menu = _FakeOptionMenu(
            EmergencyIntakeScreen.TRIAGE_CATEGORY_LABELS["RED"]
        )
        screen.triage_reason = _FakeTextbox()
        screen.save_triage_button = _FakeButton("Save")
        screen.retry_triage_button = _FakeButton("Retry")
        screen.triage_saving = False
        screen.triage_refresh_pending = False
        screen.triage_retry_loading = False
        return screen

    def test_arabic_status_triage_and_error_mapping(self) -> None:
        screen = EmergencyIntakeScreen.__new__(EmergencyIntakeScreen)
        screen.master = SimpleNamespace(
            localization=LocalizationManager("ar")
        )

        self.assertEqual(screen._status_label("Closed"), "مغلقة")
        self.assertEqual(screen._status_filter_value("مغلقة"), "Closed")
        self.assertEqual(
            screen._triage_category_label("RED"),
            "أحمر — حرج",
        )
        self.assertEqual(
            screen._triage_category_for_label("برتقالي — عاجل جدًا"),
            "ORANGE",
        )
        self.assertEqual(
            screen._outcome_code_for_label("خروج"),
            "Discharged",
        )
        self.assertEqual(
            screen._error_message(
                ValueError("arrival_date must use YYYY-MM-DD.")
            ),
            "أدخل تاريخ الوصول بالتنسيق YYYY-MM-DD.",
        )
        self.assertEqual(
            screen._error_message(
                PermissionError("internal authorization details")
            ),
            "ليست لديك صلاحية تنفيذ هذا الإجراء في الطوارئ.",
        )
        self.assertEqual(
            screen._error_message(ValueError("unrecognized failure")),
            "تعذر إكمال إجراء الطوارئ.",
        )

    @staticmethod
    def _case(case_number: str) -> Mock:
        return Mock(
            emergency_case_id=7,
            case_number=case_number,
            patient_id=None,
            assigned_doctor_id=11,
            status="Open",
            arrival_at="2026-01-01T10:00:00+00:00",
            closed_at=None,
        )

    def test_permission_error_while_switching_clears_previous_history(self) -> None:
        service = Mock()
        service.find_case.side_effect = PermissionError("internal authorization")
        screen = self._screen(service)
        old_record = screen.triage_history_frame.winfo_children()[0]

        with patch.object(
            emergency_intake_module.ctk,
            "CTkFrame",
            _FakeFrame,
        ), patch.object(
            emergency_intake_module.ctk,
            "CTkLabel",
            _FakeLabel,
        ):
            screen._select(8)

        self.assertEqual(
            screen.triage_history_frame.winfo_children()[0].text,
            "Triage access is not available for this case.",
        )
        self.assertEqual(old_record.destroy_calls, 1)
        self.assertEqual(screen.selected_case_id, None)
        screen.feedback.configure.assert_called_once_with(
            text="The case is not available."
        )
        service.find_case.assert_called_once_with(8, "current-token")

    def test_missing_case_does_not_retain_previous_history(self) -> None:
        service = Mock()
        service.find_case.return_value = None
        screen = self._screen(service)
        old_record = screen.triage_history_frame.winfo_children()[0]

        with patch.object(
            emergency_intake_module.ctk,
            "CTkFrame",
            _FakeFrame,
        ), patch.object(
            emergency_intake_module.ctk,
            "CTkLabel",
            _FakeLabel,
        ):
            screen._select(8)

        self.assertEqual(
            screen.triage_history_frame.winfo_children()[0].text,
            "No triage history is available.",
        )
        self.assertEqual(old_record.destroy_calls, 1)
        self.assertEqual(screen.selected_case_id, None)
        screen.refresh.assert_called_once_with()

    def test_find_case_failure_clears_loading_state(self) -> None:
        service = Mock()
        service.find_case.side_effect = sqlite3.Error("database detail")
        screen = self._screen(service)
        old_record = screen.triage_history_frame.winfo_children()[0]

        with patch.object(
            emergency_intake_module.ctk,
            "CTkLabel",
            _FakeLabel,
        ):
            screen._select(8)

        self.assertEqual(old_record.destroy_calls, 1)
        self.assertEqual(
            screen.triage_history_frame.winfo_children()[0].text,
            "Emergency case could not be loaded. Check the application log.",
        )
        self.assertNotEqual(
            screen.triage_history_frame.winfo_children()[0].text,
            "Loading triage history...",
        )

    def test_permission_error_loading_history_clears_all_records(self) -> None:
        service = Mock()
        service.find_case.return_value = self._case("ER-8")
        service.get_triage_history.side_effect = PermissionError(
            "sensitive authorization details"
        )
        screen = self._screen(service)

        with patch.object(
            emergency_intake_module.ctk,
            "CTkFrame",
            _FakeFrame,
        ), patch.object(
            emergency_intake_module.ctk,
            "CTkLabel",
            _FakeLabel,
        ):
            screen._select(8)

        self.assertEqual(
            screen.triage_history_frame.winfo_children()[0].text,
            "Triage access is not available for this case.",
        )
        self.assertEqual(screen.selected_case_id, 8)

    def test_history_failure_does_not_retain_previous_records(self) -> None:
        service = Mock()
        service.find_case.return_value = self._case("ER-8")
        service.get_triage_history.side_effect = sqlite3.Error("database detail")
        screen = self._screen(service)

        with patch.object(
            emergency_intake_module.ctk,
            "CTkFrame",
            _FakeFrame,
        ), patch.object(
            emergency_intake_module.ctk,
            "CTkLabel",
            _FakeLabel,
        ):
            screen._select(8)

        self.assertEqual(
            screen.triage_history_frame.winfo_children()[0].text,
            "Triage history could not be loaded. Check the application log.",
        )
        self.assertEqual(screen.selected_case_id, 8)

    def test_successful_case_switch_replaces_history(self) -> None:
        service = Mock()
        service.find_case.return_value = self._case("ER-8")
        first_history = (
            EmergencyTriageView(
                triage_history_id=1,
                emergency_case_id=7,
                sequence_no=1,
                previous_triage_category=None,
                new_triage_category="RED",
                change_reason="Initial",
                event_at="2026-01-01T10:00:00+00:00",
                recorded_at="2026-01-01T10:00:00+00:00",
                record_origin="application_event",
            ),
        )
        second_history = (
            EmergencyTriageView(
                triage_history_id=2,
                emergency_case_id=8,
                sequence_no=2,
                previous_triage_category="RED",
                new_triage_category="ORANGE",
                change_reason="Changed",
                event_at="2026-01-01T10:05:00+00:00",
                recorded_at="2026-01-01T10:05:00+00:00",
                record_origin="application_event",
            ),
        )
        service.get_triage_history.side_effect = [first_history, second_history]
        screen = self._screen(service)

        with patch.object(
            emergency_intake_module.ctk,
            "CTkFrame",
            _FakeFrame,
        ), patch.object(
            emergency_intake_module.ctk,
            "CTkLabel",
            _FakeLabel,
        ):
            screen._select(7)
            first_card = screen.triage_history_frame.winfo_children()[0]
            screen._select(8)

        children = screen.triage_history_frame.winfo_children()
        self.assertEqual(len(children), 1)
        self.assertIn("ORANGE — Very Urgent", children[0].children[0].text)
        self.assertEqual(first_card.destroy_calls, 1)
        self.assertEqual(screen.selected_case_id, 8)

    def test_selecting_same_case_again_destroys_previous_widgets(self) -> None:
        service = Mock()
        service.find_case.return_value = self._case("ER-8")
        service.get_triage_history.return_value = (
            EmergencyTriageView(
                triage_history_id=2,
                emergency_case_id=8,
                sequence_no=2,
                previous_triage_category="RED",
                new_triage_category="ORANGE",
                change_reason="Changed",
                event_at="2026-01-01T10:05:00+00:00",
                recorded_at="2026-01-01T10:05:00+00:00",
                record_origin="application_event",
            ),
        )
        screen = self._screen(service)

        with patch.object(
            emergency_intake_module.ctk,
            "CTkFrame",
            _FakeFrame,
        ), patch.object(
            emergency_intake_module.ctk,
            "CTkLabel",
            _FakeLabel,
        ):
            screen._select(8)
            first_card = screen.triage_history_frame.winfo_children()[0]
            screen._select(8)

        self.assertEqual(first_card.destroy_calls, 1)
        self.assertEqual(len(screen.triage_history_frame.winfo_children()), 1)

    def test_save_triage_uses_current_token_and_refreshes_history(self) -> None:
        service = Mock()
        service.update_triage.return_value = Mock()
        service.get_triage_history.return_value = ()
        screen = self._screen(service)
        screen.selected_case_id = 8
        screen.triage_reason.value = "Patient condition changed"
        screen.triage_category_menu.value = (
            EmergencyIntakeScreen.TRIAGE_CATEGORY_LABELS["ORANGE"]
        )

        with patch.object(
            emergency_intake_module.ctk,
            "CTkFrame",
            _FakeFrame,
        ), patch.object(
            emergency_intake_module.ctk,
            "CTkLabel",
            _FakeLabel,
        ):
            screen._save_triage()

        service.update_triage.assert_called_once_with(
            8,
            "ORANGE",
            "current-token",
            "Patient condition changed",
        )
        service.get_triage_history.assert_called_once_with(8, "current-token")
        self.assertEqual(screen.triage_reason.deleted, 1)
        screen.feedback.configure.assert_called_with(
            text="Triage assessment saved."
        )

    def test_save_triage_rejects_empty_and_whitespace_reason(self) -> None:
        for reason in ("", "   \n\t"):
            with self.subTest(reason=repr(reason)):
                service = Mock()
                screen = self._screen(service)
                screen.selected_case_id = 8
                screen.triage_reason.value = reason

                screen._save_triage()

                service.update_triage.assert_not_called()
                screen.feedback.configure.assert_called_with(
                    text="A triage change reason is required."
                )

    def test_save_triage_permission_error_is_safe(self) -> None:
        service = Mock()
        service.update_triage.side_effect = PermissionError(
            "internal authorization detail"
        )
        screen = self._screen(service)
        screen.selected_case_id = 8
        screen.triage_reason.value = "Reason"

        screen._save_triage()

        service.update_triage.assert_called_once()
        feedback = screen.feedback.configure.call_args.kwargs["text"]
        self.assertEqual(
            feedback,
            "Triage access is not available for this case.",
        )
        self.assertNotIn("internal authorization detail", feedback)

    def test_save_triage_closed_case_does_not_call_service(self) -> None:
        service = Mock()
        screen = self._screen(service)
        screen.selected_case_id = 8
        screen.selected_case_closed = True
        screen.triage_reason.value = "Reason"

        screen._save_triage()

        service.update_triage.assert_not_called()
        screen.feedback.configure.assert_called_with(
            text="A new triage assessment cannot be added to a closed case."
        )

    def test_save_triage_persistence_failure_is_safe(self) -> None:
        service = Mock()
        service.update_triage.side_effect = sqlite3.Error("raw SQL detail")
        screen = self._screen(service)
        screen.selected_case_id = 8
        screen.triage_reason.value = "Reason"

        screen._save_triage()

        feedback = screen.feedback.configure.call_args.kwargs["text"]
        self.assertNotIn("raw SQL detail", feedback)
        self.assertIn("could not be saved", feedback)

    def test_save_triage_does_not_repeat_while_saving(self) -> None:
        service = Mock()
        screen = self._screen(service)
        screen.selected_case_id = 8
        screen.triage_reason.value = "Reason"
        screen.triage_saving = True

        screen._save_triage()

        service.update_triage.assert_not_called()

    def test_saved_assessment_waits_for_history_refresh(self) -> None:
        service = Mock()
        service.update_triage.return_value = Mock()
        service.get_triage_history.side_effect = [
            sqlite3.Error("temporary read failure"),
            (),
        ]
        screen = self._screen(service)
        screen.selected_case_id = 8
        screen.triage_reason.value = "Reason"

        with patch.object(
            emergency_intake_module.ctk,
            "CTkLabel",
            _FakeLabel,
        ):
            screen._save_triage()

        service.update_triage.assert_called_once()
        self.assertEqual(screen.triage_reason.value, "")
        self.assertTrue(screen.triage_refresh_pending)
        self.assertEqual(
            screen.feedback.configure.call_args.kwargs["text"],
            "Assessment saved, but history could not be refreshed.",
        )
        self.assertEqual(screen.save_triage_button.states[-1], "disabled")

        screen._save_triage()
        service.update_triage.assert_called_once()

    def test_retry_history_does_not_resubmit_and_reenables_form(self) -> None:
        service = Mock()
        service.get_triage_history.return_value = ()
        screen = self._screen(service)
        screen.selected_case_id = 8
        screen.triage_refresh_pending = True

        with patch.object(
            emergency_intake_module.ctk,
            "CTkLabel",
            _FakeLabel,
        ):
            screen._retry_triage_history()

        service.update_triage.assert_not_called()
        service.get_triage_history.assert_called_once_with(8, "current-token")
        self.assertFalse(screen.triage_refresh_pending)
        self.assertEqual(screen.save_triage_button.states[-1], "normal")

    def test_case_switch_resets_reason_and_category(self) -> None:
        service = Mock()
        service.find_case.side_effect = PermissionError("not allowed")
        screen = self._screen(service)
        screen.selected_case_id = 7
        screen.triage_reason.value = "Case A reason"
        screen.triage_category_menu.value = (
            EmergencyIntakeScreen.TRIAGE_CATEGORY_LABELS["ORANGE"]
        )

        with patch.object(
            emergency_intake_module.ctk,
            "CTkLabel",
            _FakeLabel,
        ):
            screen._select(8)

        self.assertEqual(screen.triage_reason.value, "")
        self.assertEqual(
            screen.triage_category_menu.value,
            EmergencyIntakeScreen.TRIAGE_CATEGORY_LABELS["RED"],
        )
        self.assertIsNone(screen.selected_case_id)

    def test_closed_at_blocks_save_even_when_status_is_open(self) -> None:
        service = Mock()
        screen = self._screen(service)
        screen.selected_case_id = 8
        screen.selected_case_closed = True
        screen.triage_reason.value = "Reason"

        screen._save_triage()

        service.update_triage.assert_not_called()
        screen.feedback.configure.assert_called_with(
            text="A new triage assessment cannot be added to a closed case."
        )

    def test_history_failure_does_not_show_selection_success_feedback(self) -> None:
        service = Mock()
        service.find_case.return_value = self._case("ER-8")
        service.get_triage_history.side_effect = sqlite3.Error("read failure")
        screen = self._screen(service)

        with patch.object(
            emergency_intake_module.ctk,
            "CTkFrame",
            _FakeFrame,
        ), patch.object(
            emergency_intake_module.ctk,
            "CTkLabel",
            _FakeLabel,
        ):
            screen._select(8)

        self.assertEqual(
            screen.triage_history_frame.winfo_children()[0].text,
            "Triage history could not be loaded. Check the application log.",
        )
        screen.feedback.configure.assert_not_called()

    def test_select_clears_old_details_before_find_case(self) -> None:
        service = Mock()
        observed: list[tuple[object, object, object]] = []
        screen = self._screen(service)
        screen.selected_case_id = 7
        screen.triage_reason.value = "Case A reason"
        screen.triage_category_menu.value = (
            EmergencyIntakeScreen.TRIAGE_CATEGORY_LABELS["ORANGE"]
        )

        def find_case(case_id: int, token: str) -> None:
            observed.append(
                (
                    screen.selected_case_id,
                    screen.details.last_text,
                    screen.triage_reason.value,
                )
            )
            raise PermissionError("not allowed")

        service.find_case.side_effect = find_case
        screen.details = _RecordingDetails()

        with patch.object(
            emergency_intake_module.ctk,
            "CTkLabel",
            _FakeLabel,
        ):
            screen._select(8)

        self.assertEqual(observed, [(None, "Loading emergency case details...", "")])

    def test_retry_is_disabled_while_history_request_is_active(self) -> None:
        service = Mock()
        screen = self._screen(service)
        screen.selected_case_id = 8
        screen.triage_refresh_pending = True
        entered: list[bool] = []

        def load_history(case_id: int) -> bool:
            entered.append(screen.triage_retry_loading)
            screen._retry_triage_history()
            return True

        screen._load_triage_history = load_history
        screen._retry_triage_history()

        self.assertEqual(entered, [True])
        self.assertEqual(service.get_triage_history.call_count, 0)
        self.assertIn("disabled", screen.retry_triage_button.states)

    def test_repeated_retry_clicks_make_one_request(self) -> None:
        service = Mock()
        service.get_triage_history.return_value = ()
        screen = self._screen(service)
        screen.selected_case_id = 8
        screen.triage_refresh_pending = True
        screen.triage_retry_loading = True

        screen._retry_triage_history()

        service.get_triage_history.assert_not_called()
        self.assertTrue(screen.triage_refresh_pending)

    def test_retry_failure_preserves_pending_and_reenables_retry(self) -> None:
        service = Mock()
        service.get_triage_history.side_effect = sqlite3.Error("temporary failure")
        screen = self._screen(service)
        screen.selected_case_id = 8
        screen.triage_refresh_pending = True

        with patch.object(
            emergency_intake_module.ctk,
            "CTkLabel",
            _FakeLabel,
        ):
            screen._retry_triage_history()

        self.assertTrue(screen.triage_refresh_pending)
        self.assertFalse(screen.triage_retry_loading)
        self.assertEqual(screen.retry_triage_button.states[-1], "normal")
        self.assertEqual(screen.save_triage_button.states[-1], "disabled")

    def test_retry_persistence_failure_preserves_pending_and_does_not_save(
        self,
    ) -> None:
        service = Mock()
        service.get_triage_history.side_effect = PersistenceError(
            "temporary persistence failure"
        )
        screen = self._screen(service)
        screen.selected_case_id = 8
        screen.triage_refresh_pending = True

        with patch.object(
            emergency_intake_module.ctk,
            "CTkLabel",
            _FakeLabel,
        ):
            screen._retry_triage_history()

        self.assertTrue(screen.triage_refresh_pending)
        self.assertFalse(screen.triage_retry_loading)
        self.assertEqual(screen.save_triage_button.states[-1], "disabled")
        self.assertEqual(screen.retry_triage_button.states[-1], "normal")
        service.update_triage.assert_not_called()

    def test_unexpected_history_refresh_exception_is_safe_and_recoverable(
        self,
    ) -> None:
        service = Mock()
        service.get_triage_history.side_effect = RuntimeError(
            "internal database details"
        )
        screen = self._screen(service)
        screen.selected_case_id = 8
        screen.triage_refresh_pending = True
        old_record = _FakeChild(screen.triage_history_frame, "Case A record")

        with patch.object(
            emergency_intake_module.ctk,
            "CTkLabel",
            _FakeLabel,
        ):
            screen._retry_triage_history()

        self.assertFalse(screen.triage_retry_loading)
        self.assertTrue(screen.triage_refresh_pending)
        self.assertEqual(screen.retry_triage_button.states[-1], "normal")
        self.assertEqual(screen.save_triage_button.states[-1], "disabled")
        self.assertNotIn(old_record, screen.triage_history_frame.winfo_children())
        message = screen.triage_history_frame.winfo_children()[0].text
        self.assertNotIn("internal database details", message)
        self.assertNotIn("Triage assessment saved.", message)
        service.update_triage.assert_not_called()

    def test_initial_history_runtime_error_clears_old_history_safely(self) -> None:
        service = Mock()
        service.get_triage_history.side_effect = RuntimeError(
            "internal history details"
        )
        screen = self._screen(service)
        old_record = screen.triage_history_frame.winfo_children()[0]

        with patch.object(
            emergency_intake_module.ctk,
            "CTkLabel",
            _FakeLabel,
        ):
            loaded = screen._load_triage_history(8)

        self.assertFalse(loaded)
        self.assertEqual(old_record.destroy_calls, 1)
        message = screen.triage_history_frame.winfo_children()[0].text
        self.assertEqual(
            message,
            "Triage history could not be loaded. Check the application log.",
        )
        self.assertNotIn("internal history details", message)

    def test_unexpected_save_error_requires_history_verification(self) -> None:
        service = Mock()
        service.update_triage.side_effect = RuntimeError("internal write details")
        screen = self._screen(service)
        screen.selected_case_id = 8
        screen.triage_reason.value = "Keep this reason"

        screen._save_triage()

        self.assertTrue(screen.triage_refresh_pending)
        self.assertFalse(screen.triage_saving)
        self.assertEqual(screen.triage_reason.value, "Keep this reason")
        self.assertEqual(screen.save_triage_button.states[-1], "disabled")
        self.assertEqual(screen.retry_triage_button.states[-1], "normal")
        feedback = screen.feedback.configure.call_args.kwargs["text"]
        self.assertNotIn("internal write details", feedback)
        self.assertIn("outcome could not be confirmed", feedback)
        service.update_triage.assert_called_once()

        service.get_triage_history.return_value = ()
        with patch.object(
            emergency_intake_module.ctk,
            "CTkLabel",
            _FakeLabel,
        ):
            screen._retry_triage_history()

        self.assertFalse(screen.triage_refresh_pending)
        self.assertEqual(screen.save_triage_button.states[-1], "normal")
        service.update_triage.assert_called_once()

    def test_update_triage_persistence_error_preserves_reason(self) -> None:
        service = Mock()
        service.update_triage.side_effect = PersistenceError("write failure")
        screen = self._screen(service)
        screen.selected_case_id = 8
        screen.triage_reason.value = "Keep this reason"

        screen._save_triage()

        self.assertEqual(screen.triage_reason.value, "Keep this reason")
        self.assertNotIn("write failure", screen.feedback.configure.call_args.kwargs["text"])

    def test_update_triage_value_error_preserves_reason(self) -> None:
        service = Mock()
        service.update_triage.side_effect = ValueError("invalid category")
        screen = self._screen(service)
        screen.selected_case_id = 8
        screen.triage_reason.value = "Keep this reason"

        screen._save_triage()

        self.assertEqual(screen.triage_reason.value, "Keep this reason")
        self.assertEqual(
            screen.feedback.configure.call_args.kwargs["text"],
            "The emergency operation could not be completed.",
        )

    def test_select_blocks_closed_status_and_closed_at(self) -> None:
        for status, closed_at in (("Closed", None), ("Open", "2026-01-01T11:00:00Z")):
            with self.subTest(status=status, closed_at=closed_at):
                service = Mock()
                case = self._case("ER-closed")
                case.status = status
                case.closed_at = closed_at
                service.find_case.return_value = case
                service.get_triage_history.return_value = ()
                screen = self._screen(service)

                with patch.object(
                    emergency_intake_module.ctk,
                    "CTkFrame",
                    _FakeFrame,
                ), patch.object(
                    emergency_intake_module.ctk,
                    "CTkLabel",
                    _FakeLabel,
                ):
                    screen._select(8)
                    screen.triage_reason.value = "Reason"
                    screen._save_triage()

                service.update_triage.assert_not_called()
                self.assertEqual(screen.save_triage_button.states[-1], "disabled")


if __name__ == "__main__":
    unittest.main()
