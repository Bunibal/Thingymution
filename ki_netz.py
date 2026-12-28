"""KI-Gegner "Experte": plant wie der Schwer-Bot, laesst aber ein gelerntes Wertnetz schaetzen, wie gut eine Herde an einem
Ort gedeihen wird.

Das Netz (nur numpy, eine versteckte Schicht) bekommt Tierart, Klima, Futter, Beute, Raeuber, Nachbarn, Jahreszeit und Restzeit
und sagt voraus, wie gross die Linie dieser Herde (sie und alle Nachkommen) bis zum Spielende im Schnitt sein wird.
Es lernt aus protokollierten Bot-Partien, siehe trainieren.py.
"""
import os

import numpy as np

from bots import *

GEWICHTE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resources", "ki_experte.npz")
TIERARTEN = sorted(ARTEN)
N_GELAENDE = len(TERRAINNAMEN)
N_ZAHLEN = 18
N_MERKMALE = N_ZAHLEN + 4 + len(TIERARTEN) + N_GELAENDE
VERSTECKT = 40


class Umfeld:
    """Alle Herden als Felder, damit viele Orte auf einmal bewertet werden koennen."""

    def __init__(self, game, herden, spieler):
        self.game, self.spieler = game, spieler
        self.pos = np.array([t.getPos() for t in herden], float).reshape(-1, 2)
        self.pop = np.array([t.popGroesse for t in herden], float)
        self.art = np.array([TIERARTEN.index(t.desc) for t in herden], int)
        self.eigen = np.array([t.player == spieler for t in herden], bool)

    def merkmale(self, klasse, orte):
        """Eine Zeile pro Ort."""
        game, stats = self.game, klasse.basestats
        orte = np.asarray(orte, float).reshape(-1, 2)
        X = np.zeros((len(orte), N_MERKMALE))
        rest = max(0.0, 1 - game.frames / (FPSGAME * SEKUNDENZUG * game.runden))
        saison = game.jahreszeit()[1]
        # welche Arten zaehlen als Beute, Raeuber, Konkurrenz
        namen = TIERARTEN
        beute = np.array([a in stats["Targets"] for a in namen], float)
        raeuber = np.array([klasse.desc in ARTSTATS[a]["Targets"] for a in namen], float)
        gleich = np.array([a == klasse.desc for a in namen], float)
        konkurrenz = np.array([a != klasse.desc and (bool(ARTSTATS[a]["HerbiV"] and stats["HerbiV"])
                                                     or bool(set(ARTSTATS[a]["Targets"]) & set(stats["Targets"])))
                               for a in namen], float)
        if len(self.pop):
            d = np.hypot(orte[:, None, 0] - self.pos[None, :, 0], orte[:, None, 1] - self.pos[None, :, 1])
            nah, weit = (d < 70) * self.pop, (d < 170) * self.pop
            summe = lambda gewicht, maske: np.log1p(maske @ gewicht[self.art]) / 4
            X[:, 0], X[:, 1] = summe(beute, nah), summe(beute, weit)
            X[:, 2], X[:, 3] = summe(raeuber, nah), summe(raeuber, weit)
            X[:, 4], X[:, 5] = summe(gleich, nah), summe(gleich, weit)
            X[:, 6], X[:, 7] = summe(konkurrenz, nah), summe(konkurrenz, weit)
            X[:, 8] = np.log1p(beute[self.art] @ self.pop) / 5
            X[:, 9] = np.log1p(raeuber[self.art] @ self.pop) / 5
            X[:, 10] = np.log1p(gleich[self.art] @ self.pop) / 5
            X[:, 11] = np.log1p(self.pop.sum()) / 8
        for i, (x, y) in enumerate(orte):
            tx, ty = getTile((x, y))
            terrain = game.getTerrain((x, y))
            fenster = np.s_[max(0, tx - 2):tx + 3, max(0, ty - 2):ty + 3]
            temp = game.getTemp(terrain, (tx, ty))
            X[i, 12] = np.clip((temp - stats["OptimalTemp"]) / stats["Temprange"], -3, 3)
            X[i, 13] = np.clip((temp - saison - stats["OptimalTemp"]) / stats["Temprange"], -3, 3)
            X[i, 14] = game.pflanzen[fenster].mean() / 2
            X[i, 15] = game.terrainFoodRegen[fenster].mean()
            X[i, N_ZAHLEN + 4 + len(namen) + terrain] = 1
        X[:, 16] = rest
        X[:, 17] = np.log(game.tilenbrx / 60)
        X[:, N_ZAHLEN + game.jahreszeitIndex()] = 1
        X[:, N_ZAHLEN + 4 + namen.index(klasse.desc)] = 1
        return X


class Wertnetz:
    """Vorhersage: Wurzel der mittleren Liniengroesse, geteilt durch die Startgroesse."""

    def __init__(self, w1, b1, w2, b2):
        self.w1, self.b1, self.w2, self.b2 = w1, b1, w2, b2

    def vorhersage(self, X):
        return np.maximum(0.0, np.tanh(X @ self.w1 + self.b1) @ self.w2 + self.b2) ** 2

    def speichern(self, pfad=GEWICHTE):
        np.savez_compressed(pfad, w1=self.w1.astype(np.float32), b1=self.b1.astype(np.float32),
                            w2=self.w2.astype(np.float32), b2=np.float32(self.b2))

    @staticmethod
    def laden(pfad=GEWICHTE):
        """None, wenn es keine passenden Gewichte gibt (z.B. nach neuen Tierarten): dann neu trainieren."""
        if not os.path.exists(pfad):
            return None
        d = np.load(pfad)
        if "w1" not in d.files or d["w1"].shape[0] != N_MERKMALE:
            return None
        return Wertnetz(d["w1"], d["b1"], d["w2"], float(d["b2"]))


class NetzBot(Bot):
    def __init__(self, game, player, charakter=None, netz=None):
        self.netz = netz or Wertnetz.laden()
        self._umfeld = (None, None)
        Bot.__init__(self, game, player, "Schwer", charakter)
        self.cfg = dict(self.cfg, rauschen=0.0, positionen=60, mutationen=2, eingreifen=1)  # ohne Fehlgriffe, kennt den Wert der Mutationen
        self.staerke, self.name = "Experte", "KI (Experte)"

    def umfeld(self, herden):
        if self._umfeld[0] is not herden:
            self._umfeld = (herden, Umfeld(self.game, herden, self.player))
        return self._umfeld[1]

    def besterOrt(self, tierKlasse, herden):
        """Der Ort mit der hoechsten vorhergesagten Liniengroesse; diese ist zugleich die Guete."""
        if self.netz is None:
            return Bot.besterOrt(self, tierKlasse, herden)
        orte = [p for p in self.kandidaten(tierKlasse, herden) if self.terrainOk(tierKlasse, p)]
        if not orte:
            return None, 0
        werte = self.netz.vorhersage(self.umfeld(herden).merkmale(tierKlasse, orte))
        i = int(np.argmax(werte))
        return orte[i], float(werte[i])

    def zukunftsFaktor(self, art):
        if self.netz is None:
            return Bot.zukunftsFaktor(self, art)
        return self.game.runden - self.game.frames / (SEKUNDENZUG * FPSGAME)  # Wachstum steckt schon in der Guete
