"""Screen replacement tests without creating a Tk window."""

from types import MethodType, SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import ui.app as app_module
from models.enums import UserRole
from ui.app import HospitalManagementApp
from ui.dashboard import dashboard_features_for


_SCREEN_CONSTRUCTORS = (
    "UserManagementScreen",
    "DepartmentDirectoryScreen",
    "AssignmentScreen",
    "DoctorDirectoryScreen",
    "AppointmentScreen",
    "PatientDirectoryScreen",
    "EmergencyIntakeScreen",
    "MedicalRecordScreen",
    "AuditLogScreen",
)


class _ScreenFrame:
    def __init__(self, parent: object) -> None:
        self.parent = parent
        self.is_packed = False
        self.destroyed = False
        parent.children.append(self)

    def destroy(self) -> None:
        self.destroyed = True
        self.parent.children.remove(self)

    def pack(self, **options: object) -> None:
        self.is_packed = True
        self.pack_options = options

    def winfo_exists(self) -> bool:
        return not self.destroyed


class _FakeApp:
    def __init__(self, role: UserRole) -> None:
        self.children: list[_ScreenFrame] = []
        self.session = SimpleNamespace(
            role=role,
            user_id=17,
            session_token="navigation-test-token",
        )
        self.current_screen = None
        self.localization = Mock()
        self.theme = Mock()
        self.preferences = Mock()
        self.authentication = Mock()
        self.user_administration = Mock()
        self.department_service = Mock()
        self.doctor_service = Mock()
        self.patient_service = Mock()
        self.appointment_service = Mock()
        self.assignment_service = Mock()
        self.emergency_case_service = Mock()
        self.medical_record_service = Mock()
        self.audit_service = Mock()
        self._show_dashboard = Mock()
        self._logout = Mock()
        self._open_feature = MethodType(
            HospitalManagementApp._open_feature,
            self,
        )
        self._replace_screen = MethodType(
            HospitalManagementApp._replace_screen,
            self,
        )


class ScreenNavigationTests(unittest.TestCase):
    def test_feature_screens_replace_each_other_without_overlap(self) -> None:
        for role in UserRole:
            with self.subTest(role=role):
                app = _FakeApp(role)

                def create_screen(parent: object, *_args: object, **_kwargs: object) -> _ScreenFrame:
                    return _ScreenFrame(parent)

                patches = [
                    patch.object(
                        app_module,
                        constructor_name,
                        side_effect=create_screen,
                    )
                    for constructor_name in _SCREEN_CONSTRUCTORS
                ]
                for constructor_patch in patches:
                    constructor_patch.start()
                try:
                    feature_keys = [
                        feature.key
                        for feature in dashboard_features_for(role)
                        if feature.available
                    ]
                    previous = None
                    for _ in range(3):
                        for feature_key in feature_keys:
                            app._open_feature(feature_key)
                            current = app.current_screen

                            self.assertIsInstance(current, _ScreenFrame)
                            self.assertTrue(current.winfo_exists())
                            self.assertTrue(current.is_packed)
                            self.assertEqual(
                                current.pack_options,
                                {"fill": "both", "expand": True},
                            )
                            self.assertEqual(app.children, [current])
                            if previous is not None:
                                self.assertTrue(previous.destroyed)
                                self.assertFalse(previous.winfo_exists())
                            previous = current
                finally:
                    for constructor_patch in reversed(patches):
                        constructor_patch.stop()


if __name__ == "__main__":
    unittest.main()
