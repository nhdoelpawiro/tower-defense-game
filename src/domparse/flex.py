"""Single-line flexbox layout.

Supported: flex-direction (row/column and -reverse order), gap,
flex-grow/shrink/basis, justify-content, align-items, align-self.
Not supported: flex-wrap, order, baseline alignment. An item with auto
width in a row is as wide as its content (text and explicit widths).
Text placed directly inside a flex container becomes an anonymous item.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Callable

from .boxmodel import Metrics, font_size, measure
from .dom import Element
from .intrinsic import flex_items, intrinsic_width
from .units import to_px

if TYPE_CHECKING:
    from .layout import Box, LayoutContext

_START = ("flex-start", "start", "normal", "stretch", "baseline", "left", "top")


def _num(value: str | None, default: float) -> float:
    try:
        return float(value) if value is not None else default
    except ValueError:
        return default


def _probe(layout_element, el, cw, ch, ctx, fw=None, fh=None) -> Box:
    """Lay out once just to measure; discard any positioned leftovers.

    Nested flex containers probe the same item with the same sizes many
    times, so results are cached for the rest of the layout pass."""
    key = (el, cw, ch, fw, fh)
    box = ctx.probes.get(key)
    if box is None:
        n_pending, n_fixed = len(ctx.pending), len(ctx.fixed)
        box = ctx.probes[key] = layout_element(el, 0, 0, cw, ch, ctx, fw, fh)
        del ctx.pending[n_pending:]
        del ctx.fixed[n_fixed:]
    return box


def _basis(item, m: Metrics, row, cw, ch, ctx, layout_element) -> float:
    """Hypothetical border-box main size."""
    s = item.style
    extras = (m.padding.h + m.border.h) if row else (m.padding.v + m.border.v)
    fb = s.get("flex-basis", "auto")
    if fb not in ("auto", "content"):
        v = to_px(fb, cw if row else ch, font_size(s), ctx.vp)
        if v is not None:
            return v + (0.0 if s.get("box-sizing") == "border-box" else extras)
    size = m.width if row else m.height
    if size is not None:
        return size + extras
    if row:
        return intrinsic_width(item, ctx, cw)
    return _probe(layout_element, item, cw, ch, ctx).h


def _distribute(items, bases: list[float], free: float) -> list[float]:
    if free > 0:
        grows = [_num(i.style.get("flex-grow"), 0.0) for i in items]
        total = sum(grows)
        if total > 0:
            return [b + free * g / total for b, g in zip(bases, grows)]
    elif free < 0:
        weights = [_num(i.style.get("flex-shrink"), 1.0) * b for i, b in zip(items, bases)]
        total = sum(weights)
        if total > 0:
            return [max(0.0, b + free * w / total) for b, w in zip(bases, weights)]
    return list(bases)


def _justify(mode: str, rem: float, n: int, gap: float) -> tuple[float, float]:
    """(offset before first item, spacing between items)."""
    if rem <= 0:
        return 0.0, gap
    if mode in ("flex-end", "end", "right"):
        return rem, gap
    if mode == "center":
        return rem / 2, gap
    if mode == "space-between":
        return 0.0, gap + (rem / (n - 1) if n > 1 else 0.0)
    if mode == "space-around":
        return rem / n / 2, gap + rem / n
    if mode == "space-evenly":
        return rem / (n + 1), gap + rem / (n + 1)
    return 0.0, gap


def _align(item: Element, container: Element) -> str:
    a = item.style.get("align-self", "auto")
    return container.style.get("align-items", "stretch") if a == "auto" else a


def layout_flex(
    el: Element, box: Box, cx: float, cy: float, cw: float, ch: float | None,
    ctx: LayoutContext, layout_element: Callable, min_h: float = 0.0,
) -> float:
    """Lay out el's children as flex items; returns the used content height.

    `min_h` is the container's min-height: with an auto height, items are
    aligned/justified within at least that much room."""
    s = el.style
    direction = s.get("flex-direction", "row")
    row = direction.startswith("row")
    items = []
    for child in flex_items(el):
        pos = child.style.get("position")
        if pos in ("absolute", "fixed"):
            (ctx.pending if pos == "absolute" else ctx.fixed).append((child, box))
        elif child.style.get("display") != "none":
            items.append(child)
    if direction.endswith("-reverse"):
        items.reverse()
    if not items:
        return 0.0

    main_avail = cw if row else ch
    cross_avail = ch if row else cw
    gap = to_px(s.get("column-gap" if row else "row-gap", "0"), main_avail,
                font_size(s), ctx.vp) or 0.0
    metrics = [measure(i, cw, ch, ctx.vp) for i in items]
    bases = [_basis(i, m, row, cw, ch, ctx, layout_element) for i, m in zip(items, metrics)]
    main_margins = [m.margin.h if row else m.margin.v for m in metrics]
    gaps = gap * (len(items) - 1)
    free = main_avail - sum(bases) - sum(main_margins) - gaps if main_avail is not None else 0.0
    sizes = _distribute(items, bases, free)

    # Cross sizes: stretch when the item's cross size is auto.
    aligns = [_align(i, el) for i in items]
    forces: list[list[float | None]] = []
    for item, m, size, a in zip(items, metrics, sizes, aligns):
        auto_cross = (m.height if row else m.width) is None
        cross_margin = m.margin.v if row else m.margin.h
        fc = None
        if a == "stretch" and auto_cross and cross_avail is not None:
            fc = max(0.0, cross_avail - cross_margin)
        elif not row and auto_cross:
            fc = intrinsic_width(item, ctx, cw)
        forces.append([size, fc] if row else [fc, size])
    probes = [_probe(layout_element, i, cw, ch, ctx, fw, fh) for i, (fw, fh) in zip(items, forces)]
    outer_cross = [b.outer_h if row else b.outer_w for b in probes]
    line = cross_avail if cross_avail is not None else max(outer_cross)
    if row and cross_avail is None:
        line = max(line, min_h)
    if row and cross_avail is None:  # auto-height row: stretch to tallest item
        for k, (m, a) in enumerate(zip(metrics, aligns)):
            if a == "stretch" and m.height is None:
                forces[k][1] = max(0.0, line - m.margin.v)
                outer_cross[k] = line

    room = main_avail if main_avail is not None else (0.0 if row else min_h)
    rem = room - sum(sizes) - sum(main_margins) - gaps
    offset, spacing = _justify(s.get("justify-content", "flex-start"), rem, len(items), gap)
    pos = offset
    for item, (fw, fh), size, mm, oc, a in zip(items, forces, sizes, main_margins, outer_cross, aligns):
        if a in _START:
            cross_off = 0.0
        elif a == "center":
            cross_off = (line - oc) / 2
        else:  # flex-end / end
            cross_off = line - oc
        x, y = (cx + pos, cy + cross_off) if row else (cx + cross_off, cy + pos)
        box.children.append(layout_element(item, x, y, cw, ch, ctx, fw, fh))
        pos += size + mm + spacing
    return line if row else max(0.0, pos - spacing)
