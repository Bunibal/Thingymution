"""Wege: In Runde 3 legt sich jeder Spieler auf einen von drei ausgelosten Wegen fest. Ein Weg macht einen Teil der Tiere bis zum
Ende mehr wert. Wer ihm folgt, muss trotzdem vielfaeltig bleiben, denn der Oekosystem-Index zaehlt weiter alle Arten."""
import random

# Name -> Tier im Bild, wer mehr zaehlt (kurz und als Satz), wie viel mehr, Bedingung(Grundwerte der Art, Spezialform der Herde)
WEGE = {
    "Reich der Meere": {"tier": "Hai", "wer": "Wassertiere", "plus": 0.6,
                        "text": "Alles, was schwimmt, zählt 60 % mehr.",
                        "gilt": lambda s, spezial: s["Swim"] > 0},
    "Reich der Lüfte": {"tier": "Falke", "wer": "Flieger", "plus": 0.6,
                        "text": "Alles, was fliegt, zählt 60 % mehr.",
                        "gilt": lambda s, spezial: bool(s.get("Flying"))},
    "Herrschaft der Jäger": {"tier": "Wolf", "wer": "Jäger", "plus": 0.35,
                             "text": "Jäger und Spitzenräuber zählen 35 % mehr.",
                             "gilt": lambda s, spezial: s["Rolle"] in ("Jäger", "Spitzenräuber")},
    "Großes Gewimmel": {"tier": "Käfer", "wer": "Pflanzenfresser", "plus": 0.5,
                        "text": "Pflanzenfresser zählen 50 % mehr.",
                        "gilt": lambda s, spezial: s["Rolle"] == "Pflanzenfresser"},
    "Schmiede des Lebens": {"tier": "Frosch", "wer": "Spezialformen", "plus": 0.5,
                            "text": "Herden mit einer Spezialform zählen 50 % mehr.",
                            "gilt": lambda s, spezial: spezial is not None},
}


def faktor(weg, stats, spezial=None):
    """So viel mehr zaehlt ein Tier auf diesem Weg (1 = gar nicht mehr)."""
    if weg is None:
        return 1.0
    return 1 + WEGE[weg]["plus"] * WEGE[weg]["gilt"](stats, spezial)


def wahl(game, spieler, wert):
    """Die Entscheidung mit drei Wegen, im Format von entscheidungen.py. wert(tier): Punkte einer Herde; danach waehlen die KIs."""
    eigene = [t for t in game.livingThings if t.alive and t.player == spieler]

    def gehen(name):
        def tun(akteur):
            game.wege[spieler] = name
            game.sendNotification("Weg", {"spieler": spieler, "weg": name})
        return tun

    angebot = []
    for name in random.sample(list(WEGE), 3):
        w = WEGE[name]
        nutzen = w["plus"] * sum(wert(t) for t in eigene if w["gilt"](t.basestats, t.spezial))
        angebot.append((name, w["text"], gehen(name), nutzen))
    return {"tier": WEGE[angebot[0][0]]["tier"], "titel": "Wähle deinen Weg", "wahl": angebot, "bilder": [WEGE[a[0]]["tier"] for a in angebot],
            "text": "Wofür soll dein Ökosystem berühmt werden? Der Weg gilt bis zum Ende der Partie."}
