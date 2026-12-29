# Spielmodifier
FPSGAME = 30  # Spielzeit-Einheit: so viele Frames sind eine Spielsekunde (Tiere, Hunger, Wachstum rechnen damit)
SPIELTEMPO = 4  # Spielzeit laeuft so viel schneller als echte Zeit (4: 90 Spielsekunden = 22,5 echte Sekunden)
BILDRATE = 60  # gezeichnete Bilder pro echter Sekunde; pro Bild werden FPSGAME * SPIELTEMPO / BILDRATE Schritte gerechnet
BIGSTEPEVERY = 3
CFPSGAME = FPSGAME / BIGSTEPEVERY
SEKUNDENZUG = 90  # Spielsekunden pro Zug = 2700 Spielschritte (bei SPIELTEMPO 4: 22,5 echte Sekunden)
GAMELENGTH = 1350  # Spielsekunden pro Partie (15 Zuege, bei SPIELTEMPO 4 etwa 5,6 echte Minuten)
SEKUNDENPUNKTE = 15
SKILLPUNKTESTART = 1  # Mutationspunkte am Anfang
SKILLPUNKTEPROZUG = 1  # ... und zu Beginn jedes Zuges dazu (Kosten pro Stufe: skilltrees.KOSTEN)

HANDKARTEN = 6
STONEGEWICHTUNG = 4
STEINEANZAHL = 5
ANZAHLKARTENSPIELEN = 3

# menu
FPSMENU = 60
# Steuerung: False = Mausrad / zwei Finger verschieben die Karte (zoomen mit Cmd/Strg + Rad, + und -),
#            True  = Mausrad zoomt (verschieben dann mit Ziehen oder Pfeiltasten)
MAUSRAD_ZOOMT = False
KARTENSCHIEBEN = 16  # Pixel pro Bild beim Verschieben mit den Pfeiltasten

# Modellfaktoren
TODFAKTOR = 0.005
SATT_PFLANZEN = 1.7        # Nachwuchs haengt vom Futter ab: ab halb leerem Magen werden es weniger Junge, hungernd keine
SATT_FLEISCH = 1.5         # reine Fleischfresser: satt mehr, schon mit wenig Hunger deutlich weniger; Allesfresser und Aasfresser genau nach Saettigung
JAEGER_HUNGER = 2.3        # sie brauchen viel Beute, darum gibt es immer weniger Raeuber als Beutetiere
JAEGER_TOD = 2.0           # und verhungern schneller, wenn sie fehlt
TEMPANPASSKOEFF = 0.01  # Wie stark Temperaturanpassung sich auf die Fitness auswirkt
ANGRIFFHUNGER = 0.1
ANGRIFFSRADIUS = 14  # Pixel: so nah muss ein Raeuber an seinem Ziel sein, um anzugreifen
PFLANZENREGENERATION = 0.085  # Wachstumsrate pro Sekunde (logistisch: abgefressene Felder erholen sich nur langsam)
PFLANZENSAMEN = 0.0012  # so viel waechst auch auf kahlem Boden nach (Anteil des Maximums pro Sekunde)
PFLANZENTAKT = 10  # nur jeden so vielten Schritt rechnen
MAXPFLANZEN = 2
STARTHUNGER = 0.7
ANPASSUNGSEKUNDEN = 30
ANPASSUNGSCHANCE = 3
ERTRINKEN = 0.05  # Anteil einer Herde, der ertrinkt, wenn sie unaufmerksam in Wasser/verbotenes Gelaende laeuft

# Kartenarten
MUTATIONEN = 0
UMWELT = 1
LANDTIERE = 3
WASSERTIERE = 4
FLIEGER = 2


# Umwelkartenstats
DEADDUDESMETEOR = 5
HEATWAVEAMOUNT = 20
HEATWAVEDURATION = 60
COOLWAVEAMOUNT = 20
COOLWAVEDURATION = 60
REGENDAUER = 60       # Regenzeit: Pflanzen wachsen REGENWUCHS-mal so schnell
REGENWUCHS = 2.2
DUERREWUCHS = 0.35     # Ereignis Duerre: so viel langsamer waechst alles
SCHUTZDAUER = 180     # Schutzgebiet: so lange wird darin nicht gejagt

# Konstanten für Kommunikation
# Client to server
SPAWNTIER = 0
EVOLUTION = 1
DOEVENT = 2
MOUSETILE = 3
ADVANCE = 4
INFOANIMALS = 5
UNLOCK = 6
GENFLUSS = 7
KILLSERVER = 322
#Server to client
NOTURN = 100
TURN = 101
GAMEOVER = 102

