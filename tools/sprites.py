"""Cozy cartoon animal sprites and card icons, all drawn from simple shapes."""
import math
from art import Canvas, INK, WHITE

OUT = 3  # silhouette outline width in logical px


def _shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3]) + (255,)


# ---------------------------------------------------------------- animals
def mouse():
    c = Canvas(160, 160)
    fur, light, pink = (196, 182, 178, 255), (238, 228, 222, 255), (248, 176, 186, 255)
    c.line([(42, 118), (20, 112), (10, 92), (20, 76)], (236, 160, 160, 255), 5)
    c.circle(96, 50, 24, fur)
    c.circle(96, 50, 15, pink)
    c.ellipse(76, 106, 50, 38, fur)
    c.ellipse(58, 141, 12, 7, _shade(fur, 0.8))
    c.ellipse(100, 141, 12, 7, _shade(fur, 0.8))
    c.ellipse(86, 118, 30, 18, light)
    c.circle(116, 86, 32, fur)
    c.ellipse(140, 94, 15, 12, light)
    c.circle(153, 89, 6, (236, 118, 140, 255))
    c.eye(121, 80, 7)
    c.blush(126, 101, 7)
    return c.result(OUT)


def slug():
    c = Canvas(240, 120)
    body, belly = (196, 222, 112, 255), (226, 240, 160, 255)
    c.line([(203, 66), (193, 26)], body, 7)
    c.line([(218, 66), (226, 28)], body, 7)
    c.ellipse(118, 96, 106, 18, body)
    c.circle(200, 80, 25, body)
    c.ellipse(130, 104, 80, 7, belly)
    shell, dark = (238, 152, 92, 255), (196, 104, 62, 255)
    c.circle(108, 62, 44, shell, INK, 3)
    pts = []
    for i in range(80):
        t = i / 79 * 3.2 * math.pi
        r = 36 * (1 - i / 85)
        pts.append((108 + r * math.cos(t + 2), 62 + r * math.sin(t + 2)))
    c.line(pts[::-1], dark, 4)
    c.circle(193, 24, 9, WHITE, INK, 2)
    c.circle(226, 26, 9, WHITE, INK, 2)
    c.circle(195, 25, 4, INK)
    c.circle(228, 27, 4, INK)
    c.arc(212, 82, 9, 20, 160, INK, 2.5)
    c.blush(198, 92, 7)
    return c.result(OUT)


def crab():
    c = Canvas(240, 120)
    shell, leg = (242, 112, 86, 255), (222, 92, 72, 255)
    for sx in (-1, 1):
        for k in range(3):
            x0 = 120 + sx * (30 + k * 12)
            c.line([(x0, 80), (x0 + sx * 28, 96), (x0 + sx * 34, 116)], leg, 6)
        c.line([(120 + sx * 46, 64), (120 + sx * 78, 44)], leg, 8)
        cx = 120 + sx * 88
        c.circle(cx, 32, 20, shell)
        c.erase([(cx + sx * 4, 30), (cx + sx * 26, 8), (cx + sx * 26, 30)])
        c.line([(106, 42), (100, 16)] if sx < 0 else [(134, 42), (140, 16)], leg, 6)
    c.ellipse(120, 72, 62, 36, shell)
    c.ellipse(120, 84, 40, 16, (250, 160, 130, 255))
    c.circle(100, 15, 10, WHITE, INK, 2)
    c.circle(140, 15, 10, WHITE, INK, 2)
    c.circle(102, 16, 4.5, INK)
    c.circle(142, 16, 4.5, INK)
    c.arc(120, 66, 10, 20, 160, INK, 3)
    c.blush(96, 70, 8)
    c.blush(144, 70, 8)
    return c.result(OUT)


