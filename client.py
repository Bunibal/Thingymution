# letzte Änderung:14.04.2020
# Sebastian Bittner, Stephan Buchner

import sys

import einstellungen
import ereignisse
import speicher
import musik
import toene
from anzeige import AnzeigeMixin
from bots import CHARAKTERE, eingriffeDerBots, erstelleBot
from darstellung import TIERSTARTPOP, DarstellungMixin, Tierbilder
from gameelements import *
from eingriffe import EingriffMixin
from entscheidungen import EntscheidungMixin
from menues import MenueMixin
from network import *
from oekoansicht import OekoMixin
from skilltreeclass import *
from einfuehrung import EinfuehrungMixin
from welt import WeltMixin
from widgets import *
from zug import ZugMixin, todesgrund

TIERSTARTPOP.update({art: klasse.basestats["Startpop"] for art, klasse in TIERE.items()})


# Klasse die alles ausfuehrt###############################################################
# Die Teile liegen in eigenen Dateien: menues.py (Menues), zug.py (dein Zug), anzeige.py (Leiste und Infofenster),
# darstellung.py (Insel und Tiere zeichnen), oekoansicht.py (Nahrungsnetz, Bestaende, Index), welt.py (Ticker, Auftraege)

class Execute(MenueMixin, WeltMixin, DarstellungMixin, OekoMixin, AnzeigeMixin, ZugMixin, EingriffMixin, EntscheidungMixin,
              EinfuehrungMixin):
    def __init__(self, screen, images):
        self.origImages = images
        self.tierbilder = Tierbilder(images)
        self.uhr = pygame.time.Clock()
        self.screen = screen
        self.inGame = False
        self.posmap = (0, 0)
        self.mauspos = (0, 0)
        self.zugpause = False
        self.zeigeSpieler = True
        self.zeigeStats = False
        self.specialInfoAnimals = []  # Tiere für die man spezielle Info anfragt
        self.messages = []
        self.effekte = []  # aufsteigende Texte ueber den Tieren (z.B. welche Mutation passiert ist)
        self.bots = []  # KI-Gegner im Singleplayer (Spieler 1, 2, ...)
        self.herausforderung = None
        self.auswahlId = None  # angeklickte Herde (Infofenster)
        self.klickStart = (0, 0)
        self.steckbriefSpaeter = None

        # Muss als letztes stehen
        musik.starten()
        self.menu()

    def zeigeText(self, text):
        self.menueHintergrund()
        bild = FONT1.render(text, 1, TINTE)
        box = bild.get_rect(center=(BREITE // 2, HOEHE // 2)).inflate(60, 36)
        pygame.draw.rect(self.screen, HOLZHELL, box, border_radius=22)
        pygame.draw.rect(self.screen, TINTE, box, 4, border_radius=22)
        self.screen.blit(bild, bild.get_rect(center=box.center))
        pygame.display.flip()

    # ---------------------------------------------------------------- Spielstart
    def enterMultiPlayerGame(self, ip):
        with open("lastip.txt", "w") as f:
            f.write(ip)
        try:
            self.theNetwork = Network(ip)
        except OSError:
            self.zeigeText("Kein Server unter %s gefunden" % (ip or "dieser Adresse"))
            pygame.time.wait(2000)
            return
        self.playerNumber, self.mapNr = self.theNetwork.getStartInfo()
        self.mapPicture = MAPPICTURES[self.mapNr]
        self.tilenbr = MAPFILES[self.mapNr][1]
        self.tilenbrx, self.tilenbry = self.tilenbr
        self.singleplayer = self.sandbox = False
        self.bots, self.herausforderung = [], None
        self.daemmeGemeldet = set()
        self.oekoStart()
        try:
            self.runGame()
        except OSError:
            self.zugpause = False
            self.zeigeText("Die Verbindung zum Server ist abgebrochen")
            pygame.time.wait(2500)

    def startSinglePlayerGame(self, mapNr, botStaerken=(), herausforderung=None):
        """Eine Partie; "Nochmal spielen" startet sie danach neu. botStaerken: eine Staerke pro Gegner."""
        while self.partie(mapNr, botStaerken, herausforderung) == "nochmal":
            pass

    def weiterspielen(self):
        """Setzt die zuletzt gespeicherte Partie fort."""
        self.zeigeText("Die Insel erwacht ...")
        stand = speicher.laden()
        if stand is None:
            self.zeigeText("Der Spielstand lässt sich nicht mehr öffnen")
            pygame.time.wait(1800)
            return
        felder = stand["felder"]
        staerken = [bot.staerke for bot in felder["bots"]]
        if self.partie(felder["mapNr"], staerken, stand["herausforderung"], stand) == "nochmal":
            self.startSinglePlayerGame(felder["mapNr"], staerken, stand["herausforderung"])

    def partie(self, mapNr, botStaerken, herausforderung, stand=None):
        """stand: gespeicherte Partie, die fortgesetzt wird (siehe speicher.py)."""
        self.zeigeText("Die Insel erwacht ...")
        self.mapNr = mapNr
        self.mapPicture = MAPPICTURES[mapNr]
        self.mapFile, self.tilenbr = MAPFILES[mapNr]
        self.tilenbrx, self.tilenbry = self.tilenbr
        self.singleplayer = True
        self.herausforderung = herausforderung
        self.sandbox = not botStaerken and herausforderung is None
        self.spielRunden = herausforderung["runden"] if herausforderung else int(GAMELENGTH // SEKUNDENZUG)
        self.game = Game(mapNr) if stand is None else stand["felder"]["game"]
        self.game.runden = self.spielRunden
        self.game.wettstreit = bool(botStaerken)
        if stand is None:
            self.partieSaat = random.randrange(10 ** 9)  # bestimmt die Handkarten: neu laden bringt keine neue Hand
            self.game.addPlayer()  # Spieler 0 = Mensch
        self.bots = []
        self.botLog = []  # [(bot, aktionen)] vom letzten Zug
        charaktere = random.sample(CHARAKTERE, len(botStaerken))
        for i, staerke in enumerate(botStaerken if stand is None else ()):  # Spieler 1, 2, ... = KIs
            bot = erstelleBot(self.game, i + 1, staerke, charaktere[i])
            bot.kurz = bot.charakter["name"]
            bot.name = "%s (%s)" % (bot.kurz, staerke)
            self.bots.append(bot)
        self.playerCount = 1 + len(botStaerken)
        self.points = [0] * self.playerCount
        self.punkteVerlauf = [list(self.points)]  # fuer die Auswertung am Ende
        self.artenPunkte = [dict() for _ in range(self.playerCount)]
        self.artenVerlauf = [[] for _ in range(self.playerCount)]  # pro Spieler: je Wertung {Art: Punkte}
        self.endeAuswahl = -1 if self.bots else 0  # welcher Reiter in der Auswertung offen ist (-1 = alle Spieler)
        self.zumMenue = False
        self.zugBestand = self.zugTode = None
        self.oekoStart()
        self.weltStart(neu=stand is None)  # Wildtiere, Geheimauftraege, Ticker, Partikel
        self.darstellungStart()
        self.eingriffStart()
        self.einfuehrungStart()
        self.bestandMerken()
        if stand is not None:
            speicher.einsetzen(self, stand)
            self.gelaendeNachmalen()
        return self.runGame(stand)

    def punkteZaehlen(self):
        # wie auf dem Server: alle SEKUNDENPUNKTE gibt es Punkte fuer die lebenden Tiere, nach allen Runden ist Schluss
        if self.game.frames % (FPSGAME * SEKUNDENPUNKTE) == 0:
            self.bestandMerken()
            for i, p in enumerate(self.game.getpoints(self.playerCount, POINTS)):
                self.points[i] += p
            for spieler in range(self.playerCount):  # wer mit welcher Art wie viele Punkte gemacht hat
                faktor = self.game.oekosystem(spieler)["faktor"]
                werte = {a: w * faktor for a, w in oekologie.anteile(self.game.artenwerte(spieler, POINTS)).items()}
                for art, w in werte.items():
                    self.artenPunkte[spieler][art] = self.artenPunkte[spieler].get(art, 0) + w
                self.artenVerlauf[spieler].append(werte)
            self.punkteVerlauf.append(list(self.points))
            self.chronik()
            if self.herausforderung and self.zielePruefen():
                self.gameover = True
        self.auftraegeZaehlen()
        if not self.sandbox and self.game.frames >= FPSGAME * SEKUNDENZUG * self.spielRunden:
            self.auftraegeAbrechnen()
            self.gameover = True

    # ---------------------------------------------------------------- Spielschleife
    def runGame(self, stand=None):
        """Laeuft bis zum Spielende oder Abbruch. Ergebnis: "menue" oder "nochmal"."""
        # Kamera auf die Kartenmitte (grosse Karten starten sonst im Meer links oben)
        mapw, maph = self.mapPicture.get_size()
        self.zoomfaktor = max(1 if mapw < 2000 else 0.55, min(1.5, BARBREITE / mapw, HOEHE / maph))  # die grosse Insel zuerst von weiter weg
        self.posmap = self.kartenGrenze((BARBREITE // 2 - mapw * self.zoomfaktor / 2, HOEHE // 2 - maph * self.zoomfaktor / 2), BARBREITE)
        self.karteNeuBreite = BARBREITE
        self.inGame = True
        self.gameover = False
        self.angehalten = False
        self.endeTon = False
        self.endeKnoepfe = []
        self.inskilltree = False
        self.testsktr = Skilltree()
        self.auswahlId = None
        self.werkzeug = None
        self.kartenGewuenscht = False  # Sandbox: Knopf "Karten"
        self.effekte = []
        self.phase, self.aktiveKarte, self.mutationWahl = "", None, None
        self.skilltreePoints = SKILLPUNKTESTART - SKILLPUNKTEPROZUG  # der erste Zug gibt gleich wieder Punkte
        self.freigeschaltet = set()
        if stand is not None:
            self.skilltreePoints, self.freigeschaltet = stand["felder"]["skilltreePoints"], stand["felder"]["freigeschaltet"]
        self.verschieben = False
        self.zoomTasten = [False, False]
        self.tiere = []
        self.msg = [False]
        self.leisteAufbauen()
        if not self.singleplayer:
            self.darstellungStart()
            self.interpretServerMsg(self.theNetwork.send(self.msg))

        schrittGuthaben = 0.0
        while self.inGame:
            self.uhr.tick(BILDRATE)
            if not self.singleplayer:
                self.msg.append((INFOANIMALS, self.specialInfoAnimals))
                incMsg = self.theNetwork.send(self.msg)
                self.msg = [False]
                self.zumMenue = False
                self.interpretServerMsg(incMsg)
                if self.zumMenue:  # im Zug ueber die Pause ins Hauptmenue
                    self.theNetwork.schliessen()
                    return "menue"
            else:
                # pro gezeichnetem Bild so viele Spielschritte, dass die Spielzeit SPIELTEMPO-mal so schnell laeuft
                if not self.angehalten and not self.inskilltree and self.ansicht is None:  # die Insel ist verdeckt: so lange steht die Zeit
                    schrittGuthaben += FPSGAME * einstellungen.werte["tempo"] / BILDRATE
                while schrittGuthaben >= 1 and not self.gameover:
                    schrittGuthaben -= 1
                    rundenbeginn = self.game.frames % (FPSGAME * SEKUNDENZUG) == 0
                    if self.sandbox and not self.kartenGewuenscht:  # dort laeuft die Zeit frei, Karten gibt es auf Wunsch
                        if rundenbeginn:
                            speicher.sichern(self)
                    elif rundenbeginn or self.sandbox:
                        self.kartenGewuenscht = False
                        self.neuerZug()
                        if self.zumMenue:  # im Zug ueber die Pause ins Hauptmenue
                            return "menue"
                        self.botZuege()
                        self.zugMerken()
                    self.game.step()
                    self.kraftLaden()
                    eingriffeDerBots(self.game, self.bots)
                    self.punkteZaehlen()
                    if self.gameover:
                        speicher.loeschen()
                self.gameInfo = self.game.livingThings
            self.animieren()
            if not self.inskilltree:
                self.pfeiltasten(BARBREITE)
            self.dauerZoom()
            for event in pygame.event.get():
                ende = self.spielEreignis(event)
                if ende:
                    return ende

    def botZuege(self):
        """Die KIs ziehen direkt nach dir, eine nach der anderen."""
        self.botLog = []
        for bot in self.bots:
            self.hinweisLeiste("%s denkt nach ..." % bot.kurz)
            pygame.display.flip()
            self.botLog.append((bot, bot.zugMachen()))

    def spielEreignis(self, event):
        """Ein Ereignis waehrend die Zeit laeuft. Ergebnis: "menue"/"nochmal", wenn die Partie verlassen wird."""
        self.standardHandling(event)
        links = event.type == pygame.MOUSEBUTTONDOWN and event.button == pygame.BUTTON_LEFT
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                if self.gameover:
                    return "menue"
                if self.ansicht is not None or self.inskilltree:
                    self.ansicht, self.inskilltree = None, False
                elif self.singleplayer and self.eingriff:
                    self.eingriff = None
                elif self.tiere or self.werkzeug:
                    self.tiere, self.werkzeug = [], None
                elif self.auswahlId is not None:
                    self.auswahlId = None
                elif self.pauseMenu() == "menue":
                    return "menue"
            elif event.key == pygame.K_m and self.gameover:
                return "menue"
            elif event.key == pygame.K_SPACE and self.singleplayer:
                self.tempoSetzen(0)
            elif event.key in (pygame.K_1, pygame.K_2, pygame.K_3) and self.singleplayer:
                self.tempoSetzen(event.key - pygame.K_0)
            elif self.singleplayer and not self.gameover and not self.inskilltree and self.sichtbar("eingriffe"):
                self.eingriffTaste(event.key)
            self.gemeinsameTaste(event)
        elif event.type == pygame.KEYUP:
            self.gemeinsameTaste(event)
        elif self.gameover:
            return self.endeKlick(event.pos) if links else None
        elif event.type in (pygame.MOUSEWHEEL, pygame.MULTIGESTURE):
            if not self.inskilltree and self.ansicht is None:
                self.zoomRad(event, BARBREITE)
        elif event.type == pygame.MOUSEMOTION:
            self.msg.append((MOUSETILE, getTile(self.getMapPos(self.mauspos))))
            self.verschiebenBewegung()
        elif event.type == pygame.MOUSEBUTTONUP and event.button == pygame.BUTTON_LEFT:
            # Klick (kein Verschieben) auf die Karte: Tier setzen, Herde auswaehlen bzw. Auswahl aufheben
            if self.verschieben and self.istKlick(event):
                if self.singleplayer and self.eingriff:
                    self.eingriffAnwenden(event.pos)
                elif self.tiere and self.sandbox:
                    self.sandboxSetzen(event.pos)
                elif self.sandbox and self.werkzeug:
                    self.werkzeugAnwenden(event.pos)
                else:
                    self.auswaehlen(self.herdeBei(event.pos))
            self.verschieben = False
        elif event.type != pygame.MOUSEBUTTONDOWN:
            return None
        elif event.button == pygame.BUTTON_RIGHT:
            self.tiere = []
            self.eingriff = self.werkzeug = None
        elif links and self.leisteKlick(event.pos):
            pass
        elif self.inskilltree:
            self.skilltreeKlick(event.pos)
        elif links and self.ansichtKlick(event.pos):
            pass
        elif links and self.singleplayer and any(r.collidepoint(event.pos) for r in self.tempoRects()):
            self.tempoSetzen(next(n for n, r in enumerate(self.tempoRects()) if r.collidepoint(event.pos)))
        elif links and self.singleplayer and self.sichtbar("eingriffe") and self.eingriffKlick(event.pos):
            pass
        elif links and self.minikarteKlick(event.pos):
            pass
        elif links and not self.zoomKnopfKlick(event.pos, BARBREITE) and event.pos[0] < BARBREITE:
            self.verschiebenStart()

    def werkzeugAnwenden(self, pos):
        """Sandbox: eine Herde von der Insel nehmen oder eine Seuche ausloesen."""
        if self.werkzeug == "Seuche":
            x, y = getTile(self.getMapPos(pos))
            self.game.seucheAusloesen([(x - 2, y - 2)])
            return
        herde = self.herdeBei(pos)
        if herde is not None:
            self.effekte.append({"typ": "ring", "pos": herde.getPos(), "start": pygame.time.get_ticks(), "farbe": (240, 140, 110)})
            self.game.zuruecknehmen(herde)

    def sandboxSetzen(self, pos):
        art, mapPos = self.tiere[0], self.getMapPos(pos)
        if self.kannLeben(art, mapPos):
            self.spawn(art, mapPos)
        else:
            self.hinweis(mapPos, "%s: kann hier nicht leben" % art)

    # ---------------------------------------------------------------- Eingaben, die im Spiel und im Zug gleich sind
    def gemeinsameTaste(self, event):
        if event.key in (pygame.K_o, pygame.K_i):  # gedrueckt halten: zoomen
            self.zoomTasten[event.key == pygame.K_i] = event.type == pygame.KEYDOWN
        if event.type != pygame.KEYDOWN:
            return
        if event.key == pygame.K_k and not self.singleplayer:
            self.killserver()
        elif event.key == pygame.K_m:
            musik.naechstes()
        elif event.key == pygame.K_c:
            self.zeigeSpieler = not self.zeigeSpieler
        elif event.key == pygame.K_s:
            self.zeigeStats = not self.zeigeStats
        elif self.ansichtTaste(event.key):
            self.inskilltree = False
        else:
            self.zoomTaste(event, BARBREITE)

    def dauerZoom(self):
        for gedrueckt, richtung in zip(self.zoomTasten, (1, -1)):
            if gedrueckt:
                self.zoomAuf(ZOOM ** (richtung * FPSGAME / BILDRATE), self.mauspos, BARBREITE)

    def verschiebenStart(self):
        self.verschieben = True
        self.griff = abst(self.posmap, self.mauspos)

    def verschiebenBewegung(self):
        if self.verschieben:
            self.posmap = self.kartenGrenze(abst(self.griff, self.mauspos), BARBREITE)
            self.karteNeuBreite = BARBREITE  # erst beim Zeichnen neu ausschneiden

    # ---------------------------------------------------------------- Zeichnen
    def animieren(self):
        self.steckbriefSpaeter = None
        if self.inskilltree:
            self.testsktr.zeichnen(self.screen, self.freigeschaltet, self.skilltreePoints, self.mauspos, self.herdenMitMutation())
        else:
            self.karteZeichnen()
            if self.tiere and self.sandbox:
                self.eignungZeichnen(self.tiere[0])
            self.gesTiere = 0
            self.herdenZeichnen(BARBREITE)
            if self.singleplayer:
                self.weltPruefen()
                self.himmelZeichnen(BARBREITE)
            self.effekteZeichnen()
            if self.tiere:  # Sandbox: ausgewaehltes Tier haengt an der Maus
                ok = self.kannLeben(self.tiere[0], self.getMapPos(self.mauspos))
                bild = self.tierbilder.holen(self.tiere[0], False, None, self.spriteBreite(self.tiere[0], 1.3), False)
                self.screen.blit(bild, bild.get_rect(center=self.mauspos))
                pygame.draw.circle(self.screen, (110, 210, 110) if ok else (220, 80, 60), self.mauspos, 24, 3)
            self.herdenInfoZeichnen()
            self.umgebungsAnzeige(self.tiere[0] if self.tiere else None)
            if self.singleplayer:
                if not self.gameover:
                    self.saisonAnzeige(BARBREITE)
                    if self.sichtbar("eingriffe"):
                        self.eingriffeZeichnen()
                self.tickerZeichnen(BARBREITE)
                self.tempoZeichnen()
            if self.zeigeStats:
                self.statistikZeichnen()
            self.zoomKnoepfeZeichnen()
            self.minikarteZeichnen()
            if self.ansicht is None:
                if self.singleplayer:
                    self.lehrerZeichnen()
            if self.singleplayer and not self.gameover and self.ausgewaehlteHerde() is None and not self.zeigeStats:
                self.bannerZeichnen()  # wartet, solange an dieser Stelle ein Fenster offen ist
        self.ansichtZeichnen()
        self.leisteZeichnen()
        if self.steckbriefSpaeter:
            self.tierSteckbrief(*self.steckbriefSpaeter)
        if self.singleplayer:
            self.pfeilZeichnen()
        if self.gameover:
            self.endgamescreen()
        pygame.display.flip()

    def skilltreeKlick(self, pos):
        k = self.testsktr.knotenBei(pos)
        if k is not None and freischaltbar(k, self.freigeschaltet) and self.skilltreePoints >= kosten(k):
            self.skilltreePoints -= kosten(k)
            self.freigeschaltet.add(k)
            self.unlockMutation(k)
            toene.spielen("freischalten")
        elif k is not None and k not in self.freigeschaltet:
            toene.spielen("fehler")

    def herdenMitMutation(self):
        # wie viele eigene Herden welche Mutation haben (nur im Singleplayer bekannt)
        anzahl = {}
        if self.singleplayer:
            for tier in self.game.livingThings:
                if tier.player == 0:
                    for name in tier.mutationen:
                        anzahl[name] = anzahl.get(name, 0) + 1
        return anzahl

    def standardHandling(self, event):
        if event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
            # immer die Position des Ereignisses nehmen (beim Tippen aufs Trackpad kommt oft keine Bewegung vorher)
            self.mauspos = event.pos
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == pygame.BUTTON_LEFT:
            self.klickStart = event.pos
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()
        else:
            musik.ereignis(event)

    def zoomGrenzen(self, breite):
        # ganz heraus: die Insel passt zweimal ins Bild (halb so gross wie "passt genau"); ganz hinein: 4-fach
        mapw, maph = self.mapPicture.get_size()
        return max(0.1, 0.5 * min(breite / mapw, HOEHE / maph)), 4.0

    def zoomAuf(self, faktor, anker, breite):
        """Zoomt so, dass der Punkt der Karte unter 'anker' (Bildschirmposition) an derselben Stelle bleibt."""
        zmin, zmax = self.zoomGrenzen(breite)
        neu = min(zmax, max(zmin, self.zoomfaktor * faktor))
        if abs(neu - self.zoomfaktor) < 1e-6:
            return
        ankerAufKarte = mult(abst(self.posmap, anker), 1 / self.zoomfaktor)
        self.zoomfaktor = neu
        self.posmap = self.kartenGrenze(mult(addieren(mult(ankerAufKarte, -neu), anker), 1, True), breite)
        self.karteNeuBreite = breite  # Karte wird beim naechsten Zeichnen einmal neu ausgeschnitten

    def zoomRad(self, event, breite):
        """Mausrad / zwei Finger: verschieben (oder zoomen, mit Cmd/Strg bzw. MAUSRAD_ZOOMT); Pinch: zoomen."""
        if event.type == pygame.MULTIGESTURE:  # Pinch, falls das System es meldet
            if abs(event.pinched) > 0.0005:
                self.zoomAuf(1 + 4 * event.pinched, self.mauspos, breite)
            return
        dx, dy = getattr(event, "precise_x", event.x), getattr(event, "precise_y", event.y)
        zoomen = einstellungen.werte["mausrad_zoomt"] or pygame.key.get_mods() & (pygame.KMOD_CTRL | pygame.KMOD_META)
        if zoomen:
            self.zoomAuf(1.15 ** dy, self.mauspos, breite)  # nach oben = hinein
        else:
            self.kartenVerschieben(-dx * 40, dy * 40, breite)

    def kartenVerschieben(self, dx, dy, breite):
        neu = self.kartenGrenze((self.posmap[0] + dx, self.posmap[1] + dy), breite)
        if neu != self.posmap:
            self.posmap = neu
            self.karteNeuBreite = breite

    def pfeiltasten(self, breite):
        tasten = pygame.key.get_pressed()
        dx = (tasten[pygame.K_LEFT] - tasten[pygame.K_RIGHT]) * KARTENSCHIEBEN
        dy = (tasten[pygame.K_UP] - tasten[pygame.K_DOWN]) * KARTENSCHIEBEN
        if dx or dy:
            self.kartenVerschieben(dx, dy, breite)

    def zoomTaste(self, event, breite):
        mitte = (breite // 2, HOEHE // 2)
        if event.key in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
            self.zoomAuf(1.25, mitte, breite)
        elif event.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
            self.zoomAuf(0.8, mitte, breite)

    def kartenGrenze(self, posmap, breite):
        """Die Karte kann nicht aus dem Bild geschoben werden; ist sie kleiner als das Bild, wird sie mittig gezeigt."""
        mapw, maph = mult(self.mapPicture.get_size(), self.zoomfaktor, True)
        neu = []
        for p, groesse, sicht in ((posmap[0], mapw, breite), (posmap[1], maph, HOEHE)):
            neu.append((sicht - groesse) // 2 if groesse <= sicht else int(min(0, max(sicht - groesse, p))))
        return tuple(neu)

    def benachrichtigungen(self, nots):
        jetzt = pygame.time.get_ticks()
        for typ, inhalt in nots:
            if typ == "Mutation":
                if inhalt["player"] != self.eigeneSpielerNr():
                    continue  # nur die eigenen, sonst ist die Insel voller Schilder
                if sum("text" in e for e in self.effekte) >= 6:
                    continue
                # mehrere Texte am selben Tier uebereinander stapeln statt sie zu ueberdecken
                stapel = sum(1 for e in self.effekte if "text" in e and math.dist(e["pos"], inhalt["pos"]) < 40)
                self.effekte.append({"pos": inhalt["pos"], "text": inhalt["text"], "geklappt": inhalt["geklappt"],
                                     "player": inhalt["player"], "start": jetzt, "stapel": stapel})
                toene.spielen("mutation" if inhalt["geklappt"] else "fehler")
            elif typ == "Unterart":
                if self.singleplayer:
                    self.unterartMelden(inhalt)
            elif typ == "Seuche":
                self.effekte.append({"typ": "wolke", "pos": inhalt["pos"], "start": jetzt, "farbe": (140, 190, 70)})
                if inhalt["art"] is None:
                    self.melden("Eine Seuche bricht aus!", (190, 230, 110))
                else:
                    self.melden("Seuche: %s %s" % (inhalt["art"], "bei dir" if inhalt["spieler"] == 0 else "in der Wildnis" if
                                                  inhalt["spieler"] == -1 else "bei " + self.spielerName(inhalt["spieler"])), (190, 230, 110))
            elif typ == "Ausgestorben":
                if inhalt["spieler"] == 0:
                    grund = todesgrund(inhalt["grund"])
                    self.melden("Deine letzten Tiere der Art %s sind verschwunden%s" % (
                        inhalt["art"], ": " + grund if grund else ""), (255, 170, 140))
            elif typ == "Ereignis":
                _, text, farbe, _ = ereignisse.EREIGNISSE[inhalt["name"]]
                self.melden(text, farbe)
                self.bannerZeigen(ereignisse.BANNERTIER[inhalt["name"]], None, "Inselereignis: %s" % inhalt["name"], text)
            elif typ == "Vulkan":
                x, y = inhalt["pos"]
                self.effekte.append({"typ": "explosion", "pos": inhalt["pos"], "start": jetzt, "groesse": inhalt["radius"]})
                for n in range(9):
                    ort = (x + random.uniform(-1, 1) * inhalt["radius"], y + random.uniform(-1, 1) * inhalt["radius"])
                    self.effekte.append({"typ": "meteor", "pos": ort, "start": jetzt + 150 * n})
                toene.spielen("meteor")
            elif typ == "Einwanderung":
                self.melden("Neu eingewandert: %s" % inhalt["art"], (200, 220, 250))
            elif typ == "Regen":
                self.melden("Die Regenzeit beginnt: überall sprießt es", (150, 200, 255))
                toene.spielen("kaelte", 0.6)
            elif typ == "Schutz":
                self.melden("Ein neues Schutzgebiet wurde eingerichtet", (170, 230, 160))
                toene.spielen("freischalten")
            elif typ == "Explosion":
                self.effekte.append({"typ": "explosion", "pos": inhalt["pos"], "start": jetzt, "groesse": 40})
                toene.spielen("granate")
                self.melden("Explosion auf der Insel!", (255, 170, 90))
            elif typ == "Bau":
                schluessel = (inhalt["spieler"], inhalt["art"])
                if inhalt["spieler"] != -1 and schluessel not in getattr(self, "baueGemeldet", {schluessel}):
                    self.baueGemeldet.add(schluessel)
                    self.melden("Neuer Bau %s: %s" % ("bei dir" if inhalt["spieler"] == 0 else "bei " + self.spielerName(
                        inhalt["spieler"]), inhalt["art"]), FARBENSPIELER[inhalt["spieler"]])
            elif typ == "Weg":
                if inhalt["spieler"] != 0:
                    self.melden("%s geht den Weg „%s“" % (self.spielerName(inhalt["spieler"]), inhalt["weg"]), FARBENSPIELER[inhalt["spieler"]])
            elif typ == "Gelaende":
                if inhalt["felder"]:
                    self.gelaendeMalen(inhalt["felder"], inhalt["terrain"])
                if inhalt["quelle"] == "Biber" and inhalt["terrain"] is not None and inhalt["spieler"] not in self.daemmeGemeldet:
                    self.daemmeGemeldet.add(inhalt["spieler"])
                    self.melden("Biber haben einen Fluss gestaut: ein Feuchtgebiet entsteht", (170, 220, 200))
                elif inhalt["felder"] and inhalt["quelle"] == "Karte":
                    self.melden({FOREST: "Ein neuer Wald wächst", DESERT: "Dürre: Land vertrocknet",
                                 COASTWATER: "Überflutung: Land steht unter Wasser"}.get(inhalt["terrain"], "Das Gelände ändert sich"),
                                (200, 230, 160))
                    toene.spielen("kaelte" if inhalt["terrain"] == COASTWATER else "hitze" if inhalt["terrain"] == DESERT else "freischalten")
            elif typ == "Meteor":
                for n, ort in enumerate(inhalt["orte"]):
                    self.effekte.append({"typ": "meteor", "pos": ort, "start": jetzt + 120 * n})
                toene.spielen("meteor")
                self.melden("Meteorschauer! %i Einschläge" % len(inhalt["orte"]), (255, 170, 90))
            elif typ == "Welle":
                self.effekte.append({"typ": "welle", "betrag": inhalt["betrag"], "start": jetzt})
                toene.spielen("hitze" if inhalt["betrag"] > 0 else "kaelte")
                self.melden("Hitzewelle: +20 °C für eine Weile" if inhalt["betrag"] > 0 else "Kältewelle: -20 °C für eine Weile",
                            (255, 160, 90) if inhalt["betrag"] > 0 else (150, 200, 255))

    def getMapPos(self, pos):
        return mult(abst(self.posmap, pos), 1 / self.zoomfaktor)

    def getScreenPos(self, posOnMap):
        return addieren(mult(posOnMap, self.zoomfaktor, True), self.posmap)

    def zoomKnopfRects(self):
        x, unten = BARBREITE - 64, HOEHE - (114 if self.singleplayer else 72)  # ueber dem Ticker
        return (pygame.Rect(x, unten - 54, 46, 46), pygame.Rect(x, unten, 46, 46))

    def aufZoomKnopf(self, pos):
        return any(r.collidepoint(pos) for r in self.zoomKnopfRects())

    def zoomKnopfKlick(self, pos, breite):
        plus, minus = self.zoomKnopfRects()
        mitte = (breite // 2, HOEHE // 2)
        if plus.collidepoint(pos):
            self.zoomAuf(1.3, mitte, breite)
        elif minus.collidepoint(pos):
            self.zoomAuf(1 / 1.3, mitte, breite)
        else:
            return False
        return True

    def kannLeben(self, art, mapPos):
        """Ob eine neue Herde dieser Art hier ueberlebt (sonst stirbt sie sofort und der Klick wirkt verloren)."""
        x, y = mapPos
        if not (0 <= x < self.tilenbrx * 16 and 0 <= y < self.tilenbry * 16):
            return False
        if not self.singleplayer:
            return True  # im Multiplayer prueft der Server
        klasse = TIERE[art]
        terrain = self.game.getTerrain(mapPos)
        gueltig = klasse.basestats["ValidTerrains"]
        return (gueltig == "all" or terrain in gueltig) and SWIMIN[terrain] <= klasse.basestats["Swim"]

    def hinweis(self, mapPos, text):
        toene.spielen("fehler")
        self.effekte = [e for e in self.effekte if e.get("text") != text]  # denselben Hinweis nicht stapeln
        self.effekte.append({"pos": mapPos, "text": text, "geklappt": False, "player": -1,
                             "start": pygame.time.get_ticks(), "stapel": 0})

    def herdeBei(self, pos, nurEigene=False):
        """Naechste Herde im Umkreis der Bildschirmposition, eigene Herden zuerst."""
        beste, auswahl = None, None
        for obj in self.gameInfo:
            if self.getId(obj) in self.verborgen:
                continue  # steckt in einer Gruppe, die Anfuehrerin steht dort
            eigen = self.getPlayer(obj) == self.eigeneSpielerNr()
            if nurEigene and not eigen:
                continue
            abstand = math.dist(self.getScreenPos(self.getPos(obj)), pos)
            if abstand <= self.spriteBreite(self.getDesc(obj)) * 0.7 + 12:
                wahl = (not eigen, abstand)
                if beste is None or wahl < beste:
                    beste, auswahl = wahl, obj
        return auswahl

    def istKlick(self, event):
        # Maus zwischen Druecken und Loslassen kaum bewegt -> Klick, kein Verschieben der Karte
        return math.dist(self.klickStart, event.pos) < 6

    def auswaehlen(self, obj):
        self.auswahlId = None if obj is None else self.getId(obj)
        if not self.singleplayer:  # der Server schickt fuer diese Herde die ausfuehrlichen Infos
            self.specialInfoAnimals = [] if obj is None else [self.auswahlId]

    def ausgewaehlteHerde(self):
        if self.auswahlId is None:
            return None
        if self.singleplayer:
            herde = self.game.getCreatureById(self.auswahlId)
        else:
            herde = next((t for t in getattr(self, "objectInfoInTile", None) or []
                          if isinstance(t, tuple) and len(t) > 8 and t[3] == self.auswahlId), None)
        if herde is None and (self.singleplayer or self.auswahlId not in [self.getId(t) for t in self.gameInfo]):
            self.auswahlId = None  # gestorben
        return herde

    def eigeneSpielerNr(self):
        return 0 if self.singleplayer else self.playerNumber

    def getMouseTile(self):
        return getTile(self.getMapPos(self.mauspos))

    def interpretServerMsg(self, incMsg):
        action, self.points, self.playerCount, self.gameInfo, \
                self.plantFoodInTile, self.objectInfoInTile, self.notifications, serverFrames = incMsg
        self.serverSaison = serverFrames // (FPSGAME * SEKUNDENZUG * SAISONRUNDEN) % len(JAHRESZEITEN)
        self.benachrichtigungen(self.notifications)
        if action == TURN and not self.zugpause:
            self.neuerZug()
        elif action == GAMEOVER:
            self.gameover = True

    def getDesc(self, tier):
        if self.singleplayer:
            return tier.desc
        return tier[0]

    def getPos(self, tier):
        if self.singleplayer:
            return tier.getPos()
        return tier[1]

    def getHunger(self, tier):
        if self.singleplayer:
            return tier.hunger
        return tier[6]

    def getAnzahl(self, tier):
        if self.singleplayer:
            return tier.popGroesse
        return tier[2]

    def getId(self, tier):
        if self.singleplayer:
            return tier.id
        return tier[3]

    def getPlayer(self, tier):
        if self.singleplayer:
            return tier.player
        return tier[4]

    def isFlying(self, tier):
        if self.singleplayer:
            return tier.imFlug
        return tier[5]

    def getFitness(self, tier):
        if self.singleplayer:
            return tier.getRealFitness()
        return tier[7]

    def getMutations(self, tier):
        if self.singleplayer:
           return tier.mutationen
        return tier[8]

    def spawn(self, tierDesc, pos, anzahl=1):
        toene.spielen("setzen")
        if self.singleplayer:
            for i in range(anzahl):
                self.letzteHerde = self.game.addCreature(TIERE[tierDesc], pos, 0)
        else:
            self.msg.append((SPAWNTIER, tierDesc, pos, anzahl))

    def doevent(self, event, targets=None):
        if self.singleplayer:
            EVENTS[event](self.game, targets)
        else:
            self.msg.append((DOEVENT, event, targets))

    def evolution(self, animalId):
        if self.singleplayer:
            self.game.evolutionsschub(animalId, 0)
        else:
            self.msg.append((EVOLUTION, animalId))

    def genfluss(self, animalId):
        if self.singleplayer:
            self.game.genfluss(animalId, 0)
        else:
            self.msg.append((GENFLUSS, animalId))

    def mutate(self, animalId):
        if self.singleplayer:
            self.game.mutate(animalId, 0)
        else:
            self.msg.append((ADVANCE, animalId))

    def unlockMutation(self, posInTree):
        if self.singleplayer:
            self.game.unlockMutation(posInTree, 0)
        else:
            self.msg.append((UNLOCK, posInTree))

    def killserver(self):
        self.msg.append((KILLSERVER,))


if __name__ == "__main__":
    Execute(screen, prepareAnimalImages())
