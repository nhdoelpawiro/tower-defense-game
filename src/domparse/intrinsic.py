"""Intrinsic (shrink-to-fit) widths, used by flex items and absolute boxes."""
from __future__ import annotations

from typing import TYPE_CHECKING

from .boxmodel import clamp, font_size, measure
from .dom import Element
from .inline import max_content_width, split_children
from .units import to_px

if TYPE_CHECKING:
    from .layout import LayoutContext


def in_flow(el: Element) -> bool:
    return el.style.get("display") != "none" and el.style.get("position") not in (
        "absolute", "fixed")


def _outer(el: Element, ctx: LayoutContext, cw: float) -> float:
    return intrinsic_width(el, ctx, cw) + measure(el, cw, None, ctx.vp).margin.h


def intrinsic_width(el: Element, ctx: LayoutContext, cw: float) -> float:
    """Border-box max-content width: explicit widths and unwrapped text."""
    m = measure(el, cw, None, ctx.vp)
    extras = m.padding.h + m.border.h
    if m.width is not None:
        return clamp(m.width, m.min_w, m.max_w) + extras
    s = el.style
    is_flex = s.get("display") in ("flex", "inline-flex")
    if is_flex and s.get("flex-direction", "row").startswith("row"):
        widths = [_outer(k, ctx, cw) for k in el.element_children if in_flow(k)]
        gap = to_px(s.get("column-gap", "0"), cw, font_size(s), ctx.vp) or 0.0
        inner = sum(widths) + gap * max(0, len(widths) - 1)
    elif is_flex:
        inner = max((_outer(k, ctx, cw) for k in el.element_children if in_flow(k)), default=0.0)
    else:
        widths = []
        for item in split_children(el):
            if isinstance(item, list):
                widths.append(max_content_width(item, el, ctx))
            elif in_flow(item):
                widths.append(_outer(item, ctx, cw))
        inner = max(widths, default=0.0)
    return clamp(inner, m.min_w, m.max_w) + extras
