"""Role-specific dashboard screen."""

from collections.abc import Callable

import customtkinter as ctk

from models.enums import UserRole
from services.session import AuthenticatedSession
from ui.dashboard import (
    dashboard_features_for,
    dashboard_quick_actions_for,
    dashboard_stat_keys_for,
)
from ui.icons import get_icon
from ui.localization import LocalizationManager
from ui.styles import FONT_SIZES, font, style_button
from ui.theme import ThemeManager


_FEATURE_ICON_NAMES = {
    "manage_users": "patients",
    "departments": "departments",
    "doctors": "doctors",
    "patients": "patients",
    "appointments": "appointments",
    "emergency_intake": "emergency",
    "audit": "audit",
    "schedule": "appointments",
    "doctor_profile": "doctors",
    "medical_records": "audit",
    "emergency_cases": "emergency",
    "assignments": "assignments",
}


class DashboardScreen(ctk.CTkFrame):
    def __init__(
        self,
        master: ctk.CTk,
        session: AuthenticatedSession,
        on_logout: Callable[[], None],
        on_open_feature: Callable[[str], None],
        on_settings: Callable[[], None],
        on_toggle_language: Callable[[], None],
        on_toggle_theme: Callable[[], None],
        localization: LocalizationManager,
        theme: ThemeManager,
        get_stats: Callable[[], dict[str, int | str | None]],
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self.session = session
        self.on_logout = on_logout
        self.on_open_feature = on_open_feature
        self.on_settings = on_settings
        self.on_toggle_language = on_toggle_language
        self.on_toggle_theme = on_toggle_theme
        self.localization = localization
        self.theme = theme
        self.get_stats = get_stats
        self._features = dashboard_features_for(self.session.role)
        self._visible_stat_keys = list(
            dashboard_stat_keys_for(self.session.role)
        )
        self._feature_cards: list[
            tuple[ctk.CTkFrame, ctk.CTkLabel, ctk.CTkLabel]
        ] = []
        self._stats_cards: dict[str, ctk.CTkFrame] = {}
        self._stat_value_labels: dict[str, ctk.CTkLabel] = {}
        self._feature_layout_id: str | None = None
        self._stats_layout_id: str | None = None
        self._build()

    def _build(self) -> None:
        background = self.theme.color("background")
        self.configure(fg_color=background)
        self._rtl_sticky = "e" if self.localization.is_rtl else "w"
        self._text_justify = "right" if self.localization.is_rtl else "left"
        shell = ctk.CTkFrame(self, fg_color=background, corner_radius=0)
        shell.pack(fill="both", expand=True, padx=16, pady=16)
        sidebar_column = 1 if self.localization.is_rtl else 0
        content_column = 0 if self.localization.is_rtl else 1
        shell.grid_columnconfigure(sidebar_column, weight=0, minsize=280)
        shell.grid_columnconfigure(content_column, weight=1)
        shell.grid_rowconfigure(0, weight=1)

        self._build_sidebar(shell)

        content = ctk.CTkFrame(shell, fg_color="transparent", corner_radius=0)
        content.grid(
            row=0,
            column=content_column,
            sticky="nsew",
            padx=(16, 0) if not self.localization.is_rtl else (0, 16),
        )
        content.grid_rowconfigure(1, weight=1)
        content.grid_columnconfigure(0, weight=1)
        self._build_header(content)

        body = ctk.CTkScrollableFrame(
            content,
            fg_color="transparent",
            corner_radius=0,
        )
        body.grid(row=1, column=0, sticky="nsew", pady=(16, 0))
        body.grid_columnconfigure(0, weight=1)
        self._body = body
        welcome = ctk.CTkFrame(
            body,
            fg_color=self.theme.color("card"),
            corner_radius=18,
            border_width=1,
            border_color=self.theme.color("border"),
        )
        welcome.grid(row=0, column=0, sticky="ew", pady=(0, 16))
        welcome.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            welcome,
            text=self.localization.t("welcome", username=self.session.username),
            text_color=self.theme.color("text"),
            justify=self._text_justify,
            anchor=self._rtl_sticky,
            font=font(FONT_SIZES["title"], weight="bold", language=self.localization.language),
        ).grid(
            row=0,
            column=0,
            sticky="ew",
            padx=24,
            pady=(20, 4),
        )
        ctk.CTkLabel(
            welcome,
            text=self.localization.t(
                "workspace_hint",
                role=self._role_label(),
            ),
            text_color=self.theme.color("muted"),
            justify=self._text_justify,
            anchor=self._rtl_sticky,
            wraplength=760,
            font=font(FONT_SIZES["secondary"], language=self.localization.language),
        ).grid(
            row=1,
            column=0,
            sticky="ew",
            padx=22,
            pady=(0, 18),
        )

        self._build_stats(body)
        self._build_quick_actions(body)

        ctk.CTkLabel(
            body,
            text=self.localization.t("workspaces"),
            text_color=self.theme.color("text"),
            anchor=self._rtl_sticky,
            font=font(FONT_SIZES["heading"], weight="bold", language=self.localization.language),
        ).grid(row=3, column=0, sticky=self._rtl_sticky, pady=(4, 4))
        cards = ctk.CTkFrame(
            body,
            corner_radius=16,
            fg_color="transparent",
        )
        cards.grid(row=4, column=0, sticky="nsew")
        self._cards = cards

        for feature in self._features:
            feature_title = self.localization.t(
                f"feature_{feature.key}_title"
            )
            card = ctk.CTkFrame(
                cards,
                corner_radius=18,
                fg_color=(
                    self.theme.color("card")
                    if feature.available
                    else self.theme.color("card_muted")
                ),
                border_width=1,
                border_color=self.theme.color("border"),
            )
            card.grid_columnconfigure(0, weight=1)
            icon_name = _FEATURE_ICON_NAMES.get(feature.key, "home")
            feature_icon = get_icon(icon_name, 18)
            icon = ctk.CTkLabel(
                card,
                text="" if feature_icon is not None else feature_title[:1],
                image=feature_icon,
                text_color=self.theme.color("accent"),
                font=font(FONT_SIZES["caption"], weight="bold", language=self.localization.language),
            )
            title = ctk.CTkLabel(
                card,
                text=feature_title,
                anchor=self._rtl_sticky,
                justify=self._text_justify,
                text_color=self.theme.color("text"),
                font=font(FONT_SIZES["heading"], weight="bold", language=self.localization.language),
                wraplength=260,
            )
            description = ctk.CTkLabel(
                card,
                text=self.localization.t(
                    (
                        f"feature_{feature.key}_description_doctor"
                        if self.session.role is UserRole.DOCTOR
                        and feature.key == "patients"
                        else f"feature_{feature.key}_description"
                    )
                ),
                anchor="ne" if self.localization.is_rtl else "nw",
                justify=self._text_justify,
                text_color=self.theme.color("muted"),
                font=font(FONT_SIZES["caption"], language=self.localization.language),
                wraplength=260,
            )

            if feature.available:
                action = ctk.CTkButton(
                    card,
                    text=self.localization.t("open_workspace"),
                    command=lambda key=feature.key: self.on_open_feature(key),
                )
                style_button(action)
                action.configure(height=32, corner_radius=10)
            else:
                action = ctk.CTkLabel(
                    card,
                    text=self.localization.t("coming_soon"),
                    text_color=self.theme.color("muted"),
                    font=font(FONT_SIZES["caption"], language=self.localization.language),
                )
            icon.grid(row=0, column=0, padx=18, pady=(16, 0), sticky=self._rtl_sticky)
            title.grid(row=1, column=0, padx=18, pady=(5, 6), sticky="ew")
            description.grid(row=2, column=0, padx=18, pady=(0, 8), sticky="ew")
            action.grid(
                row=3,
                column=0,
                padx=18,
                pady=(0, 14),
                sticky="ew" if feature.available else self._rtl_sticky,
            )
            self._feature_cards.append((card, title, description))

        cards.bind("<Configure>", self._schedule_feature_layout, add="+")
        self._schedule_feature_layout()

        if self.session.role in {UserRole.OWNER, UserRole.ADMIN}:
            ctk.CTkLabel(
                body,
                text=(
                    self.localization.t("administrative_notice")
                ),
                text_color=self.theme.color("muted"),
                font=font(FONT_SIZES["caption"], language=self.localization.language),
            ).grid(row=5, column=0, sticky=self._rtl_sticky, pady=(12, 0))
        self._connection_status_label = ctk.CTkLabel(
            body,
            text="",
            text_color=self.theme.color("muted"),
            font=font(FONT_SIZES["caption"], language=self.localization.language),
        )
        self._connection_status_label.grid(
            row=6,
            column=0,
            sticky=self._rtl_sticky,
            pady=(12, 0),
        )
        self.after(50, self._load_stats)

    def _build_stats(self, parent: ctk.CTkFrame) -> None:
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        self._stats_frame = frame
        labels = (
            (
                "patients",
                "stat_patients",
                "dashboard_stat_patients_caption",
                "patients",
                "accent",
            ),
            (
                "doctors",
                "dashboard_stat_active_doctors",
                "dashboard_stat_active_doctors_caption",
                "doctors",
                "success",
            ),
            (
                "appointments_today",
                "dashboard_stat_appointments_today",
                "dashboard_stat_appointments_today_caption",
                "appointments",
                "warning",
            ),
            (
                "open_emergencies",
                "dashboard_stat_open_emergencies",
                "dashboard_stat_open_emergencies_caption",
                "emergency",
                "error",
            ),
        )
        for key, title_key, caption_key, icon_name, color_name in labels:
            if key not in self._visible_stat_keys:
                continue
            card = ctk.CTkFrame(
                frame,
                fg_color=self.theme.color("card"),
                corner_radius=18,
                border_width=1,
                border_color=self.theme.color("border"),
            )
            chip_column = 1 if self.localization.is_rtl else 0
            content_column = 0 if self.localization.is_rtl else 1
            card.grid_columnconfigure(content_column, weight=1)
            chip = ctk.CTkFrame(
                card,
                width=42,
                height=42,
                fg_color=self.theme.color(f"{color_name}_soft"),
                corner_radius=13,
            )
            chip.grid(
                row=0,
                column=chip_column,
                rowspan=3,
                padx=(12, 0) if self.localization.is_rtl else (14, 12),
                pady=14,
            )
            chip.grid_propagate(False)
            icon = get_icon(icon_name, 20, color_name)
            title = self.localization.t(title_key)
            ctk.CTkLabel(
                chip,
                text="" if icon is not None else title[:1],
                image=icon,
                text_color=self.theme.color(color_name),
                font=font(15, weight="bold", language=self.localization.language),
            ).place(relx=0.5, rely=0.5, anchor="center")
            ctk.CTkLabel(
                card,
                text=title,
                text_color=self.theme.color("muted"),
                anchor=self._rtl_sticky,
                font=font(FONT_SIZES["caption"], language=self.localization.language),
            ).grid(
                row=0,
                column=content_column,
                sticky="ew",
                padx=(14, 12) if self.localization.is_rtl else (0, 14),
                pady=(12, 0),
            )
            value_label = ctk.CTkLabel(
                card,
                text="—",
                text_color=self.theme.color("text"),
                anchor=self._rtl_sticky,
                font=font(24, weight="bold", language=self.localization.language),
            )
            value_label.grid(
                row=1,
                column=content_column,
                sticky="ew",
                padx=(14, 12) if self.localization.is_rtl else (0, 14),
                pady=(0, 0),
            )
            self._stat_value_labels[key] = value_label
            ctk.CTkLabel(
                card,
                text=self.localization.t(caption_key),
                text_color=self.theme.color("muted"),
                anchor=self._rtl_sticky,
                font=font(FONT_SIZES["caption"], language=self.localization.language),
            ).grid(
                row=2,
                column=content_column,
                sticky="ew",
                padx=(14, 12) if self.localization.is_rtl else (0, 14),
                pady=(0, 12),
            )
            self._stats_cards[key] = card
        frame.bind("<Configure>", self._schedule_stats_layout, add="+")
        self._schedule_stats_layout()

    def _build_quick_actions(self, parent: ctk.CTkFrame) -> None:
        panel = ctk.CTkFrame(
            parent,
            fg_color=self.theme.color("card"),
            corner_radius=18,
            border_width=1,
            border_color=self.theme.color("border"),
        )
        panel.grid(row=2, column=0, sticky="ew", pady=(0, 12))
        panel.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            panel,
            text=self.localization.t("dashboard_quick_actions"),
            text_color=self.theme.color("text"),
            anchor=self._rtl_sticky,
            font=font(FONT_SIZES["heading"], weight="bold", language=self.localization.language),
        ).grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 8))

        actions = ctk.CTkFrame(panel, fg_color="transparent")
        actions.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 12))
        quick_actions = dashboard_quick_actions_for(self.session.role)
        for index, feature in enumerate(quick_actions):
            column = (
                len(quick_actions) - index - 1
                if self.localization.is_rtl
                else index
            )
            actions.grid_columnconfigure(column, weight=1)
            icon = get_icon("plus", 18, "on_primary")
            action_button = ctk.CTkButton(
                actions,
                text=self.localization.t(f"feature_{feature.key}_title"),
                image=icon,
                compound="right" if self.localization.is_rtl else "left",
                command=lambda key=feature.key: self.on_open_feature(key),
            )
            style_button(action_button)
            action_button.configure(height=38, corner_radius=11)
            action_button.grid(
                row=0,
                column=column,
                sticky="ew",
                padx=4,
            )

    def _load_stats(self) -> None:
        if not self.winfo_exists():
            return
        stats = self.get_stats()
        for key, label in self._stat_value_labels.items():
            value = stats.get(key)
            if value is None:
                self._stats_cards[key].grid_remove()
                if key in self._visible_stat_keys:
                    self._visible_stat_keys.remove(key)
                continue
            label.configure(text=str(value))
        self._schedule_stats_layout()
        connected = stats.get("connection") == "connected"
        self._connection_status_label.configure(
            text=(
                "●  " + self.localization.t("database_connected")
                if connected
                else "●  " + self.localization.t("database_unavailable")
            ),
            text_color=(
                self.theme.color("success")
                if connected
                else self.theme.color("error")
            ),
        )

    def _schedule_feature_layout(self, _event: object | None = None) -> None:
        if self._feature_layout_id is None:
            self._feature_layout_id = self.after_idle(
                self._relayout_feature_cards
            )

    def _relayout_feature_cards(self) -> None:
        self._feature_layout_id = None
        width = self._cards.winfo_width()
        if width <= 1:
            return
        columns = max(1, min(3, (width - 16) // 230))
        for column in range(3):
            self._cards.grid_columnconfigure(
                column,
                weight=1 if column < columns else 0,
            )
        for index, (card, title, description) in enumerate(self._feature_cards):
            row, column = divmod(index, columns)
            card.grid(
                row=row,
                column=column,
                padx=8,
                pady=8,
                sticky="nsew",
            )
            card_width = max(180, (width - (columns + 1) * 16) // columns)
            wraplength = max(150, card_width - 36)
            title.configure(wraplength=wraplength)
            description.configure(wraplength=wraplength)

    def _schedule_stats_layout(self, _event: object | None = None) -> None:
        if self._stats_layout_id is None:
            self._stats_layout_id = self.after_idle(
                self._relayout_stats_cards
            )

    def _relayout_stats_cards(self) -> None:
        self._stats_layout_id = None
        width = self._stats_frame.winfo_width()
        cards = [
            self._stats_cards[key]
            for key in self._visible_stat_keys
            if key in self._stats_cards
        ]
        if width <= 1 or not cards:
            return
        columns = max(1, min(len(cards), (width - 10) // 180))
        for column in range(4):
            self._stats_frame.grid_columnconfigure(
                column,
                weight=1 if column < columns else 0,
            )
        for index, card in enumerate(cards):
            row, column = divmod(index, columns)
            card.grid(
                row=row,
                column=column,
                padx=5,
                pady=4,
                sticky="nsew",
            )

    def _build_header(self, parent: ctk.CTkFrame) -> None:
        header = ctk.CTkFrame(
            parent,
            fg_color=self.theme.color("card"),
            height=72,
            corner_radius=18,
            border_width=1,
            border_color=self.theme.color("border"),
        )
        header.grid(row=0, column=0, sticky="ew")
        search_column = 2 if self.localization.is_rtl else 0
        profile_column = 0 if self.localization.is_rtl else 2
        header.grid_columnconfigure(search_column, weight=1)
        search_area = ctk.CTkFrame(header, fg_color="transparent")
        search_area.grid(
            row=0,
            column=search_column,
            sticky="ew",
            padx=14,
            pady=14,
        )
        search_area.grid_columnconfigure(0 if not self.localization.is_rtl else 1, weight=1)
        search = ctk.CTkEntry(
            search_area,
            placeholder_text=self.localization.t(
                "dashboard_search_placeholder"
            ),
            height=40,
            width=260,
            corner_radius=12,
            border_color=self.theme.color("border"),
            fg_color=self.theme.color("background"),
            text_color=self.theme.color("text"),
            placeholder_text_color=self.theme.color("muted"),
            font=font(FONT_SIZES["secondary"], language=self.localization.language),
        )
        search_icon = get_icon("search", 18, "muted")
        search_icon_label = ctk.CTkLabel(
            search_area,
            text=(
                ""
                if search_icon is not None
                else self.localization.t("dashboard_search_label")
            ),
            image=search_icon,
            text_color=self.theme.color("muted"),
        )
        search_icon_label.grid(
            row=0,
            column=0 if self.localization.is_rtl else 1,
            padx=(12, 0) if not self.localization.is_rtl else (0, 12),
        )
        search.grid(
            row=0,
            column=1 if self.localization.is_rtl else 0,
            sticky="ew",
        )

        controls = ctk.CTkFrame(header, fg_color="transparent")
        controls.grid(
            row=0,
            column=1,
            sticky="e" if not self.localization.is_rtl else "w",
            pady=14,
        )
        ctk.CTkButton(
            controls,
            text=self.localization.t("language"),
            width=84,
            height=36,
            corner_radius=10,
            fg_color=self.theme.color("background"),
            hover_color=self.theme.color("card_muted"),
            text_color=self.theme.color("text"),
            command=self.on_toggle_language,
        ).pack(side="right" if self.localization.is_rtl else "left", padx=3)
        ctk.CTkButton(
            controls,
            text=self.localization.t(
                "dark_mode" if self.theme.mode == "light" else "light_mode"
            ),
            image=get_icon("moon" if self.theme.mode == "light" else "sun", 18),
            compound="right" if self.localization.is_rtl else "left",
            width=112,
            height=36,
            corner_radius=10,
            fg_color=self.theme.color("background"),
            hover_color=self.theme.color("card_muted"),
            text_color=self.theme.color("text"),
            command=self.on_toggle_theme,
        ).pack(side="right" if self.localization.is_rtl else "left", padx=3)

        profile = ctk.CTkFrame(header, fg_color="transparent")
        profile.grid(
            row=0,
            column=profile_column,
            sticky="ew",
            padx=(14, 8) if self.localization.is_rtl else (8, 14),
        )
        ctk.CTkLabel(
            profile,
            text=self.session.username,
            text_color=self.theme.color("text"),
            anchor=self._rtl_sticky,
            font=font(FONT_SIZES["secondary"], weight="bold", language=self.localization.language),
        ).pack(anchor=self._rtl_sticky, fill="x")
        ctk.CTkLabel(
            profile,
            text=self._role_label(),
            text_color=self.theme.color("muted"),
            anchor=self._rtl_sticky,
            font=font(FONT_SIZES["caption"], language=self.localization.language),
        ).pack(anchor=self._rtl_sticky, fill="x")

    def _build_sidebar(self, parent: ctk.CTkFrame) -> None:
        sidebar = ctk.CTkFrame(
            parent,
            width=280,
            fg_color=self.theme.color("card"),
            corner_radius=22,
            border_width=1,
            border_color=self.theme.color("border"),
        )
        sidebar.grid(
            row=0,
            column=1 if self.localization.is_rtl else 0,
            sticky="nsew",
        )
        sidebar.grid_propagate(False)
        sidebar.grid_rowconfigure(1, weight=1)
        sidebar.grid_columnconfigure(0, weight=1)
        brand = ctk.CTkFrame(sidebar, fg_color="transparent")
        brand.grid(row=0, column=0, sticky="ew", padx=16, pady=(20, 24))
        ctk.CTkLabel(
            brand,
            text=self.localization.t("app_short_name"),
            text_color=self.theme.color("accent"),
            anchor=self._rtl_sticky,
            font=font(25, weight="bold", language=self.localization.language),
        ).pack(anchor=self._rtl_sticky)
        ctk.CTkLabel(
            brand,
            text=self.localization.t("app_name"),
            text_color=self.theme.color("muted"),
            anchor=self._rtl_sticky,
            justify=self._text_justify,
            wraplength=240,
            font=font(FONT_SIZES["caption"], language=self.localization.language),
        ).pack(anchor=self._rtl_sticky, fill="x", pady=(2, 0))

        navigation = ctk.CTkFrame(sidebar, fg_color="transparent")
        navigation.grid(row=1, column=0, sticky="new", padx=10)
        overview = ctk.CTkFrame(
            navigation,
            fg_color=self.theme.color("accent"),
            corner_radius=12,
        )
        overview.pack(fill="x", padx=2, pady=(0, 8))
        ctk.CTkLabel(
            overview,
            text=self.localization.t("overview"),
            image=get_icon("home", 18, "on_primary"),
            compound="right" if self.localization.is_rtl else "left",
            anchor=self._rtl_sticky,
            text_color=self.theme.color("on_primary"),
            font=font(FONT_SIZES["secondary"], weight="bold", language=self.localization.language),
        ).pack(fill="x", padx=12, pady=12)
        for feature in self._features:
            feature_title = self.localization.t(
                f"feature_{feature.key}_title"
            )
            feature_icon = get_icon(
                _FEATURE_ICON_NAMES.get(feature.key, "home"),
                18,
            )
            button = ctk.CTkButton(
                navigation,
                text=(
                    feature_title
                    if self.localization.is_rtl
                    else feature_title
                ) if feature_icon is not None else f"{feature.icon}  {feature_title}",
                image=feature_icon,
                compound="right" if self.localization.is_rtl else "left",
                anchor=self._rtl_sticky,
                height=42,
                corner_radius=12,
                fg_color="transparent",
                hover_color=self.theme.color("card_muted"),
                text_color=(
                    self.theme.color("text")
                    if feature.available
                    else self.theme.color("muted")
                ),
                font=font(FONT_SIZES["caption"], language=self.localization.language),
                state="normal" if feature.available else "disabled",
                command=lambda key=feature.key: self.on_open_feature(key),
            )
            button.pack(fill="x", padx=2, pady=3)

        actions = ctk.CTkFrame(sidebar, fg_color="transparent")
        actions.grid(row=2, column=0, sticky="ew", padx=10, pady=(12, 14))
        ctk.CTkButton(
            actions,
            text=self.localization.t("settings"),
            image=get_icon("settings", 18),
            compound="right" if self.localization.is_rtl else "left",
            anchor=self._rtl_sticky,
            height=40,
            corner_radius=12,
            fg_color="transparent",
            hover_color=self.theme.color("card_muted"),
            text_color=self.theme.color("text"),
            font=font(FONT_SIZES["caption"], language=self.localization.language),
            command=self.on_settings,
        ).pack(fill="x", padx=2, pady=(0, 4))
        ctk.CTkButton(
            actions,
            text=self.localization.t("sign_out"),
            image=get_icon("sign_out", 18, "error"),
            compound="right" if self.localization.is_rtl else "left",
            height=30,
            corner_radius=12,
            fg_color="transparent",
            hover_color=self.theme.color("card_muted"),
            text_color=self.theme.color("error"),
            font=font(FONT_SIZES["caption"], language=self.localization.language),
            command=self.on_logout,
        ).pack(fill="x", padx=2, pady=4)

    def _role_label(self) -> str:
        role_keys = {
            UserRole.OWNER: "dashboard_role_owner",
            UserRole.ADMIN: "user_management_role_admin",
            UserRole.DOCTOR: "user_management_role_doctor",
            UserRole.RECEPTIONIST: "user_management_role_receptionist",
        }
        return self.localization.t(role_keys[self.session.role])
