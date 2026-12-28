"""Herausforderungen: kleine Szenarien mit je drei Zielen (= drei Sternen) fuer Einzelspieler.

Jedes Ziel ist (Text, pruefen, erstAmEnde). pruefen(game, punkte) gibt (geschafft, Zwischenstand als Text). Ziele gelten,
sobald sie bei einer Wertung erreicht sind; mit erstAmEnde=True zaehlt nur der Stand nach der letzten Runde."""
import collections
import random

import oekologie
from gameconstants import *
from gameelements import ARTSTATS, TIERE
from terrainstats import *


# ---------------------------------------------------------------- Bausteine fuer Ziele
def _bestand(game, spieler=0):
    arten = collections.Counter()
    for t in game.livingThings:
        if t.alive and t.player == spieler:
            arten[t.desc] += t.popGroesse
    return arten


def index(ziel):
    def pruefen(game, punkte):
        wert = int(game.oekosystem(0)["index"])
        return wert >= ziel, "%i von %i" % (wert, ziel)
    return pruefen


def arten(ziel, auswahl=None, mindestens=oekologie.MINDESTBESTAND):
    def pruefen(game, punkte):
        n = sum(1 for a, z in _bestand(game).items() if z >= mindestens and (auswahl is None or a in auswahl))
        return n >= ziel, "%i von %i" % (n, ziel)
    return pruefen


def tiere(ziel, auswahl=None):
    def pruefen(game, punkte):
        n = sum(z for a, z in _bestand(game).items() if auswahl is None or a in auswahl)
        return n >= ziel, "%i von %i" % (n, ziel)
    return pruefen


def mutationen(ziel):
    def pruefen(game, punkte):
        n = max((len(t.mutationen) for t in game.livingThings if t.alive and t.player == 0), default=0)
        return n >= ziel, "%i von %i" % (n, ziel)
    return pruefen


def verbindungen(ziel):
    def pruefen(game, punkte):
        n = len(game.oekosystem(0)["ketten"])
        return n >= ziel, "%i von %i" % (n, ziel)
    return pruefen


def unterarten(ziel, vorsilben=None):
    """Zaehlt alle Unterarten, die in dieser Partie bei dir entstanden sind."""
    def pruefen(game, punkte):
        n = sum(1 for s, _, u in game.unterartenBekannt if s == 0 and (vorsilben is None or u in vorsilben))
        return n >= ziel, "%i von %i" % (n, ziel)
    return pruefen


def hoechstensWild(art, ziel):
    def pruefen(game, punkte):
        n = _bestand(game, -1)[art]
        return n <= ziel, "noch %i, Ziel %i" % (n, ziel)
    return pruefen


def bewachsen(ziel):
    def pruefen(game, punkte):
        land = game.terrainFoodRegen > 0.05
        anteil = 100 * float((game.pflanzen[land] / (MAXPFLANZEN * 1.3)).clip(0, 1).mean())
        return anteil >= ziel, "%i %% von %i %%" % (anteil, ziel)
    return pruefen


def beide(a, b, name="Arten"):
    """Zwei Bedingungen zugleich."""
    def pruefen(game, punkte):
        (ok1, text1), (ok2, text2) = a(game, punkte), b(game, punkte)
        return ok1 and ok2, "%s, %s: %s" % (text1, name, text2)
    return pruefen


def platz(ziel, vorsprung=1.0):
    def pruefen(game, punkte):
        besser = sum(1 for p in punkte[1:] if p * vorsprung >= punkte[0])
        return besser < ziel, "zurzeit Platz %i" % (1 + sum(1 for p in punkte[1:] if p >= punkte[0]))
    return pruefen


# ---------------------------------------------------------------- Bausteine fuer den Start
def wildnis(anzahl=None):
    return lambda game: game.wildtiereAussetzen(anzahl)


def _eigene(game, art, anzahl):
    for _ in range(anzahl):
        ort = game.passenderOrt(TIERE[art])
        if ort is not None:
            game.addCreature(TIERE[art], ort, 0)


def _kahleInsel(game):
    """Nach einem Waldbrand: ausgelaugter Boden, das meiste Land ist Wueste, keine wilden Tiere."""
    rng = random.Random(7)
    for _ in range(26):
        x, y = rng.randrange(game.tilenbrx), rng.randrange(game.tilenbry)
        game.gelaendeAendern((x - 3, y - 3), rng.randint(6, 9), DESERT, quelle="Start")
    game.boden[:] = 0.6
    game.pflanzen *= 0.12