def bug():
    c = Canvas(240, 120)
    for x in (85, 120, 155):
        c.line([(x, 88), (x - 10, 112)], INK, 6)
    c.line([(205, 66), (222, 26)], INK, 4)
    c.line([(214, 72), (236, 44)], INK, 4)
    c.circle(222, 24, 6, INK)
    c.circle(234, 42, 6, INK)
    c.circle(198, 84, 28, (70, 58, 74, 255))
    c.chord(116, 94, 86, 70, 180, 360, (232, 70, 62, 255))
    c.ellipse(116, 94, 86, 6, (180, 52, 52, 255))
    for x, y, r in ((80, 60, 11), (122, 46, 13), (160, 66, 10), (58, 82, 8), (108, 76, 9)):
        c.circle(x, y, r, (62, 44, 50, 255))
    c.ellipse(96, 46, 22, 8, (255, 160, 150, 200))
    c.eye(208, 80, 8)
    c.blush(212, 96, 6)
    return c.result(OUT)


def doctorfish():
    c = Canvas(240, 120)
    blue, dark = (76, 136, 228, 255), (44, 82, 170, 255)
    c.poly([(48, 60), (8, 24), (20, 60), (8, 96)], (252, 210, 70, 255))
    c.poly([(70, 30), (120, 4), (175, 26)], dark)
    c.poly([(80, 92), (125, 114), (160, 92)], dark)
    c.ellipse(118, 60, 84, 44, blue)
    c.ellipse(128, 80, 60, 16, (150, 192, 248, 255))
    c.line([(90, 40), (120, 28), (150, 38)], dark, 5)
    c.eye(170, 50, 9)
    c.blush(178, 68, 7)
    c.arc(196, 64, 7, 30, 150, INK, 2.5)
    return c.result(OUT)


def eel():
    c = Canvas(240, 120)
    green = (122, 186, 124, 255)
    pts = [(12 + i * 1.8, 70 + 18 * math.sin(i / 18)) for i in range(110)]
    c.line(pts, green, 24)
    c.circle(212, 66, 22, green)
    c.eye(218, 60, 7)
    c.blush(220, 76, 5)
    return c.result(OUT)


def shark():
    c = Canvas(240, 120)
    body, dark, belly = (128, 156, 184, 255), (92, 118, 148, 255), (236, 242, 246, 255)
    c.poly([(46, 62), (6, 20), (22, 62), (4, 104)], dark)           # Schwanzflosse
    c.poly([(96, 40), (122, 0), (146, 40)], dark)                    # Rueckenflosse
    c.poly([(118, 82), (100, 116), (148, 84)], dark)                 # Brustflosse
    c.ellipse(124, 64, 96, 34, body)
    c.chord(132, 70, 86, 26, 0, 180, belly)                          # heller Bauch
    for x in (166, 176, 186):                                        # Kiemen
        c.arc(x, 62, 10, 120, 240, dark, 3)
    c.eye(196, 52, 8)
    c.blush(198, 72, 7)
    c.arc(208, 72, 8, 20, 150, INK, 2.5)                             # Laecheln
    return c.result(OUT)


def frog():
    c = Canvas(160, 160)
    green, dark, belly = (124, 196, 96, 255), (86, 150, 70, 255), (220, 240, 170, 255)
    c.ellipse(40, 128, 30, 16, dark)                                 # Hinterbein
    c.ellipse(26, 146, 22, 8, dark)
    c.ellipse(80, 108, 56, 40, green)
    c.ellipse(90, 122, 36, 20, belly)
    c.line([(118, 120), (126, 146)], dark, 10)                       # Vorderbein
    c.ellipse(132, 148, 12, 6, dark)
    for x in (68, 98):                                               # Glupschaugen oben
        c.circle(x, 58, 22, green)
        c.circle(x, 56, 15, WHITE, INK, 2)
        c.circle(x + 3, 57, 7, INK)
        c.circle(x + 6, 53, 2.5, WHITE)
    for x, y in ((54, 100), (74, 92), (60, 118)):                    # Flecken
        c.circle(x, y, 6, dark)
    c.arc(106, 92, 22, 20, 150, INK, 3)                              # breites Laecheln
    c.blush(122, 92, 7)
    return c.result(OUT)


