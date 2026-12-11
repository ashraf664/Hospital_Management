"""Tests for localized department status and error presentation."""

from types import SimpleNamespace
import unittest

from ui.localization import LocalizationManager
from ui.screens.directories import (
    DepartmentDirectoryScreen,
    DoctorDirectoryScreen,
    PatientDirectoryScreen,
)


class DepartmentLocalizationTests(unittest.TestCase):
    def _screen(self) -> DepartmentDirectoryScreen:
        screen = DepartmentDirectoryScreen.__new__(
            DepartmentDirectoryScreen
        )
        screen.master = SimpleNamespace(
            localization=LocalizationManager("ar")
        )
        return screen

    def test_arabic_department_status_labels(self) -> None:
        screen = self._screen()

        self.assertEqual(screen._department_status_label(True), "نشط")
        self.assertEqual(
            screen._department_status_label(False),
            "غير نشط",
        )

    def test_arabic_department_error_mapping_and_generic_fallback(self) -> None:
        screen = self._screen()

        self.assertEqual(
            screen._error_message(ValueError("name must not be empty.")),
            "أدخل اسم القسم.",
        )
        self.assertEqual(
            screen._error_message(
                PermissionError("The requested operation is not permitted.")
            ),
            "ليست لديك صلاحية إدارة الأقسام.",
        )
        self.assertEqual(
            screen._error_message(ValueError("unexpected service error")),
            "تعذر إكمال إجراء القسم.",
        )


class DoctorLocalizationTests(unittest.TestCase):
    def _screen(self) -> DoctorDirectoryScreen:
        screen = DoctorDirectoryScreen.__new__(DoctorDirectoryScreen)
        screen.master = SimpleNamespace(
            localization=LocalizationManager("ar")
        )
        return screen

    def test_arabic_doctor_status_and_known_error_mapping(self) -> None:
        screen = self._screen()

        self.assertEqual(screen._doctor_status_label(True), "نشط")
        self.assertEqual(
            screen._doctor_status_label(False),
            "غير نشط",
        )
        self.assertEqual(
            screen._error_message(
                ValueError("An active department is required.")
            ),
            "اختر قسمًا نشطًا.",
        )
        self.assertEqual(
            screen._error_message(
                ValueError("This user already has a doctor profile.")
            ),
            "هذا الحساب مرتبط بالفعل بملف طبيب.",
        )
        self.assertEqual(
            screen._error_message(
                ValueError("A linked, active Doctor account is required.")
            ),
            "اختر حسابًا نشطًا بدور طبيب.",
        )
        self.assertEqual(
            screen._error_message(
                PermissionError("The requested operation is not permitted.")
            ),
            "ليست لديك صلاحية إدارة ملف هذا الطبيب.",
        )

    def test_unknown_doctor_error_uses_translated_fallback(self) -> None:
        screen = self._screen()

        self.assertEqual(
            screen._error_message(ValueError("unexpected service error")),
            "تعذر إكمال إجراء الطبيب.",
        )


class PatientLocalizationTests(unittest.TestCase):
    def _screen(self) -> PatientDirectoryScreen:
        screen = PatientDirectoryScreen.__new__(PatientDirectoryScreen)
        screen.master = SimpleNamespace(
            localization=LocalizationManager("ar")
        )
        return screen

    def test_arabic_patient_status_labels(self) -> None:
        screen = self._screen()

        self.assertEqual(screen._patient_status_label(True), "نشط")
        self.assertEqual(
            screen._patient_status_label(False),
            "غير نشط",
        )

    def test_arabic_patient_error_mapping_and_generic_fallback(self) -> None:
        screen = self._screen()

        self.assertEqual(
            screen._error_message(
                ValueError("date_of_birth must use YYYY-MM-DD format.")
            ),
            "أدخل تاريخ الميلاد بالتنسيق YYYY-MM-DD.",
        )
        self.assertEqual(
            screen._error_message(
                PermissionError("Patient access is not permitted.")
            ),
            "ليست لديك صلاحية إدارة البيانات الديموغرافية لهؤلاء المرضى.",
        )
        self.assertEqual(
            screen._error_message(
                ValueError("Patient is already deactivated.")
            ),
            "تم إلغاء تنشيط المريض بالفعل.",
        )
        self.assertEqual(
            screen._error_message(ValueError("unexpected service error")),
            "تعذر إكمال إجراء المريض.",
        )


if __name__ == "__main__":
    unittest.main()
