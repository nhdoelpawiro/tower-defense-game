import birds.bird

class WhiteBird(birds.bird.Bird):
    TEXTURE = "./assets/mathilda.png"  # also shown in the picker and the bottom screen
    COST = 10  # coins to place one

    def __init__(self, origin):
        super().__init__(WhiteBird.TEXTURE, origin)
