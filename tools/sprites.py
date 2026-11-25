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


ANIMALS = {
    "slug": slug, "mouse": mouse, "crab": crab, "bug": bug, "doctorfish": doctorfish,
    "eel": eel, "falcon": falcon, "falconflying": lambda: falcon(True), "fox": fox,
    "rabbit": rabbit, "goat": goat, "singvogel": singvogel,
    "singvogelflying": lambda: singvogel(True),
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


ICONS = {
    "getfast": icon_bolt, "fitnessboost": icon_heart, "powerboost": icon_dumbbell,
    "getintelligent": icon_bulb, "getflying": icon_wings, "meteor": icon_meteor,
    "heatwave": icon_sun, "coolwave": icon_snowflake, "granade": icon_bomb,
    "mutate": icon_dna, "default": icon_leaf,
}
