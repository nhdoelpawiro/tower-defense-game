"""An HTML file as an interactive pygame UI.

    page = Page("ui/title.html", (1280, 720), handlers={"start": start})
    ...
    for event in pygame.event.get():
        page.handle_event(event)   # hover, cursor and onclick handlers
    page.draw(screen)

Handlers get the clicked element and may change the DOM (attributes,
classes, text); the page re-styles and re-lays itself out after each
handler. After changing the DOM from anywhere else, call page.refresh().
"""
from __future__ import annotations

from pathlib import Path
from typing import Callable

import pygame

from . import draw_list, layout, parse_file
from .cascade import restyle
from .dom import Element
from .diagnostics import DomParseError
from .events import check_handlers, cursor_at, dispatch_click, update_hover
from .pygame_backend import PygameFonts, draw
from .pygame_images import PygameImages

_CURSORS = {
    "pointer": pygame.SYSTEM_CURSOR_HAND,
    "text": pygame.SYSTEM_CURSOR_IBEAM,
    "move": pygame.SYSTEM_CURSOR_SIZEALL,
    "crosshair": pygame.SYSTEM_CURSOR_CROSSHAIR,
    "not-allowed": pygame.SYSTEM_CURSOR_NO,
    "wait": pygame.SYSTEM_CURSOR_WAIT,
}


class Page:
    def __init__(
        self,
        path: str | Path,
        size: tuple[int, int],
        handlers: dict[str, Callable[[Element], object]] | None = None,
        fonts: PygameFonts | None = None,
        strict: bool = False,
    ) -> None:
        self.size = size
        self.handlers = handlers or {}
        self.fonts = fonts or PygameFonts()
        self.doc = parse_file(path, strict=strict, viewport=size)
        self.images = PygameImages(Path(path).parent)  # <img src> is relative to the page
        check_handlers(self.doc, self.handlers)
        self._cursor = "auto"
        self._layout()

    def query(self, selector: str) -> Element | None:
        return self.doc.query(selector)

    def query_all(self, selector: str) -> list[Element]:
        return self.doc.query_all(selector)

    def rect(self, element_id: str) -> pygame.Rect:
        """Position and size on screen of the element with this id, e.g.
        page.rect("field") -> Rect(0, 0, 1024, 512). Use .size, .width, .x etc.
        Raises DomParseError if no element has that id or it isn't displayed."""
        el = self.doc.query(f"#{element_id}")
        if el is None:
            raise DomParseError(f'no element with id="{element_id}"')
        box = self._boxes.get(el)
        if box is None:
            raise DomParseError(f'element id="{element_id}" is not displayed (display: none?)')
        left, top = round(box.x), round(box.y)
        return pygame.Rect(left, top, round(box.x + box.w) - left, round(box.y + box.h) - top)

    def refresh(self) -> None:
        """Re-apply the CSS and re-lay out after the DOM changed."""
        restyle(self.doc)
        self._layout()

    def _layout(self) -> None:
        self.root = layout(self.doc, *self.size, measurer=self.fonts)
        self.items = draw_list(self.root)
        self._boxes = {}  # element -> its layout box, for rect()
        stack = [self.root]
        while stack:
            box = stack.pop()
            self._boxes.setdefault(box.element, box)
            stack.extend(box.children)
        self._surface = None  # the cached rendering is out of date

    def _set_cursor(self, x: float, y: float) -> None:
        cursor = cursor_at(self.root, x, y)
        if cursor != self._cursor and pygame.display.get_init():
            try:
                pygame.mouse.set_cursor(_CURSORS.get(cursor, pygame.SYSTEM_CURSOR_ARROW))
            except pygame.error:
                pass  # e.g. no system cursors on this video driver: keep the current one
        self._cursor = cursor

    def handle_event(self, event: pygame.event.Event) -> bool:
        """Feed a pygame event; returns True if a click ran an onclick handler."""
        if event.type == pygame.MOUSEMOTION:
            if update_hover(self.doc, self.root, *event.pos):
                self.refresh()
            self._set_cursor(*event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if dispatch_click(self.root, *event.pos, self.handlers):
                self.refresh()
                return True
        return False

    def draw(self, surface: pygame.Surface) -> None:
        """Blit the page; it is only re-rendered after refresh() or a layout change."""
        if self._surface is None:
            self._surface = pygame.Surface(self.size, pygame.SRCALPHA)
            if pygame.display.get_surface() is not None:
                self._surface = self._surface.convert_alpha()
            draw(self._surface, self.items, self.fonts, self.images)
        surface.blit(self._surface, (0, 0))
