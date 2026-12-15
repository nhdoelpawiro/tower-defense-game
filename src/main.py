import random
import renderer
import pygame
import birds.bird
import birds.red
from settings import *
from domparse.page import Page
import os
from map_file import saveMap, loadMap, MAP_PATH
from tile_picker import buildTilePicker, showPickedTile

currentGameState = GAME_STATE_TITLE_SCREEN
screen = None
render = None
renderTiles = None
fieldRect = None
birdies = None
editMode = False  # toggled by the "Bewerken" button in the side panel
pickedTile = None  # tile picker: the texture index to paint (None: click cycles textures)
eraserMode = False  # "Gum" button: in edit mode, clicking/dragging paints grass

def randomCells(count, width, height, cellSize):
    cols = width // cellSize
    rows = height // cellSize
    cells = random.sample(range(cols * rows), count)
    return [((cell % cols) * cellSize, (cell // cols) * cellSize) for cell in cells]

def notImplemented(element):
    print(f"clicked `{element.tag}`, `{element.attrs}`, {element.id}")

def playButtonPress(element):
    global currentGameState
    if element.id == "play-button":
        currentGameState = GAME_STATE_PLAY_SCREEN
    # elif element.id == "settings-button":
    #     currentGameState = GAME_STATE_SETTINGS_SCREEN
    else:
        raise RuntimeError(f"Unhandled playbuttonpress for ID {element.id}")

# onclick="name" in the HTML calls UI_HANDLERS["name"](clickedElement)
UI_HANDLERS = {
    "openPanel": playButtonPress,
    "closeDialog": notImplemented,
    "chooseMission": notImplemented,
    "selectMission": notImplemented,
    "changeSetting": notImplemented,
    "toggleFullscreen": notImplemented,
}

def setEraser(on):
    global eraserMode
    eraserMode = on
    screen.query("#eraser-button").attrs["aria-pressed"] = "true" if on else "false"

def setEditMode(on):
    global editMode
    editMode = on
    screen.query("#edit-button").attrs["aria-pressed"] = "true" if on else "false"

def toggleEraser(element):
    global pickedTile
    setEraser(not eraserMode)
    if eraserMode:
        setEditMode(True)  # erasing is an edit tool: switch edit mode on
        pickedTile = None
        showPickedTile(screen, None)

def pickTile(element):
    """Tile picker button: paint this texture. Click it again to unpick."""
    global pickedTile
    tileIdx = int(element.attrs["data-tile"])
    pickedTile = None if pickedTile == tileIdx else tileIdx
    showPickedTile(screen, pickedTile)
    if pickedTile is not None:
        setEditMode(True)
        setEraser(False)

def toggleEdit(element):
    global editMode
    editMode = not editMode
    if not editMode:
        setEraser(False)
    # aria-pressed="true" shows the dot in the radio (see .edit-toggle in play.html)
    element.attrs["aria-pressed"] = "true" if editMode else "false"

def saveButtonPress(element):
    saveMap(renderTiles)
    print("map saved")

def loadButtonPress(element):
    """Replace the field with the saved map (undoes changes since the last save)."""
    global renderTiles
    if not os.path.exists(MAP_PATH):
        print("no saved map yet:", MAP_PATH)
        return  # keep the current tiles rather than wiping them to grass
    cols, rows = len(renderTiles[0]), len(renderTiles)
    renderTiles = loadMap(cols, rows, len(TILE_TEXTURES))
    print("map loaded")

PLAY_HANDLERS = {
    "toggleEdit": toggleEdit,
    "toggleEraser": toggleEraser,
    "pickTile": pickTile,
    "saveMap": saveButtonPress,
    "loadMap": loadButtonPress,
}

def setupPlayScreenArea():
    global screen, render, renderTiles, fieldRect, birdies
    screen = Page("./src/ui/play.html", (render.width, render.height), PLAY_HANDLERS)
    screenFieldSize = fieldRect = screen.rect("field")
    screenTiles = (screenFieldSize.width // TILE_SIZE, screenFieldSize.height // TILE_SIZE)
    # the saved map from maps/map.json, or all grass if there is none yet
    renderTiles = loadMap(screenTiles[0], screenTiles[1], len(TILE_TEXTURES))
    buildTilePicker(screen, TILE_TEXTURES, "./src/ui")

# a tile's index picks its texture from this list
TILE_TEXTURES = [
    "./assets/grass.jpg",
    "./assets/tegel_1.png",
    "./assets/tegel_2.png",
    "./assets/tegel_3.png",
    "./assets/tegel_4.png",
]

def renderTile(x, y, tileIdx):
    # x, y are tile numbers: turn them into pixels inside the field
    x = fieldRect.x + x * TILE_SIZE
    y = fieldRect.y + y * TILE_SIZE
    render.drawTexture((x, y), (TILE_SIZE, TILE_SIZE), TILE_TEXTURES[tileIdx])

paintIdx = None  # while dragging in edit mode: the texture being painted
lastDragPos = None

def tileAt(pos):
    """(tileX, tileY) under a screen position, or None outside the field."""
    if renderTiles is None or not fieldRect.collidepoint(pos):
        return None
    return ((pos[0] - fieldRect.x) // TILE_SIZE, (pos[1] - fieldRect.y) // TILE_SIZE)

def editTileAt(pos):
    """In edit mode: clicking a tile paints the picked tile, grass with the
    eraser on, or else the tile's next texture (wraps around). Keep the button held and drag to paint that
    texture onto more tiles."""
    global paintIdx, lastDragPos
    tile = tileAt(pos) if editMode else None
    if tile is None:
        return
    tileX, tileY = tile
    x, y, tileIdx = renderTiles[tileY][tileX]
    if eraserMode:
        paintIdx = 0  # grass
    elif pickedTile is not None:
        paintIdx = pickedTile
    else:
        paintIdx = (tileIdx + 1) % len(TILE_TEXTURES)
    renderTiles[tileY][tileX] = (x, y, paintIdx)
    lastDragPos = pos

def dragTileTo(pos):
    """Paint every tile on the line from the last mouse position to `pos`,
    so moving the mouse fast doesn't skip tiles."""
    global lastDragPos
    if paintIdx is None or not editMode:
        return
    (x0, y0), (x1, y1) = lastDragPos, pos
    steps = max(1, int(max(abs(x1 - x0), abs(y1 - y0)) // (TILE_SIZE // 2)))
    for i in range(steps + 1):
        tile = tileAt((x0 + (x1 - x0) * i // steps, y0 + (y1 - y0) * i // steps))
        if tile is not None:
            tileX, tileY = tile
            x, y, _ = renderTiles[tileY][tileX]
            renderTiles[tileY][tileX] = (x, y, paintIdx)
    lastDragPos = pos

def stopDrag():
    global paintIdx
    paintIdx = None

def main():
    global screen, currentGameState, render, renderTiles, birdies
    render = renderer.Renderer(1280, 720)
    previousGameState = GAME_STATE_SIZE
    # positions = randomCells(20, render.width, render.height, birds.bird.Bird.SIZE)
    # birdies = [random.choice((birds.red.RedBird, birds.red.RedBird))(pos) for pos in positions]
    birdies = []
    piggies = []
    clock = pygame.time.Clock()
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            else:
                if screen is not None:
                    screen.handle_event(event)
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    editTileAt(event.pos)
                elif event.type == pygame.MOUSEMOTION:
                    dragTileTo(event.pos)
                elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    stopDrag()
        if previousGameState != currentGameState:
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