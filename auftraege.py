"""Geheime Auftraege: jeder Spieler zieht zu Beginn einen. Wer ihn am Spielende erfuellt, bekommt
AUFTRAGBONUS (z.B. 20 %) seiner Punkte dazu. pruefen(game, spieler) gibt (erfuellt, Fortschritt als Text)."""
import random

from gameconstants import AUFTRAGBONUS

WASSERTIERE = {"Doktorfisch", "Krabbe", "Hai"}
FLIEGER = {"Falke", "Singvogel"}


def _herden(game, spieler):
    return [t for t in game.livingThings if t.alive and t.player == spieler]


def _arten(game, spieler):
    return {t.desc for t in _herden(game, spieler)}


def _tiere(game, spieler, arten=None):
    return int(sum(t.popGroesse for t in _herden(game, spieler) if arten is None or t.desc in arten))


def _artenvielfalt(game, s):
    n = len(_arten(game, s))
    return n >= 6, "%i/6 Arten" % n


def _raubtierpark(game, s):
    n = len({t.desc for t in _herden(game, s) if not t.basestats["HerbiV"]})
    return n >= 3, "%i/3 Räuberarten" % n


def _meeresreich(game, s):
    n = _tiere(game, s, WASSERTIERE)
    return n >= 150, "%i/150 Wassertiere" % n


def _herdentrieb(game, s):
    n = _tiere(game, s)
    return n >= 400, "%i/400 Tiere" % n


def _grosswild(game, s):
    n = _tiere(game, s, {"Ziege", "Wolf"})
    return n >= 30, "%i/30 Ziegen und Wölfe" % n


def _evolution(game, s):
    n = max((len(t.mutationen) for t in _herden(game, s)), default=0)
    return n >= 4, "beste Herde: %i/4 Mutationen" % n


def _luftherrschaft(game, s):
    n = _tiere(game, s, FLIEGER)
    return n >= 60, "%i/60 Flieger" % n


AUFTRAEGE = [
    {"name": "Artenvielfalt", "text": "Habe am Ende 6 verschiedene Tierarten.", "pruefen": _artenvielfalt},
    {"name": "Raubtierpark", "text": "Habe am Ende 3 verschiedene Räuberarten.", "pruefen": _raubtierpark},
    {"name": "Meeresreich", "text": "Habe am Ende 150 Fische, Krabben und Haie.", "pruefen": _meeresreich},
    {"name": "Herdentrieb", "text": "Habe am Ende 400 Tiere.", "pruefen": _herdentrieb},
    {"name": "Großwild", "text": "Habe am Ende 30 Ziegen und Wölfe zusammen.", "pruefen": _grosswild},
    {"name": "Evolution", "text": "Habe am Ende eine Herde mit 4 Mutationen.", "pruefen": _evolution},
    {"name": "Luftherrschaft", "text": "Habe am Ende 60 Falken und Singvögel.", "pruefen": _luftherrschaft},
]


def verteilen(anzahlSpieler):
    """Jeder Spieler bekommt einen anderen Auftrag (solange es genug gibt)."""
    return random.sample(AUFTRAEGE, anzahlSpieler) if anzahlSpieler <= len(AUFTRAEGE) else \
        [random.choice(AUFTRAEGE) for _ in range(anzahlSpieler)]


def bonus(punkte):
    return punkte * AUFTRAGBONUS
