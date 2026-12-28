from cards import *
from gameclass import *

# Punkte pro lebendem Tier (alle SEKUNDENPUNKTE), dazu kommt der Oekosystem-Faktor (oekologie.oekoIndex).
# So gewaehlt, dass jede Spawn-Karte ueber ein Spiel ungefaehr gleich viele Punkte bringt: wer wenig wert ist,
# vermehrt sich stark (Schnecke) - wer viel wert ist, ist selten oder schwer am Leben zu halten (Baer).
POINTS = {"Schnecke": 2, "Biene": 2, "Maus": 4, "Kaninchen": 5, "Krabbe": 5, "Doktorfisch": 5, "Käfer": 6, "Frosch": 14,
          "Aal": 16, "Singvogel": 15, "Biber": 18, "Geier": 18, "Fuchs": 20, "Wolf": 26, "Ziege": 18, "Falke": 30, "Hai": 40,
          "Bär": 45}
TIERE = ARTEN  # Name -> Klasse
EVENTS = {"Meteor": Game.meteorShower, "Coolwave": Game.coolWave,
          "Heatwave": Game.heatWave, "Granade": Game.granade,
          "Wald": Game.aufforsten, "Duerre": Game.duerre, "Flut": Game.flut,
          "Regen": Game.regenzeit, "Schutz": Game.schutzgebiet, "Seuche": Game.seucheAusloesen}
ZUGBUTTONS = ["Mutationen", "Umwelt", "Flieger", "Landtiere", "Wassertiere"]
KARTEN_VORHANDEN = {MUTATIONEN: [Mutate, Mutate, Evolutionsschub, Genfluss],
                    UMWELT: [Meteorshower, Heatwave, Coolwave, Granade, Aufforsten, Duerre, Ueberflutung, Regenzeit,
                             Schutzgebiet, Seuche],
                    LANDTIERE: [Spawnslug, Spawnmouse, Spawnbug, Spawnrabbit, Spawngoat, Spawnfox, Spawnwolf, Spawnbear],
                    WASSERTIERE: [Spawndoctorfish, Spawncrab, Spawnfrog, Spawneel, Spawnbeaver, Spawnshark],
                    FLIEGER: [Spawnfalcon, Spawnbird, Spawnbee, Spawnvulture]}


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
