"""Komponiert die Jahreszeiten-Musik: schreibt MIDI und laesst sie von echten Instrumentenklaengen spielen.

    apt install fluidsynth fluid-soundfont-gm ffmpeg
    python tools/lieder.py [Name ...]      # schreibt resources/musik/*.ogg

Melodien stehen als Tonstufen da: "5/1" = fuenfte Stufe, eine Zaehlzeit; 8 = Grundton eine Oktave hoeher, r = Pause,
| = Taktstrich. Akkorde sind Stufen der Tonleiter, ein Eintrag pro Takt ("5M" = mit grosser Terz, "4x" = mit Septime)."""
import os
import random
import struct
import subprocess
import sys
import tempfile

SOUNDFONT = "/usr/share/sounds/sf2/FluidR3_GM.sf2"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "resources", "musik")
TICKS = 480
TONLEITERN = {"dur": (0, 2, 4, 5, 7, 9, 11), "moll": (0, 2, 3, 5, 7, 8, 10), "dorisch": (0, 2, 3, 5, 7, 9, 10),
              "lydisch": (0, 2, 4, 6, 7, 9, 11), "mixo": (0, 2, 4, 5, 7, 9, 10)}
# General-MIDI-Instrumente (ab 0 gezaehlt)
KLAVIER, EPIANO, CELESTA, SPIELUHR, VIBRAPHON, MARIMBA = 0, 4, 8, 10, 11, 12
AKKORDEON, GITARRE, KONTRABASS, CELLO, PIZZICATO, HARFE = 21, 24, 32, 42, 45, 46
STREICHER, HORN, OBOE, KLARINETTE, FLOETE, PANFLOETE, OKARINA, WARM, KALIMBA = 48, 60, 68, 71, 73, 75, 79, 89, 108
SHAKER, BESEN, TRIANGEL, HOLZ, KICK, CONGA = 82, 40, 81, 76, 36, 63

