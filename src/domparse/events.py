"""Click handling: call Python functions named in `onclick` attributes.

    <button onclick="start_game">Start</button>

    handlers = {"start_game": start_game}       # name -> callable(element)
    domparse.check_handlers(doc, handlers)        # fail early on typos
    root = domparse.layout(doc, 1280, 720, measurer=fonts)
    domparse.dispatch_click(root, x, y, handlers) # on MOUSEBUTTONDOWN

A click goes to the topmost element under the mouse (same order as painting)
and then bubbles up to the nearest ancestor-or-self with an `onclick`.
Elements with a `disabled` attribute (or inside one) swallow the click.
The handler is called with that element, so one function can serve many
buttons through e.g. `data-*` attributes.
"""
from __future__ import annotations

from typing import Callable

from .diagnostics import DomParseError
from .dom import Document, Element
from .layout import Box
from .paint import _visible, _z_index

Handler = Callable[[Element], object]


def _inside(x: float, y: float, rx: float, ry: float, rw: float, rh: float) -> bool:
    return rx <= x < rx + rw and ry <= y < ry + rh


def hit_test(root: Box, x: float, y: float) -> Element | None:
    """The topmost element drawn at (x, y), or None.

    Inline elements (span, a, button, ...) have no Box of their own, so their
    text fragments are tested too.
    """
    hit: Element | None = None

    def visit(box: Box) -> None:
        nonlocal hit
        if _visible(box.element.style) and _inside(x, y, box.x, box.y, box.w, box.h):
            hit = box.element
        for frag in box.fragments:
            if _visible(frag.element.style) and _inside(x, y, frag.x, frag.y, frag.w, frag.h):
                hit = frag.element
        for child in sorted(box.children, key=_z_index):  # paint order: last hit is on top
            visit(child)

    visit(root)
    return hit


def click_target(el: Element | None) -> Element | None:
    """Nearest ancestor-or-self with `onclick`, unless a disabled one comes first."""
    while el is not None and not isinstance(el, Document):
        if "disabled" in el.attrs:
            return None
        if el.attrs.get("onclick", "").strip():
            return el
        el = el.parent
    return None


def update_hover(doc: Document, root: Box, x: float, y: float) -> bool:
    """Mark the element under (x, y) and its ancestors as hovered (for :hover).
    Returns True if that changed, i.e. styles need recomputing (restyle)."""
    chain = set()
    el = hit_test(root, x, y)
    while el is not None and not isinstance(el, Document):
        chain.add(el)
        el = el.parent
    changed = False
    for el in doc.iter():
        hovered = el in chain
        if el.hovered != hovered:
            el.hovered, changed = hovered, True
    return changed


def cursor_at(root: Box, x: float, y: float) -> str:
    """The CSS `cursor` value at (x, y), e.g. "pointer"; "auto" over nothing."""
    el = hit_test(root, x, y)
    return el.style.get("cursor", "auto") if el is not None else "auto"


def handler_name(el: Element) -> str:
    return el.attrs.get("onclick", "").strip()


def check_handlers(doc: Element, handlers: dict[str, Handler]) -> None:
    """Raise DomParseError for an `onclick` that isn't a plain name (e.g.
    JavaScript like `start()`), or that names no registered handler."""
    named = [el for el in doc.iter() if handler_name(el)]
    for el in named:
        if not handler_name(el).isidentifier():
            line = f" (line {el.line})" if el.line else ""
            raise DomParseError(
                f"onclick=\"{handler_name(el)}\" on <{el.tag}>{line} must be the name of a "
                f"Python handler, like onclick=\"startGame\" — JavaScript is not run"
            )
    missing = sorted({handler_name(el) for el in named} - handlers.keys())
    if missing:
        raise DomParseError(f"no handler registered for onclick: {', '.join(missing)}")


def dispatch_click(root: Box, x: float, y: float, handlers: dict[str, Handler]) -> bool:
    """Call the handler for a click at (x, y). Returns True if one ran."""
    target = click_target(hit_test(root, x, y))
    if target is None:
        return False
    handler = handlers.get(handler_name(target))
    if handler is None:
        raise DomParseError(f"no handler registered for onclick={handler_name(target)!r}")
    handler(target)
    return True
