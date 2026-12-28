"""Was rund um die Partie passiert (Client-Seite): Wildtiere, Geheimauftraege und Herausforderungen, Nachrichtenticker,
Jahreszeiten-/Tageszeit-Anzeige.
Execute (client.py) erbt von WeltMixin."""
import math

import pygame

import artenbuch
import auftraege
import ereignisse
import herausforderungen
import toene
from Bildermusicsounds import *
from gameconstants import *
from oekoansicht import panel
from skilltreeclass import umbrechen
from terrainstats import *

JAHRESZEITFARBEN = {"Frühling": (120, 190, 90), "Sommer": (240, 170, 50), "Herbst": (200, 110, 50), "Winter": (110, 160, 220)}
JAHRESZEITTEXT = {"Frühling": "Der Frühling ist da: Pflanzen wachsen besonders gut",
                  "Sommer": "Sommer: es wird heiß (+8 °C)",
                  "Herbst": "Herbst: es wird kühler, Pflanzen wachsen langsamer",
                  "Winter": "Der Winter kommt: -12 °C, kaum noch Futter"}


class WeltMixin:
    # ---------------------------------------------------------------- Start
    def weltStart(self, neu=True):
        """neu=False: ein Spielstand wird fortgesetzt, die Tiere sind also schon da."""
        if self.herausforderung:
            if neu:
                self.herausforderung["start"](self.game)
            self.ziele = [{"text": text, "pruefen": pruefen, "ende": ende, "erreicht": False, "stand": ""}
                          for text, pruefen, ende in self.herausforderung["ziele"]]
            self.zielePruefen(zaehlen=False)
        elif neu:
            self.game.wildtiereAussetzen()
            self.game.ereignisse = ereignisse.planen(self.spielRunden)
        self.auftragErfuellt = [False] * self.playerCount
        self.auftragGehalten = [0] * self.playerCount  # in so vielen gezaehlten Runden war er erfuellt
        self.auftragsBonus = [0] * self.playerCount
        self.abgerechnet = False
        self.ticker = []        # [Text, Farbe, x-Position]
        self.tickerX = None
        if not neu:
            self.melden("Willkommen zurück! Es geht weiter in Runde %i." % (self.game.runde() + 1), (255, 220, 120))
        self.chronikStand = None
        self.saisonZuletzt = None
        self.ersteNacht = True
        self.partikel = []
        self.daemmeGemeldet = set()
        self.herdenZuletzt = {}  # Herden-ID -> (Groesse, Position, Zeit des letzten Partikels)
        self.baueGemeldet = set()  # (Spieler, Art), deren erster Bau schon im Ticker stand

    # ---------------------------------------------------------------- Nachrichtenticker
    def melden(self, text, farbe=(250, 240, 215)):
        if self.singleplayer and not any(t == text for t, _ in self.ticker):
            self.ticker.append([text, farbe])
            self.ticker = self.ticker[:1] + self.ticker[1:][-6:]  # die laufende Meldung nicht wegwerfen

    def spielerName(self, spieler):
        if spieler == 0:
            return "dir"
        return self.bots[spieler - 1].kurz if 0 < spieler <= len(self.bots) else "Spieler %i" % spieler

    def chronik(self):
        """Nach jeder Wertung: Schlagzeilen ueber Booms, Einbrueche, ausgestorbene Arten, Fuehrungswechsel."""
        bestand = {}
        for t in self.game.livingThings:
            if t.alive and t.player != -1:
                bestand[(t.player, t.desc)] = bestand.get((t.player, t.desc), 0) + t.popGroesse
        fuehrung = max(range(self.playerCount), key=lambda p: self.points[p])
        if self.chronikStand is not None:
            alt, alteFuehrung = self.chronikStand
            for (spieler, art), vorher in alt.items():
                jetzt = bestand.get((spieler, art), 0)
                farbe = FARBENSPIELER[spieler]
                if jetzt == 0 and vorher >= 5:
                    if spieler != 0:  # eigene Arten meldet benachrichtigungen() sofort und mit dem Grund
                        self.melden("%s von %s ausgestorben" % (art, self.spielerName(spieler)), farbe)
                elif vorher >= 20 and jetzt < vorher * 0.4:
                    self.melden("Einbruch: %s von %s -%i %%" % (art, self.spielerName(spieler), 100 * (1 - jetzt / vorher)), farbe)
                elif vorher >= 10 and jetzt >= 2 * vorher and jetzt - vorher >= 30:
                    self.melden("Boom bei %s: %s +%i %%" % (self.spielerName(spieler), art, 100 * (jetzt / vorher - 1)), farbe)
            if fuehrung != alteFuehrung and self.points[fuehrung] > 0:
                self.melden(("Du übernimmst die Führung!" if fuehrung == 0 else
                             "%s übernimmt die Führung!" % self.spielerName(fuehrung)), FARBENSPIELER[fuehrung])
        neueArten = {a for (_, a) in bestand} - {a for (_, a) in (self.chronikStand[0] if self.chronikStand else {})}
        for art in sorted(neueArten):
            if self.chronikStand is not None:
                self.melden("Neu auf der Insel: %s" % art)
        self.chronikStand = (bestand, fuehrung)
        if not self.bots:
            return
        # eigener Geheimauftrag gerade erfuellt?
        erfuellt, _ = auftraege.pruefen(self.game, 0)
        if erfuellt and not self.auftragErfuellt[0]:
            self.melden("Geheimauftrag „%s“ erfüllt! Halte es, das zahlt sich jede Runde aus." % self.game.auftraege[0], (255, 220, 120))
        self.auftragErfuellt[0] = erfuellt
        for spieler in range(1, self.playerCount):  # von den Gegnern erfaehrt man nur, dass sie auf einem guten Weg sind
            if auftraege.pruefen(self.game, spieler)[0] != self.auftragErfuellt[spieler]:
                self.auftragErfuellt[spieler] = not self.auftragErfuellt[spieler]
                self.melden("%s %s" % (self.spielerName(spieler), "erfüllt gerade einen Geheimauftrag" if self.auftragErfuellt[spieler]
                                       else "verfehlt den Geheimauftrag wieder"), FARBENSPIELER[spieler])

    def weltPruefen(self):
        """Jedes Bild: Wechsel der Jahreszeit, erste Nacht."""
        if self.herausforderung and self.game.frames % FPSGAME == 0:
            for ziel in self.ziele:
                if not ziel["erreicht"]:
                    ziel["stand"] = ziel["pruefen"](self.game, self.points)[1]
        name = self.game.jahreszeit()[0]
        if name != self.saisonZuletzt:
            if self.saisonZuletzt is not None or self.game.runde() == 0:
                self.melden(JAHRESZEITTEXT[name], JAHRESZEITFARBEN[name])
            self.saisonZuletzt = name
        if self.ersteNacht and self.game.istNacht():
            self.ersteNacht = False
            self.melden("Die erste Nacht: Füchse, Wölfe und Frösche jagen jetzt besser", (180, 190, 255))

    def tickerZeichnen(self, breite):
        hoehe = 38
        band = pygame.Rect(0, HOEHE - hoehe, breite, hoehe)
        schicht = pygame.Surface(band.size, pygame.SRCALPHA)
        schicht.fill((30, 26, 22, 190))
        self.screen.blit(schicht, band)
        schild = FONT3.render("INSEL-NEWS", 1, (255, 210, 120))
        self.screen.blit(schild, schild.get_rect(midleft=(10, band.centery)))
        if not self.ticker:
            return
        if self.tickerX is None:
            self.tickerX = breite
        x = self.tickerX
        start = 24 + schild.get_width()
        clip = self.screen.get_clip()
        self.screen.set_clip(pygame.Rect(start, band.top, breite - start, hoehe))
        for text, farbe in self.ticker:
            bild = FONT2.render(text, 1, farbe)
            self.screen.blit(bild, bild.get_rect(midleft=(x, band.centery)))
            x += bild.get_width() + 60
            punkt = FONT2.render("•", 1, (160, 140, 120))
            self.screen.blit(punkt, punkt.get_rect(midleft=(x - 36, band.centery)))
        self.screen.set_clip(clip)
        self.tickerX -= 2
        erste = FONT2.render(self.ticker[0][0], 1, (0, 0, 0))
        if self.tickerX + erste.get_width() + 60 < start:  # erste Meldung ganz durchgelaufen
            self.tickerX += erste.get_width() + 60
            self.ticker.pop(0)
            if not self.ticker:
                self.tickerX = None

    # ---------------------------------------------------------------- Jahreszeit, Tag und Nacht
    def saisonAnzeige(self, breite):
        name = self.game.jahreszeit()[0]
        farbe = JAHRESZEITFARBEN[name]
        runde = "Runde %i" % (min(self.game.runde() + 1, self.spielRunden) if not self.sandbox else self.game.runde() + 1)
        text = FONT2B.render("%s  ·  %s" % (name, runde if self.sandbox else "%s/%i" % (runde, self.spielRunden)) +
                             ("  ·  Pause" if self.angehalten and not self.zugpause else ""), 1, TINTE)
        box = text.get_rect().inflate(70, 14)
        box.midtop = (breite // 2, 12)
        pygame.draw.rect(self.screen, (252, 246, 232), box, border_radius=box.height // 2)
        pygame.draw.rect(self.screen, farbe, box, 3, border_radius=box.height // 2)
        self.screen.blit(text, (box.left + 52, box.top + 7))
        self.vorhersageZeichnen(box)
        # Sonne bzw. Mond
        mitte = (box.left + 26, box.centery)
        if self.game.istNacht():
            pygame.draw.circle(self.screen, (230, 230, 200), mitte, 11)
            pygame.draw.circle(self.screen, (252, 246, 232), (mitte[0] + 5, mitte[1] - 3), 10)
        else:
            pygame.draw.circle(self.screen, (255, 200, 60), mitte, 9)
            for k in range(8):
                a = k * math.pi / 4
                pygame.draw.line(self.screen, (255, 170, 50), (mitte[0] + 12 * math.cos(a), mitte[1] + 12 * math.sin(a)),
                                 (mitte[0] + 16 * math.cos(a), mitte[1] + 16 * math.sin(a)), 2)

    # ---------------------------------------------------------------- Gelaende neu bemalen
    def vorhersageZeichnen(self, ueber):
        """Kleines Schild unter der Jahreszeit: welches Inselereignis steht bevor?"""
        naechstes = ereignisse.vorhersage(self.game)
        if naechstes is None or (self.herausforderung and self.herausforderung.get("anleitung")) or self.phase in ("steine", "wahl", "entscheidung") and self.zugpause:
            return  # beim Steinelegen steht die Vorhersage im Rundenbericht
        name, in_runden = naechstes
        text = FONT3B.render("%s: %s" % ("Gleich" if in_runden == 0 else "Nächste Runde", name), 1, TINTE)
        schild = text.get_rect().inflate(28, 8)
        schild.midtop = (ueber.centerx, ueber.bottom + 6)
        pygame.draw.rect(self.screen, ereignisse.EREIGNISSE[name][2], schild, border_radius=schild.height // 2)
        pygame.draw.rect(self.screen, TINTE, schild, 2, border_radius=schild.height // 2)
        self.screen.blit(text, text.get_rect(center=schild.center))

    # ---------------------------------------------------------------- Geheimauftraege
    def auftraegeZaehlen(self):
        """Nach jedem Spielschritt: am Rundenende festhalten, wer seinen Auftrag gerade erfuellt."""
        if not self.bots or not auftraege.wirdGezaehlt(self.game.frames, self.spielRunden):
            return
        for spieler in range(self.playerCount):
            self.auftragGehalten[spieler] += auftraege.pruefen(self.game, spieler)[0]
        if self.game.frames == (self.spielRunden - 1) * SEKUNDENZUG * FPSGAME:
            self.melden("Die letzte Runde beginnt!", (255, 220, 120))

    def auftraegeAbrechnen(self):
        if self.abgerechnet or not self.bots:
            return
        self.abgerechnet = True
        for spieler in range(self.playerCount):
            if self.auftragGehalten[spieler]:
                self.auftragsBonus[spieler] = auftraege.bonus(self.points[spieler], self.auftragGehalten[spieler])
                self.points[spieler] += self.auftragsBonus[spieler]
        self.punkteVerlauf.append(list(self.points))  # die Kurve soll beim Endstand aufhoeren

    # ---------------------------------------------------------------- Tiere zeichnen (mit Animation)

    # ---------------------------------------------------------------- Herausforderungen
    def zielePruefen(self, zaehlen=True):
        """Prueft die Ziele der Herausforderung. True, wenn alle geschafft sind (oder die letzte Runde vorbei ist)."""
        letzte = self.game.frames >= FPSGAME * SEKUNDENZUG * self.spielRunden
        for ziel in self.ziele:
            if ziel["erreicht"]:
                continue
            geschafft, ziel["stand"] = ziel["pruefen"](self.game, self.points)
            if zaehlen and geschafft and (letzte or not ziel["ende"]):
                ziel["erreicht"] = True
                self.melden("Ziel erreicht: %s" % ziel["text"], (255, 220, 120))
                toene.spielen("freischalten")
        artenbuch.sterneSetzen(self.herausforderung["id"], sum(z["erreicht"] for z in self.ziele))
        return letzte or all(z["erreicht"] for z in self.ziele) and not self.herausforderung.get("bisZumSchluss")

    def zieleZeichnen(self, rect):
        """Name und Ziele der Herausforderung (im Rundenbericht)."""
        self.screen.blit(FONT3B.render(self.herausforderung["name"], 1, TINTE), rect.topleft)
        y = rect.top + 27
        for ziel in self.ziele:
            self.stern((rect.left + 11, y + 11), 11, ziel["erreicht"])
            for n, zeile in enumerate(umbrechen("%s (%s)" % (ziel["text"], "geschafft" if ziel["erreicht"] else ziel["stand"]),
                                                FONT4, rect.width - 34)):
                self.screen.blit(FONT4.render(zeile, 1, (60, 130, 60) if ziel["erreicht"] else TINTE), (rect.left + 32, y + 2 + 17 * n))
            y += 8 + 17 * (n + 1)
        tipp = umbrechen(self.herausforderung["tipp"], FONT4, rect.width)
        if y + 17 * len(tipp) < rect.bottom + 6:  # ganz oder gar nicht
            for zeile in tipp:
                self.screen.blit(FONT4.render(zeile, 1, (130, 100, 60)), (rect.left, y + 2))
                y += 17

    def zielPanel(self, y, grenze):
        """Ziele in der Seitenleiste, bei "Erste Schritte" darunter der naechste Hinweis."""
        breite = BREITE - BARBREITE - 48
        texte = []
        for ziel in self.ziele:
            texte.append((ziel, umbrechen(ziel["text"], FONT4, breite - 26)))
        hoehe = 14 + sum(17 * (len(t) + 1) + 6 for _, t in texte)
        if y + hoehe > grenze:  # wenig Platz: nur Sterne und Zwischenstand
            texte = [(ziel, []) for ziel, _ in texte]
            hoehe = 14 + 23 * len(texte)
        if y + hoehe > grenze:
            return y
        box = self.leistenPanel(y, hoehe)
        zy = box.top + 8
        for ziel, zeilen in texte:
            self.stern((box.left + 21, zy + 10), 10, ziel["erreicht"])
            for zeile in zeilen:
                self.screen.blit(FONT4.render(zeile, 1, TINTE), (box.left + 38, zy))
                zy += 17
            self.screen.blit(FONT4.render("geschafft" if ziel["erreicht"] else ziel["stand"], 1,
                                          (60, 140, 60) if ziel["erreicht"] else (150, 110, 80)), (box.left + 38, zy))
            zy += 23
        return box.bottom + 10

    def lehrerZeichnen(self):
        """Sprechblase mit dem naechsten Schritt (nur in der gefuehrten Herausforderung)."""
        if not (self.herausforderung and self.herausforderung.get("anleitung")) or self.gameover:
            return
        schmal = self.ausgewaehlteHerde() is not None  # rechts steht dann das Infofenster der Herde
        oben = self.zugpause and HOEHE < 800 and self.phase != "spielen"  # wenig Platz: anstelle des Schilds mit der Jahreszeit
        breite = min(780, BARBREITE - 160) if oben else min(560, BARBREITE - 500) if schmal else 560
        zeilen = umbrechen(herausforderungen.lehrerText(self), FONT3, breite)
        box = pygame.Rect(0, 0, breite + 100, 22 + 23 * len(zeilen))
        platz = self.zugpause and self.phase != "spielen" or BARBREITE >= 1400  # sonst steht links oben das Thermometer im Weg
        box.midtop = (BARBREITE // 2, 3) if oben else (BARBREITE // 2 + 40, 60 if platz else 150)
        if schmal:
            box.right = BARBREITE - 390
        self.lehrerUnten = box.bottom
        panel(self.screen, box, fuellung=(255, 248, 214), rand=(214, 150, 60), radius=18)
        bild = self.tierbilder.holen("Kaninchen", False, None, 54, False)
        self.screen.blit(bild, bild.get_rect(center=(box.left + 40, box.centery + 3 * math.sin(pygame.time.get_ticks() / 300))))
        for n, zeile in enumerate(zeilen):
            self.screen.blit(FONT3.render(zeile, 1, TINTE), (box.left + 82, box.top + 10 + 23 * n))
