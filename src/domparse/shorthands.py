"""Expand CSS shorthand properties into longhands."""
from __future__ import annotations

import re

from .colors import parse_color

SIDES = ("top", "right", "bottom", "left")
GLOBAL_KEYWORDS = frozenset({"inherit", "initial", "unset"})
BORDER_STYLES = frozenset(
    "none hidden dotted dashed solid double groove ridge inset outset".split()
)
_LENGTHISH = re.compile(r"-?(\d|\.\d)")
_NUMBER = re.compile(r"-?\d*\.?\d+")


def split_values(value: str) -> list[str]:
    """Split on whitespace, keeping `rgb(1, 2, 3)` style groups together."""
    out, depth, cur = [], 0, ""
    for ch in value:
        depth += (ch == "(") - (ch == ")")
        if ch.isspace() and depth == 0:
            if cur:
                out.append(cur)
            cur = ""
        else:
            cur += ch
    if cur:
        out.append(cur)
    return out


def _four(values: list[str]) -> tuple[str, str, str, str]:
    v = (values + values[:1] * 4)[:4] if values else ["0"] * 4
    if len(values) == 1:
        return v[0], v[0], v[0], v[0]
    if len(values) == 2:
        return values[0], values[1], values[0], values[1]
    if len(values) == 3:
        return values[0], values[1], values[2], values[1]
    return v[0], v[1], v[2], v[3]


def _border_parts(value: str) -> tuple[str, str, str]:
    width, style, color = "medium", "none", "currentcolor"
    for tok in split_values(value):
        low = tok.lower()
        if low in BORDER_STYLES:
            style = low
        elif low in ("thin", "medium", "thick") or _LENGTHISH.match(low):
            width = low
        else:
            color = tok
    return width, style, color


def _expand(name: str, value: str) -> list[tuple[str, str]]:
    vals = split_values(value)
    if name in ("margin", "padding"):
        return [(f"{name}-{s}", v) for s, v in zip(SIDES, _four(vals))]
    if name == "inset":
        return list(zip(SIDES, _four(vals)))
    if name in ("border-width", "border-style", "border-color"):
        kind = name.split("-")[1]
        return [(f"border-{s}-{kind}", v) for s, v in zip(SIDES, _four(vals))]
    if name == "border" or name in (f"border-{s}" for s in SIDES):
        sides = SIDES if name == "border" else (name.split("-")[1],)
        w, st, c = _border_parts(value)
        return [
            (f"border-{s}-{k}", v)
            for s in sides
            for k, v in (("width", w), ("style", st), ("color", c))
        ]
    if name == "background":
        color = next((t for t in vals if parse_color(t, (0, 0, 0, 255))), "transparent")
        return [("background-color", color)]
    if name == "place-items":
        align = vals[0] if vals else "normal"
        return [("align-items", align), ("justify-items", vals[1] if len(vals) > 1 else align)]
    if name == "border-radius" and vals and len(set(vals)) == 1:
        return [(name, vals[0])]  # "8px 8px" -> "8px"; per-corner radii are rejected
    if name == "gap":
        row = vals[0] if vals else "0"
        return [("row-gap", row), ("column-gap", vals[1] if len(vals) > 1 else row)]
    if name == "flex":
        low = value.lower()
        if low == "none":
            grow, shrink, basis = "0", "0", "auto"
        elif low == "auto":
            grow, shrink, basis = "1", "1", "auto"
        else:
            nums = [t for t in vals if _NUMBER.fullmatch(t)]
            other = [t for t in vals if not _NUMBER.fullmatch(t)]
            grow = nums[0] if nums else "1"
            shrink = nums[1] if len(nums) > 1 else "1"
            basis = other[0] if other else "0%"
        return [("flex-grow", grow), ("flex-shrink", shrink), ("flex-basis", basis)]
    return [(name, value)]


def expand(name: str, value: str) -> list[tuple[str, str]]:
    if value.strip().lower() in GLOBAL_KEYWORDS:
        return [(n, value) for n, _ in _expand(name, "0")]
    return _expand(name, value)
