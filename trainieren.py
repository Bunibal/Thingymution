"""Trainiert den KI-Gegner "Experte" (ki_netz.py) durch Selbstspiel mit einer Evolutionsstrategie (OpenAI-ES).

Modus "voll" (Standard): EIN Netz trifft alle Entscheidungen (Steine, Karten, passen, Orte, Mutationsbaum,
Mutationsziele, Granate) und startet mit Zufallsgewichten - es lernt alles von Null, nur die Spielregeln sind fest.
Jede Generation spielen viele leicht veraenderte Varianten des Netzes gegen die Regel-Bots (Leicht, Mittel,
Schwer) und gegen fruehere Versionen von sich selbst. Das Netz wird in Richtung der Varianten verschoben, die
mehr Punkte geholt haben. Alle 10 Generationen wird gegen Leicht und Schwer getestet; die beste Version landet
in resources/ki_experte.npz und ist im Spiel als "KI: Experte" waehlbar.

    python trainieren.py                  # laeuft, bis man es stoppt (Ctrl+C); setzt beim naechsten Start fort
    python trainieren.py --kerne 4        # weniger Prozessorkerne benutzen
    python trainieren.py --generationen 50
    python trainieren.py --gross 0.25     # auch auf der grossen Insel trainieren (viel langsamer)

Fortschritt: ki_training/log.txt
"""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("SDL_NO_SIGNAL_HANDLERS", "1")  # sonst faengt pygame SIGTERM ab und pkill stoppt nichts
HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
ORDNER = os.path.join(HIER, "ki_training")
CHECKPOINT = os.path.join(ORDNER, "checkpoint.npz")
LOG = os.path.join(ORDNER, "log.txt")

import argparse  # noqa: E402
import contextlib  # noqa: E402
import io  # noqa: E402
import multiprocessing as mp  # noqa: E402
import random  # noqa: E402
import signal  # noqa: E402
import time  # noqa: E402

import numpy as np  # noqa: E402


def spiel(auftrag):
    """Eine Partie im Arbeitsprozess. Ergebnis: Anteil der Punkte, den das Netz geholt hat (0..1)."""
    from ki_netz import erstelleNetzBot, Bot, Game, FPSGAME, SEKUNDENZUG, SEKUNDENPUNKTE, POINTS
    parameter, modus, gegner, seed, mapNr, seite, minuten = auftrag
    random.seed(seed)
    np.random.seed(seed % 2 ** 32)
    with contextlib.redirect_stdout(io.StringIO()):
        g = Game(mapNr)
        spieler = [None, None]
        g.wildtiereAussetzen()
        spieler[seite] = erstelleNetzBot(g, seite, parameter, modus)
        andere = 1 - seite
        # Gegner: Name eines Regel-Bots ("Leicht", "Mittel", "Schwer") oder Gewichte einer frueheren Netz-Version
        spieler[andere] = Bot(g, andere, gegner) if isinstance(gegner, str) else erstelleNetzBot(g, andere, gegner, modus)
        punkte = [0, 0]
        ende = int(minuten * 60 * FPSGAME)
        while g.frames < ende:
            if g.frames % (FPSGAME * SEKUNDENZUG) == 0:
                for b in spieler:
                    b.zugMachen()
            g.step()
            if g.frames % (FPSGAME * SEKUNDENPUNKTE) == 0:
                for i, p in enumerate(g.getpoints(2, POINTS)):
                    punkte[i] += p
    return punkte[seite] / (sum(punkte) + 1e-9)


def berechne(pool, auftraege):
    """Wie pool.map, aber der Hauptprozess bleibt fuer Signale erreichbar (pkill beendet das Training sauber)."""
    ergebnis = pool.map_async(spiel, auftraege, chunksize=1)
    while not ergebnis.ready():
        ergebnis.wait(1)
    return ergebnis.get()


def beenden(*_):
    raise KeyboardInterrupt


def schreibe(text):
    zeile = time.strftime("%H:%M:%S ") + text
    print(zeile, flush=True)
    with open(LOG, "a") as f:
        f.write(zeile + "\n")


def zentrierteRaenge(werte):
    """Raenge von -0.5 bis 0.5; gleiche Werte (z.B. viele Varianten mit 0 Punkten) bekommen den mittleren Rang."""
    werte = np.asarray(werte)
    raenge = np.empty(len(werte))
    raenge[np.argsort(werte, kind="stable")] = np.arange(len(werte))
    for w in np.unique(werte):
        gleich = werte == w
        raenge[gleich] = raenge[gleich].mean()
    return raenge / (len(werte) - 1) - 0.5


