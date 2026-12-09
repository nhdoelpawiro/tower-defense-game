"""Draw an HTML + CSS UI with pygame. Run from the folder above this package:

    python -m domparse.demo

The UI lives in demo_ui/index.html, which links style.css like a web page.
Resize the window to re-layout; press R to reload the HTML and CSS files.
"""
from pathlib import Path

import pygame

from . import draw_list, layout, parse_file
from .pygame_backend import PygameFonts, draw

PAGE = Path(__file__).parent / "demo_ui" / "index.html"


def main() -> None:
    pygame.init()
    screen = pygame.display.set_mode((800, 600), pygame.RESIZABLE)
    fonts = PygameFonts()
    doc = parse_file(PAGE)  # parse + cascade once; only re-layout on resize

    def relayout():
        return draw_list(layout(doc, *screen.get_size(), measurer=fonts))

    items = relayout()
    clock = pygame.time.Clock()
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return
            if event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                doc = parse_file(PAGE)
                items = relayout()
            elif event.type == pygame.VIDEORESIZE:
                items = relayout()
        screen.fill("black")
        draw(screen, items, fonts)
        pygame.display.flip()
        clock.tick(60)


if __name__ == "__main__":
    main()
