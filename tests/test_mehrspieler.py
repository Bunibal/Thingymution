"""Mehrspieler: Netz-Regeln, Pruefung der Wuensche auf dem Server und der Spiegel der Insel beim Spieler."""
import math
import pickle
import socket
import struct
import threading
import zlib

import pygame
import pytest

import mehrspieler
import network
from server import MAX_SPIELER, RUECKKEHR, Spielserver


# ---------------------------------------------------------------- Netz
@pytest.mark.parametrize("adresse, erlaubt", [
    ("192.168.0.12", True), ("10.1.2.3", True), ("172.20.0.1", True), ("127.0.0.1", True), ("169.254.3.3", True),
    ("8.8.8.8", False), ("172.32.0.1", False), ("100.64.0.1", False), ("0.0.0.0", False), ("::1", False), ("fe80::1", False), ("quatsch", False)])
def test_nur_eigenes_netz(adresse, erlaubt):
    assert network.imEigenenNetz(adresse) is erlaubt


def test_verbindet_nicht_nach_aussen(monkeypatch):
    monkeypatch.setattr(socket.socket, "connect", lambda *_: pytest.fail("darf gar nicht erst versucht werden"))
    with pytest.raises(network.NetzFehler, match="eigenen Netz"):
        network.Verbindung("8.8.8.8", 5555, {})


def test_nachrichten_in_stuecken():
    daten = network.packen({"typ": "a", "x": [1, 2]}) + network.packen({"typ": "b"})
    leser, alles = network.Leser(1000), []
    for k in range(len(daten)):
        alles += leser.lesen(daten[k:k + 1])
    assert alles == [{"typ": "a", "x": [1, 2]}, {"typ": "b"}]


def roh(inhalt):
    return struct.pack("!I", len(inhalt)) + inhalt


@pytest.mark.parametrize("daten", [
    struct.pack("!I", 10 ** 9), roh(b"unsinn"), roh(pickle.dumps({"typ": "hallo"})), roh(zlib.compress(b"[1]")), roh(zlib.compress(b'{"typ": 3}')),
    roh(zlib.compress(b"\xff\xfe")), roh(zlib.compress(b"[" * 15000)), roh(zlib.compress(b" " * 10 ** 7))])
def test_leser_lehnt_ab(daten):
    with pytest.raises(ValueError):
        network.Leser(network.MAX_VOM_CLIENT).lesen(daten)


@pytest.mark.parametrize("roh_json", [b'{"typ":"x","pos":[NaN,0]}', b'{"typ":"x","v":Infinity}', b'{"typ":"x","v":-Infinity}'])
def test_leser_lehnt_nan_und_unendlich_ab(roh_json):
    # NaN/Infinity sind gueltiges JSON fuer json.loads, haben im Spiel aber nichts zu suchen
    daten = roh(zlib.compress(roh_json))
    with pytest.raises(ValueError):
        network.Leser(network.MAX_VOM_CLIENT).lesen(daten)


# ---------------------------------------------------------------- Server
class Runde:
    """Server und Verbindungen in einem Thread."""

    def __init__(self, gegner=()):
        self.server = Spielserver(1, gegner, code="4711", port=0, suchbar=False, bind="127.0.0.1")
        self.offen = []

    def takte(self, n=4):
        for _ in range(n):
            self.server.takt(0.001)

    def roh(self):
        s = socket.create_connection(("127.0.0.1", self.server.port), 5)
        s.settimeout(0.05)
        self.offen.append(s)
        return s

    def dazu(self, name, code="4711", marke=None, **extra):
        s = self.roh()
        s.sendall(network.packen(dict({"typ": "hallo", "version": network.VERSION, "name": name, "code": code, "marke": marke or name}, **extra)))
        self.takte()
        return Client(self, s)


class Client:
    def __init__(self, runde, s):
        self.runde, self.s, self.leser = runde, s, network.Leser(network.MAX_VOM_SERVER)

    def alles(self):
        nachrichten = []
        try:
            while True:
                daten = self.s.recv(10 ** 6)
                if not daten:
                    return nachrichten + [{"typ": "getrennt"}]
                nachrichten += self.leser.lesen(daten)
        except (socket.timeout, ConnectionError):
            return nachrichten

    def typen(self):
        return [n["typ"] for n in self.alles()]

    def __call__(self, typ, **inhalt):
        self.s.sendall(network.packen(dict(inhalt, typ=typ)))
        self.runde.takte()


@pytest.fixture
def runde():
    runden = []

    def f(gegner=()):
        runden.append(Runde(gegner))
        return runden[-1]

    yield f
    for r in runden:
        for s in r.offen:
            s.close()
        for l in list(r.server.leitungen):
            r.server.trennen(l)
        r.server.lauscher.close()


