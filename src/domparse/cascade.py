"""Apply stylesheets to the DOM: selector matching, cascade order, inheritance.

After `compute_styles(doc)` every element's `.style` dict holds its computed
longhand properties (font-size resolved to px; other values kept as strings).
"""
from __future__ import annotations

from .css_parser import Declaration, parse_declarations, parse_stylesheet
from .dom import Document, Element
from .selectors import Selector
from .stylesheets import StylesheetLoader, collect_author_css
from .units import resolve_font_size

INHERITED = frozenset({
    "color", "cursor", "font-family", "font-size", "font-style", "font-weight",
    "letter-spacing", "line-height", "list-style-type", "text-align",
    "visibility", "white-space",
})

UA_CSS = """
html, body, div, p, section, article, header, footer, nav, main, aside,
ul, ol, li, h1, h2, h3, h4, h5, h6, form, figure, blockquote, pre, table,
dl, dt, dd, hr, address, fieldset { display: block; }
head, style, script, title, meta, link, template, base { display: none; }
body { margin: 8px; }
p, ul, ol, dl, blockquote { margin-top: 1em; margin-bottom: 1em; }
ul, ol { padding-left: 40px; }
h1 { font-size: 2em; margin: .67em 0; font-weight: bold; }
h2 { font-size: 1.5em; margin: .83em 0; font-weight: bold; }
h3 { font-size: 1.17em; margin: 1em 0; font-weight: bold; }
hr { border: 1px inset gray; margin: 8px 0; }
b, strong { font-weight: bold; }
i, em { font-style: italic; }
pre { white-space: pre; font-family: monospace; }
code, kbd { font-family: monospace; }
"""

_Indexed = tuple[int, Selector, list[Declaration]]  # (origin, selector, decls)


def _index(css: str, origin: int) -> list[_Indexed]:
    return [
        (origin, sel, rule.declarations)
        for rule in parse_stylesheet(css)
        for sel in rule.selectors
    ]


def _specified(el: Element, indexed: list[_Indexed]) -> dict[str, str]:
    """Winning declared value per property, in cascade order."""
    ranked = []
    for order, (origin, sel, decls) in enumerate(indexed):
        if sel.matches(el):
            spec = sel.specificity
            for j, d in enumerate(decls):
                ranked.append(((d.important, origin, 0, spec, order, j), d))
    for j, d in enumerate(parse_declarations(el.attrs.get("style", ""))):
        ranked.append(((d.important, 1, 1, (0, 0, 0), 0, j), d))
    ranked.sort(key=lambda item: item[0])
    return {d.name: d.value for _, d in ranked}


def _font_px(style: dict[str, str], default: float = 16.0) -> float:
    try:
        return float(style.get("font-size", "").removesuffix("px"))
    except ValueError:
        return default


def _compute(
    el: Element,
    parent_style: dict[str, str],
    indexed: list[_Indexed],
    root_fs: float,
) -> None:
    style = {k: v for k, v in parent_style.items() if k in INHERITED}
    for name, value in _specified(el, indexed).items():
        keyword = value.lower()
        if keyword == "inherit" or (keyword == "unset" and name in INHERITED):
            if name in parent_style:
                style[name] = parent_style[name]
            else:
                style.pop(name, None)
        elif keyword in ("initial", "unset"):
            style.pop(name, None)
        else:
            style[name] = value
    style.setdefault("display", "inline")
    style.setdefault("position", "static")
    fs = resolve_font_size(style.get("font-size"), _font_px(parent_style), root_fs)
    style["font-size"] = f"{fs:g}px"
    el.style = style

    if isinstance(el.parent, Document):  # the root element defines `rem`
        root_fs = fs
    for child in el.element_children:
        _compute(child, style, indexed, root_fs)


def compute_styles(
    doc: Document,
    extra_css: str = "",
    root_font: float = 16.0,
    loader: StylesheetLoader | None = None,
) -> None:
    """Fill `.style` on every element from the UA sheet, <link> stylesheets
    and <style> tags (in document order, read through `loader`), `extra_css`
    (an author sheet after those) and inline `style` attributes."""
    author_css = collect_author_css(doc, loader) + "\n" + extra_css
    indexed = _index(UA_CSS, 0) + _index(author_css, 1)
    initial = {"color": "black", "font-size": f"{root_font:g}px"}
    for child in doc.element_children:
        _compute(child, initial, indexed, root_font)
