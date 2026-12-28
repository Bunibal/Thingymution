import glob
import os
import pytmx
from graphicalconstants import *

# Alle Bilder/Karten/Musik liegen in resources/ (neu erzeugen: python tools/generate_assets.py)
RESOURCES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resources")


def bild(file, scale=None):
    image = pygame.image.load(file).convert_alpha()
    if scale is not None:
        image = pygame.transform.smoothscale(image, scale)
    return image


os.chdir(RESOURCES)
os.environ['SDL_VIDEO_WINDOW_POS'] = "%d,%d" % (0, 0)
# SCALED: das Spiel zeichnet in GROESSE, das System skaliert auf den wirklich sichtbaren Bereich.
# (Auf Macs mit Notch liegt das Vollbild unter der Notch und ist niedriger als der Bildschirm -> sonst unten abgeschnitten.)
try:
    screen = pygame.display.set_mode(GROESSE, pygame.FULLSCREEN | pygame.SCALED)
except pygame.error:
    screen = pygame.display.set_mode(GROESSE, pygame.FULLSCREEN)
pygame.display.set_caption("Thingymution")

# mapfiles
mapFile0 = pytmx.TiledMap("maplvl1.tmx")
mapFileKleiner = pytmx.TiledMap("maplvl2.tmx")
MAPFILES = [(mapFile0, (200, 200)), (mapFileKleiner, (60, 60))]

# music and backgrounds
menubackground = pygame.transform.smoothscale(pygame.image.load("menubackground.png").convert(), GROESSE)

# Eigene .mp3/.ogg/.wav Dateien einfach in resources/ legen, sie kommen automatisch in die Playlist
music = sorted(sum((glob.glob(ext) for ext in ("*.mp3", "*.ogg", "*.wav")), []))
try:
    pygame.mixer.init()
except pygame.error:
    music = []  # kein Audiogeraet

MAPPICTURES = [pygame.image.load("maplvl1.png").convert(), pygame.image.load("maplvl2.png").convert()]


def prepareAnimalImages():
    images = {"Maus": (bild("mouse.png"), None, BILDGROESSEMAUS),
              "Schnecke": (bild("slug.png"), None, BILDGROESSESCHNECKE),
              "Krabbe": (bild("crab.png"), None, BILDGROESSEKRABBE),
              "Doktorfisch": (bild("doctorfish.png"), None, BILDGROESSEDOKTORFISCH),
              "Falke": (bild("falcon.png"), None, BILDGROESSEFALKE),
              "FalkeFLG": (bild("falconflying.png"), None, BILDGROESSEFALKE),
              "Singvogel": (bild("singvogel.png"), None, BILDGROESSESINGVOGEL),
              "SingvogelFLG": (bild("singvogelflying.png"), None, BILDGROESSESINGVOGEL),
              "Käfer": (bild("bug.png"), None, BILDGROESSEKAEFER),
              "Fuchs": (bild("fox.png"), None, BILDGROESSEFUCHS),
              "Kaninchen": (bild("rabbit.png"), None, BILDGROESSEKANINCHEN),
              "Ziege": (bild("goat.png"), None, BILDGROESSEZIEGE),
              "Hai": (bild("shark.png"), None, BILDGROESSEHAI),
              "Frosch": (bild("frog.png"), None, BILDGROESSEFROSCH),
              "Wolf": (bild("wolf.png"), None, BILDGROESSEWOLF)}
    return images


def prepareOtherImages():
    pass


# GUI
buttons1 = bild("buttons1.png", (GROESSEBUTTONSGAME, GROESSEBUTTONSGAME // 5))
buttonbig = bild("buttonbig.png", (GROESSEBUTTONS, GROESSEBUTTONS // 5))
bar = pygame.transform.smoothscale(pygame.image.load("bar.png").convert(), (BREITE // 6, HOEHE))
buttonzug = bild("zugbutton.png", (GROESSEBUTTONSNEUERZUG, GROESSEBUTTONSNEUERZUG))
greystone = bild("Magic_button_grey.png", (50, 50))

# Karten zuerst die Tiere
carddefault = bild("carddefault.png", GROESSECARD)
cardfalcon = bild("cardfalcon.png", GROESSECARD)
cardbird = bild("cardbird.png", GROESSECARD)
cardslug = bild("cardslug.png", GROESSECARD)
cardmouse = bild("cardmouse.png", GROESSECARD)
cardbug = bild("cardbug.png", GROESSECARD)
cardfox = bild("cardfox.png", GROESSECARD)
cardrabbit = bild("cardrabbit.png", GROESSECARD)
cardgoat = bild("cardgoat.png", GROESSECARD)
carddoctorfish = bild("carddoctorfish.png", GROESSECARD)
cardcrab = bild("cardcrab.png", GROESSECARD)
cardeel = bild("cardeel.png", GROESSECARD)
cardshark = bild("cardshark.png", GROESSECARD)
cardfrog = bild("cardfrog.png", GROESSECARD)
cardwolf = bild("cardwolf.png", GROESSECARD)

# jetzt kommen die MUTATIONEN
cardgetfast = bild("cardgetfast.png", GROESSECARD)
cardfitnessboost = bild("cardfitnessboost.png", GROESSECARD)
cardpowerboost = bild("cardpowerboost.png", GROESSECARD)
cardintboost = bild("cardgetintelligent.png", GROESSECARD)
cardgetflying = bild("cardgetflying.png", GROESSECARD)
cardmutate = bild("cardmutate.png", GROESSECARD)

# jetzt die Umweltkarten
cardmeteorshower = bild("cardmeteor.png", GROESSECARD)
cardheatwave = bild("cardheatwave.png", GROESSECARD)
cardcoolwave = bild("cardcoolwave.png", GROESSECARD)
cardgranade = bild("cardgranade.png", GROESSECARD)
cardforest = bild("cardforest.png", GROESSECARD)
carddrought = bild("carddrought.png", GROESSECARD)
cardflood = bild("cardflood.png", GROESSECARD)
