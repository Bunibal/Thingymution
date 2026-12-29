import os

import pygame
pygame.init()

_info = pygame.display.Info()  # desktop size (replaces tkinter, which clashes with pygame on macOS)
screen_width, screen_height = _info.current_w, _info.current_h

GROESSE = BREITE, HOEHE = screen_width, screen_height

# menu
GROESSEBUTTONS = 300
GROESSEMESSAGES = (BREITE // 6, HOEHE // 5)
# Game
ZOOM = 0.9
GROESSEBUTTONSGAME = 200
GROESSEBUTTONSNEUERZUG = 200
GROESSECARD = (200, 300)
BARBREITE = int(BREITE - BREITE / 6)
# Farben
WEISS = (255, 255, 255)
SCHWARZ = (0, 0, 0)
FARBENSPIELER = [(48, 104, 226), (222, 58, 52), (240, 150, 30), (178, 66, 196), (20, 150, 140), (150, 100, 60),
                 (120, 120, 130), (200, 180, 40), (90, 60, 160), (230, 100, 150)]

# Schriftarten liegen bei (OFL-Lizenz, siehe resources/fonts), damit das Spiel ueberall gleich aussieht
_FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resources", "fonts")


def schrift(name, groesse):
    return pygame.font.Font(os.path.join(_FONTS, name + ".ttf"), groesse)


FONT1 = schrift("Fredoka-SemiBold", 38)
FONT2BIG = schrift("Fredoka-SemiBold", 60)
FONT2B = schrift("Fredoka-SemiBold", 24)
FONT2 = schrift("Nunito-SemiBold", 23)
FONT3 = schrift("Nunito-SemiBold", 18)
FONT3B = schrift("Nunito-ExtraBold", 18)
FONT4 = schrift("Nunito-SemiBold", 15)
# Farben fuer die Oberflaeche
TINTE = (62, 44, 40)
HOLZ = (226, 176, 112)
HOLZHELL = (240, 204, 150)
MEER = (78, 150, 206)
# Bildgroessen
BILDGROESSESCHNECKE = (24, 12)
BILDGROESSEMAUS = (22, 22)
BILDGROESSEKRABBE = (24, 12)
BILDGROESSEFALKE = (24, 24)
BILDGROESSEKAEFER = (22, 11)
BILDGROESSEDOKTORFISCH = (24, 12)
BILDGROESSEFUCHS = (24, 24)
BILDGROESSEKANINCHEN = (20, 20)
BILDGROESSEZIEGE = (28, 28)
BILDGROESSESINGVOGEL = (22, 22)
BILDGROESSEHAI = (34, 17)
BILDGROESSEFROSCH = (18, 18)
BILDGROESSEWOLF = (26, 26)
BILDGROESSEBIENE = (18, 14)
BILDGROESSEGEIER = (26, 26)
BILDGROESSEBIBER = (22, 22)
BILDGROESSEBAER = (32, 32)
BILDGROESSEAAL = (26, 13)
