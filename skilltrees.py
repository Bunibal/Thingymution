from mutations import *

# Mutationsbaum: fuenf Pfade (Spalten) mit je drei Stufen (Ebenen).
# skilltreeslug[ebene][i] = Knoten; "Parent" = Index des Knotens eine Ebene tiefer, der vorher freigeschaltet sein muss.
# Die Karte "Mutiere" entwickelt eine Herde entlang der freigeschalteten Knoten weiter (erst Ebene 0, dann ein Kind davon, ...).
ZWEIGE = [{"Name": "Überleben", "Farbe": (96, 168, 84)},
          {"Name": "Flucht", "Farbe": (70, 140, 210)},
          {"Name": "Jagd", "Farbe": (214, 92, 70)},
          {"Name": "Evolution", "Farbe": (156, 96, 196)},
          {"Name": "Gemeinschaft", "Farbe": (226, 156, 50)}]
KOSTEN = [1, 2, 3]  # Mutationspunkte pro Ebene

_STUFEN = [[robust, flink, scharfsinnig, wandelbar, abwehr],
           [genuegsam, wendig, stark, klimafest, duenger],
           [kinderreich, schlau, gefraessig, amphibisch, symbiose]]
skilltreeslug = [[{"Mutation": m, "Parent": i} if e else {"Mutation": m} for i, m in enumerate(stufe)]
                 for e, stufe in enumerate(_STUFEN)]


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
