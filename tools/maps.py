"""Procedural island maps: a Tiled .tmx (terrain for the simulation) + a painted .png.

The .tmx uses the tileset names and terrain indices that gameclass/terrainstats expect:
every tile carries a "terrain" property "a,b,c,d" (indices into its tileset's terrain tuple).
"""
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from terrainstats import *  # noqa: E402,F403

TILE = 16

COLORS = {
    OCEAN: (78, 150, 206), COASTWATER: (112, 192, 218), BEACH: (244, 224, 166),
    COASTGRASS: (150, 206, 108), GREENFIELD: (136, 202, 98), DIRT: (204, 172, 120),
    STEPPE: (206, 208, 124), DESERT: (240, 206, 136), HILLS: (118, 178, 88),
    FOREST: (78, 154, 84), FOREST1: (98, 164, 86), RIVER: (100, 176, 226),
    RIVERBANK: (146, 204, 108), LOWMOUNTAINS: (166, 150, 134),
    HIGHMOUNTAIN: (138, 124, 120), SNOWYMOUNTAIN: (238, 242, 250),
}
WATER = {OCEAN, COASTWATER, RIVER}


def fbm(size, rng, cells=(3, 6, 12, 24, 48), amps=(1, .5, .25, .13, .07)):
    out = np.zeros((size, size), np.float32)
    for c, a in zip(cells, amps):
        g = Image.fromarray(rng.random((c + 1, c + 1)).astype(np.float32), "F")
        out += a * np.asarray(g.resize((size, size), Image.BICUBIC))
    out -= out.min()
    return out / out.max()


# Landschaftsstile fuer halb zufaellige Inseln (Zufallsinsel im Spiel): Form, Fluesse usw. bleiben zufaellig,
# der Stil verschiebt nur Wasseranteil, Hoehenstufen und Trockenheit.
STILE = {
    "Ausgewogen": {},
    "Viel Wasser": {"land": 0.62},
    "Gebirgig": {"berge": (0.42, 0.58, 0.74, 0.88)},
    "Trocken": {"trocken": (0.35, 0.62), "wald": 0.85},
    "Grün": {"trocken": (0.02, 0.10), "wald": 0.45},
}


def classify(px, rng, stil=None):
    stil = stil or {}
    yy, xx = np.mgrid[0:px, 0:px] / (px - 1) * 2 - 1
    dist = np.sqrt(xx ** 2 + yy ** 2) / math.sqrt(1.2)
    elev = fbm(px, rng) * 0.75 + 0.55 - dist ** 2 * 0.95
    moist = fbm(px, rng)
    kind = fbm(px, rng, cells=(5, 10, 20), amps=(1, .5, .25))
    rivn = fbm(px, rng, cells=(4, 8, 16), amps=(1, .4, .15))

    land = elev > np.quantile(elev, stil.get("land", 0.47))
    land = ndimage.binary_opening(land, iterations=3)
    land = ndimage.binary_fill_holes(land)
    lab, n = ndimage.label(land)  # drop tiny specks
    sizes = ndimage.sum(land, lab, range(1, n + 1))
    land = np.isin(lab, 1 + np.nonzero(sizes > (px / 40) ** 2)[0])

    to_water = ndimage.distance_transform_edt(land)
    to_land = ndimage.distance_transform_edt(~land)
    T = np.full((px, px), OCEAN, np.uint8)
    T[~land & (to_land < px / 50 + 18)] = COASTWATER

    le, lm = elev[land], moist[land]
    q = lambda a, p: np.quantile(a, p)
    wueste, steppe = stil.get("trocken", (0.15, 0.35))
    T[land & (moist < q(lm, wueste))] = DESERT
    T[land & (moist >= q(lm, wueste)) & (moist < q(lm, steppe))] = STEPPE
    T[land & (moist >= q(lm, steppe))] = GREENFIELD
    T[land & (moist >= q(lm, steppe)) & (kind > .78)] = DIRT
    forest = land & (moist > q(lm, stil.get("wald", .66)))
    T[forest & (kind <= .5)] = FOREST
    T[forest & (kind > .5)] = FOREST1
    huegel, mittel, hoch, schnee = stil.get("berge", (0.62, 0.76, 0.86, 0.94))
    T[land & (elev > q(le, huegel))] = HILLS
    T[land & (elev > q(le, mittel))] = LOWMOUNTAINS
    T[land & (elev > q(le, hoch))] = HIGHMOUNTAIN
    T[land & (elev > q(le, schnee))] = SNOWYMOUNTAIN

    river = land & (np.abs(rivn - .5) < .010) & (elev < q(le, .80)) & (to_water > 6)
    river = ndimage.binary_dilation(river, iterations=2)
    bank = ndimage.binary_dilation(river, iterations=10) & land & ~river \
        & np.isin(T, [GREENFIELD, STEPPE, DIRT, DESERT, HILLS, FOREST, FOREST1])
    T[bank] = RIVERBANK
    T[river] = RIVER

    T[land & (to_water < px / 120 + 8)] = COASTGRASS
    T[land & (to_water < px / 240 + 5)] = BEACH
    return T, elev, land, to_land


