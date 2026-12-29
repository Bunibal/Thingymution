"""Die Tiere. Ein Lebewesen-Objekt ist eine Herde: popGroesse Tiere mit gemeinsamem Hunger, Genen und Mutationen."""
import math
import random

import oekologie
import wege
from helpfunctions import *
from animalstats import *
from gameconstants import *
from terrainstats import *
from mutations import *
from skilltrees import ALLE_KNOTEN, naechsteKnoten, skilltreeslug, spezialform


class Lebewesen:
    desc = "basicLebewesen"
    basestats = None
    fressTempo = 0.5  # so viel langsamer bewegt sich die Herde beim Grasen

    def __init__(self, game, startpos=(400, 400), startangle=None, info=None, eltern=None):
        """info = (Hunger, Alter, Mutationen, mutierteStats, Anzahl); eltern = Herde, von der sie sich abspaltet."""
        self.game = game
        self.posx, self.posy = startpos
        self.vx, self.vy = (0, 0)
        self.speedMultEssen = 1
        self.speedMultTerrain = 1
        self.changeAngle(random.random() * 360 if startangle is None else startangle, True)
        if info is None:
            self.hunger, self.alter = STARTHUNGER, 1
            self.mutationen, self.mutierteStats = [], {}
            self.popGroesse = self.basestats["Startpop"]
        else:
            self.hunger, self.alter, self.mutationen, self.mutierteStats, self.popGroesse = info
        self.vorherigesterrain = None
        self.terraincounter = 0
        self.affinitaet = []
        self.alive = True
        self.imFlug = False
        self.festerBoden = None    # letzter Ort, an dem die Herde stehen konnte
        self.hunt = False
        self.testForTerrain()
        self.tile = getTile(startpos)
        self.game.tileMatrix[self.tile[0]][self.tile[1]]["Lebewesen"].append(self)
        self.opferImAuge = None
        jetzt = self.game.frames
        self.geboren = self.lastAttack = self.naechsteSuche = self.lastAngleChange = jetzt
        self.naechsteUeberlegung = jetzt + random.randrange(FPSGAME)  # Intelligenz: siehe klugHandeln
        self.fluchtBis = self.wachsamBis = self.wanderBis = -1
        self.bau = None            # eigener Bau (siehe klugHandeln)
        self.grabStart, self.grabPos = jetzt, startpos
        self.verstecktBis = self.versteckStart = -1  # im Bau: unsichtbar und nicht angreifbar
        self.zielBau = None        # Bau, zu dem die Herde gerade flieht
        self.dammStart = jetzt     # Biber: Baubeginn des naechsten Damms
        # Gene, Unterart, Gesundheit, Erfahrung
        self.krankBis = -1
        self.immunBis = -1
        self.enge = 0.0            # Gedraenge im Revier: 0 = genug Platz (setzt Game.sekunde)
        self.selten = 0.0          # 1 = letzte Tiere ihrer Art, 0 = gesicherter Bestand (setzt Game.sekunde)
        self.symbiose = False      # lebt gerade neben zwei anderen eigenen Arten
        self.naechsteAuslese = jetzt + random.randrange(oekologie.EVOLUTION_TAKT * FPSGAME)
        if eltern is None:
            self.gene = oekologie.geneMutieren([0.0] * len(oekologie.GENE), 0.25)
            self.unterart = None
            self.generation = 1
        else:
            tempo = 1.8 if eltern.kann("wandelbar") else 1.0
            self.gene = oekologie.geneNachTeilung(eltern.gene, self.popGroesse, tempo)
            self.unterart = eltern.unterart
            self.generation = eltern.generation + 1
            self.krankBis, self.immunBis = eltern.krankBis, eltern.immunBis
        self.faehigkeiten = {MUTATION_NACH_NAME[m]["Faehigkeit"] for m in self.mutationen
                             if "Faehigkeit" in MUTATION_NACH_NAME.get(m, {})}
        self.spezial = spezialform(self.mutationen)
        # lebt nur von frischer Beute (Aasfresser und Allesfresser nicht)
        self.fleischfresser = bool(self.basestats["Targets"]) and not self.basestats["HerbiV"]
        self.stats = {}
        self.updateStats()

    # ---------------------------------------------------------------- Namen
    def artName(self):
        return oekologie.artName(self.desc, self.unterart)

    def kann(self, faehigkeit):
        return faehigkeit in self.faehigkeiten

    # ---------------------------------------------------------------- Bewegung
    def moveBy(self, x, y):
        # nie ueber den Kartenrand hinaus (sonst stuerzt das Spiel beim naechsten Feldzugriff ab)
        self.posx = min(max(self.posx + x, 0.0), 16 * self.game.tilenbrx - 0.01)
        self.posy = min(max(self.posy + y, 0.0), 16 * self.game.tilenbry - 0.01)

    def ausserhalb(self, x, y):
        return x < 0 or y < 0 or x > 16 * self.game.tilenbrx - 0.1 or y > 16 * self.game.tilenbry - 0.1

    def umdrehen(self):
        self.changeAngle(180 + random.uniform(-35, 35))
        self.vx, self.vy = mult(self.direction, self.getRealSpeed())
        neu = (self.posx + self.vx / CFPSGAME, self.posy + self.vy / CFPSGAME)
        if not self.imFlug and not self.ausserhalb(*neu) and not self.begehbar(self.game.getTerrain(neu)):
            self.vx = self.vy = 0  # auch dort geht es nicht weiter: kurz stehen bleiben

    def moveComplex(self):
        self.vx, self.vy = mult(self.direction, self.getRealSpeed())
        tileVorher, terrainVorher = self.tile, self.terrain
        self.testForTerrain()
        newposx = self.posx + self.vx / CFPSGAME
        newposy = self.posy + self.vy / CFPSGAME
        if self.ausserhalb(newposx, newposy):
            self.umdrehen()
            if self.ausserhalb(self.posx + self.vx / CFPSGAME, self.posy + self.vy / CFPSGAME):  # in einer Ecke
                self.changeAngle(calcAngle(abst(self.getPos(), mult(self.game.tilenbr, 8))), True)
        elif self.vx or self.vy:
            newTerrain = self.game.getTerrain((newposx, newposy))
            if not self.imFlug and newTerrain != self.terrain:
                if not self.begehbar(newTerrain) and self.kannUebersetzen():
                    self.imFlug = True
                elif not self.begehbar(newTerrain):
                    if (self.popGroesse > 3 and self.basestats["Swim"] <= 1 and not self.aufmerksam()
                            and random.random() < 0.06):  # nicht aufgepasst: ein Teil ertrinkt, der Rest dreht um
                        self.verlieren(max(1, round(self.popGroesse * ERTRINKEN)), self.falschesGelaende())
                    self.umdrehen()
                elif (terrainVorher in self.affinitaet and newTerrain not in self.affinitaet
                      and self.game.frames > self.wanderBis and self.aufmerksam()):
                    self.umdrehen()  # bleibt im gewohnten Gelaende
        self.tile = getTile((self.posx, self.posy))
        if tileVorher != self.tile:
            self.game.tileMatrix[self.tile[0]][self.tile[1]]["Lebewesen"].append(self)
            self.game.tileMatrix[tileVorher[0]][tileVorher[1]]["Lebewesen"].remove(self)

    def move(self):
        self.moveBy(self.vx / FPSGAME, self.vy / FPSGAME)

    def umherlaufen(self):
        """Ab und zu ein wenig die Richtung aendern."""
        if self.game.frames >= self.lastAngleChange + self.stats["Decinterval"] * FPSGAME:
            self.lastAngleChange = self.game.frames
            self.changeAngle(random.random() * 90 - 45)

    def hinlaufen(self, ziel):
        self.changeAngle(calcAngle(abst(self.getPos(), ziel)), True)
        self.lastAngleChange = self.game.frames

    def ziehen(self, ziel):
        """Laeuft (hoechstens zehn Sekunden) geradewegs zu einem Ziel und laesst sich dabei von nichts ablenken."""
        dauer = min(10, math.dist(self.getPos(), ziel) / max(1.0, self.getRealSpeed()))
        self.opferImAuge = self.zielBau = None
        self.hinlaufen(ziel)
        self.wanderBis = self.lastAngleChange = int(self.game.frames + dauer * FPSGAME)

    # ---------------------------------------------------------------- Takt
    def verhalten(self):
        """Was die Art tut (fressen, jagen, ...); von den Unterklassen festgelegt."""

    def everyComplexFrame(self):
        if self.schlaeft():  # Winterschlaf
            self.speedMultEssen = 0
        else:
            self.verhalten()
            if self.kann("allesfresser") and self.hunger > 0.3:
                self.notnahrung()
        self.populationAnpassen()
        self.reactToTerrain()
        if self.alive:
            self.entwickeln()
            self.klugHandeln()
            self.moveComplex()
            self.randomteilen()

    def everySimpleFrame(self):
        self.move()

    def schlaeft(self):
        return bool(self.basestats.get("Winterschlaf")) and self.game.jahreszeitIndex() == 3

    # ---------------------------------------------------------------- Evolution
    def entwickeln(self):
        """Natuerliche Auslese: alle paar Sekunden passen sich die Gene ein Stueck an Klima und Futter an."""
        if self.game.frames < self.naechsteAuslese:
            return
        self.naechsteAuslese = self.game.frames + oekologie.EVOLUTION_TAKT * FPSGAME
        temp = self.game.getTemp(self.terrain, self.tile)
        oekologie.auslese(self.gene, (temp - self.stats["OptimalTemp"]) / self.stats["Temprange"],
                          self.hunger / self.getHungerResistence(), 2.2 if self.kann("wandelbar") else 1.0)
        self.genePruefen()

    def genePruefen(self):
        """Nach einer Aenderung der Gene: Werte neu berechnen und pruefen, ob eine Unterart entstanden ist."""
        self.updateStats()
        if self.popGroesse >= oekologie.UNTERART_HERDE or self.unterart is not None:
            neu = oekologie.unterartVon(self.gene, self.unterart)
            if neu != self.unterart:
                self.unterart = neu
                if neu is not None:
                    self.game.neueUnterart(self)

    # ---------------------------------------------------------------- Intelligenz
    def aufmerksam(self):
        """Mit Wahrscheinlichkeit 1 - 2^-Int passt die Herde auf (Int 0: nie, Int 2: 75 %, Int 5: 97 %)."""
        return random.random() > 2.0 ** -self.getInt()

    def istVersteckt(self):
        return self.game.frames < self.verstecktBis

    def kannGraben(self):
        """Kluge Beutetiere an Land: Kaninchen und Maeuse von Natur aus (ab Int 2), andere ab GRABEN_INT."""
        if self.basestats["Swim"] > 0 or self.canFly() or not self.isHerbivore():
            return False
        return self.getInt() >= (2 if self.basestats.get("Graben") else GRABEN_INT)

    def bauPruefen(self):
        """Wer lange genug in der Gegend bleibt, graebt einen Bau (einmal pro Herde, solange er besteht)."""
        if self.bau is not None and self.bau not in self.game.baue:
            self.bau = None  # verfallen oder ueberflutet
        if self.bau is not None or not self.kannGraben():
            return
        if self.game.anzahlBaue(self.player, self.desc) >= self.game.maxBaue(self):
            return  # Hoechstzahl erreicht: vorhandene Baue mitbenutzen
        if normabst(self.getPos(), self.grabPos) > 96:
            self.grabStart, self.grabPos = self.game.frames, self.getPos()
        elif self.game.frames - self.grabStart > BAU_SEKUNDEN * FPSGAME and SWIMIN[self.terrain] == 0:
            self.bau = self.game.bauGraben(self)

    def bedroht(self):
        """Naechster Raeuber, der diese Herde jagt oder schon ganz nah ist, im Umkreis von (2 + Int) Feldern."""
        feind, abstand = None, 16 * (2 + self.getInt())
        for t in self.game.raeuberVon(self.desc):
            if t.alive and abs(t.posx - self.posx) < abstand and abs(t.posy - self.posy) < abstand:
                d = normabst(self.getPos(), t.getPos())
                # nur echte Gefahr (sonst flieht eine kluge Herde dauernd und kommt nicht mehr zum Fressen)
                if d < abstand and (t.opferImAuge is self or d < 40) and not t.schlaeft():
                    feind, abstand = t, d
        return feind

    def klugHandeln(self):
        """Einmal pro Sekunde: vor Raeubern fliehen (in den Bau, falls einer nah ist), wandern, Futter suchen, graben."""
        if self.zielBau is not None:  # auf dem Weg in den Bau: jedes Mal pruefen, ob angekommen
            if self.zielBau not in self.game.baue:
                self.zielBau = None
            elif normabst(self.getPos(), self.zielBau["pos"]) < 12:
                self.posx, self.posy = self.zielBau["pos"]
                self.verstecktBis = self.game.frames + VERSTECK_SEKUNDEN * FPSGAME
                self.versteckStart = self.game.frames
                self.zielBau = None
            else:
                self.hinlaufen(self.zielBau["pos"])
        if self.game.frames < self.naechsteUeberlegung:
            return
        self.naechsteUeberlegung = self.game.frames + FPSGAME
        self.bauPruefen()
        self.lebensraumGestalten()
        if self.mutationen:
            self.mutationWeitergeben()
        if self.kann("leuchtend"):
            self.wachen()
        if self.kann("symbiose"):
            self.symbiose = self.game.nachbarArten(self) >= 2
        if self.schlaeft():
            return
        if self.aufmerksam():
            feind = self.bedroht()
            if self.istVersteckt():
                # Gefahr noch da: drin bleiben, aber hoechstens VERSTECK_MAX Sekunden (sonst verhungert sie)
                if feind is not None and self.game.frames - self.versteckStart < VERSTECK_MAX * FPSGAME:
                    self.verstecktBis = self.game.frames + VERSTECK_SEKUNDEN * FPSGAME
                return
            if feind is not None:
                self.fluchtBis = self.game.frames + FLUCHTSEKUNDEN * FPSGAME   # kurzer Sprint
                self.wachsamBis = self.game.frames + WACHSAM_SEKUNDEN * FPSGAME  # weicht besser aus
                bau = self.game.naechsterBau(self, BAU_RADIUS * 16)
                if bau is not None:
                    self.zielBau = bau
                    self.hinlaufen(bau["pos"])
                else:  # weg vom Raeuber
                    self.changeAngle(calcAngle(abst(feind.getPos(), self.getPos())), True)
                    self.lastAngleChange = self.game.frames
                return
        if self.opferImAuge is None and self.game.frames > self.wanderBis:
            if self.faehrteAufnehmen():
                return
            self.futterSuchen()
            self.wandern()

    def futterSuchen(self):
        """Hungrige Pflanzenfresser auf fast leerem Feld steuern das beste Nachbarfeld an."""
        if not self.isHerbivore() or self.hunger < 0.25:
            return
        hier = self.game.getPflanzenEssen(self.tile)
        if hier >= 0.25:
            return
        bestes, menge = None, hier + 0.15
        tx, ty = self.tile
        for x in range(max(0, tx - 1), min(self.game.tilenbrx, tx + 2)):
            for y in range(max(0, ty - 1), min(self.game.tilenbry, ty + 2)):
                essen = self.game.getPflanzenEssen((x, y))
                if essen > menge and self.erreichbar((x * 16 + 8, y * 16 + 8)):
                    bestes, menge = (x * 16 + 8, y * 16 + 8), essen
        if bestes is not None:
            self.hinlaufen(bestes)

    def faehrteAufnehmen(self):
        """Hungrige Jaeger riechen Beute weit ueber ihre Sichtweite hinaus und ziehen in ihre Richtung."""
        if not self.getAttackList() or self.hunger < 0.45 * self.getHungerResistence() or random.random() > 0.6:
            return False
        beste, abstand = None, 16 * FAEHRTE_WEITE
        for art in self.getAttackList():
            for t in self.game.herdenNachArt.get(art, ()):
                if t.alive:
                    d = normabst(self.getPos(), t.getPos()) / (1 + min(t.popGroesse, 20) / 20)  # grosse Herden riechen staerker
                    if d < abstand and self.erreichbar(t.getPos()) and not self.game.geschuetzt(t.tile):
                        beste, abstand = t, d
        if beste is None:
            return False
        self.hinlaufen(beste.getPos())
        self.wanderBis = self.game.frames + 4 * FPSGAME
        self.lastAngleChange = self.wanderBis
        return True

    def lebensraumGuete(self, pos):
        """Wie gut es sich an pos leben laesst: Klima und (fuer Pflanzenfresser) Futter."""
        tile = getTile(pos)
        abweichung = (self.game.getTemp(self.game.getTerrain(pos), tile) - self.stats["OptimalTemp"]) / self.stats["Temprange"]
        guete = -abweichung * abweichung
        if self.isHerbivore():
            guete += 1.2 * min(1.0, self.game.getPflanzenEssen(tile))
        return guete

    def wandern(self):
        """Wird es zu heiss, zu kalt oder zu karg, zieht die Herde in Richtung des besten Lebensraums in Sichtweite."""
        if random.random() > 0.25 + 0.1 * self.getInt() or self.getRealFitness() >= 1.0:
            return
        beste, guete = None, self.lebensraumGuete(self.getPos()) + 0.25
        start = random.random() * math.pi
        for k in range(8):
            weite = 16 * random.uniform(2, WANDER_WEITE)
            pos = (self.posx + weite * math.cos(start + k * math.pi / 4), self.posy + weite * math.sin(start + k * math.pi / 4))
            if not self.ausserhalb(*pos) and self.erreichbar(pos):
                g = self.lebensraumGuete(pos)
                if g > guete:
                    beste, guete = pos, g
        if beste is not None:
            self.hinlaufen(beste)
            self.wanderBis = self.game.frames + WANDER_SEKUNDEN * FPSGAME
            self.lastAngleChange = self.wanderBis  # solange geradeaus

    def lebensraumGestalten(self):
        """Bienen bestaeuben, Biber bauen Daemme, "Duenger"-Herden verbessern den Boden."""
        if self.basestats.get("Bestaeuber"):
            self.game.bestaeuben(self.tile)
        if self.kann("duenger"):
            self.game.duengen(self.tile, 0.012)
        if self.basestats.get("Dammbauer") and self.popGroesse >= 3:
            if self.game.frames - self.dammStart > DAMM_SEKUNDEN * FPSGAME:
                self.dammStart = self.game.frames
                self.game.dammBauen(self)

    # ---------------------------------------------------------------- Mutationen, die das Verhalten aendern
    def nachbarn(self, radius, nurArt=False):
        """Eigene Herden (desselben Spielers) in der Naehe."""
        arten = (self.desc,) if nurArt else tuple(self.game.herdenNachArt)
        for art in arten:
            for t in self.game.herdenNachArt.get(art, ()):
                if (t is not self and t.alive and t.player == self.player
                        and abs(t.posx - self.posx) < radius and abs(t.posy - self.posy) < radius):
                    yield t

    def mutationWeitergeben(self):
        """Erfolgreiche Mutationen breiten sich durch Paarung langsam unter Artgenossen in der Naehe aus."""
        if random.random() > PAARUNG_CHANCE:
            return
        partner = next(self.nachbarn(PAARUNG_RADIUS, nurArt=True), None)
        if partner is not None:
            moeglich = naechsteKnoten(partner.mutationen, ALLE_KNOTEN)
            neu = [e_i for e_i in moeglich if skilltreeslug[e_i[0]][e_i[1]]["Mutation"]["Name"] in self.mutationen]
            if neu:
                e, i = random.choice(neu)
                partner.addMutation(skilltreeslug[e][i]["Mutation"])

    def wachen(self):
        """Leuchtwaechter halten alle eigenen Herden ringsum wachsam."""
        bis = self.game.frames + 2 * FPSGAME
        self.wachsamBis = max(self.wachsamBis, bis)
        for t in self.nachbarn(WACHT_RADIUS):
            t.wachsamBis = max(t.wachsamBis, bis)

    def notnahrung(self):
        """Allesfresser: Raeuber grasen, Pflanzenfresser fressen Aas."""
        fleisch = 0
        if not self.isCarnivore():
            fleisch = self.game.esseFleisch(self.tile, self.hunger * self.popGroesse * 0.5) / self.popGroesse
        elif not self.isHerbivore():
            menge = min(self.hunger * self.popGroesse, self.game.getPflanzenEssen(self.tile),
                        0.7 * self.getEatSpeed() * self.popGroesse / CFPSGAME)
            self.game.essePflanzen(self.tile, menge)
            fleisch = menge / self.popGroesse
        self.hunger -= fleisch

    def rudelStaerke(self):
        if not self.kann("rudel"):
            return 0
        return min(4, 1 + sum(1 for _ in self.nachbarn(RUDEL_RADIUS, nurArt=True)))

    def entkommtInDieLuft(self, jaeger):
        """Geflügelte Herden heben auf der Flucht ab; dann kommt nur noch hinterher, wer selbst fliegt."""
        return self.kann("fluegel") and self.game.frames < self.wachsamBis and not jaeger.canFly()

    def punktwert(self):
        """So viel zaehlt ein Tier dieser Herde im Vergleich zu einem Artgenossen ohne Mutationen."""
        spezial = 0 if self.spezial is None else RIESEN_PUNKTE if self.spezial == "riese" else SPEZIAL_PUNKTE
        weg = wege.faktor(self.game.wege.get(self.player), self.basestats, self.spezial)
        return (1 + MUTATION_PUNKTE * len(self.mutationen) + spezial) * weg

    # ---------------------------------------------------------------- Fressen und Vermehren
    def grasen(self, mindestens=0.01):
        if self.game.getPflanzenEssen(self.tile) > mindestens and self.hunger > 0.02 and self.game.frames > self.wanderBis:
            self.speedMultEssen = self.fressTempo
            self.pflanzenfressen()
        else:
            self.speedMultEssen = 1

    def pflanzenfressen(self):
        if self.isHerbivore() and self.alive:
            menge = min(self.hunger * self.popGroesse, self.game.getPflanzenEssen(self.tile),
                        self.getEatSpeed() * self.popGroesse / CFPSGAME)
            self.game.essePflanzen(self.tile, menge)
            self.hunger -= menge / self.popGroesse

    def populationAnpassen(self):
        if not self.alive:
            return
        w = self.getRealFitness()
        aenderung = 0
        if random.random() < abs(w - 1) / CFPSGAME * self.popGroesse:
            aenderung = 1 if w >= 1 else -1
        ruhe = 0.3 if self.istVersteckt() else 0.12 if self.schlaeft() else 1  # von Vorraeten zehren
        self.hunger += ruhe * (1 - SELTEN_HUNGER * self.selten) * self.getHungerpersecNow() / CFPSGAME
        if aenderung == 1:
            self.hunger += 1 / self.popGroesse  # Nachwuchs grosszuziehen macht hungrig
        elif aenderung == -1:
            self.game.aasLegen(self.tile, self.desc, 0.6 * self.getSize())
            self.verlieren(1, self.todesursache())
            return
        self.changePop(aenderung)

    def todesursache(self):
        """Was der Herde gerade am meisten zu schaffen macht."""
        abweichung = (self.game.getTemp(self.terrain, self.tile) - self.stats["OptimalTemp"]) / self.stats["Temprange"]
        gruende = {"verhungert": (self.hunger / self.getHungerResistence()) ** 3 * TODFAKTOR,
                   "Seuche": oekologie.SEUCHE_STERBEN * self.anfaelligkeit() if self.istKrank() else 0,
                   "zu eng": REVIERKAMPF * self.enge,
                   "Hitze" if abweichung > 0 else "Kälte": 1 - math.exp(-abweichung ** 2 / 2 * TEMPANPASSKOEFF)}
        return max(gruende, key=gruende.get)

    def verlieren(self, anzahl, grund):
        """Tiere sterben. Der Grund wird gezaehlt (Rundenbericht und Meldung beim Aussterben)."""
        self.game.toteZaehlen(self, min(anzahl, self.popGroesse), grund)
        self.changePop(-anzahl)

    def randomteilen(self):
        if self.popGroesse >= self.getSplitpop() and random.random() < 0.1 / CFPSGAME:
            groesse = random.randint(max(1, int(self.popGroesse * 0.25)), int(self.popGroesse * 0.5))
            self.game.addCreature(type(self), (self.posx, self.posy), self.player, random.randint(0, 359),
                                  [self.hunger, self.alter, self.mutationen[:], self.mutierteStats.copy(), groesse], self)
            self.popGroesse -= groesse

    def aufnehmen(self, andere):
        """Eine zweite Herde geht in dieser auf; Hunger und Gene mischen sich nach Kopfzahl."""
        n, m = self.popGroesse, andere.popGroesse
        self.hunger = (self.hunger * n + andere.hunger * m) / (n + m)
        self.gene = [(a * n + b * m) / (n + m) for a, b in zip(self.gene, andere.gene)]
        self.popGroesse += m
        andere.popGroesse, andere.alive = 0, False
        self.game.vereinigt.add(andere.id)
        self.updateStats()

    # ---------------------------------------------------------------- Mutationen und Werte
    def addMutation(self, mutation):
        self.mutationen.append(mutation["Name"])
        for stat, wert in mutation["Stats"].items():
            self.mutierteStats[stat] = self.mutierteStats.get(stat, 0) + wert
        if "Faehigkeit" in mutation:
            self.faehigkeiten.add(mutation["Faehigkeit"])
        self.spezial = spezialform(self.mutationen)
        self.updateStats()

    def updateStats(self):
        """Grundwerte -> Mutationen -> Gene. Endungen: ohne = Prozent, BASE = Grundwert, FLAT = fester Wert dazu."""
        mut = self.mutierteStats
        for basis in STATS:
            for stat in (basis, basis + "FLY", basis + "HUNT"):
                if stat in self.basestats:
                    self.stats[stat] = (self.basestats[stat] + mut.get(stat + "BASE", 0)) * (1 + mut.get(stat, 0)) \
                        + mut.get(stat + "FLAT", 0)
        oekologie.geneAufStats(self.gene, self.stats)

    def getMutationNames(self):
        return list(self.mutationen)

    # ---------------------------------------------------------------- Gelaende
    def testForTerrain(self):
        self.terrain = self.game.getTerrain((self.posx, self.posy))

    def reactToTerrain(self):
        if self.vorherigesterrain == self.terrain:
            self.terraincounter += 1
            if self.terraincounter > ANPASSUNGSEKUNDEN * CFPSGAME and self.terrain not in self.affinitaet:
                if random.randint(1, ANPASSUNGSCHANCE) == 1:
                    self.affinitaet.append(self.terrain)
                    self.terraincounter = 0
        else:
            self.terraincounter = 0
        if not self.imFlug and not self.begehbar(self.terrain):
            if self.canFly() or self.kann("fluegel"):
                self.imFlug = True
            else:
                self.ausDemWasser()
        elif self.imFlug and not self.canFly():
            self.imFlug = False  # Flatterer landen, sobald sie wieder festen Boden unter sich haben
        if not self.imFlug:
            self.festerBoden = self.getPos()
        self.speedMultTerrain = 1 if self.imFlug else self.getSpeedMultInTerrain()
        self.vorherigesterrain = self.terrain

    def falschesGelaende(self):
        return "gestrandet" if self.basestats["Swim"] > 1 else "ertrunken"

    def ausDemWasser(self):
        """Die Herde ist im falschen Gelaende gelandet: zurueck ans Ufer. Nur wenn weit und breit keines ist, ist sie verloren."""
        ufer = self.festerBoden
        if ufer is None or not self.begehbar(self.game.getTerrain(ufer)):
            ufer = self.naechstesUfer()
        if ufer is not None:
            x, y = ufer
            self.moveBy(x - self.posx, y - self.posy)
            self.testForTerrain()
            self.umdrehen()
        else:
            self.verlieren(self.popGroesse, self.falschesGelaende())

    def naechstesUfer(self):
        """Naechster Ort im Umkreis von drei Feldern, an dem die Herde stehen oder schwimmen kann."""
        for r in range(6, 49, 6):
            orte = [(self.posx + r * math.cos(k * math.pi / 6), self.posy + r * math.sin(k * math.pi / 6)) for k in range(12)]
            orte = [o for o in orte if not self.ausserhalb(*o) and self.begehbar(self.game.getTerrain(o))]
            if orte:
                return random.choice(orte)
        return None

    def begehbar(self, terrain):
        """Kann die Herde hier stehen oder schwimmen?"""
        if SWIMIN[terrain] > self.getSwim():
            return False
        return self.terrainValid(terrain) or (SWIMIN[terrain] > 0 and self.getSwim() > self.basestats["Swim"])

    def erreichbar(self, pos):
        """Kann das Tier dorthin, ohne zu ertrinken? (Flieger koennen ueberall hin)"""
        return bool(self.canFly()) or self.kannUebersetzen() or self.begehbar(self.game.getTerrain(pos))

    def kannUebersetzen(self):
        """Landtiere mit Fluegeln flattern ueber jedes Wasser (Fische bleiben trotzdem im Meer)."""
        return self.kann("fluegel") and self.basestats["Swim"] == 0

    def terrainValid(self, terrain):
        v = self.basestats["ValidTerrains"]
        return v == "all" or terrain in v

    def getSpeedMultInTerrain(self):
        return SPEEDIN[self.terrain]

    def fliegen(self):
        self.imFlug = True

    def nichtFliegen(self):
        # nicht ueber Wasser oder verbotenem Gelaende landen (sonst ertrinkt die Herde sofort)
        if self.begehbar(self.terrain):
            self.imFlug = False

    # ---------------------------------------------------------------- Jagd
    def beuteArten(self):
        """Fleisch, das diese Art frisst (None = jedes, fuer Aasfresser)."""
        return None if self.basestats.get("Aasfresser") else self.basestats["Targets"]

    def tierfressen(self):
        if self.isCarnivore() and self.alive:
            menge = min(self.hunger * self.popGroesse, self.getEatSpeed() * self.popGroesse / CFPSGAME)
            self.hunger -= self.game.esseFleisch(self.tile, menge, self.beuteArten()) / self.popGroesse

    def fleischHier(self):
        return self.game.getFrischFleischMenge(self.tile, self.beuteArten())

    def angriff(self, beute):
        if (beute.istVersteckt() or self.game.geschuetzt(beute.tile) or beute.entkommtInDieLuft(self)
                or self.lohntNicht(beute)):
            return
        if self.alive and (self.game.frames - self.lastAttack) > FPSGAME:  # hoechstens ein Angriff pro Sekunde
            self.lastAttack = self.game.frames
            # nur so viele reissen, wie die Herde satt machen (mindestens eins); die Haelfte entkommt immer
            bedarf = math.ceil(1.3 * self.hunger * self.popGroesse / max(0.1, beute.getSize()))
            menge = max(1, min(int(self.popGroesse) * (2 if beute.getSize() < 2 else 1), math.ceil(beute.popGroesse * 0.5 * (1 - 0.7 * beute.selten)), bedarf))
            self.hunger += ANGRIFFHUNGER * min(menge, self.popGroesse) / self.popGroesse
            self.game.kampfaustragen(self, beute, menge)

    def angriffUeberstanden(self, verluste):
        """Wer davonkommt, war besser getarnt oder schneller: beides vererbt sich."""
        anteil = 0.05 + 0.25 * verluste / (self.popGroesse + verluste)
        self.gene[oekologie.TARNUNG] = min(oekologie.GEN_MAX, self.gene[oekologie.TARNUNG] + anteil)
        self.gene[oekologie.TEMPO] = min(oekologie.GEN_MAX, self.gene[oekologie.TEMPO] + 0.4 * anteil)

    def lohntNicht(self, beute):
        """Selten gewordene Beute zu suchen lohnt sich erst bei grossem Hunger; bis dahin erholt sie sich."""
        return beute.selten > 0.5 and self.hunger < 0.8 * self.getHungerResistence()

    def findeOpfer(self, sicht):
        opfer, minabstand = None, 16 * sicht + 1
        # Intelligenz: aufmerksame Jaeger lassen Beute links liegen, die staerker ist als sie selbst
        waehlerisch = self.aufmerksam()
        kraft = self.getPower() + self.rudelStaerke()
        for art in self.getAttackList():
            for moegl in self.game.herdenNachArt.get(art, ()):
                if not moegl.alive or self.lohntNicht(moegl) or abs(moegl.posx - self.posx) > minabstand or abs(moegl.posy - self.posy) > minabstand:
                    continue
                # Tarnung laesst die Beute weiter weg erscheinen, kleine Restbestaende sind schwer zu finden
                d = normabst(self.getPos(), moegl.getPos()) * 1.14 ** moegl.gene[oekologie.TARNUNG] \
                    * (1 + VERSTECKBONUS / moegl.popGroesse + SELTEN_VERSTECKT * moegl.selten)
                if (d < minabstand and self.erreichbar(moegl.getPos()) and not moegl.istVersteckt()
                        and not (waehlerisch and (moegl.getPower() > kraft or moegl.kann("giftig")))
                        and not self.game.geschuetzt(moegl.tile)):
                    opfer, minabstand = moegl, d
        return opfer

    def beuteSuchen(self, hungerGrenze=0.3):
        """Behaelt das aktuelle Ziel oder schaut regelmaessig in Sichtweite nach Beute."""
        sicht = self.basestats.get("Sicht", 1) + int(self.getInt()) // 2 + 3 * self.kann("scharfsinnig")  # klugere Jaeger sehen weiter
        ziel = self.opferImAuge
        if ziel is not None and (not ziel.alive or ziel.istVersteckt() or self.game.geschuetzt(ziel.tile)
                                 or normabst(self.getPos(), ziel.getPos()) > 16 * sicht * 1.5):
            self.opferImAuge = None  # tot oder entwischt
        if self.opferImAuge is None and self.hunger > hungerGrenze and self.game.frames >= self.naechsteSuche:
            self.naechsteSuche = self.game.frames + self.stats["Decinterval"] * FPSGAME / 5
            self.opferImAuge = self.findeOpfer(sicht)
        return self.opferImAuge

    def jagen(self, hungerGrenze=0.2):
        """Greift das Ziel an, sobald es nah genug ist, sonst Beute, die zufaellig im selben Feld ist."""
        if self.hunger <= hungerGrenze:
            return
        ziel = self.opferImAuge
        if ziel is not None and ziel.alive and normabst(self.getPos(), ziel.getPos()) < ANGRIFFSRADIUS:
            self.angriff(ziel)
            return
        for gegner in self.game.getLivingThingsInTile(self.tile):
            if gegner.desc in self.getAttackList() and gegner.alive:
                self.angriff(gegner)
                return

    # ---------------------------------------------------------------- Krankheit
    def istKrank(self):
        return self.game.frames < self.krankBis

    def anfaelligkeit(self):
        return 0.68 ** self.gene[oekologie.ABWEHR] * (0.35 if self.kann("abwehr") else 1)

    def anstecken(self):
        jetzt = self.game.frames
        if jetzt < self.immunBis or jetzt < self.krankBis:
            return False
        self.krankBis = jetzt + oekologie.SEUCHE_DAUER * FPSGAME
        self.immunBis = self.krankBis + oekologie.SEUCHE_IMMUN * FPSGAME
        self.gene[oekologie.ABWEHR] = min(oekologie.GEN_MAX, self.gene[oekologie.ABWEHR] + 0.35)  # Ueberlebende sind zaeher
        self.updateStats()
        return True

    # ---------------------------------------------------------------- Tempo
    def getMaxSpeedNow(self):
        if self.imFlug:
            return self.stats["SpeedFLY"] if self.canFly() else 1.3 * self.stats["Speed"]
        if self.hunt:
            nacht = NACHT_TEMPO if self.basestats.get("Nachtaktiv") and self.game.istNacht() else 1
            return self.stats["SpeedHUNT"] * nacht
        return self.stats["Speed"]

    def getRealSpeed(self):
        if self.istVersteckt() or self.schlaeft():
            return 0
        if self.game.frames < self.fluchtBis:  # auf der Flucht: kein Fressen, Sprint
            return self.getMaxSpeedNow() * self.speedMultTerrain * FLUCHTTEMPO
        return self.getMaxSpeedNow() * self.speedMultTerrain * self.speedMultEssen

    def changeAngle(self, angle, to=False):
        """to=True: Winkel setzen, sonst um angle drehen."""
        self.angle = angle if to else self.angle + angle
        self.direction = getSpeeds(1, self.angle)

    # ---------------------------------------------------------------- Werte
    def getPos(self):
        return self.posx, self.posy

    def getRealFitness(self):
        """1.01 = die Herde waechst um 1 % pro Sekunde, unter 1 schrumpft sie."""
        abweichung = (self.game.getTemp(self.terrain, self.tile) - self.stats["OptimalTemp"]) / self.stats["Temprange"]
        leer = max(0.0, self.hunger / self.getHungerResistence())
        satt = max(0.0, 1 - leer)
        nachwuchs = self.stats["Fitness"] - 1
        if nachwuchs > 0:
            nachwuchs *= SATT_FLEISCH * satt if self.fleischfresser else 1.2 * satt if self.basestats["CarniV"] else min(1.0, SATT_PFLANZEN * satt)
        w = 1 + nachwuchs - leer ** 3 * TODFAKTOR * (JAEGER_TOD if self.fleischfresser else 1)
        if self.istKrank():
            w -= oekologie.SEUCHE_STERBEN * self.anfaelligkeit()
        w -= REVIERKAMPF * self.enge
        if self.symbiose:
            w += SYMBIOSE_BONUS
        w += min(SELTEN_NACHWUCHS, 1.2 * (self.basestats["Fitness"] - 1)) * self.selten  # langsame Arten bleiben langsam
        return w * math.exp(-abweichung ** 2 / 2 * TEMPANPASSKOEFF)

    def getInt(self):
        return self.stats["Int"]

    def getPower(self):
        return self.stats["Power"]

    def getEatSpeed(self):
        return self.stats["Eatspeed"]

    def getSplitpop(self):
        """Ab dieser Groesse kann sich die Herde teilen. Ist die Insel voll, bleiben die Herden laenger zusammen."""
        return self.basestats["Splitpop"] * max(1.0, len(self.game.livingThings) / HERDEN_VIELE)

    def getEvasion(self):
        if self.game.frames < self.wachsamBis:  # hat den Raeuber bemerkt
            return self.stats["Evasion"] + WACHSAM_AUSWEICHEN
        return self.stats["Evasion"]

    def getPrecision(self):
        if self.basestats.get("Nachtaktiv") and self.game.istNacht():
            return self.stats["Precision"] + NACHT_PRAEZISION
        return self.stats["Precision"]

    def getHungerResistence(self):
        return self.stats["Hungerres"]

    def getHungerpersecNow(self):
        hunger = self.stats["HungerpersecFLY" if self.imFlug and self.canFly() else "Hungerpersec"]
        return hunger * JAEGER_HUNGER if self.fleischfresser else hunger

    def getSize(self):
        return self.stats["Size"]

    def getSwim(self):
        return self.stats["Swim"] if self.stats else self.basestats["Swim"]

    def isCarnivore(self):
        return self.basestats["CarniV"]

    def isHerbivore(self):
        return self.basestats["HerbiV"]

    def canFly(self):
        return self.basestats["Flying"]

    def isHunter(self):
        return self.basestats["Hunter"]

    def getAttackList(self):
        return self.basestats["Targets"]

    def changePop(self, change):
        self.popGroesse += change
        if self.popGroesse <= 0:
            self.alive = False

    def getPosTile(self):
        return getTile((self.posx, self.posy))


