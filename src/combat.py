"""Birds fighting pigs.

- A bird with a gun fires a bullet (bullets.py) at the nearest pig within
  its gun's reach (in tiles), then reloads for BIRD_FIRE_INTERVAL
  milliseconds. A bullet that arrives takes the gun's damage off the pig's
  health; at 0 the pig dies.
- A bird with a BOMB_RADIUS (the black one, on the path) explodes when a pig
  steps onto its tile: every pig within BOMB_RADIUS tiles dies, and the bird
  is used up.

Each killed pig earns its coins (Pig.coins). Explosions show as a ring.
Everything waits in edit mode. Killed pigs are counted in `killed`.
"""
import math

import pygame

from bullets import Bullet, center
from settings import BIRD_FIRE_INTERVAL, TILE_SIZE

BOOM_COLOR = (255, 140, 40)
BOOM_TIME = 350  # milliseconds an explosion's ring stays visible


def distance(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


class Combat:
    def __init__(self, editor, pigs, earnCoins):
        self.editor = editor  # for the birds and edit mode
        self.pigs = pigs  # the spawner's list; killed pigs are removed from it
        self.earnCoins = earnCoins  # (amount) -> adds coins
        self.killed = 0
        self.bullets = []
        self.booms = []  # (middle, radius, until)
        self._earned = 0  # coins from this frame's kills, paid out once per frame
        self._lastTime = None

    def update(self, now):
        """Call every frame with pygame.time.get_ticks()."""
        self.booms = [boom for boom in self.booms if boom[-1] > now]
        if self.editor.enabled:
            self._lastTime = None  # paused; bullets don't jump ahead after editing
            return
        seconds = 0.0 if self._lastTime is None else (now - self._lastTime) / 1000
        self._lastTime = now
        for bullet in list(self.bullets):
            if bullet.move(seconds, self.pigs):
                self.bullets.remove(bullet)
                self._hit(bullet.pig, bullet.damage)
        for bird in list(self.editor.birds):
            if bird.BOMB_RADIUS is not None:
                self._bomb(bird, now)
            elif bird.gun is not None and now >= bird.nextShot:
                self._shoot(bird, now)
        if self._earned:  # one payout per frame, so the coin counter redraws once
            self.earnCoins(self._earned)
            self._earned = 0

    def _shoot(self, bird, now):
        here = center(bird)
        reach = bird.gun.reach * TILE_SIZE
        inReach = [pig for pig in self.pigs if distance(here, center(pig)) <= reach]
        if not inReach:
            return  # stays loaded until a pig comes in reach
        target = min(inReach, key=lambda pig: distance(here, center(pig)))
        self.bullets.append(Bullet(here, target, bird.gun.damage))
        bird.nextShot = now + BIRD_FIRE_INTERVAL  # reload

    def _hit(self, pig, damage):
        if pig not in self.pigs:
            return  # it already died, or reached the nest
        pig.health -= damage
        if pig.health <= 0:
            self._kill(pig)

    def _bomb(self, bird, now):
        here = center(bird)
        if not any(distance(here, center(pig)) < TILE_SIZE / 2 for pig in self.pigs):
            return  # no pig on its tile yet
        radius = bird.BOMB_RADIUS * TILE_SIZE
        for pig in [pig for pig in self.pigs if distance(here, center(pig)) <= radius]:
            self._kill(pig)
        self.editor.birds.remove(bird)
        self.booms.append((here, radius, now + BOOM_TIME))

    def _kill(self, pig):
        self.pigs.remove(pig)
        self.killed += 1
        self._earned += pig.coins

    def draw(self, render):
        for bullet in self.bullets:
            bullet.draw(render)
        for middle, radius, _ in self.booms:
            pygame.draw.circle(render.window, BOOM_COLOR, middle, radius, 3)
