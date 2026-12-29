"""Dein Zug: Steine legen, Karten waehlen, Karten auf der Insel ausspielen.
Execute (client.py) erbt von ZugMixin. Der Zug hat drei Phasen (self.phase):
"steine" (Kategorien gewichten), "wahl" (eine Karte aus der Hand) und "spielen" (Ziele auf der Karte anklicken)."""
import math
import random

import einstellungen
import ereignisse
import musik
import speicher
import toene
import wege
from Bildermusicsounds import *
from cards import *
from gameelements import *
from oekoansicht import panel, passend
from skilltreeclass import umbrechen
from widgets import ButtonGame

TIERKARTEN = ("Landtier", "Wassertier", "Flieger")
HERDENKARTEN = ("Mutiere", "Evolution", "Genfluss")
KATEGORIEFARBEN = {MUTATIONEN: (178, 126, 214), UMWELT: (232, 164, 84), FLIEGER: (128, 186, 232),
                   LANDTIERE: (124, 186, 96), WASSERTIERE: (74, 150, 206)}


ROLLENFARBEN = {"Pflanzenfresser": (92, 158, 74), "Jäger": (204, 92, 66), "Spitzenräuber": (150, 60, 90),
                "Aufräumer": (120, 100, 140), "Ingenieur": (80, 130, 170)}


# Todesursache -> kurzer Text im Rundenbericht (bei Raeubern steht die Art selbst als Grund)
TODESGRUENDE = {"verhungert": "Hunger", "ertrunken": "ertrunken", "gestrandet": "gestrandet", "zu eng": "zu eng", "Seuche": "Seuche", "Kampf": "im Kampf", "Umsiedlung": "umgesiedelt"}


def todesgrund(grund):
    """Ganzer Satzteil fuer Meldungen, zum Beispiel "gefressen von Fuchs"."""
    if grund is None:
        return ""
    return {"verhungert": "sie sind verhungert", "ertrunken": "sie sind ertrunken", "gestrandet": "sie sind gestrandet", "zu eng": "ihr Revier war zu eng",
            "Seuche": "eine Seuche", "Hitze": "zu heiß", "Kälte": "zu kalt", "Gift": "vergiftete Beute", "Meteor": "ein Meteor",
            "Granate": "eine Granate", "Kampf": "im Kampf verloren", "Vulkan": "der Vulkan", "Umsiedlung": "umgesiedelt"}.get(grund, "gefressen (%s)" % grund)


