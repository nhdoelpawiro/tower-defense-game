"""Pigs appear by themselves on the spawn tiles (tegel_2).

Every PIG_SPAWN_INTERVAL milliseconds each spawn tile without a pig on it
gets a new one, of a random kind from PIG_KINDS (rarer kinds less often). It pauses in edit mode, so pigs don't
appear while you are changing the map.
"""
import random

from settings import PIG_SPAWN_INTERVAL
from pigs.pig import Pig, PIG_KINDS


def randomPig(origin):
    """A pig of a random kind: PIG_KINDS' chances decide which."""
    texture, coins, _ = random.choices(PIG_KINDS, weights=[kind[2] for kind in PIG_KINDS])[0]
    return Pig(texture, origin, coins)


class PigSpawner:
    def __init__(self, editor, spawnTileIdx):
        self.editor = editor  # for the tiles and cell positions
        self.spawnTileIdx = spawnTileIdx  # the texture index of tegel_2
        self.pigs = []
        self.nextSpawn = None  # pygame.time.get_ticks() time of the next spawn

    def spawnCells(self):
        """Every cell whose tile is the spawn tile."""
        return [(x, y) for x, y, tileIdx in (tile for row in self.editor.tiles for tile in row)
                if tileIdx == self.spawnTileIdx]

    def pigAt(self, cell):
        origin = self.editor.cellOrigin(cell)
        for pig in self.pigs:
            if tuple(pig.origin) == origin:
                return pig
        return None

    def update(self, now):
        """Call every frame with pygame.time.get_ticks()."""
        if self.editor.enabled:
            self.nextSpawn = None  # paused; the wait starts over after editing
            return
        if self.nextSpawn is None:
            self.nextSpawn = now + PIG_SPAWN_INTERVAL
        if now < self.nextSpawn:
            return
        for cell in self.spawnCells():
            if self.pigAt(cell) is None:
                self.pigs.append(randomPig(self.editor.cellOrigin(cell)))
        self.nextSpawn = now + PIG_SPAWN_INTERVAL
