"""Tiny synth for gentle, loopable background tunes (kalimba melody, warm pad, soft bass)."""
import random
import wave

import numpy as np

SR = 22050


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def pluck(freq, dur, vol):
    t = np.arange(int(SR * dur)) / SR
    env = np.exp(-t * 5) * np.minimum(1, t * 400)
    return vol * env * (np.sin(2 * np.pi * freq * t) + 0.25 * np.sin(4 * np.pi * freq * t)
                        + 0.08 * np.sin(6 * np.pi * freq * t))


def pad(freqs, dur, vol):
    t = np.arange(int(SR * dur)) / SR
    env = np.minimum(1, t / 0.6) * np.minimum(1, (dur - t) / 0.6)
    s = sum(np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * f * 1.003 * t) for f in freqs)
    return vol * env * s / len(freqs)


def track(path, root, prog, bpm, bars_per_chord, seed):
    rng = random.Random(seed)
    beat = 60 / bpm
    bar = 4 * beat
    total = len(prog) * bars_per_chord * bar * 2
    out = np.zeros(int(SR * (total + 2)))

    def add(sig, at):
        i = int(at * SR)
        out[i:i + len(sig)] += sig[:len(out) - i]

    scale = [0, 2, 4, 7, 9, 12, 14, 16]
    t, note = 0.0, 4
    for rep in range(2):
        for deg, quality in prog:
            chord = [root + deg + k for k in ((0, 4, 7) if quality == "maj" else (0, 3, 7))]
            dur = bars_per_chord * bar
            add(pad([midi(n) for n in chord], dur + 0.4, 0.10), t)
            for b in range(bars_per_chord * 2):
                add(pluck(midi(chord[0] - 12), beat * 2, 0.16), t + b * 2 * beat)
            steps = bars_per_chord * 8
            for s in range(steps):
                if rng.random() < (0.55 if s % 2 == 0 else 0.25):
                    note = max(0, min(len(scale) - 1, note + rng.choice([-2, -1, -1, 0, 1, 1, 2])))
                    add(pluck(midi(root + 12 + scale[note]), beat * 1.5, 0.2), t + s * beat / 2)
            t += dur
    fade = int(SR * 1.5)
    out[:fade] *= np.linspace(0, 1, fade)
    out = out[:int(SR * total)]
    out[-fade:] *= np.linspace(1, 0, fade)
    out = out / np.abs(out).max() * 0.6
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((out * 32767).astype(np.int16).tobytes())


def make_music(out_dir):
    track(f"{out_dir}/cozy_meadow.wav", 60, [(0, "maj"), (7, "maj"), (9, "min"), (5, "maj")], 84, 2, 1)
    track(f"{out_dir}/cozy_tidepool.wav", 57, [(0, "min"), (5, "min"), (3, "maj"), (10, "maj")], 76, 2, 2)
