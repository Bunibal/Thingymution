"""KI-Gegner "Experte": ein kleines neuronales Netz (nur numpy), das durch Selbstspiel trainiert wird
(siehe trainieren.py).

Das Netz hat zwei Teile:
  Karten-Netz  bewertet jede Karte aus dem Spielzustand und der Kartenart
  Ort-Netz     bewertet moegliche Orte zum Aussetzen neuer Tiere (Temperatur, Futter, Beute, Gefahr, Nachbarn, ...)

Drei Modi:
  "voll"       (Standard) EIN Netz trifft alle Entscheidungen: Steine, Karten (auch "passen"), Orte,
               Mutationsbaum (auch "sparen"), Mutationsziele, Granatenziel. Es bekommt nur die moeglichen
               Aktionen und die Spielregeln, keine voreingestellten Gewichtungen; Startgewichte sind zufaellig.
  "rein"       Netz bewertet Karten und Orte von Null, Rest (Steinplanung, Baum, Ziele) per Regeln
  "korrektur"  aeltester Ansatz: Netz korrigiert nur die Schaetzungen des Schwer-Bots (Gewichte 0 = Schwer)
"""
import math
import os

import numpy as np

from bots import *

GEWICHTE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resources", "ki_experte.npz")

KARTENKLASSEN = [k for kat in KATEGORIEN for k in KARTEN_VORHANDEN[kat]]
TIERARTEN = list(TIERE)
N_ZUSTAND = 15  # 9 Grundwerte + Jahreszeit (4) + Nacht + Zahl eigener Arten
N_KARTE = N_ZUSTAND + len(KARTENKLASSEN) + 1   # letzte Stelle: Schaetzung des Schwer-Bots (nur im Modus "korrektur")
N_ORT = 12 + len(TIERARTEN)                     # erste Stelle: Ortsguete des Schwer-Bots (nur im Modus "korrektur")
VERSTECKT_KARTE, VERSTECKT_ORT = 16, 12
PASSEN = -2.0  # gibt das Karten-Netz weniger aus, spielt der Experte die Karte nicht (Zug frueher beenden)


def anzahlParameter(modus="korrektur"):
    if modus == "voll":
        return N_VOLL * VERSTECKT_VOLL + 2 * VERSTECKT_VOLL + 1
    return (N_KARTE * VERSTECKT_KARTE + 2 * VERSTECKT_KARTE + 1) + (N_ORT * VERSTECKT_ORT + 2 * VERSTECKT_ORT + 1)


def startParameter(rng=None, zufaellig=False, modus="korrektur"):
    """Erste Schicht klein zufaellig. Ausgabeschicht: 0 (Modus korrektur: spielt anfangs wie Schwer)
    oder ebenfalls zufaellig (Modus rein/voll: spielt anfangs wie ein Zufallsspieler)."""
    rng = rng or np.random.default_rng(0)
    if modus == "voll":
        p = np.zeros(anzahlParameter("voll"))
        n = N_VOLL * VERSTECKT_VOLL
        p[:n] = rng.normal(0, 1 / math.sqrt(N_VOLL), n)
        p[n + VERSTECKT_VOLL:n + 2 * VERSTECKT_VOLL] = rng.normal(0, 1 / math.sqrt(VERSTECKT_VOLL), VERSTECKT_VOLL)
        return p
    p = np.zeros(anzahlParameter())
    i = 0
    for n_in, n_h in ((N_KARTE, VERSTECKT_KARTE), (N_ORT, VERSTECKT_ORT)):
        p[i:i + n_in * n_h] = rng.normal(0, 1 / math.sqrt(n_in), n_in * n_h)
        i += n_in * n_h + n_h
        if zufaellig:
            p[i:i + n_h] = rng.normal(0, 1 / math.sqrt(n_h), n_h)
        i += n_h + 1
    return p


class Netz:
    """Zwei kleine MLPs (eine versteckte Schicht, tanh), alle Gewichte in einem flachen Vektor."""

    def __init__(self, parameter):
        p = np.asarray(parameter, dtype=float)
        self.teile = []
        i = 0
        for n_in, n_h in ((N_KARTE, VERSTECKT_KARTE), (N_ORT, VERSTECKT_ORT)):
            w1 = p[i:i + n_in * n_h].reshape(n_in, n_h); i += n_in * n_h
            b1 = p[i:i + n_h]; i += n_h
            w2 = p[i:i + n_h]; i += n_h
            b2 = p[i]; i += 1
            self.teile.append((w1, b1, w2, b2))

    def _rechne(self, teil, x):
        w1, b1, w2, b2 = self.teile[teil]
        return float(np.tanh(x @ w1 + b1) @ w2 + b2)

    def karte(self, merkmale):
        return self._rechne(0, merkmale)

    def ort(self, merkmale):
        return self._rechne(1, merkmale)


