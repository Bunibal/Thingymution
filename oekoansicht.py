"""Ansichten rund ums Oekosystem: Index in der Seitenleiste, Nahrungsnetz (N), Bestandskurven (P), Banner fuer neue Unterarten
und die Mutationsauswahl. Execute (client.py) erbt von OekoMixin."""
import math

import pygame

import artenbuch
import oekologie
import toene
from Bildermusicsounds import *
from gameconstants import *
from gameelements import ARTSTATS
from menues import ARTENFARBEN, PERGAMENT
from skilltreeclass import umbrechen
from skilltrees import ZWEIGE, skilltreeslug, zweigVon

INDEXTEILE = [("vielfalt", "Vielfalt", oekologie.INDEX_VIELFALT, (104, 170, 90)),
              ("netz", "Netz", oekologie.INDEX_NETZ, (222, 128, 62)),
              ("gleichgewicht", "Balance", oekologie.INDEX_GLEICHGEWICHT, (80, 150, 210)),
              ("gene", "Formen", oekologie.INDEX_GENE, (166, 104, 200))]
# Anordnung im Nahrungsnetz: Reihen von oben nach unten
NETZREIHEN = [["Bär", "Wolf", "Falke", "Hai"],
              ["Fuchs", "Singvogel", "Frosch", "Aal"],
              ["Kaninchen", "Ziege", "Maus", "Käfer", "Schnecke", "Doktorfisch"],
              ["Biene", "Biber", "Geier", "Krabbe"]]
REIHENNAMEN = ["Spitzenräuber", "Jäger", "Pflanzenfresser", "Helfer"]
REIHENFARBEN = [(214, 92, 70), (226, 146, 60), (104, 170, 90), (90, 150, 200)]


def panel(screen, rect, rand=TINTE, fuellung=PERGAMENT, radius=16, dicke=3):
    pygame.draw.rect(screen, (40, 28, 24), rect.move(0, 5), border_radius=radius)
    pygame.draw.rect(screen, fuellung, rect, border_radius=radius)
    pygame.draw.rect(screen, rand, rect, dicke, border_radius=radius)


def passend(text, breite, *fonts):
    """Groesste der Schriften, in der der Text in die Breite passt."""
    return next((f for f in fonts if f.size(text)[0] <= breite), fonts[-1])


def achsenwerte(hoch):
    """Drei bis vier runde Zahlen fuer die gestauchte Achse der Bestandskurven."""
    werte = []
    for w in (1000, 500, 200, 100, 50, 20, 10, 5):
        if w <= hoch and (not werte or w <= werte[-1] / 3) and len(werte) < 4:
            werte.append(w)
    return werte


