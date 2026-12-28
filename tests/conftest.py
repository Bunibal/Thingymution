"""Ohne Fenster und Ton testen: python -m pytest tests"""
import os
import random
import sys

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
HIER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HIER)

import numpy as np  # noqa: E402
import pygame  # noqa: E402
import pytest  # noqa: E402


class _Bildschirm:
    current_w, current_h = 1440, 900


pygame.init()
pygame.display.Info = lambda: _Bildschirm


@pytest.fixture
def spiel():
    """Kleine Insel mit zwei Spielern, ohne wilde Tiere, immer mit demselben Zufall."""
    from gameclass import Game
    random.seed(1)
    np.random.seed(1)
    game = Game(1)
    game.addPlayer()
    game.addPlayer()
    return game


@pytest.fixture
def aussetzen(spiel):
    from gameelements import TIERE

    def f(art, spieler=0, anzahl=1, pos=None):
        neu = [spiel.addCreature(TIERE[art], pos or spiel.passenderOrt(TIERE[art]), spieler) for _ in range(anzahl)]
        spiel.sekunde()
        return neu[0] if anzahl == 1 else neu
    return f
