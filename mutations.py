"""Mutationen des Mutationsbaums (skilltrees.py ordnet sie in Pfade und Stufen).

"Stats": Stat -> Aenderung; ohne Endung = Prozent (0.25 = +25 %), "FLAT" = fester Wert dazu.
"Faehigkeit": besondere Eigenschaft, die animals.py mit kann("...") abfragt.
Zum Vergleich: Tiere vermehren sich normal um 0,6 - 2,3 % pro Sekunde (Fitness 1.006 - 1.023).
Neben diesen Mutationen veraendern sich die Gene der Herden von selbst, siehe oekologie.py.
"""


def _mut(name, titel, effekt, beschreibung, stats, faehigkeit=None):
    m = {"Name": name, "Anzeige": titel, "Titel": titel, "Effekt": effekt, "Beschreibung": beschreibung, "Stats": stats}
    if faehigkeit:
        m["Faehigkeit"] = faehigkeit
    return m


# ---------------------------------------------------------------- Ueberleben
robust = _mut("robust", "Robust", "lebt dichter, +0,4 % Verm./s",
              "Verträgt Gedränge: Ein volles Revier und eine volle Insel bremsen die Herde ein Drittel weniger, sie kann also "
              "größer werden als andere. Vermehrt sich außerdem schneller.", {"FitnessFLAT": 0.004}, "robust")
genuegsam = _mut("genuegsam", "Genügsam", "-20 % Hunger",
                 "Braucht ein Fünftel weniger Futter und hält Hunger länger aus. Hilft vor allem großen Fressern, "
                 "in kargem Gelände und im Winter.", {"Hungerpersec": -0.2, "HungerpersecFLY": -0.2, "Hungerres": 0.2})
kinderreich = _mut("kinderreich", "Kinderreich", "+1 % Vermehrung/s",
                   "Spezialform: Masse statt Klasse. Sehr viel mehr Nachwuchs, aber dichte Bestände fressen die Wiesen "
                   "kahl und ziehen Seuchen an.", {"FitnessFLAT": 0.010})
riese = _mut("riese", "Riesenwuchs", "+90 % Punkte pro Tier",
             "Spezialform: Klasse statt Masse. Jedes Tier zählt 90 % mehr, ist doppelt so groß und viel stärker, braucht "
             "aber mehr Futter und bekommt etwas weniger Nachwuchs.",
             {"Size": 0.8, "PowerFLAT": 2, "Hungerpersec": 0.2, "HungerpersecFLY": 0.2, "Eatspeed": 0.4,
              "FitnessFLAT": -0.001}, "riese")
# ---------------------------------------------------------------- Flucht
flink = _mut("flink", "Flink", "+30 % Tempo, +2 Ausweichen",
             "Läuft, fliegt und jagt schneller und weicht Angriffen öfter aus. Findet schneller neues Futter.",
             {"Speed": 0.3, "SpeedFLY": 0.3, "SpeedHUNT": 0.3, "EvasionFLAT": 2})
schlau = _mut("schlau", "Schlau", "+3 Intelligenz, +0,4 % Verm./s",
              "Flieht rechtzeitig vor Räubern, findet Futter, zieht rechtzeitig in besseres Klima und meidet tödliches "
              "Gelände. Beutetiere graben mehr Baue oder überhaupt erst welche (z.B. Ziegen). Kluge Jäger sehen weiter "
              "und greifen nur Beute an, die sie besiegen können.", {"IntFLAT": 3, "FitnessFLAT": 0.004})
fluegel = _mut("fluegel", "Flügel", "flattert über Wasser und davon",
               "Spezialform: der Herde wachsen Flügel. Landtiere überqueren Flüsse und Meer und besiedeln andere Inseln. "
               "Auf der Flucht hebt die Herde ab, dann erwischen sie nur noch Greifvögel.",
               {"EvasionFLAT": 2, "FitnessFLAT": 0.003}, "fluegel")
giftig = _mut("giftig", "Giftig", "Räuber sterben an ihrer Beute",
              "Spezialform: wer diese Tiere reißt, verliert selbst Tiere. Räuber lernen das schnell und lassen die Herde "
              "in Ruhe.", {"FitnessFLAT": 0.003}, "giftig")
# ---------------------------------------------------------------- Jagd
scharfsinnig = _mut("scharfsinnig", "Scharfe Sinne", "+3 Treffer, sieht 3 Felder weiter",
                    "Entdeckt Beute aus viel größerer Entfernung und trifft sie öfter. Für Räuber, deren Beute knapp oder "
                    "weit verstreut ist.", {"PrecisionFLAT": 3, "FitnessFLAT": 0.002}, "scharfsinnig")