class ZugMixin:
    STEINREIHENFOLGE = [LANDTIERE, WASSERTIERE, FLIEGER, MUTATIONEN, UMWELT]

    # ---------------------------------------------------------------- Ablauf
    def neuerZug(self):
        toene.spielen("zug")
        self.zumMenue = False
        if self.singleplayer:
            speicher.sichern(self)
        self.skilltreePoints += SKILLPUNKTEPROZUG
        self.wahlMerker = {}         # Herde -> gezogene Mutationen, damit erneutes Anklicken nichts Neues auslost
        self.stonetype = len(ZUGBUTTONS) * [0]
        self.steineOnTable = STEINEANZAHL
        self.kartenGespielt = 0
        self.kartenGenutzt = 0       # so oft wurde die aktive Karte schon angewendet
        self.objectOnMouse = None
        self.messages = []
        self.karten = []
        self.aktiveKarte = None
        self.phase = "steine"
        self.steinfelder = self.steinFelder()
        self.inskilltree = False
        self.ansicht = None
        self.mutationWahl = None
        self.eingriff = None
        self.letzteHerde = self.letzteKarte = None  # fuer "Rueckgaengig"
        self.beendenBis = 0          # so lange gilt der zweite Klick auf "Zug beenden" als Bestaetigung
        self.auswahlId = None
        self.zugpause = True
        if self.singleplayer:
            self.berichtErstellen()
        self.verschieben = False
        self.auswahlErlaubt = False
        self.entscheidungStart()
        if self.singleplayer:
            musik.stimmung(self.game.jahreszeitIndex())
            if not self.sichtbar("steine"):  # gefuehrte Partie: am Anfang gibt es einfach drei passende Karten
                self.karten = self.fuehrungsHand()
                self.kartenAnordnen(self.karten)
                self.kartenStart = pygame.time.get_ticks()
                self.phase = "wahl"
        while self.zugpause:
            self.uhr.tick(BILDRATE)
            if not self.singleplayer:
                incMsg = self.theNetwork.send(self.msg)
                self.msg = [True]
                self.interpretServerMsg(incMsg)
            else:
                self.gameInfo = self.game.livingThings
            self.zugZeichnen()
            if not self.inskilltree:
                self.pfeiltasten(BARBREITE)
            self.dauerZoom()
            for event in pygame.event.get():
                self.zugEreignis(event)
            pygame.display.flip()
        self.tiere = []  # nicht gesetzte Tiere verfallen mit dem Zug

    def zugZeichnen(self):
        self.karteZeichnen()
        if self.singleplayer and self.phase == "spielen" and self.aktiveKarte.type in TIERKARTEN and self.tiere:
            self.eignungZeichnen(self.tiere[0])
        self.gesTiere = 0
        self.herdenZeichnen(BARBREITE)
        if self.singleplayer:
            self.himmelZeichnen(BARBREITE)
        self.objectOnMouse = self.herdeBei(self.mauspos) if self.mauspos[0] < BARBREITE else None
        karte = self.aktiveKarte
        if self.phase == "spielen" and self.mutationWahl is None:
            self.zieleMarkieren(karte)
        if self.phase != "wahl":
            self.effekteZeichnen()
        if self.phase == "spielen":
            self.herdenInfoZeichnen()
            self.umgebungsAnzeige(self.tiere[0] if karte.type in TIERKARTEN and self.tiere else None)
            self.zoomKnoepfeZeichnen()
        if self.phase in ("spielen", "fertig"):
            self.minikarteZeichnen()
        if self.singleplayer:
            self.saisonAnzeige(BARBREITE)
            self.tickerZeichnen(BARBREITE)
        if self.zeigeStats and self.phase == "spielen":
            self.statistikZeichnen()
        if self.phase == "steine":
            self.steinPanelZeichnen()
            self.hinweisLeiste("Lege %i Steine auf die Kategorien (Rechtsklick: alle auf eine)" % self.steineOnTable)
        elif self.phase == "entscheidung":
            self.entscheidungZeichnen()
            self.hinweisLeiste("Entscheide dich, dann beginnt dein Zug")
        elif self.phase == "fertig":
            self.hinweisLeiste("Alle Karten gespielt: Beende den Zug mit der Eingabetaste oder dem Knopf rechts unten")
        elif self.phase == "wahl":
            self.handZeichnen()
            self.effekteZeichnen()  # Hinweise auf der Hand muessen vor den Karten stehen
            self.hinweisLeiste("Wähle eine Karte (%i von %i gespielt) – oder „Zug beenden“"
                               % (self.kartenGespielt, ANZAHLKARTENSPIELEN))
        else:
            self.kartenHinweis(karte)
        if self.mutationWahl is not None:
            self.mutationWahlZeichnen()
        self.ansichtZeichnen()
        if self.inskilltree:
            self.testsktr.zeichnen(self.screen, self.freigeschaltet, self.skilltreePoints, self.mauspos, self.herdenMitMutation())
        self.leisteZeichnen(imZug=True)
        if self.singleplayer and self.ansicht is None and (not self.inskilltree or self.gefuehrt()):
            self.lehrerZeichnen()
        endTurnButton, nextCardButton = self.zugKnoepfe()
        if self.phase == "spielen":
            self.knopf(nextCardButton, "Karte zurück" if self.kartenGenutzt == 0 else "Karte fertig")
        self.knopf(endTurnButton, "Wirklich beenden?" if pygame.time.get_ticks() < self.beendenBis else "Zug beenden")
        if self.rueckgaengigMoeglich():
            self.knopf(self.zurueckKnopf(), "Rückgängig" if HOEHE < 800 else "Rückgängig (Z)")
        if self.singleplayer:
            self.pfeilZeichnen()

    def zugEreignis(self, event):
        self.standardHandling(event)
        endTurnButton, nextCardButton = self.zugKnoepfe()
        links = event.type == pygame.MOUSEBUTTONDOWN and event.button == pygame.BUTTON_LEFT
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                if self.mutationWahl is not None:
                    self.mutationWahl = None
                elif self.ansicht is not None or self.inskilltree:
                    self.ansicht, self.inskilltree = None, False
                elif self.auswahlId is not None:
                    self.auswahlId = None
                elif self.pauseMenu() == "menue":
                    self.zumMenue = True
                    self.zugpause = False
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.zugBeenden()
            elif event.key in (pygame.K_z, pygame.K_BACKSPACE):
                self.rueckgaengig()
            self.gemeinsameTaste(event)
        elif event.type == pygame.KEYUP:
            self.gemeinsameTaste(event)
        elif event.type in (pygame.MOUSEWHEEL, pygame.MULTIGESTURE):
            if not self.inskilltree and self.mutationWahl is None and self.ansicht is None:
                self.zoomRad(event, BARBREITE)
        elif event.type == pygame.MOUSEMOTION:
            self.verschiebenBewegung()
        elif event.type == pygame.MOUSEBUTTONUP and event.button == pygame.BUTTON_LEFT:
            self.verschieben = False
            if self.auswahlErlaubt and self.istKlick(event) and event.pos[0] < BARBREITE:
                if self.brauchtZiel(self.aktiveKarte):
                    self.karteAnwenden(self.aktiveKarte, event.pos)  # Linksklick geht genauso wie Rechtsklick
                else:
                    self.auswaehlen(self.herdeBei(event.pos))
            self.auswahlErlaubt = False
        elif links and endTurnButton.collidepoint(event.pos):
            self.zugBeenden()
        elif links and self.phase == "spielen" and nextCardButton.collidepoint(event.pos):
            toene.spielen("klick")
            if self.kartenGenutzt == 0:
                self.karteZurueck()
            else:
                self.nextcard()
        elif links and self.rueckgaengigMoeglich() and self.zurueckKnopf().collidepoint(event.pos):
            self.rueckgaengig()
        elif links and self.leisteKlick(event.pos):
            pass
        elif event.type != pygame.MOUSEBUTTONDOWN:
            return
        elif self.inskilltree:
            self.skilltreeKlick(event.pos)
        elif links and self.ansichtKlick(event.pos):
            pass
        elif self.mutationWahl is not None:
            if links and self.mutationWahlKlick(event.pos):
                self.zielErledigt()
            elif event.button == pygame.BUTTON_RIGHT:
                self.mutationWahl = None
        elif links and self.phase in ("spielen", "fertig") and self.minikarteKlick(event.pos):
            pass
        elif self.phase == "entscheidung":
            if links:
                self.entscheidungKlick(event.pos)
        elif self.phase == "steine":
            if event.button in (pygame.BUTTON_LEFT, pygame.BUTTON_RIGHT):
                self.steinLegen(event.pos, alle=event.button == pygame.BUTTON_RIGHT)
        elif self.phase == "wahl":
            if links:
                self.karteWaehlen(event.pos)
        elif links and self.zoomKnopfKlick(event.pos, BARBREITE):
            pass
        elif links:
            self.auswahlErlaubt = True
            self.verschiebenStart()
        elif self.phase == "spielen" and event.button == pygame.BUTTON_RIGHT and event.pos[0] < BARBREITE:
            self.karteAnwenden(self.aktiveKarte, event.pos)

    # ---------------------------------------------------------------- Phase 1: Steine
    def steinLegen(self, pos, alle):
        for kat, feld in enumerate(self.steinfelder):
            if feld.collidepoint(pos) and self.steineOnTable > 0:
                anzahl = self.steineOnTable if alle else 1
                self.steineOnTable -= anzahl
                self.stonetype[kat] += anzahl
                toene.spielen("klick")
                if self.steineOnTable == 0:
                    self.karten = self.handZiehen()
                    self.kartenAnordnen(self.karten)
                    self.kartenStart = pygame.time.get_ticks()
                    self.phase = "wahl"
                return

    def handZiehen(self):
        """Zieht Handkarten. Wer noch keine Tiere hat, bekommt mindestens zwei Tierkarten, sonst waere der Zug verloren."""
        if self.singleplayer:
            return self.ausgelost("hand", self.handMischen)
        return handkarten(self.stonetype)

    def ausgelost(self, was, funktion, *args):
        """Ruft funktion so auf, dass sie in derselben Runde immer dasselbe auslost: neu laden bringt keine neue Hand."""
        zustand = random.getstate()
        random.seed("%i %i %s" % (self.partieSaat, self.game.runde(), was))
        ergebnis = funktion(*args)
        random.setstate(zustand)
        return ergebnis

    def handMischen(self):
        karten = handkarten(self.stonetype)
        wuensche = self.wunschkarten()
        for arten in wuensche:
            if not any(getattr(k, "art", None) in arten for k in karten):
                moeglich = [k for kat in KARTEN_VORHANDEN.values() for k in kat if getattr(k, "art", None) in arten]
                stelle = next(i for i, k in enumerate(karten) if not any(getattr(k, "art", None) in w for w in wuensche))
                karten[stelle] = random.choice(moeglich)()
        if self.gefuehrt() and self.freigeschaltet and not any(k.type == "Mutiere" for k in karten):
            karten[-1] = Mutate()  # gerade erst freigeschaltet: die Karte dazu soll nicht auf sich warten lassen
        if not any(t.player == 0 for t in self.game.livingThings):
            tierkarten = [k for k in karten if k.type in TIERKARTEN]
            for n in range(2 - len(tierkarten)):
                andere = next(i for i, k in enumerate(karten) if k.type not in TIERKARTEN)
                karten[andere] = random.choice(KARTEN_VORHANDEN[LANDTIERE])()
        return karten

    def wunschkarten(self):
        """In der gefuehrten Partie kommt sicher, worum die Anleitung bittet: erst Pflanzenfresser, dann Jaeger dazu."""
        if not self.gefuehrt():
            return []
        eigene = {t.desc for t in self.game.livingThings if t.player == 0}
        grasfresser = [a for a in eigene if ARTSTATS[a]["HerbiV"]]
        if not grasfresser:
            return [("Kaninchen", "Maus"), ("Schnecke",)]
        if not self.game.oekosystem(0)["ketten"]:
            return [[j for j in ("Fuchs", "Falke", "Singvogel", "Wolf") if set(ARTSTATS[j]["Targets"]) & set(grasfresser)] or ["Bär"]]
        return []

    def steinPanel(self):
        breite = min(BARBREITE - 80, 1100)
        hoehe = min(330, HOEHE - 260 if HOEHE >= 760 else HOEHE - 400)
        flaeche = pygame.Rect(0, 0, max(breite, 560), hoehe)
        bericht = self.berichtHoehe()
        flaeche.midtop = (BARBREITE // 2, max(70, (HOEHE - 90 - hoehe - bericht) // 2 + 20))
        return flaeche

    def berichtHoehe(self):
        return 0 if not self.singleplayer else 214 if HOEHE >= 760 else 188

    def steinFelder(self):
        """Ein Feld pro Kategorie (Index wie in ZUGBUTTONS), nebeneinander im Panel."""
        flaeche = self.steinPanel()
        abstand = 14
        w = (flaeche.width - 40 - abstand * 4) // 5
        felder = [None] * 5
        for pos, kat in enumerate(self.STEINREIHENFOLGE):
            felder[kat] = pygame.Rect(flaeche.left + 20 + pos * (w + abstand), flaeche.top + 72, w, flaeche.height - 142)
        return felder

    def steinPanelZeichnen(self):
        self.abdunkeln(90)
        flaeche = self.steinPanel()
        panel(self.screen, flaeche, fuellung=HOLZHELL, radius=26, dicke=4)
        titelFont = passend("Welche Karten möchtest du?", flaeche.width - 40, FONT1, FONT2B)
        titel = titelFont.render("Welche Karten möchtest du?", 1, TINTE)
        self.screen.blit(titel, titel.get_rect(midtop=(flaeche.centerx, flaeche.top + 14)))
        breiteste = max(ZUGBUTTONS, key=lambda n: FONT2B.size(n)[0])
        namenFont = passend(breiteste, self.steinfelder[0].width - 10, FONT2B, FONT3B, FONT4)
        gewichte = [STONEGEWICHTUNG * n + 1 for n in self.stonetype]
        stein = 26
        for kat, feld in enumerate(self.steinfelder):
            hover = feld.collidepoint(self.mauspos) and self.ansicht is None
            pygame.draw.rect(self.screen, (252, 246, 232) if not hover else (255, 252, 240), feld, border_radius=18)
            pygame.draw.rect(self.screen, TINTE if not hover else (200, 140, 50), feld, 3, border_radius=18)
            kreis = min(feld.width - 24, feld.height - 88, 96)
            mitte = (feld.centerx, feld.top + 10 + kreis // 2)
            self.kategorieBild(kat, mitte, kreis // 2, hover)
            t = namenFont.render(ZUGBUTTONS[kat], 1, TINTE)
            self.screen.blit(t, t.get_rect(midtop=(feld.centerx, feld.top + 12 + kreis)))
            t = FONT4.render("etwa %s Karten" % ("%.1f" % (HANDKARTEN * gewichte[kat] / sum(gewichte))).replace(".", ","), 1,
                             (130, 112, 96))
            self.screen.blit(t, t.get_rect(midtop=(feld.centerx, feld.top + 12 + kreis + namenFont.get_linesize())))
            n = self.stonetype[kat]  # gelegte Steine
            for j in range(n):
                x = feld.centerx - (n * (stein - 6)) // 2 + j * (stein - 6)
                self.screen.blit(pygame.transform.smoothscale(greystone, (stein, stein)), (x, feld.bottom - stein - 8))
        # noch zu legende Steine
        y = flaeche.bottom - 54
        t = FONT2B.render("Steine übrig:", 1, TINTE)
        start = flaeche.centerx - (t.get_width() + self.steineOnTable * 40) // 2
        self.screen.blit(t, (start, y + 6))
        for j in range(self.steineOnTable):
            self.screen.blit(pygame.transform.smoothscale(greystone, (36, 36)), (start + t.get_width() + 12 + 40 * j, y))
        if self.berichtHoehe():
            self.berichtZeichnen(pygame.Rect(flaeche.left, flaeche.bottom + 20, flaeche.width, self.berichtHoehe() - 20))

    def kategorieBild(self, kat, mitte, r, hover):
        """Rundes Symbol: Tiere der Kategorie, DNA-Strang fuer Mutationen, Sonne und Wolke fuer Umwelt."""
        farbe = KATEGORIEFARBEN[kat]
        pygame.draw.circle(self.screen, tuple(int(c * 0.72) for c in farbe), (mitte[0], mitte[1] + 3), r)
        pygame.draw.circle(self.screen, farbe, mitte, r)
        pygame.draw.circle(self.screen, tuple(int(c + (255 - c) * 0.45) for c in farbe), (mitte[0], mitte[1] - r // 8), int(r * 0.82))
        pygame.draw.circle(self.screen, TINTE, mitte, r, 3)
        t = pygame.time.get_ticks() / 1000
        x, y = mitte
        gruppen = {LANDTIERE: (("Fuchs", -0.28, 0.0, 1.0), ("Kaninchen", 0.36, 0.22, 0.72)),
                   WASSERTIERE: (("Hai", 0, -0.2, 1.2), ("Doktorfisch", 0.05, 0.36, 0.7)),
                   FLIEGER: (("Falke", -0.16, -0.05, 1.15), ("Biene", 0.46, 0.3, 0.55))}
        if kat in gruppen:
            for art, dx, dy, g in gruppen[kat]:
                bild = self.tierbilder.holen(art, True, None, r * g, False)
                wippen = 3 * math.sin(t * 5 + dx * 9) if hover else 0
                self.screen.blit(bild, bild.get_rect(center=(x + dx * r, y + dy * r + wippen)))
        elif kat == MUTATIONEN:
            punkte = [[], []]
            for k in range(13):
                f = k / 12 * 2 - 1
                for s in (0, 1):
                    a = f * 3.6 + s * math.pi + (t * 2 if hover else 0)
                    punkte[s].append((x + 0.3 * r * math.sin(a), y + f * r * 0.66))
            for a, b in list(zip(*punkte))[::2]:
                pygame.draw.line(self.screen, (250, 236, 210), a, b, 3)
            for s, f in ((0, (120, 66, 170)), (1, (240, 150, 60))):
                pygame.draw.lines(self.screen, f, False, punkte[s], max(3, r // 9))
        else:
            sx, sy = x - r * 0.2, y - r * 0.2
            for k in range(10):
                a = k * math.pi / 5 + (t if hover else 0)
                pygame.draw.line(self.screen, (246, 176, 40), (sx, sy), (sx + r * 0.56 * math.cos(a), sy + r * 0.56 * math.sin(a)), 4)
            pygame.draw.circle(self.screen, (255, 210, 70), (int(sx), int(sy)), int(r * 0.34))
            for dx, dy, g in ((0.02, 0.32, 0.2), (0.28, 0.2, 0.27), (0.52, 0.34, 0.19)):
                pygame.draw.circle(self.screen, (250, 252, 255), (int(x + dx * r), int(y + dy * r)), int(g * r))
            pygame.draw.rect(self.screen, (250, 252, 255), (x + 0.02 * r, y + 0.3 * r, 0.52 * r, 0.23 * r), border_radius=6)
            for dx in (0.1, 0.3, 0.5):
                pygame.draw.line(self.screen, (70, 130, 210), (x + dx * r, y + 0.6 * r), (x + dx * r - 3, y + 0.76 * r), 3)

    # ---------------------------------------------------------------- Rundenbericht
    def zugMerken(self):
        """Bestand am Ende des Zuges (mit den gerade gesetzten Tieren): Vergleichsstand fuer den naechsten Rundenbericht."""
        self.zugBestand = self.eigenerBestand()
        self.zugTode = {art: g.copy() for (spieler, art), g in self.game.tode.items() if spieler == 0}

    def eigenerBestand(self):
        jetzt = {}
        for t in self.game.livingThings:
            if t.alive and t.player == 0:
                jetzt[t.desc] = jetzt.get(t.desc, 0) + t.popGroesse
        return jetzt

    def berichtErstellen(self):
        """Was seit dem letzten Zug passiert ist: eigene Bestaende (vorher, jetzt), sortiert nach Veraenderung."""
        jetzt, vorher = self.eigenerBestand(), self.zugBestand
        self.bericht = None
        if vorher is not None:
            arten = sorted(set(vorher) | set(jetzt), key=lambda a: -abs(math.log((jetzt.get(a, 0) + 2) / (vorher.get(a, 0) + 2))))
            self.bericht = [(a, vorher.get(a, 0), jetzt.get(a, 0), self.hauptgrund(a)) for a in arten]

    def hauptgrund(self, art):
        """Woran die meisten eigenen Tiere dieser Art seit dem letzten Zug gestorben sind."""
        tode = self.game.tode.get((0, art), {})
        alt = (self.zugTode or {}).get(art, {})
        neu = {g: n - alt.get(g, 0) for g, n in tode.items() if n > alt.get(g, 0)}
        return max(neu, key=neu.get) if neu else None

    def berichtZeichnen(self, rect):
        """Unter den Steinen: links dein Oekosystem mit Tipp, rechts die Gegner (oder die Herausforderung)."""
        rechtsInhalt = self.bots or self.herausforderung
        halb = (rect.width - 16) // 2
        links = pygame.Rect(rect.left, rect.top, halb if rechtsInhalt else rect.width, rect.height)
        panel(self.screen, links, radius=18)
        x, y = links.left + 16, links.top + 10
        breite = links.width - 32
        self.screen.blit(FONT3B.render("Seit deinem letzten Zug" if self.bericht else "Dein Ökosystem", 1, TINTE), (x, y))
        y += 28
        if self.bericht:
            spalte = breite // 2
            knapp = HOEHE < 760 and ereignisse.vorhersage(self.game) is not None  # Platz fuer die Vorhersage lassen
            zeigen = self.bericht[:4 if knapp else 6]
            for n, (art, vorher, jetzt, grund) in enumerate(zeigen):
                zx, zy = x + (n % 2) * spalte, y + (n // 2) * 28
                bild = self.tierbilder.holen(art, False, None, 26, False)
                self.screen.blit(bild, bild.get_rect(center=(zx + 14, zy + 12)))
                farbe = (70, 150, 70) if jetzt > vorher else (196, 80, 56) if jetzt < vorher else (130, 112, 96)
                text = FONT3.render("%s %i" % (art, vorher) if jetzt != vorher else art, 1, TINTE)
                self.screen.blit(text, (zx + 34, zy))
                px = zx + 34 + text.get_width() + 8
                if jetzt != vorher:
                    r = 1 if jetzt > vorher else -1
                    pygame.draw.polygon(self.screen, farbe, [(px, zy + 13 + 5 * r), (px + 12, zy + 13 + 5 * r), (px + 6, zy + 13 - 6 * r)])
                wert = FONT3B.render("%i" % jetzt if jetzt else "weg", 1, farbe)
                self.screen.blit(wert, (px + (18 if jetzt != vorher else 0), zy))
                if jetzt < 0.8 * vorher and grund:  # Einbruch: gleich dazusagen, warum
                    frei = x + (n % 2 + 1) * spalte - (px + 26 + wert.get_width())
                    kurz = TODESGRUENDE.get(grund, grund)
                    if FONT4.size(kurz)[0] <= frei:
                        self.screen.blit(FONT4.render(kurz, 1, (150, 90, 70)), (px + 24 + wert.get_width(), zy + 3))
            y += 28 * min(3, (len(zeigen) + 1) // 2) + 4
        naechstes = ereignisse.vorhersage(self.game)
        if naechstes is not None:  # wichtiger als der allgemeine Tipp
            name, in_runden = naechstes
            text, _, farbe, _ = ereignisse.EREIGNISSE[name]
            kopf = FONT3B.render("Vorhersage für %s: %s" % ("diese Runde" if in_runden == 0 else "die nächste Runde", name), 1, TINTE)
            schild = kopf.get_rect(topleft=(x + 10, y + 2)).inflate(20, 4)
            pygame.draw.rect(self.screen, farbe, schild, border_radius=10)
            self.screen.blit(kopf, kopf.get_rect(center=schild.center))
            self.textEinpassen(text, x, y + 28, breite, links.bottom - 4)
        else:
            self.tippZeichnen(x, y, breite, links.bottom)
        if not rechtsInhalt:
            return
        rechts = pygame.Rect(links.right + 16, rect.top, halb, rect.height)
        panel(self.screen, rechts, radius=18)
        if self.bots:
            self.gegnerBericht(rechts)
        else:
            self.zieleZeichnen(rechts.inflate(-32, -20))

    def tippZeichnen(self, x, y, breite, unten):
        pygame.draw.circle(self.screen, (246, 196, 70), (x + 10, y + 13), 9)  # Gluehbirne
        pygame.draw.rect(self.screen, (120, 104, 90), (x + 6, y + 21, 8, 5), border_radius=2)
        self.textEinpassen(self.oekoTipp(), x + 28, y, breite - 30, unten - 4)

    def textEinpassen(self, text, x, y, breite, unten):
        """Bricht den Text um, in der kleineren Schrift, wenn er sonst nicht ganz hineinpasst."""
        for font, h in ((FONT3, 22), (FONT4, 18), (FONT4, 16)):
            zeilen = umbrechen(text, font, breite)
            if y + h * len(zeilen) <= unten:
                break
        for n, zeile in enumerate(zeilen):
            if y + h * n + 14 <= unten:
                self.screen.blit(font.render(zeile, 1, (90, 74, 62)), (x, y + h * n))

    def gegnerBericht(self, rect):
        erster = not self.botLog
        self.screen.blit(FONT3B.render("Deine Gegner" if erster else "Letzte Züge der Gegner", 1, TINTE), (rect.left + 16, rect.top + 10))
        zh = (rect.height - 44) // max(2, len(self.bots))
        for n, bot in enumerate(self.bots):
            y = rect.top + 38 + zh * n
            mitte = (rect.left + 38, y + zh // 2 - 2)
            self.portraet(bot, mitte, min(22, zh // 2 - 2))
            text = ("„%s“" % bot.charakter["spruch"]) if erster else ", ".join(self.botLog[n][1]) or "hat keine Karte gespielt"
            zeilen = umbrechen(text, FONT4, rect.width - 88)
            maximal = max(1, (zh - 20) // 17)
            if len(zeilen) > maximal:
                zeilen = zeilen[:maximal - 1] + [zeilen[maximal - 1] + " …"]
            self.screen.blit(FONT3B.render(bot.name, 1, FARBENSPIELER[bot.player]), (rect.left + 70, y - 2))
            for k, zeile in enumerate(zeilen):
                self.screen.blit(FONT4.render(zeile, 1, (100, 84, 72)), (rect.left + 70, y + 19 + 17 * k))

    def portraet(self, bot, mitte, r):
        pygame.draw.circle(self.screen, (255, 252, 244), mitte, r)
        bild = self.tierbilder.holen(bot.charakter.get("tier", "Maus"), False, None, r * 1.45, False)
        self.screen.blit(bild, bild.get_rect(center=mitte))
        pygame.draw.circle(self.screen, FARBENSPIELER[bot.player], mitte, r, 3)

    # ---------------------------------------------------------------- Phase 2: Karte waehlen
    def kartenAnordnen(self, karten):
        """Karten in 2 Reihen mittig, so gross wie der Bildschirm erlaubt."""
        oben = 190 if self.gefuehrt() or "wahl" not in einstellungen.werte["gesehen"] else 120  # Platz fuer die Hinweise
        bereich = pygame.Rect(30, oben, BARBREITE - 60, HOEHE - 110 - oben)
        spalten = 3
        reihen = (len(karten) + spalten - 1) // spalten
        abstand = 24
        skala = min(1.0, (bereich.height - abstand * (reihen - 1)) / (reihen * 300),
                    (bereich.width - abstand * (spalten - 1)) / (spalten * 200))
        w, h = int(200 * skala), int(300 * skala)
        gesamtB = spalten * w + (spalten - 1) * abstand
        gesamtH = reihen * h + (reihen - 1) * abstand
        x0 = bereich.centerx - gesamtB // 2
        if x0 + gesamtB + 380 > BARBREITE:  # rechts Platz lassen, damit die Erklaerung keine Karte verdeckt
            x0 = max(20, BARBREITE - 380 - gesamtB)
        y0 = bereich.centery - gesamtH // 2
        for i, karte in enumerate(karten):
            karte.rect = pygame.Rect(x0 + (i % spalten) * (w + abstand), y0 + (i // spalten) * (h + abstand), w, h)
            karte.bild = pygame.transform.smoothscale(karte.image, (w, h))

    def handZeichnen(self):
        self.abdunkeln(110)
        titel = FONT1.render("Wähle eine Karte", 1, (250, 240, 215))
        oben = min((k.rect.top for k in self.karten), default=HOEHE // 2)
        self.screen.blit(titel, titel.get_rect(midbottom=(BARBREITE // 2, oben - 8)))
        vergangen = pygame.time.get_ticks() - self.kartenStart
        hover = None
        for n, karte in enumerate(self.karten):
            rect = karte.rect
            f = min(1, max(0, (vergangen - 70 * n) / 260))  # Karten fliegen nacheinander herein
            if f < 1:
                rect = rect.move(0, int((1 - f) ** 2 * HOEHE))
            elif karte.rect.union(karte.rect.move(0, -12)).collidepoint(self.mauspos) and self.ansicht is None:
                rect = rect.move(0, -12)
                hover = karte
            pygame.draw.rect(self.screen, (24, 34, 28), rect.move(4, 7), border_radius=16)
            self.screen.blit(karte.bild, rect)
            if isinstance(karte, SpawnTier):
                self.kartenZahlen(karte, rect)
        if hover is not None:
            hand = self.karten[0].rect.unionall([k.rect for k in self.karten])
            daneben = pygame.Rect(hand.left, hover.rect.top, hand.width, hover.rect.height)
            if isinstance(hover, SpawnTier):
                self.tierSteckbrief(hover.art, daneben, hover.anz)
            else:
                self.textFenster([(FONT2B, hover.desc, TINTE), (FONT3, hover.text, (90, 74, 62))], daneben)

    def kartenZahlen(self, karte, rect):
        """Rolle und Punkte direkt auf der Tierkarte, dazu wie viele Tiere dieser Art man schon hat."""
        stats = TIERE[karte.art].basestats
        schmal = rect.width < 150
        rolle = passend(stats["Rolle"], rect.width - 50, FONT3B, FONT4).render(stats["Rolle"], 1, (255, 255, 255))
        schild = rolle.get_rect().inflate(18, 4)
        schild.midtop = (rect.centerx, rect.top + 6)
        pygame.draw.rect(self.screen, ROLLENFARBEN[stats["Rolle"]], schild, border_radius=11)
        self.screen.blit(rolle, rolle.get_rect(center=schild.center))
        n = int(self.eigenerBestand().get(karte.art, 0)) if self.singleplayer else 0
        plus = wege.faktor(self.game.wege.get(0), stats) if self.singleplayer else 1
        text = "%i P%s" % (round(POINTS[karte.art] * plus), "" if schmal and n else " pro Tier") + (" · du: %i" % n if n else "")
        bild = passend(text, rect.width - 40, FONT3B, FONT4).render(text, 1, (170, 90, 20) if plus > 1 else TINTE)
        schild = bild.get_rect().inflate(14, 2)
        schild.width = max(schild.width, int(rect.width * 0.66))
        schild.center = (rect.centerx, rect.top + int(rect.height * 0.915))  # statt der Gattung, die schon die Kartenfarbe zeigt
        pygame.draw.rect(self.screen, (255, 236, 170), schild, border_radius=10)
        self.screen.blit(bild, bild.get_rect(center=schild.center))

    def karteWaehlen(self, pos):
        for karte in self.karten:
            if not karte.rect.union(karte.rect.move(0, -12)).collidepoint(pos):
                continue
            if isinstance(karte, (Heatwave, Coolwave)) and self.singleplayer and not self.game.welleMoeglich():
                self.hinweis(self.getMapPos(pos), "Diese Runde gab es schon eine Wetterwelle")
                return  # nur eine Hitze-/Kaeltewelle pro Runde: Karte bleibt auf der Hand
            if karte.type in HERDENKARTEN and self.singleplayer and not any(t.player == 0 for t in self.game.livingThings):
                self.hinweis(self.getMapPos(pos), "Dafür brauchst du zuerst eigene Tiere")
                return
            if karte.type == "Mutiere" and not self.freigeschaltet:
                self.hinweis(self.getMapPos(pos), "Schalte zuerst im Mutationsbaum etwas frei")
                return
            toene.spielen("klick")
            self.karten.remove(karte)
            self.kartenGespielt += 1
            self.kartenGenutzt = 0
            self.aktiveKarte = karte
            self.phase = "spielen"
            if karte.type in TIERKARTEN:
                self.tiere = []
                karte.spielen(self)
            elif karte.type == "Umwelt" and karte.targeting == "NONE":
                self.letzteHerde = None
                karte.spielen(self)
                self.nextcard()
            return

    def karteZurueck(self):
        """Noch nicht benutzte Karte wieder auf die Hand nehmen."""
        self.karten.append(self.aktiveKarte)
        self.kartenGespielt -= 1
        self.tiere = []
        self.mutationWahl = None
        self.aktiveKarte = None
        self.phase = "wahl"

    def zugBeenden(self):
        """Mit uebrigen Steinen oder Karten fragt der erste Klick nur nach, der zweite beendet den Zug."""
        jetzt = pygame.time.get_ticks()
        if self.phase == "entscheidung":
            toene.spielen("fehler")  # erst waehlen
        elif self.phase != "fertig" and jetzt >= self.beendenBis:
            self.beendenBis = jetzt + 4000
            toene.spielen("fehler")
        else:
            self.zugpause = False

    # ---------------------------------------------------------------- Rueckgaengig
    def rueckgaengigMoeglich(self):
        return self.singleplayer and self.letzteHerde is not None and self.mutationWahl is None and not self.inskilltree

    def zurueckKnopf(self):
        karte = self.zugKnoepfe()[1]
        if HOEHE < 800:
            return karte.move(karte.width + 6, 0)
        return karte.move(0, 0 if self.phase != "spielen" else -54)

    def rueckgaengig(self):
        """Nimmt die zuletzt gesetzte Herde zurueck; danach haengt das Tier wieder an der Maus."""
        if not self.rueckgaengigMoeglich():
            return
        herde, karte = self.letzteHerde, self.letzteKarte
        self.letzteHerde = None
        self.game.zuruecknehmen(herde)
        if self.aktiveKarte is not karte and self.phase == "spielen":  # schon die naechste Karte ausgespielt, aber unbenutzt
            self.karteZurueck()
        self.aktiveKarte = karte
        self.kartenGenutzt = karte.anz - len(self.tiere) - 1
        self.tiere.append(herde.desc)
        self.phase = "spielen"
        toene.spielen("klick")

    def nextcard(self):
        self.tiere = []
        self.mutationWahl = self.aktiveKarte = None
        self.effekte = [e for e in self.effekte if e.get("geklappt", True)]  # alte Hinweise nicht ueber der naechsten Hand
        if self.singleplayer and self.herausforderung:
            self.zielePruefen(zaehlen=False)
        if self.kartenGespielt >= ANZAHLKARTENSPIELEN or not self.karten:
            self.phase = "fertig"
        else:
            self.phase = "wahl"

    # ---------------------------------------------------------------- Phase 3: Karte ausspielen
    def brauchtZiel(self, karte):
        return karte is not None and (karte.type in TIERKARTEN + HERDENKARTEN or
                                      karte.type == "Umwelt" and karte.targeting == "TILE")

    def zielFeld(self, karte, mapPos):
        """Gebietskarten wirken rund um die Maus: Ziel ist die linke obere Ecke des Quadrats."""
        x, y = getTile(mapPos)
        return x - karte.groesse // 2, y - karte.groesse // 2

    def zieleMarkieren(self, karte):
        """Beim Zielen zeigen, welche Herde bzw. welches Gebiet getroffen wird."""
        if self.mauspos[0] >= BARBREITE:
            return
        t = pygame.time.get_ticks() / 1000
        z = self.zoomfaktor
        if karte.type in HERDENKARTEN:
            for obj in self.gameInfo:  # alle eigenen Herden pulsieren
                if self.getPlayer(obj) == self.eigeneSpielerNr():
                    r = int((20 + 2 * math.sin(t * 4)) * z ** 0.8)
                    pygame.draw.circle(self.screen, (255, 244, 190), self.getScreenPos(self.getPos(obj)), r, 2)
            if self.objectOnMouse is not None:
                eigen = self.getPlayer(self.objectOnMouse) == self.eigeneSpielerNr()
                pygame.draw.circle(self.screen, (255, 210, 80) if eigen else (210, 80, 60),
                                   self.getScreenPos(self.getPos(self.objectOnMouse)), int(26 * z ** 0.8), 4)
        elif karte.showAOE:
            feld = self.zielFeld(karte, self.getMapPos(self.mauspos))
            pos = self.getScreenPos(tileCoords(feld))
            seite = int(karte.groesse * 16 * z)
            boese = karte.desc in ("Granate", "Seuche", "Dürre")
            farbe = (230, 90, 60) if boese else (90, 200, 110)
            flaeche = pygame.Surface((seite, seite), pygame.SRCALPHA)
            pygame.draw.rect(flaeche, (*farbe, 60), flaeche.get_rect(), border_radius=10)
            pygame.draw.rect(flaeche, farbe, flaeche.get_rect(), 3, border_radius=10)
            self.screen.blit(flaeche, pos)
        elif karte.type in TIERKARTEN and self.tiere:  # das Tier haengt an der Maus
            art = self.tiere[0]
            ok = self.kannLeben(art, self.getMapPos(self.mauspos))
            bild = self.tierbilder.holen(art, False, None, self.spriteBreite(art, 1.3), False).copy()
            bild.set_alpha(220 if ok else 110)
            self.screen.blit(bild, bild.get_rect(center=self.mauspos))
            pygame.draw.circle(self.screen, (110, 210, 110) if ok else (220, 80, 60), self.mauspos, int(22 * z ** 0.8), 3)

    def zielErledigt(self):
        self.letzteHerde = None  # danach laesst sich das letzte Aussetzen nicht mehr zuruecknehmen
        self.kartenGenutzt += 1
        if self.kartenGenutzt >= self.aktiveKarte.targetNbr:
            self.nextcard()

    def karteAnwenden(self, karte, pos):
        """Fuehrt die aktive Karte an der Klickposition aus. Alles wird an der Position des Klicks
        berechnet (nicht an der vom letzten gezeichneten Bild), sonst gehen schnelle Klicks verloren."""
        self.mauspos = pos
        mapPos = self.getMapPos(pos)
        if karte.type in TIERKARTEN:
            art = self.tiere[0]
            if not self.kannLeben(art, mapPos):
                self.hinweis(mapPos, "%s: kann hier nicht leben" % art)
                return
            self.tiere.pop(0)
            self.kartenGenutzt += 1
            self.spawn(art, mapPos)
            self.letzteKarte = karte
            if not self.tiere:
                self.nextcard()
        elif karte.type == "Umwelt" and karte.targeting == "TILE":
            karte.spielen(self, [self.zielFeld(karte, mapPos)])
            self.zielErledigt()
        elif karte.type in HERDENKARTEN:
            herde = self.herdeBei(pos, nurEigene=True)
            if herde is None:
                self.hinweis(mapPos, "Keine eigene Herde hier")
            elif karte.type == "Evolution":
                self.evolution(self.getId(herde))
                self.zielErledigt()
            elif karte.type == "Genfluss":
                self.genfluss(self.getId(herde))
                self.zielErledigt()
            elif not self.singleplayer:  # im Multiplayer wuerfelt der Server die Mutation
                self.mutate(self.getId(herde))
                self.zielErledigt()
            elif not self.mutationWaehlenStart(herde):
                self.hinweis(mapPos, "Für diese Herde ist nichts Neues freigeschaltet")
            else:
                toene.spielen("klick")

    def kartenHinweis(self, karte):
        if karte.type in TIERKARTEN and self.tiere:
            text = "Klick auf die Insel: %s setzen (noch %i). Grün: hier geht es der Art gut" % (self.tiere[0], len(self.tiere))
        elif karte.type in HERDENKARTEN:
            text = "%s: klicke eine deiner Herden an (noch %i)" % (karte.desc, karte.targetNbr - self.kartenGenutzt)
        elif karte.type == "Umwelt" and karte.targeting == "TILE":
            text = "Klick auf das Ziel: %s" % karte.desc
        else:
            return
        self.hinweisLeiste(text)

    # ---------------------------------------------------------------- Knoepfe
    def zugKnoepfe(self):
        x = BARBREITE + (BREITE - BARBREITE - ButtonGame.BREITE) // 2
        karte = pygame.Rect(x, HOEHE - 118, ButtonGame.BREITE, 46)
        if HOEHE < 800 and self.rueckgaengigMoeglich():  # kleiner Bildschirm: teilt sich die Zeile mit "Rueckgaengig"
            karte.width = karte.width // 2 - 3
        return pygame.Rect(x, HOEHE - 64, ButtonGame.BREITE, 46), karte

    def knopf(self, rect, text):
        gehoben = rect.move(0, -2) if rect.collidepoint(self.mauspos) else rect
        self.screen.blit(pygame.transform.smoothscale(buttons1, rect.size), gehoben)
        bild = passend(text, rect.width - 20, FONT2B, FONT2, FONT3, FONT4).render(text, 1, TINTE)
        self.screen.blit(bild, bild.get_rect(center=gehoben.center))
