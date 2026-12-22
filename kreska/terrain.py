"""Zniszczalny teren: wysokość gruntu dla każdej kolumny pikseli."""
import math
import random
import pygame
from .config import *


class Terrain:
    def __init__(self, theme, rng=random):
        self.theme = theme
        self.h = self._generate(rng)
        self.texture = self._make_texture(random.Random(7))
        self.surf = pygame.Surface((W, FIELD_H), pygame.SRCALPHA)
        self.edge = []
        self.redraw()

    @staticmethod
    def _generate(rng):
        shape = rng.choice(["fale", "gora", "dolina", "schody", "fale"])
        waves = [(rng.uniform(.6, 1.6), 58, rng.uniform(0, 6.3)),
                 (rng.uniform(2, 3.6), 32, rng.uniform(0, 6.3)),
                 (rng.uniform(5, 8), 11, rng.uniform(0, 6.3))]
        steps = [rng.uniform(-90, 80) for _ in range(9)]
        out = []
        for x in range(W):
            t = x / W
            y = 430 + sum(a * math.sin(f * t * 6.283 + p) for f, a, p in waves)
            if shape == "gora":
                y -= 170 * math.exp(-((t - .5) / .13) ** 2)
            elif shape == "dolina":
                y += 95 * math.exp(-((t - .5) / .2) ** 2)
            elif shape == "schody":
                s = t * (len(steps) - 1)
                i = min(int(s), len(steps) - 2)
                k = min(1, max(0, (s - i - .35) / .3))
                k = k * k * (3 - 2 * k)
                y += steps[i] * (1 - k) + steps[i + 1] * k
            out.append(max(190.0, min(FIELD_H - 45.0, y)))
        return out

    def height(self, x):
        return self.h[max(0, min(W - 1, int(x)))]

    def slope(self, x, d=9):
        """Kąt nachylenia gruntu w radianach (dodatni = opada w prawo)."""
        return math.atan2(self.height(x + d) - self.height(x - d), 2 * d)

    def carve(self, cx, cy, r):
        """Wycina koło; ziemia nad lejem osuwa się w dół."""
        for x in range(max(0, int(cx - r)), min(W, int(cx + r) + 1)):
            half = math.sqrt(max(0, r * r - (x - cx) ** 2))
            top, bottom = cy - half, cy + half
            if bottom > self.h[x]:
                self.h[x] = min(FIELD_H - 8.0, self.h[x] + bottom - max(top, self.h[x]))
        self.redraw()

    def pile(self, cx, r):
        for x in range(max(0, int(cx - r)), min(W, int(cx + r) + 1)):
            k = .5 + .5 * math.cos(math.pi * (x - cx) / r)
            self.h[x] = max(120.0, self.h[x] - r * 1.05 * k)
        self.redraw()

    # ---- rysowanie ----
    def _make_texture(self, rng):
        t = self.theme
        s = pygame.Surface((W, FIELD_H), pygame.SRCALPHA)
        s.fill((*t.ground, 255))
        # Raster drukarski: im głębiej, tym większe kropki.
        for row, y in enumerate(range(150, FIELD_H + 10, 11)):
            r = 1 + (y - 150) / (FIELD_H - 150) * 5.2
            for x in range((row % 2) * 6, W + 8, 12):
                pygame.draw.circle(s, (*t.ground2, 255), (x, y), int(r))
        for _ in range(70):     # kamienie obwiedzione tuszem
            x, y, r = rng.randrange(W), rng.randrange(260, FIELD_H), rng.randrange(4, 12)
            pts = [(x + math.cos(a) * r * rng.uniform(.8, 1.3), y + math.sin(a) * r * .7)
                   for a in (0, 1, 2, 3, 4, 5)]
            pygame.draw.polygon(s, (*t.top, 255), pts)
            pygame.draw.polygon(s, (*INK, 255), pts, 2)
        return s

    def redraw(self):
        s = self.surf
        s.blit(self.texture, (0, 0))
        xs = list(range(0, W, 2)) + [W - 1]
        top = [(x, int(self.h[x])) for x in xs]
        # Warstwa trawy / śniegu z ząbkowanym dołem i konturem.
        low = [(x, int(self.h[x] + 13 + 4 * math.sin(x * .19) + 2 * math.sin(x * .53))) for x in xs]
        pygame.draw.polygon(s, (*INK, 255), top + [(x, y + 3) for x, y in reversed(low)])
        pygame.draw.polygon(s, (*self.theme.top, 255), top + low[::-1])
        pygame.draw.polygon(s, (*INK, 255), top + [(x, y + 5) for x, y in reversed(top)])
        pygame.draw.polygon(s, (0, 0, 0, 0), [(0, 0)] + top + [(W, top[-1][1]), (W, 0)])
        self.edge = top

    def draw(self, dst):
        dst.blit(self.surf, (0, 0))
        pygame.draw.aalines(dst, INK, False, self.edge)
