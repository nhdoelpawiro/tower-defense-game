"""Turn a styled DOM into a tree of positioned Boxes.

Supported: block flow with inline text (see inline.py), width/height/min/max with px % em rem vw vh,
margin (incl. `auto` centering), border, padding, box-sizing,
position relative/absolute/fixed (absolute boxes shrink to fit), and
flexbox (see flex.py). inline-block is treated as block.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterator

from . import flex
from .boxmodel import Edges, clamp, font_size, measure
from .dom import Document, Element
from .inline import layout_inline, split_children
from .intrinsic import intrinsic_width
from .text import ApproxMeasurer, TextFragment, TextMeasurer
from .units import Viewport, to_px


@dataclass
class Box:
    element: Element
    x: float = 0.0  # border-box position and size
    y: float = 0.0
    w: float = 0.0
    h: float = 0.0
    margin: Edges = field(default_factory=Edges)
    border: Edges = field(default_factory=Edges)
    children: list[Box] = field(default_factory=list)
    fragments: list[TextFragment] = field(default_factory=list)  # text lines

    @property
    def outer_w(self) -> float:
        return self.w + self.margin.h

    @property
    def outer_h(self) -> float:
        return self.h + self.margin.v

    def shift(self, dx: float, dy: float) -> None:
        self.x += dx
        self.y += dy
        for frag in self.fragments:
            frag.x += dx
            frag.y += dy
        for child in self.children:
            child.shift(dx, dy)

    def iter(self) -> Iterator[Box]:
        yield self
        for child in self.children:
            yield from child.iter()


class LayoutContext:
    def __init__(self, vp: Viewport, measurer: TextMeasurer) -> None:
        self.vp = vp
        self.measurer = measurer
        self.pending: list[tuple[Element, Box]] = []  # absolute, awaiting a containing block
        self.fixed: list[tuple[Element, Box]] = []
        # measuring layouts done by flex, reused within this layout pass
        self.probes: dict[tuple, Box] = {}


def defer_if_out_of_flow(el: Element, parent: Box, ctx: LayoutContext) -> bool:
    pos = el.style.get("position", "static")
    if pos == "absolute":
        ctx.pending.append((el, parent))
    elif pos == "fixed":
        ctx.fixed.append((el, parent))
    return pos in ("absolute", "fixed")


def layout(
    doc: Document, width: float, height: float, measurer: TextMeasurer | None = None
) -> Box:
    """Lay out the document in a viewport of `width` x `height` pixels.

    `measurer` measures text (e.g. pygame_backend.PygameFonts); defaults to
    a font-free estimate.
    """
    root_el = doc.document_element
    if root_el is None:
        raise ValueError("document has no root element")
    vp = Viewport(width, height, font_size(root_el.style))
    ctx = LayoutContext(vp, measurer or ApproxMeasurer())
    root = layout_element(root_el, 0, 0, width, height, ctx)
    while ctx.pending or ctx.fixed:  # initial containing block = viewport
        entries = ctx.pending + ctx.fixed
        ctx.pending, ctx.fixed = [], []
        place_positioned(entries, 0, 0, width, height, ctx)
    return root


def layout_element(
    el: Element,
    x: float,
    y: float,
    cw: float,
    ch: float | None,
    ctx: LayoutContext,
    force_w: float | None = None,
    force_h: float | None = None,
) -> Box:
    """Lay out `el` with its margin box's top-left at (x, y).

    `cw`/`ch` are the containing block's content size (ch None = auto).
    `force_w`/`force_h` override the border-box size (used by flex).
    """
    m = measure(el, cw, ch, ctx.vp)
    pending_start = len(ctx.pending)
    extra_w = m.padding.h + m.border.h
    extra_h = m.padding.v + m.border.v

    if force_w is not None:
        content_w = max(0.0, force_w - extra_w)
    elif m.width is not None:
        content_w = clamp(m.width, m.min_w, m.max_w)
    else:
        content_w = clamp(max(0.0, cw - m.margin.h - extra_w), m.min_w, m.max_w)

    free = cw - content_w - extra_w - m.margin.h
    if free > 0 and force_w is None:
        if m.auto_left and m.auto_right:
            m.margin.left += free / 2
            m.margin.right += free / 2
        elif m.auto_left:
            m.margin.left += free

    box = Box(el, x + m.margin.left, y + m.margin.top, margin=m.margin, border=m.border)
    cx = box.x + m.border.left + m.padding.left
    cy = box.y + m.border.top + m.padding.top
    inner_h = max(0.0, force_h - extra_h) if force_h is not None else m.height

    if el.style.get("display") in ("flex", "inline-flex"):
        used_h = flex.layout_flex(el, box, cx, cy, content_w, inner_h, ctx, layout_element,
                                  m.min_h or 0.0)
    else:
        used_h = _layout_flow(el, box, cx, cy, content_w, inner_h, ctx)

    content_h = inner_h if inner_h is not None else used_h
    if force_h is None:
        content_h = clamp(content_h, m.min_h, m.max_h)
    box.w, box.h = content_w + extra_w, content_h + extra_h

    position = el.style.get("position", "static")
    if position != "static":  # positioned: containing block for absolutes inside
        claimed = ctx.pending[pending_start:]
        del ctx.pending[pending_start:]
        place_positioned(
            claimed,
            box.x + m.border.left,
            box.y + m.border.top,
            box.w - m.border.h,
            box.h - m.border.v,
            ctx,
        )
    if position == "relative":
        _apply_relative_offset(box, cw, ch, ctx)
    return box


def _layout_flow(el, box, cx, cy, cw, ch, ctx) -> float:
    cursor = cy
    for child in split_children(el):
        if isinstance(child, list):  # a run of text / inline elements
            frags, used = layout_inline(child, el, cx, cursor, cw, ctx)
            box.fragments.extend(frags)
            cursor += used
            continue
        if child.style.get("display") == "none" or defer_if_out_of_flow(child, box, ctx):
            continue
        child_box = layout_element(child, cx, cursor, cw, ch, ctx)
        box.children.append(child_box)
        cursor += child_box.outer_h  # note: no margin collapsing
    return cursor - cy


def _offsets(el: Element, pw: float, ph: float | None, vp: Viewport):
    s, fs = el.style, font_size(el.style)
    return (
        to_px(s.get("top", "auto"), ph, fs, vp),
        to_px(s.get("right", "auto"), pw, fs, vp),
        to_px(s.get("bottom", "auto"), ph, fs, vp),
        to_px(s.get("left", "auto"), pw, fs, vp),
    )


def _apply_relative_offset(box: Box, cw: float, ch: float | None, ctx) -> None:
    top, right, bottom, left = _offsets(box.element, cw, ch, ctx.vp)
    dx = left if left is not None else -(right or 0.0)
    dy = top if top is not None else -(bottom or 0.0)
    if dx or dy:
        box.shift(dx, dy)


def place_positioned(entries, px, py, pw, ph, ctx: LayoutContext) -> None:
    """Lay out absolute/fixed elements inside the padding box (px, py, pw, ph).

    Auto width shrinks to fit the content (or fills the space when both
    left and right are set); with neither top nor left set, the box goes to the containing block's
    top-left corner instead of its static position.
    """
    for el, parent_box in entries:
        top, right, bottom, left = _offsets(el, pw, ph, ctx.vp)
        m = measure(el, pw, ph, ctx.vp)
        force_w = force_h = None
        if m.width is None:
            force_w = max(0.0, pw - (left or 0.0) - (right or 0.0) - m.margin.h)
            if left is None or right is None:
                force_w = min(force_w, intrinsic_width(el, ctx, pw))
            force_w = clamp(force_w, m.min_w, m.max_w)
        if m.height is None and top is not None and bottom is not None:
            force_h = max(0.0, ph - top - bottom - m.margin.v)
        b = layout_element(el, 0, 0, pw, ph, ctx, force_w, force_h)
        if left is None and right is not None:
            dx = px + pw - right - b.outer_w
        else:
            dx = px + (left or 0.0)
        if top is None and bottom is not None:
            dy = py + ph - bottom - b.outer_h
        else:
            dy = py + (top or 0.0)
        b.shift(dx, dy)
        parent_box.children.append(b)
