"""Bedient das echte Spiel ohne Fenster: zufaellige Klicks und Tasten durch alle Phasen, nichts davon darf abstuerzen."""
import random

import pygame
import pytest

import herausforderungen


class Fertig(Exception):
    pass


@pytest.fixture
def spieler(monkeypatch, tmp_path):
    """Startet eine Partie; f(aktion) ruft aktion(ex, warten) nach jedem Bild auf, bis sie Fertig ausloest."""
    import artenbuch
    import client
    import einstellungen
    import speicher
    from Bildermusicsounds import prepareAnimalImages

    monkeypatch.setattr(speicher, "DATEI", str(tmp_path / "stand.pickle"))
    monkeypatch.setattr(einstellungen, "speichern", lambda: None)
    monkeypatch.setattr(artenbuch, "speichern", lambda: None)
    monkeypatch.setitem(einstellungen.werte, "tempo", 8)
    uhr = [0]
    schlange = []
    monkeypatch.setattr(pygame.time, "get_ticks", lambda: uhr[0])
    monkeypatch.setattr(pygame.time, "wait", lambda ms: None)
    monkeypatch.setattr(pygame.event, "get", lambda *a: [schlange.pop(0)] if schlange else [])

    class Uhr:
        def tick(self, *_):
            return 16

    monkeypatch.setattr(pygame.time, "Clock", Uhr)
    ex = object.__new__(client.Execute)

    def klick(pos, knopf=pygame.BUTTON_LEFT):
        for typ in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
            schlange.append(pygame.event.Event(typ, pos=(int(pos[0]), int(pos[1])), button=knopf))

    def taste(key):
        for typ in (pygame.KEYDOWN, pygame.KEYUP):
            schlange.append(pygame.event.Event(typ, key=key, mod=0))

    ex.klick, ex.taste = klick, taste

    def f(aktion, gegner=("Leicht",), aufgabe=None):
        def flip():
            uhr[0] += 40
            if not schlange and hasattr(ex, "zugpause") and getattr(ex, "inGame", False):
                aktion(ex)

        monkeypatch.setattr(pygame.display, "flip", flip)
        monkeypatch.setattr(client.Execute, "menu", lambda self: self.startSinglePlayerGame(1, list(gegner), aufgabe))
        with pytest.raises(Fertig):
            client.Execute.__init__(ex, client.screen, prepareAnimalImages())
        return ex
    return f


def ziele(ex):
    """Stellen, an denen gerade etwas zu holen ist."""
    b = pygame.display.get_surface().get_size()
    orte = [(random.randrange(b[0]), random.randrange(b[1])) for _ in range(2)]
    orte += [r.center for r in ex.zugKnoepfe()] + [ex.baumKnopf.center]
    if ex.inskilltree:
        return orte[-1:] + [r.center for r in ex.testsktr.rects.values()][:4]
    if ex.zugpause:
        if ex.phase == "entscheidung":
            orte += [r.center for r in ex.entscheidungRects()[1]]
        elif ex.phase == "steine":
            orte += [r.center for r in ex.steinfelder]
        elif ex.phase == "wahl":
            orte += [k.rect.center for k in ex.karten]
        if ex.mutationWahl:
            orte += [r.center for r in ex.mutationWahlRects()] * 2
        orte += [ex.getScreenPos(t.getPos()) for t in ex.game.livingThings if t.player == 0][:6]
        if ex.tiere:
            ort = ex.game.passenderOrt(type(ex.game.livingThings[0])) if ex.game.livingThings else None
            orte += [ex.getScreenPos(ort)] if ort else []
    else:
        orte += [r.center for r in ex.eingriffRects().values()] + [ex.netzKnopf.center]
        orte += [r.center for r, name in ex.werkzeuge if name == "Karten"] * 3
    return orte


MODI = [("saat 1", None, ("Leicht",)), ("saat 2", None, ("Leicht", "Mittel")), ("sandbox", None, ())]
MODI += [(h["id"], h, h["gegner"]) for h in herausforderungen.HERAUSFORDERUNGEN]


@pytest.mark.parametrize("name, aufgabe, gegner", MODI, ids=[m[0] for m in MODI])
def test_zufaellige_bedienung(spieler, name, aufgabe, gegner):
    """Jede Spielart in einem frisch gestarteten Programm."""
    random.seed(name)
    dauer = 600 if name.startswith("saat") else 170
    tasten = [pygame.K_z, pygame.K_RETURN, pygame.K_n, pygame.K_p, pygame.K_s, pygame.K_c, pygame.K_q, pygame.K_w, pygame.K_e,
              pygame.K_1, pygame.K_3, pygame.K_BACKSPACE, pygame.K_PLUS, pygame.K_MINUS]
    zaehler = [0]
    phasen = set()

    def aktion(ex):
        if not ex.zugpause and not ex.inskilltree and random.random() < 0.9:
            return  # die Zeit soll auch vorankommen
        zaehler[0] += 1
        phasen.add((ex.zugpause, ex.phase, ex.mutationWahl is not None))
        if zaehler[0] == 5:  # gleich etwas freischalten, damit die Karte Mutiere mitspielt
            for k in ((0, 0), (0, 1), (0, 2)):
                ex.freigeschaltet.add(k)
                ex.unlockMutation(k)
        if zaehler[0] > dauer and (dauer < 600 or zaehler[0] > 4 * dauer or {p for _, p, _ in phasen} >= {"steine", "wahl", "spielen"}):
            raise Fertig
        if random.random() < 0.12:
            ex.taste(random.choice(tasten))
        else:
            ex.klick(random.choice(ziele(ex)), random.choice((1, 1, 1, 3)))

    spieler(aktion, gegner, aufgabe)
    if dauer == 600:  # lang genug, um sicher alles zu sehen
        assert {p for _, p, _ in phasen} >= {"steine", "wahl", "spielen"}


