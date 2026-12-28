# Mutationenstats
GETFASTBONUS = 0.2
FITNESSBOOSTBONUS = 0.2
EVASIONBOOSTBONUS = 1
PRECISIONBOOSTBONUS = 1
INTBOOSTBONUS = 1
INTBOOSTMULT = 1  # Das heisst mal 2

# Mutationen
getFast = {"Name": "getFast", "Anzeige": "schneller", "Stats": {"Speed": GETFASTBONUS}}
getFitness = {"Name": "getFitness", "Anzeige": "fitter", "Stats": {"Fitness": FITNESSBOOSTBONUS}}
getEvasion = {"Name": "getEvasion", "Anzeige": "weicht besser aus", "Stats": {"Evasion": EVASIONBOOSTBONUS}}
getPrecision = {"Name": "getPrecision", "Anzeige": "trifft besser", "Stats": {"Precision": PRECISIONBOOSTBONUS}}
getInt = {"Name": "getIntelligence", "Anzeige": "klüger", "Stats": {"IntFLAT": INTBOOSTBONUS, "Int": INTBOOSTMULT}}


# Mutationen des Mutationsbaums (skilltrees.py)
# "Stats": Stat -> Aenderung; ohne Endung = Prozent (0.25 = +25 %), "FLAT" = fester Wert dazu
# Zum Vergleich: Tiere vermehren sich normal um 0,6 - 2,3 % pro Sekunde (Fitness 1.006 - 1.023)
robust = {"Name": "robust", "Anzeige": "robust", "Titel": "Robust", "Effekt": "+0,4 % Vermehrung / s",
          "Beschreibung": "Die Herde wird widerstandsfähiger und vermehrt sich schneller. "
                          "Bei langsamen Tieren wie Ziege oder Fuchs verdoppelt das fast das Wachstum.",
          "Stats": {"FitnessFLAT": 0.004}}
genuegsam = {"Name": "genuegsam", "Anzeige": "genügsam", "Titel": "Genügsam", "Effekt": "-10 % Hunger",
             "Beschreibung": "Braucht 10 % weniger Futter und hält Hunger länger aus. "
                             "Hilft vor allem großen Fressern und in kargem Gelände.",
             "Stats": {"Hungerpersec": -0.1, "Hungerres": 0.1}}
kinderreich = {"Name": "kinderreich", "Anzeige": "kinderreich", "Titel": "Kinderreich", "Effekt": "+0,8 % Vermehrung / s",
               "Beschreibung": "Sehr viel mehr Nachwuchs. Zusammen mit Robust wächst die Herde "
                               "deutlich schneller als alle anderen ihrer Art.",
               "Stats": {"FitnessFLAT": 0.008}}
flink = {"Name": "flink", "Anzeige": "flink", "Titel": "Flink", "Effekt": "+30 % Tempo",
         "Beschreibung": "Läuft, fliegt und jagt schneller. Findet schneller neues Futter "
                         "und entkommt Räubern leichter.",
         "Stats": {"Speed": 0.3, "SpeedFLY": 0.3, "SpeedHUNT": 0.3}}
wendig = {"Name": "wendig", "Anzeige": "wendig", "Titel": "Wendig", "Effekt": "+3,5 Ausweichen",
          "Beschreibung": "Weicht Angriffen viel öfter aus. Gut für Beutetiere wie Maus, Käfer oder Kaninchen.",
          "Stats": {"EvasionFLAT": 3.5}}
schlau = {"Name": "schlau", "Anzeige": "schlau", "Titel": "Schlau", "Effekt": "+3 Intelligenz, +0,4 % Vermehrung / s",
          "Beschreibung": "Passt viel besser auf: flieht rechtzeitig vor Räubern, sucht gezielt das beste Futter in "
                          "der Nähe, dreht vor tödlichem Gelände um und bleibt im gewohnten Gelände. Beutetiere graben mehr Baue "
                          "(Kaninchen, Mäuse) oder überhaupt erst welche (z.B. Ziegen, Frösche). Kluge Jäger "
                          "sehen weiter und greifen nur Beute an, die sie besiegen können.",
          "Stats": {"IntFLAT": 3, "FitnessFLAT": 0.004}}
scharfsinnig = {"Name": "scharfsinnig", "Anzeige": "scharfsinnig", "Titel": "Scharfe Sinne", "Effekt": "+3 Treffsicherheit",
                "Beschreibung": "Trifft Beute viel öfter, die Beute kann schlechter ausweichen. Gut für Räuber.",
                "Stats": {"PrecisionFLAT": 3}}
stark = {"Name": "stark", "Anzeige": "stark", "Titel": "Stark", "Effekt": "+3 Kraft",
         "Beschreibung": "Gewinnt Kämpfe gegen schwächere Tiere. Ein starkes Beutetier kann sogar "
                         "seinen Räuber besiegen.",
         "Stats": {"PowerFLAT": 3}}
gefraessig = {"Name": "gefraessig", "Anzeige": "gefräßig", "Titel": "Gefräßig", "Effekt": "+30 % Jagdtempo, mehr Ausdauer",
              "Beschreibung": "Jagt mit Heißhunger: holt Beute viel schneller ein und frisst anderthalbmal so schnell. "
                              "Hält zwischen zwei Mahlzeiten länger durch. "
                              "Fliegende Tiere fliegen schneller.",
              "Stats": {"SpeedHUNT": 0.3, "SpeedFLY": 0.2, "Eatspeed": 0.5, "Hungerres": 0.3}}

# Name -> Anzeigename (die Tiere speichern nur den Namen)
ANZEIGENAMEN = {m["Name"]: m["Anzeige"] for m in (getFast, getFitness, getEvasion, getPrecision, getInt,
                                                   robust, genuegsam, kinderreich, flink, wendig, schlau,
                                                   scharfsinnig, stark, gefraessig)}


def anzeigeName(name):
    return ANZEIGENAMEN.get(name, name)
