import random
import renderer
import pygame
import birds.bird
import birds.red
from settings import *
from domparse.page import Page

currentGameState = GAME_STATE_TITLE_SCREEN
screen = None
render = None
renderTiles = None
fieldRect = None
birdies = None

def randomCells(count, width, height, cellSize):
    cols = width // cellSize
    rows = height // cellSize
    cells = random.sample(range(cols * rows), count)
    return [((cell % cols) * cellSize, (cell // cols) * cellSize) for cell in cells]

def notImplemented(element):
    print(f"clicked `{element.tag}`, `{element.attrs}`, {element.id}")

def playButtonPress(element):
    global currentGameState
    currentGameState = GAME_STATE_PLAY_SCREEN

# onclick="name" in the HTML calls UI_HANDLERS["name"](clickedElement)
UI_HANDLERS = {
    "openPanel": playButtonPress,
    "closeDialog": notImplemented,
    "chooseMission": notImplemented,
    "selectMission": notImplemented,
    "changeSetting": notImplemented,
    "toggleFullscreen": notImplemented,
}

def setupPlayScreenArea():
    global screen, render, renderTiles, fieldRect, birdies
    screen = Page("./src/ui/play.html", (render.width, render.height))
    screenFieldSize = fieldRect = screen.rect("field")
    screenTiles = (screenFieldSize.width // TILE_SIZE, screenFieldSize.height // TILE_SIZE)
    renderTiles = []
    for y in range(screenTiles[1]):
        listsss = []
        for x in range(screenTiles[0]):
            listsss.append((x, y, 0))
        renderTiles.append(listsss)

def renderTile(x, y, tileIdx):
    # x, y are tile numbers: turn them into pixels inside the field
    x = fieldRect.x + x * TILE_SIZE
    y = fieldRect.y + y * TILE_SIZE
    match tileIdx:
        case 0:
            render.drawTexture((x, y), (TILE_SIZE, TILE_SIZE), "./assets/grass.jpg")

def main():
    global screen, currentGameState, render, renderTiles, birdies
    render = renderer.Renderer(1280, 720)
    previousGameState = GAME_STATE_SIZE
    positions = randomCells(20, render.width, render.height, birds.bird.Bird.SIZE)
    # birdies = [random.choice((birds.red.RedBird, birds.red.RedBird))(pos) for pos in positions]
    birdies = []
    piggies = []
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
            elif currentGameState == GAME_STATE_PLAY_SCREEN:
                setupPlayScreenArea()
            else:
                raise RuntimeError("Fuck you, do your job")
            previousGameState = currentGameState
        render.fillBackground(255, 0, 255)
        if screen is not None:
            screen.draw(render.window)
        if renderTiles is not None:
            for row in renderTiles:
                for tile in row:
                    renderTile(tile[0], tile[1], tile[2])
        for birdie in birdies:
            birdie.draw(render)
        render.flip()
        clock.tick(60)
    pygame.quit()

if __name__ == "__main__":
    main()