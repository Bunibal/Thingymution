"""Trainiert den KI-Gegner "Experte" (ki_netz.py) und misst, wie gut die Tierarten gedeihen (fuer den Schwer-Bot).

1. Bots verschiedener Staerke spielen gegeneinander. Fuer jede ausgesetzte Herde wird das Umfeld notiert und am Ende, wie
   gross ihre Linie (sie und alle Nachkommen) im Mittel war.
2. Ein kleines Netz lernt, aus dem Umfeld diese Groesse vorherzusagen -> resources/ki_experte.npz
3. Die Mittelwerte pro Tierart kommen nach resources/ki_wissen.json

    python trainieren.py                    # 80 Partien, einige Minuten
    python trainieren.py --partien 300      # genauer
    python trainieren.py --experte          # auch der bisherige Experte spielt mit (zweite Runde Lernen)

Nach neuen Tierarten oder geaenderten Regeln neu trainieren.
"""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)

import argparse  # noqa: E402
import json  # noqa: E402
import multiprocessing as mp  # noqa: E402
import random  # noqa: E402
import time  # noqa: E402

import numpy as np  # noqa: E402

ORDNER = os.path.join(HIER, "ki_training")
WISSEN_DATEI = os.path.join(HIER, "resources", "ki_wissen.json")


def partie(auftrag):
    """Eine Partie. Ergebnis: (Merkmale, Zielwerte, Arten) aller ausgesetzten Herden."""
    seed, staerken, mapNr = auftrag
    from ki_netz import (Umfeld, erstelleBot, Game, FPSGAME, SEKUNDENZUG, SEKUNDENPUNKTE, GAMELENGTH, STEINEANZAHL)
    random.seed(seed)
    np.random.seed(seed)
    game = Game(mapNr)
    bots = [erstelleBot(game, i, s) for i, s in enumerate(staerken)]
    game.wildtiereAussetzen()
    spawns = {}  # Linie -> [Merkmale, Startgroesse, Summe, Wertungen, Art]
    original = game.addCreature

    def addCreature(klasse, pos, player=-1, startangle=None, info=None, eltern=None):
        if eltern is not None or player < 0:
            return original(klasse, pos, player, startangle, info, eltern)
        x = Umfeld(game, [t for t in game.livingThings if t.alive], player).merkmale(klasse, [pos])[0]
        neu = original(klasse, pos, player, startangle, info, eltern)
        spawns[neu.linie] = [x, neu.popGroesse, 0.0, 0, klasse.desc]
        return neu
    game.addCreature = addCreature
    ende = GAMELENGTH * FPSGAME
    while game.frames < ende:
        if game.frames % (FPSGAME * SEKUNDENZUG) == 0:
            for bot in bots:
                if random.random() < 0.25:  # ab und zu ganz andere Karten, damit das Netz alles kennenlernt
                    bot.steineVerteilen = lambda herden: random.choice([[0, 0, 0, STEINEANZAHL, 0], [0, 0, 0, 0, STEINEANZAHL],
                                                                        [0, 0, STEINEANZAHL, 0, 0]])
                bot.zugMachen()
                bot.__dict__.pop("steineVerteilen", None)
        game.step()
        game.retrieveNotifications()
        if game.frames % (FPSGAME * SEKUNDENPUNKTE) == 0:
            for s in spawns.values():
                s[3] += 1
            for t in game.livingThings:
                if t.linie in spawns:
                    spawns[t.linie][2] += t.popGroesse
    daten = [s for s in spawns.values() if s[3] >= 4]
    return (np.array([s[0] for s in daten], np.float32), np.array([s[2] / s[3] / s[1] for s in daten], np.float32),
            [s[4] for s in daten])


