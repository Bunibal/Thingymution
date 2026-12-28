from terrainstats import *
STATS = ["Speed", "Eatspeed", "Hungerres", "Hungerpersec", "Fitness", "Decinterval", "Splitpop", "Size", "OptimalTemp",
         "Temprange", "Evasion", "Precision", "Int", "Power"]

# statsslug
SCHNECKEBASESTATS = {"Speed": 2.5, "Eatspeed": 0.05,  # Essen pro Tier und Sekunde
                     "Hungerres": 2, "Hungerpersec": 0.009, "Fitness": 1.018,
                     # ~ Chance eines Tiers sich zu teilen pro Sekunde
                     "Decinterval": 2, "Startpop": 15, "Splitpop": 50, "Size": 1, "Targets": [], "OptimalTemp": 25,
                     "Temprange": 20, "Evasion": -4, "Precision": -5, "Power": 0, "Int": 0, "ValidTerrains": "all",
                     "Swim": 0, "HerbiV": True, "CarniV": False, "Flying": False, "Hunter": False}
# SCHNECKEV = 2.5
# SCHNECKEESSEN = 0.05  # Essen pro Tier und Sekunde
# SCHNECKEHUNGERRES = 2
# HUNGERSCHNECKE = 0.009
# FITNESS_SCHNECKE = 1.018  # ~ Chance eines Tiers sich zu teilen pro Sekunde
# SCHNECKEDECINTERVAL = 2
# TEILPOPGROESSESCHNECKE = 50
# SCHNECKEGROESSE = 1
# ANGRIFFSLISTESCHNECKE = []
# SCHNECKETEMP, SCHNECKETEMPRANGE = 25, 20
# SCHNECKEEVASION = -4
# SCHNECKEPREC = -5

# statskaefer
KAEFERBASESTATS = {"Speed": 4, "Eatspeed": 0.05,  # Essen pro Tier und Sekunde
                   "Hungerres": 1., "Hungerpersec": 0.018, "Fitness": 1.023,
                   # ~ Chance eines Tiers sich zu teilen pro Sekunde
                   "Decinterval": 3, "Startpop": 20, "Splitpop": 35, "Size": 0.6, "Targets": [],
                   "OptimalTemp": 20, "Temprange": 30, "Int": 0, "Evasion": -3, "Precision": -2,
                   "Power": 0, "ValidTerrains": "all", "Swim": 0, "HerbiV": True, "CarniV": False, "Flying": False,
                      "Hunter": False}
KAEFERV = 4
KAEFERESSEN = 0.05  # Essen pro Schnecke und Sekunde
KAEFERHUNGERRES = 1.0
HUNGERKAEFER = 0.018
FITNESS_KAEFER = 1.023  # ~ Chance einer Schnecke sich zu teilen pro Sekunde
KAEFERDECINTERVAL = 3
TEILPOPGROESSEKAEFER = 60
KAEFERGROESSE = 0.6
ANGRIFFSLISTEKAEFER = []
KAEFERTEMP, KAEFERTEMPRANGE = 20, 30
KAEFEREVASION = -3
KAEFERPREC = -2


# statskaefer
KAEFERV = 4
KAEFERESSEN = 0.02  # Essen pro Schnecke und Sekunde
KAEFERHUNGERRES = 1.0
HUNGERKAEFER = 0.006
FITNESS_KAEFER = 1.023  # ~ Chance einer Schnecke sich zu teilen pro Sekunde
KAEFERDECINTERVAL = 5
TEILPOPGROESSEKAEFER = 25
KAEFERGROESSE = 0.6
ANGRIFFSLISTEKAEFER = []
KAEFERTEMP, KAEFERTEMPRANGE = 20, 30
KAEFEREVASION = -3
KAEFERPREC = -2


# SINGVOGELstats

