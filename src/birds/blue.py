import birds.bird

class BlueBird(birds.bird.Bird):
    TEXTURE = "./assets/blue_bird.png"  # also shown in the picker and the bottom screen
    COST = 8  # coins to place one

    def __init__(self, origin):
        super().__init__(BlueBird.TEXTURE, origin)