stark = _mut("stark", "Stark", "+3 Kraft",
             "Gewinnt Kämpfe gegen schwächere Tiere. Ein starkes Beutetier kann sogar seinen Räuber besiegen.",
             {"PowerFLAT": 3, "FitnessFLAT": 0.002})
gefraessig = _mut("gefraessig", "Blitzjäger", "+40 % Jagdtempo, viel Ausdauer",
                  "Spezialform: holt Beute viel schneller ein, frisst anderthalbmal so schnell und hält zwischen zwei "
                  "Mahlzeiten viel länger durch. Ideal für Einzelgänger wie Fuchs, Falke oder Hai.",
                  {"SpeedHUNT": 0.4, "SpeedFLY": 0.3, "Eatspeed": 0.5, "Hungerres": 0.6, "FitnessFLAT": 0.003})
rudel = _mut("rudel", "Rudeljagd", "jagt gemeinsam und teilt die Beute",
             "Spezialform: jede eigene Herde derselben Art in der Nähe macht das Rudel stärker und treffsicherer (bis +4). "
             "Nach dem Riss werden alle satt. Das Rudel wagt sich auch an größere Beute.",
             {"FitnessFLAT": 0.003}, "rudel")
# ---------------------------------------------------------------- Evolution
wandelbar = _mut("wandelbar", "Wandelbar", "Gene ändern sich doppelt so schnell",
                 "Passt sich doppelt so schnell an Klima, Futter und Räuber an. Neue Unterarten entstehen viel früher.",
                 {"FitnessFLAT": 0.002}, "wandelbar")
klimafest = _mut("klimafest", "Klimafest", "+45 % Temperaturbereich",
                 "Kommt mit Hitze und Kälte viel besser zurecht: übersteht Winter und Hitzewellen, kann in Wüste und "
                 "Bergland leben.", {"Temprange": 0.45})
amphibisch = _mut("amphibisch", "Amphibisch", "schwimmt durch Flüsse und Küste",
                  "Spezialform: Landtiere schwimmen durch Flüsse und Küstenwasser und fressen dort. Überflutungen machen "
                  "ihnen nichts mehr aus.", {"SwimFLAT": 2, "FitnessFLAT": 0.006}, "amphibisch")
allesfresser = _mut("allesfresser", "Allesfresser", "frisst Pflanzen und Aas",
                    "Spezialform: Räuber grasen, wenn die Beute knapp wird, und Pflanzenfresser räumen Aas auf. So "
                    "übersteht die Herde fast jede Hungersnot.", {"Hungerres": 0.2, "FitnessFLAT": 0.003}, "allesfresser")
# ---------------------------------------------------------------- Gemeinschaft
abwehr = _mut("abwehr", "Abwehrkräfte", "-65 % Tod durch Seuchen",
              "Seuchen treffen die Herde kaum noch und stecken sie seltener an. Wichtig für große, dichte Bestände.",
              {"FitnessFLAT": 0.002}, "abwehr")
duenger = _mut("duenger", "Bodenpfleger", "verbessert den Boden",
               "Wo die Herde lebt, wird der Boden mit der Zeit fruchtbarer: es wächst bis zu doppelt so viel Futter. "
               "Davon haben alle etwas, auch die Nachbarn.", {}, "duenger")
symbiose = _mut("symbiose", "Symbiose", "+1 % Verm./s neben 2 eigenen Arten",
                "Spezialform: lebt die Herde neben mindestens zwei anderen deiner Arten, hilft man sich gegenseitig und "
                "vermehrt sich viel schneller. Belohnt dichte, gemischte Lebensräume.", {}, "symbiose")
leuchtend = _mut("leuchtend", "Leuchtwächter", "warnt alle eigenen Herden ringsum",
                 "Spezialform: die Herde leuchtet nachts und wacht über ihre Nachbarn. Alle eigenen Herden in der Nähe "
                 "weichen Räubern viel besser aus.", {"FitnessFLAT": 0.004}, "leuchtend")

ALLE_MUTATIONEN = (robust, genuegsam, kinderreich, riese, flink, schlau, fluegel, giftig, scharfsinnig, stark, gefraessig,
                   rudel, wandelbar, klimafest, amphibisch, allesfresser, abwehr, duenger, symbiose, leuchtend)
MUTATION_NACH_NAME = {m["Name"]: m for m in ALLE_MUTATIONEN}


def anzeigeName(name):
    return MUTATION_NACH_NAME[name]["Anzeige"] if name in MUTATION_NACH_NAME else name