SINGVOGELVGEHEND = 5
SINGVOGELVFLIEGEND = 25
SINGVOGELESSEN = 0.2  # Essen pro Tier und Sekunde
SINGVOGELHUNGERRES = 1.2
HUNGERSINGVOGELGEHEND = 0.07
HUNGERSINGVOGELFLIEGEND = 0.10
FITNESS_SINGVOGEL = 1.013  # ~ Chance einer Schnecke sich zu teilen pro Sekunde
SINGVOGELDECINTERVAL = 4
TEILPOPGROESSESINGVOGEL = 15
SINGVOGELGROESSE = 5
ANGRIFFSLISTESINGVOGEL = ["Schnecke", "Käfer"]
SINGVOGELTEMP, SINGVOGELTEMPRANGE = 25, 15
SINGVOGELINTELLIGENZ = 2
SINGVOGELSTAERKE = 2
SINGVOGELEVASION = 1
SINGVOGELPREC = 2
SINGVOGELESSENGRENZE = 0.5

# statsmouse
MAUSBASESTATS = {"Graben": True, "Speed": 12, "Eatspeed": 0.5,  # Essen pro Tier und Sekunde
                 "Hungerres": 1.2, "Hungerpersec": 0.05, "Fitness": 1.012,
                 # ~ Chance eines Tiers sich zu teilen pro Sekunde
                 "Decinterval": 3, "Startpop": 5, "Splitpop": 12, "Size": 3, "Targets": ["Schnecke", "Käfer"],
                 "OptimalTemp": 20, "Temprange": 20, "Evasion": 0, "Precision": 0, "Int": 2, "Power": 1,
                 "ValidTerrains": "all", "Swim": 0, "HerbiV": True, "CarniV": False, "Flying": False,
                 "Hunter": False}
# MAUSV = 8
# MAUSESSEN = 0.5  # Essen pro Tier und Sekunde
# MAUSHUNGERRES = 1.2
# HUNGERMAUS = 0.09
# FITNESS_MAUS = 1.012  # ~ Chance einer Schnecke sich zu teilen pro Sekunde
# MAUSDECINTERVAL = 3
# TEILPOPGROESSEMAUS = 30
# MAUSGROESSE = 3
# ANGRIFFSLISTEMAUS = ["Schnecke", "Käfer"]
# MAUSTEMP, MAUSTEMPRANGE = 20, 20
# MAUSINTELLIGENZ = 2
# MAUSSTAERKE = 1
# MAUSEVASION = 0
# MAUSPREC = 0
# statskrabbe

KRABBEBASESTATS = {"Speed": 2, "Eatspeed": 0.15,  # Essen pro Tier und Sekunde
                   "Hungerres": 3, "Hungerpersec": 0.015, "Fitness": 1.016,
                   # ~ Chance eines Tiers sich zu teilen pro Sekunde
                   "Decinterval": 10, "Startpop": 10, "Splitpop": 40, "Size": 1.5, "Targets": ["Schnecke"],
                   "OptimalTemp": 10, "Temprange": 20, "Evasion": -2, "Precision": -2, "Int": 1, "Power": 0.5,
                   "ValidTerrains": [RIVER, RIVERBANK, COASTWATER, COASTGRASS, BEACH], "Swim": 2,
                   "HerbiV": True, "CarniV": True, "Flying": False,  "Hunter": False}

# Doktorfisch (hatte keine Stats -> Absturz beim Spawnen); lebt im Meer und frisst Pflanzen
DOKTORFISCHBASESTATS = {"Speed": 6, "Eatspeed": 0.15,
                        "Hungerres": 3, "Hungerpersec": 0.03, "Fitness": 1.016,
                        "Decinterval": 4, "Startpop": 10, "Splitpop": 40, "Size": 1.5, "Targets": [],
                        "OptimalTemp": 15, "Temprange": 20, "Evasion": 0, "Precision": -2, "Int": 1, "Power": 0,
                        "ValidTerrains": [OCEAN, COASTWATER], "Swim": 3,
                        "HerbiV": True, "CarniV": False, "Flying": False, "Hunter": False}

