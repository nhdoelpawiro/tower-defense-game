import birds.bird
import settings

class BombBird(birds.bird.Bird):
    TEXTURE = "./assets/bomb_bird.png"  # also shown in the picker and the bottom screen
    COST = 15  # coins to place one
    PLACE_ON = "tiles"  # only on paths (not grass), unlike the other birds
    BOMB_RADIUS = settings.BOMB_RADIUS  # explodes when a pig steps on it (combat.py)

    def __init__(self, origin):
        super().__init__(BombBird.TEXTURE, origin)
