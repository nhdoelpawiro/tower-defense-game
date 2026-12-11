# This module is written by copilot.

"""Pure-Python HTML + CSS -> DOM with computed styles -> layout -> draw items.

    import domparse
    doc = domparse.parse_file("ui/index.html")      # follows <link rel="stylesheet">
    doc = domparse.parse(html, css)                 # or from strings
    doc.query(".card").style["background-color"]
    rects = domparse.render(html, css, 800, 600)    # [(x, y, w, h, (r, g, b, a)), ...]
    items = domparse.draw_list(domparse.layout(doc, 800, 600, measurer=fonts))
    domparse.dispatch_click(root_box, x, y, {"start": start})  # <button onclick="start">

Stylesheets come from <link rel="stylesheet" href="..."> and <style>, in
document order, with @import inlined; relative hrefs resolve against the
HTML file's folder (parse_file) or `base_path` (parse, default: cwd).

For real font metrics and drawing, see domparse.pygame_backend (needs pygame).
"""
from pathlib import Path

from .cascade import compute_styles, restyle
from .colors import parse_color
from .css_parser import Declaration, Rule, parse_declarations, parse_stylesheet
from .diagnostics import DomParseError, DomParseWarning, strict_mode
from .dom import Document, Element, Text
from .events import (
    check_handlers, click_target, cursor_at, dispatch_click, hit_test, update_hover,
)
from .html_parser import parse_html
from .layout import Box, layout
from .paint import DrawItem, TextItem, draw_list, to_tuples
from .selectors import parse_selector
from .stylesheets import StylesheetLoader
from .text import ApproxMeasurer, FontSpec, TextFragment, TextMeasurer


def parse(
    html: str, css: str = "", base_path: str | Path = ".", strict: bool = False,
    viewport: tuple[float, float] = (0.0, 0.0),
) -> Document:
    """Parse HTML and apply its <link>/<style> sheets, then `css`, then inline
    styles. Relative stylesheet hrefs resolve against `base_path`.

    Unsupported HTML/CSS gives a DomParseWarning (an exception with
    `strict`); broken input raises DomParseError. See diagnostics.py.
    `viewport` (width, height) is what vw/vh in font sizes refer to.
    """
    with strict_mode(strict):
        doc = parse_html(html)
        compute_styles(doc, css, loader=StylesheetLoader(base_path), viewport=viewport)
    return doc


def parse_file(
    path: str | Path, css: str = "", strict: bool = False,
    viewport: tuple[float, float] = (0.0, 0.0),
) -> Document:
    """Read an .html file; its stylesheet links resolve next to it."""
    path = Path(path)
    return parse(path.read_text(encoding="utf-8"), css, path.parent, strict, viewport)


def render(
    html: str, css: str = "", width: float = 800, height: float = 600,
    borders: bool = True, measurer: TextMeasurer | None = None,
    base_path: str | Path = ".",
) -> list[tuple]:
    """HTML + CSS straight to [(x, y, w, h, (r, g, b, a)), ...] (no text)."""
    doc = parse(html, css, base_path)
    return to_tuples(layout(doc, width, height, measurer), borders)


def render_items(
    html: str, css: str = "", width: float = 800, height: float = 600,
    borders: bool = True, measurer: TextMeasurer | None = None,
    base_path: str | Path = ".",
) -> list[DrawItem]:
    """HTML + CSS to rect tuples and TextItems in paint order."""
    doc = parse(html, css, base_path)
    return draw_list(layout(doc, width, height, measurer), borders)


__all__ = [
    "ApproxMeasurer", "Box", "Declaration", "Document", "DomParseError",
    "DomParseWarning", "DrawItem", "Element",
    "FontSpec", "Rule", "StylesheetLoader", "Text", "TextFragment", "TextItem",
    "TextMeasurer", "check_handlers", "click_target", "compute_styles", "cursor_at",
    "dispatch_click", "draw_list", "hit_test", "layout", "parse", "restyle", "update_hover",
    "parse_color", "parse_declarations", "parse_file", "parse_html",
    "parse_selector", "parse_stylesheet", "render", "render_items", "to_tuples",
]