LIEDER = {
    # ---------------------------------------------------------------- Fruehling
    "fruehling_erstes_gruen": dict(
        grundton=65, leiter="dur", tempo=88, takt=4, begleitung="harfe", bass=KONTRABASS, melodie=FLOETE, zweite=KLARINETTE, teppich=STREICHER,
        A=("1 5 6 4 1 5 4x 1", "3/1.5 4/.5 5/1 8/1 | 7/1.5 6/.5 5/2 | 6/1 5/.5 6/.5 8/1 5/1 | 4/3 r/1 | "
           "3/1.5 4/.5 5/1 8/1 | 9/1.5 8/.5 7/1 5/1 | 6/1 5/1 4/1 2/1 | 1/3 r/1"),
        B=("4 5 3 6 2x 5 1 5", "8/2 6/1 8/1 | 9/1.5 8/.5 7/2 | 7/1 5/1 3/1 5/1 | 6/3 r/1 | "
           "4/1 6/1 8/1.5 6/.5 | 7/1 6/1 5/1 4/1 | 3/2 5/2 | 5/3 r/1"),
        form="i A a B A z B a e"),
    "fruehling_tautropfen": dict(
        grundton=67, leiter="lydisch", tempo=126, takt=3, begleitung="tropfen", bass=PIZZICATO, melodie=KALIMBA, zweite=OKARINA, teppich=None,
        A=("1 1 2 2 6 5 2 1", "5/1 3/1 5/1 | 7/2 5/1 | 6/1 4/1 6/1 | 9/3 | 8/1 6/1 3/1 | 5/2 7/1 | 6/.5 5/.5 4/1 2/1 | 1/2 r/1 "),
        B=("6 3 6 2 7 5 2 5", "8/1.5 9/.5 10/1 | 7/3 | 6/1.5 8/.5 10/1 | 9/3 | 9/1 7/1 4/1 | 5/2 7/1 | 6/1 8/1 6/1 | 5/2 r/1"),
        form="i A A B a B z A a B e e"),
    # ---------------------------------------------------------------- Sommer
    "sommer_mittagslicht": dict(
        grundton=62, leiter="dur", tempo=112, takt=4, begleitung="bossa", bass=KONTRABASS, melodie=VIBRAPHON, zweite=FLOETE, teppich=None, schlag="bossa",
        A=("1x 1x 6x 6x 2x 5x 1x 5x", "7/1.5 6/.5 5/2 | 3/.5 5/1 6/2.5 | 8/1.5 7/.5 6/1 5/1 | 3/3 r/1 | "
           "4/.5 6/1 8/1.5 6/1 | 7/1.5 6/.5 4/2 | 5/.5 3/1 2/.5 3/2 | r/2 5/1 6/1"),
        B=("4x 4x 3x 3x 2x 5x 1x 1x", "8/1 6/.5 10/1.5 8/1 | 9/.5 8/1 6/2.5 | 7/1 5/.5 9/1.5 7/1 | 8/.5 7/1 5/2.5 | "
           "6/1 4/.5 8/1.5 6/1 | 5/1 7/1 9/2 | 8/1.5 7/.5 5/2 | 3/3 r/1"),
        form="i A a B A z B a e"),
    "sommer_bienentanz": dict(
        grundton=69, leiter="mixo", tempo=172, takt=3, begleitung="walzer", bass=KONTRABASS, melodie=KLARINETTE, zweite=AKKORDEON, teppich=None, schlag="walzer",
        A=("1 1 7 1 4 1 7 1", "1/1 3/.5 4/.5 5/1 | 8/1 5/1 3/1 | 4/1 2/.5 3/.5 4/1 | 5/2 3/1 | 6/1 8/.5 7/.5 6/1 | 5/1 3/1 1/1 | "
           "2/1 4/.5 3/.5 2/1 | 1/2 r/1"),
        B=("4 1 4 5 4 1 7 1", "8/2 6/.5 8/.5 | 5/1 6/.5 5/.5 3/1 | 4/1 5/1 6/1 | 5/2 r/1 | 8/1 9/.5 8/.5 6/1 | 5/1 8/1 5/1 | "
           "4/.5 3/.5 2/1 7/1 | 8/2 r/1"),
        form="i A A B B a A z z B A a B B e"),
    # ---------------------------------------------------------------- Herbst
    "herbst_laubfall": dict(
        grundton=57, leiter="moll", tempo=70, takt=4, begleitung="klavier", bass=None, melodie=CELLO, zweite=OBOE, teppich=STREICHER, hoch=1,
        A=("1 6 3 7 1 6 4 5M", "5/2 3/1 5/1 | 8/2 6/2 | 7/1.5 6/.5 5/1 3/1 | 4/3 r/1 | 5/2 3/1 5/1 | 8/1 9/1 10/2 | 8/1 6/1 4/1 6/1 | 5/3 r/1"),
        B=("6 7 3 1 6 7 1 1", "8/1.5 9/.5 10/2 | 9/1 7/1 4/2 | 5/1 7/1 10/1.5 9/.5 | 8/3 r/1 | 6/1 8/1 10/1 8/1 | 9/2 7/1 9/1 | 8/3 7/1 | 8/3 r/1"),
        form="i A B a z B e"),
    "herbst_zugvoegel": dict(
        grundton=64, leiter="dorisch", tempo=100, takt=4, begleitung="zupfen", bass=KONTRABASS, melodie=PANFLOETE, zweite=HORN, teppich=WARM, schlag="ruhig",
        A=("1 4 1 7 1 4 7 1", "1/.5 2/.5 3/1 5/2 | 6/1.5 5/.5 4/2 | 5/.5 4/.5 3/1 1/2 | 2/3 r/1 | 1/.5 2/.5 3/1 5/2 | 6/1 8/1 6/1 4/1 | "
           "4/.5 3/.5 2/1 7/1 4/1 | 5/1 3/1 1/2"),
        B=("3 7 4 1 3 7 4 4", "7/2 5/1 7/1 | 9/1.5 8/.5 7/2 | 8/1 6/1 4/1 6/1 | 5/3 r/1 | 7/1.5 8/.5 7/1 5/1 | 4/1 7/1 9/2 | 8/1 6/1 8/2 | 6/3 r/1"),
        form="i A a B A z B a e"),
    # ---------------------------------------------------------------- Winter
    "winter_erster_schnee": dict(
        grundton=63, leiter="dur", tempo=84, takt=3, begleitung="spieluhr", bass=None, melodie=CELESTA, zweite=FLOETE, teppich=STREICHER, hoch=1,
        A=("1x 3 4x 1 6 3 2x 5", "5/2 3/1 | 7/2 5/1 | 6/1 5/1 3/1 | 5/3 | 8/2 6/1 | 7/2 3/1 | 4/1 6/1 8/1 | 7/3"),
        B=("4x 5 3 6 4 5 1 1", "10/2 8/1 | 9/2 7/1 | 7/1 5/1 3/1 | 6/3 | 6/1 8/1 10/1 | 9/2 7/1 | 8/3 | 8/2 r/1"),
        form="i A a B z A B e"),
    "winter_stille_insel": dict(
        grundton=59, leiter="moll", tempo=62, takt=4, begleitung="weit", bass=None, melodie=EPIANO, zweite=CELLO, teppich=WARM, hoch=1,
        A=("1 3 6 7 1 3 4 6", "r/1 5/1 8/2 | 7/1 5/3 | r/1 6/1 10/1.5 9/.5 | 7/3 r/1 | r/1 5/1 8/1 9/1 | 10/2 7/2 | 8/1.5 6/.5 4/2 | 8/3 r/1"),
        B=("6x 3 7 1 6x 3 4 1", "10/2 8/1 6/1 | 7/3 5/1 | 9/2 7/1 4/1 | 5/3 r/1 | 10/1.5 9/.5 8/2 | 7/2 5/1 3/1 | 4/1 6/1 8/2 | 8/3 r/1"),
        form="i A B a z e"),
}


