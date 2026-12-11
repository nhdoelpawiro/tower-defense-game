"""Optional pygame integration: real font metrics and drawing.

    fonts = PygameFonts({"pixel": "assets/pixel.ttf"})   # optional font files
    items = domparse.render_items(html, css, 800, 600, measurer=fonts)
    draw(screen, items, fonts)
"""
from __future__ import annotations

from collections import OrderedDict

import pygame

from .paint import DrawItem, ImageItem, RoundRect, TextItem
from .pygame_glyphs import FALLBACK_FAMILIES, GlyphChecker
from .pygame_images import PygameImages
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
        self._glyphs = GlyphChecker()
        self._surfaces: OrderedDict[tuple, pygame.Surface] = OrderedDict()

    def font(self, spec: FontSpec) -> pygame.font.Font:
        families = [f.strip() for f in spec.family.lower().split(",") if f.strip()]
        size = max(1, round(spec.size))
        key = (spec.family.lower(), size, spec.bold, spec.italic)
        font = self._fonts.get(key)
        if font is None:
            path = next((self.files[f] for f in families if f in self.files), None)
            if path:
                font = pygame.font.Font(path, size)
                font.bold, font.italic = spec.bold, spec.italic
            else:  # SysFont tries each comma-separated name in turn
                names = ",".join(GENERIC_FAMILIES.get(f, f.replace(" ", "")) for f in families)
                font = pygame.font.SysFont(names or "sans", size, spec.bold, spec.italic)
            self._fonts[key] = font
        return font

    # --- TextMeasurer protocol ---------------------------------------------
    def font_for(self, spec: FontSpec, text: str) -> pygame.font.Font:
        """The page's font, or a fallback font if it lacks characters in `text`."""
        font = self.font(spec)
        if self._glyphs.has(font, text):
            return font
        for family in FALLBACK_FAMILIES.split(","):
            fallback = self.font(FontSpec(family, spec.size, spec.bold, spec.italic))
            if self._glyphs.has(fallback, text):
                return fallback
        return font

    def text_width(self, text: str, font: FontSpec) -> float:
        return self.font_for(font, text).size(text)[0]

    def font_height(self, font: FontSpec) -> float:
        return self.font(font).get_height()

    # --- rendering ------------------------------------------------------------
    def _render_text(self, item: TextItem) -> pygame.Surface:
        font = self.font_for(item.font, item.text)
        if not item.letter_spacing:
            return font.render(item.text, True, item.color[:3])
        glyphs = [font.render(ch, True, item.color[:3]) for ch in item.text]
        advances = [font.size(ch)[0] + item.letter_spacing for ch in item.text]
        width = max(1, round(sum(advances)))
        surf = pygame.Surface((width, font.get_height()), pygame.SRCALPHA)
        x = 0.0
        for glyph, advance in zip(glyphs, advances):
            surf.blit(glyph, (round(x), 0))
            x += advance
        return surf

    def render(self, item: TextItem) -> pygame.Surface:
        key = (item.text, item.font, item.color, item.letter_spacing)
        surf = self._surfaces.get(key)
        if surf is not None:
            self._surfaces.move_to_end(key)
            return surf
        surf = self._render_text(item)
        if item.color[3] < 255:
            surf.set_alpha(item.color[3])
        self._surfaces[key] = surf
        if len(self._surfaces) > self.cache_size:
            self._surfaces.popitem(last=False)
        return surf


def _draw_round(surface: pygame.Surface, item: RoundRect) -> None:
    if item.color[3] == 255:
        pygame.draw.rect(surface, item.color[:3], (item.x, item.y, item.w, item.h),
                         item.width, border_radius=item.radius)
        return
    layer = pygame.Surface((item.w, item.h), pygame.SRCALPHA)
    pygame.draw.rect(layer, item.color, (0, 0, item.w, item.h), item.width,
                     border_radius=item.radius)
    surface.blit(layer, (item.x, item.y))


def draw(
    surface: pygame.Surface, items: list[DrawItem], fonts: PygameFonts,
    images: PygameImages | None = None,
) -> None:
    """Draw rect tuples, RoundRects, TextItems and, given `images`, ImageItems."""
    for item in items:
        if isinstance(item, ImageItem):
            if images is not None:
                images.draw(surface, item)
            continue
        if isinstance(item, TextItem):
            surface.blit(fonts.render(item), (item.x, item.y))
            continue
        if isinstance(item, RoundRect):
            _draw_round(surface, item)
            continue
        x, y, w, h, rgba = item
        if rgba[3] == 255:
            surface.fill(rgba[:3], (x, y, w, h))
        else:
            layer = pygame.Surface((w, h), pygame.SRCALPHA)
            layer.fill(rgba)
            surface.blit(layer, (x, y))