def test_code_und_sperre(runde):
    r = runde()
    for _ in range(5):
        n = r.dazu("Eva", code="0000").alles()
        assert n[0]["typ"] == "nein" and "Code" in n[0]["grund"]
    n = r.dazu("Eva").alles()  # auch der richtige Code hilft jetzt eine Weile nicht
    assert "Zu viele" in n[0]["grund"] and not r.server.menschen


def test_ohne_anmeldung_geht_nichts(runde):
    r = runde()
    s = r.roh()
    s.sendall(network.packen({"typ": "start"}))
    r.takte()
    assert s.recv(100) == b"" and not r.server.leitungen


def test_verschiedene_versionen(runde):
    assert "Versionen" in runde().dazu("Eva", version=99).alles()[0]["grund"]


def test_lobby_voll_und_namen(runde):
    r = runde(["Leicht"] * 3)
    spieler = [r.dazu("Eva", marke="m%i" % k) for k in range(MAX_SPIELER)]
    assert spieler[0].alles()[-1]["spieler"] == ["Eva", "Eva 2", "Eva 3", "Eva 4"]
    assert "voll" in r.dazu("Zu viel").alles()[0]["grund"]
    spieler[1]("start")  # nur der Gastgeber
    assert r.server.zustand == "lobby"


def test_allein_startet_nichts(runde):
    r = runde()
    r.dazu("Eva")("start")
    assert r.server.zustand == "lobby"


@pytest.fixture
def partie(runde):
    r = runde()
    r.a, r.b = r.dazu("Anna"), r.dazu("Ben")
    r.a("start")
    assert r.server.zustand == "zug"
    r.a.alles(), r.b.alles()
    r.game = r.server.game
    return r


def orte(game, art):
    from gameelements import TIERE
    return [float(k) for k in game.passenderOrt(TIERE[art])]


def eigene(game, spieler):
    return [t for t in game.livingThings if t.player == spieler and t.alive]


def test_setzen_und_grenzen(partie):
    r, game = partie, partie.game
    r.a("setzen", art="Hai", pos=orte(game, "Kaninchen"))  # an Land
    r.a("setzen", art="Drache", pos=[100, 100])
    r.a("setzen", art="Kaninchen", pos=[1e9, 0])
    r.a("setzen", art="Kaninchen", pos=[math.pi, "x"])
    assert not eigene(game, 0)
    for _ in range(40):
        r.a("setzen", art="Kaninchen", pos=orte(game, "Kaninchen"))
    from server import TIERE_PRO_KARTE
    assert 0 < len(eigene(game, 0)) <= 3 * TIERE_PRO_KARTE["Kaninchen"]  # hoechstens drei Karten
    vorher = len(eigene(game, 0))
    r.a("zurueck")
    assert len(eigene(game, 0)) == vorher - 1
    assert r.server.leitungen  # unsinnige Wuensche trennen niemanden


def test_fremde_herden_sind_tabu(partie):
    r, game = partie, partie.game
    r.b("setzen", art="Fuchs", pos=orte(game, "Fuchs"))
    fuchs, = eigene(game, 1)
    r.a("evolution", id=fuchs.id)
    r.a("genfluss", id=fuchs.id)
    r.a("mutieren", id=fuchs.id, knoten=[0, 0])
    assert not r.server.menschen[0].karten() and not fuchs.mutationen


def test_freischalten_kostet(partie):
    from server import ALLE_KNOTEN
    from skilltrees import kosten
    r, m = partie, partie.server.menschen[0]
    m.skillpunkte = 1
    for knoten in ALLE_KNOTEN:
        r.a("freischalten", knoten=list(knoten))
    frei = r.game.unlockedMutations[0]
    assert m.skillpunkte == 0 and sum(kosten(k) for k in frei) == 1
    r.a("freischalten", knoten=["quatsch", {}])
    assert r.server.leitungen


def test_erst_wenn_alle_fertig_sind(partie):
    r = partie
    r.a("fertig")
    assert r.server.zustand == "zug" and r.server.frist is not None
    warten = [n for n in r.b.alles() if n["typ"] == "warten"][-1]
    assert warten["auf"] == [1] and 100 < warten["rest"] <= 150
    r.a("setzen", art="Kaninchen", pos=orte(r.game, "Kaninchen"))
    assert not eigene(r.game, 0)  # nicht mehr am Zug
    r.b("fertig")
    assert r.server.zustand == "laeuft"


