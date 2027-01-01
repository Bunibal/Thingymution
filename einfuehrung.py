"""Hilfe fuer den Anfang. Zwei Dinge:

1. "Erste Schritte" ist eine gefuehrte Partie, in der jede Runde genau eine Sache dazukommt. Was noch nicht dran ist, ist
   auch nicht zu sehen (siehe AB_RUNDE). Ein Kaninchen sagt in einem Satz, was zu tun ist, und ein Pfeil zeigt darauf.
2. In jeder anderen Partie erscheint zu jeder Sache einmal ein Hinweis, wenn sie zum ersten Mal vorkommt (HINWEISE).
   Welche schon gelesen sind, steht in den Einstellungen; im Optionsmenue lassen sie sich wieder einschalten."""
import math

import pygame

import einstellungen
import ereignisse
from gameconstants import *
from gameelements import ARTSTATS
from graphicalconstants import *
from helpfunctions import *
from oekoansicht import panel
from skilltreeclass import umbrechen
from skilltrees import ALLE_KNOTEN, freischaltbar, kosten, naechsteKnoten

# Gefuehrte Partie: ab welcher Runde (ab 0 gezaehlt) etwas zu sehen und zu benutzen ist
AB_RUNDE = {"netz": 1, "index": 1, "steine": 2, "baum": 3, "eingriffe": 4, "bestand": 5}
ZEIT_GELESEN = 9000  # so lange (ms) bleibt ein Hinweis stehen, waehrend die Zeit laeuft

BEUTE = ("Kaninchen", "Maus", "Schnecke")
JAEGER = ("Fuchs", "Falke", "Singvogel", "Wolf", "Bär")


