"""Geheime Auftraege: jeder Spieler zieht zu Beginn einen. Wer ihn am Spielende erfuellt, bekommt
AUFTRAGBONUS (z.B. 20 %) seiner Punkte dazu. pruefen(game, spieler) gibt (erfuellt, Fortschritt als Text)."""
import random

from gameconstants import AUFTRAGBONUS

WASSERTIERE = {"Doktorfisch", "Krabbe", "Hai", "Aal", "Frosch", "Biber"}
FLIEGER = {"Falke", "Singvogel", "Biene", "Geier"}


def _herden(game, spieler):
    return [t for t in game.livingThings if t.alive and t.player == spieler]


def _arten(game, spieler):
    return {t.desc for t in _herden(game, spieler)}


def _tiere(game, spieler, arten=None):
    return int(sum(t.popGroesse for t in _herden(game, spieler) if arten is None or t.desc in arten))


def _artenvielfalt(game, s):
    n = len(_arten(game, s))
    return n >= 8, "%i/8 Arten" % n


def _raubtierpark(game, s):
    n = len({t.desc for t in _herden(game, s) if t.basestats["Rolle"] in ("Jäger", "Spitzenräuber")})
    return n >= 4, "%i/4 Räuberarten" % n


def _meeresreich(game, s):
    n = _tiere(game, s, WASSERTIERE)
    return n >= 150, "%i/150 Wassertiere" % n


def _herdentrieb(game, s):
    n = _tiere(game, s)
    return n >= 400, "%i/400 Tiere" % n


def _grosswild(game, s):
    n = _tiere(game, s, {"Ziege", "Wolf", "Bär"})
    return n >= 40, "%i/40 Ziegen, Wölfe, Bären" % n


def _evolution(game, s):
    n = max((len(t.mutationen) for t in _herden(game, s)), default=0)
    return n >= 4, "beste Herde: %i/4 Mutationen" % n


def _luftherrschaft(game, s):
    n = _tiere(game, s, FLIEGER)
    return n >= 100, "%i/100 Flieger" % n


def _nahrungskette(game, s):
    n = len(game.oekosystem(s)["ketten"])
    return n >= 6, "%i/6 Verbindungen" % n


def _artenschmiede(game, s):
    n = game.oekosystem(s)["unterarten"]
    return n >= 5, "%i/5 Unterarten" % n


def _harmonie(game, s):
    n = int(game.oekosystem(s)["index"])
    return n >= 75, "Index %i/75" % n


AUFTRAEGE = [
    {"name": "Artenvielfalt", "text": "Habe am Ende 8 verschiedene Tierarten.", "pruefen": _artenvielfalt},
    {"name": "Raubtierpark", "text": "Habe am Ende 4 verschiedene Räuberarten.", "pruefen": _raubtierpark},
    {"name": "Meeresreich", "text": "Habe am Ende 150 Tiere, die am oder im Wasser leben.", "pruefen": _meeresreich},
    {"name": "Herdentrieb", "text": "Habe am Ende 400 Tiere.", "pruefen": _herdentrieb},
    {"name": "Großwild", "text": "Habe am Ende zusammen 40 Ziegen, Wölfe und Bären.", "pruefen": _grosswild},
    {"name": "Evolution", "text": "Habe am Ende eine Herde mit 4 Mutationen.", "pruefen": _evolution},
    {"name": "Luftherrschaft", "text": "Habe am Ende 100 fliegende Tiere.", "pruefen": _luftherrschaft},
    {"name": "Nahrungskette", "text": "Habe am Ende 6 Paare aus eigenem Räuber und eigener Beute.", "pruefen": _nahrungskette},
    {"name": "Artenschmiede", "text": "Habe am Ende 5 verschiedene Unterarten.", "pruefen": _artenschmiede},
    {"name": "Harmonie", "text": "Habe am Ende einen Ökosystem-Index von 75.", "pruefen": _harmonie},
]


def verteilen(anzahlSpieler):
    """Jeder Spieler bekommt einen anderen Auftrag (solange es genug gibt)."""
    return random.sample(AUFTRAEGE, anzahlSpieler) if anzahlSpieler <= len(AUFTRAEGE) else \
        [random.choice(AUFTRAEGE) for _ in range(anzahlSpieler)]


def bonus(punkte):
    return punkte * AUFTRAGBONUS
