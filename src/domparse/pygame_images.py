"""Load, scale and draw ImageItems (from <img>) with pygame.

Anything pygame.image.load reads works: PNG, JPG, GIF and (rasterized)
SVG. Relative `src` paths resolve against `base_dir`, the HTML file's folder.
"""
from __future__ import annotations

from pathlib import Path

import pygame

from .diagnostics import warn
from .paint import ImageItem


class PygameImages:
    def __init__(self, base_dir: str | Path = ".") -> None:
        self.base_dir = Path(base_dir)
        self._raw: dict[str, pygame.Surface | None] = {}
        self._scaled: dict[tuple, tuple[pygame.Surface, tuple[int, int], pygame.Rect]] = {}

    def _load(self, src: str) -> pygame.Surface | None:
        if src not in self._raw:
            path = self.base_dir / src
            try:
                self._raw[src] = pygame.image.load(str(path))
            except (pygame.error, FileNotFoundError) as exc:
                warn(f"cannot load image {path}: {exc}")
                self._raw[src] = None
        return self._raw[src]

    def _fit(self, item: ImageItem, raw: pygame.Surface):
        """(scaled surface, blit offset inside the box, visible area of the surface)."""
        iw, ih = raw.get_size()
        if item.fit == "fill" or not iw or not ih:
            size = (item.w, item.h)
        elif item.fit == "none":
            size = (iw, ih)
        else:
            pick = max if item.fit == "cover" else min
            scale = pick(item.w / iw, item.h / ih)
            size = (max(1, round(iw * scale)), max(1, round(ih * scale)))
        surf = raw if size == (iw, ih) else pygame.transform.smoothscale(raw, size)
        if pygame.display.get_surface() is not None:
            surf = surf.convert_alpha()  # match the screen's pixel format: blits get much faster
        # centered (object-position: 50% 50%); cropped to the box when bigger
        dx, dy = (item.w - size[0]) // 2, (item.h - size[1]) // 2
        area = pygame.Rect(max(0, -dx), max(0, -dy), min(item.w, size[0]), min(item.h, size[1]))
        return surf, (max(0, dx), max(0, dy)), area

    def draw(self, surface: pygame.Surface, item: ImageItem) -> None:
        if item.w <= 0 or item.h <= 0:
            return
        raw = self._load(item.src)
        if raw is None:
            return
        key = (item.src, item.w, item.h, item.fit, item.alpha)
        if key not in self._scaled:
            surf, offset, area = self._fit(item, raw)
            if item.alpha < 255:
                surf = surf.copy()
                surf.set_alpha(item.alpha)
            self._scaled[key] = (surf, offset, area)
        surf, (dx, dy), area = self._scaled[key]
        surface.blit(surf, (item.x + dx, item.y + dy), area)
