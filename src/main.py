import random
import renderer
import pygame
import birds.bird
import birds.green
import birds.red

def randomCells(count, width, height, cellSize):
    """Return `count` distinct grid-aligned positions that fit fully on screen."""
    cols = width // cellSize
    rows = height // cellSize
    cells = random.sample(range(cols * rows), count)
    return [((cell % cols) * cellSize, (cell // cols) * cellSize) for cell in cells]

def main():
    render = renderer.Renderer(1280, 720)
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
        render.flip()
        clock.tick(60)
    pygame.quit()

if __name__ == "__main__":
    main()