"""Cached line icons rendered as transparent PNGs for CustomTkinter."""

from functools import lru_cache
from io import BytesIO
import logging
from typing import Literal

import customtkinter as ctk

from ui.theme import ThemeManager


_LOGGER = logging.getLogger(__name__)


IconName = Literal[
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
]

ICON_NAMES: tuple[IconName, ...] = (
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
)


def _render_png(icon_name: str, color: str, size: int) -> bytes:
    from PIL import Image, ImageDraw

    scale = 4
    image = Image.new("RGBA", (24 * scale, 24 * scale), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    stroke = 2 * scale

    def point(x: int, y: int) -> tuple[int, int]:
        return x * scale, y * scale

    def line(points: tuple[tuple[int, int], ...]) -> None:
        draw.line(
            [point(x, y) for x, y in points],
            fill=color,
            width=stroke,
            joint="curve",
        )

    def outline(box: tuple[int, int, int, int]) -> None:
        draw.ellipse(
            tuple(value * scale for value in box),
            outline=color,
            width=stroke,
        )

    if icon_name == "home":
        line(((3, 11), (12, 4), (21, 11)))
        line(((6, 10), (6, 20), (18, 20), (18, 10)))
        line(((10, 20), (10, 14), (14, 14), (14, 20)))
    elif icon_name == "patients":
        outline((9, 3, 15, 9))
        outline((2, 7, 7, 12))
        outline((17, 7, 22, 12))
        line(((5, 20), (6, 16), (9, 13), (15, 13), (18, 16), (19, 20)))
        line(((1, 20), (2, 16), (5, 14)))
        line(((23, 20), (22, 16), (19, 14)))
    elif icon_name == "doctors":
        outline((3, 3, 16, 16))
        line(((6, 20), (7, 17), (12, 15), (16, 17)))
        line(((18, 7), (22, 7)))
        line(((20, 5), (20, 9)))
    elif icon_name == "departments":
        line(((4, 21), (4, 4), (20, 4), (20, 21), (4, 21)))
        line(((9, 8), (9, 10)))
        line(((15, 8), (15, 10)))
        line(((9, 14), (9, 16)))
        line(((15, 14), (15, 16)))
        line(((10, 21), (10, 18), (14, 18), (14, 21)))
    elif icon_name == "appointments":
        line(((4, 6), (20, 6), (20, 21), (4, 21), (4, 6)))
        line(((4, 10), (20, 10)))
        line(((8, 3), (8, 8)))
        line(((16, 3), (16, 8)))
        outline((7, 12, 9, 14))
        outline((15, 12, 17, 14))
        outline((7, 16, 9, 18))
    elif icon_name == "emergency":
        line(((12, 3), (21, 20), (3, 20), (12, 3)))
        line(((12, 9), (12, 14)))
        outline((11, 16, 13, 18))
    elif icon_name == "assignments":
        outline((3, 4, 10, 11))
        outline((14, 13, 21, 20))
        line(((8, 9), (16, 15)))
        line(((16, 9), (8, 15)))
    elif icon_name == "audit":
        line(((7, 4), (17, 4), (20, 7), (20, 21), (4, 21), (4, 4), (7, 4)))
        line(((8, 10), (16, 10)))
        line(((8, 14), (16, 14)))
        line(((8, 18), (13, 18)))
        line(((16, 4), (16, 8), (20, 8)))
    elif icon_name == "settings":
        outline((7, 7, 17, 17))
        line(((12, 2), (12, 5)))
        line(((12, 19), (12, 22)))
        line(((2, 12), (5, 12)))
        line(((19, 12), (22, 12)))
        line(((5, 5), (7, 7)))
        line(((17, 17), (19, 19)))
        line(((19, 5), (17, 7)))
        line(((7, 17), (5, 19)))
    elif icon_name == "sign_out":
        line(((13, 4), (20, 4), (20, 20), (13, 20)))
        line(((3, 12), (15, 12)))
        line(((10, 7), (15, 12), (10, 17)))
    elif icon_name == "search":
        outline((3, 3, 15, 15))
        line(((14, 14), (21, 21)))
    elif icon_name == "bell":
        line(
            (
                (5, 17),
                (7, 15),
                (7, 10),
                (8, 6),
                (12, 4),
                (16, 6),
                (17, 10),
                (17, 15),
                (19, 17),
                (5, 17),
            )
        )
        line(((10, 20), (12, 21), (14, 20)))
    elif icon_name == "plus":
        line(((12, 4), (12, 20)))
        line(((4, 12), (20, 12)))
    elif icon_name == "moon":
        draw.arc(
            (4 * scale, 3 * scale, 20 * scale, 21 * scale),
            45,
            315,
            fill=color,
            width=stroke,
        )
        line(((15, 4), (12, 7), (11, 12), (13, 17), (18, 19)))
    elif icon_name == "sun":
        outline((8, 8, 16, 16))
        line(((12, 2), (12, 5)))
        line(((12, 19), (12, 22)))
        line(((2, 12), (5, 12)))
        line(((19, 12), (22, 12)))
        line(((5, 5), (7, 7)))
        line(((17, 17), (19, 19)))
        line(((19, 5), (17, 7)))
        line(((7, 17), (5, 19)))
    else:
        raise ValueError(f"Unknown icon: {icon_name}")

    png = BytesIO()
    image.resize((size, size), Image.Resampling.LANCZOS).save(png, format="PNG")
    return png.getvalue()


def _load_png(png: bytes):
    from PIL import Image

    with Image.open(BytesIO(png)) as image:
        return image.convert("RGBA")


@lru_cache(maxsize=128)
def _cached_icon(
    icon_name: str,
    size: int,
    light_color: str,
    dark_color: str,
) -> ctk.CTkImage:
    return ctk.CTkImage(
        light_image=_load_png(_render_png(icon_name, light_color, size)),
        dark_image=_load_png(_render_png(icon_name, dark_color, size)),
        size=(size, size),
    )


def get_icon(
    icon_name: str,
    size: int = 18,
    color_name: str = "accent",
) -> ctk.CTkImage | None:
    """Return a cached themed icon, or None so callers can keep text labels."""
    try:
        if type(size) is not int or size <= 0:
            return None
        light_color = ThemeManager.COLORS["light"][color_name]
        dark_color = ThemeManager.COLORS["dark"][color_name]
        return _cached_icon(icon_name, size, light_color, dark_color)
    except Exception:
        _LOGGER.exception("Could not load dashboard icon %r.", icon_name)
        return None
