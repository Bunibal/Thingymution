"""Automatischer Spielstand: zu Beginn jedes Zuges wird die laufende Einzelspieler-Partie gesichert, im Hauptmenue geht es mit
"Weiterspielen" genau dort weiter. Es gibt immer nur einen Spielstand, am Ende der Partie wird er geloescht.

Der Spielstand ist eine Pickle-Datei. Pickle fuehrt beim Laden Code aus, den die Datei bestimmt: ein praeparierter Spielstand
aus fremder Quelle koennte so das eigene Programm uebernehmen (Code-Ausfuehrung schon waehrend pickle.load, noch vor jeder Pruefung).
Darum wird jeder Spielstand mit einem nur auf diesem Rechner liegenden Schluessel signiert (HMAC). Beim Laden wird die Signatur
geprueft, bevor irgendetwas entpickelt wird; eine fremde oder veraenderte Datei wird abgelehnt und gar nicht erst geladen."""
import hashlib
import hmac
import os
import pickle
import secrets
import sys

import Bildermusicsounds as bms
import herausforderungen

DATEI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "spielstand.pickle")
VERSION = 7
SIGNATURLAENGE = 32  # HMAC-SHA256


def _schluesselDatei():
    return DATEI + ".key"  # liegt neben dem Spielstand und ist (wie dieser) nicht im Repository


def _schluessel():
    """Der geheime Schluessel dieses Rechners; wird beim ersten Mal erzeugt und gespeichert."""
    pfad = _schluesselDatei()
    try:
        with open(pfad, "rb") as f:
            k = f.read()
        if len(k) >= 16:
            return k
    except OSError:
        pass
    k = secrets.token_bytes(32)
    try:
        with open(pfad, "wb") as f:
            f.write(k)
        try:
            os.chmod(pfad, 0o600)
        except OSError:
            pass
    except OSError:
        pass
    return k


def _signatur(blob):
    return hmac.new(_schluessel(), blob, hashlib.sha256).digest()

# Alles, was Execute ueber eine Partie weiss und was sich nicht aus dem Spiel selbst neu berechnen laesst
FELDER = ("game bots partieSaat mapNr spielRunden sandbox playerCount points punkteVerlauf artenPunkte artenVerlauf skilltreePoints "
          "freigeschaltet zugBestand zugTode bestandVerlauf inselVerlauf auftragErfuellt auftragGehalten auftragsBonus abgerechnet "
          "chronikStand saisonZuletzt ersteNacht daemmeGemeldet baueGemeldet botLog endeAuswahl kraft").split()


def sichern(client):
    karte = client.game.mapFile
    stand = {"version": VERSION, "felder": {f: getattr(client, f) for f in FELDER},
             "insel": os.path.splitext(os.path.basename(karte.filename))[0],
             "herausforderung": client.herausforderung and client.herausforderung["id"],
             "ziele": [(z["erreicht"], z["stand"]) for z in getattr(client, "ziele", [])] if client.herausforderung else []}
    vorlaeufig = DATEI + ".neu"
    grenze = sys.getrecursionlimit()
    sys.setrecursionlimit(20000)  # Herden verweisen aufeinander, das verschachtelt sich tief
    client.game.mapFile = None    # die Karte selbst liegt schon als Datei vor
    try:
        blob = pickle.dumps(stand, protocol=pickle.HIGHEST_PROTOCOL)
        with open(vorlaeufig, "wb") as f:
            f.write(_signatur(blob) + blob)  # Signatur voran, damit sie vor dem Entpickeln geprueft werden kann
        os.replace(vorlaeufig, DATEI)  # erst wenn alles geschrieben ist: nie ein halber Spielstand
    except (OSError, pickle.PicklingError, RecursionError) as e:
        print("Spielstand konnte nicht gespeichert werden:", e)
    finally:
        client.game.mapFile = karte
        sys.setrecursionlimit(grenze)


def vorhanden():
    return os.path.exists(DATEI)


def loeschen():
    try:
        os.remove(DATEI)
    except OSError:
        pass


def laden():
    """Der gespeicherte Stand oder None. Setzt Karte und Herausforderung wieder ein."""
    try:
        with open(DATEI, "rb") as f:
            roh = f.read()
        signatur, blob = roh[:SIGNATURLAENGE], roh[SIGNATURLAENGE:]
        if len(signatur) != SIGNATURLAENGE or not hmac.compare_digest(signatur, _signatur(blob)):
            # fremde oder veraenderte Datei: NICHT entpickeln (sonst liefe darin versteckter Code)
            raise ValueError("Spielstand gehoert nicht zu diesem Rechner")
        stand = pickle.loads(blob)
        if stand["version"] != VERSION:
            raise ValueError("alter Spielstand")
        felder = stand["felder"]
        if stand["insel"].startswith("zufall_"):
            import zufallskarte
            felder["mapNr"] = zufallskarte.registrieren(stand["insel"], felder["game"].tilenbrx)
        felder["game"].mapFile = bms.MAPFILES[felder["mapNr"]][0]
        felder["game"].mapNr = felder["mapNr"]
        stand["herausforderung"] = stand["herausforderung"] and herausforderungen.nachId(stand["herausforderung"])
        return stand
    except Exception as e:  # beschaedigt oder von einer anderen Version: lieber ein neues Spiel als ein Absturz
        print("Spielstand konnte nicht geladen werden:", e)
        loeschen()
        return None


def einsetzen(client, stand):
    """Uebertraegt den geladenen Stand auf das laufende Programm (nach weltStart und Co.)."""
    for name, wert in stand["felder"].items():
        setattr(client, name, wert)
    for ziel, (erreicht, text) in zip(getattr(client, "ziele", []), stand["ziele"]):
        ziel["erreicht"], ziel["stand"] = erreicht, text
