"""Bullets flying from a bird to the pig it shot at.

A bullet follows its pig (so it doesn't miss one that walks on) and does its
damage when it gets there. If the pig died on the way, the bullet still flies
to where the pig was and then disappears.
"""
import math

import pygame

from settings import BULLET_SPEED, TILE_SIZE

BULLET_COLOR = (255, 230, 120)
BULLET_RADIUS = 3


def center(thing):
    """Middle pixel of a bird or pig."""
    x, y = thing.origin
    return (x + TILE_SIZE / 2, y + TILE_SIZE / 2)


class Bullet:
    def __init__(self, start, pig, damage):
        self.pos = start
        self.pig = pig
        self.damage = damage
        self.aim = center(pig)  # where it flies to; follows the pig while it lives

    def move(self, seconds, pigs):
        """Fly on; returns True when it has arrived (then it is done)."""
        if self.pig in pigs:
            self.aim = center(self.pig)
        dx, dy = self.aim[0] - self.pos[0], self.aim[1] - self.pos[1]
        gap = math.hypot(dx, dy)
        step = BULLET_SPEED * seconds
        if gap <= step:
            self.pos = self.aim
            return True
        self.pos = (self.pos[0] + dx / gap * step, self.pos[1] + dy / gap * step)
        return False

    def draw(self, render):
        pygame.draw.circle(render.window, BULLET_COLOR,
                           (round(self.pos[0]), round(self.pos[1])), BULLET_RADIUS)
