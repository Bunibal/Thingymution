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
FARBENSPIELER = [(0, 0, 255), (255, 0, 0),
                 (0, 255, 0), (0, 255, 255), (255, 255, 0), (255, 0, 255), (150, 255, 150),
                 (200,200,0), (0, 150, 255), (255, 100, 50)]

# Schriftarten (rund und gemuetlich, mit Fallbacks fuer andere Systeme)
COZYFONTS = "arialroundedmtbold,chalkboardse,comicsansms,verdana,dejavusans"
FONT1 = pygame.font.SysFont(COZYFONTS, 40, bold=True)
FONT2 = pygame.font.SysFont(COZYFONTS, 24)
FONT2BIG = pygame.font.SysFont(COZYFONTS, 64, bold=True)
FONT3 = pygame.font.SysFont(COZYFONTS, 18)
FONT2B = pygame.font.SysFont(COZYFONTS, 24, bold=True)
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