def falcon(flying=False):
    c = Canvas(160, 160)
    brown, dark, cream = (172, 116, 76, 255), (128, 84, 56, 255), (246, 226, 190, 255)
    yellow = (252, 206, 80, 255)
    if flying:
        c.poly([(60, 96), (8, 34), (34, 26), (92, 78)], dark)
        c.poly([(90, 92), (152, 30), (126, 22), (70, 78)], dark)
        c.poly([(36, 100), (6, 112), (10, 124), (44, 112)], dark)
        c.ellipse(80, 100, 48, 26, brown)
        c.ellipse(88, 108, 30, 13, cream)
        c.circle(122, 84, 25, brown)
        c.ellipse(128, 92, 14, 10, cream)
        c.poly([(142, 80), (158, 88), (142, 96)], yellow)
        c.circle(130, 78, 9, yellow)
        c.eye(130, 78, 6)
    else:
        c.poly([(54, 120), (26, 154), (64, 146)], dark)
        c.line([(78, 144), (74, 156)], yellow, 5)
        c.line([(98, 144), (102, 156)], yellow, 5)
        c.ellipse(82, 102, 42, 46, brown)
        c.ellipse(94, 112, 26, 32, cream)
        c.ellipse(64, 104, 26, 40, dark)
        c.circle(102, 56, 32, brown)
        c.ellipse(114, 64, 18, 16, cream)
        c.poly([(128, 52), (152, 60), (140, 74), (128, 70)], yellow)
        c.circle(116, 50, 11, yellow)
        c.eye(116, 50, 7)
        c.line([(104, 64), (100, 80)], dark, 5)
    return c.result(OUT)


def singvogel(flying=False):
    c = Canvas(160, 160)
    blue, dark, breast = (110, 172, 232, 255), (70, 126, 196, 255), (248, 142, 96, 255)
    c.poly([(40, 100), (8, 92), (14, 116)], dark)
    if not flying:
        c.line([(74, 138), (70, 156)], (240, 150, 70, 255), 4)
        c.line([(92, 138), (96, 156)], (240, 150, 70, 255), 4)
    if flying:
        c.oval(52, 52, 44, 16, 50, dark)
        c.oval(110, 50, 44, 16, -50, dark)
    c.circle(82, 96, 48, blue)
    c.ellipse(100, 112, 32, 30, breast)
    if not flying:
        c.ellipse(64, 104, 26, 30, dark)
    c.poly([(126, 78), (146, 86), (126, 94)], (252, 196, 70, 255))
    c.eye(106, 76, 8)
    c.blush(112, 94, 7)
    return c.result(OUT)


def fox():
    c = Canvas(160, 160)
    orange, dark, white = (242, 142, 62, 255), (196, 96, 44, 255), (252, 246, 236, 255)
    c.ellipse(42, 122, 36, 22, orange)
    c.circle(12, 124, 11, white)
    c.ellipse(80, 108, 38, 42, orange)
    c.ellipse(96, 116, 18, 28, white)
    c.ellipse(82, 148, 12, 7, dark)
    c.ellipse(108, 148, 12, 7, dark)
    c.poly([(76, 46), (72, 6), (102, 34)], orange)
    c.poly([(80, 40), (78, 18), (94, 34)], (92, 60, 52, 255))
    c.poly([(108, 34), (124, 4), (130, 42)], orange)
    c.poly([(112, 34), (122, 16), (125, 38)], (92, 60, 52, 255))
    c.circle(102, 62, 30, orange)
    c.poly([(116, 54), (154, 70), (120, 86)], orange)
    c.poly([(108, 72), (154, 72), (122, 88)], white)
    c.circle(152, 70, 5, INK)
    c.arc(114, 56, 7, 200, 340, INK, 3)
    c.blush(110, 72, 7)
    return c.result(OUT)


def wolf():
    c = Canvas(160, 160)
    grey, dark, light = (150, 156, 168, 255), (104, 110, 124, 255), (226, 228, 232, 255)
    c.poly([(30, 92), (4, 66), (14, 60), (40, 84)], grey)                # buschiger Schwanz
    c.circle(10, 64, 9, light)
    for x in (44, 60, 96, 110):                                          # Beine
        c.line([(x, 112), (x, 146)], dark if x in (60, 110) else grey, 10)
        c.ellipse(x + 2, 148, 8, 5, dark)
    c.ellipse(76, 100, 46, 26, grey)                                     # Koerper
    c.ellipse(80, 112, 30, 12, light)                                    # heller Bauch
    c.poly([(104, 48), (100, 16), (120, 38)], grey)                      # Ohren
    c.poly([(106, 42), (104, 26), (116, 38)], dark)
    c.poly([(124, 40), (136, 12), (142, 44)], grey)
    c.poly([(127, 40), (135, 24), (138, 42)], dark)
    c.circle(122, 62, 26, grey)                                          # Kopf
    c.poly([(134, 56), (158, 70), (136, 82)], grey)                      # Schnauze
    c.poly([(128, 70), (158, 72), (138, 84)], light)
    c.circle(156, 70, 5, INK)
    c.eye(126, 58, 6)
    c.blush(128, 74, 6)
    return c.result(OUT)


