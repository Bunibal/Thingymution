"""Entscheidungen: alle paar Runden passiert zu Beginn des Zuges etwas auf der Insel, das eine Wahl verlangt.

Was geschieht, haengt vom Zustand des eigenen Oekosystems ab. Die Regeln (entscheidungFuer) gelten fuer Menschen und KIs gleich;
ein "akteur" ist Execute (client.py) oder ein Bot. EntscheidungMixin zeigt die beiden Moeglichkeiten an."""
import random

import pygame

import oekologie
import toene
from Bildermusicsounds import *
from gameconstants import *
from gameelements import ARTSTATS, TIERE
from oekoansicht import panel
from skilltreeclass import umbrechen

ERSTE = 2       # Runde (ab 0 gezaehlt), in der es losgeht
ABSTAND = 2     # danach alle so viele Runden


def faellig(runde):
    return runde >= ERSTE and (runde - ERSTE) % ABSTAND == 0


def _aussetzen(game, art, spieler, neben=None):
    """Eine Startgruppe an einem passenden Ort, moeglichst neben einer vorhandenen Herde."""
    ort = neben.getPos() if neben is not None else game.passenderOrt(TIERE[art])
    if ort is not None:
        game.addCreature(TIERE[art], ort, spieler)


def _heilen(herden):
    for t in herden:
        t.krankBis = -1


def _abhaerten(herden):
    for t in herden:
        t.gene[oekologie.ABWEHR] = min(oekologie.GEN_MAX, t.gene[oekologie.ABWEHR] + 1.2)
        t.genePruefen()


def _umsiedeln(herden):
    for t in herden:
        weg = int(t.popGroesse * 0.4)
        if weg:
            t.verlieren(weg, "Umsiedlung")


def entscheidungFuer(game, spieler):
    """{"tier", "titel", "text", "wahl": [(Name, Erklaerung, Funktion(akteur), Wert fuer die KI), ...]} oder None."""
    eigene = [t for t in game.livingThings if t.alive and t.player == spieler]
    bestand = {}
    for t in eigene:
        bestand.setdefault(t.desc, []).append(t)
    if not bestand:
        return None
    zahl = {a: sum(t.popGroesse for t in h) for a, h in bestand.items()}

    def punkt(akteur):
        akteur.mutationspunktGeben()

    def kraft(akteur):
        akteur.kraft = KRAFT_MAX

    moeglich = []
    krank = [t for t in eigene if t.istKrank()]
    if krank:
        art = max({t.desc for t in krank}, key=zahl.get)
        kranke = [t for t in krank if t.desc == art]
        moeglich.append({"tier": art, "titel": "Seuche in deinen Herden", "text": "Kranke Tiere: %s. Was tust du?" % art, "wahl": [
            ("Pflegen", "Alle kranken Herden dieser Art werden sofort gesund.", lambda a: _heilen(kranke), 2),
            ("Durchseuchen lassen", "Die Krankheit läuft weiter, aber ihr Abwehr-Gen steigt kräftig.", lambda a: _abhaerten(kranke), 1)]})
    voll = max(zahl, key=lambda a: game.ueberfuellt[a])
    if game.ueberfuellt[voll] > 1.2:
        jaeger = [a for a, s in ARTSTATS.items() if voll in s["Targets"]]
        wahl = [("Umsiedeln", "40 % dieser Art verlassen die Insel. Dafür bekommst du einen Mutationspunkt.",
                 lambda a: (_umsiedeln(bestand[voll]), punkt(a)), 1)]
        if jaeger:
            art = min(jaeger, key=lambda a: (zahl.get(a, 0), a))
            wahl.append(("Jäger holen", "Eine Gruppe der Art %s schließt sich dir an, gleich neben der Beute." % art,
                         lambda a: _aussetzen(game, art, spieler, bestand[voll][0]), 2))
        else:
            wahl.append(("Laufen lassen", "Nichts geschieht. Deine Kraft für Eingriffe wird aufgefüllt.", kraft, 2))
        moeglich.append({"tier": voll, "titel": "Es wird eng", "text": "Zu viele Tiere dieser Art: %s. Sie wachsen kaum noch." % voll,
                         "wahl": wahl})
    selten = [a for a, n in zahl.items() if n < ARTSTATS[a]["Startpop"]]
    if selten:
        art = random.choice(sorted(selten))
        moeglich.append({"tier": art, "titel": "Die Letzten ihrer Art", "text": "Du hast nur noch %i Tiere der Art %s." % (zahl[art], art),
                         "wahl": [("Retten", "Eine neue Gruppe stößt zu ihnen.",
                                   lambda a: _aussetzen(game, art, spieler, bestand[art][0]), 2),
                                  ("Der Natur überlassen", "Du steckst die Mühe in die Forschung: ein Mutationspunkt.", punkt, 1)]})
    if not moeglich:
        fehlt = sorted(a for a in ARTSTATS if a not in zahl)
        if not fehlt:
            return None
        passend = [a for a in fehlt if not set(ARTSTATS[a]["Targets"]) or set(ARTSTATS[a]["Targets"]) & set(zahl)] or fehlt
        art = random.choice(passend)
        return {"tier": art, "titel": "Treibgut", "text": "Am Strand sitzt eine kleine Gruppe der Art %s auf einem Baumstamm." % art,
                "wahl": [("Aufnehmen", "Sie leben fortan bei dir, an einem Ort, der zu ihnen passt.",
                          lambda a: _aussetzen(game, art, spieler), 2),
                         ("Untersuchen", "Du lernst von ihnen und lässt sie ziehen: ein Mutationspunkt.", punkt, 1)]}
    return random.choice(moeglich)


