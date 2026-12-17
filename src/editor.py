"""Placing things on the play field with the mouse, in edit mode.

The Editor owns the field's tiles and the birds placed on it. What a click
places depends on the tool:

- eraser on: removes birds if you press on a bird, or else makes tiles grass
- a tile picked ("tile", i): paints tile texture i
- a bird picked ("bird", i): puts a birdTypes[i] in the cell (see placeBird)
- nothing picked: gives the tile its next texture

Hold the button and drag to do the same to every cell the mouse passes.
"""
from settings import TILE_SIZE
from guns import randomGun


class Editor:
    def __init__(self, tiles, fieldRect, tileCount, birdTypes, getCoins, spendCoins):
        self.tiles = tiles  # rows of (x, y, tileIdx), as map_file.loadMap makes them
        self.birds = []
        self.fieldRect = fieldRect
        self.tileCount = tileCount
        self.birdTypes = birdTypes
        self.getCoins = getCoins  # () -> how many coins there are
        self.spendCoins = spendCoins  # (amount) -> takes them away
        self.enabled = False  # edit mode
        self.eraser = False
        self.picked = None  # ("tile", index), ("bird", index) or None
        self._brush = None  # while the button is held: what is being placed
        self._lastPos = None

    # --- cells ----------------------------------------------------------
    def cellAt(self, pos):
        """(cellX, cellY) under a screen position, or None outside the field."""
        if not self.fieldRect.collidepoint(pos):
            return None
        return ((pos[0] - self.fieldRect.x) // TILE_SIZE, (pos[1] - self.fieldRect.y) // TILE_SIZE)

    def cellOrigin(self, cell):
        """Top-left pixel of a cell on screen."""
        return (self.fieldRect.x + cell[0] * TILE_SIZE, self.fieldRect.y + cell[1] * TILE_SIZE)

    def birdAt(self, cell):
        origin = self.cellOrigin(cell)
        for bird in self.birds:
            if tuple(bird.origin) == origin:
                return bird
        return None

    def canPlaceBird(self, cell, birdType, moving=None):
        """One bird per cell, on the ground its type allows: PLACE_ON "grass"
        (tile 0) or "tiles" (any other tile). `moving` is a bird being moved:
        its own cell doesn't count as taken."""
        onGrass = self.tiles[cell[1]][cell[0]][2] == 0
        if onGrass != (birdType.PLACE_ON == "grass"):
            return False
        other = self.birdAt(cell)
        return other is None or other is moving

    def canAfford(self, birdType):
        return self.getCoins() >= birdType.COST

    def placeBird(self, birdType, cell):
        """Put a new bird in `cell` and pay its COST. Returns False (and
        places nothing) if it can't go there or there aren't enough coins."""
        if not self.canPlaceBird(cell, birdType) or not self.canAfford(birdType):
            return False
        self.spendCoins(birdType.COST)
        bird = birdType(self.cellOrigin(cell))
        if birdType.BOMB_RADIUS is None:
            bird.gun = randomGun(birdType, self.birdTypes)
        self.birds.append(bird)
        return True

    # --- mouse ----------------------------------------------------------
    def press(self, pos):
        cell = self.cellAt(pos) if self.enabled else None
        if cell is None:
            return
        self._brush = self._brushFor(cell)
        self._lastPos = pos
        self._apply(cell)

    def drag(self, pos):
        """Apply the brush to every cell on the line from the last position,
        so moving the mouse fast doesn't skip cells."""
        if self._brush is None or not self.enabled:
            return
        (x0, y0), (x1, y1) = self._lastPos, pos
        steps = max(1, int(max(abs(x1 - x0), abs(y1 - y0)) // (TILE_SIZE // 2)))
        for i in range(steps + 1):
            cell = self.cellAt((x0 + (x1 - x0) * i // steps, y0 + (y1 - y0) * i // steps))
            if cell is not None:
                self._apply(cell)
        self._lastPos = pos

    def release(self):
        self._brush = None

    # --- placing --------------------------------------------------------
    def _brushFor(self, cell):
        if self.eraser:  # what you press on decides what the whole drag erases
            return ("eraseBird", None) if self.birdAt(cell) is not None else ("eraseTile", None)
        if self.picked is not None:
            return tuple(self.picked)
        tileIdx = self.tiles[cell[1]][cell[0]][2]
        return ("tile", (tileIdx + 1) % self.tileCount)  # nothing picked: next texture

    def _apply(self, cell):
        kind, index = self._brush
        if kind == "eraseBird":
            bird = self.birdAt(cell)
            if bird is not None:
                self.birds.remove(bird)
        elif kind == "eraseTile":
            self._setTile(cell, 0)  # grass
        elif kind == "tile":
            self._setTile(cell, index)
        elif kind == "bird":
            self.placeBird(self.birdTypes[index], cell)

    def _setTile(self, cell, tileIdx):
        x, y, _ = self.tiles[cell[1]][cell[0]]
        self.tiles[cell[1]][cell[0]] = (x, y, tileIdx)
