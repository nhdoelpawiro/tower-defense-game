import random
import renderer
import pygame
import birds.bird
import birds.green
import birds.red
from domparse import parse, layout, draw_list
from domparse.pygame_backend import PygameFonts, draw

def randomCells(count, width, height, cellSize):
    """Return `count` distinct grid-aligned positions that fit fully on screen."""
    cols = width // cellSize
    rows = height // cellSize
    cells = random.sample(range(cols * rows), count)
    return [((cell % cols) * cellSize, (cell // cols) * cellSize) for cell in cells]

def main():
    render = renderer.Renderer(1280, 720)
    fonts = PygameFonts()
    with open("./src/ui/index.html") as f:
        html = f.read()
    doc = parse(html)
    items = draw_list(layout(doc, 1280, 720, measurer=fonts))
    positions = randomCells(20, render.width, render.height, birds.bird.Bird.SIZE)
    birdies = [random.choice((birds.green.GreenBird, birds.red.RedBird))(pos) for pos in positions]
    clock = pygame.time.Clock()
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
        render.fillBackground(255, 0, 255)
        for birdie in birdies:
            birdie.draw(render)
        draw(render.window, items, fonts)
        render.flip()
        clock.tick(60)
    pygame.quit()

if __name__ == "__main__":
    main()