class OekoMixin:
    def oekoStart(self):
        self.ansicht = None          # None, "netz" oder "bestand"
        self.netzSpieler = 0         # wessen Nahrungsnetz: 0 = meins, None = ganze Insel
        self.banner = []             # wartende Banner: {"art", "unterart", "titel", "text", "start"}
        self.bestandVerlauf = []     # je Wertung: {Art: Tiere} von Spieler 0
        self.inselVerlauf = []       # ... und auf der ganzen Insel
        self.ansichtKnoepfe = []
        self.mutationWahl = None     # {"id", "knoten": [...], "rects": [...]}

    def bestandMerken(self):
        meine, alle = {}, {}
        for t in self.game.livingThings:
            alle[t.desc] = alle.get(t.desc, 0) + t.popGroesse
            if t.player == 0:
                meine[t.desc] = meine.get(t.desc, 0) + t.popGroesse
        self.bestandVerlauf.append(meine)
        self.inselVerlauf.append(alle)

    # ---------------------------------------------------------------- Seitenleiste
    def indexZeichnen(self, oben):
        """Oekosystem-Index: Bogen mit Zahl, darunter die vier Teile. Gibt die untere Kante zurueck."""
        o = self.game.oekosystem(0)
        box = self.leistenPanel(oben, 210)
        weg = self.game.wege.get(0)
        titel = weg or "Dein Ökosystem"
        t = passend(titel, box.width - 20, FONT3B, FONT4).render(titel, 1, TINTE)
        self.screen.blit(t, (box.left + 12, box.top + 7))
        mitte = (box.left + 48, box.top + 70)
        self.bogen(mitte, 32, 1.0, (226, 214, 190))
        farbe = (206, 96, 70) if o["index"] < 30 else (226, 164, 50) if o["index"] < 60 else (96, 170, 84)
        self.bogen(mitte, 32, o["index"] / 100, farbe)
        zahl = FONT2B.render("%i" % o["index"], 1, TINTE)
        self.screen.blit(zahl, zahl.get_rect(center=mitte))
        rechts = box.left + 92
        f = FONT2B.render("Punkte ×%.1f" % o["faktor"], 1, farbe)
        if f.get_width() > box.right - rechts - 6:
            f = passend("Punkte ×%.1f" % o["faktor"], box.right - rechts - 6, FONT3B, FONT4).render("Punkte ×%.1f" % o["faktor"], 1, farbe)
        self.screen.blit(f, (rechts, box.top + 40))
        text = "%i Art%s" % (o["arten"], "" if o["arten"] == 1 else "en")
        if o["unterarten"]:
            text += ", %i Form%s" % (o["unterarten"], "" if o["unterarten"] == 1 else "en")
        for n, z in enumerate(umbrechen(text, FONT4, box.right - rechts - 6)[:2]):
            self.screen.blit(FONT4.render(z, 1, (110, 94, 80)), (rechts, box.top + 68 + 17 * n))
        y = box.top + 112
        for schluessel, name, hoechstens, f in INDEXTEILE:
            anteil = o[schluessel] / hoechstens
            self.screen.blit(FONT4.render(name, 1, TINTE), (box.left + 12, y))
            balken = pygame.Rect(box.left + 98, y + 5, box.width - 110, 10)
            pygame.draw.rect(self.screen, (226, 214, 190), balken, border_radius=5)
            if anteil > 0.02:
                pygame.draw.rect(self.screen, f, (balken.left, balken.top, max(8, int(balken.width * anteil)), 10), border_radius=5)
            y += 23
        return box.bottom

    def bogen(self, mitte, radius, anteil, farbe):
        punkte = max(2, int(48 * anteil))
        for k in range(punkte + 1):
            a = math.radians(-220 + 260 * anteil * k / punkte)
            pygame.draw.circle(self.screen, farbe, (mitte[0] + radius * math.cos(a), mitte[1] + radius * math.sin(a)), 5)

    def oekoTipp(self):
        """Was dem eigenen Oekosystem gerade am meisten fehlt."""
        o = self.game.oekosystem(0)
        if not o["arten"]:
            if self.herausforderung and self.herausforderung.get("raeuberZuerst"):
                return "Hier leben schon viele wilde Kaninchen: Setze gleich Räuber aus, sie finden reichlich Beute."
            return "Setze zuerst Pflanzenfresser aus: Sie sind die Grundlage für alles andere."
        eigene = {}
        for t in self.game.livingThings:
            if t.player == 0:
                eigene[t.desc] = eigene.get(t.desc, 0) + t.popGroesse
        viele = [a for a, n in eigene.items() if n > 0.25 * self.game.vertraeglich(a)]  # nur wenn man selbst etwas daran aendern kann
        voll = max(viele, key=lambda a: self.game.ueberfuellt[a], default=None)
        if voll is not None and self.game.ueberfuellt[voll] > 1.3:
            jaeger = [a for a, s in ARTSTATS.items() if voll in s["Targets"]]
            return "Die Insel ist voll mit der Art %s: Sie wächst nicht mehr. %s" % (
                voll, "Jäger wie %s bringen Balance." % " und ".join(jaeger[:2]) if jaeger else "Stärke andere Arten.")
        fehlt = [r for r in oekologie.ROLLEN if r not in o["rollen"]]
        if fehlt:
            r = fehlt[0]
            beispiele = [a for a, s in ARTSTATS.items() if s["Rolle"] == r]
            return "Dir fehlt die Rolle „%s“ (%s)." % (r, ", ".join(beispiele[:3]))
        hungrig = min(o["versorgung"], key=o["versorgung"].get, default=None)
        if hungrig is not None and o["versorgung"][hungrig] < 0.5:
            beute = [a for a in ARTSTATS[hungrig]["Targets"]]
            return "%s: zu wenig eigene Beute. Setze %s dazu, sonst hungern sie." % (hungrig, " oder ".join(beute[:2]))
        if o["netz"] < 0.9 * oekologie.INDEX_NETZ:
            return "Setze Räuber zu passender eigener Beute: Jede Verbindung im Nahrungsnetz zählt."
        if o["unterarten"] < 2:
            return "Lass Herden in ungewohntes Klima ziehen oder nutze Evolutionsschub: Neue Unterarten zählen extra."
        if o["gleichgewicht"] < 0.75 * oekologie.INDEX_GLEICHGEWICHT:
            return "Eine Art ist viel häufiger als die anderen. Stärke die seltenen Arten."
        return "Dein Ökosystem ist in guter Verfassung. Halte die Balance!"

    # ---------------------------------------------------------------- Grosse Ansichten
    def ansichtTaste(self, key):
        ziel = {pygame.K_n: "netz", pygame.K_p: "bestand"}.get(key)
        if ziel is not None and self.singleplayer:
            self.ansicht = None if self.ansicht == ziel else ziel
            toene.spielen("klick")
            return True
        return False

    def ansichtKlick(self, pos):
        """True, wenn der Klick an die offene Ansicht ging (sie faengt alle Klicks auf die Karte ab)."""
        if self.ansicht is None:
            return False
        for rect, aktion in self.ansichtKnoepfe:
            if rect.collidepoint(pos):
                toene.spielen("klick")
                if aktion == "zu":
                    self.ansicht = None
                else:
                    self.netzSpieler = aktion
                return True
        if pos[0] < BARBREITE:
            if not self.ansichtRect.collidepoint(pos):
                self.ansicht = None
            return True
        return False

    def ansichtZeichnen(self):
        if self.ansicht is None:
            return
        self.ansichtRect = pygame.Rect(0, 0, min(BARBREITE - 60, 1120), min(HOEHE - 90, 780))
        self.ansichtRect.center = (BARBREITE // 2, HOEHE // 2)
        self.abdunkeln(110)
        panel(self.screen, self.ansichtRect, radius=24, dicke=4)
        self.ansichtKnoepfe = []
        r = self.ansichtRect
        titel = FONT1.render("Nahrungsnetz" if self.ansicht == "netz" else "Bestände", 1, TINTE)
        self.screen.blit(titel, (r.left + 28, r.top + 16))
        x = r.right - 70
        zu = pygame.Rect(x, r.top + 18, 44, 44)
        pygame.draw.circle(self.screen, HOLZHELL, zu.center, 21)
        pygame.draw.circle(self.screen, TINTE, zu.center, 21, 3)
        for s in (-1, 1):
            pygame.draw.line(self.screen, TINTE, (zu.centerx - 7, zu.centery - 7 * s), (zu.centerx + 7, zu.centery + 7 * s), 4)
        self.ansichtKnoepfe.append((zu, "zu"))
        for spieler, name in ((None, "Ganze Insel"), (0, "Meine Tiere")):
            bild = FONT3B.render(name, 1, TINTE)
            k = bild.get_rect().inflate(30, 16)
            k.midright = (x - 14, r.top + 40)
            aktiv = self.netzSpieler == spieler
            pygame.draw.rect(self.screen, (255, 214, 120) if aktiv else (236, 224, 200), k, border_radius=16)
            pygame.draw.rect(self.screen, TINTE, k, 3 if aktiv else 1, border_radius=16)
            self.screen.blit(bild, bild.get_rect(center=k.center))
            self.ansichtKnoepfe.append((k, spieler))
            x = k.left
        inhalt = pygame.Rect(r.left + 28, r.top + 76, r.width - 56, r.height - 100)
        if self.ansicht == "netz":
            self.netzZeichnen(inhalt)
        else:
            self.bestandZeichnen(inhalt)

    @staticmethod
    def netzKurve(a, b, hindernisse, punkte=24):
        """Bogen von a nach b, der moeglichst an keiner anderen Art vorbeistreift (sonst sieht sie wie Beute aus)."""
        dx, dy = b[0] - a[0], b[1] - a[1]
        beste, wenigste = None, None
        for bauch in (0, 0.12, -0.12, 0.25, -0.25, 0.4, -0.4, 0.55, -0.55):
            mx, my = (a[0] + b[0]) / 2 - dy * bauch, (a[1] + b[1]) / 2 + dx * bauch
            kurve = []
            for k in range(punkte + 1):
                f = k / punkte
                kurve.append((int((1 - f) ** 2 * a[0] + 2 * f * (1 - f) * mx + f * f * b[0]),
                              int((1 - f) ** 2 * a[1] + 2 * f * (1 - f) * my + f * f * b[1])))
            treffer = sum(1 for h in hindernisse if any(math.dist(h, p) < 40 for p in kurve))
            if wenigste is None or treffer < wenigste:
                beste, wenigste = kurve, treffer
            if treffer == 0:
                break
        return beste

    def netzZeichnen(self, rect):
        """Alle Arten nach Rolle; Linien von der Beute zum Raeuber. Fehlende Arten sind blass."""
        bestand = {}
        for t in self.game.livingThings:
            if self.netzSpieler is None or t.player == self.netzSpieler:
                bestand[t.desc] = bestand.get(t.desc, 0) + t.popGroesse
        fuss = 58
        reihenH = (rect.height - fuss) / len(NETZREIHEN)
        orte = {}
        links = 132
        for n, reihe in enumerate(NETZREIHEN):
            cy = int(rect.top + reihenH * (n + 0.5))
            streifen = pygame.Rect(rect.left, cy - int(reihenH / 2) + 4, rect.width, int(reihenH) - 8)
            pygame.draw.rect(self.screen, tuple(int(c + (252 - c) * 0.82) for c in REIHENFARBEN[n]), streifen, border_radius=16)
            text = FONT3B.render(REIHENNAMEN[n], 1, REIHENFARBEN[n])
            self.screen.blit(text, text.get_rect(midleft=(rect.left + 12, cy)))
            for i, art in enumerate(reihe):
                orte[art] = (int(rect.left + links + (rect.width - links) * (i + 0.5) / len(reihe)), cy)
        t = pygame.time.get_ticks() / 1000
        maus = self.mauspos
        fokus = next((a for a, p in orte.items() if math.dist(p, maus) < 40), None)
        for jaeger, stats in ARTSTATS.items():
            for beute in stats["Targets"]:
                da = bestand.get(jaeger, 0) >= 3 and bestand.get(beute, 0) >= 3
                hervor = fokus in (jaeger, beute)
                if not da and not hervor:
                    continue
                a, b = orte[beute], orte[jaeger]
                farbe = (206, 90, 60) if hervor else (150, 120, 96)
                if not da:
                    farbe = (206, 190, 170)
                kurve = self.netzKurve(a, b, [p for art, p in orte.items() if art not in (beute, jaeger)])
                pygame.draw.lines(self.screen, farbe, False, kurve, 4 if hervor else 2)
                if da:  # Energie fliesst von der Beute zum Jaeger
                    for k in range(2):
                        f = (t * 0.35 + k / 2) % 1
                        pygame.draw.circle(self.screen, (240, 176, 60), kurve[int(f * len(kurve))], 4)
        for art, (x, y) in orte.items():
            n = bestand.get(art, 0)
            radius = int(min(reihenH * 0.36, 26 + 5 * math.log1p(n) if n else 26))
            farbe = ARTENFARBEN.get(art, (180, 180, 180))
            pygame.draw.circle(self.screen, (255, 252, 244) if n else (232, 226, 214), (x, y), radius)
            pygame.draw.circle(self.screen, farbe if n else (190, 180, 168), (x, y), radius, 4)
            bild = self.tierbilder.holen(art, False, None, radius * 1.35, False)
            if not n:
                bild = bild.copy()
                bild.set_alpha(80)
            self.screen.blit(bild, bild.get_rect(center=(x, y)))
            wenig = 0 < n < oekologie.MINDESTBESTAND  # zaehlt noch nicht als Verbindung
            schild = FONT4.render("%s %i%s" % (art, n, " (zu wenige)" if wenig else "") if n else art, 1, TINTE if n else (150, 140, 128))
            grund = schild.get_rect(midtop=(x, y + radius - 4)).inflate(10, 2)
            pygame.draw.rect(self.screen, PERGAMENT, grund, border_radius=8)
            self.screen.blit(schild, schild.get_rect(center=grund.center))
        if fokus is not None:
            s = ARTSTATS[fokus]
            feinde = [a for a, k in ARTSTATS.items() if fokus in k["Targets"]]
            text = "%s: %s. Frisst %s. Feinde: %s." % (fokus, oekologie.ROLLENTEXT[s["Rolle"]],
                                                       ", ".join((["Pflanzen"] if s["HerbiV"] else []) + list(s["Targets"]) +
                                                                 (["Aas"] if s.get("Aasfresser") else [])),
                                                       ", ".join(feinde) or "keine")
        else:
            text = self.oekoTipp() if self.netzSpieler == 0 else "Fahre mit der Maus über ein Tier, um seine Verbindungen zu sehen."
        for n, zeile in enumerate(umbrechen(text, FONT3, rect.width)[:2]):
            bild = FONT3.render(zeile, 1, TINTE)
            self.screen.blit(bild, bild.get_rect(midtop=(rect.centerx, rect.bottom - fuss + 10 + 23 * n)))

    def bestandZeichnen(self, rect):
        """Bestandskurven aller Arten; hier sieht man Raeuber und Beute aufeinander folgen."""
        verlauf = self.bestandVerlauf if self.netzSpieler == 0 else self.inselVerlauf
        flaeche = pygame.Rect(rect.left + 46, rect.top + 6, rect.width - 210, rect.height - 62)
        pygame.draw.rect(self.screen, (255, 252, 244), flaeche, border_radius=12)
        arten = {}
        for stand in verlauf:
            for art, n in stand.items():
                arten[art] = max(arten.get(art, 0), n)
        if len(verlauf) < 2 or not arten:
            t = FONT2.render("Noch keine Daten. Schau nach der nächsten Wertung wieder herein.", 1, (130, 114, 100))
            self.screen.blit(t, t.get_rect(center=flaeche.center))
            return
        hoch = max(10, max(arten.values()))
        gesamt = int(GAMELENGTH // SEKUNDENPUNKTE)
        proJahreszeit = SAISONRUNDEN * SEKUNDENZUG / SEKUNDENPUNKTE
        skala = max(12, len(verlauf) - 1)
        xvon = lambda n: flaeche.left + 8 + (flaeche.width - 16) * n / skala
        yvon = lambda v: flaeche.bottom - 8 - (flaeche.height - 24) * math.sqrt(max(0, v) / hoch)
        toenung = [(214, 240, 200), (255, 240, 190), (250, 222, 190), (220, 234, 250)]
        for k in range(int(gesamt / proJahreszeit) + 1):  # Jahreszeiten als Hintergrund
            a, b = k * proJahreszeit, min(skala, (k + 1) * proJahreszeit)
            if a < skala:
                pygame.draw.rect(self.screen, toenung[k % 4], (xvon(a), flaeche.top + 4, xvon(b) - xvon(a), flaeche.height - 8))
        for wert in achsenwerte(hoch):
            pygame.draw.line(self.screen, (206, 194, 176), (flaeche.left + 4, yvon(wert)), (flaeche.right - 4, yvon(wert)), 1)
            t = FONT4.render("%i" % wert, 1, (120, 104, 90))
            self.screen.blit(t, t.get_rect(midright=(flaeche.left - 6, yvon(wert))))
        reihenfolge = sorted(arten, key=arten.get, reverse=True)
        zeilenhoehe = min(30, (rect.bottom - flaeche.top) // len(reihenfolge))
        y = flaeche.top
        fokus = None
        for art in reihenfolge:
            zeile = pygame.Rect(flaeche.right + 12, y, 146, zeilenhoehe)
            if zeile.collidepoint(self.mauspos):
                fokus = art
            y += zeilenhoehe
        for schritt, name in self.game.ereignisVerlauf:  # Ereignisse als gestrichelte Linien
            x = xvon(schritt / (FPSGAME * SEKUNDENPUNKTE))
            for n in range(int(flaeche.top + 26), flaeche.bottom - 8, 9):
                pygame.draw.line(self.screen, (150, 110, 90), (x, n), (x, n + 4), 2)
            t = FONT4.render(name, 1, (130, 84, 60))
            self.screen.blit(t, t.get_rect(midtop=(x, flaeche.top + 6)).clamp(flaeche))
        beute = {a for a in arten if fokus and a in ARTSTATS[fokus]["Targets"]}
        jaeger = {a for a in arten if fokus and fokus in ARTSTATS[a]["Targets"]}
        y = flaeche.top
        for art in reihenfolge:
            blass = fokus not in (None, art) and art not in beute and art not in jaeger
            farbe = ARTENFARBEN.get(art, (150, 150, 150))
            if blass:
                farbe = tuple(int(c + (245 - c) * 0.75) for c in farbe)
            punkte = [(xvon(n), yvon(stand.get(art, 0))) for n, stand in enumerate(verlauf)]
            pygame.draw.lines(self.screen, farbe, False, punkte, 5 if art == fokus else 3)
            mitte = y + zeilenhoehe // 2
            bild = self.tierbilder.holen(art, False, None, min(24, zeilenhoehe - 2), False)
            pygame.draw.rect(self.screen, farbe, (flaeche.right + 12, mitte - 8, 14, 16), border_radius=5)
            self.screen.blit(bild, bild.get_rect(center=(flaeche.right + 44, mitte)))
            t = FONT4.render("%s %i" % (art, verlauf[-1].get(art, 0)), 1,
                             (60, 130, 60) if art in beute else (190, 70, 50) if art in jaeger else TINTE)
            self.screen.blit(t, t.get_rect(midleft=(flaeche.right + 62, mitte)))
            y += zeilenhoehe
        text = ("Tiere pro Art (gestauchte Skala, damit auch seltene Arten zu sehen sind). Farbige Flächen: Jahreszeiten. "
                "Fahre über eine Art: Dann siehst du nur sie, ihre Beute (grün) und ihre Jäger (rot).")
        for n, zeile in enumerate(umbrechen(text, FONT4, flaeche.width)):
            t = FONT4.render(zeile, 1, (120, 104, 90))
            self.screen.blit(t, t.get_rect(midtop=(flaeche.centerx, flaeche.bottom + 8 + 18 * n)))

    # ---------------------------------------------------------------- Banner
    def bannerZeigen(self, art, unterart, titel, text):
        if len(self.banner) < 4:
            self.banner.append({"art": art, "unterart": unterart, "titel": titel, "text": text, "start": None})

    def bannerZeichnen(self):
        """Neue eigene Unterarten werden kurz oben in der Mitte vorgestellt."""
        if not self.banner:
            return
        b = self.banner[0]
        jetzt = pygame.time.get_ticks()
        if b["start"] is None:
            b["start"] = jetzt
            toene.spielen("unterart")
        t = (jetzt - b["start"]) / 4200
        if t >= 1:
            self.banner.pop(0)
            return
        ein = min(1, t * 9, (1 - t) * 9)
        oben = 64 if BARBREITE >= 1400 else 150  # sonst unter dem Thermometer
        if self.herausforderung and self.herausforderung.get("anleitung"):
            oben = getattr(self, "lehrerUnten", oben) + 8
        titel = FONT2B.render(b["titel"], 1, TINTE)
        text = FONT3.render(b["text"], 1, (110, 90, 74))
        box = pygame.Rect(0, 0, max(titel.get_width(), text.get_width()) + 130, 88)
        box.midtop = (BARBREITE // 2, int(-100 + (100 + oben) * (1 - (1 - ein) ** 2)))
        panel(self.screen, box, rand=(166, 104, 200), radius=22, dicke=4)
        mitte = (box.left + 54, box.centery)
        pygame.draw.circle(self.screen, (240, 228, 250), mitte, 36)
        for k in range(8):  # Strahlen
            a = jetzt / 700 + k * math.pi / 4
            pygame.draw.line(self.screen, (250, 208, 90), (mitte[0] + 36 * math.cos(a), mitte[1] + 36 * math.sin(a)),
                             (mitte[0] + 42 * math.cos(a), mitte[1] + 42 * math.sin(a)), 3)
        bild = self.tierbilder.holen(b["art"], False, b["unterart"], 56, False)
        self.screen.blit(bild, bild.get_rect(center=mitte))
        self.screen.blit(titel, (box.left + 104, box.top + 14))
        self.screen.blit(text, (box.left + 104, box.top + 48))

    def unterartMelden(self, inhalt):
        """Neue Unterart: ins Artenbuch eintragen, Banner und Nachricht."""
        name = oekologie.artName(inhalt["art"], inhalt["unterart"])
        spieler = inhalt["spieler"]
        if spieler == 0:
            neu = artenbuch.eintragen(inhalt["art"], inhalt["unterart"])
            gen = next(g for g, paar in oekologie.VORSILBEN.items() if inhalt["unterart"] in paar)
            hoch = oekologie.VORSILBEN[gen][1] == inhalt["unterart"]
            zusatz = " · neu im Artenbuch!" if neu else ""
            self.bannerZeigen(inhalt["art"], inhalt["unterart"], "Neue Unterart: %s" % name, oekologie.GENTEXT[gen][hoch] + zusatz)
            self.melden("Bei dir ist eine neue Unterart entstanden: %s" % name, (222, 180, 250))
        elif spieler == -1:
            self.melden("In der Wildnis entdeckt: %s" % name, (222, 210, 236))
        else:
            self.melden("%s hat eine neue Unterart: %s" % (self.spielerName(spieler), name), FARBENSPIELER[spieler])

    # ---------------------------------------------------------------- Mutationsauswahl
    def mutationWaehlenStart(self, herde):
        """Oeffnet die Auswahl fuer diese Herde. False, wenn es nichts zu waehlen gibt."""
        knoten = self.wahlMerker.get(herde.id) or self.ausgelost(herde.id, self.game.mutationsAuswahl, herde.id, 0)
        if not knoten:
            return False
        if len(knoten) == 1:  # nichts zu entscheiden
            self.game.mutate(herde.id, 0, knoten[0])
            self.zielErledigt()
            return True
        self.wahlMerker[herde.id] = knoten
        self.mutationWahl = {"id": herde.id, "knoten": knoten, "herde": herde}
        return True

    def mutationWahlRects(self):
        n = len(self.mutationWahl["knoten"])
        w, h, abstand = 270, 296, 20
        x = BARBREITE // 2 - (n * w + (n - 1) * abstand) // 2
        return [pygame.Rect(x + k * (w + abstand), HOEHE // 2 - h // 2 + 30, w, h) for k in range(n)]

    def mutationWahlZeichnen(self):
        wahl = self.mutationWahl
        self.abdunkeln(130)
        rects = self.mutationWahlRects()
        titel = FONT1.render("Welche Mutation für: %s?" % wahl["herde"].artName(), 1, (250, 240, 215))
        self.screen.blit(titel, titel.get_rect(midbottom=(BARBREITE // 2, rects[0].top - 26)))
        for (e, i), rect in zip(wahl["knoten"], rects):
            m = skilltreeslug[e][i]["Mutation"]
            farbe = ZWEIGE[zweigVon((e, i))]["Farbe"]
            if rect.collidepoint(self.mauspos):
                rect = rect.move(0, -8)
            panel(self.screen, rect, rand=farbe, radius=20, dicke=5)
            kopf = pygame.Rect(rect.left, rect.top, rect.width, 52)
            pygame.draw.rect(self.screen, farbe, kopf, border_top_left_radius=20, border_top_right_radius=20)
            t = FONT2B.render(m["Titel"], 1, (255, 255, 255))
            self.screen.blit(t, t.get_rect(center=kopf.center))
            y = rect.top + 62
            for font, text, tinte in ((FONT3B, m["Effekt"], TINTE), (FONT4, m["Beschreibung"], (100, 84, 72))):
                for zeile in umbrechen(text, font, rect.width - 30):
                    if y + font.get_linesize() > rect.bottom - 8:
                        break
                    self.screen.blit(font.render(zeile, 1, tinte), (rect.left + 15, y))
                    y += font.get_linesize()
                y += 5

    def mutationWahlKlick(self, pos):
        """Gibt True zurueck, wenn eine Mutation gewaehlt wurde."""
        for knoten, rect in zip(self.mutationWahl["knoten"], self.mutationWahlRects()):
            if rect.collidepoint(pos):
                self.game.mutate(self.mutationWahl["id"], 0, knoten)
                self.wahlMerker.pop(self.mutationWahl["id"], None)
                self.mutationWahl = None
                return True
        return False


def genBalken(gene, unterart, breite):
    """Kleine Grafik der fuenf Gene: Ausschlag nach links (niedrig) oder rechts (hoch)."""
    zeile = 21
    bild = pygame.Surface((breite, zeile * len(gene)), pygame.SRCALPHA)
    mitte, halb = int(breite * 0.36), int(breite * 0.12)
    for i, (name, g) in enumerate(zip(oekologie.GENE, gene)):
        y = i * zeile
        bild.blit(FONT4.render(name, 1, TINTE), (0, y))
        pygame.draw.rect(bild, (228, 218, 198), (mitte - halb, y + 6, 2 * halb, 8), border_radius=4)
        laenge = int(halb * min(1, abs(g) / oekologie.GEN_MAX))
        stark = unterart is not None and unterart in oekologie.VORSILBEN[i]
        farbe = (166, 104, 200) if stark else (134, 164, 110) if abs(g) < 1 else (214, 150, 60)
        pygame.draw.rect(bild, farbe, (mitte if g > 0 else mitte - laenge, y + 6, max(2, laenge), 8), border_radius=4)
        schwelle = int(halb * oekologie.UNTERART_AB / oekologie.GEN_MAX)
        for s in (-1, 1):
            pygame.draw.line(bild, (150, 130, 112), (mitte + s * schwelle, y + 4), (mitte + s * schwelle, y + 15), 1)
        if abs(g) >= 0.6:
            text = oekologie.GENTEXT[i][g > 0].split(":")[0].split(",")[0]
            bild.blit(FONT4.render(text, 1, (110, 96, 84)), (mitte + halb + 8, y))
    return bild
