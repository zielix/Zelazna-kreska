# Żelazna Kreska

Komiksowa, turowa bitwa czołgów na zniszczalnej planszy 2D. Napisana w całości w Pythonie. Grafika i dźwięki powstają w kodzie.

![Menu](docs/menu.jpg)

## Uruchomienie na Windowsie

1. Zainstaluj Pythona z [python.org](https://www.python.org/downloads/) i zaznacz „Add python.exe to PATH”.
2. Pobierz repo (Code → Download ZIP) i **rozpakuj** je.
3. Kliknij dwukrotnie `GRAJ.bat`. Za pierwszym razem sam pobierze bibliotekę.

Gdy gra się zatrzyma, opis błędu znajdziesz w pliku `blad.txt`.

## Uruchomienie z terminala

Potrzebny jest Python 3.9 lub nowszy.

```
git clone https://github.com/zielix/Zelazna-kreska.git
cd Zelazna-kreska
pip install -r requirements.txt
python main.py
```

Jeśli pominiesz `pip install`, gra przy pierwszym starcie sama spróbuje doinstalować jedyną zależność: `pygame-ce`.
Masz już zwykłe `pygame` 2.x? Też wystarczy. Nie instaluj obu naraz, bo się gryzą.

## Co jest w środku

- **20 broni**: od zwykłego pocisku, przez napalm, laser, nalot i czarną dziurę, po Wściekłą Kurę.
- **6 trybów**: Pojedynek, Rozróba, Dwa na dwa, Król wzgórza, Błyskawica, Przetrwanie.
- **Komputer na 4 poziomach**: Rekrut, Żołnierz, Weteran, As. Można też grać we dwoje przy jednej klawiaturze.
- **5 map**: Łąka, Pustynia, Zima, Księżyc (słabsza grawitacja), Miasto nocą. Teren losuje się co rundę.
- Sklep między rundami, skrzynki na spadochronach, wiatr, obrażenia od upadku.

![Celowanie](docs/aim.jpg)
![Laser](docs/laser.jpg)

## Sterowanie

| Klawisz | Działanie |
|---|---|
| Strzałki w bok / A D | jazda |
| Strzałki góra, dół / W S | kąt lufy |
| PageUp, PageDown / R F | moc |
| Shift | dokładniejsze celowanie |
| Przytrzymana mysz na planszy | lufa celuje w kursor, dalej = mocniej |
| Q E / kółko myszy / kliknięcie ikony | wybór broni |
| Spacja / Enter | strzał |
| Esc, M, F11 | pauza, dźwięk, pełny ekran |

## Budowa kodu

| Plik | Rola |
|---|---|
| `kreska/config.py` | tryby, poziomy trudności, mapy, stałe |
| `kreska/weapons.py` | tabela broni (obrażenia, ceny, opisy) |
| `kreska/match.py` | zasady, fizyka, tury |
| `kreska/ai.py` | komputerowy przeciwnik |
| `kreska/terrain.py` | generowanie i niszczenie terenu |
| `kreska/ink.py`, `view.py` | komiksowa grafika |
| `kreska/app.py` | menu, sklep, okno gry |
| `kreska/sound.py` | synteza dźwięków |

Font: Comic Relief, licencja SIL OFL (`kreska/assets/OFL.txt`).
