"""Rysowanie meczu: plansza, czołgi, efekty i dolny panel."""
import math
import pygame
from . import ink
from .config import *
from .weapons import WEAPONS, ORDER

GRID_X, GRID_Y, CELL = 318, FIELD_H + 10, 46
FIRE_BTN = pygame.Rect(1142, FIELD_H + 16, 122, 82)


def weapon_at(pos):
    c, r = (pos[0] - GRID_X) // CELL, (pos[1] - GRID_Y) // CELL
    return ORDER[int(r * 10 + c)] if 0 <= c < 10 and 0 <= r < 2 else None


class MatchView:
    def __init__(self, match):
        self.m = match
        self.bg = ink.background(match.theme)
        self.world = pygame.Surface((W, FIELD_H))
        self.time = 0.0

    def draw(self, dst, dt, mouse):
        self.time += dt
        m, s = self.m, self.world
        s.blit(self.bg, (0, 0))
        if m.mode.id == "king":
            self._zone(s)
        for p in m.props:
            if p.kind in ("hole", "plane"):
                self._prop(s, p)
        for t in m.tanks:
            if t.alive:
                ink.barrel(s, t.x, t.y - 28, t.angle, t.color)
        m.terrain.draw(s)
        for t in m.tanks:
            if t.alive:
                self._tank(s, t)
        for p in m.props:
            if p.kind not in ("hole", "plane"):
                self._prop(s, p)
        if m.phase == "aim" and m.active.human and m.active.alive:
            self._preview(s, m.active)
        for sh in m.shots:
            self._shot(s, sh)
        for f in m.fx:
            if f.kind != "word":
                self._fx(s, f)
        for t in m.tanks:
            if t.say_t > 0 and t.alive:
                ink.bubble(s, t.say, t.x, t.y - 62)
        for f in m.fx:
            if f.kind == "word":
                self._word(s, f)
        k = m.shake
        ox, oy = int(math.sin(self.time * 71) * k), int(math.cos(self.time * 93) * k * .7)
        dst.fill(INK)
        dst.blit(s, (ox, oy))
        if m.flash > 0:
            veil = pygame.Surface((W, FIELD_H))
            veil.fill(WHITE)
            veil.set_alpha(int(255 * min(1, m.flash / .3)))
            dst.blit(veil, (0, 0))
        self._top(dst)
        self._panel(dst, mouse)
        if m.phase == "intro":
            self._intro(dst)
        elif m.phase == "over":
            self._over(dst)

    # ---- plansza ----
    def _zone(self, s):
        m = self.m
        x0, x1 = int(m.zone_x - m.zone_w / 2), int(m.zone_x + m.zone_w / 2)
        for i, x in enumerate(range(x0, x1, 19)):
            top = 120 + (i % 2) * 14
            for y in range(top, int(m.terrain.height(x)), 28):
                pygame.draw.circle(s, YELLOW, (x + 9, y), 4)
        for x, d in ((x0, 1), (x1, -1)):
            y = int(m.terrain.height(x))
            pygame.draw.line(s, INK, (x, y), (x, y - 96), 7)
            wave = math.sin(self.time * 5) * 5
            ink.poly(s, [(x, y - 96), (x + d * 44, y - 86 + wave), (x, y - 66)], YELLOW, 1)

    def _tank(self, s, t):
        active = t is self.m.active and self.m.phase == "aim"
        face = "au" if t.hurt_t > 0 else "r" if t.angle < 90 else "l"
        tilt = -math.degrees(self.m.terrain.slope(t.x, 16)) if t.fall_from is None else 0
        ink.blit_c(s, ink.tank_sprite(t.color, face, max(-42, min(42, tilt))), t.x, t.y)
        if t.shield > 0:
            for i in range(14):
                a = i * math.pi / 7 + self.time
                pygame.draw.circle(s, INK, (int(t.x + math.cos(a) * 43), int(t.y - 18 + math.sin(a) * 43)), 5)
                pygame.draw.circle(s, CYAN, (int(t.x + math.cos(a) * 43), int(t.y - 18 + math.sin(a) * 43)), 3)
        if t.jammed:
            b = int(self.time * 9) % 2 * 6
            pygame.draw.lines(s, YELLOW, False, [(t.x - 24, t.y - 50 + b), (t.x - 8, t.y - 58), (t.x + 4, t.y - 46), (t.x + 24, t.y - 56 - b)], 4)
        # pasek zdrowia pod czołgiem
        y = int(t.y + 9)
        pygame.draw.rect(s, INK, (int(t.x) - 27, y, 54, 11))
        k = t.hp / t.max_hp
        pygame.draw.rect(s, GREEN if k > .55 else ORANGE if k > .28 else RED, (int(t.x) - 25, y + 2, int(50 * k), 7))
        ink.text(s, t.name, t.x, y + 22, 14, WHITE, INK, ow=2)
        if active:
            yy = t.y - 84 + math.sin(self.time * 6) * 5
            ink.poly(s, [(t.x - 13, yy - 14), (t.x + 13, yy - 14), (t.x, yy + 5)], YELLOW, 1)

    def _preview(self, s, t):
        """Podpowiedź toru: im wyższy poziom trudności, tym krótsza."""
        m = self.m
        w = WEAPONS[t.weapon]
        if w.kind in ("shield", "repair"):
            return
        x, y = t.muzzle()
        a = math.radians(t.angle)
        v = t.power * POWER_K
        vx, vy = math.cos(a) * v, -math.sin(a) * v
        for i in range(1, m.level.preview + 1):
            k = i * .06
            if w.kind == "laser":
                px, py = x + math.cos(a) * i * 26, y - math.sin(a) * i * 26
            else:
                px = x + vx * k + .5 * m.wind * k * k
                py = y + vy * k + .5 * m.gravity * k * k
                if py > m.terrain.height(px):
                    break
            r = max(2, 6 - i * 4 // m.level.preview)
            pygame.draw.circle(s, INK, (int(px), int(py)), r + 2)
            pygame.draw.circle(s, WHITE, (int(px), int(py)), r)

    def _shot(self, s, sh):
        n = len(sh.trail)
        for i, (x, y) in enumerate(sh.trail):
            r = int(2 + 5 * i / max(1, n))
            pygame.draw.circle(s, INK, (int(x), int(y)), r + 2)
        for i, (x, y) in enumerate(sh.trail):
            pygame.draw.circle(s, WHITE if i % 2 else YELLOW, (int(x), int(y)), int(2 + 5 * i / max(1, n)))
        if sh.state == "dig":
            return
        x, y = sh.x, sh.y
        if y < 8:                     # pocisk ponad ekranem: strzałka
            ink.poly(s, [(x, 58), (x - 11, 76), (x + 11, 76)], sh.w.color, 1)
            return
        size = 22 if sh.kind == "bomblet" else 46 if sh.w.id == "atom" else 34
        img = ink.weapon_icon("kaseta" if sh.kind == "bomblet" else sh.w.id, sh.w.color, size)
        if sh.state == "walk":
            hop = abs(math.sin(self.time * 16)) * 12
            if sh.vx < 0:
                img = pygame.transform.flip(img, True, False)
            ink.blit_c(s, img, x, y - 16 - hop)
        elif sh.state == "roll":
            ink.blit_c(s, pygame.transform.rotate(img, -x * 4 % 360), x, y - 13)
        else:
            if sh.kind not in ("airstrike", "chicken", "bomblet"):
                img = pygame.transform.rotate(img, math.degrees(math.atan2(-sh.vy, sh.vx)) - 90)
            ink.blit_c(s, img, x, y)

    def _prop(self, s, p):
        x, y = int(p.x), int(p.y)
        if p.kind == "crate":
            if not p.landed:
                ink.poly(s, [(x - 32, y - 44), (x - 20, y - 64), (x, y - 71), (x + 20, y - 64), (x + 32, y - 44)], RED, 1)
                for dx in (-30, 0, 30):
                    pygame.draw.line(s, INK, (x + dx, y - 44), (x, y - 26), 2)
            ink.panel(s, (x - 15, y - 27, 30, 27), (222, 160, 84), 0)
            ink.text(s, "?", x, y - 14, 20, YELLOW, INK, ow=2)
        elif p.kind == "mine":
            ink.blit_c(s, ink.weapon_icon("mina", GREY, 26), x, y - 8)
            if int(self.time * 4) % 2:
                pygame.draw.circle(s, WHITE, (x, y - 8), 3)
        elif p.kind == "plane":
            def draw(q, k):
                c = p.w.color
                ink.poly(q, [(8 * k, 14 * k), (22 * k, 14 * k), (30 * k, 26 * k), (94 * k, 24 * k), (112 * k, 34 * k), (92 * k, 44 * k), (24 * k, 42 * k)], c, k)
                ink.poly(q, [(44 * k, 34 * k), (74 * k, 34 * k), (56 * k, 54 * k), (40 * k, 54 * k)], ink.shade(c, .7), k)
                ink.disc(q, 86 * k, 29 * k, 7 * k, CYAN, k, 2)
            ink.blit_c(s, ink.sprite(("plane",), 120, 60, draw), x, y)
            for i in range(3):
                pygame.draw.line(s, WHITE, (x - 70 - i * 9, y - 8 + i * 9), (x - 130 - i * 12, y - 8 + i * 9), 4)
        elif p.kind == "flame":
            f = 1 + .3 * math.sin(self.time * 17 + p.x)
            h = 24 * f * min(1, (p.life - p.t) * 2 + .3)
            for c, w, q in ((INK, 13, 1.22), (RED, 10, 1), (YELLOW, 5, .55)):
                pygame.draw.polygon(s, c, [(x - w, y + 2), (x - w * .7, y - h * q * .5), (x + 2 * math.sin(self.time * 11 + x), y - h * q),
                                           (x + w * .7, y - h * q * .5), (x + w, y + 2)])
        elif p.kind == "hole":
            grow = min(1, p.t * 3)
            for i, c in enumerate((INK, PURPLE, PINK, INK)):
                r = (58 - i * 11) * grow * (1 + .06 * math.sin(self.time * 14 + i))
                pygame.draw.polygon(s, c, ink.star_points(x, y, r, 11, .84, i, 0.05))
            for i in range(10):
                a, d = i * .63 + self.time * 5, 70 + (i * 13 - self.time * 120) % 60
                pygame.draw.line(s, INK, (x + math.cos(a) * d, y + math.sin(a) * d), (x + math.cos(a + .2) * (d + 18), y + math.sin(a + .2) * (d + 18)), 3)

    def _fx(self, s, f):
        k = f.t / f.life
        x, y = int(f.x), int(f.y)
        if f.kind == "burst":
            grow = .55 + .5 * min(1, k * 5)
            step = max(8, int(round(f.r * grow / 8)) * 8)
            if k > .72:               # znika jako dym
                ink.blit_c(s, ink.cloud_sprite(int(f.r * (1.5 - k)), PAPER, getattr(f, "seed", 0)), x, y)
            else:
                ink.blit_c(s, ink.burst_sprite(step, getattr(f, "seed", 0)), x, y)
        elif f.kind == "puff":
            ink.blit_c(s, ink.cloud_sprite(int(f.r * (1 - k * .8) / 3) * 3 + 3, f.color, f.seed), x, y)
        elif f.kind == "chunk":
            pygame.draw.circle(s, INK, (x, y), int(f.r) + 2)
            pygame.draw.circle(s, f.color, (x, y), int(f.r))
        elif f.kind == "scrap":
            a = f.t * f.spin
            pts = [(x + math.cos(a + q) * f.r, y + math.sin(a + q) * f.r) for q in (0, 1.3, 2.7, 4.4)]
            pygame.draw.polygon(s, f.color, pts)
            pygame.draw.polygon(s, INK, pts, 3)
        elif f.kind == "muzzle":
            ink.blit_c(s, ink.burst_sprite(f.r, 1, (ORANGE, YELLOW, YELLOW, WHITE)), x, y)
        elif f.kind == "ring":
            r = int(f.r * min(1, .2 + k * 1.2))
            w = max(2, int(12 * (1 - k)))
            pygame.draw.circle(s, INK, (x, y), r + 3, w + 5)
            pygame.draw.circle(s, f.color, (x, y), r, w)
        elif f.kind == "beam":
            w = 1 - k
            end = (x + f.dx * 1600, y + f.dy * 1600)
            nx, ny = -f.dy, f.dx
            for c, q in ((INK, 15), (f.color, 10), (WHITE, 4)):
                q *= w
                pygame.draw.polygon(s, c, [(x + nx * q, y + ny * q), (end[0] + nx * q, end[1] + ny * q),
                                           (end[0] - nx * q, end[1] - ny * q), (x - nx * q, y - ny * q)])

    def _word(self, s, f):
        """Onomatopeja: wyskakuje, lekko przekrzywiona."""
        img = ink.text_sprite(f.text, f.size, f.color, INK, 4 if f.size > 30 else 3)
        pop = min(1, f.t * 9)
        scale = .4 + .75 * pop if pop < 1 else 1
        tilt = getattr(f, "tilt", 0)
        if scale != 1 or tilt:
            img = pygame.transform.rotozoom(img, tilt, scale)
        ink.blit_c(s, img, f.x, f.y)

    # ---- interfejs ----
    def _top(self, dst):
        m = self.m
        if m.mode.id == "survival":
            head = "%s  •  fala %d" % (m.mode.name, m.wave)
        elif m.mode.id == "king":
            head = "%s  •  do %d pkt" % (m.mode.name, 6)
        else:
            head = "%s  •  runda %d/%d" % (m.mode.name, m.round, m.rounds)
        w = ink.font(17).size(head)[0] + 26
        ink.panel(dst, (12, 10, w, 32), YELLOW, 4)
        ink.text(dst, head, 12 + w / 2, 26, 17)
        # wiatr
        ink.panel(dst, (W // 2 - 88, 10, 176, 36), PAPER, 4)
        v = round(m.wind / 5)
        ink.text(dst, "WIATR %d" % abs(v), W / 2, 20, 13)
        n, d = min(9, abs(v)), 1 if v > 0 else -1
        for i in range(n):
            x = W / 2 + d * (i - (n - 1) / 2) * 14
            pygame.draw.polygon(dst, RED if n > 6 else BLUE, [(x - 5 * d, 29), (x + 6 * d, 35), (x - 5 * d, 41)])
        # wyniki
        if m.mode.id != "survival":
            x = W - 12
            for t in reversed(m.tanks):
                pts = t.score if m.mode.id == "king" else t.wins
                s = "%s %d" % (t.name, pts)
                w = ink.font(14).size(s)[0] + 18
                x -= w
                ink.panel(dst, (x, 10, w, 28), ink.shade(t.color, 1.12 if t.alive else .5), 3)
                ink.text(dst, s, x + w / 2, 24, 14, WHITE, INK, ow=2)
                x -= 8
        if m.phase in ("aim", "fly") and m.caption:
            w = ink.font(16).size(m.caption)[0] + 28
            ink.panel(dst, (12, 52, w, 30), PAPER, 4)
            ink.text(dst, m.caption, 12 + w / 2, 67, 16)
        if m.phase == "aim" and m.active.human:
            left = max(0, math.ceil(m.turn_left))
            if left <= 10:
                ink.blit_c(dst, ink.burst_sprite(38, 3, (RED, ORANGE, YELLOW, WHITE)), W / 2, 92)
                ink.text(dst, str(left), W / 2, 92, 30, INK, WHITE)

    def _panel(self, dst, mouse):
        m = self.m
        y0 = FIELD_H
        pygame.draw.rect(dst, (250, 206, 74), (0, y0, W, PANEL_H))
        for row in range(4):
            for x in range((row % 2) * 7, W, 14):
                pygame.draw.circle(dst, (240, 178, 48), (x, y0 + 76 + row * 11), 2 + row)
        pygame.draw.rect(dst, INK, (0, y0 - 3, W, 6))
        t = m.active or m.order[0]
        mine = t.human
        # wizytówka
        ink.panel(dst, (12, y0 + 12, 290, 90), PAPER, 4)
        pygame.draw.rect(dst, ink.shade(t.color, 1.2), (15, y0 + 15, 76, 84))
        dst.blit(ink.tank_body(t.color, "au" if t.hurt_t > 0 else "r"), (21, y0 + 36))
        pygame.draw.line(dst, INK, (91, y0 + 14), (91, y0 + 99), 3)
        ink.text(dst, t.name, 102, y0 + 27, 18, anchor="left", maxw=110)
        if m.mode.shop:
            ink.text(dst, "%d monet" % t.money, 292, y0 + 27, 13, anchor="right")
        bars = (("Zdrowie", t.hp / t.max_hp, RED, "%d" % math.ceil(t.hp)), ("Tarcza", min(1, t.shield / 45), BLUE, "%d" % t.shield),
                ("Paliwo", t.fuel / MAX_FUEL, GREEN, "EMP!" if t.jammed else ""))
        for i, (name, k, c, val) in enumerate(bars):
            y = y0 + 42 + i * 19
            ink.text(dst, name, 102, y + 7, 12, anchor="left")
            pygame.draw.rect(dst, INK, (162, y, 130, 15))
            pygame.draw.rect(dst, WHITE, (164, y + 2, 126, 11))
            pygame.draw.rect(dst, c, (164, y + 2, int(126 * max(0, k)), 11))
            if val:
                ink.text(dst, val, 227, y + 7, 12, WHITE, INK, ow=2)
        # arsenał
        for i, wid in enumerate(ORDER):
            x, y = GRID_X + (i % 10) * CELL, GRID_Y + (i // 10) * CELL
            n = t.ammo.get(wid, 0)
            chosen = wid == t.weapon and mine
            ok = mine and n != 0 and not (t.jammed and wid != "pocisk")
            ink.panel(dst, (x, y, 43, 43), YELLOW if chosen else WHITE if ok else (204, 190, 160), 0, 4 if chosen else 2)
            if ok or chosen:
                dst.blit(ink.weapon_icon(wid, WEAPONS[wid].color, 34), (x + 5, y + 4))
                ink.text(dst, "∞" if n < 0 else str(n), x + 35, y + 34, 13, WHITE, INK, ow=2)
            else:
                pygame.draw.line(dst, GREY, (x + 14, y + 28), (x + 28, y + 14), 3)
        over = weapon_at(mouse)
        w = WEAPONS[over or t.weapon]
        ink.panel(dst, (790, y0 + 12, 208, 90), PAPER, 4)
        if mine or over:
            ink.text(dst, w.name, 800, y0 + 27, 17, anchor="left", maxw=188)
            for i, line in enumerate(ink.wrap(w.desc, 13, 190)[:4]):
                ink.text(dst, line, 800, y0 + 47 + i * 16, 13, anchor="left")
        else:
            ink.text(dst, "Komputer myśli...", 894, y0 + 57, 16)
        # kąt i moc
        ink.panel(dst, (1008, y0 + 12, 124, 90), PAPER, 4)
        ink.text(dst, "Kąt %d°" % round(t.angle), 1070, y0 + 28, 17)
        ink.text(dst, "Moc %d" % round(t.power), 1070, y0 + 52, 17)
        pygame.draw.rect(dst, INK, (1018, y0 + 68, 104, 22))
        for i in range(10):
            if t.power > i * 10 + 2:
                c = GREEN if i < 4 else YELLOW if i < 7 else RED
                pygame.draw.rect(dst, c, (1021 + i * 10, y0 + 71, 8, 16))
        ready = m.phase == "aim" and mine
        hot = ready and FIRE_BTN.collidepoint(mouse)
        ink.panel(dst, FIRE_BTN, (255, 100, 84) if hot else RED if ready else GREY, 4, 4)
        ink.text(dst, "OGNIA!", FIRE_BTN.centerx, FIRE_BTN.centery - 6, 25, WHITE, INK)
        ink.text(dst, "spacja", FIRE_BTN.centerx, FIRE_BTN.centery + 24, 13, WHITE, INK, ow=2)

    def _banner(self, dst, title, sub, color):
        y = 235
        pygame.draw.polygon(dst, INK, [(0, y - 62), (W, y - 92), (W, y + 72), (0, y + 96)])
        pygame.draw.polygon(dst, color, [(0, y - 54), (W, y - 84), (W, y + 64), (0, y + 88)])
        ink.halftone(dst, ink.shade(color, .84), (0, y - 40, W, 105), 13, 5)
        ink.text(dst, title, W / 2, y - 12, 56, WHITE, INK, ow=5, maxw=W - 160)
        ink.text(dst, sub, W / 2, y + 44, 22, INK, maxw=W - 160)

    def _intro(self, dst):
        m = self.m
        if m.mode.id == "survival":
            n = sum(t.team == 1 for t in m.tanks)
            title, sub = "FALA %d!" % m.wave, "Przeciwnicy: %d  •  %s" % (n, m.theme.name)
        else:
            title = m.mode.name.upper() + "!" if m.rounds == 1 else "RUNDA %d!" % m.round
            sub = "%s  •  %s" % (m.theme.name, m.mode.desc)
        self._banner(dst, title, sub, ORANGE)

    def _over(self, dst):
        m = self.m
        if m.mode.id == "survival":
            ok = m.round_winner == 0
            self._banner(dst, "FALA ODPARTA!" if ok else "KONIEC OBRONY!", "Odzyskujesz 40 zdrowia." if ok else "Dotrwano do fali %d." % m.wave, GREEN if ok else RED)
        elif m.round_winner is None:
            self._banner(dst, "REMIS!", "Nikt nie ocalał.", GREY)
        else:
            who = [t for t in m.tanks if t.team == m.round_winner]
            names = " i ".join(t.name for t in who)
            you = len(who) == 1 and who[0].name == "Ty"
            title = "WYGRYWASZ!" if you else "%s %s!" % (names.upper(), "WYGRYWAJĄ" if len(who) > 1 else "WYGRYWA")
            self._banner(dst, title, "Pole bitwy należy do zwycięzców.", who[0].color)
