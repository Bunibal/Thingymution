"""Zeichnet die lebendige Insel: Jahreszeitenkarten, Vegetation, Wasserglitzern, Wetter, Licht und die Herden.
Execute (client.py) erbt von DarstellungMixin."""
import functools
import math
import random
import time

import numpy as np
import pygame

import oekologie
from Bildermusicsounds import *
from gameconstants import *
from animals import ARTSTATS
from terrainstats import *

GELAENDEFARBEN = {FOREST: (78, 154, 84), DESERT: (240, 206, 136), COASTWATER: (112, 192, 218), WETLAND: (104, 158, 116)}
FLIEGER = {"Falke", "Singvogel", "Biene", "Geier"}
WASSERTIERE = {"Doktorfisch", "Hai", "Aal", "Krabbe"}
# Licht im Tagesverlauf (Tageszeit 0..1 -> Farbe, mit der das Bild multipliziert wird)
LICHT = [(0.0, (255, 226, 206)), (0.07, (255, 255, 255)), (0.48, (255, 255, 255)), (0.57, (255, 206, 168)),
         (0.66, (170, 178, 224)), (0.93, (160, 170, 220)), (1.0, (255, 226, 206))]


def mischfarbe(a, b, t):
    return tuple(int(x + (y - x) * t) for x, y in zip(a, b))


# ---------------------------------------------------------------- Jahreszeiten
def _streifenweise(bild, funktion):
    """Wendet funktion(float-Array, x0) spaltenblockweise an (spart Speicher bei grossen Karten)."""
    neu = bild.copy()
    pixel = pygame.surfarray.pixels3d(neu)
    for x0 in range(0, pixel.shape[0], 256):
        block = pixel[x0:x0 + 256].astype(np.float32)
        pixel[x0:x0 + 256] = np.clip(funktion(block, x0), 0, 255).astype(np.uint8)
    del pixel
    return neu


def _saisonflecken():
    """Kleines Rauschbild: wo das Laub zuerst bunt wird und der Schnee duenner liegt."""
    rng = np.random.default_rng(3)
    return pygame.surfarray.make_surface((rng.random((64, 64, 1)) * [255, 255, 255]).astype(np.uint8))


def saisonkarten(bild):
    """Vier Fassungen der gemalten Karte: Fruehling, Sommer, Herbst, Winter."""
    flecken = pygame.transform.smoothscale(_saisonflecken(), bild.get_size())
    return [saisonbild(bild, flecken, nr) for nr in range(4)]


def saisonbild(bild, fleckenbild, nr):
    """Eine Karte oder ein Stueck davon in der Jahreszeit nr (0 = Fruehling). fleckenbild: gleich gross wie das Bild."""
    flecken = pygame.surfarray.array3d(fleckenbild)[..., 0].astype(np.float32) / 255

    def anteile(p):
        r, g, b = p[..., 0], p[..., 1], p[..., 2]
        wasser = np.clip((b - np.maximum(r, g * 0.92)) / 26, 0, 1)          # blau ueberwiegt
        gruen = np.clip((g - np.maximum(r, b)) / 34, 0, 1) * (1 - wasser)   # Pflanzen
        return wasser, gruen

    def fruehling(p, x0):
        wasser, gruen = anteile(p)
        return p * (1 + 0.05 * gruen[..., None]) + gruen[..., None] * np.array([2, 10, -6])

    def sommer(p, x0):
        wasser, gruen = anteile(p)
        return p + gruen[..., None] * np.array([20, 5, -14])

    def herbst(p, x0):
        wasser, gruen = anteile(p)
        f = flecken[x0:x0 + p.shape[0]][..., None]
        hell = p.mean(axis=2, keepdims=True)
        bunt = hell / 118 * (np.array([206, 128, 52]) * f + np.array([196, 164, 70]) * (1 - f))
        return p + (bunt - p) * (gruen[..., None] * 0.72)

    def winter(p, x0):
        wasser, gruen = anteile(p)
        f = flecken[x0:x0 + p.shape[0]][..., None]
        land = (1 - wasser)[..., None]
        hell = p.mean(axis=2, keepdims=True)
        schnee = np.array([232, 240, 250]) * np.clip(0.52 + hell / 330, 0, 1.03)
        eis = p * 0.72 + np.array([196, 218, 234]) * 0.28
        return p + (schnee - p) * land * np.clip(0.62 + 0.5 * f, 0, 0.92) + (eis - p) * (1 - land)
    return _streifenweise(bild, (fruehling, sommer, herbst, winter)[nr])