class EinfuehrungMixin:
    def gefuehrt(self):
        return bool(self.herausforderung and self.herausforderung.get("anleitung"))

    def sichtbar(self, teil):
        """In der gefuehrten Partie kommt eins nach dem anderen dazu, sonst ist immer alles da."""
        return not self.gefuehrt() or self.game.runde() >= AB_RUNDE[teil]

    def einfuehrungStart(self):
        self.hinweisJetzt = None   # (Name, seit wann)
        self.lehrerZiel = None

    # ---------------------------------------------------------------- Gefuehrte Partie: Karten
    def fuehrungsHand(self):
        """In den ersten zwei Runden gibt es noch keine Steine, sondern drei passende Karten."""
        eigene = [a for a in self.eigenerBestand() if ARTSTATS[a]["HerbiV"]]
        if self.game.runde() == 0 or not eigene:
            arten = BEUTE
        else:
            passend = [j for j in JAEGER if set(ARTSTATS[j]["Targets"]) & set(eigene)] or ["Bär"]
            arten = (passend[0], "Biene", next((a for a in BEUTE + ("Käfer",) if a not in eigene), "Käfer"))
        return [self.kartenklasse(art)() for art in arten]

    @staticmethod
    def kartenklasse(art):
        from gameelements import KARTEN_VORHANDEN
        return next(k for kat in KARTEN_VORHANDEN.values() for k in kat if getattr(k, "art", None) == art)

    # ---------------------------------------------------------------- Was als Naechstes zu tun ist
    def groessteHerde(self, nurBeuteVon=None, fuerMutation=False):
        """Rechteck um die eigene groesste Herde (die nurBeuteVon frisst, die noch mutieren kann); darauf zeigt der Pfeil."""
        herden = [t for t in self.game.livingThings if t.alive and t.player == 0
                  and (nurBeuteVon is None or t.desc in ARTSTATS[nurBeuteVon]["Targets"])
                  and (not fuerMutation or naechsteKnoten(t.mutationen, self.freigeschaltet))
                  and t.id not in self.verborgen]  # in einer Gruppe steht dort nur die Anfuehrerin, der Klick ginge ins Leere
        if not herden:
            return None
        frei = pygame.Rect(60, 240, BARBREITE - 120, HOEHE - 370)  # nicht unter der Sprechblase
        orte = [(t, pygame.Rect(0, 0, 50, 50)) for t in herden]
        for t, rect in orte:
            rect.center = tuple(int(v) for v in self.getScreenPos(t.getPos()))
        orte = [(t, rect) for t, rect in orte if frei.contains(rect)]
        return max(orte, key=lambda o: (len(o[0].mutationen) if fuerMutation else 0, o[0].popGroesse))[1] if orte else None

    def karteFinden(self, *namen):
        return next((k.rect for n in namen for k in self.karten if getattr(k, "art", None) == n or k.type == n), None)

    def lehrer(self):
        """(Satz, Rechteck, auf das der Pfeil zeigt, oder None) fuer die gefuehrte Partie."""
        game, runde = self.game, self.game.runde()
        ketten = game.oekosystem(0)["ketten"]
        mutiert = max((len(t.mutationen) for t in game.livingThings if t.player == 0), default=0)
        if self.inskilltree:
            moeglich = [k for k in ALLE_KNOTEN if freischaltbar(k, self.freigeschaltet) and kosten(k) <= self.skilltreePoints]
            if len(self.freigeschaltet) < 2 and moeglich:
                return ("Klicke einen leuchtenden Knoten an, zum Beispiel diesen." if not self.freigeschaltet else
                        "Freigeschaltet! Du hast noch Punkte, nimm gleich noch einen."), self.testsktr.rects.get(moeglich[0])
            return "Freigeschaltet! Mit „Zurück“ geht es wieder auf die Insel.", self.baumKnopf
        if self.zugpause:
            return self.lehrerImZug(runde, ketten, mutiert)
        frueh = game.frames % (FPSGAME * SEKUNDENZUG) < FPSGAME * SEKUNDENZUG * 0.5
        if runde == 0:
            return ("Jetzt läuft die Zeit: Deine Tiere fressen, wachsen und vermehren sich." if frueh else
                    "Klicke eine Herde an, dann erfährst du mehr über sie."), self.groessteHerde()
        if runde == 1:
            if frueh:
                return "Neu: dein Ökosystem-Index. Je bunter deine Insel, desto mehr Punkte bekommst du.", self.indexRect()
            return "Neu: das Netz. Klicke hier, um zu sehen, wer wen frisst.", self.netzKnopf
        if runde == 4:
            erster = self.eingriffRects()
            return "Neu: Eingriffe. Locke deine Herden, lass es regnen oder verscheuche fremde Räuber.", erster["Locken"].unionall(list(erster.values()))
        if runde == 5 and frueh:
            return "Neu: Bestände. Hier siehst du, wie viele Tiere es im Lauf der Zeit gab.", self.bestandKnopf
        if game.jahreszeitIndex() == 3:
            return "Winter! Es wächst kaum Futter. Ein Regenguss hilft hungrigen Herden.", None
        if not ketten:
            return "Räuber brauchen Beute in ihrer Nähe, sonst verhungern sie.", None
        return "Alle 15 Sekunden gibt es Punkte. Mit der Leertaste hältst du die Zeit an.", None

    def lehrerImZug(self, runde, ketten, mutiert):
        game = self.game
        beenden = self.zugKnoepfe()[0]
        if self.phase == "steine":
            if runde == 2:
                if not ketten:
                    return "Neu: Du bestimmst, welche Karten kommen. Für einen Räuber lege deine 5 Steine auf Landtiere.", self.steinfelder[LANDTIERE]
                return "Neu: Du bestimmst, welche Karten kommen. Lege 5 Steine auf Tiere, die dir noch fehlen.", self.steinfelder[WASSERTIERE]
            if not self.freigeschaltet:
                return "Neu: der Mutationsbaum. Schalte hier eine Mutation frei.", self.baumKnopf
            if mutiert < 2:
                return "Lege Steine auf Mutationen, dann kommt die Karte „Mutiere“.", self.steinfelder[MUTATIONEN]
            if not ketten:
                return "Dir fehlt ein Räuber mit Beute. Lege Steine auf Landtiere oder Flieger.", self.steinfelder[LANDTIERE]
            return "Welche Art fehlt dir noch? Lege Steine darauf. Der Tipp unten hilft dir.", None
        if self.phase == "wahl":
            if runde == 0:
                return "Willkommen auf deiner Insel! Klicke eine Karte an, um dieses Tier auszusetzen.", self.karten[0].rect
            if runde == 1 and self.kartenGespielt == 0:
                return "Deine Tiere locken Jäger an: Spiele einen Räuber dazu, das ist die erste Nahrungskette.", self.karten[0].rect
            if self.freigeschaltet and mutiert < 2 and self.karteFinden("Mutiere"):
                return "Spiele „Mutiere“. Zwei Mutationen in einer Herde bringen den zweiten Stern.", self.karteFinden("Mutiere")
            noch = ANZAHLKARTENSPIELEN - self.kartenGespielt
            return "Noch %s. Wähle Tiere, die du noch nicht hast." % ("eine Karte" if noch == 1 else "%i Karten" % noch), None
        if self.phase == "fertig":
            return "Fertig! Beende den Zug, dann läuft die Zeit weiter.", beenden
        if self.mutationWahl is not None:
            return "Wähle eine Mutation. Sie vererbt sich in dieser Herde weiter.", None
        karte = self.aktiveKarte
        if karte.type in ("Mutiere", "Evolution", "Genfluss"):
            if karte.type == "Mutiere" and not any(naechsteKnoten(t.mutationen, self.freigeschaltet) for t in game.livingThings if t.player == 0):
                return "Alle Herden haben diese Mutationen schon. Lege die Karte weg.", self.zugKnoepfe()[1]
            return "Klicke eine deiner Herden an. Große Herden vererben am schnellsten.", self.groessteHerde(fuerMutation=karte.type == "Mutiere")
        art = getattr(karte, "art", None)
        if art and ARTSTATS[art]["Targets"] and not ARTSTATS[art]["HerbiV"]:
            return "Setze den Räuber neben seine Beute, sonst verhungert er.", self.groessteHerde(art)
        if art:
            return "Klicke auf eine grüne Stelle der Insel. Dort geht es dem Tier gut.", None
        return "Klicke auf die Stelle, an der „%s“ wirken soll." % karte.desc, None

    # ---------------------------------------------------------------- Hinweise in normalen Partien
    def hinweise(self):
        """[(Name, gerade passend?, Satz, Ziel des Pfeils)], das Wichtigste zuerst."""
        zug, phase, runde = self.zugpause, self.phase, self.game.runde()
        laeuft = not zug and (not self.online or self.netzLaeuft) and self.ansicht is None and not self.inskilltree
        karte = self.aktiveKarte if zug and phase == "spielen" and self.mutationWahl is None else None
        entscheidung = zug and phase == "entscheidung" and bool(self.bots)
        naechstes = ereignisse.vorhersage(self.game)
        return [
            ("auftrag", entscheidung and runde == 1, "Wähle eine Aufgabe für diese Partie. Erfüllst du sie in den späten Runden, gibt es Bonuspunkte.", None),
            ("weg", entscheidung and runde == 2, "Dein Weg macht einige Tiere bis zum Ende wertvoller. Nimm den, der zu deinen Herden passt.", None),
            ("steine", zug and phase == "steine" and runde == 0,
             "Ziel: nach %i Runden die meisten Punkte haben. Lege zuerst 5 Steine auf die Karten, die du möchtest." % self.spielRunden,
             self.steinfelder[LANDTIERE] if zug else None),
            ("baum", zug and phase == "steine" and runde >= 1 and self.skilltreePoints > 0 and not self.freigeschaltet and not self.inskilltree,
             "Du hast Mutationspunkte. Im Mutationsbaum schaltest du damit neue Fähigkeiten frei.", self.baumKnopf),
            ("wahl", zug and phase == "wahl" and runde == 0,
             "Spiele 3 Karten. Beginne mit Pflanzenfressern: Räuber verhungern ohne Beute.", None),
            ("mutiere", karte is not None and karte.type == "Mutiere", "Klicke eine deiner Herden an. Große Herden vererben die Mutation am schnellsten.",
             self.groessteHerde(fuerMutation=True) if karte is not None else None),
            ("setzen", karte is not None and bool(self.tiere), "Klicke auf eine grüne Stelle der Insel. Dort geht es dem Tier gut.", None),
            ("fertig", zug and phase == "fertig", "Beende den Zug, dann läuft die Zeit weiter.", self.zugKnoepfe()[0]),
            ("zeit", laeuft and runde == 0, "Jetzt läuft die Zeit. Alle 15 Sekunden bringt jedes Tier Punkte, am meisten auf einer bunten Insel.", None),
            ("notfall", laeuft and self.notfall is not None, "Eine Herde ist in Not. Klicke auf die Warnung und dann auf die Herde.", self.notfallRect),
            ("index", laeuft and runde == 1, "Der Ökosystem-Index vervielfacht deine Punkte: viele Arten, Räuber mit Beute, keine Art zu häufig.", self.indexRect()),
            ("netz", laeuft and runde == 2, "Im Netz siehst du, wer wen frisst und welche Rollen dir fehlen.", self.netzKnopf),
            ("ereignis", laeuft and runde >= 2 and naechstes is not None, "Oben steht, was der Insel bevorsteht. So kannst du dich vorbereiten.", None),
        ]

    def hinweisSuchen(self):
        """(Satz, Ziel) des ersten noch ungelesenen Hinweises, der jetzt passt. Gelesen ist er, wenn der Moment vorbei ist."""
        if self.sandbox or self.inskilltree:
            return None
        gesehen = einstellungen.werte["gesehen"]
        jetzt = pygame.time.get_ticks()
        alle = self.hinweise()
        if self.hinweisJetzt:
            name, seit = self.hinweisJetzt
            passt = next((h for h in alle if h[0] == name and h[1]), None)
            if passt and (self.zugpause or jetzt - seit < ZEIT_GELESEN):
                return passt[2:]
            self.hinweisJetzt = None
            if jetzt - seit > 1200 and name not in gesehen:
                gesehen.append(name)
                einstellungen.speichern()
        for name, passt, text, ziel in alle:
            if passt and name not in gesehen:
                self.hinweisJetzt = (name, jetzt)
                return text, ziel
        return None

    # ---------------------------------------------------------------- Zeichnen
    def indexRect(self):
        return getattr(self, "indexKasten", None)

    def lehrerZeichnen(self):
        """Sprechblase mit einem Satz und ein huepfender Pfeil auf das, worum es geht."""
        self.lehrerUnten = None
        if self.gameover:
            return
        was = self.lehrer() if self.gefuehrt() else self.hinweisSuchen()
        if was is None:
            return
        text, ziel = was
        schmal = self.ausgewaehlteHerde() is not None  # rechts steht dann das Infofenster der Herde
        imWeg = self.zugpause and self.phase != "spielen"
        oben = self.inskilltree or imWeg and HOEHE < 800  # wenig Platz: anstelle des Schilds mit der Jahreszeit
        breite = min(760, BARBREITE - 180) if oben else min(520, BARBREITE - 500) if schmal else 520
        zeilen = umbrechen(text, FONT2B, breite)
        zeilen, schrift, zh = (zeilen, FONT2B, 28) if len(zeilen) <= 2 else (umbrechen(text, FONT3B, breite), FONT3B, 23)
        box = pygame.Rect(0, 0, max(schrift.size(z)[0] for z in zeilen) + 112, max(56, 20 + zh * len(zeilen)))
        platz = imWeg or BARBREITE >= 1400  # sonst steht links oben das Thermometer im Weg
        box.midtop = (BARBREITE // 2, 3) if oben else (BARBREITE // 2 + 40, 60 if platz else 150)
        if schmal:
            box.right = BARBREITE - 390
        self.lehrerUnten = box.bottom
        panel(self.screen, box, fuellung=(255, 248, 214), rand=(214, 150, 60), radius=18)
        bild = self.tierbilder.holen("Kaninchen", False, None, 54, False)
        self.screen.blit(bild, bild.get_rect(center=(box.left + 42, box.centery + 3 * math.sin(pygame.time.get_ticks() / 300))))
        y = box.centery - zh * len(zeilen) // 2
        for n, zeile in enumerate(zeilen):
            self.screen.blit(schrift.render(zeile, 1, TINTE), (box.left + 86, y + zh * n))
        self.lehrerZiel = ziel

    def pfeilZeichnen(self):
        """Zum Schluss, ueber allem anderen: der Pfeil zum Hinweis."""
        ziel, self.lehrerZiel = self.lehrerZiel, None
        if ziel is None:
            return
        hub = 7 * math.sin(pygame.time.get_ticks() / 170)
        if ziel.left >= BARBREITE:  # in der Leiste: von links
            x, y = ziel.left - 8 + hub, ziel.centery
            form = [(0, 0), (-24, -22), (-24, -9), (-56, -9), (-56, 9), (-24, 9), (-24, 22)]
        elif ziel.top < 140:  # kein Platz darueber: von unten
            x, y = ziel.centerx, ziel.bottom + 8 + hub
            form = [(0, 0), (-22, 24), (-9, 24), (-9, 54), (9, 54), (9, 24), (22, 24)]
        else:
            x, y = ziel.centerx, ziel.top - 6 + hub
            form = [(0, 0), (-22, -24), (-9, -24), (-9, -54), (9, -54), (9, -24), (22, -24)]
        punkte = [(x + a, y + b) for a, b in form]
        pygame.draw.polygon(self.screen, (255, 190, 50), punkte)
        pygame.draw.polygon(self.screen, TINTE, punkte, 4)
