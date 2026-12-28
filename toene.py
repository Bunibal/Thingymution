"""Soundeffekte (resources/sfx, erzeugt mit tools/sfx.py) mit der Lautstaerke aus den Einstellungen."""
import os

import pygame

import einstellungen

ORDNER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resources", "sfx")
_toene = {}


def _laden():
    if _toene or not pygame.mixer.get_init():
        return
    for datei in os.listdir(ORDNER) if os.path.isdir(ORDNER) else []:
        if datei.endswith(".wav"):
            try:
                _toene[datei[:-4]] = pygame.mixer.Sound(os.path.join(ORDNER, datei))
            except pygame.error:
                pass


def spielen(name, lautstaerke=1.0):
    """Spielt einen Effekt; ohne Audiogeraet oder bei Lautstaerke 0 passiert einfach nichts."""
    _laden()
    ton = _toene.get(name)
    staerke = einstellungen.werte["effekte"] / 100 * lautstaerke
    if ton is not None and staerke > 0:
        ton.set_volume(staerke)
        ton.play()


def musikLautstaerke():
    if pygame.mixer.get_init():
        pygame.mixer.music.set_volume(einstellungen.werte["musik"] / 100)
