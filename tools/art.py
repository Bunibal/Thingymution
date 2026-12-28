"""Shared drawing helpers for the generated cozy-cartoon art."""
import os
import numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw, ImageFont

INK = (62, 44, 40, 255)          # warm dark brown used for every outline
BLUSH = (255, 150, 150, 170)
WHITE = (255, 255, 255, 255)

FONT_CANDIDATES = [
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "resources", "fonts", "Fredoka-SemiBold.ttf"),
    "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf",
    "/System/Library/Fonts/Supplemental/Comic Sans MS Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "C:/Windows/Fonts/comicbd.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
]


def font(size):
    for path in FONT_CANDIDATES:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default(size)


class Canvas:
    """Draw in a logical coordinate system, rendered SS times larger for antialiasing."""

    def __init__(self, w, h, ss=4):
        self.w, self.h, self.ss = w, h, ss
        self.img = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)

    def _ctx(self, fill):
        """Translucent fills are drawn on a scratch layer and composited (PIL would overwrite)."""
        if fill is None or len(fill) < 4 or fill[3] == 255:
            return self.d, lambda: None
        layer = Image.new("RGBA", self.img.size, (0, 0, 0, 0))

        def done():
            self.img.alpha_composite(layer)
        return ImageDraw.Draw(layer), done

    def _p(self, pts):
        return [(x * self.ss, y * self.ss) for x, y in pts]

    def ellipse(self, cx, cy, rx, ry, fill, outline=None, width=0):
        s = self.ss
        d, done = self._ctx(fill)
        d.ellipse((
            (cx - rx) * s, (cy - ry) * s, (cx + rx) * s, (cy + ry) * s),
            fill=fill, outline=outline, width=int(width * s))
        done()

    def circle(self, cx, cy, r, fill, outline=None, width=0):
        self.ellipse(cx, cy, r, r, fill, outline, width)

    def poly(self, pts, fill, outline=None, width=0):
        d, done = self._ctx(fill)
        d.polygon(self._p(pts), fill=fill, outline=outline,
                  width=int(width * self.ss) if outline else 1)
        done()

    def line(self, pts, fill, width):
        pts = self._p(pts)
        self.d.line(pts, fill=fill, width=int(width * self.ss), joint="curve")
        r = width * self.ss / 2
        for x, y in pts:
            self.d.ellipse((x - r, y - r, x + r, y + r), fill=fill)

    def rrect(self, x0, y0, x1, y1, r, fill, outline=None, width=0):
        s = self.ss
        d, done = self._ctx(fill)
        d.rounded_rectangle((x0 * s, y0 * s, x1 * s, y1 * s), r * s,
                            fill=fill, outline=outline, width=int(width * s))
        done()

    def arc(self, cx, cy, r, start, end, fill, width):
        s = self.ss
        self.d.arc(((cx - r) * s, (cy - r) * s, (cx + r) * s, (cy + r) * s),
                   start, end, fill=fill, width=int(width * s))

    def text(self, x, y, txt, size, fill, anchor="mm", stroke=0, stroke_fill=None):
        self.d.text((x * self.ss, y * self.ss), txt, font=font(int(size * self.ss)),
                    fill=fill, anchor=anchor, stroke_width=int(stroke * self.ss),
                    stroke_fill=stroke_fill)

    def eye(self, cx, cy, r):
        """Big shiny cartoon eye."""
        self.circle(cx, cy, r, INK)
        self.circle(cx - r * 0.35, cy - r * 0.35, r * 0.42, WHITE)
        self.circle(cx + r * 0.3, cy + r * 0.35, r * 0.18, WHITE)

    def blush(self, cx, cy, r):
        self.ellipse(cx, cy, r, r * 0.6, BLUSH)

    def result(self, outline=0.0):
        """Downsample; optionally add a soft outer silhouette outline (logical px)."""
        img = self.img
        if outline:
            a = np.asarray(img.getchannel("A")) > 40
            dist = ndimage.distance_transform_edt(~a)
            grown = np.clip((outline * self.ss + 1 - dist) * 255, 0, 255).astype(np.uint8)
            back = Image.new("RGBA", img.size, INK)
            back.putalpha(Image.fromarray(grown))
            back.alpha_composite(img)
            img = back
        return img.resize((self.w, self.h), Image.LANCZOS)

    def chord(self, cx, cy, rx, ry, start, end, fill, outline=None, width=0):
        s = self.ss
        self.d.chord(((cx - rx) * s, (cy - ry) * s, (cx + rx) * s, (cy + ry) * s),
                     start, end, fill=fill, outline=outline, width=int(width * s))

    def paste(self, sprite, cx, cy, w):
        """Paste a PIL RGBA image centred at (cx, cy), scaled to logical width w."""
        h = w * sprite.height / sprite.width
        im = sprite.resize((int(w * self.ss), int(h * self.ss)), Image.LANCZOS)
        self.img.alpha_composite(im, (int((cx - w / 2) * self.ss), int((cy - h / 2) * self.ss)))

    def oval(self, cx, cy, rx, ry, angle_deg, fill):
        """Rotated ellipse."""
        import math
        a = math.radians(angle_deg)
        pts = []
        for k in range(48):
            t = k / 48 * 2 * math.pi
            x, y = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a)))
        self.poly(pts, fill)

    def erase(self, pts):
        ImageDraw.Draw(self.img).polygon(self._p(pts), fill=(0, 0, 0, 0))
