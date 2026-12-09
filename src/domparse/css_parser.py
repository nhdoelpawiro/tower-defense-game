"""Parse CSS text into rules and declarations."""
from __future__ import annotations

import re
from dataclasses import dataclass

from .selectors import Selector, parse_selector_list
from .shorthands import expand

_COMMENT = re.compile(r"/\*.*?\*/", re.S)
_IMPORTANT = re.compile(r"!\s*important\s*$", re.I)


@dataclass(frozen=True)
class Declaration:
    name: str
    value: str
    important: bool = False


@dataclass
class Rule:
    selectors: list[Selector]
    declarations: list[Declaration]


def split_top_level(text: str, sep: str) -> list[str]:
    """Split on `sep`, ignoring separators inside quotes or brackets."""
    parts, depth, quote, start = [], 0, None, 0
    for i, ch in enumerate(text):
        if quote:
            if ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
        elif ch in "([":
            depth += 1
        elif ch in ")]":
            depth = max(0, depth - 1)
        elif ch == sep and depth == 0:
            parts.append(text[start:i])
            start = i + 1
    parts.append(text[start:])
    return parts


def parse_declarations(text: str) -> list[Declaration]:
    """Parse `a: b; c: d !important` (a rule body or a style attribute)."""
    out: list[Declaration] = []
    for chunk in split_top_level(_COMMENT.sub("", text), ";"):
        name, colon, value = chunk.partition(":")
        name, value = name.strip().lower(), value.strip()
        if not colon or not name or not value:
            continue
        important = False
        m = _IMPORTANT.search(value)
        if m:
            important, value = True, value[: m.start()].strip()
        out.extend(Declaration(n, v, important) for n, v in expand(name, value))
    return out


def _matching_brace(css: str, open_idx: int) -> int:
    depth, quote = 0, None
    for i in range(open_idx, len(css)):
        ch = css[i]
        if quote:
            if ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return i
    return len(css)


def parse_stylesheet(css: str) -> list[Rule]:
    """Parse a stylesheet. At-rules (@media, @font-face, ...) and rules with
    unsupported selectors are skipped."""
    css = _COMMENT.sub("", css)
    rules: list[Rule] = []
    pos = 0
    while True:
        brace = css.find("{", pos)
        if brace == -1:
            break
        end = _matching_brace(css, brace)
        # drop statement at-rules like `@import "x.css";` before the selector
        prelude = split_top_level(css[pos:brace], ";")[-1].strip()
        body = css[brace + 1 : end]
        pos = end + 1
        if not prelude or prelude.startswith("@"):
            continue
        try:
            selectors = parse_selector_list(prelude)
        except ValueError:
            continue
        rules.append(Rule(selectors, parse_declarations(body)))
    return rules
