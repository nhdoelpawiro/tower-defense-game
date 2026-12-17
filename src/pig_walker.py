"""Pigs walk along the path to the nest.

The path is every tile that isn't grass. Each frame every path cell gets its
number of steps to the nearest nest tile (a breadth-first search from the
nests), and a pig standing on a cell walks to a neighbour one step closer.
Because that is worked out every frame, pigs follow changes to the map.
A pig that reaches a nest is taken off the field and counted in `reached`.
Pigs wait where they are in edit mode, or when no nest can be reached.
"""
from collections import deque

from settings import PIG_SPEED

GRASS = 0
STEPS = ((1, 0), (0, 1), (-1, 0), (0, -1))


def stepsToNest(tiles, nestIdx):
    """{cell: steps to the nearest nest} for every path cell that can reach one."""
    rows, cols = len(tiles), len(tiles[0])
    steps = {}
    queue = deque()
    for x, y, tileIdx in (tile for row in tiles for tile in row):
        if tileIdx == nestIdx:
            steps[(x, y)] = 0
            queue.append((x, y))
    while queue:
        x, y = queue.popleft()
        for dx, dy in STEPS:
            nx, ny = x + dx, y + dy
            if (0 <= nx < cols and 0 <= ny < rows and (nx, ny) not in steps
                    and tiles[ny][nx][2] != GRASS):
                steps[(nx, ny)] = steps[(x, y)] + 1
                queue.append((nx, ny))
    return steps


class PigWalker:
    def __init__(self, editor, pigs, nestIdx):
        self.editor = editor  # for the tiles and cell positions
        self.pigs = pigs  # the spawner's list; pigs at the nest are removed from it
        self.nestIdx = nestIdx
        self.reached = 0  # how many pigs got to the nest
        self.lastTime = None

    def update(self, now):
        """Call every frame with pygame.time.get_ticks()."""
        if self.editor.enabled:
            self.lastTime = None  # paused; don't jump ahead after editing
            return
        seconds = 0.0 if self.lastTime is None else (now - self.lastTime) / 1000
        self.lastTime = now
        steps = stepsToNest(self.editor.tiles, self.nestIdx)
        for pig in list(self.pigs):
            self._walk(pig, steps, PIG_SPEED * seconds)

    def _walk(self, pig, steps, distance):
        while distance > 0:
            if pig.target is None:
                cell = self._cellOf(pig)
                if steps.get(cell) == 0:  # standing on the nest
                    self.pigs.remove(pig)
                    self.reached += 1
                    return
                pig.target = self._nextCell(cell, steps)
                if pig.target is None:
                    return  # no way to a nest from here: wait
            tx, ty = self.editor.cellOrigin(pig.target)
            x, y = pig.origin
            dx, dy = tx - x, ty - y
            gap = abs(dx) + abs(dy)  # pigs walk straight lines between cells
            if gap <= distance:
                pig.origin = (tx, ty)
                pig.target = None
                distance -= gap
            else:
                pig.origin = (x + dx / gap * distance, y + dy / gap * distance)
                distance = 0

    def _cellOf(self, pig):
        return self.editor.cellAt((round(pig.origin[0]), round(pig.origin[1])))

    def _nextCell(self, cell, steps):
        """A neighbouring cell one step closer to a nest, or None."""
        here = steps.get(cell)
        if here is None:
            return None
        for dx, dy in STEPS:
            neighbour = (cell[0] + dx, cell[1] + dy)
            if steps.get(neighbour) == here - 1:
                return neighbour
        return None