def test_bedenkzeit(partie):
    r = partie
    r.a("fertig")
    r.server.frist = 0
    r.takte()
    assert "zugende" in r.b.typen() and r.server.zustand == "laeuft"


def test_wer_weg_ist_haelt_nur_kurz_auf_und_darf_wiederkommen(partie):
    r = partie
    r.b("setzen", art="Kaninchen", pos=orte(r.game, "Kaninchen"))
    r.b.s.close()
    r.a("fertig")
    assert r.server.zustand == "zug"
    r.server.menschen[1].wegSeit -= RUECKKEHR + 1
    r.takte()
    assert r.server.zustand == "laeuft"
    assert "läuft schon" in r.dazu("Fremd").alles()[0]["grund"]
    n = r.dazu("Ben").alles()
    assert n[0]["typ"] == "start" and n[0]["du"] == 1
    ganz = next(x for x in n if x.get("ganz"))
    assert len(ganz["steckbriefe"]) == len(ganz["herden"]) == len(r.game.livingThings)


def test_auftrag_der_anderen_bleibt_geheim(partie):
    r = partie
    r.game.auftraege = {0: "Harmonie", 1: "Meeresreich"}
    for m in r.server.menschen:
        r.server.startSenden(m)
    assert "Meeresreich" not in str(r.a.alles()) and "Harmonie" not in str(r.b.alles())


# ---------------------------------------------------------------- Spiegel
def test_spiegel_zeigt_dieselbe_insel(partie):
    """Zweiter Spieler: sieht sich selbst als 0, und alles, was die Anzeigen brauchen, stimmt mit dem Server ueberein."""
    r, game = partie, partie.game
    r.a("setzen", art="Kaninchen", pos=orte(game, "Kaninchen"))
    r.b("setzen", art="Fuchs", pos=orte(game, "Fuchs"))
    r.server.startSenden(r.server.menschen[1])
    spiegel = mehrspieler.SpiegelInsel(1, 1, lambda *a, **k: None)
    for _ in range(2):
        spiegel.addPlayer()

    def abgleichen():
        for n in r.b.alles():
            if n["typ"] == "stand":
                spiegel.uebernehmen(n, pygame.time.get_ticks())
        spiegel.gleiten(10 ** 9)

    abgleichen()
    r.a("fertig")
    r.b("fertig")
    for _ in range(300):
        game.step()
    r.server.standSenden(umwelt=True)
    abgleichen()
    assert {t.id for t in spiegel.livingThings} == {t.id for t in game.livingThings}
    for t in spiegel.livingThings:
        echt = game.getCreatureById(t.id)
        assert (t.desc, t.popGroesse, spiegel.tausch(t.player)) == (echt.desc, int(echt.popGroesse), echt.player)
        assert math.dist(t.getPos(), echt.getPos()) < 0.2
    assert [t.desc for t in eigene(spiegel, 0)] == [t.desc for t in eigene(game, 1)]
    assert spiegel.oekosystem(0)["index"] == pytest.approx(game.oekosystem(1)["index"], abs=1)
    assert abs(spiegel.pflanzen - game.pflanzen).max() < 0.02 and spiegel.frames == game.frames


def test_schluss_und_neue_runde(partie):
    r = partie
    r.game.frames = 10 ** 6
    r.server.partieBeenden()
    ende = r.a.alles()[-1]
    assert ende["typ"] == "ende" and len(ende["punkte"]) == 2
    r.b("nochmal")
    assert r.server.zustand == "ende"  # nur der Gastgeber
    r.a("nochmal")
    assert r.server.zustand == "lobby" and "lobby" in r.b.typen()


def test_verbindung_spielt_mit_echtem_server():
    server = Spielserver(1, ["Leicht"], code="4711", port=0, suchbar=False, bind="127.0.0.1")
    faden = threading.Thread(target=server.laufen)
    faden.start()
    try:
        with pytest.raises(network.NetzFehler, match="Code"):
            network.Verbindung("127.0.0.1", server.port, {"name": "Anna", "code": "1", "marke": "a"})
        v = network.Verbindung("127.0.0.1", server.port, {"name": "Anna", "code": "4711", "marke": "a"})
        v.senden({"typ": "start"})
        typen = []
        for _ in range(200):
            typen += [n["typ"] for n in v.nachrichten()]
            if "zug" in typen:
                break
            pygame.time.wait(25)
        assert typen.index("start") < typen.index("stand") < typen.index("zug")
    finally:
        server.ende = True
        faden.join(10)
    pygame.time.wait(200)
    assert "schluss" in [n["typ"] for n in v.nachrichten()] and not v.offen
    v.schliessen()
    server.lauscher.close()