def rabbit():
    c = Canvas(160, 160)
    fur, light, pink = (226, 204, 180, 255), (250, 242, 232, 255), (246, 170, 180, 255)
    c.ellipse(96, 34, 11, 32, fur)
    c.ellipse(96, 36, 5, 24, pink)
    c.ellipse(118, 30, 11, 30, fur)
    c.ellipse(118, 32, 5, 22, pink)
    c.circle(30, 104, 14, light)
    c.ellipse(74, 110, 46, 38, fur)
    c.ellipse(72, 146, 24, 8, _shade(fur, 0.85))
    c.ellipse(86, 120, 26, 18, light)
    c.circle(110, 80, 29, fur)
    c.circle(137, 86, 4.5, (236, 118, 140, 255))
    c.eye(118, 76, 6.5)
    c.blush(122, 94, 7)
    return c.result(OUT)


def goat():
    c = Canvas(160, 160)
    wool, hoof, horn = (242, 236, 226, 255), (110, 90, 80, 255), (170, 146, 120, 255)
    for x in (44, 62, 92, 108):
        c.line([(x, 120), (x, 146)], wool, 9)
        c.line([(x, 146), (x, 152)], hoof, 9)
    c.poly([(26, 82), (14, 66), (32, 76)], wool)
    c.ellipse(74, 102, 52, 32, wool)
    c.ellipse(70, 92, 32, 14, (255, 252, 246, 255))
    c.line([(118, 52), (110, 34), (98, 24), (86, 26), (80, 38)], horn, 9)
    c.ellipse(102, 70, 15, 6, _shade(wool, 0.85))
    c.circle(124, 72, 25, wool)
    c.poly([(132, 92), (126, 116), (120, 92)], _shade(wool, 0.82))
    c.ellipse(140, 82, 10, 8, (248, 220, 214, 255))
    c.eye(128, 66, 6)
    c.blush(132, 84, 6)
    return c.result(OUT)


def bee():
    c = Canvas(160, 120)
    gelb, streif, fluegel = (255, 208, 74, 255), (74, 54, 48, 255), (226, 242, 255, 215)
    c.oval(66, 32, 30, 17, -62, fluegel)
    c.oval(94, 30, 32, 18, -112, fluegel)
    c.poly([(20, 74), (4, 80), (22, 84)], streif)                        # Stachel
    c.ellipse(74, 76, 56, 36, gelb)
    for x, h in ((48, 31), (76, 36), (100, 30)):                         # Streifen
        c.ellipse(x, 76, 7, h, streif)
    c.circle(118, 70, 25, gelb)
    c.line([(118, 48), (124, 26)], streif, 4)
    c.line([(130, 50), (144, 32)], streif, 4)
    c.circle(125, 24, 5, streif)
    c.circle(146, 30, 5, streif)
    c.eye(126, 66, 7)
    c.blush(126, 82, 6)
    c.arc(138, 74, 6, 30, 150, INK, 2.5)
    return c.result(OUT)


