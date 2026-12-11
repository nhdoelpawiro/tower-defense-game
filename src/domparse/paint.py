"""Flatten a Box tree into draw items in paint order (back to front).

Rects are tuples `(x, y, w, h, (r, g, b, a))`, boxes with border-radius
are `RoundRect`s, <img> elements are `ImageItem`s and text is a `TextItem`.
"""
from __future__ import annotations

from dataclasses import dataclass

from .boxmodel import font_size
from .colors import RGBA, parse_color
from .dom import Element
from .layout import Box
from .text import FontSpec, TextFragment
from .units import to_px

RectTuple = tuple[int, int, int, int, RGBA]


@dataclass(frozen=True)
class TextItem:
    x: int
    y: int  # top of the glyph box
    text: str
    font: FontSpec
    color: RGBA
    letter_spacing: float = 0.0  # extra px after each character


@dataclass(frozen=True)
class RoundRect:
    x: int
    y: int
    w: int
    h: int
    color: RGBA
    radius: int
    width: int = 0  # 0 = filled; otherwise an outline (border) this thick

    def as_tuple(self) -> RectTuple:
        return self.x, self.y, self.w, self.h, self.color


@dataclass(frozen=True)
class ImageItem:
    x: int
    y: int
    w: int
    h: int
    src: str  # as written in the HTML; the backend resolves it
    fit: str = "fill"  # CSS object-fit: fill | contain | cover | none
    alpha: int = 255


DrawItem = RectTuple | RoundRect | ImageItem | TextItem


def _radius(box: Box) -> int:
    """Corner radius in px (percentages are of the smaller side), capped at half."""
    value = box.element.style.get("border-radius")
    if not value:
        return 0
    r = to_px(value, min(box.w, box.h), font_size(box.element.style)) or 0.0
    return max(0, round(min(r, box.w / 2, box.h / 2)))


def _z_index(box: Box) -> int:
    s = box.element.style
    if s.get("position", "static") == "static":
        return 0
    try:
        return int(s.get("z-index", "0"))
    except ValueError:
        return 0


def _opacity(style: dict[str, str]) -> float:
    try:
        return max(0.0, min(1.0, float(style.get("opacity", "1"))))
    except ValueError:
        return 1.0


def _visible(style: dict[str, str]) -> bool:
    return style.get("visibility", "visible") not in ("hidden", "collapse")


def _text_color(style: dict[str, str]) -> RGBA:
    return parse_color(style.get("color", "black")) or (0, 0, 0, 255)


def _emit(out: list, x, y, w, h, rgba: RGBA | None, opacity: float,
          radius: int = 0, width: int = 0) -> None:
    if rgba is None:
        return
    a = round(rgba[3] * opacity)
    w, h = round(w), round(h)
    if a > 0 and w > 0 and h > 0:
        color = (rgba[0], rgba[1], rgba[2], a)
        if radius or width:
            out.append(RoundRect(round(x), round(y), w, h, color, radius, width))
        else:
            out.append((round(x), round(y), w, h, color))


def _paint_borders(box: Box, opacity: float, out: list, radius: int) -> None:
    s, b = box.element.style, box.border
    current = _text_color(s)
    colors = {parse_color(s.get(f"border-{side}-color", "currentcolor"), current)
              for side in ("top", "right", "bottom", "left")}
    if radius and len(colors) == 1 and b.top == b.right == b.bottom == b.left > 0:
        # one rounded outline; uneven rounded borders fall back to square sides
        _emit(out, box.x, box.y, box.w, box.h, colors.pop(), opacity, radius, round(b.top))
        return
    sides = {
        "top": (box.x, box.y, box.w, b.top),
        "bottom": (box.x, box.y + box.h - b.bottom, box.w, b.bottom),
        "left": (box.x, box.y + b.top, b.left, box.h - b.v),
        "right": (box.x + box.w - b.right, box.y + b.top, b.right, box.h - b.v),
    }
    for side, rect in sides.items():
        _emit(out, *rect, parse_color(s.get(f"border-{side}-color", "currentcolor"), current), opacity)


def _inline_chain(el: Element, stop: Element) -> list[Element]:
    """Inline ancestors of a fragment, outermost first, below the block box."""
    chain = []
    while el is not None and el is not stop:
        chain.append(el)
        el = el.parent
    return chain[::-1]


def _paint_fragment(frag: TextFragment, block: Element, opacity: float, out: list) -> None:
    style = frag.element.style
    if not _visible(style):
        return
    for el in _inline_chain(frag.element, block):  # e.g. <span style="background:...">
        bg = parse_color(el.style.get("background-color", "transparent"), _text_color(el.style))
        _emit(out, frag.x, frag.y, frag.w, frag.h, bg, opacity)
    color = _text_color(style)
    alpha = round(color[3] * opacity)
    if frag.text.strip() and alpha > 0:
        out.append(TextItem(round(frag.x), round(frag.y), frag.text, frag.font,
                            (color[0], color[1], color[2], alpha), frag.letter_spacing))


def _paint(box: Box, opacity: float, out: list, borders: bool) -> None:
    s = box.element.style
    opacity *= _opacity(s)
    if _visible(s):
        bg = parse_color(s.get("background-color", "transparent"), _text_color(s))
        radius = _radius(box)
        _emit(out, box.x, box.y, box.w, box.h, bg, opacity, radius)
        if box.element.tag == "img" and box.element.attrs.get("src"):
            out.append(ImageItem(round(box.x), round(box.y), round(box.w), round(box.h),
                                 box.element.attrs["src"], s.get("object-fit", "fill"),
                                 round(255 * opacity)))
        if borders:
            _paint_borders(box, opacity, out, radius)
    for frag in box.fragments:
        _paint_fragment(frag, box.element, opacity, out)
    for child in sorted(box.children, key=_z_index):  # stable: keeps DOM order
        _paint(child, opacity, out, borders)


def draw_list(root: Box, borders: bool = True) -> list[DrawItem]:
    """Rect tuples and TextItems, back to front."""
    out: list[DrawItem] = []
    _paint(root, 1.0, out, borders)
    return out


def to_tuples(root: Box, borders: bool = True) -> list[RectTuple]:
    """Only the background (and optionally border) rectangles, back to front.
    Rounded rects become their bounding rectangle."""
    return [
        item.as_tuple() if isinstance(item, RoundRect) else item
        for item in draw_list(root, borders)
        if not isinstance(item, (TextItem, ImageItem))
    ]
