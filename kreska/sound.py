"""Efekty dźwiękowe syntezowane w kodzie. Bez karty dźwiękowej gra działa po cichu."""
import array
import math
import random
import pygame

RATE = 22050


def _noise(sec, low=.25, decay=5, gain=.8, seed=1):
    rng, v, out = random.Random(seed), 0.0, []
    n = int(RATE * sec)
    for i in range(n):
        v += (rng.uniform(-1, 1) - v) * low
        out.append(v * gain * math.exp(-decay * i / n))
    m = max(abs(x) for x in out) or 1
    return [x / m * gain for x in out]


def _tone(sec, f0, f1, decay=3, gain=.4, square=False):
    out, ph, n = [], 0.0, int(RATE * sec)
    for i in range(n):
        ph += (f0 + (f1 - f0) * i / n) / RATE * 2 * math.pi
        s = math.sin(ph)
        out.append((1 if s > 0 else -1) * gain * .5 * math.exp(-decay * i / n) if square else s * gain * math.exp(-decay * i / n))
    return out


def _mix(a, b):
    if len(a) < len(b):
        a, b = b, a
    return [v + (b[i] if i < len(b) else 0) for i, v in enumerate(a)]


class Sound:
    def __init__(self):
        self.on, self.bank = True, {}
        try:
            pygame.mixer.quit()       # pygame.init() włączył już mikser z innymi ustawieniami
            pygame.mixer.init(RATE, -16, 1, 512, allowedchanges=0)
        except (pygame.error, NotImplementedError):
            self.on = False
            return
        recipes = {
            "shot": lambda: _mix(_noise(.3, .4, 7, .6), _tone(.2, 220, 60, 4, .5)),
            "boom": lambda: _mix(_noise(.8, .12, 5, .8, 2), _tone(.5, 110, 30, 4, .5)),
            "big": lambda: _mix(_noise(2.0, .05, 4, .9, 3), _tone(1.4, 80, 22, 3, .5)),
            "laser": lambda: _tone(.55, 1500, 160, 2, .4, True),
            "zap": lambda: _mix(_tone(.4, 90, 1400, 3, .3, True), _noise(.3, .9, 6, .3)),
            "pop": lambda: _tone(.12, 300, 700, 3, .4),
            "coin": lambda: _tone(.08, 900, 900, 1, .3) + _tone(.22, 1350, 1350, 4, .3),
            "click": lambda: _tone(.05, 620, 500, 3, .25, True),
            "warp": lambda: _tone(.6, 200, 1100, 2, .35),
            "cluck": lambda: _tone(.08, 520, 880, 1, .3, True) + _tone(.12, 900, 480, 3, .3, True),
            "win": lambda: sum((_tone(.16, f, f, 1.5, .35, True) for f in (523, 659, 784)), []) + _tone(.5, 1047, 1047, 3, .4, True),
        }
        for name, make in recipes.items():
            data = array.array("h", (int(max(-1, min(1, v)) * 30000) for v in make()))
            self.bank[name] = pygame.mixer.Sound(buffer=data.tobytes())
            self.bank[name].set_volume(.6)

    def play(self, name):
        if self.on and name in self.bank:
            self.bank[name].play()
