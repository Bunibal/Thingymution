"""Grundwerte aller Tierarten.

Speed: Pixel pro Sekunde (SpeedFLY im Flug, SpeedHUNT auf der Jagd)    Eatspeed: Essen pro Tier und Sekunde
Hungerpersec: Hunger pro Sekunde      Hungerres: so viel Hunger haelt die Art ohne Schaden aus
Fitness: 1.011 = 1,1 % Nachwuchs pro Sekunde     Splitpop: ab dieser Groesse teilt sich die Herde
Size: Fleisch pro Tier                Targets: Beute           Sicht: Felder, die ein Jaeger ueberblickt
Revier: so viele Artgenossen vertragen sich auf 5x5 Feldern, darueber sinkt der Nachwuchs
Rolle: Platz im Oekosystem (siehe oekologie.ROLLEN)
"""
from terrainstats import *

STATS = ["Speed", "Eatspeed", "Hungerres", "Hungerpersec", "Fitness", "Decinterval", "Splitpop", "Size", "OptimalTemp",
         "Temprange", "Evasion", "Precision", "Int", "Power", "Swim"]

_LAND = {"ValidTerrains": "all", "Swim": 0, "HerbiV": True, "CarniV": False, "Flying": False, "Hunter": False,
         "Targets": [], "Rolle": "Pflanzenfresser"}


def _art(**werte):
    return {**_LAND, **werte}


# ---------------------------------------------------------------- Pflanzenfresser
SCHNECKEBASESTATS = _art(
    Revier=130, Speed=2.5, Eatspeed=0.05, Hungerres=2, Hungerpersec=0.009, Fitness=1.026, Decinterval=2, Startpop=15, Splitpop=50,
    Size=1, OptimalTemp=22, Temprange=20, Evasion=-4, Precision=-5, Power=0, Int=0)

# Harter Panzer: Singvoegel und Froesche beissen oefter daneben. Noch zaeher (Evasion 2) verhungern die Singvoegel
KAEFERBASESTATS = _art(
    Revier=110, Speed=4, Eatspeed=0.05, Hungerres=2, Hungerpersec=0.014, Fitness=1.03, Decinterval=3, Startpop=20, Splitpop=40,
    Size=0.6, OptimalTemp=22, Temprange=28, Evasion=0, Precision=-2, Power=0, Int=0)

MAUSBASESTATS = _art(
    Revier=36, Graben=True, Speed=12, Eatspeed=0.5, Hungerres=1.2, Hungerpersec=0.04, Fitness=1.02, Decinterval=3, Startpop=6,
    Splitpop=16, Size=3, OptimalTemp=20, Temprange=20, Evasion=0, Precision=0, Power=1, Int=2)

KANINCHENBASESTATS = _art(
    Revier=34, Graben=True, Speed=15, Eatspeed=0.3, Hungerres=1.2, Hungerpersec=0.045, Fitness=1.018, Decinterval=3, Startpop=6,
    Splitpop=14, Size=5, OptimalTemp=20, Temprange=20, Evasion=1, Precision=-2, Power=0, Int=2)

ZIEGEBASESTATS = _art(
    Revier=25, Speed=20, Eatspeed=0.3, Hungerres=2., Hungerpersec=0.07, Fitness=1.011, Decinterval=3, Startpop=4, Splitpop=10,
    Size=9, OptimalTemp=11, Temprange=16, Evasion=1, Precision=-2, Power=1, Int=3)

DOKTORFISCHBASESTATS = _art(
    Revier=60, Speed=6, Eatspeed=0.15, Hungerres=3, Hungerpersec=0.035, Fitness=1.019, Decinterval=4, Startpop=10, Splitpop=36,
    Size=1.5, OptimalTemp=15, Temprange=20, Evasion=0, Precision=-2, Power=0, Int=1,
    ValidTerrains=[OCEAN, COASTWATER], Swim=3)