def _winter(game):
    game.dauerSaison = 3
    game.wildtiereAussetzen(22)


def _plage(game):
    game.wildtiereAussetzen(8)
    for _ in range(34):
        ort = game.passenderOrt(TIERE["Kaninchen"])
        if ort is not None:
            game.addCreature(TIERE["Kaninchen"], ort, -1)


def _labor(game):
    game.wildtiereAussetzen(20)
    for art in ("Kaninchen", "Käfer", "Ziege", "Doktorfisch"):
        _eigene(game, art, 2)


def _flut(game):
    """Der Meeresspiegel ist gestiegen: Von den Ufern her versinkt Feld um Feld, bis nur noch die halbe Insel uebrig ist."""
    rng = random.Random(3)
    nass = {(x, y): any(SWIMIN[t] > 0 for t in game.tileMatrix[x][y]["Terrain"])
            for x in range(game.tilenbrx) for y in range(game.tilenbry)}
    versunken = []
    ziel = sum(not w for w in nass.values()) // 2
    while ziel > 0:
        ufer = [(x, y) for (x, y), w in nass.items() if not w
                and sum(nass.get((x + dx, y + dy), False) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))) > rng.random() * 3]
        rng.shuffle(ufer)
        for feld in ufer[:ziel]:
            nass[feld] = True
        versunken += ufer[:ziel]
        ziel -= len(ufer[:ziel])
    # die alten Ufer und Fluesse zwischen den versunkenen Feldern gehen mit unter
    ufer = {(x + dx, y + dy) for x, y in versunken for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
    versunken += sorted(f for f in ufer - set(versunken) if nass.get(f))
    game.felderAendern(versunken, COASTWATER, quelle="Start")
    game.wildtiereAussetzen(16)


WASSER = {"Doktorfisch", "Krabbe", "Hai", "Aal", "Frosch", "Biber"}
RAEUBER = {a for a, s in ARTSTATS.items() if s["Rolle"] in ("Jäger", "Spitzenräuber")}

HERAUSFORDERUNGEN = [
    {"id": "start", "name": "Erste Schritte", "tier": "Kaninchen", "map": 1, "runden": 8, "gegner": (), "start": wildnis(14),
     "text": "Lerne Schritt für Schritt, wie ein Ökosystem entsteht: erst Pflanzenfresser, dann ihre Jäger.",
     "tipp": "Folge den Hinweisen des Kaninchens oben auf der Insel.", "anleitung": True, "bisZumSchluss": True,
     "ziele": [("Habe einen Räuber und seine Beute zugleich", verbindungen(1), False),
               ("Gib einer Herde 2 Mutationen", mutationen(2), False),
               ("Erreiche einen Ökosystem-Index von 55", index(55), False)]},
    {"id": "vielfalt", "name": "Insel der Vielfalt", "tier": "Singvogel", "map": 1, "runden": 10, "gegner": (), "start": wildnis(),
     "text": "Zeig, dass auf dieser kleinen Insel Platz für alle ist.",
     "tipp": "Jede Rolle im Nahrungsnetz zählt. Achte darauf, dass keine Art zu häufig wird.",
     "ziele": [("Habe 8 Arten zugleich", arten(8), False), ("Erreiche einen Index von 60", index(60), False),
               ("Erreiche einen Index von 80", index(80), False)]},
    {"id": "kahl", "name": "Nach dem Feuer", "tier": "Biene", "map": 1, "runden": 10, "gegner": (), "start": _kahleInsel,
     "text": "Ein Brand hat die Insel verwüstet. Der Boden ist ausgelaugt, fast alles ist Wüste. Bring das Leben zurück!",
     "tipp": "Aufforsten, Regenzeit, Bienen, Biber und die Mutation Bodenpfleger lassen wieder etwas wachsen.",
     "ziele": [("Bringe 220 Tiere durch", tiere(220), False),
               ("Die Insel ist zu 30 % bewachsen, und du hast 5 Arten", beide(bewachsen(30), arten(5)), False),
               ("Erreiche einen Index von 72", index(72), False)]},
    {"id": "winter", "name": "Ewiger Winter", "tier": "Wolf", "map": 1, "runden": 10, "gegner": (), "start": _winter,
     "text": "Auf dieser Insel wird es nie Frühling. Nur wer sich anpasst, überlebt.",
     "tipp": "Ziegen, Biber und Wölfe mögen es kühl. Im Lauf der Generationen entstehen Schnee-Unterarten.",
     "ziele": [("Bringe 200 Tiere durch", tiere(200), False), ("Lass 3 Schnee-Unterarten entstehen", unterarten(3, ("Schnee",)), False),
               ("Erreiche einen Index von 75", index(75), False)]},
    {"id": "plage", "name": "Kaninchenplage", "tier": "Fuchs", "map": 1, "runden": 8, "gegner": (), "start": _plage, "raeuberZuerst": True,
     "text": "Wilde Kaninchen fressen die Insel kahl. Bring das Gleichgewicht zurück, am besten mit ihren natürlichen Feinden.",
     "tipp": "Füchse, Wölfe und Falken jagen Kaninchen. Mutationen im Pfad Jagd machen sie noch besser.",
     "ziele": [("Höchstens 90 wilde Kaninchen", hoechstensWild("Kaninchen", 90), False),
               ("Habe 5 Räuberarten zugleich", arten(5, RAEUBER), False),
               ("Am Ende: höchstens 20 wilde Kaninchen und ein Index von 60",
                beide(hoechstensWild("Kaninchen", 20), index(60), "Index"), True)]},
    {"id": "labor", "name": "Evolutionslabor", "tier": "Schnecke", "map": 1, "runden": 10, "gegner": (), "start": _labor,
     "text": "Du bekommst Kaninchen, Käfer, Ziegen und Fische. Wie viele neue Unterarten können bei dir entstehen?",
     "tipp": "Fremdes Klima, kleine Herden, die Karte Evolutionsschub und die Mutation Wandelbar beschleunigen die Evolution.",
     "ziele": [("Lass 8 Unterarten entstehen", unterarten(8), False), ("Lass 11 Unterarten entstehen", unterarten(11), False),
               ("Lass 14 Unterarten entstehen", unterarten(14), False)]},
    {"id": "flut", "name": "Land unter", "tier": "Hai", "map": 1, "runden": 10, "gegner": (), "start": _flut,
     "text": "Das Meer ist gestiegen und hat die halbe Insel verschluckt. Erschaffe ein Reich unter Wasser.",
     "tipp": "Doktorfische und Krabben sind die Grundlage, Aale und Haie halten sie im Zaum.",
     "ziele": [("Habe 4 Arten von Wassertieren", arten(4, WASSER), False), ("Habe 100 Wassertiere", tiere(100, WASSER), False),
               ("Habe 10 Haie", tiere(10, {"Hai"}), False)]},
    {"id": "koenig", "name": "Inselkönig", "tier": "Bär", "map": 1, "runden": 12, "gegner": ("Schwer", "Schwer", "Schwer"),
     "start": wildnis(), "text": "Drei starke Gegner und nur eine Insel. Wer baut das beste Ökosystem?",
     "tipp": "Ein hoher Index vervielfacht alle deine Punkte. Setze Räuber dorthin, wo die Gegner viel Beute haben.",
     "ziele": [("Werde mindestens Zweiter", platz(2), True), ("Gewinne", platz(1), True),
               ("Gewinne mit 20 % Vorsprung", platz(1, 1.2), True)]},
]


def nachId(name):
    return next(h for h in HERAUSFORDERUNGEN if h["id"] == name)


# ---------------------------------------------------------------- Gefuehrte Anleitung fuer "Erste Schritte"
def lehrerText(client):
    """Was als Naechstes zu tun ist, abhaengig davon, was gerade auf dem Bildschirm passiert."""
    game = client.game
    runde = game.runde()
    eigene = _bestand(game)
    pflanzenfresser = [a for a in eigene if ARTSTATS[a]["HerbiV"]]
    raeuber = game.oekosystem(0)["ketten"]  # erst wer eigene Beute hat, schliesst die Kette
    mutiert = max((len(t.mutationen) for t in game.livingThings if t.player == 0), default=0)
    if client.inskilltree:
        if not client.freigeschaltet:
            return ("Jede Runde gibt es einen Mutationspunkt. Klicke unten einen leuchtenden Knoten an, zum Beispiel „Robust“. "
                    "Zurück geht es mit Esc.")
        return ("Freigeschaltet! Die Karte „Mutiere“ gibt die Mutation deinen Herden. Ganz oben warten Spezialformen wie Flügel "
                "oder Rudeljagd. Zurück geht es mit Esc.")
    if client.zugpause:
        winter = "Im Winter wächst kaum Futter. " if game.jahreszeitIndex() == 3 else ""
        if client.phase == "steine":
            if runde == 0:
                return ("Willkommen! Lege deine 5 Steine auf Landtiere (Rechtsklick legt alle auf einmal). Je mehr Steine, "
                        "desto mehr Karten dieser Art bekommst du.")
            if not pflanzenfresser:
                return "Du hast noch keine Pflanzenfresser. Lege deine Steine auf Landtiere oder Wassertiere."
            if not raeuber:
                return ("Jetzt brauchst du Räuber zu deiner Beute. Mit Landtieren (Fuchs, Wolf) oder Fliegern (Falke, "
                        "Singvogel) schließt du die Nahrungskette.")
            if not client.freigeschaltet:
                return "Du hast Mutationspunkte! Klicke rechts oben auf „Mutationsbaum“ und schalte etwas frei."
            if mutiert < 2:
                return ("Lege jetzt Steine auf Mutationen und spiele die Karte „Mutiere“. Mutationen vererben sich und breiten "
                        "sich unter Artgenossen aus.")
            if runde == 5:
                return ("Bald kommt der Winter: Es wird 12 Grad kälter. Aufforsten, Regenzeit oder die Mutation „Klimafest“ "
                        "helfen deinen Tieren hindurch.")
            if runde >= 3 and game.oekosystem(0)["index"] < 55:
                return winter + ("Für den letzten Stern brauchst du einen Index von 55. Am schnellsten hilft eine Art, die du noch nicht "
                                 "hast, und eine Rolle, die noch fehlt (Taste N).")
            return winter + "Welche Rolle fehlt deinem Ökosystem noch? Der Tipp unter den Steinen verrät es dir."
        if client.phase == "wahl":
            if not pflanzenfresser:
                return ("Fahre mit der Maus über die Karten: Jedes Tier hat eine Rolle. Beginne mit Pflanzenfressern wie "
                        "Schnecke, Maus oder Kaninchen.")
            if client.freigeschaltet and mutiert < 2 and any(k.type == "Mutiere" for k in client.karten):
                return "Spiele „Mutiere“ und klicke deine größten Herden an. Zwei Mutationen in einer Herde bringen den zweiten Stern."
            return winter + "Wähle bis zu drei Karten. Räuber überleben nur, wenn ihre Beute in der Nähe lebt."
        if client.phase == "fertig":
            return "Alle Karten sind gespielt. Mit „Rückgängig“ kannst du das letzte Tier noch versetzen, sonst beende den Zug."
        if client.mutationWahl is not None:
            return "Wähle eine Mutation. Sie verändert, wie diese Herde lebt, und macht jedes Tier wertvoller."
        if client.aktiveKarte.type in ("Mutiere", "Evolution", "Genfluss"):
            return "Klicke eine deiner Herden an (sie haben einen farbigen Ring). Große Herden vererben die Mutation am schnellsten."
        if client.aktiveKarte.type == "Umwelt":
            return "Klicke auf die Stelle der Insel, an der „%s“ wirken soll." % client.aktiveKarte.desc
        return ("Klicke auf eine grüne Stelle der Insel, um das Tier auszusetzen: Dort passen Klima und Nahrung. Räuber gehören "
                "neben ihre Beute.")
    if game.frames % (FPSGAME * SEKUNDENZUG) < FPSGAME * SEKUNDENZUG * 0.5:
        if game.jahreszeitIndex() == 3:
            return "Winter! Schau, welche Arten schrumpfen. Der Rundenbericht sagt dir, ob Hunger, Kälte oder Räuber schuld sind."
        if runde == 0:
            return "Jetzt läuft die Zeit. Schau zu, wie deine Herden fressen und wachsen. Klicke eine an, um mehr zu erfahren."
        if runde == 1:
            return "Drücke N: Das Nahrungsnetz zeigt, wer wen frisst und welche Rollen dir noch fehlen."
        if runde == 3:
            return ("Die drei runden Knöpfe unten sind Eingriffe: Locke Herden zu dir, lass es regnen oder verscheuche fremde "
                    "Räuber. Jeder kostet einen Funken Kraft.")
        return "Drücke P für die Bestände: Wenn es viele Beutetiere gibt, folgen bald mehr Räuber."
    if runde == 0:
        return "Alle 15 Sekunden gibt es Punkte. Dein Ökosystem-Index vervielfacht sie: Vielfalt, Nahrungsnetz und Balance zählen."
    return "Leertaste hält die Zeit an, 1 bis 3 ändern das Tempo. Nach der Nacht bist du wieder am Zug."
