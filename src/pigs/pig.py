import pygame

import renderer
import settings

# the kinds of pig, from common to rare: each one down the list is rarer
# and gives more coins when a bird kills it
# (picture, coins for killing it, chance in % to be the one that appears)
PIG_KINDS = [
    ("./assets/pig1.png", 1, 40),
    ("./assets/mustache_piggie.png", 2, 25),
    ("./assets/monikapig.png", 3, 15),
    ("./assets/natsukipig.png", 4, 10),
    ("./assets/sayoripig.png", 6, 6),
    ("./assets/yuripig.png", 8, 4),
]

class Pig:
    SIZE = settings.TILE_SIZE

    def __init__(self, texture, origin, coins=1):
        self.texture = texture
        self.coins = coins  # what killing it is worth (combat.py)
        self.size = (Pig.SIZE, Pig.SIZE)
        self.origin = origin  # top-left pixel; moves while it walks (pig_walker.py)
        self.target = None  # the cell it is walking to
        self.health = settings.PIG_HEALTH  # bullets take this down (combat.py)

    def draw(self, _renderer: renderer.Renderer):
        x, y = round(self.origin[0]), round(self.origin[1])  # can be between pixels while walking
        _renderer.drawTexture((x, y), self.size, self.texture)
        if 0 < self.health < settings.PIG_HEALTH:  # health bar once it has been hit
            width = Pig.SIZE * self.health // settings.PIG_HEALTH
            pygame.draw.rect(_renderer.window, (60, 20, 20), (x, y - 5, Pig.SIZE, 4))
            pygame.draw.rect(_renderer.window, (90, 220, 90), (x, y - 5, width, 4))
