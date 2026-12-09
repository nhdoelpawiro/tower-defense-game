"""Resolve an element's box-model properties (margin, border, padding,
width/height and their min/max) to pixels."""
from __future__ import annotations

from dataclasses import dataclass, field

from .dom import Element
from .units import BORDER_KEYWORDS, Viewport, to_px

SIDES = ("top", "right", "bottom", "left")


@dataclass
class Edges:
    top: float = 0.0
    right: float = 0.0
    bottom: float = 0.0
    left: float = 0.0

    @property
    def h(self) -> float:
        return self.left + self.right

    @property
    def v(self) -> float:
        return self.top + self.bottom


@dataclass
class Metrics:
    margin: Edges = field(default_factory=Edges)
    border: Edges = field(default_factory=Edges)
    padding: Edges = field(default_factory=Edges)
    # content-box sizes; None means auto / no limit
    width: float | None = None
    height: float | None = None
    min_w: float | None = None
    max_w: float | None = None
    min_h: float | None = None
    max_h: float | None = None
    auto_left: bool = False
    auto_right: bool = False


def font_size(style: dict[str, str]) -> float:
    try:
        return float(style.get("font-size", "16px").removesuffix("px"))
    except ValueError:
        return 16.0


def clamp(v: float, lo: float | None, hi: float | None) -> float:
    if hi is not None:
        v = min(v, hi)
    if lo is not None:
        v = max(v, lo)
    return v


def border_width(style: dict[str, str], side: str, vp: Viewport | None = None) -> float:
    if style.get(f"border-{side}-style", "none") in ("none", "hidden"):
        return 0.0
    w = style.get(f"border-{side}-width", "medium").lower()
    if w in BORDER_KEYWORDS:
        return BORDER_KEYWORDS[w]
    return max(0.0, to_px(w, None, font_size(style), vp) or 0.0)


def measure(el: Element, cw: float, ch: float | None, vp: Viewport) -> Metrics:
    """Box metrics for `el` inside a containing block of width `cw` and
    height `ch` (None if that height is auto)."""
    s = el.style
    fs = font_size(s)

    def px(name: str, ref: float | None, default: str = "auto") -> float | None:
        return to_px(s.get(name, default), ref, fs, vp)

    # Percent margins/padding are relative to the containing block's *width*.
    margin = Edges(*(px(f"margin-{side}", cw, "0") or 0.0 for side in SIDES))
    padding = Edges(*(max(0.0, px(f"padding-{side}", cw, "0") or 0.0) for side in SIDES))
    border = Edges(*(border_width(s, side, vp) for side in SIDES))

    ws = [px("width", cw), px("min-width", cw, "0"), px("max-width", cw, "none")]
    hs = [px("height", ch), px("min-height", ch, "0"), px("max-height", ch, "none")]
    if s.get("box-sizing") == "border-box":
        dw, dh = padding.h + border.h, padding.v + border.v
        ws = [None if v is None else max(0.0, v - dw) for v in ws]
        hs = [None if v is None else max(0.0, v - dh) for v in hs]

    return Metrics(
        margin, border, padding,
        width=ws[0], min_w=ws[1], max_w=ws[2],
        height=hs[0], min_h=hs[1], max_h=hs[2],
        auto_left=s.get("margin-left") == "auto",
        auto_right=s.get("margin-right") == "auto",
    )