def lernen(X, y, versteckt, epochen=60, seed=0):
    """Adam auf der Wurzel der Zielwerte (daempft die wenigen riesigen Linien)."""
    rng = np.random.default_rng(seed)
    ziel = np.sqrt(np.minimum(y, 60))
    p = [rng.normal(0, 1 / np.sqrt(X.shape[1]), (X.shape[1], versteckt)), np.zeros(versteckt),
         rng.normal(0, 1 / np.sqrt(versteckt), versteckt), np.array(ziel.mean())]
    m, v = [np.zeros_like(q) for q in p], [np.zeros_like(q) for q in p]
    schritt = 0
    for epoche in range(epochen):
        rate = 0.004 * (1 - epoche / epochen) + 0.0002
        reihenfolge = rng.permutation(len(X))
        for i in range(0, len(X), 128):
            teil = reihenfolge[i:i + 128]
            h = np.tanh(X[teil] @ p[0] + p[1])
            fehler = (h @ p[2] + p[3] - ziel[teil]) / len(teil)
            rueck = np.outer(fehler, p[2]) * (1 - h * h)
            grad = [X[teil].T @ rueck + 3e-4 * p[0], rueck.sum(0), h.T @ fehler + 3e-4 * p[2], fehler.sum()]
            schritt += 1
            for k in range(4):
                m[k] = 0.9 * m[k] + 0.1 * grad[k]
                v[k] = 0.999 * v[k] + 0.001 * grad[k] ** 2
                p[k] = p[k] - rate * (m[k] / (1 - 0.9 ** schritt)) / (np.sqrt(v[k] / (1 - 0.999 ** schritt)) + 1e-8)
    return p


def main():
    from ki_netz import Wertnetz, VERSTECKT, POINTS
    parser = argparse.ArgumentParser(description="Trainiert den Experten")
    parser.add_argument("--partien", type=int, default=80)
    parser.add_argument("--kerne", type=int, default=os.cpu_count())
    parser.add_argument("--experte", action="store_true", help="der bisherige Experte spielt mit")
    parser.add_argument("--seed", type=int, default=int(time.time()) % 10 ** 6)
    parser.add_argument("--behalten", action="store_true", help="Daten frueherer Laeufe (ki_training/) mitbenutzen")
    args = parser.parse_args()
    rng = random.Random(args.seed)
    auswahl = ["Leicht", "Mittel", "Schwer", "Schwer"] + ["Experte"] * (3 * args.experte)
    auftraege = [(args.seed + n, [rng.choice(auswahl) for _ in range(rng.choice([2, 3, 4]))], 1) for n in range(args.partien)]
    start = time.time()
    with mp.Pool(args.kerne) as pool:
        teile = []
        for n, ergebnis in enumerate(pool.imap_unordered(partie, auftraege)):
            teile.append(ergebnis)
            print("Partie %i/%i (%.0f s)" % (n + 1, len(auftraege), time.time() - start), flush=True)
    X = np.concatenate([t[0] for t in teile])
    y = np.concatenate([t[1] for t in teile])
    arten = np.array(sum((t[2] for t in teile), []))
    os.makedirs(ORDNER, exist_ok=True)
    archiv = os.path.join(ORDNER, "daten.npz")
    if args.behalten and os.path.exists(archiv):
        alt = np.load(archiv)
        X, y, arten = np.concatenate([alt["X"], X]), np.concatenate([alt["y"], y]), np.concatenate([alt["arten"], arten])
    np.savez_compressed(archiv, X=X, y=y, arten=arten)
    # ein Zehntel zum Pruefen zurueckhalten
    prob = np.random.default_rng(1).random(len(X)) < 0.1
    netz = Wertnetz(*lernen(X[~prob].astype(float), y[~prob].astype(float), VERSTECKT))
    korrelation = np.corrcoef(np.sqrt(netz.vorhersage(X[prob])), np.sqrt(np.minimum(y[prob], 60)))[0, 1]
    netz.speichern()
    wissen = {}
    print("%-12s %7s %8s %14s" % ("Art", "Herden", "Groesse", "Punkte/Karte"))
    from cards import SpawnTier
    from gameelements import KARTEN_VORHANDEN, TIERE
    anzahl = {k.art: k.anz for liste in KARTEN_VORHANDEN.values() for k in liste if issubclass(k, SpawnTier)}
    for art in sorted(set(arten)):
        werte = np.minimum(y[arten == art], 60)
        wissen[str(art)] = round(float(werte.mean()), 3)
        print("%-12s %7i %8.2f %14.0f" % (art, len(werte), werte.mean(),
                                          werte.mean() * TIERE[art].basestats["Startpop"] * anzahl[art] * POINTS[art]))
    with open(WISSEN_DATEI, "w") as f:
        json.dump(wissen, f, indent=1, ensure_ascii=False)
    print("%i Herden, Korrelation auf ungesehenen Daten: %.2f" % (len(X), korrelation))


if __name__ == "__main__":
    main()