# ================================================================ Verhalten
class Weidetier(Lebewesen):
    """Laeuft umher und frisst Pflanzen."""

    def verhalten(self):
        self.umherlaufen()
        self.grasen()


class Raeuber(Lebewesen):
    """Jagt Beute; frisst zuerst, was schon tot im Feld liegt."""

    def verhalten(self):
        if self.hunger > 0 and self.fleischHier() > 0.1:
            self.speedMultEssen = 0
            self.tierfressen()
            self.opferImAuge = None
            self.hunt = False
            return
        self.speedMultEssen = 1
        if self.beuteSuchen() is not None:
            self.hinlaufen(self.opferImAuge.getPos())
            self.hunt = self.isHunter()
        else:
            self.hunt = False
            self.umherlaufen()
            self.nebenbeiFressen()
        self.jagen()

    def nebenbeiFressen(self):
        pass


class Allesfresser(Raeuber):
    """Jagt nur, wenn Pflanzen nicht reichen."""

    def beuteSuchen(self, hungerGrenze=0.6):
        return Raeuber.beuteSuchen(self, hungerGrenze)

    def jagen(self, hungerGrenze=0.6):
        Raeuber.jagen(self, hungerGrenze)

    def nebenbeiFressen(self):
        self.grasen(0.05)


class Fliegend(Lebewesen):
    """Fliegt zur Beute oder bei Hunger, landet zum Fressen."""
    ruheHunger = 0.6

    def verhalten(self):
        if self.hunger > 0 and self.fleischHier() > 0.1:
            self.nichtFliegen()
            self.speedMultEssen = 0
            self.tierfressen()
            self.opferImAuge = None
            return
        self.speedMultEssen = 1
        if self.beuteSuchen() is not None:
            self.fliegen()
            self.hinlaufen(self.opferImAuge.getPos())
        else:
            self.umherlaufen()
            if self.isHerbivore() and self.hunger > 0.05 and self.game.getPflanzenEssen(self.tile) > 0.5:
                self.nichtFliegen()
                if not self.imFlug:
                    self.grasen(0.05)
            elif self.hunger < self.ruheHunger:
                self.nichtFliegen()
            else:
                self.fliegen()
        self.jagen()


