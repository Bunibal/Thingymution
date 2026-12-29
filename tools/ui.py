"""Cards, buttons, side bar and the menu background."""
import math
import random

import numpy as np
from PIL import Image, ImageFilter

from art import Canvas, INK, WHITE, font
from sprites import ANIMALS, ICONS

CATEGORY = {  # frame colour, art-panel tint, label
    "land": ((126, 186, 96), (226, 242, 206), "Landtier"),
    "water": ((86, 156, 218), (212, 234, 250), "Wassertier"),
    "air": ((132, 190, 232), (226, 240, 252), "Flieger"),
    "mutation": ((174, 130, 210), (240, 228, 250), "Mutation"),
    "event": ((240, 160, 82), (252, 236, 214), "Umwelt"),
    "default": ((196, 176, 146), (246, 238, 222), "Karte"),
}

CARDS = {  # file name: (title, category, art key)
    "carddefault": ("Karte", "default", "icon:default"),
    "cardfalcon": ("Falke", "air", "falconflying"),
    "cardbird": ("Singvogel", "air", "singvogelflying"),
    "cardslug": ("Schnecke", "land", "slug"),
    "cardmouse": ("Maus", "land", "mouse"),
    "cardbug": ("Käfer", "land", "bug"),
    "cardfox": ("Fuchs", "land", "fox"),
    "cardrabbit": ("Kaninchen", "land", "rabbit"),
    "cardgoat": ("Ziege", "land", "goat"),
    "cardwolf": ("Wolf", "land", "wolf"),
    "carddoctorfish": ("Doktorfisch", "water", "doctorfish"),
    "cardcrab": ("Krabbe", "water", "crab"),
    "cardeel": ("Aal", "water", "eel"),
    "cardshark": ("Hai", "water", "shark"),
    "cardfrog": ("Frosch", "water", "frog"),
    "cardbee": ("Biene", "air", "bee"),
    "cardvulture": ("Geier", "air", "vultureflying"),
    "cardbear": ("Bär", "land", "bear"),
    "cardbeaver": ("Biber", "water", "beaver"),
    "cardevolution": ("Evolutionsschub", "mutation", "icon:evolution"),
    "cardgeneflow": ("Genfluss", "mutation", "icon:geneflow"),
    "cardrain": ("Regenzeit", "event", "icon:rain"),
    "cardreserve": ("Schutzgebiet", "event", "icon:reserve"),
    "cardplague": ("Seuche", "event", "icon:plague"),
    "cardgetfast": ("Tempo", "mutation", "icon:getfast"),
    "cardfitnessboost": ("Fitness", "mutation", "icon:fitnessboost"),
    "cardpowerboost": ("Kraft", "mutation", "icon:powerboost"),
    "cardgetintelligent": ("Grips", "mutation", "icon:getintelligent"),
    "cardgetflying": ("Flügel", "mutation", "icon:getflying"),
    "cardmutate": ("Mutiere", "mutation", "icon:mutate"),
    "cardmeteor": ("Meteorschauer", "event", "icon:meteor"),
    "cardheatwave": ("Hitzewelle", "event", "icon:heatwave"),
    "cardcoolwave": ("Kältewelle", "event", "icon:coolwave"),
    "cardgranade": ("Granate", "event", "icon:granade"),
    "cardforest": ("Aufforsten", "event", "icon:forest"),
    "carddrought": ("Dürre", "event", "icon:drought"),
    "cardflood": ("Überflutung", "event", "icon:flood"),
}


def art_image(key):
    if key.startswith("icon:"):
        return ICONS[key[5:]]()
    return ANIMALS[key]()


def card(title, category, art):
    frame, tint, label = CATEGORY[category]
    c = Canvas(200, 300, ss=3)
    c.rrect(4, 4, 196, 296, 18, frame, INK, 4)
    c.rrect(16, 16, 184, 196, 12, tint, INK, 2.5)
    rnd = random.Random(title)
    for _ in range(7):  # soft bokeh dots in the art panel
        x, y, r = rnd.uniform(30, 170), rnd.uniform(30, 180), rnd.uniform(6, 16)
        c.circle(x, y, r, (255, 255, 255, 110))
    c.ellipse(100, 176, 62, 10, (0, 0, 0, 30))
    img = art_image(art)
    w = 150 if img.width > img.height else 128
    c.paste(img, 100, 106, w)
    c.rrect(14, 206, 186, 252, 12, (252, 246, 232), INK, 2.5)
    size = 24 if len(title) < 11 else 19
    c.text(100, 230, title, size, INK)
    c.text(100, 274, label, 16, WHITE, stroke=2, stroke_fill=INK)
    return c.result()


def wood_button(w, h):
    c = Canvas(w, h, ss=4)
    c.rrect(1, 1, w - 1, h - 1, h / 2 - 1, (226, 176, 112), INK, 2.5)
    c.rrect(6, 4, w - 6, h / 2 - 1, h / 4, (240, 204, 150))
    return c.result()


def turn_badge():
    c = Canvas(200, 200, ss=3)
    c.circle(100, 100, 96, (70, 128, 106), INK, 4)
    c.circle(100, 100, 82, (92, 152, 124))
    c.ellipse(80, 60, 44, 24, (126, 184, 152))
    return c.result()


