"""Entscheidungen: alle paar Runden passiert zu Beginn des Zuges etwas auf der Insel, das eine Wahl verlangt.

Was geschieht, haengt vom Zustand des eigenen Oekosystems ab. Die Regeln (entscheidungFuer) gelten fuer Menschen und KIs gleich;
ein "akteur" ist Execute (client.py) oder ein Bot. EntscheidungMixin zeigt die Moeglichkeiten an."""
import math
import random

import pygame

import auftraege
import oekologie
import toene
import wege
from Bildermusicsounds import *
from gameconstants import *
from gameelements import ARTSTATS, POINTS, TIERE
from oekoansicht import panel, passend
from skilltreeclass import umbrechen

AUFTRAGWAHL = 1  # Runde (ab 0 gezaehlt), in der jeder seinen Geheimauftrag waehlt
ERSTE = 2        # in dieser Runde waehlt jeder seinen Weg, danach entscheidet die Lage
ABSTAND = 2      # danach alle so viele Runden


def faellig(runde):
    return runde == AUFTRAGWAHL or runde >= ERSTE and (runde - ERSTE) % ABSTAND == 0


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


def _schrumpfen(herden):
    for t in herden:
        t.gene[oekologie.GROESSE] = max(-oekologie.GEN_MAX, t.gene[oekologie.GROESSE] - 1.0)
        t.genePruefen()


def _umsiedeln(herden):
    rest = max(1, round(0.4 * sum(t.popGroesse for t in herden)))
    for t in sorted(herden, key=lambda t: -t.popGroesse):
        weg = min(rest, math.ceil(t.popGroesse / 2) if t.popGroesse > 3 else t.popGroesse)
        if weg > 0:
            t.verlieren(weg, "Umsiedlung")
            rest -= weg


def entscheidungFuer(game, spieler):
    """{"tier", "titel", "text", "wahl": [(Name, Erklaerung, Funktion(akteur), Wert fuer die KI), ...]} oder None."""
    eigene = [t for t in game.livingThings if t.alive and t.player == spieler]
    bestand = {}
    for t in eigene:
        bestand.setdefault(t.desc, []).append(t)
    if game.runde() == AUFTRAGWAHL:
        return auftraege.wahl(game, spieler) if game.wettstreit and spieler not in game.auftraege else None
    if not bestand:
        return None
    if game.wettstreit and game.runde() == ERSTE and spieler not in game.wege:
        return wege.wahl(game, spieler, lambda t: POINTS[t.desc] * t.popGroesse * t.punktwert())
    zahl = {a: sum(t.popGroesse for t in h) for a, h in bestand.items()}

    def punkt(akteur):
        akteur.mutationspunktGeben()

    def kraft(akteur):
        akteur.kraft = KRAFT_MAX

    moeglich = []
    krank = [t for t in eigene if t.istKrank()]
    if krank:
        art = max(sorted({t.desc for t in krank}), key=zahl.get)
        kranke = [t for t in krank if t.desc == art]
        moeglich.append({"tier": art, "titel": "Seuche in deinen Herden", "text": "Kranke Tiere: %s. Was tust du?" % art, "wahl": [
            ("Pflegen", "Alle kranken Herden dieser Art werden sofort gesund.", lambda a: _heilen(kranke), 2),
            ("Durchseuchen lassen", "Die Krankheit läuft weiter, aber ihr Abwehr-Gen steigt kräftig.", lambda a: _abhaerten(kranke), 1)]})
    voll = max(zahl, key=lambda a: game.ueberfuellt[a])
    if game.ueberfuellt[voll] > 1.2 and zahl[voll] > 0.25 * game.vertraeglich(voll):
        jaeger = [a for a, s in ARTSTATS.items() if voll in s["Targets"]]
        wahl = [("Umsiedeln", "40 % dieser Art verlassen die Insel. Dafür bekommst du einen Mutationspunkt.",
                 lambda a: (_umsiedeln(bestand[voll]), punkt(a)), 1)]
        if jaeger:
            art = min(jaeger, key=lambda a: (zahl.get(a, 0), a))
            wahl.append(("Jäger holen", "Eine Gruppe der Art %s schließt sich dir an, gleich neben der Beute." % art,
                         lambda a, art=art: _aussetzen(game, art, spieler, bestand[voll][0]), 2))
        else:
            wahl.append(("Laufen lassen", "Nichts geschieht. Deine Kraft für Eingriffe wird aufgefüllt.", kraft, 2))
        moeglich.append({"tier": voll, "titel": "Es wird eng", "text": "%s: Auf der ganzen Insel leben zu viele, auch durch deine %i. Sie wachsen kaum noch." % (voll, zahl[voll]),
                         "wahl": wahl})
    # nur Arten, die schon laenger als eine Runde hier leben und wirklich fast verschwunden sind
    selten = [a for a, n in zahl.items() if n <= max(2, 0.4 * ARTSTATS[a]["Startpop"])
              and game.frames - game.lebtSeit.get((spieler, a), game.frames) > SEKUNDENZUG * FPSGAME]
    if selten:
        art = random.choice(sorted(selten))
        moeglich.append({"tier": art, "titel": "Die Letzten ihrer Art", "text": "Du hast nur noch %i Tiere der Art %s." % (zahl[art], art),
                         "wahl": [("Retten", "Eine neue Gruppe stößt zu ihnen.",
                                   lambda a, art=art: _aussetzen(game, art, spieler, bestand[art][0]), 2),
                                  ("Der Natur überlassen", "Du steckst die Mühe in die Forschung: ein Mutationspunkt.", punkt, 1)]})
    formen = [t for t in eigene if t.unterart and t.popGroesse >= 3]
    if formen:
        herde = max(formen, key=lambda t: t.popGroesse)
        moeglich.append({"tier": herde.desc, "titel": "Etwas Neues entsteht", "text": "Deine Unterart %s gedeiht." % herde.artName(), "wahl": [
            ("Schützen", "Rund um die Herde entsteht ein Schutzgebiet, in dem niemand jagt.",
             lambda a, herde=herde: game.schutzgebiet([(herde.tile[0] - 3, herde.tile[1] - 3)]), 1),
            ("Verbreiten", "Artgenossen in der Nähe übernehmen ihre Gene und Mutationen.",
             lambda a, herde=herde: game.genfluss(herde.id, spieler), 2)]})
    hungrig = [t for t in eigene if t.basestats["HerbiV"] and t.hunger > 0.6 * t.getHungerResistence()]
    if sum(t.popGroesse for t in hungrig) > 0.35 * sum(zahl.values()):
        herde = max(hungrig, key=lambda t: t.popGroesse)
        moeglich.append({"tier": herde.desc, "titel": "Hungersnot", "text": "Viele deiner Pflanzenfresser finden nicht genug zu fressen.",
                         "wahl": [("Füttern", "Im weiten Umkreis der größten hungrigen Herde sprießt sofort Futter.",
                                   lambda a, herde=herde: game.eingreifen("Regenguss", herde.getPos(), spieler, radius=220), 2),
                                  ("Durchhalten", "Sie hungern weiter, werden aber genügsamer: Das Größen-Gen sinkt.",
                                   lambda a: _schrumpfen(hungrig), 1)]})
    zuletzt = game.letzteEntscheidung.get(spieler)
    moeglich = [m for m in moeglich if m["titel"] != zuletzt]
    if not moeglich:
        fehlt = sorted(a for a in ARTSTATS if a not in zahl)
        if not fehlt:
            return None
        passend = [a for a in fehlt if not set(ARTSTATS[a]["Targets"]) or set(ARTSTATS[a]["Targets"]) & set(zahl)] or fehlt
        art = random.choice(passend)
        game.letzteEntscheidung[spieler] = "Treibgut"
        return {"tier": art, "titel": "Treibgut", "text": "Am Strand sitzt eine kleine Gruppe der Art %s auf einem Baumstamm." % art,
                "wahl": [("Aufnehmen", "Sie leben fortan bei dir, an einem Ort, der zu ihnen passt.",
                          lambda a: _aussetzen(game, art, spieler), 2),
                         ("Untersuchen", "Du lernst von ihnen und lässt sie ziehen: ein Mutationspunkt.", punkt, 1)]}
    seltenste = min(game.entscheidungen[(spieler, m["titel"])] for m in moeglich)  # was es am wenigsten gab, kommt zuerst
    wahl = random.choice([m for m in moeglich if game.entscheidungen[(spieler, m["titel"])] == seltenste])
    game.entscheidungen[(spieler, wahl["titel"])] += 1
    game.letzteEntscheidung[spieler] = wahl["titel"]
    return wahl


