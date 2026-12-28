"""Die Karten. Tierkarten legen Tiere zum Aussetzen bereit, alle anderen wirken auf eine Herde, ein Gebiet oder die ganze Insel."""
from Bildermusicsounds import *
from gameconstants import MUTATION_PUNKTE, SPEZIAL_PUNKTE


class Karte:
    image = carddefault
    type = ""             # Landtier, Wassertier, Flieger, Mutiere, Evolution, Genfluss oder Umwelt
    desc = "Karte"
    text = ""             # kurze Erklaerung fuer das Infofenster
    showAOE = False
    targeting = "NONE"    # Umweltkarten: "TILE" = Zielfeld anklicken


class SpawnTier(Karte):
    art = ""
    anz = 1

    def __init__(self):
        self.desc = "Spawne " + self.art

    def spielen(self, execlass):
        execlass.tiere.extend([self.art] * self.anz)


def _tierkarte(art, bild, typ, anzahl):
    return type("Spawn" + art, (SpawnTier,), {"art": art, "image": bild, "type": typ, "anz": anzahl})


Spawnfalcon = _tierkarte("Falke", cardfalcon, "Flieger", 2)
Spawnbird = _tierkarte("Singvogel", cardbird, "Flieger", 3)
Spawnbee = _tierkarte("Biene", cardbee, "Flieger", 3)
Spawnvulture = _tierkarte("Geier", cardvulture, "Flieger", 2)
Spawnslug = _tierkarte("Schnecke", cardslug, "Landtier", 3)
Spawnmouse = _tierkarte("Maus", cardmouse, "Landtier", 3)
Spawnbug = _tierkarte("Käfer", cardbug, "Landtier", 3)
Spawnrabbit = _tierkarte("Kaninchen", cardrabbit, "Landtier", 3)
Spawngoat = _tierkarte("Ziege", cardgoat, "Landtier", 2)
Spawnfox = _tierkarte("Fuchs", cardfox, "Landtier", 2)
Spawnwolf = _tierkarte("Wolf", cardwolf, "Landtier", 2)
Spawnbear = _tierkarte("Bär", cardbear, "Landtier", 1)
Spawndoctorfish = _tierkarte("Doktorfisch", carddoctorfish, "Wassertier", 3)
Spawncrab = _tierkarte("Krabbe", cardcrab, "Wassertier", 2)
Spawnfrog = _tierkarte("Frosch", cardfrog, "Wassertier", 3)
Spawneel = _tierkarte("Aal", cardeel, "Wassertier", 2)
Spawnbeaver = _tierkarte("Biber", cardbeaver, "Wassertier", 2)
Spawnshark = _tierkarte("Hai", cardshark, "Wassertier", 2)


# ---------------------------------------------------------------- Mutationen
class Mutate(Karte):
    image = cardmutate
    type = desc = "Mutiere"
    text = "Klicke bis zu 3 eigene Herden an. Du wählst für jede aus bis zu 3 Mutationen, die du im Mutationsbaum freigeschaltet hast. Jede macht die Tiere %i %% mehr Punkte wert, eine Spezialform noch %i %% mehr." % (
        round(100 * MUTATION_PUNKTE), round(100 * SPEZIAL_PUNKTE))
    targetNbr = 3


class Evolutionsschub(Karte):
    image = cardevolution
    type = "Evolution"
    desc = "Evolutionsschub"
    text = ("Klicke bis zu 2 eigene Herden an: viele Generationen vergehen auf einmal. Passt das Klima nicht, passen sie sich an, "
            "sonst verstärkt sich ihr auffälligstes Gen. So entstehen neue Unterarten.")
    targetNbr = 2


class Genfluss(Karte):
    image = cardgeneflow
    type = desc = "Genfluss"
    text = ("Klicke eine eigene Herde an: ihre Mutationen springen auf alle deine Artgenossen in der Nähe über, "
            "und die Gene gleichen sich an.")
    targetNbr = 1


# ---------------------------------------------------------------- Umwelt
class Umweltkarte(Karte):
    type = "Umwelt"
    ereignis = ""

    def spielen(self, execlass, targets=None):
        if self.targeting == "TILE":
            execlass.doevent(self.ereignis, targets)
        else:
            execlass.doevent(self.ereignis)


class Meteorshower(Umweltkarte):
    image, desc, ereignis = cardmeteorshower, "Meteorschauer", "Meteor"
    text = "Trifft jede fünfte Herde auf der Insel, auch deine. Das Aas düngt später den Boden."


class Heatwave(Umweltkarte):
    image, desc, ereignis = cardheatwave, "Hitzewelle", "Heatwave"
    text = "+20 °C auf der ganzen Insel für 60 Sekunden. Höchstens eine Wetterwelle pro Runde."


class Coolwave(Umweltkarte):
    image, desc, ereignis = cardcoolwave, "Kältewelle", "Coolwave"
    text = "-20 °C auf der ganzen Insel für 60 Sekunden. Höchstens eine Wetterwelle pro Runde."


class Regenzeit(Umweltkarte):
    image, desc, ereignis = cardrain, "Regenzeit", "Regen"
    text = "Für 60 Sekunden wachsen überall mehr als doppelt so viele Pflanzen."


class Zielkarte(Umweltkarte):
    """Umweltkarte fuer ein Gebiet: ein Quadrat aus groesse x groesse Feldern anklicken."""
    targeting = "TILE"
    targetNbr = 1
    showAOE = True
    groesse = 4

    def __init__(self):
        self.aoe = (self.groesse, self.groesse)


class Granade(Zielkarte):
    image, desc, ereignis, groesse = cardgranade, "Granate", "Granade", 4
    text = "Vernichtet alle Herden in einem Gebiet von 4x4 Feldern."


class Aufforsten(Zielkarte):
    image, desc, ereignis, groesse = cardforest, "Aufforsten", "Wald", 4
    text = "Lässt 4x4 Felder Wald wachsen: viel Futter und kühler Schatten."


class Duerre(Zielkarte):
    image, desc, ereignis, groesse = carddrought, "Dürre", "Duerre", 5
    text = "5x5 Felder werden zur Wüste: 40 °C und kaum Futter. Wer bleibt, passt sich vielleicht an."


class Ueberflutung(Zielkarte):
    image, desc, ereignis, groesse = cardflood, "Überflutung", "Flut", 3
    text = "3x3 Felder Land werden zu Küstenwasser. Landtiere ertrinken, Wassertiere bekommen neuen Lebensraum."


class Schutzgebiet(Zielkarte):
    image, desc, ereignis, groesse = cardreserve, "Schutzgebiet", "Schutz", 7
    text = "In 7x7 Feldern wird zwei Runden lang nicht gejagt. Beutetiere können sich erholen, Räuber müssen woanders jagen."


class Seuche(Zielkarte):
    image, desc, ereignis, groesse = cardplague, "Seuche", "Seuche", 5
    text = "Alle Herden in 5x5 Feldern werden krank und stecken Artgenossen in der Nähe an. Überlebende werden widerstandsfähiger."
