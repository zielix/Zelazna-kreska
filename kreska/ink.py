"""Komiksowy rysownik: tusz, raster, wybuchy, dymki, czołgi i ikony broni.

Wszystko rysowane kodem. Małe obrazki powstają w 4x większej skali i są
zmniejszane, dzięki czemu kontury są gładkie.
"""
import math
import os
import random
import pygame
from .config import *

FONT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "ComicRelief-Bold.ttf")
_fonts, _texts, _sprites = {}, {}, {}


def font(size):
    if size not in _fonts:
        try:
            _fonts[size] = pygame.font.Font(FONT_PATH, size)
        except (OSError, pygame.error):
            _fonts[size] = pygame.font.Font(None, int(size * 1.3))
    return _fonts[size]


def text_sprite(s, size, color, outline=None, ow=3):
    key = (s, size, color, outline, ow)
    if key not in _texts:
        if len(_texts) > 500:
            _texts.clear()
        base = font(size).render(s, True, color)
        if outline:
            w, h = base.get_size()
            out = pygame.Surface((w + ow * 2, h + ow * 2), pygame.SRCALPHA)
            edge = font(size).render(s, True, outline)
            for i in range(12):
                a = i * math.pi / 6
                out.blit(edge, (ow + round(math.cos(a) * ow), ow + round(math.sin(a) * ow)))
            out.blit(base, (ow, ow))
            base = out
        _texts[key] = base
    return _texts[key]


def text(dst, s, x, y, size, color=INK, outline=None, anchor="center", ow=3, maxw=None):
    while maxw and size > 10 and font(size).size(s)[0] > maxw:
        size -= 1
    img = text_sprite(s, size, color, outline, ow)
    w, h = img.get_size()
    px = x - w / 2 if anchor == "center" else x - w if anchor == "right" else x
    dst.blit(img, (int(px), int(y - h / 2)))
    return w


def wrap(s, size, width):
    lines, cur = [], ""
    for word in s.split():
        test = (cur + " " + word).strip()
        if cur and font(size).size(test)[0] > width:
            lines.append(cur)
            cur = word
        else:
            cur = test
    return lines + [cur]


def sprite(key, w, h, fn, k=4):
    """Obrazek z pamięci podręcznej; fn(powierzchnia, skala) rysuje go k razy większy."""
    if key not in _sprites:
        big = pygame.Surface((w * k, h * k), pygame.SRCALPHA)
        fn(big, k)
        _sprites[key] = pygame.transform.smoothscale(big, (w, h))
    return _sprites[key]


