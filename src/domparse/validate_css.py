"""Check CSS declarations against what domparse can actually use.

`check_declaration` warns about, and rejects, properties nothing reads and
values the layout code can't understand. Rejected declarations are dropped
like invalid ones in a browser, so fallbacks such as
`min-height: 720px; min-height: 100svh;` keep the first, usable value.
"""
from __future__ import annotations

import re

from . import calc
from .colors import parse_color
from .diagnostics import short, warn
from .shorthands import BORDER_STYLES, GLOBAL_KEYWORDS, SIDES, split_values
from .units import FONT_KEYWORDS

_LENGTH = re.compile(r"-?(?:\d+\.?\d*|\.\d+)(?:px|%|em|rem|vw|vh|vmin|vmax|pt)?", re.I)
_NUMBER = re.compile(r"-?(?:\d+\.?\d*|\.\d+)")
_INTEGER = re.compile(r"-?\d+")
_FUNCTION = re.compile(r"([a-z-]+)\(", re.I)
_ALIGN = {"stretch", "flex-start", "start", "flex-end", "end", "center", "normal"}

# property -> keywords it accepts besides lengths (None = not a length property)
_LENGTHS: dict[str, set[str]] = {
    **{p: {"auto"} for p in ("width", "height", *SIDES)},
    **{p: set() for p in ("min-width", "min-height")},
    **{p: {"none"} for p in ("max-width", "max-height")},
    **{f"margin-{s}": {"auto"} for s in SIDES},
    **{f"padding-{s}": set() for s in SIDES},
    **{f"border-{s}-width": {"thin", "medium", "thick"} for s in SIDES},
    "row-gap": {"normal"}, "column-gap": {"normal"},
    "flex-basis": {"auto", "content"},
    "letter-spacing": {"normal"},
    "border-radius": set(),
    "font-size": {*FONT_KEYWORDS, "larger", "smaller"},
    "line-height": {"normal"},
}
_KEYWORDS: dict[str, set[str]] = {
    "display": {"block", "inline", "inline-block", "flex", "inline-flex", "grid",
                "inline-grid", "none"},
    "position": {"static", "relative", "absolute", "fixed"},
    "flex-direction": {"row", "row-reverse", "column", "column-reverse"},
    "justify-content": {"flex-start", "start", "left", "flex-end", "end", "right",
                        "center", "space-between", "space-around", "space-evenly", "normal"},
    "align-items": _ALIGN,
    "align-self": _ALIGN | {"auto"},
    "justify-items": _ALIGN | {"left", "right"},
    "text-transform": {"none", "uppercase", "lowercase", "capitalize"},
    "object-fit": {"fill", "contain", "cover", "none"},
    "cursor": {"auto", "default", "pointer", "text", "move", "crosshair", "not-allowed",
               "grab", "wait", "help"},
    "text-align": {"left", "right", "center", "start", "end"},
    "white-space": {"normal", "nowrap", "pre", "pre-wrap", "pre-line"},
    "box-sizing": {"content-box", "border-box"},
    "visibility": {"visible", "hidden", "collapse"},
    "font-style": {"normal", "italic", "oblique"},
    "font-weight": {"normal", "bold", "bolder", "lighter", *(str(n) for n in range(1, 1001))},
    **{f"border-{s}-style": set(BORDER_STYLES) for s in SIDES},
}
_COLORS = {"color", "background-color", *(f"border-{s}-color" for s in SIDES)}
_NUMBERS = {"opacity": _NUMBER, "flex-grow": _NUMBER, "flex-shrink": _NUMBER, "z-index": _INTEGER}
_ANYTHING = {"font-family"}

SUPPORTED = frozenset({*_LENGTHS, *_KEYWORDS, *_COLORS, *_NUMBERS, *_ANYTHING})