def beaver():
    c = Canvas(160, 160)
    fell, dunkel, hell = (168, 112, 74, 255), (112, 74, 52, 255), (226, 186, 144, 255)
    c.oval(26, 128, 30, 15, 24, dunkel)                                  # platter Schwanz
    for k in range(3):
        c.line([(10 + k * 10, 116 + k * 4), (16 + k * 10, 136 + k * 2)], fell, 2)
    c.ellipse(78, 108, 46, 40, fell)
    c.ellipse(92, 118, 28, 26, hell)
    c.ellipse(62, 146, 15, 7, dunkel)
    c.ellipse(102, 146, 15, 7, dunkel)
    c.circle(88, 40, 10, dunkel)
    c.circle(126, 42, 9, dunkel)
    c.circle(108, 64, 33, fell)
    c.ellipse(126, 74, 19, 14, hell)
    c.rrect(122, 82, 129, 97, 2, WHITE, INK, 1.5)                        # Nagezaehne
    c.rrect(130, 82, 137, 97, 2, WHITE, INK, 1.5)
    c.ellipse(136, 64, 9, 6, INK)
    c.eye(112, 56, 7)
    c.blush(104, 76, 7)
    c.line([(96, 104), (124, 112)], (196, 146, 88, 255), 9)               # Ast in den Pfoten
    c.circle(112, 108, 8, dunkel)
    return c.result(OUT)


def bear():
    c = Canvas(160, 160)
    fell, dunkel, hell = (142, 98, 72, 255), (98, 66, 52, 255), (214, 174, 136, 255)
    c.circle(16, 88, 9, dunkel)
    for x in (36, 60, 92, 112):
        c.line([(x, 112), (x, 144)], dunkel if x in (60, 112) else fell, 18)
        c.ellipse(x + 3, 149, 12, 6, dunkel)
    c.ellipse(68, 92, 56, 38, fell)
    c.ellipse(66, 110, 36, 12, (164, 118, 88, 255))
    c.circle(96, 34, 12, fell)
    c.circle(96, 34, 6, hell)
    c.circle(134, 36, 11, fell)
    c.circle(134, 36, 5.5, hell)
    c.circle(116, 62, 33, fell)
    c.ellipse(136, 74, 17, 13, hell)
    c.ellipse(146, 66, 8, 6, INK)
    c.eye(118, 54, 6.5)
    c.blush(112, 76, 7)
    c.arc(138, 76, 7, 20, 150, INK, 2.5)
    return c.result(OUT)


def vulture(flying=False):
    c = Canvas(160, 160)
    feder, dunkel, haut = (108, 96, 104, 255), (74, 64, 74, 255), (244, 178, 160, 255)
    weiss, gelb = (246, 240, 230, 255), (248, 200, 90, 255)
    if flying:
        c.poly([(66, 94), (6, 58), (2, 40), (26, 36), (94, 74)], dunkel)
        c.poly([(88, 92), (156, 44), (140, 22), (112, 26), (66, 80)], dunkel)
        for x, y in ((8, 62), (18, 68), (30, 75)):
            c.line([(x + 10, y - 8), (x, y + 6)], dunkel, 6)
        c.poly([(40, 100), (8, 118), (18, 128), (52, 114)], dunkel)
        c.ellipse(76, 100, 44, 24, feder)
        c.circle(108, 90, 16, weiss)
        c.line([(112, 86), (126, 74)], haut, 12)
        c.circle(130, 72, 15, haut)
        c.poly([(140, 66), (158, 74), (152, 84), (140, 80)], gelb)
        c.eye(132, 69, 4.5)
    else:
        c.poly([(46, 118), (16, 150), (56, 142)], dunkel)
        c.line([(74, 142), (70, 156)], gelb, 5)
        c.line([(94, 142), (98, 156)], gelb, 5)
        c.ellipse(76, 104, 42, 44, feder)
        c.ellipse(62, 106, 28, 40, dunkel)
        for dx in (-22, -11, 0, 11, 22):                                 # Halskrause
            c.circle(94 + dx, 70 + abs(dx) * 0.2, 11, weiss)
        c.line([(98, 66), (108, 46)], haut, 13)
        c.circle(112, 38, 20, haut)
        c.poly([(126, 32), (152, 42), (146, 58), (136, 50), (126, 48)], gelb)
        c.eye(116, 34, 6)
        c.blush(110, 48, 5)
    return c.result(OUT)


ANIMALS = {
    "bee": bee, "beaver": beaver, "bear": bear, "vulture": vulture, "vultureflying": lambda: vulture(True),
    "slug": slug, "mouse": mouse, "crab": crab, "bug": bug, "doctorfish": doctorfish,
    "eel": eel, "falcon": falcon, "falconflying": lambda: falcon(True), "fox": fox,
    "rabbit": rabbit, "goat": goat, "singvogel": singvogel,
    "singvogelflying": lambda: singvogel(True), "shark": shark, "frog": frog, "wolf": wolf,
}


