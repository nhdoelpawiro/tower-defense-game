"""The tile picker in play.html's side panel: one button per tile texture.

The buttons are made here from the texture list, so adding a texture to
TILE_TEXTURES adds it to the picker too. Each button calls the "pickTile"
handler; its data-tile attribute is the texture index.
"""
import os

from domparse.dom import Element

PER_ROW = 5  # 5 buttons of 36px with 10px gaps fit the side panel


def buildTilePicker(page, textures, pageDir):
    """Fill #tile-picker with a button for each texture path in `textures`.
    `pageDir` is the HTML file's folder: <img src> is relative to it."""
    container = page.query("#tile-picker")
    container.children = []
    for start in range(0, len(textures), PER_ROW):
        row = container.append(Element("div", {"class": "tile-row"}))
        for tileIdx in range(start, min(start + PER_ROW, len(textures))):
            button = row.append(Element("button", {
                "id": f"tile-{tileIdx}",
                "class": "tile-choice",
                "type": "button",
                "onclick": "pickTile",
                "data-tile": str(tileIdx),
                "aria-pressed": "false",
            }))
            button.append(Element("img", {
                "src": os.path.relpath(textures[tileIdx], pageDir),
                "width": "32",
                "height": "32",
            }))
    page.refresh()


def showPickedTile(page, pickedTile):
    """Highlight the picked tile's button (None: no tile picked)."""
    for button in page.query_all(".tile-choice"):
        picked = pickedTile is not None and button.attrs["data-tile"] == str(pickedTile)
        button.attrs["aria-pressed"] = "true" if picked else "false"