_HINTS = {
    "font": "set font-size, font-weight, font-style and font-family separately",
    "transform": "move things with position: relative and top/left instead",
    **{p: "only single-column grids are supported" for p in (
        "grid-template-columns", "grid-template-rows", "grid-template-areas", "grid-template",
        "grid-column", "grid-row", "grid-area", "grid-auto-flow", "grid-auto-columns")},
    "flex-wrap": "flex items never wrap",
    "overflow": "content is never clipped",
}
_DISPLAY_HINT = "use block, inline, inline-block, flex, inline-flex, grid or none"


def _bad_function(value: str) -> str | None:
    """Name of a CSS function that isn't a color, e.g. 'linear-gradient' or 'calc'."""
    for m in _FUNCTION.finditer(value):
        name = m.group(1).lower()
        if name not in ("rgb", "rgba", "hsl", "hsla"):
            return name
    return None


def _value_ok(name: str, value: str) -> bool:
    v = value.strip().lower()
    if name in _ANYTHING:
        return True
    if name in _COLORS:
        return parse_color(v, (0, 0, 0, 255)) is not None
    if name in _NUMBERS:
        return bool(_NUMBERS[name].fullmatch(v)) or (name == "z-index" and v == "auto")
    if name in _KEYWORDS:
        return v in _KEYWORDS[name]
    if name == "line-height" and _NUMBER.fullmatch(v):
        return True
    return v in _LENGTHS[name] or bool(_LENGTH.fullmatch(v)) or calc.is_valid(v)


def check_declaration(name: str, value: str, context: str) -> bool:
    """Warn about `name: value` (a longhand) if domparse can't use it.

    Returns False when the declaration should be dropped.
    """
    where = f"{name}: {short(value, 40)}  (in {short(context)})"
    if name not in SUPPORTED:
        hint = _HINTS.get(name)
        warn(f"unsupported property, ignored: {where}" + (f" — {hint}" if hint else ""))
        return False
    if value.strip().lower() in GLOBAL_KEYWORDS:
        return True
    func = _bad_function(value)
    if func and not (name in _LENGTHS and calc.is_valid(value)):
        warn(f"{func}() not supported here, declaration ignored: {where}")
        return False
    if not _value_ok(name, value):
        hint = {"display": f" — {_DISPLAY_HINT}",
                "border-radius": " — one radius for all four corners is supported"}.get(name, "")
        kind = "color" if name in _COLORS else "value"
        warn(f"unsupported or invalid {kind}, declaration ignored: {where}{hint}")
        return False
    return True


def check_shorthand(name: str, value: str, context: str) -> bool:
    """Warn about parts of a shorthand that its expansion would silently lose.

    Returns False when the whole shorthand should be dropped.
    """
    if name != "background" or not _bad_function(value):
        return True
    where = f"{short(value, 40)}  (in {short(context)})"
    has_color = any(
        parse_color(tok.strip(","), (0, 0, 0, 255)) is not None
        for tok in split_values(value)  # keeps `linear-gradient(...)` in one piece
    )
    if has_color:
        warn(f"background images and gradients are not supported, "
             f"only the plain color is used: background: {where}")
        return True
    warn(f"background images and gradients are not supported, "
         f"declaration ignored: background: {where}")
    return False


def check_at_rule(prelude: str) -> None:
    keyword = prelude.split(None, 1)[0] if prelude.split() else prelude
    warn(f"{keyword} rules are not supported and are skipped: {short(prelude)}")


def check_inline_box(el, style: dict[str, str]) -> None:
    """Horizontal margin/padding/border on an inline element is not laid out."""
    if style.get("display") != "inline" or el.tag == "br":
        return
    parent = getattr(el.parent, "style", {})
    if parent.get("display") in ("flex", "inline-flex"):
        return  # flex items are blocks, their margins work
    used = [
        prop for prop in ("margin-left", "margin-right", "padding-left", "padding-right")
        if _LENGTH.fullmatch(style.get(prop, "0").lower()) and float(
            re.match(r"-?[\d.]*", style.get(prop, "0")).group() or 0) != 0
    ]
    if used:
        warn(f"{', '.join(used)} on inline element {el!r} is ignored — "
             f"put the elements in a flex container and use gap")
