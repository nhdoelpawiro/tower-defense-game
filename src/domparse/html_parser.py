"""Build a DOM tree from HTML using the standard-library tokenizer."""
from __future__ import annotations

from html.parser import HTMLParser

from .dom import Document, Element, Node, Text

VOID = frozenset(
    "area base br col embed hr img input link meta param source track wbr".split()
)
_BLOCKS = frozenset(
    "address article aside blockquote div dl fieldset figure footer form "
    "h1 h2 h3 h4 h5 h6 header hr main nav ol p pre section table ul".split()
)
# Open tag -> start tags that implicitly close it (e.g. <li>a<li>b).
AUTO_CLOSE: dict[str, frozenset[str]] = {
    "p": _BLOCKS,
    "li": frozenset({"li"}),
    "dt": frozenset({"dt", "dd"}),
    "dd": frozenset({"dt", "dd"}),
    "option": frozenset({"option"}),
    "tr": frozenset({"tr"}),
    "td": frozenset({"td", "th", "tr"}),
    "th": frozenset({"td", "th", "tr"}),
}


class _TreeBuilder(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.doc = Document()
        self.stack: list[Element] = [self.doc]

    def _make(self, tag: str, attrs: list[tuple[str, str | None]]) -> Element:
        while len(self.stack) > 1 and tag in AUTO_CLOSE.get(self.stack[-1].tag, ()):
            self.stack.pop()
        el = Element(tag, {k: ("" if v is None else v) for k, v in attrs})
        self.stack[-1].append(el)
        return el

    def handle_starttag(self, tag, attrs):
        el = self._make(tag, attrs)
        if el.tag not in VOID:
            self.stack.append(el)

    def handle_startendtag(self, tag, attrs):
        self._make(tag, attrs)  # treat <x/> as closed

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                return
        # stray end tag: ignored, like browsers do

    def handle_data(self, data):
        parent = self.stack[-1]
        last = parent.children[-1] if parent.children else None
        if isinstance(last, Text):
            last.data += data
        else:
            parent.append(Text(data))


def _move_children(nodes: list[Node], new_parent: Element) -> None:
    for node in nodes:
        new_parent.append(node)


def _normalize(doc: Document) -> None:
    """Guarantee a <html> root containing a <body>, like browsers do."""
    html = next((c for c in doc.element_children if c.tag == "html"), None)
    if html is None:
        html = Element("html")
        orphans, doc.children = doc.children, []
        doc.append(html)
        _move_children(orphans, html)
    else:  # drop stray nodes outside <html> into it
        stray = [c for c in doc.children if c is not html]
        doc.children = [html]
        _move_children(stray, html)

    if not any(c.tag == "body" for c in html.element_children):
        keep = [c for c in html.children if isinstance(c, Element) and c.tag == "head"]
        moved = [c for c in html.children if not any(c is k for k in keep)]
        html.children = keep
        body = Element("body")
        html.append(body)
        _move_children(moved, body)


def parse_html(source: str) -> Document:
    builder = _TreeBuilder()
    builder.feed(source)
    builder.close()
    _normalize(builder.doc)
    return builder.doc
