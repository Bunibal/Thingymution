"""Kurze Soundeffekte, komplett per Code erzeugt (numpy, keine Downloads).

    python tools/sfx.py        # schreibt resources/sfx/*.wav
"""
import os
import wave

import numpy as np

RATE = 22050
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "resources", "sfx")
rng = np.random.default_rng(7)


def t(sek):
    return np.arange(int(RATE * sek)) / RATE


def huelle(n, an=0.005, ab=None, kurve=4.0):
    """Schneller Anstieg, exponentielles Abklingen."""
    x = np.arange(n) / RATE
    env = np.minimum(1, x / max(an, 1e-4))
    dauer = n / RATE if ab is None else ab
    return env * np.exp(-kurve * x / dauer)


def ton(freq, sek, art="sinus", kurve=4.0):
    x = t(sek)
    phase = 2 * np.pi * np.cumsum(np.broadcast_to(freq, x.shape)) / RATE
    if art == "sinus":
        w = np.sin(phase)
    elif art == "glocke":  # Grundton + unharmonische Obertoene
        w = np.sin(phase) + 0.5 * np.sin(2.76 * phase) + 0.25 * np.sin(5.4 * phase)
    else:
        w = np.sign(np.sin(phase)) * 0.5
    return w * huelle(len(x), kurve=kurve)


def rauschen(sek, glatt=1):
    w = rng.normal(0, 1, int(RATE * sek))
    if glatt > 1:  # einfacher Tiefpass
        w = np.convolve(w, np.ones(glatt) / glatt, mode="same")
    return w / (np.abs(w).max() + 1e-9)


def mischen(*teile):
    n = max(len(a) for _, a in teile)
    out = np.zeros(n)
    for start, a in teile:
        i = int(start * RATE)
        out[i:i + len(a)] += a[:max(0, n - i)]
    return out


def speichern(name, w, lautstaerke=0.8):
    w = w / (np.abs(w).max() + 1e-9) * lautstaerke
    os.makedirs(OUT, exist_ok=True)
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes((w * 32767).astype(np.int16).tobytes())
    print("wrote sfx/%s.wav" % name)


def main():
    speichern("klick", ton(900, 0.05, kurve=12) + 0.3 * rauschen(0.05, 3) * huelle(int(RATE * 0.05), kurve=20), 0.5)
    speichern("setzen", ton(np.linspace(300, 700, int(RATE * 0.16)), 0.16, kurve=5), 0.6)
    speichern("mutation", mischen(*[(0.07 * i, ton(f, 0.35, "glocke", kurve=6)) for i, f in enumerate((660, 830, 990, 1320))]), 0.6)
    boom = ton(np.linspace(110, 40, int(RATE * 0.8)), 0.8, kurve=5) + 0.8 * rauschen(0.8, 6) * huelle(int(RATE * 0.8), kurve=7)
    speichern("granate", boom, 0.9)
    pfeifen = rauschen(0.7, 2) * np.linspace(0.1, 1, int(RATE * 0.7)) * 0.4 + ton(np.linspace(1400, 300, int(RATE * 0.7)), 0.7, kurve=0.5) * 0.3
    speichern("meteor", mischen((0, pfeifen), (0.6, boom)), 0.9)
    wind = rauschen(1.4, 25) * np.sin(np.linspace(0, np.pi, int(RATE * 1.4)))
    speichern("hitze", wind + 0.3 * ton(np.linspace(180, 260, int(RATE * 1.4)), 1.4, kurve=1), 0.6)
    speichern("kaelte", mischen((0, wind), *[(0.2 * i, 0.4 * ton(f, 0.6, "glocke", kurve=5)) for i, f in enumerate((1568, 1319, 1175, 988))]), 0.6)
    speichern("zug", mischen((0, ton(784, 0.7, "glocke", kurve=4)), (0.12, 0.7 * ton(1175, 0.6, "glocke", kurve=4))), 0.6)
    speichern("freischalten", mischen((0, ton(523, 0.25, kurve=6)), (0.1, ton(784, 0.35, kurve=5))), 0.6)
    speichern("unterart", mischen(*[(0.09 * i, ton(f, 0.7, "glocke", kurve=4)) for i, f in enumerate((523, 784, 988, 1175, 1568))]), 0.6)
    speichern("fehler", ton(140, 0.25, "rechteck", kurve=6), 0.4)
    speichern("sieg", mischen(*[(0.14 * i, ton(f, 0.5 if i < 3 else 0.9, "glocke", kurve=3)) for i, f in enumerate((523, 659, 784, 1047))]), 0.7)
    speichern("niederlage", mischen(*[(0.22 * i, ton(f, 0.6 if i < 2 else 1.0, "sinus", kurve=3)) for i, f in enumerate((392, 349, 294))]), 0.6)


if __name__ == "__main__":
    main()
