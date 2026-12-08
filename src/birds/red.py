import birds.bird

class RedBird(birds.bird.Bird):
    def __init__(self, origin):
        super().__init__((255, 0, 0), origin)