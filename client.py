# letzte Änderung:14.04.2020
# Sebastian Bittner, Stephan Buchner

import math
import sys
from gameelements import *
from network import *
from widgets import *
from skilltreeclass import *
from cards import *
from bots import Bot, erstelleBot
import einstellungen
import toene
from menues import MenueMixin
from welt import WeltMixin

SONG_END = pygame.USEREVENT + 1


def wohlfuehlen(stats, temp):
    """Wie gut eine Temperatur zu einer Art passt (Text, Farbe)."""
    abweichung = (temp - stats["OptimalTemp"]) / stats["Temprange"]
    if abs(abweichung) <= 0.5:
        return "ideal", (60, 140, 60)
    if abs(abweichung) <= 1:
        return "gut", (90, 140, 60)
    zu = "zu warm" if abweichung > 0 else "zu kalt"
    return ("viel " + zu if abs(abweichung) > 2 else zu), (190, 90, 40)


def naechsterSong():
    if music:
        pygame.mixer.music.load(random.choice(music))
        toene.musikLautstaerke()
        pygame.mixer.music.play()


# Klasse die alles ausfuehrt###############################################################

class Execute(MenueMixin, WeltMixin):
    def __init__(self, screen, images):
        self.origImages = images
        self.workingImages = {}
        self.uhr = pygame.time.Clock()
        self.screen = screen
        self.inmenu = True
        self.ingame = False
        self.inlvlmenu = False
        self.options = False
        self.posmap = (0, 0)
        self.zugpause = False
        self.zeigeSpieler = True
        self.zeigeStats = False
        for img in images:
            val = images[img]
            self.workingImages[img] = pygame.transform.smoothscale(val[0], val[2])
        self.specialInfoAnimals = []  # Tiere für die man spezielle Info anfragt
        self.messages = []
        self.effekte = []  # aufsteigende Texte ueber den Tieren (z.B. welche Mutation passiert ist)
        self.bots = []  # KI-Gegner im Singleplayer (Spieler 1, 2, ...)
        self.auswahlId = None  # angeklickte Herde (Infofenster)
        self.klickStart = (0, 0)

        # Muss als letztes stehen
        self.menu()

    def menu(self):
        naechsterSong()
        if music:
            pygame.mixer.music.set_endevent(SONG_END)
        self.button_list = BUTTONS
        self.buttonslvl_list = LVLS
        self.lvlbutton_list = []
        self.buttons = []
        self.txt = []
        i = 100
        self.font2 = FONT1
        for label in self.button_list:
            button = ButtonNormal((int(BREITE // 20), int(HOEHE // 8 + i)), label)
            i += 100
            self.buttons.append(button)
        while True:
            self.uhr.tick(FPSMENU)
            self.menuanimieren()
            for event in pygame.event.get():
                mx, my = pygame.mouse.get_pos()
                click = False
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == pygame.BUTTON_LEFT:
                    for button in self.buttons:
                        if button.checkCollision((mx, my)):
                            toene.spielen("klick")
                            if button.label == "Singleplayer":
                                self.singleplayermenu()
                            elif button.label == "Multiplayer":
                                self.ipmenu()
                            elif button.label == "Anleitung":
                                self.anleitung()
                            elif button.label == "Optionen":
                                self.optionenMenu()
                            elif button.label == "Exit Game":
                                pygame.quit()
                                sys.exit()
                self.standardHandling(event)

    def singleplayermenu(self):
        i = 0
        self.lvlbutton_list = []
        for label in self.buttonslvl_list:
            i += 100
            button = ButtonNormal((BREITE // 2 - (GROESSEBUTTONS // 2), HOEHE // 4 + i), label)
            self.lvlbutton_list.append(button)
        while True:
            self.uhr.tick(FPSMENU)
            self.singleplayermenuanimieren()
            for event in pygame.event.get():
                mx, my = pygame.mouse.get_pos()
                click = False
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    return
                if event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == pygame.BUTTON_LEFT:
                        click = True
                        for button in self.lvlbutton_list:
                            if button.checkCollision((mx, my)):
                                toene.spielen("klick")
                                map = self.buttonslvl_list[button.label]
                                if map is None:
                                    return
                                if map == "zufall":  # halb zufaellig: Groesse und Stil waehlen, den Rest wuerfeln
                                    import zufallskarte
                                    groesse = self.auswahlMenu(list(zufallskarte.GROESSEN) + ["Zurück"])
                                    if groesse == "Zurück":
                                        break
                                    stil = self.auswahlMenu(zufallskarte.stile() + ["Zurück"])
                                    if stil == "Zurück":
                                        break
                                    map = self.inselErzeugen(groesse, stil)
                                    if map is None:
                                        break
                                modus = self.auswahlMenu(list(SPIELMODI) + ["Zurück"])
                                if modus == "Zurück":
                                    break
                                anzahl = 1
                                if SPIELMODI[modus] is not None:
                                    wahl = self.auswahlMenu(["1 Gegner", "2 Gegner", "3 Gegner", "Zurück"])
                                    if wahl == "Zurück":
                                        break
                                    anzahl = int(wahl[0])
                                self.startSinglePlayerGame(map, SPIELMODI[modus], anzahl)
                                return
                self.standardHandling(event)

    def auswahlMenu(self, labels):
        """Zeigt untereinander Buttons und gibt das Label des angeklickten zurueck."""
        abstand = min(100, (HOEHE - HOEHE // 4 - 80) // len(labels))  # passt auch mit vielen Knoepfen aufs Bild
        buttons = [ButtonNormal((BREITE // 2 - (GROESSEBUTTONS // 2), HOEHE // 4 + abstand * (i + 1)), label)
                   for i, label in enumerate(labels)]
        while True:
            self.uhr.tick(FPSMENU)
            self.screen.blit(menubackground, (0, 0))
            for button in buttons:
                button.blitButton(self.screen)
            pygame.display.flip()
            for event in pygame.event.get():
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE and "Zurück" in labels:
                    return "Zurück"
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == pygame.BUTTON_LEFT:
                    for button in buttons:
                        if button.checkCollision(event.pos):
                            toene.spielen("klick")
                            return button.label
                self.standardHandling(event)

    def zeigeText(self, text):
        self.screen.blit(menubackground, (0, 0))
        bild = FONT1.render(text, 1, TINTE)
        self.screen.blit(bild, bild.get_rect(center=(BREITE // 2, HOEHE // 2)))
        pygame.display.flip()

    def ipmenu(self):
        buttonEnter = ButtonNormal((int(BREITE // 2 - 150), int(HOEHE // 2)), "Verbinden")
        buttonReturn = ButtonNormal((int(BREITE // 2 - 150), int(HOEHE // 2 + 100)), "Zurück")
        try:
            file = open("lastip.txt", "r")
            lastIp = file.read()
            file.close()
        except:
            lastIp = ""
        self.ipFeld = TextFeld((int(BREITE // 2 - 150), int(HOEHE // 2) - 100), lastIp,
                               self.font2)
        self.ipMenuButtons = (buttonEnter, buttonReturn)
        while True:
            self.uhr.tick(FPSMENU)
            self.ipmenuanimieren()
            for event in pygame.event.get():
                mx, my = pygame.mouse.get_pos()
                click = False
                if event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == pygame.BUTTON_LEFT:
                        click = True
                    if buttonEnter.checkCollision((mx, my)):
                        if click:
                            ip = self.ipFeld.text
                            self.enterMultiPlayerGame(ip)
                            return
                    if buttonReturn.checkCollision((mx, my)):
                        if click:
                            return
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    return
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_RETURN:
                        ip = self.ipFeld.text
                        self.enterMultiPlayerGame(ip)
                        return
                    else:
                        self.ipFeld.keystroke(event)
                self.standardHandling(event)

    def enterMultiPlayerGame(self, ip):
        f = open("lastip.txt", "w")
        f.write(ip)
        f.close()
        self.theNetwork = Network(ip)
        self.playerNumber, self.mapNr = self.theNetwork.getStartInfo()
        self.mapPicture = MAPPICTURES[self.mapNr]
        self.tilenbr = MAPFILES[self.mapNr][1]
        self.tilenbrx, self.tilenbry = self.tilenbr
        self.singleplayer = False
        self.runGame()

    def startSinglePlayerGame(self, mapNr, botStaerke=None, anzahlBots=1):
        self.mapNr = mapNr
        self.mapPicture = MAPPICTURES[mapNr].copy()  # Kopie: Geländekarten bemalen sie
        self.mapFile, self.tilenbr = MAPFILES[mapNr]
        self.tilenbrx, self.tilenbry = self.tilenbr
        self.singleplayer = True
        self.game = Game(mapNr)
        self.game.addPlayer()  # Spieler 0 = Mensch
        self.bots = []
        self.botLog = []  # [(bot, aktionen)] vom letzten Zug
        if botStaerke is not None:
            self.zeigeText("Die KI schaut sich die Insel an ...")
            for i in range(anzahlBots):  # Spieler 1, 2, ... = KIs
                bot = erstelleBot(self.game, i + 1, botStaerke)
                bot.kurz = "KI %i" % (i + 1) if anzahlBots > 1 else "KI"
                bot.name = "%s (%s)" % (bot.kurz, botStaerke)
                self.bots.append(bot)
        self.playerCount = 1 + len(self.bots)
        self.points = [0] * self.playerCount
        self.punkteVerlauf = [list(self.points)]  # fuer die Auswertung am Ende
        self.artenPunkte = [dict() for _ in range(self.playerCount)]
        self.artenVerlauf = [[] for _ in range(self.playerCount)]  # pro Spieler: je Wertung {Art: Punkte}
        self.endeAuswahl = 0  # welcher Reiter in der Auswertung offen ist (-1 = alle Spieler)
        self.endeTon = False
        self.zumMenue = False
        self.weltStart()  # Wildtiere, Geheimauftraege, Ticker, Partikel
        self.runGame()

    def punkteZaehlen(self):
        # wie auf dem Server: alle SEKUNDENPUNKTE gibt es Punkte fuer die lebenden Tiere, nach GAMELENGTH ist Schluss
        if self.game.frames % (FPSGAME * SEKUNDENPUNKTE) == 0:
            for i, p in enumerate(self.game.getpoints(self.playerCount, POINTS)):
                self.points[i] += p
            jetzt = [dict() for _ in range(self.playerCount)]
            for tier in self.game.livingThings:  # wer mit welcher Art wie viele Punkte gemacht hat
                if 0 <= tier.player < self.playerCount:
                    wert = POINTS[tier.desc] * tier.popGroesse
                    arten = self.artenPunkte[tier.player]
                    arten[tier.desc] = arten.get(tier.desc, 0) + wert
                    jetzt[tier.player][tier.desc] = jetzt[tier.player].get(tier.desc, 0) + wert
            for spieler, werte in enumerate(jetzt):
                self.artenVerlauf[spieler].append(werte)
            self.punkteVerlauf.append(list(self.points))
            self.chronik()
        if self.game.frames >= FPSGAME * GAMELENGTH:
            self.auftraegeAbrechnen()
            self.gameover = True

    def runGame(self):
        # Kamera auf die Kartenmitte (grosse Karten starten sonst im Meer links oben)
        mapw, maph = self.mapPicture.get_size()
        self.posmap = (min(0, BARBREITE // 2 - mapw // 2), min(0, HOEHE // 2 - maph // 2))
        self.zoomfaktor = 1
        self.posmap = self.kartenGrenze(self.posmap, BARBREITE)
        self.inGame = True
        self.gameover = False
        self.inskilltree = False
        self.testsktr = Skilltree()
        self.auswahlId = None
        self.skilltreePoints = SKILLPUNKTESTART - SKILLPUNKTEPROZUG  # der erste Zug gibt gleich wieder Punkte
        self.freigeschaltet = set()
        mausx, mauxy = self.mauspos = (0, 0)
        mapverschieben = False
        self.oikeymemory = [False, False]
        self.button_list = TIERE
        self.buttonsgame = []
        self.tiere = []
        self.font2 = FONT2
        self.zoomfaktor = 1
        self.mapzoomed = zuschneiden_image(self.mapPicture,
                                           self.getMapPos((0, 0)) + mult((BARBREITE, HOEHE), 1, True))
        i = 18
        for label in self.button_list:
            button = ButtonGame((BARBREITE + 30, i), label)
            i += ButtonGame.HOEHE + 6
            self.buttonsgame.append(button)
        if self.singleplayer and self.bots:
            # gegen die KI gibt es keine Gratis-Tiere, nur Karten
            self.button_list = {}
            self.buttonsgame = []
            i = 18
        self.buttonsgame.append(ButtonGame((BARBREITE + 30, i), "Mutationsbaum"))
        self.framescounterzug = 0
        self.msg = [False]

        schrittGuthaben = 0.0
        # self.interpretServerMsg(incMsg)
        while self.inGame:
            self.uhr.tick(BILDRATE)
            if not self.singleplayer:
                self.msg.append((INFOANIMALS, self.specialInfoAnimals))
                incMsg = self.theNetwork.send(self.msg)
                self.msg = [False]
                self.interpretServerMsg(incMsg)
            else:
                # pro gezeichnetem Bild so viele Spielschritte, dass die Spielzeit SPIELTEMPO-mal so schnell laeuft
                schrittGuthaben += FPSGAME * einstellungen.werte["tempo"] / BILDRATE
                while schrittGuthaben >= 1 and not self.gameover:
                    schrittGuthaben -= 1
                    if self.game.frames % (FPSGAME * SEKUNDENZUG) == 0:
                        self.neuerZug()
                        if self.zumMenue:  # im Zug ueber die Pause ins Hauptmenue
                            return
                        # die KIs ziehen direkt nach dir, eine nach der anderen
                        self.botLog = [(bot, bot.zugMachen()) for bot in self.bots]
                    self.game.step()
                    if self.bots:
                        self.punkteZaehlen()
                self.gameInfo = self.game.livingThings
            if not self.inskilltree:
                self.animieren()
            else:
                self.animierenSkillTree()

            if not self.inskilltree:
                self.pfeiltasten(BARBREITE)
            if self.oikeymemory[0]:
                self.zoom(ZOOM ** (FPSGAME / BILDRATE))  # gleiche Zoomgeschwindigkeit bei jeder Bildrate
            if self.oikeymemory[1]:
                self.zoom(ZOOM ** (-FPSGAME / BILDRATE))

            for event in pygame.event.get():
                self.standardHandling(event)
                mx, my = pygame.mouse.get_pos()
                click = False
                # zoomen
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE and self.pauseMenu() == "menue":
                        return
                    if event.key == pygame.K_k:
                        self.killserver()
                    if event.key == pygame.K_m:
                        return
                    if event.key == pygame.K_o:
                        self.oikeymemory[0] = True

                    if event.key == pygame.K_c:
                        self.zeigeSpieler = not self.zeigeSpieler

                    if event.key == pygame.K_s:
                        self.zeigeStats = not self.zeigeStats

                    if event.key == pygame.K_i:
                        self.oikeymemory[1] = True
                    self.zoomTaste(event, BARBREITE)

                elif event.type in (pygame.MOUSEWHEEL, pygame.MULTIGESTURE) and not self.inskilltree:
                    self.zoomRad(event, BARBREITE)

                elif (event.type == pygame.MOUSEBUTTONDOWN and event.button == pygame.BUTTON_LEFT
                      and not self.inskilltree and self.zoomKnopfKlick(event.pos, BARBREITE)):
                    pass  # + / - Knopf

                elif event.type == pygame.MOUSEMOTION:
                    mausx, mausy = self.mauspos = event.pos
                    self.msg.append((MOUSETILE, getTile(self.getMapPos(self.mauspos))))
                    if mapverschieben:
                        self.posmap = self.kartenGrenze(abst(mouseMapCoord, self.mauspos), BARBREITE)
                        self.karteNeuBreite = BARBREITE  # erst beim Zeichnen neu ausschneiden
                elif event.type == pygame.MOUSEBUTTONDOWN and self.gameover and self.endeKlick(event.pos):
                    pass  # Reiter in der Auswertung gewechselt
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == pygame.BUTTON_LEFT:
                        mouseMapCoord = abst(self.posmap, self.mauspos)
                        mapverschieben = not self.inskilltree
                        click = True
                        for button, it in zip(self.buttonsgame, self.button_list):
                            if button.checkCollision(self.mauspos):
                                self.tiere.append(it)
                        if self.buttonsgame[-1].checkCollision(self.mauspos):
                            self.inskilltree = not self.inskilltree
                        elif self.inskilltree:
                            self.skilltreeKlick(self.mauspos)
                    if event.button == pygame.BUTTON_RIGHT:
                        if self.inskilltree:
                            self.skilltreeKlick(self.mauspos)
                        else:
                            for creature in self.tiere:
                                if self.kannLeben(creature, self.getMapPos(self.mauspos)):
                                    self.spawn(creature, self.getMapPos(self.mauspos), 10)
                                else:
                                    self.hinweis(self.getMapPos(self.mauspos), "Hier kann %s nicht leben" % creature)
                            self.tiere = []

                elif event.type == pygame.MOUSEBUTTONUP:
                    if event.button == pygame.BUTTON_LEFT:
                        mapverschieben = False
                        # Klick (kein Verschieben) auf die Karte: Herde auswaehlen bzw. Auswahl aufheben
                        if (self.istKlick(event) and not self.inskilltree and event.pos[0] < BARBREITE
                                and not self.aufZoomKnopf(event.pos)
                                and not any(b.checkCollision(event.pos) for b in self.buttonsgame)):
                            self.auswaehlen(self.herdeBei(event.pos))
                elif event.type == pygame.KEYUP:
                    if event.key == pygame.K_o:
                        self.oikeymemory[0] = False
                    if event.key == pygame.K_i:
                        self.oikeymemory[1] = False

    def menuanimieren(self):
        self.screen.blit(menubackground, (0, 0))
        for button in self.buttons:
            button.blitButton(self.screen)
        pygame.display.flip()

    def ipmenuanimieren(self):
        self.screen.blit(menubackground, (0, 0))
        for button in self.ipMenuButtons:
            button.blitButton(self.screen)
        self.ipFeld.blitTextFeld(self.screen)
        pygame.display.flip()

    def singleplayermenuanimieren(self):
        self.screen.blit(menubackground, (0, 0))
        for button in self.lvlbutton_list:
            button.blitButton(self.screen)
        pygame.display.flip()

    def neuerZug(self):
        toene.spielen("zug")
        self.zumMenue = False
        self.skilltreePoints += SKILLPUNKTEPROZUG
        self.button_listzug = ZUGBUTTONS
        self.buttonszug = []
        self.txtzug = []
        self.stonetype = len(ZUGBUTTONS) * [0]
        self.steineOnTable = STEINEANZAHL
        self.kartenGespielt = 0
        self.objectOnMouse = None
        self.messages = []
        # Felder fuer die Steine: mittig in einem Panel, Breite passt sich dem Bildschirm an
        felder = self.steinFelder()
        for i, label in enumerate(self.button_listzug):
            button = pygame.sprite.Sprite()
            button.rect = felder[i]
            self.buttonszug.append(button)
        # Knoepfe unten rechts (immer im Bild)
        endTurnButton, nextCardButton, baumButton = self.zugKnoepfe()
        self.inskilltree = False

        self.mapzoomed = zuschneiden_image(self.mapPicture,
                                           self.getMapPos((0, 0)) + mult((BREITE, HOEHE), 1 / self.zoomfaktor),
                                           self.zoomfaktor)
        mapverschieben = False
        auswahlErlaubt = False
        zugstart = True
        self.cardpick = False
        self.kartenspielen = False
        self.zugpause = True
        while self.zugpause:
            self.uhr.tick(BILDRATE)
            if not self.singleplayer:
                incMsg = self.theNetwork.send(self.msg)
                self.msg = [True]
                self.interpretServerMsg(incMsg)
            else:
                self.gameInfo = self.game.livingThings
            self.screen.fill((0, 0, 0))  # schwarz hinter der Karte
            mapblitpos = [0, 0]
            for i in (0, 1):
                mapblitpos[i] = max(self.posmap[i], 0)
            self.karteAktualisieren()
            self.screen.blit(self.mapzoomed, mapblitpos)
            self.gesTiere = 0
            self.objectOnMouse = None
            self.herdenZeichnen(BREITE)
            if self.singleplayer and hasattr(self, "ticker"):
                self.himmelZeichnen(BREITE)
            self.objectOnMouse = self.herdeBei(self.mauspos)
            # beim Zielen mit einer Mutationskarte zeigen, welche Herde getroffen wird
            if self.objectOnMouse is not None and self.kartenspielen and aktiveKarte.type in ("Mutiere", "Mutation"):
                mitte = self.getScreenPos(self.getPos(self.objectOnMouse))
                pygame.draw.circle(self.screen, (255, 230, 120), mitte, int(16 + 6 * self.zoomfaktor), 3)

            self.effekteZeichnen()
            self.herdenInfoZeichnen()
            platziert = (self.tiere[0] if self.kartenspielen and aktiveKarte.type in ("Landtier", "Wassertier", "Flieger")
                         and self.tiere else None)
            if not zugstart and not self.cardpick:
                self.umgebungsAnzeige(platziert)
            self.zoomKnoepfeZeichnen(self.zugKnoepfe()[0].left - 62)

            if zugstart:
                self.steinPanelZeichnen()

            if self.cardpick:
                self.abdunkeln(110)
                titel = FONT1.render("Wähle eine Karte", 1, (250, 240, 215))
                self.screen.blit(titel, titel.get_rect(midbottom=(self.kartenMitte, min(k.rect.top for k in karten) - 18)))
                for karte in karten:
                    rect = karte.rect
                    if rect.collidepoint(self.mauspos):
                        rect = rect.move(0, -12)
                    self.screen.blit(karte.bild, rect)
                for karte in karten:  # Steckbrief des Tiers unter der Maus
                    if isinstance(karte, SpawnTier) and karte.rect.union(karte.rect.move(0, -12)).collidepoint(self.mauspos):
                        self.tierSteckbrief(karte.art, karte.rect)

            if zugstart:
                self.hinweisLeiste("Lege %i Steine auf die Kategorien (Rechtsklick: alle auf eine)" % self.steineOnTable)
            elif self.cardpick:
                self.hinweisLeiste("Wähle eine Karte (%i von %i gespielt) \u2013 oder \u201eZug beenden\u201c"
                                   % (self.kartenGespielt, ANZAHLKARTENSPIELEN))
            if self.kartenspielen:
                self.kartenHinweis(aktiveKarte)
                self.knopf(nextCardButton, "nächste Karte")
                # AOE indicator
                if aktiveKarte.showAOE:
                    position = self.getScreenPos(tileCoords(self.getMouseTile()))
                    size = mult(aktiveKarte.aoe, 16 * self.zoomfaktor, True)
                    pygame.draw.rect(self.screen, (0, 0, 255),
                                     (position, size), 5)

            if self.inskilltree:
                self.testsktr.zeichnen(self.screen, self.freigeschaltet, self.skilltreePoints, self.mauspos,
                                       self.herdenMitMutation())
                self.screen.blit(bar, (BARBREITE, 0))
            self.knopf(endTurnButton, "Zug beenden")
            self.knopf(baumButton, "Zurück zum Zug" if self.inskilltree else "Mutationsbaum", abzeichen=self.skilltreePoints > 0)
            self.punkteAbzeichen(baumButton)

            if not self.inskilltree:
                self.pfeiltasten(BREITE)
            if self.oikeymemory[0]:
                self.zoom(ZOOM ** (FPSGAME / BILDRATE), False)
            if self.oikeymemory[1]:
                self.zoom(ZOOM ** (-FPSGAME / BILDRATE), False)
            for event in pygame.event.get():
                self.standardHandling(event)
                mx, my = pygame.mouse.get_pos()
                click = False
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE and self.pauseMenu() == "menue":
                        self.zumMenue = True
                        self.zugpause = False
                    if event.key == pygame.K_k:
                        self.killserver()
                    if event.key == pygame.K_o:
                        self.oikeymemory[0] = True

                    if event.key == pygame.K_c:  # Schalte Spieleranzeige an/aus
                        self.zeigeSpieler = not self.zeigeSpieler
                    if event.key == pygame.K_i:
                        self.oikeymemory[1] = True
                    self.zoomTaste(event, BREITE)

                elif event.type in (pygame.MOUSEWHEEL, pygame.MULTIGESTURE) and not self.inskilltree:
                    self.zoomRad(event, BREITE)

                elif (event.type == pygame.MOUSEBUTTONDOWN and event.button == pygame.BUTTON_LEFT
                      and not self.inskilltree and self.zoomKnopfKlick(event.pos, BREITE)):
                    auswahlErlaubt = False

                elif event.type == pygame.MOUSEMOTION:
                    mausx, mausy = self.mauspos = event.pos
                    if mapverschieben:
                        self.posmap = self.kartenGrenze(abst(mouseMapCoord, self.mauspos), BREITE)
                        self.karteNeuBreite = BREITE  # erst beim Zeichnen neu ausschneiden
                elif (event.type == pygame.MOUSEBUTTONDOWN and event.button in (pygame.BUTTON_LEFT, pygame.BUTTON_RIGHT)
                      and (self.inskilltree or baumButton.collidepoint(event.pos))):
                    # Mutationsbaum offen: Klicks gehen an den Baum, Steine/Karten bleiben wie sie sind
                    if baumButton.collidepoint(event.pos):
                        self.inskilltree = not self.inskilltree
                    elif endTurnButton.collidepoint(event.pos) and event.button == pygame.BUTTON_LEFT:
                        self.zugpause = False
                    else:
                        self.skilltreeKlick(event.pos)
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    # Rechtsklick auf eine Kategorie legt alle restlichen Steine dorthin
                    alleSteine = (event.button == pygame.BUTTON_RIGHT and zugstart
                                  and any(it.rect.collidepoint(self.mauspos) for it in self.buttonszug))
                    if event.button == pygame.BUTTON_LEFT or alleSteine:
                        # Herde auswaehlen nur, wenn der Klick nicht fuer Steine/Karten gebraucht wird
                        auswahlErlaubt = not zugstart and not self.cardpick and not any(
                            r.collidepoint(self.mauspos) for r in (endTurnButton, nextCardButton, baumButton))
                        mouseMapCoord = abst(self.posmap, self.mauspos)
                        mapverschieben = event.button == pygame.BUTTON_LEFT
                        if endTurnButton.collidepoint(self.mauspos):
                            self.zugpause = False
                        if zugstart:
                            for it in self.buttonszug:
                                if it.rect.collidepoint(self.mauspos):
                                    if self.steineOnTable > 0:
                                        anzahl = self.steineOnTable if alleSteine else 1
                                        self.steineOnTable -= anzahl
                                        self.stonetype[self.buttonszug.index(it)] += anzahl
                                        if self.steineOnTable == 0:
                                            self.cardpick = True
                                            zugstart = False
                                            karten = handkarten(self.stonetype)
                                            self.kartenAnordnen(karten)
                        elif self.cardpick:  # elif: der Klick auf den letzten Stein waehlt nicht gleich eine Karte
                            for karte in karten:
                                if karte.rect.union(karte.rect.move(0, -12)).collidepoint(self.mauspos):
                                    if isinstance(karte, (Heatwave, Coolwave)) and self.singleplayer and not self.game.welleMoeglich():
                                        # nur eine Hitze-/Kaeltewelle pro Runde: Karte bleibt auf der Hand
                                        self.hinweis(self.getMapPos(self.mauspos), "Diese Runde gab es schon eine Wetterwelle")
                                        break
                                    if karte.type == "Landtier" or karte.type == "Wassertier" or karte.type == "Flieger":
                                        self.tiere = []
                                        karte.spielen(self)
                                    elif karte.type == "Mutation":
                                        self.mutations_list = []
                                        self.mutierteTiere = []
                                        karte.spielen(self)
                                    karten.remove(karte)
                                    self.cardpick = False
                                    self.kartenspielen = True
                                    self.kartenGespielt += 1
                                    aktiveKarte = karte
                                    if karte.type == "Umwelt":
                                        if karte.targeting == "NONE":
                                            karte.spielen(self)
                                            self.nextcard()
                                        elif karte.targeting == "TILE":
                                            self.targets = []
                                    elif karte.type == "Mutiere":
                                        self.mutated = 0
                                    break  # Liste wurde veraendert, nur eine Karte pro Klick

                        if self.kartenspielen:
                            if nextCardButton.collidepoint(self.mauspos):
                                self.nextcard()

                    if event.button == pygame.BUTTON_RIGHT and self.kartenspielen:
                        self.karteAnwenden(aktiveKarte, event.pos)
                elif event.type == pygame.MOUSEBUTTONUP:
                    if event.button == pygame.BUTTON_LEFT:
                        mapverschieben = False
                        if auswahlErlaubt and self.istKlick(event) and not self.inskilltree:
                            if self.kartenspielen and self.brauchtZiel(aktiveKarte):
                                self.karteAnwenden(aktiveKarte, event.pos)  # Linksklick geht genauso wie Rechtsklick
                            else:
                                self.auswaehlen(self.herdeBei(event.pos))
                        auswahlErlaubt = False

                elif event.type == pygame.KEYUP:
                    if event.key == pygame.K_o:
                        self.oikeymemory[0] = False
                    if event.key == pygame.K_i:
                        self.oikeymemory[1] = False
            pygame.display.flip()

    def animieren(self):
        self.screen.fill((0, 0, 0))  # schwarz hinter der Karte
        mapblitpos = [0, 0]
        for i in (0, 1):
            mapblitpos[i] = max(self.posmap[i], 0)
        self.karteAktualisieren()
        self.screen.blit(self.mapzoomed, mapblitpos)
        self.gesTiere = 0
        self.herdenZeichnen(BARBREITE)
        welt = self.singleplayer and hasattr(self, "ticker")
        if welt:
            self.weltPruefen()
            self.himmelZeichnen(BARBREITE)
        self.objectOnMouse = self.herdeBei(self.mauspos)
        self.effekteZeichnen()
        self.herdenInfoZeichnen()
        self.umgebungsAnzeige()
        if welt:
            self.saisonAnzeige(BARBREITE)
            self.tickerZeichnen(BARBREITE)
        self.zoomKnoepfeZeichnen()

        self.screen.blit(bar, (BARBREITE, 0))
        if self.zeigeStats:
            self.screen.blit(bar, (0, 0))
        if self.singleplayer:
            self.statusSinglePlayer()
        else:
            self.statusMultiPlayer()
        for button in self.buttonsgame:
            button.blitButton(self.screen)
        self.punkteAbzeichen()
        hilfe = (("Schieben: Rad, Pfeile", "Zoom: + - oder Cmd+Rad") if not einstellungen.werte["mausrad_zoomt"]
                 else ("Schieben: Ziehen, Pfeile", "Zoom: Mausrad, + -")) + ("Herde anklicken: Infos", "Esc: Pause")
        for n, zeile in enumerate(hilfe):
            bild = FONT3.render(zeile, 1, (110, 90, 70))
            self.screen.blit(bild, (BARBREITE + 14, HOEHE - 112 + 23 * n))
        for message in self.messages:
            message.blitmessage(self.screen)
        if self.gameover:
            self.endgamescreen()
        pygame.display.flip()

    def animierenSkillTree(self):
        self.testsktr.zeichnen(self.screen, self.freigeschaltet, self.skilltreePoints, self.mauspos,
                               self.herdenMitMutation())
        self.screen.blit(bar, (BARBREITE, 0))
        for button in self.buttonsgame:
            button.blitButton(self.screen)
        self.punkteAbzeichen()
        if self.singleplayer and self.bots:
            self.statusGegenKI(nurPunkte=True)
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

    def punkteAbzeichen(self, rect=None):
        # Zahl der unverbrauchten Mutationspunkte am Mutationsbaum-Knopf
        rect = rect or self.buttonsgame[-1].rect
        if self.skilltreePoints > 0:  # im Knopf, rechts (nicht mehr ueber den Rand hinaus)
            mitte = (rect.right - 22, rect.centery)
            pygame.draw.circle(self.screen, (240, 190, 60), mitte, 14)
            pygame.draw.circle(self.screen, TINTE, mitte, 14, 2)
            zahl = FONT2B.render(str(self.skilltreePoints), 1, TINTE)
            self.screen.blit(zahl, zahl.get_rect(center=mitte))

    def standardHandling(self, event):
        if event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
            # immer die Position des Ereignisses nehmen (beim Tippen aufs Trackpad kommt oft keine Bewegung vorher)
            self.mauspos = event.pos
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == pygame.BUTTON_LEFT:
            self.klickStart = event.pos
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()
        elif event.type == SONG_END:
            naechsterSong()

    def zoom(self, factor, bar=True):
        self.zoomAuf(factor, self.mauspos, BARBREITE if bar else BREITE)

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
        for name, (bild, _, groesse) in self.origImages.items():
            self.workingImages[name] = pygame.transform.smoothscale(bild, mult(groesse, self.zoomfaktor, True))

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

    def statusMultiPlayer(self):  # Gibt alle moegliche Zeugs aus
        a = 0
        for p in range(len(self.points)):
            text = self.font2.render("Spieler %i: %i" % (p, self.points[p])
                                     , 1, FARBENSPIELER[p])
            self.screen.blit(text, [BREITE - BREITE // 6 + 50, HOEHE // 2 + a])
            a += 30
        tileRN = getTile(self.getMapPos(self.mauspos))
        if 0 <= tileRN[0] < self.tilenbrx and 0 <= tileRN[1] < self.tilenbry:
            try:
                text = self.font2.render("Essen: %.1f" % self.plantFoodInTile, 1, (0, 0, 0))
            except:
                print(self.plantFoodInTile, "ist keine Zahl, tile:", tileRN)
            self.screen.blit(text, [100, 40])
        i = 50
        #Tierinfo
        for tier in self.objectInfoInTile:
            text = self.font2.render("%s, %i, %.1f, %.3f, %s" % (self.getDesc(tier), self.getAnzahl(tier),
                                                                 self.getHunger(tier), self.getFitness(tier),
                                                                 ", ".join(anzeigeName(m) for m in self.getMutations(tier))), 1, (20, 0, 0))
            self.screen.blit(text, [100 + 300 * int(self.zeigeStats), 40 + i])
            i += 50
        if self.zeigeStats:
            self.anzeige = {"Herden:": (len(self.gameInfo)),
                            "Tiere:": self.gesTiere}
            a = 50
            for stats in self.anzeige:
                text = self.font2.render(stats + "%i" % self.anzeige[stats], 1, (0, 0, 0))
                self.screen.blit(text, [30, a])
                a += 30

            playerAnimals = createListofLists(self.playerCount, len(TIERE))
            moeglicheTiere = list(TIERE.keys())
            playerPts = self.playerCount * [0]
            for tier in self.gameInfo:
                desc = self.getDesc(tier)
                plr = self.getPlayer(tier)
                pop = self.getAnzahl(tier)
                if self.getPlayer(tier) in range(self.playerCount):
                    playerAnimals[plr][moeglicheTiere.index(desc)] += pop
                    playerPts[plr] += (POINTS[desc] * pop)
            for player in range(self.playerCount):
                text = self.font2.render("Spieler %i: %i" % (player, playerPts[player]),
                                         1, FARBENSPIELER[player])
                self.screen.blit(text, [30, a])
                a += 30
                for tierNR in range(len(moeglicheTiere)):
                    anz = playerAnimals[player][tierNR]
                    if anz > 0:
                        zahl = playerAnimals[player][tierNR]
                        text = self.font2.render(moeglicheTiere[tierNR] + ": %i" % zahl,
                                                 1, FARBENSPIELER[player])
                        self.screen.blit(text, [30, a])
                        a += 30

    def leistenPanel(self, y, hoehe):
        rect = pygame.Rect(BARBREITE + 12, y, BREITE - BARBREITE - 24, hoehe)
        pygame.draw.rect(self.screen, (252, 246, 232), rect, border_radius=14)
        pygame.draw.rect(self.screen, TINTE, rect, 2, border_radius=14)
        return rect

    def statusGegenKI(self, nurPunkte=False):
        """Seitenleiste gegen die KI: Punkte (bester zuerst), Restzeit, die letzten Zuege der KIs."""
        y = self.buttonsgame[-1].rect.bottom + 16
        namen = ["Du"] + [bot.kurz for bot in self.bots]
        rangliste = sorted(range(self.playerCount), key=lambda p: -self.points[p])
        zeilenH = 28
        panel = self.leistenPanel(y, 44 + zeilenH * self.playerCount + 80)
        t = FONT2B.render("Punkte", 1, TINTE)
        self.screen.blit(t, (panel.left + 12, panel.top + 8))
        zy = panel.top + 42
        for p in rangliste:
            name = FONT2.render(namen[p], 1, TINTE)
            pygame.draw.circle(self.screen, FARBENSPIELER[p], (panel.left + 19, zy + name.get_height() // 2 + 1), 7)
            self.screen.blit(name, (panel.left + 32, zy))
            wert = FONT2B.render("%i" % self.points[p], 1, TINTE)
            self.screen.blit(wert, wert.get_rect(topright=(panel.right - 12, zy)))
            zy += zeilenH
        # Restzeit als Balken
        restSek = max(0, (FPSGAME * GAMELENGTH - self.game.frames) // (FPSGAME * einstellungen.werte["tempo"]))
        anteil = min(1, self.game.frames / (FPSGAME * GAMELENGTH))
        # Artenvielfalt (Bonus auf alle Punkte)
        eigeneArten = len(self.game.artenProSpieler().get(0, ()))
        vielfalt = FONT3.render("Vielfalt: %i %s (+%i %%)" % (eigeneArten, "Art" if eigeneArten == 1 else "Arten",
                                                              round(100 * (self.game.vielfaltFaktor(eigeneArten) - 1))),
                                1, (60, 110, 60))
        self.screen.blit(vielfalt, (panel.left + 12, panel.bottom - 74))
        zeit = FONT3.render("Zeit: noch %i:%02i" % divmod(restSek, 60), 1, TINTE)
        self.screen.blit(zeit, (panel.left + 12, panel.bottom - 50))
        balken = pygame.Rect(panel.left + 12, panel.bottom - 24, panel.width - 24, 12)
        pygame.draw.rect(self.screen, (225, 215, 195), balken, border_radius=6)
        pygame.draw.rect(self.screen, (120, 170, 90), (balken.left, balken.top, int(balken.width * anteil), balken.height), border_radius=6)
        pygame.draw.rect(self.screen, TINTE, balken, 2, border_radius=6)
        oben = panel.bottom + 14
        if hasattr(self, "auftraege"):  # eigener Geheimauftrag mit Fortschritt
            auftrag = self.auftraege[0]
            erfuellt, fortschritt = auftrag["pruefen"](self.game, 0)
            zeilen = [(FONT2B, "Geheimauftrag", TINTE), (FONT3, auftrag["name"], (150, 90, 30))]
            zeilen += [(FONT3, z, TINTE) for z in umbrechen(auftrag["text"], FONT3, panel.width - 24)]
            zeilen.append((FONT3, ("erfüllt! " if erfuellt else "") + fortschritt, (60, 140, 60) if erfuellt else (130, 110, 90)))
            hoehe = sum(f.get_linesize() for f, _, _ in zeilen) + 18
            box = self.leistenPanel(oben, hoehe)
            if erfuellt:
                pygame.draw.rect(self.screen, (90, 170, 90), box, 3, border_radius=14)
            zy = box.top + 8
            for font, text, farbe in zeilen:
                self.screen.blit(font.render(text, 1, farbe), (box.left + 12, zy))
                zy += font.get_linesize()
            oben = box.bottom + 14
        if nurPunkte or not self.botLog:
            return
        # Letzte KI-Zuege, umgebrochen auf die Leistenbreite; so viel, wie bis zur Steuerungshilfe passt
        breite = panel.width - 24
        zeilen = []
        for bot, aktionen in self.botLog:
            zeilen.append((bot.name, FARBENSPIELER[bot.player]))
            for aktion in aktionen or ["nichts (Zug früher beendet)"]:
                for n, teil in enumerate(umbrechen(aktion, FONT3, breite - 12)):
                    zeilen.append((("\u2022 " if n == 0 else "   ") + teil, TINTE))
        platz = (HOEHE - 130) - oben - 50
        maxZeilen = max(0, platz // 21)
        if maxZeilen < len(zeilen):
            zeilen = zeilen[:max(0, maxZeilen - 1)] + [("\u2026", TINTE)]
        log = self.leistenPanel(oben, 48 + 21 * len(zeilen))
        t = FONT2B.render("Letzte KI-Züge", 1, TINTE)
        self.screen.blit(t, (log.left + 12, log.top + 8))
        zy = log.top + 38
        for text, farbe in zeilen:
            self.screen.blit(FONT3.render(text, 1, farbe), (log.left + 12, zy))
            zy += 21

    def statusSinglePlayer(self):
        if self.bots:
            self.statusGegenKI()
        a = 0
        a += 30
        # (die Infos zu Herden gibt es per Klick im Infofenster, nicht mehr als Text ueber der Karte)
        if self.zeigeStats:
            self.anzeige = {"Herden:": (len(self.gameInfo)),
                            "Tiere:": self.gesTiere}
            a = 50
            for stats in self.anzeige:
                text = self.font2.render(stats + "%i" % self.anzeige[stats], 1, (0, 0, 0))
                self.screen.blit(text, [30, a])
                a += 30

            playerAnimals = len(TIERE) * [0]
            moeglicheTiere = list(TIERE.keys())
            playerPts = 0
            for tier in self.gameInfo:
                desc = self.getDesc(tier)
                plr = self.getPlayer(tier)
                pop = self.getAnzahl(tier)
                playerAnimals[moeglicheTiere.index(desc)] += pop
                playerPts += (POINTS[desc] * pop)
            text = self.font2.render("Wert der Tiere: %i" % (playerPts),
                                     1, SCHWARZ)
            self.screen.blit(text, [30, a])
            a += 30
            for tierNR in range(len(moeglicheTiere)):
                anz = playerAnimals[tierNR]
                if anz > 0:
                    zahl = playerAnimals[tierNR]
                    text = self.font2.render(moeglicheTiere[tierNR] + ": %i" % zahl,
                                             1, (0, 0, 255))
                    self.screen.blit(text, [30, a])
                    a += 30

    def nextcard(self):
        self.kartenspielen = False
        if self.kartenGespielt >= ANZAHLKARTENSPIELEN:
            self.zugpause = False
        else:
            self.cardpick = True

    def endgamescreen(self):
        namen = ["Spieler %i" % p for p in range(self.playerCount)]
        titel = "Game over"
        rangliste = sorted(range(self.playerCount), key=lambda p: -self.points[p])
        if self.singleplayer and self.bots:
            namen = ["Du"] + [bot.name for bot in self.bots]
            sieger = rangliste[0]
            if self.playerCount > 1 and self.points[rangliste[0]] == self.points[rangliste[1]]:
                titel = "Unentschieden!"
            elif sieger == 0:
                titel = "Du hast gewonnen!"
            else:
                titel = "%s hat gewonnen!" % self.bots[sieger - 1].kurz
        if not getattr(self, "endeTon", True):  # einmal Sieg- oder Niederlagen-Ton
            self.endeTon = True
            toene.spielen("sieg" if rangliste[0] == 0 else "niederlage")
        titelBild = FONT2BIG.render(titel, 1, TINTE)
        mitDiagramm = self.singleplayer and len(getattr(self, "punkteVerlauf", [])) > 1
        hoehe = 190 + 40 * self.playerCount + (320 if mitDiagramm else 0)
        box = pygame.Rect(0, 0, min(BREITE - 20, max(900, titelBild.get_width() + 80)), min(HOEHE - 20, hoehe))
        box.center = (BARBREITE // 2, HOEHE // 2)
        box.clamp_ip(self.screen.get_rect())
        pygame.draw.rect(self.screen, HOLZHELL, box, border_radius=24)
        pygame.draw.rect(self.screen, TINTE, box, 4, border_radius=24)
        self.screen.blit(titelBild, titelBild.get_rect(midtop=(box.centerx, box.top + 24)))
        # Rangliste als kleine Tabelle: Platz und Name | beste Art | Punkte
        y = box.top + 28 + titelBild.get_height() + 14
        links, rechts = box.left + 40, box.right - 40
        for platz, player in enumerate(rangliste):
            zeile = pygame.Rect(links - 10, y - 2, rechts - links + 20, 36)
            if platz % 2 == 0:
                pygame.draw.rect(self.screen, (240, 214, 170), zeile, border_radius=8)
            text = FONT2B.render("%i. %s" % (platz + 1, namen[player]), 1, FARBENSPIELER[player])
            self.screen.blit(text, (links, y + 3))
            wert = FONT2B.render("%i" % self.points[player], 1, TINTE)
            self.screen.blit(wert, wert.get_rect(topright=(rechts, y + 3)))
            arten = self.artenPunkte[player] if mitDiagramm else {}
            if arten:  # beste Art dieses Spielers
                beste = max(arten, key=arten.get)
                info = FONT3.render("beste Art: %s" % beste, 1, TINTE)
                self.screen.blit(info, info.get_rect(midleft=(box.centerx - 170, zeile.centery)))
            if hasattr(self, "auftraege") and mitDiagramm:  # Geheimauftraege werden aufgedeckt
                ok = self.auftragErfuellt[player]
                info = FONT3.render("%s: %s" % (self.auftraege[player]["name"], "+%i" % self.auftragsBonus[player] if ok else "verfehlt"),
                                    1, (60, 140, 60) if ok else (150, 120, 100))
                self.screen.blit(info, info.get_rect(midleft=(box.centerx + 60, zeile.centery)))
            y += 40
        if mitDiagramm:
            kurz = ["Du"] + [bot.kurz for bot in self.bots] if self.bots else namen
            self.auswertungZeichnen(pygame.Rect(box.left + 30, y + 14, box.width - 60, 280), kurz)
        text = FONT2.render("M: zurück ins Menü", 1, TINTE)
        self.screen.blit(text, text.get_rect(midbottom=(box.centerx, box.bottom - 14)))

    def endeKlick(self, pos):
        for rect, wahl in getattr(self, "endeReiter", []):
            if rect.collidepoint(pos):
                self.endeAuswahl = wahl
                toene.spielen("klick")
                return True
        return False

    def benachrichtigungen(self, nots):
        jetzt = pygame.time.get_ticks()
        for typ, inhalt in nots:
            if typ == "Mutation":
                # mehrere Texte am selben Tier uebereinander stapeln statt sie zu ueberdecken
                stapel = sum(1 for e in self.effekte if "text" in e and math.dist(e["pos"], inhalt["pos"]) < 40)
                self.effekte.append({"pos": inhalt["pos"], "text": inhalt["text"], "geklappt": inhalt["geklappt"],
                                     "player": inhalt["player"], "start": jetzt, "stapel": stapel})
                eigene = inhalt["player"] == self.eigeneSpielerNr()
                toene.spielen("mutation" if inhalt["geklappt"] else "fehler", 1.0 if eigene else 0.4)
            elif typ == "Explosion":
                self.effekte.append({"typ": "explosion", "pos": inhalt["pos"], "start": jetzt, "groesse": 40})
                toene.spielen("granate")
                self.melden("Explosion auf der Insel!", (255, 170, 90))
            elif typ == "Bau":
                schluessel = (inhalt["spieler"], inhalt["art"])
                if inhalt["spieler"] != -1 and schluessel not in getattr(self, "baueGemeldet", {schluessel}):
                    self.baueGemeldet.add(schluessel)
                    wer = "Deine" if inhalt["spieler"] == 0 else "Die"
                    von = "" if inhalt["spieler"] == 0 else " von %s" % self.spielerName(inhalt["spieler"])
                    self.melden("%s %s%s haben einen Bau gegraben" % (wer, inhalt["art"], von), FARBENSPIELER[inhalt["spieler"]])
            elif typ == "Gelaende":
                if inhalt["felder"]:
                    self.gelaendeMalen(inhalt["felder"], inhalt["terrain"])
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

    DAUER = {"text": 3500, "explosion": 1000, "meteor": 1100, "welle": 1800}

    def effekteZeichnen(self):
        if self.singleplayer:
            self.benachrichtigungen(self.game.retrieveNotifications())
        jetzt = pygame.time.get_ticks()
        self.effekte = [e for e in self.effekte if jetzt - e["start"] < self.DAUER[e.get("typ", "text")]]
        for e in self.effekte:
            typ = e.get("typ", "text")
            t = (jetzt - e["start"]) / self.DAUER[typ]
            if t < 0:
                continue  # Meteore kommen nacheinander
            if typ != "text":
                self.animationZeichnen(e, typ, t)
                continue
            if e["geklappt"]:
                farbe = FARBENSPIELER[e["player"]] if e["player"] >= 0 else TINTE
            else:
                farbe = (130, 80, 60)
            text = FONT2.render(e["text"], 1, farbe)
            schild = pygame.Surface((text.get_width() + 20, text.get_height() + 8), pygame.SRCALPHA)
            pygame.draw.rect(schild, HOLZHELL, schild.get_rect(), border_radius=10)
            pygame.draw.rect(schild, farbe, schild.get_rect(), 2, border_radius=10)
            schild.blit(text, (10, 4))
            schild.set_alpha(int(255 * min(1, 3 * (1 - t))))  # am Ende ausblenden
            x, y = self.getScreenPos(e["pos"])
            self.screen.blit(schild, schild.get_rect(midbottom=(x, y - 20 - 50 * t - 40 * e["stapel"])))

    def animationZeichnen(self, e, typ, t):
        if typ == "welle":  # ganzer Bildschirm kurz rot bzw. blau
            schleier = pygame.Surface(self.screen.get_size(), pygame.SRCALPHA)
            farbe = (255, 120, 40) if e["betrag"] > 0 else (80, 160, 255)
            schleier.fill((*farbe, int(110 * math.sin(math.pi * t))))
            self.screen.blit(schleier, (0, 0))
            return
        x, y = self.getScreenPos(e["pos"])
        z = self.zoomfaktor
        if typ == "meteor":
            if t < 0.45:  # faellt von oben links herein
                f = t / 0.45
                kopf = (int(x - 220 * (1 - f) * z), int(y - 300 * (1 - f) * z))
                pygame.draw.line(self.screen, (255, 200, 120), kopf, (int(kopf[0] - 50 * z), int(kopf[1] - 70 * z)), max(2, int(6 * z)))
                pygame.draw.circle(self.screen, (110, 80, 70), kopf, max(3, int(9 * z)))
                pygame.draw.circle(self.screen, (255, 150, 60), kopf, max(3, int(9 * z)), 2)
                return
            t = (t - 0.45) / 0.55  # danach kleine Explosion
            groesse = 22
        else:
            groesse = e.get("groesse", 40)
        r = int((10 + groesse * t) * z) + 2
        schicht = pygame.Surface((2 * r + 4, 2 * r + 4), pygame.SRCALPHA)
        mitte = (r + 2, r + 2)
        alpha = int(255 * (1 - t))
        pygame.draw.circle(schicht, (120, 110, 100, alpha // 2), mitte, r)               # Rauch
        pygame.draw.circle(schicht, (255, 160, 50, alpha), mitte, int(r * 0.75))         # Feuer
        pygame.draw.circle(schicht, (255, 240, 170, alpha), mitte, int(r * 0.4 * (1 - t)) + 1)
        self.screen.blit(schicht, (x - r - 2, y - r - 2))

    def karteAktualisieren(self):
        # Beim Verschieben nur einmal pro Frame statt bei jedem Mausevent neu ausschneiden
        breite = getattr(self, "karteNeuBreite", None)
        if breite is not None:
            self.karteNeuBreite = None
            self.mapzoomed = zuschneiden_image(self.mapPicture,
                                               self.getMapPos((0, 0)) + mult((breite, HOEHE), 1 / self.zoomfaktor),
                                               self.zoomfaktor)

    def getMapPos(self, pos):
        return mult(abst(self.posmap, pos), 1 / self.zoomfaktor)

    def getScreenPos(self, posOnMap):
        return addieren(mult(posOnMap, self.zoomfaktor, True), self.posmap)

    def zoomKnopfRects(self):
        x = getattr(self, "zoomKnopfX", BARBREITE - 64)
        unten = getattr(self, "zoomKnopfUnten", HOEHE - 72)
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

    def zoomKnoepfeZeichnen(self, x=None):
        self.zoomKnopfX = BARBREITE - 64 if x is None else x
        self.zoomKnopfUnten = HOEHE - 72 - (42 if x is None and hasattr(self, "ticker") else 0)  # ueber dem Ticker
        for rect, plus in zip(self.zoomKnopfRects(), (True, False)):
            gehoben = rect.move(0, -2) if rect.collidepoint(self.mauspos) else rect
            x, y = gehoben.center
            pygame.draw.circle(self.screen, HOLZHELL, (x, y), rect.width // 2)
            pygame.draw.circle(self.screen, TINTE, (x, y), rect.width // 2, 3)
            pygame.draw.line(self.screen, TINTE, (x - 11, y), (x + 11, y), 5)  # als Linien gezeichnet (kein Schriftzeichen noetig)
            if plus:
                pygame.draw.line(self.screen, TINTE, (x, y - 11), (x, y + 11), 5)

    def umgebungsAnzeige(self, platzierteArt=None):
        """Thermometer oben links: Temperatur und Gelaende unter der Maus, Futter, aktive Hitze-/Kaeltewellen.
        Beim Setzen eines Tiers zusaetzlich, ob es ihm dort gefaellt."""
        if not self.singleplayer:
            return
        mapPos = self.getMapPos(self.mauspos)
        if not (0 <= mapPos[0] < self.tilenbrx * 16 and 0 <= mapPos[1] < self.tilenbry * 16) or self.mauspos[0] >= BARBREITE:
            return
        tile = getTile(mapPos)
        terrain = self.game.getTerrain(mapPos)
        temp = self.game.getTemp(terrain, tile)
        zeilen = [(FONT2B.render("%i °C   %s" % (temp, TERRAINNAMEN[terrain]), 1, TINTE)),
                  FONT3.render("Futter hier: %.1f" % self.game.getPflanzenEssen(tile), 1, TINTE)]
        for mod in self.game.modifiers:
            if mod.effectType == "MODTEMPCHANGE":
                rest = mod.duration - (self.game.frames - mod.starttime) / FPSGAME
                zeilen.append(FONT3.render("%s %+i °C (noch %i s)" % ("Hitzewelle" if mod.amount > 0 else "Kältewelle",
                                                                     mod.amount, rest), 1, (190, 70, 40) if mod.amount > 0 else (50, 100, 190)))
        if platzierteArt is not None:
            stats = TIERE[platzierteArt].basestats
            if not self.kannLeben(platzierteArt, mapPos):
                text, farbe = "kann hier nicht leben", (170, 50, 40)
            else:
                text, farbe = wohlfuehlen(stats, temp)
            zeilen.append(FONT3.render("%s: %s" % (platzierteArt, text), 1, farbe))
        breite = max(z.get_width() for z in zeilen) + 70
        box = pygame.Rect(16, 16, breite, sum(z.get_height() + 4 for z in zeilen) + 20)
        pygame.draw.rect(self.screen, (252, 246, 232), box, border_radius=14)
        pygame.draw.rect(self.screen, TINTE, box, 2, border_radius=14)
        # Thermometer: Fuellhoehe von -10 bis 45 °C, Farbe von blau (kalt) nach rot (heiss)
        anteil = min(1, max(0, (temp + 10) / 55))
        farbe = (int(60 + 190 * anteil), 90, int(220 - 180 * anteil))
        roehre = pygame.Rect(box.left + 20, box.top + 12, 12, box.height - 38)
        kugel = (roehre.centerx, roehre.bottom + 8)
        pygame.draw.rect(self.screen, (230, 230, 230), roehre, border_radius=6)
        fuell = pygame.Rect(roehre.left, roehre.bottom - int(roehre.height * anteil), roehre.width, int(roehre.height * anteil) + 6)
        pygame.draw.rect(self.screen, farbe, fuell, border_radius=6)
        pygame.draw.rect(self.screen, TINTE, roehre, 2, border_radius=6)
        pygame.draw.circle(self.screen, farbe, kugel, 10)
        pygame.draw.circle(self.screen, TINTE, kugel, 10, 2)
        y = box.top + 10
        for z in zeilen:
            self.screen.blit(z, (box.left + 52, y))
            y += z.get_height() + 4

    def tierSteckbrief(self, art, kartenRect):
        """Infos zu einer Tierart neben ihrer Karte: Temperatur, Futter, Feinde, Lebensraum, Punkte."""
        stats = TIERE[art].basestats
        futter = (["Pflanzen"] if stats["HerbiV"] else []) + (list(stats["Targets"]) if stats["CarniV"] else [])
        feinde = [name for name, k in TIERE.items() if art in k.basestats["Targets"]]
        if stats["ValidTerrains"] == "all":
            lebt = "überall an Land" + (", fliegt" if stats["Flying"] else "")
        else:
            lebt = ", ".join(sorted({TERRAINNAMEN[t] for t in stats["ValidTerrains"]}))
        zeilen = [(FONT2B, "%s  (%i Punkte pro Tier)" % (art, POINTS[art]), TINTE),
                  (FONT3, "Mag %i °C (wohl von %i bis %i °C)" % (stats["OptimalTemp"], stats["OptimalTemp"] - stats["Temprange"],
                                                             stats["OptimalTemp"] + stats["Temprange"]), (190, 90, 40)),
                  (FONT3, "Frisst: " + ", ".join(futter), TINTE),
                  (FONT3, "Feinde: " + (", ".join(feinde) if feinde else "keine"), TINTE),
                  (FONT3, "Lebt: " + lebt, TINTE),
                  (FONT3, "Herde: %i Tiere, teilt sich ab %i" % (stats["Startpop"], stats["Splitpop"]), TINTE),
                  (FONT3, "Intelligenz %i" % stats["Int"] + (
                      ": gräbt Baue und versteckt sich darin" if stats.get("Graben") else
                      ", gräbt Baue erst ab Intelligenz %i (Mutation Schlau)" % GRABEN_INT
                      if stats["HerbiV"] and stats["Swim"] == 0 and not stats["Flying"] else ""), (90, 90, 140))]
        bilder = []
        for font, text, farbe in zeilen:
            bilder += [font.render(t, 1, farbe) for t in umbrechen(text, font, 330)]
        box = pygame.Rect(0, 0, max(b.get_width() for b in bilder) + 28, sum(b.get_height() + 3 for b in bilder) + 22)
        box.topleft = (kartenRect.right + 10, kartenRect.top)
        if box.right > BREITE:
            box.topright = (kartenRect.left - 10, kartenRect.top)
        box.clamp_ip(self.screen.get_rect())
        pygame.draw.rect(self.screen, (252, 246, 232), box, border_radius=14)
        pygame.draw.rect(self.screen, TINTE, box, 2, border_radius=14)
        y = box.top + 11
        for b in bilder:
            self.screen.blit(b, (box.left + 14, y))
            y += b.get_height() + 3

    # ------------------------------------------------ Layout des Zug-Bildschirms (passt sich der Bildschirmgroesse an)
    STEINREIHENFOLGE = [3, 4, 2, 0, 1]  # Anzeige: Landtiere, Wassertiere, Flieger, Mutationen, Umwelt

    def steinPanel(self):
        breite = min(BREITE - 2 * ButtonGame.BREITE - 120, 1100)
        panel = pygame.Rect(0, 0, max(breite, 560), min(360, HOEHE - 260))
        panel.center = ((BREITE - ButtonGame.BREITE - 40) // 2, HOEHE // 2 - 30)
        return panel

    def steinFelder(self):
        """Ein Feld pro Kategorie (Index wie in ZUGBUTTONS), nebeneinander im Panel."""
        panel = self.steinPanel()
        abstand = 14
        w = (panel.width - 40 - abstand * 4) // 5
        felder = [None] * 5
        for pos, kat in enumerate(self.STEINREIHENFOLGE):
            felder[kat] = pygame.Rect(panel.left + 20 + pos * (w + abstand), panel.top + 82, w, panel.height - 160)
        return felder

    def zugKnoepfe(self):
        b = ButtonGame.BREITE + 20
        x = BREITE - b - 20
        return (pygame.Rect(x, HOEHE - 70, b, 46), pygame.Rect(x, HOEHE - 126, b, 46), pygame.Rect(x, HOEHE - 182, b, 46))

    def knopf(self, rect, text, abzeichen=False):
        gehoben = rect.move(0, -2) if rect.collidepoint(self.mauspos) else rect
        self.screen.blit(pygame.transform.smoothscale(buttons1, rect.size), gehoben)
        rand = 90 if abzeichen else 20  # rechts Platz fuer das Punkte-Abzeichen
        font = next((f for f in (FONT2B, FONT2, FONT3) if f.size(text)[0] < rect.width - rand), FONT3)
        bild = font.render(text, 1, TINTE)
        mitte = (gehoben.centerx - (18 if abzeichen else 0), gehoben.centery)
        self.screen.blit(bild, bild.get_rect(center=mitte))

    def abdunkeln(self, staerke):
        schleier = pygame.Surface(self.screen.get_size(), pygame.SRCALPHA)
        schleier.fill((10, 20, 15, staerke))
        self.screen.blit(schleier, (0, 0))

    def steinPanelZeichnen(self):
        self.abdunkeln(90)
        panel = self.steinPanel()
        pygame.draw.rect(self.screen, (60, 44, 34), panel.move(0, 6), border_radius=26)
        pygame.draw.rect(self.screen, HOLZHELL, panel, border_radius=26)
        pygame.draw.rect(self.screen, TINTE, panel, 4, border_radius=26)
        titelFont = FONT1 if FONT1.size("Welche Karten möchtest du?")[0] < panel.width - 40 else FONT2B
        titel = titelFont.render("Welche Karten möchtest du?", 1, TINTE)
        self.screen.blit(titel, titel.get_rect(midtop=(panel.centerx, panel.top + 18)))
        # eine Schriftgroesse fuer alle Kategorien: die groesste, in die der laengste Name passt
        breiteste = max(ZUGBUTTONS, key=lambda n: FONT2B.size(n)[0])
        namenFont = FONT2B if FONT2B.size(breiteste)[0] < self.buttonszug[0].rect.width - 10 else FONT3
        stein = 26
        for kat, button in enumerate(self.buttonszug):
            feld = button.rect
            hover = feld.collidepoint(self.mauspos)
            pygame.draw.rect(self.screen, (252, 246, 232) if not hover else (255, 252, 240), feld, border_radius=18)
            pygame.draw.rect(self.screen, TINTE if not hover else (200, 140, 50), feld, 3, border_radius=18)
            kreis = min(feld.width - 24, feld.height - 70, 110)
            bild = pygame.transform.smoothscale(buttonzug, (kreis, kreis))
            self.screen.blit(bild, bild.get_rect(midtop=(feld.centerx, feld.top + 10)))
            t = namenFont.render(ZUGBUTTONS[kat], 1, TINTE)
            self.screen.blit(t, t.get_rect(midtop=(feld.centerx, feld.top + 16 + kreis)))
            n = self.stonetype[kat]  # gelegte Steine
            for j in range(n):
                x = feld.centerx - (n * (stein - 6)) // 2 + j * (stein - 6)
                self.screen.blit(pygame.transform.smoothscale(greystone, (stein, stein)), (x, feld.bottom - stein - 10))
        # noch zu legende Steine
        y = panel.bottom - 56
        t = FONT2B.render("Steine übrig:", 1, TINTE)
        start = panel.centerx - (t.get_width() + self.steineOnTable * 40) // 2
        self.screen.blit(t, (start, y + 8))
        for j in range(self.steineOnTable):
            self.screen.blit(pygame.transform.smoothscale(greystone, (36, 36)), (start + t.get_width() + 12 + 40 * j, y))

    def kartenAnordnen(self, karten):
        """Karten in 2 Reihen mittig, so gross wie der Bildschirm erlaubt."""
        bereich = pygame.Rect(30, 90, BREITE - ButtonGame.BREITE - 110, HOEHE - 190)
        spalten = 3
        reihen = (len(karten) + spalten - 1) // spalten
        abstand = 24
        skala = min(1.0, (bereich.height - abstand * (reihen - 1)) / (reihen * 300),
                    (bereich.width - abstand * (spalten - 1)) / (spalten * 200))
        w, h = int(200 * skala), int(300 * skala)
        gesamtB = spalten * w + (spalten - 1) * abstand
        gesamtH = reihen * h + (reihen - 1) * abstand
        x0 = bereich.centerx - gesamtB // 2
        y0 = bereich.centery - gesamtH // 2 + 20
        self.kartenMitte = bereich.centerx
        for i, karte in enumerate(karten):
            karte.rect = pygame.Rect(x0 + (i % spalten) * (w + abstand), y0 + (i // spalten) * (h + abstand), w, h)
            karte.bild = pygame.transform.smoothscale(karte.image, (w, h))

    def brauchtZiel(self, karte):
        return karte.type in ("Landtier", "Wassertier", "Flieger", "Mutation", "Mutiere") or (
            karte.type == "Umwelt" and karte.targeting == "TILE")

    def karteAnwenden(self, karte, pos):
        """Fuehrt die aktive Karte an der Klickposition aus. Alles wird an der Position des Klicks
        berechnet (nicht an der vom letzten gezeichneten Bild), sonst gehen schnelle Klicks verloren."""
        self.mauspos = pos
        mapPos = self.getMapPos(pos)
        herde = self.herdeBei(pos)
        if karte.type in ("Landtier", "Wassertier", "Flieger"):
            art = self.tiere[0]
            if not self.kannLeben(art, mapPos):
                self.hinweis(mapPos, "Hier kann %s nicht leben" % art)
                return
            self.tiere.pop(0)
            self.spawn(art, mapPos)
            if len(self.tiere) == 0:
                self.nextcard()
        elif karte.type == "Mutation":
            if herde is None or self.getId(herde) in self.mutierteTiere:
                self.hinweis(mapPos, "Keine (neue) Herde hier")
                return
            self.addMutation(self.getId(herde), self.mutations_list.pop(0))
            self.mutierteTiere.append(self.getId(herde))
            if len(self.mutations_list) == 0:
                self.nextcard()
        elif karte.type == "Umwelt" and karte.targeting == "TILE":
            self.targets.append(getTile(mapPos))
            if len(self.targets) >= karte.targetNbr:
                karte.spielen(self, self.targets)
                self.nextcard()
        elif karte.type == "Mutiere":
            if herde is None:
                self.hinweis(mapPos, "Keine Herde hier")
                return
            self.mutate(self.getId(herde))
            self.mutated += 1
            if self.mutated >= karte.targetNbr:
                self.nextcard()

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
        self.effekte.append({"pos": mapPos, "text": text, "geklappt": False, "player": -1,
                             "start": pygame.time.get_ticks(), "stapel": 0})

    def kartenHinweis(self, karte):
        if karte.type in ("Landtier", "Wassertier", "Flieger") and self.tiere:
            text = "Klick auf die Karte: %s setzen (noch %i)" % (self.tiere[0], len(self.tiere))
        elif karte.type == "Mutiere":
            text = "Klick auf deine Herden: mutieren (noch %i)" % (karte.targetNbr - self.mutated)
        elif karte.type == "Mutation":
            text = "Klick auf Herden: Mutation geben (noch %i)" % len(self.mutations_list)
        elif karte.type == "Umwelt" and karte.targeting == "TILE":
            text = "Klick auf das Ziel: %s" % karte.desc
        else:
            return
        self.hinweisLeiste(text)

    def hinweisLeiste(self, text):
        bild = FONT2B.render(text, 1, TINTE)
        if bild.get_width() > BARBREITE - 60:  # kleine Bildschirme
            bild = FONT3.render(text, 1, TINTE)
        box = bild.get_rect().inflate(32, 16)
        box.midbottom = (BARBREITE // 2, HOEHE - 16)
        pygame.draw.rect(self.screen, HOLZHELL, box, border_radius=14)
        pygame.draw.rect(self.screen, TINTE, box, 2, border_radius=14)
        self.screen.blit(bild, bild.get_rect(center=box.center))

    def herdeBei(self, pos):
        """Naechste Herde im Umkreis der Bildschirmposition (Tiere sind klein), eigene Herden zuerst."""
        beste, auswahl = None, None
        for obj in self.gameInfo:
            picStr = self.getDesc(obj) + ("FLG" if self.isFlying(obj) else "")
            breite, hoehe = self.workingImages[picStr].get_size()
            abstand = math.dist(self.getScreenPos(self.getPos(obj)), pos)
            if abstand <= max(breite, hoehe) / 2 + 14:
                wahl = (self.getPlayer(obj) != self.eigeneSpielerNr(), abstand)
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

    def herdenInfoZeichnen(self):
        """Infofenster der angeklickten Herde: Werte, Mutationen (mit Pfadfarbe) und was "Mutiere" noch geben kann."""
        herde = self.ausgewaehlteHerde()
        if herde is None:
            return
        mitte = self.getScreenPos(self.getPos(herde))
        pygame.draw.circle(self.screen, (255, 255, 255), mitte, int(16 + 6 * self.zoomfaktor), 3)
        spieler = self.getPlayer(herde)
        if spieler == -1:
            besitzer, farbe = "wild", TINTE
        elif spieler == self.eigeneSpielerNr():
            besitzer, farbe = "deine Herde", FARBENSPIELER[spieler]
        elif self.singleplayer and self.bots:
            besitzer = next((b.name for b in self.bots if b.player == spieler), "KI")
            farbe = FARBENSPIELER[spieler]
        else:
            besitzer, farbe = "Spieler %i" % spieler, FARBENSPIELER[spieler]
        namen = list(self.getMutations(herde))
        breite = 360
        zeilen = []  # (Surface, Abstand davor)
        kopf = pygame.Surface((breite, FONT2B.get_linesize() + 2), pygame.SRCALPHA)
        kopf.blit(FONT2B.render(self.getDesc(herde), 1, TINTE), (0, 0))
        b = FONT3.render(besitzer, 1, farbe)
        kopf.blit(b, (breite - b.get_width(), 6))
        zeilen.append((kopf, 0))
        zeilen.append((FONT3.render("%i Tiere   Hunger %.2f   Fitness %.3f" % (
            self.getAnzahl(herde), self.getHunger(herde), self.getFitness(herde)), 1, TINTE), 0))
        if self.singleplayer and herde.kannGraben():  # Baue dieser Art und dieses Spielers
            zeilen.append((FONT3.render("Baue: %i von %i (mehr mit mehr Tieren und Intelligenz)" % (
                self.game.anzahlBaue(spieler, herde.desc), self.game.maxBaue(herde)), 1, (120, 90, 60)), 0))
        if self.singleplayer:  # Temperatur hier und Wohlfuehlbereich der Art
            temp = self.game.getTemp(herde.terrain, herde.tile)
            text, farbe2 = wohlfuehlen(herde.stats, temp)
            zeilen.append((FONT3.render("%i °C hier, mag %i °C (± %i): %s" % (
                temp, herde.stats["OptimalTemp"], herde.stats["Temprange"], text), 1, farbe2), 0))
        zeilen.append((FONT2B.render("Mutationen (%i von %i)" % (len(knotenDerHerde(namen)), len(ALLE_KNOTEN)), 1, TINTE), 10))
        # kleine Legende: welche Farbe zu welchem Pfad gehoert
        zh = FONT3.get_linesize() + 2  # Zeilenhoehe inkl. Unterlaengen (g, p, ...)
        legende = pygame.Surface((breite, zh), pygame.SRCALPHA)
        x = 0
        for zweig in ZWEIGE:
            pygame.draw.circle(legende, zweig["Farbe"], (x + 6, zh // 2), 6)
            t = FONT3.render(zweig["Name"], 1, (110, 100, 90))
            legende.blit(t, (x + 16, 0))
            x += t.get_width() + 34
        zeilen.append((legende, 0))
        if not namen:
            zeilen.append((FONT3.render("noch keine", 1, (110, 100, 90)), 2))
        for name in namen:
            if name in KNOTEN_NACH_NAME:
                e, i = KNOTEN_NACH_NAME[name]
                mut = skilltreeslug[e][i]["Mutation"]
                punkt, text = ZWEIGE[i]["Farbe"], "%s (Stufe %i): %s" % (mut["Titel"], e + 1, mut["Effekt"])
            else:  # Mutation aus einer Karte, nicht aus dem Baum
                punkt, text = (150, 150, 140), anzeigeName(name)
            teile = umbrechen(text, FONT3, breite - 22)
            zeile = pygame.Surface((breite, zh * len(teile)), pygame.SRCALPHA)
            pygame.draw.circle(zeile, punkt, (8, zh // 2), 7)
            for n, teil in enumerate(teile):
                zeile.blit(FONT3.render(teil, 1, TINTE), (22, zh * n))
            zeilen.append((zeile, 2))
        if spieler == self.eigeneSpielerNr():
            moeglich = naechsteKnoten(namen, self.freigeschaltet)
            if len(knotenDerHerde(namen)) == len(ALLE_KNOTEN):
                text = "Voll mutiert."
            elif moeglich:
                text = "\u201eMutiere\u201c kann noch geben: " + ", ".join(
                    skilltreeslug[e][i]["Mutation"]["Titel"] for e, i in moeglich)
            else:
                text = "\u201eMutiere\u201c kann nichts Neues geben \u2013 schalte im Mutationsbaum mehr frei."
            for n, z in enumerate(umbrechen(text, FONT3, breite)):
                zeilen.append((FONT3.render(z, 1, (60, 90, 60)), 10 if n == 0 else 0))
        zeilen.append((FONT3.render("Klick ins Leere schließt das Fenster", 1, (140, 130, 120)), 10))
        box = pygame.Rect(0, 0, breite + 28, sum(z.get_height() + abstand + 2 for z, abstand in zeilen) + 24)
        box.topright = (BARBREITE - 16, 16)
        pygame.draw.rect(self.screen, (252, 246, 232), box, border_radius=16)
        pygame.draw.rect(self.screen, farbe, box, 3, border_radius=16)
        y = box.top + 12
        for z, abstand in zeilen:
            y += abstand
            self.screen.blit(z, (box.left + 14, y))
            y += z.get_height() + 2

    def eigeneSpielerNr(self):
        return 0 if self.singleplayer else self.playerNumber

    def getMouseTile(self):
        return getTile(self.getMapPos(self.mauspos))

    # Interpretiere die server messages
    def interpretServerMsg(self, incMsg):
        action, self.points, self.playerCount, self.gameInfo, \
                self.plantFoodInTile,self.objectInfoInTile, self.notifications = incMsg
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

    # Befehle an Server
    def spawn(self, tierDesc, pos, anzahl=1):
        toene.spielen("setzen")
        if self.singleplayer:
            for i in range(anzahl):
                self.game.addCreature(TIERE[tierDesc], pos, 0)
        else:
            self.msg.append((SPAWNTIER, tierDesc, pos, anzahl))

    def addMutation(self, tierId, mutation):
        if self.singleplayer:
            self.game.giveMutation(tierId, mutation)
        else:
            self.msg.append((GIVEMUTATION, tierId, mutation))

    def doevent(self, event, targets=None):
        if self.singleplayer:
            EVENTS[event](self.game, targets)
        else:
            self.msg.append((DOEVENT, event, targets))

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
    imges = prepareAnimalImages()
    prepareOtherImages()
    Execute(screen, imges)
