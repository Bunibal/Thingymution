"""Mehrspieler im eigenen Netz, Seite der Spieler: Spiele finden, eroeffnen und beitreten, und die Partie selbst.

Die echte Insel gibt es nur auf dem Server (server.py). Hier steht ein Spiegel davon (SpiegelInsel): ein Game, das nicht selbst
rechnet, sondern sich nach den Nachrichten richtet und eigene Aktionen als Wuensche weiterschickt. Darum funktionieren alle
Anzeigen genauso wie allein. Jeder Spieler sieht sich selbst als Spieler 0: tausch() vertauscht die eigene Nummer mit der 0.
Execute (client.py) erbt von MehrspielerMixin."""
import base64
import collections
import math
import os
import random
import secrets
import subprocess
import sys
import threading

import numpy as np
import pygame

import einstellungen
import network
import toene
from Bildermusicsounds import *
from gameclass import Modifier, TempModifier
from gameelements import *
from gameconstants import *
from widgets import ButtonNormal, TextFeld

SERVER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "server.py")
ARTNAMEN = list(TIERE)
IMMER = 10 ** 12        # "bis" fuer Zustaende, die der Server als wahr meldet
MARKE = secrets.token_hex(12)  # daran erkennt der Server dieses Programm wieder, wenn die Verbindung abbricht
NEUVERSUCH = 25000      # so lange (ms) wird nach einem Abbruch versucht, wieder hineinzukommen
FARBEN = list(FARBENSPIELER)
INSELNAMEN = {1: "Kleine Insel", 0: "Große Insel"}


class Mitspieler:
    """Mensch oder Computergegner auf dem Server; hat, was die Anzeigen von einem Bot brauchen."""

    def __init__(self, nr, daten):
        self.player, self.staerke = nr, daten["ki"]
        self.kurz = daten["name"]
        self.name = "%s (%s)" % (self.kurz, self.staerke) if self.staerke else self.kurz
        self.charakter = {"name": self.kurz, "tier": daten["tier"], "spruch": daten.get("spruch") or "Viel Glück!"}


class GesetzteHerde:
    """Platzhalter fuer eine Herde, die gerade erst zum Server unterwegs ist (nur zum Zuruecknehmen)."""

    def __init__(self, art):
        self.desc = art