class Stueck:
    def __init__(self, name, lied):
        self.l, self.rnd = lied, random.Random(name)
        self.noten = []       # (Beginn, Dauer, Kanal, Tonhoehe, Staerke) in Zaehlzeiten
        self.programme = {}
        self.beat = 0

    def kanal(self, instrument):
        if instrument not in self.programme:
            self.programme[instrument] = [k for k in range(16) if k != 9][len(self.programme)]
        return self.programme[instrument]

    def ton(self, stufe):
        stufe -= 1
        return self.l["grundton"] + TONLEITERN[self.l["leiter"]][stufe % 7] + 12 * (stufe // 7)

    def akkord(self, name):
        stufe = int(name[0])
        toene = [self.ton(stufe), self.ton(stufe + 2), self.ton(stufe + 4)]
        if name.endswith("M"):
            toene[1] = toene[0] + 4
        if name.endswith("x"):
            toene.append(self.ton(stufe + 6))
        return [t - 12 if toene[0] > self.l["grundton"] + 6 else t for t in toene]

    def note(self, instrument, beginn, dauer, hoehe, staerke):
        kanal = 9 if instrument == "schlag" else self.kanal(instrument)
        self.noten.append((max(0, self.beat + beginn + self.rnd.gauss(0, 0.012)), dauer, kanal, int(hoehe),
                           max(12, min(120, int(staerke + self.rnd.gauss(0, 4))))))

    def begleiten(self, takt, akkord, leise):
        """Ein Takt Begleitung; takt = Nummer im Abschnitt, damit sich die Figuren abwechseln."""
        n, art, beats = self.note, self.l["begleitung"], self.l["takt"]
        g, v = akkord, 50 - (10 if leise else 0)
        tief = [t - 12 for t in g]
        if art == "harfe":
            folge = [tief[0], tief[2], g[0], g[1], g[2], g[1], g[0], tief[2]] if takt % 2 else [tief[0], g[0], g[2], g[1], g[0] + 12, g[2], g[1], g[0]]
            for k, t in enumerate(folge):
                n(HARFE, k / 2, 1.4, t, v + (8 if k == 0 else 0))
        elif art == "tropfen":
            folge = [g[0], g[2], g[1] + 12, g[2], g[0] + 12, g[2]] if takt % 2 else [g[1], g[2], g[0] + 12, g[1] + 12, g[2], g[1]]
            for k, t in enumerate(folge):
                if self.rnd.random() < (0.72 if leise else 0.9):
                    n(MARIMBA, k / 2, 0.6, t, v - 2 + (9 if k % 3 == 0 else 0))
            if takt % 4 == 3:
                n(HARFE, 2, 2, g[0] + 24, v - 8)
        elif art == "bossa":
            for k in ((0, 1.5, 3) if takt % 2 else (0, 1, 2.5, 3.5)):
                for i, t in enumerate(g):
                    n(GITARRE, k + 0.012 * i, 0.8, t, v - 4)
        elif art == "walzer":
            for k in (1, 2):
                for t in g:
                    n(GITARRE, k, 0.5, t, v - 6)
            if takt % 4 == 3:
                n(GITARRE, 2.5, 0.4, g[2], v)
        elif art == "klavier":
            for k, t in enumerate([tief[0], tief[2], g[1], g[2], g[0] + 12, g[2], g[1], tief[2]] if takt % 2 == 0 else
                                  [tief[0], tief[2], g[0], g[2], g[1] + 12, g[0] + 12, g[2], g[1]]):
                n(KLAVIER, k / 2, 1.8, t, v - 4 + (8 if k == 0 else 0))
            n(KLAVIER, 0, 3.8, tief[0] - 12, v - 4)
        elif art == "zupfen":
            for k, t in enumerate([tief[0], g[1], tief[2], g[2], tief[0], g[0] + 12, tief[2], g[1]] if takt % 2 else
                                  [tief[0], g[2], tief[2], g[1], g[0], g[2], tief[2], g[1]]):
                n(GITARRE, k / 2, 1.2, t, v + (8 if k % 4 == 0 else 0))
        elif art == "spieluhr":
            for k, t in enumerate([g[0], g[2], g[1] + 12, g[2], g[0] + 12, g[2]] if takt % 2 else [g[0], g[1], g[2], g[0] + 12, g[2], g[1]]):
                if takt % 4 != 3 or k < 4:
                    n(SPIELUHR, k / 2, 1.5, t + 12, v - 14)
            n(HARFE, 0, 3, tief[0], v)
        elif art == "weit":
            for k, t in ((0, tief[0]), (0.5, tief[2]), (1, g[1]), (2.5, g[2])) if takt % 2 else ((0, tief[0]), (1, tief[2]), (2, g[0]), (3, g[1])):
                n(KLAVIER, k, 4 - k + 1, t, v - 6)
        if self.l["bass"] is not None and not leise:
            wurzel = g[0] - 24 if g[0] - 24 >= 36 else g[0] - 12
            muster = {"bossa": ((0, 1.4, 0), (1.5, .5, 7), (2, 1.4, 7), (3.5, .5, 0)), "walzer": ((0, 1, 0 if takt % 2 == 0 else 7),),
                      "tropfen": ((0, 1, 0), (2, .6, 7))}.get(art, ((0, 1.8, 0), (2, 1.8, 7 if takt % 2 else 0)))
            quinte = min((x for x in [g[2] - 24, g[2] - 12] if x >= 33), key=lambda x: abs(x - wurzel - 7))
            for k, d, i in muster:
                n(self.l["bass"], k, d, quinte if i else wurzel, 62)
        if self.l.get("teppich") is not None:
            for t in g[:3]:
                n(self.l["teppich"], 0, beats * 0.99, t, 34 if leise else 42)
        s = self.l.get("schlag")
        if s and not leise:
            if s == "bossa":
                for k in range(8):
                    n("schlag", k / 2, .2, SHAKER, 40 if k % 2 else 28)
                for k in ((0, 1.5, 3) if takt % 2 == 0 else (1, 2)):
                    n("schlag", k, .2, HOLZ, 30)
            elif s == "walzer":
                for k in (1, 2):
                    n("schlag", k, .2, SHAKER, 40)
                n("schlag", 0, .2, KICK, 42)
                if takt % 8 == 7:
                    n("schlag", 2, .5, TRIANGEL, 40)
            else:
                for k in (0, 2.5):
                    n("schlag", k, .3, CONGA, 34)
                for k in (1, 3):
                    n("schlag", k, .2, SHAKER, 36)

    def abschnitt(self, art):
        """i Vorspiel, A/B Melodie, a = Teil A in anderer Farbe, z Zwischenspiel ueber B, e Ausklang."""
        l, beats = self.l, self.l["takt"]
        akkorde, melodie = l["B" if art in "Bz" else "A"]
        akkorde = [self.akkord(a) for a in akkorde.split()]
        if art in "ie":
            akkorde = akkorde[:4] if art == "i" else akkorde[-4:]
            if art == "e":
                akkorde[-1] = self.akkord("1")
        for k, a in enumerate(akkorde):
            self.beat += 0
            self.begleiten(k, a, art in "iez")
            self.beat += beats
        self.beat -= beats * len(akkorde)
        if art in "AaB":
            stimme = {"A": l["melodie"], "a": l["zweite"], "B": l["melodie"]}[art]
            ort = 0
            for takt in melodie.split("|"):
                for stueck in takt.split():
                    stufe, dauer = stueck.split("/")
                    dauer = float(dauer)
                    if stufe != "r":
                        hoehe = self.ton(int(stufe)) + 12 * l.get("hoch", 0)
                        if stimme == CELLO:
                            hoehe -= 12
                        self.note(stimme, ort, dauer * 0.96, hoehe, 74 + (6 if ort % beats == 0 else 0))
                        if art == "B" and dauer >= 1:  # zweite Stimme eine Terz tiefer
                            terz = self.ton(int(stufe) - 2) + 12 * l.get("hoch", 0) - (12 if l["zweite"] == CELLO else 0)
                            self.note(l["zweite"], ort, dauer * 0.96, terz, 50)
                    ort += dauer
        elif art == "z":  # Zwischenspiel: die Melodie loest sich in wenige lange Akkordtoene auf
            for k, a in enumerate(akkorde):
                self.note(l["zweite"], beats * k, beats * 0.95, a[(2, 1, 0, 1)[k % 4]] + (0 if l["zweite"] == CELLO else 12), 56)
                if k % 2:
                    for j in range(3):
                        self.note(l["melodie"], beats * k + beats - 1.5 + j / 2, 0.8, a[j] + 12, 52)
        elif art == "e":
            for j, t in enumerate(akkorde[-1]):
                self.note(l["melodie"], beats * 3 + j * 0.5, 4, t + 12, 54)
        self.beat += beats * len(akkorde)

    def midi(self):
        for art in self.l["form"].split():
            self.abschnitt(art)
        ereignisse = [(0, 0, bytes([0xC0 | k, p])) for p, k in self.programme.items()]
        breite = [64, 44, 84, 54, 74, 34, 94]
        for i, k in enumerate(self.programme.values()):
            ereignisse += [(0, 0, bytes([0xB0 | k, 10, breite[i % 7]])), (0, 0, bytes([0xB0 | k, 91, 70])), (0, 0, bytes([0xB0 | k, 93, 12]))]
        for beginn, dauer, kanal, hoehe, staerke in self.noten:
            a = round(beginn * TICKS)
            ereignisse += [(a, 2, bytes([0x90 | kanal, hoehe, staerke])), (a + max(30, round(dauer * TICKS)), 1, bytes([0x80 | kanal, hoehe, 0]))]
        ereignisse.sort(key=lambda e: e[:2])
        spur = b"\x00\xff\x51\x03" + struct.pack(">I", round(60e6 / self.l["tempo"]))[1:]
        zuletzt = 0
        for zeit, _, daten in ereignisse:
            spur += laenge(zeit - zuletzt) + daten
            zuletzt = zeit
        spur += b"\x00\xff\x2f\x00"
        return b"MThd" + struct.pack(">IHHH", 6, 0, 1, TICKS) + b"MTrk" + struct.pack(">I", len(spur)) + spur


def laenge(n):
    teile = [n & 0x7F]
    while n > 0x7F:
        n >>= 7
        teile.append(n & 0x7F | 0x80)
    return bytes(reversed(teile))


def pruefen(name, lied):
    """Tippfehler finden: jeder Takt muss voll sein, und auf die erste Zeit gehoert meist ein Akkordton."""
    schief = []
    s = Stueck(name, lied)
    for teil in "AB":
        akkorde, melodie = lied[teil]
        takte = melodie.split("|")
        assert len(takte) == len(akkorde.split()) == 8, (name, teil)
        for n, (takt, a) in enumerate(zip(takte, akkorde.split())):
            noten = [t.split("/") for t in takt.split()]
            assert abs(sum(float(d) for _, d in noten) - lied["takt"]) < 1e-9, (name, teil, n + 1, takt)
            for stufe, d in noten:
                if stufe != "r" and float(d) >= 1.5 and s.ton(int(stufe)) % 12 not in [t % 12 for t in s.akkord(a)]:
                    schief.append("%s%i:%s ueber %s" % (teil, n + 1, stufe, a))
    return schief


def spielen(name):
    lied = LIEDER[name]
    stueck = Stueck(name, lied)
    with tempfile.TemporaryDirectory() as ordner:
        mid, wav = os.path.join(ordner, "a.mid"), os.path.join(ordner, "a.wav")
        with open(mid, "wb") as f:
            f.write(stueck.midi())
        subprocess.run(["fluidsynth", "-ni", "-g", "0.7", "-r", "44100", "-o", "synth.reverb.room-size=0.7", "-o", "synth.reverb.level=0.5",
                        "-F", wav, SOUNDFONT, mid], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        os.makedirs(OUT, exist_ok=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-af", "loudnorm=I=-19:TP=-2:LRA=9", "-ar", "44100",
                        "-c:a", "libvorbis", "-q:a", "3", os.path.join(OUT, name + ".ogg")], check=True)
    print(name, "%.0f s" % (stueck.beat * 60 / lied["tempo"]), "lange Toene ausserhalb des Akkords:", pruefen(name, lied) or "keine")


if __name__ == "__main__":
    for name in sys.argv[1:] or LIEDER:
        spielen(name)
