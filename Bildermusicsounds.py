import glob
import math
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
# "photo": weich skalieren. Sonst werden bei krummen Faktoren (z.B. 1,93 auf Macs mit Notch) manche Pixelreihen doppelt so
# breit wie andere: Schrift und Umrisse sehen zerfranst aus und flimmern beim Verschieben.
os.environ.setdefault("PYGAME_FORCE_SCALE", "photo")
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


def fuellend(bild, groesse):
    """Auf die Groesse bringen, ohne zu verzerren: was uebersteht, wird abgeschnitten (unten bleibt alles)."""
    f = max(groesse[0] / bild.get_width(), groesse[1] / bild.get_height())
    gross = pygame.transform.smoothscale(bild, (math.ceil(bild.get_width() * f), math.ceil(bild.get_height() * f)))
    return gross.subsurface(((gross.get_width() - groesse[0]) // 2, gross.get_height() - groesse[1], *groesse)).copy()


menubackground = fuellend(pygame.image.load("menubackground.png").convert(), GROESSE)

# Eigene .mp3/.ogg/.wav Dateien einfach in resources/ legen, sie kommen automatisch in die Playlist
music = sorted(sum((glob.glob(ext) for ext in ("*.mp3", "*.ogg", "*.wav")), []))
try:
    pygame.mixer.init()
except pygame.error:
    music = []  # kein Audiogeraet

MAPPICTURES = [pygame.image.load("maplvl1.png").convert(), pygame.image.load("maplvl2.png").convert()]
FEINEKARTEN = ["maplvl1_gross.jpg", "maplvl2_gross.jpg"]  # dieselben Karten feiner gemalt, zum Hineinzoomen
_feineKarte = [None, None]  # (Nummer, Bild) der laufenden Partie


def feineKarte(nr):
    """Feine Fassung einer Karte oder None. Sie ist gross, deshalb bleibt nur die zuletzt gebrauchte im Speicher."""
    if _feineKarte[0] != nr:
        _feineKarte[:] = nr, None
        try:
            gross = pygame.image.load(os.path.join(RESOURCES, FEINEKARTEN[nr]))
            if gross.get_width() % MAPPICTURES[nr].get_width() == 0:
                _feineKarte[1] = gross
        except (pygame.error, OSError):
            pass  # Zufallsinsel aus einer aelteren Version
    return _feineKarte[1]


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
              "Wolf": (bild("wolf.png"), None, BILDGROESSEWOLF),
              "Biene": (bild("bee.png"), None, BILDGROESSEBIENE),
              "BieneFLG": (bild("bee.png"), None, BILDGROESSEBIENE),
              "Geier": (bild("vulture.png"), None, BILDGROESSEGEIER),
              "GeierFLG": (bild("vultureflying.png"), None, BILDGROESSEGEIER),
              "Biber": (bild("beaver.png"), None, BILDGROESSEBIBER),
              "Bär": (bild("bear.png"), None, BILDGROESSEBAER),
              "Aal": (bild("eel.png"), None, BILDGROESSEAAL)}
    return images


# GUI
buttons1 = bild("buttons1.png", (GROESSEBUTTONSGAME, GROESSEBUTTONSGAME // 5))
buttonbig = bild("buttonbig.png", (GROESSEBUTTONS, GROESSEBUTTONS // 5))
bar = pygame.transform.smoothscale(pygame.image.load("bar.png").convert(), (BREITE // 6, HOEHE))
buttonzug = bild("zugbutton.png", (GROESSEBUTTONSNEUERZUG, GROESSEBUTTONSNEUERZUG))
greystone = bild("Magic_button_grey.png", (50, 50))

# Karten: cardfox usw. sind Namen in diesem Modul, die Bilder heissen genauso
for _name in ("carddefault cardfalcon cardbird cardbee cardvulture cardslug cardmouse cardbug cardfox cardrabbit cardgoat cardwolf cardbear "
              "carddoctorfish cardcrab cardeel cardshark cardfrog cardbeaver "
              "cardmutate cardevolution cardgeneflow "
              "cardheatwave cardcoolwave cardgranade cardforest carddrought cardflood cardrain cardreserve cardplague").split():
    globals()[_name] = bild(_name + ".png", GROESSECARD)
cardmeteorshower = bild("cardmeteor.png", GROESSECARD)