class SpiegelInsel(Game):
    def __init__(self, mapNr, ich, schicken):
        Game.__init__(self, mapNr)
        self.ich, self.schicken = ich, schicken
        self.nachId = {}
        self.bereit = False     # erst nach dem ersten vollstaendigen Stand
        self.standZeit, self.dauer = 0, 100

    def tausch(self, nr):
        return 0 if nr == self.ich else self.ich if nr == 0 else nr

    # ---------------------------------------------------------------- Eigene Aktionen: nur weiterschicken
    def addCreature(self, type, startpos, player=-1, startangle=None, info=None, eltern=None):
        self.schicken("setzen", art=type.desc, pos=[float(startpos[0]), float(startpos[1])])
        return GesetzteHerde(type.desc)

    def zuruecknehmen(self, herde):
        self.schicken("zurueck")

    def mutate(self, creatureId, player, wahl=None):
        self.schicken("mutieren", id=creatureId, knoten=wahl)

    def evolutionsschub(self, creatureId, player):
        self.schicken("evolution", id=creatureId)

    def genfluss(self, creatureId, player, radius=0):
        self.schicken("genfluss", id=creatureId)

    def unlockMutation(self, skilltreepos, playerNbr):
        self.schicken("freischalten", knoten=skilltreepos)

    def ereignisKarte(self, name, ziele):
        self.schicken("umwelt", name=name, ziel=ziele and ziele[0])

    def eingreifen(self, name, pos, spieler, radius=110):
        self.schicken("eingreifen", name=name, pos=[float(pos[0]), float(pos[1])])
        return sum(t.player == 0 and math.dist(t.getPos(), pos) < radius and t.erreichbar(pos) for t in self.livingThings)

    # ---------------------------------------------------------------- Stand vom Server uebernehmen
    def uebernehmen(self, n, jetzt):
        """Ein neuer Stand. Gibt die geaenderten Gelaendefelder zurueck."""
        if n.get("ganz"):
            self.nachId, self.bereit = {}, True
        if not self.bereit:
            return []
        self.frames = n["f"]
        for s in n["steckbriefe"]:
            self.steckbrief(s)
        self.dauer = min(300, max(40, jetzt - self.standZeit))
        self.standZeit = jetzt
        herden = []
        for z in n["herden"]:
            t = self.nachId.get(z[0])
            if t is not None:
                self.bewegen(t, z)
                herden.append(t)
        self.livingThings = herden
        da = {t.id for t in herden}
        for herdenId in [i for i in self.nachId if i not in da]:
            self.nachId.pop(herdenId).alive = False
        for t in herden:
            t.opferImAuge = self.nachId.get(t.opferId)
        self.herdenNachArt = {}
        for t in herden:
            self.herdenNachArt.setdefault(t.desc, []).append(t)
        self.vereinigt = set(n.get("vereinigt", ()))
        return self.umwelt(n["umwelt"]) if "umwelt" in n else []

    def steckbrief(self, s):
        herdenId, art, spieler, gene, mutationen, unterart, generation = s
        t = self.nachId.get(herdenId)
        if t is None:
            t = TIERE[ARTNAMEN[art]](self, (0, 0), 0)
            self.tileMatrix[0][0]["Lebewesen"].clear()
            t.id, t.neu = herdenId, True
            self.nachId[herdenId] = t
        t.player, t.gene, t.unterart, t.generation = self.tausch(spieler), gene, unterart, generation
        if t.mutationen != mutationen:
            t.mutationen, t.mutierteStats, t.faehigkeiten = [], {}, set()
            for name in mutationen:
                t.addMutation(MUTATION_NACH_NAME[name])
        t.updateStats()

    def bewegen(self, t, z):
        _, x, y, winkel, t.popGroesse, t.hunger, merkmale, t.opferId, t.enge, t.selten, t.speedMultEssen, t.speedMultTerrain = z
        t.ziel = (x, y)
        t.von = (x, y) if t.neu or math.dist(t.getPos(), t.ziel) > 120 else t.getPos()
        t.neu = False
        t.posx, t.posy = t.von
        t.tile, t.terrain = getTile(t.ziel), self.getTerrain(t.ziel)
        t.changeAngle(winkel, True)
        t.imFlug, t.hunt, t.symbiose = bool(merkmale & 1), bool(merkmale & 8), bool(merkmale & 16)
        t.krankBis, t.verstecktBis, t.fluchtBis = (IMMER if merkmale & bit else -1 for bit in (2, 4, 32))

    def gleiten(self, jetzt):
        """Zwischen zwei Staenden laufen die Herden gleichmaessig weiter statt zu springen."""
        f = min(1.0, (jetzt - self.standZeit) / self.dauer)
        for t in self.livingThings:
            t.posx = t.von[0] + (t.ziel[0] - t.von[0]) * f
            t.posy = t.von[1] + (t.ziel[1] - t.von[1]) * f

    def umwelt(self, u):
        form = (self.tilenbrx, self.tilenbry)
        self.pflanzen = np.frombuffer(base64.b64decode(u["pflanzen"]), np.uint8).reshape(form) / 60
        self.boden = np.frombuffer(base64.b64decode(u["boden"]), np.uint8).reshape(form) / 100
        self.aasFelder = {tuple(f) for f in u["aas"]}
        for (x, y), terrain in u["gelaende"]:
            self.tileMatrix[x][y]["Terrain"] = terrain
            self._feldNeu(x, y)
        self.ereignisse = {u["naechstes"][0]: u["naechstes"][1]} if u["naechstes"] else {}
        self.ereignisVerlauf = [tuple(e) for e in u["verlauf"]]
        self.baue = [{"pos": tuple(pos), "art": art, "spieler": self.tausch(s), "entstanden": f} for pos, art, s, f in u["baue"]]
        self.schutzgebiete = [{"rect": pygame.Rect(s[:4]), "bis": s[4]} for s in u["schutz"]]
        self.modifiers = [Modifier(art, start, dauer) if betrag is None else
                          TempModifier(start, dauer, betrag, (0, 0, self.tilenbrx, self.tilenbry)) for art, start, dauer, betrag in u["wetter"]]
        self.ueberfuellt = collections.Counter(u["voll"])
        self.wege = {self.tausch(s): weg for s, weg in u["wege"]}
        self.lebtSeit = {(self.tausch(s), art): f for s, art, f in u["seit"]}
        self.letzteWelleRunde = u["welle"]
        self.tode = {(self.tausch(s), art): collections.Counter(c) for s, art, c in u["tode"]}
        self.indexCache = {}
        return [tuple(feld) for feld, _ in u["gelaende"]]


