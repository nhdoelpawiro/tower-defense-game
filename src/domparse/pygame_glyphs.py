"""Per-text font fallback, like browsers do for characters a font lacks.

fontconfig hands back a stand-in font for any family it doesn't know, and
that font draws missing characters as boxes instead of reporting them as
missing. So a character counts as missing when it renders exactly like a
codepoint no font has (U+FFFF).
"""
from __future__ import annotations

import pygame

# tried in order when the page's own fonts can't draw a character
FALLBACK_FAMILIES = "notosanssymbols2,notosanssymbols,dejavusans,notosans,freeserif,symbola"
_NOTDEF = "￿"


class GlyphChecker:
    def __init__(self) -> None:
        self._notdef: dict[int, bytes] = {}
        self._known: dict[tuple[int, str], bool] = {}

    @staticmethod
    def _pixels(font: pygame.font.Font, ch: str) -> bytes:
        surf = font.render(ch, False, (255, 255, 255))
        return pygame.image.tobytes(surf, "RGBA") + str(surf.get_size()).encode()

    def has(self, font: pygame.font.Font, text: str) -> bool:
        """Can `font` draw every character of `text`? (ASCII is assumed fine.)"""
        for ch in set(text):
            if ord(ch) < 0x250 or ch.isspace():
                continue
            key = (id(font), ch)
            if key not in self._known:
                if id(font) not in self._notdef:
                    self._notdef[id(font)] = self._pixels(font, _NOTDEF)
                self._known[key] = self._pixels(font, ch) != self._notdef[id(font)]
            if not self._known[key]:
                return False
        return True
