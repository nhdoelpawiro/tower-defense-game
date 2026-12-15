"""Drag and drop birds: from the bottom screen's cards onto the field (a new
bird), or a bird already on the field to another cell (moving it).

Dropping on an empty cell of the right ground (grass, or tiles for the black
bird: see Editor.canPlaceBird) places the bird;
a new bird also costs its COST in coins (moving one is free). Anywhere else,
or without enough coins, the drag is cancelled (a moved bird stays put). Moving only starts with the eraser off
and nothing picked, so it doesn't fight with painting in edit mode.
"""
import pygame

from settings import TILE_SIZE

OK_COLOR = (120, 243, 218)
BAD_COLOR = (240, 90, 90)


class BirdDragger:
    def __init__(self, editor, page, birdTypes):
        self.editor = editor
        self.page = page
        self.birdTypes = birdTypes
        self.birdType = None  # the type being dragged; None when not dragging
        self.moving = None  # the bird being moved, or None for a new one
        self.pos = (0, 0)

    @property
    def active(self):
        return self.birdType is not None

    def press(self, pos):
        """Start a drag if `pos` is on a bird card or a placed bird.
        Returns True if it did (then the editor shouldn't get the click)."""
        for index, birdType in enumerate(self.birdTypes):
            if self.page.rect(f"bird-card-{index}").collidepoint(pos):
                self.birdType, self.moving, self.pos = birdType, None, pos
                return True
        editor = self.editor
        cell = editor.cellAt(pos)
        if cell is None or editor.eraser or editor.picked is not None:
            return False
        bird = editor.birdAt(cell)
        if bird is None:
            return False
        self.birdType, self.moving, self.pos = type(bird), bird, pos
        return True

    def move(self, pos):
        self.pos = pos

    def drop(self, pos):
        cell = self._target(pos)
        if cell is not None:
            if self.moving is not None:
                self.moving.origin = self.editor.cellOrigin(cell)
            else:
                self.editor.placeBird(self.birdType, cell)  # pays for it
        self.birdType = self.moving = None

    def _target(self, pos):
        """The cell a drop at `pos` would go to, or None if it can't go there."""
        cell = self.editor.cellAt(pos)
        if cell is None or not self.editor.canPlaceBird(cell, self.birdType, self.moving):
            return None
        if self.moving is None and not self.editor.canAfford(self.birdType):
            return None  # a new bird you can't pay for: red outline
        return cell

    def draw(self, render):
        """The bird under the mouse, and on top of it the target cell's outline
        (green: can drop here, red: can't), so the bird doesn't hide it."""
        if not self.active:
            return
        half = TILE_SIZE // 2
        render.drawTexture((self.pos[0] - half, self.pos[1] - half),
                           (TILE_SIZE, TILE_SIZE), self.birdType.TEXTURE)
        cell = self.editor.cellAt(self.pos)
        if cell is not None:
            color = OK_COLOR if self._target(self.pos) is not None else BAD_COLOR
            x, y = self.editor.cellOrigin(cell)
            pygame.draw.rect(render.window, color, (x, y, TILE_SIZE, TILE_SIZE), 2)
