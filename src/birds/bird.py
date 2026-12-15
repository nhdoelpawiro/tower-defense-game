import renderer
import settings

class Bird:
    SIZE = settings.TILE_SIZE
    PLACE_ON = "grass"  # where it may be placed: "grass" (tile 0) or "tiles" (any other)

    def __init__(self, texture, origin):
        self.texture = texture
        self.size = (Bird.SIZE, Bird.SIZE)
        self.origin = origin

    def draw(self, _renderer: renderer.Renderer):
        # _renderer.drawSquare(self.origin, self.size, self.color[0], self.color[1], self.color[2])
        _renderer.drawTexture(self.origin, self.size, self.texture)