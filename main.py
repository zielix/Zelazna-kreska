#!/usr/bin/env python3
"""ŻELAZNA KRESKA - komiksowa bitwa czołgów. Uruchom:  python main.py"""
import subprocess
import sys


def ensure_pygame():
    """Sprawdza pygame, a gdy go brak, próbuje doinstalować (pygame-ce)."""
    try:
        import pygame  # noqa: F401
        return
    except ImportError:
        pass
    print("Brakuje biblioteki pygame. Instaluję pygame-ce (tylko za pierwszym razem)...")
    code = subprocess.call([sys.executable, "-m", "pip", "install", "pygame-ce"])
    if code == 0:
        # Świeży proces, żeby Python na pewno zobaczył nową bibliotekę.
        sys.exit(subprocess.call([sys.executable, *sys.argv]))
    print("\nNie udało się zainstalować biblioteki automatycznie. Zrób to ręcznie:\n"
          "  python -m venv .venv\n"
          "  .venv\\Scripts\\activate        (Windows)\n"
          "  source .venv/bin/activate     (Linux / macOS)\n"
          "  pip install -r requirements.txt\n"
          "  python main.py")
    sys.exit(1)


def report_crash():
    """Zapisuje błąd do pliku blad.txt i pokazuje go w oknie (Windows)."""
    import os
    import traceback
    info = traceback.format_exc()
    base = sys.executable if getattr(sys, "frozen", False) else __file__
    path = os.path.join(os.path.dirname(os.path.abspath(base)), "blad.txt")
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(info)
    except OSError:
        path = "(nie udało się zapisać pliku)"
    if sys.stderr:
        print(info, file=sys.stderr)
    if sys.platform == "win32" and "--test" not in sys.argv:
        import ctypes
        ctypes.windll.user32.MessageBoxW(0, "Gra się zatrzymała. Szczegóły: %s\n\n%s" % (path, info[-900:]), "Żelazna Kreska", 0x10)


if __name__ == "__main__":
    if sys.version_info < (3, 9):
        sys.exit("Potrzebny jest Python 3.9 lub nowszy.")
    ensure_pygame()
    try:
        if "--test" in sys.argv:
            from kreska.selftest import run
            run()
        else:
            from kreska.app import App
            App().run()
    except Exception:
        report_crash()
        sys.exit(1)