def testen(pool, theta, modus, spiele, minuten, gross=0.0):
    """Gegen Leicht und Schwer, immer dieselben Seeds (vergleichbar), beide Seiten. Grosse Insel nur mit gross > 0
    (dort leben ~10x so viele Tiere, eine Partie dauert ~10x so lange) - dann halb kleine, halb grosse Insel.
    Gibt (Anteil gegen Leicht, Anteil gegen Schwer) zurueck."""
    auftraege = [(theta, modus, gegner, 10 ** 7 + j, j % 2 if gross > 0 else 1, (j // 2) % 2, minuten)
                 for gegner in ("Leicht", "Schwer") for j in range(spiele // 2)]
    e = berechne(pool, auftraege)
    return float(np.mean(e[:spiele // 2])), float(np.mean(e[spiele // 2:]))


def main():
    from ki_netz import anzahlParameter, startParameter, GEWICHTE
    from gameconstants import GAMELENGTH
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--kerne", type=int, default=8)
    parser.add_argument("--paare", type=int, default=16, help="Variantenpaare pro Generation (+/- Stoerung)")
    parser.add_argument("--spiele", type=int, default=2, help="Partien pro Variante")
    parser.add_argument("--sigma", type=float, default=0.08)
    parser.add_argument("--lernrate", type=float, default=0.03)
    parser.add_argument("--modus", choices=["voll", "rein", "korrektur"], default="voll",
                        help="voll: ein Netz fuer alle Entscheidungen, startet zufaellig; rein: nur Karten/Orte; "
                             "korrektur: Netz korrigiert den Schwer-Bot")
    parser.add_argument("--minuten", type=float, default=GAMELENGTH / 60, help="Spielminuten pro Partie")
    parser.add_argument("--testspiele", type=int, default=16)
    parser.add_argument("--gross", type=float, default=0.0,
                        help="Anteil der Partien auf der grossen Insel (langsam: ~10x so viele Tiere); 0 = nur kleine Insel")
    parser.add_argument("--generationen", type=int, default=10 ** 9)
    args = parser.parse_args()
    os.makedirs(ORDNER, exist_ok=True)

    if os.path.exists(CHECKPOINT):
        c = np.load(CHECKPOINT, allow_pickle=True)
        theta, m, v, gen = c["theta"], c["m"], c["v"], int(c["gen"])
        liga, bestes = list(c["liga"]), float(c["bestes"])
        modus = str(c["modus"]) if "modus" in c.files else "korrektur"
        n = anzahlParameter(modus)
        schreibe("Setze fort bei Generation %i, Modus %s (bester Test bisher: %.3f)" % (gen, modus, bestes))
    else:
        modus = args.modus
        n = anzahlParameter(modus)
        theta = startParameter(np.random.default_rng(), zufaellig=(modus != "korrektur"), modus=modus)
        m, v, gen, liga, bestes = np.zeros(n), np.zeros(n), 0, [], -1.0
        schreibe("Neues Training (Modus %s): %i Parameter, %i Kerne, %i Varianten x %i Partien pro Generation"
                 % (modus, n, args.kerne, 2 * args.paare, args.spiele))
    rng = np.random.default_rng(gen + 12345)

    signal.signal(signal.SIGTERM, beenden)
    with mp.get_context("spawn").Pool(args.kerne, initializer=signal.signal, initargs=(signal.SIGINT, signal.SIG_IGN)) as pool:
        if gen == 0:
            t = time.time()
            leicht, schwer = testen(pool, theta, modus, args.testspiele, args.minuten, args.gross)
            bestes = (leicht + schwer) / 2
            schreibe("Start: Punkteanteil gegen Leicht %.3f, gegen Schwer %.3f  (%.0f s)" % (leicht, schwer, time.time() - t))
            np.savez(GEWICHTE, parameter=theta, modus=modus)
        for _ in range(args.generationen):
            t = time.time()
            eps = rng.normal(size=(args.paare, n))
            auftraege, wer = [], []
            for i in range(args.paare):
                for vorzeichen in (1, -1):
                    p = theta + args.sigma * vorzeichen * eps[i]
                    for k in range(args.spiele):
                        seed = gen * 100000 + i * 100 + k  # beide Varianten eines Paares: gleiche Partien
                        zufall = random.Random(seed)
                        # Gegner-Mischung: Regel-Bots aller Staerken und fruehere Versionen (Selbstspiel)
                        gegner = zufall.choice(["Leicht", "Mittel", "Schwer"] + (["liga"] * 2 if liga else []))
                        if gegner == "liga":
                            gegner = zufall.choice(liga)
                        mapNr = 0 if zufall.random() < args.gross else 1
                        auftraege.append((p, modus, gegner, seed, mapNr, k % 2, args.minuten))
                        wer.append((i, vorzeichen))
            ergebnisse = berechne(pool, auftraege)
            fitness = np.zeros((args.paare, 2))
            for (i, vorzeichen), e in zip(wer, ergebnisse):
                fitness[i, 0 if vorzeichen == 1 else 1] += e / args.spiele
            nutzen = zentrierteRaenge(fitness.ravel()).reshape(fitness.shape)
            gradient = ((nutzen[:, 0] - nutzen[:, 1])[:, None] * eps).sum(0) / (2 * args.paare * args.sigma)
            # Adam (Gradientenaufstieg)
            gen += 1
            m = 0.9 * m + 0.1 * gradient
            v = 0.999 * v + 0.001 * gradient ** 2
            theta = theta + args.lernrate * (m / (1 - 0.9 ** gen)) / (np.sqrt(v / (1 - 0.999 ** gen)) + 1e-8)
            schreibe("Generation %4i: mittlerer Punkteanteil %.3f (beste Variante %.3f), %.0f s"
                     % (gen, fitness.mean(), fitness.max(), time.time() - t))
            if gen % 10 == 0:
                leicht, schwer = testen(pool, theta, modus, args.testspiele, args.minuten, args.gross)
                ergebnis = (leicht + schwer) / 2
                liga = (liga + [theta.copy()])[-5:]  # fruehere Versionen als Gegner (Selbstspiel)
                text = "   Test: gegen Leicht %.3f, gegen Schwer %.3f" % (leicht, schwer)
                if ergebnis > bestes:
                    bestes = ergebnis
                    np.savez(GEWICHTE, parameter=theta, modus=modus)
                    schreibe(text + "  -> neue beste Version gespeichert")
                else:
                    schreibe(text + "  (bisher bester Mittelwert: %.3f)" % bestes)
            np.savez(CHECKPOINT, theta=theta, m=m, v=v, gen=gen, liga=np.array(liga, dtype=object), bestes=bestes,
                     modus=modus)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        schreibe("Training angehalten (fortsetzen mit: python trainieren.py)")
