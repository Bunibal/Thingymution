"""Eingriffe: kleine Hilfen, waehrend die Zeit laeuft. Jeder kostet einen Funken Kraft, die Kraft laedt sich langsam auf.
Execute (client.py) erbt von EingriffMixin; dieselben Regeln gelten fuer die KIs (bots.py, eingreifen)."""
import math

import pygame

import toene
from gameconstants import FPSGAME
from graphicalconstants import *
from helpfunctions import *
from oekoansicht import PERGAMENT

KRAFT_MAX = 3
KRAFT_SEKUNDEN = 30     # Spielsekunden, bis ein Funke Kraft nachgeladen ist
RADIUS = 110            # Wirkung rund um den Klick, in Kartenpixeln

# Name -> (Taste, was er tut, Farbe); die Wirkung selbst steht in gameclass.eingreifen
EINGRIFFE = {
    "Locken": (pygame.K_q, "Deine Herden in der Nähe ziehen zu dieser Stelle.", (250, 200, 90)),
    "Regenguss": (pygame.K_w, "Hier sprießt sofort frisches Futter.", (110, 180, 240)),
    "Verscheuchen": (pygame.K_e, "Fremde Räuber fliehen, deine Herden sind gewarnt.", (240, 140, 110)),
}


class EingriffMixin:
    def eingriffStart(self):
        self.kraft = 1.0
        self.eingriff = None    # gewaehlter Eingriff, wartet auf einen Klick auf die Insel

    def kraftLaden(self):
        """Einmal pro Spielschritt."""
        self.kraft = min(KRAFT_MAX, self.kraft + 1 / (KRAFT_SEKUNDEN * FPSGAME))

    def eingriffRects(self):
        n = len(EINGRIFFE)
        x = BARBREITE // 2 - (n * 58 - 8) // 2
        return {name: pygame.Rect(x + 58 * k, HOEHE - 98, 50, 50) for k, name in enumerate(EINGRIFFE)}

    def eingriffWaehlen(self, name):
        if self.kraft < 1:
            self.hinweis(self.getMapPos(self.mauspos), "Noch keine Kraft: Sie lädt sich mit der Zeit auf")
            return
        self.eingriff = None if self.eingriff == name else name
        toene.spielen("klick")

    def eingriffTaste(self, key):
        for name, (taste, _, _) in EINGRIFFE.items():
            if key == taste:
                self.eingriffWaehlen(name)

    def eingriffKlick(self, pos):
        """True, wenn der Klick einem der drei Knoepfe galt."""
        for name, rect in self.eingriffRects().items():
            if rect.collidepoint(pos):
                self.eingriffWaehlen(name)
                return True
        return False

    def eingriffAnwenden(self, pos):
        mapPos = self.getMapPos(pos)
        if not self.game.aufDerKarte(mapPos):
            return
        n = self.game.eingreifen(self.eingriff, mapPos, 0)
        if self.eingriff == "Locken" and n == 0:
            self.hinweis(mapPos, "Keine eigene Herde in der Nähe")
            return
        self.effekte.append({"typ": "ring", "pos": mapPos, "start": pygame.time.get_ticks(), "farbe": EINGRIFFE[self.eingriff][2]})
        toene.spielen("kaelte" if self.eingriff == "Regenguss" else "freischalten", 0.6)
        self.kraft -= 1
        self.eingriff = None

    def eingriffeZeichnen(self):
        rects = self.eingriffRects()
        if self.eingriff:  # Wirkungskreis an der Maus
            if self.mauspos[0] < BARBREITE:
                r = int(RADIUS * self.zoomfaktor)
                kreis = pygame.Surface((2 * r, 2 * r), pygame.SRCALPHA)
                farbe = EINGRIFFE[self.eingriff][2]
                pygame.draw.circle(kreis, (*farbe, 50), (r, r), r)
                pygame.draw.circle(kreis, farbe, (r, r), r, 3)
                self.screen.blit(kreis, (self.mauspos[0] - r, self.mauspos[1] - r))
            self.hinweisLeiste("%s: Klick auf die Insel (Esc bricht ab)" % self.eingriff)
        ganz = rects["Locken"].unionall(list(rects.values())).inflate(24, 34).move(0, -8)
        pygame.draw.rect(self.screen, HOLZHELL, ganz, border_radius=18)
        pygame.draw.rect(self.screen, TINTE, ganz, 2, border_radius=18)
        for k in range(KRAFT_MAX):  # Kraft als kleine Balken
            balken = pygame.Rect(ganz.left + 16 + k * (ganz.width - 32) // KRAFT_MAX, ganz.top + 6, (ganz.width - 32) // KRAFT_MAX - 5, 8)
            pygame.draw.rect(self.screen, (222, 206, 176), balken, border_radius=4)
            voll = min(1, max(0, self.kraft - k))
            if voll > 0:
                farbe = (244, 186, 60) if voll >= 1 else (214, 190, 130)
                pygame.draw.rect(self.screen, farbe, (balken.left, balken.top, max(4, int(balken.width * voll)), 8), border_radius=4)
        for name, rect in rects.items():
            taste, text, farbe = EINGRIFFE[name]
            hover = rect.collidepoint(self.mauspos)
            bereit = self.kraft >= 1
            kreisfarbe = farbe if bereit else (206, 194, 174)
            pygame.draw.circle(self.screen, kreisfarbe, rect.center, 24)
            pygame.draw.circle(self.screen, (255, 255, 255) if self.eingriff == name else TINTE, rect.center, 24, 4 if hover or self.eingriff == name else 2)
            self.eingriffBild(name, rect.center)
            if hover:
                titel = FONT3B.render("%s (Taste %s)" % (name, pygame.key.name(taste).upper()), 1, TINTE)
                bild = FONT4.render(text, 1, (90, 74, 62))
                box = pygame.Rect(0, 0, max(titel.get_width(), bild.get_width()) + 28, 56)
                box.midbottom = (ganz.centerx, ganz.top - 8)
                pygame.draw.rect(self.screen, PERGAMENT, box, border_radius=12)
                pygame.draw.rect(self.screen, TINTE, box, 2, border_radius=12)
                self.screen.blit(titel, (box.left + 14, box.top + 6))
                self.screen.blit(bild, (box.left + 14, box.top + 30))

    def eingriffBild(self, name, mitte):
        x, y = mitte
        if name == "Locken":  # Pfeile zur Mitte
            for k in range(4):
                a = k * math.pi / 2 + math.pi / 4
                c, s = math.cos(a), math.sin(a)
                pygame.draw.line(self.screen, TINTE, (x + 17 * c, y + 17 * s), (x + 7 * c, y + 7 * s), 3)
                pygame.draw.polygon(self.screen, TINTE, [(x + 4 * c, y + 4 * s), (x + 10 * c - 5 * s, y + 10 * s + 5 * c),
                                                         (x + 10 * c + 5 * s, y + 10 * s - 5 * c)])
        elif name == "Regenguss":
            for dx, dy in ((-8, -6), (6, -8), (-1, 5), (11, 5)):
                pygame.draw.circle(self.screen, (40, 90, 170), (x + dx, y + dy + 2), 4)
                pygame.draw.polygon(self.screen, (40, 90, 170), [(x + dx - 4, y + dy + 1), (x + dx, y + dy - 7), (x + dx + 4, y + dy + 1)])
        else:  # Ausrufezeichen in einem Zackenstern
            zacken = [(x + (19 if k % 2 else 12) * math.cos(k * math.pi / 8), y + (19 if k % 2 else 12) * math.sin(k * math.pi / 8))
                      for k in range(16)]
            pygame.draw.polygon(self.screen, (255, 244, 220), zacken)
            pygame.draw.polygon(self.screen, TINTE, zacken, 2)
            pygame.draw.rect(self.screen, (200, 60, 40), (x - 2, y - 9, 5, 11), border_radius=2)
            pygame.draw.circle(self.screen, (200, 60, 40), (x, y + 7), 3)
