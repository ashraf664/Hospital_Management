"""Tests for localized UI settings and non-sensitive persistence."""

import tempfile
import unittest
import ast
from pathlib import Path
from unittest.mock import Mock, patch

from ui.styles import FONT_SIZES, THEME_COLORS, font, style_button, style_entry
from ui.localization import LocalizationManager
from ui.preferences import PreferencesStore
from ui.theme import ThemeManager


class LocalizationTests(unittest.TestCase):
    def test_english_and_arabic_dictionaries_have_matching_keys(self) -> None:
        self.assertEqual(
            set(LocalizationManager._TEXT["en"]),
            set(LocalizationManager._TEXT["ar"]),
        )

    def test_language_switches_text_and_direction(self) -> None:
        localization = LocalizationManager()
        self.assertEqual(localization.t("sign_out"), "Sign out")
        self.assertFalse(localization.is_rtl)

        localization.set_language("ar")

        self.assertEqual(localization.t("sign_out"), "تسجيل الخروج")
        self.assertTrue(localization.is_rtl)

    def test_invalid_language_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            LocalizationManager().set_language("fr")


class ThemeTests(unittest.TestCase):
    def test_theme_modes_expose_distinct_design_tokens(self) -> None:
        theme = ThemeManager("dark")
        dark_background = theme.color("background")
        theme.set_mode("light")
        self.assertNotEqual(dark_background, theme.color("background"))
        self.assertEqual(theme.mode, "light")

    @staticmethod
    def _contrast_ratio(foreground: str, background: str) -> float:
        def luminance(color: str) -> float:
            channels = (
                int(color[index:index + 2], 16) / 255
                for index in (1, 3, 5)
            )
            linear = (
                value / 12.92
                if value <= 0.04045
                else ((value + 0.055) / 1.055) ** 2.4
                for value in channels
            )
            red, green, blue = linear
            return 0.2126 * red + 0.7152 * green + 0.0722 * blue

        high, low = sorted(
            (luminance(foreground), luminance(background)),
            reverse=True,
        )
        return (high + 0.05) / (low + 0.05)

    def test_on_primary_colors_meet_contrast_for_accent_and_hover_fills(self) -> None:
        for index, mode in enumerate(("light", "dark")):
            colors = ThemeManager.COLORS[mode]
            with self.subTest(mode=mode):
                self.assertEqual(
                    THEME_COLORS["on_primary"][index],
                    colors["on_primary"],
                )
                self.assertEqual(colors["accent_text"], colors["on_primary"])
                self.assertEqual(
                    THEME_COLORS["accent_text"][index],
                    colors["on_primary"],
                )
                for fill_name in ("accent", "accent_hover"):
                    self.assertGreaterEqual(
                        self._contrast_ratio(
                            colors["on_primary"],
                            colors[fill_name],
                        ),
                        4.5,
                    )

        button = Mock()
        with patch("ui.styles.font", return_value=Mock()):
            style_button(button)
        options = button.configure.call_args.kwargs
        self.assertEqual(options["text_color"], THEME_COLORS["on_primary"])
        self.assertEqual(
            options["text_color_disabled"],
            THEME_COLORS["on_primary"],
        )

    def test_muted_colors_meet_contrast_against_cards_and_backgrounds(self) -> None:
        for index, mode in enumerate(("light", "dark")):
            colors = ThemeManager.COLORS[mode]
            with self.subTest(mode=mode):
                self.assertEqual(THEME_COLORS["muted"][index], colors["muted"])
                for surface in ("card", "background"):
                    self.assertGreaterEqual(
                        self._contrast_ratio(colors["muted"], colors[surface]),
                        4.5,
                    )
                    self.assertGreaterEqual(
                        self._contrast_ratio(
                            THEME_COLORS["muted"][index],
                            THEME_COLORS[surface][index],
                        ),
                        4.5,
                    )

    def test_ui_ctkfont_sizes_never_fall_below_caption_minimum(self) -> None:
        ui_root = Path(__file__).resolve().parents[3] / "ui"
        small_sizes: list[tuple[str, int]] = []
        for path in ui_root.rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                if not (
                    isinstance(node.func, ast.Attribute)
                    and node.func.attr == "CTkFont"
                ):
                    continue
                for keyword in node.keywords:
                    if (
                        keyword.arg == "size"
                        and isinstance(keyword.value, ast.Constant)
                        and isinstance(keyword.value.value, int)
                        and keyword.value.value < FONT_SIZES["caption"]
                    ):
                        small_sizes.append((str(path), keyword.value.value))
        self.assertEqual(small_sizes, [])

    def test_font_scale_is_identical_for_english_and_arabic(self) -> None:
        with patch("ui.styles.ctk.CTkFont") as create_font:
            font(10, language="en")
            english_options = create_font.call_args.kwargs
            font(10, language="ar")
            arabic_options = create_font.call_args.kwargs

        self.assertEqual(english_options["size"], FONT_SIZES["caption"])
        self.assertEqual(arabic_options["size"], FONT_SIZES["caption"])
        self.assertEqual(english_options["family"], "Segoe UI")
        self.assertEqual(arabic_options["family"], "Segoe UI")

    def test_entry_placeholder_uses_the_central_muted_color(self) -> None:
        entry = Mock()
        with patch("ui.styles.font", return_value=Mock()):
            style_entry(entry)

        self.assertEqual(
            entry.configure.call_args.kwargs["placeholder_text_color"],
            THEME_COLORS["muted"],
        )


class PreferencesTests(unittest.TestCase):
    def test_preferences_are_scoped_by_user_and_exclude_credentials(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "preferences.json"
            store = PreferencesStore(path)
            store.save(7, language="ar", appearance="light")

            self.assertEqual(
                store.load(7),
                {"language": "ar", "appearance": "light"},
            )
            self.assertEqual(store.load(8), {})
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("password", text.lower())
            self.assertNotIn("token", text.lower())

    def test_corrupt_preferences_fall_back_without_affecting_database(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "preferences.json"
            path.write_text("{not-json", encoding="utf-8")
            self.assertEqual(PreferencesStore(path).load(1), {})


if __name__ == "__main__":
    unittest.main()