# ---------------------------------------------------------------- card icons
def icon_bolt():
    c = Canvas(160, 160)
    c.poly([(92, 8), (38, 88), (76, 88), (60, 152), (124, 62), (86, 62), (110, 8)],
           (255, 214, 72, 255))
    return c.result(OUT)


def icon_heart():
    c = Canvas(160, 160)
    red = (240, 96, 112, 255)
    c.circle(56, 62, 34, red)
    c.circle(104, 62, 34, red)
    c.poly([(24, 74), (80, 144), (136, 74), (80, 60)], red)
    c.ellipse(52, 52, 12, 8, (255, 190, 196, 255))
    return c.result(OUT)


def icon_dumbbell():
    c = Canvas(160, 160)
    grey, dark = (150, 156, 176, 255), (100, 104, 128, 255)
    c.rrect(40, 72, 120, 88, 6, grey)
    for x in (22, 118):
        c.rrect(x, 40, x + 20, 120, 8, dark)
    for x in (8, 138):
        c.rrect(x, 54, x + 14, 106, 6, dark)
    return c.result(OUT)


def icon_bulb():
    c = Canvas(160, 160)
    c.circle(80, 66, 46, (255, 226, 110, 255))
    c.rrect(60, 100, 100, 140, 8, (170, 170, 186, 255))
    c.line([(62, 116), (98, 116)], (120, 120, 140, 255), 3)
    c.line([(62, 128), (98, 128)], (120, 120, 140, 255), 3)
    c.arc(80, 70, 16, 200, 340, (236, 160, 60, 255), 4)
    c.ellipse(62, 48, 10, 14, (255, 248, 210, 255))
    return c.result(OUT)


def icon_wings():
    c = Canvas(160, 160)
    cols = ((214, 226, 250, 255), (232, 240, 255, 255), (250, 252, 255, 255))
    for sx in (-1, 1):
        for k, ang in enumerate((60, 35, 10)):
            ln = 40 - k * 4
            cx = 80 + sx * (16 + ln * 0.9)
            c.oval(cx, 78 - k * 14 + 18, ln, 12, sx * ang, cols[k])
    c.circle(80, 84, 15, (246, 204, 132, 255))
    return c.result(OUT)


def icon_meteor():
    c = Canvas(160, 160)
    for k in range(14):
        t = k / 13
        x, y = 70 + t * 78, 98 - t * 84
        r = 34 * (1 - t) + 4
        col = (255, int(130 + 100 * t), int(60 + 60 * t), 255)
        c.circle(x, y, r, col)
    c.circle(62, 104, 36, (150, 120, 110, 255))
    for x, y, r in ((50, 94, 9), (74, 118, 7), (78, 92, 5)):
        c.circle(x, y, r, (112, 88, 82, 255))
    return c.result(OUT)


def icon_sun():
    c = Canvas(160, 160)
    for k in range(12):
        a = k / 12 * 2 * math.pi
        c.line([(80 + 50 * math.cos(a), 80 + 50 * math.sin(a)),
                (80 + 72 * math.cos(a), 80 + 72 * math.sin(a))], (255, 170, 60, 255), 8)
    c.circle(80, 80, 42, (255, 208, 80, 255))
    c.arc(80, 84, 18, 20, 160, INK, 4)
    c.circle(66, 72, 5, INK)
    c.circle(94, 72, 5, INK)
    c.blush(58, 88, 7)
    c.blush(102, 88, 7)
    return c.result(OUT)


def icon_snowflake():
    c = Canvas(160, 160)
    ice = (150, 206, 246, 255)
    for k in range(6):
        a = k / 6 * 2 * math.pi
        ex, ey = 80 + 66 * math.cos(a), 80 + 66 * math.sin(a)
        c.line([(80, 80), (ex, ey)], ice, 10)
        mx, my = 80 + 40 * math.cos(a), 80 + 40 * math.sin(a)
        for d in (0.6, -0.6):
            c.line([(mx, my), (mx + 20 * math.cos(a + d), my + 20 * math.sin(a + d))], ice, 8)
    c.circle(80, 80, 16, (220, 240, 255, 255))
    return c.result(OUT)


