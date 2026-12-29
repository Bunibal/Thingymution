"""Musik und Naturgeraeusche: Die Lieder folgen der Jahreszeit, zwischen zwei Liedern hoert man eine Weile nur die Insel.

Lieder: resources/musik/<jahreszeit>_<name>.ogg (erzeugt mit tools/lieder.py) und alle .mp3/.ogg/.wav direkt in resources/,
die zu jeder Jahreszeit passen. Eigene Dateien kommen also einfach dazu."""
import os
import random

import pygame

import einstellungen
from Bildermusicsounds import music as ueberall

LIED_ENDE = pygame.USEREVENT + 1
LIED_START = pygame.USEREVENT + 2
JAHRESZEIT = ("fruehling", "sommer", "herbst", "winter")
ORDNER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resources")
PAUSE = (12, 26)          # Sekunden Natur zwischen zwei Liedern (im Menue nur kurz)
MINDESTENS = 50           # so viele Sekunden spielt ein Lied, bevor eine neue Jahreszeit es ausblendet
LEISER = {"homely_arcade.ogg": 0.46, "apple_cider.ogg": 0.66, "hot_springs_town.ogg": 0.74, "hush_hamlet.mp3": 0.82}  # gleich laut machen

gespielt = []             # Reihenfolge der bisherigen Lieder
_stimmung = None          # Nummer der Jahreszeit oder None im Menue
_beginn = 0
_kanal = _natur = None


def _da():
    return pygame.mixer.get_init() is not None


def lieder(stimmung):
    """(passend zur Jahreszeit, zu jeder Zeit moeglich)"""
    ordner = os.path.join(ORDNER, "musik")
    eigene = sorted(os.listdir(ordner)) if os.path.isdir(ordner) else []
    passend = [os.path.join(ordner, n) for n in eigene
               if n.startswith(JAHRESZEIT[stimmung or 0]) and n.endswith((".ogg", ".mp3", ".wav"))]
    return passend, [os.path.join(ORDNER, n) for n in ueberall]


def auswaehlen(stimmung):
    """Das Lied, das am laengsten nicht lief; bei Gleichstand eines der Jahreszeit. So wiederholt sich nie eines direkt."""
    passend, immer = lieder(stimmung)
    alle = passend + immer
    if not alle:
        return None
    zuletzt = {name: n for n, name in enumerate(gespielt)}
    return min(alle, key=lambda n: (zuletzt.get(n, -1), n not in passend, random.random()))


def lautstaerke():
    if not _da():
        return
    faktor = LEISER.get(os.path.basename(gespielt[-1]), 1) if gespielt else 1
    pygame.mixer.music.set_volume(einstellungen.werte["musik"] / 100 * faktor)
    if _kanal is not None:
        _kanal.set_volume(einstellungen.werte["natur"] / 100)


def _spielen():
    global _beginn
    lied = auswaehlen(_stimmung)
    if lied is None or not _da():
        return
    gespielt.append(lied)
    try:
        pygame.mixer.music.load(lied)
        lautstaerke()
        pygame.mixer.music.play(fade_ms=1500)
    except pygame.error:
        return
    _beginn = pygame.time.get_ticks()


def _naturWechseln():
    """Die Naturgeraeusche gibt es nur auf der Insel, nicht im Menue."""
    global _kanal, _natur
    if not _da():
        return
    if _kanal is None:
        pygame.mixer.set_reserved(1)
        _kanal = pygame.mixer.Channel(0)
    _natur = None
    datei = os.path.join(ORDNER, "natur", "%s.ogg" % JAHRESZEIT[_stimmung]) if _stimmung is not None else None
    if datei is None or not os.path.exists(datei):
        _kanal.fadeout(1500)
        return
    _natur = pygame.mixer.Sound(datei)
    _kanal.play(_natur, loops=-1, fade_ms=2500)
    lautstaerke()


def starten():
    if _da():
        pygame.mixer.music.set_endevent(LIED_ENDE)
        _spielen()


def stimmung(neu):
    """Neue Jahreszeit (0 bis 3) oder None fuers Menue. Das laufende Lied klingt aus, wenn man es schon eine Weile gehoert hat."""
    global _stimmung
    if neu == _stimmung or not _da():
        return
    ausMenue = _stimmung is None or neu is None
    _stimmung = neu
    _naturWechseln()
    if pygame.mixer.music.get_busy() and (ausMenue or pygame.time.get_ticks() - _beginn > 1000 * MINDESTENS):
        pygame.mixer.music.fadeout(1200 if ausMenue else 4000)  # danach kommt LIED_ENDE


def naechstes():
    """Taste M: gleich ein anderes Lied."""
    if _da():
        pygame.time.set_timer(LIED_START, 0)
        _spielen()
        pygame.event.clear(LIED_ENDE)


def ereignis(event):
    if event.type == LIED_ENDE:
        kurz = _stimmung is None or pygame.time.get_ticks() - _beginn < 1000 * MINDESTENS
        pygame.time.set_timer(LIED_START, 2500 if kurz else int(1000 * random.uniform(*PAUSE)), loops=1)
    elif event.type == LIED_START and not pygame.mixer.music.get_busy():
        _spielen()
