"""Okno gry i ekrany: menu, pomoc, sklep, mecz, wyniki."""
import math
import pygame
from . import ink
from .config import *
from .match import Match
from .sound import Sound
from .view import MatchView, weapon_at, FIRE_BTN
from .weapons import WEAPONS, ORDER

TITLE = "Żelazna Kreska"


class Button:
    def __init__(self, rect, label, action, color=YELLOW, size=24):
        self.rect, self.label, self.action, self.color, self.size = pygame.Rect(*rect), label, action, color, size

    def draw(self, dst, mouse):
        hot = self.rect.collidepoint(mouse)
        r = self.rect.move(-2, -2) if hot else self.rect
        ink.panel(dst, r, ink.shade(self.color, 1.15) if hot else self.color, 7 if hot else 5, 4)
        ink.text(dst, self.label, r.centerx, r.centery, self.size, WHITE, INK, maxw=r.w - 16)

    def click(self, pos):
        if self.rect.collidepoint(pos):
            self.action()
            return True
        return False


class Screen:
    def __init__(self, app):
        self.app, self.time, self.buttons = app, 0.0, []

    def event(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for b in self.buttons:
                if b.click(e.pos):
                    self.app.sound.play("click")
                    break

    def update(self, dt):
        self.time += dt

    def draw(self, dst, mouse):
        for b in self.buttons:
            b.draw(dst, mouse)


# ==================== MENU ====================
class Menu(Screen):
    def __init__(self, app):
        super().__init__(app)
        self.row = 0
        self.buttons = [Button((790, 612, 250, 70), "DO BOJU!", self.start, RED, 34),
                        Button((1062, 612, 90, 70), "Pomoc", lambda: app.go(Help(app)), BLUE, 20),
                        Button((1170, 612, 90, 70), "Wyjście", app.quit, GREY, 18)]

    def start(self):
        self.app.start_match()

    def rows(self):
        s = self.app.setup
        mode = MODES[s.mode]
        fixed = mode.id in ("king", "survival")
        lv = LEVELS[s.level]
        who = [("Pokaz", "Komputer gra sam ze sobą. Ty oglądasz."),
               ("Ty kontra komputer", "Jedna osoba przy klawiaturze."),
               ("Dwie osoby", "Na zmianę, przy jednej klawiaturze.")][s.humans]
        return [("Tryb", mode.name, mode.desc), ("Gracze", *who), ("Trudność", lv.name, lv.desc),
                ("Mapa", "Losowa" if s.theme < 0 else THEMES[s.theme].name,
                 "Na Księżycu jest słabsza grawitacja." if s.theme == 3 else "Każda plansza powstaje na nowo."),
                ("Rundy", "Bez rund" if fixed else str(s.rounds), "W tym trybie gra się do skutku." if fixed else "Między rundami kupujesz broń."
                 if mode.shop else "Bez sklepu, pełny arsenał w każdej rundzie."),
                ("Wiatr", "Włączony" if s.wind else "Wyłączony", "Znosi pociski, zmienia się co turę.")]

    def change(self, row, d):
        s = self.app.setup
        if row == 0:
            s.mode = (s.mode + d) % len(MODES)
        elif row == 1:
            s.humans = (s.humans + d) % 3
        elif row == 2:
            s.level = (s.level + d) % len(LEVELS)
        elif row == 3:
            s.theme = (s.theme + 1 + d) % (len(THEMES) + 1) - 1
        elif row == 4:
            opts = [1, 3, 5, 7]
            s.rounds = opts[(opts.index(s.rounds) + d) % 4]
        else:
            s.wind = not s.wind
        self.app.sound.play("click")

    @staticmethod
    def rect(i):
        return pygame.Rect(790, 34 + i * 93, 470, 80)

    def event(self, e):
        super().event(e)
        if e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_UP, pygame.K_w):
                self.row = (self.row - 1) % 6
            elif e.key in (pygame.K_DOWN, pygame.K_s):
                self.row = (self.row + 1) % 6
            elif e.key in (pygame.K_LEFT, pygame.K_a):
                self.change(self.row, -1)
            elif e.key in (pygame.K_RIGHT, pygame.K_d):
                self.change(self.row, 1)
            elif e.key in (pygame.K_RETURN, pygame.K_SPACE):
                self.start()
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for i in range(6):
                r = self.rect(i)
                if r.collidepoint(e.pos):
                    self.row = i
                    self.change(i, -1 if e.pos[0] < r.x + 150 else 1)

    def draw(self, dst, mouse):
        # Lewa strona to okładka komiksu.
        ink.rays(dst, 390, 420, (255, 196, 60), (255, 160, 48), 18, self.time * .05)
        ink.halftone(dst, (244, 118, 40), (0, 380, 780, 340), 16, 8)
        ink.blit_c(dst, ink.burst_sprite(236, 2, (RED, ORANGE, YELLOW, PAPER)), 390, 430)
        for x, color, face, ang, flip in ((190, BLUE, "r", 38, 1), (590, RED, "l", 142, -1)):
            y = 560 + math.sin(self.time * 3 + x) * 4
            big = ink.tank_body(color, face, 4)
            a = math.radians(ang)
            bx, by = x + 10 * flip, y - 58
            for w, c in ((19, INK), (12, color)):
                nx, ny = math.sin(a) * w, math.cos(a) * w
                q = 150 if c == INK else 144
                ex, ey = bx + math.cos(a) * q, by - math.sin(a) * q
                pygame.draw.polygon(dst, c, [(bx + nx, by + ny), (ex + nx, ey + ny), (ex - nx, ey - ny), (bx - nx, by - ny)])
            ink.blit_c(dst, big, x, y)
        hop = abs(math.sin(self.time * 4)) * 14
        ink.blit_c(dst, ink.weapon_icon("kura", WHITE, 92), 390, 600 - hop)
        title = pygame.transform.rotozoom(ink.text_sprite("ŻELAZNA", 104, WHITE, INK, 9), 4, 1)
        ink.blit_c(dst, title, 330, 108)
        title = pygame.transform.rotozoom(ink.text_sprite("KRESKA", 124, YELLOW, INK, 10), 4, 1)
        ink.blit_c(dst, title, 440, 226)
        ink.panel(dst, (30, 664, 400, 36), PAPER)
        ink.text(dst, "Komiksowa bitwa czołgów. 20 broni, 6 trybów!", 230, 682, 16, maxw=380)
        # Prawa strona: ustawienia jako kadry.
        pygame.draw.polygon(dst, INK, [(748, 0), (W, 0), (W, H), (724, H)])
        pygame.draw.polygon(dst, (52, 120, 200), [(757, 0), (W, 0), (W, H), (733, H)])
        ink.halftone(dst, (40, 98, 176), (760, 250, 520, 470), 15, 7)
        for i, (name, val, desc) in enumerate(self.rows()):
            r = self.rect(i)
            on = i == self.row
            hot = r.collidepoint(mouse)
            ink.panel(dst, r, YELLOW if on else (255, 236, 170) if hot else PAPER, 5, 4 if on else 3)
            ink.text(dst, name, r.x + 14, r.y + 26, 18, anchor="left")
            ink.text(dst, val, r.x + 305, r.y + 26, 24, maxw=260)
            ink.text(dst, desc, r.x + r.w / 2, r.y + 60, 14, maxw=440)
            for x, d in ((r.x + 160, -1), (r.right - 20, 1)):
                ink.poly(dst, [(x + 9 * d, r.y + 26), (x - 6 * d, r.y + 15), (x - 6 * d, r.y + 37)], RED, 1)
        super().draw(dst, mouse)