def icon_bomb():
    c = Canvas(160, 160)
    c.line([(104, 46), (118, 26), (134, 22)], (170, 130, 90, 255), 6)
    c.circle(140, 18, 10, (255, 180, 60, 255))
    c.rrect(90, 38, 118, 58, 4, (110, 110, 130, 255))
    c.circle(76, 96, 52, (80, 84, 104, 255))
    c.ellipse(56, 74, 14, 10, (150, 156, 184, 255))
    return c.result(OUT)


def icon_dna():
    c = Canvas(160, 160)
    a_col, b_col = (240, 110, 150, 255), (110, 170, 240, 255)
    pa, pb = [], []
    for i in range(60):
        y = 12 + i * 136 / 59
        t = i / 59 * 3 * math.pi
        pa.append((80 + 40 * math.sin(t), y))
        pb.append((80 - 40 * math.sin(t), y))
    for i in range(3, 60, 6):
        c.line([pa[i], pb[i]], (200, 190, 220, 255), 5)
    c.line(pa, a_col, 10)
    c.line(pb, b_col, 10)
    return c.result(OUT)


def icon_leaf():
    c = Canvas(160, 160)
    c.ellipse(80, 76, 44, 64, (140, 200, 110, 255))
    c.line([(80, 20), (80, 150)], (90, 150, 80, 255), 5)
    for y in (50, 80, 110):
        c.line([(80, y + 12), (104, y)], (90, 150, 80, 255), 4)
        c.line([(80, y + 12), (56, y)], (90, 150, 80, 255), 4)
    return c.result(OUT)


def icon_forest():
    c = Canvas(160, 160)
    for x, y, r in ((50, 86, 34), (110, 80, 38), (80, 60, 42)):  # drei Baumkronen
        c.line([(x, y), (x, y + 62)], (140, 96, 60, 255), 10)
        c.circle(x, y, r, (90, 170, 80, 255))
        c.circle(x - r * 0.3, y - r * 0.3, r * 0.35, (130, 205, 110, 255))
    c.ellipse(80, 146, 66, 8, (110, 160, 80, 255))
    return c.result(OUT)


def icon_drought():
    c = Canvas(160, 160)
    c.rrect(14, 70, 146, 146, 16, (226, 186, 120, 255))
    for pts in ([(40, 74), (52, 100), (44, 118), (60, 144)], [(96, 74), (90, 96), (104, 112), (98, 144)],
                [(52, 100), (90, 96)], [(104, 112), (140, 120)]):
        c.line(pts, (150, 104, 66, 255), 5)  # Risse
    c.circle(118, 38, 26, (255, 196, 70, 255))
    for k in range(8):
        import math as _m
        a = k / 8 * 2 * _m.pi
        c.line([(118 + 32 * _m.cos(a), 38 + 32 * _m.sin(a)), (118 + 42 * _m.cos(a), 38 + 42 * _m.sin(a))], (255, 170, 60, 255), 5)
    return c.result(OUT)


def icon_flood():
    c = Canvas(160, 160)
    blau, hell = (76, 150, 220, 255), (150, 206, 246, 255)
    c.rrect(10, 86, 150, 150, 18, blau)
    for y in (96, 120):
        pts = [(14 + i * 3.3, y + 7 * math.sin(i / 6)) for i in range(41)]
        c.line(pts, hell, 6)
    for x, y in ((50, 40), (84, 22), (116, 46)):  # Tropfen
        c.poly([(x, y - 22), (x - 14, y + 4), (x + 14, y + 4)], blau)
        c.circle(x, y + 6, 14, blau)
    return c.result(OUT)


def icon_evolution():
    """Drei immer groessere Eier mit einem Pfeil nach oben: viele Generationen auf einmal."""
    c = Canvas(160, 160)
    for x, y, r, farbe in ((30, 120, 17, (186, 226, 160, 255)), (72, 104, 24, (250, 214, 120, 255)), (122, 78, 32, (214, 160, 240, 255))):
        c.ellipse(x, y, r, r * 1.3, farbe, INK, 3)
        c.ellipse(x - r * 0.35, y - r * 0.5, r * 0.25, r * 0.35, (255, 255, 255, 190))
        for dx, dy in ((0.3, 0.1), (-0.3, 0.5), (0.1, 0.8)):
            c.circle(x + dx * r, y + dy * r, r * 0.14, _shade(farbe, 0.75))
    c.line([(18, 84), (44, 52), (84, 30)], (240, 110, 120, 255), 8)
    c.poly([(76, 12), (108, 20), (86, 44)], (240, 110, 120, 255))
    return c.result(OUT)


