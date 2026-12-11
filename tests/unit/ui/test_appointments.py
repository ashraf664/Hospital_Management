"""Tests for localized appointment status display and service values."""

from types import SimpleNamespace
import unittest

from ui.localization import LocalizationManager
from ui.screens.appointments import AppointmentScreen


class AppointmentLocalizationTests(unittest.TestCase):
    def _screen(self, language: str) -> AppointmentScreen:
        screen = AppointmentScreen.__new__(AppointmentScreen)
        screen.master = SimpleNamespace(
            localization=LocalizationManager(language)
        )
        screen.service = SimpleNamespace(
            STATUSES=(
                "Scheduled",
                "Confirmed",
                "Checked In",
                "In Progress",
                "Completed",
                "Cancelled",
                "No Show",
            )
        )
        return screen

    def test_translated_status_maps_back_to_original_service_value(self) -> None:
        screen = self._screen("ar")

        self.assertEqual(screen._status_label("Cancelled"), "ملغي")
        self.assertEqual(screen._internal_status("ملغي"), "Cancelled")
        self.assertEqual(screen._internal_status("No Show"), "No Show")
        self.assertEqual(screen._internal_status("no show"), "no show")


if __name__ == "__main__":
    unittest.main()
