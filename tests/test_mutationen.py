"""Spezialformen, Vererbung und Seltenheitsschutz."""
import random

from gameconstants import *
from gameelements import POINTS
from skilltrees import ALLE_KNOTEN, KNOTEN_NACH_NAME, MAX_MUTATIONEN, SPEZIAL, naechsteKnoten, skilltreeslug


def gib(herde, *namen):
    for name in namen:
        e, i = KNOTEN_NACH_NAME[name]
        herde.addMutation(skilltreeslug[e][i]["Mutation"])


def test_nur_eine_spezialform_pro_herde(aussetzen):
    herde = aussetzen("Kaninchen")
    while True:
        moeglich = naechsteKnoten(herde.mutationen, ALLE_KNOTEN)
        if not moeglich:
            break
        e, i = random.choice(moeglich)
        herde.addMutation(skilltreeslug[e][i]["Mutation"])
    assert len(herde.mutationen) == MAX_MUTATIONEN
    assert sum(KNOTEN_NACH_NAME[m][0] == SPEZIAL for m in herde.mutationen) == 1
    assert herde.spezial is not None


def test_riesen_zaehlen_mehr(spiel, aussetzen):
    herde = aussetzen("Ziege")
    vorher = spiel.getpoints(2, POINTS)[0]
    gib(herde, "riese")
    assert spiel.getpoints(2, POINTS)[0] > 1.5 * vorher


def test_gift_kostet_den_raeuber_tiere(spiel, aussetzen):
    maus = aussetzen("Maus")
    fuchs = aussetzen("Fuchs", spieler=1, pos=maus.getPos())
    fuchs.popGroesse = 10
    gib(maus, "giftig")
    random.seed(2)
    for _ in range(20):
        maus.popGroesse, maus.alive = 20, True
        spiel.kampfaustragen(fuchs, maus, 3)
        if not fuchs.alive:
            break
    assert fuchs.popGroesse < 10
    assert spiel.tode[(1, "Fuchs")]["Gift"] > 0


def test_fluegel_tragen_ueber_wasser(aussetzen):
    herde = aussetzen("Kaninchen")
    assert not herde.kannUebersetzen()
    gib(herde, "fluegel")
    assert herde.kannUebersetzen() and herde.erreichbar((1, 1))
    fisch = aussetzen("Doktorfisch")
    gib(fisch, "fluegel")
    assert not fisch.kannUebersetzen()


def test_mutation_breitet_sich_durch_paarung_aus(spiel, aussetzen):
    a = aussetzen("Kaninchen")
    b = aussetzen("Kaninchen", pos=a.getPos())
    fremd = aussetzen("Kaninchen", spieler=1, pos=a.getPos())
    gib(a, "robust")
    for _ in range(600):
        a.mutationWeitergeben()
    assert b.mutationen == ["robust"] and fremd.mutationen == []


def test_seltene_arten_sind_geschuetzt(spiel, aussetzen):
    kaninchen = aussetzen("Kaninchen")
    kaninchen.popGroesse = 1
    spiel.sekunde()
    assert kaninchen.selten > 0.8
    kaninchen.popGroesse = 200
    spiel.sekunde()
    assert kaninchen.selten == 0


def test_aussterben_nennt_den_grund(spiel, aussetzen):
    herde = aussetzen("Biene")
    spiel.retrieveNotifications()
    herde.verlieren(herde.popGroesse, "Singvogel")
    spiel.toteEntfernen()
    spiel.sekunde()
    meldungen = [n for typ, n in spiel.retrieveNotifications() if typ == "Ausgestorben"]
    assert meldungen == [{"art": "Biene", "spieler": 0, "grund": "Singvogel"}]


def test_spielstand_speichern_und_laden(spiel, aussetzen, tmp_path, monkeypatch):
    import speicher
    monkeypatch.setattr(speicher, "DATEI", str(tmp_path / "stand.pickle"))
    herde = aussetzen("Fuchs")
    gib(herde, "robust")
    for _ in range(40 * FPSGAME):
        spiel.step()

    class Client:
        pass
    client = Client()
    for feld in speicher.FELDER:
        setattr(client, feld, None)
    client.game, client.mapNr, client.herausforderung = spiel, 1, None
    speicher.sichern(client)
    assert spiel.mapFile is not None
    stand = speicher.laden()
    neu = stand["felder"]["game"]
    assert neu.frames == spiel.frames and len(neu.livingThings) == len(spiel.livingThings)
    assert neu.livingThings[0].game is neu
    for _ in range(5 * FPSGAME):
        neu.step()
    (tmp_path / "stand.pickle").write_bytes(b"kaputt")
    assert speicher.laden() is None and not speicher.vorhanden()


