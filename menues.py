"""Zusaetzliche Bildschirme fuer den Client: Pause, Optionen, Anleitung, Inselerzeugung und die Auswertung am Ende.
Execute (client.py) erbt von MenueMixin."""
import math
import sys

import pygame

import einstellungen
import toene
from Bildermusicsounds import *
from gameconstants import FPSMENU
from skilltreeclass import umbrechen
from widgets import ButtonNormal

PERGAMENT = (252, 246, 232)

# feste, gut unterscheidbare Farbe pro Tierart (Sanddiagramm in der Auswertung)
ARTENFARBEN = {"Schnecke": (140, 192, 79), "Maus": (150, 150, 150), "Kaninchen": (217, 179, 130),
               "Käfer": (216, 79, 67), "Ziege": (232, 217, 160), "Fuchs": (242, 140, 56), "Wolf": (107, 122, 145),
               "Frosch": (79, 157, 79), "Krabbe": (242, 119, 122), "Doktorfisch": (76, 143, 217),
               "Hai": (47, 93, 140), "Falke": (140, 98, 57), "Singvogel": (87, 196, 217)}

ANLEITUNG = [
    ("Worum geht es?", carddefault,
     ["Du setzt Tiere auf eine Insel und schaust zu, wie sie fressen, jagen, wachsen und sich ausbreiten.",
      "Alle 15 Spielsekunden bekommt jeder Spieler Punkte für alle seine lebenden Tiere. Seltene, schwer am "
      "Leben zu haltende Tiere (Hai, Ziege) sind pro Tier mehr wert als Tiere, die sich stark vermehren (Schnecke).",
      "Wer am Ende die meisten Punkte gesammelt hat, gewinnt."]),
    ("Dein Zug", buttonzug,
     ["Regelmäßig hält das Spiel an und du bist am Zug.",
      "1. Lege 5 Steine auf die Kategorien Landtiere, Wassertiere, Flieger, Mutationen und Umwelt. Je mehr "
      "Steine auf einer Kategorie liegen, desto eher bekommst du solche Karten. Rechtsklick legt alle Steine auf einmal.",
      "2. Du ziehst 6 Karten und spielst bis zu 3 davon. Fahre mit der Maus über eine Tierkarte, um den Steckbrief "
      "zu sehen.",
      "3. Mit „Zug beenden“ geht das Spiel weiter. Danach ziehen die KI-Gegner."]),
    ("Die Karten", cardmutate,
     ["Tierkarten: klicke auf die Insel, wo die Tiere leben sollen. Das Thermometer oben links zeigt, ob es "
      "ihnen dort gefällt. Auf ungeeignetem Gelände (z.B. ein Hai an Land) geht es nicht.",
      "Mutiere: klicke deine Herden an, sie bekommen eine Mutation aus deinem Mutationsbaum.",
      "Umwelt: Granate (Ziel anklicken) und Meteorschauer vernichten Herden, Hitze- und Kältewelle verändern "
      "die Temperatur für eine Weile (höchstens eine Welle pro Runde)."]),
    ("Die Insel lebt", cardforest,
     ["Jahreszeiten: alle 2 Runden wechselt die Jahreszeit. Im Sommer ist es heiß, im Winter kalt und es wächst "
      "kaum Futter - plane, welche Tiere das überstehen.",
      "Tag und Nacht: jede Runde endet mit einer Nacht. Füchse, Wölfe und Frösche jagen nachts besser.",
      "Artenvielfalt: jede weitere eigene Art bringt +10 % auf alle deine Punkte (bis +100 %).",
      "Geheimauftrag: oben rechts steht dein geheimes Ziel. Erfüllst du es am Ende, gibt es +20 % Punkte.",
      "Wilde Tiere leben schon auf der Insel. Mit Aufforsten, Dürre und Überflutung veränderst du das Gelände."]),
    ("Die Tiere", cardfox,
     ["Pflanzenfresser brauchen Futter, Räuber brauchen Beute in der Nähe. Jede Art mag eine bestimmte Temperatur.",
      "Herden wachsen, solange sie satt sind, und teilen sich, wenn sie groß genug sind. So breitet sich eine Art aus.",
      "Intelligenz: kluge Tiere fliehen rechtzeitig vor Räubern, suchen gezielt Futter und laufen nicht ins Wasser. "
      "Kluge Beutetiere graben Baue und verstecken sich darin (Kaninchen und Mäuse von Natur aus).",
      "Klicke eine Herde an, um ihre Werte, Mutationen und Lieblingstemperatur zu sehen."]),
    ("Der Mutationsbaum", cardintboost,
     ["Jede Runde bekommst du einen Mutationspunkt. Im Mutationsbaum schaltest du damit Mutationen frei: "
      "Stufe 1 kostet 1 Punkt, Stufe 2 kostet 2, Stufe 3 kostet 3.",
      "Es gibt drei Pfade: Überleben (mehr Nachwuchs, weniger Hunger), Flucht (schneller, weicht aus, klüger) "
      "und Jagd (trifft besser, stärker, frisst schneller).",
      "Die Karte „Mutiere“ gibt deinen Herden die freigeschalteten Mutationen, Stufe für Stufe."]),
    ("Steuerung", None,
     ["Karte verschieben: ziehen, Pfeiltasten oder zwei Finger / Mausrad.",
      "Zoomen: die runden + / − Knöpfe, Cmd/Strg + Mausrad, + und − Tasten.",
      "Esc: Pause (mit Optionen und zurück ins Hauptmenü).",
      "C: Spielerfarben an/aus, S: Statistik."]),
]


