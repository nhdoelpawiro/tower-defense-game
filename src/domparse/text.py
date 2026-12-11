"""Fonts, text measurement and positioned text fragments."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from .boxmodel import font_size
from .dom import Element
from .units import to_px


@dataclass(frozen=True)
class FontSpec:
    family: str = "sans-serif"
    size: float = 16.0
    bold: bool = False
    italic: bool = False


class TextMeasurer(Protocol):
    """Anything that can measure text: pass one to `layout(..., measurer=)`."""

    def text_width(self, text: str, font: FontSpec) -> float: ...

    def font_height(self, font: FontSpec) -> float: ...


class ApproxMeasurer:
    """Font-free estimate: each character is `char_width` em wide.

    Used when no real measurer is given (e.g. no pygame, or in tests).
    """

    def __init__(self, char_width: float = 0.5, height: float = 1.0) -> None:
        self.char_width = char_width
        self.height = height

    def text_width(self, text: str, font: FontSpec) -> float:
        bold = 1.1 if font.bold else 1.0
        return len(text) * font.size * self.char_width * bold

    def font_height(self, font: FontSpec) -> float:
        return font.size * self.height


@dataclass
class TextFragment:
    """A run of text on one line, in one element's style."""

    x: float
    y: float
    w: float
    h: float
    text: str
    font: FontSpec
    element: Element
    letter_spacing: float = 0.0  # extra px after each character


def font_from_style(style: dict[str, str]) -> FontSpec:
    # the whole fallback list, e.g. "inter,segoe ui,arial,sans-serif": the backend picks
    family = ",".join(
        name.strip().strip("\"'").lower()
        for name in style.get("font-family", "sans-serif").split(",")
        if name.strip().strip("\"'")
    )
    weight = style.get("font-weight", "normal").strip().lower()
    bold = weight in ("bold", "bolder") or (weight.isdigit() and int(weight) >= 600)
    italic = style.get("font-style", "normal").strip().lower() in ("italic", "oblique")
    return FontSpec(family or "sans-serif", font_size(style), bold, italic)


def letter_spacing(style: dict[str, str], font: FontSpec) -> float:
    value = style.get("letter-spacing", "normal").strip().lower()
    if value == "normal":
        return 0.0
    return to_px(value, None, font.size) or 0.0


def line_height(style: dict[str, str], font: FontSpec, measurer: TextMeasurer) -> float:
    value = style.get("line-height", "normal").strip().lower()
    if value == "normal":
        return max(font.size * 1.2, measurer.font_height(font))
    try:
        return float(value) * font.size  # unitless multiplier
    except ValueError:
        px = to_px(value, font.size, font.size)
        return px if px is not None and px >= 0 else font.size * 1.2
