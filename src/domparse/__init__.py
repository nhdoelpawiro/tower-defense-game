# This module is written by copilot.

"""Pure-Python HTML + CSS -> DOM with computed styles -> layout -> draw items.

    import domparse
    doc = domparse.parse_file("ui/index.html")      # follows <link rel="stylesheet">
    doc = domparse.parse(html, css)                 # or from strings
    doc.query(".card").style["background-color"]
    rects = domparse.render(html, css, 800, 600)    # [(x, y, w, h, (r, g, b, a)), ...]
    items = domparse.draw_list(domparse.layout(doc, 800, 600, measurer=fonts))

Stylesheets come from <link rel="stylesheet" href="..."> and <style>, in
document order, with @import inlined; relative hrefs resolve against the
HTML file's folder (parse_file) or `base_path` (parse, default: cwd).

For real font metrics and drawing, see domparse.pygame_backend (needs pygame).
"""
from pathlib import Path

from .cascade import compute_styles
from .colors import parse_color
from .css_parser import Declaration, Rule, parse_declarations, parse_stylesheet
from .dom import Document, Element, Text
from .html_parser import parse_html
from .layout import Box, layout
from .paint import DrawItem, TextItem, draw_list, to_tuples
from .selectors import parse_selector
from .stylesheets import StylesheetLoader
from .text import ApproxMeasurer, FontSpec, TextFragment, TextMeasurer


def parse(html: str, css: str = "", base_path: str | Path = ".") -> Document:
    """Parse HTML and apply its <link>/<style> sheets, then `css`, then inline
    styles. Relative stylesheet hrefs resolve against `base_path`."""
    doc = parse_html(html)
    compute_styles(doc, css, loader=StylesheetLoader(base_path))
    return doc


def parse_file(path: str | Path, css: str = "") -> Document:
    """Read an .html file; its stylesheet links resolve next to it."""
    path = Path(path)
    return parse(path.read_text(encoding="utf-8"), css, path.parent)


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
    "ApproxMeasurer", "Box", "Declaration", "Document", "DrawItem", "Element",
    "FontSpec", "Rule", "StylesheetLoader", "Text", "TextFragment", "TextItem",
    "TextMeasurer", "compute_styles", "draw_list", "layout", "parse",
    "parse_color", "parse_declarations", "parse_file", "parse_html",
    "parse_selector", "parse_stylesheet", "render", "render_items", "to_tuples",
]
