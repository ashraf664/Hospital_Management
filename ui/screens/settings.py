"""Language and appearance preferences screen."""

import customtkinter as ctk

from ui.localization import LocalizationManager
from ui.preferences import PreferencesStore
from ui.theme import ThemeManager
from ui.styles import COLORS, font, style_button, style_panel


class SettingsScreen(ctk.CTkFrame):
    def __init__(
        self,
        master: ctk.CTk,
        localization: LocalizationManager,
        theme: ThemeManager,
        preferences: PreferencesStore,
        user_id: int,
        on_back,
    ) -> None:
        super().__init__(master, fg_color=COLORS["navy"])
        self.localization = localization
        self.theme = theme
        self.preferences = preferences
        self.user_id = user_id
        self.on_back = on_back
        self._build()

    def _build(self) -> None:
        rtl = self.localization.is_rtl
        card = ctk.CTkFrame(self, corner_radius=18)
        style_panel(card)
        card.place(relx=0.5, rely=0.45, anchor="center")
        card.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            card,
            text=self.localization.t("settings"),
            text_color=COLORS["text"],
            font=font(26, weight="bold"),
        ).grid(row=0, column=0, padx=42, pady=(30, 20), sticky="e" if rtl else "w")
        ctk.CTkLabel(
            card,
            text=self.localization.t("language"),
        ).grid(row=1, column=0, padx=42, pady=(4, 3), sticky="e" if rtl else "w")
        self.language = ctk.CTkOptionMenu(
            card,
            values=[self.localization.t("english"), self.localization.t("arabic")],
        )
        self.language.set(
            self.localization.t("arabic")
            if self.localization.is_rtl
            else self.localization.t("english")
        )
        self.language.grid(row=2, column=0, padx=42, pady=(0, 12), sticky="ew")
        ctk.CTkLabel(
            card,
            text=self.localization.t("appearance"),
        ).grid(row=3, column=0, padx=42, pady=(4, 3), sticky="e" if rtl else "w")
        self.appearance = ctk.CTkOptionMenu(
            card,
            values=[
                self.localization.t("light_mode"),
                self.localization.t("dark_mode"),
            ],
        )
        self.appearance.set(
            self.localization.t("light_mode")
            if self.theme.mode == "light"
            else self.localization.t("dark_mode")
        )
        self.appearance.grid(row=4, column=0, padx=42, pady=(0, 18), sticky="ew")
        self.feedback = ctk.CTkLabel(card, text="")
        self.feedback.grid(row=5, column=0, padx=42, pady=(0, 8))
        save_button = ctk.CTkButton(
            card,
            text=self.localization.t("save"),
            command=self._save,
        )
        save_button.grid(row=6, column=0, padx=42, pady=(0, 10), sticky="ew")
        style_button(save_button)
        back_button = ctk.CTkButton(
            card,
            text=self.localization.t("overview"),
            fg_color="transparent",
            border_width=1,
            command=self.on_back,
        )
        back_button.grid(row=7, column=0, padx=42, pady=(0, 30), sticky="ew")
        style_button(back_button, primary=False)

    def _save(self) -> None:
        language = (
            "ar"
            if self.language.get() == self.localization.t("arabic")
            else "en"
        )
        appearance = (
            "light"
            if self.appearance.get() == self.localization.t("light_mode")
            else "dark"
        )
        self.theme.set_mode(appearance)
        self.preferences.save(
            self.user_id,
            language=language,
            appearance=appearance,
        )
        self.localization.set_language(language)
        self.on_back()
