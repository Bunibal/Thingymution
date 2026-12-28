import math

from Bildermusicsounds import *
from skilltrees import *
from gameconstants import SKILLPUNKTEPROZUG

HINTERGRUND_OBEN = (52, 88, 66)
HINTERGRUND_UNTEN = (26, 48, 38)
GOLD = (240, 190, 60)
GESPERRT = (128, 138, 128)


def mischen(farbe, ziel, anteil):
    return tuple(int(a + (b - a) * anteil) for a, b in zip(farbe, ziel))


def umbrechen(text, font, breite):
    zeilen, zeile = [], ""
    for wort in text.split():
        probe = (zeile + " " + wort).strip()
        if font.size(probe)[0] > breite and zeile:
            zeilen.append(zeile)
            zeile = wort
        else:
            zeile = probe
    if zeile:
        zeilen.append(zeile)
    return zeilen


class Skilltree:
    """Zeichnet den Mutationsbaum (Daten in skilltrees.py) links neben der Seitenleiste."""

    def __init__(self, breite=BARBREITE, hoehe=HOEHE):
        self.breite, self.hoehe = breite, hoehe
        self.hintergrund = pygame.Surface((breite, hoehe))
        for y in range(hoehe):
            pygame.draw.line(self.hintergrund, mischen(HINTERGRUND_OBEN, HINTERGRUND_UNTEN, y / hoehe), (0, y), (breite, y))
        self.titel = FONT1.render("Mutationsbaum", 1, (250, 240, 215))
        erklaerung = ("Schalte Mutationen mit einem Klick frei. Die Karte „Mutiere“ entwickelt eine Herde "
                      "Stufe für Stufe weiter. Ganz oben wartet die Wahl: jede Herde kann nur eine einzige Spezialform tragen.")
        self.erklaerung = [FONT3.render(z, 1, (225, 225, 205)) for z in umbrechen(erklaerung, FONT3, breite - 80)]
        self.punkteY = 34 + self.titel.get_height() + sum(z.get_height() + 2 for z in self.erklaerung) + 8
        oben = self.punkteY + 44 + 24
        reihen = len(skilltreeslug) + 1  # die beiden Spezialformen eines Pfads stehen uebereinander
        self.knotenGroesse = (min(250, breite // len(ZWEIGE) - 26), min(112, (hoehe - oben - 90) // reihen - 22))
        kw, kh = self.knotenGroesse
        self.zweigLabelY = oben
        yOben = oben + 50 + kh // 2
        yUnten = hoehe - 40 - kh // 2
        abstand = (yUnten - yOben) / (reihen - 1)
        self.rects = {}
        for ebene, knoten in enumerate(skilltreeslug):
            for i, _ in enumerate(knoten):
                rect = pygame.Rect(0, 0, kw, kh)
                reihe = ebene + (i % 2 if ebene == SPEZIAL else 0)
                rect.center = (int(breite * (zweigVon((ebene, i)) + 0.5) / len(ZWEIGE)), int(yUnten - reihe * abstand))
                self.rects[(ebene, i)] = rect
        # Hintergrundspalten und Verbindungslinien aendern sich nicht -> einmal vorzeichnen
        for i, zweig in enumerate(ZWEIGE):
            spalte = pygame.Rect(0, 0, kw + 18, yUnten - yOben + kh + 90)
            spalte.midbottom = (int(breite * (i + 0.5) / len(ZWEIGE)), yUnten + kh // 2 + 20)
            flaeche = pygame.Surface(spalte.size, pygame.SRCALPHA)
            pygame.draw.rect(flaeche, (*zweig["Farbe"], 34), flaeche.get_rect(), border_radius=28)
            self.hintergrund.blit(flaeche, spalte)
            label = (FONT2B if FONT2B.size(zweig["Name"])[0] < kw - 30 else FONT3B).render(zweig["Name"], 1, (255, 255, 255))
            pille = label.get_rect().inflate(36, 14)
            pille.center = (spalte.centerx, self.zweigLabelY + 20)
            pygame.draw.rect(self.hintergrund, zweig["Farbe"], pille, border_radius=pille.height // 2)
            self.hintergrund.blit(label, label.get_rect(center=pille.center))
        self.hintergrund.blit(self.titel, self.titel.get_rect(midtop=(breite // 2, 24)))
        y = 30 + self.titel.get_height()
        for zeile in self.erklaerung:
            self.hintergrund.blit(zeile, zeile.get_rect(midtop=(breite // 2, y)))
            y += zeile.get_height() + 2

    def knotenBei(self, pos):
        for k, rect in self.rects.items():
            if rect.collidepoint(pos):
                return k
        return None

    def zustand(self, k, freigeschaltet, punkte):
        if k in freigeschaltet:
            return "frei"
        if not freischaltbar(k, freigeschaltet):
            return "gesperrt"
        return "kaufbar" if punkte >= kosten(k) else "zuteuer"

    def zeichnen(self, screen, freigeschaltet, punkte, maus, herdenProMutation=None):
        herdenProMutation = herdenProMutation or {}
        screen.blit(self.hintergrund, (0, 0))
        puls = (math.sin(pygame.time.get_ticks() / 250) + 1) / 2
        # Punkte unter der Erklaerung
        text = FONT2B.render("Mutationspunkte: %i   (+%i pro Zug)" % (punkte, SKILLPUNKTEPROZUG), 1, TINTE)
        pille = text.get_rect().inflate(36, 14)
        pille.midtop = (self.breite // 2, self.punkteY)
        pygame.draw.rect(screen, GOLD if punkte else HOLZ, pille, border_radius=pille.height // 2)
        screen.blit(text, text.get_rect(center=pille.center))
        # Linien zwischen den Stufen
        for (ebene, i), rect in self.rects.items():
            if ebene == 0:
                continue
            eltern = self.rects[(ebene - 1, skilltreeslug[ebene][i]["Parent"])]
            farbe = ZWEIGE[zweigVon((ebene, i))]["Farbe"] if (ebene, i) in freigeschaltet else (70, 96, 80)
            if ebene == SPEZIAL and i % 2:  # die zweite Spezialform steht ueber der ersten
                eltern = self.rects[(ebene, i - 1)]
            pygame.draw.line(screen, farbe, eltern.midtop, rect.midbottom, 10)
        # Knoten
        hover = self.knotenBei(maus)
        for k, rect in self.rects.items():
            self.knotenZeichnen(screen, k, rect.move(0, -4) if k == hover else rect,
                                self.zustand(k, freigeschaltet, punkte), puls, herdenProMutation)
        for (ebene, i), rect in self.rects.items():
            if ebene == SPEZIAL and i % 2:
                text = FONT4.render("oder", 1, TINTE)
                pille = text.get_rect(center=(rect.centerx, (rect.bottom + self.rects[(ebene, i - 1)].top) // 2)).inflate(18, 2)
                pygame.draw.rect(screen, HOLZHELL, pille, border_radius=pille.height // 2)
                screen.blit(text, text.get_rect(center=pille.center))
        if hover is not None:
            self.tooltip(screen, hover, self.zustand(hover, freigeschaltet, punkte), punkte, maus)

    def knotenZeichnen(self, screen, k, rect, zustand, puls, herdenProMutation):
        ebene, i = k
        mutation = skilltreeslug[ebene][i]["Mutation"]
        zweigFarbe = ZWEIGE[zweigVon(k)]["Farbe"]
        schrift = TINTE
        if zustand == "frei":
            fuellung, rand, breite = mischen(zweigFarbe, (255, 255, 255), 0.55), zweigFarbe, 5
        elif zustand == "kaufbar":
            fuellung, rand, breite = HOLZHELL, mischen(GOLD, (255, 250, 200), puls), 4 + int(3 * puls)
        elif zustand == "zuteuer":
            fuellung, rand, breite = HOLZ, TINTE, 3
        else:
            fuellung, rand, breite, schrift = GESPERRT, (95, 105, 95), 3, (70, 76, 70)
        schatten = rect.move(0, 6)
        pygame.draw.rect(screen, (20, 36, 28), schatten, border_radius=20)
        pygame.draw.rect(screen, fuellung, rect, border_radius=20)
        pygame.draw.rect(screen, rand, rect, breite, border_radius=20)
        platz = rect.width - 66  # rechts oben sitzt das Abzeichen
        titelFont = next((f for f in (FONT2B, FONT3B) if f.size(mutation["Titel"])[0] <= platz), FONT4)
        titel = titelFont.render(mutation["Titel"], 1, schrift)
        screen.blit(titel, titel.get_rect(midleft=(rect.left + 14, rect.top + 27)))
        y = rect.top + (46 if rect.height > 90 else 42)
        schritt = 18 if rect.height > 90 else 16
        anzahl = herdenProMutation.get(mutation["Name"], 0)
        platz = (rect.bottom - y - 3) // schritt  # was nicht passt, steht in der Erklaerung beim Zeigen
        zeilen = umbrechen(mutation["Effekt"], FONT4, rect.width - 24)
        if len(zeilen) > max(1, min(2, platz)):
            zeilen = zeilen[:max(1, min(2, platz))]
            zeilen[-1] += " …"
        for zeile in zeilen:
            screen.blit(FONT4.render(zeile, 1, schrift), (rect.left + 14, y))
            y += schritt
        if anzahl and rect.bottom - y >= 24:
            text = FONT4.render("%i deiner Herden" % anzahl, 1, schrift)
            screen.blit(text, (rect.left + 14, rect.bottom - text.get_height() - 7))
        # rechts oben: Haken oder Kosten
        mitte = (rect.right - 26, rect.top + 26)
        if zustand == "frei":
            pygame.draw.circle(screen, zweigFarbe, mitte, 17)
            pygame.draw.lines(screen, (255, 255, 255), False,
                              [(mitte[0] - 8, mitte[1]), (mitte[0] - 2, mitte[1] + 7), (mitte[0] + 9, mitte[1] - 7)], 4)
        else:
            pygame.draw.circle(screen, GOLD if zustand == "kaufbar" else (200, 196, 180), mitte, 17)
            pygame.draw.circle(screen, TINTE, mitte, 17, 2)
            zahl = FONT2B.render(str(kosten(k)), 1, TINTE)
            screen.blit(zahl, zahl.get_rect(center=mitte))

    def tooltip(self, screen, k, zustand, punkte, maus):
        ebene, i = k
        mutation = skilltreeslug[ebene][i]["Mutation"]
        if zustand == "frei":
            status = "Freigeschaltet"
        elif zustand == "kaufbar":
            status = "Klicken zum Freischalten (%i Punkt%s)" % (kosten(k), "" if kosten(k) == 1 else "e")
        elif zustand == "zuteuer":
            status = "Noch %i Punkt%s nötig" % (kosten(k) - punkte, "" if kosten(k) - punkte == 1 else "e")
        else:
            vorher = skilltreeslug[ebene - 1][skilltreeslug[ebene][i]["Parent"]]["Mutation"]["Titel"]
            status = "Erst „%s“ freischalten" % vorher
        breite = 340
        zeilen = [FONT2B.render(mutation["Titel"], 1, TINTE)]
        zeilen += [FONT3.render(z, 1, TINTE) for z in umbrechen(mutation["Beschreibung"], FONT3, breite)]
        zeilen.append(FONT3.render(status, 1, ZWEIGE[zweigVon(k)]["Farbe"] if zustand != "gesperrt" else (120, 60, 50)))
        hoehe = sum(z.get_height() + 4 for z in zeilen) + 8
        box = pygame.Rect(0, 0, breite + 28, hoehe + 20)
        box.topleft = (maus[0] + 20, maus[1] + 20)
        if box.bottom > self.hoehe:  # unten kein Platz -> ueber der Maus anzeigen
            box.bottom = maus[1] - 20
        box.clamp_ip(pygame.Rect(0, 0, self.breite, self.hoehe))
        pygame.draw.rect(screen, (252, 246, 232), box, border_radius=14)
        pygame.draw.rect(screen, ZWEIGE[zweigVon(k)]["Farbe"], box, 3, border_radius=14)
        y = box.top + 12
        for n, zeile in enumerate(zeilen):
            if n == len(zeilen) - 1:
                y += 6
            screen.blit(zeile, (box.left + 14, y))
            y += zeile.get_height() + 4
