import renderer

class Bird:
    SIZE = 32

    def __init__(self, color, origin):
        self.color = color
        self.size = (Bird.SIZE, Bird.SIZE)
        self.origin = origin
        print(self.origin)

    def draw(self, _renderer: renderer.Renderer):
        _renderer.drawSquare(self.origin, self.size, self.color[0], self.color[1], self.color[2])