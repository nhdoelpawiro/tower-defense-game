"""Apply stylesheets to the DOM: selector matching, cascade order, inheritance.

After `compute_styles(doc)` every element's `.style` dict holds its computed
longhand properties (font-size resolved to px; other values kept as strings).
"""
from __future__ import annotations

from dataclasses import dataclass

from .css_parser import Declaration, expand_declaration, parse_declarations, parse_stylesheet
from .dom import Document, Element
from .selectors import Selector
from .stylesheets import StylesheetLoader, collect_author_css
from .grid import grid_as_flex
from .units import resolve_font_size
from .validate_css import check_inline_box
from .variables import substitute

INHERITED = frozenset({
    "color", "cursor", "font-family", "font-size", "font-style", "font-weight",
    "letter-spacing", "line-height", "list-style-type", "text-align",
    "text-transform", "visibility", "white-space",
})

UA_CSS = """
html, body, div, p, section, article, header, footer, nav, main, aside,
ul, ol, li, h1, h2, h3, h4, h5, h6, form, figure, blockquote, pre, table,
dl, dt, dd, hr, address, fieldset { display: block; }
head, style, script, title, meta, link, template, base { display: none; }
img { display: inline-block; }
svg, canvas, video, audio, iframe, object, embed { display: none; }
[hidden], dialog { display: none; }
dialog[open] { display: block; }
body { margin: 8px; }
p, ul, ol, dl, blockquote { margin-top: 1em; margin-bottom: 1em; }
ul, ol { padding-left: 40px; }
h1 { font-size: 2em; margin: .67em 0; font-weight: bold; }
h2 { font-size: 1.5em; margin: .83em 0; font-weight: bold; }
h3 { font-size: 1.17em; margin: 1em 0; font-weight: bold; }
hr { border: 1px inset gray; margin: 8px 0; }
b, strong { font-weight: bold; }
small { font-size: smaller; }
i, em { font-style: italic; }
pre { white-space: pre; font-family: monospace; }
code, kbd { font-family: monospace; }
"""

_Indexed = tuple[int, Selector, list[Declaration]]  # (origin, selector, decls)


def _index(css: str, origin: int) -> list[_Indexed]:
    return [
        (origin, sel, rule.declarations)
        for rule in parse_stylesheet(css, check=origin != 0)  # the UA sheet is trusted
        for sel in rule.selectors
    ]


def _ranked(el: Element, indexed: list[_Indexed]) -> list[Declaration]:
    """Every declaration that applies to `el`, lowest priority first."""
    ranked = []
    for order, (origin, sel, decls) in enumerate(indexed):
        if sel.matches(el):
            spec = sel.specificity
            for j, d in enumerate(decls):
                ranked.append(((d.important, origin, 0, spec, order, j), d))
    inline = parse_declarations(el.attrs.get("style", ""), f"style attribute of {el!r}")
    for j, d in enumerate(inline):
        ranked.append(((d.important, 1, 1, (0, 0, 0), 0, j), d))
    ranked.sort(key=lambda item: item[0])
    return [d for _, d in ranked]


def _specified(decls: list[Declaration], custom: dict[str, str]) -> dict[str, str]:
    """Winning value per longhand, with var() substituted. Updates `custom`."""
    for d in decls:
        if d.name.startswith("--"):
            custom[d.name] = d.value
    out: dict[str, str] = {}
    for d in decls:
        if d.name.startswith("--"):
            continue
        if not d.deferred:
            out[d.name] = d.value
            continue
        value = substitute(d.value, custom, d.context)
        if value is not None:
            resolved = Declaration(d.name, value, d.important, d.context)
            out.update((x.name, x.value) for x in expand_declaration(resolved))
    return out


def _font_px(style: dict[str, str], default: float = 16.0) -> float:
    try:
        return float(style.get("font-size", "").removesuffix("px"))
    except ValueError:
        return default


@dataclass
class CascadeState:
    """What restyle() needs to recompute styles without re-reading the CSS."""

    indexed: list[_Indexed]
    root_font: float
    viewport: tuple[float, float]
    check: bool = True  # report problems found while computing styles


def _compute(el: Element, parent_style: dict[str, str], state: CascadeState, root_fs: float) -> None:
    style = {k: v for k, v in parent_style.items() if k in INHERITED or k.startswith("--")}
    custom = {k: v for k, v in style.items() if k.startswith("--")}
    for name, value in _specified(_ranked(el, state.indexed), custom).items():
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
    style.update(custom)
    for side in ("width", "height"):  # <img width="22"> works like CSS width: 22px
        if el.tag == "img" and side not in style and el.attrs.get(side, "").isdigit():
            style[side] = el.attrs[side] + "px"
    style.setdefault("display", "inline")
    style.setdefault("position", "static")
    grid_as_flex(style)
    fs = resolve_font_size(style.get("font-size"), _font_px(parent_style), root_fs, *state.viewport)
    style["font-size"] = f"{fs:g}px"
    el.style = style
    if state.check:
        check_inline_box(el, style)

    if isinstance(el.parent, Document):  # the root element defines `rem`
        root_fs = fs
    for child in el.element_children:
        _compute(child, style, state, root_fs)


def restyle(doc: Document) -> None:
    """Recompute every element's style after the DOM changed (classes,
    attributes, :hover...). Reuses the stylesheets from compute_styles."""
    if doc.cascade is None:
        raise ValueError("restyle() needs a document that went through compute_styles()")
    initial = {"color": "black", "font-size": f"{doc.cascade.root_font:g}px"}
    for child in doc.element_children:
        _compute(child, initial, doc.cascade, doc.cascade.root_font)


def compute_styles(
    doc: Document,
    extra_css: str = "",
    root_font: float = 16.0,
    loader: StylesheetLoader | None = None,
    viewport: tuple[float, float] = (0.0, 0.0),
) -> None:
    """Fill `.style` on every element from the UA sheet, <link> stylesheets
    and <style> tags (in document order, read through `loader`), `extra_css`
    (an author sheet after those) and inline `style` attributes.

    `viewport` (width, height) is what vw/vh in font sizes refer to."""
    author_css = collect_author_css(doc, loader) + "\n" + extra_css
    indexed = _index(UA_CSS, 0) + _index(author_css, 1)
    doc.cascade = CascadeState(indexed, root_font, viewport)
    restyle(doc)
