"""DOM node types: Document, Element and Text."""
from __future__ import annotations

from typing import Iterator


class Node:
    def __init__(self) -> None:
        self.parent: Element | None = None


class Text(Node):
    def __init__(self, data: str) -> None:
        super().__init__()
        self.data = data

    def __repr__(self) -> str:
        return f"Text({self.data!r})"


class Element(Node):
    def __init__(self, tag: str, attrs: dict[str, str] | None = None) -> None:
        super().__init__()
        self.tag = tag.lower()
        self.attrs: dict[str, str] = dict(attrs or {})
        self.children: list[Node] = []
        self.style: dict[str, str] = {}  # computed style, filled by cascade
        self.line: int | None = None  # source line of the start tag, for messages
        self.hovered = False  # under the mouse (or an ancestor of what is), for :hover

    # --- attributes -------------------------------------------------------
    @property
    def id(self) -> str | None:
        return self.attrs.get("id")

    @property
    def classes(self) -> list[str]:
        return self.attrs.get("class", "").split()

    def add_class(self, name: str) -> None:
        if name not in self.classes:
            self.attrs["class"] = " ".join([*self.classes, name])

    def remove_class(self, name: str) -> None:
        self.attrs["class"] = " ".join(c for c in self.classes if c != name)

    def set_text(self, text: str) -> None:
        """Replace all content with plain text (like JavaScript's textContent = ...)."""
        self.children = []
        self.append(Text(text))

    # --- tree -------------------------------------------------------------
    @property
    def element_children(self) -> list[Element]:
        return [c for c in self.children if isinstance(c, Element)]

    def append(self, node: Node) -> Node:
        node.parent = self
        self.children.append(node)
        return node

    def iter(self) -> Iterator[Element]:
        """This element and all descendant elements, in document order."""
        yield self
        for child in self.children:
            if isinstance(child, Element):
                yield from child.iter()

    def ancestors(self) -> Iterator[Element]:
        node = self.parent
        while node is not None and not isinstance(node, Document):
            yield node
            node = node.parent

    def text_content(self) -> str:
        return "".join(
            c.data if isinstance(c, Text) else c.text_content()
            for c in self.children
            if isinstance(c, (Text, Element))
        )

    # --- queries ----------------------------------------------------------
    def query_all(self, selector: str) -> list[Element]:
        from .selectors import select_all

        return select_all(self, selector)

    def query(self, selector: str) -> Element | None:
        found = self.query_all(selector)
        return found[0] if found else None

    def get_element_by_id(self, element_id: str) -> Element | None:
        return next((e for e in self.iter() if e.id == element_id), None)

    # --- debugging --------------------------------------------------------
    def pretty(self, indent: int = 0, show_style: bool = False) -> str:
        pad = "  " * indent
        attrs = "".join(f' {k}="{v}"' for k, v in self.attrs.items())
        lines = [f"{pad}<{self.tag}{attrs}>"]
        if show_style and self.style:
            decls = "; ".join(f"{k}: {v}" for k, v in sorted(self.style.items()))
            lines.append(f"{pad}  {{{decls}}}")
        for child in self.children:
            if isinstance(child, Element):
                lines.append(child.pretty(indent + 1, show_style))
            elif isinstance(child, Text) and child.data.strip():
                lines.append(f"{pad}  {child.data.strip()!r}")
        return "\n".join(lines)

    def __repr__(self) -> str:
        ident = f"#{self.id}" if self.id else ""
        cls = "".join(f".{c}" for c in self.classes)
        return f"<{self.tag}{ident}{cls}>"


class Document(Element):
    def __init__(self) -> None:
        super().__init__("#document")
        self.cascade = None  # cascade.CascadeState once styles are computed

    @property
    def document_element(self) -> Element | None:
        return next(iter(self.element_children), None)

    def _child_of_root(self, tag: str) -> Element | None:
        root = self.document_element
        if root is None:
            return None
        return next((c for c in root.element_children if c.tag == tag), None)

    @property
    def head(self) -> Element | None:
        return self._child_of_root("head")

    @property
    def body(self) -> Element | None:
        return self._child_of_root("body")