def test_fremder_spielstand_wird_nicht_ausgefuehrt(tmp_path, monkeypatch):
    """Ein praeparierter Spielstand aus fremder Quelle darf beim Laden keinen Code ausfuehren."""
    import pickle
    import speicher
    monkeypatch.setattr(speicher, "DATEI", str(tmp_path / "stand.pickle"))
    spur = tmp_path / "ausgefuehrt"

    class Boese:
        def __reduce__(self):
            import os
            return (os.system, ("touch %s" % spur,))

    # eine fremde Pickle-Datei ohne gueltige Signatur dieses Rechners
    (tmp_path / "stand.pickle").write_bytes(b"\x00" * speicher.SIGNATURLAENGE + pickle.dumps({"version": speicher.VERSION, "x": Boese()}))
    assert speicher.laden() is None          # wird abgelehnt ...
    assert not spur.exists()                 # ... und der versteckte Befehl lief nie
    assert not speicher.vorhanden()          # die unsichere Datei wird entfernt


def test_genfluss_gibt_keine_zweite_spezialform(spiel, aussetzen):
    a = aussetzen("Kaninchen")
    b = aussetzen("Kaninchen", pos=a.getPos())
    gib(a, "robust", "genuegsam", "riese")
    gib(b, "robust", "genuegsam", "kinderreich")
    spiel.genfluss(a.id, 0)
    assert b.spezial == "kinderreich" and "riese" not in b.mutationen


def test_robuste_herden_vertragen_gedraenge(spiel, aussetzen):
    zart = aussetzen("Kaninchen")
    robust = aussetzen("Kaninchen", pos=zart.getPos())
    gib(robust, "robust")
    zart.popGroesse = robust.popGroesse = 60
    spiel.sekunde()
    assert 0 < robust.enge < zart.enge


def test_weg_macht_seine_tiere_wertvoller(spiel, aussetzen):
    import entscheidungen
    import wege
    fisch, ziege = aussetzen("Doktorfisch"), aussetzen("Ziege")
    spiel.frames = entscheidungen.ERSTE * SEKUNDENZUG * FPSGAME
    angebot = entscheidungen.entscheidungFuer(spiel, 0)
    assert len(angebot["wahl"]) == 3 and all(w[0] in wege.WEGE for w in angebot["wahl"])
    angebot["wahl"][0][2](None)
    assert spiel.wege[0] == angebot["wahl"][0][0]
    assert entscheidungen.entscheidungFuer(spiel, 0)["titel"] != angebot["titel"]  # man geht nur einen Weg
    spiel.wege[0] = "Reich der Meere"
    assert fisch.punktwert() > 1.5 and ziege.punktwert() == 1


def test_entscheidungen_meinen_was_sie_sagen(spiel, aussetzen, monkeypatch):
    """Mehrere moegliche Entscheidungen zugleich: jede bezieht sich trotzdem auf ihre eigene Herde."""
    import entscheidungen
    falke, hungrig, letzter = aussetzen("Falke"), aussetzen("Kaninchen"), aussetzen("Biber")
    falke.unterart, falke.popGroesse = "Schnee", 6
    hungrig.popGroesse, hungrig.hunger = 40, hungrig.getHungerResistence()
    letzter.popGroesse = 1
    spiel.frames = 5 * SEKUNDENZUG * FPSGAME
    spiel.lebtSeit[(0, "Biber")] = 0
    angebote = []
    monkeypatch.setattr(entscheidungen.random, "choice", lambda liste: angebote.append(liste) or liste[0])
    entscheidungen.entscheidungFuer(spiel, 0)
    neu = next(m for m in angebote[-1] if m["titel"] == "Etwas Neues entsteht")
    assert len(angebote[-1]) == 3
    orte = []
    monkeypatch.setattr(spiel, "schutzgebiet", lambda ziele: orte.append(ziele[0]))
    neu["wahl"][0][2](None)
    assert orte == [(falke.tile[0] - 3, falke.tile[1] - 3)]


def test_geheimauftrag_wird_gewaehlt_und_zaehlt(spiel, aussetzen):
    import auftraege
    import entscheidungen
    spiel.frames = entscheidungen.AUFTRAGWAHL * SEKUNDENZUG * FPSGAME
    for spieler in (0, 1):
        entscheidungen.entscheidungFuer(spiel, spieler)["wahl"][0][2](None)
    assert len(set(spiel.auftraege.values())) == 2
    spiel.auftraege[0] = "Herdentrieb"
    assert not auftraege.pruefen(spiel, 0)[0]
    aussetzen("Käfer").popGroesse = 300
    assert auftraege.pruefen(spiel, 0)[0] and not auftraege.pruefen(spiel, 1)[1].startswith("300")
    spiel.wettstreit = False  # allein auf der Insel gibt es weder Auftrag noch Weg
    spiel.auftraege.clear()
    assert entscheidungen.entscheidungFuer(spiel, 0) is None
