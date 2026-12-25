"""Szybki test: python main.py --test. Przechodzi ekrany i gra mecz w każdym trybie."""
import os
import random
import time
import pygame
from .ai import AI
from .app import App, Help, Play, Results, Shop
from .config import FPS, MODES, Setup
from .match import Match
from .weapons import ORDER


def run(out="test-zrzuty"):
    os.makedirs(out, exist_ok=True)
    random.seed(4)
    app = App()
    draws, spent = 0, 0.0

    def show(name=None):
        nonlocal draws, spent
        start = time.perf_counter()
        app.screen.draw(app.window, app.mouse())
        pygame.display.flip()
        spent += time.perf_counter() - start
        draws += 1
        if name:
            pygame.image.save(app.window, os.path.join(out, name + ".png"))

    def step():
        for e in pygame.event.get():
            if e.type != pygame.QUIT:
                app.handle(e)
        app.screen.update(1 / FPS)

    step()
    show("menu")
    app.go(Help(app))
    show("pomoc")
    app.start_match()
    assert isinstance(app.screen, Shop)
    show("sklep")
    # Każda broń wystrzelona z ręki gracza.
    for i, wid in enumerate(ORDER):
        match = Match(Setup(theme=i % 5), app.sound)
        app.go(Play(app, match))
        while not (match.phase == "aim" and match.active.human):
            step()
        t = match.active
        t.ammo[wid], t.weapon = 1, wid
        shots = AI(match, t)._shots(match.nearest_enemy(t.team, t.x, t.y))
        if shots:
            t.angle, t.power, _ = shots[0]
        show("celowanie" if i == 0 else None)
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
        step()
        assert match.phase == "fly", wid
        n = 0
        while match.phase == "fly" and n < 3000:
            step()
            n += 1
            if n % 4 == 0:
                show("bron-" + wid if n == 80 else None)
    # Pełny mecz komputera z komputerem w każdym trybie.
    for i in range(len(MODES)):
        app.setup = Setup(mode=i, humans=0, rounds=1)
        app.start_match()
        n = 0
        while not isinstance(app.screen, Results) and n < 60 * 900:
            step()
            n += 1
            if n % 15 == 0:
                show()
    show("wyniki")
    text = "OK pygame %s, sterownik %s, dzwiek %s, klatka %.1f ms" % (
        pygame.version.ver, pygame.display.get_driver(), app.sound.on, 1000 * spent / draws)
    with open(os.path.join(out, "wynik.txt"), "w", encoding="utf-8") as f:
        f.write(text + "\n")
    pygame.quit()