# ================================================================ Arten
class Schnecke(Weidetier):
    desc = "Schnecke"
    basestats = SCHNECKEBASESTATS


class Kaefer(Weidetier):
    desc = "Käfer"
    basestats = KAEFERBASESTATS


class Maus(Weidetier):
    desc = "Maus"
    basestats = MAUSBASESTATS


class Kaninchen(Weidetier):
    desc = "Kaninchen"
    basestats = KANINCHENBASESTATS
    fressTempo = 0.4


class Ziege(Weidetier):
    desc = "Ziege"
    basestats = ZIEGEBASESTATS

    def getSpeedMultInTerrain(self):
        if self.terrain in (HIGHMOUNTAIN, SNOWYMOUNTAIN, LOWMOUNTAINS):
            return 1
        return Lebewesen.getSpeedMultInTerrain(self)


class Doktorfisch(Weidetier):
    desc = "Doktorfisch"
    basestats = DOKTORFISCHBASESTATS


class Biber(Weidetier):
    """Bleibt am Wasser und baut dort Daemme (siehe Lebewesen.lebensraumGestalten)."""
    desc = "Biber"
    basestats = BIBERBASESTATS

    def umherlaufen(self):
        if self.game.frames >= self.lastAngleChange + self.stats["Decinterval"] * FPSGAME:
            wasser = self.game.naechstesWasser(self.tile, 6)
            if wasser is not None and random.random() < 0.6:
                self.hinlaufen((wasser[0] * 16 + 8, wasser[1] * 16 + 8))
                return
        Weidetier.umherlaufen(self)


