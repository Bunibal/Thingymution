from animals import *
from gameconstants import *
from terrainstats import *
from Bildermusicsounds import MAPFILES
from skilltreeclass import *

import math

import numpy as np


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

# Spiel, animieren
class Game:
    def __init__(self, mapNr):
        self.mapFile, self.tilenbr = MAPFILES[mapNr]
        self.tilenbrx, self.tilenbry = self.tilenbr
        self.frames = 0
        self.tileMatrix = createListofLists(self.tilenbrx, self.tilenbry, 0)
        self.livingThings = []
        for x in range(self.tilenbrx):
            for y in range(self.tilenbry):
                self.tileMatrix[x][y] = {"PflanzenEssen": 0, "FrischFleisch": [], "Lebewesen": [],
                                         "Terrain": getTileTerrainAndSet(self.mapFile, (x, y))}
        self.terrainFoodRegen = np.zeros((self.tilenbrx, self.tilenbry))
        for x in range(self.tilenbrx):
            for y in range(self.tilenbry):
                terrains = self.tileMatrix[x][y]["Terrain"]
                mean = sum([PLANTGROWTH[t] for t in terrains]) / 4
                self.terrainFoodRegen[x, y] = mean
        self.pflanzenMenge = [np.zeros((self.tilenbrx, self.tilenbry)),
                              np.zeros((self.tilenbrx, self.tilenbry)),
                              np.zeros((self.tilenbrx, self.tilenbry))]
        # Von klein nach Gross geordnet
        self.mutations_list = []
        self.creatureIdCount = 0
        self.modifiers = []
        self.notifications = []
        self.unlockedMutations = []
        self.gespawnt = {}  # Tierart -> insgesamt neu gesetzte Tiere
        self.baue = []      # Baue kluger Beutetiere: {"pos", "art", "spieler", "entstanden"}
        self.mapNr = mapNr

    def levelmenu(self):
        pass

    def step(self):
        self.frames += 1
        self.pflanzenRegenerieren(1)
        if self.frames % FPSGAME == 0 and self.baue:  # verfallene und ueberflutete Baue entfernen
            self.baue = [b for b in self.baue if self.frames - b["entstanden"] < BAU_LEBENSDAUER * FPSGAME
                         and SWIMIN[self.getTerrain(b["pos"])] == 0]
        for obj in self.livingThings[:]:
            if obj.alive:
                if self.frames % BIGSTEPEVERY == obj.cycle:
                    obj.everyComplexFrame()
                else:
                    obj.everySimpleFrame()
            if not obj.alive:
                self.livingThings.remove(obj)
                self.tileMatrix[obj.tile[0]][obj.tile[1]]["Lebewesen"].remove(obj)
        for mod in self.modifiers[:]:
            if mod.duration >= 0 and (self.frames - mod.starttime) >= mod.duration * FPSGAME:
                print(mod.effectType, "has ended")
                self.modifiers.remove(mod)


    def addCreature(self, type, startpos, player=-1, startangle=None, info=None):
        newCreature = type(self, startpos, startangle, info)
        newCreature.id = self.creatureIdCount
        newCreature.player = player
        newCreature.cycle = random.randint(0, BIGSTEPEVERY - 1)
        self.creatureIdCount += 1
        if info is None:  # neu gesetzt (nicht durch Teilung entstanden), fuer die Statistik der Bots
            self.gespawnt[newCreature.desc] = self.gespawnt.get(newCreature.desc, 0) + newCreature.popGroesse
        self.livingThings.append(newCreature)
        self.sendNotification("Tier gespawnt", newCreature.desc)
        return newCreature

    def addModifier(self, effectType, duration=-1):
        mod = Modifier(effectType, self.frames, duration)
        self.modifiers.append(mod)

    def addTempModifier(self, amount, location, duration=-1):
        mod = TempModifier(self.frames, duration, amount, location)
        self.modifiers.append(mod)

    def getPflanzenEssen(self, tile, groesse = "ges"):
        if groesse == "ges":
            return sum(art[tile[0], tile[1]] for art in self.pflanzenMenge)
        return self.pflanzenMenge[groesse][tile[0], tile[1]]

    def setPflanzenEssen(self, tile, amount, size):
        self.pflanzenMenge[size][tile[0], tile[1]] = amount

    def essePflanzen(self, tile, amount, size):
        self.setPflanzenEssen(tile, self.getPflanzenEssen(tile) - amount, size)

    def getFrischFleischInfo(self, tile):
        return self.tileMatrix[tile[0]][tile[1]]["FrischFleisch"]

    def getFrischFleischMenge(self, tile, arten):
        gefunden = 0
        for stueck in self.getFrischFleischInfo(tile):
            if stueck[1] in arten:
                gefunden += stueck[3]
        return gefunden

    def getTemp(self, terrain, tile):
        extra = 0
        for mod in self.modifiers:
            if mod.effectType == "MODTEMPCHANGE" and mod.rect.collidepoint(tile):
                extra += mod.amount
        return TEMP[terrain] + extra + self.jahreszeit()[1]

    # ---------------------------------------------------------------- Jahreszeiten, Tag und Nacht
    def jahreszeitIndex(self):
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

    # ---------------------------------------------------------------- Baue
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
        tiere = sum(t.popGroesse for t in self.livingThings
                    if t.alive and t.player == herde.player and t.desc == herde.desc)
        return max(1, int(tiere * (1 + herde.getInt() / 4) / BAU_TIERE))

    def naechsterBau(self, herde, radius):
        """Naechster Bau derselben Art und desselben Spielers im Umkreis (Pixel)."""
        beste, abstand = None, radius
        for b in self.baue:
            if b["art"] == herde.desc and b["spieler"] == herde.player:
                d = math.dist(b["pos"], herde.getPos())
                if d < abstand:
                    beste, abstand = b, d
        return beste

    # ---------------------------------------------------------------- Artenvielfalt
    def artenProSpieler(self):
        arten = {}
        for tier in self.livingThings:
            if tier.alive and tier.player != -1:
                arten.setdefault(tier.player, set()).add(tier.desc)
        return arten

    def vielfaltFaktor(self, anzahlArten):
        return 1 + min(ARTENVIELFALT_MAX, ARTENVIELFALT_BONUS * max(0, anzahlArten - 1))

    # ---------------------------------------------------------------- Wildtiere
    def wildtiereAussetzen(self, anzahl=WILDHERDEN):
        """Wilde Herden (Spieler -1) an zufaelligen passenden Orten: das Spiel beginnt in einem Oekosystem."""
        arten = [Schnecke, Kaninchen, Kaefer, Maus, Ziege, Doktorfisch, Krabbe, Singvogel, Schnecke, Fuchs]
        for i in range(anzahl):
            klasse = arten[i % len(arten)]
            for _ in range(300):
                pos = (random.uniform(0, 16 * self.tilenbrx), random.uniform(0, 16 * self.tilenbry))
                terrain = self.getTerrain(pos)
                gueltig = klasse.basestats["ValidTerrains"]
                if (gueltig == "all" or terrain in gueltig) and SWIMIN[terrain] <= klasse.basestats["Swim"]:
                    self.addCreature(klasse, pos, -1)
                    break

    # ---------------------------------------------------------------- Gelaende formen (Umweltkarten)
    def gelaendeAendern(self, ziel, groesse, neu, nurLand=True):
        geaendert = []
        for x in range(ziel[0], ziel[0] + groesse):
            for y in range(ziel[1], ziel[1] + groesse):
                if not (0 <= x < self.tilenbrx and 0 <= y < self.tilenbry):
                    continue
                feld = self.tileMatrix[x][y]
                if nurLand and any(SWIMIN[t] > 0 for t in feld["Terrain"]):
                    continue  # Wasser bleibt Wasser
                feld["Terrain"] = [neu] * 4
                self.terrainFoodRegen[x, y] = PLANTGROWTH[neu]
                self.pflanzenMenge[0][x, y] = min(self.pflanzenMenge[0][x, y], PLANTGROWTH[neu] * MAXPFLANZEN)
                geaendert.append((x, y))
        self.sendNotification("Gelaende", {"felder": geaendert, "terrain": neu})
        return geaendert

    def aufforsten(self, targets):
        self.gelaendeAendern(targets[0], 4, FOREST)

    def duerre(self, targets):
        self.gelaendeAendern(targets[0], 5, DESERT)

    def flut(self, targets):
        # Land wird Kuestenwasser: Landtiere dort ertrinken, Fische und Krabben bekommen neuen Lebensraum
        self.gelaendeAendern(targets[0], 3, COASTWATER)

    # Frisst fleisch von den moeglichen Arten, gibt zurueck wieviel gegessen wurde
    def macheZuEssen(self, obj, menge):
        if menge > obj.popGroesse:
            print("Warnung! Zuviel zu essen gemacht!")
        obj.changePop(-menge)
        tilex, tiley = getTile(obj.getPos())
        self.tileMatrix[tilex][tiley]["FrischFleisch"].append([self.frames, obj.desc, 0, menge * obj.getSize()])

    def kampfaustragen(self, objekte1, objekte2, menge):
        prec1, ev2 = objekte1.getPrecision(), objekte2.getEvasion()
        if prec1 >= ev2:
            evchance = np.power(2.0, ev2 - prec1)
        else:
            evchance = 1 - np.power(2.0, prec1 - ev2)
        if random.random() > evchance:  # If not evaded
            if objekte1.getPower() > objekte2.getPower():
                self.macheZuEssen(objekte2, menge)

            elif objekte2.getPower() > objekte1.getPower():
                self.macheZuEssen(objekte1, menge)
            else:
                tode1 = np.random.binomial(menge, 0.5)
                self.macheZuEssen(objekte2, tode1)
                self.macheZuEssen(objekte1, menge - tode1)  # bei Gleichstand verlieren beide
        else:
            print(objekte1.desc, "evades", objekte2.desc)

    def pflanzenRegenerieren(self, frames):
        # for x in range(section, self.tilenbrx, numberofSections):
        #     for y in range(self.tilenbry):
        #         terrains = self.tileMatrix[x][y]["Terrain"]
        #         mean = sum([PLANTGROWTH[t] for t in terrains]) / 4
        #         essen = self.getPflanzenEssen((x, y))
        #         neuEssen = min(mean * MAXPFLANZEN, essen + mean * PFLANZENREGENERATION)
        #         self.tileMatrix[x][y]["PflanzenEssen"] = neuEssen
        added = self.pflanzenMenge[0] + \
                self.terrainFoodRegen * PFLANZENREGENERATION * self.jahreszeit()[2] * frames / FPSGAME
        self.pflanzenMenge[0] = np.minimum(self.terrainFoodRegen * MAXPFLANZEN, added)

    def getLivingThingsInTile(self, tile):
        if not ((0 <= tile[0] < self.tilenbrx) and (0 <= tile[1] < self.tilenbry)):
            return []
        return self.tileMatrix[tile[0]][tile[1]]["Lebewesen"]

    def getTerrain(self, pos, mapCoords=True):
        if not mapCoords:
            pos = self.getMapPos(pos)
        x, y = getTile(pos)
        x1, y1 = mult(pos, 1/8, True)
        xx, yy = x1 % 2, y1 % 2
        return self.tileMatrix[x][y]["Terrain"][xx + 2 * yy]

    def mutationMelden(self, creature, text, geklappt, player):
        # damit die Spieler sehen, welche Mutation passiert ist (client zeigt es ueber dem Tier an)
        self.sendNotification("Mutation", {"id": creature.id, "pos": creature.getPos(), "text": text,
                                           "geklappt": geklappt, "player": player})

    def giveMutation(self, creatureId, mutation, player=None):
        """Gibt die Mutation und liefert den Anzeigetext zurueck (None, falls die Herde nicht mehr lebt)."""
        target = self.getCreatureById(creatureId)
        if target == None:
            return None
        target.addMutation(mutation)
        text = "%s: %s!" % (target.desc, mutation["Anzeige"])
        self.mutationMelden(target, text, True, target.player if player is None else player)
        return text

    def mutate(self, creatureId, player):
        """Zufaellig eine der vom Spieler freigeschalteten Mutationen, die diese Herde noch bekommen kann
        (Pfade duerfen gemischt werden, siehe skilltrees.naechsteKnoten). Liefert den Anzeigetext zurueck."""
        creature = self.getCreatureById(creatureId)
        if creature is None:  # Herde ist inzwischen gestorben
            return None
        if len(knotenDerHerde(creature.mutationen)) == len(ALLE_KNOTEN):
            text = "%s: schon voll mutiert" % creature.desc
            self.mutationMelden(creature, text, False, player)
            return text
        moeglich = naechsteKnoten(creature.mutationen, self.unlockedMutations[player])
        if not moeglich:
            text = "%s: nichts Neues freigeschaltet" % creature.desc
            self.mutationMelden(creature, text, False, player)
            return text
        ebene, index = random.choice(moeglich)
        mutation = skilltreeslug[ebene][index]["Mutation"]
        creature.addMutation(mutation)
        text = "%s: %s!" % (creature.desc, mutation["Anzeige"])
        self.mutationMelden(creature, text, True, player)
        return text

    def unlockMutation(self, skilltreepos, playerNbr):
        self.unlockedMutations[playerNbr].append(skilltreepos)

    def isUnlocked(self, skilltreepos, playerNbr):
        return skilltreepos in self.unlockedMutations[playerNbr]

    # noch recht slow weil ich faul bin

    def getCreatureById(self, id):
        for c in self.livingThings:
            if c.id == id:
                return c
        return None

    def encodeGameState(self, tile, animalIds):
        stateall = [(obj.desc, obj.getPos(), obj.popGroesse,
                     obj.id, obj.player, obj.imFlug) for obj in self.livingThings]
        if (0 <= tile[0] < self.tilenbrx) and (0 <= tile[1] < self.tilenbry):
            stateextra = [self.getPflanzenEssen(tile)] + [(obj.desc, obj.getPos(), obj.popGroesse,
                                                           obj.id, obj.player, obj.imFlug,
                                                           obj.hunger, obj.getRealFitness(),
                                                           obj.getMutationNames()) for obj in
                                                          self.livingThings
                                                          if obj.id in animalIds or obj.tile == tile]
        else:
            stateextra = [None]
        return (stateall, stateextra)

    def addPlayer(self):
        self.unlockedMutations.append([])

    def retrieveNotifications(self):
        nots = self.notifications
        self.notifications = []
        return nots

    def sendNotification(self, type, content = None):
        self.notifications.append((type, content))

    def getpoints(self, players, amount):
        """Punkte dieser Wertung: Wert aller lebenden Tiere, mal Artenvielfalt-Faktor."""
        playerPts = players * [0]
        for tier in self.livingThings:
            if tier.player != -1:
                playerPts[tier.player] += (amount[tier.desc] * tier.popGroesse)
        arten = self.artenProSpieler()
        return [p * self.vielfaltFaktor(len(arten.get(i, ()))) for i, p in enumerate(playerPts)]

    # Events die durch Karten ausgelöst werden können
    def meteorShower(self, targetDummy=None):
        einschlaege = []
        for tier in self.livingThings:
            alter = self.frames - tier.geboren
            if random.randint(1, DEADDUDESMETEOR) == 1 and alter > 0:
                tier.alive = False
                einschlaege.append(tier.getPos())
        for _ in range(6):  # ein paar Meteore schlagen auch daneben ein
            einschlaege.append((random.uniform(0, 16 * self.tilenbrx), random.uniform(0, 16 * self.tilenbry)))
        self.sendNotification("Meteor", {"orte": einschlaege})

    # Hitze- und Kaeltewellen: hoechstens eine pro Runde (fuer alle Spieler zusammen), damit sie sich nicht stapeln
    def runde(self):
        return self.frames // (FPSGAME * SEKUNDENZUG)

    def welleMoeglich(self):
        return getattr(self, "letzteWelleRunde", -1) != self.runde()

    def heatWave(self, targetDummy=None):
        if self.welleMoeglich():
            self.letzteWelleRunde = self.runde()
            self.addTempModifier(HEATWAVEAMOUNT, (0, 0, 200, 200), HEATWAVEDURATION)
            self.sendNotification("Welle", {"betrag": HEATWAVEAMOUNT})

    def coolWave(self, targetDummy=None):
        if self.welleMoeglich():
            self.letzteWelleRunde = self.runde()
            self.addTempModifier(-COOLWAVEAMOUNT, (0, 0, 200, 200), COOLWAVEDURATION)  # Kaeltewelle kuehlt
            self.sendNotification("Welle", {"betrag": -COOLWAVEAMOUNT})

    def granade(self, targets):
        target = targets[0]
        self.sendNotification("Explosion", {"pos": ((target[0] + 2) * 16, (target[1] + 2) * 16)})
        for tier in self.livingThings:
            alter = self.frames - tier.geboren
            if pInRect(tier.tile, (target[0], target[1], 4, 4)) and alter > 0:
                tier.alive = False


