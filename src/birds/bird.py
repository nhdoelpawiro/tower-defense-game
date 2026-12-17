import renderer
import settings

class Bird:
    SIZE = settings.TILE_SIZE
    PLACE_ON = "grass"  # where it may be placed: "grass" (tile 0) or "tiles" (any other)
    BOMB_RADIUS = None  # tiles; birds that have one explode instead of shooting (combat.py)

    def __init__(self, texture, origin):
        self.texture = texture
        self.size = (Bird.SIZE, Bird.SIZE)
        self.origin = origin
        self.gun = None  # a guns.Gun, given when it is placed (editor.placeBird)
        self.nextShot = 0  # pygame.time.get_ticks() time it may shoot again

    def draw(self, _renderer: renderer.Renderer):
        # _renderer.drawSquare(self.origin, self.size, self.color[0], self.color[1], self.color[2])
        _renderer.drawTexture(self.origin, self.size, self.texture)
        if self.gun is not None:  # a small picture of its gun in the bottom-right corner
            half = Bird.SIZE // 2
            _renderer.drawTexture((self.origin[0] + half, self.origin[1] + half),
                                  (half, half), self.gun.texture)