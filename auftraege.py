"""Geheime Auftraege: jeder Spieler zieht zu Beginn einen. In den letzten AUFTRAGRUNDEN Runden wird am Rundenende geprueft,
ob er erfuellt ist; jedes Mal gibt es einen Teil von AUFTRAGBONUS (20 %) der eigenen Punkte dazu, ausgezahlt am Spielende.
pruefen(game, spieler) gibt (erfuellt, Fortschritt als Text)."""
import random

from gameconstants import AUFTRAGBONUS, AUFTRAGRUNDEN, FPSGAME, SEKUNDENZUG
from gameelements import ARTSTATS

WASSERTIERE = {"Doktorfisch", "Krabbe", "Hai", "Aal", "Frosch", "Biber"}
KLEINTIERE = {"Schnecke", "Maus", "Käfer", "Kaninchen", "Biene", "Doktorfisch"}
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
    return n >= 80, "Index %i/80" % n


def _neueArt(game, s, karte):
    return karte in ARTSTATS and karte not in _arten(game, s)


def _neuerRaeuber(game, s, karte):
    return _neueArt(game, s, karte) and ARTSTATS[karte]["Rolle"] in ("Jäger", "Spitzenräuber")


# hilft: Karten, die den Auftrag voranbringen (fuer die KIs), als Menge oder als Funktion(game, spieler, Kartenname)
AUFTRAEGE = [
    {"name": "Artenvielfalt", "text": "Habe 8 verschiedene Tierarten.", "pruefen": _artenvielfalt,
     "hilft": _neueArt},
    {"name": "Raubtierpark", "text": "Habe 4 verschiedene Räuberarten.", "pruefen": _raubtierpark,
     "hilft": _neuerRaeuber},
    {"name": "Meeresreich", "text": "Habe 150 Tiere, die am oder im Wasser leben.", "pruefen": _meeresreich,
     "hilft": WASSERTIERE},
    {"name": "Herdentrieb", "text": "Habe 400 Tiere.", "pruefen": _herdentrieb,
     "hilft": KLEINTIERE},
    {"name": "Großwild", "text": "Habe zusammen 40 Ziegen, Wölfe und Bären.", "pruefen": _grosswild,
     "hilft": {"Ziege", "Wolf", "Bär"}},
    {"name": "Evolution", "text": "Habe eine Herde mit 4 Mutationen.", "pruefen": _evolution,
     "hilft": {"Mutiere"}},
    {"name": "Luftherrschaft", "text": "Habe 100 fliegende Tiere.", "pruefen": _luftherrschaft,
     "hilft": FLIEGER},
    {"name": "Nahrungskette", "text": "Habe 6 Paare aus eigenem Räuber und eigener Beute.", "pruefen": _nahrungskette,
     "hilft": _neueArt},
    {"name": "Artenschmiede", "text": "Habe 5 verschiedene Unterarten.", "pruefen": _artenschmiede,
     "hilft": {"Evolutionsschub"}},
    {"name": "Harmonie", "text": "Habe einen Ökosystem-Index von 80.", "pruefen": _harmonie,
     "hilft": _neueArt},
]


def kartenHilft(auftrag, game, spieler, karte):
    hilft = auftrag["hilft"]
    return hilft(game, spieler, karte) if callable(hilft) else karte in hilft


def verteilen(anzahlSpieler):
    """Jeder Spieler bekommt einen anderen Auftrag (solange es genug gibt)."""
    return random.sample(AUFTRAEGE, anzahlSpieler) if anzahlSpieler <= len(AUFTRAEGE) else \
        [random.choice(AUFTRAEGE) for _ in range(anzahlSpieler)]


def wirdGezaehlt(schritt, runden):
    """Am Ende jeder der letzten AUFTRAGRUNDEN Runden wird nachgesehen, wer seinen Auftrag gerade erfuellt."""
    dauer = SEKUNDENZUG * FPSGAME
    return schritt % dauer == 0 and runden - AUFTRAGRUNDEN < schritt // dauer <= runden


def bonus(punkte, gehalten):
    """Zuschlag fuer so viele Runden, in denen der Auftrag erfuellt war."""
    return punkte * AUFTRAGBONUS * gehalten / AUFTRAGRUNDEN
