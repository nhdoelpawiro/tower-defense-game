import random
import renderer
import pygame
import birds.bird
import birds.green
import birds.red
from settings import *
from domparse.page import Page

def randomCells(count, width, height, cellSize):
    cols = width // cellSize
    rows = height // cellSize
    cells = random.sample(range(cols * rows), count)
    return [((cell % cols) * cellSize, (cell // cols) * cellSize) for cell in cells]

def notImplemented(element):
    print("clicked", element.tag, element.attrs)

# onclick="name" in the HTML calls UI_HANDLERS["name"](clickedElement)
UI_HANDLERS = {
    "openPanel": notImplemented,
    "closeDialog": notImplemented,
    "chooseMission": notImplemented,
    "selectMission": notImplemented,
    "changeSetting": notImplemented,
    "toggleFullscreen": notImplemented,
}

def main():
    currentGameState = GAME_STATE_TITLE_SCREEN
    previousGameState = GAME_STATE_SIZE
    render = renderer.Renderer(1280, 720)
    screen = None  # the active UI page; it handles its own clicks
    positions = randomCells(20, render.width, render.height, birds.bird.Bird.SIZE)
    # birdies = [random.choice((birds.green.GreenBird, birds.red.RedBird))(pos) for pos in positions]
    birdies = []
    clock = pygame.time.Clock()
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif screen is not None:
                screen.handle_event(event)
        if previousGameState != currentGameState:
            # a plain `case GAME_STATE_TITLE_SCREEN:` would match every state
            if currentGameState == GAME_STATE_TITLE_SCREEN:
                screen = Page("./src/ui/title.html", (render.width, render.height), UI_HANDLERS)
            previousGameState = currentGameState
        render.fillBackground(255, 0, 255)
        for birdie in birdies:
            birdie.draw(render)
        if screen is not None:
            screen.draw(render.window)
        render.flip()
        clock.tick(60)
    pygame.quit()

if __name__ == "__main__":
    main()