def weicherRand(bild, tiefe=70):
    """Blendet den Kartenrand in die mittlere Randfarbe ueber und gibt diese zurueck."""
    b, h = bild.get_size()
    raender = [pygame.transform.average_color(bild, r)[:3] for r in ((0, 0, b, 6), (0, h - 6, b, 6), (0, 0, 6, h), (b - 6, 0, 6, h))]
    farbe = tuple(sum(f[k] for f in raender) // 4 for k in range(3))
    ecken = {tuple(bild.get_at(p)[:3]) for p in ((0, 0), (b - 1, 0), (0, h - 1), (b - 1, h - 1))}
    if len(ecken) == 1:  # neue Karten laufen von selbst in einfarbiges Meer aus: genau diese Farbe nehmen
        farbe = ecken.pop()
    schleier = pygame.Surface((b, h), pygame.SRCALPHA)
    for k in range(tiefe):
        pygame.draw.rect(schleier, (*farbe, int(255 * (1 - k / tiefe) ** 1.6)), (k, k, b - 2 * k, h - 2 * k), 1)
    bild.blit(schleier, (0, 0))
    return farbe


# ---------------------------------------------------------------- Tierbilder
def _einfaerben(bild, vorsilbe):
    """Aussehen der Unterarten: Schneetiere sind weiss, Wuestentiere sandfarben, Schattentiere dunkel, ..."""
    if vorsilbe in (None, "Zwerg", "Riesen"):
        return bild
    ziel, staerke = {"Schnee": ((246, 250, 255), 0.62), "Wüsten": ((232, 184, 104), 0.58), "Schatten": ((58, 62, 88), 0.55),
                     "Bunt": ((255, 96, 190), 0.42), "Blitz": ((255, 226, 60), 0.45), "Schleich": ((112, 134, 84), 0.5),
                     "Eisen": ((128, 146, 166), 0.62), "Samt": ((196, 134, 214), 0.5)}[vorsilbe]
    neu = bild.copy()
    p = pygame.surfarray.pixels3d(neu)
    hell = p.astype(np.float32).mean(axis=2, keepdims=True)
    gefaerbt = np.array(ziel) * np.clip(hell / 175, 0, 1.2)
    maske = np.clip((hell - 62) / 40, 0, 1)  # die dunklen Umrisse bleiben
    p[:] = np.clip(p + (gefaerbt - p) * staerke * maske, 0, 255).astype(np.uint8)
    del p
    return neu


# Spezialformen, die man den Tieren ansieht (Riesenwuchs, Leuchten und Jungtiere zeichnet herdenZeichnen)
MERKMALE = {"fluegel", "giftig", "gefraessig", "rudel", "amphibisch", "allesfresser", "symbiose"}


def merkmalMalen(bild, spezial):
    """Malt das Kennzeichen einer Spezialform auf ein (nach rechts blickendes) Tierbild. Die Groesse bleibt gleich,
    damit Schatten und Position stimmen; gemalt wird vierfach vergroessert, damit die Kanten weich sind."""
    b, h = bild.get_size()
    s = 4
    ebene = pygame.Surface((b * s, h * s), pygame.SRCALPHA)
    B, H = b * s, h * s
    rand, dick = (46, 34, 40), max(s, B // 40)

    def form(punkte, farbe):
        pygame.draw.polygon(ebene, farbe, [(x * B, y * H) for x, y in punkte])
        pygame.draw.polygon(ebene, rand, [(x * B, y * H) for x, y in punkte], dick)

    def federn(farbe, *striche):
        """Runde Striche (x1, y1, x2, y2, Dicke) mit gemeinsamem Umriss."""
        for zusatz, f in ((dick, rand), (0, farbe)):
            for x1, y1, x2, y2, r in striche:
                p, q = (x1 * B, y1 * H), (x2 * B, y2 * H)
                for k in range(13):
                    m = (p[0] + (q[0] - p[0]) * k / 12, p[1] + (q[1] - p[1]) * k / 12)
                    pygame.draw.circle(ebene, f, m, r * B * (1 - 0.35 * k / 12) + zusatz)

    if spezial == "fluegel":
        federn((250, 252, 255), (0.44, 0.50, 0.30, 0.15, 0.085), (0.42, 0.52, 0.17, 0.24, 0.08), (0.42, 0.54, 0.12, 0.38, 0.07))
    elif spezial == "giftig":
        for x, y, r in ((0.32, 0.45, 0.075), (0.5, 0.36, 0.06), (0.46, 0.6, 0.065), (0.64, 0.5, 0.055), (0.22, 0.6, 0.05)):
            pygame.draw.circle(ebene, (150, 60, 200), (int(x * B), int(y * H)), int(r * B))
            pygame.draw.circle(ebene, (255, 224, 60), (int(x * B), int(y * H)), int(r * B * 0.55))
    elif spezial == "amphibisch":
        federn((70, 176, 206), (0.40, 0.36, 0.30, 0.16, 0.06), (0.44, 0.34, 0.42, 0.10, 0.065), (0.50, 0.34, 0.55, 0.14, 0.06))
    elif spezial == "gefraessig":
        form([(0.30, 0.02), (0.14, 0.40), (0.26, 0.38), (0.18, 0.72), (0.44, 0.28), (0.31, 0.30), (0.42, 0.02)], (255, 206, 50))
    elif spezial == "rudel":
        form([(0.56, 0.50), (0.84, 0.50), (0.78, 0.62), (0.70, 0.80), (0.62, 0.62)], (214, 60, 52))
    elif spezial == "allesfresser":
        form([(0.60, 0.78), (0.72, 0.56), (0.94, 0.56), (0.86, 0.76)], (112, 186, 74))
        pygame.draw.line(ebene, rand, (0.62 * B, 0.77 * H), (0.90 * B, 0.59 * H), dick)
    elif spezial == "symbiose":
        mx, my, r = 0.62 * B, 0.13 * H, 0.09 * B
        for k in range(5):
            a = k * math.tau / 5
            pygame.draw.circle(ebene, (246, 140, 176), (int(mx + r * math.cos(a)), int(my + r * math.sin(a))), int(r * 0.75))
        pygame.draw.circle(ebene, (255, 220, 80), (int(mx), int(my)), int(r * 0.65))
    ebene = pygame.transform.smoothscale(ebene, (b, h))
    if spezial == "giftig":  # Flecken nur auf dem Koerper
        maske = pygame.mask.from_surface(bild, 120).to_surface(setcolor=(255, 255, 255, 255), unsetcolor=(255, 255, 255, 0))
        ebene.blit(maske, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    neu = pygame.Surface((b, h), pygame.SRCALPHA)
    neu.blit(bild, (0, 0))
    neu.blit(ebene, (0, 0))
    return neu


class Tierbilder:
    """Skalierte, gespiegelte und eingefaerbte Tierbilder, nach Bedarf erzeugt und gemerkt."""

    def __init__(self, bilder):
        self.original = {name: (bild, groesse) for name, (bild, _, groesse) in bilder.items()}
        self.gefaerbt = {}
        self.fertig = {}

    def holen(self, art, fliegt, vorsilbe, breite, gespiegelt, krank=False, spezial=None):
        name = art + "FLG" if fliegt and art + "FLG" in self.original else art
        breite = max(6, int(breite))
        breite += breite % 2  # nur gerade Breiten: weniger verschiedene Bilder beim Zoomen
        schluessel = (name, vorsilbe, breite, gespiegelt, krank, spezial)
        if schluessel not in self.fertig:
            if len(self.fertig) > 1500:
                self.fertig.clear()
            basis = self.gefaerbt.get((name, vorsilbe))
            if basis is None:
                basis = self.gefaerbt[(name, vorsilbe)] = _einfaerben(self.original[name][0], vorsilbe)
            bild = pygame.transform.smoothscale(basis, (breite, max(4, breite * basis.get_height() // basis.get_width())))
            if krank:
                bild.fill((190, 235, 150, 255), special_flags=pygame.BLEND_RGBA_MULT)
            if spezial in MERKMALE:
                bild = merkmalMalen(bild, spezial)
            self.fertig[schluessel] = pygame.transform.flip(bild, True, False) if gespiegelt else bild
        return self.fertig[schluessel]

    def grundbreite(self, art):
        return self.original[art][1][0]


@functools.lru_cache(maxsize=400)
def weicheEllipse(breite, hoehe, farbe):
    """Halbtransparente Ellipse (Schatten, Spielerfarbe). farbe mit Alpha."""
    flaeche = pygame.Surface((breite, hoehe), pygame.SRCALPHA)
    pygame.draw.ellipse(flaeche, farbe, flaeche.get_rect())
    return flaeche


class Kartenlupe:
    """Liefert vergroesserte Ausschnitte einer Karte. Beim Hineinzoomen kommen sie aus einer feiner gemalten Fassung der Insel
    (name_gross.jpg), die stueckweise in die Jahreszeit umgefaerbt wird. Was sich im Spiel am Gelaende aendert, wird auch
    dort aufgemalt. Inseln ohne feine Fassung werden vergroessert; scale2x verdoppelt dabei die Kanten, ohne sie zu verwischen.
    Beides ist teuer, deshalb werden die Stuecke gemerkt; beim Verschieben fehlen nur wenige neue."""
    STUECK = 128    # Kantenlaenge eines Stuecks in Kartenpixeln
    RAND = 4        # so viele Pixel rundherum mitrechnen, damit zwischen den Stuecken keine Naht entsteht
    MERKEN = 120

    def __init__(self, fein=None, kartenbreite=1):
        self.stuecke = {}
        self.vollstaendig = True
        self.fein = fein
        self.feinheit = fein.get_width() // kartenbreite if fein else 0
        self.flecken = None     # Rauschen fuer die Jahreszeiten, so gross wie die Karte
        self.malereien = []     # was sich im Spiel am Gelaende geaendert hat, in dieser Reihenfolge (siehe Malerei)

    def leeren(self):
        self.stuecke.clear()

    def _vergroessert(self, bild, kern, f):
        """kern aus der normalen Karte, f-fach vergroessert."""
        weit = kern.inflate(2 * self.RAND, 2 * self.RAND).clip(bild.get_rect())
        teil = bild.subsurface(weit)
        for _ in range(1 if f == 2 else 2):
            teil = pygame.transform.box_blur(pygame.transform.scale2x(teil), 1)
        if f == 3:
            teil = pygame.transform.smoothscale(teil, (weit.w * f, weit.h * f))
        return teil.subsurface(((kern.x - weit.x) * f, (kern.y - weit.y) * f, kern.w * f, kern.h * f)).copy()

    def _stueck(self, bild, f, saison, sx, sy):
        schluessel = (bild, f, sx, sy)
        teil = self.stuecke.pop(schluessel, None)
        if teil is None:
            kern = pygame.Rect(sx * self.STUECK, sy * self.STUECK, self.STUECK, self.STUECK).clip(bild.get_rect())
            if self.fein is None:
                teil = self._vergroessert(bild, kern, f)
            else:
                teil = self._ausFein(bild, kern, f, saison)
            while len(self.stuecke) >= self.MERKEN:
                del self.stuecke[next(iter(self.stuecke))]
        self.stuecke[schluessel] = teil  # zuletzt benutzte stehen hinten
        return teil

    def _ausFein(self, bild, kern, f, saison):
        g = self.feinheit
        teil = self.fein.subsurface((kern.x * g, kern.y * g, kern.w * g, kern.h * g))
        groesse = (kern.w * f, kern.h * f)
        teil = pygame.transform.smoothscale(teil, groesse) if f != g else teil
        if self.flecken is None:
            self.flecken = pygame.transform.smoothscale(_saisonflecken(), bild.get_size())
        teil = saisonbild(teil, pygame.transform.smoothscale(self.flecken.subsurface(kern), groesse), saison)
        unberuehrt = None
        for m in self.malereien:
            if m.rect.colliderect(kern):
                unberuehrt = unberuehrt or teil.copy()
                m.malen(teil, saison, f, kern.topleft, unberuehrt)
        return teil

    def ausschnitt(self, bild, rect, faktor, saison=0, frist=None):
        """rect: ganze Kartenpixel, ganz auf der Karte. frist: so viele Sekunden lang werden neue Stuecke gerechnet, damit das
        Bild nicht ruckelt; der Rest ist erst einmal unscharf, und self.vollstaendig ist False."""
        ende = None if frist is None else time.perf_counter() + frist
        self.vollstaendig = True
        ziel = (max(1, round(rect.w * faktor)), max(1, round(rect.h * faktor)))
        if ziel == rect.size:
            return bild.subsurface(rect).copy()
        if faktor <= 1.2:
            return pygame.transform.smoothscale(bild.subsurface(rect), ziel)
        f = 2 if faktor <= 2.4 else self.feinheit or 4
        neue = 0
        k = self.STUECK
        gross = pygame.Surface((rect.w * f, rect.h * f), 0, bild)
        for sx in range(rect.left // k, (rect.right - 1) // k + 1):
            for sy in range(rect.top // k, (rect.bottom - 1) // k + 1):
                ort = ((sx * k - rect.x) * f, (sy * k - rect.y) * f)
                if ende is not None and (bild, f, sx, sy) not in self.stuecke and neue and time.perf_counter() > ende:
                    grob = pygame.Rect(sx * k, sy * k, k, k).clip(bild.get_rect())
                    gross.blit(pygame.transform.smoothscale(bild.subsurface(grob), (grob.w * f, grob.h * f)), ort)
                    self.vollstaendig = False
                    continue
                neue += (bild, f, sx, sy) not in self.stuecke  # mindestens eines pro Bild
                gross.blit(self._stueck(bild, f, saison, sx, sy), ort)
        return pygame.transform.smoothscale(gross, ziel)


def gelaendeflaeche(felder, farbe):
    """Flaeche in einer Farbe ueber den angegebenen Feldern, mit unregelmaessigem weichem Rand statt harter Kacheln.
    Sie ragt nirgends ueber die Felder hinaus, damit sich das Gelaende spaeter sauber zuruecksetzen laesst."""
    x0, y0 = min(x for x, _ in felder), min(y for _, y in felder)
    nx, ny = max(x for x, _ in felder) - x0 + 1, max(y for _, y in felder) - y0 + 1
    maske = np.zeros((16 * nx + 32, 16 * ny + 32), np.float32)
    for x, y in felder:
        maske[16 + 16 * (x - x0):32 + 16 * (x - x0), 16 + 16 * (y - y0):32 + 16 * (y - y0)] = 255
    grau = pygame.surfarray.make_surface(np.repeat(maske[:, :, None], 3, axis=2).astype(np.uint8))
    weich = pygame.surfarray.pixels3d(pygame.transform.gaussian_blur(grau, 9))[16:-16, 16:-16, 0].astype(np.float32)
    zufall = np.random.default_rng(nx * 31 + ny)
    grob = zufall.uniform(0, 255, (nx * 2 + 1, ny * 2 + 1)).astype(np.uint8)  # grobes Rauschen: wellige Kueste
    welle = pygame.transform.smoothscale(pygame.surfarray.make_surface(np.repeat(grob[:, :, None], 3, axis=2)), (16 * nx, 16 * ny))
    schwelle = 128 + pygame.surfarray.array3d(welle)[:, :, 0].astype(np.float32) * 0.22
    deckung = np.clip((weich - schwelle) / 14, 0, 1)
    rand = np.clip(1 - np.abs(weich - schwelle - 20) / 16, 0, 1)[:, :, None]  # etwas dunklerer Saum
    korn = zufall.normal(0, 3.5, (16 * nx, 16 * ny, 1))
    flaeche = pygame.Surface((16 * nx, 16 * ny), pygame.SRCALPHA)
    pygame.surfarray.pixels3d(flaeche)[:] = np.clip(np.array(farbe) * (1 - 0.16 * rand) + korn, 0, 255).astype(np.uint8)
    pygame.surfarray.pixels_alpha(flaeche)[:] = (255 * deckung * (maske[16:-16, 16:-16] > 0)).astype(np.uint8)
    return flaeche


class Malerei:
    """Geaendertes Gelaende (Biberdamm, Aufforstung, Flut, ...), das sich in jeder Vergroesserung auf die Karte malen laesst."""

    def __init__(self, felder, terrain):
        self.felder, self.terrain = felder, terrain
        x0, y0 = min(x for x, _ in felder), min(y for _, y in felder)
        x1, y1 = max(x for x, _ in felder) + 1, max(y for _, y in felder) + 1
        self.ecke = (16 * x0, 16 * y0)
        self.rect = pygame.Rect(16 * x0, 16 * y0, 16 * (x1 - x0), 16 * (y1 - y0)).inflate(24, 24)  # Baeume ragen etwas hinaus
        rng = random.Random(len(felder) + sum(x * 7 + y for x, y in felder))
        kreise = []
        if terrain is not None:
            menge = set(felder)
            innen = menge if terrain in (FOREST, WETLAND) else {
                (x, y) for x, y in felder if all((x + dx, y + dy) in menge for dx in (-1, 0, 1) for dy in (-1, 0, 1))}
            for x, y in felder:
                for _ in range(2 if (x, y) in innen else 0):
                    kreise.append((x * 16 + rng.randint(1, 15), y * 16 + rng.randint(1, 15), rng.randint(4, 7)))
        self.kreise = sorted(kreise, key=lambda k: k[1])

    def malen(self, bild, nr, s, ursprung, original):
        """bild zeigt die Karte ab ursprung (Kartenpixel) s-fach vergroessert in der Jahreszeit nr; original: dasselbe ohne Aenderungen."""
        ox, oy = ursprung
        felder, terrain = self.felder, self.terrain
        if terrain is None:
            for x, y in felder:
                r = ((x * 16 - ox) * s, (y * 16 - oy) * s, 16 * s, 16 * s)
                bild.blit(original, r, r)
            return
        farbe = GELAENDEFARBEN.get(terrain, (150, 150, 150))
        if nr == 3:
            farbe = mischfarbe(farbe, (236, 242, 250), 0.55 if terrain != COASTWATER else 0.2)
        elif nr == 2 and terrain in (FOREST, WETLAND):
            farbe = mischfarbe(farbe, (200, 140, 60), 0.45)
        flaeche = gelaendeflaeche(felder, farbe)
        if s > 1:
            flaeche = pygame.transform.smoothscale(flaeche, (flaeche.get_width() * s, flaeche.get_height() * s))
        bild.blit(flaeche, ((self.ecke[0] - ox) * s, (self.ecke[1] - oy) * s))
        tinte = (70, 56, 50)
        for x, y, r in self.kreise:
            x, y = (x - ox) * s, (y - oy) * s
            if terrain == FOREST:  # Baeume
                krone = [(78, 160, 84), (92, 172, 88), (208, 132, 56), (226, 236, 244)][nr]
                pygame.draw.rect(bild, (130, 92, 64), (x - s, y, 2 * s, 5 * s))
                pygame.draw.circle(bild, krone, (x, y - 2 * s), r * s)
                pygame.draw.circle(bild, tinte, (x, y - 2 * s), r * s, s)
            elif terrain == DESERT:  # Duenen
                pygame.draw.arc(bild, mischfarbe(farbe, (170, 120, 70), 0.6), (x - 7 * s, y - 3 * s, 14 * s, 7 * s), 0.3, 2.8, s)
            elif terrain == WETLAND:  # Tuempel, Schilf und Biberholz
                pygame.draw.ellipse(bild, (96, 168, 206) if nr != 3 else (190, 216, 234), (x - 5 * s, y - 2 * s, 11 * s, 6 * s))
                for dx in (-2 * s, s):
                    pygame.draw.line(bild, (70, 112, 60), (x + dx, y - s), (x + dx, y - 7 * s), s)
                    pygame.draw.line(bild, (124, 84, 54), (x + dx, y - 7 * s), (x + dx, y - 5 * s), 2 * s)
            else:  # Wellen
                pygame.draw.arc(bild, (200, 232, 246), (x - 5 * s, y - 2 * s, 11 * s, 6 * s), 0.4, 2.7, s)


@functools.lru_cache(maxsize=60)
def lichtschein(durchmesser, staerke):
    """Weicher warmer Schein fuer leuchtende Herden."""
    klein = pygame.Surface((64, 64), pygame.SRCALPHA)
    for r in range(32, 0, -1):
        pygame.draw.circle(klein, (255, 236, 140, int(staerke * (1 - r / 32) ** 1.3)), (32, 32), r)
    return pygame.transform.smoothscale(klein, (durchmesser, durchmesser))


@functools.lru_cache(maxsize=200)
def spielerRing(breite, hoehe, farbe):
    flaeche = pygame.Surface((breite, hoehe), pygame.SRCALPHA)
    pygame.draw.ellipse(flaeche, (*farbe, 80), flaeche.get_rect())
    pygame.draw.ellipse(flaeche, (*farbe, 235), flaeche.get_rect(), 2)
    return flaeche


def _wolkenschatten(breite, seed):
    rnd = random.Random(seed)
    klein = pygame.Surface((160, 96), pygame.SRCALPHA)
    klein.fill((20, 34, 60, 0))
    for _ in range(9):
        pygame.draw.circle(klein, (20, 34, 60, 46), (rnd.randint(40, 120), rnd.randint(34, 62)), rnd.randint(14, 28))
    klein = pygame.transform.gaussian_blur(klein, 7)
    return pygame.transform.smoothscale(klein, (breite, breite * 96 // 160))


class DarstellungMixin:
    # ---------------------------------------------------------------- Start
    def darstellungStart(self):
        """Nach dem Laden der Karte (self.mapPicture) aufrufen."""
        self.gruppen, self.gruppenAlt, self.verborgen, self.kopfzahlen = {}, {}, set(), {}
        self.nurSpieler = None      # Klick auf einen Namen in der Rangliste: nur dessen Herden zeigen
        self.miniBild = None
        self.saisonBilder = saisonkarten(self.mapPicture)
        self.originalBilder = [b.copy() for b in self.saisonBilder]
        self.saisonNr = 0
        self.meerfarben = [weicherRand(b) for b in self.saisonBilder]  # hinter der Karte geht das Meer nahtlos weiter
        self.mapPicture = self.saisonBilder[0]
        self.tierbilder = Tierbilder(self.origImages)
        self.formationen = {}
        self.richtung = {}           # Herden-ID -> schaut nach links?
        self.vegetation = None
        self.vegetationZeit = -10000
        self.wolken = [[random.random(), random.random(), _wolkenschatten(b, n), random.uniform(0.6, 1.2)]
                       for n, b in enumerate((520, 380, 640, 440))]
        rnd = random.Random(5)
        self.wetterTeile = [(rnd.random(), rnd.random(), rnd.uniform(0.6, 1.4), rnd.random() * 6.28) for _ in range(170)]
        # Glitzern auf dem Wasser, auch weit draussen: herausgezoomt ist rund um die Karte noch Meer zu sehen
        punkte = []
        mapw, maph = 16 * self.tilenbrx, 16 * self.tilenbry
        for _ in range(8 * 700 * max(1, self.tilenbrx // 60) ** 2):
            p = (rnd.uniform(-1.5 * mapw, 2.5 * mapw), rnd.uniform(-0.5 * maph, 1.5 * maph))
            draussen = not (4 <= p[0] < mapw - 4 and 4 <= p[1] < maph - 4)
            if draussen or SWIMIN[self.game.getTerrain(p)] > 0:
                punkte.append((*p, rnd.random() * 6.28))
        self.wasserpunkte = np.array(punkte)
        self.kartenlupe = Kartenlupe(feineKarte(self.mapNr), 16 * self.tilenbrx)
        self.mapzoomed = self.vegetationGross = None

    # ---------------------------------------------------------------- Karte
    def saisonWechseln(self):
        """Passende Karte zur Jahreszeit; das Zuschneiden passiert beim naechsten Zeichnen."""
        nr = self.game.jahreszeitIndex()
        if nr != self.saisonNr:
            self.saisonNr = nr
            self.mapPicture = self.saisonBilder[nr]
            self.karteNeuBreite = BARBREITE

    def vegetationBerechnen(self):
        """Kleines Bild (ein Pixel pro Feld): kahlgefressene Felder erdig, fruchtbare saftig gruen."""
        g = self.game
        maximum = np.maximum(g.pflanzenMaximum(), 1e-6)
        fuelle = np.clip(g.pflanzen / maximum, 0, 1)
        land = (g.terrainFoodRegen > 0.25) & ~self._wasserMaske()
        kahl = np.clip(1 - fuelle / 0.5, 0, 1) * land
        saftig = np.clip((g.boden - 1.08) * 1.6, 0, 1) * land * fuelle
        bild = pygame.Surface(kahl.shape, pygame.SRCALPHA)
        rgb = pygame.surfarray.pixels3d(bild)
        braun = np.array((150, 108, 66) if self.saisonNr != 3 else (150, 140, 132))
        rgb[:] = np.where((kahl > saftig)[..., None], braun, np.array((36, 128, 44)))
        del rgb
        alpha = pygame.surfarray.pixels_alpha(bild)
        alpha[:] = (np.maximum(kahl * 165, saftig * 120)).astype(np.uint8)
        del alpha
        self.vegetation = bild

    def _wasserMaske(self):
        if getattr(self, "_wasserStand", None) != self.game.gelaendeStand:
            self._wasserStand = self.game.gelaendeStand
            self._wasser = np.array([[SWIMIN[f["Terrain"][0]] > 0 for f in spalte] for spalte in self.game.tileMatrix])
        return self._wasser

    KARTENRAND = 80     # so viele Bildpunkte rund ums Bild sind schon fertig: beim Verschieben muss selten neu gerechnet werden

    def sichtbareKarte(self, rand, raster=1):
        """Sichtbarer Teil der Karte plus Rand (Bildpunkte), auf ganze Kartenpixel (bzw. raster) nach aussen gerundet."""
        z, (ox, oy) = self.zoomfaktor, self.posmap
        mapw, maph = self.mapPicture.get_size()
        x0, y0 = (max(0, math.floor((-o - rand) / z / raster) * raster) for o in (ox, oy))
        x1 = min(mapw, math.ceil((BARBREITE - ox + rand) / z / raster) * raster)
        y1 = min(maph, math.ceil((HOEHE - oy + rand) / z / raster) * raster)
        if rand and raster == 1:
            # Kanten dorthin legen, wo sie fast auf ganze Bildpunkte fallen: sonst springt die Karte beim Neurechnen etwas
            krumm = lambda v: abs(v * z - round(v * z))
            x0, y0 = (min(range(max(0, v - 9), v + 1), key=krumm) for v in (x0, y0))
            x1, y1 = (min(range(v, min(groesse, v + 9) + 1), key=krumm) for v, groesse in ((max(x0, x1), mapw), (max(y0, y1), maph)))
        return pygame.Rect(x0, y0, max(0, x1 - x0), max(0, y1 - y0))

    def karteAktualisieren(self):
        """Haelt den sichtbaren Teil der Karte und des Bewuchses vergroessert bereit. Neu gerechnet wird nur, wenn sich etwas
        geaendert hat oder das Bild ueber den vorbereiteten Rand hinausgeschoben wurde."""
        self.saisonWechseln()
        jetzt = pygame.time.get_ticks()
        z = self.zoomfaktor
        noetig = self.sichtbareKarte(0)
        neu = getattr(self, "karteNeuBreite", None) is not None  # gezoomt, verschoben oder bemalt
        self.karteNeuBreite = None
        if self.mapzoomed is None or neu and (self.mapzoomed[0] != (self.mapPicture, z) or not self.mapzoomed[1].contains(noetig)) \
                or not self.kartenlupe.vollstaendig:
            rect = self.sichtbareKarte(self.KARTENRAND)
            self.mapzoomed = ((self.mapPicture, z), rect, self.kartenlupe.ausschnitt(self.mapPicture, rect, z, self.saisonNr, frist=0.008))
        if jetzt - self.vegetationZeit > 500:
            self.vegetationZeit = jetzt
            self.vegetationBerechnen()
            self.vegetationGross = None
        if self.vegetation is not None and (self.vegetationGross is None or self.vegetationGross[0] != z
                                            or not self.vegetationGross[1].contains(noetig)):
            rect = self.sichtbareKarte(self.KARTENRAND, 16)
            teil = self.vegetation.subsurface((rect.x // 16, rect.y // 16, rect.w // 16, rect.h // 16))
            self.vegetationGross = (z, rect, pygame.transform.smoothscale(teil, (max(1, round(rect.w * z)), max(1, round(rect.h * z)))))

    def karteZeichnen(self):
        """Hintergrund, Karte und Wasserglitzern."""
        self.karteAktualisieren()
        _, rect, karte = self.mapzoomed
        # Der Kartenrand ist einfarbiges Meer, aber smoothscale macht es um eine Spur dunkler: genau die Farbe weiterfuehren
        self.screen.fill(karte.get_at((0, 0)) if rect.topleft == (0, 0) else self.meerfarben[self.saisonNr])
        t = pygame.time.get_ticks() / 1000
        z = self.zoomfaktor
        ox, oy = self.posmap
        clip = self.screen.get_clip()
        self.screen.set_clip((0, 0, BARBREITE, HOEHE))
        for ebene in (self.mapzoomed, self.vegetationGross):
            if ebene is not None:
                self.screen.blit(ebene[2], (ox + round(ebene[1].x * z), oy + round(ebene[1].y * z)))
        # weit herausgezoomt glitzern weniger Punkte, sonst wird das Meer weiss
        punkte = self.wasserpunkte[:int(len(self.wasserpunkte) * min(1, max(0.15, z)))]
        if len(punkte):
            phase = punkte[:, 2]
            glanz = np.sin(t * 1.3 + phase)
            sx, sy = punkte[:, 0] * z + ox + 3 * np.sin(t + phase), punkte[:, 1] * z + oy
            sichtbar = (glanz > 0.55) & (sx >= 0) & (sx < BARBREITE) & (sy >= 0) & (sy < HOEHE)
            b = max(2, int(5 * z))
            for x, y, g in zip(sx[sichtbar].astype(int).tolist(), sy[sichtbar].astype(int).tolist(), glanz[sichtbar].tolist()):
                w = int(b * (g - 0.4) * 1.6) + 1
                pygame.draw.line(self.screen, (214, 238, 250), (x - w, y), (x + w, y), 1 if z < 1.6 else 2)
        self.screen.set_clip(clip)

    # ---------------------------------------------------------------- Wo geht es einer Art gut?
    def eignungBerechnen(self, art):
        """Kleines Bild (vier Pixel pro Feld): gruen = Klima und Nahrung passen, dunkel = hier kann die Art nicht leben."""
        g, stats = self.game, ARTSTATS[art]
        nx, ny = self.tilenbrx, self.tilenbry
        if stats["HerbiV"]:
            nahrung = np.clip(g.pflanzen / 1.2, 0, 1)
        else:
            nahrung = np.zeros((nx, ny))
        for t in g.livingThings:  # Beute in der Naehe
            if t.desc in stats["Targets"] and t.alive:
                x, y = t.tile
                nahrung[max(0, x - 4):x + 5, max(0, y - 4):y + 5] += min(1, t.popGroesse / 20) * (0.35 if stats["HerbiV"] else 0.8)
        nahrung = np.clip(nahrung / max(0.3, float(nahrung.max())), 0, 1)  # die besten Stellen leuchten immer deutlich
        if stats.get("Aasfresser"):
            nahrung = np.maximum(nahrung, 0.6)
        klima, gueltig = {}, {}
        for terrain in TEMP:
            abweichung = (g.getTemp(terrain, (0, 0)) - stats["OptimalTemp"]) / stats["Temprange"]
            klima[terrain] = math.exp(-abweichung ** 2 / 2)
            erlaubt = stats["ValidTerrains"]
            gueltig[terrain] = (erlaubt == "all" or terrain in erlaubt) and SWIMIN[terrain] <= stats["Swim"]
        rand = lambda x, y: min(1.0, (min(x, nx - 1 - x, y, ny - 1 - y) + 0.4) / 5)  # zum Kartenrand hin ausblenden
        bild = pygame.Surface((2 * nx, 2 * ny), pygame.SRCALPHA)
        for x in range(nx):
            for y in range(ny):
                for k, terrain in enumerate(g.tileMatrix[x][y]["Terrain"]):
                    if gueltig[terrain]:
                        gut = klima[terrain] * (0.25 + 0.75 * nahrung[x, y])
                        farbe = (70, 235, 90, int(150 * max(0.0, gut - 0.2) / 0.8)) if gut > 0.2 else (40, 30, 40, 60)
                    else:
                        farbe = (30, 24, 40, 120)
                    bild.set_at((2 * x + k % 2, 2 * y + k // 2), (*farbe[:3], int(farbe[3] * rand(x, y))))
        return bild

    def eignungZeichnen(self, art):
        schluessel = (art, self.game.frames // (3 * FPSGAME), len(self.game.livingThings))
        if getattr(self, "eignung", (None,))[0] != schluessel:
            self.eignung = (schluessel, self.eignungBerechnen(art))
        lage = (schluessel, self.posmap, self.zoomfaktor)
        if getattr(self, "eignungBild", (None,))[0] != lage:
            klein, f = self.eignung[1], 8 * self.zoomfaktor
            x0, y0 = max(0, int(-self.posmap[0] // f)), max(0, int(-self.posmap[1] // f))
            x1 = min(klein.get_width(), int((BARBREITE - self.posmap[0]) // f) + 2)
            y1 = min(klein.get_height(), int((HOEHE - self.posmap[1]) // f) + 2)
            if x1 <= x0 or y1 <= y0:
                return
            gross = pygame.transform.smoothscale(klein.subsurface((x0, y0, x1 - x0, y1 - y0)), (int((x1 - x0) * f), int((y1 - y0) * f)))
            self.eignungBild = (lage, gross, (int(self.posmap[0] + x0 * f), int(self.posmap[1] + y0 * f)))
        self.screen.blit(self.eignungBild[1], self.eignungBild[2])

    # ---------------------------------------------------------------- Gelaende neu bemalen
    def gelaendeNachmalen(self):
        """Nach dem Laden eines Spielstands: alles bemalen, was sich seit Spielbeginn geaendert hat."""
        from gameclass import getTileTerrainAndSet
        geaendert = {}
        for x in range(self.tilenbrx):
            for y in range(self.tilenbry):
                jetzt = self.game.tileMatrix[x][y]["Terrain"]
                if jetzt[0] in GELAENDEFARBEN and len(set(jetzt)) == 1 and list(jetzt) != list(getTileTerrainAndSet(self.game.mapFile, (x, y))):
                    geaendert.setdefault(jetzt[0], []).append((x, y))
        for terrain, felder in geaendert.items():
            self.gelaendeMalen(felder, terrain)

    def gelaendeMalen(self, felder, terrain):
        """Bemalt geaenderte Felder in allen vier Jahreszeiten; terrain None = urspruengliches Gelaende."""
        malerei = Malerei([tuple(f) for f in felder], terrain)
        for nr, bild in enumerate(self.saisonBilder):
            malerei.malen(bild, nr, 1, (0, 0), self.originalBilder[nr])
        self.kartenlupe.malereien.append(malerei)
        self.kartenlupe.leeren()
        self.mapzoomed = None
        self.karteNeuBreite = BARBREITE

    # ---------------------------------------------------------------- Herden
    def spriteBreite(self, art, zusatz=1.0):
        """Tiere wachsen beim Zoomen etwas langsamer als die Karte, damit man sie auch von weitem erkennt."""
        return self.tierbilder.grundbreite(art) * 1.12 * self.zoomfaktor ** 0.78 * zusatz

    def tierInfo(self, obj):
        """(Unterart, Gene, krank, Winkel, versteckt, Spezialform)."""
        return obj.unterart, obj.gene, obj.istKrank(), obj.angle, obj.istVersteckt(), obj.spezial

    def formation(self, herdenId, anzahl):
        """Feste Plaetze der gezeichneten Tiere rund um die Herdenmitte: (dx, dy, Phase)."""
        plaetze = self.formationen.get(herdenId)
        if plaetze is None:
            rnd = random.Random(herdenId)
            dreh = rnd.random() * 6.28
            plaetze = [(0, 0, rnd.random() * 6)] + [
                ((0.75 + 0.12 * k) * math.cos(dreh + k * 2.4), 0.62 * (0.75 + 0.12 * k) * math.sin(dreh + k * 2.4), rnd.random() * 6)
                for k in range(6)]
            self.formationen[herdenId] = plaetze
        return plaetze[:anzahl]

    # ---------------------------------------------------------------- Uebersicht: Gruppen und Minikarte
    GRUPPE_AB = 60          # so viele Herden duerfen einzeln stehen, danach werden benachbarte zusammengefasst
    GRUPPE_RADIUS = 38      # Bildpunkte; wer dabei ist, bleibt bis zum 1,5-fachen Abstand

    def gruppieren(self):
        """Benachbarte Herden derselben Art, Form und Seite werden als eine Gruppe mit Kopfzahl gezeichnet.
        Setzt self.gruppen {Herde: [Tiere, Herden]} und self.verborgen (Herden, die in einer Gruppe stecken)."""
        self.gruppen, self.verborgen = {}, set()
        if len(self.gameInfo) < self.GRUPPE_AB:
            self.gruppenAlt = {}
            return
        auswahl, anfuehrer, neu = self.auswahlId, {}, {}
        grund = self.GRUPPE_RADIUS * min(3.2, max(1.0, len(self.gameInfo) / 80))  # je voller die Insel, desto groesser die Gruppen
        for obj in self.gameInfo:  # die Reihenfolge ist fest, also bleiben auch die Anfuehrerinnen dieselben
            herdenId = self.getId(obj)
            unterart, _, _, _, versteckt, spezial = self.tierInfo(obj)
            if versteckt or herdenId == auswahl:
                continue
            x, y = self.getScreenPos(self.getPos(obj))
            gruppe = anfuehrer.setdefault((self.getDesc(obj), self.getPlayer(obj), unterart, spezial), [])
            for vorne, vx, vy in gruppe:
                radius = grund * (1.5 if self.gruppenAlt.get(herdenId) == vorne else 1)
                if abs(x - vx) < radius and abs(y - vy) < radius:
                    self.gruppen[vorne][0] += self.getAnzahl(obj)
                    self.gruppen[vorne][1] += 1
                    self.verborgen.add(herdenId)
                    neu[herdenId] = vorne
                    break
            else:
                gruppe.append((herdenId, x, y))
                self.gruppen[herdenId] = [self.getAnzahl(obj), 1]
        self.gruppenAlt = neu

    def minikarteRect(self):
        """Nur wenn die Insel nicht ganz ins Bild passt."""
        mapw, maph = self.mapPicture.get_size()
        if mapw * self.zoomfaktor <= BARBREITE * 1.5 and maph * self.zoomfaktor <= HOEHE * 1.5:
            return None
        w = 170
        h = int(w * maph / mapw)
        unten = 104 if self.zugpause else 52  # im Zug steht darunter die Hinweisleiste
        return pygame.Rect(16, HOEHE - unten - h, w, h)

    def minikarteZeichnen(self):
        rect = self.minikarteRect()
        if rect is None:
            return
        if self.miniBild is None or self.miniBild[0] != (self.mapPicture, rect.size):
            self.miniBild = ((self.mapPicture, rect.size), pygame.transform.smoothscale(self.mapPicture, rect.size))
        self.screen.blit(self.miniBild[1], rect)
        f = rect.width / self.mapPicture.get_width()
        for obj in self.gameInfo:
            spieler = self.getPlayer(obj)
            if spieler >= 0 and self.nurSpieler in (None, spieler):
                x, y = self.getPos(obj)
                self.screen.fill(FARBENSPIELER[spieler], (rect.left + int(x * f) - 1, rect.top + int(y * f) - 1, 3, 3))
        ecke, weite = self.getMapPos((0, 0)), (BARBREITE / self.zoomfaktor, HOEHE / self.zoomfaktor)
        sicht = pygame.Rect(rect.left + ecke[0] * f, rect.top + ecke[1] * f, weite[0] * f, weite[1] * f).clip(rect)
        pygame.draw.rect(self.screen, (255, 255, 255), sicht, 2)
        pygame.draw.rect(self.screen, TINTE, rect.inflate(6, 6), 3, border_radius=6)

    def minikarteKlick(self, pos):
        """Springt an die angeklickte Stelle. True, wenn der Klick der Minikarte galt."""
        rect = self.minikarteRect()
        if rect is None or not rect.collidepoint(pos):
            return False
        f = self.mapPicture.get_width() / rect.width
        self.zeigeStelle(((pos[0] - rect.left) * f, (pos[1] - rect.top) * f))
        return True

    def zeigeStelle(self, mapPos):
        """Schiebt die Karte so, dass diese Stelle in der Mitte liegt."""
        x, y = mapPos
        self.posmap = self.kartenGrenze((BARBREITE // 2 - x * self.zoomfaktor, HOEHE // 2 - y * self.zoomfaktor), BARBREITE)
        self.karteNeuBreite = BARBREITE

    def kopfzahlZeichnen(self, x, y, anzahl, spieler):
        schluessel = (int(anzahl), spieler)
        bild = self.kopfzahlen.get(schluessel)
        if bild is None:
            if len(self.kopfzahlen) > 600:
                self.kopfzahlen.clear()
            text = FONT4.render("%i" % anzahl, 1, (255, 255, 255))
            bild = pygame.Surface((text.get_width() + 12, 19), pygame.SRCALPHA)
            pygame.draw.rect(bild, FARBENSPIELER[spieler] if spieler >= 0 else (110, 100, 92), bild.get_rect(), border_radius=9)
            pygame.draw.rect(bild, (40, 30, 26), bild.get_rect(), 1, border_radius=9)
            bild.blit(text, text.get_rect(center=(bild.get_width() // 2, 9)))
            self.kopfzahlen[schluessel] = bild
        self.screen.blit(bild, bild.get_rect(center=(x, y)))

    def herdenZeichnen(self, sichtbreite):
        jetzt = pygame.time.get_ticks()
        t = jetzt / 1000
        z = self.zoomfaktor
        gesehen = set()
        self.baueZeichnen(sichtbreite)
        self.schutzZeichnen()
        self.aasZeichnen(sichtbreite)
        nacht = self.game.istNacht()
        self.gruppieren()
        zahlen = []
        zeichnen = []  # (y, Bild, x, y oben) - von hinten nach vorne
        rand = 60 * max(1, z)
        for obj in self.gameInfo:
            art, pos, anzahl, herdenId, spieler = (self.getDesc(obj), self.getPos(obj), self.getAnzahl(obj), self.getId(obj),
                                                   self.getPlayer(obj))
            gesehen.add(herdenId)
            self.gesTiere += anzahl
            self.partikelErzeugen(obj, herdenId, pos, anzahl, jetzt)
            x, y = self.getScreenPos(pos)
            if not (-rand < x < sichtbreite + rand and -rand < y < HOEHE + rand):
                continue
            if herdenId in self.verborgen:
                continue
            if self.nurSpieler not in (None, spieler):  # ausgeblendet: nur ein Punkt
                pygame.draw.circle(self.screen, FARBENSPIELER[spieler] if spieler >= 0 else (120, 112, 104), (x, y), 3)
                continue
            anzahl, herden = self.gruppen.get(herdenId, (anzahl, 1))
            unterart, gene, krank, winkel, versteckt, spezial = self.tierInfo(obj)
            if versteckt:
                continue  # im Bau sind nur die Augen zu sehen (baueZeichnen)
            fliegt = self.isFlying(obj)
            schlaeft = obj.schlaeft()
            bewegt = not schlaeft and obj.getRealSpeed() > 0.5
            cosinus = math.cos(math.radians(winkel))
            if abs(cosinus) > 0.25:  # sonst flackert die Blickrichtung bei senkrechter Bewegung
                self.richtung[herdenId] = cosinus < 0
            links = self.richtung.get(herdenId, False)
            startpop = TIERSTARTPOP[art]
            gezeigt = min(7 if len(self.gameInfo) < 120 else 4 if len(self.gameInfo) < 180 else 3, max(1, round(math.sqrt(anzahl / startpop) * 2.3))) if anzahl > 1 else 1
            # auf der vollen Insel treten fremde Herden zurueck: weniger und kleinere Tiere, damit man die eigenen findet
            fremd = spieler != self.eigeneSpielerNr() and len(self.gameInfo) > (self.GRUPPE_AB if spieler == -1 else 110)
            gezeigt = min(gezeigt, 2) if fremd and len(self.gameInfo) > 110 and herdenId != self.auswahlId else gezeigt
            breite = self.spriteBreite(art, (0.78 if fremd else 1) * (1 + 0.085 * gene[oekologie.GROESSE]) * (0.86 if gezeigt > 2 else 1)
                                       * (1.35 if spezial == "riese" else 1))
            bild = self.tierbilder.holen(art, fliegt, unterart, breite, links, krank, spezial)
            bw, bh = bild.get_size()
            streuung = breite * (0.55 + 0.1 * gezeigt)
            if spieler != -1 and self.zeigeSpieler:
                rw, rh = int(2.1 * streuung + bw * 0.7) if gezeigt > 1 else int(bw * 1.35), 0
                rh = max(8, int(rw * 0.56))
                rw, rh = rw // 3 * 3, rh // 3 * 3  # wenige verschiedene Groessen
                self.screen.blit(spielerRing(max(9, rw), max(6, rh), FARBENSPIELER[spieler]),
                                 (x - rw // 2, y - rh // 2 + int(bh * 0.28)))
            if spezial == "leuchtend":  # nachts weithin sichtbar
                d = int((2.2 * streuung + 2.0 * bw) * (1 + 0.05 * math.sin(t * 2 + herdenId))) // 4 * 4 + 4
                self.screen.blit(lichtschein(d, 110 if nacht else 50), (x - d // 2, y - d // 2))
            # voll: Kopfzahlen nur fuer die eigenen Herden und die unter der Maus
            if herden > 1 and spieler != -1 and (len(self.gameInfo) < 110 or spieler == self.eigeneSpielerNr()
                                                 or math.dist((x, y), self.mauspos) < 60):
                zahlen.append((x, y + bh * 0.62 + 6, anzahl, spieler))
            imWasser = art in WASSERTIERE and art != "Krabbe"
            for dx, dy, phase in self.formation(herdenId, gezeigt):
                px = x + dx * streuung + (math.sin(t * 0.7 + phase) * 0.12 * streuung if bewegt else 0)
                py = y + dy * streuung
                takt = t * (9 if bw < 40 else 7) + phase
                if fliegt:
                    hoehe = (10 + 3 * math.sin(takt * 0.9)) * z ** 0.7
                elif imWasser:
                    hoehe = 1.6 * math.sin(takt * 0.35) * z
                else:
                    hoehe = abs(math.sin(takt)) * 3.2 * z ** 0.8 if bewegt else 0
                if not imWasser:
                    sb = int(bw * (0.55 if fliegt else 0.7)) // 2 * 2 + 2
                    self.screen.blit(weicheEllipse(sb, max(3, sb // 3), (20, 26, 30, 62)), (px - sb // 2, py + bh * 0.36))
                zeichnen.append((py, bild, px - bw / 2, py - bh / 2 - hoehe))
            if spezial == "kinderreich":  # Jungtiere wuseln um die Herde
                jung = self.tierbilder.holen(art, fliegt, unterart, breite * 0.55, not links, krank)
                for k in range(3):
                    a = t * 0.8 + k * 2.1 + herdenId
                    px, py = x + math.cos(a) * streuung * 1.25, y + math.sin(a) * streuung * 0.75
                    zeichnen.append((py, jung, px - jung.get_width() / 2, py - jung.get_height() / 2
                                     - abs(math.sin(t * 11 + k)) * 3 * z ** 0.8))
            if schlaeft and int(t * 1.2 + herdenId) % 3 == 0:
                zeichnen.append((y + 1, FONT3B.render("z z", 1, (250, 250, 255)), x + bw * 0.3, y - bh))
            if krank:
                for k in range(3):
                    p = (t * 0.9 + k / 3 + herdenId * 0.37) % 1
                    pygame.draw.circle(self.screen, (140, 200, 70), (int(x + (k - 1) * bw * 0.4), int(y - bh * 0.5 - 14 * z * p)),
                                       max(2, int((3 - 2 * p) * z ** 0.6)))
        zeichnen.sort(key=lambda e: e[0])
        self.screen.blits([(bild, (px, py)) for _, bild, px, py in zeichnen], False)
        for zahl in zahlen:
            self.kopfzahlZeichnen(*zahl)
        if hasattr(self, "herdenZuletzt"):
            for herdenId in list(self.herdenZuletzt):
                if herdenId not in gesehen:  # Herde verschwunden: Rauchwolke
                    if herdenId not in self.game.vereinigt:
                        self.partikel.append({"typ": "rauch", "pos": self.herdenZuletzt[herdenId][1], "start": jetzt, "gross": True})
                    del self.herdenZuletzt[herdenId]
                    self.formationen.pop(herdenId, None)
                    self.richtung.pop(herdenId, None)
        self.partikelZeichnen(jetzt)

    def baueZeichnen(self, sichtbreite):
        """Baue als kleine Erdhuegel mit Loch; versteckt sich gerade jemand darin, schauen Augen heraus."""
        z = self.zoomfaktor
        versteckt = {tuple(map(int, t.getPos())) for t in self.gameInfo if t.istVersteckt()}
        if z < 0.8:
            return  # von weit weg waeren es nur braune Flecken
        for bau in self.game.baue:
            x, y = self.getScreenPos(bau["pos"])
            if not (-20 < x < sichtbreite + 20 and -20 < y < HOEHE + 20):
                continue
            w, h = max(8, int(13 * z)), max(5, int(8 * z))
            pygame.draw.ellipse(self.screen, (120, 86, 56), (x - w, y - h // 2 + 1, 2 * w, h + 2))
            pygame.draw.ellipse(self.screen, (166, 122, 80), (x - w, y - h // 2 - 1, 2 * w, h))
            pygame.draw.ellipse(self.screen, (40, 28, 20), (x - w // 2, y - h // 4, w, h // 2 + 2))
            if tuple(map(int, bau["pos"])) in versteckt:
                for dx in (-0.22, 0.22):
                    ex = int(x + dx * w)
                    pygame.draw.circle(self.screen, (255, 255, 230), (ex, y), max(2, int(1.8 * z)))
                    pygame.draw.circle(self.screen, (20, 20, 20), (ex, y), max(1, int(0.9 * z)))

    def schutzZeichnen(self):
        for s in self.game.schutzgebiete:
            r = s["rect"]
            x, y = self.getScreenPos((r.left * 16, r.top * 16))
            seite = int(r.width * 16 * self.zoomfaktor)
            flaeche = pygame.Surface((seite, seite), pygame.SRCALPHA)
            pygame.draw.rect(flaeche, (120, 220, 130, 46), flaeche.get_rect(), border_radius=18)
            pygame.draw.rect(flaeche, (90, 180, 100, 220), flaeche.get_rect(), 3, border_radius=18)
            self.screen.blit(flaeche, (x, y))
            rest = (s["bis"] - self.game.frames) // FPSGAME
            text = FONT4.render(("Schutzgebiet · %i s" if seite > 130 else "%i s") % rest, 1, (40, 90, 50))
            schild = text.get_rect(midbottom=(x + seite // 2, y + 2)).inflate(14, 4)
            pygame.draw.rect(self.screen, (232, 250, 224), schild, border_radius=8)
            self.screen.blit(text, text.get_rect(center=schild.center))

    def aasZeichnen(self, sichtbreite):
        """Kleine Knochen, wo Aas liegt."""
        z = self.zoomfaktor
        if z < 0.8:
            return
        g = max(2, int(3 * z ** 0.8))
        for tx, ty in self.game.aasFelder:
            x, y = self.getScreenPos((tx * 16 + 8, ty * 16 + 10))
            if 0 < x < sichtbreite and 0 < y < HOEHE:
                for farbe, d in (((120, 100, 90), g), ((246, 240, 226), max(1, g - 1))):
                    pygame.draw.line(self.screen, farbe, (x - g, y - g // 2), (x + g, y + g // 2), d)
                    for sx in (-1, 1):
                        pygame.draw.circle(self.screen, farbe, (x + sx * g, y + sx * g // 2), max(1, d // 2 + 1))

    # ---------------------------------------------------------------- Partikel
    def partikelErzeugen(self, obj, herdenId, pos, groesse, jetzt):
        """Geburten, Tode, Fressen und Bestaeuben werden zu kleinen Partikeln."""
        vorher = self.herdenZuletzt.get(herdenId)
        letzte = vorher[2] if vorher else jetzt
        if vorher is not None and jetzt - letzte > 900 and groesse != vorher[0]:
            self.partikel.append({"typ": "herz" if groesse > vorher[0] else "rauch", "pos": pos, "start": jetzt})
            letzte = jetzt
        if obj.basestats["HerbiV"] and obj.speedMultEssen < 1 and random.random() < 0.012:
            self.partikel.append({"typ": "pollen" if obj.desc == "Biene" else "kruemel", "pos": pos, "start": jetzt})
        self.herdenZuletzt[herdenId] = (groesse, pos, letzte)

    PARTIKELDAUER = {"herz": 1200, "rauch": 900, "kruemel": 600, "pollen": 1500}

    def partikelZeichnen(self, jetzt):
        dauer = self.PARTIKELDAUER
        self.partikel = [p for p in self.partikel[-260:] if jetzt - p["start"] < dauer[p["typ"]]]
        z = self.zoomfaktor
        for p in self.partikel:
            f = (jetzt - p["start"]) / dauer[p["typ"]]
            x, y = self.getScreenPos(p["pos"])
            if not (0 < x < BARBREITE and 0 < y < HOEHE):
                continue
            alpha = int(255 * (1 - f))
            if p["typ"] == "herz":
                r = max(2, int(2.6 * z ** 0.7))
                schicht = pygame.Surface((4 * r + 2, 4 * r + 2), pygame.SRCALPHA)
                pygame.draw.circle(schicht, (240, 90, 120, alpha), (r, r), r)
                pygame.draw.circle(schicht, (240, 90, 120, alpha), (3 * r, r), r)
                pygame.draw.polygon(schicht, (240, 90, 120, alpha), [(0, r + 1), (4 * r, r + 1), (2 * r, 4 * r)])
                self.screen.blit(schicht, (x - 2 * r, int(y - 12 * z - 20 * z * f) - r))
            elif p["typ"] == "rauch":
                r = int((4 + (12 if p.get("gross") else 6) * f) * z ** 0.8) + 1
                self.screen.blit(weicheEllipse(2 * r, 2 * r, (190, 184, 178, alpha // 32 * 16)), (x - r, int(y - 6 * z * f) - r))
            elif p["typ"] == "pollen":
                for k in range(4):
                    a = k * 1.6 + f * 2
                    pygame.draw.circle(self.screen, (255, 226, 90), (int(x + math.cos(a) * 14 * z * f), int(y + math.sin(a) * 9 * z * f)),
                                       max(1, int(1.6 * z ** 0.6)))
            else:
                for k in range(3):
                    pygame.draw.circle(self.screen, (120, 170, 70), (int(x + (k - 1) * 4 * z), int(y + 4 * z + 8 * z * f)), max(1, int(z)))

    # ---------------------------------------------------------------- Himmel: Wolken, Wetter, Licht
    def himmelZeichnen(self, breite):
        clip = self.screen.get_clip()
        self.screen.set_clip((0, 0, breite, HOEHE))
        t = pygame.time.get_ticks() / 1000
        for w in self.wolken:
            x = (w[0] * breite + t * 9 * w[3]) % (breite + 700) - 650
            self.screen.blit(w[2], (x, w[1] * HOEHE * 0.9 - 60))
        self.lichtZeichnen(breite)
        self.wetterZeichnen(breite, t)
        self.screen.set_clip(clip)

    def lichtZeichnen(self, breite):
        zeit = self.game.tageszeit()
        for (a, fa), (b, fb) in zip(LICHT, LICHT[1:]):
            if a <= zeit <= b:
                farbe = mischfarbe(fa, fb, (zeit - a) / (b - a))
                break
        if farbe != (255, 255, 255):
            self.screen.fill(farbe, (0, 0, breite, HOEHE), special_flags=pygame.BLEND_RGB_MULT)

    def wetterZeichnen(self, breite, t):
        """Regen (Regenzeit), Schnee im Winter, Blaetter im Herbst, Blueten im Fruehling, Gluehwuermchen in Sommernaechten."""
        regen = any(m.effectType == "REGEN" for m in self.game.modifiers)
        ort = lambda x, y, vx, vy: ((x * breite + vx * t) % breite, (y * HOEHE + vy * t) % HOEHE)
        if regen:
            for x, y, tempo, _ in self.wetterTeile:
                px, py = ort(x, y, -120 * tempo, 620 * tempo)
                pygame.draw.line(self.screen, (190, 216, 240), (px, py), (px - 4, py + 17 * tempo), 1)
        elif self.saisonNr == 3:
            for x, y, tempo, phase in self.wetterTeile:
                px, py = ort(x, y, 0, 42 * tempo)
                pygame.draw.circle(self.screen, (250, 252, 255), (int(px + 14 * math.sin(t * 0.8 + phase)), int(py)), int(1 + 1.6 * tempo))
        elif self.saisonNr in (0, 2):
            farben = ((255, 206, 220), (255, 246, 250)) if self.saisonNr == 0 else ((222, 130, 50), (196, 76, 46), (226, 184, 70))
            for n, (x, y, tempo, phase) in enumerate(self.wetterTeile[:26]):
                px, py = ort(x, y, 24 * tempo, 30 * tempo)
                w = 2 + 3 * abs(math.sin(t * 2 + phase))
                pygame.draw.ellipse(self.screen, farben[n % len(farben)], (px + 10 * math.sin(t + phase), py, w + 1, 4))
        elif self.game.istNacht():
            for x, y, tempo, phase in self.wetterTeile[:40]:
                if math.sin(t * 2.2 * tempo + phase) > 0.2:
                    px, py = ort(x, y, 6 * math.sin(phase), 5 * math.cos(phase))
                    pygame.draw.circle(self.screen, (236, 255, 130), (int(px), int(py)), 2)


TIERSTARTPOP = {}  # Art -> Startgroesse; fuellt client.py beim Start (vermeidet einen Import-Kreis)
