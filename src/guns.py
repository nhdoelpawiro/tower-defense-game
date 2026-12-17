"""The guns birds get, and picking one at random for a bird.

Cheaper birds get the 12 gauge (short reach) more often and pricier ones
the AR-15 (long reach); the pistol is in between for everyone. "Cheap" and
"pricey" are measured against the other birds that carry a gun.
"""
import random

from settings import (TWELVE_GAUGE_REACH, PISTOL_REACH, AR15_REACH,
                      TWELVE_GAUGE_DAMAGE, PISTOL_DAMAGE, AR15_DAMAGE)


class Gun:
    def __init__(self, name, reach, damage, texture):
        self.name = name
        self.reach = reach  # in tiles
        self.damage = damage  # health a pig loses per hit
        self.texture = texture


TWELVE_GAUGE = Gun("12 gauge", TWELVE_GAUGE_REACH, TWELVE_GAUGE_DAMAGE, "./assets/12g-shotgun.png")
PISTOL = Gun("pistool", PISTOL_REACH, PISTOL_DAMAGE, "./assets/pistool.png")
AR15 = Gun("AR-15", AR15_REACH, AR15_DAMAGE, "./assets/AR-15.png")
GUNS = [TWELVE_GAUGE, PISTOL, AR15]


def gunWeights(cost, cheapest, priciest):
    """Chances for [12 gauge, pistol, AR-15]: the cheapest bird gets
    3 : 1.5 : 1, the priciest 1 : 1.5 : 3, the rest in between."""
    pricey = 0.5 if priciest == cheapest else (cost - cheapest) / (priciest - cheapest)
    return [1 + 2 * (1 - pricey), 1.5, 1 + 2 * pricey]


def randomGun(birdType, birdTypes):
    """A gun for a new `birdType`, compared with the gun birds in `birdTypes`."""
    costs = [other.COST for other in birdTypes if other.BOMB_RADIUS is None]
    weights = gunWeights(birdType.COST, min(costs), max(costs))
    return random.choices(GUNS, weights=weights)[0]