class MehrspielerMixin:
    # ---------------------------------------------------------------- Partie: Nachrichten
    def netzSchicken(self, typ, **inhalt):
        self.verbindung.senden(dict(inhalt, typ=typ))

    def tempoJetzt(self):
        return self.netzTempo if self.online else einstellungen.werte["tempo"]

    def netzTakt(self):
        """In jedem Bild einer Partie: Nachrichten verarbeiten, Herden bewegen. NetzFehler, wenn die Partie vorbei ist."""
        nachrichten, self.nachgereicht = self.nachgereicht + self.verbindung.nachrichten(), []
        for n in nachrichten:
            self.netzNachricht(n)
        if not self.verbindung.offen and not self.gameover:
            self.neuVerbinden()
        self.game.gleiten(pygame.time.get_ticks())
        self.gameInfo = self.game.livingThings

    def netzNachricht(self, n):
        if not self.online and self.partieDaten is None and n["typ"] not in ("lobby", "start", "schluss"):
            return  # Spielstand, bevor die eigene Startnachricht da ist
        try:
            getattr(self, "netz_" + n["typ"], lambda n: None)(n)
        except (KeyError, TypeError, ValueError, IndexError, AttributeError) as e:
            print("Unverstaendliche Nachricht vom Server:", n.get("typ"), repr(e))
            raise network.NetzFehler("Der Server schickt etwas Unverständliches") from e

    def netz_lobby(self, n):
        self.lobby = n
        self.zurueckInLobby = True

    def netz_schluss(self, n):
        if self.online and self.gameover:
            return  # die Auswertung darf man noch in Ruhe ansehen
        raise network.NetzFehler("Der Gastgeber hat das Spiel beendet")

    def netz_info(self, n):
        if self.game.bereit:
            self.melden(n["text"], (255, 220, 120))

    def netz_start(self, n):
        """Beginn der Partie, oder nach einem Abbruch wieder hinein."""
        neu = not self.online
        self.game = SpiegelInsel(n["karte"], n["du"], self.netzSchicken)
        for _ in n["spieler"]:
            self.game.addPlayer()
        tausch = self.game.tausch
        self.playerCount = len(n["spieler"])
        self.bots = [Mitspieler(p, n["spieler"][tausch(p)]) for p in range(1, self.playerCount)]
        FARBENSPIELER[:] = [FARBEN[tausch(p)] for p in range(len(FARBEN))]  # jeder hat ueberall dieselbe Farbe
        self.binGastgeber = n["gastgeber"]
        self.mapNr, self.spielRunden = n["karte"], n["runden"]
        self.game.runden = self.spielRunden
        self.punkteVerlauf = [self.umordnen(p) for p in n["verlauf"]]
        self.points = self.umordnen(n["punkte"])
        self.artenVerlauf = self.umordnen(n["arten"])
        self.artenPunkte = []
        for verlauf in self.artenVerlauf:
            summe = {}
            for werte in verlauf:
                for art, w in werte.items():
                    summe[art] = summe.get(art, 0) + w
            self.artenPunkte.append(summe)
        if neu:
            self.partieDaten = n
        elif self.zugpause and not n["amZug"]:
            self.zugpause, self.zugVorbei = False, True  # die anderen haben inzwischen weitergespielt

    def umordnen(self, werte):
        """Liste nach Spielern, mit einem selbst an erster Stelle."""
        return [werte[self.game.tausch(p)] for p in range(self.playerCount)]

    def netz_stand(self, n):
        jetzt = pygame.time.get_ticks()
        felder = self.game.uebernehmen(n, jetzt)
        if not self.game.bereit:
            return
        self.netzTempo, self.angehalten, self.netzLaeuft = n["tempo"], n["pause"], n["laeuft"]
        self.kraft = n["kraft"][self.game.ich]
        for typ, inhalt in n["nots"]:
            self.game.sendNotification(typ, self.notizUebersetzen(inhalt))
        if n.get("ganz") and felder:
            self.gelaendeNachmalen()
        if self.netzLaeuft:
            self.wartenAuf = []
            if self.vergleichMerken:  # die Tiere aus diesem Zug sind jetzt alle da
                self.vergleichMerken = False
                self.zugMerken()
            if jetzt - self.notfallZeit > 500:
                self.notfallZeit = jetzt
                self.notfallSuchen()

    def notizUebersetzen(self, inhalt):
        if inhalt is None:
            return None
        inhalt = dict(inhalt)
        for name in ("spieler", "player"):
            if name in inhalt:
                inhalt[name] = self.game.tausch(inhalt[name])
        if "pos" in inhalt:
            inhalt["pos"] = tuple(inhalt["pos"])
        for name in ("felder", "orte"):
            if name in inhalt:
                inhalt[name] = [tuple(p) for p in inhalt[name]]
        return inhalt

    def netz_ich(self, n):
        self.skilltreePoints = n["punkte"]
        self.freigeschaltet = {tuple(k) for k in n["frei"]}
        self.game.unlockedMutations[0] = list(self.freigeschaltet)
        self.auftragGehalten[0] = n["gehalten"]
        if n["auftrag"]:
            self.game.auftraege[0] = n["auftrag"]

    def netz_wertung(self, n):
        self.bestandMerken()
        self.points = self.umordnen(n["punkte"])
        self.punkteVerlauf.append(list(self.points))
        for spieler, werte in enumerate(self.umordnen(n["arten"])):
            self.artenVerlauf[spieler].append(werte)
            for art, w in werte.items():
                self.artenPunkte[spieler][art] = self.artenPunkte[spieler].get(art, 0) + w
        self.chronik()

    def netz_zug(self, n):
        self.zugDaten = n
        self.botLog = [] if self.game.runde() == 0 else [(b, n["log"][self.game.tausch(b.player)]) for b in self.bots]
        if self.game.runde() == self.spielRunden - 1:
            self.melden("Die letzte Runde beginnt!", (255, 220, 120))
        if self.zugpause and self.zugRunde != self.game.runde():  # der offene Zug ist laengst vorbei, das ist schon der naechste
            self.zugpause, self.zugVorbei = False, True
        self.zugRunde = self.game.runde()
        if not self.zugpause:
            self.zugWartet = True

    def netz_zugende(self, n):
        self.zugWartet, self.zugpause, self.zugVorbei = False, False, True
        self.melden("Deine Bedenkzeit ist um, die anderen spielen weiter", (255, 170, 140))

    def netz_warten(self, n):
        self.wartenAuf = [self.game.tausch(p) for p in n["auf"]]
        self.wartenBis = None if n["rest"] is None else pygame.time.get_ticks() + 1000 * n["rest"]

    def netz_ende(self, n):
        self.points, self.auftragsBonus = self.umordnen(n["punkte"]), self.umordnen(n["bonus"])
        self.auftragGehalten = self.umordnen(n["gehalten"])
        self.game.auftraege = {self.game.tausch(s): name for s, name in n["auftraege"]}
        self.punkteVerlauf.append(list(self.points))
        self.abgerechnet = self.gameover = self.zugVorbei = True
        self.zugWartet = self.zugpause = False

    def netzEntscheidung(self):
        """Die Entscheidung dieses Zuges im Format von entscheidungen.py; gewaehlt wird auf dem Server."""
        e = self.zugDaten["entscheidung"]
        if not e:
            return None
        self.zugDaten["entscheidung"] = None
        e["wahl"] = [(name, text, lambda _, k=k: self.netzSchicken("entscheidung", wahl=k), 0) for k, (name, text) in enumerate(e["wahl"])]
        if not e["bilder"]:
            del e["bilder"]
        return e

    def wartenText(self):
        """Auf wen gerade alle warten, oder None."""
        if not self.online or self.gameover or not self.wartenAuf or 0 in self.wartenAuf and not self.zugpause:
            return None
        rest = "" if self.wartenBis is None else ", noch %i Sekunden" % max(0, (self.wartenBis - pygame.time.get_ticks()) // 1000)
        if self.zugpause:
            return "Alle warten auf dich" + rest if self.wartenAuf == [0] and rest else None
        return "Warte auf %s%s" % (" und ".join(self.bots[p - 1].kurz for p in self.wartenAuf), rest)

    def wartenZeichnen(self):
        text = self.wartenText()
        if text and not self.zugpause:
            self.hinweisLeiste(text)
        elif text:  # im eigenen Zug: oben links
            bild = FONT3B.render(text, 1, TINTE)
            box = bild.get_rect(topleft=(30, 20))
            pygame.draw.rect(self.screen, (255, 206, 150), box.inflate(24, 12), border_radius=14)
            pygame.draw.rect(self.screen, TINTE, box.inflate(24, 12), 2, border_radius=14)
            self.screen.blit(bild, box)

    # ---------------------------------------------------------------- Partie: Ablauf
    def neuVerbinden(self):
        """Nach einem Abbruch (WLAN kurz weg, Deckel zugeklappt): der Platz ist noch frei, einfach wieder hinein."""
        start = pygame.time.get_ticks()
        while pygame.time.get_ticks() - start < NEUVERSUCH:
            self.zeigeText("Verbindung unterbrochen, ich versuche es noch einmal ... (Esc: aufgeben)")
            for event in pygame.event.get():
                self.standardHandling(event)
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    raise network.NetzFehler("Die Verbindung ist abgebrochen")
            try:
                self.verbindung = network.Verbindung(*self.verbindung.ziel, self.hallo)
            except network.NetzFehler:
                pygame.time.wait(700)
                continue
            return  # die Startnachricht kommt mit dem naechsten netzTakt()
        raise network.NetzFehler("Die Verbindung ist abgebrochen")

    def netzPartie(self):
        """Eine Partie von der Startnachricht bis zum Ende. Ergebnis: "menue", "nochmal" (Gastgeber) oder "lobby"."""
        self.online, self.sandbox, self.herausforderung = True, False, None
        self.mapPicture = MAPPICTURES[self.mapNr]
        self.mapFile, self.tilenbr = MAPFILES[self.mapNr]
        self.tilenbrx, self.tilenbry = self.tilenbr
        self.partieSaat = random.randrange(10 ** 9)
        self.endeAuswahl = -1
        self.zumMenue = self.zugpause = self.zurueckInLobby = False
        self.zugBestand = self.zugTode = self.zugDaten = None
        self.botLog = []
        self.netzTempo, self.netzLaeuft = 4, False
        self.zugWartet = self.zugVorbei = self.vergleichMerken = False
        self.zugRunde = -1
        self.wartenAuf, self.wartenBis, self.notfallZeit = [], None, 0
        self.oekoStart()
        self.weltStart()
        self.darstellungStart()
        self.eingriffStart()
        self.einfuehrungStart()
        return self.runGame()

    def netzZug(self):
        """Der eigene Zug, waehrend die anderen ihren machen."""
        self.zugWartet = self.zugVorbei = False
        self.neuerZug()
        if not self.zumMenue and not self.zugVorbei:  # sonst hat der Server den Zug schon beendet
            self.netzSchicken("fertig")
            self.vergleichMerken = True

    # ---------------------------------------------------------------- Server auf diesem Rechner
    def serverStarten(self, karte, gegner):
        """Startet server.py nebenher und gibt (Port, Code) zurueck. Er endet mit diesem Programm, weil dann seine Eingabe zugeht."""
        self.serverBeenden()
        self.serverProzess = subprocess.Popen(
            [sys.executable, SERVER, "--vomSpiel", "--karte", str(karte)] + (["--gegner"] + gegner if gegner else []),
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8", errors="replace",
            env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        bereit = []

        def mitlesen(ausgabe):
            for zeile in ausgabe:
                if zeile.startswith("BEREIT") and not bereit:
                    bereit.append(zeile.split())
                else:
                    print("Server:", zeile.rstrip())

        threading.Thread(target=mitlesen, args=(self.serverProzess.stdout,), daemon=True).start()
        start = pygame.time.get_ticks()
        while not bereit:
            self.uhr.tick(FPSMENU)
            self.zeigeText("Die Insel wird vorbereitet ...")
            for event in pygame.event.get():
                self.standardHandling(event)
            if self.serverProzess.poll() is not None or pygame.time.get_ticks() - start > 40000:
                self.serverBeenden()
                raise network.NetzFehler("Das Spiel ließ sich nicht eröffnen")
        return int(bereit[0][1]), bereit[0][2]

    def serverBeenden(self):
        prozess, self.serverProzess = getattr(self, "serverProzess", None), None
        if prozess is None:
            return
        try:
            prozess.stdin.close()
        except OSError:
            pass
        try:
            prozess.wait(3)
        except subprocess.TimeoutExpired:
            prozess.kill()

    # ---------------------------------------------------------------- Beitreten
    def beitreten(self, adresse, port, code):
        """Vom Beitritt bis zurueck ins Menue: Lobby, Partie, wieder Lobby ..."""
        self.hallo = {"name": einstellungen.werte["name"], "code": code, "marke": MARKE}
        self.online, self.lobby, self.partieDaten, self.nachgereicht = False, None, None, []
        self.zeigeText("Verbinde ...")
        self.verbindung = network.Verbindung(adresse, port, self.hallo)
        try:
            while self.lobbyMenu():
                ergebnis = self.netzPartie()
                if ergebnis == "menue":
                    self.netzSchicken("tschuess")
                    return
                if ergebnis == "nochmal":
                    self.netzSchicken("nochmal")
                self.online, self.partieDaten, self.lobby = False, None, self.lobby if ergebnis == "lobby" else None
        finally:
            self.online = self.zugpause = self.inGame = False
            FARBENSPIELER[:] = FARBEN
            self.verbindung.schliessen()

    def spielen(self, *ziel, eroeffnen=None):
        """beitreten() mit Fehlermeldung; eroeffnen = (Karte, Gegner): vorher hier einen Server starten."""
        try:
            if eroeffnen:
                port, code = self.serverStarten(*eroeffnen)
                ziel = ("127.0.0.1", port, code)
            self.beitreten(*ziel)
        except network.NetzFehler as e:
            toene.spielen("fehler")
            self.zeigeText(str(e))
            pygame.time.wait(2500)
        finally:
            self.serverBeenden()

    # ---------------------------------------------------------------- Menues
    def netzMenue(self, zeichnen, klick, taste=None):
        """Menueschleife: zeichnen() in jedem Bild; endet, sobald klick(pos) oder taste(event) etwas anderes als None ergibt."""
        while True:
            self.uhr.tick(FPSMENU)
            self.menueHintergrund()
            ergebnis = zeichnen()
            pygame.display.flip()
            if ergebnis is not None:
                return ergebnis
            for event in pygame.event.get():
                self.standardHandling(event)
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        return False
                    ergebnis = taste(event) if taste else None
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == pygame.BUTTON_LEFT:
                    ergebnis = klick(event.pos)
                    if ergebnis is not None:
                        toene.spielen("klick")
                if ergebnis is not None:
                    return ergebnis

    def zeile(self, text, y, font=FONT3, farbe=(104, 78, 56)):
        t = font.render(text, 1, farbe)
        self.screen.blit(t, t.get_rect(midtop=(BREITE // 2, y)))

    def mehrspielerMenu(self):
        """Name, offene Spiele im eigenen Netz, selbst eroeffnen oder eine Adresse eingeben."""
        tafel = pygame.Rect(0, 0, 760, 560)
        tafel.center = (BREITE // 2, HOEHE // 2 + 10)
        name = TextFeld((tafel.left + 200, tafel.top + 84), einstellungen.werte["name"], FONT2B, 380, 14)
        eroeffnen = ButtonNormal((tafel.centerx + 10, tafel.bottom - 150), "Spiel eröffnen")
        adresse = ButtonNormal((tafel.centerx - GROESSEBUTTONS - 10, tafel.bottom - 150), "Adresse eingeben")
        zurueck = ButtonNormal((tafel.centerx - GROESSEBUTTONS // 2, tafel.bottom - 80), "Zurück")
        suche, spiele = network.Suche(), []

        def zeichnen():
            self.tafel(tafel, "Mehrspieler im eigenen Netz")
            t = FONT2B.render("Dein Name", 1, TINTE)
            self.screen.blit(t, t.get_rect(midright=(name.pos[0] - 18, name.pos[1] + 30)))
            name.blitTextFeld(self.screen)
            spiele[:] = [(pygame.Rect(tafel.left + 40, tafel.top + 196 + 56 * n, tafel.width - 80, 50), ziel, spiel)
                         for n, (ziel, spiel) in enumerate(suche.schritt()[:3])]
            if spiele:
                self.zeile("Offene Spiele: anklicken, um mitzuspielen", tafel.top + 162)
            else:
                self.zeile("Noch kein offenes Spiel gefunden" + "." * (1 + pygame.time.get_ticks() // 500 % 3), tafel.top + 210, FONT2B, TINTE)
                self.zeile("Eine Person eröffnet ein Spiel, die anderen sehen es dann hier.", tafel.top + 256)
                self.zeile("Alle müssen im selben WLAN oder Netzwerk sein.", tafel.top + 282)
            for rect, _, spiel in spiele:
                hover = rect.collidepoint(self.mauspos)
                pygame.draw.rect(self.screen, (255, 252, 240) if hover else (252, 246, 232), rect, border_radius=14)
                pygame.draw.rect(self.screen, (222, 150, 50) if hover else TINTE, rect, 3, border_radius=14)
                t = FONT2B.render("Spiel von %s" % spiel["name"], 1, TINTE)
                self.screen.blit(t, t.get_rect(midleft=(rect.left + 20, rect.centery)))
                t = FONT3.render("%s, %i dabei" % (INSELNAMEN.get(spiel["karte"], ""), spiel["spieler"]), 1, (104, 78, 56))
                self.screen.blit(t, t.get_rect(midright=(rect.right - 20, rect.centery)))
            for k in (eroeffnen, adresse, zurueck):
                k.blitButton(self.screen)

        def klick(pos):
            if zurueck.checkCollision(pos):
                return False
            if eroeffnen.checkCollision(pos):
                return "eroeffnen"
            if adresse.checkCollision(pos):
                return "adresse"
            return next(((ziel, spiel["name"]) for rect, ziel, spiel in spiele if rect.collidepoint(pos)), None)

        try:
            while True:
                wahl = self.netzMenue(zeichnen, klick, name.keystroke)
                einstellungen.werte["name"] = name.text.strip() or "Gast"
                einstellungen.speichern()
                if not wahl:
                    return
                if wahl == "eroeffnen":
                    self.eroeffnenMenu()
                elif wahl == "adresse":
                    ort = self.eingabe("Adresse des Gastgebers", "Sie steht bei ihm unter dem Code, zum Beispiel 192.168.0.12",
                                       einstellungen.werte["adresse"], 40)
                    if ort:
                        einstellungen.werte["adresse"] = ort
                        einstellungen.speichern()
                        ort, _, port = ort.partition(":")
                        self.codeUndLos(ort, int(port) if port.isdecimal() and int(port) < 65536 else network.PORT, "")
                else:
                    self.codeUndLos(*wahl[0], wahl[1])
        finally:
            suche.schliessen()

    def codeUndLos(self, adresse, port, gastgeber):
        code = self.eingabe("Code eingeben", "Vier Ziffern, sie stehen bei %s auf dem Bildschirm" % (gastgeber or "der anderen Person"), "", 4,
                            str.isdecimal)
        if code:
            self.spielen(adresse, port, code)

    def eingabe(self, titel, text, anfang, maximal, erlaubt=str.isprintable):
        """Fragt nach einer Zeile Text; None bei Abbruch."""
        tafel = pygame.Rect(0, 0, 720, 340)
        tafel.center = (BREITE // 2, HOEHE // 2)
        feld = TextFeld((tafel.centerx - 200, tafel.top + 140), anfang, FONT1 if maximal < 20 else FONT2B, 400, maximal, erlaubt)
        weiter = ButtonNormal((tafel.centerx + 10, tafel.bottom - 90), "Weiter")
        zurueck = ButtonNormal((tafel.centerx - GROESSEBUTTONS - 10, tafel.bottom - 90), "Zurück")

        def zeichnen():
            self.tafel(tafel, titel)
            self.zeile(text, tafel.top + 90)
            feld.blitTextFeld(self.screen)
            weiter.blitButton(self.screen)
            zurueck.blitButton(self.screen)

        def klick(pos):
            return False if zurueck.checkCollision(pos) else True if weiter.checkCollision(pos) else None

        def taste(event):
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                return True
            feld.keystroke(event)

        return feld.text.strip() or None if self.netzMenue(zeichnen, klick, taste) else None

    def eroeffnenMenu(self):
        """Insel und Computergegner fuer ein eigenes Spiel."""
        wahl = {"insel": "Kleine Insel", "gegner": "keine", "staerke": "Mittel"}
        moeglich = {"insel": ["Kleine Insel", "Große Insel"], "gegner": ["keine", "1", "2", "3"], "staerke": ["Leicht", "Mittel", "Schwer", "Experte"]}
        titel = {"insel": "Insel", "gegner": "Computergegner", "staerke": "Stärke"}
        tafel = pygame.Rect(0, 0, 720, 460)
        tafel.center = (BREITE // 2, HOEHE // 2)
        los = ButtonNormal((tafel.centerx + 10, tafel.bottom - 84), "Eröffnen")
        zurueck = ButtonNormal((tafel.centerx - GROESSEBUTTONS - 10, tafel.bottom - 84), "Zurück")
        pfeile = []

        def zeichnen():
            self.tafel(tafel, "Spiel eröffnen")
            pfeile.clear()
            for n, name in enumerate(["insel", "gegner"] + (["staerke"] if wahl["gegner"] != "keine" else [])):
                pfeile.extend(self.auswahlZeile(pygame.Rect(tafel.left + 40, tafel.top + 80 + 72 * n, tafel.width - 80, 62), titel[name], wahl[name], name))
            self.zeile("Bis zu 4 Plätze, Computergegner füllen freie Plätze auf", tafel.bottom - 122)
            los.blitButton(self.screen)
            zurueck.blitButton(self.screen)

        def klick(pos):
            for r, name, richtung in pfeile:
                if r.collidepoint(pos):
                    werte = moeglich[name]
                    wahl[name] = werte[(werte.index(wahl[name]) + richtung) % len(werte)]
                    toene.spielen("klick")
            return False if zurueck.checkCollision(pos) else True if los.checkCollision(pos) else None

        if self.netzMenue(zeichnen, klick):
            anzahl = 0 if wahl["gegner"] == "keine" else int(wahl["gegner"])
            self.spielen(eroeffnen=(1 if wahl["insel"] == "Kleine Insel" else 0, [wahl["staerke"]] * anzahl))

    def lobbyMenu(self):
        """Warten, bis alle da sind. True, sobald die Partie beginnt; False, wenn man geht."""
        tafel = pygame.Rect(0, 0, 760, 540)
        tafel.center = (BREITE // 2, HOEHE // 2)
        los = ButtonNormal((tafel.centerx + 10, tafel.bottom - 84), "Los geht's!")
        gehen = ButtonNormal((tafel.centerx - GROESSEBUTTONS - 10, tafel.bottom - 84), "Verlassen")

        def bereit():
            return self.lobby and self.lobby["du"] == 0 and len(self.lobby["spieler"]) + len(self.lobby["gegner"]) >= 2

        def zeichnen():
            for n in self.verbindung.nachrichten():
                if self.partieDaten is not None:  # die Partie hat begonnen: alles Weitere gehoert schon zu ihr
                    self.nachgereicht.append(n)
                else:
                    self.netzNachricht(n)
            if self.partieDaten is not None:
                return True
            if not self.verbindung.offen:
                raise network.NetzFehler("Die Verbindung ist abgebrochen")
            self.tafel(tafel, "Wer spielt mit?")
            l = self.lobby
            if l is None:
                return None
            self.zeile("Code zum Mitspielen", tafel.top + 72)
            self.zeile(" ".join(l["code"]), tafel.top + 92, FONT2BIG, (150, 70, 40))
            port = "" if l["port"] == network.PORT else ":%i" % l["port"]
            if l["adresse"]:
                self.zeile("Das Spiel erscheint bei den anderen von selbst. Falls nicht: Adresse %s%s" % (l["adresse"], port), tafel.top + 168)
            else:
                self.zeile("Dieser Rechner ist gerade in keinem Netzwerk, andere finden das Spiel nicht.", tafel.top + 168)
            plaetze = [(name, "Gastgeber" if n == 0 else "du" if n == l["du"] else "") for n, name in enumerate(l["spieler"])]
            plaetze += [("Computergegner", staerke) for staerke in l["gegner"]]
            for n in range(4):
                r = pygame.Rect(tafel.left + 60, tafel.top + 204 + 52 * n, tafel.width - 120, 46)
                voll = n < len(plaetze)
                pygame.draw.rect(self.screen, (252, 246, 232) if voll else (232, 200, 150), r, border_radius=14)
                pygame.draw.rect(self.screen, TINTE if voll else (180, 150, 110), r, 2, border_radius=14)
                if voll:
                    pygame.draw.circle(self.screen, FARBEN[n], (r.left + 26, r.centery), 11)
                    t = FONT2B.render(plaetze[n][0], 1, TINTE)
                    self.screen.blit(t, t.get_rect(midleft=(r.left + 50, r.centery)))
                    t = FONT3.render(plaetze[n][1], 1, (104, 78, 56))
                    self.screen.blit(t, t.get_rect(midright=(r.right - 20, r.centery)))
                else:
                    t = FONT3.render("frei", 1, (150, 120, 84))
                    self.screen.blit(t, t.get_rect(midleft=(r.left + 50, r.centery)))
            gehen.blitButton(self.screen)
            if bereit():
                los.blitButton(self.screen)
            else:
                t = FONT3.render("Warte auf Mitspieler ..." if l["du"] == 0 else "%s startet die Partie" % l["spieler"][0], 1, TINTE)
                self.screen.blit(t, t.get_rect(center=los.rect.center))

        def klick(pos):
            if gehen.checkCollision(pos):
                return False
            if bereit() and los.checkCollision(pos):
                self.netzSchicken("start")
                toene.spielen("klick")

        return self.netzMenue(zeichnen, klick)
