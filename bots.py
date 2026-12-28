"""KI-Gegner (Bots) fuer Thingymution.

Ein Bot spielt nach denselben Regeln wie ein Mensch: pro Zug verteilt er STEINEANZAHL Steine auf die
Kartenkategorien, zieht HANDKARTEN Karten und spielt ANZAHLKARTENSPIELEN davon aus.
Die Staerken unterscheiden sich nur darin, wie gut der Bot entscheidet:

    Leicht  - verteilt Steine und waehlt Karten zufaellig, setzt Tiere fast blind ab
    Mittel  - Steine auf die Kategorien mit den besten Karten, bewertet Karten (mit viel Zufall), testet ein paar Orte,
              merkt sich waehrend des Spiels, welche Tierarten gut wachsen
    Schwer  - kennt die Tierarten (gemessenes Wachstum aus vielen Partien), plant seine Steine, baut gezielt ein
              Oekosystem mit allen Rollen auf (Index!), setzt Raeuber neben fremde Beute und zielt genau
    Experte - wie Schwer, aber ein gelerntes Wertnetz (ki_netz.py) sagt fuer jeden Ort voraus, wie viele Punkte eine
              Herde dort bis zum Ende bringt

Jeder Bot hat ausserdem einen Charakter (CHARAKTERE) mit Vorlieben, damit sich Gegner unterschiedlich anfuehlen.

Benutzung im Spiel:  bot = Bot(game, player=1, staerke="Schwer");  aktionen = bot.zugMachen()
Bots gegeneinander testen (ohne Fenster):
    python bots.py Leicht Schwer --spiele 3 --minuten 5 --map 1
"""
import json
import os
import sys

if __name__ == "__main__":  # ohne Fenster laufen lassen
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import collections
import math
import random

from gameelements import *
import auftraege
import entscheidungen
import oekologie
from eingriffe import KRAFT_MAX, KRAFT_SEKUNDEN, RADIUS
from skilltrees import skilltreeslug, zweigVon, ZWEIGE, kosten, freischaltbar, naechsteKnoten

STAERKEN = {
    "Leicht": {"steine": "zufall", "kartenwahl": "zufall", "positionen": 4, "rauschen": 0.0,
               "skilltree": "zufall", "zielen": "grob", "innen": False, "lernen": None},
    "Mittel": {"steine": "mittelwert", "kartenwahl": "wert", "positionen": 15, "rauschen": 0.6,
               "skilltree": "breit", "zielen": "mittel", "innen": True, "lernen": "beobachten",
               "zerstoerung": 1},
    "Schwer": {"steine": "plan", "kartenwahl": "wert", "positionen": 25, "rauschen": 0.3,
               "skilltree": "plan", "zielen": "genau", "innen": True, "lernen": "beobachten",
               "zerstoerung": 1, "oeko": True, "wissen": True, "eingreifen": 0.4},
}

# Name, Tier im Portrait, Spruch zu Beginn, Lieblingskategorien (Faktor auf den Kartenwert), Lieblingspfade im Mutationsbaum
CHARAKTERE = [
    {"name": "Flora", "tier": "Biene", "spruch": "Erst die Blumen, dann der Rest!", "liebt": {"Biene": 1.3, "Biber": 1.3,
     "Aufforsten": 1.4, "Regenzeit": 1.4, "Schutzgebiet": 1.3, "Granate": 0.5}, "pfade": ["Gemeinschaft", "Überleben"]},
    {"name": "Rex", "tier": "Wolf", "spruch": "Fressen oder gefressen werden.", "liebt": {"Wolf": 1.35, "Fuchs": 1.25,
     "Bär": 1.3, "Falke": 1.25, "Granate": 1.3}, "pfade": ["Jagd", "Überleben"]},
    {"name": "Marina", "tier": "Hai", "spruch": "Das Meer gehört mir.", "liebt": {"Hai": 1.35, "Doktorfisch": 1.3,
     "Krabbe": 1.25, "Aal": 1.25, "Überflutung": 1.5}, "pfade": ["Überleben", "Evolution"]},
    {"name": "Darwin", "tier": "Schnecke", "spruch": "Mal sehen, wer sich anpasst.", "liebt": {"Mutiere": 1.25,
     "Evolutionsschub": 1.7, "Genfluss": 1.3, "Schnecke": 1.2}, "pfade": ["Evolution", "Überleben"]},
    {"name": "Aria", "tier": "Singvogel", "spruch": "Von oben sieht man alles.", "liebt": {"Singvogel": 1.3, "Falke": 1.3,
     "Geier": 1.35, "Biene": 1.2}, "pfade": ["Flucht", "Jagd"]},
]

# Gemessen in vielen Bot-Partien (python trainieren.py --messen): mittlere Groesse einer Herdenlinie waehrend des restlichen
# Spiels, geteilt durch ihre Startgroesse
WISSEN = {}
_WISSEN_DATEI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resources", "ki_wissen.json")
if os.path.exists(_WISSEN_DATEI):
    with open(_WISSEN_DATEI) as _f:
        WISSEN = json.load(_f)

EINGRIFF_TAKT = 5  # so oft (Spielsekunden) schaut ein Bot, ob sich ein Eingriff lohnt
ARTEN_BEUTE = [a for a, s in ARTSTATS.items() if s["HerbiV"]]  # davon leben am Ende auch die Aasfresser
SPAWNTYPEN = ("Landtier", "Wassertier", "Flieger")
KATEGORIEN = (MUTATIONEN, UMWELT, FLIEGER, LANDTIERE, WASSERTIERE)

