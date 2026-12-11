"""Shared visual design tokens for all CustomTkinter screens."""

import customtkinter as ctk


FONT_FAMILY = "Segoe UI"
ARABIC_FONT_FAMILY = FONT_FAMILY
FONT_FALLBACK = "Segoe UI"
ARABIC_FONT_FALLBACK = FONT_FALLBACK
FONT_SIZES = {
    "caption": 12,
    "secondary": 13,
    "body": 14,
    "heading": 18,
    "title": 26,
}
RADIUS = {
    "small": 8,
    "medium": 12,
    "large": 16,
}
SPACING = {
    "xs": 4,
    "sm": 8,
    "md": 16,
    "lg": 24,
    "xl": 32,
}
COLORS = {
    "navy": "#0B1726",
    "sidebar": "#10243A",
    "panel": "#10243A",
    "card": "#14263B",
    "card_hover": "#1B334D",
    "accent": "#1769AA",
    "accent_hover": "#2B82C8",
    "light_blue": "#EAF3FA",
    "white": "#FFFFFF",
    "text": "#FFFFFF",
    "muted": "#A9B8C6",
    "success": "#16A085",
    "warning": "#F39C12",
    "error": "#E05252",
}
THEME_COLORS = {
    "background": ("#F2F5F9", "#0A1118"),
    "sidebar": ("#FFFFFF", "#0A1118"),
    "panel": ("#FFFFFF", "#121C26"),
    "card": ("#FFFFFF", "#121C26"),
    "card_hover": ("#E6ECF1", "#1B2935"),
    "border": ("#E6ECF1", "#223140"),
    "text": ("#142230", "#E6EDF3"),
    "muted": ("#4F5F6F", "#A9B8C6"),
    "accent": ("#0E7C86", "#2BB5C0"),
    "accent_hover": ("#096B74", "#269FA8"),
    "on_primary": ("#FFFFFF", "#06262A"),
    "accent_text": ("#FFFFFF", "#06262A"),
    "accent_soft": ("#E4F2F3", "#15343A"),
    "success": ("#1F7A52", "#5CD39B"),
    "success_soft": ("#E7F4ED", "#17392E"),
    "warning": ("#8A5A00", "#F0BC5A"),
    "warning_soft": ("#FBF2DD", "#3A3020"),
    "error": ("#B03030", "#F28585"),
    "error_soft": ("#F9E9E9", "#3B2528"),
}


def font(
    size: int,
    *,
    weight: str = "normal",
    language: str = "en",
) -> ctk.CTkFont:
    family = ARABIC_FONT_FAMILY if language == "ar" else FONT_FAMILY
    size = max(size, FONT_SIZES["caption"])
    if weight == "bold" and FONT_SIZES["heading"] > size >= 14:
        size = FONT_SIZES["heading"]
    return ctk.CTkFont(
        family=family,
        size=size,
        weight=weight,
    )


def ui_font(
    size: int,
    *,
    weight: str = "normal",
    language: str = "en",
) -> ctk.CTkFont:
    """Return the product font for the active interface language."""
    return font(size, weight=weight, language=language)


def style_button(button: ctk.CTkButton, *, primary: bool = True) -> None:
    button.configure(
        height=36,
        corner_radius=RADIUS["small"],
        fg_color=THEME_COLORS["accent"] if primary else THEME_COLORS["card"],
        hover_color=(
            THEME_COLORS["accent_hover"]
            if primary
            else THEME_COLORS["card_hover"]
        ),
        text_color=(
            THEME_COLORS["on_primary"]
            if primary
            else THEME_COLORS["text"]
        ),
        text_color_disabled=(
            THEME_COLORS["on_primary"]
            if primary
            else THEME_COLORS["muted"]
        ),
        font=font(FONT_SIZES["secondary"], weight="bold" if primary else "normal"),
    )


def style_entry(entry: ctk.CTkEntry) -> None:
    entry.configure(
        height=38,
        corner_radius=RADIUS["small"],
        border_width=1,
        border_color=THEME_COLORS["border"],
        text_color=THEME_COLORS["text"],
        placeholder_text_color=THEME_COLORS["muted"],
        font=font(FONT_SIZES["secondary"]),
    )


def style_panel(panel: ctk.CTkFrame) -> None:
    panel.configure(
        fg_color=THEME_COLORS["panel"],
        corner_radius=RADIUS["medium"],
        border_width=1,
        border_color=THEME_COLORS["border"],
    )
