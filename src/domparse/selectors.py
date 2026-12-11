"""CSS selector parsing, specificity and matching.

Supported: type, *, #id, .class, [attr], [attr=|~=|^=|$=|*=||=value],
:first-child, :last-child, :only-child, :root, :empty, :hover and the
descendant ( ), child (>), adjacent (+) and sibling (~) combinators.
Anything else raises ValueError, which drops the whole rule (as in CSS).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .dom import Document, Element, Text

_TOKEN = re.compile(
    r"""
      \s*(?P<comb>[>+~])\s*
    | (?P<ws>\s+)
    | (?P<type>\*|[a-zA-Z][\w-]*)
    | \#(?P<id>[\w-]+)
    | \.(?P<cls>[\w-]+)
    | \[\s*(?P<attr>[\w-]+)\s*
        (?:(?P<op>[~|^$*]?=)\s*(?P<val>"[^"]*"|'[^']*'|[^\]\s]+)\s*)?\]
    | :(?P<pseudo>[\w-]+)
    """,
    re.X,
)
_PSEUDOS = frozenset({"first-child", "last-child", "only-child", "root", "empty", "hover"})


@dataclass
class Compound:
    tag: str | None = None
    id: str | None = None
    classes: list[str] = field(default_factory=list)
    attrs: list[tuple[str, str | None, str | None]] = field(default_factory=list)
    pseudos: list[str] = field(default_factory=list)

    def matches(self, el: Element) -> bool:
        if self.tag not in (None, "*") and el.tag != self.tag:
            return False
        if self.id is not None and el.id != self.id:
            return False
        if self.classes and not set(self.classes) <= set(el.classes):
            return False
        if not all(_attr_ok(el.attrs.get(n), op, v) for n, op, v in self.attrs):
            return False
        return all(_pseudo_ok(el, p) for p in self.pseudos)


def _attr_ok(actual: str | None, op: str | None, val: str | None) -> bool:
    if actual is None:
        return False
    if op is None:
        return True
    val = val or ""
    return {
        "=": actual == val,
        "~=": val in actual.split(),
        "|=": actual == val or actual.startswith(val + "-"),
        "^=": bool(val) and actual.startswith(val),
        "$=": bool(val) and actual.endswith(val),
        "*=": bool(val) and val in actual,
    }[op]


def _siblings(el: Element) -> list[Element]:
    return el.parent.element_children if el.parent is not None else [el]


def _pseudo_ok(el: Element, pseudo: str) -> bool:
    sibs = _siblings(el)
    if pseudo == "first-child":
        return sibs[0] is el
    if pseudo == "last-child":
        return sibs[-1] is el
    if pseudo == "only-child":
        return len(sibs) == 1
    if pseudo == "root":
        return isinstance(el.parent, Document)
    if pseudo == "empty":
        return all(isinstance(c, Text) and not c.data for c in el.children)
    if pseudo == "hover":  # set by events.update_hover for the element under the mouse
        return el.hovered
    return False


@dataclass
class Selector:
    text: str
    # (combinator linking to the previous part, compound); first combinator is None
    parts: list[tuple[str | None, Compound]]

    @property
    def specificity(self) -> tuple[int, int, int]:
        a = b = c = 0
        for _, comp in self.parts:
            a += comp.id is not None
            b += len(comp.classes) + len(comp.attrs) + len(comp.pseudos)
            c += comp.tag not in (None, "*")
        return a, b, c

    def matches(self, el: Element) -> bool:
        return _match(el, self.parts, len(self.parts) - 1)


def _match(el: Element, parts, i: int) -> bool:
    comb, comp = parts[i]
    if not comp.matches(el):
        return False
    if i == 0:
        return True
    if comb == " ":
        return any(_match(a, parts, i - 1) for a in el.ancestors())
    if comb == ">":
        parent = el.parent
        return (
            parent is not None
            and not isinstance(parent, Document)
            and _match(parent, parts, i - 1)
        )
    sibs = _siblings(el)
    before = sibs[: next(k for k, s in enumerate(sibs) if s is el)]
    if comb == "+":
        return bool(before) and _match(before[-1], parts, i - 1)
    return any(_match(s, parts, i - 1) for s in before)  # "~"


def parse_selector(text: str) -> Selector:
    text = text.strip()
    parts: list[tuple[str | None, Compound]] = []
    comp, pending, has_content, pos = Compound(), None, False, 0
    while pos < len(text):
        m = _TOKEN.match(text, pos)
        if not m or m.end() == pos:
            raise ValueError(f"unsupported selector: {text!r}")
        pos = m.end()
        if m["comb"] or m["ws"] is not None:
            if not has_content:
                raise ValueError(f"dangling combinator in {text!r}")
            parts.append((pending, comp))
            comp, has_content = Compound(), False
            pending = m["comb"] or " "
            continue
        if m["type"]:
            comp.tag = m["type"].lower()
        elif m["id"]:
            comp.id = m["id"]
        elif m["cls"]:
            comp.classes.append(m["cls"])
        elif m["attr"]:
            val = m["val"]
            if val and val[0] in "\"'":
                val = val[1:-1]
            comp.attrs.append((m["attr"].lower(), m["op"], val))
        elif m["pseudo"]:
            if m["pseudo"].lower() not in _PSEUDOS:
                raise ValueError(f"unsupported pseudo-class :{m['pseudo']}")
            comp.pseudos.append(m["pseudo"].lower())
        has_content = True
    if not has_content:
        raise ValueError(f"empty or incomplete selector: {text!r}")
    parts.append((pending, comp))
    return Selector(text, parts)


def parse_selector_list(text: str) -> list[Selector]:
    return [parse_selector(part) for part in text.split(",")]


def select_all(root: Element, selector: str) -> list[Element]:
    sels = parse_selector_list(selector)
    return [
        el
        for el in root.iter()
        if el is not root
        and not isinstance(el, Document)
        and any(s.matches(el) for s in sels)
    ]
