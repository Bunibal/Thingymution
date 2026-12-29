"""Inselereignisse: alle paar Runden passiert etwas, das alle Spieler trifft. Die Vorhersage steht schon in der Runde davor
auf dem Bildschirm, man kann sich also vorbereiten (kaelte- oder hitzefeste Arten, Vorraete, Schutzgebiete ...)."""
import math
import random

from terrainstats import SWIMIN

ERSTE_RUNDE = 3        # frueheste Runde (ab 0 gezaehlt)
ABSTAND = (2, 3)       # so viele Runden liegen zwischen zwei Ereignissen
VERZOEGERUNG = 12      # Spielsekunden nach Rundenbeginn


def _temperatur(game, betrag, dauer):
    from gameclass import TempModifier
    game.modifiers.append(TempModifier(game.frames, dauer, betrag, (0, 0, game.tilenbrx, game.tilenbry)))


def _duerre(game):
    from gameclass import Modifier
    _temperatur(game, 10, 60)
    game.modifiers.append(Modifier("DUERRE", game.frames, 60))


def _frost(game):
    _temperatur(game, -14, 60)


def _segen(game):
    game.regenzeit()


def _zugvoegel(game):
    _herden(game, ("Singvogel", "Biene", "Singvogel", "Biene", "Singvogel"))


def _rudel(game):
    """Ein Wolfsrudel mit Rudeljagd: gefaehrlich fuer alle Grasfresser, aber selbst Beute fuer niemanden."""
    ort = game.passenderOrt(_klasse("Wolf"))
    if ort is None:
        return
    from mutations import rudel
    for _ in range(3):
        wolf = game.addCreature(_klasse("Wolf"), ort, -1)
        wolf.addMutation(rudel)


def _vulkan(game):
    """Glut verbrennt die Pflanzen rund um den hoechsten Berg, die Asche macht den Boden danach sehr fruchtbar."""
    from oekologie import BODEN_MAX
    from terrainstats import HIGHMOUNTAIN, SNOWYMOUNTAIN, LOWMOUNTAINS
    berge = [(x, y) for x in range(game.tilenbrx) for y in range(game.tilenbry)
             if game.tileMatrix[x][y]["Terrain"][0] in (HIGHMOUNTAIN, SNOWYMOUNTAIN, LOWMOUNTAINS)]
    mx, my = random.choice(berge) if berge else (game.tilenbrx // 2, game.tilenbry // 2)
    radius = 9
    for x in range(max(0, mx - radius), min(game.tilenbrx, mx + radius + 1)):
        for y in range(max(0, my - radius), min(game.tilenbry, my + radius + 1)):
            if math.dist((x, y), (mx, my)) <= radius and SWIMIN[game.tileMatrix[x][y]["Terrain"][0]] == 0:
                game.pflanzen[x, y] *= 0.15
                game.boden[x, y] = min(BODEN_MAX, game.boden[x, y] + 0.7)
    for t in game.livingThings:
        abstand = math.dist(t.tile, (mx, my))
        if abstand <= 4 and not t.canFly():
            t.verlieren(math.ceil(t.popGroesse * 0.6), "Vulkan")
    game.sendNotification("Vulkan", {"pos": (mx * 16 + 8, my * 16 + 8), "radius": radius * 16})


def _klasse(art):
    from animals import ARTEN
    return ARTEN[art]


def _herden(game, arten):
    for art in arten:
        ort = game.passenderOrt(_klasse(art))
        if ort is not None:
            game.addCreature(_klasse(art), ort, -1)


# Name -> (Vorhersage, Meldung beim Eintreten, Farbe, was passiert)
EREIGNISSE = {
    "Dürre": ("Es wird heiß, und kaum etwas wächst nach.", "Die Dürre ist da: +10 °C und kaum neues Futter", (236, 170, 80), _duerre),
    "Frost": ("Ein Kälteeinbruch zieht auf: 14 Grad weniger.", "Der Frost ist da: -14 °C", (130, 184, 236), _frost),
    "Regensegen": ("Viel Regen lässt überall Futter sprießen.", "Regensegen: überall sprießt frisches Futter", (110, 190, 200), _segen),
    "Vogelzug": ("Singvögel und Bienen ziehen auf die Insel.", "Der Vogelzug erreicht die Insel", (150, 190, 110), _zugvoegel),
    "Wolfsrudel": ("Ein wildes Rudel sucht Beute. Schütze deine Grasfresser!", "Ein wildes Wolfsrudel geht auf die Jagd",
                   (170, 160, 190), _rudel),
    "Vulkan": ("Ein Berg raucht. Seine Glut verbrennt, seine Asche düngt.", "Vulkanausbruch! Die Asche macht den Boden fruchtbar",
               (230, 110, 80), _vulkan),
}


# Tier, das auf dem Banner zu sehen ist
BANNERTIER = {"Dürre": "Ziege", "Frost": "Biber", "Regensegen": "Frosch", "Vogelzug": "Singvogel", "Wolfsrudel": "Wolf",
              "Vulkan": "Falke"}


def planen(runden):
    """{Runde: Ereignis} fuer eine ganze Partie; erst wenn alle dran waren, wiederholt sich eines."""
    plan, vorrat = {}, []
    runde = ERSTE_RUNDE + random.randrange(2)
    while runde < runden:
        vorrat = vorrat or random.sample(list(EREIGNISSE), len(EREIGNISSE))
        plan[runde] = vorrat.pop()
        runde += random.randint(*ABSTAND)
    return plan


def pruefen(game):
    """Einmal pro Spielsekunde: loest das Ereignis dieser Runde aus."""
    runde = game.runde()
    if runde in game.ereignisse and game.sekundeDerRunde() >= VERZOEGERUNG:
        name = game.ereignisse.pop(runde)
        game.ereignisVerlauf.append((game.frames, name))
        game.ereignisJetzt = (name, runde)
        EREIGNISSE[name][3](game)
        game.sendNotification("Ereignis", {"name": name})


def vorhersage(game):
    """(Name, in wie vielen Runden) des naechsten Ereignisses, wenn es diese oder naechste Runde kommt, sonst None."""
    for runde in sorted(game.ereignisse):
        if runde - game.runde() <= 1:
            return game.ereignisse[runde], runde - game.runde()
    return None
