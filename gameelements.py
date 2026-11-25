from cards import *
from gameclass import *


BUTTONS = ["Singleplayer", "Multiplayer", "Options", "Exit Game"]
# Levelname -> Kartennummer in MAPFILES (None = zurueck ins Menue)
LVLS = {"Kleine Insel": 1, "Grosse Insel": 0, "Zurück": None}

POINTS = {"Maus": 4, "Schnecke": 1, "Krabbe": 1,
          "Doktorfisch": 1, "Falke": 9, "Käfer": 1, "Fuchs": 10,
          "Kaninchen": 4, "Ziege": 20, "Singvogel": 3}
TIERE = {"Maus": Maus, "Schnecke": Schnecke, "Krabbe": Krabbe,
         "Doktorfisch": Doktorfisch, "Falke": Falke, "Singvogel": Singvogel,
         "Käfer": Kaefer, "Fuchs": Fuchs, "Kaninchen": Kaninchen,
         "Ziege": Ziege}
EVENTS = {"Meteor": Game.meteorShower, "Coolwave": Game.coolWave,
          "Heatwave": Game.heatWave, "Granade": Game.granade}
ZUGBUTTONS = ["Mutationen", "Umwelt", "Flieger", "Landtiere", "Wassertiere"]
KARTEN_VORHANDEN = {#MUTATIONEN: [Getfast, Fitnessboost, EvasionBoost, PrecisionBoost, IntBoost],
                    MUTATIONEN: [Mutate],
                    UMWELT: [Meteorshower, Heatwave, Coolwave, Granade],
                    LANDTIERE: [Spawnslug, Spawnmouse, Spawnbug, Spawnfox, Spawnrabbit, Spawngoat],
                    WASSERTIERE: [Spawndoctorfish, Spawncrab], FLIEGER: [Spawnfalcon, Spawnbird]}
