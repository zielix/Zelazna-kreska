"""Przebieg meczu: czołgi, pociski, tury, rundy i zasady trybów."""
import math
import random
from .config import *
from .weapons import WEAPONS, ORDER, starting_ammo
from .terrain import Terrain
from .ai import AI

HURT = ["Au!", "Mój lakier!", "Ej, uważaj!", "To bolało!", "Zemsta!", "Ledwo drasnęło!", "Oj, oj, oj!"]
MISS = ["Pudło!", "Ha, ha!", "Celuj lepiej!", "Wiatr zawiał?", "Nawet blisko nie było!"]
BOAST = ["I kto tu rządzi?", "Prosto w cel!", "Do warsztatu z tobą!", "Smacznego!", "Ładny strzał, co?"]
KING_GOAL = 6
SUDDEN_ROUNDS = 12            # po tylu pełnych kolejkach zaczyna się nagła śmierć


class Tank:
    def __init__(self, name, color, team, human):
        self.name, self.color, self.team, self.human = name, color, team, human
        self.max_hp = MAX_HP
        self.ammo, self.money = {}, 300
        self.wins = self.kills = self.score = 0
        self.total_dmg = 0.0
        self.x = self.y = 0.0
        self.weapon = "pocisk"
        self.reset()

    def reset(self):
        self.hp, self.shield, self.fuel = float(self.max_hp), 0.0, MAX_FUEL
        self.angle, self.power = 60.0, 60.0
        self.vy, self.fall_from = 0.0, None
        self.jammed = False
        self.ai_focus = 1.0
        self.acc, self.acc_t, self.hurt_t = 0.0, 0.0, 0.0
        self.say, self.say_t = "", 0.0
        self.last_hit = None

    @property
    def alive(self):
        return self.hp > 0

    def muzzle(self, angle=None):
        a = math.radians(self.angle if angle is None else angle)
        return self.x + math.cos(a) * 34, self.y - 28 - math.sin(a) * 34

    def speak(self, s, t=1.9):
        self.say, self.say_t = s, t


class Fx:
    """Krótkotrwały efekt graficzny."""
    def __init__(self, kind, x, y, life, **kw):
        self.kind, self.x, self.y, self.life, self.t = kind, x, y, life, 0.0
        self.vx = self.vy = self.g = 0.0
        self.__dict__.update(kw)

    def update(self, dt):
        self.t += dt
        self.vy += self.g * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        return self.t < self.life


class Shot:
    def __init__(self, x, y, vx, vy, weapon, owner, kind=None):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.w, self.owner, self.kind = weapon, owner, kind or weapon.kind
        self.state, self.t, self.n = "fly", 0.0, 3
        self.left, self.still = 150.0, 0.0
        self.trail, self.dead = [], False


class Prop:
    """Skrzynka, mina, samolot, czarna dziura albo płomień."""
    def __init__(self, kind, x, y, **kw):
        self.kind, self.x, self.y, self.t = kind, x, y, 0.0
        self.landed, self.dead = False, False
        self.__dict__.update(kw)


