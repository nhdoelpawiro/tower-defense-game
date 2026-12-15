import birds.bird

class RedBird(birds.bird.Bird):
    TEXTURE = "./assets/bird1.png"  # also shown in the editor's bird picker
    COST = 5  # coins to place one

    def __init__(self, origin):
        super().__init__(RedBird.TEXTURE, origin)