"""Alles, was ueber der Karte liegt: Seitenleiste, Infofenster, Thermometer, Effekte und die Auswertung am Ende.
Execute (client.py) erbt von AnzeigeMixin."""
import math

import auftraege
import einstellungen
import oekologie
import toene
import wege
from Bildermusicsounds import *
from gameelements import *
from oekoansicht import genBalken, panel, passend
from skilltreeclass import umbrechen
from skilltrees import *
from widgets import ButtonGame


def wohlfuehlen(stats, temp):
    """Wie gut eine Temperatur zu einer Art passt (Text, Farbe)."""
    abweichung = (temp - stats["OptimalTemp"]) / stats["Temprange"]
    if abs(abweichung) <= 0.5:
        return "ideal", (60, 140, 60)
    if abs(abweichung) <= 1:
        return "gut", (90, 140, 60)
    zu = "zu warm" if abweichung > 0 else "zu kalt"
    return ("viel " + zu if abs(abweichung) > 2 else zu), (190, 90, 40)


def tausender(n):
    return "{:,}".format(int(n)).replace(",", ".")


class AnzeigeMixin:
    # ---------------------------------------------------------------- Seitenleiste
    def leisteAufbauen(self):
        """Knoepfe oben in der Leiste: Mutationsbaum, Nahrungsnetz, Bestaende; in der Sandbox auch alle Tiere."""
        breite = ButtonGame.BREITE
        x = BARBREITE + (BREITE - BARBREITE - breite) // 2
        self.baumKnopf = pygame.Rect(x, 14, breite, 44)
        halb = (breite - 8) // 2
        self.netzKnopf = pygame.Rect(x, 64, halb, 38)
        self.bestandKnopf = pygame.Rect(x + breite - halb, 64, halb, 38)
        self.leisteOben = 112
        self.spielerZeilen = []     # (Rechteck, Spieler) der Rangliste, siehe punktePanel
        self.tierKnoepfe = []
        self.werkzeuge = []         # nur Sandbox: Herden entfernen und Ereignisse ausloesen
        if self.sandbox:  # hier darf man beliebig viele Tiere aussetzen
            spalten, w = 4, (breite - 3 * 6) // 4
            for n, art in enumerate(TIERE):
                self.tierKnoepfe.append((pygame.Rect(x + (n % spalten) * (w + 6), 138 + (n // spalten) * (w + 4), w, w), art))
            y = self.tierKnoepfe[-1][0].bottom + 10
            for n, name in enumerate(["Karten", "Entfernen", "Seuche"] + list(ereignisse.EREIGNISSE)):
                self.werkzeuge.append((pygame.Rect(x + (n % 2) * (breite - halb), y + (n // 2) * 30, halb, 26), name))
            self.leisteOben = self.werkzeuge[-1][0].bottom + 10

    def leisteKlick(self, pos):
        """True, wenn der Klick einem Knopf der Leiste galt."""
        if self.baumKnopf.collidepoint(pos):
            if self.singleplayer and not self.sichtbar("baum"):
                return True
            self.inskilltree = not self.inskilltree
            self.ansicht = None
        elif self.singleplayer and any(knopf.collidepoint(pos) and self.sichtbar(teil) for knopf, teil in ((self.netzKnopf, "netz"), (self.bestandKnopf, "bestand"))):
            ziel = "netz" if self.netzKnopf.collidepoint(pos) else "bestand"
            self.ansicht = None if self.ansicht == ziel else ziel
            self.inskilltree = False
        elif self.zugpause and any(r.collidepoint(pos) for r, _ in self.tierKnoepfe + self.werkzeuge):
            self.hinweis(self.getMapPos((BARBREITE // 2, HOEHE // 2)), "Beende zuerst deinen Zug, dann geht es frei weiter")
        elif any(r.collidepoint(pos) for r, _ in self.tierKnoepfe):
            art = next(a for r, a in self.tierKnoepfe if r.collidepoint(pos))
            self.tiere = [] if self.tiere == [art] else [art]
            self.werkzeug = None
        elif any(r.collidepoint(pos) for r, _ in self.werkzeuge):
            name = next(a for r, a in self.werkzeuge if r.collidepoint(pos))
            if name == "Karten":
                self.kartenGewuenscht = True
            elif name in ereignisse.EREIGNISSE:
                self.game.ereignisJetzt = (name, self.game.runde())
                ereignisse.EREIGNISSE[name][3](self.game)
                self.game.sendNotification("Ereignis", {"name": name})
            else:
                self.tiere = []
                self.werkzeug = None if self.werkzeug == name else name
        elif any(r.collidepoint(pos) for r, _ in self.spielerZeilen):  # nur die Herden dieses Spielers zeigen
            p = next(p for r, p in self.spielerZeilen if r.collidepoint(pos))
            self.nurSpieler = None if self.nurSpieler == p else p
        else:
            return False
        toene.spielen("klick")
        return True

    def leistenKnopf(self, rect, text, aktiv=False, fonts=(FONT2B, FONT2, FONT3B, FONT4), rand=20):
        gehoben = rect.move(0, -2) if rect.collidepoint(self.mauspos) else rect
        self.screen.blit(pygame.transform.smoothscale(buttons1, rect.size), gehoben)
        if aktiv:
            pygame.draw.rect(self.screen, (255, 206, 90), gehoben, 4, border_radius=14)
        bild = passend(text, rect.width - rand, *fonts).render(text, 1, TINTE)
        self.screen.blit(bild, bild.get_rect(center=(gehoben.centerx - (rand - 20) // 3, gehoben.centery)))
        return gehoben

    def leisteZeichnen(self, imZug=False):
        self.screen.blit(bar, (BARBREITE, 0))
        punkte = self.skilltreePoints
        baum = not self.singleplayer or self.sichtbar("baum")
        if baum:
            knopf = self.leistenKnopf(self.baumKnopf, "Zurück" if self.inskilltree else "Mutationsbaum", self.inskilltree,
                                      rand=56 if punkte else 20)
        if punkte and baum:  # Zahl der unverbrauchten Mutationspunkte
            mitte = (knopf.right - 24, knopf.centery)
            pygame.draw.circle(self.screen, (240, 190, 60), mitte, 14)
            pygame.draw.circle(self.screen, TINTE, mitte, 14, 2)
            zahl = FONT3B.render(str(punkte), 1, TINTE)
            self.screen.blit(zahl, zahl.get_rect(center=mitte))
        if not self.singleplayer:
            self.punktePanel(self.leisteOben - 40, ["Spieler %i" % (p + 1) for p in range(self.playerCount)])
            return
        if self.sichtbar("netz"):
            self.leistenKnopf(self.netzKnopf, "Netz", self.ansicht == "netz", (FONT3B, FONT4))
        if self.sichtbar("bestand"):
            self.leistenKnopf(self.bestandKnopf, "Bestände", self.ansicht == "bestand", (FONT3B, FONT4))
        if self.tierKnoepfe:
            self.tierKnoepfeZeichnen()
        y = self.leisteOben
        grenze = HOEHE - ((184 if HOEHE >= 800 and self.rueckgaengigMoeglich() and self.phase == "spielen" else 130) if imZug else 14)
        if self.bots:
            y = self.punktePanel(y, ["Du"] + [bot.kurz for bot in self.bots]) + 10
        if self.sichtbar("index"):
            y = self.indexZeichnen(y) + 10
        if self.herausforderung:
            y = self.zielPanel(y, grenze)
        elif self.bots:
            y = self.auftragPanel(y, grenze)
        if not imZug and self.sichtbar("bestand"):
            self.hilfeZeichnen(y, grenze)
        for zeile, p in self.spielerZeilen:
            if zeile.collidepoint(self.mauspos) and not self.gameover:
                self.punkteErklaeren(p, zeile)

    def tierKnoepfeZeichnen(self):
        text = "Tier wählen, dann auf die Insel klicken"
        if FONT4.size(text)[0] > BREITE - BARBREITE - 24:
            text = "Wählen und aussetzen:"
        self.screen.blit(FONT4.render(text, 1, (110, 90, 70)), (BARBREITE + 14, 114))
        for rect, art in self.tierKnoepfe:
            hover = rect.collidepoint(self.mauspos)
            pygame.draw.rect(self.screen, (255, 252, 240) if hover else (250, 238, 214), rect, border_radius=10)
            pygame.draw.rect(self.screen, (230, 150, 40) if self.tiere == [art] else TINTE, rect, 4 if self.tiere == [art] else 1,
                             border_radius=10)
            bild = self.tierbilder.holen(art, False, None, rect.width - 10, False)
            self.screen.blit(bild, bild.get_rect(center=rect.center))
        for rect, name in self.werkzeuge:
            aktiv = self.werkzeug == name
            hell = rect.collidepoint(self.mauspos)
            farbe = ereignisse.EREIGNISSE[name][2] if name in ereignisse.EREIGNISSE else (232, 196, 170)
            pygame.draw.rect(self.screen, tuple(min(255, c + 25) for c in farbe) if hell else farbe, rect, border_radius=9)
            pygame.draw.rect(self.screen, (200, 60, 40) if aktiv else TINTE, rect, 3 if aktiv else 1, border_radius=9)
            t = passend(name, rect.width - 8, FONT3B, FONT4).render(name, 1, TINTE)
            self.screen.blit(t, t.get_rect(center=rect.center))
        for rect, art in self.tierKnoepfe:
            if rect.collidepoint(self.mauspos):
                self.steckbriefSpaeter = (art, rect)

    def leistenPanel(self, y, hoehe):
        rect = pygame.Rect(BARBREITE + 12, y, BREITE - BARBREITE - 24, hoehe)
        pygame.draw.rect(self.screen, (252, 246, 232), rect, border_radius=14)
        pygame.draw.rect(self.screen, TINTE, rect, 2, border_radius=14)
        return rect

    def punktePanel(self, y, namen):
        """Rangliste (bester zuerst) und Restzeit; gibt die untere Kante zurueck."""
        rangliste = sorted(range(self.playerCount), key=lambda p: -self.points[p])
        zeilenH = 27
        mitZeit = self.singleplayer
        self.spielerZeilen = []
        box = self.leistenPanel(y, 16 + zeilenH * self.playerCount + (34 if mitZeit else 0))
        zy = box.top + 8
        for p in rangliste:
            if self.singleplayer and p > 0:
                self.portraet(self.bots[p - 1], (box.left + 21, zy + 13), 12)
            else:
                pygame.draw.circle(self.screen, FARBENSPIELER[p], (box.left + 21, zy + 13), 9)
                pygame.draw.circle(self.screen, TINTE, (box.left + 21, zy + 13), 9, 2)
            zeile = pygame.Rect(box.left + 4, zy, box.width - 8, zeilenH)
            self.spielerZeilen.append((zeile, p))
            if self.nurSpieler == p:
                pygame.draw.rect(self.screen, FARBENSPIELER[p], zeile, 3, border_radius=8)
            self.screen.blit((FONT3B if p == self.eigeneSpielerNr() else FONT3).render(namen[p], 1, TINTE), (box.left + 40, zy + 1))
            wert = FONT3B.render(tausender(self.points[p]), 1, TINTE)
            self.screen.blit(wert, wert.get_rect(topright=(box.right - 12, zy + 1)))
            zy += zeilenH
        if mitZeit:
            gesamt = FPSGAME * SEKUNDENZUG * self.spielRunden
            restSek = max(0, (gesamt - self.game.frames) // (FPSGAME * einstellungen.werte["tempo"]))
            t = FONT4.render("%i:%02i" % divmod(restSek, 60), 1, (110, 92, 78))
            self.screen.blit(t, t.get_rect(midright=(box.right - 12, box.bottom - 18)))
            balken = pygame.Rect(box.left + 12, box.bottom - 24, box.width - 34 - t.get_width(), 12)
            pygame.draw.rect(self.screen, (225, 215, 195), balken, border_radius=6)
            pygame.draw.rect(self.screen, (120, 170, 90), (balken.left, balken.top, int(balken.width * min(1, self.game.frames / gesamt)), 12),
                             border_radius=6)
            pygame.draw.rect(self.screen, TINTE, balken, 2, border_radius=6)
        return box.bottom

    def punkteErklaeren(self, spieler, rect):
        """Beim Zeigen auf die Rangliste: woraus sich die Punkte einer Wertung zusammensetzen."""
        arten = {}
        for t in self.game.livingThings:
            if t.alive and t.player == spieler:
                n, w = arten.get(t.desc, (0, 0))
                arten[t.desc] = n + t.popGroesse, w + POINTS[t.desc] * t.popGroesse * t.punktwert()
        werte = {a: w for a, (_, w) in arten.items()}
        summe, faktor = oekologie.wertung(werte), self.game.oekosystem(spieler)["faktor"]
        komma = lambda x: ("%.1f" % x).replace(".", ",")
        weg = self.game.wege.get(spieler)
        zeilen = [(FONT2B, "%s: %s Punkte" % ("Du" if spieler == 0 else self.bots[spieler - 1].kurz, tausender(summe * faktor)), TINTE),
                  (FONT4, "alle 15 Spielsekunden, beim jetzigen Stand" + (". Weg: %s" % weg if weg else ""), (120, 100, 84))]
        reihe = sorted(arten, key=werte.get, reverse=True)
        for art in reihe[:7]:
            n, w = arten[art]
            plus = w / max(1e-9, n * POINTS[art])
            zeilen.append((FONT3, "%i %s × %i%s = %s" % (n, art, POINTS[art], " × %s" % komma(plus) if plus > 1.04 else "", tausender(w)), TINTE))
        if len(reihe) > 7:
            zeilen.append((FONT3, "%i weitere Arten = %s" % (len(reihe) - 7, tausender(sum(werte[a] for a in reihe[7:]))), TINTE))
        if sum(werte.values()) - summe >= 1:
            zeilen.append((FONT3, "Abzug, weil eine Art überwiegt: -%s" % tausender(sum(werte.values()) - summe), (190, 80, 50)))
        zeilen.append((FONT3B, "Summe %s × %s (Ökosystem-Index)" % (tausender(summe), komma(faktor)), (60, 130, 60)))
        self.textFenster(zeilen, pygame.Rect(BARBREITE + 4, rect.top, 10, rect.height), 420)

    def auftragPanel(self, y, grenze):
        """Eigener Geheimauftrag mit Fortschritt."""
        auftrag = auftraege.von(self.game, 0)
        if auftrag is None:
            return y
        erfuellt, fortschritt = auftraege.pruefen(self.game, 0)
        breite = BREITE - BARBREITE - 48
        zeilen = [(FONT3B, z, (150, 90, 30)) for z in umbrechen("Auftrag: " + auftrag["name"], FONT3B, breite)]
        zeilen += [(FONT4, z, TINTE) for z in umbrechen(auftrag["text"], FONT4, breite)]
        stand = [(FONT4, z, (60, 140, 60) if erfuellt else (130, 110, 90))
                 for z in umbrechen(("erfüllt! " if erfuellt else "") + fortschritt, FONT4, breite)]
        zeilen += stand
        ersteRunde = self.spielRunden - AUFTRAGRUNDEN + 1
        if self.game.runde() + 1 < ersteRunde:
            text = "zählt ab Runde %i" % ersteRunde
        else:
            text = "%i %s gehalten: +%s%%" % (self.auftragGehalten[0], "Runde" if self.auftragGehalten[0] == 1 else "Runden", ("%g" % (
                100 * AUFTRAGBONUS * self.auftragGehalten[0] / AUFTRAGRUNDEN)).replace(".", ","))
        zeilen += [(FONT4, z, (130, 110, 90)) for z in umbrechen(text, FONT4, breite)]
        hoehe = sum(f.get_linesize() for f, _, _ in zeilen) + 16
        if y + hoehe > grenze:  # wenig Platz: nur Name und Fortschritt
            zeilen = [(FONT4, auftrag["name"], (150, 90, 30))] + stand
            hoehe = sum(f.get_linesize() for f, _, _ in zeilen) + 12
        if y + hoehe > grenze:
            return y
        box = self.leistenPanel(y, hoehe)
        if erfuellt:
            pygame.draw.rect(self.screen, (90, 170, 90), box, 3, border_radius=14)
        zy = box.top + 7
        for font, text, farbe in zeilen:
            self.screen.blit(font.render(text, 1, farbe), (box.left + 12, zy))
            zy += font.get_linesize()
        return box.bottom + 10

    def hilfeZeichnen(self, y, grenze):
        zeilen = ["Leertaste: Pause", "1 bis 3: Tempo, S: Zahlen", "Q W E: Eingriffe", "Name anklicken: nur diese",
                  "Zoom: Mausrad, + -" if einstellungen.werte["mausrad_zoomt"] else "Zoom: Strg/Cmd+Rad", "M: Lied, Esc: Menü"]
        if y + 20 * len(zeilen) > grenze:
            return
        for n, zeile in enumerate(zeilen):
            self.screen.blit(FONT4.render(zeile, 1, (110, 90, 70)), (BARBREITE + 16, grenze - 20 * (len(zeilen) - n)))

    # ---------------------------------------------------------------- Tempo
    TEMPOSTUFEN = [("pause", 0), ("1", 2), ("2", 4), ("3", 8)]

    def tempoRects(self):
        x = BARBREITE - 16 - 4 * 44
        return [pygame.Rect(x + 44 * n, 14, 40, 34) for n in range(4)]

    def tempoZeichnen(self):
        """Pause und drei Geschwindigkeiten oben rechts auf der Karte."""
        for n, (rect, (_, tempo)) in enumerate(zip(self.tempoRects(), self.TEMPOSTUFEN)):
            aktiv = self.angehalten if n == 0 else not self.angehalten and einstellungen.werte["tempo"] == tempo
            pygame.draw.rect(self.screen, (255, 214, 120) if aktiv else (252, 246, 232), rect, border_radius=10)
            pygame.draw.rect(self.screen, TINTE, rect, 3 if rect.collidepoint(self.mauspos) else 2, border_radius=10)
            if n == 0:
                for dx in (-6, 2):
                    pygame.draw.rect(self.screen, TINTE, (rect.centerx + dx, rect.centery - 7, 5, 14))
            else:
                for k in range(n):
                    x = rect.centerx - 5 * n + 10 * k
                    pygame.draw.polygon(self.screen, TINTE, [(x, rect.centery - 7), (x + 9, rect.centery), (x, rect.centery + 7)])

    def tempoSetzen(self, n):
        if n == 0:
            self.angehalten = not self.angehalten
        else:
            self.angehalten = False
            einstellungen.werte["tempo"] = self.TEMPOSTUFEN[n][1]
            einstellungen.speichern()
        toene.spielen("klick")

    # ---------------------------------------------------------------- Statistik (Taste S)
    def statistikZeichnen(self):
        proSpieler = {}
        for tier in self.gameInfo:
            arten = proSpieler.setdefault(self.getPlayer(tier), {})
            arten[self.getDesc(tier)] = arten.get(self.getDesc(tier), 0) + self.getAnzahl(tier)
        spalten = sorted(proSpieler, key=lambda p: (p == -1, p))
        arten = [a for a in TIERE if any(a in proSpieler[p] for p in spalten)]
        box = pygame.Rect(16, 120, 150 + 74 * len(spalten), 44 + 22 * (len(arten) + 1))
        karte = self.minikarteRect()
        if karte is not None and box.colliderect(karte):
            box.left = karte.right + 14
        panel(self.screen, box, radius=14, dicke=2)
        for n, p in enumerate(spalten):
            name = "wild" if p == -1 else self.spielerKurz(p)
            t = passend(name, 70, FONT3B, FONT4).render(name, 1, TINTE if p == -1 else FARBENSPIELER[p])
            self.screen.blit(t, t.get_rect(topright=(box.left + 206 + 74 * n, box.top + 8)))
        for z, art in enumerate(arten + ["zusammen"]):
            y = box.top + 34 + 22 * z
            self.screen.blit(FONT4.render(art, 1, TINTE), (box.left + 14, y))
            for n, p in enumerate(spalten):
                wert = proSpieler[p].get(art, 0) if art != "zusammen" else sum(proSpieler[p].values())
                t = FONT4.render("%i" % wert if wert else "–", 1, TINTE if wert else (180, 166, 150))
                self.screen.blit(t, t.get_rect(topright=(box.left + 206 + 74 * n, y)))

    def spielerKurz(self, spieler):
        if spieler == self.eigeneSpielerNr():
            return "Du"
        if self.singleplayer and 0 < spieler <= len(self.bots):
            return self.bots[spieler - 1].kurz
        return "Spieler %i" % (spieler + 1)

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
        futter, voll = float(self.game.pflanzen[tile]), float(max(1e-6, self.game.pflanzenMaximum()[tile]))
        zeilen = [FONT2B.render("%i °C   %s" % (temp, TERRAINNAMEN[terrain]), 1, TINTE)]
        if voll > 0.1:
            zustand = "kahlgefressen" if futter < 0.25 * voll else "abgegrast" if futter < 0.6 * voll else "reichlich"
            zeilen.append(FONT3.render("Futter: %s (%i %%)" % (zustand, 100 * futter / voll), 1,
                                       (170, 90, 50) if futter < 0.25 * voll else (90, 130, 60)))
        else:
            zeilen.append(FONT3.render("Hier wächst nichts", 1, (150, 120, 90)))
        for mod in self.game.modifiers:
            if mod.effectType == "MODTEMPCHANGE":
                rest = mod.duration - (self.game.frames - mod.starttime) / FPSGAME
                zeilen.append(FONT3.render("%s %+i °C (noch %i s)" % ("Hitzewelle" if mod.amount > 0 else "Kältewelle",
                                                                     mod.amount, rest), 1, (190, 70, 40) if mod.amount > 0 else (50, 100, 190)))
            elif mod.effectType == "DUERRE":
                zeilen.append(FONT3.render("Dürre: kaum neues Futter", 1, (180, 110, 40)))
            elif mod.effectType == "REGEN":
                zeilen.append(FONT3.render("Regenzeit: Pflanzen wachsen schneller", 1, (60, 120, 190)))
        if platzierteArt is not None:
            stats = TIERE[platzierteArt].basestats
            if not self.kannLeben(platzierteArt, mapPos):
                text, farbe = "kann hier nicht leben", (170, 50, 40)
            else:
                text, farbe = wohlfuehlen(stats, temp)
                if stats["Targets"] and not stats["HerbiV"] and not any(
                        t.desc in stats["Targets"] and math.dist(t.getPos(), mapPos) < 16 * 12 for t in self.game.livingThings):
                    text, farbe = "keine Beute in der Nähe", (190, 90, 40)
                else:
                    text = "Klima " + text
            zeilen.append(FONT3.render("%s: %s" % (platzierteArt, text), 1, farbe))
        breite = max(z.get_width() for z in zeilen) + 70
        oben = 16 if 16 + breite < BARBREITE // 2 - 165 else 66  # nicht unter das Schild mit der Jahreszeit
        box = pygame.Rect(16, oben, breite, sum(z.get_height() + 4 for z in zeilen) + 20)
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

    def tierSteckbrief(self, art, kartenRect, herden=None):
        """Infos zu einer Tierart neben ihrer Karte: Rolle, Temperatur, Futter, Feinde, Lebensraum, Besonderheiten."""
        stats = TIERE[art].basestats
        futter = (["Pflanzen"] if stats["HerbiV"] else []) + list(stats["Targets"]) + (["Aas"] if stats.get("Aasfresser") else [])
        feinde = [name for name, k in TIERE.items() if art in k.basestats["Targets"]]
        if stats["ValidTerrains"] == "all":
            lebt = "überall an Land"
        else:
            lebt = ", ".join(sorted({TERRAINNAMEN[t] for t in stats["ValidTerrains"]}))
        besonders = [text for schluessel, text in (
            ("Bestaeuber", "bestäubt Pflanzen: rundherum wächst fast doppelt so viel"),
            ("Dammbauer", "baut am Wasser Dämme: neue Feuchtgebiete voller Futter"),
            ("Aasfresser", "räumt Aas auf und verhindert so Seuchen"), ("Winterschlaf", "hält Winterschlaf"),
            ("Nachtaktiv", "jagt nachts besser"), ("Graben", "gräbt Baue und versteckt sich darin"),
            ("Flying", "fliegt über jedes Gelände")) if stats.get(schluessel)]
        zeilen = [(FONT2B, art, TINTE), (FONT3B, "%s, %i Punkte pro Tier" % (stats["Rolle"], POINTS[art]), (120, 84, 150)),
                  (FONT3, "Wohl bei %i bis %i °C" % (stats["OptimalTemp"] - stats["Temprange"],
                                                   stats["OptimalTemp"] + stats["Temprange"]), (190, 90, 40)),
                  (FONT3, "Frisst: " + ", ".join(futter), TINTE),
                  (FONT3, "Feinde: " + (", ".join(feinde) if feinde else "keine"), TINTE),
                  (FONT3, "Lebt: " + lebt, TINTE)]
        zeilen += [(FONT3, "Besonders: " + " und ".join(besonders), (70, 120, 80))] if besonders else []
        if herden:
            zeilen.append((FONT4, "Karte: %i Herde%s mit je %i Tieren" % (herden, "" if herden == 1 else "n", stats["Startpop"]), (120, 104, 90)))
        self.textFenster(zeilen, kartenRect)

    def textFenster(self, zeilen, neben, breite=330):
        """Kleines Fenster mit umgebrochenem Text neben einem Rechteck. zeilen: [(Font, Text, Farbe)]"""
        bilder = []
        for font, text, farbe in zeilen:
            bilder += [font.render(t, 1, farbe) for t in umbrechen(text, font, breite)]
        box = pygame.Rect(0, 0, max(b.get_width() for b in bilder) + 28, sum(b.get_height() + 3 for b in bilder) + 22)
        box.topleft = (neben.right + 10, neben.top)
        if box.right > BARBREITE:
            box.topright = (neben.left - 10, neben.top)
        box.clamp_ip(pygame.Rect(0, 0, BARBREITE, HOEHE - (96 if self.zugpause else 0)))
        panel(self.screen, box, radius=14, dicke=2)
        y = box.top + 11
        for b in bilder:
            self.screen.blit(b, (box.left + 14, y))
            y += b.get_height() + 3

    def herdenInfoZeichnen(self):
        """Infofenster der angeklickten Herde: Zustand, Gene, Mutationen und was "Mutiere" noch geben kann."""
        herde = self.ausgewaehlteHerde()
        if herde is None:
            return
        pygame.draw.circle(self.screen, (255, 255, 255), self.getScreenPos(self.getPos(herde)), int(26 * self.zoomfaktor ** 0.8), 3)
        spieler, art = self.getPlayer(herde), self.getDesc(herde)
        unterart, gene, krank, _, versteckt, spezial = self.tierInfo(herde)
        besitzer = "wild" if spieler == -1 else "deine Herde" if spieler == self.eigeneSpielerNr() else self.spielerKurz(spieler)
        farbe = TINTE if spieler == -1 else FARBENSPIELER[spieler]
        breite = 330
        teile = []  # (Surface, Abstand davor)

        def zeile(font, text, f=TINTE, abstand=0):
            for n, t in enumerate(umbrechen(text, font, breite)):
                teile.append((font.render(t, 1, f), abstand if n == 0 else 0))

        kopf = pygame.Surface((breite, 58), pygame.SRCALPHA)
        pygame.draw.circle(kopf, (236, 226, 204), (28, 29), 28)
        bild = self.tierbilder.holen(art, False, unterart, 42, False, krank, spezial)
        kopf.blit(bild, bild.get_rect(center=(28, 29)))
        name = oekologie.artName(art, unterart)
        kopf.blit(passend(name, breite - 70, FONT2B, FONT3B).render(name, 1, TINTE), (68, 2))
        if spezial:
            besitzer += ", " + SPEZIALFORMEN[spezial]
        kopf.blit(passend(besitzer, breite - 150, FONT3B, FONT4).render(besitzer, 1, farbe), (68, 32))
        t = FONT3.render("%i Tier%s" % (self.getAnzahl(herde), "" if self.getAnzahl(herde) == 1 else "e"), 1, TINTE)
        kopf.blit(t, (breite - t.get_width(), 32))
        teile.append((kopf, 0))

        satt = max(0, 1 - self.getHunger(herde))
        wachstum = 100 * (self.getFitness(herde) - 1)
        balken = pygame.Surface((breite, 24), pygame.SRCALPHA)
        balken.blit(FONT4.render("Satt", 1, TINTE), (0, 1))
        pygame.draw.rect(balken, (228, 218, 198), (42, 6, 100, 12), border_radius=6)
        pygame.draw.rect(balken, (214, 90, 60) if satt < 0.3 else (120, 176, 90), (42, 6, max(8, int(100 * min(1, satt))), 12), border_radius=6)
        balken.blit(FONT4.render(("wächst %+.1f %%/s" if wachstum >= 0 else "schrumpft %.1f %%/s") % wachstum, 1,
                                 (70, 140, 70) if wachstum >= 0 else (196, 80, 56)), (154, 1))
        teile.append((balken, 6))
        if self.singleplayer:
            temp = self.game.getTemp(herde.terrain, herde.tile)
            text, farbe2 = wohlfuehlen(herde.stats, temp)
            zeile(FONT4, "%i °C hier: %s (mag %i bis %i °C)" % (temp, text, herde.stats["OptimalTemp"] - herde.stats["Temprange"],
                                                             herde.stats["OptimalTemp"] + herde.stats["Temprange"]), farbe2)
            zustand = ["Generation %i" % herde.generation]
            zustand += ["schläft"] if herde.schlaeft() else []
            zustand += ["versteckt im Bau"] if versteckt else []
            zustand += ["krank"] if krank else []
            if herde.kannGraben():
                zustand.append("%i von %i Bauen" % (self.game.anzahlBaue(spieler, art), self.game.maxBaue(herde)))
            zeile(FONT4, ", ".join(zustand), (120, 100, 84))
        zeile(FONT3B, "Gene", abstand=8)
        teile.append((genBalken(gene, unterart, breite), 0))

        namen = list(self.getMutations(herde))
        zeile(FONT3B, "Mutationen (%i von %i)" % (len(knotenDerHerde(namen)), MAX_MUTATIONEN), abstand=8)
        if self.singleplayer and herde.punktwert() > 1:
            gruende = (["Mutationen"] if namen else []) + (["Weg"] if wege.faktor(self.game.wege.get(spieler), herde.basestats, herde.spezial) > 1 else [])
            zeile(FONT4, "Jedes Tier zählt %s Punkte statt %i (%s)" % (("%.1f" % (POINTS[art] * herde.punktwert())).replace(".", ","),
                                                                     POINTS[art], " und ".join(gruende)), (150, 100, 30))
        if namen:
            chips, x, y = [], 0, 0
            for name in namen:
                f = ZWEIGE[zweigVon(KNOTEN_NACH_NAME[name])]["Farbe"]
                t = FONT4.render(MUTATION_NACH_NAME[name]["Titel"], 1, (255, 255, 255))
                if x + t.get_width() + 18 > breite:
                    x, y = 0, y + 26
                chips.append((pygame.Rect(x, y, t.get_width() + 16, 23), f, t))
                x += t.get_width() + 21
            feld = pygame.Surface((breite, y + 24), pygame.SRCALPHA)
            for r, f, t in chips:
                pygame.draw.rect(feld, f, r, border_radius=11)
                feld.blit(t, t.get_rect(center=r.center))
            teile.append((feld, 2))
        else:
            zeile(FONT4, "noch keine", (130, 112, 96))
        if spieler == self.eigeneSpielerNr():
            moeglich = naechsteKnoten(namen, self.freigeschaltet)
            if moeglich:
                zeile(FONT4, "„Mutiere“ kann noch geben: " + ", ".join(
                    skilltreeslug[e][i]["Mutation"]["Titel"] for e, i in moeglich), (60, 100, 60), 4)
            elif len(knotenDerHerde(namen)) < MAX_MUTATIONEN:
                zeile(FONT4, "Schalte im Mutationsbaum mehr frei, um diese Herde weiterzuentwickeln.", (60, 100, 60), 4)
        box = pygame.Rect(0, 0, breite + 28, sum(b.get_height() + a + 2 for b, a in teile) + 22)
        box.topright = (BARBREITE - 16, 62)
        panel(self.screen, box, rand=farbe, radius=16)
        y = box.top + 11
        for b, a in teile:
            y += a
            self.screen.blit(b, (box.left + 14, y))
            y += b.get_height() + 2

    def hinweisLeiste(self, text):
        bild = passend(text, BARBREITE - 60, FONT2B, FONT3).render(text, 1, TINTE)
        box = bild.get_rect().inflate(32, 14)
        box.midbottom = (BARBREITE // 2, HOEHE - (16 if not self.singleplayer else 48 if self.zugpause else 140))  # ueber Ticker und Eingriffen
        pygame.draw.rect(self.screen, HOLZHELL, box, border_radius=14)
        pygame.draw.rect(self.screen, TINTE, box, 2, border_radius=14)
        self.screen.blit(bild, bild.get_rect(center=box.center))

    def abdunkeln(self, staerke):
        schleier = pygame.Surface(self.screen.get_size(), pygame.SRCALPHA)
        schleier.fill((10, 20, 15, staerke))
        self.screen.blit(schleier, (0, 0))

    def zoomKnoepfeZeichnen(self):
        self.zoomKnopfX = BARBREITE - 64
        self.zoomKnopfUnten = HOEHE - 72 - (42 if self.singleplayer else 0)  # ueber dem Ticker
        for rect, plus in zip(self.zoomKnopfRects(), (True, False)):
            gehoben = rect.move(0, -2) if rect.collidepoint(self.mauspos) else rect
            x, y = gehoben.center
            pygame.draw.circle(self.screen, HOLZHELL, (x, y), rect.width // 2)
            pygame.draw.circle(self.screen, TINTE, (x, y), rect.width // 2, 3)
            pygame.draw.line(self.screen, TINTE, (x - 11, y), (x + 11, y), 5)  # als Linien gezeichnet (kein Schriftzeichen noetig)
            if plus:
                pygame.draw.line(self.screen, TINTE, (x, y - 11), (x, y + 11), 5)

    def endgamescreen(self):
        namen = [self.spielerKurz(p) for p in range(self.playerCount)]
        rangliste = sorted(range(self.playerCount), key=lambda p: -self.points[p])
        if self.herausforderung:
            sterne = sum(z["erreicht"] for z in self.ziele)
            titel = ["Noch nicht geschafft", "Geschafft!", "Sehr gut!", "Meisterhaft!"][sterne]
            gewonnen = sterne > 0
        elif self.playerCount == 1:
            titel, gewonnen = "Deine Insel nach %i Runden" % self.spielRunden, True
        elif self.points[rangliste[0]] == self.points[rangliste[1]]:
            titel, gewonnen = "Unentschieden!", True
        else:
            gewonnen = rangliste[0] == self.eigeneSpielerNr()
            titel = "Du hast gewonnen!" if gewonnen else "%s hat gewonnen!" % namen[rangliste[0]]
        if not self.endeTon:  # einmal Sieg- oder Niederlagen-Ton
            self.endeTon = True
            toene.spielen("sieg" if gewonnen else "niederlage")
        self.abdunkeln(120)
        titelBild = FONT2BIG.render(titel, 1, TINTE)
        mitDiagramm = self.singleplayer and len(self.punkteVerlauf) > 1
        zeilenzahl = len(self.ziele) if self.herausforderung else self.playerCount
        kopf = 30 + titelBild.get_height() + 40 * zeilenzahl + (54 if self.herausforderung else 14)
        diagrammH = min(400, HOEHE - 60 - kopf - 84) if mitDiagramm else 0
        box = pygame.Rect(0, 0, min(BARBREITE - 20, 1040), kopf + diagrammH + 84)
        box.center = (BARBREITE // 2, HOEHE // 2)
        panel(self.screen, box, fuellung=HOLZHELL, radius=24, dicke=4)
        self.screen.blit(titelBild, titelBild.get_rect(midtop=(box.centerx, box.top + 16)))
        y = box.top + 24 + titelBild.get_height()
        links, rechts = box.left + 40, box.right - 40
        if self.herausforderung:
            for n in range(3):
                self.stern((box.centerx + (n - 1) * 54, y + 18), 22, n < sterne)
            y += 46
            for n, ziel in enumerate(self.ziele):
                r = pygame.Rect(links - 10, y - 2, rechts - links + 20, 36)
                if n % 2 == 0:
                    pygame.draw.rect(self.screen, (240, 214, 170), r, border_radius=8)
                self.stern((links + 12, r.centery), 12, ziel["erreicht"])
                self.screen.blit(FONT3B.render(ziel["text"], 1, TINTE), (links + 36, y + 4))
                t = FONT3.render("geschafft" if ziel["erreicht"] else ziel["stand"], 1, (60, 140, 60) if ziel["erreicht"] else (150, 100, 70))
                self.screen.blit(t, t.get_rect(midright=(rechts, r.centery)))
                y += 40
        else:
            for platz, player in enumerate(rangliste):
                r = pygame.Rect(links - 10, y - 2, rechts - links + 20, 36)
                if platz % 2 == 0:
                    pygame.draw.rect(self.screen, (240, 214, 170), r, border_radius=8)
                if self.singleplayer and player > 0:
                    self.portraet(self.bots[player - 1], (links + 46, r.centery), 16)
                else:
                    pygame.draw.circle(self.screen, FARBENSPIELER[player], (links + 46, r.centery), 11)
                self.screen.blit(FONT2B.render("%i." % (platz + 1), 1, TINTE), (links, y + 3))
                self.screen.blit(FONT2B.render(namen[player], 1, FARBENSPIELER[player]), (links + 72, y + 3))
                wert = FONT2B.render(tausender(self.points[player]), 1, TINTE)
                self.screen.blit(wert, wert.get_rect(topright=(rechts, y + 3)))
                if mitDiagramm:
                    text = "Index %i" % self.game.oekosystem(player)["index"]
                    if self.playerCount > 1:  # Geheimauftraege werden aufgedeckt
                        text += "  ·  %s: %s" % (self.game.auftraege.get(player, "kein Auftrag"), "+" + tausender(self.auftragsBonus[player])
                                                  if self.auftragGehalten[player] else "verfehlt")
                    info = FONT3.render(text, 1, (60, 130, 60) if self.auftragGehalten[player] else (120, 100, 84))
                    self.screen.blit(info, info.get_rect(midleft=(links + 250, r.centery)))
                y += 40
        if mitDiagramm:
            self.auswertungZeichnen(pygame.Rect(box.left + 30, y + 6, box.width - 60, diagrammH), namen)
        self.endeKnoepfe = []
        w = 260
        texte = [("Hauptmenü", "menue")] + ([("Nochmal spielen", "nochmal")] if self.singleplayer else [])
        for n, (text, aktion) in enumerate(texte):
            r = pygame.Rect(box.centerx - (len(texte) * (w + 20) - 20) // 2 + n * (w + 20), box.bottom - 66, w, 50)
            self.knopf(r, text)
            self.endeKnoepfe.append((r, aktion))

    def stern(self, mitte, r, voll):
        punkte = [(mitte[0] + (r if k % 2 == 0 else r * 0.46) * math.sin(k * math.pi / 5),
                   mitte[1] - (r if k % 2 == 0 else r * 0.46) * math.cos(k * math.pi / 5)) for k in range(10)]
        pygame.draw.polygon(self.screen, (250, 196, 60) if voll else (214, 200, 178), punkte)
        pygame.draw.polygon(self.screen, TINTE if voll else (160, 144, 126), punkte, 2)

    def endeKlick(self, pos):
        """Klicks in der Auswertung; gibt "menue" oder "nochmal" zurueck, wenn ein Knopf gedrueckt wurde."""
        for rect, wahl in getattr(self, "endeReiter", []):
            if rect.collidepoint(pos):
                self.endeAuswahl = wahl
                toene.spielen("klick")
        for rect, aktion in self.endeKnoepfe:
            if rect.collidepoint(pos):
                toene.spielen("klick")
                return aktion
        return None

    # ---------------------------------------------------------------- Effekte auf der Karte
    DAUER = {"text": 3500, "explosion": 1000, "meteor": 1100, "welle": 1800, "wolke": 1600, "ring": 900}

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
        if typ == "ring":  # Eingriff: ein Ring breitet sich aus
            r = int((20 + 90 * t) * z)
            pygame.draw.circle(self.screen, e["farbe"], (int(x), int(y)), r, max(1, int(7 * (1 - t))))
            return
        if typ == "wolke":
            for k in range(7):
                a = k * 0.9 + t
                r = int((12 + 10 * t) * z)
                pygame.draw.circle(self.screen, e["farbe"], (int(x + math.cos(a) * 30 * t * z), int(y + math.sin(a) * 20 * t * z - 14 * t * z)),
                                   max(1, int(r * (1 - t) * 0.6)))
            return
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
