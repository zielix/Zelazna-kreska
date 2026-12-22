"""Arsenał. Każda broń to wpis w tabeli; zachowanie wybiera pole `kind`."""
from dataclasses import dataclass
from .config import *


@dataclass(frozen=True)
class Weapon:
    id: str
    name: str
    desc: str
    kind: str
    dmg: int
    radius: int
    price: int
    pack: int             # ile sztuk w paczce
    start: int            # ile sztuk na starcie
    color: tuple
    word: str = "BUM!"


_LIST = [
    Weapon("pocisk", "Pocisk", "Zwykły i niezawodny. Nigdy się nie kończy.", "shell", 30, 36, 0, 0, -1, GREY, "BUM!"),
    Weapon("ciezki", "Ciężki", "Większy lej i mocniejszy cios.", "shell", 45, 54, 150, 2, 2, RED, "ŁUBUDU!"),
    Weapon("triplet", "Triplet", "Trzy pociski wachlarzem.", "triple", 20, 28, 160, 2, 1, ORANGE, "BACH!"),
    Weapon("kaseta", "Kaseta", "Rozpada się w locie na 6 bombek.", "cluster", 15, 26, 200, 2, 1, YELLOW, "TRACH!"),
    Weapon("skoczek", "Skoczek", "Odbija się 3 razy, wybucha za każdym.", "bounce", 24, 32, 130, 2, 1, GREEN, "BOING!"),
    Weapon("rolka", "Rolka", "Toczy się w dół zbocza aż do celu.", "roller", 40, 42, 130, 2, 1, BLUE, "ŁUP!"),
    Weapon("kret", "Kret", "Wwierca się w ziemię i wybucha pod spodem.", "drill", 42, 58, 170, 2, 0, (170, 110, 60), "WRRR-BUM!"),
    Weapon("napalm", "Napalm", "Rozlewa ogień, który spływa w doliny.", "napalm", 12, 24, 220, 1, 1, ORANGE, "FUUUSZ!"),
    Weapon("laser", "Laser", "Prosta wiązka przez wszystko. Moc bez znaczenia.", "laser", 34, 0, 240, 1, 1, PINK, "BZZZT!"),
    Weapon("sokol", "Sokół", "Gdy opada blisko wroga, sam na niego skręca.", "homing", 34, 36, 300, 1, 0, CYAN, "TRAFIONY!"),
    Weapon("nalot", "Nalot", "Flara wzywa samolot z bombami.", "airstrike", 20, 34, 320, 1, 0, RED, "NALOT!"),
    Weapon("ziemia", "Góra ziemi", "Usypuje pagórek. Dobra osłona.", "dirt", 0, 74, 80, 2, 1, (170, 110, 60), "PLASK!"),
    Weapon("teleport", "Teleport", "Przenosi twój czołg tam, gdzie spadnie.", "teleport", 0, 0, 120, 1, 1, PURPLE, "PUF!"),
    Weapon("mina", "Mina", "Leży i czeka, aż ktoś na nią wjedzie.", "mine", 48, 48, 110, 2, 1, INK, "KLIK... BUM!"),
    Weapon("dziura", "Czarna dziura", "Wciąga czołgi i ziemię, potem implozja.", "blackhole", 38, 62, 380, 1, 0, PURPLE, "WZIUUU!"),
    Weapon("emp", "Impuls EMP", "Zdejmuje tarczę, blokuje silnik i bronie.", "emp", 12, 105, 180, 1, 0, CYAN, "PSTRYK!"),
    Weapon("kura", "Wściekła Kura", "Biegnie do najbliższego wroga. Nie pytaj.", "chicken", 44, 46, 260, 1, 1, WHITE, "KO-KO-BUM!"),
    Weapon("atom", "Atomówka", "Ogromny wybuch. Stań daleko.", "shell", 80, 128, 600, 1, 0, YELLOW, "KABUUUM!"),
    Weapon("tarcza", "Tarcza", "Pochłania 45 obrażeń. Zużywa turę.", "shield", 0, 0, 150, 1, 1, BLUE, "BZYM!"),
    Weapon("naprawa", "Naprawa", "Przywraca 35 punktów. Zużywa turę.", "repair", 0, 0, 160, 1, 1, GREEN, "UFF!"),
]
WEAPONS = {w.id: w for w in _LIST}
ORDER = [w.id for w in _LIST]


def starting_ammo(full=False):
    if full:
        return {w.id: (-1 if w.start < 0 else 1) for w in _LIST}
    return {w.id: w.start for w in _LIST}
