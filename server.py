"""Server fuer Mehrspieler-Partien im eigenen Netz. Das Spiel startet ihn selbst ("Mehrspieler" -> "Spiel eröffnen").
Ohne Gastgeber am Bildschirm geht es auch von Hand:

    python server.py --karte 1 --gegner Mittel Schwer      (Karte 0 = grosse Insel, 1 = kleine; Gegner = Computergegner)

Hier laeuft die einzige echte Insel. Die Spieler schicken nur Wuensche ("setze einen Fuchs"), der Server prueft sie und verteilt
den Spielstand. Alles laeuft in einem einzigen Thread: Nachrichten lesen, rechnen, verschicken. Netz-Regeln: network.py."""
import argparse
import base64
import collections
import hmac
import json
import math
import os
import random
import secrets
import selectors
import socket
import sys
import threading
import time
import traceback

os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"  # ohne Fenster und Ton
os.environ["SDL_NO_SIGNAL_HANDLERS"] = "1"  # sonst faengt SDL die Aufforderung zum Beenden (SIGTERM) ab

import numpy as np

import auftraege
import ereignisse
import network
import oekologie
from bots import CHARAKTERE, eingriffeDerBots, erstelleBot
from eingriffe import EINGRIFFE, KRAFT_SEKUNDEN
from entscheidungen import entscheidungFuer, faellig
from gameelements import *
from skilltrees import freischaltbar, kosten

MAX_SPIELER = 4         # Menschen und Computergegner zusammen
TEMPOS = (0, 2, 4, 8)   # wie anzeige.TEMPOSTUFEN
STAND_TAKT = 0.1        # so oft geht der Spielstand an alle, waehrend die Zeit laeuft
STAND_RUHE = 0.4        # ... und waehrend der Zuege
UMWELT_TAKT = 1.0       # Pflanzen, Boden und anderes, was sich langsam aendert
RUECKKEHR = 20          # so lange wartet ein Zug auf jemanden, dessen Verbindung abgebrochen ist
BEDENKZEIT = 150        # so lange haben die letzten noch, wenn der erste seinen Zug beendet hat
FEHLVERSUCHE = 5        # falsche Codes pro Adresse, danach ist sie SPERRZEIT Sekunden lang gesperrt
SPERRZEIT = 60
PUFFER_MAX = 24 * 1024 * 1024  # wer so weit hinterherhinkt, wird getrennt (und darf zurueckkommen)
TIERBILDER = ["Kaninchen", "Fuchs", "Falke", "Bär"]
ART_NR = {art: n for n, art in enumerate(TIERE)}
KARTE_ZU_EREIGNIS = {k.ereignis: k for k in KARTEN_VORHANDEN[UMWELT]}
TIERE_PRO_KARTE = {k.art: k.anz for kat in (LANDTIERE, WASSERTIERE, FLIEGER) for k in KARTEN_VORHANDEN[kat]}


class Ungueltig(ValueError):
    """Der Wunsch eines Spielers geht nicht (mehr)."""


def sauber(text, laenge=14):
    return "".join(c for c in str(text)[:200] if c.isprintable()).strip()[:laenge]


def zahl(wert, von, bis, ganz=False):
    if isinstance(wert, bool) or not isinstance(wert, int if ganz else (int, float)) or not von <= wert <= bis:
        raise Ungueltig("Zahl")  # NaN faellt hier auch durch
    return wert


class Mensch:
    """Ein Platz am Tisch. Er bleibt bestehen, wenn die Verbindung abbricht. Wie Execute und Bot ein "akteur" (entscheidungen.py)."""

    def __init__(self, name, marke):
        self.name, self.marke, self.leitung = name, marke, None
        self.neuePartie()

    def neuePartie(self):
        self.amZug = False
        self.wegSeit = None
        self.kraft = 1.0
        self.skillpunkte = SKILLPUNKTESTART - SKILLPUNKTEPROZUG
        self.entscheidung = None
        self.verbraucht = collections.Counter()  # was in diesem Zug schon ausgespielt wurde
        self.gesetzt = []                        # in diesem Zug gesetzte Herden, zum Zuruecknehmen

    def mutationspunktGeben(self):
        self.skillpunkte += 1

    def karten(self):
        """So viele Karten stecken mindestens hinter dem, was in diesem Zug passiert ist."""
        return sum(math.ceil(n / pro) for (_, pro), n in self.verbraucht.items())

    def verbrauchen(self, was, proKarte):
        self.verbraucht[(was, proKarte)] += 1
        if self.karten() > ANZAHLKARTENSPIELEN:
            self.verbraucht[(was, proKarte)] -= 1
            raise Ungueltig("mehr als %i Karten" % ANZAHLKARTENSPIELEN)

    def bericht(self):
        texte = []
        for (was, pro), n in self.verbraucht.items():
            if n > 0:
                texte.append("setzt %ix %s" % (n, was) if was in TIERE else was if pro == 1 else "%s (%ix)" % (was, n))
        return texte


