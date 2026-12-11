"""CSS custom properties (`--name: value`) and var() substitution.

Custom properties inherit like `color` does; `var(--name, fallback)` is
replaced by the element's value for `--name` (or the fallback) before the
declaration is expanded and checked like any other.
"""
from __future__ import annotations

import re

from .diagnostics import short, warn

_VAR = re.compile(r"var\(", re.I)
_MAX_DEPTH = 32  # guards against --a: var(--b); --b: var(--a)


def _closing_paren(text: str, start: int) -> int:
    """Index of the `)` closing the `(` just before `start`, or -1."""
    depth = 1
    for i in range(start, len(text)):
        if text[i] == "(":
            depth += 1
        elif text[i] == ")":
            depth -= 1
            if depth == 0:
                return i
    return -1


def substitute(value: str, custom: dict[str, str], context: str, depth: int = 0) -> str | None:
    """`value` with every var() replaced, or None (with a warning) if one can't be."""
    where = f"`{short(value, 40)}`  (in {short(context)})"
    if depth > _MAX_DEPTH:
        warn(f"custom properties refer to each other in a loop, declaration ignored: {where}")
        return None
    out, pos = [], 0
    for m in _VAR.finditer(value):
        if m.start() < pos:
            continue  # inside a var() fallback that was already handled
        end = _closing_paren(value, m.end())
        if end == -1:
            warn(f"var( is never closed, declaration ignored: {where}")
            return None
        name, comma, fallback = value[m.end():end].partition(",")
        name = name.strip()
        if name in custom:
            replacement = custom[name]
        elif comma:
            replacement = fallback.strip()
        else:
            warn(f"var({name}) is not defined and has no fallback, declaration ignored: {where}")
            return None
        if _VAR.search(replacement):
            replacement = substitute(replacement, custom, context, depth + 1)
            if replacement is None:
                return None
        out.append(value[pos:m.start()])
        out.append(replacement)
        pos = end + 1
    out.append(value[pos:])
    return "".join(out)
