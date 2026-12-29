"""Naturgeraeusche je Jahreszeit (Brandung, Wind, Voegel, Grillen), per Code erzeugt; nahtlose Schleifen.

    python tools/natur.py       # schreibt resources/natur/*.ogg (braucht numpy, scipy und ffmpeg)
"""
import os
import subprocess

import numpy as np
from scipy.signal import butter, sosfilt

RATE, SEKUNDEN, BLENDE = 32000, 60, 4
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "resources", "natur")
N = RATE * (SEKUNDEN + BLENDE)
ZEIT = np.arange(N) / RATE


def rauschen(rng, tief, hoch):
    w = sosfilt(butter(2, (tief, hoch), "bandpass", fs=RATE, output="sos"), rng.normal(0, 1, (N + RATE)))[RATE:]
    return w / w.std()


def welle(rng, periode):
    """Langsames Auf und Ab zwischen 0 und 1, mit wechselnder Laenge."""
    punkte = np.arange(0, SEKUNDEN + BLENDE + 2 * periode, periode)
    return np.interp(ZEIT, punkte + rng.uniform(-0.25, 0.25, len(punkte)) * periode, [(k % 2) * rng.uniform(0.6, 1) for k in range(len(punkte))])


def brandung(rng, staerke):
    return staerke * np.stack([(0.25 + welle(rng, 4.5) ** 1.5) * rauschen(rng, 150, 1400) + 0.2 * welle(rng, 4.5) * rauschen(rng, 1500, 5000)
                               for _ in range(2)])


def wind(rng, staerke, tief=180, hoch=700):
    return staerke * np.stack([(0.2 + welle(rng, 6)) * rauschen(rng, tief, hoch) for _ in range(2)])


def legen(out, beginn, ton, seite, staerke):
    i = int(beginn * RATE)
    ton = ton[:N - i]
    out[0, i:i + len(ton)] += ton * staerke * (1 - seite)
    out[1, i:i + len(ton)] += ton * staerke * seite


def voegel(rng, anzahl, staerke):
    """Drei Vogelarten mit eigenem Motiv; dazwischen lange Pausen."""
    out = np.zeros((2, N))
    for _ in range(anzahl):
        beginn, seite, art = rng.uniform(0, SEKUNDEN), rng.uniform(0.15, 0.85), rng.integers(3)
        laut = staerke * rng.uniform(0.35, 1)
        grund = (2900, 3700, 2200)[art] * rng.uniform(0.94, 1.06)
        for k in range(int(rng.integers(*((3, 7), (6, 12), (2, 4))[art]))):
            d = (0.13, 0.055, 0.28)[art]
            x = np.arange(int(d * RATE)) / RATE / d
            f = grund * ((1.18 - 0.3 * x) if art == 0 else (1 + 0.1 * np.sin(6 * x) + 0.03 * k) if art == 1 else (1 - 0.12 * (k % 2)) + 0 * x)
            legen(out, beginn + k * d * (1.7, 1.5, 1.25)[art], np.sin(2 * np.pi * np.cumsum(f) / RATE) * np.sin(np.pi * x) ** 1.5, seite, laut)
    return out


def grillen(rng, staerke):
    out = np.zeros((2, N))
    for tonhoehe, abstand, seite in ((4300, 0.62, 0.25), (4650, 0.81, 0.8)):
        beginn = 0.0
        while beginn < SEKUNDEN + BLENDE - 1:
            if np.sin(beginn / 5 + seite * 9) > -0.3:
                x = np.arange(int(0.2 * RATE)) / RATE
                legen(out, beginn, np.sin(2 * np.pi * tonhoehe * x) * np.sin(np.pi * x / 0.05) ** 2 * np.sin(np.pi * x / 0.2), seite, staerke)
            beginn += abstand * rng.uniform(0.95, 1.05)
    return out


def hallen(w):
    for d, g in ((0.031, 0.25), (0.067, 0.17), (0.113, 0.1)):
        i = int(d * RATE)
        w = w + g * np.pad(w, ((0, 0), (i, 0)))[::-1, :N]
    return w


def schreiben(name, w):
    b = RATE * BLENDE  # Ende in den Anfang blenden, dann ist die Schleife nahtlos
    f = np.sqrt(np.linspace(0, 1, b))
    w[:, :b] = w[:, :b] * f + w[:, -b:] * f[::-1]
    w = np.clip(w[:, :-b], -0.95, 0.95)
    os.makedirs(OUT, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(RATE), "-ac", "2", "-i", "-", "-c:a", "libvorbis",
                    "-q:a", "2", os.path.join(OUT, name + ".ogg")], input=w.T.astype("<f4").tobytes(), check=True)


if __name__ == "__main__":
    rng = np.random.default_rng(5)
    schreiben("fruehling", brandung(rng, 0.045) + hallen(voegel(rng, 17, 0.14)))
    schreiben("sommer", brandung(rng, 0.055) + grillen(rng, 0.025) + hallen(voegel(rng, 7, 0.09)))
    schreiben("herbst", brandung(rng, 0.045) + wind(rng, 0.06) + hallen(voegel(rng, 4, 0.08)))
    schreiben("winter", brandung(rng, 0.025) + wind(rng, 0.085, 250, 900))
