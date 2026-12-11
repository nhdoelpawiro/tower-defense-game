"""Inline formatting: group inline content and wrap text into lines.

Text and `display: inline` elements (span, b, a, ...) flow together and
wrap at spaces. `<br>` breaks lines. white-space: normal, nowrap,
pre-line and pre are supported (pre-wrap acts like pre). text-align:
left, center, right. text-transform and letter-spacing are applied.
Inline elements' padding/border/margin are ignored.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, Callable

from .dom import Element, Node, Text
from .text import TextFragment, font_from_style, letter_spacing, line_height

if TYPE_CHECKING:
    from .layout import LayoutContext

_WS = re.compile(r"(\s+)")
_WORD_START = re.compile(r"(^|\s)(\w)")


def _transform(data: str, el: Element) -> str:
    mode = el.style.get("text-transform", "none")
    if mode == "uppercase":
        return data.upper()
    if mode == "lowercase":
        return data.lower()
    if mode == "capitalize":
        return _WORD_START.sub(lambda m: m.group(1) + m.group(2).upper(), data)
    return data


def is_inline_level(node: Node) -> bool:
    if isinstance(node, Text):
        return True
    s = node.style
    return s.get("display") == "inline" and s.get("position", "static") not in (
        "absolute", "fixed")


def split_children(el: Element) -> list[Element | list[Node]]:
    """Children as block-level elements and runs of inline-level nodes."""
    out: list[Element | list[Node]] = []
    run: list[Node] = []
    for child in el.children:
        if not isinstance(child, (Text, Element)):
            continue
        if is_inline_level(child):
            run.append(child)
            continue
        if run:
            out.append(run)
            run = []
        out.append(child)
    if run:
        out.append(run)
    return out


@dataclass
class _Atom:
    kind: str  # "word" | "space" | "break"
    text: str
    el: Element


@dataclass
class _Piece:
    text: str
    el: Element
    w: float
    space: bool = False


def _text_atoms(data: str, el: Element, out: list[_Atom]) -> None:
    data = _transform(data, el)
    ws = el.style.get("white-space", "normal")
    if ws in ("pre", "pre-wrap"):
        for i, line in enumerate(data.split("\n")):
            if i:
                out.append(_Atom("break", "", el))
            if line:
                out.append(_Atom("word", line.replace("\t", "    "), el))
        return
    segments = data.split("\n") if ws == "pre-line" else [data]
    for i, segment in enumerate(segments):
        if i:
            out.append(_Atom("break", "", el))
        for tok in _WS.split(segment):
            if tok:
                space = tok.isspace()
                out.append(_Atom("space" if space else "word", " " if space else tok, el))


def _atoms(nodes: list[Node], parent: Element, out: list[_Atom]) -> list[_Atom]:
    for node in nodes:
        if isinstance(node, Text):
            _text_atoms(node.data, parent, out)
        elif isinstance(node, Element) and node.style.get("display") != "none":
            if node.tag == "br":
                out.append(_Atom("break", "", node))
            else:
                _atoms(node.children, node, out)
    return out


def _trim(line: list[_Piece]) -> float:
    removed = 0.0
    while line and line[-1].space:
        removed += line.pop().w
    return removed


def _wrap(atoms: list[_Atom], cw: float, width_of: Callable[[_Atom], float]):
    lines: list[list[_Piece]] = [[]]
    used = 0.0
    for atom in atoms:
        line = lines[-1]
        if atom.kind == "break":
            _trim(line)
            lines.append([])
            used = 0.0
            continue
        if atom.kind == "space" and (not line or line[-1].space):
            continue  # collapse whitespace and drop it at line starts
        w = width_of(atom)
        wraps = atom.el.style.get("white-space", "normal") not in ("nowrap", "pre", "pre-wrap")
        if atom.kind == "word" and line and used + w > cw + 0.01 and wraps:
            _trim(line)
            lines.append([])
            line, used = lines[-1], 0.0
        line.append(_Piece(atom.text, atom.el, w, atom.kind == "space"))
        used += w
    _trim(lines[-1])
    if len(lines) > 1 and not lines[-1]:
        lines.pop()  # a trailing <br> does not add a line
    return lines


def _merge(line: list[_Piece]) -> list[_Piece]:
    merged: list[_Piece] = []
    for p in line:
        if merged and merged[-1].el is p.el:
            merged[-1] = _Piece(merged[-1].text + p.text, p.el, merged[-1].w + p.w)
        else:
            merged.append(_Piece(p.text, p.el, p.w))
    return merged


class _Fonts:
    """Per-element font, line height, glyph height and letter spacing, cached."""

    def __init__(self, ctx: LayoutContext) -> None:
        self.m = ctx.measurer
        self.cache: dict[int, tuple] = {}

    def __call__(self, el: Element):
        key = id(el)
        if key not in self.cache:
            font = font_from_style(el.style)
            self.cache[key] = (font, line_height(el.style, font, self.m),
                               self.m.font_height(font), letter_spacing(el.style, font))
        return self.cache[key]

    def width(self, atom: _Atom) -> float:
        font, _, _, spacing = self(atom.el)
        return self.m.text_width(atom.text, font) + spacing * len(atom.text)


def _lines_for(nodes, container, cw, ctx):
    atoms = _atoms(nodes, container, [])
    if all(a.kind == "space" for a in atoms):
        return None, []
    fonts = _Fonts(ctx)
    return fonts, _wrap(atoms, cw, fonts.width)


def layout_inline(
    nodes: list[Node], container: Element, cx: float, cy: float, cw: float,
    ctx: LayoutContext,
) -> tuple[list[TextFragment], float]:
    """Wrap inline content into lines at (cx, cy); returns fragments and height."""
    fonts, lines = _lines_for(nodes, container, cw, ctx)
    if fonts is None:
        return [], 0.0
    strut = fonts(container)[1]
    align = container.style.get("text-align", "left").lower()
    frags: list[TextFragment] = []
    y = cy
    for line in lines:
        pieces = _merge(line)
        lh = max([strut] + [fonts(p.el)[1] for p in pieces])
        slack = max(0.0, cw - sum(p.w for p in pieces))
        x = cx + {"center": slack / 2, "right": slack, "end": slack}.get(align, 0.0)
        for p in pieces:
            font, _, glyph_h, spacing = fonts(p.el)
            frags.append(TextFragment(x, y + (lh - glyph_h) / 2, p.w, glyph_h, p.text, font,
                                      p.el, spacing))
            x += p.w
        y += lh
    return frags, y - cy


def max_content_width(nodes: list[Node], container: Element, ctx: LayoutContext) -> float:
    """Width of the widest line if nothing wraps."""
    _, lines = _lines_for(nodes, container, float("inf"), ctx)
    return max((sum(p.w for p in line) for line in lines), default=0.0)
