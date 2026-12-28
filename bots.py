"""KI-Gegner (Bots) fuer Thingymution.

Ein Bot spielt nach denselben Regeln wie ein Mensch: pro Zug verteilt er STEINEANZAHL Steine auf die
Kartenkategorien, zieht HANDKARTEN Karten und spielt ANZAHLKARTENSPIELEN davon aus.
Die Staerken unterscheiden sich nur darin, wie gut der Bot entscheidet:

    Leicht  - verteilt Steine und waehlt Karten zufaellig, setzt Tiere fast blind ab, lernt nichts
    Mittel  - Steine auf die Kategorien mit den besten Karten, bewertet Karten (mit viel Zufall), testet ein paar Orte,
              merkt sich waehrend des Spiels, welche Tierarten gut wachsen
    Schwer  - testet vor dem Spiel in einer Probe-Simulation, welche Tiere auf dieser Karte ueberleben,
              plant die Steine nach Spielstand, nimmt immer die beste Karte, sucht gute Orte,
              setzt Raeuber neben fremde Beute, wirft Granaten auf die groessten gegnerischen Herden

Benutzung im Spiel:  bot = Bot(game, player=1, staerke="Schwer");  aktionen = bot.zugMachen()
Bots gegeneinander testen (ohne Fenster):
    python bots.py Leicht Schwer --spiele 3 --minuten 5 --map 1
"""
import os
import sys

if __name__ == "__main__":  # ohne Fenster laufen lassen
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import collections
import contextlib
import io
import math
import random

from gameelements import *
from skilltrees import skilltreeslug, ZWEIGE, kosten, freischaltbar

STAERKEN = {
    "Leicht": {"steine": "zufall", "kartenwahl": "zufall", "positionen": 4, "rauschen": 0.0,
               "skilltree": "zufall", "zielen": "grob", "innen": False, "lernen": None},
    "Mittel": {"steine": "mittelwert", "kartenwahl": "wert", "positionen": 15, "rauschen": 0.6,
               "skilltree": "breit", "zielen": "mittel", "innen": True, "lernen": "beobachten",
               "zerstoerung": 1},
    "Schwer": {"steine": "plan", "kartenwahl": "wert", "positionen": 50, "rauschen": 0.0,
               "skilltree": "plan", "zielen": "genau", "innen": True, "lernen": "testen",
               "zerstoerung": 1},  # Granate/Meteor nur fuer 1 Zug werten: gemessen gleich stark, baut aber mehr
}

SPAWNTYPEN = ("Landtier", "Wassertier", "Flieger")
KATEGORIEN = (MUTATIONEN, UMWELT, FLIEGER, LANDTIERE, WASSERTIERE)
EVENTNAMEN = {Meteorshower: "Meteorschauer", Heatwave: "Hitzewelle", Coolwave: "Kältewelle", Granade: "Granate",
              Aufforsten: "Aufforsten", Duerre: "Dürre", Ueberflutung: "Überflutung"}


def herdenWert(tier):
    return POINTS[tier.desc] * tier.popGroesse


def tempFaktor(stats, tmp):
    # gleiche Formel wie Lebewesen.getRealFitness
    return math.exp(-((tmp - stats["OptimalTemp"]) / stats["Temprange"]) ** 2 / 2 * TEMPANPASSKOEFF)


