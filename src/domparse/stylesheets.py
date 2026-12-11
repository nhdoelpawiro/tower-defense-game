"""Gather a document's author CSS the way a browser does.

<link rel="stylesheet" href="..."> and <style> are read in document
order, and `@import` rules are inlined. Relative paths are resolved
against the HTML file's folder (for <link>/<style>) or the importing
CSS file's folder (for @import). Only local files are read: http(s)
URLs and missing files are skipped with a warning.
"""
from __future__ import annotations

import re
from pathlib import Path

from .diagnostics import warn
from .dom import Document

_IMPORT = re.compile(
    r"""@import\s+(?:url\(\s*)?["']?([^"')\s;]+)["']?\s*\)?[^;]*;""", re.I
)
_REMOTE = re.compile(r"^[a-z][a-z0-9+.-]*://|^//", re.I)


class StylesheetLoader:
    def __init__(self, base_dir: str | Path = ".") -> None:
        self.base_dir = Path(base_dir)

    def _resolve(self, href: str, base_dir: Path) -> Path | None:
        href = href.split("#")[0].split("?")[0]
        if not href or _REMOTE.match(href) or href.startswith("data:"):
            warn(f"only local stylesheets are loaded, skipping {href!r}")
            return None
        return (base_dir / href.removeprefix("file://")).resolve()

    def inline_imports(self, css: str, base_dir: Path, seen: frozenset[Path] = frozenset()) -> str:
        """Replace each `@import` with the imported file's CSS."""

        def replace(m: re.Match) -> str:
            path = self._resolve(m.group(1), base_dir)
            return "" if path is None else self.load_path(path, seen)

        return _IMPORT.sub(replace, css)

    def load_path(self, path: Path, seen: frozenset[Path] = frozenset()) -> str:
        if path in seen:
            warn(f"stylesheet {path} @imports itself (directly or through another file), skipped")
            return ""
        try:
            css = path.read_text(encoding="utf-8")
        except OSError as exc:
            warn(f"cannot read stylesheet {path}: {exc}")
            return ""
        return self.inline_imports(css, path.parent, seen | {path})

    def load(self, href: str) -> str:
        """CSS for an href relative to the HTML document's folder."""
        path = self._resolve(href, self.base_dir)
        return "" if path is None else self.load_path(path)


def _is_stylesheet_link(el) -> bool:
    return (
        el.tag == "link"
        and "stylesheet" in el.attrs.get("rel", "").lower().split()
        and "alternate" not in el.attrs.get("rel", "").lower().split()
        and "disabled" not in el.attrs
        and bool(el.attrs.get("href"))
    )


def collect_author_css(doc: Document, loader: StylesheetLoader | None = None) -> str:
    """All <link> stylesheets and <style> blocks, in document order."""
    loader = loader or StylesheetLoader()
    parts = []
    for el in doc.iter():
        if el.tag == "style":
            parts.append(loader.inline_imports(el.text_content(), loader.base_dir))
        elif _is_stylesheet_link(el):
            parts.append(loader.load(el.attrs["href"]))
    return "\n".join(parts)