def tile_terrain(T, n):
    blocks = T.reshape(n, TILE, n, TILE).transpose(0, 2, 1, 3).reshape(n, n, TILE * TILE)
    counts = np.stack([(blocks == k).sum(-1) for k in range(16)], -1)
    return counts.argmax(-1)  # [row, col]


# ------------------------------------------------------------------ painting
def paint(T, elev, land, to_land, rng):
    px = T.shape[0]
    lut = np.array([COLORS[k] for k in range(16)], np.float32)
    img = lut[T]
    gy, gx = np.gradient(ndimage.gaussian_filter(elev, 3))
    shade = 1 + np.clip(-(gx + gy) * px * 0.9, -0.05, 0.05)
    shade[~land] = 1
    tex = fbm(px, rng, cells=(40, 80, 160), amps=(1, .6, .3)) * 0.08 + 0.96
    img = img * (shade * tex)[..., None]
    water = ~land
    foam = water & (to_land > 2.5) & (to_land < 5.5)
    img[foam] = img[foam] * 0.5 + 255 * 0.5
    for c in range(3):
        img[..., c] = ndimage.gaussian_filter(img[..., c], 1.0)
    coast = water & (to_land <= 2.2)
    img[coast] = (70, 104, 128)
    base = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB")

    S = 2  # draw decorations supersampled
    big = base.resize((px * S, px * S), Image.BILINEAR)
    d = ImageDraw.Draw(big)
    deco = []
    py_rng = random.Random(int(rng.integers(1 << 30)))

    def sample(kinds, spacing, prob=1.0):
        for y in range(spacing // 2, px, spacing):
            for x in range(spacing // 2, px, spacing):
                jx = x + py_rng.uniform(-spacing / 2.5, spacing / 2.5)
                jy = y + py_rng.uniform(-spacing / 2.5, spacing / 2.5)
                ix, iy = int(min(px - 1, max(0, jx))), int(min(px - 1, max(0, jy)))
                if T[iy, ix] in kinds and py_rng.random() < prob:
                    yield jx, jy, int(T[iy, ix])

    for x, y, k in sample({FOREST}, 9):
        deco.append((y, "tree", x))
    for x, y, k in sample({FOREST1}, 10):
        deco.append((y, "pine", x))
    for x, y, k in sample({LOWMOUNTAINS, HIGHMOUNTAIN, SNOWYMOUNTAIN}, 22):
        deco.append((y, "mount%d" % k, x))
    for x, y, k in sample({HILLS}, 15, 0.8):
        deco.append((y, "hill", x))
    for x, y, k in sample({DESERT}, 22, 0.5):
        deco.append((y, "cactus" if py_rng.random() < 0.4 else "dune", x))
    for x, y, k in sample({GREENFIELD, COASTGRASS, RIVERBANK}, 10, 0.35):
        deco.append((y, "flower", x))
    for x, y, k in sample({STEPPE, GREENFIELD, DIRT}, 13, 0.3):
        deco.append((y, "tuft", x))
    for x, y, k in sample({OCEAN}, 40, 0.5):
        deco.append((y, "wave", x))
    deco.sort()

    ink = (70, 56, 50)
    for y, what, x in deco:
        X, Y = x * S, y * S
        if what == "tree":
            r = py_rng.uniform(4.5, 6.2) * S
            g = py_rng.choice([(78, 160, 84), (92, 172, 88), (70, 148, 92)])
            d.ellipse((X - r, Y + r * .4, X + r, Y + r * 1.1), fill=(52, 110, 60))
            d.rectangle((X - S, Y, X + S, Y + r * .9), fill=(130, 92, 64))
            d.ellipse((X - r, Y - r * 1.3, X + r, Y + r * .5), fill=g, outline=ink, width=S)
            d.ellipse((X - r * .5, Y - r * 1.0, X - r * .05, Y - r * .6), fill=(150, 210, 130))
        elif what == "pine":
            h = py_rng.uniform(9, 12) * S
            w = h * .45
            d.ellipse((X - w, Y + h * .1, X + w, Y + h * .35), fill=(52, 110, 60))
            d.rectangle((X - S, Y, X + S, Y + h * .2), fill=(130, 92, 64))
            for k2, f in enumerate((1.0, 0.75)):
                top = Y - h * (0.9 - k2 * .3)
                d.polygon([(X, top), (X - w * f, Y + h * .05 - k2 * h * .3),
                           (X + w * f, Y + h * .05 - k2 * h * .3)],
                          fill=(84, 162, 102), outline=ink, width=S)
        elif what.startswith("mount"):
            k = int(what[5:])
            h = py_rng.uniform(10, 15) * S * (1.25 if k != LOWMOUNTAINS else 1)
            w = h * .8
            body = {LOWMOUNTAINS: (172, 156, 140), HIGHMOUNTAIN: (146, 132, 128),
                    SNOWYMOUNTAIN: (214, 222, 236)}[k]
            dark = tuple(int(v * .8) for v in body)
            d.polygon([(X, Y - h), (X - w, Y), (X + w, Y)], fill=body, outline=ink, width=S)
            d.polygon([(X, Y - h), (X + w, Y), (X + w * .1, Y)], fill=dark)
            d.line([(X, Y - h), (X + w, Y)], fill=ink, width=S)
            if k != LOWMOUNTAINS:
                cap = .45 if k == HIGHMOUNTAIN else .6
                d.polygon([(X, Y - h), (X - w * cap, Y - h * (1 - cap)), (X - w * cap * .3, Y - h * (1 - cap * .8)),
                           (X, Y - h * (1 - cap)), (X + w * cap * .4, Y - h * (1 - cap * .8)),
                           (X + w * cap, Y - h * (1 - cap))], fill=(252, 252, 255))
        elif what == "hill":
            r = py_rng.uniform(6, 8) * S
            d.chord((X - r, Y - r * .7, X + r, Y + r * .7), 180, 360, fill=(132, 192, 98))
            d.arc((X - r, Y - r * .7, X + r, Y + r * .7), 190, 350, fill=(80, 130, 70), width=S)
        elif what == "cactus":
            h = 7 * S
            col, w = (96, 160, 96), int(1.6 * S)
            d.line([(X, Y), (X, Y - h)], fill=col, width=2 * w)
            d.line([(X - 3 * S, Y - h * .7), (X - 3 * S, Y - h * .4), (X, Y - h * .4)], fill=col, width=w)
            d.line([(X + 3 * S, Y - h * .85), (X + 3 * S, Y - h * .55), (X, Y - h * .55)], fill=col, width=w)
        elif what == "dune":
            r = 8 * S
            d.arc((X - r, Y - r * .4, X + r, Y + r * .4), 200, 340, fill=(214, 172, 108), width=S)
        elif what == "flower":
            col = py_rng.choice([(255, 255, 255), (255, 220, 90), (250, 150, 180), (190, 160, 240)])
            r = 1.3 * S
            for ox, oy in ((-r, 0), (r, 0), (0, -r), (0, r)):
                d.ellipse((X + ox - r, Y + oy - r, X + ox + r, Y + oy + r), fill=col)
            d.ellipse((X - r * .7, Y - r * .7, X + r * .7, Y + r * .7), fill=(250, 200, 70))
        elif what == "tuft":
            c2 = (96, 150, 70)
            for dx in (-2, 0, 2):
                d.line([(X + dx * S * .6, Y), (X + dx * S, Y - 3 * S)], fill=c2, width=S)
        elif what == "wave":
            r = 5 * S
            for dx in (-r, r):
                d.arc((X + dx - r, Y - r * .5, X + dx + r, Y + r * .5), 200, 340,
                      fill=(150, 200, 236), width=S)
    return big.resize((px, px), Image.LANCZOS)


# ------------------------------------------------------------------ tmx
def write_tmx(path, terr):
    n = terr.shape[0]
    tilesets, gid_of, first = [], {}, 1
    for name, terrains in TERRAIN.items():
        tiles = "".join(
            f'  <tile id="{i}"><properties><property name="terrain" value="{i},{i},{i},{i}"/></properties></tile>\n'
            for i in range(len(terrains)))
        tilesets.append(
            f' <tileset firstgid="{first}" name="{name}" tilewidth="{TILE}" tileheight="{TILE}" '
            f'tilecount="{len(terrains)}" columns="{len(terrains)}">\n'
            f'  <image source="tiles_{name}.png" width="{TILE * len(terrains)}" height="{TILE}"/>\n'
            f'{tiles} </tileset>\n')
        for i, t in enumerate(terrains):
            gid_of[t] = first + i
        first += len(terrains)
        strip = Image.new("RGB", (TILE * len(terrains), TILE))
        for i, t in enumerate(terrains):
            strip.paste(COLORS[t], (i * TILE, 0, (i + 1) * TILE, TILE))
        strip.save(os.path.join(os.path.dirname(path), f"tiles_{name}.png"))
    rows = [",".join(str(gid_of[int(t)]) for t in row) for row in terr]
    data = ",\n".join(rows)
    xml = (f'<?xml version="1.0" encoding="UTF-8"?>\n'
           f'<map version="1.10" orientation="orthogonal" renderorder="right-down" width="{n}" '
           f'height="{n}" tilewidth="{TILE}" tileheight="{TILE}" infinite="0">\n'
           + "".join(tilesets) +
           f' <layer id="1" name="terrain" width="{n}" height="{n}">\n'
           f'  <data encoding="csv">\n{data}\n</data>\n </layer>\n</map>\n')
    with open(path, "w") as f:
        f.write(xml)


def make_map(out_dir, name, n_tiles, seed, stil=None):
    rng = np.random.default_rng(seed)
    T, elev, land, to_land = classify(n_tiles * TILE, rng, STILE.get(stil, {}) if isinstance(stil, str) else stil)
    write_tmx(os.path.join(out_dir, name + ".tmx"), tile_terrain(T, n_tiles))
    paint(T, elev, land, to_land, rng).save(os.path.join(out_dir, name + ".png"), optimize=True)
