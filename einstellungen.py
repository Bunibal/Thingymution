"""Einstellungen aus dem Optionsmenue, gespeichert in einstellungen.json (bleiben beim naechsten Start erhalten)."""
import json
import os

DATEI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "einstellungen.json")

STANDARD = {
    "musik": 50,          # Lautstaerke in Prozent
    "effekte": 70,
    "natur": 50,          # Brandung, Wind und Voegel
    "tempo": 4,           # Spielzeit pro echter Zeit (siehe SPIELTEMPO)
    "mausrad_zoomt": False,
    "neuesSpiel": {},     # zuletzt gewaehlte Insel und Gegner
    "name": "Spieler",    # so heisst man im Mehrspieler
    "adresse": "",        # zuletzt eingetippte Adresse eines Gastgebers
    "gesehen": [],        # Hinweise fuer den Anfang, die schon gelesen sind (einfuehrung.py)
}
# Auswahlmoeglichkeiten fuer das Optionsmenue
WERTE = {
    "musik": list(range(0, 101, 10)),
    "effekte": list(range(0, 101, 10)),
    "natur": list(range(0, 101, 10)),
    "tempo": [1, 2, 3, 4, 6, 8],
    "mausrad_zoomt": [False, True],
}

werte = dict(STANDARD, neuesSpiel={}, gesehen=[])
try:
    with open(DATEI) as f:
        werte.update({k: v for k, v in json.load(f).items() if k in STANDARD})
except (OSError, ValueError):
    pass


def speichern():
    try:
        with open(DATEI, "w") as f:
            json.dump(werte, f, indent=2)
    except OSError:
        pass


def weiter(name, richtung):
    """Naechster (richtung=1) oder vorheriger (-1) Wert aus WERTE."""
    liste = WERTE[name]
    i = liste.index(werte[name]) if werte[name] in liste else 0
    werte[name] = liste[max(0, min(len(liste) - 1, i + richtung))]
    speichern()