class MenueMixin:
    # ---------------------------------------------------------------- Hilfen
    def menueKnoepfe(self, labels, oben=None, mitteX=None):
        oben = HOEHE // 4 if oben is None else oben
        mitteX = BREITE // 2 if mitteX is None else mitteX
        abstand = min(100, (HOEHE - oben - 80) // len(labels))
        return [ButtonNormal((mitteX - GROESSEBUTTONS // 2, oben + abstand * (i + 1)), label) for i, label in enumerate(labels)]

    def abgedunkelt(self):
        """Aktuelles Bild abgedunkelt, als Hintergrund fuer Pause/Optionen im Spiel."""
        bild = self.screen.copy()
        schleier = pygame.Surface(bild.get_size(), pygame.SRCALPHA)
        schleier.fill((0, 0, 0, 150))
        bild.blit(schleier, (0, 0))
        return bild

    def ueberschrift(self, text, y):
        bild = FONT2BIG.render(text, 1, (250, 240, 215))
        schatten = FONT2BIG.render(text, 1, (40, 30, 25))
        self.screen.blit(schatten, schatten.get_rect(midtop=(BREITE // 2 + 3, y + 3)))
        self.screen.blit(bild, bild.get_rect(midtop=(BREITE // 2, y)))

    # ---------------------------------------------------------------- Pause
    def pauseMenu(self):
        """Esc im Spiel. Gibt "weiter" oder "menue" zurueck (beenden schliesst das Programm)."""
        hintergrund = self.abgedunkelt()
        while True:
            knoepfe = self.menueKnoepfe(["Weiter", "Optionen", "Hauptmenü", "Beenden"])
            wahl = None
            while wahl is None:
                self.uhr.tick(FPSMENU)
                self.screen.blit(hintergrund, (0, 0))
                self.ueberschrift("Pause", HOEHE // 8)
                for k in knoepfe:
                    k.blitButton(self.screen)
                pygame.display.flip()
                for event in pygame.event.get():
                    self.standardHandling(event)
                    if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                        wahl = "Weiter"
                    elif event.type == pygame.MOUSEBUTTONDOWN and event.button == pygame.BUTTON_LEFT:
                        for k in knoepfe:
                            if k.checkCollision(event.pos):
                                wahl = k.label
                                toene.spielen("klick")
            if wahl == "Weiter":
                return "weiter"
            if wahl == "Optionen":
                self.optionenMenu(hintergrund)
            elif wahl == "Hauptmenü":
                return "menue"
            elif wahl == "Beenden":
                pygame.quit()
                sys.exit()

    # ---------------------------------------------------------------- Optionen
    def optionenMenu(self, hintergrund=None):
        zeilen = [("musik", "Musik", lambda v: "%i %%" % v),
                  ("effekte", "Soundeffekte", lambda v: "%i %%" % v),
                  ("tempo", "Spieltempo", lambda v: "%ix" % v),
                  ("mausrad_zoomt", "Mausrad / 2 Finger", lambda v: "zoomt" if v else "verschiebt")]
        panel = pygame.Rect(0, 0, 720, 130 + 86 * len(zeilen) + 90)
        panel.center = (BREITE // 2, HOEHE // 2)
        zurueck = ButtonNormal((BREITE // 2 - GROESSEBUTTONS // 2, panel.bottom - 80), "Zurück")
        while True:
            self.uhr.tick(FPSMENU)
            if hintergrund is not None:
                self.screen.blit(hintergrund, (0, 0))
            else:
                self.screen.blit(menubackground, (0, 0))
            # eigenes Holzpanel, damit nichts mit dem Logo im Hintergrund ueberlappt
            pygame.draw.rect(self.screen, (60, 44, 34), panel.move(0, 6), border_radius=26)
            pygame.draw.rect(self.screen, HOLZHELL, panel, border_radius=26)
            pygame.draw.rect(self.screen, TINTE, panel, 4, border_radius=26)
            t = FONT2BIG.render("Optionen", 1, TINTE)
            self.screen.blit(t, t.get_rect(midtop=(panel.centerx, panel.top + 18)))
            pfeile = []
            for n, (name, titel, anzeige) in enumerate(zeilen):
                y = panel.top + 110 + 86 * n
                box = pygame.Rect(0, 0, 640, 70)
                box.midtop = (BREITE // 2, y)
                pygame.draw.rect(self.screen, PERGAMENT, box, border_radius=18)
                pygame.draw.rect(self.screen, TINTE, box, 3, border_radius=18)
                t = FONT2B.render(titel, 1, TINTE)
                self.screen.blit(t, t.get_rect(midleft=(box.left + 24, box.centery)))
                w = FONT2B.render(anzeige(einstellungen.werte[name]), 1, TINTE)
                self.screen.blit(w, w.get_rect(center=(box.right - 160, box.centery)))
                for richtung, x in ((-1, box.right - 280), (1, box.right - 40)):
                    r = pygame.Rect(0, 0, 44, 44)
                    r.center = (x, box.centery)
                    pygame.draw.circle(self.screen, HOLZHELL if not r.collidepoint(pygame.mouse.get_pos()) else HOLZ,
                                       r.center, 22)
                    pygame.draw.circle(self.screen, TINTE, r.center, 22, 3)
                    spitze = [(r.centerx + 9 * richtung, r.centery), (r.centerx - 6 * richtung, r.centery - 10),
                              (r.centerx - 6 * richtung, r.centery + 10)]
                    pygame.draw.polygon(self.screen, TINTE, spitze)
                    pfeile.append((r, name, richtung))
            zurueck.blitButton(self.screen)
            pygame.display.flip()
            for event in pygame.event.get():
                self.standardHandling(event)
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    return
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == pygame.BUTTON_LEFT:
                    if zurueck.checkCollision(event.pos):
                        toene.spielen("klick")
                        return
                    for r, name, richtung in pfeile:
                        if r.collidepoint(event.pos):
                            einstellungen.weiter(name, richtung)
                            toene.musikLautstaerke()
                            toene.spielen("klick")

    # ---------------------------------------------------------------- Anleitung
    def anleitung(self):
        seite = 0
        while True:
            titel, bild, absaetze = ANLEITUNG[seite]
            letzte = seite == len(ANLEITUNG) - 1
            knoepfe = [ButtonNormal((BREITE // 2 - GROESSEBUTTONS - 20, HOEHE - 110), "Zurück"),
                       ButtonNormal((BREITE // 2 + 20, HOEHE - 110), "Fertig" if letzte else "Weiter")]
            wechsel = None
            while wechsel is None:
                self.uhr.tick(FPSMENU)
                self.screen.blit(menubackground, (0, 0))
                box = pygame.Rect(0, 0, min(BREITE - 80, 1100), HOEHE - 200)
                box.midtop = (BREITE // 2, 50)
                pygame.draw.rect(self.screen, PERGAMENT, box, border_radius=24)
                pygame.draw.rect(self.screen, TINTE, box, 4, border_radius=24)
                k = FONT3.render("Seite %i von %i" % (seite + 1, len(ANLEITUNG)), 1, (130, 110, 90))
                self.screen.blit(k, k.get_rect(topright=(box.right - 24, box.top + 20)))
                t = FONT1.render(titel, 1, TINTE)
                self.screen.blit(t, (box.left + 36, box.top + 28))
                bildbreite = 0
                if bild is not None:
                    vorschau = pygame.transform.smoothscale(bild, (int(bild.get_width() * 200 / bild.get_height()), 200)) \
                        if bild.get_height() > 0 else bild
                    if vorschau.get_width() > 260:
                        vorschau = pygame.transform.smoothscale(vorschau, (260, int(260 * vorschau.get_height() / vorschau.get_width())))
                    bildbreite = vorschau.get_width() + 40
                    self.screen.blit(vorschau, vorschau.get_rect(topright=(box.right - 36, box.top + 90)))
                y = box.top + 100
                for absatz in absaetze:
                    for zeile in umbrechen(absatz, FONT2, box.width - 90 - bildbreite):
                        b = FONT2.render(zeile, 1, TINTE)
                        self.screen.blit(b, (box.left + 36, y))
                        y += b.get_height() + 4
                    y += 14
                for kn in knoepfe:
                    kn.blitButton(self.screen)
                pygame.display.flip()
                for event in pygame.event.get():
                    self.standardHandling(event)
                    if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                        return
                    if event.type == pygame.KEYDOWN and event.key == pygame.K_RIGHT:
                        wechsel = 1
                    if event.type == pygame.KEYDOWN and event.key == pygame.K_LEFT:
                        wechsel = -1
                    if event.type == pygame.MOUSEBUTTONDOWN and event.button == pygame.BUTTON_LEFT:
                        if knoepfe[0].checkCollision(event.pos):
                            wechsel = -1
                        elif knoepfe[1].checkCollision(event.pos):
                            wechsel = 1
                        if wechsel:
                            toene.spielen("klick")
            if wechsel == 1 and letzte:
                return
            seite = max(0, min(len(ANLEITUNG) - 1, seite + wechsel))

    # ---------------------------------------------------------------- Zufallsinsel
    def inselErzeugen(self, groesse, stil):
        """Ladebildschirm, waehrend tools/maps.py die Insel erzeugt. Gibt die neue Kartennummer zurueck (oder None)."""
        import zufallskarte
        erzeugung = zufallskarte.Erzeugung(groesse, stil)
        start = pygame.time.get_ticks()
        while not erzeugung.fertig:
            self.uhr.tick(30)
            self.screen.blit(menubackground, (0, 0))
            punkte = "." * (1 + (pygame.time.get_ticks() - start) // 400 % 3)
            self.ueberschrift("Insel wird erschaffen" + punkte, HOEHE // 3)
            info = FONT2B.render("%s, %s  (Seed %i)" % (groesse, stil, erzeugung.seed), 1, (250, 240, 215))
            self.screen.blit(info, info.get_rect(midtop=(BREITE // 2, HOEHE // 3 + 100)))
            pygame.display.flip()
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.standardHandling(event)
        if erzeugung.fehler is not None:
            self.zeigeText("Konnte keine Insel erzeugen: %s" % erzeugung.fehler)
            pygame.time.wait(3000)
            return None
        return erzeugung.laden()

    # ---------------------------------------------------------------- Auswertung
    def auswertungZeichnen(self, rect, namen):
        """Reiter (Alle / je Spieler), darunter Liniendiagramm aller Spieler oder das Sanddiagramm eines Spielers."""
        self.endeReiter = []
        x = rect.left
        for wahl, text in [(-1, "Alle")] + list(enumerate(namen)):
            farbe = TINTE if wahl == -1 else FARBENSPIELER[wahl]
            bild = FONT2B.render(text, 1, farbe)
            reiter = pygame.Rect(x, rect.top, bild.get_width() + 28, 36)
            aktiv = wahl == self.endeAuswahl
            pygame.draw.rect(self.screen, (255, 252, 244) if aktiv else (226, 200, 160), reiter, border_radius=10)
            pygame.draw.rect(self.screen, TINTE, reiter, 3 if aktiv else 1, border_radius=10)
            self.screen.blit(bild, bild.get_rect(center=reiter.center))
            self.endeReiter.append((reiter, wahl))
            x = reiter.right + 8
        flaeche = pygame.Rect(rect.left, rect.top + 44, rect.width, rect.height - 44)
        if self.endeAuswahl == -1:
            self.verlaufZeichnen(flaeche)
        else:
            self.sanddiagrammZeichnen(flaeche, self.endeAuswahl)

    def sanddiagrammZeichnen(self, rect, spieler):
        """Gestapelte Flaechen: wie viele Punkte (pro Wertung) jede Tierart dieses Spielers gebracht hat."""
        verlauf = self.artenVerlauf[spieler]
        legende = 30
        diagramm = pygame.Rect(rect.left, rect.top, rect.width, rect.height - legende)
        pygame.draw.rect(self.screen, (255, 252, 244), diagramm, border_radius=12)
        pygame.draw.rect(self.screen, TINTE, diagramm, 2, border_radius=12)
        summen = {}
        for werte in verlauf:
            for art, w in werte.items():
                summen[art] = summen.get(art, 0) + w
        if len(verlauf) < 2 or not summen:
            t = FONT2.render("Keine Tiere, keine Punkte.", 1, (120, 100, 80))
            self.screen.blit(t, t.get_rect(center=diagramm.center))
            return
        arten = sorted(summen, key=summen.get, reverse=True)  # wichtigste Art unten
        hoechst = max(sum(w.values()) for w in verlauf) or 1
        innen = diagramm.inflate(-30, -40).move(0, 8)
        xs = [innen.left + innen.width * n / (len(verlauf) - 1) for n in range(len(verlauf))]
        unten = [0.0] * len(verlauf)
        for art in arten:
            oben = [u + w.get(art, 0) for u, w in zip(unten, verlauf)]
            y = lambda wert: innen.bottom - innen.height * wert / hoechst
            flaeche = [(x, y(o)) for x, o in zip(xs, oben)] + [(x, y(u)) for x, u in zip(reversed(xs), reversed(unten))]
            pygame.draw.polygon(self.screen, ARTENFARBEN.get(art, (180, 180, 180)), flaeche)
            pygame.draw.lines(self.screen, (60, 50, 45), False, [(x, y(o)) for x, o in zip(xs, oben)], 1)
            unten = oben
        t = FONT3.render("Punkte pro Wertung (alle 15 s), höchstens %i" % hoechst, 1, (120, 100, 80))
        self.screen.blit(t, (diagramm.left + 14, diagramm.top + 6))
        # Legende
        x, ly = rect.left + 4, diagramm.bottom + 8
        for art in arten:
            name = FONT3.render(art, 1, TINTE)
            if x + 22 + name.get_width() > rect.right:
                break
            pygame.draw.rect(self.screen, ARTENFARBEN.get(art, (180, 180, 180)), (x, ly + 3, 16, 16), border_radius=4)
            pygame.draw.rect(self.screen, TINTE, (x, ly + 3, 16, 16), 1, border_radius=4)
            self.screen.blit(name, (x + 22, ly))
            x += 22 + name.get_width() + 18

    def verlaufZeichnen(self, rect):
        """Liniendiagramm der Gesamtpunkte aller Spieler ueber die Zeit."""
        pygame.draw.rect(self.screen, (255, 252, 244), rect, border_radius=12)
        pygame.draw.rect(self.screen, TINTE, rect, 2, border_radius=12)
        verlauf = getattr(self, "punkteVerlauf", [])
        if len(verlauf) < 2:
            return
        hoechst = max(max(z) for z in verlauf) or 1
        innen = rect.inflate(-40, -36)
        for i in range(self.playerCount):
            punkte = [(innen.left + innen.width * n / (len(verlauf) - 1),
                       innen.bottom - innen.height * z[i] / hoechst) for n, z in enumerate(verlauf)]
            pygame.draw.lines(self.screen, FARBENSPIELER[i], False, punkte, 4)
        t = FONT3.render("Punkte im Lauf des Spiels", 1, (120, 100, 80))
        self.screen.blit(t, (rect.left + 14, rect.top + 6))