# ==================== POMOC ====================
class Help(Screen):
    KEYS = [("Strzałki w bok  lub  A D", "jazda (zużywa paliwo)"), ("Strzałki góra / dół  lub  W S", "kąt lufy"), ("PageUp / PageDown  lub  R F", "moc strzału"),
            ("Shift", "dokładniejsze celowanie"), ("Mysz: przytrzymaj na planszy", "lufa celuje w kursor, dalej = mocniej"),
            ("Q E  lub  kółko myszy", "zmiana broni"), ("Spacja  lub  Enter", "ognia!"),
            ("Esc", "menu pauzy"), ("M / F11", "dźwięk / pełny ekran")]
    TIPS = ["Zbieraj skrzynki: dają broń, zdrowie albo monety.", "Upadek z wysokości boli. Podkopuj wrogów!",
            "Za obrażenia dostajesz monety na zakupy.", "Po 12 kolejkach zaczyna się nagła śmierć."]

    def __init__(self, app):
        super().__init__(app)
        self.buttons = [Button((W / 2 - 110, 632, 220, 60), "Wracam", app.menu, RED, 26)]

    def event(self, e):
        super().event(e)
        if e.type == pygame.KEYDOWN and e.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE):
            self.app.menu()

    def draw(self, dst, mouse):
        ink.rays(dst, W / 2, 330, (108, 196, 236), (84, 176, 224), 18, self.time * .04)
        ink.text(dst, "JAK WALCZYĆ?", W / 2, 58, 56, YELLOW, INK, ow=6)
        ink.panel(dst, (70, 108, 1140, 362), PAPER, 7, 4)
        for i, (k, d) in enumerate(self.KEYS):
            y = 138 + i * 38
            ink.text(dst, k, 100, y, 20, RED, anchor="left")
            ink.text(dst, d, 560, y, 20, anchor="left")
        for i, s in enumerate(self.TIPS):
            r = (70 + (i % 2) * 580, 490 + (i // 2) * 64, 560, 48)
            ink.panel(dst, r, YELLOW, 5)
            ink.text(dst, s, r[0] + 280, r[1] + 24, 18, maxw=540)
        super().draw(dst, mouse)


# ==================== SKLEP ====================
class Shop(Screen):
    def __init__(self, app, match, tank, then):
        super().__init__(app)
        self.m, self.t, self.then = match, tank, then
        self.items = [w for w in ORDER if WEAPONS[w].price]
        self.buttons = [Button((980, 634, 270, 64), "Do walki!", then, RED, 28)]

    @staticmethod
    def rect(i):
        return pygame.Rect(30 + (i % 5) * 246, 104 + (i // 5) * 129, 232, 117)

    def event(self, e):
        super().event(e)
        if e.type == pygame.KEYDOWN and e.key in (pygame.K_RETURN, pygame.K_SPACE):
            self.then()
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for i, wid in enumerate(self.items):
                if self.rect(i).collidepoint(e.pos):
                    self.app.sound.play("coin" if self.m.buy(self.t, wid) else "click")

    def draw(self, dst, mouse):
        ink.rays(dst, 200, 40, (255, 178, 74), (255, 160, 56), 24)
        ink.halftone(dst, (240, 130, 44), (0, 300, W, 420), 16, 6)
        ink.text(dst, "SKLEP Z HUKIEM", 34, 54, 46, WHITE, INK, "left", 5)
        ink.panel(dst, (770, 24, 480, 58), PAPER)
        ink.text(dst, self.t.name, 790, 53, 22, self.t.color, anchor="left", maxw=230)
        ink.text(dst, "%d monet" % self.t.money, 1230, 53, 28, anchor="right")
        for i, wid in enumerate(self.items):
            w, r = WEAPONS[wid], self.rect(i)
            can = self.t.money >= w.price
            hot = can and r.collidepoint(mouse)
            ink.panel(dst, r, YELLOW if hot else PAPER if can else (214, 196, 166), 6 if hot else 4)
            dst.blit(ink.weapon_icon(wid, w.color, 48), (r.x + 8, r.y + 8))
            ink.text(dst, w.name, r.x + 64, r.y + 20, 17, anchor="left", maxw=160)
            ink.text(dst, "%d monet za %d" % (w.price, w.pack), r.x + 64, r.y + 43, 14, (30, 110, 40) if can else RED, anchor="left")
            for k, line in enumerate(ink.wrap(w.desc, 13, 214)[:2]):
                ink.text(dst, line, r.x + 10, r.y + 70 + k * 17, 13, anchor="left")
            n = self.t.ammo.get(wid, 0)
            if n:
                pygame.draw.circle(dst, INK, (r.right - 14, r.y + 14), 14)
                ink.text(dst, str(n), r.right - 14, r.y + 14, 15, YELLOW)
        ink.panel(dst, (30, 640, 920, 50), PAPER)
        ink.text(dst, "Kliknij kartę, żeby kupić. W kółku widać, ile już masz. Niewydane monety zostają.", 490, 665, 17, maxw=890)
        super().draw(dst, mouse)


# ==================== MECZ ====================
class Play(Screen):
    def __init__(self, app, match):
        super().__init__(app)
        self.m, self.view = match, MatchView(match)
        self.paused, self.aiming, self.side = False, False, 1
        self.pause_buttons = [Button((W / 2 - 150, 280, 300, 64), "Gramy dalej", self.toggle, GREEN, 26),
                              Button((W / 2 - 150, 364, 300, 64), "Od nowa", app.start_match, ORANGE, 26),
                              Button((W / 2 - 150, 448, 300, 64), "Menu główne", app.menu, RED, 26)]

    def toggle(self):
        self.paused = not self.paused

    def my_turn(self):
        m = self.m
        return m.active if m.phase == "aim" and m.active.human and m.active.alive and not self.paused else None

    def event(self, e):
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.toggle()
            return
        if self.paused:
            self.buttons = self.pause_buttons
            super().event(e)
            return
        if e.type == pygame.MOUSEBUTTONUP and e.button == 1:
            self.aiming = False
        t = self.my_turn()
        if not t:
            return
        if e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_SPACE, pygame.K_RETURN):
                self.m.fire(t)
            elif e.key == pygame.K_q:
                self.m.cycle_weapon(t, -1)
            elif e.key in (pygame.K_e, pygame.K_TAB):
                self.m.cycle_weapon(t, 1)
        elif e.type == pygame.MOUSEWHEEL and e.y:
            self.m.cycle_weapon(t, -1 if e.y > 0 else 1)
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            wid = weapon_at(e.pos)
            if wid:
                self.app.sound.play("click" if self.m.select(t, wid) else "pop")
            elif FIRE_BTN.collidepoint(e.pos):
                self.m.fire(t)
            elif e.pos[1] < FIELD_H:
                self.aiming = True

    def update(self, dt):
        super().update(dt)
        if self.paused:
            return
        t = self.my_turn()
        if t:
            k = pygame.key.get_pressed()
            slow = .22 if k[pygame.K_LSHIFT] or k[pygame.K_RSHIFT] else 1
            d = (k[pygame.K_RIGHT] or k[pygame.K_d]) - (k[pygame.K_LEFT] or k[pygame.K_a])
            if d:
                self.m.drive(t, d, dt)
            up = (k[pygame.K_UP] or k[pygame.K_w]) - (k[pygame.K_DOWN] or k[pygame.K_s])
            # Strzałka w górę podnosi lufę niezależnie od strony. Kierunek ustalamy
            # w chwili wciśnięcia, więc przytrzymana przechodzi przez pion.
            if not up:
                self.side = 1 if t.angle <= 90 else -1
            else:
                t.angle = max(0, min(180, t.angle + up * self.side * 55 * slow * dt))
            pw = (k[pygame.K_PAGEUP] or k[pygame.K_r]) - (k[pygame.K_PAGEDOWN] or k[pygame.K_f])
            if pw:
                t.power = max(8, min(100, t.power + pw * 42 * slow * dt))
            if self.aiming:
                mx, my = self.app.mouse()
                dx, dy = mx - t.x, (t.y - 28) - my
                a = math.degrees(math.atan2(dy, dx))
                t.angle = max(0, min(180, a if a >= -90 else 180))
                t.power = max(8, min(100, math.hypot(dx, dy) / 4.2))
        else:
            self.aiming = False
        self.m.update(dt)
        if self.m.phase == "over" and self.m.timer <= 0:
            self.app.round_done(self.m)

    def draw(self, dst, mouse):
        self.view.draw(dst, 0 if self.paused else 1 / FPS, mouse)
        if self.paused:
            veil = pygame.Surface((W, H))
            veil.fill(INK)
            veil.set_alpha(150)
            dst.blit(veil, (0, 0))
            ink.panel(dst, (W / 2 - 210, 170, 420, 380), PAPER, 8, 5)
            ink.text(dst, "PAUZA", W / 2, 226, 50, YELLOW, INK, ow=5)
            for b in self.pause_buttons:
                b.draw(dst, mouse)


# ==================== WYNIKI ====================
class Results(Screen):
    def __init__(self, app, match):
        super().__init__(app)
        self.m = match
        self.buttons = [Button((W / 2 - 290, 624, 270, 64), "Rewanż!", app.start_match, RED, 28),
                        Button((W / 2 + 20, 624, 270, 64), "Menu główne", app.menu, BLUE, 26)]

    def event(self, e):
        super().event(e)
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_RETURN:
                self.app.start_match()
            elif e.key == pygame.K_ESCAPE:
                self.app.menu()

    def draw(self, dst, mouse):
        m = self.m
        ink.rays(dst, W / 2, 300, (255, 206, 72), (255, 180, 56), 20, self.time * .08)
        if m.mode.id == "survival":
            title = "PRZETRWANE FALE: %d" % (m.wave - 1)
        elif m.winner_team is None:
            title = "REMIS!"
        else:
            win = [t for t in m.tanks if t.team == m.winner_team]
            title = "ZWYCIĘSTWO!" if any(t.human for t in win) and m.setup.humans == 1 else "WYGRYWA: " + " i ".join(t.name for t in win)
        ink.blit_c(dst, ink.burst_sprite(210, 4, (RED, ORANGE, YELLOW, PAPER)), W / 2, 130)
        ink.text(dst, title, W / 2, 116, 66, WHITE, INK, ow=7, maxw=1100)
        king = m.mode.id == "king"
        rows = [t for t in m.tanks if m.mode.id != "survival" or t.team == 0]
        rows.sort(key=lambda t: (t.score if king else t.wins, t.total_dmg), reverse=True)
        ink.panel(dst, (170, 214, 940, 100 + 70 * len(rows)), PAPER, 8, 4)
        cols = [("Punkty" if king else "Rundy", 640), ("Zniszczenia", 790), ("Obrażenia", 970)]
        for name, x in cols:
            ink.text(dst, name, x, 246, 18)
        for i, t in enumerate(rows):
            y = 304 + i * 70
            dst.blit(ink.tank_body(t.color, "r"), (200, y - 26))
            ink.text(dst, t.name, 290, y, 26, anchor="left", maxw=280)
            for v, (_, x) in zip((t.score if king else t.wins, t.kills, round(t.total_dmg)), cols):
                ink.text(dst, str(v), x, y, 28)
        super().draw(dst, mouse)


# ==================== APLIKACJA ====================
class App:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption(TITLE)
        try:
            self.window = pygame.display.set_mode((W, H), pygame.SCALED | pygame.RESIZABLE)
        except pygame.error:      # stary sterownik grafiki: zwykłe okno
            self.window = pygame.display.set_mode((W, H))
        pygame.display.set_icon(ink.weapon_icon("kura", WHITE, 32))
        self.clock = pygame.time.Clock()
        self.sound = Sound()
        self.setup = Setup()
        self.running = True
        self.screen = Menu(self)

    def go(self, screen):
        self.screen = screen

    def menu(self):
        self.go(Menu(self))

    def quit(self):
        self.running = False

    @staticmethod
    def mouse():
        return pygame.mouse.get_pos()

    def start_match(self):
        self.shopping(Match(self.setup, self.sound))

    def shopping(self, match, i=0):
        """Sklep po kolei dla każdej osoby, potem walka."""
        people = [t for t in match.tanks if t.human] if match.mode.shop else []
        if i < len(people):
            self.go(Shop(self, match, people[i], lambda: self.shopping(match, i + 1)))
        else:
            self.go(Play(self, match))

    def round_done(self, match):
        if match.final:
            self.go(Results(self, match))
        else:
            match.new_round()
            self.shopping(match)

    def handle(self, e):
        if e.type == pygame.QUIT:
            self.running = False
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_F11:
            pygame.display.toggle_fullscreen()
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_m:
            self.sound.on = not self.sound.on
        else:
            self.screen.event(e)

    def run(self):
        while self.running:
            dt = min(.05, self.clock.tick(FPS) / 1000)
            for e in pygame.event.get():
                self.handle(e)
            self.screen.update(dt)
            self.screen.draw(self.window, self.mouse())
            pygame.display.flip()
        pygame.quit()
