"""Was die Insel lebendig macht (Client-Seite): Wildtiere und Geheimauftraege beim Start, Nachrichtenticker,
Jahreszeiten-/Tageszeit-Anzeige, Nacht-Toenung, neu bemaltes Gelaende und kleine Tier-Animationen.
Execute (client.py) erbt von WeltMixin."""
import math
import random

import pygame

import auftraege
from Bildermusicsounds import *
from gameconstants import *
from terrainstats import *

# Farben fuer neu bemaltes Gelaende (wie im Kartengenerator tools/maps.py)
GELAENDEFARBEN = {FOREST: (78, 154, 84), DESERT: (240, 206, 136), COASTWATER: (112, 192, 218)}
JAHRESZEITFARBEN = {"Frühling": (120, 190, 90), "Sommer": (240, 170, 50), "Herbst": (200, 110, 50), "Winter": (110, 160, 220)}
JAHRESZEITTEXT = {"Frühling": "Der Frühling ist da: Pflanzen wachsen besonders gut",
                  "Sommer": "Sommer: es wird heiß (+8 °C)",
                  "Herbst": "Herbst: es wird kühler, Pflanzen wachsen langsamer",
                  "Winter": "Der Winter kommt: -12 °C, kaum noch Futter"}


class WeltMixin:
    # ---------------------------------------------------------------- Start
    def weltStart(self):
        self.game.wildtiereAussetzen()
        self.auftraege = auftraege.verteilen(self.playerCount)
        self.auftragErfuellt = [False] * self.playerCount
        self.auftragsBonus = [0] * self.playerCount
        self.abgerechnet = False
        self.ticker = []        # [Text, Farbe, x-Position]
        self.tickerX = None
        self.chronikStand = None
        self.saisonZuletzt = None
        self.ersteNacht = True
        self.partikel = []
        self.herdenZuletzt = {}  # Herden-ID -> (Groesse, Position, Zeit des letzten Partikels)
        self.baueGemeldet = set()  # (Spieler, Art), deren erster Bau schon im Ticker stand

    # ---------------------------------------------------------------- Nachrichtenticker
    def melden(self, text, farbe=(250, 240, 215)):
        if not hasattr(self, "ticker"):
            return
        self.ticker.append([text, farbe])
        self.ticker = self.ticker[-8:]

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
                    self.melden("%s %s ausgestorben" % (art, "bei dir" if spieler == 0 else "von " + self.spielerName(spieler)), farbe)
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
        # eigener Geheimauftrag gerade erfuellt?
        erfuellt, _ = self.auftraege[0]["pruefen"](self.game, 0)
        if erfuellt and not self.auftragErfuellt[0]:
            self.melden("Geheimauftrag „%s“ gerade erfüllt - halte es bis zum Ende!" % self.auftraege[0]["name"], (255, 220, 120))
        self.auftragErfuellt[0] = erfuellt

    def weltPruefen(self):
        """Jedes Bild: Wechsel der Jahreszeit, erste Nacht."""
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
    def himmelZeichnen(self, breite):
        dunkel = self.game.dunkelheit()
        if dunkel > 0:
            schicht = pygame.Surface((breite, HOEHE), pygame.SRCALPHA)
            schicht.fill((15, 25, 70, int(105 * dunkel)))
            self.screen.blit(schicht, (0, 0))

    def saisonAnzeige(self, breite):
        name = self.game.jahreszeit()[0]
        farbe = JAHRESZEITFARBEN[name]
        runden = max(1, int(GAMELENGTH // SEKUNDENZUG))
        text = FONT2B.render("%s  ·  Runde %i/%i" % (name, self.game.runde() + 1, runden), 1, TINTE)
        box = text.get_rect().inflate(70, 14)
        box.midtop = (breite // 2, 12)
        pygame.draw.rect(self.screen, (252, 246, 232), box, border_radius=box.height // 2)
        pygame.draw.rect(self.screen, farbe, box, 3, border_radius=box.height // 2)
        self.screen.blit(text, (box.left + 52, box.top + 7))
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
    def gelaendeMalen(self, felder, terrain):
        farbe = GELAENDEFARBEN.get(terrain, (150, 150, 150))
        rng = random.Random(len(felder))
        for x, y in felder:
            rect = pygame.Rect(x * 16, y * 16, 16, 16)
            pygame.draw.rect(self.mapPicture, farbe, rect)
            for _ in range(3):  # etwas Struktur: Baeume, Risse, Wellen
                px, py = rect.left + rng.randint(2, 13), rect.top + rng.randint(2, 13)
                if terrain == FOREST:
                    pygame.draw.circle(self.mapPicture, (50, 120, 60), (px, py), 3)
                elif terrain == DESERT:
                    pygame.draw.line(self.mapPicture, (200, 160, 100), (px - 3, py), (px + 3, py + 1), 1)
                else:
                    pygame.draw.line(self.mapPicture, (170, 220, 240), (px - 3, py), (px + 3, py), 1)
        self.karteNeuBreite = BREITE if getattr(self, "zugpause", False) else BARBREITE

    # ---------------------------------------------------------------- Geheimauftraege
    def auftraegeAbrechnen(self):
        if self.abgerechnet or not self.singleplayer:
            return
        self.abgerechnet = True
        for spieler in range(self.playerCount):
            erfuellt, _ = self.auftraege[spieler]["pruefen"](self.game, spieler)
            self.auftragErfuellt[spieler] = erfuellt
            if erfuellt:
                self.auftragsBonus[spieler] = auftraege.bonus(self.points[spieler])
                self.points[spieler] += self.auftragsBonus[spieler]

    # ---------------------------------------------------------------- Tiere zeichnen (mit Animation)
    def baueZeichnen(self, sichtbreite):
        """Erdhuegel mit Loch; sitzt eine Herde drin, schauen zwei Augenpaare heraus."""
        if not self.singleplayer:
            return
        z = self.zoomfaktor
        versteckt = {}
        for obj in self.gameInfo:
            if obj.istVersteckt():
                versteckt[tuple(map(int, obj.getPos()))] = obj
        for bau in self.game.baue:
            x, y = self.getScreenPos(bau["pos"])
            if not (-20 < x < sichtbreite + 20 and -20 < y < HOEHE + 20):
                continue
            w, h = max(8, int(16 * z)), max(5, int(9 * z))
            pygame.draw.ellipse(self.screen, (150, 110, 70), (x - w, y - h // 2, 2 * w, h + 2))
            pygame.draw.ellipse(self.screen, (40, 28, 20), (x - w // 2, y - h // 4, w, h // 2 + 2))
            if bau["spieler"] != -1 and self.zeigeSpieler:
                pygame.draw.circle(self.screen, FARBENSPIELER[bau["spieler"]], (x + w, y - h // 2), max(2, int(2 * z)))
            if tuple(map(int, bau["pos"])) in versteckt:
                for dx in (-0.35, 0.35):  # Augen im Loch
                    ex = int(x + dx * w)
                    pygame.draw.circle(self.screen, (255, 255, 230), (ex, y), max(2, int(2.2 * z)))
                    pygame.draw.circle(self.screen, (20, 20, 20), (ex, y), max(1, int(1.1 * z)))

    def herdenZeichnen(self, sichtbreite):
        jetzt = pygame.time.get_ticks()
        t = jetzt / 1000
        z = self.zoomfaktor
        gesehen = set()
        self.baueZeichnen(sichtbreite)
        for obj in self.gameInfo:
            desc = self.getDesc(obj)
            fliegt = self.isFlying(obj)
            img = self.workingImages[desc + ("FLG" if fliegt else "")]
            x, y = self.getScreenPos(self.getPos(obj))
            herdenId = self.getId(obj)
            phase = t * 9 + herdenId * 1.7
            if self.singleplayer:
                bewegt = obj.getRealSpeed() > 0.5
                schwimmt = obj.basestats["Swim"] >= 2 and desc != "Frosch"
            else:
                bewegt, schwimmt = True, desc in ("Doktorfisch", "Hai", "Krabbe")
            if fliegt:
                dy = math.sin(phase * 1.4) * 2.5 * z        # Fluegelschlag
            elif schwimmt:
                dy = math.sin(phase * 0.5) * 1.5 * z        # sanftes Schaukeln
            else:
                dy = -abs(math.sin(phase)) * 2.5 * z if bewegt else 0  # Huepfen beim Laufen
            rect = img.get_rect(center=(x, y + dy))
            if self.singleplayer and obj.istVersteckt():
                rect = rect.move(-100000, 0)  # im Bau: nur die Augen sind zu sehen (baueZeichnen)
            if rect.colliderect((0, 0, sichtbreite, HOEHE)):
                self.screen.blit(img, rect)
                self.gesTiere += self.getAnzahl(obj)
                if self.getPlayer(obj) != -1 and self.zeigeSpieler:
                    pygame.draw.circle(self.screen, FARBENSPIELER[self.getPlayer(obj)], (x, int(y + dy)), int(3 * z))
            # Geburten, Tode, Fressen -> kleine Partikel (nur Singleplayer kennt die Herden genau)
            if self.singleplayer and hasattr(self, "herdenZuletzt"):
                gesehen.add(herdenId)
                pos = self.getPos(obj)
                groesse = self.getAnzahl(obj)
                vorher = self.herdenZuletzt.get(herdenId)
                if vorher is not None and jetzt - vorher[2] > 900:
                    if groesse > vorher[0]:
                        self.partikel.append({"typ": "herz", "pos": pos, "start": jetzt})
                        vorher = (groesse, pos, jetzt)
                    elif groesse < vorher[0]:
                        self.partikel.append({"typ": "rauch", "pos": pos, "start": jetzt})
                        vorher = (groesse, pos, jetzt)
                if obj.basestats["HerbiV"] and obj.speedMultEssen < 1 and random.random() < 0.015:
                    self.partikel.append({"typ": "kruemel", "pos": pos, "start": jetzt})
                self.herdenZuletzt[herdenId] = (groesse, pos, vorher[2] if vorher else jetzt)
        if self.singleplayer and hasattr(self, "herdenZuletzt"):
            for herdenId in list(self.herdenZuletzt):
                if herdenId not in gesehen:  # Herde verschwunden: Rauchwolke
                    self.partikel.append({"typ": "rauch", "pos": self.herdenZuletzt[herdenId][1], "start": jetzt, "gross": True})
                    del self.herdenZuletzt[herdenId]
        self.partikelZeichnen(jetzt)

    def partikelZeichnen(self, jetzt):
        dauer = {"herz": 1200, "rauch": 900, "kruemel": 600}
        self.partikel = [p for p in self.partikel[-300:] if jetzt - p["start"] < dauer[p["typ"]]]
        z = self.zoomfaktor
        for p in self.partikel:
            f = (jetzt - p["start"]) / dauer[p["typ"]]
            x, y = self.getScreenPos(p["pos"])
            alpha = int(255 * (1 - f))
            if p["typ"] == "herz":
                r = max(2, int(3 * z))
                hy = int(y - 10 * z - 22 * z * f)
                schicht = pygame.Surface((4 * r + 2, 4 * r + 2), pygame.SRCALPHA)
                pygame.draw.circle(schicht, (240, 90, 120, alpha), (r, r), r)
                pygame.draw.circle(schicht, (240, 90, 120, alpha), (3 * r, r), r)
                pygame.draw.polygon(schicht, (240, 90, 120, alpha), [(0, r + 1), (4 * r, r + 1), (2 * r, 4 * r)])
                self.screen.blit(schicht, (x - 2 * r, hy - r))
            elif p["typ"] == "rauch":
                r = int((4 + (10 if p.get("gross") else 6) * f) * z) + 1
                schicht = pygame.Surface((2 * r + 2, 2 * r + 2), pygame.SRCALPHA)
                pygame.draw.circle(schicht, (180, 175, 170, alpha // 2), (r + 1, r + 1), r)
                self.screen.blit(schicht, (x - r, int(y - 6 * z * f) - r))
            else:
                for k in range(3):
                    pygame.draw.circle(self.screen, (120, 170, 70), (int(x + (k - 1) * 4 * z), int(y + 4 * z + 8 * z * f)), max(1, int(z)))