class Biene(Lebewesen):
    """Fliegt immer, nascht Nektar und bestaeubt dabei die Pflanzen."""
    desc = "Biene"
    basestats = BIENEBASESTATS

    def verhalten(self):
        self.fliegen()
        if self.game.frames >= self.lastAngleChange + self.stats["Decinterval"] * FPSGAME:
            self.lastAngleChange = self.game.frames
            voraus = (self.posx + 40 * self.direction[0], self.posy + 40 * self.direction[1])
            ueberWasser = self.ausserhalb(*voraus) or SWIMIN[self.game.getTerrain(voraus)] > 0
            self.changeAngle(random.uniform(120, 240) if ueberWasser else random.uniform(-60, 60))
        self.speedMultEssen = 1
        if SWIMIN[self.terrain] == 0 and self.hunger > 0.02 and self.game.frames > self.wanderBis:
            if self.game.getPflanzenEssen(self.tile) > 0.05:
                self.speedMultEssen = 0.35
                self.pflanzenfressen()


class Falke(Fliegend):
    desc = "Falke"
    basestats = FALKEBASESTATS


class Singvogel(Fliegend):
    desc = "Singvogel"
    basestats = SINGVOGELBASESTATS
    ruheHunger = 0.5

    def beuteSuchen(self, hungerGrenze=0.5):  # pickt lieber Samen, solange es welche gibt
        return Fliegend.beuteSuchen(self, hungerGrenze)

    def jagen(self, hungerGrenze=0.5):
        Fliegend.jagen(self, hungerGrenze)


