from animals import *
from gameconstants import *
from terrainstats import *
from Bildermusicsounds import MAPFILES
from skilltreeclass import *

import collections
import math
import random

import numpy as np

import ereignisse
import oekologie
from skilltrees import MAX_MUTATIONEN


def getTileTerrainAndSet(map, pos, layer=None, schonGefunden=[-1, -1, -1, -1]):
    if layer is None:  # oberste Ebene zuerst
        layer = len(map.layers) - 1
    props = None
    try:
        props = map.get_tile_properties(pos[0], pos[1], layer)
    except Exception:
        print(pos, layer, "gibt er Fehler bei get_tile properties")
    if props == None and layer >= 0:
        return getTileTerrainAndSet(map, pos, layer - 1, schonGefunden[:])
    terrStr = props["terrain"].split(",")
    terrains = schonGefunden[:]
    for i in range(4):
        if terrains[i] == -1 and terrStr[i] != "":
            terrains[i] = TERRAIN[getTileSet(map, pos[0], pos[1], layer)][int(terrStr[i])]
    if -1 in terrains:
        return getTileTerrainAndSet(map, pos, layer - 1, terrains)
    return terrains


def getTileSet(mapFile, x, y, layer=0):
    gid = mapFile.get_tile_gid(x, y, layer)
    if gid != 0:
        return mapFile.get_tileset_from_gid(gid).name
    return None


def createListofLists(x, y, initValue=0):
    l = []
    for i in range(x):
        l.append(y * [initValue])
    return l


class Modifier:
    def __init__(self, effectType, starttime, duration=-1):
        self.effectType, self.starttime, self.duration = effectType, starttime, duration


class TempModifier(Modifier):
    def __init__(self, starttime, duration, amount, location):
        Modifier.__init__(self, "MODTEMPCHANGE", starttime, duration)
        self.amount, self.location = amount, location
        self.rect = pygame.rect.Rect(location)


