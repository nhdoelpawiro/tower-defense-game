import birds.bird

class GreenBird(birds.bird.Bird):
    def __init__(self, origin):
        super().__init__((0, 255, 0), origin)