def ladeGewichte(pfad=GEWICHTE):
    """(Gewichte, Modus) oder (None, None), wenn es keine passende Datei gibt (z.B. nach neuen Tieren/Karten)."""
    if not os.path.exists(pfad):
        return None, None
    daten = np.load(pfad)
    parameter = daten["parameter"]
    modus = str(daten["modus"]) if "modus" in daten.files else "korrektur"
    return (parameter, modus) if len(parameter) == anzahlParameter(modus) else (None, None)


def erstelleNetzBot(game, player, parameter=None, modus=None, name="KI (Experte)"):
    """Experte mit trainierten Gewichten (oder den uebergebenen) im passenden Modus."""
    if parameter is None:
        parameter, modus = ladeGewichte()
    if parameter is not None and modus == "voll":
        return NetzBotVoll(game, player, parameter, name)
    return NetzBot(game, player, parameter, name, modus=modus or "rein")


class NetzBot(Bot):
    def __init__(self, game, player, parameter=None, name="KI (Experte)", modus="rein"):
        if parameter is None:
            parameter, geladen = ladeGewichte()
            if parameter is None:
                parameter, modus = np.zeros(anzahlParameter()), "korrektur"  # ohne Training: spielt wie Schwer
            else:
                modus = geladen
        self.netz = Netz(parameter)
        self.modus = modus
        # im reinen Modus braucht der Experte die Probe-Simulation des Schwer-Bots nicht (spart Zeit)
        Bot.__init__(self, game, player, "Schwer" if modus == "korrektur" else "Mittel")
        if modus == "rein":
            self.cfg = dict(STAERKEN["Schwer"], lernen=None)
        self.staerke = "Experte"
        self.name = name

    # ---------- Merkmale ----------
    def zustand(self):
        eigene, gegner = self.eigene(), self.gegner()
        ew, gw = self.wert(eigene), self.wert(gegner)
        return np.array([
            self.game.frames / (FPSGAME * GAMELENGTH),
            ew / (ew + gw + 1),
            math.log1p(ew) / 10, math.log1p(gw) / 10,
            len(eigene) / 50, len(gegner) / 50,
            len(self.game.unlockedMutations[self.player]) / 9,
            self.skillpunkte / 5,
            float(self.game.mapNr == 1),
        ] + [1.0 if i == self.game.jahreszeitIndex() else 0.0 for i in range(4)] + [
            float(self.game.istNacht()),
            len({t.desc for t in eigene}) / len(TIERARTEN),
        ])

    def ortMerkmale(self, klasse, pos, herden, guete):
        stats = klasse.basestats
        tile = getTile(pos)
        pflanzen = [self.game.getPflanzenEssen((x, y))
                    for x in range(max(0, tile[0] - 2), min(self.game.tilenbrx, tile[0] + 3))
                    for y in range(max(0, tile[1] - 2), min(self.game.tilenbry, tile[1] + 3))]
        eigeneNah = gegnerNah = beute = gefahr = konkurrenz = 0
        dEigen = dGegner = 1000.0
        for t in herden:
            d = math.dist(t.getPos(), pos)
            if t.player == self.player:
                dEigen = min(dEigen, d)
                eigeneNah += d < 100
            elif t.player != -1:
                dGegner = min(dGegner, d)
                gegnerNah += d < 100
            if d < 120 and t.desc in stats["Targets"]:
                beute += t.popGroesse
            if d < 150 and klasse.desc in t.basestats["Targets"]:
                gefahr += t.popGroesse
            if d < 60 and t.basestats["HerbiV"] and stats["HerbiV"]:
                konkurrenz += t.popGroesse
        art = np.zeros(len(TIERARTEN))
        art[TIERARTEN.index(klasse.desc)] = 1
        return np.concatenate([[
            math.log(guete + 1e-3) / 5 if guete is not None else 0.0,
            tempFaktor(stats, self.game.getTemp(self.game.getTerrain(pos), tile)),
            sum(pflanzen) / len(pflanzen) / 2,
            eigeneNah / 5, gegnerNah / 5,
            math.log1p(beute) / 5, math.log1p(gefahr) / 5, math.log1p(konkurrenz) / 5,
            min(dEigen, 1000) / 500, min(dGegner, 1000) / 500,
            self.game.frames / (FPSGAME * GAMELENGTH),
            float(self.game.mapNr == 1),
        ], art])

    # ---------- Entscheidungen ----------
    def besterOrt(self, tierKlasse, herden):
        bester, besteGuete, besterScore = None, 0, None
        for pos in self.kandidaten(tierKlasse, herden):
            if not self.terrainOk(tierKlasse, pos):  # Spielregel: dort kann das Tier nicht leben
                continue
            if self.modus == "rein":
                g, score = 1.0, self.netz.ort(self.ortMerkmale(tierKlasse, pos, herden, None))
            else:
                g = self.ortBewerten(tierKlasse, pos, herden)
                score = math.log(g + 1e-3) + self.netz.ort(self.ortMerkmale(tierKlasse, pos, herden, g))
            if besterScore is None or score > besterScore:
                bester, besteGuete, besterScore = pos, g, score
        return bester, besteGuete

    def kartenWert(self, karte, herden):
        art = np.zeros(len(KARTENKLASSEN))
        art[KARTENKLASSEN.index(type(karte))] = 1
        if self.modus == "rein":
            ausgabe = self.netz.karte(np.concatenate([self.zustand(), art, [0.0]]))
            # Wert > 0 heisst spielen; sehr niedrige Ausgabe = lieber nicht spielen
            return 0.0 if ausgabe < PASSEN else math.exp(min(ausgabe, 10))
        basis = max(0.0, Bot.kartenWert(self, karte, herden))
        merkmale = np.concatenate([self.zustand(), art, [math.log1p(basis) / 10]])
        # Korrektur auf der log-Skala, Ergebnis bleibt >= 0 (wird auch fuer die Steinplanung gebraucht)
        return math.expm1(max(0.0, math.log1p(basis) + self.netz.karte(merkmale)))