# KRABBEV = 2
# KRABBEESSEN = 0.15  # Essen pro Tier und Sekunde
# KRABBEHUNGERRES = 3
# HUNGERKRABBE = 0.0045
# FITNESS_KRABBE = 1.016  # ~ Chance einer Schnecke sich zu teilen pro Sekunde
# KRABBEDECINTERVAL = 10
# TEILPOPGROESSEKRABBE = 40
# KRABBEGROESSE = 1.5
# ANGRIFFSLISTEKRABBE = ["Schnecke"]
# KRABBETEMP, KRABBETEMPRANGE = 10, 20
# KRABBEINTELLIGENZ = 1
# KRABBEEVASION = -2
# KRABBEPREC = -2
# Falkestats
FALKEBASESTATS = {"Speed": 5, "SpeedFLY": 30, "Eatspeed": 1,  # Essen pro Tier und Sekunde
                  "Hungerres": 0.7, "Hungerpersec": 0.03, "HungerpersecFLY": 0.05, "Fitness": 1.01,
                  # ~ Chance eines Tiers sich zu teilen pro Sekunde
                  "Decinterval": 3, "Startpop": 5, "Splitpop": 15, "Size": 10,
                  "Targets": ["Maus", "Käfer", "Singvogel", "Frosch"], "Sicht": 8,
                  "OptimalTemp": 15, "Temprange": 20, "Int": 2, "Evasion": 2, "Precision": 3,
                  "Power": 5, "ValidTerrains": "all", "Swim": 0, "HerbiV": False, "CarniV": True, "Flying":True,
                  "Hunter": False}
FALKEVGEHEND = 5
FALKEVFLIEGEND = 30
FALKEESSEN = 1  # Essen pro Tier und Sekunde
FALKEHUNGERRES = 1.5
HUNGERFALKEGEHEND = 0.05
HUNGERFALKEFLIEGEND = 0.09
FITNESS_FALKE = 1.007  # ~ Chance einer Schnecke sich zu teilen pro Sekunde
FALKEDECINTERVAL = 3
TEILPOPGROESSEFALKE = 10
FALKEGROESSE = 4
ANGRIFFSLISTEFALKE = ["Maus", "Käfer", "Singvogel"]
FALKETEMP, FALKETEMPRANGE = 15, 20
FALKEINTELLIGENZ = 2
FALKESTAERKE = 5
FALKEEVASION = 2
FALKEPREC = 3
# SINGVOGELstats
SINGVOGELBASESTATS = {"Speed": 5, "SpeedFLY": 25, "Eatspeed": 0.5,  # Essen pro Tier und Sekunde
                      "Hungerres": 1.2, "Hungerpersec": 0.04, "HungerpersecFLY": 0.06, "Fitness": 1.010,
                      # ~ Chance eines Tiers sich zu teilen pro Sekunde
                      "Decinterval": 4, "Startpop": 7, "Splitpop": 20, "Size": 5, "Targets": ["Schnecke", "Käfer"], "Sicht": 3,
                      "OptimalTemp": 25, "Temprange": 15, "Int": 2, "Evasion": 1, "Precision": 2,
                      "Power": 2, "ValidTerrains": "all", "Swim": 0, "HerbiV": True, "CarniV": True, "Flying": True,
                      "Hunter": False}
SINGVOGELVGEHEND = 5
SINGVOGELVFLIEGEND = 25
SINGVOGELESSEN = 0.5  # Essen pro Tier und Sekunde
SINGVOGELHUNGERRES = 1.2
HUNGERSINGVOGELGEHEND = 0.04
HUNGERSINGVOGELFLIEGEND = 0.06
FITNESS_SINGVOGEL = 1.013  # ~ Chance einer Schnecke sich zu teilen pro Sekunde
SINGVOGELDECINTERVAL = 4
TEILPOPGROESSESINGVOGEL = 20
SINGVOGELGROESSE = 5
ANGRIFFSLISTESINGVOGEL = ["Schnecke", "Käfer"]
SINGVOGELTEMP, SINGVOGELTEMPRANGE = 25, 15
SINGVOGELINTELLIGENZ = 2
SINGVOGELSTAERKE = 2
SINGVOGELEVASION = 1
SINGVOGELPREC = 2

