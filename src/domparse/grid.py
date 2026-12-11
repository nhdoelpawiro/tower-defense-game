"""`display: grid`, single-column only, laid out as a flex column.

That covers the common uses: stacking items with `gap`, and centering
content with `place-items: center`. Column templates, spans and named
areas are not supported (validate_css warns about them).
"""
from __future__ import annotations

_VERTICAL = {"center", "start", "end", "flex-start", "flex-end"}


def grid_as_flex(style: dict[str, str]) -> None:
    """Rewrite a computed grid style, in place, into the equivalent flex column."""
    display = style.get("display")
    if display not in ("grid", "inline-grid"):
        return
    style["display"] = "flex" if display == "grid" else "inline-flex"
    style["flex-direction"] = "column"
    # grid justify-items = horizontal (the flex column's cross axis)
    horizontal = style.pop("justify-items", "stretch")
    vertical = style.get("align-items", "stretch")
    style["align-items"] = "stretch" if horizontal in ("normal", "stretch") else horizontal
    # grid align-items = vertical placement (the flex column's main axis)
    style["justify-content"] = vertical if vertical in _VERTICAL else "flex-start"
