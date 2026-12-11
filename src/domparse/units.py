"""Convert CSS lengths to pixels."""
from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache

from . import calc

_LENGTH = re.compile(r"(-?(?:\d+\.?\d*|\.\d+))(px|%|em|rem|vw|vh|vmin|vmax|pt)?")
FONT_KEYWORDS = {
    "xx-small": 9.0, "x-small": 10.0, "small": 13.0, "medium": 16.0,
    "large": 18.0, "x-large": 24.0, "xx-large": 32.0,
}
BORDER_KEYWORDS = {"thin": 1.0, "medium": 3.0, "thick": 5.0}


@dataclass(frozen=True)
class Viewport:
    width: float = 0.0
    height: float = 0.0
    root_font: float = 16.0


def to_px(
    value: str | None,
    ref: float | None = None,
    font_size: float = 16.0,
    vp: Viewport | None = None,
) -> float | None:
    """Resolve a length to pixels.

    `ref` is what percentages are relative to. calc(), min(), max() and
    clamp() are evaluated. Returns None for `auto`, `none`, unresolvable
    percentages and anything unsupported.
    """
    if value is None:
        return None
    return _to_px(str(value), ref, font_size, vp)


@lru_cache(maxsize=8192)  # layout asks for the same few lengths thousands of times
def _to_px(
    value: str,
    ref: float | None = None,
    font_size: float = 16.0,
    vp: Viewport | None = None,
) -> float | None:
    m = _LENGTH.fullmatch(str(value).strip().lower())
    if not m:
        if "(" in str(value):
            return calc.evaluate(str(value), lambda tok: to_px(tok, ref, font_size, vp))
        return None
    n, unit = float(m.group(1)), m.group(2)
    if unit in (None, "px"):
        return n
    if unit == "%":
        return None if ref is None else n * ref / 100
    if unit == "em":
        return n * font_size
    if unit == "rem":
        return n * (vp.root_font if vp else 16.0)
    if unit == "pt":
        return n * 4 / 3
    if vp is None:
        return None
    side = {
        "vw": vp.width,
        "vh": vp.height,
        "vmin": min(vp.width, vp.height),
        "vmax": max(vp.width, vp.height),
    }[unit]
    return n * side / 100


def resolve_font_size(
    value: str | None, parent_px: float, root_px: float, vw: float = 0.0, vh: float = 0.0
) -> float:
    if value is None:
        return parent_px
    v = value.strip().lower()
    if v in FONT_KEYWORDS:
        return FONT_KEYWORDS[v]
    if v == "larger":
        return parent_px * 1.2
    if v == "smaller":
        return parent_px / 1.2
    px = to_px(v, parent_px, parent_px, Viewport(vw, vh, root_px))
    return parent_px if px is None or px < 0 else px