class EntscheidungMixin:
    def mutationspunktGeben(self):
        self.skilltreePoints += 1

    def entscheidungStart(self):
        """Zu Beginn des Zuges; setzt die Phase "entscheidung", wenn es etwas zu entscheiden gibt."""
        self.entscheidung = None
        gefuehrt = self.herausforderung and self.herausforderung.get("anleitung")
        if self.online:
            self.entscheidung = self.netzEntscheidung()
        elif not self.sandbox and not gefuehrt and faellig(self.game.runde()):
            self.entscheidung = self.ausgelost("entscheidung", entscheidungFuer, self.game, 0)
        if self.entscheidung:
            self.phase = "entscheidung"

    def entscheidungRects(self):
        breite = min(BARBREITE - 60, 760)
        bilder = bool(self.entscheidung and self.entscheidung.get("bilder"))
        tafel = pygame.Rect(0, 0, breite, 390 if bilder else 330)
        tafel.center = (BARBREITE // 2, HOEHE // 2)
        anzahl = len(self.entscheidung["wahl"]) if self.entscheidung else 2
        w = (breite - 20 * (anzahl + 1)) // anzahl
        return tafel, [pygame.Rect(tafel.left + 20 + k * (w + 20), tafel.top + 160, w, tafel.height - 184) for k in range(anzahl)]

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
        for (name, text, _, _), rect, tier in zip(e["wahl"], rects, e.get("bilder", [None] * len(rects))):
            hover = rect.collidepoint(self.mauspos)
            if hover:
                rect = rect.move(0, -4)
            panel(self.screen, rect, rand=(222, 150, 50) if hover else TINTE, radius=18, dicke=4 if hover else 2)
            t = (FONT3B if len(rects) > 2 else passend(name, rect.width - 20, FONT2B, FONT3B)).render(name, 1, TINTE)
            self.screen.blit(t, t.get_rect(midtop=(rect.centerx, rect.top + 14)))
            for n, zeile in enumerate(umbrechen(text, FONT3, rect.width - 30)):
                t = FONT3.render(zeile, 1, (100, 84, 72))
                self.screen.blit(t, t.get_rect(midtop=(rect.centerx, rect.top + 52 + 23 * n)))
            if tier:
                bild = self.tierbilder.holen(tier, False, None, 56, False)
                self.screen.blit(bild, bild.get_rect(midbottom=(rect.centerx, rect.bottom - 8)))

    def entscheidungKlick(self, pos):
        for wahl, rect in zip(self.entscheidung["wahl"], self.entscheidungRects()[1]):
            if rect.collidepoint(pos):
                wahl[2](self)
                toene.spielen("freischalten")
                self.entscheidung = None
                self.phase = "steine"
                return
