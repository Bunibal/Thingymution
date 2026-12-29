"""Geheime Auftraege: jeder Spieler waehlt in Runde 2 einen aus dreien. In den letzten AUFTRAGRUNDEN Runden wird am Rundenende geprueft,
ob er erfuellt ist; jedes Mal gibt es einen Teil von AUFTRAGBONUS der eigenen Punkte dazu, ausgezahlt am Spielende."""
import random

from gameconstants import AUFTRAGBONUS, AUFTRAGRUNDEN, FPSGAME, SEKUNDENZUG
from gameelements import ARTSTATS

WASSERTIERE = {"Doktorfisch", "Krabbe", "Hai", "Aal", "Frosch", "Biber"}
KLEINTIERE = {"Schnecke", "Maus", "Käfer", "Kaninchen", "Biene", "Doktorfisch"}
RAEUBER = {a for a, s in ARTSTATS.items() if s["Rolle"] in ("Jäger", "Spitzenräuber")}
FLIEGER = {"Falke", "Singvogel", "Biene", "Geier"}


def _herden(game, spieler):
    return [t for t in game.livingThings if t.alive and t.player == spieler]


def _arten(game, spieler):
    return {t.desc for t in _herden(game, spieler)}


def _tiere(game, spieler, arten=None):
    return int(sum(t.popGroesse for t in _herden(game, spieler) if arten is None or t.desc in arten))


def _werte(schluessel):
    return lambda game, s: int(game.oekosystem(s)[schluessel])


def _neueArt(game, s, karte):
    return karte in ARTSTATS and karte not in _arten(game, s)


# hilft: Karten, die den Auftrag voranbringen (fuer die KIs), als Menge oder als Funktion(game, spieler, Kartenname)
# messen(game, spieler): der eigene Stand, erfuellt ab "ziel". Die Ziele sind so gewaehlt, dass ein guter Spieler sie nur etwa
# jede zweite Runde schafft, wenn er nichts dafuer tut.
AUFTRAEGE = [
    {"name": "Artenvielfalt", "ziel": 11, "text": "Habe 11 verschiedene Tierarten.", "einheit": "Arten", "tier": "Biene",
     "messen": lambda g, s: len(_arten(g, s)), "hilft": _neueArt},
    {"name": "Raubtierpark", "ziel": 45, "text": "Habe 45 Jäger und Spitzenräuber.", "einheit": "Räuber", "tier": "Wolf",
     "messen": lambda g, s: _tiere(g, s, RAEUBER), "hilft": RAEUBER},
    {"name": "Meeresreich", "ziel": 55, "text": "Habe 55 Tiere, die am oder im Wasser leben.", "einheit": "Wassertiere", "tier": "Hai",
     "messen": lambda g, s: _tiere(g, s, WASSERTIERE), "hilft": WASSERTIERE},
    {"name": "Herdentrieb", "ziel": 190, "text": "Habe 190 Tiere.", "einheit": "Tiere", "tier": "Käfer",
     "messen": lambda g, s: _tiere(g, s), "hilft": KLEINTIERE},
    {"name": "Großwild", "ziel": 25, "text": "Habe zusammen 25 Ziegen, Wölfe und Bären.", "einheit": "Ziegen, Wölfe, Bären",
     "tier": "Bär", "messen": lambda g, s: _tiere(g, s, {"Ziege", "Wolf", "Bär"}), "hilft": {"Ziege", "Wolf", "Bär"}},
    {"name": "Evolution", "ziel": 5, "text": "Habe 5 Herden mit einer Spezialform.", "einheit": "Spezialformen", "tier": "Schnecke",
     "messen": lambda g, s: sum(t.spezial is not None for t in _herden(g, s)), "hilft": {"Mutiere", "Genfluss"}},
    {"name": "Luftherrschaft", "ziel": 50, "text": "Habe 50 fliegende Tiere.", "einheit": "Flieger", "tier": "Falke",
     "messen": lambda g, s: _tiere(g, s, FLIEGER), "hilft": FLIEGER},
    {"name": "Nahrungskette", "ziel": 8, "text": "Habe 8 Paare aus eigenem Räuber und eigener Beute.", "einheit": "Verbindungen",
     "tier": "Fuchs", "messen": lambda g, s: len(g.oekosystem(s)["ketten"]), "hilft": _neueArt},
    {"name": "Artenschmiede", "ziel": 6, "text": "Habe 6 verschiedene Unterarten.", "einheit": "Unterarten", "tier": "Frosch",
     "messen": _werte("unterarten"), "hilft": {"Evolutionsschub"}},
    {"name": "Harmonie", "ziel": 67, "text": "Habe einen Ökosystem-Index von 67.", "einheit": "Index", "tier": "Singvogel",
     "messen": _werte("index"), "hilft": _neueArt},
]
NACH_NAME = {a["name"]: a for a in AUFTRAEGE}


def von(game, spieler):
    """Der Auftrag eines Spielers oder None, solange er noch keinen gewaehlt hat."""
    return NACH_NAME.get(game.auftraege.get(spieler))


def pruefen(game, spieler):
    """(erfuellt, Fortschritt als Text)"""
    auftrag = von(game, spieler)
    if auftrag is None:
        return False, ""
    stand = auftrag["messen"](game, spieler)
    return stand >= auftrag["ziel"], "%i/%i %s" % (stand, auftrag["ziel"], auftrag["einheit"])


def wahl(game, spieler):
    """Die Entscheidung mit drei Auftraegen, im Format von entscheidungen.py. Keine zwei Spieler haben denselben."""
    def nehmen(name):
        def tun(akteur):
            game.auftraege[spieler] = name
        return tun

    frei = [a for a in AUFTRAEGE if a["name"] not in game.auftraege.values()]
    angebot = random.sample(frei, min(3, len(frei)))
    return {"tier": "Kaninchen", "titel": "Wähle deinen Geheimauftrag", "bilder": [a["tier"] for a in angebot],
            "text": "Er zählt am Ende jeder der letzten %i Runden und bringt zusammen bis zu %i %% Punkte. Die anderen erfahren ihn nicht." % (
                AUFTRAGRUNDEN, 100 * AUFTRAGBONUS),
            "wahl": [(a["name"], a["text"], nehmen(a["name"]), a["messen"](game, spieler) / a["ziel"]) for a in angebot]}


def kartenHilft(auftrag, game, spieler, karte):
    hilft = auftrag["hilft"]
    return hilft(game, spieler, karte) if callable(hilft) else karte in hilft


def wirdGezaehlt(schritt, runden):
    """Am Ende jeder der letzten AUFTRAGRUNDEN Runden wird nachgesehen, wer seinen Auftrag gerade erfuellt."""
    dauer = SEKUNDENZUG * FPSGAME
    return schritt % dauer == 0 and runden - AUFTRAGRUNDEN < schritt // dauer <= runden


def bonus(punkte, gehalten):
    """Zuschlag fuer so viele Runden, in denen der Auftrag erfuellt war."""
    return punkte * AUFTRAGBONUS * gehalten / AUFTRAGRUNDEN
