import random

import numpy as np
import pytest

from bots import CHARAKTERE, erstelleBot, simuliere
from gameelements import *
from ki_netz import NetzBot, Umfeld, Wertnetz


@pytest.mark.parametrize("staerke", ["Leicht", "Mittel", "Schwer", "Experte"])
def test_bot_spielt_zuege(spiel, staerke):
    spiel.wildtiereAussetzen()
    bot = erstelleBot(spiel, 1, staerke, CHARAKTERE[0])
    for _ in range(3):
        aktionen = bot.zugMachen()
        assert len(aktionen) <= ANZAHLKARTENSPIELEN and all(isinstance(a, str) for a in aktionen)
        for _ in range(FPSGAME * 20):
            spiel.step()
    assert any(t.player == 1 for t in spiel.livingThings) or staerke == "Leicht"


def test_experte_hat_passende_gewichte(spiel):
    netz = Wertnetz.laden()
    assert netz is not None, "resources/ki_experte.npz passt nicht mehr: python trainieren.py"
    spiel.wildtiereAussetzen()
    assert isinstance(erstelleBot(spiel, 1, "Experte"), NetzBot)
    X = Umfeld(spiel, spiel.livingThings, 1).merkmale(TIERE["Hai"], [(100, 100), (500, 500)])
    werte = netz.vorhersage(X)
    assert werte.shape == (2,) and np.isfinite(werte).all() and (werte >= 0).all()


def test_schwer_schlaegt_leicht():
    """Zusammen ueber drei kurze Partien: eine einzelne kann Schwer auch einmal verlieren (etwa 1 von 16)."""
    summe = [0, 0]
    for saat in (3, 4, 5):
        random.seed(saat)
        np.random.seed(saat)
        punkte = simuliere(["Leicht", "Schwer"], 1, 9, ausgabe=False)
        summe = [a + b for a, b in zip(summe, punkte)]
    assert summe[1] > 1.2 * summe[0]