class Leitung:
    """Eine Verbindung; mensch ist None, bis der Code gestimmt hat."""

    def __init__(self, s, adresse):
        self.s, self.adresse = s, adresse
        self.leser = network.Leser(network.MAX_VOM_CLIENT)
        self.raus = bytearray()
        self.mensch = None
        self.seit = self.gehoert = time.monotonic()
        self.zu = False


class Spielserver:
    def __init__(self, karte=1, gegner=(), code=None, port=network.PORT, suchbar=True, bind="0.0.0.0"):
        self.karte, self.gegner = karte, list(gegner)[:MAX_SPIELER - 1]
        self.code = code or "%04i" % secrets.randbelow(10000)
        self.id = secrets.token_hex(6)
        self.wahl = selectors.DefaultSelector()
        self.leitungen = []
        self.menschen = []          # Plaetze; der erste ist der Gastgeber
        self.fehlversuche = {}      # Adresse -> [Anzahl, gesperrt bis]
        self.zustand = "lobby"      # lobby, laeuft, zug, ende
        self.game = None
        self.ende = False
        self.lauscher = self.lauschen(port, bind)
        self.port = self.lauscher.getsockname()[1]
        self.wahl.register(self.lauscher, selectors.EVENT_READ, self.annehmen)
        if suchbar:
            self.suchantwort()

    # ---------------------------------------------------------------- Netz
    def lauschen(self, port, bind):
        for p in range(port, port + network.PORTS) if port else [0]:
            s = network.einrichten(socket.socket(socket.AF_INET, socket.SOCK_STREAM))
            if os.name != "nt":  # unter Windows koennte sich sonst ein anderes Programm auf denselben Port setzen
                s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind((bind, p))
                s.listen(8)
                s.setblocking(False)
                return s
            except OSError:
                s.close()
        raise OSError("Alle Ports ab %i sind belegt" % port)

    def suchantwort(self):
        s = network.einrichten(socket.socket(socket.AF_INET, socket.SOCK_DGRAM))
        try:
            s.bind(("0.0.0.0", network.SUCHPORT))
        except OSError:  # auf diesem Rechner laeuft schon ein Server: dann eben nur ueber die Adresse
            s.close()
            return
        s.setblocking(False)
        self.wahl.register(s, selectors.EVENT_READ, self.gefragt)

    def gefragt(self, s):
        try:
            daten, absender = s.recvfrom(64)
            if daten == network.SUCHFRAGE and network.imEigenenNetz(absender[0]) and self.menschen:
                s.sendto(json.dumps({"version": network.VERSION, "id": self.id, "name": self.menschen[0].name, "port": self.port,
                                     "spieler": len(self.menschen), "karte": self.karte}).encode(), absender)
        except OSError:
            pass

    def annehmen(self, s):
        try:
            verbindung, (adresse, _) = s.accept()
        except OSError:
            return
        fremde = sum(l.mensch is None for l in self.leitungen)
        if not network.imEigenenNetz(adresse) or fremde >= 8:
            verbindung.close()
            return
        verbindung.setblocking(False)
        network.einrichten(verbindung)
        leitung = Leitung(verbindung, adresse)
        self.leitungen.append(leitung)
        self.wahl.register(verbindung, selectors.EVENT_READ, lambda _: self.lesen(leitung))

    def lesen(self, leitung):
        try:
            daten = leitung.s.recv(65536)
            if not daten:
                return self.trennen(leitung)
            leitung.gehoert = time.monotonic()
            for nachricht in leitung.leser.lesen(daten):
                if leitung.zu:
                    return
                self.verarbeiten(leitung, nachricht)
        except BlockingIOError:
            pass
        except (OSError, ValueError):
            self.trennen(leitung)

    def senden(self, mensch, nachricht):
        if mensch.leitung is not None:
            self.schicken(mensch.leitung, network.packen(nachricht))

    def anAlle(self, nachricht):
        daten = network.packen(nachricht)
        for m in self.menschen:
            if m.leitung is not None:
                self.schicken(m.leitung, daten)

    def schicken(self, leitung, daten):
        if len(leitung.raus) + len(daten) > PUFFER_MAX:
            return self.trennen(leitung)
        leitung.raus += daten
        self.abschicken(leitung)

    def abschicken(self, leitung):
        if leitung.zu or not leitung.raus:
            return
        try:
            n = leitung.s.send(leitung.raus)
            del leitung.raus[:n]
        except BlockingIOError:
            pass
        except OSError:
            self.trennen(leitung)

    def trennen(self, leitung):
        if leitung.zu:
            return
        leitung.zu = True
        self.wahl.unregister(leitung.s)
        leitung.s.close()
        self.leitungen.remove(leitung)
        m = leitung.mensch
        if m is None or m.leitung is not leitung:
            return
        m.leitung, m.wegSeit = None, time.monotonic()
        if self.zustand == "lobby":
            self.menschen.remove(m)
            self.lobbySenden()
        else:
            self.info("%s ist nicht mehr verbunden" % m.name)
            self.wartenSenden()

    def info(self, text):
        self.anAlle({"typ": "info", "text": text})

    # ---------------------------------------------------------------- Beitreten
    def verarbeiten(self, leitung, nachricht):
        typ = nachricht["typ"]
        if leitung.mensch is None:
            if typ != "hallo":
                raise ValueError("erst anmelden")
            return self.anmelden(leitung, nachricht)
        if typ == "ping":
            return
        try:
            self.wunsch(leitung.mensch, typ, nachricht)
        except (Ungueltig, KeyError, TypeError, IndexError, AttributeError, ValueError, OverflowError) as e:
            print("Wunsch von %s abgelehnt: %s %r" % (leitung.mensch.name, typ, e))
            self.ichSenden(leitung.mensch)  # die Anzeige soll wieder stimmen

    def ablehnen(self, leitung, grund):
        self.schicken(leitung, network.packen({"typ": "nein", "grund": grund}))
        self.trennen(leitung)

    def anmelden(self, leitung, n):
        jetzt = time.monotonic()
        versuche = self.fehlversuche.setdefault(leitung.adresse, [0, 0])
        if jetzt < versuche[1]:
            return self.ablehnen(leitung, "Zu viele falsche Codes. Warte eine Minute.")
        if n.get("version") != network.VERSION:
            return self.ablehnen(leitung, "Ihr habt verschiedene Versionen des Spiels")
        if not hmac.compare_digest(str(n.get("code", "")).encode(), self.code.encode()):
            versuche[0] += 1
            if versuche[0] >= FEHLVERSUCHE:
                versuche[:] = [0, jetzt + SPERRZEIT]
            return self.ablehnen(leitung, "Der Code stimmt nicht")
        versuche[0] = 0
        name, marke = sauber(n.get("name", "")) or "Gast", sauber(n.get("marke", ""), 32)
        mensch = next((m for m in self.menschen if marke and m.marke == marke), None) \
            or next((m for m in self.menschen if m.leitung is None and m.name == name), None)
        if mensch is None:
            if self.zustand != "lobby":
                return self.ablehnen(leitung, "Die Partie läuft schon")
            if len(self.menschen) >= MAX_SPIELER:
                return self.ablehnen(leitung, "Das Spiel ist schon voll")
            namen, basis, n = {m.name for m in self.menschen}, name, 2
            while name in namen:
                name, n = "%s %i" % (basis, n), n + 1
            mensch = Mensch(name, marke)
            self.menschen.append(mensch)
        elif mensch.leitung is not None:  # dieselbe Person mit neuer Verbindung: die alte ist tot
            alte, mensch.leitung = mensch.leitung, None
            self.trennen(alte)
        leitung.mensch, mensch.leitung, mensch.wegSeit, mensch.marke = mensch, leitung, None, marke
        if self.zustand == "lobby":
            self.lobbySenden()
        else:
            self.startSenden(mensch)
            self.info("%s ist wieder da" % mensch.name)
            self.wartenSenden()

    def lobbySenden(self):
        platz = MAX_SPIELER - len(self.menschen)
        for n, m in enumerate(self.menschen):
            self.senden(m, {"typ": "lobby", "spieler": [x.name for x in self.menschen], "du": n, "karte": self.karte,
                            "gegner": self.gegner[:platz], "code": self.code, "adresse": network.eigeneAdresse(), "port": self.port})

    # ---------------------------------------------------------------- Wuensche der Spieler
    def wunsch(self, m, typ, n):
        gastgeber = m is self.menschen[0]
        if typ == "start":
            if gastgeber and self.zustand == "lobby" and len(self.menschen) + len(self.gegner) >= 2:
                self.partieStarten()
        elif typ == "nochmal":
            if gastgeber and self.zustand == "ende":
                self.zurLobby()
        elif typ == "tschuess":
            self.trennen(m.leitung)
            m.wegSeit = -math.inf  # kommt nicht gleich wieder: niemand muss warten
        elif self.game is None or self.zustand == "ende":
            return
        elif typ == "pause":
            self.pause = not self.pause
            self.info("%s %s" % (m.name, "hat angehalten" if self.pause else "lässt die Zeit weiterlaufen"))
            self.standSenden()
        elif typ == "tempo":
            if gastgeber and n["wert"] in TEMPOS[1:]:
                self.tempo, self.pause = n["wert"], False
                self.standSenden()
        elif typ == "freischalten":
            knoten = tuple(n["knoten"])
            frei = self.game.unlockedMutations[self.menschen.index(m)]
            if knoten in ALLE_KNOTEN and freischaltbar(knoten, frei) and kosten(knoten) <= m.skillpunkte:
                m.skillpunkte -= kosten(knoten)
                self.game.unlockMutation(knoten, self.menschen.index(m))
            self.ichSenden(m)
        elif typ == "eingreifen":
            pos = self.ort(n["pos"])
            if n["name"] in EINGRIFFE and self.zustand == "laeuft" and not self.pause and m.kraft >= 1:
                getroffen = self.game.eingreifen(n["name"], pos, self.menschen.index(m))
                if getroffen or n["name"] != "Locken":
                    m.kraft -= 1
        elif not m.amZug:
            raise Ungueltig("nicht am Zug")
        elif typ == "fertig":
            self.zugFertig(m)
        elif typ == "entscheidung":
            e = m.entscheidung
            if e:
                wahl = e["wahl"][zahl(n["wahl"], 0, len(e["wahl"]) - 1, True)]
                m.entscheidung = None
                wahl[2](m)
            self.nachAktion(m)
        else:
            self.karteSpielen(m, typ, n)
            self.nachAktion(m)

    def ort(self, pos):
        x, y = pos
        return zahl(x, 0, self.game.tilenbrx * 16 - 0.01), zahl(y, 0, self.game.tilenbry * 16 - 0.01)

    def eigeneHerde(self, nr, herdenId):
        herde = self.game.getCreatureById(zahl(herdenId, 0, 10 ** 12, True))
        if herde is None or herde.player != nr or not herde.alive:
            raise Ungueltig("keine eigene Herde")
        return herde

    def karteSpielen(self, m, typ, n):
        nr, game = self.menschen.index(m), self.game
        if typ == "setzen":
            klasse, pos = TIERE[n["art"]], self.ort(n["pos"])
            terrain, gueltig = game.getTerrain(pos), klasse.basestats["ValidTerrains"]
            if not (gueltig == "all" or terrain in gueltig) or SWIMIN[terrain] > klasse.basestats["Swim"]:
                raise Ungueltig("falsches Gelaende")
            m.verbrauchen(klasse.desc, TIERE_PRO_KARTE[klasse.desc])
            m.gesetzt.append(game.addCreature(klasse, pos, nr))
        elif typ == "zurueck":
            herde = m.gesetzt.pop()
            if herde.alive and herde in game.livingThings:
                game.zuruecknehmen(herde)
                m.verbraucht[(herde.desc, TIERE_PRO_KARTE[herde.desc])] -= 1
        elif typ == "mutieren":
            herde = self.eigeneHerde(nr, n["id"])
            m.verbrauchen("Mutiere", Mutate.targetNbr)
            game.mutate(herde.id, nr, tuple(n["knoten"]))
        elif typ == "evolution":
            herde = self.eigeneHerde(nr, n["id"])
            m.verbrauchen("Evolutionsschub", Evolutionsschub.targetNbr)
            game.evolutionsschub(herde.id, nr)
        elif typ == "genfluss":
            herde = self.eigeneHerde(nr, n["id"])
            m.verbrauchen("Genfluss", Genfluss.targetNbr)
            game.genfluss(herde.id, nr)
        elif typ == "umwelt":
            karte = KARTE_ZU_EREIGNIS[n["name"]]
            ziel = None
            if karte.targeting == "TILE":
                x, y = n["ziel"]
                ziel = [(zahl(x, -99, game.tilenbrx + 99, True), zahl(y, -99, game.tilenbry + 99, True))]
            m.verbrauchen(karte.desc, 1)
            EVENTS[n["name"]](game, ziel)
        else:
            raise Ungueltig("unbekannt")
        if typ not in ("setzen", "zurueck"):
            m.gesetzt.clear()

    def nachAktion(self, m):
        self.game.toteEntfernen()
        self.ichSenden(m)
        self.standSenden(umwelt=True)

    # ---------------------------------------------------------------- Partie
    def partieStarten(self):
        self.gegner = self.gegner[:MAX_SPIELER - len(self.menschen)]
        self.game = Game(self.karte)
        self.game.wildtiereAussetzen()
        self.game.ereignisse = ereignisse.planen(self.game.runden)
        self.bots = []
        for m in self.menschen:
            m.neuePartie()
            self.game.addPlayer()
        for charakter, staerke in zip(random.sample(CHARAKTERE, len(self.gegner)), self.gegner):
            bot = erstelleBot(self.game, len(self.menschen) + len(self.bots), staerke, charakter)
            bot.log = []
            self.bots.append(bot)
        self.anzahl = len(self.menschen) + len(self.bots)
        self.punkte = [0] * self.anzahl
        self.verlauf = [list(self.punkte)]
        self.artenVerlauf = [[] for _ in range(self.anzahl)]
        self.gehalten, self.bonus = [0] * self.anzahl, [0] * self.anzahl
        self.log = [[] for _ in range(self.anzahl)]
        self.tempo, self.pause = 4, False
        self.guthaben = 0.0
        self.meldungen, self.vereinigt = [], set()
        self.gesendet = {}          # Herden-ID -> Steckbrief, den alle schon haben
        self.gelaende = {}          # Feld -> geaendertes Gelaende, das alle schon haben
        self.gelaendeStand = self.game.gelaendeStand
        self.standZeit = self.umweltZeit = 0
        self.zustand = "laeuft"
        for m in self.menschen:
            self.startSenden(m)
        self.zugBeginn()

    def zurLobby(self):
        self.game, self.zustand = None, "lobby"
        self.menschen = [m for m in self.menschen if m.leitung is not None]
        for m in self.menschen:
            m.neuePartie()
        self.lobbySenden()

    def zugBeginn(self):
        self.zustand, self.frist = "zug", None
        self.log = [m.bericht() for m in self.menschen] + [b.log for b in self.bots]
        for nr, m in enumerate(self.menschen):
            m.amZug = True
            m.verbraucht.clear()
            m.gesetzt = []
            m.skillpunkte += SKILLPUNKTEPROZUG
            m.entscheidung = entscheidungFuer(self.game, nr) if faellig(self.game.runde()) else None
        self.standSenden(umwelt=True)
        for m in self.menschen:
            self.ichSenden(m)
            self.zugSenden(m)
        self.wartenSenden()

    def zugSenden(self, m):
        e = m.entscheidung
        self.senden(m, {"typ": "zug", "log": self.log, "karten": m.karten(), "entscheidung": e and {
            "tier": e["tier"], "titel": e["titel"], "text": e["text"], "bilder": e.get("bilder"), "wahl": [w[:2] for w in e["wahl"]]}})

    def zugFertig(self, m):
        m.amZug, m.entscheidung = False, None
        if self.frist is None and any(x.amZug for x in self.menschen):
            self.frist = time.monotonic() + BEDENKZEIT
        self.wartenSenden()

    def zuegePruefen(self):
        """Weiter geht es, wenn alle fertig sind, zu lange brauchen oder nicht mehr da sind."""
        jetzt = time.monotonic()
        for m in self.menschen:
            weg = m.leitung is None and jetzt - m.wegSeit > RUECKKEHR
            if m.amZug and not self.pause and (weg or self.frist is not None and jetzt > self.frist):
                self.senden(m, {"typ": "zugende"})
                self.zugFertig(m)
        if any(m.amZug for m in self.menschen) or all(m.leitung is None for m in self.menschen):
            return
        for bot in self.bots:
            bot.log = bot.zugMachen()
        self.game.toteEntfernen()
        self.zustand = "laeuft"
        self.guthaben, self.schrittZeit = 0.0, jetzt
        self.standSenden(umwelt=True)

    def wartenSenden(self):
        if self.zustand == "zug":
            self.anAlle({"typ": "warten", "auf": [n for n, m in enumerate(self.menschen) if m.amZug],
                         "rest": None if self.frist is None else max(0, int(self.frist - time.monotonic()))})

    def rechnen(self):
        """So viele Schritte, wie seit dem letzten Mal vergangen sind, hoechstens 50 ms am Stueck."""
        jetzt = time.monotonic()
        vergangen, self.schrittZeit = jetzt - self.schrittZeit, jetzt
        if self.pause:
            return
        self.guthaben = min(self.guthaben + vergangen * FPSGAME * self.tempo, FPSGAME * self.tempo / 4)
        while self.guthaben >= 1 and self.zustand == "laeuft" and time.monotonic() - jetzt < 0.05:
            self.guthaben -= 1
            self.schritt()

    def schritt(self):
        game = self.game
        game.step()
        self.vereinigt |= game.vereinigt
        for m in self.menschen:
            m.kraft = min(KRAFT_MAX, m.kraft + 1 / (KRAFT_SEKUNDEN * FPSGAME))
        eingriffeDerBots(game, self.bots)
        if game.frames % (FPSGAME * SEKUNDENPUNKTE) == 0:
            self.werten()
        if auftraege.wirdGezaehlt(game.frames, game.runden):
            for spieler in range(self.anzahl):
                self.gehalten[spieler] += auftraege.pruefen(game, spieler)[0]
        if game.frames >= FPSGAME * SEKUNDENZUG * game.runden:
            self.partieBeenden()
        elif game.frames % (FPSGAME * SEKUNDENZUG) == 0:
            self.zugBeginn()

    def werten(self):
        arten = []
        for spieler, p in enumerate(self.game.getpoints(self.anzahl, POINTS)):
            self.punkte[spieler] += p
            faktor = self.game.oekosystem(spieler)["faktor"]
            anteile = oekologie.anteile(self.game.artenwerte(spieler, POINTS))
            arten.append({art: round(float(w * faktor), 1) for art, w in anteile.items()})
            self.artenVerlauf[spieler].append(arten[-1])
        self.verlauf.append(self.runde(self.punkte))
        self.standSenden(umwelt=True)
        self.anAlle({"typ": "wertung", "punkte": self.verlauf[-1], "arten": arten})

    @staticmethod
    def runde(werte):
        return [round(float(w), 1) for w in werte]

    def partieBeenden(self):
        self.zustand = "ende"
        self.bonus = [auftraege.bonus(p, n) for p, n in zip(self.punkte, self.gehalten)]
        self.punkte = [p + b for p, b in zip(self.punkte, self.bonus)]
        self.verlauf.append(self.runde(self.punkte))
        self.standSenden(umwelt=True)
        self.anAlle(self.endeNachricht())

    def endeNachricht(self):
        return {"typ": "ende", "punkte": self.runde(self.punkte), "bonus": self.runde(self.bonus), "gehalten": self.gehalten,
                "auftraege": sorted(self.game.auftraege.items())}

    # ---------------------------------------------------------------- Spielstand verschicken
    def startSenden(self, m):
        """Alles, was jemand braucht, um (wieder) einzusteigen."""
        spieler = [{"name": x.name, "tier": TIERBILDER[n], "ki": None} for n, x in enumerate(self.menschen)]
        spieler += [{"name": b.charakter["name"], "tier": b.charakter["tier"], "ki": b.staerke, "spruch": b.charakter["spruch"]} for b in self.bots]
        self.senden(m, {"typ": "start", "du": self.menschen.index(m), "karte": self.karte, "spieler": spieler, "runden": self.game.runden,
                        "verlauf": self.verlauf, "arten": self.artenVerlauf, "punkte": self.runde(self.punkte), "amZug": m.amZug,
                        "gastgeber": m is self.menschen[0]})
        self.standSenden(umwelt=True)  # erst alle auf denselben Stand bringen, dann bekommt der Neue ihn ganz
        self.senden(m, dict(self.herdenDaten(), typ="stand", nots=[], ganz=True, steckbriefe=list(self.gesendet.values()),
                            umwelt=self.umweltDaten(list(self.gelaende.items()))))
        self.ichSenden(m)
        if m.amZug:
            self.zugSenden(m)
        if self.zustand == "ende":
            self.senden(m, self.endeNachricht())

    def ichSenden(self, m):
        """Was nur diesen Spieler etwas angeht."""
        if self.game is None:
            return
        nr = self.menschen.index(m)
        self.senden(m, {"typ": "ich", "punkte": m.skillpunkte, "frei": self.game.unlockedMutations[nr], "gehalten": self.gehalten[nr],
                        "auftrag": self.game.auftraege.get(nr)})

    @staticmethod
    def steckbrief(t):
        """Was sich an einer Herde nur selten aendert."""
        return [t.id, ART_NR[t.desc], t.player, [round(float(g), 2) for g in t.gene], list(t.mutationen), t.unterart, t.generation]

    def herdenDaten(self):
        f, zeilen = self.game.frames, []
        for t in self.game.livingThings:
            opfer = t.opferImAuge
            merkmale = (t.imFlug | 2 * (f < t.krankBis) | 4 * (f < t.verstecktBis) | 8 * bool(t.hunt) | 16 * bool(t.symbiose)
                        | 32 * (f < t.fluchtBis))
            zeilen.append([t.id, round(float(t.posx), 1), round(float(t.posy), 1), int(t.angle) % 360, int(t.popGroesse),
                           round(float(t.hunger), 2), int(merkmale), -1 if opfer is None or not opfer.alive else opfer.id,
                           round(float(t.enge), 2), round(float(t.selten), 2), round(float(t.speedMultEssen), 2),
                           round(float(t.speedMultTerrain), 2)])
        return {"f": f, "herden": zeilen, "tempo": self.tempo, "pause": self.pause, "kraft": [round(m.kraft, 2) for m in self.menschen],
                "laeuft": self.zustand == "laeuft"}

    def gelaendeAenderungen(self):
        """[(Feld, Gelaende)], was sich seit dem letzten Mal geaendert hat."""
        game = self.game
        if game.gelaendeStand == self.gelaendeStand:
            return []
        self.gelaendeStand = game.gelaendeStand
        neu = []
        for x in range(game.tilenbrx):
            for y in range(game.tilenbry):
                jetzt = list(game.tileMatrix[x][y]["Terrain"])
                if jetzt != self.gelaende.get((x, y), self.urspruenglich(x, y)):
                    self.gelaende[(x, y)] = jetzt
                    neu.append(((x, y), jetzt))
        return neu

    def urspruenglich(self, x, y):
        if getattr(self, "ursprungKarte", None) != self.karte:
            self.ursprungKarte, frisch = self.karte, Game(self.karte)
            self.ursprung = [[list(feld["Terrain"]) for feld in spalte] for spalte in frisch.tileMatrix]
        return self.ursprung[x][y]

    @staticmethod
    def feld(matrix, faktor):
        return base64.b64encode(np.clip(np.round(matrix * faktor), 0, 255).astype(np.uint8).tobytes()).decode()

    def umweltDaten(self, gelaende):
        g = self.game
        naechstes = ereignisse.vorhersage(g)
        return {"pflanzen": self.feld(g.pflanzen, 60), "boden": self.feld(g.boden, 100), "aas": sorted(g.aasFelder),
                "gelaende": gelaende, "naechstes": naechstes and [g.runde() + naechstes[1], naechstes[0]], "verlauf": g.ereignisVerlauf,
                "baue": [[b["pos"], b["art"], b["spieler"], b["entstanden"]] for b in g.baue],
                "schutz": [[*s["rect"], s["bis"]] for s in g.schutzgebiete],
                "wetter": [[m.effectType, m.starttime, m.duration, getattr(m, "amount", None)] for m in g.modifiers],
                "voll": {a: round(float(v), 3) for a, v in g.ueberfuellt.items()}, "wege": sorted(g.wege.items()),
                "seit": [[s, a, f] for (s, a), f in g.lebtSeit.items()], "welle": getattr(g, "letzteWelleRunde", -1),
                "tode": [[s, a, dict(c)] for (s, a), c in g.tode.items() if s >= 0]}

    def standSenden(self, umwelt=False):
        jetzt = time.monotonic()
        self.standZeit = jetzt
        self.meldungen += self.game.retrieveNotifications()
        steckbriefe = []
        lebend = set()
        for t in self.game.livingThings:
            s = self.steckbrief(t)
            lebend.add(t.id)
            if self.gesendet.get(t.id) != s:
                self.gesendet[t.id] = s
                steckbriefe.append(s)
        for alt in self.gesendet.keys() - lebend:
            del self.gesendet[alt]
        stand = dict(self.herdenDaten(), typ="stand", steckbriefe=steckbriefe, nots=self.meldungen, vereinigt=sorted(self.vereinigt))
        if umwelt or jetzt - self.umweltZeit > UMWELT_TAKT:
            self.umweltZeit = jetzt
            stand["umwelt"] = self.umweltDaten(self.gelaendeAenderungen())
        self.meldungen, self.vereinigt = [], set()
        self.anAlle(stand)

    # ---------------------------------------------------------------- Hauptschleife
    def takt(self, warten=0.005):
        """Ein Durchlauf: Nachrichten, Rechnen, Verschicken."""
        for leitung in list(self.leitungen):
            maske = selectors.EVENT_READ | (selectors.EVENT_WRITE if leitung.raus else 0)
            if self.wahl.get_key(leitung.s).events != maske:
                self.wahl.modify(leitung.s, maske, self.wahl.get_key(leitung.s).data)
        for schluessel, ereignis in self.wahl.select(warten if self.zustand == "laeuft" else 0.03):
            leitung = next((l for l in self.leitungen if l.s is schluessel.fileobj), None)
            if leitung is not None and ereignis & selectors.EVENT_WRITE:
                self.abschicken(leitung)
            if ereignis & selectors.EVENT_READ and (leitung is None or not leitung.zu):
                schluessel.data(schluessel.fileobj)
        jetzt = time.monotonic()
        for leitung in list(self.leitungen):
            if jetzt - leitung.gehoert > network.STILLE or leitung.mensch is None and jetzt - leitung.seit > 5:
                self.trennen(leitung)
        if self.zustand == "laeuft":
            if any(m.leitung for m in self.menschen):
                self.rechnen()
            else:
                self.schrittZeit = jetzt  # niemand da: die Zeit steht
        elif self.zustand == "zug":
            self.zuegePruefen()
        if self.game is not None and jetzt - self.standZeit > (STAND_TAKT if self.zustand == "laeuft" and not self.pause else STAND_RUHE):
            self.standSenden()
        elif self.game is None and jetzt - getattr(self, "pingZeit", 0) > network.PING:
            self.pingZeit = jetzt
            self.anAlle({"typ": "ping"})

    def laufen(self):
        try:
            while not self.ende:
                self.takt()
        except Exception:
            traceback.print_exc()
        finally:
            self.anAlle({"typ": "schluss"})
            for leitung in list(self.leitungen):
                self.trennen(leitung)


def aufElternWarten(server):
    """Vom Spiel gestartet: ist das Spiel weg (die Eingabe zu), hoert auch der Server auf."""
    try:
        sys.stdin.buffer.read()
    finally:
        server.ende = True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Server fuer Thingymution im eigenen Netz")
    parser.add_argument("--karte", type=int, default=1, choices=(0, 1), help="0 = grosse Insel, 1 = kleine Insel")
    parser.add_argument("--gegner", nargs="*", default=[], choices=["Leicht", "Mittel", "Schwer", "Experte"], help="Computergegner")
    parser.add_argument("--vomSpiel", action="store_true", help=argparse.SUPPRESS)
    argumente = parser.parse_args()
    server = Spielserver(argumente.karte, argumente.gegner)
    if argumente.vomSpiel:
        print("BEREIT %i %s" % (server.port, server.code), flush=True)
        threading.Thread(target=aufElternWarten, args=(server,), daemon=True).start()
    else:
        print("Adresse: %s, Code: %s. Wer zuerst beitritt, startet die Partie. Ende mit Strg+C."
              % (network.eigeneAdresse() or "unbekannt", server.code), flush=True)
    try:
        server.laufen()
    except KeyboardInterrupt:
        pass
