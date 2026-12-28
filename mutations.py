"""Mutationen des Mutationsbaums (skilltrees.py ordnet sie in Pfade und Stufen).

"Stats": Stat -> Aenderung; ohne Endung = Prozent (0.25 = +25 %), "FLAT" = fester Wert dazu.
"Faehigkeit": besondere Eigenschaft, die animals.py mit kann("...") abfragt.
Zum Vergleich: Tiere vermehren sich normal um 0,6 - 2,3 % pro Sekunde (Fitness 1.006 - 1.023).
Neben diesen Mutationen veraendern sich die Gene der Herden von selbst, siehe oekologie.py.
"""


def _mut(name, titel, effekt, beschreibung, stats, faehigkeit=None):
    m = {"Name": name, "Anzeige": titel.lower(), "Titel": titel, "Effekt": effekt, "Beschreibung": beschreibung, "Stats": stats}
    if faehigkeit:
        m["Faehigkeit"] = faehigkeit
    return m


# ---------------------------------------------------------------- Ueberleben
robust = _mut("robust", "Robust", "+0,4 % Vermehrung/s",
              "Die Herde wird widerstandsfähiger und vermehrt sich schneller. Bei langsamen Tieren wie Ziege oder Fuchs "
              "macht das fast die Hälfte des Wachstums aus.", {"FitnessFLAT": 0.004})
genuegsam = _mut("genuegsam", "Genügsam", "-20 % Hunger",
                 "Braucht ein Fünftel weniger Futter und hält Hunger länger aus. Hilft vor allem großen Fressern, "
                 "in kargem Gelände und im Winter.", {"Hungerpersec": -0.2, "HungerpersecFLY": -0.2, "Hungerres": 0.2})
kinderreich = _mut("kinderreich", "Kinderreich", "+0,8 % Vermehrung/s",
                   "Sehr viel mehr Nachwuchs. Aber Vorsicht: dichte Bestände fressen die Wiesen kahl und ziehen Seuchen an.",
                   {"FitnessFLAT": 0.008})
# ---------------------------------------------------------------- Flucht
flink = _mut("flink", "Flink", "+30 % Tempo",
             "Läuft, fliegt und jagt schneller. Findet schneller neues Futter und entkommt Räubern leichter.",
             {"Speed": 0.3, "SpeedFLY": 0.3, "SpeedHUNT": 0.3})
wendig = _mut("wendig", "Wendig", "+3,5 Ausweichen",
              "Weicht Angriffen viel öfter aus. Gut für Beutetiere wie Maus, Käfer oder Kaninchen.", {"EvasionFLAT": 3.5})
schlau = _mut("schlau", "Schlau", "+3 Intelligenz, +0,4 % Verm./s",
              "Flieht rechtzeitig vor Räubern, findet Futter, zieht rechtzeitig in besseres Klima und meidet tödliches "
              "Gelände. Beutetiere graben mehr Baue oder überhaupt erst welche (z.B. Ziegen). Kluge Jäger sehen weiter "
              "und greifen nur Beute an, die sie besiegen können.", {"IntFLAT": 3, "FitnessFLAT": 0.004})
# ---------------------------------------------------------------- Jagd
scharfsinnig = _mut("scharfsinnig", "Scharfe Sinne", "+3 Treffsicherheit",
                    "Trifft Beute viel öfter, die Beute kann schlechter ausweichen. Gut für Räuber.", {"PrecisionFLAT": 3})
stark = _mut("stark", "Stark", "+3 Kraft",
             "Gewinnt Kämpfe gegen schwächere Tiere. Ein starkes Beutetier kann sogar seinen Räuber besiegen.",
             {"PowerFLAT": 3})
gefraessig = _mut("gefraessig", "Ausdauernd", "+30 % Jagdtempo, mehr Ausdauer",
                  "Holt Beute viel schneller ein, frisst anderthalbmal so schnell und hält zwischen zwei Mahlzeiten "
                  "länger durch. Fliegende Tiere fliegen schneller.",
                  {"SpeedHUNT": 0.3, "SpeedFLY": 0.2, "Eatspeed": 0.5, "Hungerres": 0.3})
# ---------------------------------------------------------------- Evolution
wandelbar = _mut("wandelbar", "Wandelbar", "Gene ändern sich doppelt so schnell",
                 "Die Herde passt sich doppelt so schnell an Klima, Futter und Räuber an. So entstehen viel eher neue "
                 "Unterarten wie Schneekaninchen oder Riesenkrabben.", {}, "wandelbar")
klimafest = _mut("klimafest", "Klimafest", "+45 % Temperaturbereich",
                 "Kommt mit Hitze und Kälte viel besser zurecht: übersteht Winter und Hitzewellen, kann in Wüste und "
                 "Bergland leben.", {"Temprange": 0.45})
amphibisch = _mut("amphibisch", "Amphibisch", "schwimmt durch Flüsse und Küste",
                  "Landtiere können durch Flüsse und Küstenwasser schwimmen und dort fressen. Überflutungen machen "
                  "ihnen nichts mehr aus.", {"SwimFLAT": 2, "FitnessFLAT": 0.002}, "amphibisch")
# ---------------------------------------------------------------- Gemeinschaft
abwehr = _mut("abwehr", "Abwehrkräfte", "-65 % Tod durch Seuchen",
              "Seuchen treffen die Herde kaum noch und stecken sie seltener an. Wichtig für große, dichte Bestände.",
              {}, "abwehr")
duenger = _mut("duenger", "Bodenpfleger", "verbessert den Boden",
               "Wo die Herde lebt, wird der Boden mit der Zeit fruchtbarer: es wächst bis zu doppelt so viel Futter. "
               "Davon haben alle etwas - auch die Nachbarn.", {}, "duenger")
symbiose = _mut("symbiose", "Symbiose", "+0,7 % Verm./s neben 2 eigenen Arten",
                "Lebt die Herde neben mindestens zwei anderen deiner Arten, hilft man sich gegenseitig und vermehrt sich "
                "schneller. Belohnt dichte, gemischte Lebensräume.", {}, "symbiose")

ALLE_MUTATIONEN = (robust, genuegsam, kinderreich, flink, wendig, schlau, scharfsinnig, stark, gefraessig,
                   wandelbar, klimafest, amphibisch, abwehr, duenger, symbiose)
MUTATION_NACH_NAME = {m["Name"]: m for m in ALLE_MUTATIONEN}


def anzeigeName(name):
    return MUTATION_NACH_NAME[name]["Anzeige"] if name in MUTATION_NACH_NAME else name
