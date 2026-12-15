"""Save and load the play field's tiles as JSON.

The file holds one list per row with each tile's texture index:

    {"tiles": [[0, 0, 1, ...], [0, 2, 0, ...], ...]}
"""
import json
import os

MAP_PATH = "./maps/map.json"


def saveMap(tiles, path=MAP_PATH):
    """Write the tiles (rows of (x, y, tileIdx) tuples) to `path`."""
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    data = {"tiles": [[tileIdx for _, _, tileIdx in row] for row in tiles]}
    with open(path, "w") as file:
        json.dump(data, file)


def loadMap(cols, rows, tileCount, path=MAP_PATH):
    """Tiles for a field of cols x rows, read from `path` if it exists.

    Tiles the file doesn't cover (it is missing, or the field got bigger)
    are grass (index 0). Indices without a texture also become grass.
    """
    saved = []
    if os.path.exists(path):
        with open(path) as file:
            saved = json.load(file).get("tiles", [])
    tiles = []
    for y in range(rows):
        row = []
        for x in range(cols):
            tileIdx = saved[y][x] if y < len(saved) and x < len(saved[y]) else 0
            if not isinstance(tileIdx, int) or not 0 <= tileIdx < tileCount:
                tileIdx = 0
            row.append((x, y, tileIdx))
        tiles.append(row)
    return tiles