# statsdoktorfisch
DOKTORFISCHV = 5
DOKTORFISCHESSEN = 0.1  # Essen pro Schnecke und Sekunde
DOKTORFISCHHUNGERRES = 1.5
HUNGERDOKTORFISCH = 0.006
FITNESS_DOKTORFISCH = 1.018  # ~ Chance einer Schnecke sich zu teilen pro Sekunde
DOKTORFISCHDECINTERVAL = 5
TEILPOPGROESSEDOKTORFISCH = 60
DOKTORFISCHGROESSE = 1
ANGRIFFSLISTEDOKTORFISCH = []
DOKTORFISCHTEMP, DOKTORFISCHTEMPRANGE = 7, 20
DOKTORFISCHINTELLIGENZ = 1
DOKTORFISCHEVASION = -1
DOKTORFISCHPREC = -3

# statsFUCHS
FUCHSBASESTATS = {"Nachtaktiv": True, "Speed": 15, "SpeedHUNT": 40, "Eatspeed": 2,  # Essen pro Tier und Sekunde
                  "Hungerres": 1.4, "Hungerpersec": 0.04, "Fitness": 1.007,
                  # ~ Chance eines Tiers sich zu teilen pro Sekunde
                  "Decinterval": 3, "Startpop": 3, "Splitpop": 15, "Size": 10, "Targets": ["Maus", "Kaninchen", "Frosch"], "Sicht": 5,
                  "OptimalTemp": 15, "Temprange": 23, "Int": 2, "Evasion": 1, "Precision": 2,
                  "ValidTerrains": "all", "Power": 5, "Swim": 0, "HerbiV": False, "CarniV": True, "Flying": False,
                      "Hunter": True}
FUCHSV = 15
FUCHSVHUNT = 40
FUCHSESSEN = 2  # Essen pro Tier und Sekunde
FUCHSHUNGERRES = 3
HUNGERFUCHS = 0.1
FITNESS_FUCHS = 1.004  # ~ Chance eines Tiers sich zu teilen pro Sekunde
FUCHSDECINTERVAL = 3
TEILPOPGROESSEFUCHS = 4
FUCHSGROESSE = 10
ANGRIFFSLISTEFUCHS = ["Maus", "Kaninchen"]
FUCHSTEMP, FUCHSTEMPRANGE = 15, 23
FUCHSINTELLIGENZ = 2
FUCHSEVASION = 1
FUCHSPREC = 2

# statskaninchen
KANINCHENBASESTATS = {"Graben": True, "Speed": 15, "Eatspeed": 0.3,  # Essen pro Tier und Sekunde
                      "Hungerres": 1.0, "Hungerpersec": 0.045, "Fitness": 1.011,
                      # ~ Chance eines Tiers sich zu teilen pro Sekunde
                      "Decinterval": 3, "Startpop": 5, "Splitpop": 12, "Size": 5, "Targets": [],
                      "OptimalTemp": 20, "Temprange": 20, "Int": 2, "Evasion": 1, "Precision": -2,
                      "Power": 0, "ValidTerrains": "all", "Swim": 0, "HerbiV": True, "CarniV": False, "Flying": False,
                      "Hunter": False}
KANINCHENV = 15
KANINCHENESSEN = 0.3  # Essen pro Schnecke und Sekunde
KANINCHENHUNGERRES = 1.7
HUNGERKANINCHEN = 0.1
FITNESS_KANINCHEN = 1.011  # Chance sich zu teilen pro Sekunde
KANINCHENDECINTERVAL = 3
TEILPOPGROESSEKANINCHEN = 8
KANINCHENGROESSE = 5
ANGRIFFSLISTEKANINCHEN = []
KANINCHENTEMP, KANINCHENTEMPRANGE = 20, 20
KANINCHENINTELLIGENZ = 2
KANINCHENEVASION = 1
KANINCHENPREC = -2

