import math

import oekologie as o
from gameelements import ARTSTATS, POINTS, TIERE


def test_jede_art_ist_vollstaendig():
    assert set(ARTSTATS) == set(TIERE) == set(POINTS)
    for art, s in ARTSTATS.items():
        assert s["Rolle"] in o.ROLLEN, art
        assert set(s["Targets"]) <= set(ARTSTATS), art
        assert s["HerbiV"] or s["Targets"] or s.get("Aasfresser"), "%s hat nichts zu fressen" % art
        assert s["Splitpop"] >= 2 * s["Startpop"], art


def test_index_belohnt_vielfalt_statt_masse():
    masse = o.oekoIndex({("Schnecke", None): 5000}, ARTSTATS)
    netz = o.oekoIndex({("Schnecke", None): 60, ("Kaninchen", None): 30, ("Fuchs", None): 8, ("Falke", None): 6,
                        ("Biene", None): 40, ("Krabbe", None): 30}, ARTSTATS)
    assert masse["index"] < 25 < 50 < netz["index"] <= 100
    assert netz["faktor"] == o.indexFaktor(netz["index"])
    assert o.oekoIndex({}, ARTSTATS)["index"] == 0


def test_index_zaehlt_unterarten_und_mindestbestand():
    ohne = o.oekoIndex({("Maus", None): 20}, ARTSTATS)
    mit = o.oekoIndex({("Maus", None): 10, ("Maus", "Schnee"): 10}, ARTSTATS)
    assert mit["index"] > ohne["index"] and mit["arten"] == 1 and mit["unterarten"] == 1
    assert o.oekoIndex({("Maus", None): o.MINDESTBESTAND - 1}, ARTSTATS)["arten"] == 0


def test_kaelte_macht_schneetiere():
    gene = [0.0] * 5
    for _ in range(150):
        o.auslese(gene, -1.5, 0.5)
    assert o.unterartVon(gene) == "Schnee"
    assert o.artName("Kaninchen", "Schnee") == "Schneekaninchen"


def test_gene_bleiben_in_grenzen_und_haben_nachteile():
    gene = [0.0] * 5
    for _ in range(3000):
        o.auslese(gene, 3, 0.1, tempo=3)
    assert all(abs(g) <= o.GEN_MAX for g in gene)
    basis = dict(ARTSTATS["Wolf"])
    gross = dict(basis)
    o.geneAufStats([0, 3, 0, 0, 0], gross)
    assert gross["Power"] > basis["Power"] and gross["Hungerpersec"] > basis["Hungerpersec"] and gross["Speed"] < basis["Speed"]


def test_unterart_flackert_nicht():
    assert o.unterartVon([-1.9, 0, 0, 0, 0]) == "Schnee"
    assert o.unterartVon([-1.5, 0, 0, 0, 0]) is None
    assert o.unterartVon([-1.5, 0, 0, 0, 0], "Schnee") == "Schnee"
    assert o.unterartVon([-1.9, 2.1, 0, 0, 0], "Schnee") == "Schnee"
    assert o.unterartVon([-1.9, 3.0, 0, 0, 0], "Schnee") == "Riesen"
    assert not any(math.isnan(g) for g in o.geneNachTeilung([0] * 5, 1))


def test_verbindungen_brauchen_genug_beute():
    viel = o.oekoIndex({("Kaninchen", None): 60, ("Wolf", None): 5}, ARTSTATS)
    wenig = o.oekoIndex({("Kaninchen", None): 5, ("Wolf", None): 60}, ARTSTATS)
    assert viel["versorgung"]["Wolf"] == 1 and wenig["versorgung"]["Wolf"] < 0.2
    assert viel["netz"] > wenig["netz"]