# Jahreszeiten: je SAISONRUNDEN Runden; (Name, Temperatur-Versatz in Grad, Pflanzenwachstum)
JAHRESZEITEN = [("Frühling", 0, 1.3), ("Sommer", 8, 1.0), ("Herbst", -3, 0.8), ("Winter", -12, 0.35)]
SAISONRUNDEN = 2
# Tag und Nacht: jede Runde ist ein Tag, das letzte NACHTANTEIL davon ist Nacht
NACHTANTEIL = 0.4
NACHT_PRAEZISION = 1.5  # nachtaktive Jaeger treffen nachts besser ...
NACHT_TEMPO = 1.3       # ... und jagen schneller
WILDHERDEN_PRO_FELD = 0.011  # wilde Herden beim Start: 40 auf der kleinen Insel, auf grossen hoechstens WILDHERDEN_MAX
WILDHERDEN_MAX = 90
AUFTRAGBONUS = 0.12  # Geheimauftrag in allen AUFTRAGRUNDEN letzten Runden erfuellt: +12 % der eigenen Punkte, sonst anteilig
AUFTRAGRUNDEN = 8
# Intelligenz: wer einen Raeuber bemerkt, sprintet kurz davon und weicht eine Weile besser aus
FLUCHTTEMPO = 1.6
FLUCHTSEKUNDEN = 2
WACHSAM_SEKUNDEN = 3
WACHSAM_AUSWEICHEN = 1.5
# Baue: kluge Beutetiere graben Baue und verstecken sich darin vor Raeubern
BAU_SEKUNDEN = 12         # so lange muss eine Herde in der Gegend (6 Felder) bleiben, bis der Bau fertig ist
BAU_LEBENSDAUER = 180     # Sekunden, bis ein Bau verfaellt
BAU_RADIUS = 6            # Felder: so weit laeuft eine fliehende Herde zu ihrem Bau
VERSTECK_SEKUNDEN = 4     # so lange bleibt sie mindestens drin (verlaengert, solange Gefahr da ist)
VERSTECK_MAX = 10         # hoechstens so lange am Stueck, dann muss sie wieder raus zum Fressen
GRABEN_INT = 4            # ab dieser Intelligenz graben auch Arten, die das nicht von Natur aus tun
# Hoechstzahl Baue pro Spieler und Art: ein Bau je BAU_TIERE Tiere dieser Art, kluge Tiere brauchen weniger
# (Anzahl Tiere * (1 + Intelligenz / 4) / BAU_TIERE, mindestens 1)
BAU_TIERE = 20
# Wanderung: Herden, denen es zu heiss, zu kalt oder zu karg wird, ziehen weiter
WANDER_SEKUNDEN = 7       # so lange laeuft eine Herde zu ihrem neuen Ziel
WANDER_WEITE = 7          # Felder: so weit schaut sie sich um
FAEHRTE_WEITE = 26        # Felder: so weit riechen hungrige Jaeger ihre Beute
VERSTECKBONUS = 6.0        # je kleiner eine Herde, desto schwerer ist sie zu entdecken
# Was eine Art auf der ganzen Insel vertraegt: dieser Anteil aller Reviere. Darueber wachsen Parasiten und Gedraenge mit
INSEL_ANTEIL = 0.037
KRAFT_MAX = 3             # so viele Eingriffe (eingriffe.py) lassen sich aufsparen
REVIERKAMPF = 0.012       # so viel weniger Nachwuchs pro Sekunde, wenn das Revier doppelt so voll ist, wie es sein sollte
# Unterstuetzung durch Mutationen
PAARUNG_CHANCE = 0.05     # pro Sekunde: eine Mutation springt auf eine Artgenossen-Herde in der Naehe ueber
PAARUNG_RADIUS = 48       # Pixel
WACHT_RADIUS = 72         # Pixel: so weit reicht das Licht der Leuchtwaechter
RUDEL_RADIUS = 80         # Pixel
MUTATION_PUNKTE = 0.2     # jede Mutation macht ein Tier um so viel wertvoller ...
SPEZIAL_PUNKTE = 0.5     # ... eine Spezialform noch einmal um so viel
RIESEN_PUNKTE = 0.9       # statt SPEZIAL_PUNKTE bei Riesenwuchs
GIFT_WIRKUNG = 0.6        # Anteil der gerissenen Beute, den der Raeuber selbst an Tieren verliert
# Seltene Arten: die letzten Tiere finden Nischen, brauchen wenig und werden seltener entdeckt
SELTEN_NACHWUCHS = 0.015
SELTEN_HUNGER = 0.6
SELTEN_AUSWEICHEN = 2.5
SELTEN_VERSTECKT = 2.0
HERDEN_VIELE = 350        # ab so vielen Herden bilden sich groessere Herden statt immer neuer kleiner
SYMBIOSE_BONUS = 0.010    # Vermehrung pro Sekunde neben zwei anderen eigenen Arten
# Biber und Bienen
DAMM_SEKUNDEN = 14        # so lange baut eine Biberherde an einem Damm
DAMM_ABSTAND = 3          # Felder: so weit vom Wasser reicht ein Feuchtgebiet hoechstens
DAMM_ANTEIL = 0.02        # hoechstens so viel der Karte wird Feuchtgebiet
DAMM_DAUER = 100          # so lange haelt ein Feuchtgebiet ohne Biber
BESTAEUBEN = 1.9          # Pflanzenwachstum rund um einen Bienenschwarm