# statsziege
ZIEGEBASESTATS = {"Speed": 20, "Eatspeed": 0.3,  # Essen pro Tier und Sekunde
                  "Hungerres": 2., "Hungerpersec": 0.08, "Fitness": 1.006,
                  # ~ Chance eines Tiers sich zu teilen pro Sekunde
                  "Decinterval": 3, "Startpop": 4, "Splitpop": 10, "Size": 5, "Targets": [],
                  "OptimalTemp": 12, "Temprange": 15, "Int": 3, "Evasion": 1, "Precision": -2,
                  "Power": 0, "ValidTerrains": "all", "Swim": 0, "HerbiV": True, "CarniV": False, "Flying": False,
                      "Hunter": False}
ZIEGEV = 20
ZIEGEESSEN = 0.3  # Essen pro Tier und Sekunde
ZIEGEHUNGERRES = 2
HUNGERZIEGE = 0.15
FITNESS_ZIEGE = 1.006  # ~ Chance eines Tiers sich zu teilen pro Sekunde
ZIEGEDECINTERVAL = 3
TEILPOPGROESSEZIEGE = 10
ZIEGEGROESSE = 5
ANGRIFFSLISTEZIEGE = []
ZIEGETEMP, ZIEGETEMPRANGE = 0, 10
ZIEGEINTELLIGENZ = 3
ZIEGEEVASION = 1


# Hai: Raeuber im Meer, jagt Fische, Krabben und Froesche (nur im tiefen und flachen Meer)
HAIBASESTATS = {"Speed": 10, "SpeedHUNT": 24, "Eatspeed": 2,
                "Hungerres": 1.4, "Hungerpersec": 0.03, "Fitness": 1.008,
                "Decinterval": 3, "Startpop": 2, "Splitpop": 10, "Size": 12,
                "Targets": ["Doktorfisch", "Krabbe", "Frosch"], "Sicht": 6,
                "OptimalTemp": 12, "Temprange": 20, "Int": 2, "Evasion": 1, "Precision": 2, "Power": 6,
                "ValidTerrains": [OCEAN, COASTWATER], "Swim": 3,
                "HerbiV": False, "CarniV": True, "Flying": False, "Hunter": True}

# Frosch: Amphibie an Ufern, Wiesen und Waeldern, schwimmt in Fluessen und Kuestenwasser, frisst Kaefer und Schnecken
FROSCHBASESTATS = {"Nachtaktiv": True, "Speed": 6, "Eatspeed": 0.4,
                   "Hungerres": 1.5, "Hungerpersec": 0.02, "Fitness": 1.014,
                   "Decinterval": 3, "Startpop": 6, "Splitpop": 30, "Size": 1,
                   "Targets": ["Käfer", "Schnecke"], "Sicht": 3,
                   "OptimalTemp": 20, "Temprange": 15, "Int": 2, "Evasion": 1, "Precision": 1, "Power": 1,
                   "ValidTerrains": [RIVER, RIVERBANK, COASTWATER, COASTGRASS, BEACH, GREENFIELD, FOREST, FOREST1, DIRT, HILLS],
                   "Swim": 2, "HerbiV": False, "CarniV": True, "Flying": False, "Hunter": False}

# Wolf: Rudeljaeger an Land, jagt Ziegen und Kaninchen (die einzigen Feinde der Ziege)
WOLFBASESTATS = {"Nachtaktiv": True, "Speed": 14, "SpeedHUNT": 30, "Eatspeed": 2,
                 "Hungerres": 2.0, "Hungerpersec": 0.022, "Fitness": 1.008,
                 "Decinterval": 3, "Startpop": 3, "Splitpop": 10, "Size": 12,
                 "Targets": ["Ziege", "Kaninchen"], "Sicht": 10,
                 "OptimalTemp": 10, "Temprange": 20, "Int": 3, "Evasion": 1, "Precision": 3, "Power": 7,
                 "ValidTerrains": "all", "Swim": 0,
                 "HerbiV": False, "CarniV": True, "Flying": False, "Hunter": True}
