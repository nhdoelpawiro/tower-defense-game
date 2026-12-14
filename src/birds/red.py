import birds.bird

class RedBird(birds.bird.Bird):
    def __init__(self, origin):
        super().__init__("./assets/bird1.png", origin)