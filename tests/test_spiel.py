import random

import pytest

import herausforderungen
from cards import *
from gameclass import Game
from gameelements import *
from skilltrees import ALLE_KNOTEN, MAX_MUTATIONEN, freischaltbar, naechsteKnoten, skilltreeslug


def pruefen(game):
    """Muss nach jedem Schritt gelten."""
    felder = sum(len(f["Lebewesen"]) for spalte in game.tileMatrix for f in spalte)
    assert felder == len(game.livingThings)
    for t in game.livingThings:
        assert t.alive and t.popGroesse > 0
        assert 0 <= t.tile[0] < game.tilenbrx and 0 <= t.tile[1] < game.tilenbry
        assert t in game.tileMatrix[t.tile[0]][t.tile[1]]["Lebewesen"]
        assert all(abs(g) <= 4 for g in t.gene)
    assert (game.pflanzen >= 0).all() and (game.boden > 0).all()


def test_wildnis_bleibt_lebendig(spiel):
    spiel.wildtiereAussetzen()
    arten = {t.desc for t in spiel.livingThings}
    for k in range(6):
        for _ in range(FPSGAME * 45):
            spiel.step()
        pruefen(spiel)
    assert len({t.desc for t in spiel.livingThings}) >= 0.6 * len(arten)
    assert len(spiel.livingThings) < 400


def test_punkte_werden_mit_dem_index_multipliziert(spiel, aussetzen):
    aussetzen("Schnecke", 0, 2)
    aussetzen("Kaninchen", 1, 3)
    aussetzen("Fuchs", 1, 2)
    p = spiel.getpoints(2, POINTS)
    for s in (0, 1):
        roh = sum(POINTS[t.desc] * t.popGroesse for t in spiel.livingThings if t.player == s)
        assert p[s] == pytest.approx(roh * spiel.oekosystem(s)["faktor"], rel=0.01)


def test_monokultur_bringt_weniger_als_vielfalt():
    import oekologie
    eine = oekologie.wertung({"Ziege": 6000})
    viele = oekologie.wertung({a: 1000 for a in ("Ziege", "Maus", "Fuchs", "Falke", "Krabbe", "Biene")})
    assert viele == pytest.approx(6000) and eine < 0.6 * viele


def test_raeuber_frisst_beute(spiel, aussetzen):
    pos = spiel.passenderOrt(TIERE["Ziege"])
    aussetzen("Ziege", 1, 4, pos)
    woelfe = aussetzen("Wolf", 0, 2, pos)
    for t in woelfe:
        t.hunger = 1.2
    for _ in range(FPSGAME * 20):
        spiel.step()
    assert min(t.hunger for t in woelfe) < 1  # ohne Jagd waere der Hunger nur gewachsen


def test_schutzgebiet_verhindert_jagd(spiel, aussetzen):
    pos = spiel.passenderOrt(TIERE["Kaninchen"])
    beute = aussetzen("Kaninchen", 1, 1, pos)
    spiel.schutzgebiet([(beute.tile[0] - 3, beute.tile[1] - 3)])
    assert spiel.geschuetzt(beute.tile)


def test_biene_bestaeubt_und_biber_staut(spiel, aussetzen):
    aussetzen("Biene", 0, 2)
    aussetzen("Biber", 0, 3)
    for _ in range(FPSGAME * 90):
        spiel.step()
    assert (spiel.bestaeubtBis > 0).any()
    assert any(n == "Gelaende" and i["quelle"] == "Biber" for n, i in spiel.retrieveNotifications())


def test_mutationen_vererben_sich(spiel, aussetzen):
    herde = aussetzen("Maus")
    assert spiel.mutationsAuswahl(herde.id, 0) == []
    spiel.unlockMutation((0, 0), 0)
    assert spiel.mutationsAuswahl(herde.id, 0) == [(0, 0)]
    spiel.mutate(herde.id, 0, (0, 0))
    assert herde.getMutationNames() == ["robust"]
    herde.popGroesse = 40
    for _ in range(FPSGAME * 30):
        spiel.step()
    kinder = [t for t in spiel.livingThings if t.linie == herde.linie and t is not herde]
    assert kinder and all("robust" in k.getMutationNames() for k in kinder)


def test_evolutionsschub_und_genfluss(spiel, aussetzen):
    pos = spiel.passenderOrt(TIERE["Kaninchen"])
    a, b = aussetzen("Kaninchen", 0, 2, pos)
    fremd = aussetzen("Kaninchen", 1, 1, pos)
    for _ in range(4):
        spiel.evolutionsschub(a.id, 0)
    assert a.unterart is not None
    spiel.unlockMutation((0, 0), 0)
    spiel.mutate(a.id, 0)
    spiel.genfluss(a.id, 0)
    assert b.getMutationNames() == ["robust"] and fremd.getMutationNames() == []


def test_mutationsbaum_haengt_zusammen():
    frei = set()
    for _ in ALLE_KNOTEN:
        frei.add(next(k for k in ALLE_KNOTEN if freischaltbar(k, frei)))
    assert len(frei) == len(ALLE_MUTATIONEN)
    namen = []
    while naechsteKnoten(namen, frei):
        e, i = naechsteKnoten(namen, frei)[0]
        namen.append(skilltreeslug[e][i]["Mutation"]["Name"])
    assert len(set(namen)) == MAX_MUTATIONEN


class Handelnder:
    """Steht fuer den Client: Karten rufen tiere bzw. doevent auf."""
    def __init__(self, game):
        self.game, self.tiere = game, []

    def doevent(self, event, targets=None):
        EVENTS[event](self.game, targets)


@pytest.mark.parametrize("klasse", sorted({k for liste in KARTEN_VORHANDEN.values() for k in liste}, key=lambda k: k.__name__))
def test_jede_karte_ist_spielbar(spiel, klasse):
    spiel.wildtiereAussetzen(20)
    karte, spieler = klasse(), Handelnder(spiel)
    assert karte.image is not None and karte.desc
    if isinstance(karte, SpawnTier):
        karte.spielen(spieler)
        assert spieler.tiere == [karte.art] * karte.anz and karte.art in TIERE
    elif karte.type == "Umwelt":
        assert karte.text
        karte.spielen(spieler, [(28, 28)])
        for _ in range(60):
            spiel.step()
        pruefen(spiel)
    else:
        assert karte.targetNbr >= 1 and karte.text


def test_jede_art_hat_genau_eine_karte():
    arten = [k.art for liste in KARTEN_VORHANDEN.values() for k in liste if issubclass(k, SpawnTier)]
    assert sorted(arten) == sorted(TIERE)


@pytest.mark.parametrize("h", herausforderungen.HERAUSFORDERUNGEN, ids=lambda h: h["id"])
def test_herausforderungen_starten_ungeloest(h):
    random.seed(5)
    game = Game(h["map"])
    for _ in range(1 + len(h["gegner"])):
        game.addPlayer()
    h["start"](game)
    for _ in range(FPSGAME * 5):
        game.step()
    pruefen(game)
    assert len(h["ziele"]) == 3
    punkte = [0] * (1 + len(h["gegner"]))
    for text, pruefe, erstAmEnde in h["ziele"]:
        geschafft, stand = pruefe(game, punkte)
        assert stand and not geschafft, text


def test_besser_ausweichen_hilft_immer():
    from gameclass import ausweichchance
    chancen = [ausweichchance(2, e / 4) for e in range(-20, 30)]
    assert chancen == sorted(chancen) and 0 < chancen[0] < 0.01 and chancen[-1] > 0.95
    assert ausweichchance(2, 2) == 0.5
