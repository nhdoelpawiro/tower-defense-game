import random
import renderer
import pygame
import birds.bird
import birds.red
import birds.blue
import birds.white
import birds.bomb
from settings import *
from domparse.page import Page
import os
from map_file import saveMap, loadMap, MAP_PATH
from palette import buildPicker, pickOf, showPicked
from editor import Editor
from bird_bar import buildBirdBar
from bird_drag import BirdDragger
from pig_spawner import PigSpawner
from pig_walker import PigWalker
from combat import Combat

currentGameState = GAME_STATE_TITLE_SCREEN
screen = None
render = None
fieldRect = None
birdies = None
editor = None  # the play field's tiles and placed birds, and the edit tools (editor.py)
dragger = None  # drag and drop of birds (bird_drag.py)
spawner = None  # puts pigs on the tegel_2 tiles (pig_spawner.py)
walker = None  # makes the pigs walk along the path to the nest (pig_walker.py)
combat = None  # birds shooting pigs, and the black bird exploding (combat.py)
piggies = None
coins = STARTING_COINS  # shown next to the coin in the side panel when edit mode is off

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

# The side panel's buttons only change the editor's tools; editor.py does the
# placing. aria-pressed="true" shows a button as on (see play.html's CSS).
def setEraser(on):
    editor.eraser = on
    screen.query("#eraser-button").attrs["aria-pressed"] = "true" if on else "false"

def setEditMode(on):
    editor.enabled = on
    screen.query("#edit-button").attrs["aria-pressed"] = "true" if on else "false"
    # the side panel shows the edit tools in edit mode, and the coins otherwise
    setHidden("#edit-tools", not on)
    setHidden("#coins", on)

def setHidden(selector, hidden):
    element = screen.query(selector)
    if hidden:
        element.attrs["hidden"] = ""
    else:
        element.attrs.pop("hidden", None)

def setCoins(amount):
    """Change the coins and show the new number in the side panel."""
    global coins
    coins = amount
    screen.query("#coin-count").set_text(str(coins))
    screen.refresh()  # handlers refresh the page by themselves; other code must

def setPicked(picked):
    editor.picked = picked
    showPicked(screen, picked)

def toggleEraser(element):
    setEraser(not editor.eraser)
    if editor.eraser:
        setEditMode(True)  # erasing is an edit tool: switch edit mode on
        setPicked(None)

def pickItem(element):
    """Picker button (a tile or a bird): place this. Click it again to unpick."""
    picked = pickOf(element)
    setPicked(None if editor.picked == picked else picked)
    if editor.picked is not None:
        setEditMode(True)
        setEraser(False)

def toggleEdit(element):
    setEditMode(not editor.enabled)
    if not editor.enabled:
        setEraser(False)

def saveButtonPress(element):
    saveMap(editor.tiles)
    print("map saved")

def loadButtonPress(element):
    """Replace the field with the saved map (undoes changes since the last save)."""
    if not os.path.exists(MAP_PATH):
        print("no saved map yet:", MAP_PATH)
        return  # keep the current tiles rather than wiping them to grass
    cols, rows = len(editor.tiles[0]), len(editor.tiles)
    editor.tiles = loadMap(cols, rows, len(TILE_TEXTURES))
    print("map loaded")

PLAY_HANDLERS = {
    "toggleEdit": toggleEdit,
    "toggleEraser": toggleEraser,
    "pickItem": pickItem,
    "saveMap": saveButtonPress,
    "loadMap": loadButtonPress,
}