# ---------------------------------------------------------------- Jaeger
SINGVOGELBASESTATS = _art(
    Revier=17, Speed=5, SpeedFLY=25, Eatspeed=0.5, Hungerres=1.3, Hungerpersec=0.035, HungerpersecFLY=0.05, Fitness=1.010,
    Decinterval=4, Startpop=7, Splitpop=20, Size=4, Targets=["Schnecke", "Käfer", "Biene"], Sicht=4,
    OptimalTemp=22, Temprange=18, Evasion=1, Precision=2, Power=2, Int=2, CarniV=True, Flying=True, Rolle="Jäger")

FROSCHBASESTATS = _art(
    Revier=40, Nachtaktiv=True, Speed=6, SpeedHUNT=11, Eatspeed=0.4, Hungerres=1.8, Hungerpersec=0.007, Fitness=1.016, Decinterval=3,
    Startpop=8, Splitpop=26, Size=1.5, Targets=["Käfer", "Schnecke", "Biene"], Sicht=4, OptimalTemp=20, Temprange=17,
    Evasion=0, Precision=1, Power=1, Int=2, Swim=2, HerbiV=False, CarniV=True, Hunter=True, Rolle="Jäger",
    ValidTerrains=[RIVER, RIVERBANK, COASTWATER, COASTGRASS, BEACH, GREENFIELD, FOREST, FOREST1, DIRT, HILLS, WETLAND])

FUCHSBASESTATS = _art(
    Revier=12, Nachtaktiv=True, Speed=15, SpeedHUNT=36, Eatspeed=2, Hungerres=1.8, Hungerpersec=0.02, Fitness=1.008, Decinterval=3,
    Startpop=3, Splitpop=12, Size=10, Targets=["Maus", "Kaninchen", "Frosch"], Sicht=7, OptimalTemp=14, Temprange=23,
    Evasion=1, Precision=2, Power=5, Int=2, HerbiV=False, CarniV=True, Hunter=True, Rolle="Jäger")

AALBASESTATS = _art(
    Revier=14, Nachtaktiv=True, Speed=8, SpeedHUNT=16, Eatspeed=0.8, Hungerres=2.4, Hungerpersec=0.008, Fitness=1.013, Decinterval=3,
    Startpop=5, Splitpop=14, Size=4, Targets=["Krabbe", "Doktorfisch", "Frosch"], Sicht=8, OptimalTemp=13, Temprange=20,
    Evasion=1, Precision=1, Power=3, Int=1, Swim=2, HerbiV=False, CarniV=True, Hunter=True, Rolle="Jäger",
    ValidTerrains=[RIVER, COASTWATER])

# ---------------------------------------------------------------- Spitzenraeuber
FALKEBASESTATS = _art(
    Revier=4, Speed=5, SpeedFLY=30, Eatspeed=1, Hungerres=1.5, Hungerpersec=0.024, HungerpersecFLY=0.036, Fitness=1.008,
    Decinterval=3, Startpop=4, Splitpop=12, Size=8, Targets=["Maus", "Kaninchen", "Singvogel", "Frosch"], Sicht=9,
    OptimalTemp=14, Temprange=22, Evasion=2, Precision=3, Power=5, Int=2, HerbiV=False, CarniV=True, Flying=True,
    Rolle="Spitzenräuber")

WOLFBASESTATS = _art(
    Revier=3, Nachtaktiv=True, Speed=14, SpeedHUNT=32, Eatspeed=2, Hungerres=2.0, Hungerpersec=0.026, Fitness=1.007, Decinterval=3,
    Startpop=3, Splitpop=10, Size=12, Targets=["Ziege", "Kaninchen", "Biber", "Fuchs"], Sicht=10, OptimalTemp=9,
    Temprange=21, Evasion=1, Precision=3, Power=7, Int=3, HerbiV=False, CarniV=True, Hunter=True, Rolle="Spitzenräuber")

