"""Stałe gry, tryby, poziomy trudności i mapy."""
from dataclasses import dataclass

W, H = 1280, 720
PANEL_H = 112                 # wysokość dolnego panelu
FIELD_H = H - PANEL_H         # widoczna część planszy
FPS = 60
SIM_SPEED = 1.4               # tempo lotu pocisków
GRAVITY = 260.0
POWER_K = 6.3                 # moc 100 -> prędkość 630 px/s
MAX_HP = 100
MAX_FUEL = 110

INK = (26, 20, 38)
PAPER = (255, 248, 229)
WHITE = (255, 255, 255)
YELLOW = (255, 212, 59)
RED = (236, 62, 55)
BLUE = (44, 132, 224)
GREEN = (86, 184, 76)
ORANGE = (255, 143, 38)
PURPLE = (154, 92, 222)
CYAN = (72, 206, 220)
GREY = (150, 150, 165)
PINK = (255, 128, 170)

TANK_COLORS = [BLUE, RED, GREEN, ORANGE, PURPLE, CYAN, PINK]
BOT_NAMES = ["Zgrzyt", "Baron Rdza", "Pani Śruba", "Kapitan Lont", "Gruby Nit",
             "Ciotka Salwa", "Major Klops", "Iskra", "Doktor Huk", "Tłumik"]


@dataclass(frozen=True)
class Mode:
    id: str
    name: str
    desc: str
    tanks: int
    shop: bool = True
    turn_time: float = 45


MODES = [
    Mode("duel", "Pojedynek", "Klasyka: jeden na jednego, kto wygra więcej rund.", 2),
    Mode("brawl", "Rozróba", "Cztery czołgi, każdy na każdego.", 4),
    Mode("teams", "Dwa na dwa", "Drużyny. Uważaj, swoich też można trafić!", 4),
    Mode("king", "Król wzgórza", "Kończ tury w strefie. Punkt za strefę i za zniszczenie.", 3),
    Mode("blitz", "Błyskawica", "10 sekund na turę i pełny arsenał od razu.", 2, False, 10),
    Mode("survival", "Przetrwanie", "Fale coraz groźniejszych wrogów. Ile wytrzymasz?", 2),
]


@dataclass(frozen=True)
class Level:
    name: str
    desc: str
    angle_err: float      # rozrzut kąta (stopnie)
    power_err: float      # rozrzut mocy (ułamek)
    wind_sense: float     # jaką część wiatru uwzględnia
    learn: float          # mnożnik błędu po każdym strzale
    smart: float          # szansa na przemyślany wybór broni
    preview: int          # długość podpowiedzi toru dla gracza


LEVELS = [
    Level("Rekrut", "Strzela na oko i nie wie, co to wiatr.", 11.0, .18, 0.0, .94, .15, 26),
    Level("Żołnierz", "Myli się, ale wstrzeliwuje się w cel.", 5.0, .08, .5, .82, .45, 16),
    Level("Weteran", "Liczy wiatr i dobiera broń.", 2.2, .032, .9, .72, .8, 9),
    Level("As", "Prawie nie pudłuje. Powodzenia.", .7, .010, 1.0, .6, 1.0, 5),
]


@dataclass(frozen=True)
class Theme:
    id: str
    name: str
    sky: tuple            # kolor u góry i u dołu
    dots: tuple
    ground: tuple
    ground2: tuple
    top: tuple
    hills: tuple
    gravity: float = 1.0
    wind: float = 1.0


THEMES = [
    Theme("laka", "Łąka", ((92, 190, 240), (255, 240, 190)), (62, 160, 220),
          (176, 112, 62), (140, 82, 46), (104, 200, 72), (120, 196, 130)),
    Theme("pustynia", "Pustynia", ((255, 170, 70), (255, 236, 170)), (244, 130, 50),
          (232, 176, 92), (200, 136, 64), (255, 220, 130), (226, 142, 80), 1.0, 1.4),
    Theme("zima", "Zima", ((120, 160, 230), (236, 246, 255)), (92, 134, 214),
          (122, 146, 190), (92, 112, 160), (250, 253, 255), (184, 206, 240)),
    Theme("ksiezyc", "Księżyc", ((34, 24, 74), (112, 70, 150)), (74, 48, 124),
          (166, 164, 184), (124, 122, 146), (212, 210, 226), (92, 78, 140), .55, .4),
    Theme("miasto", "Miasto nocą", ((40, 34, 92), (246, 110, 110)), (82, 54, 130),
          (96, 84, 116), (70, 60, 90), (150, 138, 170), (54, 40, 88)),
]


@dataclass
class Setup:
    """Ustawienia wybrane w menu."""
    mode: int = 0
    humans: int = 1       # 0 = pokaz, 1 = z komputerem, 2 = dwie osoby
    level: int = 1
    theme: int = -1       # -1 = losowa
    rounds: int = 3
    wind: bool = True
