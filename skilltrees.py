from graphicalconstants import *
from mutations import *

# Mutationsbaum: drei Pfade (Spalten) mit je drei Stufen (Ebenen).
# skilltreeslug[ebene][i] = Knoten; "Parent" = Index des Knotens eine Ebene tiefer, der vorher freigeschaltet sein muss.
# Die Karte "Mutiere" entwickelt eine Herde entlang der freigeschalteten Knoten weiter (erst Ebene 0, dann ein Kind davon, ...).
ZWEIGE = [{"Name": "Überleben", "Farbe": (96, 168, 84)},
          {"Name": "Flucht", "Farbe": (70, 140, 210)},
          {"Name": "Jagd", "Farbe": (214, 92, 70)}]
KOSTEN = [1, 2, 3]  # Mutationspunkte pro Ebene

skilltreeslug = [[{"Mutation": robust}, {"Mutation": flink}, {"Mutation": scharfsinnig}],
                 [{"Mutation": genuegsam, "Parent": 0}, {"Mutation": wendig, "Parent": 1}, {"Mutation": stark, "Parent": 2}],
                 [{"Mutation": kinderreich, "Parent": 0}, {"Mutation": schlau, "Parent": 1}, {"Mutation": gefraessig, "Parent": 2}]]


def kosten(pos):
    return KOSTEN[pos[0]]


def freischaltbar(pos, freigeschaltet):
    """Knoten ist noch nicht frei und sein Vorgaenger schon (Ebene 0 hat keinen)."""
    ebene, index = pos
    if pos in freigeschaltet:
        return False
    return ebene == 0 or (ebene - 1, skilltreeslug[ebene][index]["Parent"]) in freigeschaltet


# Mutationsname -> Knoten im Baum (eine Herde merkt sich nur die Namen ihrer Mutationen)
KNOTEN_NACH_NAME = {knoten["Mutation"]["Name"]: (e, i) for e, ebene in enumerate(skilltreeslug) for i, knoten in enumerate(ebene)}
ALLE_KNOTEN = list(KNOTEN_NACH_NAME.values())


def knotenDerHerde(mutationsNamen):
    return {KNOTEN_NACH_NAME[n] for n in mutationsNamen if n in KNOTEN_NACH_NAME}


def naechsteKnoten(mutationsNamen, freigeschaltet):
    """Was "Mutiere" dieser Herde noch geben kann: freigeschaltete Knoten, die sie noch nicht hat und deren
    Vorgaenger sie selbst schon hat (Ebene 0 geht immer). Pfade duerfen gemischt werden."""
    hat = knotenDerHerde(mutationsNamen)
    return [(e, i) for (e, i) in ALLE_KNOTEN
            if (e, i) not in hat and (e, i) in freigeschaltet
            and (e == 0 or (e - 1, skilltreeslug[e][i]["Parent"]) in hat)]
