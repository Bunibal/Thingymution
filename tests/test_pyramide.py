"""Die Nahrungspyramide steht richtig herum: viele Pflanzenfresser, weniger Jaeger, wenige Spitzenraeuber."""
import collections
import random

import pytest

from bots import eingriffeDerBots, erstelleBot
from gameconstants import FPSGAME, SEKUNDENZUG
from gameelements import ARTSTATS, TIERE, Game


@pytest.mark.parametrize("saat", [1, 2])
def test_spitzenraeuber_bleiben_selten(saat):
    random.seed(saat)
    game = Game(1)
    bots = [erstelleBot(game, i, "Schwer") for i in range(3)]
    game.wildtiereAussetzen()
    masse = collections.Counter()  # gemittelt ueber die Runden 6 bis 12, einzelne Wellen duerfen sein
    for schritt in range(12 * SEKUNDENZUG * FPSGAME):
        if schritt % (SEKUNDENZUG * FPSGAME) == 0:
            for bot in bots:
                bot.zugMachen()
        game.step()
        eingriffeDerBots(game, bots)
        game.retrieveNotifications()
        if schritt > 5 * SEKUNDENZUG * FPSGAME and schritt % (15 * FPSGAME) == 0:
            for t in game.livingThings:
                masse[t.basestats["Rolle"]] += t.popGroesse * ARTSTATS[t.desc]["Size"]
    grundlage = masse["Pflanzenfresser"] + masse["Ingenieur"] + masse["Aufräumer"]
    assert 0 < masse["Spitzenräuber"] < 0.5 * grundlage
    assert masse["Jäger"] < 0.7 * grundlage


def test_hungrige_raeuber_bekommen_keine_jungen():
    game = Game(1)
    ort = game.passenderOrt(TIERE["Wolf"])
    wolf = game.addCreature(TIERE["Wolf"], ort, 0)
    wolf.selten = wolf.enge = 0
    wolf.stats["OptimalTemp"] = game.getTemp(wolf.terrain, wolf.tile)
    wolf.hunger = 0
    satt = wolf.getRealFitness()
    wolf.hunger = 0.9 * wolf.getHungerResistence()
    assert satt > 1 > wolf.getRealFitness()