if __name__ == "__main__":
    def createAndMonitor(typ, pos, mutations=[], steps=2000, printint=200):
        cr = game.addCreature(typ, pos)
        for mut in mutations:
            cr.mutationen.append(mut)
        for i in range(steps):
            game.step()
            if game.frames % printint == 0:
                print(cr.getPos(), cr.popGroesse, cr.hunger)
        print("Anzahl:", len(game.livingThings))


    def doSteps(n):
        for i in range(n):
            game.step()


    game = Game(0)
    for i in range(999):
        game.addCreature(Kaefer, (200, 1200))
        # game.addCreature(Maus, (200,1200))
        #game.addCreature(Falke, (200, 1200))
    createAndMonitor(Schnecke, (200, 1200),
                     ["MUTGETFAST", "MUTFITNESSBOOST", "MUTFITNESSBOOST", "MUTFITNESSBOOST", "MUTFITNESSBOOST"],
                     steps=5000)
    game = Game()
    createAndMonitor(Schnecke, (200, 1200), ["MUTFITNESSBOOST", "MUTGETFAST"], steps=5000)
    game = Game()
    createAndMonitor(Schnecke, (200, 1200), ["MUTGETFAST"], steps=5000)
    game = Game()
    createAndMonitor(Schnecke, (200, 1200), ["MUTFITNESSBOOST"], steps=5000)
