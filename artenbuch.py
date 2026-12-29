"""Artenbuch: alle Unterarten, die in irgendeiner Partie in deinem Oekosystem entstanden sind, und der Stand der
Herausforderungen. Gespeichert in artenbuch.json, bleibt also ueber Partien hinweg erhalten."""
import json
import os

import oekologie

DATEI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "artenbuch.json")
stand = {"unterarten": {}, "sterne": {}}  # Art -> [Vorsilben], Herausforderung -> Sterne

try:
    with open(DATEI) as _f:
        _daten = json.load(_f)
    if isinstance(_daten, dict):
        stand.update({k: v for k, v in _daten.items() if k in stand and isinstance(v, dict)})
except (OSError, ValueError):
    pass


def speichern():
    try:
        with open(DATEI, "w") as f:
            json.dump(stand, f, indent=1, ensure_ascii=False)
    except OSError:
        pass


def eintragen(art, unterart):
    """True, wenn diese Unterart zum ersten Mal ueberhaupt entdeckt wurde."""
    liste = stand["unterarten"].setdefault(art, [])
    if unterart in liste:
        return False
    liste.append(unterart)
    speichern()
    return True


def entdeckt(art):
    return stand["unterarten"].get(art, [])


def anzahl():
    return sum(len(v) for v in stand["unterarten"].values())


def moeglich(anzahlArten):
    return anzahlArten * len(oekologie.ALLE_VORSILBEN)


def sterneSetzen(name, sterne):
    if sterne > stand["sterne"].get(name, 0):
        stand["sterne"][name] = sterne
        speichern()
