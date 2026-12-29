"""Zusaetzliche Bildschirme fuer den Client: Pause, Optionen, Anleitung, Inselerzeugung und die Auswertung am Ende.
Execute (client.py) erbt von MenueMixin."""
import math
import random
import sys

import pygame

import artenbuch
import einstellungen
import herausforderungen
import oekologie
import speicher
import musik
import toene
from Bildermusicsounds import *
from gameconstants import FPSMENU
from gameelements import ARTSTATS, TIERE
from skilltreeclass import umbrechen
from widgets import ButtonNormal, TextFeld

PERGAMENT = (252, 246, 232)

# feste, gut unterscheidbare Farbe pro Tierart (Diagramme)
ARTENFARBEN = {"Schnecke": (140, 192, 79), "Maus": (150, 150, 150), "Kaninchen": (217, 179, 130),
               "Käfer": (216, 79, 67), "Ziege": (222, 200, 130), "Fuchs": (242, 140, 56), "Wolf": (107, 122, 145),
               "Frosch": (79, 157, 79), "Krabbe": (242, 119, 122), "Doktorfisch": (76, 143, 217),
               "Hai": (47, 93, 140), "Falke": (140, 98, 57), "Singvogel": (87, 196, 217), "Biene": (240, 190, 40),
               "Biber": (168, 104, 60), "Bär": (104, 68, 48), "Aal": (96, 150, 130), "Geier": (150, 90, 130)}

ANLEITUNG = [
    ("Worum geht es?", "Kaninchen",
     ["Du erschaffst ein Ökosystem: Du setzt Tiere auf eine Insel und schaust zu, wie sie fressen, jagen, wandern, sich "
      "vermehren und sich über Generationen verändern.",
      "Alle 15 Spielsekunden bekommt jeder Spieler Punkte für seine lebenden Tiere. Sie werden mit dem Ökosystem-Index "
      "multipliziert: Ein gesundes, vielfältiges Ökosystem ist bis zu dreimal so viel wert wie eine einzige Massenart.",
      "Wer nach 15 Runden die meisten Punkte gesammelt hat, gewinnt."]),
    ("Dein Zug", "Maus",
     ["Zu Beginn jeder Runde hält die Zeit an und du bist am Zug.",
      "1. Lege 5 Steine auf Landtiere, Wassertiere, Flieger, Mutationen und Umwelt. Je mehr Steine auf einer Kategorie "
      "liegen, desto mehr solche Karten bekommst du. Ein Rechtsklick legt alle auf einmal.",
      "2. Du ziehst 6 Karten und spielst bis zu 3 davon. Fahre mit der Maus über eine Karte, um alles über sie zu erfahren.",
      "3. Ein falsch gesetztes Tier nimmst du mit „Rückgängig“ zurück. Mit „Zug beenden“ läuft die Zeit weiter, und die "
      "Gegner machen ihren Zug.",
      "Zwischen den Zügen hilfst du mit Eingriffen: Locke deine Herden, lass es regnen oder verscheuche fremde Räuber. Jeder "
      "kostet einen Funken Kraft, alle 30 Sekunden kommt einer dazu."]),
    ("Der Ökosystem-Index", "Biber",
     ["Vielfalt: Jede Art ab 3 Tieren zählt, bis zu 13 Arten. Voll zählt sie erst, wenn sie zwei Runden lebt und gut gewachsen ist.",
      "Nahrungsnetz: Es gibt fünf Rollen (Pflanzenfresser, Jäger, Spitzenräuber, Aufräumer, Ingenieure). Jede besetzte Rolle "
      "und jedes Paar aus eigenem Räuber und eigener Beute bringt Punkte, solange genug Beute für die Räuber da ist.",
      "Dein Weg: In Runde 3 legst du dich fest, welche Tiere bei dir mehr zählen sollen. Alle anderen brauchst du trotzdem.",
      "Balance: Keine Art sollte alle anderen verdrängen. Was eine einzige Art über gut ein Fünftel deiner Punkte hinaus "
      "bringt, zählt kaum noch. Formen: Jede Unterart und jede Spezialform zählt extra.",
      "Mit N öffnest du das Nahrungsnetz, mit P die Bestandskurven. Unter den Steinen steht immer ein Tipp, was gerade fehlt."]),
    ("Räuber und Beute", "Fuchs",
     ["Pflanzenfresser grasen die Insel ab. Kahle Stellen werden braun und erholen sich nur langsam, also ziehen Herden weiter.",
      "Räuber folgen der Fährte ihrer Beute. Nur satte Räuber bekommen Junge, hungrige sterben. So "
      "entstehen Wellen, die du in den Bestandskurven siehst.",
      "Kleine Herden sind schwer zu finden, kluge Beutetiere graben Baue. Räuber mit genug eigener Beute in der Nähe "
      "überleben am besten.",
      "Aas düngt den Boden. Bleibt es liegen, bringt es Seuchen, darum sind Aufräumer wie Geier und Krabben nützlich."]),
    ("Gene und Unterarten", "Schnecke",
     ["Jede Herde hat fünf Gene: Klima, Größe, Tempo, Tarnung und Abwehr. Sie verändern sich von selbst durch Auslese: In der "
      "Kälte überleben die kältefesten, in Hungerzeiten die kleinen, nach Angriffen die gut getarnten Tiere.",
      "Weicht ein Gen weit genug ab, entsteht eine neue Unterart, zum Beispiel Schneekaninchen, Riesenkrabben oder "
      "Schattenmäuse. Sie sehen anders aus und kommen ins Artenbuch.",
      "Kleine Herden in fremder Umgebung verändern sich am schnellsten. „Evolutionsschub“ hilft nach, „Genfluss“ verbreitet "
      "gute Eigenschaften in der Nachbarschaft."]),
    ("Der Mutationsbaum", "Ziege",
     ["Jede Runde bekommst du einen Mutationspunkt. Stufe 1 kostet 1 Punkt, Stufe 2 kostet 2, eine Spezialform 3.",
      "Jeder Pfad endet in zwei Spezialformen: Kinderreich oder Riesenwuchs, Flügel oder Giftig, Blitzjäger oder Rudeljagd, "
      "Amphibisch oder Allesfresser, Symbiose oder Leuchtwächter. Eine Herde kann nur eine davon tragen, und man sieht sie ihr an.",
      "Mit der Karte „Mutiere“ gibst du bis zu drei Herden je eine Mutation. Du wählst aus drei Vorschlägen. "
      "Nachkommen erben sie, und durch Paarung breiten sie sich langsam unter Artgenossen in der Nähe aus.",
      "Jede Mutation macht ein Tier 20 % wertvoller, eine Spezialform noch einmal 50 %, Riesenwuchs sogar 90 %."]),
    ("Die Insel lebt", "Falke",
     ["Alle 2 Runden wechselt die Jahreszeit. Der Sommer ist heiß, im Winter ist es kalt und es wächst kaum Futter. "
      "Bären halten dann Winterschlaf.",
      "Jede Runde endet mit einer Nacht: Füchse, Wölfe, Frösche und Aale jagen jetzt besser.",
      "Bienen bestäuben, Biber bauen Dämme und schaffen Feuchtgebiete. Wilde Tiere leben schon hier, und immer wieder "
      "wandern neue ein.",
      "Inselereignisse wie Dürre, Frost, Vogelzug oder ein Vulkan treffen alle. Die Vorhersage steht eine Runde vorher im "
      "Rundenbericht: Bereite dich vor!",
      "Umweltkarten verändern das Wetter und das Gelände. Schutzgebiete bewahren Beutetiere vor der Jagd.",
      "Geheimauftrag: In Runde 2 wählst du einen von dreien. Er zählt am Ende jeder der letzten 8 Runden: Hältst du ihn immer, "
      "gibt es 12 % Punkte dazu, sonst einen Teil davon."]),
    ("Steuerung", "Singvogel",
     ["Karte verschieben: ziehen, Pfeiltasten oder zwei Finger / Mausrad.",
      "Zoomen: die runden Knöpfe + und −, Strg/Cmd + Mausrad oder die Tasten + und −.",
      "Leertaste: Zeit anhalten. 1, 2, 3: Spieltempo. Q, W, E: Eingriffe. Z: letztes Tier zurücknehmen.",
      "N: Nahrungsnetz. P: Bestände. S: Statistik. C: Spielerfarben an und aus. "
      "Klick auf einen Namen in der Rangliste: nur dessen Herden zeigen.",
      "Herde anklicken: Gene, Mutationen und Befinden. Esc: Fenster schließen oder Pause."]),
]