def stone():
    c = Canvas(50, 50, ss=6)
    c.ellipse(25, 27, 21, 18, (168, 162, 186), INK, 2.5)
    c.ellipse(19, 21, 8, 5, (214, 210, 228))
    c.poly([(36, 6), (38, 12), (44, 14), (38, 16), (36, 22), (34, 16), (28, 14), (34, 12)],
           (255, 236, 140))
    return c.result()


def side_bar():
    w, h = 320, 1080
    rng = np.random.default_rng(1)
    paper = np.ones((h, w, 3), np.float32) * (247, 238, 216)
    grain = np.asarray(Image.fromarray(rng.random((40, 8)).astype(np.float32), "F")
                       .resize((w, h), Image.BICUBIC))
    paper *= (0.96 + 0.05 * grain)[..., None]
    img = Image.fromarray(paper.clip(0, 255).astype(np.uint8)).convert("RGBA")
    c = Canvas(w, h, ss=2)
    c.img = img.resize((w * 2, h * 2))
    from PIL import ImageDraw
    c.d = ImageDraw.Draw(c.img, "RGBA")
    c.rrect(3, 3, w - 3, h - 3, 16, None, INK, 4)
    c.rrect(12, 12, w - 12, h - 12, 10, None, (196, 170, 130), 2)
    return c.result().convert("RGB")


def menu_background(sprites):
    W, H = 1920, 1080
    c = Canvas(W, H, ss=1)
    top, bottom = np.array((140, 196, 238)), np.array((255, 226, 196))
    t = np.linspace(0, 1, H)[:, None, None]
    sky = (top * (1 - t) + bottom * t) * np.ones((1, W, 1))
    c.img = Image.fromarray(sky.astype(np.uint8)).convert("RGBA")
    c.ss = 2
    c.img = c.img.resize((W * 2, H * 2))
    from PIL import ImageDraw
    c.d = ImageDraw.Draw(c.img, "RGBA")

    glow = Image.new("RGBA", c.img.size, (255, 236, 170, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((1450 * 2, 120 * 2, 1750 * 2, 420 * 2), fill=(255, 236, 170, 150))
    c.img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(80)))
    c.circle(1600, 270, 90, (255, 214, 102), INK, 4)
    c.arc(1600, 280, 36, 20, 160, INK, 5)
    c.circle(1570, 250, 8, INK)
    c.circle(1630, 250, 8, INK)
    c.blush(1552, 290, 14)
    c.blush(1648, 290, 14)

    rnd = random.Random(4)
    for cx, cy, s in ((240, 110, 0.9), (640, 470, 0.7), (1300, 520, 0.8), (1780, 540, 0.6)):
        for dx, dy, r in ((-60, 10, 40), (-15, -15, 55), (40, 0, 45), (80, 15, 32)):
            c.circle(cx + dx * s, cy + dy * s, r * s + 4, INK)
        c.rrect(cx - 104 * s, cy + 6 * s, cx + 116 * s, cy + 51 * s, 20 * s, INK)
        for dx, dy, r in ((-60, 10, 40), (-15, -15, 55), (40, 0, 45), (80, 15, 32)):
            c.circle(cx + dx * s, cy + dy * s, r * s, (255, 255, 255))
        c.rrect(cx - 100 * s, cy + 10 * s, cx + 112 * s, cy + 47 * s, 18 * s, (255, 255, 255))

    hills = [
        (640, (168, 214, 140), 0.0021, 70, 1),
        (760, (130, 196, 104), 0.0032, 55, 2),
        (900, (104, 176, 88), 0.0025, 45, 3),
    ]
    for base, col, freq, amp, seed in hills:
        ph = seed * 1.7
        pts = [(x, base - amp * math.sin(x * freq + ph) - amp * .4 * math.sin(x * freq * 2.3 + ph * 2))
               for x in range(-10, W + 20, 10)]
        c.poly(pts + [(W + 20, H + 10), (-10, H + 10)], col, INK, 3)
        for k in range(14):
            x = rnd.uniform(0, W)
            if 330 < x < 1500 and seed < 3:
                continue
            y = base - amp * math.sin(x * freq + ph) - amp * .4 * math.sin(x * freq * 2.3 + ph * 2) + 6
            s = {1: .55, 2: .8, 3: 1.1}[seed]
            c.rrect(x - 4 * s, y - 20 * s, x + 4 * s, y + 4 * s, 2, (140, 96, 66))
            c.circle(x, y - 34 * s, 22 * s, (82, 158, 86), INK, 2.5)
            c.circle(x - 8 * s, y - 42 * s, 7 * s, (150, 210, 130))
    for _ in range(90):
        x, y = rnd.uniform(0, W), rnd.uniform(930, 1070)
        col = rnd.choice([(255, 255, 255), (255, 220, 90), (250, 150, 180), (190, 160, 240)])
        for ox, oy in ((-5, 0), (5, 0), (0, -5), (0, 5)):
            c.circle(x + ox, y + oy, 5, col)
        c.circle(x, y, 3.5, (250, 196, 70))

    # (die Tiere laufen im Spiel lebendig durchs Bild, siehe menues.py)
    title = "Thingymution"
    c.text(W / 2 + 6, 132 + 8, title, 130, (0, 0, 0, 60))
    c.text(W / 2, 132, title, 130, (255, 190, 92), stroke=8, stroke_fill=INK)
    c.text(W / 2, 236, "ein kleines Ökosystem", 44, (255, 255, 255), stroke=4, stroke_fill=INK)
    return c.result().convert("RGB")
