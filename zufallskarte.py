"""Halb zufaellige Inseln: Groesse und Landschaftsstil waehlt der Spieler, den Rest wuerfelt der Generator
(tools/maps.py). Die Insel wird in resources/zufall/ gespeichert und als neue Karte geladen."""
import os
import random
import sys
import threading

import pygame
import pytmx

import Bildermusicsounds as bms

HIER = os.path.dirname(os.path.abspath(__file__))
ORDNER = os.path.join(HIER, "resources", "zufall")
sys.path.insert(0, os.path.join(HIER, "tools"))

GROESSEN = {"Klein": 60, "Mittel": 100, "Groß": 140}


def stile():
    import maps
    return list(maps.STILE)


def registrieren(name, n):
    """Traegt eine fertige Zufallsinsel (n x n Felder) in MAPFILES/MAPPICTURES ein und gibt ihre Nummer zurueck."""
    karte = pytmx.TiledMap(os.path.join(ORDNER, name + ".tmx"))
    bild = pygame.image.load(os.path.join(ORDNER, name + ".png")).convert()
    bms.MAPFILES.append((karte, (n, n)))
    bms.MAPPICTURES.append(bild)
    bms.FEINEKARTEN.append(os.path.join(ORDNER, name + "_gross.jpg"))
    return len(bms.MAPFILES) - 1


class Erzeugung:
    """Erzeugt die Insel in einem Hintergrund-Thread, damit das Fenster weiter reagiert."""

    def __init__(self, groesse, stil, seed=None):
        self.n = GROESSEN[groesse]
        self.stil = stil
        self.seed = random.randrange(1 << 30) if seed is None else seed
        self.fehler = None
        self.fertig = False
        self.name = "zufall_%i" % self.seed
        threading.Thread(target=self._arbeit, daemon=True).start()

    def _arbeit(self):
        try:
            import maps
            os.makedirs(ORDNER, exist_ok=True)
            maps.make_map(ORDNER, self.name, self.n, self.seed, self.stil)
        except Exception as e:  # z.B. scipy/pillow fehlen
            self.fehler = e
        self.fertig = True

    def laden(self):
        """Nach dem Erzeugen: Karte in MAPFILES/MAPPICTURES eintragen, gibt die neue Kartennummer zurueck."""
        nr = registrieren(self.name, self.n)
        # alte Zufallsinseln aufraeumen (nur die neueste behalten)
        for datei in os.listdir(ORDNER):
            if datei.startswith("zufall_") and not datei.startswith((self.name + ".", self.name + "_")):
                try:
                    os.remove(os.path.join(ORDNER, datei))
                except OSError:
                    pass
        return nr