def setupPlayScreenArea():
    global screen, render, fieldRect, birdies, editor, dragger, spawner, piggies, walker, combat
    screen = Page("./src/ui/play.html", (render.width, render.height), PLAY_HANDLERS)
    screenFieldSize = fieldRect = screen.rect("field")
    screenTiles = (screenFieldSize.width // TILE_SIZE, screenFieldSize.height // TILE_SIZE)
    # the saved map from maps/map.json, or all grass if there is none yet
    tiles = loadMap(screenTiles[0], screenTiles[1], len(TILE_TEXTURES))
    editor = Editor(tiles, fieldRect, len(TILE_TEXTURES), BIRD_TYPES,
                    getCoins=lambda: coins, spendCoins=lambda cost: setCoins(coins - cost))
    birdies = editor.birds  # birds placed in the editor are drawn with the others
    buildPicker(screen, [
        ("tile", "Tegels", TILE_TEXTURES),
        ("bird", "Vogels", [birdType.TEXTURE for birdType in BIRD_TYPES]),
    ], "./src/ui")
    buildBirdBar(screen, BIRD_TYPES, "./src/ui")
    dragger = BirdDragger(editor, screen, BIRD_TYPES)
    spawner = PigSpawner(editor, TILE_TEXTURES.index("./assets/tegel_2.png"))
    piggies = spawner.pigs  # the pigs it places are drawn from here
    walker = PigWalker(editor, piggies, TILE_TEXTURES.index("./assets/vogel_nest.png"))
    combat = Combat(editor, piggies, earnCoins=lambda amount: setCoins(coins + amount))
    setCoins(coins)

# a tile's index picks its texture from this list
TILE_TEXTURES = [
    "./assets/grass.jpg",
    "./assets/tegel_1.png",
    "./assets/tegel_2.png",
    "./assets/tegel_3.png",
    "./assets/tegel_4.png",
    "./assets/vogel_nest.png",  # the birds' nest
]

# birds you can place; each class needs a TEXTURE (its picture) and a COST in coins
BIRD_TYPES = [
    birds.red.RedBird,
    birds.blue.BlueBird,
    birds.white.WhiteBird,
    birds.bomb.BombBird,  # the black one: only on tiles, not grass
]

def renderTile(x, y, tileIdx):
    # x, y are tile numbers: turn them into pixels inside the field
    x = fieldRect.x + x * TILE_SIZE
    y = fieldRect.y + y * TILE_SIZE
    render.drawTexture((x, y), (TILE_SIZE, TILE_SIZE), TILE_TEXTURES[tileIdx])

def main():
    global screen, currentGameState, render, birdies, piggies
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
                if editor is not None:
                    # a press on a bird (card or placed) starts a drag; else it's for the editor
                    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                        if not dragger.press(event.pos):
                            editor.press(event.pos)
                    elif event.type == pygame.MOUSEMOTION:
                        if dragger.active:
                            dragger.move(event.pos)
                        else:
                            editor.drag(event.pos)
                    elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                        if dragger.active:
                            dragger.drop(event.pos)
                        else:
                            editor.release()
        if previousGameState != currentGameState:
            if currentGameState == GAME_STATE_TITLE_SCREEN:
                screen = Page("./src/ui/title.html", (render.width, render.height), UI_HANDLERS)
            elif currentGameState == GAME_STATE_PLAY_SCREEN:
                setupPlayScreenArea()
            else:
                raise RuntimeError("Fuck you, do your job")
            previousGameState = currentGameState
        if spawner is not None:
            spawner.update(pygame.time.get_ticks())
            walker.update(pygame.time.get_ticks())
            combat.update(pygame.time.get_ticks())
        render.fillBackground(255, 0, 255)
        if screen is not None:
            screen.draw(render.window)
        if editor is not None:
            for row in editor.tiles:
                for tile in row:
                    renderTile(tile[0], tile[1], tile[2])
        for piggy in piggies:
            piggy.draw(render)
        for birdie in birdies:
            if dragger is None or birdie is not dragger.moving:  # a moved bird follows the mouse
                birdie.draw(render)
        if combat is not None:
            combat.draw(render)  # shots and explosions
        if dragger is not None:
            dragger.draw(render)
        render.flip()
        clock.tick(60)
    pygame.quit()

if __name__ == "__main__":
    main()