class Geier(Fliegend):
    """Jagt nicht, sondern sucht aus der Luft nach Aas."""
    desc = "Geier"
    basestats = GEIERBASESTATS
    ruheHunger = 0.3

    def verhalten(self):
        if self.hunger > 0.25 and self.fleischHier() <= 0.1 and self.game.frames >= self.naechsteSuche:
            self.naechsteSuche = self.game.frames + FPSGAME
            aas = self.game.naechstesAas(self.tile, self.basestats["Sicht"])
            if aas is not None:
                self.fliegen()
                self.hinlaufen((aas[0] * 16 + 8, aas[1] * 16 + 8))
        Fliegend.verhalten(self)


class Krabbe(Lebewesen):
    """Raeumt den Strand auf: frisst Aas und Algen."""
    desc = "Krabbe"
    basestats = KRABBEBASESTATS

    def verhalten(self):
        if self.hunger > 0 and self.fleischHier() > 0.1:
            self.speedMultEssen = 0
            self.tierfressen()
        else:
            self.umherlaufen()
            self.grasen()


class Fuchs(Raeuber):
    desc = "Fuchs"
    basestats = FUCHSBASESTATS


class Wolf(Raeuber):
    desc = "Wolf"
    basestats = WOLFBASESTATS


class Hai(Raeuber):
    desc = "Hai"
    basestats = HAIBASESTATS


class Frosch(Raeuber):
    desc = "Frosch"
    basestats = FROSCHBASESTATS


class Aal(Raeuber):
    desc = "Aal"
    basestats = AALBASESTATS


class Baer(Allesfresser):
    desc = "Bär"
    basestats = BAERBASESTATS


# Artname -> Klasse und Artname -> Grundwerte
ARTEN = {k.desc: k for k in (Maus, Schnecke, Kaefer, Kaninchen, Ziege, Doktorfisch, Biber, Biene, Singvogel, Frosch, Fuchs, Aal,
                             Falke, Wolf, Hai, Baer, Krabbe, Geier)}
ARTSTATS = {name: k.basestats for name, k in ARTEN.items()}
