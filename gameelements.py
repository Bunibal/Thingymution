from cards import *
from gameclass import *

# Punkte pro lebendem Tier (alle SEKUNDENPUNKTE), dazu kommt der Oekosystem-Faktor (oekologie.oekoIndex).
# So gewaehlt, dass jede Spawn-Karte ueber ein Spiel ungefaehr gleich viele Punkte bringt: wer wenig wert ist,
# vermehrt sich stark (Schnecke) - wer viel wert ist, ist selten oder schwer am Leben zu halten (Baer).
POINTS = {"Schnecke": 3, "Biene": 3, "Doktorfisch": 3, "Käfer": 5, "Krabbe": 5, "Maus": 12, "Kaninchen": 12, "Biber": 10, "Ziege": 11,
          "Geier": 13, "Frosch": 16, "Singvogel": 17, "Falke": 18, "Aal": 22, "Wolf": 20, "Fuchs": 28, "Bär": 37, "Hai": 42}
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
    """Zieht fuer jede Kategorie eine Karte; dieselbe Karte liegt hoechstens zweimal auf der Hand."""
    hand = []
    for typ in anzahl_karten:
        moeglich = [k for k in KARTEN_VORHANDEN[typ] if hand.count(k) < 2] or KARTEN_VORHANDEN[typ]
        hand.append(random.choice(moeglich))
    return [karte() for karte in hand]