# ================================================================== Modus "voll": ein Netz fuer alle Entscheidungen
from skilltrees import ALLE_KNOTEN, naechsteKnoten  # noqa: E402

AKTIONSARTEN = ["stein", "karte", "passen", "ort", "herde", "ziel", "knoten", "sparen"]
_teile = [("zustand", N_ZUSTAND), ("typ", len(AKTIONSARTEN)), ("karte", len(KARTENKLASSEN)),
          ("kategorie", len(ZUGBUTTONS) + 1), ("art", len(TIERARTEN)), ("knoten", len(ALLE_KNOTEN) + 1),
          ("ort", 10), ("herde", 5), ("ziel", 4)]
OFF = {}
N_VOLL = 0
for _name, _laenge in _teile:
    OFF[_name] = N_VOLL
    N_VOLL += _laenge
VERSTECKT_VOLL = 24


class NetzVoll:
    def __init__(self, parameter):
        p = np.asarray(parameter, dtype=float)
        n = N_VOLL * VERSTECKT_VOLL
        self.w1 = p[:n].reshape(N_VOLL, VERSTECKT_VOLL)
        self.b1 = p[n:n + VERSTECKT_VOLL]
        self.w2 = p[n + VERSTECKT_VOLL:n + 2 * VERSTECKT_VOLL]
        self.b2 = p[n + 2 * VERSTECKT_VOLL]

    def werte(self, X):
        return np.tanh(X @ self.w1 + self.b1) @ self.w2 + self.b2