class EntscheidungMixin:
    def mutationspunktGeben(self):
        self.skilltreePoints += 1

    def entscheidungStart(self):
        """Zu Beginn des Zuges; setzt die Phase "entscheidung", wenn es etwas zu entscheiden gibt."""
        self.entscheidung = None
        gefuehrt = self.herausforderung and self.herausforderung.get("anleitung")
        if self.singleplayer and not self.sandbox and not gefuehrt and faellig(self.game.runde()):
            self.entscheidung = self.ausgelost("entscheidung", entscheidungFuer, self.game, 0)
            if self.entscheidung:
                self.phase = "entscheidung"

    def entscheidungRects(self):
        breite = min(BARBREITE - 60, 760)
        tafel = pygame.Rect(0, 0, breite, 330)
        tafel.center = (BARBREITE // 2, HOEHE // 2)
        w = (breite - 60) // 2
        return tafel, [pygame.Rect(tafel.left + 20 + k * (w + 20), tafel.top + 160, w, 146) for k in range(2)]

    def entscheidungZeichnen(self):
        e = self.entscheidung
        tafel, rects = self.entscheidungRects()
        self.abdunkeln(110)
        panel(self.screen, tafel, fuellung=HOLZHELL, radius=26, dicke=4)
        mitte = (tafel.left + 88, tafel.top + 84)
        pygame.draw.circle(self.screen, (255, 250, 236), mitte, 58)
        pygame.draw.circle(self.screen, TINTE, mitte, 58, 3)
        bild = self.tierbilder.holen(e["tier"], False, None, 88, False)
        self.screen.blit(bild, bild.get_rect(center=mitte))
        self.screen.blit(FONT1.render(e["titel"], 1, TINTE), (tafel.left + 170, tafel.top + 26))
        for n, zeile in enumerate(umbrechen(e["text"], FONT3, tafel.width - 200)):
            self.screen.blit(FONT3.render(zeile, 1, (90, 74, 62)), (tafel.left + 170, tafel.top + 78 + 23 * n))
        for (name, text, _, _), rect in zip(e["wahl"], rects):
            hover = rect.collidepoint(self.mauspos)
            if hover:
                rect = rect.move(0, -4)
            panel(self.screen, rect, rand=(222, 150, 50) if hover else TINTE, radius=18, dicke=4 if hover else 2)
            t = FONT2B.render(name, 1, TINTE)
            self.screen.blit(t, t.get_rect(midtop=(rect.centerx, rect.top + 14)))
            for n, zeile in enumerate(umbrechen(text, FONT3, rect.width - 30)):
                t = FONT3.render(zeile, 1, (100, 84, 72))
                self.screen.blit(t, t.get_rect(midtop=(rect.centerx, rect.top + 52 + 23 * n)))

    def entscheidungKlick(self, pos):
        for wahl, rect in zip(self.entscheidung["wahl"], self.entscheidungRects()[1]):
            if rect.collidepoint(pos):
                wahl[2](self)
                toene.spielen("freischalten")
                self.entscheidung = None
                self.phase = "steine"
                return