class Match:
    def __init__(self, setup, sound=None, rng=None):
        self.setup = setup
        self.mode, self.level = MODES[setup.mode], LEVELS[setup.level]
        self.play = sound.play if sound else (lambda name: None)
        self.rng = rng or random.Random()
        self.round, self.wave = 0, 0
        self.rounds = 1 if self.mode.id in ("king", "survival") else setup.rounds
        self.final = False
        self.winner_team = None
        self.tanks = []
        self._make_tanks()
        self.new_round()

    # ================= przygotowanie =================
    def _make_tanks(self):
        names = self.rng.sample(BOT_NAMES, len(BOT_NAMES))
        humans = self.setup.humans
        count = max(1, humans) if self.mode.id == "survival" else self.mode.tanks
        for i in range(count):
            human = i < humans
            if self.mode.id == "teams":
                team = 0 if i < 2 else 1
            elif self.mode.id == "survival":
                team = 0
            else:
                team = i
            name = ("Gracz %d" % (i + 1) if humans == 2 else "Ty") if human else names.pop()
            color = (BLUE, CYAN, RED, ORANGE)[i] if self.mode.id == "teams" else TANK_COLORS[i]
            t = Tank(name, color, team, human)
            t.ammo = starting_ammo(full=not self.mode.shop)
            self.tanks.append(t)
        self.bot_pool = names

    def _spawn_wave(self):
        self.tanks = [t for t in self.tanks if t.team == 0]
        n = min(4, 1 + self.wave // 2)
        for i in range(n):
            t = Tank(self.rng.choice(BOT_NAMES), TANK_COLORS[2 + (i + self.wave) % 5], 1, False)
            t.max_hp = min(130, 45 + self.wave * 10)
            t.ammo = starting_ammo()
            for wid in self.rng.sample(ORDER[1:], min(8, self.wave)):
                t.ammo[wid] += 1
            t.reset()
            self.tanks.append(t)

    def new_round(self):
        self.round += 1
        theme = THEMES[self.setup.theme] if self.setup.theme >= 0 else self.rng.choice(THEMES)
        self.theme = theme
        self.gravity = GRAVITY * theme.gravity
        self.terrain = Terrain(theme, self.rng)
        self.shots, self.fx, self.props = [], [], []
        self.shake = self.flash = 0.0
        self.zone_x, self.zone_w = W / 2, 190
        if self.mode.id == "survival":
            self.wave += 1
            keep = {t: t.hp for t in self.tanks if t.team == 0}
            self._spawn_wave()
        for t in self.tanks:
            t.reset()
            if not self.mode.shop:
                t.ammo = starting_ammo(full=True)
            if not t.human and self.mode.shop:
                self._bot_shopping(t)
        if self.mode.id == "survival" and self.wave > 1:
            for t, hp in keep.items():
                t.hp = min(t.max_hp, max(0, hp) + 40)
        self._place_tanks()
        self.order = self.tanks[:]
        self.rng.shuffle(self.order)
        self.turn_no, self.idx = 0, -1
        self.active, self.ai = None, None
        self.wind = 0.0
        self.phase, self.timer = "intro", 1.7
        self.settle = 0.0
        self.round_winner = None
        self.turn_left = self.mode.turn_time
        self.caption = ""
        self.fired_dmg = 0.0

    def _place_tanks(self):
        n = len(self.tanks)
        slots = [90 + (W - 180) * (i + .5) / n + self.rng.uniform(-.28, .28) * (W - 180) / n for i in range(n)]
        self.rng.shuffle(slots)
        for t, x in zip(self.tanks, slots):
            self._put(t, x)
        self.terrain.redraw()

    def _put(self, t, x):
        x = max(40, min(W - 40, x))
        lo, hi = int(x - 24), int(x + 25)
        avg = sum(self.terrain.h[lo:hi]) / (hi - lo)
        for i in range(lo, hi):
            self.terrain.h[i] = avg
        t.x, t.y = x, avg
        t.angle = 60.0 if x < W / 2 else 120.0

    def _bot_shopping(self, t):
        for _ in range(4):
            can = [w for w in WEAPONS.values() if 0 < w.price <= t.money and w.kind not in ("dirt", "teleport", "mine")]
            if not can or self.rng.random() > .35 + .6 * self.level.smart:
                break
            self.buy(t, self.rng.choice(can).id)

    def buy(self, t, wid):
        w = WEAPONS[wid]
        if w.price <= 0 or t.money < w.price:
            return False
        t.money -= w.price
        t.ammo[wid] += w.pack
        return True

    # ================= pomocnicze =================
    @property
    def crates(self):
        return [p for p in self.props if p.kind == "crate"]

    def alive(self):
        return [t for t in self.tanks if t.alive]

    def in_zone(self, t):
        return abs(t.x - self.zone_x) < self.zone_w / 2

    def nearest_enemy(self, team, x, y):
        foes = [t for t in self.alive() if t.team != team]
        return min(foes, key=lambda t: math.hypot(t.x - x, t.y - y)) if foes else None

    def select(self, t, wid):
        if t.ammo.get(wid, 0) != 0 and not (t.jammed and wid != "pocisk"):
            t.weapon = wid
            return True
        return False

    def cycle_weapon(self, t, d):
        i = ORDER.index(t.weapon)
        for k in range(1, len(ORDER) + 1):
            if self.select(t, ORDER[(i + d * k) % len(ORDER)]):
                return

    def drive(self, t, d, dt):
        """Jazda; zwraca False, gdy czołg nie może dalej jechać."""
        if t.fuel <= 0 or t.jammed or not t.alive or t.fall_from is not None:
            return False
        step = 58 * dt
        nx = t.x + d * step
        if not 26 < nx < W - 26:
            return False
        if self.terrain.height(nx) - self.terrain.height(nx + d * 8) > 17:
            return False          # za stromo
        if any(o is not t and abs(o.x - nx) < 42 and abs(o.x - nx) < abs(o.x - t.x) and abs(o.y - t.y) < 40
               for o in self.alive()):
            return False
        t.x = nx
        t.fuel = max(0, t.fuel - step)
        h = self.terrain.height(nx)
        if h - t.y < 9:
            t.y = h
        return True

    # ================= tury =================
    def _begin_turn(self):
        for _ in range(len(self.order)):
            self.idx = (self.idx + 1) % len(self.order)
            t = self.order[self.idx]
            if not t.alive and self.mode.id == "king":
                t.reset()
                self._put(t, self.rng.uniform(60, W - 60))
                self.terrain.redraw()
                self.fx.append(Fx("ring", t.x, t.y - 14, .5, r=60, color=WHITE))
            if t.alive:
                break
        self.turn_no += 1
        self.active = t
        t.fuel = 0 if t.jammed else MAX_FUEL
        if t.ammo.get(t.weapon, 0) == 0 or t.jammed:
            t.weapon = "pocisk"
        if self.setup.wind:
            lim = 52 * self.theme.wind
            self.wind = max(-lim, min(lim, self.wind + self.rng.uniform(-24, 24) * self.theme.wind)) \
                if self.turn_no > 1 else self.rng.uniform(-lim, lim) * .7
        if self.turn_no > 1 and self.rng.random() < .3 and len(self.crates) < 3:
            self.props.append(Prop("crate", self.rng.uniform(80, W - 80), -30.0))
        self.ai = None if t.human else AI(self, t)
        self.turn_left = self.mode.turn_time
        self.phase, self.settle, self.fired_dmg = "aim", 0.0, 0.0
        self.caption = "Tura: %s" % t.name
        if self.sudden() and self.mode.id != "king":
            self.caption = "NAGŁA ŚMIERĆ! Wszyscy tracą zdrowie"
            for o in self.alive():
                self.damage(o, 7, None)

    def sudden(self):
        return self.turn_no > SUDDEN_ROUNDS * len(self.order)

    def _end_turn(self):
        t = self.active
        t.jammed = False
        if self.mode.id == "king" and t.alive and self.in_zone(t):
            t.score += 1
            self.play("coin")
            self.fx.append(Fx("word", t.x, t.y - 70, 1.3, text="+1 PUNKT", size=26, color=YELLOW))
        foes_hit = self.fired_dmg > 0
        if foes_hit and t.alive and self.rng.random() < .5:
            t.speak(self.rng.choice(BOAST))
        elif not foes_hit and WEAPONS[t.weapon].dmg and self.rng.random() < .45:
            foe = self.nearest_enemy(t.team, t.x, t.y)
            if foe:
                foe.speak(self.rng.choice(MISS))
        if not self._check_end():
            self._begin_turn()

    def _check_end(self):
        teams = {t.team for t in self.alive()}
        done, win = False, None
        if self.mode.id == "king":
            best = max(self.tanks, key=lambda t: t.score)
            if best.score >= KING_GOAL or self.turn_no >= 150:
                done, win = True, best.team
        elif len(teams) <= 1:
            done, win = True, (teams.pop() if teams else None)
        if not done:
            return False
        self.round_winner = win
        self.phase, self.timer = "over", 3.0
        for t in self.tanks:
            t.money += 150 + (150 if t.team == win else 0)
            if t.team == win:
                t.wins += 1
        if self.mode.id == "survival":
            self.final = win != 0
        else:
            left = self.rounds - self.round
            wins = sorted({t.team: t.wins for t in self.tanks}.values(), reverse=True)
            # Koniec, gdy nikt już nie dogoni prowadzącego.
            self.final = left <= 0 or wins[0] > wins[1] + left
        if self.final:
            top = max(t.wins for t in self.tanks)
            lead = {t.team for t in self.tanks if t.wins == top}
            self.winner_team = win if self.mode.id in ("survival", "king") else lead.pop() if len(lead) == 1 else None
        self.play("win")
        return True

    # ================= strzał =================
    def fire(self, t):
        if self.phase != "aim" or t is not self.active or not t.alive:
            return
        if t.ammo.get(t.weapon, 0) == 0:
            t.weapon = "pocisk"
        w = WEAPONS[t.weapon]
        if t.ammo[w.id] > 0:
            t.ammo[w.id] -= 1
        self.phase, self.settle = "fly", 0.0
        x, y = t.muzzle()
        if w.kind == "shield":
            t.shield = 45
            self.play("zap")
            self.fx += [Fx("ring", t.x, t.y - 18, .6, r=55, color=BLUE), self._word(t.x, t.y - 80, w.word, w.color)]
            return
        if w.kind == "repair":
            t.hp = min(t.max_hp, t.hp + 35)
            self.play("coin")
            self.fx += [Fx("ring", t.x, t.y - 18, .6, r=55, color=GREEN), self._word(t.x, t.y - 80, w.word, w.color)]
            return
        if w.kind == "laser":
            self._laser(t, w, x, y)
            return
        self.play("shot")
        self.shake = max(self.shake, 4)
        self.fx.append(Fx("muzzle", x, y, .16, r=22))
        for off in ((-5, 0, 5) if w.kind == "triple" else (0,)):
            a, v = math.radians(t.angle + off), t.power * POWER_K
            self.shots.append(Shot(x, y, math.cos(a) * v, -math.sin(a) * v, w, t))

    def _laser(self, t, w, x, y):
        a = math.radians(t.angle)
        dx, dy = math.cos(a), -math.sin(a)
        self.play("laser")
        self.shake = 8
        self.fx.append(Fx("beam", x, y, .55, dx=dx, dy=dy, color=w.color))
        self.fx.append(self._word(x + dx * 150, max(90, y + dy * 150 - 30), w.word, w.color))
        for o in self.alive():
            if o is t:
                continue
            ox, oy = o.x - x, o.y - 16 - y
            along, side = ox * dx + oy * dy, abs(ox * dy - oy * dx)
            if along > 0 and side < 21:
                self.damage(o, w.dmg, t)
                self.fx.append(Fx("burst", o.x, o.y - 16, .35, r=30))

    def _word(self, x, y, s, color=YELLOW, size=36):
        return Fx("word", max(110, min(W - 110, x)), max(80, y), 1.15, text=s, size=size, color=color, vy=-18,
                  tilt=self.rng.uniform(-14, 14))

    def explode(self, x, y, r, dmg, owner, word="BUM!"):
        self.terrain.carve(x, y, r * .92)
        self.play("big" if r > 100 else "boom")
        self.shake = max(self.shake, min(26, r * .2))
        if r > 100:
            self.flash = .35
        self.fx.append(Fx("burst", x, y, .5 if r < 100 else .9, r=r * 1.12, seed=self.rng.randrange(5)))
        for _ in range(int(5 + r / 9)):
            a, v = self.rng.uniform(math.pi, 2 * math.pi), self.rng.uniform(60, 260)
            self.fx.append(Fx("chunk", x, y, self.rng.uniform(.5, 1), vx=math.cos(a) * v, vy=math.sin(a) * v, g=420,
                              r=self.rng.randrange(3, 7), color=self.theme.ground))
        for _ in range(4):
            self.fx.append(Fx("puff", x + self.rng.uniform(-r, r) * .6, y + self.rng.uniform(-r, r) * .4,
                              self.rng.uniform(.6, 1.1), vy=-30, r=r * .4 + 5, color=(222, 216, 226), seed=self.rng.randrange(5)))
        if word:
            self.fx.append(self._word(x, y - r - 14, word, size=int(28 + min(40, r * .3))))
        for t in self.alive():
            d = max(0, math.hypot(t.x - x, t.y - 14 - y) - 15)
            if d < r:
                self.damage(t, dmg * (1 - .65 * d / r), owner)
        for p in self.props:
            if p.kind in ("crate", "mine") and not p.dead and math.hypot(p.x - x, p.y - 8 - y) < r:
                p.dead = True
                if p.kind == "mine":
                    self.explode(p.x, p.y, 48, 48, p.owner)

    def damage(self, t, amount, owner):
        if amount <= 0 or not t.alive:
            return
        if owner is None:
            owner = t.last_hit
        else:
            t.last_hit = owner
        full = min(amount, t.shield + t.hp)
        soak = min(t.shield, amount)
        t.shield -= soak
        t.hp -= amount - soak
        t.acc += amount
        t.acc_t, t.hurt_t = .35, .7
        if owner and owner.team != t.team:
            owner.money += int(full * 4)
            owner.total_dmg += full
            if owner is self.active:
                self.fired_dmg += full
        if t.hp < .5:
            t.hp = 0
            if owner and owner.team != t.team:
                owner.kills += 1
                owner.money += 100
                if self.mode.id == "king":
                    owner.score += 1
            self.explode(t.x, t.y - 10, 46, 18, owner, "KRACH!")
            for i in range(7):
                self.fx.append(Fx("scrap", t.x, t.y - 14, 1.5, vx=self.rng.uniform(-200, 200), vy=self.rng.uniform(-380, -160),
                                  g=520, r=self.rng.randrange(5, 11), color=t.color, spin=self.rng.uniform(-9, 9)))
        elif self.rng.random() < .4 and amount > 8:
            t.speak(self.rng.choice(HURT))

    # ================= pętla =================
    def update(self, dt):
        self.shake = max(0, self.shake - 34 * dt)
        self.flash = max(0, self.flash - dt)
        self.fx = [f for f in self.fx if f.update(dt)]
        for t in self.tanks:
            self._update_tank(t, dt)
        for p in self.props[:]:
            self._update_prop(p, dt)
        self.props = [p for p in self.props if not p.dead]
        sdt = dt * SIM_SPEED / 4
        for _ in range(4):
            for s in self.shots[:]:
                if not s.dead:
                    self._update_shot(s, sdt)
        self.shots = [s for s in self.shots if not s.dead]

        if self.phase == "intro":
            self.timer -= dt
            if self.timer <= 0:
                self._begin_turn()
        elif self.phase == "aim":
            if not self.active.alive:
                self.phase = "fly"
            elif self.ai:
                self.ai.update(dt)
            else:
                self.turn_left -= dt
                if self.turn_left <= 0:
                    self.fire(self.active)
        elif self.phase == "fly":
            busy = self.shots or any(p.kind in ("plane", "hole", "flame") for p in self.props) \
                or any(t.alive and t.fall_from is not None for t in self.tanks) \
                or any(f.kind in ("burst", "beam", "ring") for f in self.fx)
            self.settle = 0 if busy else self.settle + dt
            if self.settle > .7:
                self._end_turn()
        elif self.phase == "over":
            self.timer -= dt

    def _update_tank(self, t, dt):
        t.hurt_t = max(0, t.hurt_t - dt)
        t.say_t = max(0, t.say_t - dt)
        if t.acc > 0:
            t.acc_t -= dt
            if t.acc_t <= 0:
                self.fx.append(Fx("word", t.x, t.y - 62, 1.2, text="-%d" % max(1, round(t.acc)), size=27, color=RED, vy=-26))
                t.acc = 0
        if not t.alive:
            return
        h = self.terrain.height(t.x)
        if t.y > h:
            t.y = h
        if t.y < h - 1:
            if t.fall_from is None:
                t.fall_from, t.vy = t.y, 0.0
            t.vy += 620 * dt
            t.y = min(h, t.y + t.vy * dt)
        if t.fall_from is not None and t.y >= h - 1:
            drop = t.y - t.fall_from
            t.fall_from, t.y = None, h
            if drop > 30:
                self.fx.append(Fx("puff", t.x, t.y, .6, r=20, color=self.theme.top, seed=2))
                self.damage(t, min(30, (drop - 25) * .22), None)

    def _update_prop(self, p, dt):
        if p.dead:
            return
        p.t += dt
        h = self.terrain.height(p.x)
        if p.kind == "crate":
            p.landed = p.y >= h - 1
            p.y = min(h, p.y + (85 if p.y < h - 1 else 0) * dt)
            if p.landed:
                p.y = h
                for t in self.alive():
                    if abs(t.x - p.x) < 34 and abs(t.y - p.y) < 40:
                        self._open_crate(p, t)
                        break
        elif p.kind == "mine":
            p.y = h
            if p.t > 1.2 and p.armed_turn != self.turn_no:
                for t in self.alive():
                    if abs(t.x - p.x) < 27 and abs(t.y - p.y) < 30:
                        p.dead = True
                        self.explode(p.x, p.y - 6, 48, 48, p.owner, "KLIK... BUM!")
                        break
        elif p.kind == "plane":
            p.x += 520 * dt
            while p.bombs and p.x > p.bombs[0]:
                x = p.bombs.pop(0)
                if 0 <= x < W:
                    self.shots.append(Shot(x, p.y + 14, 60, 0, p.w, p.owner, "bomblet"))
            if p.x > W + 120:
                p.dead = True
        elif p.kind == "flame":
            if p.y < h - 2:
                p.vy += 420 * dt
                p.y = min(h, p.y + p.vy * dt)
                p.x += p.vx * dt
            else:
                p.y = h
                p.x += math.sin(self.terrain.slope(p.x)) * 95 * dt
            if not 0 <= p.x < W or p.t > p.life:
                p.dead = True
                return
            for t in self.alive():
                if abs(t.x - p.x) < 24 and abs(t.y - p.y) < 30 and getattr(t, "burn_tick", -1) != self._tick():
                    t.burn_tick = self._tick()
                    self.damage(t, 3.4, p.owner)
        elif p.kind == "hole":
            for t in self.alive():
                d = p.x - t.x
                if abs(d) < 170 and abs(t.y - p.y) < 190:
                    t.x = max(26, min(W - 26, t.x + math.copysign(min(abs(d), 62 * dt), d)))
                    if t.fall_from is None:
                        t.y = self.terrain.height(t.x)
            if self.rng.random() < dt * 40:
                a = self.rng.uniform(0, 6.28)
                self.fx.append(Fx("chunk", p.x + math.cos(a) * 110, p.y + math.sin(a) * 110, .45,
                                  vx=-math.cos(a) * 230, vy=-math.sin(a) * 230, r=5, color=self.theme.ground))
            if p.t > 1.9:
                p.dead = True
                self.explode(p.x, p.y, p.w.radius, p.w.dmg, p.owner, p.w.word)

    def _tick(self):
        """Zegar ognia: płomienie ranią najwyżej 4 razy na sekundę, ile by ich nie było."""
        return int(max((p.t for p in self.props if p.kind == "flame"), default=0) * 4)

    def _open_crate(self, p, t):
        p.dead = True
        self.play("coin")
        roll = self.rng.random()
        if roll < .55:
            w = WEAPONS[self.rng.choice(ORDER[1:])]
            t.ammo[w.id] += w.pack
            s = "+%d %s" % (w.pack, w.name)
        elif roll < .8 or not self.mode.shop:
            t.hp = min(t.max_hp, t.hp + 25)
            s = "+25 zdrowia"
        else:
            t.money += 150
            s = "+150 monet"
        self.fx.append(Fx("word", max(120, min(W - 120, p.x)), p.y - 75, 1.6, text=s, size=25, color=GREEN, vy=-20))

    # ================= pociski =================
    def _update_shot(self, s, dt):
        s.t += dt
        if s.t > 14:
            s.dead = True
            return
        ter = self.terrain
        if s.state == "fly":
            ax, ay = self.wind, self.gravity
            if s.kind == "homing" and s.vy > 0:
                foe = self.nearest_enemy(s.owner.team, s.x, s.y)
                if foe and math.hypot(foe.x - s.x, foe.y - s.y) < 340 and self._sees(s, foe):
                    ax = ay = 0
                    want = math.atan2(foe.y - 14 - s.y, foe.x - s.x)
                    cur = math.atan2(s.vy, s.vx)
                    diff = (want - cur + math.pi) % (2 * math.pi) - math.pi
                    cur += max(-6 * dt, min(6 * dt, diff))
                    v = max(300, math.hypot(s.vx, s.vy))
                    s.vx, s.vy = math.cos(cur) * v, math.sin(cur) * v
            s.x += s.vx * dt + .5 * ax * dt * dt
            s.y += s.vy * dt + .5 * ay * dt * dt
            s.vx += ax * dt
            s.vy += ay * dt
            if not s.trail or math.hypot(s.x - s.trail[-1][0], s.y - s.trail[-1][1]) > 13:
                s.trail = s.trail[-16:] + [(s.x, s.y)]
            if s.kind == "cluster" and s.vy > 0 and ter.height(s.x) - s.y < 150:
                s.dead = True
                self.play("pop")
                self.fx.append(Fx("burst", s.x, s.y, .25, r=20))
                for i in range(6):
                    self.shots.append(Shot(s.x, s.y, s.vx * .85 + (i - 2.5) * 34, s.vy * .7 - 40, s.w, s.owner, "bomblet"))
                return
            if s.x < -300 or s.x > W + 300 or s.y > FIELD_H + 40:
                s.dead = True
                return
            hit = self._touching(s)
            if hit or (0 <= s.x < W and s.y >= ter.height(s.x)):
                self._impact(s, hit)
        elif s.state == "roll":
            s.vx += math.sin(ter.slope(s.x)) * 520 * dt
            s.vx *= 1 - .35 * dt
            s.x += s.vx * dt
            s.y = ter.height(s.x)
            s.still = s.still + dt if abs(s.vx) < 14 else 0
            if self._touching(s) or s.still > .35 or s.t > 9 or not 4 < s.x < W - 4:
                self._boom(s)
        elif s.state == "walk":
            foe = self.nearest_enemy(s.owner.team, s.x, s.y)
            if foe:
                s.vx = math.copysign(135, foe.x - s.x)
            s.x += s.vx * dt
            s.y = ter.height(s.x)
            s.still += dt
            if (foe and abs(foe.x - s.x) < 20 and abs(foe.y - s.y) < 40) or s.still > 5 or not 4 < s.x < W - 4:
                self._boom(s)
        elif s.state == "dig":
            v = math.hypot(s.vx, s.vy) or 1
            s.x += s.vx / v * 260 * dt
            s.y += s.vy / v * 260 * dt
            s.left -= 260 * dt
            if self.rng.random() < .1:
                self.fx.append(Fx("chunk", s.x, ter.height(s.x), .5, vx=self.rng.uniform(-80, 80), vy=-150, g=420, r=4, color=self.theme.ground2))
            under = s.y > ter.height(s.x) - 2
            if self._touching(s) or s.left <= 0 or s.y > FIELD_H - 12 or not 0 < s.x < W or (s.left < 130 and not under):
                self._boom(s)

    def _sees(self, s, foe):
        """Czy między pociskiem a celem nie ma ziemi."""
        return all(s.y + (foe.y - 16 - s.y) * i / 8 < self.terrain.height(s.x + (foe.x - s.x) * i / 8) - 4
                   for i in range(1, 8))

    def _touching(self, s):
        for t in self.alive():
            if t is s.owner and s.t < .35:
                continue
            if math.hypot(s.x - t.x, s.y - (t.y - 16)) < 23:
                return t
        return None

    def _boom(self, s, word=None):
        s.dead = True
        self.explode(s.x, s.y, s.w.radius, s.w.dmg, s.owner, s.w.word if word is None else word)

    def _impact(self, s, hit):
        k, w = s.kind, s.w
        if k in ("shell", "triple", "homing"):
            self._boom(s, "PUDŁO!" if k == "homing" and not hit else None)
        elif k in ("bomblet", "cluster"):
            self._boom(s, w.word if self.rng.random() < .35 else "")
        elif k == "bounce":
            self.explode(s.x, s.y, w.radius, w.dmg, s.owner, w.word)
            s.n -= 1
            if s.n <= 0 or hit:
                s.dead = True
                return
            a = self.terrain.slope(s.x)
            nx, ny = math.sin(a), -math.cos(a)          # normalna do gruntu
            dot = s.vx * nx + s.vy * ny
            s.vx, s.vy = (s.vx - 2 * dot * nx) * .72, (s.vy - 2 * dot * ny) * .72
            s.vy = min(s.vy, -130)
            s.y = self.terrain.height(s.x) - 5
        elif k in ("roller", "chicken") and not hit:
            s.state, s.y, s.t = ("roll" if k == "roller" else "walk"), self.terrain.height(s.x), max(s.t, .4)
            s.vx *= .5
            s.trail = []
            if k == "chicken":
                self.play("cluck")
                self.fx.append(self._word(s.x, s.y - 60, "KO KO KO!", WHITE, 28))
        elif k == "drill" and not hit:
            s.state, s.trail = "dig", []
            self.play("zap")
        elif k == "napalm":
            self.explode(s.x, s.y, w.radius, w.dmg, s.owner, w.word)
            s.dead = True
            for i in range(16):
                self.props.append(Prop("flame", s.x + (i - 7.5) * 4, s.y - 26, vx=(i - 7.5) * 13, vy=self.rng.uniform(-130, -20),
                                       life=self.rng.uniform(1.9, 2.9), owner=s.owner))
        elif k == "airstrike":
            s.dead = True
            self.play("warp")
            self.fx.append(self._word(s.x, s.y - 60, w.word, w.color, 40))
            y = max(56, min(t.y for t in self.tanks) - 260)
            fall = math.sqrt(2 * max(10, s.y - y) / self.gravity)
            drift = 60 * fall + .5 * self.wind * fall * fall
            self.props.append(Prop("plane", -140.0, y, w=w, owner=s.owner, bombs=[s.x - drift + (i - 2.5) * 36 for i in range(6)]))
        elif k == "dirt":
            s.dead = True
            self.terrain.pile(s.x, w.radius)
            self.play("pop")
            self.fx.append(self._word(s.x, s.y - 90, w.word, w.color))
        elif k == "teleport":
            s.dead = True
            t = s.owner
            self.play("warp")
            x = max(34, min(W - 34, s.x))
            for px, py in ((t.x, t.y), (x, s.y)):
                self.fx.append(Fx("ring", px, py - 16, .5, r=52, color=w.color))
            self.fx.append(self._word(x, s.y - 80, w.word, w.color))
            for o in self.alive():
                if o is not t and abs(o.x - x) < 44:
                    x = o.x + (46 if x >= o.x else -46)
            t.x = max(34, min(W - 34, x))
            t.y, t.fall_from = self.terrain.height(t.x), None
        elif k == "mine" and not hit:
            s.dead = True
            self.play("click")
            self.props.append(Prop("mine", s.x, s.y, owner=s.owner, armed_turn=self.turn_no))
        elif k == "blackhole":
            s.dead = True
            self.play("warp")
            self.props.append(Prop("hole", s.x, s.y - 12, w=w, owner=s.owner))
        elif k == "emp":
            s.dead = True
            self.play("zap")
            self.shake = 8
            self.fx += [Fx("ring", s.x, s.y, .7, r=w.radius, color=w.color), self._word(s.x, s.y - 70, w.word, w.color)]
            for t in self.alive():
                if math.hypot(t.x - s.x, t.y - 14 - s.y) < w.radius + 15:
                    t.shield = 0
                    t.jammed = True
                    self.damage(t, w.dmg, s.owner)
        else:
            self._boom(s)