def herdenWert(tier):
    return POINTS[tier.desc] * float(tier.popGroesse) * tier.punktwert()


def tempFaktor(stats, tmp):
    # gleiche Formel wie Lebewesen.getRealFitness
    return math.exp(-((tmp - stats["OptimalTemp"]) / stats["Temprange"]) ** 2 / 2 * TEMPANPASSKOEFF)


class Bot:
    def __init__(self, game, player, staerke="Mittel", charakter=None):
        self.game = game
        self.player = player
        self.staerke = staerke
        self.cfg = STAERKEN[staerke]
        self.name = "KI (%s)" % staerke
        self.charakter = charakter or {"name": "KI", "liebt": {}, "pfade": []}
        # gleiche Schnittstelle wie Execute im client, damit karte.spielen(self) funktioniert
        self.tiere = []
        self.mutations_list = []
        self.kraft, self.eingriffSchnitt = 1.0, 0.0
        while len(game.unlockedMutations) <= player:
            game.addPlayer()
        self.skillpunkte = SKILLPUNKTESTART - SKILLPUNKTEPROZUG  # gleiche Regeln wie beim Menschen
        self.breite = game.tilenbrx * 16
        self.hoehe = game.tilenbry * 16
        # Wachstum pro Zug je Tierart (1 = bleibt gleich, None = unbekannt)
        self.wachstum = {art: None for art in TIERE}
        self.schnappschuss = None
        self.auftrag = None  # Geheimauftrag (auftraege.py), setzt der Client

    # ---------------- Hilfen ----------------
    def eigene(self):
        return [t for t in self.game.livingThings if t.alive and t.player == self.player]

    def gegner(self):
        return [t for t in self.game.livingThings if t.alive and t.player not in (self.player, -1)]

    def wert(self, herden):
        return sum(herdenWert(t) for t in herden)

    def rauschen(self, wert):
        r = self.cfg["rauschen"]
        return wert * random.uniform(1 - r, 1 + r) if r else wert

    def skilltreeFreischalten(self):
        """Gibt Mutationspunkte aus (Kosten je Stufe wie beim Menschen)."""
        frei = self.game.unlockedMutations[self.player]
        alle = [(e, i) for e, ebene in enumerate(skilltreeslug) for i in range(len(ebene))]
        while True:
            moeglich = [k for k in alle if freischaltbar(k, frei)]
            if not moeglich:
                return
            modus = self.cfg["skilltree"]
            if modus == "zufall":
                bezahlbar = [k for k in moeglich if kosten(k) <= self.skillpunkte]
                if not bezahlbar:
                    return
                wahl = random.choice(bezahlbar)
            elif modus == "breit":  # immer das Billigste zuerst
                wahl = min(moeglich, key=lambda k: (kosten(k), random.random()))
            else:  # plan: einen Pfad komplett, passend zu den eigenen Tieren; dafuer auch sparen
                wahl = min(moeglich, key=lambda k: (self.zweigRang(k), k[0]))
            if kosten(wahl) > self.skillpunkte:
                return  # sparen
            self.skillpunkte -= kosten(wahl)
            self.game.unlockMutation(wahl, self.player)

    def zweigRang(self, knoten):
        """Reihenfolge der Pfade: zuerst die des Charakters, sonst Ueberleben (viele Raeuber: Jagd)."""
        eigene = self.eigene()
        raeuber = sum(herdenWert(t) for t in eigene if not t.basestats["HerbiV"])
        reihenfolge = ["Jagd", "Überleben"] if raeuber > self.wert(eigene) / 2 else ["Überleben", "Evolution"]
        reihenfolge = ["Überleben"] + self.charakter["pfade"][:1] + reihenfolge + [z["Name"] for z in ZWEIGE]
        return reihenfolge.index(ZWEIGE[zweigVon(knoten)]["Name"])

    # ---------------- Lernen ----------------
    def beobachten(self):
        """Vergleicht die Bestaende aller Spieler mit dem letzten Zug (ohne neu gesetzte Tiere)."""
        pop = collections.Counter()
        for t in self.game.livingThings:
            if t.alive and t.player != -1:
                pop[t.desc] += t.popGroesse
        if self.schnappschuss is not None:
            altPop, altGespawnt = self.schnappschuss
            for art, alt in altPop.items():
                if alt >= 5:
                    neu = self.game.gespawnt.get(art, 0) - altGespawnt.get(art, 0)
                    r = max(0, pop[art] - neu) / alt
                    vorher = self.wachstum[art]
                    self.wachstum[art] = r if vorher is None else 0.5 * vorher + 0.5 * r

    def merken(self):
        pop = collections.Counter()
        for t in self.game.livingThings:
            if t.alive and t.player != -1:
                pop[t.desc] += t.popGroesse
        self.schnappschuss = (pop, dict(self.game.gespawnt))

    def horizont(self):
        """Wie viele Zuege eine Entscheidung noch Punkte bringt (gedeckelt, weil die Schaetzungen ungenau sind)."""
        uebrig = self.game.runden - self.game.frames / (SEKUNDENZUG * FPSGAME)
        return int(max(1, min(8, uebrig)))

    def zukunftsFaktor(self, art):
        """Summe der relativen Herdengroesse ueber die restlichen Zuege (alle Kartenwerte sind 'Punkte bis zum Ende')."""
        if self.cfg.get("wissen") and art in WISSEN:
            return WISSEN[art] * self.horizont()
        r = self.wachstum[art]
        r = 1.0 if r is None else min(r, 1.4)
        return sum(r ** i for i in range(self.horizont()))

    # ---------------- Oekosystem ----------------
    def oekoGewinn(self, dazu, herden):
        """Wie stark der Oekosystem-Faktor steigt, wenn {(Art, Unterart): Tiere} dazukommen."""
        bestand = oekologie.bestandVon(herden, self.player)
        vorher = oekologie.oekoIndex(bestand, ARTSTATS)["faktor"]
        bestand.update(dazu)
        return oekologie.oekoIndex(bestand, ARTSTATS)["faktor"] - vorher, vorher

    def monoFaktor(self, art, dazu):
        """Wie viel von zusaetzlichen Punkten dieser Art nach dem Abzug fuer Monokulturen uebrig bleibt (0 bis 1)."""
        werte = self.game.artenwerte(self.player, POINTS)
        if len(werte) < 3:
            return 1.0  # am Anfang ist jede Art noch ein grosser Anteil
        vorher = oekologie.wertung(werte)
        werte[art] = werte.get(art, 0) + 3 * dazu
        return max(0.1, min(1.0, (oekologie.wertung(werte) - vorher) / (3 * dazu)))

    def vorliebe(self, name):
        """Lieblingskarten des Charakters. In den ersten Runden zaehlt der Geschmack staerker, damit sich die Gegner
        schon in der Eroeffnung unterscheiden."""
        return self.charakter["liebt"].get(name, 1.0) ** (1.4 if self.game.runde() < 4 else 1)

    def auftragsFaktor(self, name):
        """Karten, die dem Geheimauftrag helfen, sind etwas mehr wert, solange er nicht erfuellt ist. Nur etwas: Wer ihm alles
        unterordnet, verliert mehr Punkte, als der Auftrag bringt."""
        if self.auftrag is None or not self.cfg.get("oeko") or not auftraege.kartenHilft(
                self.auftrag, self.game, self.player, name):
            return 1.0
        return 1.0 if self.auftrag["pruefen"](self.game, self.player)[0] else 1.1

    # ---------------- Eingriffe zwischen den Zuegen ----------------
    def eingreifen(self):
        """Kleine Hilfe wie beim Menschen. Die Kraft laedt sich genauso schnell auf; der Bot wartet damit auf einen Moment, der
        besser ist als die bisherigen, statt sie sofort auszugeben. cfg["eingreifen"]: diesen Anteil der Kraft nutzt er."""
        if not self.cfg.get("eingreifen"):
            return None
        self.kraft = min(KRAFT_MAX, self.kraft + self.cfg["eingreifen"] * EINGRIFF_TAKT / KRAFT_SEKUNDEN)
        if self.kraft < 1:
            return None
        bestes, wert = self.besterEingriff()
        gut = wert > 1.2 * self.eingriffSchnitt or self.kraft >= KRAFT_MAX - 0.5
        self.eingriffSchnitt += 0.15 * (wert - self.eingriffSchnitt)
        if bestes is None or not gut:
            return None
        self.kraft -= 1
        self.game.eingreifen(*bestes, self.player)
        return bestes

    def besterEingriff(self):
        eigene = self.eigene()
        bestes, wert = None, 0
        # Regen dort, wo viele eigene hungrige Pflanzenfresser zusammenstehen
        hungrig = [(t.getPos(), herdenWert(t) * min(1, t.hunger / t.getHungerResistence())) for t in eigene if t.basestats["HerbiV"]]
        for pos, _ in hungrig:
            w = sum(n for p, n in hungrig if math.dist(p, pos) < RADIUS)
            if w > wert:
                bestes, wert = ("Regenguss", pos), w
        # Raeuber, die gleich zuschlagen
        jaeger = [t for t in self.game.livingThings if t.player != self.player and t.opferImAuge is not None
                  and t.opferImAuge.alive and t.opferImAuge.player == self.player
                  and math.dist(t.getPos(), t.opferImAuge.getPos()) < RADIUS]
        for t in jaeger:
            pos = t.opferImAuge.getPos()
            w = sum(herdenWert(j.opferImAuge) * min(1, 2 * j.popGroesse / j.opferImAuge.popGroesse)
                    for j in jaeger if math.dist(j.getPos(), pos) < RADIUS)
            if w > wert:
                bestes, wert = ("Verscheuchen", pos), w
        for t in eigene:  # hungrige Jaeger ohne Beute in Sicht zur naechsten fremden Herde locken
            if t.opferImAuge is None and t.fleischfresser and t.hunger > 0.5 * t.getHungerResistence():
                beute = [b for b in self.game.livingThings if b.alive and b.player != self.player and b.desc in t.getAttackList()
                         and math.dist(b.getPos(), t.getPos()) < RADIUS and t.erreichbar(b.getPos())]
                w = 0.5 * herdenWert(t)
                if beute and w > wert:
                    bestes, wert = ("Locken", min(beute, key=lambda b: math.dist(b.getPos(), t.getPos())).getPos()), w
        return bestes, wert

    # ---------------- Orte bewerten ----------------
    def terrainOk(self, tierKlasse, pos):
        x, y = pos
        if not (0 <= x < self.breite and 0 <= y < self.hoehe):
            return False
        terrain = self.game.getTerrain(pos)
        v = tierKlasse.basestats["ValidTerrains"]
        return (v == "all" or terrain in v) and SWIMIN[terrain] <= tierKlasse.basestats["Swim"]

    def ortBewerten(self, tierKlasse, pos, herden):
        """Wie gut eine Herde dieser Art hier ueberleben/wachsen wuerde (0 = gar nicht)."""
        if not self.terrainOk(tierKlasse, pos):
            return 0
        stats = tierKlasse.basestats
        guete = 1.0
        if self.cfg["innen"]:  # nicht direkt an die Grenze zu verbotenem Gelaende setzen
            rand = sum(not self.terrainOk(tierKlasse, (pos[0] + 24 * math.cos(a), pos[1] + 24 * math.sin(a)))
                       for a in (0, 1.57, 3.14, 4.71))
            guete *= 1 - 0.2 * rand
        tile = getTile(pos)
        guete *= tempFaktor(stats, self.game.getTemp(self.game.getTerrain(pos), tile))
        # Nahrung
        nahrung = 0
        if stats["HerbiV"]:
            pflanzen = [float(self.game.getPflanzenEssen((x, y)))
                        for x in range(max(0, tile[0] - 2), min(self.game.tilenbrx, tile[0] + 3))
                        for y in range(max(0, tile[1] - 2), min(self.game.tilenbry, tile[1] + 3))]
            nahrung += min(1, sum(pflanzen) / len(pflanzen))
        if stats["CarniV"] and stats["Targets"]:
            beute = sum(t.popGroesse for t in herden
                        if t.desc in stats["Targets"] and math.dist(t.getPos(), pos) < 120)
            # andere Raeuber in der Naehe, die dieselbe Beute fressen, teilen sich das Futter
            konkurrenten = sum(t.popGroesse for t in herden if t.basestats["CarniV"] and t.desc != tierKlasse.desc
                               and set(t.basestats["Targets"]) & set(stats["Targets"]) and math.dist(t.getPos(), pos) < 120)
            konkurrenten += sum(t.popGroesse for t in herden if t.desc == tierKlasse.desc and math.dist(t.getPos(), pos) < 120)
            beute = max(0, beute - 3 * konkurrenten)
            nahrung += min(1, beute / (3 * stats["Startpop"]))
        if stats.get("Aasfresser") and not stats["HerbiV"]:  # Geier fliegen weit, sie brauchen nur eine lebendige Insel
            nahrung += min(1, len(herden) / 60)
        guete *= (0.2 if stats["HerbiV"] else 0.05) + nahrung  # reine Raeuber ohne Beute verhungern
        # Gefahr durch Raeuber in der Naehe
        gefahr = sum(t.popGroesse for t in herden
                     if tierKlasse.desc in t.basestats["Targets"] and math.dist(t.getPos(), pos) < 150)
        guete /= 1 + gefahr / (2 * stats["Startpop"])
        # Konkurrenz um Pflanzen
        if stats["HerbiV"]:
            fresser = sum(t.popGroesse for t in herden if t.basestats["HerbiV"] and math.dist(t.getPos(), pos) < 60)
            guete /= 1 + fresser / 40
        return guete

    def kandidaten(self, tierKlasse, herden):
        n = self.cfg["positionen"]
        orte = [(random.uniform(0, self.breite), random.uniform(0, self.hoehe)) for _ in range(n)]
        if self.cfg["zielen"] != "grob":
            stats = tierKlasse.basestats
            # Raeuber: neben Beute suchen (am liebsten neben der des Gegners)
            beute = [t for t in herden if t.desc in stats["Targets"]]
            if self.cfg["zielen"] == "genau":
                beute.sort(key=lambda t: (t.player == self.player, -t.popGroesse))
            for t in beute[:n // 3]:
                orte.append((t.posx + random.uniform(-40, 40), t.posy + random.uniform(-40, 40)))
            # gute bisherige Orte der eigenen Art
            for t in [t for t in herden if t.player == self.player and t.desc == tierKlasse.desc][:n // 5]:
                orte.append((t.posx + random.uniform(-80, 80), t.posy + random.uniform(-80, 80)))
        return orte

    def besterOrt(self, tierKlasse, herden):
        bester, besteGuete = None, 0
        for pos in self.kandidaten(tierKlasse, herden):
            if self.cfg["zielen"] == "grob":  # Leicht: nimmt den ersten Ort, an dem das Tier nicht sofort stirbt
                if self.terrainOk(tierKlasse, pos):
                    return pos, 0.5
                continue
            g = self.ortBewerten(tierKlasse, pos, herden)
            if g > besteGuete:
                bester, besteGuete = pos, g
        return bester, besteGuete

    # ---------------- Karten bewerten ----------------
    def granatenZiel(self, herden):
        """Tile (links oben) fuer die 4x4-Granate, an der am meisten gegnerischer Wert stirbt."""
        alt = [t for t in herden if self.game.frames - t.geboren > 0]
        feinde = sorted((t for t in alt if t.player not in (self.player, -1)), key=herdenWert, reverse=True)
        if not feinde:
            return None, 0
        modus = self.cfg["zielen"]
        if modus == "grob":
            t = random.choice(feinde)
            return (t.tile[0] - 2, t.tile[1] - 2), herdenWert(t) * 0.5
        versaetze = [(-2, -2)] if modus == "mittel" else [(dx, dy) for dx in range(-3, 1) for dy in range(-3, 1)]
        bestesZiel, besterWert = None, 0
        for t in feinde[:5 if modus == "mittel" else 20]:
            for dx, dy in versaetze:
                ziel = (t.tile[0] + dx, t.tile[1] + dy)
                w = sum(herdenWert(h) * (1 if h.player != self.player else -1.5)
                        for h in alt if pInRect(h.tile, (ziel[0], ziel[1], 4, 4)))
                if w > besterWert:
                    bestesZiel, besterWert = ziel, w
        return bestesZiel, besterWert

    def flaechenZiel(self, herden, groesse, wertVon):
        """Bestes Feld (links oben) fuer eine Flaechenkarte: Summe von wertVon(herde) ueber alle Herden im Bereich."""
        kandidaten = sorted((t for t in herden if wertVon(t) > 0), key=wertVon, reverse=True)
        if not kandidaten:
            return None, 0
        if self.cfg["zielen"] == "grob":
            t = random.choice(kandidaten)
            return (t.tile[0] - groesse // 2, t.tile[1] - groesse // 2), wertVon(t) * 0.5
        versaetze = [(-(groesse // 2), -(groesse // 2))] if self.cfg["zielen"] == "mittel" else \
            [(dx, dy) for dx in range(-groesse + 1, 1) for dy in range(-groesse + 1, 1)]
        bestesZiel, besterWert = None, 0
        for t in kandidaten[:5 if self.cfg["zielen"] == "mittel" else 15]:
            for dx, dy in versaetze:
                ziel = (t.tile[0] + dx, t.tile[1] + dy)
                w = sum(wertVon(h) for h in herden if pInRect(h.tile, (ziel[0], ziel[1], groesse, groesse)))
                if w > besterWert:
                    bestesZiel, besterWert = ziel, w
        return bestesZiel, besterWert

    def zielFuer(self, karte, herden):
        """(Ziel, Wert) fuer Karten mit Zielfeld: Granate und die Gelaendekarten."""
        eigen = lambda t: t.player == self.player
        feind = lambda t: t.player not in (self.player, -1)
        landtier = lambda t: t.basestats["Swim"] == 0 and not t.imFlug
        if isinstance(karte, Granade):
            return self.granatenZiel(herden)
        if isinstance(karte, Aufforsten):  # mehr Futter fuer eigene Pflanzenfresser
            return self.flaechenZiel(herden, 4, lambda t: herdenWert(t) * 0.3 * (
                1 if eigen(t) else -1 if feind(t) else 0) if t.basestats["HerbiV"] and landtier(t) else 0)
        if isinstance(karte, Duerre):  # Futter der gegnerischen Pflanzenfresser weg
            return self.flaechenZiel(herden, 5, lambda t: herdenWert(t) * 0.3 * (
                1 if feind(t) else -1.3 if eigen(t) else 0) if t.basestats["HerbiV"] and landtier(t) else 0)
        if isinstance(karte, Ueberflutung):  # Landtiere im Bereich ertrinken
            return self.flaechenZiel(herden, 3, lambda t: herdenWert(t) * (
                1 if feind(t) else -1.5 if eigen(t) else 0) if landtier(t) else 0)
        if isinstance(karte, Seuche):  # grosse, dichte Bestaende des Gegners
            return self.flaechenZiel(herden, 5, lambda t: herdenWert(t) * 0.35 * t.anfaelligkeit() * (
                1 if feind(t) else -1.5 if eigen(t) else 0))
        if isinstance(karte, Schutzgebiet):  # eigene Beutetiere, die gerade bejagt werden
            gejagt = {id(t.opferImAuge) for t in herden if t.opferImAuge is not None}
            return self.flaechenZiel(herden, 7, lambda t: herdenWert(t) * (0.35 if id(t) in gejagt else 0.06) * (
                1 if eigen(t) and t.basestats["HerbiV"] else 0))
        return None, 0

    def spawnWert(self, karte, herden):
        """Erwartete Punkte der Tiere selbst bis zum Ende (ohne Oekosystem-Faktor) und die Guete des besten Orts."""
        klasse = TIERE[karte.art]
        pos, guete = self.besterOrt(klasse, herden)
        if pos is None:
            return 0, 0
        return POINTS[karte.art] * klasse.basestats["Startpop"] * karte.anz * guete * self.zukunftsFaktor(karte.art), guete

    def kartenWert(self, karte, herden):
        """Erwartete Punkte bis zum Ende, wenn diese Karte jetzt gespielt wird."""
        if karte.type in SPAWNTYPEN:
            wert, guete = self.spawnWert(karte, herden)
            if wert <= 0:
                return 0
            basis = self.wert([t for t in herden if t.player == self.player])
            if self.cfg.get("oeko"):  # was die Art fuer das ganze Oekosystem bringt
                anzahl = TIERE[karte.art].basestats["Startpop"] * karte.anz
                gewinn, faktor = self.oekoGewinn({(karte.art, None): anzahl}, herden)
                wert = wert * self.monoFaktor(karte.art, POINTS[karte.art] * anzahl) * (faktor + gewinn) + basis * gewinn * self.horizont() * min(1, 0.4 + guete)
            elif karte.art not in {t.desc for t in herden if t.player == self.player}:
                wert += basis * 0.08 * self.horizont()
            stats = TIERE[karte.art].basestats
            if self.cfg.get("oeko") and self.game.runde() < 4 and not stats["HerbiV"] and not any(
                    t.player == self.player and t.desc in (stats["Targets"] or ARTEN_BEUTE) for t in herden):
                wert *= 0.25  # Eroeffnung: erst die Beute, dann der Jaeger
            return wert * self.vorliebe(karte.art) * self.auftragsFaktor(karte.art)
        eigene = sorted((t for t in herden if t.player == self.player), key=herdenWert, reverse=True)
        faktor = self.game.oekosystem(self.player)["faktor"] if self.cfg.get("oeko") else 1
        if karte.type == "Mutiere":
            frei = self.game.unlockedMutations[self.player]
            ziele = [t for t in eigene if naechsteKnoten(t.mutationen, frei)][:karte.targetNbr]
            return self.cfg.get("mutationen", 0.6) * self.wert(ziele) * self.horizont() * faktor * self.vorliebe("Mutiere") * self.auftragsFaktor("Mutiere")
        if karte.type == "Evolution":
            wert = 0.15 * self.wert(eigene[:karte.targetNbr]) * self.horizont() * faktor
            if self.cfg.get("oeko"):  # neue Unterarten zaehlen im Index
                reif = [t for t in eigene if self.fastUnterart(t)][:karte.targetNbr]
                gewinn, _ = self.oekoGewinn({(t.desc, "neu%i" % k): t.popGroesse for k, t in enumerate(reif)}, herden)
                wert += self.wert(eigene) * gewinn * self.horizont() * 0.9
            return wert * self.vorliebe("Evolutionsschub") * self.auftragsFaktor("Evolutionsschub")
        if karte.type == "Genfluss":
            _, gewinn = self.genflussZiel(eigene)
            return 0.6 * self.cfg.get("mutationen", 0.6) * gewinn * self.horizont() * faktor * self.vorliebe("Genfluss")
        if karte.type == "Umwelt":
            feinde = [t for t in herden if t.player not in (self.player, -1)]
            h = min(self.horizont(), self.cfg.get("zerstoerung", 99))
            if karte.targeting == "TILE":
                ziel, wert = self.zielFuer(karte, herden)
                kurz = isinstance(karte, (Granade, Ueberflutung, Seuche, Schutzgebiet))
                return wert * (h if kurz else self.horizont()) * self.vorliebe(karte.desc)
            if isinstance(karte, Regenzeit):  # mehr Futter fuer alle: lohnt sich, wenn man selbst die Weiden besitzt
                fresser = [t for t in herden if t.basestats["HerbiV"]]
                eigen = self.wert([t for t in fresser if t.player == self.player])
                hunger = sum(t.hunger > 0.6 for t in fresser) / max(1, len(fresser))
                return (eigen - 0.5 * self.wert([t for t in fresser if t in feinde])) * 0.5 * hunger * self.vorliebe(karte.desc)
            if isinstance(karte, Meteorshower):  # trifft jede Herde mit 1/DEADDUDESMETEOR
                return (self.wert(feinde) - self.wert(eigene)) / DEADDUDESMETEOR * h
            if isinstance(karte, (Heatwave, Coolwave)):
                if not self.game.welleMoeglich():
                    return 0  # diese Runde gab es schon eine Welle
                delta = HEATWAVEAMOUNT if isinstance(karte, Heatwave) else -COOLWAVEAMOUNT
                dauer = HEATWAVEDURATION if isinstance(karte, Heatwave) else COOLWAVEDURATION
                wert = 0
                for t in eigene + feinde:
                    tmp = self.game.getTemp(t.terrain, t.tile)
                    aenderung = (tempFaktor(t.stats, tmp + delta) - tempFaktor(t.stats, tmp)) * dauer
                    wert += herdenWert(t) * aenderung * (1 if t.player == self.player else -1)
                return wert
        return 0

    # ---------------- Mutationen ----------------
    def fastUnterart(self, t):
        """Reicht ein Evolutionsschub (+1,6) fuer eine neue Unterart?"""
        staerkstes = max(abs(g) for g in t.gene)
        return t.unterart is None and t.popGroesse >= oekologie.UNTERART_HERDE and staerkstes + 1.6 >= oekologie.UNTERART_AB

    def genflussZiel(self, eigene):
        """(Herde, Wert der Artgenossen in der Naehe, die dadurch neue Mutationen bekommen)."""
        beste, besterWert = None, 0
        for q in [t for t in eigene if t.mutationen][:12]:
            w = sum(herdenWert(t) * len(set(q.mutationen) - set(t.mutationen)) for t in eigene
                    if t.desc == q.desc and t is not q and math.dist(t.getPos(), q.getPos()) < 12 * 16)
            if w > besterWert:
                beste, besterWert = q, w
        return beste, besterWert

    def mutationWaehlen(self, tier):
        """Aus der gezogenen Auswahl die Mutation, die zu dieser Herde passt."""
        auswahl = self.game.mutationsAuswahl(tier.id, self.player)
        if not auswahl or not self.cfg.get("oeko"):
            return None  # zufaellig
        jaeger = bool(tier.basestats["Targets"]) and not tier.basestats["HerbiV"]
        gejagt = any(True for _ in self.game.raeuberVon(tier.desc))
        teuer = POINTS[tier.desc] >= 11
        landtier = tier.basestats["Swim"] == 0 and not tier.canFly()
        artgenossen = sum(t.desc == tier.desc for t in self.eigene())
        nutzen = {"robust": 7, "genuegsam": 6, "flink": 5 if gejagt or jaeger else 3, "schlau": 6,
                  "scharfsinnig": 6 if jaeger else 1, "stark": 5 if jaeger or gejagt else 1, "wandelbar": 4, "klimafest": 4,
                  "abwehr": 4 if tier.popGroesse > 20 else 2, "duenger": 3,
                  "kinderreich": 7 if not teuer else 5, "riese": 8 if teuer else 5, "fluegel": 6 if landtier and gejagt else 1,
                  "giftig": 7 if gejagt else 1, "gefraessig": 7 if jaeger else 1,
                  "rudel": 8 if jaeger and artgenossen >= 3 else 3 if jaeger else 0,
                  "amphibisch": 3 if landtier else 0, "allesfresser": 7 if jaeger else 3,
                  "symbiose": 6, "leuchtend": 5 if gejagt else 2}
        return max(auswahl, key=lambda k: nutzen.get(skilltreeslug[k[0]][k[1]]["Mutation"]["Name"], 2))

    # ---------------- Zug ----------------
    def steineVerteilen(self, herden):
        modus = self.cfg["steine"]
        steine = [0] * len(ZUGBUTTONS)
        if modus == "zufall":
            for _ in range(STEINEANZAHL):
                steine[random.randrange(len(steine))] += 1
        elif modus == "mittelwert":  # 3 Steine auf die Kategorie mit dem besten Durchschnittswert, 2 auf die zweite
            wert = {kat: sum(max(0, self.kartenWert(k(), herden)) for k in KARTEN_VORHANDEN[kat]) / len(KARTEN_VORHANDEN[kat])
                    for kat in KATEGORIEN}
            reihenfolge = sorted(wert, key=lambda kat: self.rauschen(wert[kat]), reverse=True)
            steine[reihenfolge[0]] += 3
            steine[reihenfolge[1]] += 2
        else:  # plan: verschiedene Verteilungen durchprobieren und Haende simulieren
            steine = self.steinePlanen(herden)
        return steine

    def steinePlanen(self, herden, haende=40):
        """Waehlt die Steinverteilung, bei der die besten ANZAHLKARTENSPIELEN Karten einer
        zufaelligen Hand im Schnitt am meisten wert sind."""
        wert = {k: max(0, self.kartenWert(k(), herden)) for kat in KATEGORIEN for k in KARTEN_VORHANDEN[kat]}
        verteilungen = []
        for a in KATEGORIEN:
            v = [0] * len(ZUGBUTTONS); v[a] = STEINEANZAHL
            verteilungen.append(v)
            for b in KATEGORIEN:
                if b != a:
                    for n in range(1, STEINEANZAHL // 2 + 1):
                        v = [0] * len(ZUGBUTTONS); v[a] = STEINEANZAHL - n; v[b] = n
                        verteilungen.append(v)
        beste, besterWert = verteilungen[0], -1
        for v in verteilungen:
            gewichte = [STONEGEWICHTUNG * n + 1 for n in v]
            summe = 0
            for _ in range(haende):
                kats = random.choices(range(len(v)), gewichte, k=HANDKARTEN)
                hand = kartenZiehen(kats)
                # die zweite gleiche Karte bringt weniger als die erste
                werte = sorted((wert[k] * (0.75 if k in hand[:i] else 1) for i, k in enumerate(hand)), reverse=True)
                summe += sum(werte[:ANZAHLKARTENSPIELEN])
            if summe > besterWert:
                beste, besterWert = v, summe
        return beste

    def doevent(self, event, targets=None):  # wird von den Umweltkarten aufgerufen
        EVENTS[event](self.game, targets)

    def karteSpielen(self, karte, herden):
        if karte.type in SPAWNTYPEN:
            self.tiere = []
            karte.spielen(self)
            klasse = TIERE[karte.art]
            pos, _ = self.besterOrt(klasse, herden)
            if pos is None:
                return "findet keinen Platz für %s" % karte.art
            for art in self.tiere:
                ziel = (pos[0] + random.uniform(-16, 16), pos[1] + random.uniform(-16, 16))
                if not self.terrainOk(klasse, ziel):
                    ziel = pos
                self.game.addCreature(TIERE[art], ziel, self.player)
            return "setzt %ix %s" % (len(self.tiere), karte.art)
        eigene = sorted(self.eigene(), key=herdenWert, reverse=True)
        if karte.type == "Mutiere":
            frei = self.game.unlockedMutations[self.player]
            if self.cfg.get("oeko"):
                eigene = [t for t in eigene if naechsteKnoten(t.mutationen, frei)] or eigene
            texte = [self.game.mutate(t.id, self.player, self.mutationWaehlen(t)) for t in eigene[:karte.targetNbr]]
            return "mutiert " + (", ".join(texte) if texte else "nichts: keine Herde da")
        if karte.type == "Evolution":
            ziele = ([t for t in eigene if self.fastUnterart(t)] + eigene)[:karte.targetNbr]
            texte = [self.game.evolutionsschub(t.id, self.player) for t in ziele]
            return "Evolutionsschub: " + (", ".join(texte) if texte else "keine Herde da")
        if karte.type == "Genfluss":
            ziel = self.genflussZiel(eigene)[0] or (eigene[0] if eigene else None)
            return "Genfluss verpufft" if ziel is None else "%s: %s" % (ziel.desc, self.game.genfluss(ziel.id, self.player))
        if karte.type == "Umwelt":
            name = karte.desc
            if karte.targeting == "TILE":
                ziel, _ = self.zielFuer(karte, herden)
                if ziel is None:
                    return "%s verpufft" % name
                karte.spielen(self, [ziel])
                return name
            karte.spielen(self)
            return name
        return karte.desc

    def mutationspunktGeben(self):
        self.skillpunkte += 1

    def entscheiden(self):
        """Dieselben Entscheidungen wie beim Menschen (entscheidungen.py); Leicht und Mittel waehlen auf gut Glueck."""
        if not entscheidungen.faellig(self.game.runde()):
            return
        e = entscheidungen.entscheidungFuer(self.game, self.player)
        if e:
            wahl = max(e["wahl"], key=lambda w: w[3]) if self.cfg.get("oeko") else random.choice(e["wahl"])
            wahl[2](self)

    def zugMachen(self):
        """Spielt einen kompletten Zug und gibt eine Liste mit Beschreibungen der Aktionen zurueck."""
        if self.cfg["lernen"]:
            self.beobachten()
        self.skillpunkte += SKILLPUNKTEPROZUG
        self.entscheiden()
        self.skilltreeFreischalten()
        herden = [t for t in self.game.livingThings if t.alive]
        hand = handkarten(self.steineVerteilen(herden))
        aktionen = []
        for _ in range(min(ANZAHLKARTENSPIELEN, len(hand))):
            herden = [t for t in self.game.livingThings if t.alive]
            if self.cfg["kartenwahl"] == "zufall":
                karte = random.choice(hand)
            else:
                karte = max(hand, key=lambda k: self.rauschen(self.kartenWert(k, herden)))
                if self.kartenWert(karte, herden) <= 0:
                    break  # keine Karte bringt etwas (z.B. nur Hitze-/Kaeltewellen): Zug lieber beenden
            hand.remove(karte)
            aktionen.append(self.karteSpielen(karte, herden))
        if self.cfg["lernen"]:
            self.merken()
        return aktionen


class Faustregel(Bot):
    """Massstab fuer die anderen Bots, im Spiel nicht waehlbar: nur Tierkarten, immer die Art, von der er am wenigsten hat,
    Raeuber neben Beute. Keine Mutationen, keine Umweltkarten, keine Eingriffe. Wer gut spielt, muss ihn klar schlagen."""

    def __init__(self, game, player):
        Bot.__init__(self, game, player, "Leicht")
        self.name = "Faustregel"

    def zugMachen(self):
        steine = [0] * len(ZUGBUTTONS)
        steine[(LANDTIERE, WASSERTIERE, FLIEGER)[self.game.runde() % 3]] = STEINEANZAHL
        hand = [k for k in handkarten(steine) if k.type in SPAWNTYPEN]
        for _ in range(min(ANZAHLKARTENSPIELEN, len(hand))):
            bestand = collections.Counter()
            for t in self.eigene():
                bestand[t.desc] += t.popGroesse
            karte = min(hand, key=lambda k: bestand[k.art])
            hand.remove(karte)
            klasse = TIERE[karte.art]
            for _ in range(karte.anz):
                orte = [o for o in (self.game.passenderOrt(klasse) for _ in range(12)) if o]
                if orte:
                    self.game.addCreature(klasse, max(orte, key=lambda o: sum(
                        t.popGroesse for t in self.game.livingThings
                        if t.desc in klasse.basestats["Targets"] and math.dist(t.getPos(), o) < 120)), self.player)
        return []


def eingriffeDerBots(game, bots):
    """Nach jedem Spielschritt aufrufen."""
    if bots and game.frames % (EINGRIFF_TAKT * FPSGAME) == 0:
        for bot in bots:
            bot.eingreifen()


def erstelleBot(game, player, staerke, charakter=None):
    """Leicht/Mittel/Schwer = Regel-Bots oben, Experte = Schwer + gelerntes Wertnetz (ki_netz.py)."""
    if staerke == "Faustregel":
        return Faustregel(game, player)
    if staerke == "Experte":
        from ki_netz import NetzBot
        return NetzBot(game, player, charakter)
    return Bot(game, player, staerke, charakter)


# ---------------- Bots gegeneinander (ohne Fenster) ----------------
def simuliere(staerken, mapNr=1, minuten=22.5, ausgabe=True):
    game = Game(mapNr)
    bots = [erstelleBot(game, i, s) for i, s in enumerate(staerken)]
    auftrag = auftraege.verteilen(len(bots))
    for bot, a in zip(bots, auftrag):
        bot.auftrag = a
    gehalten = [0] * len(bots)
    game.wildtiereAussetzen()
    punkte = [0] * len(bots)
    ende = int(minuten * 60 * FPSGAME)
    while game.frames < ende:
        if game.frames % (FPSGAME * SEKUNDENZUG) == 0:
            for bot in bots:
                bot.zugMachen()
        game.step()
        eingriffeDerBots(game, bots)
        game.retrieveNotifications()
        if game.frames % (FPSGAME * SEKUNDENPUNKTE) == 0:
            for i, p in enumerate(game.getpoints(len(bots), POINTS)):
                punkte[i] += p
        if auftraege.wirdGezaehlt(game.frames, game.runden):
            for i, a in enumerate(auftrag):
                gehalten[i] += a["pruefen"](game, i)[0]
    punkte = [p + auftraege.bonus(p, n) for p, n in zip(punkte, gehalten)]
    if ausgabe:
        print("  " + "  ".join("%s: %i" % (b.name, p) for b, p in zip(bots, punkte)))
    return punkte


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Bots gegeneinander spielen lassen")
    parser.add_argument("staerken", nargs="*", default=["Leicht", "Mittel", "Schwer"], choices=list(STAERKEN) + ["Experte", "Faustregel"])
    parser.add_argument("--spiele", type=int, default=3)
    parser.add_argument("--minuten", type=float, default=22.5)
    parser.add_argument("--map", type=int, default=1, help="1 = Kleine Insel, 0 = Grosse Insel")
    args = parser.parse_args()
    siege = [0] * len(args.staerken)
    for n in range(args.spiele):
        print("Spiel %i:" % (n + 1))
        p = simuliere(args.staerken, args.map, args.minuten)
        siege[p.index(max(p))] += 1
    print("Siege: " + ", ".join("%s %i" % (s, w) for s, w in zip(args.staerken, siege)))
