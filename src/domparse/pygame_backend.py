"""Optional pygame integration: real font metrics and drawing.

    fonts = PygameFonts({"pixel": "assets/pixel.ttf"})   # optional font files
    items = domparse.render_items(html, css, 800, 600, measurer=fonts)
    draw(screen, items, fonts)
"""
from __future__ import annotations

from collections import OrderedDict

import pygame

from .paint import DrawItem, TextItem
from .text import FontSpec

GENERIC_FAMILIES = {
    "sans-serif": "dejavusans,liberationsans,arial,helvetica",
    "system-ui": "dejavusans,liberationsans,segoeui,arial",
    "serif": "dejavuserif,liberationserif,timesnewroman,georgia",
    "monospace": "dejavusansmono,liberationmono,couriernew,consolas",
}


class PygameFonts:
    """Measures text for layout and renders TextItems, with caching.

    `files` maps CSS font-family names to .ttf/.otf paths; other families
    go through pygame.font.SysFont.
    """

    def __init__(self, files: dict[str, str] | None = None, cache_size: int = 512) -> None:
        pygame.font.init()
        self.files = {k.lower(): v for k, v in (files or {}).items()}
        self.cache_size = cache_size
        self._fonts: dict[tuple, pygame.font.Font] = {}
        self._surfaces: OrderedDict[tuple, pygame.Surface] = OrderedDict()

    def font(self, spec: FontSpec) -> pygame.font.Font:
        family = spec.family.lower()
        size = max(1, round(spec.size))
        key = (family, size, spec.bold, spec.italic)
        font = self._fonts.get(key)
        if font is None:
            path = self.files.get(family)
            if path:
                font = pygame.font.Font(path, size)
                font.bold, font.italic = spec.bold, spec.italic
            else:
                names = GENERIC_FAMILIES.get(family, family)
                font = pygame.font.SysFont(names, size, spec.bold, spec.italic)
            self._fonts[key] = font
        return font

    # --- TextMeasurer protocol ---------------------------------------------
    def text_width(self, text: str, font: FontSpec) -> float:
        return self.font(font).size(text)[0]

    def font_height(self, font: FontSpec) -> float:
        return self.font(font).get_height()

    # --- rendering ------------------------------------------------------------
    def render(self, item: TextItem) -> pygame.Surface:
        key = (item.text, item.font, item.color)
        surf = self._surfaces.get(key)
        if surf is not None:
            self._surfaces.move_to_end(key)
            return surf
        surf = self.font(item.font).render(item.text, True, item.color[:3])
        if item.color[3] < 255:
            surf.set_alpha(item.color[3])
        self._surfaces[key] = surf
        if len(self._surfaces) > self.cache_size:
            self._surfaces.popitem(last=False)
        return surf


def draw(surface: pygame.Surface, items: list[DrawItem], fonts: PygameFonts) -> None:
    """Draw rect tuples and TextItems (from draw_list / render_items)."""
    for item in items:
        if isinstance(item, TextItem):
            surface.blit(fonts.render(item), (item.x, item.y))
            continue
        x, y, w, h, rgba = item
        if rgba[3] == 255:
            surface.fill(rgba[:3], (x, y, w, h))
        else:
            layer = pygame.Surface((w, h), pygame.SRCALPHA)
            layer.fill(rgba)
            surface.blit(layer, (x, y))