def poly(s, pts, color, k=4, line=3):
    pygame.draw.polygon(s, color, pts)
    pygame.draw.polygon(s, INK, pts, line * k)
    for p in pts:
        pygame.draw.circle(s, INK, (int(p[0]), int(p[1])), max(1, line * k // 2))


def disc(s, x, y, r, color, k=4, line=3):
    pygame.draw.circle(s, INK, (int(x), int(y)), int(r))
    pygame.draw.circle(s, color, (int(x), int(y)), max(1, int(r - line * k)))


def panel(dst, rect, color=PAPER, shadow=5, line=3):
    """Ramka komiksowa z twardym cieniem."""
    x, y, w, h = [int(v) for v in rect]
    if shadow:
        pygame.draw.rect(dst, INK, (x + shadow, y + shadow, w, h))
    pygame.draw.rect(dst, color, (x, y, w, h))
    pygame.draw.rect(dst, INK, (x, y, w, h), line)


def star_points(cx, cy, r, n, inner=.62, seed=0, jitter=.16):
    rng = random.Random(seed)
    pts = []
    for i in range(n * 2):
        a = math.pi * i / n - math.pi / 2
        d = (r if i % 2 == 0 else r * inner) * rng.uniform(1 - jitter, 1 + jitter)
        pts.append((cx + math.cos(a) * d, cy + math.sin(a) * d))
    return pts


def burst_sprite(r, seed=0, colors=(RED, ORANGE, YELLOW, WHITE)):
    """Wybuch: gwiazda w gwieździe, z rastrem."""
    r = int(r)
    size = int(r * 2.5)

    def draw(s, k):
        c = size * k / 2
        poly(s, star_points(c, c, r * k * 1.05, 13, .68, seed), colors[0], k, 4)
        pygame.draw.polygon(s, colors[1], star_points(c, c, r * k * .8, 12, .66, seed + 1))
        for i in range(24):
            a, d = i * 2.4, r * k * (.3 + .4 * ((i * 7) % 10) / 10)
            pygame.draw.circle(s, colors[0], (int(c + math.cos(a) * d), int(c + math.sin(a) * d)), int(r * k * .035) + 1)
        pygame.draw.polygon(s, colors[2], star_points(c, c, r * k * .56, 11, .62, seed + 2))
        pygame.draw.polygon(s, colors[3], star_points(c, c, r * k * .3, 9, .6, seed + 3))
    return sprite(("burst", r, seed, colors), size, size, draw, 4 if r < 60 else 2)


def cloud_sprite(r, color, seed=0):
    r = max(3, int(r))
    size = int(r * 2.6)

    def draw(s, k):
        rng = random.Random(seed)
        c = size * k / 2
        puffs = [(c + math.cos(a) * r * k * .5, c + math.sin(a) * r * k * .5, r * k * rng.uniform(.42, .62))
                 for a in (0, 1.05, 2.1, 3.14, 4.2, 5.2)]
        for x, y, q in puffs:
            pygame.draw.circle(s, INK, (int(x), int(y)), int(q + 2.5 * k))
        for x, y, q in puffs:
            pygame.draw.circle(s, color, (int(x), int(y)), int(q))
        pygame.draw.circle(s, color, (int(c), int(c)), int(r * k * .6))
    return sprite(("cloud", r, color, seed), size, size, draw)


def blit_c(dst, img, x, y):
    dst.blit(img, (int(x - img.get_width() / 2), int(y - img.get_height() / 2)))


def bubble(dst, s, x, y, size=17):
    """Dymek z tekstem nad czołgiem."""
    w = font(size).size(s)[0] + 24
    h = size + 18
    bx = max(12, min(W - w - 12, x - w / 2))
    by = max(60, y - h - 16)
    r = pygame.Rect(int(bx), int(by), int(w), int(h))
    tail = [(x - 7, by + h - 3), (x + 9, by + h - 3), (x, by + h + 13)]
    pygame.draw.polygon(dst, INK, [(x - 12, by + h - 3), (x + 14, by + h - 3), (x - 1, by + h + 19)])
    pygame.draw.rect(dst, INK, (r.x - 3, r.y - 3, r.w + 6, r.h + 6), border_radius=15)
    pygame.draw.rect(dst, WHITE, r, border_radius=13)
    pygame.draw.polygon(dst, WHITE, tail)
    text(dst, s, bx + w / 2, by + h / 2, size)


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)


# ---- czołg ----
def tank_body(color, face, zoom=1):
    """Kadłub 64x46; punkt podparcia: środek dołu."""
    def draw(s, k):
        k *= zoom
        def p(*xy):
            return [(x * k, y * k) for x, y in xy]
        dark = shade(color, .68)
        poly(s, p((14, 15), (20, 6), (44, 6), (50, 15), (50, 24), (14, 24)), color, k)       # wieża
        poly(s, p((4, 24), (12, 18), (52, 18), (60, 24), (56, 33), (8, 33)), color, k)       # kadłub
        pygame.draw.polygon(s, dark, p((8, 27), (57, 27), (55, 31), (9, 31)))
        for i in range(5):                                                                   # raster
            pygame.draw.circle(s, dark, ((45 + (i % 2) * 3) * k, (9 + i * 3) * k), k)
        pygame.draw.line(s, shade(color, 1.45), (21 * k, 9 * k), (36 * k, 9 * k), 2 * k)     # blik
        pygame.draw.rect(s, INK, (4 * k, 30 * k, 56 * k, 15 * k), border_radius=7 * k)       # gąsienica
        pygame.draw.rect(s, (92, 88, 108), (7 * k, 33 * k, 50 * k, 9 * k), border_radius=4 * k)
        for i in range(5):
            disc(s, (12 + i * 10) * k, 37.5 * k, 4.6 * k, (206, 202, 214), k, 2)
        # twarz: oczy i brwi nadają charakter
        for ex in (26, 38):
            disc(s, ex * k, 15 * k, 5.4 * k, WHITE, k, 1)
            if face == "au":
                pygame.draw.line(s, INK, ((ex - 3) * k, 12 * k), ((ex + 3) * k, 18 * k), 2 * k)
                pygame.draw.line(s, INK, ((ex + 3) * k, 12 * k), ((ex - 3) * k, 18 * k), 2 * k)
            else:
                pygame.draw.circle(s, INK, (int((ex + (1.5 if face == "r" else -1.5)) * k), int(15.5 * k)), 2 * k)
        if face != "au":
            pygame.draw.line(s, INK, (20 * k, 8 * k), (30 * k, 12 * k), int(2.5 * k))
            pygame.draw.line(s, INK, (44 * k, 8 * k), (34 * k, 12 * k), int(2.5 * k))
    return sprite(("tank", color, face, zoom), 64 * zoom, 46 * zoom, draw)


def tank_sprite(color, face, tilt):
    tilt = int(round(tilt / 3.0)) * 3
    key = ("tankrot", color, face, tilt)
    if key not in _sprites:
        # Duże płótno ze środkiem obrotu w punkcie podparcia.
        c = pygame.Surface((110, 110), pygame.SRCALPHA)
        c.blit(tank_body(color, face), (55 - 32, 55 - 45))
        _sprites[key] = pygame.transform.rotozoom(c, tilt, 1.0)
    return _sprites[key]


def barrel(dst, x, y, angle, color, length=31):
    a = math.radians(angle)
    dx, dy = math.cos(a), -math.sin(a)
    nx, ny = -dy, dx

    def quad(l0, l1, w):
        return [(x + dx * l0 + nx * w, y + dy * l0 + ny * w), (x + dx * l1 + nx * w, y + dy * l1 + ny * w),
                (x + dx * l1 - nx * w, y + dy * l1 - ny * w), (x + dx * l0 - nx * w, y + dy * l0 - ny * w)]
    pygame.draw.polygon(dst, INK, quad(-2, length + 2, 6.5))
    pygame.draw.polygon(dst, INK, quad(length - 9, length + 3, 8.5))
    pygame.draw.polygon(dst, color, quad(0, length - 1, 3.5))
    pygame.draw.polygon(dst, shade(color, 1.3), quad(length - 6, length, 5.5))


# ---- ikony broni ----
def weapon_icon(wid, color, size=40):
    def draw(s, k):
        k = k * size / 40
        L = max(1, int(k))

        def P(*xy):
            return [(x * k, y * k) for x, y in xy]

        def ball(x, y, r, c=color):
            disc(s, x * k, y * k, r * k, c, L, 2)

        def line(a, b, c=INK, w=3):
            pygame.draw.line(s, c, (int(a[0] * k), int(a[1] * k)), (int(b[0] * k), int(b[1] * k)), int(w * k))

        def pol(c, *xy):
            poly(s, P(*xy), c, L, 2)

        def shell(x, y, q, c=color):
            pol(c, (x - 6 * q, y + 7 * q), (x - 6 * q, y - 3 * q), (x, y - 12 * q), (x + 6 * q, y - 3 * q), (x + 6 * q, y + 7 * q))
            pol(YELLOW, (x - 7 * q, y + 7 * q), (x + 7 * q, y + 7 * q), (x + 7 * q, y + 11 * q), (x - 7 * q, y + 11 * q))
        if wid == "pocisk":
            shell(20, 20, 1)
        elif wid == "ciezki":
            shell(20, 20, 1.45)
        elif wid == "triplet":
            shell(10, 23, .8), shell(30, 23, .8), shell(20, 16, .8)
        elif wid == "kaseta":
            for x, y in ((20, 9), (9, 19), (31, 19), (20, 22), (13, 32), (27, 32)):
                ball(x, y, 6)
        elif wid == "skoczek":
            for i in range(3):
                line((5 + i * 8, 34 - (i % 2) * 14), (13 + i * 8, 34 - ((i + 1) % 2) * 14))
            ball(28, 12, 9)
        elif wid == "rolka":
            line((4, 20), (36, 37), INK, 4)
            ball(20, 17, 11)
            line((14, 13), (26, 21)), line((25, 11), (15, 23))
        elif wid == "kret":
            pol(GREY, (10, 8), (30, 8), (20, 37))
            for i in range(3):
                line((12 + i * 2.5, 14 + i * 7), (28 - i * 2.5, 11 + i * 7), INK, 2)
            pol(color, (8, 3), (32, 3), (32, 10), (8, 10))
        elif wid == "napalm":
            pol(RED, (20, 2), (32, 18), (31, 32), (20, 37), (9, 32), (8, 18), (14, 20))
            pygame.draw.polygon(s, YELLOW, P((21, 15), (27, 26), (20, 34), (14, 27)))
        elif wid == "laser":
            line((4, 34), (36, 6), INK, 11), line((5, 33), (35, 7), color, 7), line((6, 32), (34, 8), WHITE, 2)
        elif wid == "sokol":
            shell(20, 19, 1.1)
            pol(RED, (13, 20), (4, 31), (13, 29)), pol(RED, (27, 20), (36, 31), (27, 29))
        elif wid == "nalot":
            pol(color, (3, 14), (10, 14), (14, 10), (30, 10), (37, 16), (30, 20), (10, 20))
            ball(12, 31, 5, INK), ball(22, 28, 5, INK), ball(31, 33, 5, INK)
        elif wid == "ziemia":
            pol(color, (3, 35), (11, 18), (20, 8), (30, 19), (37, 35))
            pygame.draw.polygon(s, GREEN, P((13, 17), (20, 10), (27, 17), (20, 20)))
        elif wid == "teleport":
            ball(20, 20, 17), ball(20, 20, 11, WHITE), ball(20, 20, 6)
        elif wid == "mina":
            for a in range(8):
                line((20, 21), (20 + 17 * math.cos(a * .785), 21 + 17 * math.sin(a * .785)), INK, 4)
            ball(20, 21, 12, GREY), ball(20, 21, 5, RED)
        elif wid == "dziura":
            for i, c in enumerate((color, PINK, INK)):
                pygame.draw.circle(s, INK, (int(20 * k), int(20 * k)), int((18 - i * 5) * k))
                pygame.draw.circle(s, c, (int(20 * k), int(20 * k)), int((16 - i * 5) * k))
            line((3, 28), (37, 12), WHITE, 2)
        elif wid == "emp":
            pol(YELLOW, (23, 2), (8, 22), (18, 22), (14, 38), (32, 16), (21, 16))
        elif wid == "kura":
            ball(17, 24, 12), ball(27, 13, 8)
            pol(RED, (22, 7), (24, 1), (27, 5), (31, 1), (32, 8))
            pol(ORANGE, (33, 11), (39, 14), (33, 17))
            ball(28, 12, 2.4, INK), line((14, 34), (12, 39)), line((20, 34), (22, 39))
        elif wid == "atom":
            ball(20, 20, 18)
            for a in range(3):
                b = a * 2.094 - 1.57
                pygame.draw.polygon(s, INK, P((20, 20), *[(20 + 14 * math.cos(b + d), 20 + 14 * math.sin(b + d)) for d in (-.5, -.2, .2, .5)]))
            ball(20, 20, 4)
        elif wid == "tarcza":
            pol(color, (20, 3), (35, 8), (33, 25), (20, 37), (7, 25), (5, 8))
            pygame.draw.polygon(s, WHITE, P((20, 8), (20, 31), (11, 23), (10, 11)))
        elif wid == "naprawa":
            pol(color, (14, 4), (26, 4), (26, 14), (36, 14), (36, 26), (26, 26), (26, 36), (14, 36), (14, 26), (4, 26), (4, 14), (14, 14))
    return sprite(("icon", wid, size), size, size, draw)


# ---- tła ----
def background(theme):
    """Niebo z rastrem, słońcem, chmurami i konturowymi wzgórzami."""
    s = pygame.Surface((W, FIELD_H))
    a, b = theme.sky
    for y in range(FIELD_H):
        k = min(1, y / (FIELD_H * .8))
        pygame.draw.line(s, [int(a[i] + (b[i] - a[i]) * k) for i in range(3)], (0, y), (W, y))
    for row, y in enumerate(range(0, 330, 12)):
        r = 5 * (1 - y / 330)
        if r >= 1:
            for x in range((row % 2) * 6, W + 8, 12):
                pygame.draw.circle(s, theme.dots, (x, y), int(r))
    rng = random.Random(theme.id)
    night = theme.id in ("ksiezyc", "miasto")
    if night:
        for _ in range(60):
            x, y = rng.randrange(W), rng.randrange(260)
            pygame.draw.polygon(s, PAPER, star_points(x, y, rng.uniform(2, 6), 4, .35, rng.randrange(99)))
    sx, sy = 1010, 130
    if not night:
        for i in range(16):
            q = i * math.pi / 8
            pygame.draw.polygon(s, YELLOW, [(sx + math.cos(q - .07) * 66, sy + math.sin(q - .07) * 66),
                                            (sx + math.cos(q) * 105, sy + math.sin(q) * 105),
                                            (sx + math.cos(q + .07) * 66, sy + math.sin(q + .07) * 66)])

    def sun(q, k):
        disc(q, 60 * k, 60 * k, 56 * k, BLUE if theme.id == "ksiezyc" else PAPER if night else YELLOW, k, 4)
        if theme.id == "ksiezyc":
            for x, y, r in ((44, 42, 15), (72, 62, 19), (48, 82, 11)):
                pygame.draw.circle(q, GREEN, (x * k, y * k), r * k)
    blit_c(s, sprite(("sun", theme.id), 120, 120, sun), sx, sy)
    if theme.id != "ksiezyc":
        for i in range(6):
            x, y, r = 90 + i * 215 + rng.randrange(-40, 40), rng.randrange(70, 190), rng.randrange(24, 40)
            c = shade(b, .75) if night else WHITE
            blit_c(s, cloud_sprite(r, c, i), x, y)
            blit_c(s, cloud_sprite(r * .75, c, i + 9), x + r * 1.2, y + r * .25)
    if theme.id == "miasto":
        x = -10
        while x < W:
            w, h = rng.randrange(50, 105), rng.randrange(150, 360)
            panel(s, (x, FIELD_H - 60 - h, w, h + 80), theme.hills, 0, 3)
            for wy in range(FIELD_H - 45 - h, FIELD_H, 26):
                for wx in range(x + 11, x + w - 14, 20):
                    if rng.random() < .55:
                        pygame.draw.rect(s, YELLOW, (wx, wy, 9, 13))
            x += w - 3
    else:
        for layer, f in ((0, .92), (1, 1.06)):
            pts = [(x, 330 + layer * 60 + 48 * math.sin(x * .0055 + layer * 2 + 1) + 20 * math.sin(x * .017 + layer))
                   for x in range(0, W + 10, 8)]
            pygame.draw.polygon(s, shade(theme.hills, f), pts + [(W, FIELD_H), (0, FIELD_H)])
            pygame.draw.lines(s, INK, False, pts, 4)
    return s


def rays(dst, cx, cy, c1, c2, n=20, phase=0.0):
    dst.fill(c1)
    for i in range(n):
        a = phase + i * 2 * math.pi / n
        b = a + math.pi / n
        pygame.draw.polygon(dst, c2, [(cx, cy), (cx + math.cos(a) * 1700, cy + math.sin(a) * 1700),
                                      (cx + math.cos(b) * 1700, cy + math.sin(b) * 1700)])


def halftone(dst, color, rect, step=14, grow=6.0):
    """Trójkątny raster gęstniejący ku dołowi."""
    x0, y0, w, h = rect
    for row, y in enumerate(range(int(y0), int(y0 + h), step)):
        r = int((y - y0) / h * grow)
        if r > 0:
            for x in range(int(x0) + (row % 2) * (step // 2), int(x0 + w), step):
                pygame.draw.circle(dst, color, (x, y), r)