HAIBASESTATS = _art(
    Revier=7, Speed=10, SpeedHUNT=24, Eatspeed=2, Hungerres=2.2, Hungerpersec=0.016, Fitness=1.007, Decinterval=3, Startpop=3,
    Splitpop=9, Size=12, Targets=["Doktorfisch", "Krabbe", "Frosch", "Aal"], Sicht=8, OptimalTemp=12, Temprange=20,
    Evasion=1, Precision=2, Power=6, Int=2, Swim=3, HerbiV=False, CarniV=True, Hunter=True, Rolle="Spitzenräuber",
    ValidTerrains=[OCEAN, COASTWATER])

# Allesfresser: Beeren und Gras, Fische aus dem Fluss, Honig; haelt im Winter Winterschlaf
BAERBASESTATS = _art(
    Revier=2, Winterschlaf=True, Speed=11, SpeedHUNT=25, Eatspeed=0.8, Hungerres=2.4, Hungerpersec=0.07, Fitness=1.006,
    Decinterval=4, Startpop=3, Splitpop=7, Size=18, Targets=["Aal", "Biene", "Ziege", "Biber", "Krabbe"], Sicht=5,
    OptimalTemp=14, Temprange=22, Evasion=0, Precision=1, Power=9, Int=3, Swim=1, CarniV=True, Hunter=True,
    Rolle="Spitzenräuber")

# ---------------------------------------------------------------- Aufraeumer: fressen Aas, bevor es Seuchen bringt
KRABBEBASESTATS = _art(
    Revier=60, Aasfresser=True, Speed=3, Eatspeed=0.12, Hungerres=2.5, Hungerpersec=0.024, Fitness=1.015, Decinterval=8, Startpop=10,
    Splitpop=34, Size=1.5, Targets=[], OptimalTemp=15, Temprange=20, Evasion=-1, Precision=-2, Power=0.5, Int=1, Swim=2,
    CarniV=True, Rolle="Aufräumer", ValidTerrains=[RIVER, RIVERBANK, COASTWATER, COASTGRASS, BEACH, WETLAND])

GEIERBASESTATS = _art(
    Revier=7, Aasfresser=True, Speed=4, SpeedFLY=26, Eatspeed=1.2, Hungerres=2.6, Hungerpersec=0.03, HungerpersecFLY=0.042,
    Fitness=1.008, Decinterval=5, Startpop=4, Splitpop=12, Size=7, Targets=[], Sicht=14, OptimalTemp=24, Temprange=24,
    Evasion=2, Precision=0, Power=3, Int=2, HerbiV=False, CarniV=True, Flying=True, Rolle="Aufräumer")

# ---------------------------------------------------------------- Ingenieure: veraendern den Lebensraum
# Bienen bestaeuben: rund um den Schwarm waechst alles schneller
BIENEBASESTATS = _art(
    Revier=42, Bestaeuber=True, Speed=6, SpeedFLY=12, Eatspeed=0.02, Hungerres=1.2, Hungerpersec=0.006, HungerpersecFLY=0.007,
    Fitness=1.013, Decinterval=2, Startpop=20, Splitpop=60, Size=0.3, OptimalTemp=23, Temprange=16, Evasion=1,
    Precision=0, Power=0, Int=1, Flying=True, Rolle="Ingenieur")

# Biber stauen Fluesse: am Ufer entstehen fruchtbare Feuchtgebiete
BIBERBASESTATS = _art(
    Revier=14, Dammbauer=True, Speed=9, Eatspeed=0.3, Hungerres=2, Hungerpersec=0.045, Fitness=1.009, Decinterval=4, Startpop=4,
    Splitpop=11, Size=7, OptimalTemp=13, Temprange=20, Evasion=0, Precision=0, Power=2, Int=3, Swim=1, Rolle="Ingenieur",
    ValidTerrains=[RIVER, RIVERBANK, FOREST, FOREST1, GREENFIELD, HILLS, DIRT, COASTGRASS, WETLAND])
