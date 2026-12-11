"""Tests for medical-record UI actions without creating a Tk window."""

from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from models import MedicalRecord, MedicalRecordVersion
from ui.localization import LocalizationManager
from ui.screens.medical_records import MedicalRecordScreen


class _MessageLabel:
    def __init__(self) -> None:
        self.options: dict[str, object] = {}

    def configure(self, **kwargs: object) -> None:
        self.options.update(kwargs)


class _TextBox:
    def __init__(self, value: str = "") -> None:
        self.value = value
        self.state = "normal"

    def configure(self, **kwargs: object) -> None:
        if "state" in kwargs:
            self.state = str(kwargs["state"])

    def delete(self, _start: str, _end: str) -> None:
        self.value = ""

    def insert(self, _position: str, value: str) -> None:
        self.value = value

    def get(self, *_args: str) -> str:
        return self.value


class _Entry:
    def __init__(self, value: str = "") -> None:
        self.value = value

    def get(self) -> str:
        return self.value

    def delete(self, _start: int, _end: str) -> None:
        self.value = ""

    def configure(self, **_kwargs: object) -> None:
        pass


class _Menu:
    def __init__(self, value: str = "Diagnosis") -> None:
        self.value = value

    def get(self) -> str:
        return self.value

    def set(self, value: str) -> None:
        self.value = value


class MedicalRecordScreenTests(unittest.TestCase):
    def _screen(self, language: str = "en") -> MedicalRecordScreen:
        screen = MedicalRecordScreen.__new__(MedicalRecordScreen)
        screen.session = SimpleNamespace(session_token="doctor-token")
        screen.localization = LocalizationManager(language)
        screen.medical_record_service = Mock()
        screen.patient_service = Mock()
        screen.doctor_service = Mock()
        screen.selected_patient_id = 42
        screen.selected_record = None
        screen.doctor_id = 7
        screen._record_mode = "create"
        screen.editor = _TextBox("New clinical note")
        screen.viewer = _TextBox()
        screen._clinical_textboxes = [screen.viewer, screen.editor]
        screen._history_textboxes = []
        screen.appointment_id = _Entry()
        screen.record_type = _Menu()
        screen.save_button = Mock()
        screen.amend_button = Mock()
        screen.history_button = Mock()
        screen.message = _MessageLabel()
        screen.show_message = lambda label, message, *, error: label.configure(
            text=message,
            error=error,
        )
        screen.reset_search = Mock()
        screen._record_type_from_label = lambda _label: "Diagnosis"
        screen._confirm_amendment = Mock(return_value=True)
        return screen

    def test_create_reports_success_only_after_service_returns(self) -> None:
        screen = self._screen()
        screen.medical_record_service.create.return_value = SimpleNamespace(
            medical_record_id=None
        )

        screen.save_record()

        screen.medical_record_service.create.assert_called_once_with(
            "doctor-token",
            42,
            "Diagnosis",
            "New clinical note",
            appointment_id=None,
        )
        self.assertEqual(
            screen.message.options["text"],
            screen.localization.t("medical_records_created"),
        )
        self.assertFalse(screen.message.options["error"])

    def test_permission_error_is_translated_in_arabic(self) -> None:
        screen = self._screen(language="ar")
        screen.medical_record_service.create.side_effect = PermissionError(
            "Medical-record access is not permitted."
        )

        screen.save_record()

        self.assertEqual(
            screen.message.options["text"],
            screen.localization.t("medical_records_permission_denied"),
        )
        self.assertTrue(screen.message.options["error"])

    def test_amendment_is_disabled_for_records_by_another_doctor(self) -> None:
        screen = self._screen()
        screen.viewer = _TextBox("Old content")
        screen.editor = _TextBox("Draft")
        screen._clinical_textboxes = [screen.viewer, screen.editor]
        screen.appointment_id = _Entry()
        screen.save_button = Mock()
        screen._clear_history = Mock()
        screen._record_buttons = {}
        screen.medical_record_service.find_by_id.return_value = MedicalRecord(
            medical_record_id=90,
            patient_id=42,
            doctor_id=8,
            record_type="Diagnosis",
            record_content="Private clinical detail",
        )

        screen.select_record(90)

        screen.amend_button.configure.assert_called_with(state="disabled")
        screen.begin_amendment()
        screen.medical_record_service.amend.assert_not_called()
        self.assertEqual(
            screen.message.options["text"],
            screen.localization.t("medical_records_permission_denied"),
        )

    def test_author_can_amend_after_confirmation_and_history_is_requested(self) -> None:
        screen = self._screen()
        screen._record_mode = "amend"
        screen.selected_record = MedicalRecord(
            medical_record_id=90,
            patient_id=42,
            doctor_id=7,
            record_type="Diagnosis",
            record_content="Previous note",
        )
        screen.medical_record_service.amend.return_value = SimpleNamespace(
            medical_record_id=None
        )

        screen.save_record()

        screen._confirm_amendment.assert_called_once()
        screen.medical_record_service.amend.assert_called_once_with(
            "doctor-token",
            90,
            "Diagnosis",
            "New clinical note",
        )

        version = MedicalRecordVersion(
            medical_record_id=90,
            patient_id_snapshot=42,
            doctor_id_snapshot=7,
            appointment_id_snapshot=None,
            record_type_snapshot="Diagnosis",
            record_content_snapshot="Previous note",
            created_at_snapshot="2030-01-01T10:00:00Z",
            updated_at_snapshot="2030-01-01T10:00:00Z",
            is_amended_snapshot=False,
            modified_by_user_id=7,
            modified_at="2030-01-02T10:00:00Z",
        )
        screen.selected_record = MedicalRecord(
            medical_record_id=90,
            patient_id=42,
            doctor_id=7,
            record_type="Diagnosis",
            record_content="New clinical note",
        )
        screen._clear_history = Mock()
        screen._add_history_version = Mock()
        screen.medical_record_service.list_versions.return_value = SimpleNamespace(
            items=[version]
        )

        screen.show_history()

        screen.medical_record_service.list_versions.assert_called_once_with(
            "doctor-token",
            90,
            limit=25,
            offset=0,
        )
        screen._add_history_version.assert_called_once_with(version)

    def test_changing_record_clears_the_editor_and_replaces_viewer_content(self) -> None:
        screen = self._screen()
        screen.viewer = _TextBox("Old selected record")
        screen.editor = _TextBox("Unsaved clinical draft")
        screen._clinical_textboxes = [screen.viewer, screen.editor]
        screen.appointment_id = _Entry()
        screen._clear_history = Mock()
        screen._record_buttons = {}
        screen.medical_record_service.find_by_id.return_value = MedicalRecord(
            medical_record_id=91,
            patient_id=42,
            doctor_id=7,
            record_type="Diagnosis",
            record_content="New selected record",
        )

        screen.select_record(91)

        self.assertEqual(screen.viewer.value, "New selected record")
        self.assertEqual(screen.editor.value, "")


if __name__ == "__main__":
    unittest.main()