class Game:
    """Die Insel: Gelaende, Pflanzen, Boden, Aas und alle Herden. step() rechnet einen Spielschritt (1/30 s Spielzeit)."""

    def __init__(self, mapNr):
        self.mapFile, self.tilenbr = MAPFILES[mapNr]
        self.tilenbrx, self.tilenbry = self.tilenbr
        self.mapNr = mapNr
        self.frames = 0
        form = (self.tilenbrx, self.tilenbry)
        self.tileMatrix = [[{"FrischFleisch": [], "Lebewesen": [], "Terrain": getTileTerrainAndSet(self.mapFile, (x, y))}
                            for y in range(self.tilenbry)] for x in range(self.tilenbrx)]
        self.terrainFoodRegen = np.zeros(form)
        self.gelaendeStand = 0  # zaehlt hoch, wenn sich Gelaende aendert
        self.wasser = set()  # Fluss- und Feuchtgebietsfelder (fuer Biber)
        for x in range(self.tilenbrx):
            for y in range(self.tilenbry):
                self._feldNeu(x, y)
        self.boden = np.ones(form)                          # Fruchtbarkeit: 1 = normal, bis 2 durch Humus
        self.bestaeubtBis = np.full(form, -1)
        self.pflanzen = 0.75 * self.terrainFoodRegen * MAXPFLANZEN
        self.aasFelder = set()      # Felder, auf denen Aas liegt
        self.livingThings = []
        self.herdenNachArt = {}     # Art -> Herden, einmal pro Sekunde neu gebaut (Tote koennen noch drin sein)
        self.creatureIdCount = 0
        self.modifiers = []
        self.notifications = []
        self.unlockedMutations = []
        self.gespawnt = {}          # Tierart -> insgesamt neu gesetzte Tiere
        self.baue = []              # Baue kluger Beutetiere: {"pos", "art", "spieler", "entstanden"}
        self.feuchtgebiete = {}     # Feld -> [Gelaende vorher, trocknet aus in Schritt]
        self.schutzgebiete = []     # {"rect", "bis"}
        self.unterartenBekannt = set()  # (Spieler, Art, Unterart), schon gemeldet
        self.tode = {}              # (Spieler, Art) -> Counter {Todesursache: Tiere}
        self.todeAlt = {}           # Stand vor hoechstens 30 Sekunden
        self.runden = int(GAMELENGTH // SEKUNDENZUG)  # so lange dauert die Partie (Herausforderungen: andere Laenge)
        self.letzteEntscheidung = {}  # Spieler -> Titel (entscheidungen.py), damit sich nichts gleich wiederholt
        self.entscheidungen = collections.Counter()  # (Spieler, Titel) -> wie oft, damit alle Arten von Entscheidungen drankommen
        self.ueberfuellt = collections.Counter()  # Art -> Bestand der ganzen Insel, 1 = gerade noch gut vertraeglich
        self.lebtSeit = {}          # (Spieler, Art) -> Schritt, seit dem die Art ohne Unterbrechung da ist
        self.vereinigt = set()      # Herden, die in einer anderen aufgegangen sind (der Client zeigt sie nicht als tot)
        self.lebtNoch = set()       # (Spieler, Art) mit lebenden Tieren
        self.indexCache = {}
        self.wildZiel = 0
        self.wettstreit = True      # gegen andere Spieler: dann gibt es Geheimauftraege und Wege
        self.auftraege = {}         # Spieler -> Name seines Geheimauftrags (auftraege.py)
        self.wege = {}              # Spieler -> Name seines Wegs (wege.py)
        self.ereignisVerlauf = []   # [(Schritt, Name)], was schon war (Markierungen in den Bestandskurven)
        self.ereignisse = {}        # {Runde: Name}, siehe ereignisse.py; leer = keine
        self.ereignisJetzt = None   # (Name, Runde) des letzten Ereignisses
        self.dauerSaison = None     # Herausforderungen koennen eine Jahreszeit festhalten (Index)

    def _feldNeu(self, x, y):
        terrains = self.tileMatrix[x][y]["Terrain"]
        self.gelaendeStand += 1
        self.terrainFoodRegen[x, y] = sum(PLANTGROWTH[t] for t in terrains) / 4
        (self.wasser.add if terrains[0] in (RIVER, WETLAND) else self.wasser.discard)((x, y))

    # ---------------------------------------------------------------- Zeit
    def step(self):
        self.frames += 1
        if self.frames % PFLANZENTAKT == 0:
            self.pflanzenRegenerieren(PFLANZENTAKT / FPSGAME)
        if self.frames % FPSGAME == 0 or self.frames == 1:
            self.sekunde()
        for obj in self.livingThings[:]:
            if obj.alive:
                if self.frames % BIGSTEPEVERY == obj.cycle:
                    obj.everyComplexFrame()
                else:
                    obj.everySimpleFrame()
        self.toteEntfernen()
        if self.modifiers:
            self.modifiers = [m for m in self.modifiers
                              if m.duration < 0 or self.frames - m.starttime < m.duration * FPSGAME]

    def herdenVereinigen(self):
        """Kleine Herden derselben Art und Form, die auf demselben Feld stehen, schliessen sich zusammen."""
        platz = {}
        for t in self.livingThings:
            if t.alive and not t.istKrank():
                schluessel = (t.tile, t.player, t.desc, t.unterart, tuple(t.mutationen))
                andere = platz.get(schluessel)
                if andere is None or andere.popGroesse + t.popGroesse > 0.8 * t.getSplitpop():
                    platz[schluessel] = t
                else:
                    andere.aufnehmen(t)

    def toteEntfernen(self):
        if any(not obj.alive for obj in self.livingThings):
            for obj in self.livingThings:
                if not obj.alive:
                    self.tileMatrix[obj.tile[0]][obj.tile[1]]["Lebewesen"].remove(obj)
            self.livingThings = [obj for obj in self.livingThings if obj.alive]

    def sekunde(self):
        """Alles, was nur einmal pro Spielsekunde passieren muss."""
        self.herdenNachArt = {}
        for t in self.livingThings:
            if t.alive:
                self.herdenNachArt.setdefault(t.desc, []).append(t)
        self.indexCache = {}
        if self.baue:  # verfallene und ueberflutete Baue entfernen
            self.baue = [b for b in self.baue if self.frames - b["entstanden"] < BAU_LEBENSDAUER * FPSGAME
                         and SWIMIN[self.getTerrain(b["pos"])] == 0]
        self.schutzgebiete = [s for s in self.schutzgebiete if self.frames < s["bis"]]
        if self.feuchtgebiete:
            self.daemmePruefen()
        self.vereinigt.clear()
        self.herdenVereinigen()
        self.aasZersetzen()
        self.bodenPflegen()
        self.seuchenAusbreiten()
        self.aussterbenPruefen()
        if self.ereignisse:
            ereignisse.pruefen(self)
        if self.frames % (FPSGAME * SEKUNDENZUG) == FPSGAME * SEKUNDENZUG // 2:
            self.einwandern()

    def runde(self):
        return self.frames // (FPSGAME * SEKUNDENZUG)

    def sekundeDerRunde(self):
        return self.frames / FPSGAME % SEKUNDENZUG

    def jahreszeitIndex(self):
        if self.dauerSaison is not None:
            return self.dauerSaison
        return (self.runde() // SAISONRUNDEN) % len(JAHRESZEITEN)

    def jahreszeit(self):
        """(Name, Temperatur-Versatz, Pflanzenwachstum)"""
        return JAHRESZEITEN[self.jahreszeitIndex()]

    def tageszeit(self):
        """0 = Morgen (Rundenbeginn) bis 1 = Ende der Nacht."""
        rundenFrames = FPSGAME * SEKUNDENZUG
        return (self.frames % rundenFrames) / rundenFrames

    def istNacht(self):
        return self.tageszeit() >= 1 - NACHTANTEIL

    def dunkelheit(self):
        """0 bei Tag, 1 mitten in der Nacht; Daemmerung dazwischen (fuer die Anzeige)."""
        t = self.tageszeit()
        abend = 1 - NACHTANTEIL
        if t < abend - 0.08:
            return 0.0
        if t < abend + 0.04:
            return (t - abend + 0.08) / 0.12
        if t > 0.96:
            return (1 - t) / 0.04
        return 1.0

    # ---------------------------------------------------------------- Herden
    def addCreature(self, type, startpos, player=-1, startangle=None, info=None, eltern=None):
        newCreature = type(self, startpos, startangle, info, eltern)
        newCreature.id = self.creatureIdCount
        newCreature.player = player
        newCreature.cycle = random.randint(0, BIGSTEPEVERY - 1)
        # alle Nachkommen einer ausgesetzten Herde gehoeren zu ihrer Linie (daraus lernt die KI, siehe trainieren.py)
        newCreature.linie = newCreature.id if eltern is None else eltern.linie
        self.creatureIdCount += 1
        if info is None:  # neu gesetzt (nicht durch Teilung entstanden), fuer die Statistik der Bots
            self.gespawnt[newCreature.desc] = self.gespawnt.get(newCreature.desc, 0) + newCreature.popGroesse
        self.livingThings.append(newCreature)
        self.lebtSeit.setdefault((player, newCreature.desc), self.frames)
        self.indexCache.pop(player, None)  # die Anzeige soll neue Tiere sofort zaehlen
        self.herdenNachArt.setdefault(newCreature.desc, []).append(newCreature)
        return newCreature

    def getCreatureById(self, id):
        return next((c for c in self.livingThings if c.id == id), None)

    def raeuberVon(self, art):
        for jaeger in _RAEUBER[art]:
            yield from self.herdenNachArt.get(jaeger, ())

    def nachbarArten(self, herde, radius=56):
        """Wie viele andere Arten desselben Spielers in der Naehe leben (Raeuber dieser Herde zaehlen nicht)."""
        arten = 0
        for art, herden in self.herdenNachArt.items():
            if art != herde.desc and herde.desc not in ARTSTATS[art]["Targets"]:
                arten += any(t.alive and t.player == herde.player and abs(t.posx - herde.posx) < radius
                             and abs(t.posy - herde.posy) < radius for t in herden)
        return arten

    def passenderOrt(self, klasse, versuche=300):
        """Zufaelliger Ort, an dem diese Art stehen kann; von einigen der mit dem angenehmsten Klima."""
        beste, abweichung = None, None
        gefunden = 0
        for _ in range(versuche):
            pos = (random.uniform(0, 16 * self.tilenbrx - 1), random.uniform(0, 16 * self.tilenbry - 1))
            terrain = self.getTerrain(pos)
            gueltig = klasse.basestats["ValidTerrains"]
            if (gueltig == "all" or terrain in gueltig) and SWIMIN[terrain] <= klasse.basestats["Swim"]:
                a = abs(self.getTemp(terrain, getTile(pos)) - klasse.basestats["OptimalTemp"])
                if beste is None or a < abweichung:
                    beste, abweichung = pos, a
                gefunden += 1
                if gefunden >= 4:
                    break
        return beste

    def wildtiereAussetzen(self, anzahl=None):
        """Wilde Herden (Spieler -1): das Spiel beginnt in einem funktionierenden Oekosystem."""
        if anzahl is None:
            anzahl = int(min(WILDHERDEN_MAX, max(12, WILDHERDEN_PRO_FELD * self.tilenbrx * self.tilenbry)))
        self.wildZiel = anzahl
        for i in range(anzahl):
            klasse = WILDTIERE[i % len(WILDTIERE)]
            pos = self.passenderOrt(klasse)
            if pos is not None:
                self.addCreature(klasse, pos, -1)

    def einwandern(self):
        """Mitten in jeder Runde kommen wilde Herden auf die Insel: zuerst Arten, die es hier nicht (mehr) gibt."""
        vorhanden = collections.Counter(t.desc for t in self.livingThings)
        wild = sum(t.player == -1 for t in self.livingThings)
        anzahl = 2 + max(0, int(0.6 * self.wildZiel) - wild) // 4
        plage = {art for art, voll in self.ueberfuellt.items() if voll > 1 and vorhanden[art]}  # viel Beute lockt Jaeger an
        kandidaten = sorted(dict.fromkeys(WILDTIERE), key=lambda k: (not plage & set(k.basestats["Targets"]), min(vorhanden[k.desc], 3), random.random()))
        for klasse in kandidaten[:min(anzahl, 6)]:
            # Raeuber kommen nur, wenn es Beute fuer sie gibt
            beute = klasse.basestats["Targets"]
            if beute and not klasse.basestats["HerbiV"] and not any(vorhanden[b] for b in beute):
                continue
            pos = self.passenderOrt(klasse)
            if pos is not None:
                self.addCreature(klasse, pos, -1)
                if not vorhanden[klasse.desc]:
                    self.sendNotification("Einwanderung", {"art": klasse.desc, "pos": pos})

    # ---------------------------------------------------------------- Pflanzen und Boden
    def getPflanzenEssen(self, tile):
        return self.pflanzen[tile]

    def essePflanzen(self, tile, amount):
        self.pflanzen[tile] = max(0.0, self.pflanzen[tile] - amount)

    def pflanzenMaximum(self):
        return self.terrainFoodRegen * MAXPFLANZEN * self.boden

    def pflanzenRegenerieren(self, sekunden):
        """Logistisches Wachstum: halb abgegrastes Land waechst am schnellsten nach, kahles nur ganz langsam."""
        maximum = np.maximum(self.pflanzenMaximum(), 1e-6)
        rate = PFLANZENREGENERATION * self.jahreszeit()[2] * self.boden
        rate = np.where(self.bestaeubtBis > self.frames, rate * BESTAEUBEN, rate)
        if any(m.effectType == "REGEN" for m in self.modifiers):
            rate = rate * REGENWUCHS
        if any(m.effectType == "DUERRE" for m in self.modifiers):
            rate = rate * DUERREWUCHS
        p = self.pflanzen
        zuwachs = rate * p * (1 - p / maximum) + PFLANZENSAMEN * maximum
        self.pflanzen = np.clip(p + sekunden * zuwachs, 0, np.maximum(maximum, p * 0.98))

    def bodenPflegen(self):
        """Fruchtbarkeit pendelt sich auf 1 ein; kahlgefressener Boden wird ausgewaschen."""
        kahl = self.pflanzen < 0.07 * self.pflanzenMaximum()
        self.boden += 0.0025 * (1 - self.boden) - 0.004 * kahl
        np.clip(self.boden, oekologie.BODEN_MIN, oekologie.BODEN_MAX, out=self.boden)

    def duengen(self, tile, menge):
        self.boden[tile] = min(oekologie.BODEN_MAX, self.boden[tile] + menge)

    def bestaeuben(self, tile):
        x, y = tile
        self.bestaeubtBis[max(0, x - 2):x + 3, max(0, y - 2):y + 3] = self.frames + 12 * FPSGAME

    # ---------------------------------------------------------------- Aas
    def aasLegen(self, tile, desc, menge):
        self.tileMatrix[tile[0]][tile[1]]["FrischFleisch"].append([self.frames, desc, menge])
        self.aasFelder.add(tile)

    def getFrischFleischInfo(self, tile):
        return self.tileMatrix[tile[0]][tile[1]]["FrischFleisch"]

    def getFrischFleischMenge(self, tile, arten=None):
        if tile not in self.aasFelder:
            return 0
        return sum(s[2] for s in self.getFrischFleischInfo(tile) if arten is None or s[1] in arten)

    def esseFleisch(self, tile, menge, arten=None):
        """Frisst bis zu menge Fleisch der erlaubten Arten (None = alle) und gibt zurueck, wie viel es war."""
        gegessen = 0
        liste = self.getFrischFleischInfo(tile)
        for stueck in liste:
            if arten is None or stueck[1] in arten:
                bissen = min(stueck[2], menge - gegessen)
                stueck[2] -= bissen
                gegessen += bissen
        liste[:] = [s for s in liste if s[2] > 1e-6]
        if not liste:
            self.aasFelder.discard(tile)
        return gegessen

    def aasZersetzen(self):
        """Altes Aas wird zu Humus und macht den Boden fruchtbarer."""
        for tile in list(self.aasFelder):
            liste = self.getFrischFleischInfo(tile)
            alt = [s for s in liste if self.frames - s[0] > oekologie.AAS_ZERFALL * FPSGAME]
            if alt:
                self.duengen(tile, oekologie.HUMUS_PRO_FLEISCH * sum(s[2] for s in alt))
                liste[:] = [s for s in liste if self.frames - s[0] <= oekologie.AAS_ZERFALL * FPSGAME]
            if not liste:
                self.aasFelder.discard(tile)

    def vertraeglich(self, art):
        """So viele Tiere einer Art haben auf der ganzen Insel gut Platz."""
        return INSEL_ANTEIL * ARTSTATS[art]["Revier"] * self.tilenbrx * self.tilenbry / 25

    def naechstesAas(self, tile, radius):
        felder = [f for f in self.aasFelder if abs(f[0] - tile[0]) <= radius and abs(f[1] - tile[1]) <= radius]
        return min(felder, key=lambda f: math.dist(f, tile), default=None)

    # ---------------------------------------------------------------- Seuchen
    def seuchenAusbreiten(self):
        """Zaehlt, wie dicht jede Art lebt. Zu viele Artgenossen in einem Revier bremsen den Nachwuchs. Im Gedraenge brechen Seuchen aus und springen auf nahe Artgenossen ueber. Aas verschlimmert das."""
        dichte = collections.Counter()
        bestand = collections.Counter()
        for t in self.livingThings:
            bestand[(t.player, t.desc)] += t.popGroesse
            dichte[(t.desc, t.tile[0] // 5, t.tile[1] // 5)] += t.popGroesse
        for _, art in bestand:
            self.ueberfuellt[art] = sum(n for (_, a), n in bestand.items() if a == art) / self.vertraeglich(art)
        for t in self.livingThings:
            voll = dichte[(t.desc, t.tile[0] // 5, t.tile[1] // 5)] / t.basestats["Revier"]
            t.enge = min(5.0, max(0.0, voll - 1) + 1.5 * max(0.0, self.ueberfuellt[t.desc] - 1))
            if t.kann("robust"):
                t.enge *= 0.7
            t.selten = max(0.0, 1 - bestand[(t.player, t.desc)] / (2 * t.basestats["Startpop"]))
        for art, herden in self.herdenNachArt.items():
            kranke = [t for t in herden if t.alive and t.istKrank()]
            for t in herden:
                if not t.alive or self.frames < t.immunBis:
                    continue
                gedraenge = dichte[(art, t.tile[0] // 5, t.tile[1] // 5)] / oekologie.SEUCHE_DICHTE - 1
                if gedraenge > 0:
                    chance = oekologie.SEUCHE_CHANCE * min(4, gedraenge) * (2 if t.tile in self.aasFelder else 1)
                    if random.random() < chance * t.anfaelligkeit() and t.anstecken():
                        self.sendNotification("Seuche", {"art": art, "pos": t.getPos(), "spieler": t.player})
                        kranke.append(t)
                        continue
                for k in kranke:
                    if (k is not t and abs(k.posx - t.posx) < oekologie.SEUCHE_RADIUS
                            and abs(k.posy - t.posy) < oekologie.SEUCHE_RADIUS
                            and random.random() < oekologie.SEUCHE_ANSTECKUNG * t.anfaelligkeit()):
                        t.anstecken()
                        break

    # ---------------------------------------------------------------- Unterarten, Baue, Daemme
    def neueUnterart(self, herde):
        schluessel = (herde.player, herde.desc, herde.unterart)
        if schluessel not in self.unterartenBekannt:
            self.unterartenBekannt.add(schluessel)
            self.sendNotification("Unterart", {"art": herde.desc, "unterart": herde.unterart, "id": herde.id,
                                               "spieler": herde.player, "pos": herde.getPos()})

    def bauGraben(self, herde):
        bau = {"pos": herde.getPos(), "art": herde.desc, "spieler": herde.player, "entstanden": self.frames}
        self.baue.append(bau)
        self.sendNotification("Bau", {"art": herde.desc, "spieler": herde.player, "pos": bau["pos"]})
        return bau

    def anzahlBaue(self, spieler, art):
        return sum(1 for b in self.baue if b["spieler"] == spieler and b["art"] == art)

    def maxBaue(self, herde):
        """Wie viele Baue diese Art fuer diesen Spieler haben darf: einer je BAU_TIERE Tiere,
        kluge Tiere kommen mit weniger Tieren pro Bau aus."""
        tiere = sum(t.popGroesse for t in self.herdenNachArt.get(herde.desc, ()) if t.alive and t.player == herde.player)
        return max(1, int(tiere * (1 + herde.getInt() / 4) / BAU_TIERE))

    def naechsterBau(self, herde, radius):
        """Naechster Bau derselben Art und desselben Spielers im Umkreis (Pixel)."""
        baue = [b for b in self.baue if b["art"] == herde.desc and b["spieler"] == herde.player
                and math.dist(b["pos"], herde.getPos()) < radius]
        return min(baue, key=lambda b: math.dist(b["pos"], herde.getPos()), default=None)

    def naechstesWasser(self, tile, radius):
        """Naechstes Fluss- oder Feuchtgebietsfeld im Umkreis (Felder) oder None."""
        x0, y0 = tile
        felder = [(x, y) for x in range(x0 - radius, x0 + radius + 1) for y in range(y0 - radius, y0 + radius + 1)
                  if (x, y) in self.wasser]
        return min(felder, key=lambda f: math.dist(f, tile), default=None)

    def dammBauen(self, herde):
        """Biber stauen den Fluss: ein Landfeld am Wasser neben der Herde wird zum Feuchtgebiet."""
        if len(self.feuchtgebiete) >= DAMM_ANTEIL * self.tilenbrx * self.tilenbry:
            return
        x0, y0 = herde.tile
        kandidaten = []
        for x in range(max(0, x0 - 2), min(self.tilenbrx, x0 + 3)):
            for y in range(max(0, y0 - 2), min(self.tilenbry, y0 + 3)):
                terrain = self.tileMatrix[x][y]["Terrain"][0]
                if SWIMIN[terrain] == 0 and terrain not in (WETLAND, HIGHMOUNTAIN, SNOWYMOUNTAIN) \
                        and any(n in self.wasser for n in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))):
                    fluss = [f for f in self._umkreis((x, y), DAMM_ABSTAND) if self.tileMatrix[f[0]][f[1]]["Terrain"][0] == RIVER]
                    if fluss:
                        kandidaten.append((x, y))
        if kandidaten:
            feld = random.choice(kandidaten)
            self.feuchtgebiete[feld] = [self.tileMatrix[feld[0]][feld[1]]["Terrain"], self.frames + DAMM_DAUER * FPSGAME]
            self.gelaendeAendern(feld, 1, WETLAND, quelle="Biber", spieler=herde.player)

    def daemmePruefen(self):
        """Biber halten Feuchtgebiete in ihrer Naehe instand; ohne sie trocknen diese langsam wieder aus."""
        for biber in self.herdenNachArt.get("Biber", ()):
            if biber.alive:
                for feld in self._umkreis(biber.tile, 4):
                    if feld in self.feuchtgebiete:
                        self.feuchtgebiete[feld][1] = self.frames + DAMM_DAUER * FPSGAME
        trocken = [f for f, (_, bis) in self.feuchtgebiete.items() if self.frames > bis]
        for x, y in trocken:
            altes, _ = self.feuchtgebiete.pop((x, y))
            if self.tileMatrix[x][y]["Terrain"][0] == WETLAND:
                self.tileMatrix[x][y]["Terrain"] = altes
                self._feldNeu(x, y)
        if trocken:
            self.sendNotification("Gelaende", {"felder": trocken, "terrain": None, "quelle": "Biber", "spieler": -1})

    def _umkreis(self, tile, r):
        return [(x, y) for x in range(max(0, tile[0] - r), min(self.tilenbrx, tile[0] + r + 1))
                for y in range(max(0, tile[1] - r), min(self.tilenbry, tile[1] + r + 1))]

    # ---------------------------------------------------------------- Oekosystem-Index und Punkte
    def oekosystem(self, spieler):
        """Bewertung des Oekosystems eines Spielers, siehe oekologie.oekoIndex (hoechstens einmal pro Sekunde gerechnet)."""
        if spieler not in self.indexCache:
            self.indexCache[spieler] = oekologie.oekoIndex(oekologie.bestandVon(self.livingThings, spieler), ARTSTATS,
                                                             self.reife(spieler))
        return self.indexCache[spieler]

    def reife(self, spieler):
        """{Art: 0 bis 1}: wie lange die Arten eines Spielers schon ohne Unterbrechung auf der Insel leben."""
        dauer = oekologie.REIFE_RUNDEN * SEKUNDENZUG * FPSGAME
        return {art: min(1.0, (self.frames - seit) / dauer) for (s, art), seit in self.lebtSeit.items() if s == spieler}

    def artenwerte(self, spieler, amount):
        """{Art: Punkte ihrer Tiere} eines Spielers, noch ohne Faktor und Abzug."""
        werte = {}
        for tier in self.livingThings:
            if tier.alive and tier.player == spieler:
                werte[tier.desc] = werte.get(tier.desc, 0) + amount[tier.desc] * tier.popGroesse * tier.punktwert()
        return werte

    def artenProSpieler(self):
        arten = {}
        for tier in self.livingThings:
            if tier.alive and tier.player != -1:
                arten.setdefault(tier.player, set()).add(tier.desc)
        return arten

    def getpoints(self, players, amount):
        """Punkte dieser Wertung: Wert aller lebenden Tiere (weniger fuer Monokulturen), mal Oekosystem-Faktor (1 bis 3)."""
        return [oekologie.wertung(self.artenwerte(i, amount)) * self.oekosystem(i)["faktor"] for i in range(players)]

    # ---------------------------------------------------------------- Kaempfe
    def macheZuEssen(self, obj, menge, grund):
        obj.verlieren(menge, grund)
        self.aasLegen(obj.tile, obj.desc, menge * obj.getSize())

    def kampfaustragen(self, angreifer, beute, menge):
        rudel = angreifer.rudelStaerke()
        prec1, ev2 = angreifer.getPrecision() + rudel, beute.getEvasion() + SELTEN_AUSWEICHEN * beute.selten
        if prec1 >= ev2:
            evchance = 2.0 ** (ev2 - prec1)
        else:
            evchance = 1 - 2.0 ** (prec1 - ev2)
        if random.random() < evchance:  # ausgewichen
            beute.angriffUeberstanden(0)
            return
        kraft1, kraft2 = angreifer.getPower() + rudel, beute.getPower()
        if kraft1 > kraft2:
            self.macheZuEssen(beute, menge, angreifer.desc)
            if beute.kann("giftig"):
                angreifer.verlieren(max(1, round(GIFT_WIRKUNG * min(menge, angreifer.popGroesse))), "Gift")
            if rudel:
                self.beuteTeilen(angreifer)
            if beute.alive:
                beute.angriffUeberstanden(menge)
        elif kraft2 > kraft1:
            self.macheZuEssen(angreifer, min(menge, angreifer.popGroesse), "Kampf")
        else:
            tode = int(np.random.binomial(menge, 0.5))
            self.macheZuEssen(beute, tode, angreifer.desc)
            self.macheZuEssen(angreifer, min(menge - tode, angreifer.popGroesse), "Kampf")  # bei Gleichstand verlieren beide

    def beuteTeilen(self, jaeger):
        """Rudeljagd: alle Herden des Rudels fressen mit und sind danach gleich satt."""
        rudel = [jaeger] + list(jaeger.nachbarn(RUDEL_RADIUS, nurArt=True))
        tiere = sum(t.popGroesse for t in rudel)
        if tiere > 0:
            mittel = sum(t.hunger * t.popGroesse for t in rudel) / tiere
            for t in rudel:
                t.hunger = mittel

    def toteZaehlen(self, herde, anzahl, grund):
        """Merkt sich je Spieler und Art, woran die Tiere gestorben sind."""
        if anzahl > 0:
            self.tode.setdefault((herde.player, herde.desc), collections.Counter())[grund] += anzahl

    def aussterbenPruefen(self):
        """Meldet Arten eines Spielers, deren letztes Tier gestorben ist, mit der haeufigsten Ursache der letzten Zeit."""
        jetzt = {(t.player, t.desc) for t in self.livingThings if t.alive and t.player >= 0}
        for spieler, art in self.lebtNoch - jetzt:
            neu = self.tode.get((spieler, art), collections.Counter()) - self.todeAlt.get((spieler, art), collections.Counter())
            grund = max(neu, key=neu.get) if neu else None
            self.sendNotification("Ausgestorben", {"art": art, "spieler": spieler, "grund": grund})
        self.lebtNoch = jetzt
        self.lebtSeit = {k: self.lebtSeit.get(k, self.frames) for k in jetzt}
        if self.frames % (30 * FPSGAME) == 0:
            self.todeAlt = {k: v.copy() for k, v in self.tode.items()}

    # ---------------------------------------------------------------- Eingriffe (siehe eingriffe.py)
    def aufDerKarte(self, pos):
        return 0 <= pos[0] < self.tilenbrx * 16 and 0 <= pos[1] < self.tilenbry * 16

    def eingreifen(self, name, pos, spieler, radius=110):
        """Kleine Hilfe eines Spielers rund um pos. Gibt zurueck, auf wie viele Herden sie gewirkt hat."""
        nah = [t for t in self.livingThings if t.alive and math.dist(t.getPos(), pos) < radius]
        if name == "Regenguss":
            maximum = self.pflanzenMaximum()
            weite = radius // 16
            for x in range(max(0, int(pos[0]) // 16 - weite), min(self.tilenbrx, int(pos[0]) // 16 + weite + 1)):
                for y in range(max(0, int(pos[1]) // 16 - weite), min(self.tilenbry, int(pos[1]) // 16 + weite + 1)):
                    if math.dist((x * 16 + 8, y * 16 + 8), pos) < radius:
                        self.pflanzen[x, y] = max(self.pflanzen[x, y], min(maximum[x, y], self.pflanzen[x, y] + 0.6 * maximum[x, y]))
            return len(nah)
        if name == "Locken":
            nah = [t for t in nah if t.player == spieler and t.erreichbar(pos)]
            for t in nah:
                t.ziehen(pos)
        else:  # Verscheuchen
            for t in nah:
                if t.player == spieler:
                    t.wachsamBis = self.frames + 10 * FPSGAME
            nah = [t for t in nah if t.player != spieler and t.basestats["Targets"]]
            for t in nah:
                x, y = t.getPos()
                d = math.dist((x, y), pos) or 1
                t.ziehen((x + (x - pos[0]) / d * 160, y + (y - pos[1]) / d * 160))
        return len(nah)

    def zuruecknehmen(self, herde):
        """Eine gerade gesetzte Herde wieder von der Insel nehmen."""
        self.livingThings.remove(herde)
        self.tileMatrix[herde.tile[0]][herde.tile[1]]["Lebewesen"].remove(herde)
        self.herdenNachArt[herde.desc].remove(herde)
        self.gespawnt[herde.desc] -= herde.popGroesse
        herde.alive = False
        self.indexCache.pop(herde.player, None)
        if not any(t.desc == herde.desc and t.player == herde.player for t in self.livingThings):
            self.lebtSeit.pop((herde.player, herde.desc), None)
            self.lebtNoch.discard((herde.player, herde.desc))

    def geschuetzt(self, tile):
        return any(s["rect"].collidepoint(tile) for s in self.schutzgebiete)

    # ---------------------------------------------------------------- Karte
    def getLivingThingsInTile(self, tile):
        if not ((0 <= tile[0] < self.tilenbrx) and (0 <= tile[1] < self.tilenbry)):
            return []
        return self.tileMatrix[tile[0]][tile[1]]["Lebewesen"]

    def getTerrain(self, pos):
        x, y = int(pos[0] / 8), int(pos[1] / 8)
        return self.tileMatrix[x // 2][y // 2]["Terrain"][x % 2 + 2 * (y % 2)]

    def getTemp(self, terrain, tile):
        extra = 0
        for mod in self.modifiers:
            if mod.effectType == "MODTEMPCHANGE" and mod.rect.collidepoint(tile):
                extra += mod.amount
        # Wasser puffert die Jahreszeiten: es wird weder so heiss noch so kalt wie an Land
        saison = self.jahreszeit()[1] * (0.4 if SWIMIN[terrain] > 0 else 1)
        return TEMP[terrain] + extra + saison

    def gelaendeAendern(self, ziel, groesse, neu, nurLand=True, quelle="Karte", spieler=-1):
        felder = []
        rand = groesse - 1
        for x in range(ziel[0], ziel[0] + groesse):
            for y in range(ziel[1], ziel[1] + groesse):
                if groesse >= 4 and (x - ziel[0]) in (0, rand) and (y - ziel[1]) in (0, rand):
                    continue  # ohne Ecken sieht es natuerlicher aus
                if not (0 <= x < self.tilenbrx and 0 <= y < self.tilenbry):
                    continue
                if nurLand and any(SWIMIN[t] > 0 for t in self.tileMatrix[x][y]["Terrain"]):
                    continue  # Wasser bleibt Wasser
                felder.append((x, y))
        return self.felderAendern(felder, neu, quelle, spieler)

    def felderAendern(self, geaendert, neu, quelle="Karte", spieler=-1):
        for x, y in geaendert:
            self.tileMatrix[x][y]["Terrain"] = [neu] * 4
            self._feldNeu(x, y)
        self.sendNotification("Gelaende", {"felder": geaendert, "terrain": neu, "quelle": quelle, "spieler": spieler})
        return geaendert

    # ---------------------------------------------------------------- Mutationen
    def mutationMelden(self, creature, text, geklappt, player):
        # damit die Spieler sehen, welche Mutation passiert ist (client zeigt es ueber dem Tier an)
        self.sendNotification("Mutation", {"id": creature.id, "pos": creature.getPos(), "text": text,
                                           "geklappt": geklappt, "player": player})

    @staticmethod
    def mutationHilft(creature, knoten):
        """Jagd-Mutationen nuetzen nur Raeubern, Fluegel nur Tieren, die noch nicht fliegen, und so weiter."""
        name = skilltreeslug[knoten[0]][knoten[1]]["Mutation"]["Name"]
        if name in ("scharfsinnig", "gefraessig", "rudel"):
            return bool(creature.basestats["Targets"])
        if name in ("fluegel", "amphibisch"):
            return not creature.canFly() and creature.basestats["Swim"] == 0
        return True

    def mutationsAuswahl(self, creatureId, player, anzahl=3):
        """Bis zu drei Knoten des Mutationsbaums, aus denen der Spieler fuer diese Herde waehlen darf."""
        creature = self.getCreatureById(creatureId)
        if creature is None:
            return []
        moeglich = naechsteKnoten(creature.mutationen, self.unlockedMutations[player])
        moeglich = [k for k in moeglich if self.mutationHilft(creature, k)] or moeglich
        return random.sample(moeglich, min(anzahl, len(moeglich)))

    def mutate(self, creatureId, player, wahl=None):
        """Gibt der Herde die Mutation "wahl" (Knoten im Baum) oder eine zufaellige der freigeschalteten, die sie noch
        bekommen kann (Pfade duerfen gemischt werden). Liefert den Anzeigetext zurueck."""
        creature = self.getCreatureById(creatureId)
        if creature is None:  # Herde ist inzwischen gestorben
            return None
        moeglich = naechsteKnoten(creature.mutationen, self.unlockedMutations[player])
        if not moeglich:
            voll = len(knotenDerHerde(creature.mutationen)) >= MAX_MUTATIONEN
            text = "%s: %s" % (creature.artName(), "schon voll mutiert" if voll else "nichts Neues freigeschaltet")
            self.mutationMelden(creature, text, False, player)
            return text
        ebene, index = wahl if wahl in moeglich else random.choice(moeglich)
        mutation = skilltreeslug[ebene][index]["Mutation"]
        creature.addMutation(mutation)
        text = "%s: %s!" % (creature.artName(), mutation["Anzeige"])
        self.mutationMelden(creature, text, True, player)
        return text

    def evolutionsschub(self, creatureId, player):
        """Viele Generationen auf einmal: das staerkste Gen macht einen Sprung, das Klima-Gen passt sich dem Ort an."""
        creature = self.getCreatureById(creatureId)
        if creature is None:
            return None
        vorher = creature.unterart
        temp = self.getTemp(creature.terrain, creature.tile)
        abweichung = (temp - creature.stats["OptimalTemp"]) / creature.stats["Temprange"]
        if abs(abweichung) > 0.5:
            i, richtung = oekologie.KLIMA, math.copysign(1, abweichung)
        else:
            i = oekologie.staerkstesGen(creature.gene)
            richtung = math.copysign(1, creature.gene[i])
        creature.gene[i] = max(-oekologie.GEN_MAX, min(oekologie.GEN_MAX, creature.gene[i] + 1.6 * richtung))
        creature.genePruefen()
        if creature.unterart and creature.unterart != vorher:
            text = "Neue Unterart: %s!" % creature.artName()
        else:
            text = "%s: %s" % (creature.artName(), oekologie.GENTEXT[i][richtung > 0])
        self.mutationMelden(creature, text, True, player)
        return text

    def genfluss(self, creatureId, player, radius=12 * 16):
        """Mutationen der Herde springen auf alle eigenen Artgenossen in der Naehe ueber, die Gene gleichen sich halb an."""
        quelle = self.getCreatureById(creatureId)
        if quelle is None:
            return None
        anzahl = 0
        for t in self.herdenNachArt.get(quelle.desc, ()):
            if t is quelle or not t.alive or t.player != quelle.player or math.dist(t.getPos(), quelle.getPos()) > radius:
                continue
            for name in quelle.mutationen:  # nur was in den Baum der Herde passt: keine zweite Spezialform, kein Sprung ueber Stufen
                if KNOTEN_NACH_NAME[name] in naechsteKnoten(t.mutationen, ALLE_KNOTEN):
                    t.addMutation(MUTATION_NACH_NAME[name])
            t.gene = [(a + b) / 2 for a, b in zip(t.gene, quelle.gene)]
            t.genePruefen()
            anzahl += 1
        text = "Genfluss zu %i Herden" % anzahl if anzahl != 1 else "Genfluss zu einer Herde"
        self.mutationMelden(quelle, text if anzahl else "Keine Artgenossen in der Nähe", anzahl > 0, player)
        return text

    def unlockMutation(self, skilltreepos, playerNbr):
        self.unlockedMutations[playerNbr].append(skilltreepos)

    def isUnlocked(self, skilltreepos, playerNbr):
        return skilltreepos in self.unlockedMutations[playerNbr]

    def addPlayer(self):
        self.unlockedMutations.append([])

    # ---------------------------------------------------------------- Netzwerk
    def encodeGameState(self, tile, animalIds):
        """(alle Herden kurz, [Futter im Feld, Herden im Feld ausfuehrlich]). Letztes Element jeder Herde: Zusatzinfos."""
        def zusatz(o):
            return {"unterart": o.unterart, "gene": [round(g, 2) for g in o.gene], "krank": o.istKrank(),
                    "winkel": int(o.angle), "versteckt": o.istVersteckt(), "spezial": o.spezial}
        stateall = [(o.desc, o.getPos(), o.popGroesse, o.id, o.player, o.imFlug, zusatz(o)) for o in self.livingThings]
        if (0 <= tile[0] < self.tilenbrx) and (0 <= tile[1] < self.tilenbry):
            stateextra = [float(self.getPflanzenEssen(tile))] + [
                (o.desc, o.getPos(), o.popGroesse, o.id, o.player, o.imFlug, o.hunger, o.getRealFitness(),
                 o.getMutationNames(), zusatz(o)) for o in self.livingThings if o.id in animalIds or o.tile == tile]
        else:
            stateextra = [None]
        return (stateall, stateextra)

    def retrieveNotifications(self):
        nots = self.notifications
        self.notifications = []
        return nots

    def sendNotification(self, type, content=None):
        self.notifications.append((type, content))

    # ---------------------------------------------------------------- Umweltkarten
    def aufforsten(self, targets):
        self.gelaendeAendern(targets[0], 4, FOREST)

    def duerre(self, targets):
        self.gelaendeAendern(targets[0], 5, DESERT)

    def flut(self, targets):
        # Land wird Kuestenwasser: Landtiere dort ertrinken, Fische und Krabben bekommen neuen Lebensraum
        self.gelaendeAendern(targets[0], 3, COASTWATER)

    def meteorShower(self, targetDummy=None):
        einschlaege = []
        for tier in self.livingThings:
            if random.randint(1, DEADDUDESMETEOR) == 1 and self.frames > tier.geboren:
                self.aasLegen(tier.tile, tier.desc, tier.popGroesse * tier.getSize())
                tier.verlieren(tier.popGroesse, "Meteor")
                einschlaege.append(tier.getPos())
        for _ in range(6):  # ein paar Meteore schlagen auch daneben ein
            einschlaege.append((random.uniform(0, 16 * self.tilenbrx), random.uniform(0, 16 * self.tilenbry)))
        self.sendNotification("Meteor", {"orte": einschlaege})

    def granade(self, targets):
        target = targets[0]
        self.sendNotification("Explosion", {"pos": ((target[0] + 2) * 16, (target[1] + 2) * 16)})
        for tier in self.livingThings:
            if pInRect(tier.tile, (target[0], target[1], 4, 4)) and self.frames > tier.geboren:
                tier.verlieren(tier.popGroesse, "Granate")

    # Hitze- und Kaeltewellen: hoechstens eine pro Runde (fuer alle Spieler zusammen), damit sie sich nicht stapeln
    def welleMoeglich(self):
        return getattr(self, "letzteWelleRunde", -1) != self.runde()

    def _welle(self, betrag, dauer):
        if self.welleMoeglich():
            self.letzteWelleRunde = self.runde()
            self.modifiers.append(TempModifier(self.frames, dauer, betrag, (0, 0, self.tilenbrx, self.tilenbry)))
            self.sendNotification("Welle", {"betrag": betrag})

    def heatWave(self, targetDummy=None):
        self._welle(HEATWAVEAMOUNT, HEATWAVEDURATION)

    def coolWave(self, targetDummy=None):
        self._welle(-COOLWAVEAMOUNT, COOLWAVEDURATION)

    def regenzeit(self, targetDummy=None):
        self.modifiers = [m for m in self.modifiers if m.effectType != "REGEN"]  # verlaengert, stapelt sich nicht
        self.modifiers.append(Modifier("REGEN", self.frames, REGENDAUER))
        self.sendNotification("Regen", None)

    def schutzgebiet(self, targets):
        rect = pygame.Rect(targets[0][0], targets[0][1], 7, 7)
        self.schutzgebiete.append({"rect": rect, "bis": self.frames + SCHUTZDAUER * FPSGAME})
        self.sendNotification("Schutz", {"pos": (rect.centerx * 16, rect.centery * 16)})

    def seucheAusloesen(self, targets):
        rect = pygame.Rect(targets[0][0], targets[0][1], 5, 5)
        for tier in self.livingThings:
            if rect.collidepoint(tier.tile) and self.frames > tier.geboren:
                tier.immunBis = -1
                tier.anstecken()
        self.sendNotification("Seuche", {"art": None, "pos": (rect.centerx * 16, rect.centery * 16), "spieler": -1})


# wer wen frisst, andersherum
_RAEUBER = {art: [j for j, s in ARTSTATS.items() if art in s["Targets"]] for art in ARTEN}
# Mischung der wilden Herden: viele Pflanzenfresser, wenige Raeuber
WILDTIERE = [Kaninchen, Schnecke, Kaefer, Doktorfisch, Maus, Biene, Krabbe, Ziege, Singvogel, Kaninchen, Frosch, Kaefer,
             Biber, Maus, Doktorfisch, Schnecke, Fuchs, Ziege, Aal, Kaninchen, Geier, Doktorfisch, Wolf, Kaefer, Hai, Maus,
             Falke, Krabbe, Schnecke, Baer]