def test_karte_zurueck_schliesst_die_mutationsauswahl(spieler):
    from cards import Mutate
    from gameelements import TIERE
    schritt = [0]

    def aktion(ex):
        schritt[0] += 1
        if schritt[0] == 1:
            herde = ex.game.addCreature(TIERE["Kaninchen"], ex.game.passenderOrt(TIERE["Kaninchen"]), 0)
            for knoten in ((0, 0), (0, 1)):  # bei nur einer Moeglichkeit gaebe es nichts auszuwaehlen
                ex.freigeschaltet.add(knoten)
                ex.unlockMutation(knoten)
            ex.aktiveKarte, ex.phase, ex.karten = Mutate(), "spielen", []
            ex.kartenGespielt, ex.kartenStart = 1, 0
            ex.kartenAnordnen([ex.aktiveKarte])
            assert ex.mutationWaehlenStart(herde)
            ex.klick(ex.zugKnoepfe()[1].center)
        elif schritt[0] == 2:
            assert ex.phase == "wahl" and ex.mutationWahl is None
            raise Fertig

    spieler(aktion)


def test_aussetzen_laesst_sich_zuruecknehmen(spieler):
    from cards import Spawnrabbit
    from gameelements import TIERE
    schritt = [0]

    def aktion(ex):
        schritt[0] += 1
        eigene = [t for t in ex.game.livingThings if t.player == 0]
        if schritt[0] == 1:
            ex.aktiveKarte, ex.phase, ex.karten, ex.kartenGespielt = Spawnrabbit(), "spielen", [], 3
            ex.tiere = ["Kaninchen"]
            ex.kartenGenutzt = 2
            ex.karteAnwenden(ex.aktiveKarte, ex.getScreenPos(ex.game.passenderOrt(TIERE["Kaninchen"])))
        elif schritt[0] == 2:
            assert len(eigene) == 1 and ex.phase == "fertig"
            ex.taste(pygame.K_z)
        else:
            assert not eigene and ex.phase == "spielen" and ex.tiere == ["Kaninchen"]
            assert (0, "Kaninchen") not in ex.game.lebtSeit
            raise Fertig

    spieler(aktion)


def test_sandbox_werkzeuge(spieler):
    """Jedes Ereignis laesst sich ausloesen, und "Entfernen" nimmt genau die angeklickte Herde von der Insel."""
    offen = ["Dürre", "Frost", "Regensegen", "Vogelzug", "Wolfsrudel", "Vulkan", "Seuche", "Entfernen"]
    merker = {}

    def aktion(ex):
        assert not ex.zugpause  # die Sandbox laeuft ohne erzwungene Zuege
        if offen:
            name = offen.pop(0)
            ex.klick(next(r for r, n in ex.werkzeuge if n == name).center)
        elif "herde" not in merker:
            assert ex.werkzeug == "Entfernen"
            merker["herde"] = ex.herdeBei(ex.getScreenPos(ex.game.livingThings[0].getPos()))
            ex.werkzeugAnwenden(ex.getScreenPos(merker["herde"].getPos()))
        else:
            assert merker["herde"] not in ex.game.livingThings
            raise Fertig
    spieler(aktion, gegner=())


def test_neu_laden_bringt_keine_neue_hand(spieler):
    def aktion(ex):
        ex.stonetype = [1, 1, 1, 1, 1]
        haende = {tuple(k.desc for k in ex.handZiehen()) for _ in range(5)}
        assert len(haende) == 1
        ex.partieSaat += 1
        haende |= {tuple(k.desc for k in ex.handZiehen())}
        assert len(haende) == 2
        for _ in range(30):
            ex.partieSaat += 1
            hand = [k.desc for k in ex.handZiehen()]
            assert max(map(hand.count, hand)) <= 2, hand
        raise Fertig
    spieler(aktion)


def test_anleitung_teilt_passende_karten_aus(spieler):
    def aktion(ex):
        ex.stonetype = [0, 0, 0, 5, 0]
        for _ in range(20):
            ex.partieSaat += 1
            hand = {getattr(k, "art", None) for k in ex.handZiehen()}
            assert "Schnecke" in hand and hand & {"Maus", "Kaninchen"}
        assert ex.game.runden == 8
        raise Fertig
    spieler(aktion, gegner=(), aufgabe=herausforderungen.nachId("start"))


def test_entscheidungen_haben_folgen(spieler):
    from entscheidungen import entscheidungFuer
    from gameelements import TIERE
    schritt = [0]

    def aktion(ex):
        schritt[0] += 1
        if schritt[0] == 1:
            ort = ex.game.passenderOrt(TIERE["Kaninchen"])
            ex.hase = ex.game.addCreature(TIERE["Kaninchen"], ort, 0)
            ex.hase.popGroesse = 2
            ex.game.lebtSeit[(0, "Kaninchen")] = -10 ** 6
            ex.entscheidung = entscheidungFuer(ex.game, 0)
            assert ex.entscheidung["titel"] == "Die Letzten ihrer Art"
            ex.phase = "entscheidung"
            ex.klick(ex.entscheidungRects()[1][0].center)
        else:
            assert ex.phase == "steine" and sum(t.desc == "Kaninchen" and t.player == 0 for t in ex.game.livingThings) == 2
            punkte = ex.skilltreePoints
            ex.entscheidung = entscheidungFuer(ex.game, 0)  # nichts wiederholt sich: jetzt kommt Treibgut
            assert ex.entscheidung["titel"] == "Treibgut"
            ex.entscheidung["wahl"][1][2](ex)
            assert ex.skilltreePoints == punkte + 1
            raise Fertig
    spieler(aktion)
