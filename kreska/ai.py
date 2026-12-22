"""Komputerowy przeciwnik.

Tor lotu przy stałym wietrze i grawitacji to parabola, więc dla każdego kąta
moc potrzebną do trafienia liczymy wprost, a potem sprawdzamy, czy po drodze
nie stoi góra. Poziom trudności dodaje błąd celowania i ogranicza spryt.
"""
import math
import random
from .config import *
from .weapons import WEAPONS

CLOSE_RISK = {"atom": 190, "dziura": 175, "emp": 120, "ciezki": 80, "napalm": 110,
              "kaseta": 120, "nalot": 170, "kura": 75, "rolka": 75}


def solve_power(sx, sy, tx, ty, angle, g, wind):
    """Moc potrzebna, by pocisk z (sx, sy) pod kątem `angle` trafił w (tx, ty)."""
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    if abs(c) < .03:
        return None
    dx, dy = tx - sx, sy - ty
    den = .5 * (g + wind * s / c)
    if den <= 1:
        return None
    t2 = (dx * s / c - dy) / den
    if t2 <= .01:
        return None
    t = math.sqrt(t2)
    v = (dx - .5 * wind * t2) / (c * t)
    p = v / POWER_K
    return (p, t) if 8 <= p <= 100 else None


class AI:
    def __init__(self, match, tank):
        self.m, self.tank = match, tank
        self.lv = match.level
        self.stage, self.timer = "think", random.uniform(.5, .9)
        self.goal_x = None
        self.goal = None

    # ---- pętla tury ----
    def update(self, dt):
        self.timer -= dt
        if self.timer > 0:
            return
        t, m = self.tank, self.m
        if self.stage == "think":
            self.goal_x = self._where_to_go()
            self.stage = "move"
        elif self.stage == "move":
            if self.goal_x is None or abs(self.goal_x - t.x) < 4 or not m.drive(t, 1 if self.goal_x > t.x else -1, dt):
                self.goal = self._plan()
                m.select(t, self.goal[0])
                self.stage, self.timer = "aim", .25
        elif self.stage == "aim":
            _, a, p = self.goal
            da, dp = a - t.angle, p - t.power
            t.angle += max(-75 * dt, min(75 * dt, da))
            t.power += max(-60 * dt, min(60 * dt, dp))
            if abs(da) < .05 and abs(dp) < .05:
                self.stage, self.timer = "fire", .25
        elif self.stage == "fire":
            self.stage = "done"
            m.fire(t)

    # ---- ruch ----
    def _where_to_go(self):
        t, m = self.tank, self.m
        if m.mode.id == "king" and not m.in_zone(t):
            return m.zone_x + random.uniform(-50, 50)
        crates = [c for c in m.crates if abs(c.x - t.x) < t.fuel and c.landed]
        if crates and random.random() < .4 + .6 * self.lv.smart:
            return min(crates, key=lambda c: abs(c.x - t.x)).x
        if m.mode.id == "king":
            return None
        if random.random() < .3:
            return max(40, min(W - 40, t.x + random.uniform(-60, 60)))
        return None

    # ---- planowanie strzału ----
    def _shots(self, target):
        """Wszystkie kąty, z których da się czysto trafić w cel."""
        t, m = self.tank, self.m
        wind = m.wind * self.lv.wind_sense
        out = []
        for angle in range(12, 169, 3):
            sx, sy = t.muzzle(angle)
            r = solve_power(sx, sy, target.x, target.y - 10, angle, m.gravity, wind)
            if not r:
                continue
            p, tm = r
            vx = p * POWER_K * math.cos(math.radians(angle))
            vy = -p * POWER_K * math.sin(math.radians(angle))
            n, clear = 40, True
            for i in range(1, n):
                k = tm * i / n
                x, y = sx + vx * k + .5 * wind * k * k, sy + vy * k + .5 * m.gravity * k * k
                if math.hypot(x - target.x, y - target.y + 10) < 24:
                    break
                if y > m.terrain.height(x) - 2:
                    clear = False
                    break
                if any(a is not t and a.team == t.team and math.hypot(x - a.x, y - a.y + 12) < 26
                       for a in m.alive()):
                    clear = False
                    break
            if clear:
                out.append((angle, p, tm))
        return out

    def _plan(self):
        t, m, lv = self.tank, self.m, self.lv
        smart = random.random() < lv.smart
        if smart and not t.jammed:
            if t.hp < 55 and t.ammo["naprawa"] and random.random() < .7:
                return "naprawa", t.angle, t.power
            if t.shield <= 0 and t.hp < 75 and t.ammo["tarcza"] and random.random() < .4:
                return "tarcza", t.angle, t.power
        enemies = [e for e in m.alive() if e.team != t.team]
        if not enemies:
            return "pocisk", t.angle, t.power
        options = []
        for e in enemies:
            shots = self._shots(e)
            if shots:
                options.append((e, shots))
        if options:
            if smart:
                target, shots = min(options, key=lambda o: o[0].hp + o[0].shield + abs(o[0].x - t.x) * .03)
            else:
                target, shots = random.choice(options)
            weapon = self._pick_weapon(target, smart)
            # Krótszy lot = mniejszy wpływ błędu. Asy biorą najpewniejszy tor.
            shots.sort(key=lambda s: s[2])
            angle, power, _ = shots[0] if smart else random.choice(shots[:max(1, len(shots) // 2)])
        else:
            # Nic nie dolatuje czysto: stromy strzał, laser albo teleport.
            target = min(enemies, key=lambda e: abs(e.x - t.x))
            if smart and not t.jammed and t.ammo["laser"] and target.y - 14 <= t.y - 28:
                return self._laser(target)
            angle = 68 if target.x > t.x else 112
            r = solve_power(*t.muzzle(angle), target.x, target.y, angle, m.gravity, m.wind * lv.wind_sense)
            power = r[0] if r else random.uniform(65, 98)
            weapon = "kret" if t.ammo["kret"] and not t.jammed else "pocisk"
        if weapon == "laser":
            return self._laser(target)
        k = t.ai_focus
        t.ai_focus *= lv.learn
        angle += random.gauss(0, lv.angle_err * k * .6)
        power *= 1 + random.gauss(0, lv.power_err * k * .7)
        return weapon, max(2, min(178, angle)), max(8, min(100, power))

    def _laser(self, target):
        t = self.tank
        a = math.degrees(math.atan2((t.y - 28) - (target.y - 14), target.x - t.x))
        return "laser", max(0, min(180, a + random.gauss(0, self.lv.angle_err * .35))), t.power

    def _pick_weapon(self, target, smart):
        t = self.tank
        if t.jammed:
            return "pocisk"
        dist = abs(target.x - t.x)
        mates = [a for a in self.m.alive() if a is not t and a.team == t.team]
        choices = []
        for wid, n in t.ammo.items():
            w = WEAPONS[wid]
            if n == 0 or w.kind in ("shield", "repair", "dirt", "teleport", "mine"):
                continue
            risk = CLOSE_RISK.get(wid, 55)
            if dist < risk or any(abs(a.x - target.x) < risk for a in mates):
                continue
            if wid == "laser" and target.y - 14 > t.y - 28:
                continue
            value = {"triple": 34, "cluster": 42, "bounce": 34, "napalm": 36, "airstrike": 50,
                     "emp": 18 + (30 if target.shield > 0 else 0)}.get(w.kind, w.dmg)
            left = target.hp + target.shield
            score = min(value, left) - max(0, value - left) * .25 - w.price * .012
            choices.append((score + random.uniform(0, 8), wid))
        if not choices:
            return "pocisk"
        if smart:
            return max(choices)[1]
        return random.choice(choices)[1] if random.random() < .5 else "pocisk"