class NetzBotVoll(Bot):
    """Alle Entscheidungen trifft das Netz; der Bot liefert nur die moeglichen Aktionen (Spielregeln)."""

    def __init__(self, game, player, parameter, name="KI (Experte)"):
        Bot.__init__(self, game, player, "Leicht")  # nur Grundfunktionen (terrainOk, eigene, gegner, ...)
        self.netz = NetzVoll(parameter)
        self.modus = "voll"
        self.staerke = "Experte"
        self.name = name

    # ---------- Hilfen ----------
    zustand = NetzBot.zustand

    def zeilen(self, typ, teile):
        """Eine Eingabezeile pro Moeglichkeit: Zustand + Aktionsart + die Merkmale dieser Moeglichkeit."""
        basis = np.zeros(N_VOLL)
        basis[OFF["zustand"]:OFF["zustand"] + N_ZUSTAND] = self.zustand()
        basis[OFF["typ"] + AKTIONSARTEN.index(typ)] = 1
        X = np.repeat(basis[None, :], max(1, len(teile)), axis=0)
        for i, merkmale in enumerate(teile):
            for name, werte in merkmale:
                if isinstance(werte, int):  # one-hot
                    X[i, OFF[name] + werte] = 1
                else:
                    X[i, OFF[name]:OFF[name] + len(werte)] = werte
        return X

    def besteWahl(self, typ, teile, extraTyp=None):
        """Index der besten Moeglichkeit; mit extraTyp ("passen"/"sparen") gibt len(teile) die Extra-Option an."""
        X = self.zeilen(typ, teile)
        if extraTyp is not None:
            X = np.vstack([X, self.zeilen(extraTyp, [[]])])
        return int(np.argmax(self.netz.werte(X)))

    def artIndex(self, art):
        return TIERARTEN.index(art)

    # ---------- Merkmale einzelner Moeglichkeiten ----------
    def ortTeile(self, klasse, pos, herden):
        stats = klasse.basestats
        tile = getTile(pos)
        pflanzen = [self.game.getPflanzenEssen((x, y))
                    for x in range(max(0, tile[0] - 2), min(self.game.tilenbrx, tile[0] + 3))
                    for y in range(max(0, tile[1] - 2), min(self.game.tilenbry, tile[1] + 3))]
        eigeneNah = gegnerNah = beute = gefahr = konkurrenz = 0
        dEigen = dGegner = 1000.0
        for t in herden:
            d = math.dist(t.getPos(), pos)
            if t.player == self.player:
                dEigen = min(dEigen, d)
                eigeneNah += d < 100
            elif t.player != -1:
                dGegner = min(dGegner, d)
                gegnerNah += d < 100
            if d < 120 and t.desc in stats["Targets"]:
                beute += t.popGroesse
            if d < 150 and klasse.desc in t.basestats["Targets"]:
                gefahr += t.popGroesse
            if d < 60 and t.basestats["HerbiV"] and stats["HerbiV"]:
                konkurrenz += t.popGroesse
        rand = sum(self.terrainOk(klasse, (pos[0] + 24 * math.cos(a), pos[1] + 24 * math.sin(a))) for a in (0, 1.57, 3.14, 4.71))
        return [("art", self.artIndex(klasse.desc)), ("ort", [
            tempFaktor(stats, self.game.getTemp(self.game.getTerrain(pos), tile)), sum(pflanzen) / len(pflanzen) / 2,
            eigeneNah / 5, gegnerNah / 5, math.log1p(beute) / 5, math.log1p(gefahr) / 5, math.log1p(konkurrenz) / 5,
            min(dEigen, 1000) / 500, min(dGegner, 1000) / 500, rand / 4])]

    def herdeTeile(self, t):
        frei = self.game.unlockedMutations[self.player]
        return [("art", self.artIndex(t.desc)), ("herde", [
            math.log1p(t.popGroesse) / 5, t.hunger / 2, (t.getRealFitness() - 1) * 20,
            len(t.mutationen) / 9, len(naechsteKnoten(t.mutationen, frei)) / 9])]

    def zielTeile(self, ziel, herden):
        eigen = gegner = wild = n = 0
        for h in herden:
            if pInRect(h.tile, (ziel[0], ziel[1], 4, 4)) and self.game.frames - h.geboren > 0:
                n += 1
                w = herdenWert(h)
                if h.player == self.player:
                    eigen += w
                elif h.player == -1:
                    wild += w
                else:
                    gegner += w
        return [("ziel", [math.log1p(eigen) / 10, math.log1p(gegner) / 10, math.log1p(wild) / 10, n / 10])]

    # ---------- Entscheidungen ----------
    def baumEntscheiden(self):
        frei = self.game.unlockedMutations[self.player]
        while True:
            optionen = [k for k in ALLE_KNOTEN if freischaltbar(k, frei) and kosten(k) <= self.skillpunkte]
            if not optionen:
                return
            teile = [[("knoten", [1.0 if j == ALLE_KNOTEN.index(k) else 0.0 for j in range(len(ALLE_KNOTEN))]
                                  + [kosten(k) / 3])] for k in optionen]
            wahl = self.besteWahl("knoten", teile, "sparen")
            if wahl == len(optionen):
                return  # sparen
            k = optionen[wahl]
            self.skillpunkte -= kosten(k)
            self.game.unlockMutation(k, self.player)

    def steineVerteilen(self, herden):
        steine = [0] * len(ZUGBUTTONS)
        for _ in range(STEINEANZAHL):
            teile = [[("kategorie", [1.0 if j == kat else 0.0 for j in range(len(ZUGBUTTONS))] + [steine[kat] / STEINEANZAHL])]
                     for kat in range(len(ZUGBUTTONS))]
            steine[self.besteWahl("stein", teile)] += 1
        return steine

    def spielbar(self, karte):
        """Spielregeln: Welle nur, wenn diese Runde noch keine war; Mutationen nur, wenn eine Herde mutieren kann."""
        if isinstance(karte, (Heatwave, Coolwave)):
            return self.game.welleMoeglich()
        if karte.type in ("Mutiere", "Mutation"):
            return bool(self.mutierbar(karte))
        return True

    def mutierbar(self, karte):
        if karte.type == "Mutation":
            return self.eigene()
        frei = self.game.unlockedMutations[self.player]
        return [t for t in self.eigene() if naechsteKnoten(t.mutationen, frei)]

    def ortWahl(self, klasse, herden):
        kandidaten = [(random.uniform(0, self.breite), random.uniform(0, self.hoehe)) for _ in range(40)]
        for t in random.sample(herden, min(15, len(herden))):  # neutral: in der Naehe beliebiger Herden
            kandidaten.append((t.posx + random.uniform(-60, 60), t.posy + random.uniform(-60, 60)))
        kandidaten = [p for p in kandidaten if self.terrainOk(klasse, p)]
        if not kandidaten:
            return None
        return kandidaten[self.besteWahl("ort", [self.ortTeile(klasse, p, herden) for p in kandidaten])]

    def zielWahl(self, herden):
        kandidaten = [(random.randrange(self.game.tilenbrx), random.randrange(self.game.tilenbry)) for _ in range(10)]
        for h in random.sample(herden, min(30, len(herden))):
            kandidaten.append((h.tile[0] - 2, h.tile[1] - 2))
        return kandidaten[self.besteWahl("ziel", [self.zielTeile(z, herden) for z in kandidaten])]

    def karteSpielenNetz(self, karte):
        herden = [t for t in self.game.livingThings if t.alive]
        if karte.type in SPAWNTYPEN:
            self.tiere = []
            karte.spielen(self)
            klasse = TIERE[karte.art]
            pos = self.ortWahl(klasse, herden)
            if pos is None:
                return "findet keinen Platz für %s" % karte.art
            for art in self.tiere:
                ziel = (pos[0] + random.uniform(-16, 16), pos[1] + random.uniform(-16, 16))
                self.game.addCreature(TIERE[art], ziel if self.terrainOk(klasse, ziel) else pos, self.player)
            return "setzt %ix %s" % (len(self.tiere), karte.art)
        if karte.type in ("Mutiere", "Mutation"):
            herdenListe = self.mutierbar(karte)
            werte = self.netz.werte(self.zeilen("herde", [self.herdeTeile(t) for t in herdenListe]))
            reihenfolge = [herdenListe[i] for i in np.argsort(-werte)]
            if karte.type == "Mutiere":
                texte = [self.game.mutate(t.id, self.player) for t in reihenfolge[:karte.targetNbr]]
            else:
                self.mutations_list = []
                karte.spielen(self)
                texte = [self.game.giveMutation(t.id, m, self.player) for t, m in zip(reihenfolge, self.mutations_list)]
            return "mutiert: " + ", ".join(texte)
        if karte.type == "Umwelt":
            name = EVENTNAMEN.get(type(karte), karte.desc)
            if karte.targeting == "TILE":
                ziel = self.zielWahl(herden)
                karte.spielen(self, [ziel])
                return "%s auf Feld %s" % (name, ziel)
            karte.spielen(self)
            return name
        return karte.desc

    def zugMachen(self):
        self.skillpunkte += SKILLPUNKTEPROZUG
        self.baumEntscheiden()
        hand = handkarten(self.steineVerteilen(None))
        aktionen = []
        for _ in range(min(ANZAHLKARTENSPIELEN, len(hand))):
            optionen = [k for k in hand if self.spielbar(k)]
            if not optionen:
                break
            wahl = self.besteWahl("karte", [[("karte", KARTENKLASSEN.index(type(k)))] for k in optionen], "passen")
            if wahl == len(optionen):
                break  # Netz moechte passen
            karte = optionen[wahl]
            hand.remove(karte)
            aktionen.append(self.karteSpielenNetz(karte))
        return aktionen
