"""Tests for role-specific dashboard navigation content."""

from io import BytesIO
import unittest

from PIL import Image

from models.enums import UserRole
from ui.dashboard import (
    dashboard_features_for,
    dashboard_quick_actions_for,
    dashboard_stat_keys_for,
)
from ui.icons import ICON_NAMES, _render_png, get_icon
from ui.localization import LocalizationManager
from ui.theme import ThemeManager


class DashboardFeatureTests(unittest.TestCase):
    def test_owner_and_admin_see_nonclinical_features_with_admin_assignment_access(
        self,
    ) -> None:
        owner_features = dashboard_features_for(UserRole.OWNER)
        admin_features = dashboard_features_for(UserRole.ADMIN)

        self.assertIn("assignments", {feature.key for feature in admin_features})
        self.assertNotIn("assignments", {feature.key for feature in owner_features})
        self.assertIn("manage_users", {feature.key for feature in owner_features})
        self.assertNotIn(
            "medical_records",
            {feature.key for feature in owner_features},
        )
        self.assertNotIn(
            "emergency_cases",
            {feature.key for feature in owner_features},
        )

    def test_doctor_features_are_limited_to_care_scope(self) -> None:
        features = dashboard_features_for(UserRole.DOCTOR)
        keys = {feature.key for feature in features}

        self.assertEqual(
            keys,
            {
                "schedule",
                "doctor_profile",
                "patients",
                "medical_records",
                "emergency_cases",
            },
        )
        self.assertNotIn("manage_users", keys)
        self.assertNotIn("audit", keys)

    def test_receptionist_features_exclude_clinical_content(self) -> None:
        features = dashboard_features_for(UserRole.RECEPTIONIST)
        keys = {feature.key for feature in features}

        self.assertEqual(
            keys,
            {"doctors", "patients", "appointments", "emergency_intake"},
        )
        self.assertNotIn("medical_records", keys)
        self.assertNotIn("emergency_cases", keys)

    def test_connected_dashboard_modules_follow_role_matrix(self) -> None:
        expected = {
            UserRole.OWNER: {
                "manage_users",
                "departments",
                "doctors",
                "patients",
                "appointments",
                "emergency_intake",
                "audit",
            },
            UserRole.ADMIN: {
                "manage_users",
                "departments",
                "assignments",
                "doctors",
                "patients",
                "appointments",
                "emergency_intake",
                "audit",
            },
            UserRole.DOCTOR: {
                "schedule",
                "doctor_profile",
                "patients",
                "medical_records",
                "emergency_cases",
            },
            UserRole.RECEPTIONIST: {
                "doctors",
                "patients",
                "appointments",
                "emergency_intake",
            },
        }
        for role in UserRole:
            with self.subTest(role=role):
                available = {
                    feature.key
                    for feature in dashboard_features_for(role)
                    if feature.available
                }
                self.assertEqual(available, expected[role])

    def test_care_assignments_are_admin_only(self) -> None:
        for role in (
            UserRole.OWNER,
            UserRole.DOCTOR,
            UserRole.RECEPTIONIST,
        ):
            with self.subTest(role=role):
                self.assertNotIn(
                    "assignments",
                    {
                        feature.key
                        for feature in dashboard_features_for(role)
                        if feature.available
                    },
                )

    def test_audit_log_is_available_to_owner_and_admin_only(self) -> None:
        for role in UserRole:
            with self.subTest(role=role):
                feature_keys = {
                    feature.key
                    for feature in dashboard_features_for(role)
                    if feature.available
                }
                if role in {UserRole.OWNER, UserRole.ADMIN}:
                    self.assertIn("audit", feature_keys)
                else:
                    self.assertNotIn("audit", feature_keys)

    def test_care_assignments_feature_is_localized(self) -> None:
        localization = LocalizationManager()
        self.assertEqual(
            localization.t("feature_assignments_title"),
            "Care assignments",
        )
        localization.set_language("ar")
        self.assertEqual(
            localization.t("feature_assignments_title"),
            "تعيينات الرعاية",
        )

    def test_dashboard_shell_strings_are_localized(self) -> None:
        localization = LocalizationManager()
        self.assertEqual(
            localization.t("dashboard_search_placeholder"),
            "Search workspaces",
        )
        self.assertEqual(localization.t("dashboard_role_owner"), "Owner")
        localization.set_language("ar")
        self.assertEqual(
            localization.t("dashboard_search_placeholder"),
            "ابحث في مساحات العمل",
        )
        self.assertEqual(localization.t("dashboard_role_owner"), "المالك")

    def test_theme_palette_matches_approved_light_and_dark_colors(self) -> None:
        self.assertEqual(
            ThemeManager.COLORS["light"],
            {
                "background": "#F2F5F9",
                "sidebar": "#FFFFFF",
                "card": "#FFFFFF",
                "card_muted": "#E6ECF1",
                "panel": "#FFFFFF",
                "border": "#E6ECF1",
                "text": "#142230",
                "muted": "#4F5F6F",
                "accent": "#0E7C86",
                "accent_hover": "#096B74",
                "on_primary": "#FFFFFF",
                "accent_text": "#FFFFFF",
                "accent_soft": "#E4F2F3",
                "success": "#1F7A52",
                "success_soft": "#E7F4ED",
                "warning": "#8A5A00",
                "warning_soft": "#FBF2DD",
                "error": "#B03030",
                "error_soft": "#F9E9E9",
            },
        )
        self.assertEqual(
            ThemeManager.COLORS["dark"],
            {
                "background": "#0A1118",
                "sidebar": "#0A1118",
                "card": "#121C26",
                "card_muted": "#1B2935",
                "panel": "#121C26",
                "border": "#223140",
                "text": "#E6EDF3",
                "muted": "#A9B8C6",
                "accent": "#2BB5C0",
                "accent_hover": "#269FA8",
                "on_primary": "#06262A",
                "accent_text": "#06262A",
                "accent_soft": "#15343A",
                "success": "#5CD39B",
                "success_soft": "#17392E",
                "warning": "#F0BC5A",
                "warning_soft": "#3A3020",
                "error": "#F28585",
                "error_soft": "#3B2528",
            },
        )

    def test_dashboard_stat_cards_follow_existing_role_access(self) -> None:
        expected = {
            UserRole.OWNER: {
                "patients",
                "doctors",
                "appointments_today",
                "open_emergencies",
            },
            UserRole.ADMIN: {
                "patients",
                "doctors",
                "appointments_today",
                "open_emergencies",
            },
            UserRole.DOCTOR: {
                "patients",
                "appointments_today",
                "open_emergencies",
            },
            UserRole.RECEPTIONIST: {
                "patients",
                "doctors",
                "appointments_today",
                "open_emergencies",
            },
        }
        for role, expected_keys in expected.items():
            with self.subTest(role=role):
                self.assertEqual(set(dashboard_stat_keys_for(role)), expected_keys)

    def test_quick_actions_only_include_available_role_features(self) -> None:
        expected = {
            UserRole.OWNER: ("patients", "appointments", "emergency_intake"),
            UserRole.ADMIN: ("patients", "appointments", "emergency_intake"),
            UserRole.DOCTOR: ("schedule", "patients", "emergency_cases"),
            UserRole.RECEPTIONIST: (
                "patients",
                "appointments",
                "emergency_intake",
            ),
        }
        for role, expected_keys in expected.items():
            with self.subTest(role=role):
                actions = dashboard_quick_actions_for(role)
                self.assertEqual(
                    tuple(feature.key for feature in actions),
                    expected_keys,
                )
                self.assertLessEqual(len(actions), 3)
                self.assertTrue(all(feature.available for feature in actions))

    def test_required_dashboard_icons_render_transparent_pngs(self) -> None:
        self.assertEqual(
            set(ICON_NAMES),
            {
                "home",
                "patients",
                "doctors",
                "departments",
                "appointments",
                "emergency",
                "assignments",
                "audit",
                "settings",
                "sign_out",
                "search",
                "bell",
                "plus",
                "moon",
                "sun",
            },
        )
        for icon_name in ICON_NAMES:
            with self.subTest(icon=icon_name):
                png = _render_png(icon_name, "#0E7C86", 18)
                with Image.open(BytesIO(png)) as image:
                    self.assertEqual(image.size, (18, 18))
                    self.assertEqual(image.mode, "RGBA")
                    self.assertEqual(image.getpixel((0, 0))[3], 0)

    def test_icon_factory_caches_success_and_falls_back_on_failure(self) -> None:
        first = get_icon("home", 18)
        self.assertIsNotNone(first)
        self.assertIs(get_icon("home", 18), first)
        self.assertIsNone(get_icon("unknown", 18))

    def test_dashboard_panels_are_localized(self) -> None:
        localization = LocalizationManager()
        self.assertEqual(
            localization.t("dashboard_quick_actions"),
            "Quick actions",
        )
        self.assertEqual(
            localization.t("dashboard_stat_appointments_today"),
            "Appointments today",
        )
        localization.set_language("ar")
        self.assertEqual(
            localization.t("dashboard_quick_actions"),
            "إجراءات سريعة",
        )
        self.assertEqual(
            localization.t("dashboard_stat_appointments_today"),
            "مواعيد اليوم",
        )


if __name__ == "__main__":
    unittest.main()