class MenueMixin:
    # ---------------------------------------------------------------- Hintergrund
    def menueHintergrund(self):
        """Titelbild, vor dem Tiere spazieren gehen und fliegen."""
        self.screen.blit(menubackground, (0, 0))
        t = pygame.time.get_ticks() / 1000
        if not hasattr(self, "spaziergang"):
            rnd = random.Random()
            land = ["Fuchs", "Kaninchen", "Ziege", "Maus", "Schnecke", "Käfer", "Wolf", "Bär", "Biber", "Frosch"]
            luft = ["Falke", "Singvogel", "Biene", "Geier"]
            rnd.shuffle(land)
            self.spaziergang = [(art, False, rnd.uniform(0.86, 0.95), n / 7 + rnd.uniform(0, 0.08), rnd.choice((-1, 1)))
                                for n, art in enumerate(land[:7])]
            self.spaziergang += [(art, True, rnd.uniform(0.28, 0.5), rnd.random(), rnd.choice((-1, 1))) for art in luft]
        for art, fliegt, hoehe, start, richtung in sorted(self.spaziergang, key=lambda s: s[2]):
            groesse = {"Bär": 1.5, "Schnecke": 1.2, "Käfer": 0.65, "Maus": 0.75, "Biene": 0.45, "Wolf": 1.25, "Frosch": 0.8}.get(art, 1.0)
            groesse *= HOEHE / 900 * (100 if not fliegt else 84)
            tempo = {"Schnecke": 5, "Käfer": 12}.get(art, 30 if not fliegt else 55) * richtung
            strecke = BREITE + 400
            x = (start * strecke + t * tempo) % strecke - 200
            huepf = math.sin(t * 2 + start * 20) * 14 if fliegt else -abs(math.sin(t * 5 + start * 20)) * (2 if art == "Schnecke" else 9)
            bild = self.tierbilder.holen(art, fliegt, None, groesse, richtung < 0)
            if not fliegt:
                pygame.draw.ellipse(self.screen, (70, 140, 66), (x - groesse * 0.36, HOEHE * hoehe + bild.get_height() * 0.42, groesse * 0.72, 12))
            self.screen.blit(bild, bild.get_rect(center=(x, HOEHE * hoehe + huepf)))

    def tafel(self, rect, titel=None):
        """Holztafel, auf der ein Menue steht."""
        pygame.draw.rect(self.screen, (60, 44, 34), rect.move(0, 6), border_radius=26)
        pygame.draw.rect(self.screen, HOLZHELL, rect, border_radius=26)
        pygame.draw.rect(self.screen, TINTE, rect, 4, border_radius=26)
        if titel:
            t = FONT1.render(titel, 1, TINTE)
            self.screen.blit(t, t.get_rect(midtop=(rect.centerx, rect.top + 16)))

    # ---------------------------------------------------------------- Hauptmenue
    def ersteSchritte(self):
        if self.darfUeberschreiben():
            self.startSinglePlayerGame(1, (), herausforderungen.nachId("start"))

    def menu(self):
        alle = [("Weiterspielen", self.weiterspielen), ("Erste Schritte", self.ersteSchritte), ("Neues Spiel", self.neuesSpielMenu), ("Herausforderungen", self.herausforderungsMenu),
                     ("Artenbuch", self.artenbuchMenu), ("Mehrspieler", self.ipmenu), ("Anleitung", self.anleitung),
                     ("Optionen", self.optionenMenu), ("Beenden", None)]
        while True:
            musik.stimmung(None)
            neu = not artenbuch.stand["sterne"].get("start")  # wer die gefuehrte Partie kennt, findet sie unter Herausforderungen
            eintraege = [e for e in alle if (e[0] != "Weiterspielen" or speicher.vorhanden()) and (e[0] != "Erste Schritte" or neu)]
            abstand = min(82, (HOEHE - 130) // len(eintraege))
            oben = max(20, HOEHE // 2 - abstand * len(eintraege) // 2 + 30)
            knoepfe = [ButtonNormal((max(30, BREITE // 20), oben + abstand * i), name) for i, (name, _) in enumerate(eintraege)]
            wahl = None
            while wahl is None:
                self.uhr.tick(FPSMENU)
                self.menueHintergrund()
                for knopf, (name, _) in zip(knoepfe, eintraege):
                    knopf.blitButton(self.screen)
                    if name == "Erste Schritte":  # Schild fuer alle, die zum ersten Mal hier sind
                        t = FONT3B.render("Neu hier? Dann fang damit an!", 1, TINTE)
                        schild = t.get_rect(midleft=(knopf.rect.right + 34 + 5 * math.sin(pygame.time.get_ticks() / 250), knopf.rect.centery)).inflate(28, 14)
                        pygame.draw.polygon(self.screen, TINTE, [(schild.left - 15, schild.centery), (schild.left + 4, schild.top + 5), (schild.left + 4, schild.bottom - 5)])
                        pygame.draw.rect(self.screen, (255, 214, 110), schild, border_radius=14)
                        pygame.draw.rect(self.screen, TINTE, schild, 3, border_radius=14)
                        self.screen.blit(t, t.get_rect(center=schild.center))
                pygame.display.flip()
                for event in pygame.event.get():
                    self.standardHandling(event)
                    if event.type == pygame.MOUSEBUTTONDOWN and event.button == pygame.BUTTON_LEFT:
                        wahl = next((i for i, k in enumerate(knoepfe) if k.checkCollision(event.pos)), None)
            toene.spielen("klick")
            if eintraege[wahl][1] is None:
                pygame.quit()
                sys.exit()
            eintraege[wahl][1]()

    # ---------------------------------------------------------------- Neues Spiel
    def neuesSpielMenu(self):
        """Alles auf einer Tafel: Insel, Anzahl und Staerke der Gegner. Die letzte Auswahl wird gemerkt."""
        import zufallskarte
        self.stile = self.stile if hasattr(self, "stile") else zufallskarte.stile()
        namen = {"insel": "Insel", "groesse": "Größe", "stil": "Landschaft", "gegner": "Gegner", "staerke": "Stärke"}
        wahl = einstellungen.werte["neuesSpiel"]
        moeglich = {"insel": ["Kleine Insel", "Große Insel", "Zufallsinsel"], "groesse": list(zufallskarte.GROESSEN), "stil": self.stile,
                    "gegner": ["keine (Sandbox)", "1", "2", "3"], "staerke": ["Leicht", "Mittel", "Schwer", "Experte", "Gemischt"]}
        for name, werte in moeglich.items():
            if wahl.get(name) not in werte:
                wahl[name] = {"gegner": "1", "staerke": "Leicht"}.get(name, werte[0])
        info = {"Leicht": "Spielt drauflos. Zum Kennenlernen.", "Mittel": "Denkt mit, macht aber noch Fehler.",
                "Schwer": "Baut gezielt ein Ökosystem auf und nutzt deine Schwächen.",
                "Gemischt": "Jeder Gegner ist verschieden stark: Schwer, Mittel und Experte.",
                "Experte": "Hat aus tausenden Herden gelernt, wo welche Tiere gedeihen."}
        while True:
            zeilen = ["insel"] + (["groesse", "stil"] if wahl["insel"] == "Zufallsinsel" else []) + ["gegner"]
            zeilen += ["staerke"] if wahl["gegner"][0] != "k" else []
            tafel = pygame.Rect(0, 0, 720, 480 if HOEHE < 800 else 540)
            tafel.midtop = (BREITE // 2, max(176, HOEHE // 2 - tafel.height // 2 + 40))
            start = ButtonNormal((tafel.centerx + 10, tafel.bottom - 78), "Los geht's!")
            zurueck = ButtonNormal((tafel.centerx - GROESSEBUTTONS - 10, tafel.bottom - 78), "Zurück")
            self.uhr.tick(FPSMENU)
            self.menueHintergrund()
            self.tafel(tafel, "Neues Spiel")
            pfeile = []
            zh = min(70, (tafel.height - 200) // len(zeilen))
            for n, name in enumerate(zeilen):
                pfeile += self.auswahlZeile(pygame.Rect(tafel.left + 40, tafel.top + 72 + zh * n, tafel.width - 80, zh - 8), namen[name],
                                            wahl[name], name)
            text = info[wahl["staerke"]] if "staerke" in zeilen else "Ohne Gegner und Zeitlimit: setze Tiere, so viele du willst. Karten gibt es auf Knopfdruck."
            t = FONT3.render(text, 1, (104, 78, 56))
            self.screen.blit(t, t.get_rect(midbottom=(tafel.centerx, start.rect.top - 12)))
            start.blitButton(self.screen)
            zurueck.blitButton(self.screen)
            pygame.display.flip()
            for event in pygame.event.get():
                self.standardHandling(event)
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    return
                if event.type != pygame.MOUSEBUTTONDOWN or event.button != pygame.BUTTON_LEFT:
                    continue
                for r, name, richtung in pfeile:
                    if r.collidepoint(event.pos):
                        werte = moeglich[name]
                        wahl[name] = werte[(werte.index(wahl[name]) + richtung) % len(werte)]
                        einstellungen.speichern()
                        toene.spielen("klick")
                if zurueck.checkCollision(event.pos):
                    toene.spielen("klick")
                    return
                if start.checkCollision(event.pos):
                    toene.spielen("klick")
                    karte = {"Kleine Insel": 1, "Große Insel": 0}.get(wahl["insel"])
                    if karte is None:
                        karte = self.inselErzeugen(wahl["groesse"], wahl["stil"])
                        if karte is None:
                            continue
                    if not self.darfUeberschreiben():
                        continue
                    anzahl = 0 if wahl["gegner"][0] == "k" else int(wahl["gegner"])
                    self.startSinglePlayerGame(karte, ["Schwer", "Mittel", "Experte"][:anzahl] if wahl["staerke"] == "Gemischt" else [wahl["staerke"]] * anzahl)
                    return

    def auswahlZeile(self, box, titel, wert, name):
        """Zeile mit Titel, Wert und zwei Pfeilen; gibt die Pfeilflaechen [(Rect, name, Richtung)] zurueck."""
        pygame.draw.rect(self.screen, PERGAMENT, box, border_radius=16)
        pygame.draw.rect(self.screen, TINTE, box, 3, border_radius=16)
        t = FONT2B.render(titel, 1, TINTE)
        self.screen.blit(t, t.get_rect(midleft=(box.left + 22, box.centery)))
        pfeile = []
        mitte = box.right - 190
        font = next((f for f in (FONT2B, FONT2, FONT3) if f.size(wert)[0] < 240), FONT4)
        w = font.render(wert, 1, TINTE)
        self.screen.blit(w, w.get_rect(center=(mitte, box.centery)))
        for richtung, x in ((-1, mitte - 152), (1, mitte + 152)):
            r = pygame.Rect(0, 0, 40, 40)
            r.center = (x, box.centery)
            self.pfeil(r, richtung)
            pfeile.append((r.inflate(10, 10), name, richtung))
        return pfeile

    def pfeil(self, r, richtung):
        pygame.draw.circle(self.screen, HOLZHELL if not r.collidepoint(pygame.mouse.get_pos()) else HOLZ, r.center, r.width // 2)
        pygame.draw.circle(self.screen, TINTE, r.center, r.width // 2, 3)
        pygame.draw.polygon(self.screen, TINTE, [(r.centerx + 9 * richtung, r.centery), (r.centerx - 6 * richtung, r.centery - 10),
                                                 (r.centerx - 6 * richtung, r.centery + 10)])

    # ---------------------------------------------------------------- Herausforderungen
    def herausforderungsMenu(self):
        liste = herausforderungen.HERAUSFORDERUNGEN
        while True:
            self.uhr.tick(FPSMENU)
            self.menueHintergrund()
            tafel = pygame.Rect(0, 0, min(BREITE - 40, 1240), min(HOEHE - 40, 800))
            tafel.center = (BREITE // 2, HOEHE // 2)
            self.tafel(tafel, "Herausforderungen")
            gesamt = sum(artenbuch.stand["sterne"].get(h["id"], 0) for h in liste)
            self.stern((tafel.right - 118, tafel.top + 38), 15, True)
            t = FONT2B.render("%i/%i" % (gesamt, 3 * len(liste)), 1, TINTE)
            self.screen.blit(t, t.get_rect(midleft=(tafel.right - 96, tafel.top + 38)))
            spalten, reihen = 4, 2
            w = (tafel.width - 60 - 16 * (spalten - 1)) // spalten
            h = (tafel.height - 160 - 16) // reihen
            felder, ganzerText = [], None
            for n, eintrag in enumerate(liste):
                r = pygame.Rect(tafel.left + 30 + (n % spalten) * (w + 16), tafel.top + 72 + (n // spalten) * (h + 16), w, h)
                felder.append((r, eintrag))
                hover = r.collidepoint(pygame.mouse.get_pos())
                r = r.move(0, -4) if hover else r
                pygame.draw.rect(self.screen, (255, 252, 240) if hover else PERGAMENT, r, border_radius=18)
                pygame.draw.rect(self.screen, (222, 150, 50) if hover else TINTE, r, 3, border_radius=18)
                pygame.draw.circle(self.screen, (222, 236, 206), (r.left + 42, r.top + 42), 32)
                bild = self.tierbilder.holen(eintrag["tier"], False, None, 48, False)
                self.screen.blit(bild, bild.get_rect(center=(r.left + 42, r.top + 42)))
                y = r.top + 14
                laengstes = max(eintrag["name"].split(), key=len)
                schrift = next((f for f in (FONT2B, FONT3B) if f.size(laengstes)[0] <= w - 96), FONT4)
                for zeile in umbrechen(eintrag["name"], schrift, w - 96):
                    self.screen.blit(schrift.render(zeile, 1, TINTE), (r.left + 84, y))
                    y += 26
                sterne = artenbuch.stand["sterne"].get(eintrag["id"], 0)
                gekuerzt = False
                y = r.top + 80
                zeilen = umbrechen(eintrag["text"], FONT4, w - 32)
                if h < 290 and len(zeilen) > 2:  # kleiner Bildschirm
                    zeilen = zeilen[:1] + [zeilen[1] + " …"]
                    gekuerzt = True
                for zeile in zeilen:
                    self.screen.blit(FONT4.render(zeile, 1, (100, 84, 72)), (r.left + 16, y))
                    y += 18
                y += 6
                for k, (text, _, _) in enumerate(eintrag["ziele"]):
                    zeilen = umbrechen(text, FONT4, w - 54)
                    if y + 18 * len(zeilen) > r.bottom - 34:
                        gekuerzt = True
                        break
                    pygame.draw.circle(self.screen, (222, 150, 50), (r.left + 24, y + 10), 4)
                    for zeile in zeilen:
                        self.screen.blit(FONT4.render(zeile, 1, TINTE), (r.left + 40, y))
                        y += 18
                for k in range(3):
                    self.stern((r.right - 22 - 24 * (2 - k), r.bottom - 20), 11, k < sterne)
                t = FONT4.render("%i Runden%s" % (eintrag["runden"], ", 3 Gegner" if eintrag["gegner"] and w > 250 else ""), 1, (140, 120, 100))
                self.screen.blit(t, (r.left + 16, r.bottom - 30))
                if hover and gekuerzt:
                    ganzerText = (eintrag, r)
            if ganzerText:
                eintrag, r = ganzerText
                self.textFenster([(FONT2B, eintrag["name"], TINTE), (FONT3, eintrag["text"], (100, 84, 72))] +
                                 [(FONT3, "• " + text, TINTE) for text, _, _ in eintrag["ziele"]], r)
            zurueck = ButtonNormal((tafel.centerx - GROESSEBUTTONS // 2, tafel.bottom - 70), "Zurück")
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
                    for r, eintrag in felder:
                        if r.collidepoint(event.pos):
                            toene.spielen("klick")
                            if not self.darfUeberschreiben():
                                break
                            self.startSinglePlayerGame(eintrag["map"], eintrag["gegner"], eintrag)
                            return

    # ---------------------------------------------------------------- Artenbuch
    def artenbuchMenu(self):
        """Alle Arten und ihre entdeckten Unterarten. Unentdeckte sind nur als Schatten zu sehen."""
        arten = list(TIERE)
        gewaehlt = arten[0]
        while True:
            self.uhr.tick(FPSMENU)
            self.menueHintergrund()
            tafel = pygame.Rect(0, 0, min(BREITE - 40, 1240), min(HOEHE - 40, 800))
            tafel.center = (BREITE // 2, HOEHE // 2)
            self.tafel(tafel, "Artenbuch")
            t = FONT3B.render("%i von %i Unterarten entdeckt" % (artenbuch.anzahl(), artenbuch.moeglich(len(arten))), 1, (104, 78, 56))
            self.screen.blit(t, t.get_rect(topright=(tafel.right - 30, tafel.top + 28)))
            unten = tafel.bottom - 84
            links = pygame.Rect(tafel.left + 26, tafel.top + 70, 316, unten - tafel.top - 70)
            felder = []
            zelle = min(98, (links.height - 5 * 8) // 6)
            for n, art in enumerate(arten):
                r = pygame.Rect(links.left + (n % 3) * (links.width // 3), links.top + (n // 3) * (zelle + 8), links.width // 3 - 8, zelle)
                felder.append((r, art))
                pygame.draw.rect(self.screen, (255, 252, 240) if art == gewaehlt else PERGAMENT, r, border_radius=14)
                pygame.draw.rect(self.screen, (222, 150, 50) if art == gewaehlt else TINTE, r, 4 if art == gewaehlt else 2, border_radius=14)
                bild = self.tierbilder.holen(art, False, None, 46, False)
                self.screen.blit(bild, bild.get_rect(center=(r.centerx, r.top + zelle // 2 - 10)))
                n = len(artenbuch.entdeckt(art))
                if n:  # so viele Unterarten sind schon entdeckt
                    pygame.draw.circle(self.screen, (166, 104, 200), (r.right - 14, r.top + 14), 11)
                    t = FONT4.render(str(n), 1, (255, 255, 255))
                    self.screen.blit(t, t.get_rect(center=(r.right - 14, r.top + 14)))
                t = FONT4.render(art, 1, TINTE)
                self.screen.blit(t, t.get_rect(midbottom=(r.centerx, r.bottom - 4)))
            self.artenbuchSeite(pygame.Rect(links.right + 16, links.top, tafel.right - 26 - links.right - 16, links.height), gewaehlt)
            zurueck = ButtonNormal((tafel.centerx - GROESSEBUTTONS // 2, tafel.bottom - 72), "Zurück")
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
                    for r, art in felder:
                        if r.collidepoint(event.pos):
                            gewaehlt = art
                            toene.spielen("klick")

    def artenbuchSeite(self, seite, art):
        pygame.draw.rect(self.screen, PERGAMENT, seite, border_radius=18)
        pygame.draw.rect(self.screen, TINTE, seite, 3, border_radius=18)
        stats = ARTSTATS[art]
        pygame.draw.circle(self.screen, (222, 236, 206), (seite.left + 70, seite.top + 66), 52)
        bild = self.tierbilder.holen(art, False, None, 84, False)
        self.screen.blit(bild, bild.get_rect(center=(seite.left + 70, seite.top + 66)))
        self.screen.blit(FONT1.render(art, 1, TINTE), (seite.left + 140, seite.top + 12))
        futter = (["Pflanzen"] if stats["HerbiV"] else []) + list(stats["Targets"]) + (["Aas"] if stats.get("Aasfresser") else [])
        feinde = [a for a, k in ARTSTATS.items() if art in k["Targets"]]
        y = seite.top + 58
        for text in ("%s: %s." % (stats["Rolle"], oekologie.ROLLENTEXT[stats["Rolle"]]),
                     "Frisst: %s. Feinde: %s." % (", ".join(futter), ", ".join(feinde) or "keine")):
            for zeile in umbrechen(text, FONT3, seite.width - 170):
                self.screen.blit(FONT3.render(zeile, 1, (100, 84, 72)), (seite.left + 140, y))
                y += 22
        entdeckt = artenbuch.entdeckt(art)
        oben = max(y + 14, seite.top + 136)
        h = (seite.bottom - oben - 14 - 10) // 2
        w = (seite.width - 32 - 4 * 8) // 5
        for i, (niedrig, hoch) in oekologie.VORSILBEN.items():
            for k, vorsilbe in enumerate((niedrig, hoch)):
                r = pygame.Rect(seite.left + 16 + i * (w + 8), oben + k * (h + 10), w, h)
                da = vorsilbe in entdeckt
                pygame.draw.rect(self.screen, (255, 253, 246) if da else (232, 222, 202), r, border_radius=12)
                pygame.draw.rect(self.screen, (166, 104, 200) if da else (190, 176, 156), r, 2, border_radius=12)
                breite = min(64, h * 0.42) * {"Zwerg": 0.7, "Riesen": 1.2}.get(vorsilbe, 1)
                bild = self.tierbilder.holen(art, False, vorsilbe, breite, False)
                if not da:
                    bild = bild.copy()
                    bild.fill((60, 50, 46, 110), special_flags=pygame.BLEND_RGBA_MULT)
                self.screen.blit(bild, bild.get_rect(center=(r.centerx, r.top + h * 0.34)))
                name = oekologie.artName(art, vorsilbe) if da else "?"
                font = next((f for f in (FONT3B, FONT4) if f.size(name)[0] < w - 6), FONT4)
                t = font.render(name, 1, TINTE if da else (150, 136, 120))
                self.screen.blit(t, t.get_rect(midtop=(r.centerx, r.top + h * 0.62)))
                for n, zeile in enumerate(umbrechen(oekologie.GENTEXT[i][k] if da else "%s-Gen %s" % (oekologie.GENE[i], ("niedrig", "hoch")[k]),
                                                    FONT4, w - 10)[:2]):
                    t = FONT4.render(zeile, 1, (130, 112, 96))
                    if r.top + h * 0.62 + 20 + 16 * (n + 1) < r.bottom:
                        self.screen.blit(t, t.get_rect(midtop=(r.centerx, r.top + h * 0.62 + 20 + 16 * n)))

    # ---------------------------------------------------------------- Mehrspieler
    def ipmenu(self):
        tafel = pygame.Rect(0, 0, 720, 330)
        tafel.center = (BREITE // 2, HOEHE // 2 + 40)
        verbinden = ButtonNormal((tafel.centerx + 10, tafel.bottom - 84), "Verbinden")
        zurueck = ButtonNormal((tafel.centerx - GROESSEBUTTONS - 10, tafel.bottom - 84), "Zurück")
        try:
            with open("lastip.txt") as f:
                letzte = f.read()
        except OSError:
            letzte = ""
        feld = TextFeld((tafel.centerx - 200, tafel.top + 150), letzte, FONT1)
        while True:
            self.uhr.tick(FPSMENU)
            self.menueHintergrund()
            self.tafel(tafel, "Mehrspieler")
            t = FONT3.render("Starte auf einem Rechner server.py und gib hier dessen IP-Adresse ein:", 1, (104, 78, 56))
            self.screen.blit(t, t.get_rect(midtop=(tafel.centerx, tafel.top + 96)))
            feld.blitTextFeld(self.screen)
            verbinden.blitButton(self.screen)
            zurueck.blitButton(self.screen)
            pygame.display.flip()
            for event in pygame.event.get():
                self.standardHandling(event)
                klick = event.type == pygame.MOUSEBUTTONDOWN and event.button == pygame.BUTTON_LEFT
                taste = event.key if event.type == pygame.KEYDOWN else None
                if taste == pygame.K_ESCAPE or klick and zurueck.checkCollision(event.pos):
                    return
                if taste == pygame.K_RETURN or klick and verbinden.checkCollision(event.pos):
                    self.enterMultiPlayerGame(feld.text.strip())
                    return
                if taste is not None:
                    feld.keystroke(event)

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

    def dialogTafel(self, knoepfe, titel, text=""):
        """Holztafel hinter einer Reihe untereinander stehender Knoepfe, mit Titel und einer Zeile Text."""
        breite = max(560, FONT3.size(text)[0] + 80)
        flaeche = knoepfe[0].rect.unionall([k.rect for k in knoepfe])
        rect = pygame.Rect(0, flaeche.top - 118, breite, flaeche.height + 150)
        rect.centerx = BREITE // 2
        self.tafel(rect, titel)
        t = FONT3.render(text, 1, (104, 78, 56))
        self.screen.blit(t, t.get_rect(midtop=(rect.centerx, rect.top + 72)))

    def ueberschrift(self, text, y):
        bild = FONT2BIG.render(text, 1, (250, 240, 215))
        schatten = FONT2BIG.render(text, 1, (40, 30, 25))
        self.screen.blit(schatten, schatten.get_rect(midtop=(BREITE // 2 + 3, y + 3)))
        self.screen.blit(bild, bild.get_rect(midtop=(BREITE // 2, y)))

    # ---------------------------------------------------------------- Pause
    def darfUeberschreiben(self):
        """Es gibt nur einen Spielstand: vor einem neuen Spiel nachfragen, wenn noch eine Partie laeuft."""
        if not speicher.vorhanden():
            return True
        hintergrund = self.abgedunkelt()
        knoepfe = self.menueKnoepfe(["Neu beginnen", "Zurück"])
        while True:
            self.uhr.tick(FPSMENU)
            self.screen.blit(hintergrund, (0, 0))
            self.dialogTafel(knoepfe, "Neu beginnen?", "Deine angefangene Partie („Weiterspielen“) geht dabei verloren.")
            for k in knoepfe:
                k.blitButton(self.screen)
            pygame.display.flip()
            for event in pygame.event.get():
                self.standardHandling(event)
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    return False
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == pygame.BUTTON_LEFT:
                    for k in knoepfe:
                        if k.checkCollision(event.pos):
                            toene.spielen("klick")
                            return k.label == "Neu beginnen"

    def pauseMenu(self):
        """Esc im Spiel. Gibt "weiter" oder "menue" zurueck (beenden schliesst das Programm)."""
        hintergrund = self.abgedunkelt()
        while True:
            knoepfe = self.menueKnoepfe(["Weiter", "Optionen", "Hauptmenü", "Beenden"])
            hinweis = "Gespeichert wird zu Beginn jedes Zuges, „Weiterspielen“ setzt dort fort." if self.singleplayer else ""
            wahl = None
            while wahl is None:
                self.uhr.tick(FPSMENU)
                self.screen.blit(hintergrund, (0, 0))
                self.dialogTafel(knoepfe, "Pause", hinweis)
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
                  ("natur", "Naturgeräusche", lambda v: "%i %%" % v),
                  ("tempo", "Spieltempo", lambda v: "%ix" % v),
                  ("mausrad_zoomt", "Mausrad / 2 Finger", lambda v: "zoomt" if v else "verschiebt"),
                  ("gesehen", "Hinweise", lambda v: "schon gelesen" if v else "zeigen")]
        zh = min(86, (HOEHE - 240) // len(zeilen))
        panel = pygame.Rect(0, 0, 720, 120 + zh * len(zeilen) + 90)
        panel.center = (BREITE // 2, HOEHE // 2)
        zurueck = ButtonNormal((BREITE // 2 - GROESSEBUTTONS // 2, panel.bottom - 80), "Zurück")
        while True:
            self.uhr.tick(FPSMENU)
            if hintergrund is not None:
                self.screen.blit(hintergrund, (0, 0))
            else:
                self.menueHintergrund()
            self.tafel(panel, "Optionen")
            pfeile = []
            for n, (name, titel, anzeige) in enumerate(zeilen):
                y = panel.top + 90 + zh * n
                box = pygame.Rect(0, 0, 640, zh - 12)
                box.midtop = (BREITE // 2, y)
                pfeile += self.auswahlZeile(box, titel, anzeige(einstellungen.werte[name]), name)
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
                            if name == "gesehen":  # alle Hinweise fuer den Anfang noch einmal zeigen
                                einstellungen.werte["gesehen"].clear()
                                einstellungen.speichern()
                            else:
                                einstellungen.weiter(name, richtung)
                            musik.lautstaerke()
                            toene.spielen("klick")

    # ---------------------------------------------------------------- Anleitung
    def anleitung(self):
        seite = 0
        while True:
            titel, tier, absaetze = ANLEITUNG[seite]
            letzte = seite == len(ANLEITUNG) - 1
            knoepfe = [ButtonNormal((BREITE // 2 - GROESSEBUTTONS - 20, HOEHE - 110), "Zurück"),
                       ButtonNormal((BREITE // 2 + 20, HOEHE - 110), "Fertig" if letzte else "Weiter")]
            wechsel = None
            while wechsel is None:
                self.uhr.tick(FPSMENU)
                self.menueHintergrund()
                box = pygame.Rect(0, 0, min(BREITE - 80, 1100), HOEHE - 200)
                box.midtop = (BREITE // 2, 50)
                pygame.draw.rect(self.screen, PERGAMENT, box, border_radius=24)
                pygame.draw.rect(self.screen, TINTE, box, 4, border_radius=24)
                k = FONT3.render("Seite %i von %i" % (seite + 1, len(ANLEITUNG)), 1, (130, 110, 90))
                self.screen.blit(k, k.get_rect(topright=(box.right - 24, box.top + 20)))
                t = FONT1.render(titel, 1, TINTE)
                self.screen.blit(t, (box.left + 36, box.top + 28))
                bildbreite = 230
                mitte = (box.right - 130, box.top + 170)
                pygame.draw.circle(self.screen, (222, 236, 206), mitte, 90)
                bild = self.tierbilder.holen(tier, False, None, 140, False)
                self.screen.blit(bild, bild.get_rect(center=(mitte[0], mitte[1] + 4 * math.sin(pygame.time.get_ticks() / 300))))
                y = box.top + 100
                textbreite = box.width - 90 - bildbreite
                font = next((f for f in (FONT2, FONT3) if sum(14 + (f.get_linesize() + 4) * len(umbrechen(a, f, textbreite))
                                                              for a in absaetze) <= box.height - 110), FONT4)
                for absatz in absaetze:
                    for zeile in umbrechen(absatz, font, textbreite):
                        b = font.render(zeile, 1, TINTE)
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
            self.menueHintergrund()
            self.tafel(pygame.Rect(BREITE // 2 - 330, HOEHE // 3 - 30, 660, 180), "")
            punkte = "." * (1 + (pygame.time.get_ticks() - start) // 400 % 3)
            t = FONT1.render("Insel wird erschaffen" + punkte, 1, TINTE)
            self.screen.blit(t, t.get_rect(midtop=(BREITE // 2, HOEHE // 3 + 10)))
            info = FONT2B.render("%s, %s" % (groesse, stil), 1, TINTE)
            self.screen.blit(info, info.get_rect(midtop=(BREITE // 2, HOEHE // 3 + 76)))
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
        for wahl, text in ([(-1, "Alle")] if self.playerCount > 1 else []) + list(enumerate(namen)) + [(-2, "Bestände")]:
            farbe = TINTE if wahl < 0 else FARBENSPIELER[wahl]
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
        elif self.endeAuswahl == -2:
            self.netzSpieler = None if self.playerCount > 1 else 0
            self.bestandZeichnen(flaeche.inflate(-10, 0))
        else:
            self.sanddiagrammZeichnen(flaeche, self.endeAuswahl)

    def sanddiagrammZeichnen(self, rect, spieler):
        """Gestapelte Flaechen: wie viele Punkte (pro Wertung) jede Tierart dieses Spielers gebracht hat."""
        verlauf = self.artenVerlauf[spieler]
        summe = {}
        for werte in verlauf:
            for art, w in werte.items():
                summe[art] = summe.get(art, 0) + w
        plaetze, x, zeile = {}, 4, 0  # Legende: umbrechen, bis alle Arten Platz haben
        for art in sorted(summe, key=summe.get, reverse=True):
            w = FONT4.size(art)[0] + 40
            if x + w > rect.width:
                x, zeile = 4, zeile + 1
            plaetze[art] = (x, zeile)
            x += w
        legende = 12 + 20 * (zeile + 1)
        diagramm = pygame.Rect(rect.left, rect.top, rect.width, rect.height - legende)
        pygame.draw.rect(self.screen, (255, 252, 244), diagramm, border_radius=12)
        pygame.draw.rect(self.screen, TINTE, diagramm, 2, border_radius=12)
        if len(verlauf) < 2 or not summe:
            t = FONT2.render("Keine Tiere, keine Punkte.", 1, (120, 100, 80))
            self.screen.blit(t, t.get_rect(center=diagramm.center))
            return
        arten = list(plaetze)  # wichtigste Art unten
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
        t = FONT3.render("Punkte pro Wertung (alle 15 s, mit Ökosystem-Faktor), höchstens %i" % hoechst, 1, (120, 100, 80))
        self.screen.blit(t, (diagramm.left + 14, diagramm.top + 6))
        # Legende
        for art, (x, zeile) in plaetze.items():
            x, y0 = rect.left + x, diagramm.bottom + 8 + 20 * zeile
            pygame.draw.rect(self.screen, ARTENFARBEN.get(art, (180, 180, 180)), (x, y0 + 1, 14, 14), border_radius=4)
            pygame.draw.rect(self.screen, TINTE, (x, y0 + 1, 14, 14), 1, border_radius=4)
            self.screen.blit(FONT4.render(art, 1, TINTE), (x + 20, y0))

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