def icon_geneflow():
    c = Canvas(160, 160)
    mitte, punkte = (80, 80), [(30, 36), (130, 32), (24, 118), (136, 122), (80, 146)]
    for p in punkte:
        c.line([mitte, p], (196, 176, 226, 255), 6)
    for (x, y), farbe in zip(punkte, ((110, 170, 240, 255), (240, 110, 150, 255), (250, 200, 90, 255), (120, 200, 130, 255),
                                      (240, 150, 90, 255))):
        c.circle(x, y, 16, farbe, INK, 3)
    c.circle(80, 80, 30, (174, 130, 210, 255), INK, 3)
    c.line([(70, 62), (90, 74), (70, 86), (90, 98)], (255, 214, 226, 255), 5)
    c.line([(90, 62), (70, 74), (90, 86), (70, 98)], (200, 226, 255, 255), 5)
    return c.result(OUT)


def icon_rain():
    c = Canvas(160, 160)
    wolke = (196, 210, 228, 255)
    for x, y, r in ((48, 62, 26), (82, 48, 34), (116, 64, 26)):
        c.circle(x, y, r, wolke)
    c.rrect(30, 62, 138, 88, 13, wolke)
    c.ellipse(72, 40, 14, 9, (232, 240, 250, 255))
    for x, y in ((44, 104), (72, 112), (100, 104), (124, 112), (58, 134), (88, 138), (114, 134)):
        c.line([(x, y), (x - 5, y + 12)], (92, 162, 232, 255), 6)
    return c.result(OUT)


def icon_reserve():
    c = Canvas(160, 160)
    c.poly([(80, 8), (140, 28), (136, 92), (80, 152), (24, 92), (20, 28)], (94, 170, 104, 255))
    c.poly([(80, 22), (127, 38), (124, 88), (80, 136), (36, 88), (33, 38)], (226, 244, 206, 255))
    c.circle(80, 88, 19, (94, 130, 84, 255))                             # Pfotenabdruck
    for x, y in ((54, 66), (70, 52), (90, 52), (106, 66)):
        c.ellipse(x, y, 9, 11, (94, 130, 84, 255))
    return c.result(OUT)


def icon_plague():
    c = Canvas(160, 160)
    gruen = (150, 200, 84, 255)
    for k in range(10):
        a = k / 10 * 2 * math.pi
        x, y = 80 + 62 * math.cos(a), 80 + 62 * math.sin(a)
        c.line([(80, 80), (x, y)], gruen, 7)
        c.circle(x, y, 8, gruen)
    c.circle(80, 80, 44, gruen)
    for x, y, r in ((58, 60, 7), (104, 66, 6), (62, 106, 6), (100, 104, 8)):
        c.circle(x, y, r, (110, 158, 60, 255))
    c.line([(60, 72), (72, 78)], INK, 4)                                 # grimmiges Gesicht
    c.line([(100, 72), (88, 78)], INK, 4)
    c.circle(68, 84, 5, INK)
    c.circle(92, 84, 5, INK)
    c.arc(80, 108, 12, 200, 340, INK, 4)
    return c.result(OUT)


ICONS = {
    "evolution": icon_evolution, "geneflow": icon_geneflow, "rain": icon_rain, "reserve": icon_reserve, "plague": icon_plague,
    "getfast": icon_bolt, "fitnessboost": icon_heart, "powerboost": icon_dumbbell,
    "getintelligent": icon_bulb, "getflying": icon_wings, "meteor": icon_meteor,
    "heatwave": icon_sun, "coolwave": icon_snowflake, "granade": icon_bomb,
    "mutate": icon_dna, "default": icon_leaf, "forest": icon_forest, "drought": icon_drought, "flood": icon_flood,
}
