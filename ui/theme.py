"""Application-wide CustomTkinter theme management."""

import customtkinter as ctk


class ThemeManager:
    MODES = ("light", "dark")

    COLORS = {
        "light": {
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
        "dark": {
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
    }

    def __init__(self, mode: str = "dark") -> None:
        self._mode = mode if mode in self.MODES else "dark"
        self.apply()

    @property
    def mode(self) -> str:
        return self._mode

    def set_mode(self, mode: str) -> None:
        if mode not in self.MODES:
            raise ValueError(f"Unsupported appearance mode: {mode!r}")
        self._mode = mode
        self.apply()

    def apply(self) -> None:
        ctk.set_appearance_mode(self._mode)

    def color(self, name: str) -> str:
        return self.COLORS[self._mode].get(name, self.COLORS[self._mode]["text"])