class Bot:
    def __init__(self, game, player, staerke="Mittel"):
        self.game = game
        self.player = player
        self.staerke = staerke
        self.cfg = STAERKEN[staerke]
        self.name = "KI (%s)" % staerke
        # gleiche Schnittstelle wie Execute im client, damit karte.spielen(self) funktioniert
        self.tiere = []
        self.mutations_list = []
        while len(game.unlockedMutations) <= player:
            game.addPlayer()
        self.skillpunkte = SKILLPUNKTESTART - SKILLPUNKTEPROZUG  # gleiche Regeln wie beim Menschen
        self.breite = game.tilenbrx * 16
        self.hoehe = game.tilenbry * 16
        # Wachstum pro Zug je Tierart (1 = bleibt gleich, None = unbekannt)
        self.wachstum = {art: None for art in TIERE}
        self.schnappschuss = None
        if self.cfg["lernen"] == "testen":
            self.probeSimulation()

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
                wahl = min(moeglich, key=lambda k: (self.zweigRang(k[1]), k[0]))
            if kosten(wahl) > self.skillpunkte:
                return  # sparen
            self.skillpunkte -= kosten(wahl)
            self.game.unlockMutation(wahl, self.player)

    def zweigRang(self, zweig):
        eigene = self.eigene()
        raeuber = sum(herdenWert(t) for t in eigene if not t.basestats["HerbiV"])
        reihenfolge = ["Jagd", "Überleben", "Flucht"] if raeuber > self.wert(eigene) / 2 else ["Überleben", "Flucht", "Jagd"]
        return reihenfolge.index(ZWEIGE[zweig]["Name"])

    # ---------------- Lernen ----------------
    _probeCache = {}  # mapNr -> gemessenes Wachstum (die Probe ist teuer und haengt nur von der Karte ab)

    _probeCache = {}  # mapNr -> gemessenes Wachstum der Pflanzenfresser

    def probeSimulation(self, sekunden=90, herdenProArt=3):
        """Setzt von jeder Pflanzen fressenden Art ein paar Herden auf eine Kopie der Karte und misst,
        wie sie wachsen (eine gemeinsame Simulation, damit es schnell geht). Raeuber werden nicht getestet:
        ihr Wachstum haengt von der Beute im echten Spiel ab (siehe ortBewerten)."""
        if self.game.mapNr in Bot._probeCache:  # haengt nur von der Karte ab
            self.wachstum.update(Bot._probeCache[self.game.mapNr])
            return
        zuege = sekunden / SEKUNDENZUG
        probe = Game(self.game.mapNr)
        start = collections.Counter()
        with contextlib.redirect_stdout(io.StringIO()):
            for art, klasse in TIERE.items():
                if not klasse.basestats["HerbiV"]:
                    continue
                for _ in range(herdenProArt):
                    pos, _ = self.besterOrt(klasse, [])
                    if pos is not None:
                        probe.addCreature(klasse, pos, 0)
                        start[art] += klasse.basestats["Startpop"]
            for _ in range(int(sekunden * FPSGAME)):
                probe.step()
        ende = collections.Counter()
        for t in probe.livingThings:
            ende[t.desc] += t.popGroesse
        for art, n in start.items():
            self.wachstum[art] = (max(ende[art], 0.02 * n) / n) ** (1 / zuege)
        Bot._probeCache[self.game.mapNr] = {art: self.wachstum[art] for art in start}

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
        uebrig = (GAMELENGTH * FPSGAME - self.game.frames) / (SEKUNDENZUG * FPSGAME)
        return int(max(1, min(8, uebrig)))

    def zukunftsFaktor(self, art):
        """Summe der relativen Herdengroesse ueber die restlichen Zuege (alle Kartenwerte sind 'Punkte bis zum Ende')."""
        r = self.wachstum[art]
        r = 1.0 if r is None else min(r, 1.5)
        return sum(r ** i for i in range(self.horizont()))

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
            pflanzen = [self.game.getPflanzenEssen((x, y))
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
        guete *= (0.2 if stats["HerbiV"] else 0) + nahrung  # reine Raeuber ohne Beute verhungern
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
        return None, 0

    def kartenWert(self, karte, herden):
        if karte.type in SPAWNTYPEN:
            klasse = TIERE[karte.art]
            pos, guete = self.besterOrt(klasse, herden)
            if pos is None:
                return 0
            wert = POINTS[karte.art] * klasse.basestats["Startpop"] * karte.anz * guete * self.zukunftsFaktor(karte.art)
            if karte.art not in {t.desc for t in herden if t.player == self.player}:
                # neue eigene Art: Artenvielfalt-Bonus auf alle eigenen Punkte
                wert += self.wert([t for t in herden if t.player == self.player]) * ARTENVIELFALT_BONUS * self.horizont()
            return wert
        eigene = sorted((t for t in herden if t.player == self.player), key=herdenWert, reverse=True)
        if karte.type == "Mutiere":
            frei = self.game.unlockedMutations[self.player]
            if not frei:
                return 0
            return 0.15 * self.wert(eigene[:karte.targetNbr]) * self.horizont()
        if karte.type == "Mutation":
            return 0.15 * self.wert(eigene[:3]) * self.horizont()
        if karte.type == "Umwelt":
            feinde = [t for t in herden if t.player not in (self.player, -1)]
            h = min(self.horizont(), self.cfg.get("zerstoerung", 99))
            if karte.targeting == "TILE":  # Granate, Aufforsten, Duerre, Ueberflutung
                ziel, wert = self.zielFuer(karte, herden)
                return wert * (h if isinstance(karte, (Granade, Ueberflutung)) else self.horizont())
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
                hand = sorted((wert[random.choice(KARTEN_VORHANDEN[kat])] for kat in kats), reverse=True)
                summe += sum(hand[:ANZAHLKARTENSPIELEN])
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
            texte = [self.game.mutate(t.id, self.player) for t in eigene[:karte.targetNbr]]
            return "mutiert: " + (", ".join(texte) if texte else "keine Herde da")
        if karte.type == "Mutation":
            self.mutations_list = []
            karte.spielen(self)
            texte = [self.game.giveMutation(t.id, mut, self.player) for t, mut in zip(eigene, self.mutations_list)]
            return "mutiert: " + (", ".join(texte) if texte else "keine Herde da")
        if karte.type == "Umwelt":
            name = EVENTNAMEN.get(type(karte), karte.desc)
            if karte.targeting == "TILE":
                ziel, _ = self.zielFuer(karte, herden)
                if ziel is None:
                    return "%s verpufft" % name
                karte.spielen(self, [ziel])
                return "%s auf Feld %s" % (name, ziel)
            karte.spielen(self)
            return name
        return karte.desc

    def zugMachen(self):
        """Spielt einen kompletten Zug und gibt eine Liste mit Beschreibungen der Aktionen zurueck."""
        if self.cfg["lernen"]:
            self.beobachten()
        self.skillpunkte += SKILLPUNKTEPROZUG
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


def erstelleBot(game, player, staerke):
    """Leicht/Mittel/Schwer = Regel-Bots oben, Experte = Schwer + trainiertes neuronales Netz (ki_netz.py)."""
    if staerke == "Experte":
        from ki_netz import erstelleNetzBot
        return erstelleNetzBot(game, player)
    return Bot(game, player, staerke)


# ---------------- Bots gegeneinander (ohne Fenster) ----------------
def simuliere(staerken, mapNr=1, minuten=5, ausgabe=True):
    import contextlib, io
    game = Game(mapNr)
    bots = [erstelleBot(game, i, s) for i, s in enumerate(staerken)]
    game.wildtiereAussetzen()
    punkte = [0] * len(bots)
    ende = int(minuten * 60 * FPSGAME)
    with contextlib.redirect_stdout(io.StringIO()):  # das Spiel printet sehr viel
        while game.frames < ende:
            if game.frames % (FPSGAME * SEKUNDENZUG) == 0:
                for bot in bots:
                    bot.zugMachen()
            game.step()
            if game.frames % (FPSGAME * SEKUNDENPUNKTE) == 0:
                for i, p in enumerate(game.getpoints(len(bots), POINTS)):
                    punkte[i] += p
    if ausgabe:
        print("  " + "  ".join("%s: %i" % (b.name, p) for b, p in zip(bots, punkte)))
    return punkte


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Bots gegeneinander spielen lassen")
    parser.add_argument("staerken", nargs="*", default=["Leicht", "Mittel", "Schwer"], choices=list(STAERKEN) + ["Experte"])
    parser.add_argument("--spiele", type=int, default=3)
    parser.add_argument("--minuten", type=float, default=5)
    parser.add_argument("--map", type=int, default=1, help="1 = Kleine Insel, 0 = Grosse Insel")
    args = parser.parse_args()
    siege = [0] * len(args.staerken)
    for n in range(args.spiele):
        print("Spiel %i:" % (n + 1))
        p = simuliere(args.staerken, args.map, args.minuten)
        siege[p.index(max(p))] += 1
    print("Siege: " + ", ".join("%s %i" % (s, w) for s, w in zip(args.staerken, siege)))
