"""Hilfe fuer den Anfang und Musik: Wer nur dem Kaninchen folgt, schafft die gefuehrte Partie; Hinweise und Lieder
wiederholen sich nicht staendig."""
import os
import random
import sys

import herausforderungen
from test_bedienung import Fertig, spieler  # noqa: F401 (Fixture)


def dem_hinweis_folgen(ex):
    """Ein Klick, wie ihn jemand macht, der das Spiel nicht kennt: dorthin, wo der Pfeil hinzeigt."""
    from gameelements import TIERE
    if ex.mutationWahl is not None:
        return ex.klick(ex.mutationWahlRects()[0].center)
    text, ziel = ex.lehrer()
    if ex.phase == "wahl" and not ziel:
        haben = ex.eigenerBestand()
        neu = [k.rect for k in ex.karten if getattr(k, "art", None) and k.art not in haben]
        ziel = random.choice(neu or [k.rect for k in ex.karten])
    if ex.phase == "spielen" and ex.tiere:
        if ziel and random.random() < 0.8:
            return ex.klick((ziel.centerx + random.randint(-40, 40), ziel.centery + random.randint(-40, 40)))
        return ex.klick(ex.getScreenPos(ex.game.passenderOrt(TIERE[ex.tiere[0]])))
    if ziel is None:
        if ex.phase == "steine":
            ziel = random.choice(ex.steinfelder[:3])
        elif ex.aktiveKarte.type == "Umwelt":
            return ex.klick((random.randint(200, 700), random.randint(200, 500)))
        else:
            return ex.nextcard()
    ex.klick(ziel.center, 3 if ex.phase == "steine" and ziel in ex.steinfelder else 1)


def test_wer_den_hinweisen_folgt_schafft_die_anleitung(spieler):  # noqa: F811
    random.seed(4)
    gesehen = {}

    def aktion(ex):
        import einstellungen
        einstellungen.werte["tempo"] = 60
        if ex.gameover:
            assert sum(z["erreicht"] for z in ex.ziele) >= 2, [(z["text"], z["stand"]) for z in ex.ziele]
            # eins nach dem anderen: Steine erst in Runde 3, der Mutationsbaum danach
            assert gesehen["steine"] == 2 and gesehen["baum"] == 3 and gesehen["wahl"] == 0
            raise Fertig
        if not ex.zugpause:
            return
        gesehen.setdefault("baum" if ex.inskilltree else ex.phase, ex.game.runde())
        dem_hinweis_folgen(ex)
    spieler(aktion, gegner=(), aufgabe=herausforderungen.nachId("start"))


def test_hinweise_kommen_nur_einmal(spieler, monkeypatch):  # noqa: F811
    import einstellungen
    monkeypatch.setitem(einstellungen.werte, "gesehen", [])
    schritte = [0]

    def aktion(ex):
        schritte[0] += 1
        if schritte[0] == 1:
            assert ex.phase == "steine" and ex.hinweisSuchen() is not None and ex.hinweisJetzt[0] == "steine"
        elif schritte[0] == 60:  # lange genug gelesen, jetzt geht es weiter
            ex.klick(ex.steinfelder[0].center, 3)
        elif schritte[0] == 65:
            assert ex.phase == "wahl" and einstellungen.werte["gesehen"] == ["steine"]
            ex.phase = "steine"
            ex.hinweisJetzt = None
            assert ex.hinweisSuchen() is None
            raise Fertig
    spieler(aktion)


def test_lieder_wiederholen_sich_nicht(monkeypatch):
    import musik
    monkeypatch.setattr(musik, "gespielt", [])
    for saison in range(4):
        passend, immer = musik.lieder(saison)
        assert len(passend) >= 2
        assert musik.auswaehlen(saison) in passend
    for _ in range(40):
        musik.gespielt.append(musik.auswaehlen(1))
    anzahl = len(set(musik.gespielt))
    assert anzahl >= 6
    for n in range(len(musik.gespielt) - anzahl + 1):  # erst wenn alle dran waren, kommt eines wieder
        assert len(set(musik.gespielt[n:n + anzahl])) == anzahl


def test_melodien_sind_vollstaendig():
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
    import lieder
    for name, lied in lieder.LIEDER.items():
        assert len(lieder.pruefen(name, lied)) <= 1
        assert os.path.exists(os.path.join(lieder.OUT, name + ".ogg"))


def test_pfeil_zeigt_nur_auf_anklickbare_herden(spieler):  # noqa: F811
    """Steht die groesste Herde in einer Gruppe oder unter einer fertig mutierten, darf die Anleitung nicht stecken bleiben."""
    from gameelements import TIERE

    def aktion(ex):
        pos = ex.game.passenderOrt(TIERE["Maus"])
        a, b = ex.game.addCreature(TIERE["Maus"], pos, 0), ex.game.addCreature(TIERE["Maus"], pos, 0)
        schirm = ex.getScreenPos(pos)
        assert ex.herdeBei(schirm, nurEigene=True, geeignet=lambda t: t is a) is a
        assert ex.herdeBei(schirm, nurEigene=True, geeignet=lambda t: t is b) is b
        ex.verborgen = {t.id for t in ex.game.livingThings}
        assert ex.groessteHerde() is None
        raise Fertig
    spieler(aktion)
