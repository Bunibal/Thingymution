import os
from cards import *
from gameclass import *


BUTTONS = ["Singleplayer", "Multiplayer", "Anleitung", "Optionen", "Exit Game"]
# Levelname -> Kartennummer in MAPFILES (None = zurueck ins Menue)
LVLS = {"Kleine Insel": 1, "Grosse Insel": 0, "Zufallsinsel": "zufall", "Zurück": None}
# Spielmodus -> Staerke des KI-Gegners (siehe bots.py), None = Sandbox ohne Gegner
SPIELMODI = {"Sandbox": None, "KI: Leicht": "Leicht", "KI: Mittel": "Mittel", "KI: Schwer": "Schwer"}
# "Experte" (neuronales Netz, trainiert mit trainieren.py) erst, wenn es trainierte Gewichte gibt
if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "resources", "ki_experte.npz")):
    SPIELMODI["KI: Experte"] = "Experte"

# Punkte pro lebendem Tier (alle SEKUNDENPUNKTE). So gewaehlt, dass jede Spawn-Karte ueber ein Spiel
# ungefaehr gleich viele Punkte bringt (gemessen: einzeln gesetzt, guter Ort, beide Inseln). Wer wenig wert ist,
# vermehrt sich stark (Schnecke) - wer viel wert ist, ist selten oder schwer am Leben zu halten (Fuchs).
POINTS = {"Schnecke": 2, "Maus": 3, "Kaninchen": 3, "Krabbe": 5, "Doktorfisch": 5, "Käfer": 12,
          "Wolf": 13, "Fuchs": 17, "Singvogel": 17, "Frosch": 28, "Ziege": 35, "Falke": 40, "Hai": 70}
TIERE = {"Maus": Maus, "Schnecke": Schnecke, "Krabbe": Krabbe,
         "Doktorfisch": Doktorfisch, "Falke": Falke, "Singvogel": Singvogel,
         "Käfer": Kaefer, "Fuchs": Fuchs, "Kaninchen": Kaninchen,
         "Ziege": Ziege, "Hai": Hai, "Frosch": Frosch, "Wolf": Wolf}
EVENTS = {"Meteor": Game.meteorShower, "Coolwave": Game.coolWave,
          "Heatwave": Game.heatWave, "Granade": Game.granade,
          "Wald": Game.aufforsten, "Duerre": Game.duerre, "Flut": Game.flut}
ZUGBUTTONS = ["Mutationen", "Umwelt", "Flieger", "Landtiere", "Wassertiere"]
KARTEN_VORHANDEN = {#MUTATIONEN: [Getfast, Fitnessboost, EvasionBoost, PrecisionBoost, IntBoost],
                    MUTATIONEN: [Mutate],
                    UMWELT: [Meteorshower, Heatwave, Coolwave, Granade, Aufforsten, Duerre, Ueberflutung],
                    LANDTIERE: [Spawnslug, Spawnmouse, Spawnbug, Spawnfox, Spawnrabbit, Spawngoat, Spawnwolf],
                    WASSERTIERE: [Spawndoctorfish, Spawncrab, Spawnshark, Spawnfrog], FLIEGER: [Spawnfalcon, Spawnbird]}


# Karten ziehen: jeder Stein auf einer Kategorie macht Karten dieser Art wahrscheinlicher
# (wird vom Spieler im client und von den Bots in bots.py benutzt)
def handkarten(stonetype):
    anzahl_karten = random.choices(list(range(len(stonetype))),
                                   [STONEGEWICHTUNG * zahl_steine + 1 for zahl_steine in stonetype], k=HANDKARTEN)
    return choosecardintype(anzahl_karten)


def choosecardintype(anzahl_karten):
    handcards = []
    for typ in anzahl_karten:
        card = random.choice(KARTEN_VORHANDEN[typ])
        if card != None:
            handcards.append(card())
    return handcards
