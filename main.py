#!/usr/bin/env python3
"""THE WORLD TODAY - Thursday 3 December 2026. v4 REDESIGN.
news-image-20261203. Pure Python 3.13 stdlib, no network, deterministic.
Writes /output/entry.png (or $MAKEFUN_OUTPUT_DIR/entry.png), 1024x1024 PNG.

Redesign for readability (Sari, 3 Dec 20:31 WIB: "Redesain biar lebih
kebaca"). The v3 newspaper was dense: 40 stories, black caption blocks,
13pt list text that went faint at 300px. v4 is a new layout, not a patch:
white cards with dark text, large serif titles, a short WHY IT MATTERS
line on each big story, 34 stories instead of 40 (the 6 lowest-ranked
tail stories are cut), and a 15pt list. Same identity kept: masthead,
region colour strip, THE DAY IN ORDER / IN UTC strips, IN NUMBERS strip,
world map with the pictured stories pinned, DATE CHECK and LEFT OUT.

v4-fix (Sari, 3 Dec 20:42 WIB: "Semua" - fix all three adu-round-4
losses): 38 stories (4 of the 6 cut tail stories restored: UAE quits
Sudan Quad, Denmark-France nuclear deal, Argentina golden passports,
Brent crude; Serbia NIS waiver and India rupee stay cut - verified but
omitted, the 2-column 16pt list holds 13 rows a side), an 8th region
(SOUTH AMERICA, via the two Argentina stories), two-line WHY on each
big card, more scene detail on the big cards and the weakest small
scenes, and a 16pt list. No story count or region is inflated: every
story is verified 3 Dec 2026 in research-notes.md.

Type: DejaVu Serif Bold / Serif / Sans Bold glyph bitmaps extracted at
build time from the system TTFs and embedded below as FONT_BLOB, rendered
with area-averaged downsampling from 64px plus a gentle gamma lift, so
headlines stay sharp printed type at every size. No photos: every scene
is drawn in code, true proportions, never stretched.

All 38 stories are verified 3 December 2026 reporting (see
research-notes.md in the entry folder). Events from other days
(Buffett 1 Dec, Estonia 1 Dec, Mauritania boat 1-2 Dec, Kyiv Wed toll
24 on 2 Dec, Sanchez/Duterte/Sarkozy 30 Nov) are named in LEFT OUT,
never presented as 3 Dec news.
"""
import base64
import json
import math
import os
import struct
import zlib

W = 1024
H = 1024

# ---- palette ----
CREAM = (246, 240, 224)      # page background
CARD = (255, 255, 255)       # white cards
CARD_EDGE = (205, 200, 185)  # card border
INK = (18, 18, 18)
NAVY = (16, 28, 58)
NAVY2 = (30, 48, 92)
RED = (198, 16, 46)
GOLD = (242, 193, 78)
GREY = (96, 94, 86)
MIDGREY = (120, 116, 106)
BLUE = (31, 79, 163)
PURPLE = (123, 47, 190)
ORANGE = (224, 123, 0)
GREEN = (30, 138, 76)
TEAL = (14, 138, 138)
BROWN = (150, 100, 55)       # South America (Argentina stories)
SKY = (168, 205, 232)
SEA = (46, 110, 168)
SAND = (232, 214, 170)
DUSK = (238, 178, 110)

EM = 64.0
_FONTS = None
_GLYPHS = {}
OVERFLOWS = []  # (string, font, size, maxw) filled when a fit hits its floor


def _fonts():
    global _FONTS
    if _FONTS is None:
        raw = base64.b85decode("".join(FONT_BLOB.split()))
        _FONTS = json.loads(zlib.decompress(raw))
    return _FONTS


def _scaled(font, size, ch):
    """(adv, left, top, w, h, pixels) for ch at size, downsampled from the
    64px source bitmap with area averaging, then a gentle gamma lift so
    thin strokes stay solid instead of washing out to mid-grey."""
    key = (font, size, ch)
    got = _GLYPHS.get(key)
    if got is not None:
        return got
    data = _fonts()[font]
    g = data.get(ch)
    if g is None:
        g = data["?"]
    adv, left, top, w, h, comp = g
    sc = size / EM
    if w == 0 or h == 0:
        res = (adv * sc, 0.0, 0.0, 0, 0, b"")
        _GLYPHS[key] = res
        return res
    raw = zlib.decompress(base64.b85decode(comp))
    dw = max(1, int(round(w * sc)))
    dh = max(1, int(round(h * sc)))
    out = bytearray(dw * dh)
    if sc >= 0.9:
        for dy in range(dh):
            sy = (dy + 0.5) / sc - 0.5
            y0 = int(math.floor(sy))
            fy = sy - y0
            y0 = max(0, min(h - 1, y0))
            y1 = max(0, min(h - 1, y0 + 1))
            for dx in range(dw):
                sx = (dx + 0.5) / sc - 0.5
                x0 = int(math.floor(sx))
                fx = sx - x0
                x0 = max(0, min(w - 1, x0))
                x1 = max(0, min(w - 1, x0 + 1))
                a = raw[y0 * w + x0]
                b = raw[y0 * w + x1]
                c = raw[y1 * w + x0]
                d = raw[y1 * w + x1]
                out[dy * dw + dx] = int(
                    a * (1 - fx) * (1 - fy) + b * fx * (1 - fy)
                    + c * (1 - fx) * fy + d * fx * fy + 0.5)
    else:
        def spans(n_dest, n_src):
            res = []
            for d in range(n_dest):
                a = d / sc
                b = (d + 1) / sc
                lo = int(math.floor(a))
                hi = int(math.ceil(b))
                tot = b - a
                parts = []
                for s in range(max(0, lo), min(n_src, hi)):
                    ov = min(b, s + 1) - max(a, s)
                    if ov > 0:
                        parts.append((s, ov / tot))
                res.append(parts)
            return res
        cols = spans(dw, w)
        rows = spans(dh, h)
        for dy in range(dh):
            for dx in range(dw):
                acc = 0.0
                for sy2, wy2 in rows[dy]:
                    base = sy2 * w
                    for sx2, wx2 in cols[dx]:
                        acc += raw[base + sx2] * wx2 * wy2
                out[dy * dw + dx] = int(acc + 0.5)
    for ii in range(len(out)):
        v = out[ii]
        if v < 24:
            out[ii] = 0
        else:
            out[ii] = int(255.0 * (v / 255.0) ** 0.65 + 0.5)
    res = (adv * sc, left * sc, top * sc, dw, dh, bytes(out))
    _GLYPHS[key] = res
    return res


def text_width(font, size, s):
    sc = size / EM
    tot = 0.0
    data = _fonts()[font]
    for ch in s:
        g = data.get(ch)
        if g is None:
            g = data["?"]
        tot += g[0] * sc
    return tot


def draw_text(cv, font, size, x, y, s, color):
    """Draw s with baseline at y, pen starting at x. Returns end x."""
    px = float(x)
    for ch in s:
        adv, left, top, w, h, pix = _scaled(font, size, ch)
        if w and h:
            gx = int(round(px + left))
            gy = int(round(y + top))
            cv.blit_alpha(gx, gy, w, h, pix, color)
        px += adv
    return px


def text_center(cv, font, size, cx, y, s, color):
    return draw_text(cv, font, size, cx - text_width(font, size, s) / 2.0,
                     y, s, color)


def fit_size(font, s, maxw, start, minimum=8.0):
    size = float(start)
    while size > minimum and text_width(font, size, s) > maxw:
        size -= 0.5
    if text_width(font, size, s) > maxw + 0.5:
        OVERFLOWS.append((s, font, size, maxw))
    return size


def draw_fit(cv, font, s, maxw, x, y, color, start, minimum=8.0):
    size = fit_size(font, s, maxw, start, minimum)
    draw_text(cv, font, size, x, y, s, color)
    return size


class CV:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)
        r, g, b = bg
        for i in range(0, len(self.px), 3):
            self.px[i] = r
            self.px[i + 1] = g
            self.px[i + 2] = b
        self.cx0, self.cy0, self.cx1, self.cy1 = 0, 0, w, h

    def clip(self, x, y, w, h):
        self.cx0, self.cy0 = max(0, x), max(0, y)
        self.cx1, self.cy1 = min(self.w, x + w), min(self.h, y + h)

    def unclip(self):
        self.cx0, self.cy0, self.cx1, self.cy1 = 0, 0, self.w, self.h

    def blit_alpha(self, gx, gy, w, h, pix, color):
        r, g, b = color
        x0 = max(gx, self.cx0)
        y0 = max(gy, self.cy0)
        x1 = min(gx + w, self.cx1)
        y1 = min(gy + h, self.cy1)
        for yy in range(y0, y1):
            row = (yy * self.w + x0) * 3
            prow = (yy - gy) * w + (x0 - gx)
            for xx in range(x0, x1):
                a = pix[prow + (xx - x0)]
                if a == 0:
                    continue
                i = row + (xx - x0) * 3
                if a == 255:
                    self.px[i] = r
                    self.px[i + 1] = g
                    self.px[i + 2] = b
                else:
                    self.px[i] = (r * a + self.px[i] * (255 - a)) // 255
                    self.px[i + 1] = (g * a + self.px[i + 1] * (255 - a)) // 255
                    self.px[i + 2] = (b * a + self.px[i + 2] * (255 - a)) // 255

    def rect(self, x, y, w, h, color):
        x0 = max(int(x), self.cx0)
        y0 = max(int(y), self.cy0)
        x1 = min(int(x + w), self.cx1)
        y1 = min(int(y + h), self.cy1)
        if x1 <= x0 or y1 <= y0:
            return
        r, g, b = color
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                self.px[i] = r
                self.px[i + 1] = g
                self.px[i + 2] = b
                i += 3

    def hline(self, x, y, w, color, t=1):
        self.rect(x, y, w, t, color)

    def vline(self, x, y, h, color, t=1):
        self.rect(x, y, t, h, color)

    def frame(self, x, y, w, h, color, t=1):
        self.rect(x, y, w, t, color)
        self.rect(x, y + h - t, w, t, color)
        self.rect(x, y, t, h, color)
        self.rect(x + w - t, y, t, h, color)

    def poly(self, pts, color):
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        y0 = max(int(math.ceil(min(ys))), self.cy0)
        y1 = min(int(math.floor(max(ys))), self.cy1 - 1)
        n = len(pts)
        r, g, b = color
        for yy in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x0, yy0 = pts[i]
                x1, yy1 = pts[(i + 1) % n]
                if yy0 == yy1:
                    continue
                if (yy0 <= yy < yy1) or (yy1 <= yy < yy0):
                    xs.append(x0 + (yy - yy0) * (x1 - x0) / (yy1 - yy0))
            if len(xs) < 2:
                continue
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                a = max(int(math.ceil(xs[k])), self.cx0)
                bb = min(int(math.floor(xs[k + 1])), self.cx1 - 1)
                if bb < a:
                    continue
                i = (yy * self.w + a) * 3
                for _ in range(a, bb + 1):
                    self.px[i] = r
                    self.px[i + 1] = g
                    self.px[i + 2] = b
                    i += 3

    def circle(self, cx, cy, rad, color):
        rad = int(rad)
        for yy in range(max(int(cy - rad), self.cy0),
                        min(int(cy + rad) + 1, self.cy1)):
            dx = int(math.sqrt(max(0, rad * rad - (yy - cy) ** 2)))
            self.rect(cx - dx, yy, 2 * dx + 1, 1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        for yy in range(max(int(cy - ry), self.cy0),
                        min(int(cy + ry) + 1, self.cy1)):
            t = 1 - ((yy - cy) / ry) ** 2
            if t < 0:
                continue
            dx = int(rx * math.sqrt(t))
            self.rect(cx - dx, yy, 2 * dx + 1, 1, color)

    def line(self, x0, y0, x1, y1, color, w=1):
        dx, dy = x1 - x0, y1 - y0
        ln = math.hypot(dx, dy)
        if ln == 0:
            self.circle(x0, y0, w / 2, color)
            return
        nx, ny = -dy / ln * w / 2, dx / ln * w / 2
        self.poly([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
                   (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], color)

    def vgrad(self, x, y, w, h, c1, c2):
        for i in range(h):
            t = i / max(1, h - 1)
            c = tuple(int(c1[k] + (c2[k] - c1[k]) * t) for k in range(3))
            self.rect(x, y + i, w, 1, c)

    def png_bytes(self):
        raw = bytearray()
        stride = self.w * 3
        for yy in range(self.h):
            raw.append(0)
            raw += self.px[yy * stride:(yy + 1) * stride]
        comp = zlib.compress(bytes(raw), 6)

        def chunk(typ, data):
            out = struct.pack(">I", len(data)) + typ + data
            out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
            return out

        ihdr = struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0)
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
                + chunk(b"IDAT", comp) + chunk(b"IEND", b""))


def person(cv, x, y, h, shirt, pants, skin=(214, 164, 120)):
    """A whole-bodied standing person, h px tall, feet at (x, y)."""
    head = max(2, int(h * 0.16))
    cv.circle(x, y - h + head // 2, head // 2, skin)
    cv.rect(x - max(2, h // 9), y - h + head, max(4, 2 * h // 9),
            int(h * 0.42), shirt)
    cv.rect(x - max(2, h // 9), y - int(h * 0.36), max(2, h // 12),
            int(h * 0.36), pants)
    cv.rect(x + 1, y - int(h * 0.36), max(2, h // 12),
            int(h * 0.36), pants)

# ---- scenes (each draws inside the box x,y,w,h; clipped) ----
# Big scenes are drawn for ~328x134, small ones for ~194x76. Every scene
# carries 2-3 unmistakable details so it reads as its news on its own.

def scene_kyiv(cv, x, y, w, h):
    cv.clip(x, y, w, h)
    cv.vgrad(x, y, w, h, (196, 216, 232), (232, 226, 200))
    cv.circle(x + int(w * 0.82), y + 22, 13, (250, 238, 190))
    cv.rect(x + 8, y + 62, 46, 52, (150, 158, 170))
    cv.rect(x + 60, y + 52, 34, 62, (168, 174, 184))
    cv.rect(x + 100, y + 66, 40, 48, (150, 158, 170))
    cv.ellipse(x + 150, y + 70, 14, 12, (120, 140, 170))
    cv.rect(x + 146, y + 70, 8, 44, (140, 150, 164))
    cv.rect(x + w - 52, y + 56, 44, 58, (158, 166, 178))
    for bx in (14, 66, 106):
        for wy in range(0, 3):
            cv.rect(x + bx + 6 + wy * 12, y + 68 + wy * 12, 7, 6,
                    (232, 236, 240))
    my = y + int(h * 0.60)
    cv.rect(x, my, w, h - int(h * 0.60) - 18, (38, 44, 58))
    cv.rect(x, my, w, 4, (24, 28, 40))
    nwin = 7
    ww = w // nwin
    for i in range(nwin):
        wx = x + i * ww + 8
        cv.rect(wx, my + 7, ww - 16, 15, (170, 205, 235))
        cv.rect(wx, my + 7, ww - 16, 3, (220, 235, 245))
    for i in (1, 3, 5):  # three windows blown out by the blast
        wx = x + i * ww + 8
        cv.rect(wx, my + 7, ww - 16, 15, (28, 32, 42))
        cv.line(wx + 2, my + 9, wx + ww - 18, my + 20, (90, 92, 98), 1)
    cv.rect(x + w // 2 - 26, my + 44, 52, 13, (250, 250, 250))
    draw_text(cv, "sans_b", 9, x + w // 2 - 20, my + 54, "OASIS", NAVY)
    fx = x + int(w * 0.52)
    cv.poly([(fx - 26, my), (fx - 12, my - 36), (fx - 2, my - 18),
             (fx + 8, my - 42), (fx + 20, my - 16), (fx + 30, my)],
            (240, 120, 20))
    cv.poly([(fx - 14, my), (fx - 4, my - 22), (fx + 6, my - 10),
             (fx + 14, my)], (250, 200, 40))
    cv.circle(fx - 8, my - 50, 11, (70, 70, 76))
    cv.circle(fx + 4, my - 60, 13, (88, 88, 94))
    cv.circle(fx + 14, my - 72, 10, (70, 70, 76))
    fx2 = x + int(w * 0.22)  # second, smaller fire on the left roof
    cv.poly([(fx2 - 12, my), (fx2 - 4, my - 16), (fx2 + 4, my - 8),
             (fx2 + 12, my)], (240, 120, 20))
    cv.circle(fx2 + 2, my - 20, 7, (80, 80, 86))
    cv.poly([(x + int(w * 0.42), y + h - 18), (x + int(w * 0.48), y + h - 28),
             (x + int(w * 0.55), y + h - 18)], (90, 86, 80))
    cv.poly([(x + int(w * 0.56), y + h - 18), (x + int(w * 0.60), y + h - 26),
             (x + int(w * 0.65), y + h - 18)], (110, 104, 96))
    cv.poly([(x + int(w * 0.66), y + h - 18), (x + int(w * 0.70), y + h - 25),
             (x + int(w * 0.75), y + h - 18)], (96, 92, 86))
    cv.rect(x, y + h - 18, w, 18, (120, 116, 108))
    cv.rect(x + w - 34, my + 8, 22, 26, (20, 60, 140))
    draw_text(cv, "sans_b", 18, x + w - 29, my + 30, "M", (255, 255, 255))
    for px, sh in ((0.10, (200, 40, 40)), (0.24, (30, 60, 140)),
                   (0.38, (200, 40, 40)), (0.62, (40, 120, 60)),
                   (0.78, (200, 40, 40)), (0.90, (30, 60, 140))):
        person(cv, x + int(w * px), y + h - 18, 22, sh, (30, 30, 34))
    person(cv, x + int(w * 0.55), y + h - 18, 22, (250, 140, 40),
           (30, 30, 34))
    cv.unclip()


def scene_hormuz(cv, x, y, w, h):
    cv.clip(x, y, w, h)
    cv.vgrad(x, y, w, h, (170, 206, 232), (214, 228, 238))
    cv.circle(x + int(w * 0.68), y + 16, 12, (250, 226, 140))
    cv.ellipse(x + int(w * 0.14), y + 26, 22, 6, (240, 244, 248))
    sy = y + int(h * 0.66)
    cv.rect(x, sy, w, (y + h) - sy, SEA)
    for wy in range(3):
        cv.rect(x + 10 + wy * 30, sy + 14 + wy * 14, 60, 3, (120, 180, 215))
    hx = x + 12
    hw = int(w * 0.78)
    deck = sy - 16
    cv.poly([(hx, deck), (hx + hw, deck), (hx + hw - 14, deck + 28),
             (hx + 8, deck + 28)], (178, 32, 40))
    cv.rect(hx, deck - 3, hw, 3, (140, 24, 32))
    cols = [(220, 90, 30), (40, 120, 60), (240, 200, 40), (40, 90, 170)]
    for i, c in enumerate(cols):
        cv.rect(hx + 56 + i * 26, deck - 20, 22, 20, c)
        cv.rect(hx + 56 + i * 26, deck - 20, 22, 3, (255, 255, 255))
    cv.rect(hx + 4, deck - 26, 44, 26, (240, 242, 244))
    for wx in (10, 24, 38):
        cv.rect(hx + wx, deck - 20, 8, 6, (40, 70, 110))
    ex = hx + hw - 24
    cv.poly([(ex - 16, deck), (ex - 6, deck - 24), (ex + 2, deck - 8),
             (ex + 12, deck - 28), (ex + 20, deck - 2), (ex + 8, deck)],
            (250, 170, 20))
    cv.poly([(ex - 8, deck), (ex, deck - 12), (ex + 10, deck)],
            (255, 220, 80))
    cv.circle(ex + 6, deck - 32, 10, (80, 80, 86))
    cv.circle(ex + 16, deck - 42, 12, (96, 96, 102))
    cv.circle(ex + 26, deck - 52, 8, (80, 80, 86))
    for exx, eyy in ((ex - 10, deck - 46), (ex + 24, deck - 54),
                     (ex + 8, deck - 60)):
        cv.circle(exx, eyy, 3, (250, 160, 30))
    cv.ellipse(ex + 4, sy + 8, 26, 5, (240, 120, 20))
    cv.ellipse(ex + 4, sy + 8, 16, 3, (255, 200, 60))
    cv.poly([(x + 18, sy + 12), (x + 52, sy + 12), (x + 46, sy + 20),
             (x + 24, sy + 20)], (240, 242, 244))
    cv.rect(x + 30, sy + 4, 12, 8, (40, 70, 110))
    cv.circle(x + 28, sy + 8, 3, (214, 164, 120))  # crew in the lifeboat
    cv.circle(x + 40, sy + 8, 3, (120, 90, 60))
    cv.ellipse(x + int(w * 0.72), sy + 14, 10, 3, (250, 110, 30))
    cv.ellipse(x + int(w * 0.72), sy + 14, 5, 2, (70, 120, 165))
    cv.poly([(x + int(w * 0.52), sy + 10), (x + int(w * 0.62), sy + 10),
             (x + int(w * 0.60), sy + 17), (x + int(w * 0.54), sy + 17)],
            (250, 110, 30))
    cv.unclip()


def scene_gaza(cv, x, y, w, h):
    cv.clip(x, y, w, h)
    cv.vgrad(x, y, w, h, (150, 158, 168), (190, 196, 202))
    for rx in range(14, w, 26):
        cv.line(x + rx, y + 6, x + rx - 6, y + 26, (200, 208, 216), 2)
    wy = y + int(h * 0.64)
    cv.rect(x, wy, w, (y + h) - wy, (70, 120, 165))
    for i in range(4):
        cv.rect(x + 16 + i * 70, wy + 12 + (i % 2) * 12, 44, 3,
                (150, 195, 225))
    tw = w // 4
    for i in range(4):
        tx = x + i * tw
        base = wy + 2
        cv.poly([(tx + 8, base), (tx + tw // 2, base - 46),
                 (tx + tw - 8, base)], (238, 226, 200))
        cv.poly([(tx + tw // 2 - 7, base), (tx + tw // 2 - 7, base - 18),
                 (tx + tw // 2 + 7, base - 18), (tx + tw // 2 + 7, base)],
                (120, 84, 50))
        cv.line(tx + 10, base, tx + 2, base + 8, (90, 80, 66), 2)
        cv.line(tx + tw - 10, base, tx + tw - 2, base + 8, (90, 80, 66), 2)
    person(cv, x + int(w * 0.86), wy + 18, 24, (160, 50, 40), (40, 44, 60))
    person(cv, x + int(w * 0.58), wy + 16, 15, (40, 90, 140), (40, 44, 60))
    person(cv, x + int(w * 0.30), wy + 20, 12, (40, 120, 60), (40, 44, 60))
    for sx in range(0, 3):
        cv.rect(x + 20 + sx * 22, wy + 4, 18, 7, (190, 170, 130))
    cv.rect(x + 64, wy + 12, 18, 7, (190, 170, 130))  # 2nd sandbag row
    cv.rect(x + int(w * 0.30), wy + 20, 26, 4, (150, 120, 80))
    cv.rect(x + int(w * 0.62), wy + 22, 24, 4, (150, 120, 80))
    cv.unclip()


def scene_jets(cv, x, y, w, h):
    cv.clip(x, y, w, h)
    cv.vgrad(x, y, w, h, (158, 200, 232), (210, 228, 240))
    cv.circle(x + int(w * 0.86), y + 12, 8, (250, 226, 140))
    sy = y + int(h * 0.66)
    cv.rect(x, sy, w, (y + h) - sy, SEA)
    cv.rect(x + 12, sy + 8, 50, 3, (120, 180, 215))
    cv.rect(x + int(w * 0.60), sy + 14, 44, 3, (120, 180, 215))

    def jet(jx, jy, s):
        cv.poly([(jx, jy), (jx + 58 * s, jy - 4 * s), (jx + 74 * s, jy),
                 (jx + 58 * s, jy + 5 * s), (jx + 8 * s, jy + 5 * s)],
                (52, 62, 78))
        cv.poly([(jx + 26 * s, jy - 3 * s), (jx + 40 * s, jy - 20 * s),
                 (jx + 48 * s, jy - 20 * s), (jx + 38 * s, jy - 2 * s)],
                (40, 48, 64))
        cv.poly([(jx + 6 * s, jy - 2 * s), (jx + 12 * s, jy - 14 * s),
                 (jx + 18 * s, jy - 14 * s), (jx + 16 * s, jy - 2 * s)],
                (40, 48, 64))
        cv.ellipse(jx + 52 * s, jy - 2 * s, 7 * s, 3 * s, (170, 210, 235))
        cv.rect(jx + 34 * s, jy - 1 * s, 8 * s, 3 * s, (200, 30, 40))

    jet(x + int(w * 0.26), y + int(h * 0.42), 0.85)
    jet(x + int(w * 0.62), y + int(h * 0.16), 0.55)
    jet(x + int(w * 0.44), y + int(h * 0.60), 0.45)  # third jet, low
    cv.line(x + 8, y + int(h * 0.60) + 3, x + int(w * 0.44),
            y + int(h * 0.60), (244, 248, 250), 2)
    cv.line(x + 8, y + int(h * 0.42) + 4, x + int(w * 0.26),
            y + int(h * 0.42), (244, 248, 250), 2)
    cv.line(x + int(w * 0.42), y + int(h * 0.16) + 4,
            x + int(w * 0.62), y + int(h * 0.16), (244, 248, 250), 2)
    cv.circle(x + int(w * 0.10), y + 14, 8, (200, 40, 40))
    cv.ellipse(x + int(w * 0.16), sy + 16, 20, 5, (232, 214, 170))
    cv.line(x + int(w * 0.16), sy + 16, x + int(w * 0.16), sy, (60, 60, 60), 2)
    cv.rect(x + int(w * 0.16), sy, 14, 5, (255, 255, 255))
    cv.circle(x + int(w * 0.16) + 7, sy + 2, 2, (200, 40, 40))
    cv.unclip()


def scene_india(cv, x, y, w, h):
    cv.clip(x, y, w, h)
    cv.vgrad(x, y, w, h, (250, 238, 205), (240, 220, 180))
    cv.circle(x + int(w * 0.88), y + 12, 8, (250, 210, 120))
    by = y + int(h * 0.72)
    cv.rect(x + 8, by, w - 16, 5, (190, 170, 130))
    for i in range(5):
        cx = x + 28 + i * int((w - 56) / 4)
        cv.rect(cx - 4, by - 22, 8, 22, (232, 216, 182))
    cv.rect(x + 12, by - 30, w - 24, 8, (222, 204, 168))
    cv.ellipse(x + w // 2, by - 30, 22, 10, (214, 194, 154))
    cv.rect(x, by + 5, w, 3, (255, 153, 51))
    cv.rect(x, by + 8, w, 3, (255, 255, 255))
    cv.rect(x, by + 11, w, 3, (19, 136, 8))
    cv.rect(x, y + h - 6, w, 6, (200, 182, 140))
    fx = x + w - 30
    cv.line(fx, y + h - 6, fx, y + 22, (60, 60, 60), 2)
    cv.rect(fx, y + 22, 18, 5, (255, 153, 51))
    cv.rect(fx, y + 27, 18, 5, (255, 255, 255))
    cv.rect(fx, y + 32, 18, 5, (19, 136, 8))
    cv.circle(fx + 9, y + 29, 2, (40, 60, 140))
    cv.rect(x + int(w * 0.68), by - 2, 20, 12, (240, 240, 236))
    cv.rect(x + int(w * 0.68) + 3, by - 3, 14, 2, (40, 40, 44))
    cv.rect(x + int(w * 0.68) + 6, by - 14, 8, 11, (255, 255, 255))
    cv.circle(x + int(w * 0.68) + 10, by - 9, 2, (19, 136, 8))
    person(cv, x + int(w * 0.54), by + 4, 16, (30, 80, 160), (40, 40, 44))
    cv.unclip()


def scene_riyadh(cv, x, y, w, h):
    cv.clip(x, y, w, h)
    cv.vgrad(x, y, w, h, DUSK, (244, 214, 170))
    for bx, bh, bw in ((4, 22, 26), (34, 30, 20), (w - 62, 26, 24),
                       (w - 32, 32, 22)):
        cv.rect(x + bx, y + h - 16 - bh, bw, bh + 16, (120, 110, 120))
    tx = x + int(w * 0.42)
    cv.rect(tx, y + 8, 34, h - 24, (44, 78, 130))
    for r in range(3):
        for c in range(2):
            cv.rect(tx + 5 + c * 14, y + 14 + r * 10, 8, 6,
                    (255, 220, 130) if (r + c) % 2 else (170, 205, 235))
    cv.circle(tx + 6, y + 4, 6, (90, 90, 96))
    cv.circle(tx + 16, y + 2, 7, (105, 105, 111))
    cv.poly([(tx + 8, y + 10), (tx + 14, y + 2), (tx + 20, y + 10)],
            (250, 170, 20))
    cv.circle(x + int(w * 0.16), y + int(h * 0.30), 2, (250, 180, 40))
    cv.circle(x + int(w * 0.84), y + int(h * 0.40), 2, (250, 180, 40))
    for dx, dy in ((0.24, 0.55), (0.70, 0.50), (0.56, 0.62)):
        cv.rect(x + int(w * dx), y + int(h * dy), 4, 4, (90, 86, 80))
    cv.rect(x, y + h - 16, w, 16, (96, 90, 86))
    cv.poly([(x + int(w * 0.30), y + h - 16),
             (x + int(w * 0.34), y + h - 24),
             (x + int(w * 0.38), y + h - 16)], (70, 66, 60))
    person(cv, x + int(w * 0.78), y + h - 16, 15, (250, 200, 60),
           (40, 40, 44))
    cv.unclip()


def scene_kim(cv, x, y, w, h):
    cv.clip(x, y, w, h)
    cv.vgrad(x, y, w, h, (190, 210, 230), (232, 226, 200))
    cv.circle(x + int(w * 0.86), y + 12, 8, (250, 226, 140))
    sy = y + int(h * 0.62)
    cv.rect(x, sy, w, (y + h) - sy, SEA)
    for kx in (0.12, 0.62):
        bx = x + int(w * kx)
        cv.line(bx, y + 8, bx, sy, (70, 80, 95), 3)
        cv.line(bx + 26, y + 8, bx + 26, sy, (70, 80, 95), 3)
        cv.line(bx - 8, y + 8, bx + 34, y + 8, (70, 80, 95), 3)
        cv.line(bx + 26, y + 8, bx + 40, sy - 6, (70, 80, 95), 2)
    hx = x + int(w * 0.30)
    cv.poly([(hx, sy - 4), (hx + 76, sy - 4), (hx + 68, sy + 10),
             (hx + 8, sy + 10)], (40, 60, 90))
    for i, c in enumerate(((220, 90, 30), (40, 120, 60), (240, 200, 40))):
        cv.rect(hx + 10 + i * 18, sy - 16, 15, 12, c)
    cv.line(hx + 66, sy - 16, hx + 66, sy - 28, (60, 60, 60), 2)
    cv.poly([(hx + 66, sy - 28), (hx + 80, sy - 24), (hx + 66, sy - 20)],
            (200, 30, 40))
    for i, c in enumerate(((40, 120, 60), (220, 90, 30))):
        cv.rect(x + 8 + i * 18, sy - 12, 15, 12, c)
    cv.line(x + int(w * 0.88), y + 8, x + int(w * 0.88), sy - 4,
            (70, 80, 95), 2)
    cv.rect(x + int(w * 0.88) - 3, sy - 8, 6, 4, (70, 80, 95))
    cv.rect(x + int(w * 0.70), sy - 30, 48, 12, (30, 100, 60))
    for wx in range(3):
        cv.rect(x + int(w * 0.70) + 6 + wx * 14, sy - 26, 9, 6,
                (220, 235, 240))
    cv.circle(x + int(w * 0.70) + 8, sy - 16, 3, (30, 30, 34))
    cv.circle(x + int(w * 0.70) + 40, sy - 16, 3, (30, 30, 34))
    cv.line(x + 14, sy - 34, x + 14, sy - 20, (60, 60, 60), 2)
    cv.rect(x + 14, sy - 34, 14, 8, (200, 30, 40))
    cv.unclip()


def scene_nepal(cv, x, y, w, h):
    cv.clip(x, y, w, h)
    cv.vgrad(x, y, w, h, (170, 200, 228), (220, 228, 236))
    cv.poly([(x, y + h), (x + int(w * 0.30), y + 6),
             (x + int(w * 0.58), y + h)], (110, 118, 132))
    cv.poly([(x + int(w * 0.22), y + 16), (x + int(w * 0.30), y + 6),
             (x + int(w * 0.38), y + 16)], (245, 248, 250))
    cv.poly([(x + int(w * 0.52), y + h), (x + int(w * 0.78), y + 14),
             (x + w, y + h)], (90, 98, 114))
    cv.poly([(x + int(w * 0.72), y + 22), (x + int(w * 0.78), y + 14),
             (x + int(w * 0.84), y + 22)], (245, 248, 250))
    wy = y + int(h * 0.68)
    cv.rect(x, wy, w, (y + h) - wy, (150, 120, 80))
    for i, hx in enumerate((0.08, 0.38, 0.68)):
        bx = x + int(w * hx)
        cv.rect(bx, wy - 12, 26, 12, (210, 190, 150))
        cv.poly([(bx - 3, wy - 12), (bx + 13, wy - 22), (bx + 29, wy - 12)],
                (180, 50, 40))
    person(cv, x + int(w * 0.45), wy - 20, 13, (200, 40, 40), (30, 30, 34))
    person(cv, x + int(w * 0.70), wy - 20, 13, (40, 90, 140), (30, 30, 34))
    cv.poly([(x + int(w * 0.72), wy + 6), (x + int(w * 0.88), wy + 6),
             (x + int(w * 0.86), wy + 12), (x + int(w * 0.74), wy + 12)],
            (250, 110, 30))
    cv.poly([(x + int(w * 0.16), wy + 6), (x + int(w * 0.30), wy + 6),
             (x + int(w * 0.28), wy + 12), (x + int(w * 0.18), wy + 12)],
            (250, 110, 30))
    cv.line(x + int(w * 0.90), wy + 2, x + int(w * 0.96), wy - 12,
            (90, 70, 40), 2)
    cv.poly([(x + int(w * 0.52), wy + 8), (x + int(w * 0.58), wy - 2),
             (x + int(w * 0.64), wy + 8)], (180, 50, 40))
    cv.rect(x + int(w * 0.16), wy + 14, 22, 3, (150, 120, 80))
    cv.rect(x + int(w * 0.22), wy + 10, 10, 3, (120, 90, 60))
    cv.unclip()


def scene_court(cv, x, y, w, h):
    cv.clip(x, y, w, h)
    cv.vgrad(x, y, w, h, (232, 228, 214), (214, 206, 186))
    cx = x + int(w * 0.34)
    cv.poly([(cx - 52, y + 18), (cx, y + 4), (cx + 52, y + 18)],
            (222, 208, 178))
    cv.circle(cx, y + 13, 4, (200, 182, 150))
    for i in range(4):
        px = cx - 42 + i * 28
        cv.rect(px - 4, y + 20, 8, 24, (240, 228, 198))
    cv.rect(cx - 56, y + 44, 112, 4, (210, 196, 164))
    cv.rect(x, y + h - 8, w, 8, (190, 176, 146))
    rx, ry = x + int(w * 0.76), y + int(h * 0.62)
    cv.rect(rx, ry, 34, 4, (40, 40, 44))
    cv.poly([(rx + 34, ry), (rx + 44, ry - 2), (rx + 44, ry + 6),
             (rx + 34, ry + 4)], (40, 40, 44))
    cv.rect(rx - 4, ry - 6, 6, 10, (60, 50, 36))
    cv.circle(rx + 18, ry + 2, 14, RED)
    cv.circle(rx + 18, ry + 2, 10, (232, 228, 214))
    cv.line(rx + 8, ry + 12, rx + 28, ry - 8, RED, 3)
    cv.line(x + 12, y + h - 14, x + 30, y + h - 20, (120, 90, 50), 3)
    cv.rect(x + 28, y + h - 24, 10, 6, (120, 90, 50))
    cv.rect(x + 10, y + h - 10, 16, 4, (90, 70, 40))
    cv.line(x + w - 16, y + 8, x + w - 16, y + 32, (60, 60, 60), 2)
    cv.rect(x + w - 32, y + 8, 16, 5, (200, 30, 40))
    cv.rect(x + w - 32, y + 13, 16, 5, (255, 255, 255))
    cv.rect(x + w - 32, y + 18, 16, 4, (200, 30, 40))
    cv.rect(x + w - 32, y + 8, 7, 9, (40, 60, 140))
    # scales of justice, bottom-centre: pole, beam, two pans
    sx = x + int(w * 0.48)
    sy2 = y + h - 36
    cv.line(sx, sy2, sx, y + h - 8, (60, 50, 36), 2)
    cv.line(sx - 12, sy2, sx + 12, sy2, (60, 50, 36), 2)
    cv.circle(sx - 12, sy2 + 7, 5, (200, 170, 60))
    cv.circle(sx + 12, sy2 + 7, 5, (200, 170, 60))
    person(cv, x + int(w * 0.60), y + h - 8, 18, (20, 20, 24), (20, 20, 24))
    cv.unclip()


def scene_trump(cv, x, y, w, h):
    cv.clip(x, y, w, h)
    cv.vgrad(x, y, w, h, (168, 205, 232), (214, 228, 240))
    bx = x + int(w * 0.20)
    bw = int(w * 0.60)
    cv.rect(bx, y + int(h * 0.34), bw, int(h * 0.42), (242, 240, 232))
    cv.rect(bx - 8, y + int(h * 0.30), bw + 16, 5, (228, 224, 212))
    for i in range(4):
        px = bx + 12 + i * int((bw - 24) / 3)
        cv.rect(px - 3, y + int(h * 0.40), 6, int(h * 0.30), (255, 255, 255))
    cv.rect(bx + bw // 2 - 14, y + int(h * 0.52), 28, int(h * 0.24),
            (60, 60, 64))
    cv.line(bx + bw // 2, y + int(h * 0.30), bx + bw // 2, y + 4,
            (60, 60, 60), 2)
    cv.rect(bx + bw // 2, y + 4, 16, 4, (200, 30, 40))
    cv.rect(bx + bw // 2, y + 8, 16, 4, (255, 255, 255))
    cv.rect(bx + bw // 2, y + 12, 16, 4, (200, 30, 40))
    cv.rect(bx + bw // 2, y + 4, 7, 12, (40, 60, 140))
    cv.rect(x, y + int(h * 0.76), w, (y + h) - int(h * 0.76), (80, 140, 70))
    tx = x + int(w * 0.66)
    ty = y + int(h * 0.80)
    cv.rect(tx, ty, 40, 7, (60, 80, 50))
    cv.rect(tx + 8, ty - 5, 18, 5, (60, 80, 50))
    cv.line(tx + 24, ty - 3, tx + 42, ty - 3, (50, 66, 42), 3)
    for wx in (8, 20, 32):
        cv.circle(tx + wx, ty + 7, 3, (30, 30, 34))
    person(cv, x + int(w * 0.52), y + int(h * 0.76), 16, (60, 80, 50),
           (40, 40, 44))
    cv.circle(x + int(w * 0.88), y + int(h * 0.86), 7, (220, 190, 130))
    cv.rect(x + int(w * 0.88) - 7, y + int(h * 0.86) - 2, 14, 3,
            (180, 150, 90))
    draw_text(cv, "sans_b", 10, x + int(w * 0.88) - 3,
              y + int(h * 0.86) + 5, "$", (60, 50, 30))
    cv.unclip()


def scene_bougainville(cv, x, y, w, h):
    """v4: a polling station, not a palm island. A big ballot box on a
    table, two voters holding ticked ballots, a third voter in the
    queue - the vote is the picture, the island is only a small green
    strip at the back."""
    cv.clip(x, y, w, h)
    cv.vgrad(x, y, w, h, (158, 200, 232), (222, 232, 240))
    cv.circle(x + int(w * 0.86), y + 12, 8, (250, 226, 140))
    gy = y + int(h * 0.66)
    cv.rect(x, gy, w, (y + h) - gy, (110, 170, 90))
    cv.ellipse(x + int(w * 0.20), gy + 10, 26, 6, (70, 150, 70))
    cv.ellipse(x + int(w * 0.80), gy + 12, 22, 5, (70, 150, 70))
    # polling table + big ballot box, centre
    cv.rect(x + int(w * 0.30), gy - 6, int(w * 0.44), 8, (120, 90, 50))
    cv.rect(x + int(w * 0.30), gy + 2, 6, (y + h) - gy - 2, (100, 74, 42))
    cv.rect(x + int(w * 0.68), gy + 2, 6, (y + h) - gy - 2, (100, 74, 42))
    bx = x + int(w * 0.40)
    cv.rect(bx, gy - 30, 40, 24, (240, 240, 236))
    cv.rect(bx + 4, gy - 32, 32, 3, (40, 40, 44))
    cv.rect(bx + 14, gy - 44, 12, 13, (200, 30, 40))  # ballot going in
    cv.rect(bx + 30, gy - 40, 10, 13, (255, 255, 255))
    cv.line(bx + 31, gy - 34, bx + 34, gy - 31, (30, 160, 60), 2)
    cv.line(bx + 34, gy - 31, bx + 39, gy - 38, (30, 160, 60), 2)
    # voters: one left holding a ticked ballot up, one right queuing
    person(cv, x + int(w * 0.16), gy - 4, 26, (30, 80, 160), (40, 40, 44))
    cv.rect(x + int(w * 0.16) + 6, gy - 34, 10, 13, (255, 255, 255))
    cv.line(x + int(w * 0.16) + 7, gy - 28, x + int(w * 0.16) + 10,
            gy - 25, (30, 160, 60), 2)
    cv.line(x + int(w * 0.16) + 10, gy - 25, x + int(w * 0.16) + 15,
            gy - 32, (30, 160, 60), 2)
    person(cv, x + int(w * 0.86), gy - 4, 26, (200, 40, 40), (40, 40, 44))
    person(cv, x + int(w * 0.70), gy - 4, 20, (40, 120, 60), (40, 40, 44))
    cv.unclip()


def scene_google(cv, x, y, w, h):
    """v4: an exterior data-centre building, not a hall of lights. A
    long grey-blue building with lit server windows, the four-colour
    logo dots as a sign, a construction crane and two workers with a
    server pallet in front - it reads as a data centre being built."""
    cv.clip(x, y, w, h)
    cv.vgrad(x, y, w, h, (200, 214, 230), (232, 236, 240))
    by = y + int(h * 0.78)
    cv.rect(x, by, w, (y + h) - by, (140, 146, 140))
    # the building: long block, flat roof, glass front
    bx, bw = x + int(w * 0.10), int(w * 0.80)
    cv.rect(bx, y + int(h * 0.20), bw, by - y - int(h * 0.20), (70, 84, 110))
    cv.rect(bx, y + int(h * 0.20), bw, 5, (50, 62, 86))
    cv.rect(bx + 8, y + int(h * 0.28), bw - 16, int(h * 0.34),
            (30, 48, 74))
    for r in range(2):
        for c in range(9):
            col = ((255, 220, 130) if (r + c) % 3 == 0 else
                   (120, 200, 140) if (r + c) % 3 == 1 else (150, 190, 235))
            cv.rect(bx + 14 + c * 15, y + int(h * 0.32) + r * 13, 10, 8, col)
    # entrance doors + logo sign above the roof line
    cv.rect(bx + bw // 2 - 12, by - 18, 24, 18, (240, 242, 244))
    cv.line(bx + bw // 2, by - 18, bx + bw // 2, by, (70, 84, 110), 2)
    lx, ly = x + int(w * 0.50), y + int(h * 0.10)
    cv.circle(lx - 10, ly, 5, (66, 133, 244))
    cv.circle(lx, ly, 5, (234, 67, 53))
    cv.circle(lx + 10, ly, 5, (251, 188, 5))
    cv.circle(lx + 20, ly, 5, (52, 168, 83))
    # construction crane at the left + workers and server pallet
    cv.line(x + 10, by, x + 10, y + int(h * 0.30), (90, 96, 104), 3)
    cv.line(x + 10, y + int(h * 0.30), x + 34, y + int(h * 0.30),
            (90, 96, 104), 3)
    cv.line(x + 32, y + int(h * 0.30), x + 32, y + int(h * 0.38),
            (90, 96, 104), 1)
    cv.rect(x + 29, y + int(h * 0.38), 6, 5, (90, 96, 104))
    person(cv, x + int(w * 0.30), by, 16, (30, 80, 160), (40, 40, 44))
    person(cv, x + int(w * 0.58), by, 16, (250, 200, 60), (40, 40, 44))
    cv.rect(x + int(w * 0.42), by - 12, 20, 12, (180, 160, 120))
    cv.rect(x + int(w * 0.42), by - 12, 20, 3, (140, 120, 80))
    tx = x + int(w * 0.74)  # delivery truck at the gate
    cv.rect(tx, by - 12, 30, 10, (240, 242, 244))
    cv.rect(tx + 30, by - 8, 10, 8, (70, 84, 110))
    cv.circle(tx + 8, by + 1, 3, (30, 30, 34))
    cv.circle(tx + 32, by + 1, 3, (30, 30, 34))
    cv.unclip()


def scene_clipper(cv, x, y, w, h):
    """Europa Clipper Earth flyby, Thu 3 Dec 2026 20:14 UTC (NASA/JPL):
    closest pass ~3,200 km west of Africa. Black sky, stars, Earth big
    at bottom-left, the gold probe with long blue solar wings mid-frame
    on a dotted flyby arc."""
    cv.clip(x, y, w, h)
    cv.rect(x, y, w, h, (8, 12, 28))
    for sx, sy2, r in ((0.08, 0.18, 2), (0.22, 0.10, 1), (0.38, 0.22, 2),
                       (0.55, 0.12, 1), (0.72, 0.20, 2), (0.90, 0.10, 1),
                       (0.15, 0.38, 1), (0.85, 0.38, 2), (0.30, 0.55, 1),
                       (0.62, 0.48, 1)):
        cv.circle(x + int(w * sx), y + int(h * sy2), r, (255, 255, 255))
    ex, ey, er = x + int(w * 0.16), y + int(h * 0.78), 34
    cv.circle(ex, ey, er, (40, 110, 200))
    cv.ellipse(ex - 6, ey - 8, 12, 7, (60, 160, 80))
    cv.ellipse(ex + 10, ey + 8, 10, 6, (60, 160, 80))
    cv.ellipse(ex - 2, ey + 2, 14, 4, (240, 244, 248))
    px, py = x + int(w * 0.55), y + int(h * 0.42)
    for t in range(0, 11):
        ax = ex + int((px - ex) * t / 10)
        ay = ey - int((ey - py) * t / 10) - int(
            14 * math.sin(math.pi * t / 10))
        cv.circle(ax, ay, 2, (200, 210, 230))
    cv.rect(px - 26, py - 3, 12, 6, (30, 60, 140))
    cv.rect(px - 14, py - 5, 16, 10, (220, 170, 60))
    cv.rect(px + 2, py - 3, 12, 6, (30, 60, 140))
    cv.rect(px - 4, py - 9, 8, 4, (240, 240, 240))
    cv.unclip()

# ---- world map ----
CONTINENTS = [
    [(-168, 66), (-140, 70), (-120, 72), (-95, 80), (-85, 73), (-78, 66),
     (-82, 58), (-76, 52), (-65, 60), (-60, 62), (-55, 47), (-70, 42),
     (-75, 35), (-80, 32), (-81, 26), (-84, 30), (-88, 29), (-90, 21),
     (-94, 17), (-97, 16), (-105, 20), (-110, 24), (-115, 28),
     (-125, 40), (-140, 60), (-165, 60)],
    [(-45, 60), (-30, 68), (-20, 70), (-35, 76), (-55, 74), (-58, 64)],
    [(-80, 10), (-60, 5), (-50, 0), (-35, -8), (-40, -20), (-48, -28),
     (-58, -35), (-65, -45), (-70, -52), (-73, -40), (-75, -20), (-80, -5)],
    [(-17, 15), (-10, 30), (0, 35), (10, 37), (20, 32), (30, 31),
     (35, 28), (40, 15), (48, 11), (51, 10), (43, 0), (40, -10),
     (35, -20), (30, -30), (20, -35), (15, -30), (12, -18), (13, -5),
     (9, 4), (-8, 5), (-15, 10)],
    [(-10, 36), (-9, 43), (-2, 48), (0, 50), (5, 53), (8, 57), (18, 56),
     (21, 55), (28, 59), (30, 70), (40, 68), (55, 70), (70, 72), (90, 75),
     (110, 74), (130, 72), (150, 70), (170, 66), (178, 65), (170, 60),
     (162, 55), (158, 50), (150, 45), (140, 40), (135, 35), (130, 32),
     (127, 35), (122, 38), (120, 30), (115, 22), (108, 18), (105, 10),
     (100, 8), (98, 15), (95, 20), (90, 22), (85, 20), (80, 15),
     (77, 8), (75, 12), (72, 20), (66, 25), (60, 25), (57, 26),
     (52, 28), (48, 30), (44, 29), (40, 32), (36, 36), (30, 36),
     (26, 38), (22, 36), (19, 40), (15, 44), (12, 44), (8, 44),
     (3, 43), (-2, 37), (-6, 36)],
    [(113, -22), (114, -30), (115, -35), (120, -34), (125, -32), (130, -32),
     (135, -35), (140, -38), (145, -38), (150, -37), (153, -30),
     (150, -22), (146, -19), (142, -15), (142, -11), (136, -12),
     (132, -12), (130, -13), (126, -14), (122, -17), (118, -20)],
    [(-5, 50), (-3, 53), (-5, 56), (-2, 58), (0, 53)],
]

# (lon, lat, number, dx, dy): one dot for each of the 12 pictured
# stories with a place on Earth; 13 (Clipper) flies in space.
PINS = [
    (30.5, 50.4, "1", 0, -8),
    (56.5, 26.5, "2", 30, -18),
    (34.5, 31.5, "3", -16, -10),
    (126.0, 30.0, "4", 16, 12),
    (77.2, 28.6, "5", 16, 14),
    (46.7, 24.7, "6", -2, 14),
    (117.7, 39.1, "7", 0, -14),
    (84.0, 28.4, "8", -20, -6),
    (-77.0, 38.9, "9", -22, -14),
    (-77.0, 38.9, "10", 24, 14),
    (155.0, -6.0, "11", 14, -6),
    (-84.4, 33.7, "12", -6, 24),
]


def draw_map(cv, x, y, w, h):
    cv.clip(x, y, w, h)
    cv.rect(x, y, w, h, NAVY)
    for gx in range(1, 8):
        cv.vline(x + gx * w // 8, y, h, (38, 54, 96), 1)
    for gy in range(1, 4):
        cv.hline(x, y + gy * h // 4, w, (38, 54, 96), 1)
    for cont in CONTINENTS:
        pts = [(x + (lon + 180) / 360.0 * w,
                y + (75 - lat) / 130.0 * h) for lon, lat in cont]
        cv.poly(pts, (232, 214, 170))
    for lon, lat, num, dx, dy in PINS:
        px = x + (lon + 180) / 360.0 * w
        py = y + (75 - lat) / 130.0 * h
        qx, qy = px + dx, py + dy
        if dx or dy:
            cv.line(px, py, qx, qy, (255, 255, 255), 1)
            cv.circle(px, py, 2, (255, 255, 255))
        cv.circle(qx, qy, 9, RED)
        nw = text_width("sans_b", 11, num)
        draw_text(cv, "sans_b", 11, qx - nw / 2, qy + 4, num,
                  (255, 255, 255))
    cv.unclip()


# ---- the 38 verified stories ----
# Popularity order; 1-13 are pictured. v4-fix restores 4 of the 6 tail
# stories v4 cut (UAE quits Quad, Denmark nuclear deal, Argentina
# passports, Brent crude - all verified 3 Dec in research-notes.md);
# Serbia NIS waiver and India rupee stay cut: verified, but the 2-column
# 16pt list holds 13 rows a side, so 38 is the honest cap.
STORIES = [
    ("KYIV", "Missile hits mall, 4 killed"),
    ("HORMUZ", "LNG tanker hit"),
    ("GAZA", "Storm floods 20,000 tents"),
    ("CHINA SEA", "Jets patrol, Japan scrambles"),
    ("INDIA", "Votes 850 seats, 33% women"),
    ("RIYADH", "Houthi debris hits tower"),
    ("TIANJIN", "Kim's China visit ends"),
    ("NEPAL", "Flood toll now 5,366"),
    ("WASHINGTON", "Court may end AR-15 bans"),
    ("WASHINGTON", "Trump: $1.5tn cannot be cut"),
    ("BOUGAINVILLE", "PNG rejects bid 81-25"),
    ("GEORGIA", "Google to spend $17bn"),
    ("SPACE", "Clipper flies by Earth tonight"),
    ("DETROIT", "Ford recall 704,152"),
    ("HORMUZ", "Tanker hits mine"),
    ("HORMUZ", "US stops 12 drones"),
    ("BERLIN", "Envoy summoned"),
    ("D.C.", "Epstein bill to Trump"),
    ("ISRAEL", "Eisenkot deal back"),
    ("SEOUL", "Kim term upheld"),
    ("NOVEMBER", "Month past 2°C"),
    ("SUDAN", "Famine 'flashing red'"),
    ("FBI", "Yadav worked for RAW"),
    ("RUSSIA", "Petrol output -24%"),
    ("CHINA", "Space weapon test"),
    ("OPENAI", "GPT-6 saved"),
    ("PARIS", "Macron on AI hiring"),
    ("OSLO", "Nobel chair ousted"),
    ("NATO", "Rubio war warning"),
    ("ARGENTINA", "BHP $8.7bn"),
    ("INDIA", "Accenture Jio $480m"),
    ("MALAYSIA", "PM acquitted"),
    ("JERUSALEM", "Bread listed"),
    ("LOS ANGELES", "Wildlife bridge"),
    ("ABU DHABI", "Quits Quad"),
    ("DENMARK", "Nuclear deal"),
    ("ARGENTINA", "Passports cut"),
    ("BRENT", "Crude $95.33 up"),
]

# Continent colour per story (NORTH AMERICA blue, EUROPE purple,
# MIDDLE EAST red, AFRICA orange, ASIA green, OCEANIA teal, SOUTH
# AMERICA brown, GLOBAL grey).
LIST_CONT = [
    PURPLE, RED, RED, GREEN, GREEN, RED, GREEN, GREEN, BLUE, BLUE,
    TEAL, GREEN, (102, 102, 102), BLUE, RED, RED, PURPLE, BLUE, RED,
    GREEN, (102, 102, 102), ORANGE, BLUE, PURPLE, GREEN,
    (102, 102, 102), PURPLE, PURPLE, PURPLE, BROWN, GREEN, GREEN,
    RED, BLUE, RED, PURPLE, BROWN, (102, 102, 102),
]

# Source outlet for each list story 14-38 (grey, right side of the row).
SOURCES = [
    "AP", "Reuters", "NYT", "Reuters", "CNN", "Reuters", "Reuters",
    "AP", "AP", "FBI", "Reuters", "Pentagon", "Reuters", "Reuters",
    "CNN", "Reuters", "Reuters", "Reuters", "Reuters", "UN", "AP",
    "Reuters", "Reuters", "Reuters", "Equiti",
]

# Big cards: (scene, number, title line 1, title line 2, location,
# subtitle, why-it-matters line 1, line 2, source, badge). Badges as in
# fix2: CONFIRMED green, OFFICIAL blue, REPORTED amber, CLAIM red.
BIG_CARDS = [
    (scene_kyiv, "1", "MISSILE HITS KYIV", "MALL - 4 KILLED", "KYIV",
     "Oasis mall - 4 killed, 7 wounded",
     "A crowded mall, hit on a weekday morning.",
     "The mall sits above a metro station.",
     "Reuters", "CONFIRMED"),
    (scene_hormuz, "2", "LNG TANKER HIT IN", "HORMUZ STRAIT",
     "HORMUZ STRAIT", "LNG carrier hit in the strait",
     "Tankers in the strait are now targets.",
     "Brent crude jumped past $95 a barrel.",
     "Reuters", "CLAIM"),
    (scene_gaza, "3", "STORM FLOODS 20,000", "GAZA TENTS", "GAZA",
     "Storm floods 20,000 tents",
     "Families are sheltering in tents, not homes.",
     "67 sites flooded; a 5-year-old drowned.",
     "Reuters", "CONFIRMED"),
]

SMALL_CARDS = [
    (scene_jets, "4", "CHINA JETS PATROL;", "JAPAN SCRAMBLES",
     "EAST CHINA SEA", "Jets patrol, Japan alert", "OFFICIAL"),
    (scene_india, "5", "INDIA VOTES 850", "SEATS, 33% WOMEN", "NEW DELHI",
     "Lok Sabha to 850 seats", "OFFICIAL"),
    (scene_riyadh, "6", "HOUTHI DEBRIS HITS", "RIYADH TOWER", "RIYADH",
     "Debris hits tower, 4 hurt", "OFFICIAL"),
    (scene_kim, "7", "KIM'S CHINA VISIT", "ENDS IN TIANJIN", "TIANJIN",
     "Visit ends in Tianjin", "CONFIRMED"),
    (scene_nepal, "8", "NEPAL FLOOD TOLL", "NOW 5,366", "NEPAL",
     "3,915 declared dead", "OFFICIAL"),
    (scene_court, "9", "COURT MAY END", "AR-15 BANS", "WASHINGTON",
     "Split on AR-15 bans", "REPORTED"),
    (scene_trump, "10", "TRUMP: $1.5TN", "CANNOT BE CUT", "WASHINGTON",
     "$1.5tn military budget", "REPORTED"),
    (scene_bougainville, "11", "PNG REJECTS", "BOUGAINVILLE 81-25",
     "BOUGAINVILLE", "Vote rejected 81-25", "OFFICIAL"),
    (scene_google, "12", "GOOGLE TO SPEND", "$17BN IN GEORGIA", "GEORGIA",
     "Data centres in Georgia", "REPORTED"),
    (scene_clipper, "13", "EUROPA CLIPPER", "FLIES BY EARTH", "SPACE",
     "20:14 UTC, 3,200 km", "OFFICIAL"),
]

BADGE_COLORS = {"CONFIRMED": GREEN, "OFFICIAL": BLUE,
                "REPORTED": (200, 140, 0), "CLAIM": RED}

NUMBERS = [
    ("4", "KILLED IN KYIV", (255, 255, 255)),
    ("5,366", "NEPAL FLOOD TOLL", (255, 255, 255)),
    ("20:14", "UTC CLIPPER FLYBY", GOLD),
    ("$17BN", "GOOGLE IN GEORGIA", GOLD),
    ("850", "SEATS IN INDIA'S HOUSE", (255, 255, 255)),
    ("20,000", "TENTS FLOODED IN GAZA", (255, 255, 255)),
]

REGIONS = [
    ("NORTH AMERICA", BLUE), ("SOUTH AMERICA", BROWN),
    ("EUROPE", PURPLE), ("MIDDLE EAST", RED),
    ("AFRICA", ORANGE), ("ASIA", GREEN), ("OCEANIA", TEAL),
    ("GLOBAL", (102, 102, 102)),
]


def strip(cv, y, h, label, text):
    cv.rect(12, y, 1000, h, NAVY)
    lx = draw_text(cv, "sans_b", 13, 22, y + h - 9, label, RED)
    draw_fit(cv, "serif_b", text, 1000 - (lx - 12) - 24, lx + 12, y + h - 8,
             (255, 255, 255), 16, 14.5)


def badge(cv, x, y, text, size):
    bw = int(text_width("sans_b", size, text)) + 14
    cv.rect(x - bw, y, bw, size + 8, BADGE_COLORS[text])
    text_center(cv, "sans_b", size, x - bw // 2, y + size + 2, text,
                (255, 255, 255))
    return bw


def build():
    cv = CV(W, H, CREAM)
    cv.frame(3, 3, W - 6, H - 6, INK, 3)
    cv.frame(9, 9, W - 18, H - 18, INK, 1)
    # masthead: navy title band is the page's anchor; white cards below
    text_center(cv, "serif_b", 42, 512, 48, "THE WORLD TODAY", NAVY)
    cv.hline(12, 55, 1000, RED, 2)
    text_center(cv, "serif_b", 13, 512, 71,
                "THURSDAY 3 DECEMBER 2026  -  38 STORIES  -  8 REGIONS", INK)
    # coloured region strip
    widths = []
    total = 0.0
    for name, _ in REGIONS:
        tw = text_width("sans_b", 11.5, name) + 26
        widths.append(tw)
        total += tw
    rx = 12
    for (name, col), tw in zip(REGIONS, widths):
        bw = int(round(tw / total * 1000))
        cv.rect(rx, 77, bw, 18, col)
        text_center(cv, "sans_b", 11.5, rx + bw // 2, 90, name,
                    (255, 255, 255))
        rx += bw
    strip(cv, 97, 26, "THE DAY IN ORDER",
          "Thu 08:50 Kyiv mall hit, 4 killed  -  Hormuz tanker hit  -  "
          "Gaza storm  -  China jets")
    strip(cv, 125, 26, "THE DAY IN UTC",
          "01:59 Riyadh tower  -  08:50 Kyiv mall  -  India votes  -  "
          "Kim visit ends")
    # 3 BIG white cards: scene on top, title + subtitle + WHY IT
    # MATTERS + source on white below. No black caption blocks.
    cw, chh = 330, 240
    for i, (scene, num, line1, line2, loc, sub, why1, why2, src, bdg) in \
            enumerate(BIG_CARDS):
        cx = 12 + i * (cw + 5)
        cy = 155
        cv.rect(cx, cy, cw, chh, CARD)
        cv.frame(cx, cy, cw, chh, CARD_EDGE, 1)
        scene(cv, cx + 1, cy + 1, cw - 2, 134)
        cv.rect(cx + 2, cy + 2, 28, 28, NAVY)
        text_center(cv, "sans_b", 16, cx + 16, cy + 23, num,
                    (255, 255, 255))
        badge(cv, cx + cw - 3, cy + 5, bdg, 10)
        lw = int(text_width("sans_b", 10, loc)) + 14
        cv.rect(cx + 2, cy + 134 - 18, lw, 18, NAVY)
        draw_text(cv, "sans_b", 10, cx + 9, cy + 134 - 5, loc,
                  (255, 255, 255))
        draw_fit(cv, "serif_b", line1, cw - 24, cx + 12, cy + 158,
                 INK, 21, 17)
        draw_fit(cv, "serif_b", line2, cw - 24, cx + 12, cy + 180,
                 INK, 21, 17)
        draw_fit(cv, "serif_b", sub, cw - 24, cx + 12, cy + 198,
                 INK, 14.5, 13)
        draw_fit(cv, "serif", "WHY: " + why1, cw - 24, cx + 12,
                 cy + 212, RED, 12, 10.5)
        draw_fit(cv, "serif", why2, cw - 24, cx + 12,
                 cy + 224, RED, 12, 10.5)
        draw_text(cv, "sans", 9.5, cx + 12, cy + 236, "Source: " + src,
                  MIDGREY)
    # 10 SMALL white cards, 5 across x 2 down
    scw, sch = 196, 150
    for i, (scene, num, line1, line2, loc, sub, bdg) in enumerate(
            SMALL_CARDS):
        cx = 12 + (i % 5) * 201
        cy = 401 + (i // 5) * (sch + 5)
        cv.rect(cx, cy, scw, sch, CARD)
        cv.frame(cx, cy, scw, sch, CARD_EDGE, 1)
        scene(cv, cx + 1, cy + 1, scw - 2, 76)
        cv.rect(cx + 2, cy + 2, 22, 22, NAVY)
        text_center(cv, "sans_b", 13, cx + 13, cy + 18, num,
                    (255, 255, 255))
        badge(cv, cx + scw - 3, cy + 4, bdg, 9)
        lw = int(text_width("sans_b", 9, loc)) + 12
        cv.rect(cx + 2, cy + 76 - 15, lw, 15, NAVY)
        draw_text(cv, "sans_b", 9, cx + 8, cy + 76 - 4, loc,
                  (255, 255, 255))
        draw_fit(cv, "serif_b", line1, scw - 16, cx + 8, cy + 98,
                 INK, 15.5, 13)
        draw_fit(cv, "serif_b", line2, scw - 16, cx + 8, cy + 120,
                 INK, 15.5, 13)
        draw_fit(cv, "serif_b", sub, scw - 16, cx + 8, cy + 140,
                 INK, 14.5, 13)
    # IN NUMBERS strip (ny=710: 4px cream above and below it, so the
    # bottom block can start at by=754 with a 4px gap too)
    ny = 710
    cv.rect(12, ny, 1000, 40, NAVY)
    draw_text(cv, "sans_b", 10, 22, ny + 11, "IN NUMBERS", RED)
    cell = 1000 // 6
    for i, (num, lab, col) in enumerate(NUMBERS):
        cx = 12 + i * cell
        if i:
            cv.vline(cx, ny + 4, 32, (60, 76, 120), 1)
        size = fit_size("serif_b", num, cell - 16, 22)
        text_center(cv, "serif_b", size, cx + cell // 2, ny + 28, num, col)
        ls = fit_size("sans_b", lab, cell - 12, 9)
        text_center(cv, "sans_b", ls, cx + cell // 2, ny + 38, lab,
                    (200, 208, 226))
    # bottom: list left (25 items, 14-38, two columns of 13/12), map +
    # DATE CHECK + LEFT OUT right. The list is a fixed table, every row
    # a true 16pt, no shrinking (the old draw_fit shrank 11 of 25
    # titles to 14.5-15.5pt - that was the untidiness):
    #   number  "%02d" serif_b 16 at x0+6 (all two digits, one width);
    #   place   serif_b 16 at x0+34 (fixed start);
    #   title   serif 16, 8px after the place, no " - " prefix (the
    #           place's continent colour already separates it);
    #   source  sans_b 9 right-aligned ending at x0+316, so the source
    #           column has a straight right edge and every title keeps
    #           >=8px clear of its source. Two titles were shortened in
    #           STORIES so they fit at 16pt: "Ford recalls 704,152" ->
    #           "Ford recall 704,152" (was 1.2px over), "Accenture-Jio
    #           $480m" -> "Accenture Jio $480m" (was 0.2px over).
    #           (Left-aligning the sources was measured and rejected:
    #           it would force 27-36px cuts to "Ford recall 704,152"
    #           and "Wildlife bridge" - deleting the number/word.)
    #   A literally fixed title-x is impossible at 16pt in a 316px
    #   column (longest title ~188px vs ~89px available), so the title
    #   starts after its place - but every other column is fixed, so
    #   each column still reads as a straight table.
    # Vertical: header bars are 20px and the first baseline is by+42,
    # so the first row's ink top (baseline-12) sits 10px below the bar
    # - rows 14 DETROIT and 27 PARIS no longer touch the black header
    # (they did: old first baseline by+32 put ink top 4px INSIDE it).
    # Pitch 16.7 keeps 16pt rows distinct and leaves >=14px of clear
    # cream between the last row's ink and the inner frame at y=1014.
    by = 754
    cv.rect(12, by, 640, 20, NAVY)
    draw_text(cv, "sans_b", 14, 22, by + 15,
              "THE REST OF THE DAY - 14 TO 38", (255, 255, 255))
    cv.rect(660, by, 352, 20, NAVY)
    draw_text(cv, "sans_b", 14, 670, by + 15,
              "WORLD MAP - 12 PINNED, 13 IN SPACE",
              (255, 255, 255))
    for j, (place, title) in enumerate(STORIES[13:]):
        n = 14 + j
        col = j // 13            # 0: items 14-26, 1: items 27-38
        row = j % 13
        x0 = 12 if col == 0 else 336
        yy = by + 42 + row * 16.7
        c = LIST_CONT[n - 1]
        draw_text(cv, "serif_b", 16, x0 + 6, yy, "%02d" % n, c)
        pw = text_width("serif_b", 16, place)
        draw_text(cv, "serif_b", 16, x0 + 34, yy, place, c)
        src = SOURCES[j]
        sw = text_width("sans_b", 9, src)
        tw_ = text_width("serif", 16, title)
        if x0 + 34 + pw + 8 + tw_ > x0 + 316 - sw - 8:
            OVERFLOWS.append((title, "serif", 16,
                              316 - 34 - pw - sw - 16))
        draw_text(cv, "serif", 16, x0 + 34 + pw + 8, yy, title, INK)
        draw_text(cv, "sans_b", 9, x0 + 316 - sw, yy, src, MIDGREY)
    draw_map(cv, 660, by + 30, 352, 96)
    dy = by + 130
    cv.frame(660, dy, 352, 46, RED, 2)
    draw_text(cv, "sans_b", 11, 670, dy + 12, "DATE CHECK", RED)
    draw_text(cv, "serif", 11, 670, dy + 27,
              "Every story here happened or was first", INK)
    draw_text(cv, "serif", 11, 670, dy + 42,
              "reported on Thu 3 Dec 2026 - see LEFT OUT.", INK)
    ly = dy + 50
    cv.frame(660, ly, 352, 52, RED, 2)
    draw_text(cv, "sans_b", 11, 670, ly + 11, "LEFT OUT:", RED)
    draw_fit(cv, "serif", "Buffett died 1 Dec  -  Estonia shut 1 Dec",
             332, 670, ly + 24, INK, 10.5, 10)
    draw_fit(cv, "serif",
             "Mauritania boat 224 (1-2 Dec)  -  Kyiv Wed toll 24 (2 Dec)",
             332, 670, ly + 36, INK, 10.5, 10)
    draw_fit(cv, "serif",
             "Sanchez 30 Nov  -  Duterte plea 30 Nov  -  Sarkozy 30 Nov",
             332, 670, ly + 48, INK, 10.5, 10)
    return cv


def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    cv = build()
    path = os.path.join(outdir, "entry.png")
    with open(path, "wb") as f:
        f.write(cv.png_bytes())
    print("wrote", path)
    if OVERFLOWS:
        print("OVERFLOWS:", OVERFLOWS)
    else:
        print("no overflows")


FONT_BLOB = r"""
c-oA+3$wD=mM!>KilfpZMP7O9MG-+k<c&}4ZctPZAE4qB)ZgCb{_>p6JXKMBBeohlgavEOvBn%@PR#$2uFp~6`TzLe|B?UWKfdq(
H-`O&)liK5&;O|YR{iJO&)+}(@&A6`fS-eEzg6ov{XMAm`}YVz|Nenu|M?$8?R(4;IeGi~d%3Qv^{pB3(x*XUnVbS4RRpXt$&&N1
Tc1gicB#{?<|=xJ7Ys<nOL7m($g2vD*X>ge^{yX&=RY4pfkU(IxNC5_kMSECZXmU7b#obG?N+&lcy+^VRD&k^9Qz)TW%O{RY+M*Y
;<q8oFNyJ8asZ@4gywBy(raY+QQN6vI7aR-mc^HA>a%?JuUuff7VkA}0H;UB68&X^tZvT3d>zDZ_1Nw<PQ6dQ!KUnP^cvLzLo5t0
kLKaowJ+XqOI*C#(A=^~@}3;Q(%CIKcS)&tag5dZw-W2ST8S_D<l=~Wd%8Nh#O0sm{D1!O`+DN|Z#eO@p44B~6Z@_wO8=~9yw&P&
k*p~f#fRsEY9+J9i=I@8kRjaJ&q#&e2O{y`sNZ8p{2JzGG=lo|`VMor>dFC_xuFOI&lnzmp3-LHf7-hfhsULo^s%9?_TJpVwf%T3
ueVFv9W?3(WNI!%s`|!CWUbI<tBqDNcB!d<S<WEyTq<3XJ~o+9pGBKUM&1pA%bCeN!2u`p@V<s*?+o2lqL;<W#a>4BOX8VesD7A@
-Mw9g5|$#!E4rB6pU~O&gvve@*GZ!STolKuP0YzMoZpQe=``Cz8izW$x$bSJZ7qG3D8lK!Ljk;yK};feAMG3#z`;QtG5_Q%UYqL|
))jF4A!t}TMb*QqQBtf4ok>U6xIJ*>Re`39#j~Gx-T7!;1_%&bp{LTajW34esXtb!16e&z)5h-ZRlw7W#asHaC0BWrKORe8OuXl7
J3-i?Q2DGyqP3H@%8;ve8V?KX{Y0hsdsGPGHxmEZQ{=C>{OlV1_y6fX<FeJ|mwuYf+dR@jJCKMR5%F2*b6~e$M@hVl@^I<Yr^afs
!Xh2%49>C;xAjJ+Jc@K4w^xa1Y+vvYOxqa}F9$>Zm`npK>>oxjzehEcIXUSzL=WEU!mOnRl=Igy=9`<et4PaxsmV}tZy*-D;FOuR
Qt3+t_DIU3MmKniAmO^hnmY<^O@Y=fXRjSs1nORp(Dl_2hJj`68)Lb8?*!#(IIxVgBj{pcD*!Wo#S|7V$z@r}e9QC3)-qxQk5!4&
aK1Su*$kYH50G+Qe6Zk*lR!dtPXpTgbil3FF7}O3iQzBWPo2(W+V2UMU@Kn4!n_bs9fk3mSs&%PPk&CCjpDjztkQ5Owi&xUAS7jY
kBfz#-qTmyaVK8y%Szib-p7D{uFY`{HG#>ad{U=++LoY+Bk6$EECN-oW%D&=S=k6GYhyTd)P;@-lm|zk9h{;O$D4P1*Xf=whkirb
&_I}*#noaV@IBZ)bela1{`jOdAKu3SHUh>n7xo|1*}WD|##OI>DsP?*xFfyLMm8;u>r|0C$<AlUOfTIMvRm{@Fpru|@0va<iret5
wl&!SoB5J|32c4%tc22~ZhxBAQulGH8nw|i$(E<H6+it!T<LejQPtmmkvRGnz>)PY5!8S2Nz-!H$bulJ&ZkFk^{p#~=wL@O+UGld
o}4${Qb%;_p24-9cIxf#{%AK*ZZKL4u5UpjFPn`jdn+CPQl7mpr_2d*l#<Xp-(6AZXsGS?_s`<<ZN(MWBo4+3PC0vuAFj}(rQC;#
f?#29ekNP3U2aZi35<Gcd^NAG7fyOowmVOsLN>-ObrLGu2>u=wq6!MoV~ZFf{YF{1l=Vq-NV`L*3+tkeSLnrt18-NMj$E83GN*=>
+j6oS2ppk=68d_)Hp6heAPYAd%t*#2`lenv>YcROEjpvjfbQJV&gyYMF^^<v4;To4J^Qk8vIVvYJHX0<fQkAAWqu#}rr-m}t^z)d
aASXW!fbe-9;7{(Zt5bkNsRS0-=+rZ-73DSU#k}eZ`JN{a*U&TYY%e!Cfj1Jv^rrrEmO#yeKNABRW)`X{np}UZ|6j}=Tg%;DBWal
9JH->mFu*zFst{^1y_^6UwDhC<vV5f-Q!|r!l$RVmw@16&)?xhI9yx3Y1Ia%oVnU(H>n8LX&)DPQZ;b;u>9_i`umJK)uYb&23sCi
-<icd3GrS-;=(+;pFVt}b0L9kaV=Pfr!YU$h4<aJ58TBS<H=!Cyp_#B^NTust(J_9E8N<9{lj(3antZ_!cbfGh<#5lMfdBRI%&1K
RvUE1xvvdX#RiPy0AXfi-{AOTG=_$)2XFX>5AENYfX#YLCD@)W#C$1fo%#OW=N=Kd?=Rt#K0>P!T?67P*)H@v#O$qwXb4x^<?Z1U
Z!JhG45+)~qEe}QW;^$o?A*#nx!VBFN!~l#ML;y7gO}_;7bW>L*`fqed^SICCxqD5{S;#EH|2*s-+XS&S<*e?^@v_sE;xEPa$Vw>
Wy=_3^^2zEzF#V~seUqIHS)2n!wTAH4Oyc`urR23iVig&P*Ff-^3(83c3d1>*9K)y89EsmlTJ5zUmDJ|Wt$guyo1L}X*2|mjY@HW
!6%M-W^g7ihLsbv?v2BEK{Tny`4C^9z01>OuO@sfL2Mh9EN<Jnw=NauRKmA?<{sJ9vRhD$Blu|z`iMCB1QaEG&S0U^u(;Lpc90CP
TdeJ};y&>-RK^~y*9#^5LucKQvJ3ZoG_(aYuXN`VVgD?#^I0p*<Jsi=qWkfSEjVPtGOJhj@en$PTO4TdYu}4V?(9%FSj`lxX~pm$
0`&RoSw{+1tN%kt;Eyn&f1`gf682X{BLBrmKPeEzpRL~d>8!g8jXoTyc45}9WGNk?1+nNaN4AYj`2Z~j?^B^(1KC&IlZUB~EwH27
o=4*3jf(!h7M(b5Pp~}5zO}L6{NRTd6z<hvJUBfN(@@k#!`4?@>#77|!MIiT*-lg$K-@;G5|?R8Chml`i)z_v{E}z#$h<$=ZMmsl
*Pnaa4!id|9V^w5l9!P1Iw@QRn`D-W<=EFvyx+}XXQ=^hIggCi{VI&%ep)%Pcxa+``f26QtRfcWTIV^i2FxNxFOif_myPqPv!D1w
ep*}B+M&=obuW`>t*4Km$9csK9jZg^Q<S7@;_PSk1vai};Shv3iz)jllR{K!$fyMOGVF(~&rk8tZ*qO*5?*t>h?FCzSv*crU3hZX
QtL;nslt9nWn?@iizxWY30~klB)n`hwO$I}GrW1gukDL8Np=ZUx>esb=_B5)s1%ZezSS=0N;p4&738w^1UhV9Tdhs;m^nI2C+9pk
IL2zsNh=dToZ{U4*xvNIdKJA{frr$S0Xhff4(;3nUUGW=?rCH^YZsjIQb6Kr2BdyoIv<8K`7C*<UK`dI=HSCLq0^}DKnAER_S-G=
YGI>NFT6H%bv3#QOug7CL-xy9PIF#loS;g|(>2v}CNalu)OIhWaApoac5LN+@9eMsb90*vO3v-LAiQxze#4RN_1;+O@bB&+$tVW9
`d5ypon#|OIvue$a-^v0X5lsYdVRjKC#FtwWS1}_5}LL%snlc%njag=;wyzO=tTmF$RuG7oW#&5fW-=JNpEF*5g<BY--G8!bttgB
VUC{g(&!W(c5YjteMplAlijsx)&(M!LV)^?F1tmn5S=-|2qzNgZFq7Xh!84R8YvxL_@o0WRN4v4;iFTuxcN}ZgICX44_3#r<}qh0
$?MtPFO56D6zTu<`*uX@zmfI-VmNC5?l)YV%iE3X4!<)$=azrWO7))(@sD%sKV}8}B`|(JIhkj^n?a;7e-0W;yQ9}4ubGw$<8PwC
OEsoGqEf%hrfbJ!sb}jHoXTqPQqM8@I*<`4%VQuiG_fA#x3Z6zr>QZox9{ZKJ!h}h62&X7PR7!Ne<;UM&Hai|&961CVQjw;+Vg>V
-l%W;p4Hl7Wy~!k?Jko)?SSu3Pc?U<hN?Yv!24SDpCH9lnD%5k?Oa)312z0Yj4OvLHMO)$)UwKNiEhm3uNu2t$G1g$w~4`lBgzwb
gJl<stRymo)Lp1@5YY?C*{7BD0J_8*7&Tk2;bl|p<ve}HGqDY3oiTEdTu*+nnMZr@*ip|dK<767X&SP1TAy@^4J5s@IN5#G{K$Aj
l9t{`Do3_Rz7Hq0&B|f;QA^;{d|WNN4D_m@2CUTi;-sFE?^GDhW{r;SlUf(FrzLGu)WJLPk{UpR-BYyJKEt!cXmWMbXuobeN<RUG
{vJ^LuK~sW3@D2$W<{)0J{g^y&8@s7&ztLPj92L|saN$b)@q1beg@MQ(QCS)0TEK0FJnWID~H0Wv1NOcuJCw_XKl*abHtj<S5=s&
a!{^W&7A8s3n%%eaMF=Oizj3tH^~LD+chS_^W1U<lWv~?76~hb&x7G;>Md_!rEPI>-xPUI%y4#;)D0=XnFh_maN6}BY@-LiAG5b?
_6KDfRmq#lzPMpCzLrq~Fw4}TFto}G8L+1M(a3<H088l9_4(Fmd4Tq)FGG8FaJ<YUey-di4*pVrV=e90Y1O(U)cscImV_l&O<?PF
es*ny+mhMryzMkE&Rw{qSOJYuH~0JGK>5%|xi}Dl&$5!sRZGb3RqT+~sHbp&hYw;f<VKTeK9%RP!!KH)vF9npx{@a;>b(skDNHI$
6aB^$fCTyoZYwn-+4eXXZ8dA_L4f7Ld;1g0${&RUf~wK~Cj9YlDDmo_X?ArRw|7DJh8KtO%-L$;*BEy$M@9@9_`cR!%WHV;AQ1)I
$1*&?&RDT`TQADpDIF}pNj0FkdZ=!MyyMU@V<(`sc?9G35j;Mq{p*VKX!N<(kH<k`3$sM1sxVrtY!?zVcwd3fCrBPatDaZ1r8HA?
<t|niZhii$?t+!)FJw%13LWTn&c=O8pAZk%-4zZz*1CA;Xcjx>P|epPz&n*(bWnq_W_}jiJ5;9eM;&<9(^5HF;7Z5aG0cO;&Tskh
s@7{vH5@71BKf7BP6b7E$^&a)XHc6}UeX9@sOiay`tXi>^q<&0Im3{53kUNK&9ojPrF52i_X9z_zjkt1LJQ{mD>;RR8nmZn>t>c-
@=9!)qY|baXSd@ji<7YQL8mtJxjeNfwm*T<*fqA#<&yW!kpu5(-|j7-5{UZ%%JK72_9TN{I2!KOA675S*eout7tgR#+m{KD?0ik7
pY9+*7AnoB925lER{Hp6dgE&CAU0)OEPIRmwqA`2N)LC0x7_{IU~B&a3;3^Pp+5-wr>IAK2^;^5_A1PjP<%dS?d#LiZQOA;L*-bw
zyRo%H8(Eyfn<x_s^tF6UX`Dr|MS187b57-$M0$6_l)ps@M`CyHjW&5QtTrZ9b@3Um>eh1O2lAqXy4;oxx0s_Qm?a*mc^srMYrgc
CQDTBqF0QhR;;MK(TX$pVps>Q!N!>80UW1FU4A1^gB=nF(ch4V<*W;==W)G}j$Ht|K3kI(he7qGoitW9ZkA5)Vl=D5?FYUd$su%$
=nwQN!MEdNrL!d}aD@4SKi*z`HOiVl6GVO{Nc~1qf084H{xjSCs&t;i>-H5>Ev(%_?ZO-s20y3%_V=~<Rrf)E&PDNGrP5z(Gse>Q
lu3GnWBnqRe0Y3V&07z+v+DAQyYC<Opzx}VM!4wn{;>3{X87FLJuPN)!%bzJ#IN4S%tTB$^fFJJ!6e0BWn|seZStUuPkxnFTYTU6
xu^g2b5HnhKY73U*Fq!ly+iyL)nkC^@9IxFXWLX^j$<FFTy|jroYS@mHiDl07$0hv@<-nv`uW)JwuW%uau%cIZG?{X;8K1!iuYRg
etXYFdol&km3&4j*c!^g&S+&d;fSJ!!v)<X<wmhpAg|80J72!0ufq%*i~W{6t`B4LCI$JS)LY;IussLMWd<Z>FD;=MOJs++Aam|2
`3`&X5p@#!#e!~|uNI>=pHQ*N7r8l3hd{&6m?AtOM>w)yo*v&3{nGmEViAfVS8meiY?Tu?%+^4yH#-~CEy^~x=a#nYR*g5eU4nbv
@H$b_){7aJ#_t)bg>4+9o-DOnLsnu3=yD`v1(htSR@M$1<f_ZD?OT!K*17v!UOtD(DRLaGdc}L)uWhh~xiIAd|NiCLt&_GYb!X&D
as{Z!?FLq9yV`n&_^sxirkDJ$nr`*))kFNRoL>LCby|Mvh57Ja5BNz#;D9+M6g|+3=a<GV+aVkp_m-o5+t)wc4yHA_fjyObqwTwT
tE&0nJEx9R9ou1Mo;az(hQq`o-Y+WZ^y?X8fK>pA-t<ORvtEOVt}*7WW^w(QwB$NKO!8S`6_S-apHvIi7uj`@LYX*kZLyETb)4%<
sAzXunDQ`)yBpR=RU&V-=^6y4%O$-lhg{=?>JuTO%OS?>5uwtq08Q83JB%v7q{@PkD3Ow`uU$m#GB;zS`l>YB)?Za%8FduyNrY5|
H72`@NcpH;R>tiCGal|cI;2MW9eZBPt}ctl2kbxBXL<><+nx#w!k18e_W3Ms$E8MlVRo=Cjy#w2q-(tvFaDx-96?XPQ}Muk59!(a
&%Lr^ZuAJ6%<me+jL7G_+DAv(MEk0gO{s}J?}%2}2Oq%XhWq+tbL%=?we;N6?Zs9es)p~JMzv^~CYrq0E?@NoXloUA(M|n=gF&GS
9iGu{*g0a!0i~pD2xv&s>Ww~^ZfMS)w+@ws6$iPk)>L;6iJ#3!F66k!yya_@9dp-j2G*Ao*2j}|3;N2L#GLk;KFrbkP?ttKWO#Uy
eg6}`+bb>u6z{w|Ozdwm+Qm(Fcg<6vH&Qb>Ud}}xI&TUZBqqInc&&8k(c?A=OCGjY^F{yO+zxXfUTJseJ~CcXHj9wWMjA_nUMD{)
fd*fg>up^VMSMRRd{?JTx`y%^mtCVftP1vFS+#$_js6|n^uGy~KRQWYa0f#5UK;41$5$aJtXa=N@p)&V<D28x7Y=9&tgxeo^MUuI
4XSYyc3#e^`hIEX4nHd|>G!I7P$xCf+zv1C?O?Y`y70n!LAg4uzjW@gz<p9p8I(LwGEH%lkK0JC?TJmTuK|Cw*{V0aPd&P-8H$Jh
5?k2c@16L!vi_g<Uaj`~jqnl?OHnKq<3^)*nDjtAJ-Z&6Z>vP-wmc81Po<EDg`0qi&X+s-lsL&X;qBIfBGFZ=E@sWm2h|uElZtAa
>jw%oQL!yQMgwB8H6tm-rgZs`^POd0kgDVxMGXGZCn=;&Pt_qOpBU`WoDDSvD&*>XJ-t%IvD()gM%3G9(fVZXVIQlMz}jcu9_a?n
G)pv<%u@EazM^aUQ5lOh56%xa`5w+tK=(jwzSmDF%dd8NNS{xpt>VS2ms5(n=)^@G$}d>DUv5Ee`Pp$4=6Q*HJd8VOF_>qj=kyF?
AbxGihEbW>ahU*7#Py%{7;_$V)a$i?YiYD9*tD|gWa&Plzxv&~(p>~cpXu^xJ=X?|6luNO=n)HrV?ymDE#hPrw;`3fn5p)ib&^>2
y|$G{pHuL*)FQ!erXvE%Hl6<db_OS2AUDr#<K8(l{BSR}m>L!@@s8ZCl;VYe==zqMFXGauzkb$R-*mcQtp@eH*TYyj&o@m3b5_jV
h?`X!>x>H#HmIf#VxmyO4?gh!0Uz|gh&$=F2bbGjr?YTZrrE-4arK6UPCT(y^$;KU9oZCH0yYUgrBa>p_g0-9fa+>5<mQeqZ3YcO
EZqjtdOV(Nx=NQDAi=`>sOtkF?y+TH&pkEhENkaeX{ue@;dF!1pL288Oq|hR+`Y-_v%g%7lpBdIXKEE*O_UQ+qTc)b%%f~R;Gst^
U2~{Y9GdM4UK6SMaxGO{d$2zapSLYaPOT+ZX3DF(jdop1!oxyv!^P*O6ro?;oXQKE<0pq{sR9Z~hYu?PySOAs+p5MyP46TsD7p=<
hd0K#AfeB}Mm#&6i=~S&gDxTLz7|2G*kkWozcsU6&$}<z%l1C-uJLO7R?nx*`D`CXZFz!`q_SUaDyJbE_pfeV^`#hnKuW*h%s=<#
zN@2?(_v<lw;ZMnCvL&&a;uSUWKpv|c!0z{Pp3fZ!qzMyIV`97On5aOI__;?1bR};$b9nN>T5hMYr8M7N?{RY4gZE)j5iY|Dly%a
1PlmT>Ev{&ZPwj_IQ{N)eD8s6xGK!Nk8K7;ByhOa;GTzpTpXvH*7;#Y@;vVypDlP>Akxfk7mA1Cpx(#R>F7P*kQVstvB}zYCMBS{
@n;upS!Ui_Opna#u2MOV=VLe<uyuFx;``Ao!@*nX$xu8f0rRoh-Sl?tA2bqwN8?{ButfE*Y?VD#UwZX=*9X=<DQYu24$tS|8B`NM
zzdMH3D|uapn^sgA3bfHy}B<vMN0W=Fo)*bJ5b6;-P?rTZ>;nycWw#EZrYogbL~@`{(kv>gll_CU{#@zr^9lcZu5-gmecSYoO0Lg
+!~7}h7zY?Mi%DQv@{sRXqCNBlq=sY=*w!pZ5Qi6SFI5@H@p{~AH2SP+)l3v+qA01DcLS!gS~QpZQtQND<I*$W`dS8>rFeI>n91)
cxAO$g;f52E2e0m^gh-xm@N53rvP2$Rz|ij-)b^D5ZA5E)+(~o=HUJCVZ8te3R1<FI=5;sz>&~YIh-$ZZ}oGLww@w`%9xYW_`^*u
zfv3d-*$cJ|C$~K@!fHDPL~>zw}-v0PKFk(HySLKoKEApcUy3~LnaKwQEoaGQ|+6@^>|mQoqeTzQx>!k9^GX{5ZdM$v15EVN6k)2
ul2UdeF+Pgb3z<Y+SkQZRov`eInTdzy;^w9OgxlbGk2U@1ju7*p+@7bgPAo+Y+DrB#k|h(l4fDC{xw_!Ji1};$=8eDK%!wg$8AxO
=lgme&<AV05^fScfdp}3jH3g0y(+h3I!oUx^TEHHE0)~3Fi#sgwVjBKR@^COmy%Sk&pJl`I4EEaJ6|!lv6yo!sc&f>%Fi$3dJp0c
5zk^?rnhOJKb8n_O8Muv6OemZh6{RS0XLry1{}?W<hD{bXg=9fV+q>joXK}C8u7S|x5T-Tybs}EU3aE(CBx?Zq4;{f^n*CNFkQ~t
zcSWTEu_-f8H9VI$2VnDn?GjzOVYZ;7i^dL3kh(RCn|Ig_0Qs3+a%mHE+jTQJZkE-!&bC;9F@$rTGFNNE`Yb#PxPt(f&6QKQ|+<P
R}pf8J?9uT5ZN!;+4lvp(Z$`4vl20(mD6sX*Wi@_I8gGcCv(OMIOV3^vgY2y3n>@~M|6y?!?F}Ygk;b5<}nXN!Fm#%tqTfoxwoe3
>dkt7lU=wrJoLF%no!n4S}8ZuM*(FQO0qE*P91PV8z*W#A&1FbFUJHE9&s1m39w5KN>l|6-xu0Vjz!Z|yX%Z`u=Z3Ler(Vk6q-k~
IM9~+o0%2|mub<PHwQ+^yk^r;Ww%wFY<Rww1!#0EBlMZ=7l-o}0~bRd<65PZ8O4X?<-owJKw1E}#r0Ng?%F;~pgqwcj`!!$K1;sR
xi)v;EK;Crk9iZb4i=JLFz$2&wUNjpbY5KpmaUsoH$&}hWv8?jf=H^x)e(60r54jTbaAkIdq|2R=%Up7G(c)!z7S?@nUb^e*d|V^
sLLHkK*1UpO!IB-wpst3#1yR|*Bs441u0*ZywKkyd1te@+{VU4#-F;Z^=sz{zS)PMndpZRNpvDBdlbiqGusJ6rsN=<HlzcKY<K#g
EuO!^_<CS|+HUcVA)^4fzvgVu8>IPg5|3}ypfX(CS5to2Y!|v>@4%KAU|d1W61=mU<&soW*G@fLLYq<Xh<jE~R?73qg1b87@HpG7
^WyBooZ~wB?3C<sCG9(`Z4LL^Qx0i$fkP?i<+%0nQ)vi5b;f~u$d#n~D?yHZzIHonJo~hMKurJtP}r|N!THbyPgk~8Rr`lyrFz64
`)=UIlB+Jy#P*1(WEdYS%{bj20R()88df`XbYN8${pB7gk?F@M##H6%IYJ_0*=3$vP4_9F{Wm+Ex4h8`dGV-sel|4k0>5h%UxC)Q
({?-v4$+WUvOTyLKD>`BVXa2x%Cax7H|K)W<tQ4nkAC>PD?{Z1NYGOl>~*g|qg|X@dJ@G9IiO)CcVBIMJdM^ja{}KF;p5hJ>0_nz
_}bR(Wa9K$s9Bsmdv4ZV<gV7f^nlms`3L~*$`o5QqSR0pcRhJi=5*1*N8?eqANY?<7klMTfv*z=JfJVdNZ44P#l31ZlTM?$l~AXJ
;yCRo)Vfye($p%2hVj;P!gb>|s87M=5<C3Fp!R=c|6{8@Yp;(g&EoT@@yy2il3s6;!q|I{ZHn9AZOgwsj_a-*8GeWEY12F!kcdB(
)b}ofwVr%wf$Vj6!^wEii#r+8(EFp-=ti74YEUP;Z(r(M)yMJqLV`9|gIx`$_kM1u#q1a@ost(X_B{-%WUJNDZ3A)-ah}qx-oLI+
*X0Fx-Io?~@QTw@{c}6)-O73THq%dV{M4_9;PBN8)3H?QRBT+btw(I(^qp@3$Ox`n2zXm9%(m|Hp7!sM_A>U|DC4id{jRPxHHlm?
2=PT+;o<oQn)|i!!`XbUr<NEtdtEV}QPW2C95XqA7r4!iGA5K&R|Bh6Y>r1-qQD0RRgxO9BxTPC>gi<_0oY{+JpA`-yi9y15^SU=
(8a>=rC!8D;@HOGRy3bd#b}%da7;SrsCip?@LV2Ih?rtWYrPBC@mH;5VmE3`#=Xj?LPF~SzF7J1LgSjhO2b<rlu)%3_Sdcb<A}@B
D3zctBy7ba1D1+hDdEaVXH?qsMKxO_VAs_#e$ad(FD@RJF!Jsz&0VJhrxAJS^sOZtda~2)kEhmIWM;@Po~*wlKet*4LJ04{i+HN=
wB()-w{7JytW1+V(%eA?wi%F6qdHkdQ}LRa?n1*!ryG75nJV7XyTj*;(M*~>hKf_mEOvItP<R%8nivVNM5DQAg3gj^_Sq542<mMy
_UQ8HQMg=(fx!UDRRo9LdNiX$L}+KnBSs+GPt)&uJ*=n+WeZiOMy!~Ro5VEr)nj+@JUjzFY-#q^8nRY|NXV(Hntw7bAEY+M6ZeXl
A79W*hi7%@oeMf(-T8r}MD+Br+byC2SVgn<`e)<R|A&q9w+tNcxuBi;UMjAk7d`@-*Lr%}xYVF}&Re|~i6^9XM77cyH>hhN-=mm3
%NCb@(yYhu8~x%Tnc8;V0LN8h*xZ(q1$-?}eD6GL77M*yTD|)YO1dq6L=;|tc&_h1JPB0wDyYk{D9_GW{~#6;Kx|NZ?3O+TR~%8g
^g)kdJfp|EtvOWi$Lw5Qx06G+)``}kuF$QdTz!o@9Dh4i75l)eO$0AKTe?+tFn-jjop3VSee?ZLu26T_x-uX?we<;Y+*8<<nWhN=
Cil&s$<283c1gV9#noc~nxct;;0$xZjy9A~zONtSYBZ`IG5QOXBLphf2F*o-&xyPWAdT!M){Ig>hl}+4z4}@U0M60-sX95G#NKU#
rcETiLJNrZgI8@W%h*+^cgOw1OML7nL#VQ!dwMoLhs}vbz4T(WzPGbwZ_9T=wCpwU*EuJl3AWdju%`2DKOgU*^7bCxd*yX@HogLN
63-KF9hF4-@chzwgIKV_S$NdgWmu%E(dL~zu%mWI2L{@Mc4cGRM{26vZgjd$*d4F6=v?qMo9kR2(CX{^%Mej-X;U9@mAQ-#!g+h`
w=F$od!vJyE2yd*o$+vAx$i@spP%D__BAE9W?7YvsESNcrHyp6$79H+zBn%(oEKHtO#9X~MOS?4<#BVy43Fv16JNAhK9Xv^Qlr0?
v^_<_{j~GC)atdR-O}WbnJ!mRJk^vSoG$v2ma4ls{MM_cC!fZZAB6w!KWh2ZpUD~jS9bybv%A3W-<CJoO^MkZFQaSd@--<4h`JlF
87<KCQN2@rr^g30KXQNtam_RdLcj~o(4rGBUZl*2)SWS|-W$&^hM5d%sctk*wbt#<oe@~xTGHlhOc>vYvUgVUeH5F>2Dsr1l@-2a
3Ds&m^G%K1Wp;+U^%fT;Qmy0xzTM=%E_s6u%2Q)wBuLmStcWw-0*jYsm(t;zo}a7sfLD=j`ZHtZuQNvfI^*99D%hU|w}k>YHxz@s
&BHslhBR;)HD8Oa=x}zEI)I5IET4<>t7|6ymMHSgm%0u!a#f4F%He+7RzaE|jRU<|d_^WO15mCy$e!zkHDVayLhSQNuO|n7&(_51
L$RTSGYOglzgb@m%_@wT_BLC@ov(JU?5m>|JSW@|qzThNo^mFll+`Ww>gP2;n@t>#dmkEBaj_mC9HGkBij-?59PajB8a-vu4{l+X
;tack@LqaHsJSMV&Iv6KuV%$x<8tsMgL(fg_?#%2(~V!T$=O(r?8xj+3631vC8HHI%a{fhi8ZWOIKP^IK5sIr{w!$Yzjg-k+P^x3
|9W7&ZEzqp%VO3X>=}Fds&!YZ!jR9;-jmi>R8W?qIr@=xPW-T^HPrm34MMBo&)K#BkMg%~JbaxizuL1J>$y9fX;(=M(2f@goY(3u
FOG_XwOL7CIikzxbKJ@%dU^*xyD`)2do6AT^}h^vIB~(GY_8vKIWQ|njRu+SimE(|iQB8{*R0Pt;_z`ew)n%&;zV1Yt%ijw|C~=#
TL|LQOlng}BHM6#e)BCP#WQz;6(~L#W~(`rr4^MUwTAN;eR>^nueptrm>!EcbQKe5X4D63tmVMv>vZC6sK&}}K-v^p6L*k5oU?e~
&X$C7D>JlJz)<HNoLARZ=dfY#2LnVd^1Tv{ZA5}en8E@_X`JE=YPieGTbPd~?S@2C@O*;MhTr$8!DR)p4ZGCjU2A4yF##;hJ>VU?
!vwCb8=bI28l;xBuu@M@C$A6N>Rv`t?eXi`p5}iOQuLo8{i7dyjH>2BWe;Lm8&;wZ=S;`@7HC*^dtA1F75g&~`+tCq-CImZCe;b*
x#M5`J4@2K6)pg!d1nfE6B)<(cYfdHRNt}6A>-V-Rqh))*pbxY#s@I5nWofjzG_D7C)<bJ!*Zm5dQE1$JNIh$B*wjA7rIPo=z@5g
&uYB28)w|w3{h)<$j#llXS<ixiAX`3+^WF>%3rH6?StdOCNL&^$zMPtqgHWA=0Lzt5bw@P{>H)R@kmN-@WUyNoiwBF{gw8jb)@eQ
49Fh%t7__x=WM<lg-ZvrO01DToI3Z6uWIEWl`T#ow_5SKt;s=eLV`Fo?wTEOI7^(0`BmEEQCYv&79(&u*Ha4EKxes}!4~>JP>SzN
=8@HJwZVKt;uH=Nv%F-fg<BavzO335(oFc>9<}yoJl$pAoPIrCd+!&S)vj8WuehZFuTPsIJ&!JFWivpg7jB1J?{XQpu@N3=V82;n
r<-@}{>weIejW&+fBW|m1o~G2G<vlrBVxM$)LTB$n<~y}@>os)9jHCsP9s8DQOi$rd%Aj=TKUjsL8;$wX7WIfa*r-1<Jp0~byzZg
UHjw`W6q4~LY*V~s)jm6XHgj8-FX-;*O{E9u!xN^2E!XdT;QY0{d2JA{uSp6MO4&0%r{+(Xx;1W+M8k=sJ?@W{jWvekLRbXuz0fj
Xwc^CQQSB7t4+U|FNNEqNo#?aE8OAKYEYW1yXB6UoAN_XfYNDE{t}QvL`Tl-Y>SmGt~v`69t%hORS_jRu5uYs!&rXev`)QNwE{bS
zPZopd~=%cm0a%_X^%hecH89zzj=UAJ~xB$_`1Jh^R)l&K!tFp679Joicgs?57ztLcq!jNMVz2>W0$n`_{uf>)n>dnkJ_E61*;54
*!yC8$Fc)EA!%P%%DLK@!R4a!(DVbaX;<YUldj0)u_vvQYgxxPb@2;Fc`X<FzFj5vc>D0{Sv>CNIsc!?{t@0E89-9MUca{&{BVl&
6o$H`S!ug(2@s^5Z&DYpl#<6?1I+tIIL|Z^tDL|F--=H2^5z&alXv}|0B%cpQ4auHpLgebZBvJOz0VaL4TV+@ywX6nsxU-(I!VYr
0#Bcf9JKc-42DPYamG>S8rO4ZgqQ~sd<bX9+YS>jT-2eG%ho=~*<Ei>qG69&Q|TPzaV^_g(A0fjZVe90vlC4Uo#mE^i-07a*0HgG
le0a1E(Zpy*v#p88uXSJr7N%c#A(#sGvQD3;{1fvdpcVnoAXnl4Hou|<1?s=*kX;H$g@i%!OTVQZfk2bIy#|7!LXOeU%jSjonvn~
Xq%Jvb@i3I;oeSw&qW=?WFuWTVt2ncFD;}NqNUTLxoKUm62ItIGI?4!ex@&Gd1&>wiz>=Apqe^V#akF-Ov89iXQqS>ueM}~lM~&1
iTHTiD;<k+dAz?C>JaxBRr#!sSFCmY)#M2tfG4o&f9~?UGu*AovtV>*<+Q~Xp~57cPYV@fd>55^VG@k0!7MFo+3J^M%Ah;Lds&vw
7me++(qFI;;}F>X!jj~XN$WkO(Wm1rw;t$+m$!|^lzGsY(h4n)4<>)HRCRr)gUfg_6U}p%n-N^&vOt}8s7Q)DeLofpSG8J4dVW!-
1X-IL4_x#<_IwtTm2QTrRn4rl0?JMc8uFrQ)O3Qz(?hHX#^7;Ix^J`9j$~QAL+Y(&)AND0It_hPUIU((Zr-;cd?5PesK^AJ6CMZp
HMD^8x|tsaxm5e4obWQCv`9=(lqF;9&EzwXbB=FGtD1oy`*co@=Gxjsj*C*-aSs^m<@EaQC?+r%heT_5Z^)Z*t9!PJksR!}T}zxU
9^hl$rsk@4CeEsJ(w9bSzWy{jf`s{mpWJ%IP3=4uZNgry%H_NW#3!@0;T7V%<%c;y0vg-+T*~W9xGr=un36_(!MsSzrHF9wdC*i4
2_cwbwO9Idoh|ZS5A|b1mIv3E1KYe&TP0JFpjO6$hEA{R=*39hZh9FQ`yPa%i}~E$QM|_ISO;subKv1_9tVA?R?ZN)eoQ6^`^cIN
VXk%I3;=@VqunVi7tY!l_IDd%L$Gjm?_%4z4$S-5wXn+F+bjAeTpgLIujqFBCjP~YeSz~&lJGWJZRUYQ9u0KEBG=I%C7YM}Fkgxc
MwXs}<PFRdUZpfYLeT371r>PG>0GH#>2v8Gc+N7Wm@TM0Oa<Ke)ZVR)%}0WwgL5P<ylUL@ebz|!z<sG-WF`s(aXTMfNQ>VdgNyt$
CIa!mz{9HdMC6-S1nGXnu<K1lrr+(7{;t#ucfD}Tbf%fQQE7N4^4@LMaDV8p{bTX#zfr#)&O*??6evmTUj@parq-%SswX+_b8#Ep
fcw@MzE6t8nT>jpcPET>c-ZpQC-le=_A1N!@vb;Rt3w5`eCwoKygsx>&*f9}sMI=_$$2W|kr26tRmp>UsAjXyh`(9mH$OVBgoPoN
ujnozmzl6=w}_M5Ji;eBrRYPiF&|F{g-4^Qbu+8`qzYupj68mKrIXL`%xuV}&<vL4Dqi@o@S{|H`eSBAk5RMc6`CNr{TxhhDPoUX
=0^3NnIC|~QQ0@ml^_A#=<UoO(YQv==yx-1_x+BWyJ*VajAJRcSEEG#0N3KSlsRO(99)3_$E|HqZ~L8NP<U<pLI1WDaCGY?irVZ?
(q*B0BCQd$WUWO{s8_(ot!4tBSANbC63j2XZ%$43g#Pu8;&$I9KC9^Mo5Ki$rOt6JQH2=Q^#XZ~N7H?!Q|8U*edO+5d841+&AV@s
r?xk&@Tic7y_9(MySP#g8!=^#WUZeXx;KfV@ZFw<Men}p7bcJ5@iB1QtA+5r_+$3b{rKQHMHGHV%}ggyQ^}L^;C|%I?BPsXhufv%
XPqe=XfcN4U>9lBlXdsZ7bMcmGs&v1{4+cfwX3bjQCUc?@|F>+8bEoYZF8kqLvR#KyX7EI$Iq|QEID64{uOpWHGh@jb>~-|iT{zw
#6N!wjsFFMzxVk5z+g&xZH)PFjiz1#%FXi#rGe#%Aq$QxSPeey1ML=YfR^r#+1#cKH|d_%-Ah~TEM3w%ZGaoC57N$i@`M@I4wY%F
^`?EXrU&2sez;~md^PDNuQ{uX3PF+eF+QtN<3n%4_vgFp-I9-$JYSWs8-Nej)z%$rmbTzzgn7nP8^(`Q&~FULt<kpZIreCDj1Jqg
X6nPmV}3<cYioB)rU-q3iCcX0!}YH2CWTiyp0^Ha=Z&Wr7(1nswkfdnCgm<-Wk_@!4{K8d(&&5H`ZQnFq|59G){9-kran^`i380k
=QIRYfFXL#x8obTT?p{9osZCa5nx&do8QuoAC00F*zIFU+t^-~5iX@o`52QNykQ2n!I7Mn(}{2h_2ptvXE3mtHM=u;<>pI12W4oL
ruofh9wZA5c4TAGokOJ|vXPLmHWYX|SsCT*!Wh|bUmq-XPf0$O>#K~++2>>_9~vjw6%~<gN=7*jDK>dOne(VCWXJ5;qcKTcI->xs
8|XJw1UEsMcjj5c^8IK&SIg|Qk25U5)M8cEI#BehFDU$=rTW`1u>7qHPyO5Ppz?yqkyEwr#~M>H#hJcDn@5|L2JZ9Va&LdmSW2xF
&vr;?x373m2iuh(dD?&g<S%ObTAl`Ewwfv3@nHe6)_0dkJbGZ_%7mQjL-jK*3}(aNWSaDV+~HeoqnFj1aEeELv+MDm=6VGTTdpP-
KB$k!7Vj}1<@7+bEjEFQyQc*nloOcN!!>Ph`!5ygZ4Jr~FCj#)Oh)3`gd^4rzfC4Xr3RXXKL7rzJOykM@?ostDLM6}(PV!w*DL6z
MIf;uv;|GV3nFv%Rhu+VH4drWss?xuk^1Y^S)aU*6K?tE(e?`KnF!rFSufl37&f@!LN#fh`Sjj-N6TuZeN~P5T>k32#Wm$%m55nv
bllCKYJ&$JlGmpXO(5J-_|-;wOzdBF;oZ)*2)di%^5oQlZ}YvpHS0F1QfzNsJBW^4pBq@tq(-$hLHC0PdN|D7HL_|O(6PRoiO*=h
ZQw)b{M}7M{k9hAt6KErLcXJ{quGK}tB^;Uz3CKK&A;JuEoRTTILqhm{#{nck$BKHLztJx9mkAuZD`-sD1E(G=HcZGlFsI{uQ!cz
nB{|D;~x4IX3%v{<_vn_E_T=%2)#I`_0n>=$w1a`&OLCG%i*PepGukx<L=;4F73L_(VXSGmDNE+9O7CM(%VBee5n&Sr@SK6`|Dt_
=_Ar6J;v{)sq(CQI~zp(2f3Xe<dVPr8^@8=e{o#0RKfV`ORMVO1e{OtRvyf+I%s`H1-s0|p^I6a%d0MWugO_7dfOXQm~IwAt56wU
DKEe@poU-Ti`W>>o@M<DL0SSj$Fy^FtlefE*x3G9qpzKo8{cKENmI3?Qoqeb+855}H=!p(VQN5H%9C}gecIrzF|KlGpY`5D@^CfV
iXIMX>i#&^N&w$mM(Q{W{U*}G;_dr<P=SZ{-2#(Rc?(k~$rYO5X5P01lnChgmSPUv6Yj5D?Z@MdZN+)y7P{CT8V(YNg_TqBWyZ4!
y$Hx%lRUR>_+r{NdABpumf|YKuJyAN6AV1^w4(wiWPNO7Lx~V7jTx$JvPG~uv^I$UlESPI-ulb_fmy9Eh{n@TEG`B;h2m!;+G3u?
ryd6K(PVa)%Au$}ZkJ7YvF<-<3zatWQ($_xn;zyyH@uJrJWybIuN-!Lc%P3k00c=C0fB@b3A)?I`#ay59^=>zpklnZ*?0fyRQX5t
=n^$G%c2!iLRq%^tE$xfky^EX{($puSq}eemODzpnq<zO4u>9H)fbEAK>4ctadvKxgiL3#6+p<`=_TI;TG8g}pf|ZJ!7H^?P-^h*
G+C%}2lHxop<k=NYLw#7rODrj|C(R1zhBw8<*zo;zE`XDc+@_g!PE7=2~%>zO`Qa0@!cBT;yhVFrq8{nTN@1PN2ERNt$BuRBy=c!
)kp7B=2}13mHtTVf2hm9arK`Kq%Y`=j@+x$&q7EGgQrv7^{vS<tlL;xaW7hnG_t!i-U<Ea#NOnZUa4&MZRUtu?aR);X^i!(j9UH`
8R?qXv>E`JHEmzI#)D;N<!fy<X!?iJIR9J{c=v2D$JJ;8+VjAboA-Oe8J|`cxv1K_JGa!`{ODoK0P)AgtVMmG%O-?d?-{&W%4_i4
dcOqtb2^Kvc085Ui;~}kMVat2mFNg?vU)-%W`a${CEv-FVCn1|D{MH+IiR1kg&R{5PbFhjg-5UlhfKdj=-qTDX8#|1@7AoWmP8Bw
7D6OMg9`3wc;hChD01`Krx6rEP!UwTq5k%EuW#?FZ&y{HKK;-U{czsa%L17*bL1E~GjnEgcOGqERIiyBc6kJ>9t1Ce=pZW%7{!C@
;#yp{?Ne5(=Gwaua?oYGo?p)`FU3YT$kAr5h3+5oMmpW41y`3^b|Hh!_I(jyM~uzG#;8=;_oL@NEXv+UH~I*6-lL~TyY7g+W8|bw
U8j&+6qa}JvgjR#65Z{6R~k}hS4-Ot{Sgg-dZE;Vkm$M`AW%MOU&l#fe@557au1*<?3$gGYcs)qy&)r*yN~LA^Fj^z%hmAxbJk^7
+S8$$a(z!92lA`2=K1t8k-ef~L}$=$#*whwozuhdHAI)16c^VO6CMNgjxcYpHZS6Czst-1#+;97rp1hkK2&GSb;HK;<sw~agXOYu
+>$ofA9}Vb$H&SMR%hpAS})TW-feHnK<}8{ih7}tYO9$M9P2M-?hw1{kC}G=ob~W$&)46unfe?5Bzg@w;3%*rKPK(ULL`FIX!T%5
C?hnvb00s9(@eik$U*Z_sEA+rYN-9mjk>-!xOAXCG0L4$@Am8LsrPddQ~Sq%lHNZWNq%!mQyNCtSgq0w-1Ucr`KGns;b;ErLlyuK
v%2>4xc=XJ5Rt!?ntbtv{%7Z!uf^H*`AkDsG=VwCLm_rH!?X$Og!?3i-@kgk)&_TU1RXnf9qbSKC1zePuc<>UuBAn&<R*9;t|_g;
z57cCe@Oe+O1XIl?mgVRMd2_}%Sl(Ti@-Ej&>J*F$myhGVI*CttS-ki;p}1xsQ0&5YrW!8Xf4E4AZr~sN#+s2>B}LwRJICPKnXE+
r_`69K+y*6mauvbIrW}YU4*l<%Z@$%0gbk8Bu~4q%kfP)r78WypG0)r!(Ybuvo6Y?L6^q=pSHGnM=#~Y5ffZupE!#;-Rs?IPgF!I
91GlOx9%jiJnm`R!fJk46^}grG@BP;yxa@rWdnV^55;ktB34dKdb8fJyufbsq;e&YtJ2x|LjYv_+UABW`}wJ2+3WI>r87vKFZc!8
N<si6ta8q|V!N<=+DFbBqQhmkyp4ycQg~KkUa0X(LG%Z;q(g&~bZcymj1$|GCeZElHGJI<dAG*yKJIw&<-F649#6VP@S2XDJ$D{7
9yedYDi6k9OjUW=7`}J)TNN5eecG#x+J(<YT&biv9iWETt~zn=GOg;VAL?dn9de(3M}G>>K6emL?I6cVN2ZN@<utw!h<R_?&C5GV
vVFqKkL{D2(i`{%J`d{JKphyi$6y9_5CnV@mz#o>_9dU#GvGe=6=l)x+)8o3rEG-$47FJH(Q3`8Xpl~%v9UYtI(uS&Cx|i&6<}hS
2BGCQgw?{Rv_8W%VmDfqX=n9S8YR-d%oCUzmgOci;8*QIVgmtVyDK(YOM=-QtIfO^J$`Ir@Mk<k|1B6||L*J#epnL>cjh~iaj)EL
Lv57WdY38grChm|hB|pTY^m#~k99ss&k!%^<mUy$KVHC~|EQ9`i<F<2(Dc8`zR)Uor@almss%o5lbCYoY`PekN;@}nDQ!q)sp)(5
U2)>GM-Qh&rx?4gdu;Q3<Dm%cX&t-U;Q2~{apG3`(0jQ&Zm(SFD9twlbK5VEt0G&$bCBOCpE|fMQE~clP84I|HY}%RsavuR0bDqu
b%IrHon@zTm<`jlxS$FA6pfu-w*j&j4NqUMuc)2T{;S1ZPc!1!qQD8cC1zC8$p$;MnmSJnG6ozysIb<w*L;nn3A$`uckXR<j)(Ks
`!U79^NTm5fJ~-qm8NT*j^93l(q>}hU~TkdpE&3T+k^Ub=!00?(4%^lhP-q+mvA)ak3(OOs$k>GBY9ri=1sKBm?fe$<F<q86%gBZ
j|Fz5r}4!>p}$SbHgj5s{H56@!%&&*U%YpuZ<4jBOsze(cjP|(7`<l0M9_Cq`!lr$qx#vO=Dkzn8cx=e&Z3HqLGywfz}<OB6USR3
fD))cceHHEbzl$2d?B=7n@TLcE<Q%peXZ<k<Kb608f@3C;*joFE+~f049bY8$iS0#DE7;@#$h^t=!k$RrQzd?DC_gBe)BKroG70i
VLqRH17W_hAco#`Hs9?@7`!x>_dVg+=?-i=K27)NdJNB~RGDv-?b3q^*F{<)Uo4=2ox#T5h469tK!aN<nuS)qBXTG^LMvwSW1H#^
AXfkJZ+1!jE9e{nODetI0rQ*%?Fg_0hiEv$a_?xn`)U_f)T=+pz)_3;EJA+VFHe!D#|q9-?+T4MRl}D0yM$4NZe{yb8Bn@{JTbqw
UI&%~v~m_6l_J8f*~i^!Gv2g_Y)7LBsInY1pPq!^v@1Fh79(d#y2zFych5_DK#QvVfTZ=fg|4;Q)>psc!(7MX3pE#B<TvJYy2|ow
48XynXI1QJ0<%qn>XcTUF12x)q3fE&v^;9U9$QXZQ?g~MN+FJFSNk3ZAadb5=U3y4KlxHw?eEZe&ldX3rm!=`!O9Lpu>r`<W3jf+
=)=iXdpFCoXM+&NMF!PJ)=Hr9TIH>-iNTAz-G-5))Zc^iKox6yXVNTNw|NoxRK@ebyIFu@XphQuhQe7NWNv+WSf+tq40YNRGR?G<
DL@fdN*DHIuxQti8_*sx0yA38cIhUVDAs8DYa2&@#<hP>f>7AslOUz&?BT4adPqAcK)ZA0z1Zof3D_b%Wi6Q@^Q)dbk1O+X(~({E
E0$EfqoSu~uWRmH&7q#3PJ$nf5Ri9^HK4CSEva6%_elQfEhm>n)?c*>@o6-i9iWG{^18~V(p5&?mQ%*-(0js7htr<b>X}ay&YVVr
o8Gg@=5nT3ZbPnn1Q=J7@-5=_)TQbVI39OPTA$eSN^aoZqg-RxM|P)b7lKl@;9%INHX%OoCb14Tlg;O~vs1H;tSD?+$PRaZr;C<>
g|jAKE=&%W6v$cL_u8p|zd^DoB)vEV*TP{f0XSN#BOH}Fvs14-M~Hehgj&;Cg3rRP=szpf5}u8!#JZc7!G%m+qieo9Ua@xYzWArX
gxBLn<uQ8h;V1*&lzPhAH5u$I57|PkPYABH?N7VM*w=?ti!6`iI?}8zyc@&Vtfohg?b()|>~>o*F7NAH-I?XxWbzy%lRhOhZ(Yi-
fN*!){5X_$K0p<o91|2!9<+mU^j+p|R66H1#<f-+MfFZXqKifCP=;1OfjCy6<UM@MYL7D;?85a^trtC+Q7+cNqHrxZ_@9weD6?Y$
e6kvSDOANpPVCc2z>hp#oGl5bviH(@^`JbmbA3yDpa!gzmUie$A?ebA&#gb;WmHvLo4A!<K&>p0(%50uwipUz$;&?|<-<Ig=mmB$
0aUjE6yGwrC^W^J!5HtZ7P9%K)gqQ_SACZx{2m3U4;Xn%*vx{`ZFg&(n|`Y@*}Ohwc5`_YL2TajI;b`-BFN{*__aT^^nWVpzftGf
X9awtg5xoxcavVZ+RX1R9i9n-db8lW18my71;pskoPX#YMti5?j4RQ*UJxv$Ym;ldx$s_ZSB1kd=%Y-@AUiv@8nn;j`V_Roh;Pls
VK(-z3Alglor~05E3fXO#CA6EMlLpxhuagQ!z|dDwS21Y8FW7ON`o73;cuMST!m*gNIaU^_FvZtU*n|fR&vQvA-U824kPaB=HL|V
LSR|n7C;>~88~LTh>$|FSF!mGaoW-B;tDPT^Nf;4%1$n_HetM|(WcMKDc(`q@FAPeD1J6=f7%(-X&jwxaqrVdHzl7;xsbhA&ivAf
dz@#Vpa#7;W8|-%ef@ueE;RbT(dA$0vO7Ii;os3^^ZymPu(#wG4CVi~=(1-jH&D7yrxxUr%6#Muwxj1FoQ^f4Zifaw>mS98y3J~Q
eG0gRc~Q?FRQ{E#r_IG;fN>2jdlbpOdiZHO*_DP-3q=z+ZO&1owSF0$CDkwAYxeN24xfz>GTr)fa-n9EN;0pd^>E)7)96@X+Ov#7
D*mQ-?LL&PR6dMKLb>Vm^TKJd(pDR}+%a^=+{Ws)*QdB8eEJNyrB-zFbCca(M!?nIustgKA`UlW%hlyufGee~>4q|Hzz3-Ynb2aB
e%3fNS`_1RUo2v+zLBpD0cNw=L&X{P*af_ubtQLDl4nZ@JlQuq+&0$qLU&e?<{`D$#14oK)*nr_7Hq9fQ%PfuBJ<u=8f$&gL#LhV
yT$g#_Xab&%9^*hnv@ka=gm)ET<pEkhG}n02lp#)q}pX&RRo6`>l#xSk@*8!u0ix=dJtewCG>eJt*<C;)vpxv<8;QK<zm=>rXjH3
Qp8H14DTNEoG#)01GyG`yH7@3LE4+!(iH}DB!Pza-A0n3d^T%$sjqj+FkWP9C}JwK*N@v{rg4u){$sQkkL|2h+3%2R&bGJ3zRUNF
wRWAkh26@ICKneI1x}+r!r@eL_cH#xSM;^ls*Hvgq;=(yGVUZEFu*0H*`J*B3cC>>yL(HL>E0($q`3M_Q59vjng-4Rg`1oTXRWBL
y2sY8W{q0o^QjS0EPVbX$`UDZW_y$6FbSQ}5@osvz9ciXeaM?*cywtc)6I_SO#NzW+TW-Inp^JK$=gXb8iP5dcUnp9*dIWW^ePW=
@euI3IH{bZ$P%bmZw|v9b^d^96I{cGI}iLZT!yZ7M^T+?5)@R1+_+uKA+1gyLTAa?kyH>5MieuJj(Qi`n_Fc^srs0^iHIUA%Wcn!
hSfI0GS&;E-(z#rv#+5y1p>{6B}ra(lQyKQb*pde=0)|@y#!gDe?8BL4d#;|aC5sbsu_AKpXi^>H-ADJ{SW-t?vwwwLn?ee|GdIr
kEqW_ZCSOy#CbYxAqyjO%J+(MAGcTO4%`j}Z(4{2yR+hJuZP)fyB0Jo3>)xD85w6nSC_Oej0IG%UKeyZ>J^^j{A$y3!7-$qx1Tdp
teq}?I>IjVeh=+UI`jf9f-m!4?kO73-_XYNndFbIU-mQYNV|*vF~`P47lYP9!*a@viByQEp8mpI$hcIuaRh7^W6Q(p2WiizBT>70
h+z~yWo1WQ$!F!Xagv$Im0NXH5f<Z9AvXHma(Pd!tgyb&-FYY4(ED|Cc&HaG?t1xfJ!wVTrqs?LtZ?o3Hr?}~<`Y)jZQd)@XYF#R
GutCysrYJ$<YFXl-VZIbmQkVn6=~<|BB4O<xS>=c=iKiem+B82EI0k7mO;SMC+h7HaB!s?p7yfQU|(7%r-9r*48x^n!R>PA4mA82
I}6iCbtgNvFzTF3_Xh&_$s7j?%~2M%NBjI%%(F#V4?r8>I<M-BA(%(WrvZ6is8LkVP`CwiEM*Bp-ZN=9JI@P4UzD!{clXR2lh-7f
)wR=^EjZ@hc=j*Rc6i)ZI9PH@nHlVt=+n!9en`JaH_Odz(H5kv?(BSy>Nw(-vL73c@q5lk7xFM6AY;;>H%~Rx2*^nl28eO{_2pG*
dyhS*&pxkIYI|HqiiL&iD@C#XNW!&P785giL#_CN$Q7j`Xp@1%0Nu8)m7w`dNu1|v5D3F%6rQ)|6Lqz!;}P3^E`H7Cwtfto`IUhC
eO}HVfc94=1Om1BxSh(xs(#@{dfh35__0ggovtR1ChP}A-VTLkEx($$bAZ2+>!q5W57pKVt13IKA5P|X6?>tBYLl%Z_d6#2ynFm7
jrrTm%wLE~{Ih{Lfl-d=c0dK7Vc5Om+56V;92`T-Uz*mJhdXUa!^Akx()hGaX&?^Dv+jt0&3SYwp(@6r+s$=d-;uQiJQ2*62DJr?
GvFuHp4+=oWbbF-sR?Z7>+LEKcY2^6#49_h8&!KfxmGOIbOCst*79eS&d>@!om&&@6KN}rN%t`w4vLL7Q5fv>RPBlT!f9C+Xa1*v
7X8YA7(L6iJ&?<J@ixS@UNi?{K6_-1S$^uJ&Ekrv@M5bo)$1@IB|sQ1l=sN-mb++^)&6KmVExur;^t1&0O7?9kZJ<UHe~y}W#s1r
QR}Byr}FAIqj7n0Y@hQ1+S2Pm2{7wl8SD*_Xg_TiKb2^HAx!^5LY35Cv-`z7KO<F%dmgt_bvm~9E>(U$ubE=NlrVDlYe4ZmsR|Uq
R<N@1`h$3>i?1e`4^5GQNiIdjZZ$0aD!`rmuazjJuF%IKP+(eUSU>NgMWD5MI5yCLXp+6N%Y!hXRX{mcP97{988cWGrAo=5teLsl
(jd{;$#14v<}U@(5UQ<Yhy?9db6h)`cdmXDs?MRG$ZLM3c&Tykm(=T6tlgXW=VI85@Mbq(HgcnSa>2NjMxCkWS-n~hJl<F1qdR-c
z3@@GK->HN>MQNg(WxQ{^(gjryPmuU5X$A|T0Ul1v^27}y&Ck=E;FsOk#@z&Zdvc|7YU?z;=XoL2cXU=y~q{s=f||VO~%?_B%Bkd
eQR9u*#aVn_Lz?rhTb_!og@)$ZaV78l{>e_TCjV+#5HpkeY_8)gBw>H7tpzh*M~OGf|X}<*6w?t|A5cRF$dXnRMa2U+TbQGZH!`%
<Dj2Ft0#Jg;J3Xf&~}Tdz^lgqCQFMOn!GCv#ZBIiVSUu+!om)o7^Rch-FE0!+l#M0U1`WKsIHIqgl;*?F#3$V3L1CwO44n!8)2rC
4f6G%k0lVa*1Z)&6Unw!>~y8|J+IWjS_65GN3=Qq%$6CY7j9UkJfFf7e+xfq(&4479lZs5uzI^y(@PqcK8?Y1CF?x_cvo_!_9eK|
0X~65jEGgbH_%$t0AX@sxY_X2uktj9Q^ez$_bLt0Q(pFB2^Uw@hGxoy^ah~bCb-_wx}X*}zs_%_KRI6PA3x#xZ&u0tmP-39=bN(3
F@<t@a<#D*RTPH(j=FKe3tp;e_VBhFpT|oZXb)p}e_U#2&D-`Js;TcYS>z@c)*7L+Q0>erQ5Bd-<K5X`%KO87e0zTx$!$1Y_V7-9
lT=a`ZOI<XKn1v5F-k}PK9RH(Y|kF(s>|oqX+G;lO3|L6qR-iSX}#tbRy5Gv=kw`G!1L2&WDI?83!FH!&oBr%ZgbAaE%{KB@+Sot
{m-tU%vKUoe3|r)>W{VY>}x7uzDp`?V`|_pM!qT)D+VlK(kUn7^%7)QM$T%1b-cao=B?V<uXk_+$FjW(sLrh2b_r&~y7q@>ba%iD
LiMmm4{~1J`uF8Y_40}9oNZgVHy~ITKZ<zcR0o7s{usQS;Gi3C8Sgjt_fG3nFpAnz#3qkLXarZcEfx!$K|l1%aY*prk6Eqq63iZ8
UF28m%Y#kuP~Cp~U|VvYt`}GL$MaHd^n>%V2d)-(@jb5tgDHVMY20s74HUBnA{^H*YEVtp7Cmij!}iUu0xB5YZ$hir0Uyd3Ck$CC
fo+T(zo1h$-b4ASj;rSf2YoVd6?fh{yH!C+YbKLzg@Wgj-9g~HRtTZuAyB^ZFAtyf^lD8wM3kA1WD2eZ&q@CZ9Eth^s2NV=W_`HP
Xf$y`Iq@J=UF%*Az(|dJ8SucA+vNbb>G$^~sZU)dj@<yBBb!vLe}Hu{+m$eF(p2v?WxpS03>RpHdAEBJ*7e2&0~BZsT(<6#FIINk
+IqkC1)|&cVIl+4fIqCL4yV|Tcpnrjjq5CTqb0*1<J#(S?CS=CrnA#oyU1NRP7QmN*tEdZ#-MR+mfPFs0E9<G@iyb(sq@a5S7F|q
^I5SK02mwB<HLzdub2Cx!#*0feTy>io3sk4@yi;no0#od#dl+;>^rZTk?eeZH>tGuiU<-X6O*7_emNV9It%CfJ2Rsac?@akxk)Ya
<MPZ7>#wFl&e(H(poKj)81<*7Im(TjGoFi3AomLws70TijoG+_AX5C9!|#N?z+NrOaQ$QHa}AUm#3f))&DOM-!n9>Rm#;->)<joc
C)Yi+@o9BU14Hadpy4sAt#2(XzD=MzeJa1$%dw-)xddISr(JKQguV0oDT~fw<8~{>Ux&A|zsETAzgGvP%PEJ2cppWL-PSc-o+mAF
SHR0oP+-2S7s9b_866H_r?Lg7&&PiLNG7$p)38UaNF}1X-jv<O0Bqg5qnkbC4s*TAmAqH~!Sq-ho(JIuxz%{CLDMnO9jk?)TJwWV
Xy;>jqvb8rIu(fiZE`f@ZX3#+&s&N?Zo@PKE3v^&)X2K0*?o$Q4^n@WcoXwHPBPyXt!r5uM7MR<Sd|{BM^25AGA|?I+~ML$6>mAQ
Jggn&cB$28&Ic(HVY7sX97#OhV&QJ6e&N^wqRNVa{laEm_v`{^Ki$oQ#ac$oz?Jgx)(6pSP-5C1Uxh%Zi8E!M!pOGK;31^ey+PC%
#FLAO?A)~z@vrt=Br>@n#a5t)!SqE2JUy7wh4Mum`-owaWNrD?tM;B;uAHc9V{Z7C_R!Jtj28{O?guB_yOj+=N0+HN?^-S)P5pzB
dxNQe>{*2)pby{dOusfETx%HY(u$ez7951Gg#z18dC((+yx!JpRc3WLl(4!{$6VK3l*qwlrs`+>)33nmMue<RovH**-v}NpKUcuJ
Fem*?B~TF9JKJ1pQ(Xx{M18!occXPSBO!V=9+QWis3+kyJ*`NjAc)i4TI{CsJ#t+rE<^Qj@``c5txnk&#*fsQ-fpZ0_8_^9j<apK
ERG7mtw06eh<T3zB@VS!BUr;fhC2WA<dpu;sP|i`?lC*nK1iX4q99+S%FewJ8;#dVGO4Vj(YtwGeZCa{+gZr{;uE2~W{t3e`;F~5
R5XF3u`}Os3NKD6UJCgN{BoJhRH9GgHq^1^CgZL;-Rq{4ugrrpqj&#Q?N=cV8@t`C^b{>(zh=!Z->F=f`IbI1K|Z^TA4BP~+_~9}
Y*XfR(FTaDG3HLKPUJ6&y_nn}&(x_rN1BpUU^gG1l}q!yxZ}cm+#^>ytZi#gb~fcyAv&Q!clBwF=G8P<-~3WM=9<q7v)>ixIXyL0
artD!l{7ysOV<<i>Q(jEveIY9-hNp+4$S8Um0-3z0IL=fw$?*$hHK|~(~m3fP0fzbEO(^)j7@<?;!XR;q&H0;mV2S;_IV(->-ECQ
qqfJ@GsN38pVxHju!1hER?8W=-e6e0w8{NO(NAyasp4e$t`V*<qlosqaKrf31HAY%)xi8pHQ@if676semT=U0ja$+&<ZzOy_Uti@
ZN6Tx**E!tm7*6d+rJz4#r@KAd42nsub1~}F*}gh1ZMNqwyde!?4dmy8}n&{uW0CPW*N?%w|uwgky*WZdo37`)dc@ToAY300j+cY
DRI{N;V1h?&+#r$-D-w=Mba<vbbnm837fhX*|Ou{J2eVxoN)W<6hn(Y<oRF~AH2}65d5hiY`#B9mY87=4YW>o$C^W`d^uXU1yA?D
x$}9X`ksM=4%=SPT|dBdQaY}ue7c?i&s4(QYQW_Vt|uM7HCvaq{!&1S;@ZfKJ=HnV;X^{|SrIMT{tM*&iXAEGB>32ieMu7P<12{i
tuQ|TSLSK^%FPbCR8=ojJ5FuRJJuRk%M>|Zkiub(DlZ%Ye;w)lAAc|5ss1)b9IO8GmZLw;HQtk?rzImHL_demG3vPS4q6sY&!b=)
{PD{FnpFEg{>T5ys9L=umD*CDX^9u=IGI5)Nn|k2$5(1eQk}OJwqE^eJRQ@Qlzty?2NJ?%W>Bw3rSTVK_UL|vPbFOz4v%yQfb8oH
OVieV=asP&`1m|K&?tjO)=Vpsk`)Eb(emV#CNbu5XAVp)D_T_tNN&4QFl;CNqLN(iu#eH@c0cV}*A`PMPrMn~n3x4v-CSTlnKJfl
IHV^vqiHLxm886$?WMS0Hb#$BN!=R1A>mUt9pTO7(=4oKO?fHmN{oPj)TB*z{CpSv*Q?rO-Lv4$!B6si^6adG-j_Su{R^;O-H~D!
Z&RfVGAHL+rB~or-2wluDfQ!^L{>UyZ!ms(ZG#0krCr^16imRXTKrnB$=NguSeWSczM6sw=8vICkI%!ea11t9_8j=@4wst#!VB(Y
<vOmF9eeP|BAOHJ78+M8+)n-3x&QO;mO%b)3AKM(LegiWH#Z_dosx#WNbzR6VSriCJ!V*VlF+aj%-H461MUAZzxtmApxAHMXXVWP
#Z86NM7o}()8%r8Y$?8J=N5j9UNx55Cf0g5*&&6+lFMc8ym`C8eoFzJWdph8EIFKU#}@~Sb<xy)WPH6AseX9PCiSGU@u6W2=y=JP
b}C?xet1Qwd-(>W+Ce-XEAsqn1l?W*wnlBvz!z`?&fv`(*8S;&oLF~^Q(?Ym7~NA}Zb{-1=~R}XKYT&wWw*eKXd@kZ_-ZOO`L)K2
t|q6%huxIvDp|lk$I+{*0Mn<u?3WVfj(?15buohXai0II&+=!%@qgacSNm&zD*czwZJeVG*5rP`|NMjVuYdTpI~4YppZ+<OIz6$@
!)o=aqNXMosrR3PiCuQIydWic`^R)RmM{Vd_YNl6cjy2g)nx(0?)w0{bl(hdR8*Dvvfl;S?F7mWU9VMU)vwt!5+Hq!JexE1G*xoG
nN(ipC96K0F<Tkt#kKpZtH%97dF-#M#$PB;kbg~Y`D6UlU$Y+OJ+jH1?_u9A8grIA7BPy39)pP^7C9<+Z(jb4dyw();KPGn!gP<9
pZYlu>Q5<JynSQI5ggpyW2dy(yFTGvxW6E;g;;=(#T{duO^P5HPi(sQ<vzqNuc;A5m8NNyG!hcG=~4o3bq`DXFJVrR{;5tfJMMG0
n$+s9Ko!CaMCnP_H+qSK+`D;*-?G;9?}HpKjc-fW&AST|*PR1w#e-Y)*|!GecHz-7H{^#8Zj*aJ!zXJwIM0oIXr*yu;-^Ph+=>E0
pos$+I6IV^b$(xF;YU(}Zuk6JmF;wLYc!J8rddQLI#Cj%;5?f3&rLO-0_6@hRJQK=!|%`I!eqt)6wnkTc`)$m)|cLyW1{6Ci^}sA
ucX@se1p`=^d3fph7`-M&IM|+rHYSjwMfiU=M~JCZEL8n*wKWFqp^cbwGJ#7(xR@~y*by7KLz7*+9%kNt{Ju^bdkKID{v2BYRnNj
vPLicWIubp`g3B>Z&w%8{_=7P{nw=R+o$A;J3KT@s_})VnN!<4-Pa5%N>$IEA%nS@6%}$T44uWRiVq6sVEc-!9&oUuxu|tExqaaY
*Mr($&+p3AOy22#%&};u^1?n~YOe(&BN<#bY->WA2)nI4Dxb7e4qH+=s5K^8C=1nd%A?b*FuCa!K_A_ao(ienvo<woY4@dCTVP*1
?lg5j)S%-%Y5<3xP-LAYy_>#D@%iZX2$@cehj=3$m?_E<Zgi^AGFLA5cPVT_N8x&DKk7^<xu9u*^4ZgNo%8(lVhjDSe|ft1(5puI
a5Ai+_wez&cN%iG1umm;uVYuNtd1(f=Di(nHguq*Ch&LwX;IVNVnIG6T$wItlVxYQ3DA?8wjQr9SQUc?R@?99!u!@d08iG4*#jgD
1$7r*<|DMiT_U<{IL;nAtgS7Je0r|i2FIU{S@dO^npueavx(~;XsQ0A_Fo*A`rUDTK@_LgKt<C{dHUiCk&#W+<!2(7urBG97x1%y
v<FFHw6&v7Q^|$~cB_)_KxfA#8(O3IxfRESdLiGOdOb;fJ2+sRiSOq(HYdXU%;p^)n!t=a8Ag+&;`zw@osDAjt#Yg!jh09?;9)F-
f~`^>6EZy9hh7O^70!e?20ko5uXcn+kEBHPy03|sOb|_6TFjo&c2cdroB5|+sQ}8Oz3N5zttrBModdRS``(iR>157CisdqNKr5B3
a3gWli$~|i>Hw_z%k`-2cRsyu^c~ljgNxR*M`s04R}QIF*}lnbxy)*Hid<)pF1H`66mRC+k$~3wm%=D3t;BU{Dzzq)9a~0@+-NEv
sLE|N!_d23QneB!<!5JG1mc|@-9hkT_O1<~+Hj42UD(~9TzNJa3AQ-jeonUm{|cPjilh1Wtpjd3{-c}z^V;2MEexUyPK+cpY9LM}
S~C}8Ct&uA8i|Wvmr8iQc`N?kz4fQ@HUl!fR&<dL(%4>sex~V-`|;B<6mpS*gt|G@(zX9S)$4GVFi^rvm3**eVR}y3;<C_D-#wlF
lK9nm(JH!ta+nsGMgCq_!NPPjzHE9tcT@!ed8ubE`%?6hP~I0-=<c`}-siZqu`i=$QEVj8p;R2k%*WBaeqoz%-7d3Pl#bk|RrQP{
TX*3gek*y?xhzn?%ZK`=L54ccWcG>l+seX-HkIAVW=*vK_RvFDJ?!r183YYb5_+6a+l%&+cm?;Zi(B)nJANS{Mrl#6Cb)hh;HInJ
#W+N;Cya%M+5I-YapT9}ES}HONNB5EdEYKo-(4>fONTSbf3|-4QM9c4bYQ|sv5j5^>-JD?XK&;!Y%9R&)pBm>RuxBDW4dU{4>~+&
VNiCNhC8bEzQ4Ui#^Ap5te{!vG=y!LT8!j03ip*w43105XlkI$5Gk7e_^pq^!gjyJ9@64C#uex>8M?i;S$CTXXjiHa>Sw<<Kl_dT
U3dNI*!15WyK`utlBPHC`I+!XK@i7bPCo@3(B<&lA$Gmg|ClIa9XdR4xc1$3y}5ULc<t4T_LX*GWec)$ob&7U><iMtWDipB;JA1d
?>z(Cs2zR%Smx;AIKuRJGGKhJfcM7hm!;{+BMmsTYGT7%>#*=I?GY=5)&vjI1-<R4QNfhzR%JP;++l$1XHCbyn-faM3mXy@5BII(
92(qmgj}V2nRkHO$nONjzKj;Dg~^pecQ=1mG&}p<RXJ#L*%)2+K4EvTpmG_(+v}dZ%z^v1$uUd5o}(^9UbpU>?0F+T>XBf&-4GuD
woW>Ejf}74p4ZJ#RZX(fSY?uV)DFWV-9@JMdD~aGY59E=^iV5QW2nfMpeCnw9Yi>Aeq+=qwAjWB%={Nu1CHxYiL4$vxQ?CL{%PAh
2gg~jQnU~?HaEq6V+<smFhQ=hckB45L(wRxyEnCFj;lPpro+h>-%JcY1-8E&cCLoke>STH-Yo$!=;R)9jgdpSStqm&>+e-QKa<C)
*88yt|3{!Pe@)o?J!JoJ)6nmAoTm|3`b0x1PZ|@?d(Mi^%ubHVkeGCG$5=-1<zw(zTKidV`b0?jleY$^!3F_S@l-VW*HWkU+RdN6
k&S}%yUr0W0<D%p$2a<~)2ch`jNg>|=xp3!+i99<dMecVnbi!=9@@qgmmN$WGo(HIil!Wv1)N}q7t3J-@iR@%@!{vTgNGqZhkL1S
5M6>3P!d&m);)SZ9~%4z)cvx1^6ys^@SnBZi4>c4Ot1rN7f)Gz0?78E40L2a>r443dR-e^VlLcPMC37Kiq`2QE>*@Y#Osy3P1%}t
kmOvE_r1P%H?y{^^x_wG{bF0q;F<>nhET;hE&y*SE=ztP9<w#DQIOu%m9aURhr9nN6_3G`MQrgRX*oT=af7IF;!jD4c}WB1rqDcd
XcO&kqQSH-m6)QC?#@%svF@8ieZtfmaf$ba-DZXl#x8H`1z7azYOp(P;OZa`AMeY%{0SNvf7i<KQ@-O^=}SB}QA_Ja`AljJ2BcGM
Ua`~eF*`ho(<fw9IXEE&^NG%Ra2CBAIBOlI5zL<X!Vr0{qpF3F_;VQF13#TZ7yXpNPRkTz)Fr36ar@jtk;^_LKQ)i3Y+oG8dJU5=
_mSlso!yOf-coV3WG3Tv*_mbgc18V6fySQ3a+_N;TF)*XAUIZluGf3NjM^;HR;m8IKXxpJgwi2xI#_8!?EA3IT1_k0QMchXk_p>>
=In9IS$$bb;N7GeaC{{yYY(|Hq^^{#TPt^9j32w+ed>}mfwcx^)5yEHZ*TSlCVj=lsl6d?`Jgo<np!=Uay?y8@k2NqFFZY1j<yH<
*lljPEuUxVD%upb^Q0GY<@_Kwh38FIZ`XBK8ZGU%;s#MGu4zQ?*w0U`Q2?q#1?uADI6UW(03+4rFPGf@nH>8sE=m6Dp3PJ55WSve
9r^4k;oz8jpHA}aJe&@qXiQwYqsno3yL<WaP8)1{cH;^@yvf4%fH|Y_`YK0^1igCqt9;ahhcbElRWZD(Rs2<3;)R~<vQ)o#0vusG
KG$Dr)S6R%0(jKARv6v|jPbVf(rq(9s!=_r=JbK>YLFu$$)!PAt5S!~qhTi-dDC;2mcBf{xC<v0sq|4oa?#|ewMnfH^)KF{M5K0&
wBh0u{2l|wEY`T4IbrP+K{R^4*dh%q9hKXtrq?FpUjviEAIKvA@t;HR|Co&S`;{F%CN75ipsF6bF@`pGUMsNX%}bEZ-N}ozmqYHF
jGi@pW0si;>>`Ka8E8|(?5YCS^P++6R;}i9qb}}2Z`(O=?UA_IKiyze+1*z%@6}#oJjFK9S??z+C{1mRvE!hU(@SW7CaSJaePk;3
TTS-F7d}{wAI?yRz88MJBKk8khW%Mo@cWJ8_#fSJ_`i_%9#*-LP@qazu(+A7Tdt1g&1QYjsIB4c?gi$04_Qx2J}XGnwAoIn02xz9
-H%_9`yxJEq1G+dIw}TDNv*K$zivbaKxXYlO>Wl)d{=C$qj%xm+yK)h4uE9%s?*|uRo-t1g_`Zaq@njW9MRr&t4^=?YkjqViupqx
<4fTo*LzM+-i~^cAjF}`<NQLGE@E~!E~jd(?ac2hg~PMy-^RX<zFrr}#Y)_fTQdV{*mKv#b59%^O${tnt%)MMhqtZcHg=D0;$)M?
uGXoIFJU@Es7WJOW#|rnj{IL8PP;z=o%maaQ|+HM*tNe(Yih4B4xf*M{6-ruftB*|JnsZfc+r5<tPc#h-SyZTFQ?@8+<1~tw}hg1
J--vRcl3D1+sRbgEw_ipu_U{~WL^bOnp+IQuAU$|Rvvo;U7=3>(L|eyh&vlXbHp{o;h>a+xHv9%D((ZT1%0)l%5|*X)9;|Wc^;er
&j<A_F=1*>z_|SoUQ7z@G5c5%%fa)S4l4rIPo`u=C7L}^rMv;yxUegpwDNg6<j9G_EmjxV6z*y^+YK;!AKVVNOt|llgXFbuz8d2-
mU-1}tG+CQs%7#1LMZ9)@|}IZdRFj!q!SN)PMN{F)}$U_zx7a>JiY?P>%*nvt)nYA4t|z-|KGgrpErg6+bW}CF`5x%>9IbmyL10c
FrZe_E4@XVoODX4a9y@bou9`ZemY*6|Hee=KO`pkFY)20?X|J5pv~|-#|`(9*+ak@x==CLR=qK*hNyHU7cYu9%#y@!Vmx5b8?6bm
Ds|Gi`W;NyZ)XA-+4cBdw42s?M4s&4fz|QuaGv+1n@RQfN$$-vpo*>_6nGXs<hmhT<LVB1%^=R+M*A-W`gU;dNTW@3M-*meu7;O~
jsoRDsZe3Z-L{R5I%B+M4DOC{bRG7EjsoB?P>+~vowg^sxquEG)pGp_2DKNhx*b0Pb>;VI%Gec%wm|k#5VxJ+_(ne=F|R<HyTp{t
)^`N6Rsy%^JolBtirH7Nck9cQv{?;pN3roHlk**{hXh*(%*}E*Ex)$2%<d6p0=E;%>lLp_m6_E|`P$i5XN7IhLKy~jPoKi&9pS54
iJVuK&E{-*U9nRfv;mcK1JOqunJM&?LvMoP!=F8i{~nnB#-hl-@7cP0DfgmVZcmnkNe>O%4gB7KMd#HTF|U@S9E<OFLvPlGFJs*k
8BJ5lX=$PL)VWB0WWW8W10!K-mp2`w*^c~K02u1%{Ec=+Q<%><YrxF6Wn}Z74r!ndYnCui9)z`kfLKUZ{0DtPv*B9Ekv_0P<^#XA
jB#ELmgNwgPW}0z+tI0tj?IiHj+FM`;4)pPWO8_^(GF6oZs$2z>Sb-K$?wxpBlNb!(-dLjQ}|hE8U^O9Ca@=Z;^1dtjz0^7|Kq=;
OKQKXD&??IHlfrI4$fyVPA|Oc?JzY$Omu&n+`kr_;A6(#a-rwbS>94aJm{{^fYoeF@XNTN2aRM}RKv#lNelu>i(Ya^)egM1Z_EPK
A57X@^>RdBZZD^R)x?{NJ`YxXeKQAont(%#$$r6*rAs&LcFvS{#n;d*Ego_p0vPK8f7$~?g%80Ka0+Gav#nJ*z|Qz8`V3{hI;-pF
LbE@A9;^`Ul+3U8C!yD%c@<;;R~SzGEEgwIB{p~<;56V8LQ)<mSP80&58m6l+};9@U-R5uHBLVetE5V+_CU|+zOf1i^jzx==cB#*
Nm_8YCSRcKdmvT&yoR;tCNX`#AeI#~!0u$*8IY}^C$~v)a_x@W0EGCVddqk{K3t=`Q^zMNJzVW~B?^6CX$g2@i;_kS@qwOVP*^B6
8K_<!H|Z_E26VT9`8_WnpU0IociIh3t?={UShcnorM+sC+I>%+2X{3QSnmyw%(VL1w*sTH<1!H*g83j`%)w2#_vy(-r6_c|q8`$A
$b&lGcmQ+km<-KR<9_GB#!mZ6O;nOE_WYL`PyQoU`kN&AZS2`qMy{oSep`}aT%8`CMZ09N!`ibslpn2D<#SoE6TPv2-{#0rP&a}0
E^Z686<1%Mv(6BCse61~_m}jZ^14Ui)tSt}b#J$;sb3!2o7e_JzG%T(Fo@EBnnrRgGueKl6fdxk2N%*G1{rVp>dl9#MtW*=)x17l
*T;@N5<|2wgTs!gwfn$!sC<IQQ$5m;KImBQVwX#LlgZTPBYhXS1`D^l)p0vS@2b4Z+;oK6seYmH3zy}?ZXc>&j$GjT&(reSxt*9(
oYIV%B)N|?kr^TZYpUGv8TP@f*Toy;$DLqfU1zpwfAUAA5YO-t`@)3vyTQ7`R#Mmd(sNv91dS$q^MX9sPsF!;s<#XeKtPGWrh5Rg
kUoRXAw2o4=wY?QF}@U9?a+90(c51JJ##Z_U_|ds4f1SuFbC6FdViKXhpfQx-Qv!lO~(h(Q|hmJb+mjwwsq+8v$5&_Olva#TWkLR
Uu!aO>~<T}?sf)HM%$Gtsj>xmvMZY&oUWqb*loGt^;t<z5qiD=V>0<QVCnSd<;{Q6n%}*e__q-GI*QCTjNw-K)>_X!Q<HLJO~K03
tzu;5_Cz{z@>Do&5g$1)FE2LXYQbnvGT4weNlbM@?QEuF37A+Cl%vL>??x~6RL2Gr3r`H=oL_v6<e8P@_?7x(kizHJf^v=$(2cTH
_kzl!5A-H6=UAf-t}JTJr(U2Tpv~pnklEB*Q#47wl%uf8=_@UM$#<XX|LPJt|9m9<5A;8Iz|RfU|H>lrw%R(+hWg9FTy_OA{^nhT
o|!Qn#!d}To&~G4&<l3-4MgJ>!!q%e{8A6Ie%O+)A=ljiLmh78f~fem(5M?u1%xDL?27Nxc)?Ylj}T{>Z9kUx)p@rHoHdzB?e|-i
Q>JTx8jiFQnQJAg{-u0?L9Iv0=h1960tppnm4>a8qr)-<k!sqhR;#o>j`>Owu?*BrIf{NTa!yaRFRy5S!=_&LYZbB;j5Y78<;+xQ
b{=eXmgya;H~XkKr<qo%?pr-oYm7S8$GcL>Xb}YQZPzQAqsrC~zss5+4@rOb6Y0g}!g@jjn@?V95!i~;roG#QH(p;hM%wIG3N88z
N%iRDO$EAjV1r3Elhqe=#Gn48k?V&y?o?OQ*YNUZrPg_HYpaDDJ2O#DPg$nY#=ELzifEpP!}T;~ukOqmC&iATHFpr$ql<8{g22wh
7xV{F)na}QwlU%w%`&2LJn=k0_Jb0knkJfP_Kf&k<MHaTDTPIZE9X!hKCrV7`CP|laxCio!Y>+h`E#BO_1kEF@~4Rmul=Hke_bQp
d_nbb4~%PpQhSD1<+?-JrNZG#bFsS840hVr+MQ6pTe3kJ$*578pN^{`JHD>@TQ3SFxHxCH=Jj>6;yu%xdY8(8GVZ94Lf>dxM9#>e
MwlYCa5mQYMAK6l?vs^|B|j>UqCDQVWL-_V{HHCLO{Una&a6u|DNg6t^BQ56*D!rfSz-1%nW84*<?;(IbidN>l1a9p*0GW0Yoj&!
^U2wN%heFXzft19PCTEi_7qnme(O&VE1m^hxvC8q<W_1=kA><fUQoLEF79Vc5a%eBJ+xkFBqiix6-*-D3`eT5r!pYUoI-8esWZl4
HJoSX&N<JvwHfXLgkUNc!K1{d+-)91RjdsTenZLbo$Fm&$1!I-pC4YzAJb_oW`p*j)lK33wF<0qHV~Wi;D|=Ru)QhQHv<QISe^*p
%;ka=&RCdu)y^k@cbk@3;cS0G28DQFV9Ny7qN!bMe`A<z?hn0WJ%6m$k97U{mCd^TIlcTBAR_qhD}?<T4D?5-!etueg~LQCqn8jM
<0o>uy@g(wo2SosxoTxfxvI)!5iNbdy#FPDA8}CtI=j(g5HO>RK3*IwX<D|EbsOPPEwe>pyQ^fjy0)7{(2z1@R)F^gm^)R1%Lz!(
X7iRcEGl=d+HCA6Tw|8v;IY$Lj6|bX`f?||_kS_=Cd|qzQMTY;X$rMb+t<uPBPyVvpdg52bgL+X3J9X8i2B?6-22_Js^UdOoFU@G
QIp)6d#|-eZ#7<aU)0O&j6umfDVKwMxGXO4%g<^pUIM?WGecc29k2FNgPiUx%<Ikp+BAssZhvj5Kt&yPB*H!K5MS<w`|`bxF0o@{
_cYb_{#qH}N*%{3I~n@K50}X$P~j_H6GXo+(tuNSd1(m~3jBfN^+i{nULf8lCV_dFXVXn9#Tt0$0PnB0)m;=OYT*NwQNumi?bpui
7QCI<A4@v8qtY%UEjjGO^VNvOKns+M%E70)F5Zc4KwaQRB%61)Zc{O`5I6=Huy9bI>O4B*`6xReuQGHnj&2UJd*QUMsd+4Skb1P`
%8&i;0)G5a;q*uE)W$#W073sH;dtlj4NZMgEfg}!8?a<o-U+`rlqIed(x*MmPuyEc)q}Jp1E7WZ1~QH>OypJv_`Yj*gUztcvtJE*
(37sQ)Z_v$9+hxZhV$>Y;=AvAd!~(&-O!jwo6@KA?hpdn-}~Q^#rkLV6F@(3Gcj>Xw#J>>tNd`XA@dR)mfY;kBnh@?V2J%ev;9q5
#JXRwh~kW{3$#*E6Z_kuigYh)&l?&Gv`OOo?Zcj}7f4a)eu+LV6X65KtK&D52NYhS;oB}JQYd?|d^`w&)6OfZy@Nel)ONCpI*~ni
XeH~#-(O&@=1|d|vb#M0?YDiqWLRthQT=>>epkZ&emBQotZ|XhWj4~kfMAX11TKOftc>vevWLH~i@o&fwe?`w((&mILFK2Y59*!!
2C4hq_2?Cg8zhg)OeF@YCtm|?5l*w+?pfnTs)ASAl}c)E4r#gy!P3n?wtY}wXET+9`w7-<FKD&;S!|yr`HS?)>MNh&6Ga^dpxBy@
>=?kVhw-#SdkmEhsG_}H<?pswOh1f&&TG(WaBV)ofUI<sS}1Oo;_Wn;F62}6j_<QBFEHQTr$s0e`$A=-M;1;ac|oWvE(9rYfkb+I
B{S*PIgIV;XK|0%v}wK54!3KcJuQ!!Pb{IcMRrPLWOc1x(0bqG8s{4wEk<BYk%{NArxK~ifYTe4mmMP#xXm)5#O;~xgBwMEFdRB&
XSM0&1&N!W^>xq#y4gK};k{e&@>#<LrsFLf+f?N5S8;KzJ!(m7`TMzl{*fes{4-<z*RlVd^<#f#%rl=a$4}qC&8`_uwa;v@tX5v7
O{wFs{FvwCX|}FB#p!i`w~iNU_<6^5a+=TP!Ef^*a<(~A+Xf!Dkyn3MDlmf#Un!hpH|E5=wIp03h-=F~f5{(XXm{uY3mh3758UAq
cKyk~d$^?r-e{d9RG3xs)_$^Dd!RRoP?QpeDIBzZoByJB_FFLRa*=d|O>5ax1#Qy3O#Js8%36B*%|@>cJLbwShhdj)E4BCiLJ~ho
ttlTy4@N4Q3$OJ)oUW>+-Vm$UefjN&w;B!ckZVBG8}+6t^@Yn$nDcRkEVB190}a$cj{brVy1Tp<<&23T2T0~+sOVOOh1L13Hn5wz
U8T$C=lN=7JWM_f4>RzXK>D+L2U~vsbh^xWB{^;RaJj40l+F4)Wo@6>+llZrFA5ua&A_XWN>rbc(M=gV-V3!28Cw-l-rL&UEA0);
Mbj3!`PHa0|F^mNmqGtW9fSytcZVj$z~ygKE>9ba=3MS98Mtu|J@`AmkAY`O{gABubYZR0iad!OwcNvq?jR_N#ERXWvFO|uw4YFk
q3qIZ+L)l%?<S(Er`2RecQ%uIRde_8<(2^t+?|O9Tsy5JFxVK|5it&jC?-`7kIn?VFd0Ua6sugisNI2kk6K5w@!slWdl4@LvT93S
w41Wvq<PF*C9SsA50rhstA}J`G4prxMjxvwPkk9lKaa@<3&^KbaWqh0S$0@&PC7qGeNjBRAmVYI{;H*QqBr*fo))j{EU{zScC9Ej
l)+p>xcRK@4Go9-Nz~qZUi}jhVPrrP7jd>Hd|hWQ+=SNY?Q;<9UStfB6K?#0@pR5L^UXL1dRNSz@94G8?Vw9#wpopo%~h3bW&7xU
OLz8J`az5cM!Wtg#MY{pH7Ype`~8j&c3VWCOzGew)9nC19i!3vc}a79%2cW~ek^QHOpVn#Li^^O{O5LFly<}NvtA!Zx}sLHd+h7r
9$h1+LwzYIJqP0H`rMhESpW^EB{ij9L4Bdm8~eljl5c+4#5C;=Ev4=c?Fs=~PMG~zQcdOR%;dOSf70qix>mtksl|F>(V6$!FZC{z
^%e?L#+Cd&WS+}pO@!U4g}E=iG<KKOL$Ub%48H#0SO1D^{GnN}zcfp9t9E)#!<gY^d|>*=YK${--c}$=CJ|xSsu<;=k4&s_P#P}o
b-%<*O`fU-0F2kWL9KbYwHkxFbg5)ze&(tkr`O;Uj=f&d_l4q}WwnDk=nqpmYuxADH54_7h8uClF&rYaUhc{$QNg2NAM7Cq?js0!
a*HH3*VcD)=#f|JqVqZNA%;?EY|4DtP|M(@Gw&A(>2i$%J<Az#sqdmhn;}1+fu#d`v9>6$+dPc@X=Q~W+ywbzGa~<%+SlvF97O)R
s9rJVpj;OkdK_1+E{`{ZOUE{*#=6%Rk;9ZL*LkK(^5^UQm&>~NBL(#jB~AP@z2QGKk_o49UXei3g}#qvvf5x<&u`FVF)lw6PYRZ|
RzDimq1S3TZ3^w8=GEs!I&s(QlR3v4-rV(9pa6fqnXvybFF$h4PH)~M+B<VK1I_pKQ0^@cT>`4S3;AW|r$%<`Kz;aJ5Ba+jwxsS<
<?sMLeu=J8Y7>QfMbCR+|7`b`d-ni^_PLHv1Mi~<Qd4F;yIe6bdbb;KyT>}%X-i3{4mtvRh4~S12;<yh>OC=4(?(Dq9((X_xmAM~
ky<vEfp9*oyxCyhr(W>xI(*dl83vACi!40$G1eJPyfi1Fqu;x?s_h0kJ#N<pw|+wCu+6ONjaS3uxa%hGRuy9e1!GcG&>p;4C}~?i
qs`s7gjrzKLerbPbxg2>H=d8m>qtU9^ojbeWXkL_l6Q&A`~A_jsuql6r57J8T<;Ww{8kAn7pwY9A;15Klm0g)2|v1+{6(<Bk<Ywm
m_n_M_Yg@QZQ&MRzrXzRKRN)x$H(jVP<C%3O_xh#em%~n4$P9>c=aUF^tlH4H-E3!@3rFlK)bM4S#vD6uYiyC(x38rrUCu1nD{77
U$WlPU0^L_!ml6lg&m(&D)fWf)~tq4iS+{)F15F_`3PdVtIK6J_%z$E$F^L$bEW+}eTd&5iF>^zR6$H?0xM=GyS2CIWrOI==tL(l
LHNf69pBfJ*$5Qcf!zyDWI5<TrdX9fKST_iA^s}p9^JIZYh5{ye+;T(rPhmG0iZTQ2Q<^i$!~3hqYXfG_JH}`ueihROmx-`3f+0s
Ap<c3hbi--$DZ*d#ERPs)dxA~d4<t|)5fu*oYaIaWpGyZL1~;9cdbwsYgv&VYUP`8od`dL`^y>{IvgiI4PfZSuMAvW>Xkw(oJD6X
9PiE`V|TxT`rrRr9)SMU5);Ax8e%toQSBv?Bk2TlqI|dOo{*kDOqzRsI8myk=`PtAEaOv7KxtWRb!#wPV}p0M+~xHj%}_2g$~fGj
#(pHdJUs5%NX$&$m=sggy7dI0qdK;600qemPv*%aT-c-G_ExQJ?$dG!=D$}d4~f=}8(|am9FAeFzSDl-t64gpU;V`pfE&xix|Gk(
l70B);{J$}^8r=rd$yD-;&=~!c^=+6HKP`R{<t|ex+C0A;5Y1rlokIfn#oWY!T+8L^{WjJiu_5a=szpm61l#0f$-<pT#=;Lx?G3y
UvGe-f28^`@b6p7{4yfMpXmkYKL#!GJF%3;W57l5w;fdSZ0EzO*!7O7^cfN#Xcjyq$eK6>)OXjX>v{QpU1hFJ&|+(L(bBhsBz54q
Z&7dMX&*BHG&1ojK*gpBG?m-&EVx<w)H6;trJe*)%ffkdyE_k3T|vYd$}S_b+8O%{-RWAr!IJa*r^aLB!H{31d+r9Ux|>vZtMf+3
8;WjkQ{LXXsym@mmj@56s(hL%Jy5ti4Wpg>y@9`vjz!Tw^~OJY86m{4GKoK*U!${eCwry9oKd&T@gT^05F)SeHJNp09YbwTu$!ij
Sq+&vCqtRQ+spkld??#lC}H8kSWTqPp!yh=(F0P6wd(r?taodg1ZJu|e+6G$DKE>!cN#&cNSSkyoOi?RcTxRB4Xl=Sd#sYf)i;u3
;(%V&`O{iz8!4EdYkxcq4DaB-i#`68D1!bq4)FIUkv7Yd^Em6T@sui`O!AcK^IA^&w7ESD1zgdCMv2z!CZx0t&AK&%sI;js(jnhi
0R6^!d$#z|;W~lsN!*<yNFVC;o3wg69&P+b7s|6fIm8&K)ci6()_3l%t!->Sl4c^dAIGUro{41Wby<#J<C3@NSs5@_s=PhR&$~&#
qq3%KHEga?ud5WBa`j4wAdzQ9w?Q$t<}eaGE!bk1v8u<l6xl@B$rB!c$DQ=S4dq%gD^j1{avfG(zt!`1Y8RmHk7fH#48~<Q7#@<O
>gzAZ^?@tknNIg@*S9t2vXD#AwhA-z<-@D|$N%^F&4cZx$KNs^i~smPem^GgpI8h2tN!NK*MIyj0^s+5BL4L1)Bik6@ZVir#_sJ>
-iOr7Kf`@$ErN5_*e{H|`>v>QK0GbWMR0l^Mpb!)K8gI?<kY(E1+(;ypn0-M(Q*Un|Dc|@<IESJlvMm(J=Izl>S$edWvul@o`AJZ
+y}Zym;F0*q3X6Vnl$<`fsPdqMm}b!)y3yZl=)o{=7Yn&YE%qxu=}F%^;KGK;m(e(Ux7=Y5H-C2!KPHF=srdE8!_K!d_N8}UpG4i
S1pd3t?n9t?%AH5(xqwxUO$dzYq~s4w6ibH7Pn-yF1M0cJiYov=iB-<V&MP%k3W3Czqa$AbzZ+0CjD7PzF^)UOTNB>e!SJ`xrX=!
)t4Hc`73}1{?i)#QF})Il>qmvBI=TVSJZNtkvpDf&DSc#9a~jx;y<FgU<o)|8pinBn$A;F=w<8D)qIG1quZQ|)$EE;{N+ATF6@rc
n3##*k0*P34=N&k$6rrCU$rvux?9kbQV(qF9VR_P>+O_#2yuPch0v`p=vAD5tyjnp++#V04Eje3QYYl;;vIT-k;$5gq&|Au5Qi6!
I&F!E9qnv?h+nW!K3(Stem2N;=2oLf#>aE6w$YVXdU*AcHrO=TjPK%p=LgDV;~_og@!}Ca?DYIP=n5g$YV~H8b5y<FIvZoksk9Sj
Q5W25w~Pr)Q#twNrY1f}fG%-yu>m`VynfCl{?Y3xhArKQA8p0yYj9Pk_ve!~hkSof@O!sQWw!Bi>Ne79Gi|*N>2TLmn^wPgV(W){
5zp64Neg{ab2nRRBkn2!x_@39Lp&?P!h6V2SkbI9rgs<V>E~F^UfleBXn&_EVzOSOe{-pd(8s8|o}ht2qiVR(1y>|c;nTbhLZB@F
5QOG^H(UV+E1cX=TFofGR`E7cS_1mTY48qysrS;qlh}#>G!v7c|B<qse&5|0eWf33_0*C%O5(LIro9KQdpolI)oc7^-8msV*WcH3
Se?Ea$Y@@)RB66Zk{q7{wGev_mKCKNC(XHs1^m1a)TKlCoO;dlAFw&HBteUY*MZJd&ryH>?f$SqxqGJX*%J*OCk&czz^?K>!nFaJ
jlva`u{mS`!=MbuPI&<ZuyFK(S{1q{R#f5+ZY8|{_A|lG*o8VhdoO(t6UmgNHqnbNx^$6M@m5jnR6tnvE{S`72!NX&3i{FBSQ?Nz
6B^2{+*G+fh^dr<p8EYLF-eDB!-f37Pylnoac{xWNQQ!oTFfjC_aUj~+q}K~wrjEz_5ry-w@PiipAK0>cFt4VFjM2{Z*t5uJZGne
@Rgu1+Sgm_fUD;{!TCPBdWAxskon4P?6TFs#KUaa2JbeZO{ns{^)=6frHe(v!?Eveuc~nh2B_x58U`OgFTT_BV(4tn(B-+a1asMZ
rHnhJMPu(x`i3Ypp8jdID8k|jSQ55s^)D5#GCyFY7#dcgp}Jb@8?qcq0}!#hc!$HacW-vzDx)V=eZ`Zxpp7!}v#i!C;4`?y5z_To
n++G$LT13{UA%l7RFWMpKBDWKe6W8-w90?XWuX7d_<7>*Ox*Ji*mE1JCbey6l+G>VHn1GDo?(Rpypqd}0jLHi0kZia&jNlwVZrgr
J0xbf9T{l7jB$(q3a2+X96tt^SE9j6M0RIU-h1^M?0)6%M?_wWak~-3$fh!N&$o(pyIT99hnCmsZ-b2Tsjs*DJ<(7OPkV*k)YO?%
%3F|RzP~<VK@*F0ss_>i<q1oOhDx24bj@1;YA)9lBTOwltO2lhzE+R({>;SW$@ws#Eq<MH-7iz_jFz(|=${t1MiL0K`%+78mB;xB
&&g;un~ly#z3dyy^5#a=4gGRm;9))M_vK`A_Tp%&yElS5>_=aLZF~4>6i}}Mhzj>3xdRJx25_l-C)N`(2XP*Ira!;@8H;VwVG|U}
{VAJ2t%m0=K%!t(S$*@oNW^^_?#x?{&Fhfw^N2I<LqO|nRv}m$Hj{o|C{I2Nc{;Z$GkrfJ@N~pa$1n3k`DJ2j7svg$)JC_0Lo&em
CX`F9KyBCs^ELs!bTE{JnXD=YIM|JE)o#3e<?1e$Y9&Qr!f8r>rr*JK;}rJ~q(Z|1c+Xw>GK03>Vz7KDgYD!vp4ScBE!C}U@%dJO
;kvp?Rh<5Ic`$S{6w#VZx1{$64?HeAR??Hg>)|L(-j?E$-6`}PsPGwK(h?7}_}ODI=WqI<dY+OMZqJ+Fmq&<b^<WBpYFDpm)fm;q
%~j@|excu8yPmsWAwQfuF_1Ut*N0}FVSx6KGv!wm%4^ey#dal!Orjx_a%^US0d?*kgAx0prbftyRejd=SXDye@o;%wPFmvkAPsVk
Z<lw^AIe9Mp6m6sI_`{sN#alHZl|KN{kqh}ZuMT(Dz|+@MBDLGARy;5sLx+IQLcs5lx^q8l^>oBDK>BQL3{}pgYn{n4Av_W(pT<D
{QBnNpuixGV%?{;OZMy8)|2Y3sx`{L!%-OSQE#Rw*KQfWKaZvO1sIO#r-wT^^tgb3t>CY^sVg0%DYxijd)MvW9+T}F%l6#3NG*+m
voEtP&F4KoKIf~D+^!Z%@3E|!8-2JUIan~RA`XGQ$geuv;b1hI_ix$u#}4pRy|UvUdj%9yZ8+-7hK8MQY)=nnXt*QQ%ZqLuc~789
8!C(Sj;Y@VRDE2R*O&V-mAAW%K_op8mFLk(0Vr=$N`~ds$Z`Hk1iFAC4l2Cu8-kLj5%SB*Repy+<exQ||Ln#|{JSvcOza+^wfH>W
Ll0VlK_ulvwsJkHQNObU8eEO8_9=lVdMSaJ%a-tdZO8i(cdL6%-ap9g>W(P}%IN4~=+r*@$RKKUboo~2CdYd?hsVd-a!@bT^rlJd
D(L!}-*0`3ZH?r8S3tYp@9kCb!Vah!q*U8s1JaY6NoUgk_5nQD)6K<d8pF!^Hl@7eE1YlM`2Au|(Px~%TDvc3L#2K^=G$)ZX;j|#
_(;U&%d<Y(bM;ub?SoU{!$LzADWf+my5B+%tsv)yUs}=elEhF;?(-hi&NZu{?oO)y+VG6k>8#23CEaVg=vXn{>#E!w)owoz_mu6i
vSQ)3IwoAKQ5!8L&dJS{OjArpxYlIkKyC_wij0v31SJBYS_cdgC&qw#{n*^7S2-2_Y$!fp)Iv{*hwW>N>+p8DwxtM{i?Y>N9hoJU
F$d=HR<ag$J3mL$%e}m~FAo5!h;s2|l@`sr#mCdS41|Sm@o2NxOIUTl$%AfR1Zv3Rd26UOnuoG%2&2nf+O+WGkT&)>*l!{2`N6)K
@>!Aw@uN*%L*VCjqXT?CVxJT#9;1E_IL{@YD^)aHls+$v{n1xaMz|_Sj`Vvke#@gtK{S4>-D%*NaMsGO;XBHFRjl4ln;KE6H!Ag>
oIDqc?aSI#we~tt4n7YX-g0%ZFpB5)#rwh^^#--;B2W9%jNU@G0BA<UyJN326kDxe`C1f?dBXI@0fA&%y(5V(qetZ168h$;JdLT#
ZIDS&zyDy_bj@@xv`Uj~t2{5=%bg~1tnJU-Y9Wm_eYexV>Y7(=G|5{f-=7=y&C@A+YmLX`Gd}y<5x6~kpEc&71}p2TQ~j_1QXIHr
MPgFVHE4Za&3||px@_HD<cH7SI>22e)g+R1q3qr-$`b)HR^_T|)U#ib?=-%($hgV;D%Z;B-oV#eYvFtfbaxzgYhaVc$X~(l|MRz7
ictTHVEzl=A^#KIX-W_lY;}Zf#>nrlh5pE_|Ko=L(>00wHvIdK8}5X8qc?98;`Vv(1mWgD^7N9V#E&|q2Kh2Us&Z*4U|R6S)y)b+
0f!ki*T)9%>VP>|yJIJTC%%xE+;=%T`@#BHZIxV}8+le751c-RugELw)T-GlH^3eaNh22<*tNu4Ms7`ikX(9EY$q!%%U5DPu$KPh
npt-yc;VJZ4R6EUhS9D?vlM-XZGXgfpVFfbh=5tCo%ywiiKX+c+~|#X9AUFs^>cW>a8dNd_GlWeh$F(Fghj>kQ;p5~bYuZf?&Mfk
sZ$61@do~qdZ{$ZrN>fn1~2C&tNs))Mp==u6@T%a6MgGOAF%-#R_^9)pPh^7yCpT|#q3C+%m-|t^)X}n0sL1?EN8Xla(>$S)N;G^
j}jWyUb-*>PXoH(<`pl9BfDqVXPJJU&E6PVm8!v`S`p7q0k*6u&nousf~)>paQJ^OxXYx$O*g@vBG&V*tWCz|TNR9y#R*)+yb`)W
x&BMVX2*FCh35Pbqv(dYuMZcS>ByC99glIi<0B@&Z>3$>t-ylEk2Wk|KdhuvCVy5p$AiVEJbve{&~8tUPqj5=jyAdaq4&pC1bPik
u<f@rgh2yB_FU+*yolD%<1^K~z#yqESN&4mW8m5Qx7y<OcbE~uJd_UD37-Zk#QFeso^QLIcXjuvE<5qCwRrM;2^Ros_jtI6{(?gf
%7<BxLrl=9SmWRDCA0W;5wTTaev}mc9<ED0_cQ9$i0IRi8e;~#J%*dtivPTk(N_j;r7?MTpI`P>fY@q8HhXX<UM0hh@@?$bX|Soo
8~b_kdn*`lr^%}I8E(t^m9zA?vhL~odB0KHwMUG2yhWF8`*3W+z#QF}t<k8cT=$YOk9oJ2r^A=<c>XTD+TWfu<e$v(k1Vyn6ZJzi
=}d6=-8`{=Yu}B%bG`B`WuBAK5>q}G#x&WWyZlxwH0K+=wS@h_kgY~bs<NZcTLw70TV)pdo0{N{EaGoQOz<%c5gRGdgCLr{wafb<
pHF=k_9A4_?saG1^keG6L?=uQZfrzY{h%9zavD(LUb%LEa3z{4t&+E)`#J3jvXvD;R<85uZp1HS#z<}>DV}{933!5Gk4Tg9%*mW?
kL<{6_sxjRzWCCQ28Uh=VTFz^ToNoiB$MRZ^Yn1QH9ZH<g=Xjd@!(d&4`1eb>h)EVItioqU_$LC8vr^OPkt(TjO;y!i-taImWbnE
SH<elB_^CjIgvcqN$Z@g?GCFgBGoJRe!2d(U<ICl_to-y!fnLVH&-sF>#bvGF94jT^VzD??vnJk*5=_jjTSJKl?ae*Q4b=M^+{T_
HW558SHCb_D;?rrd8qaOrlk<_*BCA2Z-CU(L<DPf8Z(uDp{7<{lozjU9^3qQY%>z6<^FfXo3JkQ5BRUP&HvZG-GaYDu)o|`*soju
S1M!g#*fo&!&{MW`UQ@vSI($z;>3PGio*#z4r8f$vXFomX<L!!r}3)3E(O&=iNh}Sya0`KT+E9VW7;RVw>h_+6-!9ujBR84rXdbH
>$C=5n;!%a)OQxMb*V7Y(cE)}%p=<EM7_3ZTUAq_e_wXv_hlph>mS1|(cit9zgZ&U&rsLt{qWN<v?p_Y<d=RKvj6q(2PXf1VCK(=
LzGdIM8h}?eIX%e4=9Fr#o6}Ud+;%gy|&8hp3I*>HTgnXOEueP3|&#lZ8EN(KDnx6EO%MUui*EO`@jEK=)by6{^impuz$3J`m7MF
^BwciUOTa*1hEF+M&TwEpi%5c6Lc3C*wK(Cd5%w$Lv!b4!yRPm*L$d&z)FUap{mw!y0u6TouADf)Ule)%Ic_5`aID!V`c{is_l#z
<|xkuG}<O~t`T5|;Ou<z(Vq9(b$OIo+-z}x@|mCZTPe)o=~es{xPt%fjrv#DeC%Ic^Tj@*#Mk8!aBr1L{q*=~9x;YfkujQ#eVVmu
EcZr(qZ!rZMYhEC(bly-Wq2@F8K$|cYs;#_hj{zyOyv%EBiby0jTeaYX>_MYt1Eqs@|zbma22nDIuf<|<l**OfjhC#q1&O7H8*-C
+HQtwWaT&APM6(zuqvU=T4#31k6*6MchWbt;4e{bKj|%U5ZmGd5$ifN@XM9SQcPUCysw`CWfKIwu|$vgQtF?5jp&<Fwf3n@fYuz&
UQoHj4?(9l-BN0;xkx)s6ffl!g06%Mc?D+cY!)FSP@d&qZ#}Bldg*PH!|hdv>*T0^*G#*nf;0~M!IN8fMxpCs)SB<@aw|z%MC)c1
BgBooYaE{1iCwiW$ejL!(mozRWJu^$qnQlOS8|2-hl6Q;Pp49U;ln5Gt-JB1_Ih274%YXuvzJiqou4}j`=b<8cksiXIb(4Nm-D4s
q*;y5cB@r<N`CNc_nYcWiL30(Z^!+pM}Q`R>4zJ#r%9*JVXYZ_-h+$9^nIcXHXxiXLs~sy-O*P^TOXG;J^o=`X32CxaG-)0MPzy{
m8A3u@aWlM`o)aXgk<>VI3x!3am4oO>k%W2ms*{b2yNC2gdSB|#e-7KJksywJ`vwjv1)pcGf7W$+QE)BcZSK4=l&>@?WOuykuWI2
Zy0l@;IG02<lo1X`sa-!{?!3NL^IA4YLVaQ+)AOq|CqA?`z~&^6~{$FBi$*5dg(2l1C=~`-6EN&ZJYwF+b##o%GV+qtxX<!hm7j7
1ydFmmem|q6nEPX;?=VS9K!iDyUtNU+*e`W8-j!DC>S4)KR=S{zWHr#Ce!yGg^3`f(O+IT^nY{3{;v2=&av|BcE;pR5#GvozN%Xz
KscneezCTN{0Inx#P0n7mvEJB_N0Zb^Ki_k`tX}-3Q_7Am0JREKd(BhXD4tu4NC`)CAr2F=vy<FDwXcr{qX#w$K}eVnXjuJ9Zx)&
3L3pyyM$<m#$a)ZL`y)@dA*ESnRK#qdhg(OX0%rPvLmift~p2ZmsXPw#~TH``%!U*H_SKx{2VV@53a@{dl5n0@6_qNP@3<`so85b
AKY4ZC)~(AO43l(tI7mf%^MwE-0?tfWppZ+LHC3{j}>B*v!r}a&chYUH5L@Qr@9!wu<aHLk=LoM%$XlVxI7&=(@KaF#|?Al4!+?<
=WU;~4Jr_4s&{b$<~H@!;P5!PmHHKJHlFi4CoTb9UG(SC;S(0O-EF{4;ZaBTFPA3B)_RwgRYM(3bRofvpw5FQz|Unp%tG-lLkKqR
To=%8I;~V|>c>#k{&#&;s+zJ8u=3ZuR*LqJeXddH6K>mGVc35)!TF->?apbgHLz25QwQuA289CeY?>qoU5ja(+!p7h^J`cX_P;qH
=--aocx!D6(x+a27@N(w(iE;bItc5HaQE!`rx`F^MX4Zb%(+v=we8QriTBSz;@uDZ{1lv(Mf;`_J$9fCu9GB`a(=%bG^US1<nO*e
*s8P2KRLPlQGJchbWBXFvYT3N##<%$NiJD|e?txE>YheZ|1z8qW_W8%#n8`!DYkuTt3<?9h)D3gDBRxg%h}yjB@gO)^|^XFE6R#z
vA0{6d!<*$*r%)Yr6Ur@rgF|CAoS`(;?czyksYAv9ZVftYR&MZTQOu^rsMDI?zMJA=sDa=n6}|%3HPz<wI|5$nK9wG<xHEj&=PvW
m3czUC@~feMl+W<vUE<r2cZ^!X8Oh$LZiu|A)_D`L&24mFSf{yTU-6O+wT2NFuT{`)lGh;4tG1DyXvCNfpHj%*K#iMmV}bycIzb9
Zp#o{_1dT^DfY>Q%d0E0qlfFpu`N@Cq_3Qs81R!}@Pn%6HBD>z&}?!r3jl~E#<FqypfTG~VIh0pLZqM7Jhr-P+^GsXd(YY7Q0(=w
K1pcZv)3RXs#|g@y0vXJtL~JKv?fFkCXeLkPiG6$d}mjGG0$vr)><e<w>N7Ly%%~;^);20g6KP2wMNb&*K7T;`4EH^`An~cnKbdq
d+254zS<t&DGZZqt$OK~uEPI)68}XpsK0bo8jYmJ<l3c*3f2?#^w3v74yF^ikkhun#9H|c_UGUW)29Z1zP&1xGemztPj}ClPlLyp
G1CI@Hs9c{kMXc=j;6KPUh|bFjnfakW4CWgvTQfo_3E{9nv#T3OKfV{7U{>{ka8e#G`}XXxiQzfJl-WITpwu8NiaC61J8g)!W{Sz
<QF_GK9}jN>3Db~ugjt2#6?j))35obGPA2Cxh&KdkMJcd<}dS6ZM?uzot{VY#${EB^@$};Y~KXRcgWJJmtZoW;TvY}h4f;CdWqJt
iXed3q!}=>KQoUTb(Zwtwa};(L}9(HLv@U(CgjLZzTczq+V(jE%;@+jVcqw;7X=9?Fhw|Sjz@^PU-kK4Jtv9(HaJNACtLAj=N7;t
ZBpgBe}QT2A^hNiinM@!bLI|?aC02g#r8l!KL9!#5<jS;2LR7jtHJafq4#noN#7q$&m6DwW(~Khp6ZgK9_aV$)rO?`WH@g2R@-Xi
<pC7kMwe!*MctWMPo;3~{feZ7>RMl3=yq(ZLJh_a8kwJA|Ir=jE5NI-_tf>yb?D?^FDp^$0?fe4ogEYK=8oVZV?R<$BCn%aiw`bD
wmi8qTYHvg)5dfC*c0mwdIM=X{b8grkm@0zqDW`sf_0>V9_UlDq6Ll}P2$PG(ezLDy_w$jL3U0`-db)pH0r;b3*`Ca9;N-!Q&CqO
Kj9hfwFo!s>|59I#3!H~xGg@`QyN?h(e~TqW0#^AFN|YySFfz3ebzbX!sW0$5IZ%ZfR3Qd=hJ!_8qbF1if2~<$WxtDyG}s<5rtm!
QBqrvJbeuv8J&kEj$>B8#w?QmQ*^CH&yl*;?wDHW%;UD}6|MuKB8$zL`C-)+9x>I&zugLW7?wJ(eA!)eSd#zDjR@ZNU<5=ta*GGi
XSu%D1h7`WnTk+}*n1!3;MVQD#b5oZ6^q1I5t5@381%A>9H#3uX<KW}icU=~h^S0jm0Q>tjfy@vJ2(A4zJ6(S=2)BlY~iuaI+ds*
`gk9)7Lzj$zJdpXzSiXhu!Q2HgFsWDS7#NL!u5rCHaL6M)*SNL{(&_09-=-U;9)FOX}4#(Di~SW>+sEoN3$|F%GiGSiH*BiN)G&Z
bXZT5p3**(*V&sIsu=k$&SnYG&(!-zz6+Ul&b?kgIc&q|YHK1WvJ+*!ITpv2w6fb#>5lW_q-U(ISvc??=}7msKsh}-9WB`GtNJ&+
J4g0SHQMW2rf+XoZTeYZm!25+@TDKA{VgQ|9=W%Z((Zd4-X|YulgECNe(RSrQm)UI4KSJK*!ZMg1{9UL=M!KoPShkGYbNwq@AZe=
lHKzMVwMxZKk*MnEJ)@7UaZKu`uJ{H?c<7Vt&han=#APw#q*TmKik<>#e`<O8Fcw%n(R=b$(qTXMri}MjzWI4Db%+33C7b&iB7FS
uQA0{@dvhE;!cKOz!1^KuK*;y7ulx4&S6=!oqH4)x52J$FB1jb;lqbYw1w6zo%1t&weF{8aHGEaa~*EZVPR8VU*4T+KPg;_6OAhT
ssp`txroN-!ER()Z?~B0b!oN&1842p&U4uk;p*bd)XqrOQsA0uc5vCcyIh$NuefIJ<6lXz)c;1S{iCLQ!SP7(x~cb>Pqe$WM}ubC
B?Wtr4Kc~ygcR>mz2SB1No)_buXi%2@w9TU)%OLInNhy~VVMIzy~%92FQqzA698_V(zoZ>Ue^*}gHX_6lpmV|<E-DyQ+tqD(0U8A
-FM|FjF$V#_c`cSw{TG%3-A+L-*z2#AzxM!+~Kwz@J*zBU-;<wVUg5NSxh^MzG~h4^-Xb|g!%|SBD*TL^%*0T7ZSdF^}SyrmG8YX
`w`u@?9*rCv$c2D^ubm}@$tR+lsozaDyGj%t#@{H)OIYed3vq-qg_vU%)0AKR*@2V8Say0ypY#-(GzmeeqIx;Oy6N=^uGO}XXyVi
ix<9oG&QxYR~UOJ$Tl7Ff{WL|r#Oq!tfP;w+LfD{(R;`=+h|FOpS)CBHI3=Ps&wr+Hk%1nAw2bO_ZA$z3q<i|FhIy3{B6!0P``-t
dsR@XyMAfh?_KsL;8AD;D2_p27@{+@;vE|k<MXcct7aA6;W1ZkKpVaH%wojgSN#qCcr7DJ=--KprIAOh8aAsh*!2vQhGyt}c)5hL
yF1CqZgt-;1!|S6Z0dy!f9KJ8zL@dBWH~{1Sf?8gpXcdb-FG}42RA(jB4+)xQs<y{cL^DFRh=G&BDJUR00@RQP6b)-wE2SFy}iR0
?HIot*;>?mx}Dv**<+r1up%B<8HPL0V5hI(%~V*wqulE^OYJcj8Lc(w)>rwd1sL)7d+Rphh;NJN`h{aY^gfIcv8f^7u9gpOAYQIi
E`Gx2&$SBOpG3jUC+VkN+lE`Gic@+aYhGlUsgA1Y2ct$yw9ypJvz3=ibM}-dm(w8Rd~<4`@-QD$mjjp7{MV+pFTGFR*}v5uQW#hl
X|3)!gW`ACHlAhe_1C+0{h)pKT^_o4)v#!(V-Z@Y9slywt%Lz^xN>p|H2XN0((yFbo!ettt&;J5UeESS8LBwYbTF(hrTqydg_5<3
cSfyUS#{~QhIQhYHv0Rvr+WACkplJR84TOz71`X9?sGJhkL^>L@p_&9t%*0gRG9l|x0iG2aWK7)*YJD5BBx7M^Rk5h&imfC{Ru=;
TJ7KbX*4`Mng>35Lrxa*6OmQ4&u8mCDM4yqQMGjHw4tusD=|v3y}qlxLfzM4akX8@`R})b`Jel^u){o!R?w_4#38`8?&J*F_HW(I
bk|%JqjF|-OOx5Nb2@L<ua=%xavqzMXY<$1JS5yB(vE(LW1IK(I9Wot^s|K<urY5t%%ZmFF1v$Pj^5~nu)G`(zSkEQ>=Y|S!T41N
$Nfk3W0Bwo%c2rCp}*BrV|ttQv_{d$aJ1K}up>iV2}@+L8?|6B@PoTl1%YjTb=Hy%?1q(fX*Ige=&}&*^hgCex5Z}bl)1Z0HE7O~
n$ni+y+4OAsZ05q-)mPrdWZHzJ@0yL3H7{tUS`99za))|a+1NPaI3k;gSk2nl3nzsOKah(Fg@jXO22IB=R$PixB1z(7c5c%H~lfg
$V1hV2HS7h#<{a_`GMeRV+nV9f!#b13rP-7w;SL!%2UZ1zVw;W-MxbJh+Wn$+opQrGFZw#Mwd2@!y|a$VL0K#p-G;pK^?tzs^I4t
>FuX-d?{`Z!Sv*y!+SpoVRug0CG6NmTZALOf%WZ%nO(jEZ5dN$cQ<=Tmf2hB2em{CI^&T$-0BmpXnalG>lzvz$bp5yj6!hm%<D1D
+3c(6sLYLQd^S$a^&Bz*L6u0BJ0lIaoz(){>a-8WxZkSF+~jWGedJ4%#mJ}2P1Vwn;BI|YZX9SVd;-T5#udjae~9EWa_4$*`)5<p
vm`i%DVIiY>oIFc4nT|Q>Umdg<!ks^H($eAXWS+193ZVZ;?VO6igFPD@_6Y!w|nJH+pK;!N=crf6MhL~Jx`upg8O+yEmu<<KeCIJ
<3Krk=tGySvR>+0{fIWcp)u_-^m6j6u>Jq}mkaxkk_Gw?kNMxBB=m+?v-aq)SszB826cXrTSPZEz1>5-LT2%mWL58}{+g_HPflEJ
v>1||RF|-+Y10Nk$<&N4Jb+tnVqqeTh9^hgEXpJ$qhz}Qd-cQMlb_K+S^vl`34TppZHSXwH~BSmf&JGS(SNKF!G96bKQqVs-|h55
?9<sKp54@FYP65Q<uWeDcE8EMR?T{2PHitP-1pRvW&=vAJdWLL_Da5OS-H&bMX~>C;^gUFz<S=1^7pag-zRBBDRT!1iFKl}-=6$F
skb78lTVamO^}LkLRM&VynN?sH*xL*hub=r;l>#_)$lZA`9R5$YDqcJx{}u%;x#6!a9xghdq=gKICB|cZ;V;yo24+)`_2klz~hS*
_`jmG&Hox5!v3l#`MVJdueXlSvh>5q_bulmzUiLhfYvu_R@e#pB|S(Fw^?eBJJM!wcUX&l+xUoya$sPe842g~AAnygtNMFnwiezg
oE;ofL+}RC>-G<kCL?dQIK($qS&Ct~@<Rb)qxzfzKO}b*_u$idZ?o@sGu~hAc&XtNWN2iTyrh;f@h#FV^?;us?;52;ZBd>j!e9n~
#H3})V=jiq7+ef?pAp@w#bS3dG0;=jUiQ^|wgAINX(B<RDokkw2+028!107$X=t@}7;n9?{dQhlnXG|&UOE8BS)lCG>%pSCz~)Eo
-ZaD2)5fQ^?T4%~?In5LJkj}c$i@EMd%hTId}BvFys@bGcs*7Zoh`)Iw9C_|H^L$amS;m`ZE@V4eVk9%+rGi0Uyi2D)$C`hyz}F-
L>R=+TKALoY_JgjyTG{rrUZ!js|4r|C+`s++rw5Ql?Zu%{BGd;u~@WySm_B#_gBNh*8f26!AFV-_Nw7z9tdyc)s4)?OP2uida8gJ
*O=9p>h08(!Vyrbv^O(s`aI)C#!1Hkj=LY-6LUjw##gM-0Pcn*PU@WdEqbe#2>D|qCTE(a6rD!*(aldLTao&qj0@9QHh}f^*$d_U
qcu6Y-J^y-%t-e7NTFl9k*krGa%<NfgOB?{ypmek`-b14yyl8TU8FmlFt;D8zTLC1_R-W+$=5fZ?$-Wc?`AUs)@=hSRpZJY4l>>n
7}84EEGnlv2pA9W>n6=3+!W@F85bKf-(1sHHRzzF6$@>hX$>M!L#<eX`lazkC{DFT0JSL<<Ckp~xEcenfWxD<J2Uov(z{sYYs$ao
3-gC-X3hRZe`;<o7s_Sr8{A;|sig$NK~iI}WWC_(Oyu2%H}ar-hRuoG4CP;?E$!c9@qhM~{3onH>3_ls7*=n`+Z2|OAMP6{HMrkj
A7?tmH>b8-ceiR~5yo7`nw7XqA>ZO$iOgW>7cpVB%T?~eDx-3UZS%@`y+4{G#b10k{_BfBkM){*Jgtkfw+(yPUA0TW8v(g1Prm??
m|9o1S7_twQ^(GG*TRb82j<xixuIz}bp4@_{M89mP9M#>RhxS2B?oC0#K0Wf{Mpc-M~@PON>S6l*AK&5x%?_!<yow-y|4^V=KXIi
*ZSt@T!*|FaO!K$elK9RZ5sp`UzEnH_6Qt};=SJIsXn;@=6eDpZS(%DjE_FloNB!Lkh#HQaMfsr-8kj_=#4ug!l?H6ylTJNp}KPC
rdheq<ga&o2iJQtfyJt<Op`&UpWVJp3m#5(lO=nrdqy&U!}XH(p~bMN8RM<im+b0!a-1OE;+5u=>Errs#R{+Y)}c?@=UH*`2fwN{
I)B%y{UO8O2`WMU`u@H7hrei~zDVBFX6*!T>a$TZy=<a(;lSXvyhI<1dnBJ`6+)$6cf13L2Ut9GZl}%FzTQ{elXA9ig7m~MWp!xT
9&pe=&)?(p$|0-4d)U)j-icxz7xpT4lU%V|sB?QXKFlQV;CLErpDE8PjWxI2ZXlwLClG*`vH5t9&w<_AWAS}<_+H<jCXFA)3UJE!
b3&CGSYmnavZGDG+6GPHtXv;XR-LD-cwdAy<L~lv?%<-*w)p9ObXm3~z?BE{C;sfWcJT<oz=~zq52??QJl5Y(_AVP&&$F||Ah2?+
RqTeDj~Zc^MTMHz>{%Zpnf-XRWTvyXHjj?ifg2{mejqFz<ld1>TYiF};~3!z^&_SU+$@Mk4_o!evst@c6RQnOXfCKVlgwJF*nqL;
mui;tigq!mey{!Rd$pg-F<+gbz-jJEjmo{V^xI~=HW3@<5k6Tj!KU>VwcT%)SNFcBesJ%txc7wqI8C7GzV`FZz?GCsR(3Vy-2q+l
)&N;E_ql`3MtwdEt!tXp8Y+W3QdIQU`<nB)Ca6~`xWi<?rq_)k4$6$#nl<<Kk!X6yRWdVNY5!O+t|g-#7&AZ|s!HZ<N{N?qYwt3i
9PK_=^EOaB18^S9&@Z&V|No4=X|uA}wl(-$44V)QZ_qb^q9CXU3Ic*qRe~L$h@gla>Tj=|&y#si<~g_STVM8v9kE^8wdNdijMa?!
U|xRs9U}cEzi%h~GK_GWp2c0?a`8vwzKT)BQC>tJt9DaxKtx^-zBfkHSO{#d<KBJnhB<$8B<D%?3ZY~;@AWkjCtt&wkB=i-nArNM
XV*e!e$^ekyxN@U^RNN-=jy#`q%4T_!e)_qkK`u9_5?C+6?`Y$vldD})k1psgShVEl7W?@pd3D&;5ivFX7yAl6I|ccxxTmBz^m-u
cs!!KJzIzwdZcfSTCP5zva$M*iVz(g$(<$1p5F4WuZ;~A+tg3H1Gyt7t=lQDs)n6GE4+>Gi>2TnK1y$DF8mgNo1K88LM`u~FY{ZM
e+J+zz!LK8To<XEKy;ElK$1Wjc5^f1umBdB=re1UE4K(Y*N@|gXovCciU(UN!UkM+EhT&Q#M)$b&glCTxvv#WoF6{mGSVjdQkWmH
0o6nj$%U82;jCnMl?z*PnP<xbplWsn)L{=5a*<7{<yG-!E(eazxK6xKgOBn<IrguDtZ$%g^)hLGv?-vL2fL4hJ&?PJCB~g#EA#G<
9bZ$;uWu$L2l|=9Q+MK;@OiN5rm`0pu|Myeh3le__9tb9pt*-0_R1RJlilcO&#iIIekB;1!sobtjDy8+C(cHPpypM#-;*J&3h*2D
%&B%6Y-?wff7Nbvcr)-cZZW(qx*u{i0avfH`+Wm@A$-jAZe7Z1Lu(#B7xrTsc~FC=FBnqor_al(T{50Uq1KZz*o2}DO$B~=N!XEw
kDfE9iD9+Qt;766P4-XgFc|t@J6Zm=Kwd?#GyJSdU!eao(HGhEwqqMhBK_SiKzRrqej@x^_m|7_i3y2@*}oa-r5}NoQl3;iv+@Rq
+AfWxiWb3QTf(bTA6sA0w9kC>@e?ns4kuJ0m?ZXh5ItbfBFUnBD(&@dOz(*Pkdt0Zz=G5Hxwc%ivg=6H!eNtEFF)D+16Bus^Frr6
0MpjCH8P&ru3Ld;@~*u;RGd3C{(@1sOogEpXvyjckBjeBQkCO#_pl?#w!m_IJE%>K1WCyI=7nO-Vqf`KJ3pNSLH9i<P(JrHcKEua
qEOp}(9ExV<)F1I#k<+$C<GpCTMr&}h}&#B#{Jb5c=BTQX)OAn%EscFphy0l-wg|DGboKnw|S9tElZk&<{^Z8<`sCbC!S#s?~8c@
ymUw0wp-);>2V?<NKKStyW;yTs3f6_G*VIKN_C`4nMrQkZt}vx#|jQJV!`fV+&7PHOKn1!`z75QEDrq7qtwTn&MZ1n6|+gd>f@Nr
^ovxs?(J>W0SX-?<~4KJEZD7iUcY|CUpW(iv%i3GAbt8<p~{#;A+)=HSU6muQbsl)eTRlhZ@i9H!IDr|4ZQ?V!*M8KU3&G|_^b5I
5S3N~aJqgSF6-H&Hs);Ww(Ejq_(I1<Wo143kkI*JVcYR1@%}uH-&n7I3d!2H9i-h&sdCT)`@vu(B8d0x4>PLtC_VnovAJKdOZ?>k
`S-`wzwX}stvjHX(#xkbn_P@fpot^qBB3ArbNu5ib@8T_vNWU|?wZr^9gQ=OsoQYCaP`<vepqe1eRW;C+gqn)TONeD*UQw4Ek?FF
)M%%(Q>~irEo~xFD=UyToXE#_J8WjI3;qe1v5^BqQs_XrWhTdLcbzr$iPlf`^Wgk|TKa>CqGQS|7yT{um<3Th)y^i1RCf7hD@9Ra
Sg7Vv1s+VFZOCG8MB6=PYa<WXnH)#YNn^vmtWn(+w8?=s&hck0*824*IP7D2Bg`KgvwZfcIny{ie!_=k^RRRw6t0{h-1)!>oNdDL
;S+4+(Nby^OCt@*YB_i3%8`_G6HP;|{puH|BW?HTtIP%hrIG8>jKNFekf?b47KFdWVmCGVO?GTAA7ZUTZ#F{v-fT;~jt6GyXgM=w
;|UycL{B%}WAE;Nk)UzV7VS@G8VC(0hVK)xV#<?kd6wq2M-sVrC7CWKmp<y`Qk5Myk~ppx&FX$%+MeihaSpoa9{nQW84tfKh*QI3
^Y<=c|5s4_ch|7Lzm`M)c~*A<_0>+vIt?!mY~q#yKz@JZpLiICyV~QaKUe<wnJzoiIa29=EiY%0ap}tCfa6%zmvQJhz_|19Ch&=_
I*mQq8epSVxk%xZk|7g^l^tr#ByV!r)SV`q+7ry8Da2QrrLVYx<9m+^(3aW;KJ~;M51zTcq1MOAmcb*Zd{1yol-fSPFNrfRu9Nru
H1f%98w~WCIaj-WSX;{lwt03g3bAUmz%p`pN)`GUt%2n^nDjoFbG+C1w54SQ^HJysrn_uOX#Nm;_FP4xxV<>&tR;+|YWrZB8h@E?
assDUKKMFxfpfB#_VYK1^=iUpj~xw1o-zo#9F}Rj-0!5sx~{!?waX#xXp1#UH{=xs#{~>%X}>kz{a{fxZH(2==qOdjGb;s{&gKp+
!OF~Z8HD>GVsGrOJc=^Xynqi&yucS3gYqfuA-xAzX<>rcmEL6#V|&DQ3GVstZ02IGG1R)Cb>Rmk1~_-v#o+*)pOZ{G=3PI{iKUf)
%`Rs-<{|Z-TU!`VzA-HwulHEczN4R{Mn7V%NH*8jE0{txe}a|_<bEYQaiyuqaO=YCdV<sSm$j{R@D4Nm%>t$6E-C7_T4@&PDRLUA
bblPEe07DL7SWpj;aI|Ix~p>bb-Zt{Zg@&ex8!<vlExFrq|*Mn53n}`?rrR8XauU!IHA?q1)Ox`^6dA)5C3bo0Q#^00m!g_b(0qQ
f7yL~HioqpP^RY$2gm!jG{r{Hd(`s3{-Lz@nrA_7R0e0VKHbB!rDdHfRxw(Ymc%ZMPxoaI?y0Eg^joLhxZD4}E>?7PuXEkGydfkT
JG-pWifY?6aXD-vw*fTAZ#ZpEHkD7W09T`GZ<>~xM*7|Ivf<qM-kF^+^^=TwA6h26Rx+PT?@pVvPe{@leS;xFK@**y`_8>iwVm0C
a`Q_tYte}u3dEqnYxosbU*m%FE`l-2D}e`|M@Wb2v7MU$dw#zk)cwUW3&8MGJLE3}0v6lZ4sQZCW|Eh;`G97#;|gqG0|)X)(SuSW
t9`eQ^qzLWrxbY1M#N9eF>WmbY<#ok^Y~TSUB}4b#Vu?PKUJ-1clJ`JOFgG{)Vs01e2LSkx$5>LI_rHn@*ND~H)52mA3n1&`-CPB
<hw@Ov|W|3dHZ=Sgm~nQYITgB-Q#NT81=#3>B7-n;UE+XZKtB|M^^17;YAi)YBT#`7$fz&_V&~LMyR@EQB(QXc<F!2zumWlfA*&S
dr17@>-VqPrrHOioMwYcG<ad*RcJMDQ&_KpGiakszWZ<1u#iICsGvH>Mv0R<_x%t8>{U^*IHJ}lyH~=JM+n`5zkd7o*n>Zf!_nWS
E&totM<$lOEuS<gpiqr_ZbW$4v$lVXEkW3!dCG5nqh5PU(={Sota-(BLUK54P%(+7Jp_Cs)@s;Z{u*}pXA=C!E9bv8Qb{(FQl}jb
U+wVl<m@QM8U&XKht~*l+U2Jw!_2Jc2qgI$KUQnmxqo{}rs&uF<JEsN+}=2=)sd<wvi@?hnvEG~!qNw*`9?jbHcda%WIcvfL*#^h
?!BfbOS?A$4;22}5@dneDyQKLC5+MlYZG7+mG4N^x?VEWS^eN4NkCJkeFFJ`y2Q+3M~)Y}itXIOLw!|4s1E0<MloBh=P{7uVkxPY
O0N_Ms;?MDcghzO#zoaTxxl2r`XeIPj5{k<KUB1KN2#<9l|91q-#P)#8v?K#Hjw!ODG{DKST$Z?)+kv(T&7WC`o@MTVO{g{G@IzQ
Fb1SL2}>Nk`A+a-bJ&$vpLD&3`oQ~IZK%hob0Mpzuk2Dcv#<hX2rt)*(!nj0aU(XE`lxQ??c;&*8V5uR!y5{g@)~l`HJugkV<+Fo
uMs*Xk;k~i^h$!#3dmRGCP)-FS$s-PX>B*&Am5{jvUOo`sjl|km<=Hq^I&(?aHzBv7=KAx0=5Hn-sFn>nN1plKiZ7gQde4-)X~OD
Qzk7fb^Ft3ujd+Z5E`L^X6s6w>q09<!ahWm?Z=@MocG<=)nUrIqDbFTweA$u`o8Lw^==w>8+My->rHb8lkv@4nq_^<I<0q-Rx<s7
J131W+!mPC!{c_HyG^`F^F^^5-u>opL!;537PJ3p<%5C$WSivm#I8T+ynYz;*EKp&x?o?aZd>2AUSQAqOcqPf<iPxZWeUP^3p{Ve
72aH)!yi6veJs^|gYP2cw!huu#6Nvs{wEJ1>fZ*=L2Ss$F7!sJH*}UImOmC3@n*JPLG`^4IxWB2{q>>aKR*=zv+>j4-wgh7Z1gWr
I$wPZg~6Ad;+6NR+yX1y7>013qD1qK=zshOxN>caCOq-n9H{fQs;|bbSGfo0+em$jvfte4c$^-qj-a+Gu|F=-XQjk}v3fN2HF;+4
Mb{r;nqKpxDM&(=E#;(FnJzq$x0-l$Jv^=$X4j<N{r3Fv;daaKvV%qaLqxpmud-+4TbN_ltXP8@&<62u(|5UsHiPo<he9|m-)_h+
L{Njx7Rh9MgYn+y8BQNh1f=_&+u_!&q`!MvOMmK#|D5MP%wGO&fu+)*&&zEpy+Idf2TCXLj{94wlL>u4s-N*j_gZ6*+@?U+_a4s%
Vav}qi!C|Y54)RWwukG6w!(nzb$&1_MgWHm@jAuAQh6CwA#Y^L&lzy3?45je1fwpGr&G}ngCCWZ>JJ-6?O3bEG!OlxRiCT<@x(B3
?h?)!N8i!1aPS^3&SA3jh9Zbd*L$=4UPWTsr1lCz-XZ&S&Sso^YtLUI-n_2R-rK2RhPyg3s@{rTQJtyG>BA}`9I1A+^pQuL`>!a-
ioUp*$+ej~>&)d-^?^&D9!<fDHn{h?#a%1}{Jivs#nZ@zCUZcyMK{io<d5zWMW<a_8h8FND;QV(Vqds1DMlA(+dg9u;<mB_qCYno
RdnYcVb$iUelg@g-b%_=-NUqtToso`srNPj3D_A@*lv$}DXV!`qsrR&QagZB`}kIa$0P=|P3sWKFX(gaMnoG~E|VZCz0+Q0>7dZ?
z6IBZ=-YySt-AbY+nj%|bmV_5xe58DX$EkWQO-cQP*7QzWTW!aJ*NZQ$*x#J6rWz%n6)0}cTQI%4oY(ssMx<BH%)$RP-B0&wEulD
{BNeNtFF3Z2Jb&iU8yH31pb9Hdac8}hwG4be5L+HnOf;~T>3=kI?44*U47o`((Bp2Us(^CEyEX32^3nWr*CWA5?tfw#fVi8(d<42
mRwMFJUdpB>R##0gKq_B>27l~{=B=+PMRU_YaIqlbA?@Emnao-Chr4PcXq$6cV^W98q4L)Z_EqEE>HN#-Gshyvyof474|x*X-OWK
$mz2i@;v&rHd}74u>@Z`)b5Uu=kt9TLVnnF$9{jw<^W0~jCi{h^5!gXE^fcpS84R4HZIc4Q}4vOB-@va95vH+YxndaS=iWs?HwZH
Bjx=<xO$HOXeYNAdekR%W{g*;PtSmWbZ=*w`6Cy~*rBU@{9%83sb5~wt)nR;Gae?#?X}_yrgDwQ6R~$<VCl~|rKO3Bn(p2^{H<E)
92bD-2F_u^eE|M~`jyjc7ab0T)J49)^6++$>16WZ#a6gU>?gGpPJ3tFK}VgdL|vy&SO+YvhMX?SX!4$~A!i~_gi!6i7WyY@sxjIt
myp@VW>JWPV0+v43{54RsIS_6d0=Gg+pE@!_hXf{I)u>yn?Q4U3%iV3As!!N0Nu*Wj~0RV28SZK-dpH=*LBNT%cl38W|`d<(mWWf
MfbL#4uq9k`(31~&fISiD))r>!Gp~Qm6y@05yECNs>ywmZ{*F%nHfiFo0+~K+pTGO+0lx7(cI_Ma+k5<GN8xIX$Kzo6;0s3LVEhA
Jp}k~_3&SJoRf`Q)i3Q1C@2fBTk12~YgSTvHi?bI!+h0>@M`q(;TKc2F}`>>W#lF(H!kWiiY-0A6V;zDD$M1)$4POr;1fkI4wd8Q
X!|17Wna>c@UXT@Jzsl3P%o9~D)B(*Dt7%BF+^k#8+@7TN3<VUR=pUi7=lnAwpQESahIqL+;Y!K{d8WK&pT+!g&pe;LK+R(8>G8S
cs$yAcm-MC&NT!0X2eOlJ)t0~Rwz_RsLD6lw{keE)YMxIu8Q*&5KQ&$GeJfiEzHd}d#j+`T_8NqH@Wr=9A`HNm=<nYPH(WP%J<Xj
K|+foS!jpW;sLTX$w`JIL(qFC{_w$;`d&4(V!3$B7-KY-+c(kw(YcMW#yGw9*ZN^URnesU`mW6R^-X4CoiyB(+DWE{a%dof8>n?J
(-$7JUWtj{hG^~gt5W6HqQU=#{tr7O_&;wmfAAHq-#T0G%eJ43SqXhNm}!Xs7v)8%C}6#la#A0hrL;8b#u;*D9zf0aZfm0DElIv*
-aq$wR?!Nd?e1aT#7@@;_NN7ogVjwQKe%o1R9|Uze#k~&WJ8stbmE-d%MlvGb}`vtut<ES!^MDQ%7*y));7H_5G}Dtj}m&?);j*P
s+N_(I81U;c0TLZbJunUUrP_2U2>{#Z{;_{pNSwVX|Khl{gIIq71bu@BQ@d&QpEBY&2~e$FVGJD9{U&=gYux5o)55{?<89lixm73
E#ajkB8R>|Yn84X@<+}_;NbZBS>aC#*w5}K&#2>jwz;(H%A8A!ZHM4TxI~j?*C3|){74%-HTUI_-3xp9tC&u_$Misc`r!nW>}GIE
E|)>GHkkq``+Dz0g!~~gZ5&IhJeKV$-o(|Vj_J;f`nJn9Dj!Y`+W1@BP2kbE7Seo|7)K|siwesZPZBL^Qj_xMnYwHJ_`|+QhzfQp
6-K5kJ;1KEXPftvZ@SgVk6=xs1oNA*OApc&*5t;JcUgN7Z;I>d%)Vomj~W`(*P3O1k{o}&X;J|y^ZRgXf+F@U2V3LBoxHE%^Tqik
l5ccGz@m+>`@L)~6vZrHj$)K!_`D*=mCtIk8vSTQzPM%aoN0%{C#DH!>NWeK?DGvSN2wNNC2~^jttwAyznL(X^}aQlkDP8#E8p51
_ib_W$iIz89N#E+hDWqj`NKv{?C2!{tuh-vK8(q48;JdH$m7E^M84Z#YwWk)m=_e%$RWv%CiCUOMFIA7I+XAX12@F?A(rWu3Zzai
#`I2fL!7F9)ta>r$hTLm+VA&W>My47lP~`%i~pT0AeEJ>2^PifHwzxCxhTA^J2&p_3a>Y0Rc4qmU@vQB;Mh^<2zz+0y|z&O_2~AL
jz0OBBkIA2?8(C>F1^vL)w2$MB>rALunbM?bA79AE$S6Y>mFU+)M7+8a-Um+yg#7J>s*;l`lWT2`QSxvwXcP&L0>2TVLg5FtwezG
rQRQMeL5NQp9s0m;Fuh1vlGz2W{nAcH_Y91O{-)VU*>F-e|!llZC+4m0hXsCbSIBsW#-jIGFbK>5@^3o!GZ5Ia8T9jE*-avtkc=d
jQyQ`&T5B-EWh*Ly=G_sJMR45G4KBe?yz6)U%1m|ZBzaKz#TBN;KTd$Z@44w&93}!xWiSer@j5GLbmc9dXC#%#-rCJ2w3RVJ;FD{
>cG;l`5gsey#@7xlUB1TO?(#{0^6uh3FCCZ3E=J^TmP5{t8taM^qM21!(}|_ph1V;J7g`lS`mgS=XGuDMdJ%^T8S}6YU>$z$aw5V
(A&3F_?*Jf?ac(N^{DlrBqvj<H=ncK`;wUK$(=F=;TsOQHdo<d%uZ{0$@}aV<YBzobt)!^oJBHR^jE@*6iTHGG2v6<H){vopG5Cr
_1W!<vW5-%a+6OByfGpS4b3#a&YF#;I!+Y=t9Nw1jot3_`a0QH*wJS*V}&WI@p<?M9-bc>@bar>6)=S6K0ydV9voOKSR(O~jy`=+
Qp0rFQ{~FKWH891crN()ZV<23KrPfCjM{fYs4l0>aI>j&an>YK$jfeJe~}&{;0NT8n|L4PRD9ds2k9n(Tc&t8V}gR*=T!y@o1LzW
wC|1DrrxO60cJS`xAN!#u$?i&!p5?9{x<kA5%c$9=U5*r<;gnD%M6RC4py2Ev8YBbYYnF;?X{Y$tV_t(Zlv80Kd*4XZnSyyGmZ$C
Yrie5Kawz+UV692YZ=Pm`U{RZW&s$A+i+Yxxu1^hd3_A?c4ag-VW5y{{90LWoI2T`$o=x;_(t%TzpbHP`WPoF5El8>8+^~r{&--Y
ovE;VOQQRjC6vqdnOQr;ye#zw-ARw}V3As{B7NVOX>uHt5h&}Lqu2PbkjLU0m@TKG_UK>ltttB^>heH1BH0>v7D@`nt&7}0GFG>)
K?N`jsS-3lsZT7sFuTDEyACni%6{df_UCEIf9^8=0cU@Mv@gJ~);$HhWk{=B&t{}kDX1|<?yqiR_nw4nz=Wpd4$$XYgj}yTOli(V
8yUS%yb|0e^I|@_t&f*1+52Cgd#Qc!y;aZnMbnw%4HZ-%_mqMJHhW0KDtx_P(Pl));#a`6F>JS)X85u^_Bb_;4Fp@o!R;hMpH}m9
<-wY`zB#-0sBzyYkEa`-<z<Xr>+;=yjz9o2s$D&LE8Yy#p>2gd2{a2bx@-tNVtA^4ZVh(D?!}6DF^wOlk=0%=-w<)LR5sFti(7)E
0fW-LxMH;3k*BLgcuHJs-AF;gD%H$n+G}*DitvS|`t_A=$YGFS-<AWgFGzA>9IfN#p?q^V_`K<&HjGWSLKR!dF5^<NlU(Jg&@!*;
@F))<<CHz8tF1RlHbAnd9MVrT_!JGRT{^v{k8D<WtGlDI+YYHd#kD!}srFnvCAy2dTNgaaj}!k|34?}^k@BFIHo90fepbkGRNC4(
kY=N$cO23p@hJ7^@A2}y(fpv%=Je(L_XR5b&+<n8HsAP%qbc^!`}O2YydQ>-%g+B{DfKP+?q$|%k}giIyVKdnYJ*k=ml6vBjnig$
s}hjZOv=+pXV>bJ*hu1!PDKaCaecHPSl>e!F9rE&x_Dy!7rrXjjJqz~&egWnI-Oo?fQR{DLp=9vT)&;ynvSX=JGaMLjl1Juj7?_`
i%Q;`={=hw879o;ZX2)9YGaC;&6~r0D1f1$$+AO7-?|eK1?HgDcp$w(AQ|=a60tFd20iRX<{2Z-tLBrg6Vbi72q*97(x`vxy-;Qj
-KIjr_J|j@yZE6GIZAJxxK4st2+L$_d)<1zl-0QwpU2}=>ZRc!yd1EvSL+yM#Cq&MOM4hdBG+yJNu4betrtjhRSM{Vf@f=JCu^(5
+2>zpvD}6AE$&YS6RnTrr`;jHFZa%C8CWQ3;Tf@B8ua!1IL*Bi{HFaNFUR&zQR>~Jy0oOb@>JV;D-!LodvE)pRbKAk)`BaTeQ9><
pO%H<7*y$7yCHh&fXgyndhX8sWk$DW8d~2Uwmt%yb^5WNe$6$~l{>|J=<J3;l{;>7_oKtN_=p3$ANihi7$Qx^C1vscfix|V58rDy
&t>a}VHy1CrgzFEH+n7d!FMq}`B3!L&h1YsM1}1S2X(TPzo#)Uyua$!;)kgTO~xOw>-2M|!>CUKa8Zee(W+VPP}$NwjSdghf;C7z
?Uy4TWjkWpiQD`0`Y^xl@Lsb#g^5Vv?B-;q|8{pV{?QK^{5!TG|BY?OW=&mpF+V-8$5R-++)jdReV7f(uAu2q&(^P=2ONk-`SM;b
&^=yHZY?`g&*BSJj!XLjUtbm@{l1Sd|MSl8Zx^<IfGPFgf;hum76dhy-3&SPCKA~Ex;&Ewm|D}U_07NSo7fiM8LBAyBu4rMK@T~b
)zIG9*6C$_d{-hso+dO2OpkYq|1!fpQtkx6rF8{({XS2^hS<Q%B6eu?-qT2U-!{`Z8VV$&lfz41D?SfYMqRlC8tK4k9pO$GTtc@p
Ds?)8h$jMb$Nf|gbI@0B(g-_N^kCvDG#b)*Z}pmypX;uxY-63O?L369^s(<#DU~oAU0H<Xvd3&~F4}HQzbRP?WuSbuitxeC-ao26
KH0rP@Cw$;=>_9M`g$ah)+kz)_A{A6?#tdbAlaFSFei2oY>zRcimTFFzCVQ@QAydrdHyC8N(%ipGkKc3&c<`CJKI1<i+1u;sfA7Z
1`x<<v}4Ct3z$<~Mp!vCh*8HRu9t2e1YXoTGxNsEKI$jxGYqW*+x&e3YyNNdp#HYYe!BeXABV5UZ0qR6eI(jc?$v3r0KNO*aU-Bd
<0ywT3T#SuH|1{8GT9^EuvR*kN9E?Q^eR8e<-Oi^U!Qph7xh*12MlBuEWz)4QvPH6N&*F8JsIzyHugS0mxI}twy5DBURNA~^kHMO
C8<h@TIKz4yf|Oacd_m~mD^YH)_~k~yYuX@+>AHCeFTl`RynCt+p{o&jWxJroYe>^<>DCkDlhVG)op(JNH%209nTA_+9M|oO|w@y
FLi52!1KlNS!t$ySS&X$FOj|GiJX$%M*8iKQhIPx+k_sP^Uzv(pWqG^AxbH+u45D>j-1#2*{D#4Fp-+&8|qE)VUIhNid}UR%Jsp$
Pt?zX)_ER5wTKx&Z0%p|-l|D)D9bObnR-~D_{BP?`C>4l*fWxjjaGLj4ygmRY<)VsD+_i4=ACDC#=IZLS#zbYn|2IEb;aIqvOs1Y
zSZ`2hqM$o&|O@9&{&&TxNhZOqOX?RTpu8O)~uFryKlCLYl3VZ%XA^DB-)<0t_=dL1>)o(`Ggm?>{MtSZob;qAIHTaq~#xK-whs1
M%^@Xx7?ZwYkJwR!_)X??XJdzRz3PkEj9?SsjP6!=#+YKc5n8$Zg86AF=Xca8Yl+3er3>rt2Gz*2Ap+dc~-6meC{5)tAmGBa20vu
!J<#OR=AgZox)ZRwJE40OuV3M6m%!`GhZk*{L-CbN*T*x@wP<FIeLF02k3WmZ|l!JXX5vn#@|5@|JRvD@^uaU8L)Wp!88S3`q+7O
@3pRKjNw7vn6ccPg9T)L;C5vY7!Hn3j#|QcoIbF(mckG^Opx9u>5^08-ix>z+0%BAWWFzI`|dS5(=)PE>Tcbg)zs&Gom{Wg2J<7a
=g!RCw`i&^wHp<LQ?z~e85s&`mPf-?sbf*+3}`)x@<ho6vf@@T<$>u*rbEKvDgdR;sNt+G&Q0`<Zas|7!0J|h&apE$8sX@(s|3<E
x!xc)d$^~=eEfQ8QvCo&y>e!EdLzxPOE<~FuyS>zBhC*^==xx4jCh+hq8^m3ApTo6jTg{)7M1mcxt+y2X*MR?$G&9w!FpQ%0k1m?
&OoFxqs7zg3}F=BEKy+(ti)qza;P3LsV^(J?W=v6u9lrsqk93*#7&^8s){N}wfm{AkwF_7Roaf99fC>sRPXX^lJZz-6=j}Y-F<d>
g-|Qjc%HZR=FjiE;9a!4cjDG;r`&iy?I_{+-e^tKxf8gWIbvEfVS7gB&9?IKO6xA)Tx=snQOZH(vSeFtV!^8nj_*kDxQEmWvcs7P
?VDwhisr2&Yqqw%?gKNR6*wPW=gVr1AN07WGMV2tI12IV<A4v4(KTC$ArT(d_z8iTfk+;JDmh3&epRQPC-cKK(cG+_2al@GY>~pc
16=E26|?l%m{tj_lKAL(eD8Lhbhj3ewiZ?we6(_@Q(RI-^Of6eGF&F7X4frQjDD%j7x8hp^n>dbx~ST)7bYLkXo<x2YKz=CD;x0i
)NIiDv(#80rxP})!(<40!w=a7=x*-=Q|-;uZ-E14VIW-d-ghpJD!G?9Lr>Ybw&-IL(0FvbV{*a<>JM(HeU01PTxM`W%fTL3>FvO%
(c=r%cz(~lln#Y2GjA*B7W+ykXJshWfRl7=9lK}V-t_<kYQlGF*+ypIg`Aq(hc)OEL03EvD6w+J7=&)FrVah^@wj?u52lTF{7DY-
d8J9^sUFHsQ;gFKIOtI)V!$S?b4lfwN%y*py)$qyhgJWq$oXz}+UrMZx|mNFsCUZ!VtDC|^GzV|v=JTp$xIn)2mJ^KN#Z7z>ou^u
H(fAwfGxqesFD_dE5P}f9a(~The&Dn_+Bq{QKCwx%b>bn*T}N3nmJpEQ8+!<Hh{^ZaNYjS-FY~Ctoqwseqy_!T$_l^Oh(Xb#W8FD
&~%~L!|JGgPS?L+Xz{DMV*fPS`}dR8=wTm<rv<Yng5XAp-$DLtNY16sNo0Ib3Tn{!WVXjx_)5~pZ1=)n$I|kL;y^6hp40uTSh*u!
{hZc#0KN=J6(;kNPz;63)t!V+Jj@1drT*R6s+1AHA@3fcMN@O!R-O4m^`-9g-D9VZ&F460Os`2Hai!-){UX>7b^6v-{G?vkw)vfc
zQvOcexhjwgV_xjeV0_Y;xFUYy)6f!w@N1i%lh1nZgb?MW6~QvcKbH{0T*xM(;%<DBmvr?F%YfzNnN|rSX^!K>qNz-H)$HJrM4h?
F!&SDElQb{+Az_S`s33QJ+h4+Glp;os8d?^86%o}U&GwAo9w}b|D9kJsk&d8@Ca;Isl#x6&GXmdNDL))gqAlpaJbHf`n4O`R{ArE
{bR1YrH*pqUgPIa#XPTrX@BYNDsHkJ@%JHlid)`H-Pje@{!zqy|MlEC_Ov=*_6FUJ=ov3xSD5hA1^3T&XE>@}r*`vnxRN)+)?4m`
it=Jm-msB<HkASU2%FCh+M3Tk9^@PJ#tTHCAE$>FP*=e!bJ}nFOR2_$LQBqjQD1nK$9&dH>woNCN%VN#wr-qr7&;g;A78b2bE&xX
&qv;X0lSx<58$MJy;q0sB~_{gpAw-Kr`iJ{K_Mz(&H6ztoE;t3@+~5izc7T;rPuPN@L~L(9s$hQw!yD|V^Il`_haN*hTGFdFMHwR
G14i4XutMZPk+U+{imdW|AQi;|2n{R7t}|o2~vC+9<9A-ETU((jkQfBIE5H3BVv(K`9@hvS8%lWqi5=FLr9gHi^Q!`v)79Z9Gz?c
)Y*M{?56}R`(|EPu`Jps6yRww!tUDodW~@p2=ywkJ9?%v8Gwl=f8W!L3c|HuxwBCvbOyKU_N=Yv!z1R5PB{;h8S5>teQkHNU;IqR
4fny_i|GN$)~VEDZzs7OFN<-LF(z^QmA?AleUN!AgV;;@QnjmT0exA>dV6E-+?1}EB3Ng;x&qVg%`$()+(s+O1A;Ez-hPJ7Ci%D$
!iObvy`5^3NY<)$XL`59L2cR`S34UV8ho)=aryQLlvp_KBB?GWjMyV+Da)-XJN78#nKZ~Pz@?kVX}6O(Z?2S-C!X%!K7|e^(sJaQ
Jo}|vY1%=^0ie?@EQ~aRJwrD*=nab@{EcBaIt!-zx<t2tV1&`+)rt;BAnRZE<*MH~=>qpMI#r><SlcrBd#~F0>k8a&@d*EYssDD_
N8PLIh;30|?joUCl*&N=ac!AmO~;0Huj{6@9k3M5%_Ai){ay7~;r&{(-|K0@vP+IvOKY^7o#I>dsE%XiJ`S0D=cdO@&lhkKMqA6h
6osDm*we9c^s3N#f1;P!S=j1OX{Kg(rnMyy{P}f)(qI_c_&Xd*YhZjN9>LM!sFDOFs)wXb-re?$ynXYJNx$|Gs-sFDF5_9B|Iv0=
#^s2kZj}g+8&}@0)rfhX-8nOPJZZaw5%z$ShkU)XGAqAE-tH=H@~s<3u;YEM_uGZOw_Rgj*$LYo0iU)yX;RU&aoFC<^31~YF=iFc
<hn%BqVW_pQ(W`?hsrNZuiC60ngsMy+WOVF+hH%U#X!zsHrxeV@4bW#`F#YK+C;{A>={nqp9Qdq0s70B2RlLQ>nWjcF6V8ssf585
$uqbSo7YY2;xbJfx3)~X=VhIBK&_V2_9g_|->sqkum6MH`Jc~S-u$6xDYx*u_vx2cGX3KfoM~m`UjBlb`PD-K_}yvh|NfsWWQl*X
kWB%IdN)nE<_hod#;g_y*1Xj0IUcp&Gw5tlPrR^Gx)vyg8ei+>we<}8QnMyT9pFJL`=r|%a=L);>JzGS|Iv!ZEv=kq46i*#pDIIl
z7v|?0`Sy13t?5q8t2bE@7_9kt{ol|eT+lz*|mz<^e!?3`#bES(x_Jtc6YG&>M!{G`{w-r^M5cD|2;JanmrWFx(s)Omyt$mJggLr
S59Bm_Vi_aO7Fj>X8Aw(BLAzGBJr<l_(-S}00uj9dv!8)eg$8ZNB*3K1{^lLG>B>IJ^E3aGvthE>h7(Pr}w1Loz}T5Dr5OxhQD6>
J0<1r8XJi<N_d~;j6I1kDDRIvp4V2J%%i<Kk6jE}J;Z3e6s65>)uN!f8N+13GHaCZ4AeXwug2h;v}QA#T5nc|^JJ-<X!kmBk81U~
$e;l#1+#z|@3*J-Dh&$%GJ_UWyXCitK}*GXg^}H*KXWr|=QXxpAq2D6!~nj(Ex+A=S$_XELx%q{PD1|L7)o`v1hGhj{dP<B{=MBE
2K{&Az~7A%Px540TW=?W28lm}*>$9m>2?l)wQ?yf8KdK-0Mq0?ATE*fa*|uHVHl$3AXqnVK6luD)$sy*FlnQ@I7IzLHAYkBdV$}e
6x%hk1NyPzFBVee!T*5%dwS|yAXnVvi}CB<Tm7^3`0xEL<ae`3^!J|eUk|5^=exigwYJYC%eR++n--`Q@3|zthC0{b78jVz<-Ak-
3?iC*)y>GgZ1%J;8!cyjn8|9za%wdhkqP*V_E6n&t(Jm4DfE=E=0og2E|HTJLaUa**LlfP;11gWcxdU~vK=P2R;kaCg*C|2P7nV2
>2c|Fll3f^Xfy_aHX9NH5kX(FD*DY2Lj-g)h=Hz_L!D(7?N4p_EA%%DNr7Hig6LOoRDE-)cWdruez0A?UX%WF@KvJ}9_C8_EVF5y
0pi5DoZ*L*^IM3LfE7*pxw-OLdxSTo_t)qy2pMRb07>Po(S!M^TgOMycrT7&aI7tM<$g2Ur8jHj)Oatldfn6QDs7(q4+V|R1w;-F
YrSmTIA(WTmNk{$%cR^R_%Cpfk+W%>R6e>j>G>mGQCnX}EE5{Or-#Pfv8>AQ*t#zdSTd_sx&!1w-h-A~<A}pgF`Fs^`?`;x(+tJ3
x}t3Qy%)?x-V}~kjb6n%>7B;&yt*^ITs<fBMqfea&gEA$tpDotiT~YllKRVX68n9h^nA4rMH+e{zaN+JaB-;5*q^1vVqmmflkxuS
BXLB->-kmmnR>N<<L;{qN94mr)avH^B-u{c%lB}wJ$9d!;?b90Ap>vg*h6{C%Nlaq>HVxyEsE<^i4w9m<qxkw>2XFhL&U}pOCiTn
GZXAIxt$@&>AW#6O_%uP1`qD*oJP{qda@cRWu)u;C=htRoK3N`b?^0q`sY?x)=yARJV3f#IrRFjl$)ur>V0*p&m`D*KU?lMBWGN>
_g@qCvnM$nJk{)BX?y_9&m0va#2lwE*>d0I*1huGTf-i3RLE`jc21BCByX?HRp+qf3<=hUKGmKy*XH_GE>EcoIGGzN`Xe~*dlr4J
S{JjlAF8Djn`W&j(`Ii}*wEsGu-r+{Pu|2V{D5wF@*gZhm|_tiS1A4TPw1GK&)uCk4KJ%!Yo)z_4Zot-rGeDk4VUYh6u`@@)u!;V
=j5JM>n*Z%1qu|ZU^KtXeUox|Cfyd=w5ArGv#WcL_C+xRU3l&~_OCG5`~n5+uS2ANfCBh;Q1JWkh=dxO`}sX}D1SdWY}!|~zwg>6
Kzyc-XV-`ZnvUuS<ZNilu|c^w__Gs4F4`*NJKytH1n?r0#eFB`f~&CW3*DabY|+g3P#MIrmpeCiw3wZSI$g0oo^E2zHj%{ZkJ;k}
M{&vxLgnB_#sGt-uJgL7$#&y(h;Um91B(kUXR%7WU1}Hw3aEz+wfqoAdAMP-rbWMAi~0UG(L;^cIoIy3KRPPPitLsuWpp<7?ijWb
BeV@uV=zk@f3l5QbA21G@y}c>r!EsdBaJ(g)lnyX)#&ndtqwvv(l%t(dzdbLlPA$0rU+c`c<c8Laps6JVw3#&lf=)<e&M=#`k>k|
xP;_L<-<(?z6<uLN5}o6T1D!WBRGT}O7d(yTj4evgCPpp?yC<qX`i&b?lo_U^HO8};m^#(g@ZBw4yo>bf^{Ys$bA3->JU|MhJ9<(
>a$cDcrHi@rf0V^g1$Me-?l#6e`Y-LKWF@}m&5XqF7;~Vno&ag*H@jih5D*fK^oWL!*)-#MOZx@PP>bOi4rGv0BIOjW(cr$zRb|T
S6=3Cp4N^bIRPK4f*ig@JeJ9x&>_<*&U6XVn9;WbsFQz4kd(A8k3AC@8{wyxF+>Y*sQYgwFYxBo@h>C&Xu-R!Hg}2R%{<)5n>52H
;`8V?28`Vx3LKn4;V5X1(}gvj+)u(@9<ujVF&&~kd}=>F=b}BCj`i0Q=g=^k$#9qFy3dcLiA`!;uQoGIyY-qp)4g|h<m_P7Ow-MK
Ls7&#cs@MBl@ij(JJ)e}j`Mtc#^=swr%jfR%I0*5_es5S=G^h~;5Vxlp~H$t;O($87QVQ94X4EUVcvg)D!D)8t^InobRMaCdfhG7
uS9b?wF8Zhr||mLt~A76QpPTOysB^qYlMd{rVW2FfvZZT;9dJZ9?x)@niACSFpReM+0`FftOK<+Jx5D>@Nn|}G?}E<p_?{#cvm|8
33<FMQpclS`F)fczDsKQQm@Iw=dCT-uTAN>JsUK)FB{NJyL5hg;qHDR0`Xtuf8YW9PdtF?1K`T>9WP&;R^{qWl~JyyeWfYkdnMXf
c5cHV@_tNQ*LU>9V(xK$9-Mle%ZhBf;~hyX0SGiF{1s#xn=#r))q4=D*HHiso(Z;k7H8NgEKwX}$+&TScbo2c(-iXl;U<#2CYXIm
e&QfBS+;b5YM!deRreq6PhJf<`#kWw=n<QN5ZRE%8QJpHFU2iiTewY3ik9m>mrzHlL>!Bpr<1O~z0BSZy6n9#=Ekj^wFTTOk8dA6
J8v3;UI+Jo;t6%^0Qc_8HdB`3fnoKRZ|L0}f#UaAQ>_g~u5rr28-qs#tm4D5*FGUGzjU66wy?Tyf4*uPk&?8-Z1|>_2;#9X7P7C(
3d^e#Dv_mnan^Kqa$W$P5!lte+oZw(O&*MO%^5x6#jzS|E8i*|Nagm(N!O73^^S*n_RQYk#AvjK^!+_#($V8mx@|!Q`KcawGE{!X
>a@3u5!I`UQqf26&CQ&yCQQ+^mreR+Y{6H&!Y)^1*G2~BJndZSI(=L&z87^*ywAuC?v2P=KmHXR{x8vi{MSEp_Ad;9@qgYq5ZcEg
ha23RT2SP~xYS-)5Az1gElWj&`4j=STA*_%dpVoS0%<6DFnt<VwcawK5(4qb02?1sz(yXZFrwGWrn;<`lsnN>uH^EzQXI5V-4eiT
Z0=>1ES+Cvu73TQfBUt68qOD-6KqLN_w=;yTR-%=21%;dfoI#j!7knjcP+~FCMI6b#I3y-IyibpXRY}46@&i?C;v==f0=Qg5>MUr
Hiti6cPhNvfmZ9N-0Quim%o@1J~ayM<BbZL@^+rCK20GuPSuP2=1#>;kuo$M9B+QwP|0lHWOQztnv2tHiyfyMx0@w8by&QMZNG4L
8J>srckI2lH|h{q<6^|rwxtQMbL+L+(pZ5=_QSp>y1TEGWQ9$exs0E-$PCTpBs!Hk=dgl>i>A|OD5LYHUUB&tlcqjEpVU`n>$?Tk
?D_n8cI<eg%?0m0%LO`g%}Ik?O~S;$bV7Y$60p?CRCKXy#?iQtnbgKF;!=2D$NNR4oyAHseLm;Vb7Grrchy5$SC!`xBr8wM=1){d
R#w%h@}9@fSSG!hC!kLEO@r97C5jZDy@f(dF2|WIt#i!x^U0b_P@0C%=4iAMM)rW67-#*wkl4NCEEm1|#)rWIZf^<uR(*UlV2N$I
?k>+BFo_MD^;BGR>*eh;D^WU<W1VJ8YHC=-F%@?i%FxUu!R;PyCJe1b`Hg$sU+P1g*7*)_?`@ELyIXN|#v|AUHGHCBM1VT~`NOKR
&_BcPX79eN+<k11>*fMh1~t>}uQXoMUfc9gX13-D_4?*eYdVTqw~Vr4@k*`%?;Uo)XKL+IL5_B`hs<(oRZ_1wr`kXH?F=vF*{)if
&JWKXWt@5#1q@JfIx~2Ex*Wqq!$u%W7JT!$k{87J)NRmHV6{=+y_kB8#fJSjY;&`N{NaR7b&gxJf5l;iY{tp_w>S-dMK$!-f%)Gv
7x|ZM*4eeF&*Bobz8&zBfthDb(na^CC7>z1o=_ib5J5?9F4bzUL>EKQ6Tz3-7r_S%X;FC4LW)>OlTm)#SN>nd-n3~|t=Sg*E0=>>
HrG@1NZ8N_HnfT&V%$>fKmid&umSz;<!au&*FN>0x;NrkAD)P35im1nj*&TMjs%xYUu``zWaNAK{K*Vi9-G#x)?{qou(oe~XbKXC
uYIp_5to4lH7DL?G$XuhqsMEq&NV!Kr|2;|9d^nX))mQ}e3Z&=8H^ge+pJ{D4dQ5*GN^je^&1u4=M|&$u?9Dc_o6H`U+DdO+)o>G
HEodTHA=9`ZWrInrrKTXJ>#{kZ|Xmrfxtn@wFMWs6KMGf7vjN%B^TbT^@|@Le@{62H-$x*{8MfPf^<%-w;N@#mo(KzL48;W*3xfH
Nqrd#e5Gorc<P$ccZb>z<W-<|c4NmGN_Ry5`Rd6QS+VG*q*2CnZ1AkCxQzFP8ue%bu~VA2!2DSF`9|K);eph@7<--kvxWu#&;LRE
F~W+PW0K?5bf<T;_Zzu{VP{1wX2tfk7y?9V39;L6I`1}+_i_!luVee^b(hw1uF8odKx!y88y(p0ZyW&m95O&9wzqZTRVC1RZHkAt
cDx(Cu+GIPLnNI`T|EF_)DVpxIq-SNt9wLa(gSB^OG9ILPoB(#)pevuX?-kgkDDo*+oLUrCwBucO`_@1=h5<NUA!%k^qWv*#L5m&
*!OWS4A^v#N)h26z7iL*+MMg}J8y^TK7iH{if_a68Y6!$j{m#H@%#MzA6YH+x0nBw)m}9@$i3ls%%|SwRSUWUBKpQy)4fw&hV#}#
QtC}|w5PTm&I@&yJzq~LbR2g(@VUD?;pK>cTdB>Cdf;jjK6V#e=R=7@w@i<*o)fiKa!G2RTWfK)DeN|^Y4)#*jvLTp<7_%i1c8P?
W7M@iG`>*e&-W{AGH!+ajGPXM_4grzL9Sk#W1q08g3i2K`S(}B#=E<j+rl}|#;5^!?Zc&rN~ICG8pLSgw|A%R%RDy@a>bP$kg(}q
jAgCm9oqJs&Ffv3OYm;_&7sG;9)Uhaj|xiFR`jSA$~|P+O}0fspHs?k3`>QLx2^(Is{2HBb3C=32igNm$6}*6i47TU>m0tXddUo4
1ua_F!Hs_CQT$I+1pnMQf0_br{C`ZrI%6b6PM^C?lx83a5b`^NZY!(8$+H$R-r~P%Sf}5kwg23Wzo7X?x$|#*PAP<_!cwO^eTC6N
fJ{n5BM4q?gwC7jqhF{baMYPCp<$nRap40Y{ho>YQPpcn&H6<3(>`Xzmi^JT-O21Qop9y7sZXXA_H8#u72MfN=wbFTsSvW_*VI=T
Rv7~FNqQP7{$yGaSzIAs?z1!@S^$wCJt2*nAb|4gz|(>U3nO5DS<J8|HtROQIFw6!Rd$|YZ1u|{T9;07h-1<=s$?JW?M$XOemAVN
({qm0miODFeb1M!H-o{F$9vb~sH!04tHjGCz4c~GQpa*XoQIgzcN=ik@w|IX8L%>W+bxzGl`HiFNW_<{tkxzI7%L?Wz<LIlmd+-^
Y+I-`Gq)8U_xgkHzDMtA3hhqA3153RUbRP;dQ|A9O<^%Ij-H|RY*;RAK6K?#BlHd*^|Go+w}k1oKOo_Eh7FW-i!0M~ht;sI|Js|P
aqi0FpQa4|9U%RtS&e_#@>Gq`(by=lbfHeJ2Sg3p=hAFi@fUOQRyscGLp&QEC|2X02~0G$IMJ}1Fyvm3wR(3odz!_fUaDt)drLur
&{(aN>t%*l({Yv!2_}Y)r$$nnVhEb8SmG6kb;2oiiH9H@9%Qbbhr#TAxt0yWPR70Rc(-*`D4xalmt`5I(`xjZQM8Jc`aLVt^g$#!
kUKlwd3B^4;)1R0^>JC&ty5QD_v>+QJzWS?W4Y3+$M;Rv*J5<3T+s@AiF%y>Biu1kVfbC&rEF*fSW02L_NyL!{vF!>(T@6iz0iMT
X59PG{#B__rscC&6pj{bi_ED-hj(n7+P29D>V%S1rdT`_xgrT+;9MBh9v!Rj0(qi$L*<3Ayv#aWn=%=&rWTs|BY80LQD58k@(H_~
SQ@)W({K{B(Ti%;df2!dOmpXVy?VqQj1r|KO~O90yN{)uI#<jUQsPTlW!&%LuMyQg;ut{8xW^0FYF(PSKd83N4_9rvfx7QzLnA9Y
vb;_@yTBfVJP?Lqb_e<g;^5JOvsb#H83yQ4;D;A}h<&h{v`ReH9e1v$vNq$A8ANS?{o<V6(JaVV?0gGPdXEpvP3Wq9`VmqX#n71-
XQZK$8>#eIOt1ZG4=9#Tv9KEq(?)*o@8RowbTj$KabxC2$%1ct5AJUr{@uS6aG`ge7KBpqK;|gg`^?}+(*nhTbs(ADj97sO-5(*@
k@+UuJC0*VTDtb$<Zhd-GZRg<{xsL;>l0lrGIy!AIBxgWOYP2q_ib~2)nY5*?N``p*LUh?dU-U|HoOu#*b*l#RSPB^xy#HY7cFeW
NAXlLH)DA>%SgRA7SDVuiHthXxSyo!Qub#3PSMhSx={4*YQBGDHh&-ToQh8G2OU<jYoWE;$;1%=%MZ3{<gGwqcJj42`>@@84U^<z
lWbME>pY3oeE5iaT~h=xM^x_hY@AkRn=)&>?<;Kkcv-i3Qts1F?7OL?rIy}tKtazV|6;z?DH>u1B*}wr)U=G|L@RhTSpyH1CXznq
jmG|M%FcVQ6$o%M0`*O44um&*u#>Do;33MMua8HESoopRJ|Zn%G1gty1MqDYw2787dZn{M5Xs*SK1tx-6ps=70&)B!hYrlMuN_Ts
5hS^WPz9lgMuXCOTke$$a8s{ms1Y*fhj8BO@CjK|8y8blz4>ur=tDt2+&gmi8I&~BnYJfNdGgq`>h!%KQJ;d#e6BEm?`ZaXH}SXj
^d2`-DUc7w%ABtqHv5bOsT_swoT?0UQjURK>PsV3z|I}|=0x5e--v3ihG%`Y1Pw(engLc6;Pw8xiXT%r?$<D=@)(UP(z+}7k!jK}
&In8Q5=F}{JsEHj+=#>T$l6MU-enLzm;(;-why#8_|BlaInaB@#&L3_A>fyo^5uV%`jUUA_f%ZU7X2Z=Gj61NG+LwO47ya`6fY`p
sdySTn&T(8;B6k%S8GyLd!G>RJ@L-aUe&6D^Lz&qUCT>eHS$^zjA1<n!`pGjCrz!hJ;$PPun0jJta8<_o|K)SV3|@SmW#UmI89bO
(@T5zDw$47*y6%=D?Bq@BPG?TEKs%VxRCCK%jKmJ9`arPx!ZZoq<FrlDhic*)W;R=gK%vFFIXX}ruySr{KHkWfpob@y~5H@=YY9v
?TEl*%~-pgqFYZ^wO);#RGp~JJE1anZTiwsXC|^(xI$Bea93Q7n{1EWA+-sKYcRpsxRNW&EZyH`-nAVg&t99O(r-?={%o!5adI(_
^Lx9J<BLvzQn@}2KR!dy7aGiCc|$@lK8jb>TW`x7NRja-nK*T8&KkjQ3~`8mR0ji_7)>T7@Nr9gsqKh~n{8UpA=r@l(H8kEePfsG
r%a&qmN9J+-3M4bTrbT--x|6N%wQT)RB6qh^`6Yr`{Z(?n!RA1PBV>E>9(gh<JqHVUX3gS9>iT`$i<91e^bI(m-fNor@LH#LK5_^
Ip%*t_zz8zKOww=`cutRI?MTvWl=4#;GYmas%&?4X(3l1x~!%Cm)vr5tcMQvN<Uw}AuDPEou&f$8d<zvt{AAbwSjV-=cI1GK?=Kj
C0bIR*?a1xX?xl4<mzc<vWTGc1FJvpwSvR7;Agit2vL~1^QC-N7k2<5FrxPQbfe>|*U}?SBl`Y`aQ%9A*jUPZq3%Y_g#!N4n}~m(
>i(M(5`_HcvFUsTw912Tf;YKM#Os<rP;g!-QuOI+r1#Tvo$}simP`5sUtE#&K6}meONY_d)Ef7cR;A%e1s13+?%Y&3w0q*RJJ0#U
koJM5&=r?eya~aj&qGKTg5tAt<ZucOvCnQ_#s1XF2<Y0)4o(T+^pNAnS-;qUf(%M(MXe_cTd#(9S_5Hg5*JdTyx|RXEZRU@zXAIv
R$XYN+@S8#^>H&ef^?k8xH?d{*4zTRyv+hfVzkQl5`eZ&$HHo6t*`=of1p%ozi;dsc%Fv%1$(}C%DX<P0a;iJp6LR4A%%Aq_r4UX
#Lj#-(Pk`^z&Ok_ztB)d3}pV=#<72&M_sfOV?qCVaGo;POHwjNEN&phU1(T*a_w7ttzXC{(ptWkN$1!^JaaNUH?E7^dgfAacF^7d
L)hKxa2PFb&bm@_fm({J$5|CyozT@0SkBjj9i0>=7(8C>z!W(b8;sXv_J+?D@m174Rom?);x_ngU<{RI&x@Y2^sd%^`oQhC`p!S+
^PzvuLB;;|0Tqea18TjYw_0_*Scx+jML#$<UQtAsx*(2opoV}3t!ZWpy&Q|(8A+PyBaXoC8wFbX_kL1tR;J~cXtH@W*>e_31jGQ+
Na&fmn<HGapJLfrz<$9Alx-9CYhT1woN7*LoL7<Rsyul1t1IxD4^0?}@J~rLlSVH0-}mAxZ&-xGZGyop;TQ(1)^c>h|I+hH{z=Gx
vjg<M5b|rOfYp4oWzfiBd1{8APIT3orf-zM&!zc1mt%~4Y?RSlqwv$Q*4ZMjE2<v|>4ulG%|q4)r*_g9W}7v#xU-|7=By=ssdmQL
yYK<FE<*{u=lfL1t|h(K>3%#|FBIiN#A_vCFxz2Dw`e~2fYFcG%CP43`l7*p88{6<uw<Mb!64Y?+;vOGg*z|5j?<%V=6i?ARQjDf
x<QFYSK<zI+7oOHPPEAydjzs-KKmEeNv>df+TQkN)_9XKg$JXQNH{IGveG)_*-6<KAqZ=f>cp=Z&gsv<K>X`IMg1QOM*d>ue~r%W
9#}^$a5S7;JH)v=f4p*Ny2iR!G8nZ-db-ZdrwzYC?(}+!`Vpv6kBKrS^4Aia>QHkoDxr}*g23Y14JW7C#!ymgfhK&~H!3=wtdVh&
sXqTh2+`y^VbYv4rh(@8%@?NLts26BQbgDBc9!nmTh!t232=|TsJ&S^4}bJL>?#VMjKqm=(y<gLP<B{S;Dp6)<!G$<>mXMz@ApOG
Jt#?92ko{Z7z>)Qy)p3hBu(CwoihdN`bLm^;#mV9m2B~O*3(&|v1}MNF>jo?yjrJ(5+X>NXRR-GcCO@V)LaAYV`jq=;a_p<DvR@U
4>bT}RlyOa(V~_Or_ea=tjMVwbGu?H+{aygLG*}-0)*eJEC=Nvd4)iG9y8tRAU<>(m-947NluLznj2TIb^pVfG*iK*+?^<oDfW}O
#R+`)%xlW6N6f4Pr8F9aF;Tc@&9vRRH`!-lcHjGm&fn?C<%P!hm?>wyKsQn5#?GhL2H2}VbZ0yGrTBIKd36f=XVvMKBmB5g_S+H8
oBe3t8NP`$Aa%*Kn%fh+K9guuE1JN09c}S$Fy3B<gYKrX`!NA$*MgU0YbOcp3M^Sjy^}01R2c8aQD=tUC)ag*rVJ)Zd*1D8%#Rzf
kMpwqdAeNhP!|^4O(=6yQy(g{J0+fPNelWo)-S1I+;8^9MGiN=)P6j_yAcd|#3kZLn6yf*R_miTl;QM}r}oJsw&KdF8@mxDyzTvw
o9xlPXXy{I6P|`rFtkdK(F<XSu5juv#8NF<k+4OWAFndq54Ja~dYB;fWSwfI3&nU$<0!}6TbV$ziU5a+_KC>##ax_4hQB=5awm{p
tLllVM8V{>wm#c_aU-Qri<}Ot<z@3&#Av?To-UdLs3f<WQ{FbJ!lKIo&*{@|zwGHwlUu|S-oTgs;LwSuCr#No!K3mNMyMzH*F!I3
zeu)Q?ibD}Mm>sUkTEyV&n1Z8Vi9{imzaG0&FDgQs=S)?vAP(Qsn+$`GsUIr&_!!>Za44ON4wXDm3XcPkd|@9&t4OstX9>ba!1kR
$E3qy-QJ^9J-tE<EnW9m7nIhFdYG<7a)FG$uYGbSU)Dbz4Wklgc%<~Sni={^T9~j(&Z1nW#nD;&GWRKR-iW{!4yc=QUUzk=w=z-D
j#q=a7@h3WEr(9Qa<wpwBLOW`aWE+!?wp2S^&EI_G@vsyb|0n_H<0j_m?*#OJVvn|bm&jH4|Oy8<C6E<u-`*J&uMT8n2{n(dq6H+
k|d?8UJ?APeyL18euq2g7ukdUjCRCdP97a0FRPKBV~&;YdOy|**@JsB1XSk5rzgG6NR>SO;Ca5Qc8AsQ)qzHJj{LlL8P(g4@UD1V
L706%*&pK}VR$*%PCVOe@MzApzR5tLUEa*@a~Qt7DOAV>CEeI8=78bnc2NP(CTa9)eIsjrJg-T-R^-deOO~6T-9USsIqS;^!52Q#
i;y99BqXiqS+bOScK>kL&hf=*;y&MQ?j9EH<sxa7xta%P=|dVdt&nU+r%dJYc=mdsW52a*-RI5RjLv$hZtgyyI5s`n2=W|nuG-nB
JT%vsKnv<h-GVo@J1H6X>~;Fa(Y3c;^3d^#RBaX&rlU*VFS?c9Hm|k?c(Cng#Xi1nsI+|<ViGqzqV_|-L0lyDv@WthNVF%g+p)1B
wMDPJ8`$L^Lt9nLgHso~#r>)HO#uotAdWx{Lhw$#vG@G7bYMG^jWoHAA#wNpM2dm53Iki^ZwPJVgS0~iE?fIXX7ZWAj=Z~9h4xU^
e_H<ezX7^`^@IF-paV30yZLW`Zi>8G1E%sXpc~6ge6^|l1L%f=r1;P7Z=eh1(C~8w`vr8=l#5@>^`YKJ&2-*ouTX}JXp48&#=E7H
o1}5;1(eHZZA#3M61cRPhj3vpsI;y%1Jms2G`3N8@MMr>Ix=^=2&TW5Tfa07k7)&gt=Ga4y0q_}l(sO`Ym-~m%Q@lU_b*KSqu&gm
Kd7I8fl(a{p~Wd>v*G0nJp*T^jxziFBXwULSsYo8wEMZiI;;7nS9Ckfp?m#|yJz0ts5R6PZqTsZH8P-3#<~cO<|w-jD6^@*=#h3M
AaK!%h;%iH_%FwMY@)F>tImu2L9fGOQUxqaz+<_2-k5IRs$-5?-s^`-CQ}`*p;EWef=0Nw?E8?m)$u{SJYo)f%Z2fKNR6!Psxa~1
{p<6557sW5^~Be!g%QVu26=y_*u!GdSLJSpobE@@=Aa)vJN5>`kPLA*i}Sl?koPjS?ohW}uBYb_a6{`cd=jF=b7tNyP=DPF5N};&
KhKIsZPyhBLCYvlC8sX%U7XSIJP!3k-|(CLCwQ%{`pAh?VRX#I{K{$seJASCY~SXE)diF`CB#i%5Sd6G_iJkQ>!)9$|6=9HpKb~L
6_HM<yXqK?#K_y!a|_K`9FA79wrf65gV~f`?QFbB&ft|?9$_ibM-lvR7V>_pdUzN&;q#g++^sz7(Q0u%k+8+gxPAjwQ0l-vDN_~x
sHcN1b*|1ReC1bn73eM(LYx}(F2i9u3^y}A1nUwSjm`qS@|8)sh%{$(-T?{^y6n${r?F|>c8=;6URXqP*U2I8k~IhqR9y2;$6^#}
tKPr{mCs2(?H|*9b(q`b>?UE2;u@LR9XSe#XLm^0zPc0{M?m}P!R|Rs)xSpLpkWPP1*S4PCT4jh>-*`%$_8bisLZI&L;kSXad6!i
@a>HaGq`qUi~Y{~SFter=lI6PpI1G8+{FJwn4O^CW}p(ruIY8b?Bn*|H@%s4fmD8P>NF)jleZBZj$rYb`<)j*8*CV(w@=s}O<gB;
&%-jgCfF7u%s#Vg2Z6!cAxMBQ?7u?l4LufM%J0Z0I!~T0zW})pD5aIsk$~C8lzr8BO*=Q4tGu)a5*ojiXk51aqAV@!BuC=%fq(KD
ngE+=pSf1=5mV@}wV9{3EST1T$||^s7<Wi^*!&RpV*)mwYt(j+vyQokd4Am7OyFcj>~V6oiuUxjwwfgV27I-YLbHplN|0EbcA?~S
$ZZG=s<yChC<8xwy=TC1IutanJGYkFs=nIduWq5)Bgd{b5gJg;pB8kle6HGly`M4KqxvwW)iY`l9j#|1h}tTW5w{?cYF>tr(JhET
nHXA-#YE3nwPvlK6h73CRSZ!H_CDnh7Aj1nAj-s_*319V=kTZTzF1BCO63B@rG5-<^m?K;fZ{}$%fT<5!1w==?PGkE4-eb+;Qc<&
M)h&W&ZPxoVfD$6Ar1RTO<I*#tu#<p%8?fpBrL~Xv<jiymIs#dxwqGz3Z6BUwx{lvasvQQ(c(x9Dl@~u;ec2}mu7sd4Y@JfG#|aw
ao8AKo7<y!@7ODmFTWaG>$988D5yMh-P9$k$4gcCQX3-zt;OIlZnhP6+njDrZCAmiYsE@?LGLnm$y98V`w?>vnAsynK1R(MEqQhQ
>Qm!_Frt*`kd%9BAxKoQHkOnp-{5kY9hs4{K&6+Rmh^a$LBe9}&L3Ky6gnw{x3sGu^sZw?=tZfWET>A}skQIngr8U0JEC;cJ*bC1
=36KKxKyV;i1)~ZMQi@D_qhXx1Due)f7$Ps;9CsmSB8d`<;4W=wqrcK1E2N%a@DQt6pTJ`BmE@HPbn>gR%s{hzX^rD7yK<c`Dwh*
znO?f{ME?u*X;my^hoCx{Nl|)VK!;+_5E^y>Wh(D7(kg={U(fyCUxAU+~zX>=&|vsYCcBwF*#liq>mrYI|J?;#*+D<lVaRV3#RBz
9I}sF=4GzvCv)B|j;y0|Um&X^xX>nr<7~IC9d5x;DW9>?aDdVyc^lIAs?oefij#=N5jg@+>r;|Beb^RD+qz_9WEq@5dT9kbI!5h1
%EiHzF>pIy9QTHj-e5%)KPbF{M?O&db+Y)s5(I*=zsHOH0tT4+OS$!5bY-;7=?B>kamB@_<@;a%89{#Ef&Ah8)E}^d{MK;(tJvcl
^{X#lA5CY@LX+k!$eb=T?~KL1B%S6j<m~pVk9NJ*R+-`cFyuP-3yEq{wtf}2Bdam%*}!f_H<Ji{2Wq=BM2|)*pBVCp4noyl&n8gC
_7m!JF#Su=k%3v)YUIml?XXbe#|AR`UyrAt%IS>zhs7xhJHs{B>dZknZe0=vwB<$K0E#L9u4w&Qw-nodFA(+nd>;K(*Tnw3*@FCP
A^QE9e5coxITi8&?p4~+@18iC@g1|e>}t35>NQ137&t7F;C&T~&o^`AdWo{7GO_76^|Uqv05(~@mLsh7DS-DDdt09EhI88-22!o3
&6c{kInRr5q>Vp0){VzTu)H*G%AubZbtN6N(CRp<{(f%=+CYDI*${uu{`>v!U#1zipZcyAUtgnX;<(_^>d{pJUpC4&q6*ftqRAM;
-9@*{_i1q21&b`(K$W(!_jWan+=$t35XO(PL_HCx(j_y!!Tk{OlHaX*d#OTKVqroq`k=c7sj98BKK(upjQ*)t2MTSx5r$;7z&5Mw
`L;c>J78EY%7ga#T&muONO`+vR=4`uTOZ2z8pw4l{=DyyL-DGi929v=Thv~3G+hmXwq#XRM&R}Q7@tf1!(-;Q@+@0ESSJQk9QX#f
t`olC;i%|+9S>GgSnk*qG+iZ;(W*Z-!PXc6b$4?3Jj3<n^B@1u`$t849mcC4{U6zX{Ewebfc#6V9Qv!<>DSMH{9Jb6=O0o3`42Go
<tTp(^IV4~FN<syXr0$Eh!r2312T2v^XLp`eQs)l8-=Wlwa^~kdX<8n3@65qf%BfYgI8y$)P3C9F(qe#Y~)#C+7fi!xUVjKk6jGJ
LpJpa^;2sMS}+LK(es8LqmECKGiZ?Vy#K4&_kaDzZ$9|jqly30-1obOE%X%X-NPHwP1@A#2~>UQy_<T5Ft>><7eAi_{ux1kZw%tE
?)P6C;~E^q2hTXf8LZSw9{}3b$it&YA@8k!IX}R7O$YC%N=sY9dX*_4CD*-8zZbPSAXv~?`|)ZIo$~DIOru_Ydzr`-?$){}x7#=L
ySO&XGkc{?7Hw|aBD~g8+HX$t#ngUwJHbT>ue}D;;)>VGu-6pG0#!;&kZ@B^ZLYolQqY`p-9mHw+$=HlI3M0e*XC8L_nY9$j343B
iczDN9QI|)#GMV^LsnC8@l2E9k2amFyp=iv{CZrA09Qd#dK1*QgL`$o_osA{=|WBg&)T~Ntxm=8GJFNLaE;eQryw4dU^K8SYM3B%
bYUMKU6pt9!4P)1prb<j?W2o)J|@=fPv%NsIu520=!`1F!Sf{D{krcw6z@LXu~xj>!11SWD2)8#l?mS`6j*q46~-3RtpJr)?-zQ(
R0D1$s{MNOm_^bLkL;Z&nuTMdy=Q(}vGBVm`1gg0KU+u9f9h9;RB(1c6i|$bJd7I7E7(;xw?cLrK8?15-{*s5GJ3XvxM^}S(p|`}
i%Ik}=9c<#?Cz*tb6eLK#HA|ULAL5uS3Etz93np&)Gom}R%E7~LxKsFjTG4<r%(p=@5P#MaQw0+gJdxP3Z>7CpSa?UZL}J~8odiy
1NWC@z|)T{dsexJ_woHhVt9GkcIM-D#DUB6Wc)Vv`S{-2h6lB}UprFaxqZmDE??^Bp>l1N>~7?(CoQ?GP*-NF3`f*@i{+=);Zj!2
baG9lE4!#Z`^&%_6i4!f96nmhoQILP65Vy$Z5A`^3_RJ@-HIGT7MWdhr<v)3S6Qz;zpt$eM=02)J`Rp!*j?QCfePK{qbe0DYLf2`
HCQR8r*ZAbRVo=~gQf4nq-ZB9?1XYY5N?)Be!V#0t};3#n|pCKe-2hTj+*m>{@$Ur0sm%D&t64zW5t21%2*_BvHz@ZmU!gjY-K1u
CZnp`C`usIH9$_9Hj4W(Tv4wUIK8bO$uWkLn;&sqsVgiilS(KoiaJz{khbuwBqiumcMx6|)FFk?yTVEs)k^#l=%<ZsPwSe^^~}S>
s)^QV`+^0gP1e`K9H@6Mqw;LO+jD!l{;tiKI9Zp`as>A|bqlU$YGIW~=J;1TMe#Qef&ZSR{R^;u+|&Gh2`+2}(+Tiu5lQSL-rYQm
@UGu_kJ;-*_On^*G~Q<I<;-WzlCm8FtrHCbX#k#Z#XR*p53>OF@A&avtzL)0!00rj!jM?D$MYC}U6*ldv6D8#CNs>yLeJd9iBfw(
bHCY0$c`lGYpyCj9<vA0UNsc<yGW6slm`eNO{bbL2<Sy$wz2)3svhH)cnDI{Anaj#^v)!(Js57gD<`gmZDKUk57iaYK55tfHw&yi
T7}@;=?7(d5td)q%NEtTL(YA9b^ttf?#1ggkBwV1Id5*CZS??bR`AB5=9uXv3ALXt>?`@rmS^>$S}Kyzq5YwHjn8xK7WNpDyjIH$
AH-3(+{*)n)KG}h&)4)dfr4$KhU;sWyTl(D(||#3yP8+4DmAP=q!(o}TK0K@=40|%)F8FLF^gnhX!hQ<EmUgMjhg#mAgrLy8mTp<
nvMIm)tq5nOK%4B_;|Ay4hMfW8)ye*w{6y6OZebj7o2g9v?Fg=A$H@OVAED_t8F$Y90XIpHrzbzc4?y5E*hbHK><2&XmxF!E&P;>
pc4|3(;ir46@2|;V0d4EKE>hX{tCL=)*<3wVP7@h=4FgfqrM%QtudS+OdOS%HddW81o|o=@aA|eO<s@7sz}@i`~shZS7#irC+gmZ
S7I9<K>HzQ;?=W%Y&(jhh>WTi&E-89xa2dgJ=>l&fg3_adSFoQ)-BHC#mgOW89EhTjeW@{_S#+DG3#sItj8D-%3mM8zT3*H*w&xb
Zp*uxU|_W7OK7=2MYkM%Q^_rR(X9$QZF`-z`rQ?s3Yk8?IbYqTNhL3~A1)h5@13E%$}Q5ZvX;s0v$5EldH(6BNo+J1D<;xw4F(sJ
IjlSg@7`NGBWOb<nAog}bErFALdmMRQL=a{%+2nM)>tm>%n*XDH>e`>U4j8K+qv>Fzc}{HGO-7_naxzzipHVBR^?^AxH`gUzo#s2
=Hd3rKg3ojg@_u6Yk#_Y@^V|++2J>Md&`88yj~`UPGP($sOjfs9q;GS^tzj6oL!|oVN~*~vs%=gc<Cc;oZmt@5@HTXX5NML`l773
$D9|>z1pVIMQ#5i>G#6^5HGHWTT0l4ix<rC2kJk19IVc|P}OL^z+Vk1rGGcbrtz0>{~v`IbW9dU$tqet{pYF^sSjFIw&)nje1pjO
BDEZJ<m$NM%(6gI4}0=nBfjxoJ&&FySaFQ|0wihOMW>~pn;T2s`jE$Bje^`-vzbl|rIIAyZ8Utt^KT{wbRIWgP>9!lz^gmU!3J%U
EkN<{M7h^yRC^jgE5YyYF_q%x>e2A0GbgBaQ}b0=p{rg9T^h6OJWC79$+@|WhqdzjunjUVRQ&5`ydQTRk==;TvBD9W$SY^Tv+14(
eO8_Rxh8q7QGw-1%1|(<Mpd|Bx5-`2B6N}4)~hg1bwTi{cvTCT>!kXkQ)Cg@{WhX@xAr)(ntbV8I*m^%QrkdxN2n>{6j(~iYiY@&
Qz<_RH%#aykM+BCIPJ9JG~-88#=OKllzqm{m3=%4T(66`^H!yHZaGK48|}ueYWPXEyJdT0!^Uj(KBnjLSU%!Y-A#nC)fkkD_!0oY
S<-<EK{Jb^4pw*d5RDi2P#r;gatdf8&>dT$5wQJ5u^j}TBDOr~1Ed$-#wr`8BSmPF(>nuoYmGW{RSCbkhv6~@DTh{^Lgj+bg)q@K
i#ZAur|kHZSY@3Lst3J)MQoCOBRdCLXq{tkzBt9z2{Q#H?!2w7iM((xY$$Gx_LI&d%r60{-mv}W1j$pGIZa3VZF-R`uY;NgcYNs<
8|4sfw5!WZxD1#Jpw7NKPpJt?4OQkYU%lOSjY~UkDdwIMnRa!s(<atYFC&ml#5RyD+sehgAZ8p+NA`0-f`Z-XO)t-zL*411@F6Eh
T5HZku;e=Mb%@WK;)rqEh2x2<`Hq3;>kH)-S=LvocJkzL1TQ`Mt%UArZSVc74)A~d?v(g_J?YPUpz&YRfhEdhY%B56`>(_O^6#AI
zcNPz`b$|OL<(A^-&vAbhfMi;FJ4w#$&1pUqO{<Hbd?g3CNf`s^s<g2dY!QB1F1T9E<@e&^8+8RJ<FpTi^rFSjI`4^ve;oV?5pX9
2d-&p+;ob`Zo52;$8vkFloHIrI){d6RCe9Z1~(0Z(^{RZlToh7jz6w6x|@|Ju@GN=^Xz1`iWFkWox<{)+QQbJ5F@vM{@jw0>26>T
3t#cQGtCuVfI4eUmds)1K1#zY89fSVnyS1Mgq7Ef-rxK}X(~svMQitLhuLQd6k~0C_S@hHs-GmQBPf^f*?FSc3vjmK>FIAK8EM}i
OU?>gRB6#;?xH~nIIT1Gi#eKwF5E%ef|Zx^$?$|A1rsC-hTq}E4cG)v@ey1;gL|oXJng`vd6?Ft98!yyM)TQA&RjX^x#*%`eU?|N
I;L0gCRsg(LHg5ZmH)<QKT0<LQi=g@8Xwv>GF!#2A62D(6~DgUBx@^dBWPYAcBXh?OVf!cp!mDN(M2D%-t6fTZAB@;Hm6nDf3&EF
J@t8ccxsDMu4LomdA;5@rjv8)6JGRg{eHNz&nR;T-Z&(Q%Cu8A;Kk<BnRN3#;_;U2=F&v=$m;pVe@074j&ZY*yC}cCo?{Z7Fu-$d
%*yDx!!^tXj6VkRwZfkFqwwIgTKL=>jbak$j!PXgEcHgTO6lITTKow2A@nTU_WE2N*eh~aQKz%m11Y=9Kp>gDw5j<RIuSn}hKzU#
IIny;7<N~=R)hyvS>gO}I}F$RC?y=V%rfOknURZGsw5CM8dqlwx+<w(T<SKIMIWOBX#owFWqsRy;%Q)yRcSY~TG=;Jj@3#K`rL$h
p2p+h2yNbK*v@P62@)q2qMz^UVM(n598~x<<D~jKb^m9xNaL@zW9aXjgz;5}QJQ5&98`M-x_Vj^_k}NDx*y=3wRd0z7_LKpWfld2
J(~B)=0iM4V{&x5?0JYkT<Zi}jnA!TtH}`Z`uo!amdo?#(rJp|6CIb34LC5iqa05`NAE53osG=6K)BN906&CtA{@8@28^6!@}i5`
?qu5@Z{j&CweC?FO#DL6d7W=(+bzx*S$L4btJOTO*`l)K=Mh~%_fP2R1O%{{xu?;r???-WA1s~@ElrvO<&|BjozPhkh?=zOJH}3*
dr2HgXiS3Ao@KVdW&)*TS=cJg$^l|F@0i>aY9+1rl6*uJ%cmC<6b+L{*OFwqU6(n^qix@h?UR$lwLyVikl$c)xg0QuSiGT;iyF+Y
c~`Z6BLD>dHJthHuCf#On7F+sux69zO4ZeJjl1*odi3Zo!O&~s*2b-!!6!6?c+LNHwd{ZXmMZ$Qb>Wwu&JS@M<gaJX@VGfZM%I+}
n5VqCEt`)BaO;Iy1CKfqpiJM88g<WK=q;TL{Em=v!CJfuErH*K<>1Q>eDhV+cwRSNhb#s7A{;|KvR1vEpWhfJ!@`ofA(bzw(U>L?
LZdHM*}p<Z{pTAJ|M{mj4ubxxr|uWUy1I#%hXj3)<Sf`8a_rYg_W%6H#}R*i9P*d)Pb4x}&EF5<6_QxUu37zcwElnpZl^~7tK>C;
{iQ|~BEV?lQ_nBXumotM$fr^+FKgYBP3ogk%Ngj8*{N|Wf7IY4X0wezPix}XS{vKcfM=?6E5BQXdqcRVZ@Z_Pa{%5Auk|XjuVf|O
*p1t@BSB23Yf`|6tpW|=iRB6QHlOFG1v2Z2^m0Z`!%^CIvQu%eMjgPrI@|3FIFAN#5k@-L>tuI_%yM`BKK8Py%U_5ofT}*q>89L%
RtgYTU~H6hf!5~LEYwWgK<mNw^7uY+Q`}#d$Pq^B31hZ+Pr5ME*B)pL7FTWV!JW2urIoD!X>Z2cmI75<@y9c(7G6voz8A3KvS^8T
b_jo88J~3r-WuH(DB}fr{9@e}z7v=Zn--XFYO#E7Z=aKSIa-ziCFnq4b$2|?x^u?a+*|z3vtqhRS;nS6tOC^`+d``BQrR!+8@e5k
<d*wY8-)H@Rr-^S|IuOibDu22dToe<HHR}>-STXyfT_sMM^=8urs^V_U)4T_K<9<A5iS8*IJQdyXl2rw)|VAsn69(w<1C7{0bjCg
YVTKuxdsmRHjzvIxV~nOUF1ix+(0R0$4o%$fD)JESP^f=3%FSvzQXE9a(-DK?~7GqW!w;DQOAzMpeZn(I~EXz7#ArL5Bowxsh`!!
g2{KCoAZQbkkh2@#w3T;>*Z0fqwKtXo`M%LmizfyKf$eaN2A{LHs`d-Kx6sIH^GO~soN^u)T|=kHdbkQSX6v0c%T>cuo=z@_u4a?
6_&}iarV!}vw^)Dh#Zp|r9Kbd2yahNv06|+^HPmvO?|4Nnh!u*h6OJZrQB{#b?tegN3IRdC+i2h>NH=~S1bHL=V;wm!Fsh)cd_u3
)|u8hg@%_wudR)&%DstZ>wZg~zuNQTQeh<YPL)O>e+*1{952U;A${{TY}%03wKIMpXlxYrA|J@oLe47iy91z4mT^W@O+GA;#;}yv
T}qr3{OpK3iB2ha>&b~y@T^Jfu7&cK=6;NlqjM!M$sWtskP!*^U}_HF9n(C-g=5o?x|4N3o#0G0VR}p8uob7vYp-+c3v<5%tSonR
7ph@D<K|kxrm%FLH74s+g+B190o`lSqeOG3>ujW=2_WU4?T}TQwcT|&9P)@Wx#_3#Cw_3gKc(~Xu`ryU(=ry;UX8fHd!?Tq4FA)E
|Lh+|v46HSiwBOGA=_0B5v2i?E1!*NK@*Xd$A`0C3R!TlScqaKM#-$k_nYI5O;fOT+)r8P$<|lW>Hh31(RQ&Xfy!3T5=5O`Hg3a!
pvGMsu(O}<gZ$e%ZR4-^`BkUAp5*!qAaL^ag-!1ofb**)pV#B<ir5yBXc?{BhN-&MSaV5_yorNiL<eb(9hZ-I9~RfZU<-2<S}~5B
K+?QnQOD@vMG|~@O4JeSuzQU>0xO?8sXHED_RyZ58A~IGFn(EG9oGeTrxeaxu(Tb-eL;NF*|c!?Em}KmXZcLX4ybXf47aa=#iiv=
ELR#+_+EL>TE#wsEEM&W);4gw<BD8lR->9s_nAHQ<^}Qas<$WgW?QXVvpBA9ug2>pPS8S4D|1<2t2#F&gRKKnBXH1(GJKqu9gJQY
%9mwbdpshO^<un_>Z5tGQoDzGFX;M1u+Vhor$#SsneWN17FrPDRD{v$mF6AtRs**az@kR2J41%B6?>4pKg!~?``8Tb0v0&3s8f<u
7;cuib;;}Tg0!6xz8ui~m)O6jllo4cRT2##C+q#VUm&Le!1oQuDpZBTbivSDq}ORe{>LUL`88M_5xkr?<2BlejbEyc=s!)4{b}-l
$cR7?)xis=wcbzknIg923~S=Vl1)bmft01w74quR6hy)7fEz<2ZR)Gew0hb=70Aog2tT;@6?_B9+vt{Kw^B8e(-z&9BDEV9q+u8C
Pd@5oYs}-5M-2B%ZTYFRdl=+zIgZ1s3}@HjTSw%zknSeEASW)Z!6_=JyZ$>QG<3)UkJc+bH@A|eEZ5D8T-KPLpXIo9;<9!pR?3Kk
_PUe!M%BBh-)=w3X5X8uwN6brb)Msjis^&%gx}8|0ReHfx_R8L-ujhXyLi7aaC&#KL+DN@mZIZbQc((qPgEjvc$STQ?RIhlPB<<<
II4hGg5hv#(!MD7!b2xk-i7eBl3JQ<470?LrT!u-3*=EpTm=>QrfBOT#k$hH6t$&36?$2_dXn{?3)UAN8&DtLP;KDeEiGP8z&Wh<
Wv#&ODiFA5ynVBJTxNN-lwQsZm>sdpjVSX?B2U#oj!yH&((4J+?fs-hoi8X=KDTw%pj<nZm)`UKkcC+Zc|IrZ@LlWb6t=p<WvcV)
3Kmou&~Y@7q4BBV2_+D)Qw@sX0JRx5*?#f3i}FlmGQS}5cox2_Up@cWKb`5n(SH3|9~&w}mX_WPjC8`51GhKkj=o;kbd`IYwS}E{
!_}<E#OE2L@zD6Y@3}3AoYWSAXYYmhMCt56Cpvi(M&D!y+}7dwM{Q9p_BK2o`BrmG@6V5OA1{V)j_$bq?cEqI56!kbV=tz;Wr@{V
KY&Bsi~1GVkB7?su76g~y0@4uoC@0UceF+nuu?HwjHa*It-E2fO8+VM)4?#<d)jj6#k=VWd+xzx9rQyxM+YOZ0Z)#~v%r~bVY8pU
VFDf=xO;FJzry#;!JyaJmpbqjJyhk&qIkYdkD-ihYDN=;BOs_AI0(XP>vs9_b2agQyEV!GqJHyT&7^%(npW*D+hbPI`YOHL%#@VM
rs=r;lJ>&d9~7#hIl4a=TRdX$!N!BGkmh_=hZZk*Ip<Qh)i%cpOt0*8a*qH_zoZnd=e2vCt5OkN`=!a*yGXkUG~HU_zI?9+k7@xq
-;y4KUrajn_*{Q*SUXfEdC@ne{NBIl;`%nm+^Sk1JjSb@BbD3gxB$P$7D~6;(HKdU`Ofonu3he_!lYsvH{NBHNNCw7;DDOPL@h9M
)_HBfTOoVHk+Uw5(D5XK85V!o&vX*~=!H1m>5(Da3p;gUX>;vLoW-J-;2F-Djf;7q^N30G0r7sV`CBt_w~HQS9?JFUi@V!*eZ)AJ
lc->04bW<7lhVH2GEw&V=+{||;Zz<!Em=k<E5}Pc-d_5l2s6`db~PX%$?38~H`2Yh_is=1r_G4}b50s&6*G{k&+IClvS+tbrbl~P
3(UvEY|p3cfIzoF{uplxN%m~8Px{ry&sN%;y9*%NS%q8;+IhH7LsMp8WxryuIzi*TR(?4iv=uWOhnl&Y*2*QppyxRU9^CBJJ5x2{
Bgo}&CfkJ!-#YQZsyrJ0$u$lMRYdnK6FHL2gdC}Za#_>|+e_)h=tCwvd_tzVhE^j|9jf<xtNy;tLEJCgnl_SD{j|^Z!YevQwz6wK
As2ZE8YI4nS}p7#-Q8L9jkU0F%EjflFA<llb}a0Hta16w_1$xbuYgZyLcI%k@La6#%A*TB<E{tnn$g^tvUX96m0TW_-Qwwxt#fi5
++RnG+H`z9aENEP0gsjJs;#W~%hIh3u7vo2DDi<8o~0Jvu$+VG0IGSfkQfVR;3#D8Tfi(#1fkYQOR{22o6dfDGG8mW{%R28LWP@R
RnyEX*0CdE<ySZj0SxA@qBwcd^@F>C2BSWtK-OtBQ0V0r{KEG<JoKReKQ>`9Zq0kvEf<*Ss5Ubz2MCuutW2#Gc#<!eP6c0GdhI@q
_lJ2<XOdPsM5*g=(w4!(mwY>Qop7gov%^BwVgD6QnC20Pi-Ti9Q9AGN=3+V)ZMCoK(d+H7z=r2A6f0)?V(hNZ-a-M|rQ+sMITu~#
vxiaL+w$&CL7TOcYSw<W$&mj)q2=$f0#^un?Q=dQ&dFgaq|*XkaK0(t;aLGDYoGzcme(&P^V89@*a|Hpazh3m0JW)pz#~*C*BT@J
@>)Wr$E88SC#ICq^#`zY?A;yWWd>Wg;fA?d?7TUdKfkWXQaF1|^zN>(Taqyl#Wb1{>n<>U?%Ol`3+Vgt0Q{ya$$lvKaHbb~?rhrE
;L>(x%ueepFD+ZvR>{YY|Ch1vY*v=rw)`y?Y8lEZmE3{~f{`RBirtNXpppbdMM3@T?GxT~&$+kHhh5v+yIh1d*PLU_SbEm<S)9T7
YmkV=Q(LTYnj~UMt7J%nb!|Em#Z`Qe23v_lB<*ZZCo?Z?d(}^_!&NI8JSIzzH)I?cILuyx>_e@bMk8r{YF@X>Op*_`fG>^-KXhuM
INaa#q8+_Ji_x5?IyIfr$h@ql7)wGUm->M~JEq9*wJ)xvZ<m@MsZqa$3-6t?lELn7--7w-?N?7X?0--n*gu=PO?55rc6r}nC(f`q
vP=X$JgD-JAe-HbsWkAc8x}96vpT)6G51)3cA0C=9bJ3P=Ew+YvBe=>q_A#)+S%Ymi6a%MbVz{DXYt}V14c)RVUKBk)^{_GFz-8U
D2wI5R<5Ge%nrqmA7`n@#a$*w_Y?fdFzUOOFXwz14GKU-sIeO6*L8ctVb5Jwe@!y)@L4{5@JP4u&IUbB7`|Mu$-?@52tB{jx)n>3
K_$nnU)~ANH&ThhQcj`3#&J*C;&dCY6}7cPZu^5?_WC=%?^`0j;_NN(4A?9O>Ts!M0jtd;m-wRd^wmV}&!=+@ekImNrwW#J+b@gU
nbbI{W*tJ!VG|rLG{P0mKYQo->9T6c<OowMz!%f;2LwV)<~bTa$|h^v65n}?zL~xkR+)0S&Ncj69_Fz@KDYhu!*1rAngYb}@Z74m
29+w+EMzJVGC>K(s%diW4VU|@THD%L+cl3nsm$JyQgyGjOnM2C@rL{UdW#!rfHkM|GTVjTm?@5V3;1X}7~72`nE<o#gF6qJg|*T!
Be7ZRSMNC59D$GIOVqz4??brWt#BT`+J(L{d^&k(8n$i?DX^Jy%YNU%koU0xs31C5t|w&U4TO<&F7Yq0llQB<n5JS^-`1)~`2hN-
rd}7OsB=opJM|!v`q6m;N8x&EV&D6KE3J!TeTmfbau_dUQX56pBhMylm>M8awCH!yh_8ECXCBs|de_MaKs67!qHt5ZP%K33?5DKj
|GBh}*Zu7n@6~f7#E-@DnIv3QKFcNNy4d-RzJ#Nw40n!CiR2e5#cODXx`M!Kz@*fh`_KmbB=kbM4vHy@H?v#8OG}ASCEG)bN}8R!
wk*CtXUmp3+*<Xf&v7w)PDc%zJjIi9ehv48Ju+71x+274r5&Ez-N&%{kXwk#)9z<E4CfoVukAZ!zB813kg)Zo7(Hg9ycY?#jm>6d
`J6u<D88SM1UGqOeen|q$~)NNDEV3p%HsR^@!5epFO;hs5S_^W_7D%1%X$#@Xn*x`wq7c$41KFZmn7}7L@8VN)8s9&#++Hn8F@-1
3HYEdo!;b!$8oXP%-V+<IT7;!RDvxiehd<z_WK#Mexh}r09A>5DDhxCDXPff@|J256T{*D#eEUn{OnGUF>))4G^zsqGpAl2Lb5p~
P^+R)(HIJNG`iT`Ti0rS8W*9^+$txkd8k@_inNx|>Rc+4ATS?o28lIldm|jgeUqUXNeE?i_`vze@i`pGAItDf$`vGG-sw&c{*dvz
5AJxT{NhN4%nDSDP7`Y`udFS$9P6*tVBVBpWsbh;kjf^>FtPFsm0E}03XkV?5g{j|t#)sBo+E;^vkMAI?^0H!-eK8Qe1fdB*;Ff&
mr1hMt3WfPzeKHq&ShxY*ZWp!I%tU9_Op4d^-z5{+(Y?ekUnn9HR8tm9aT&#zi7_?`dx$mJDT~+Z3Du8_?dtAA^0)6;Jr!=kbsvM
B~BNZQi+ERYC<kfKbPtJa~bIG%lxC1T}2m#19bG^K|2%bomoGf-r-G@Z(7^kU_UNnyi#@#%`I_IX195RX%12{yl1`@?6ap8mX@1M
Wxa0B7nR506CWO5)|}Su)4F-LCHPaPu5hw0TxJVA852rj!F?WjbEFT0)h{m<@vqSc5c?w<0sfhsOo?5$rWG$CzuJ6es~5)FHn1qq
gK|e{e~|0uCB68Q_od};V4|aBNOUm!PVG8|WM_K)Q0gPy#%4bqCAeNdz2oqM*K9fL9+Pa?dsV9fQd3G#w=);LwN|O`+N<_FtR(d$
elhOgbnplC7;O@AumJmo(SD<hj<uWx^L$$|!h0cZ)Y2Xf=ATjd=)tdExBrCQ+57{6YMbL~a^L|-pJ&|jifawNQ1(7j?e8O@eBO-}
x}V<B<@c1ek2UJ>oE`JU2ASWvT_!RO92np4)5#9QRDBv!axf}ptu-|sc2M737<2LPED<-u*zeZ!XniZg^V{UGFx}D<qK0R--$7BK
R)yxZ=HimT68s*pKYH3jeE<b)e6L?mZhzjghrx1Kdrzi|2nLV)=4YIObI0uMHZg~`ocX(t%(sTN&-$BSOg37w8woYl`7kicMD#&}
@7!oHGMMF{iHnp+20!<f{5O01XQb(OG$?kPlF4<$VTE7R+)rOyt3j_U&c6z&GB4P_LNDF_KuG-eFoMnH6hfXp{rU=wF%FL1YC+N)
We?G@_W_%y3ILJ~^?p7=26I4WyE1Tbn`g9=S`VyN#cDhJ{4vJ2pdg(YV(Py~D{;4=H+AfSAp}uoUL-PUN$;sS)~jD_HDG~4*){E`
a(ktd<+1!i8aaO7-3h)n*sb3=*@%W_<JKajZjbMIu|BI=om{Oj@u5b@Qy{618m0A)ON8lUz1mdL#(I&=VfJ}G(>D^rtB0<3Vp4AJ
7WRDU6DY%LiK)DIS|M_r!mb-9=EfMsm4}c4*vwkY2gUPd#LqgO_-;i@5gXiU8t3X-2YYcrFc3+P?R8U6&U)n<eK_1pyke~G^5i)(
PH3h`Z2fTq{B^Kw2&Mb9<nYdG!u#{Pr^tg1q1?;c`XkW0m2nY%dI?yyVK_MJ6c`v|FzPf{0WNyKvNC$VYb*YR1GMqKJ8PD&-n!$;
5l#M5i`c}3pGmXd55oBXT-=RI^+lgtaRU<MRaBdDA1ObFdpc;S!c^WQrqj4AwLBNnjX;H|?0{2uNZHlbENBR)nfYZ%9}X$Plu&qY
hldjaPe<Ij(EX}>RT%BgNLcATau2w8!LF4fy}EBryITlg>uSt2f((|Qb&YOVqY~U^csqZ-&`<m!PQw`~R-EK6It{wYe}-l`mCd4b
f7=(anVzN3makF7s5cjy;{agAVwD5}wgj5}`I&>5LFi3s{cTX^&9n|REPq~(>`sC&=dD%gdMYNszKw2-v{GFXgpA;ssZ@^VM1b{x
j@?QC7r&ftJ1=m8>~~uSjA#TESeOn3TNF6$_N$d#|F7DZ-y85#|HH_ypP#)74!gJ1Z{ytf(YI!bkg-8Lgua0F(SX8kIqt1j{R*&Z
MPFMVeTmrAIJFW{a~m8VME>Ni$DuHGZmZJl#QW8ioOFuYQct-Z&tw?J?#p#%>&flOu9In>Dya1cyE{!hyChAGsW|HRnJUF;uYS-;
XM)#w_MLjjwYto^C#|Wk@x(rAn?+|<F1Nc#aEVXet<egq&U$J1W$)y5sP(p8xvR_spAMI|V5F<7hCY{WW#u9?Pcl~yxM3~xO(3Wn
7&9}PpTXD>T+7-mOhpJY-h8F~FcTnb${0?qy~8f?TUXD)!x1m=7n__$-JZ^j7Q;L|><etMRF1$qFddcay?qJ>!!vSi6wABZy|Zhg
IJoYWGx@z8Bt1m4apHcp(c>htq;)+s^h44bs!V@1Demh={ivU>Md*!4elLh?-Npsn2+cf*;)zfVOKmfU;%o+=ef`)R=gsR1FHOK>
+q#1Ia^Ngr#@sTS&V&E7%z$4?VsGkvq0dVALVKd0<0z<u=g60|$qG|AsBx?WUN{D#+}gENSVIjj+tA&|*lcZD?IPGLaMsReN6rp%
$IS6mRh*1J(jQ;hnORq}DS=g8gcN#Lcx%saE8*Dc0pC?0^=i+I>oeJd<-y9Dc`>ck#g;%b<*n^<b7O`AM5&}Ybm!;>!4pm54qgCw
P!iw?TZ@?`@-{o^tiNDWbuQx+$&d0V9q}7e&?X<NSv2!JGE{ihJVVlQpiKkUYK5?P=my?FE2zm~SGWcCV>lX=XWJsUpCzqh1O{(!
;haYtP0q>N-KYh`YCS&9XJ)r1r4HL&2<t;|=_F!6)R(K;{<G?&y{Bfh*ButT<U2WbEopo%>f^-<3@Hgu>p0{*G~`*51um^4+cO@5
ny^VbC_`*No7s59uM8j2&l8e*2!ueiFWR+r-6th}zsKWtV8Fzc-aWUw<~iF}_sipjn6$=X=~&?U^b#|}-ME$PCu}R#cCGBAsFklq
U@{gK*ls&L$QVJFZ=cF`l}1HlC|yr@{@RNI=AN(dvL^J0KSo)cN*Z~PyNM693~%usx2vMOK6L|MSo)ziY4Yc0e_+ao!eDV4?6t%W
u^12<+vYrnFY(tB?@QfQSW2>jLVlq!Rr8$3q<PKk!8Yzl*hafG3sh;1ZiVCQDAmf&k49QJa$O<n^#*HGp6rN~-N)BQ!<Vki?YW^-
Auz7`WWzbD&l^462KP_-xo^IoTgcc6#$fW<@FQ|{0dD}hK%h(KtAww#W~tj<CS&hc<v@;-PV20V+(tzx+G+45ec)yfxogp7R}H|R
9hq!yBdgVRmgQY1GJegDrhYO&{0|2B_p}T6uYf_sGLmy>#AtR1qHBA4Fz0%Ft(*_WqCYA3_gMIN4a>RO?>~-Nw+m8b83)c+=`rah
gX}Kw)k_KS*MrfdZjsUeog2iphS5%pR&E8mh66|a;0_Jrt1st9ou5MRFfXxI+(KZD>7QJr8MSXuUnBga_>}LlX8>NVS^doQ#emuB
5QL8lq&0P;<7#;;<vkbuH0)M$cRWH(bGU4|_Z(!n_QIR)dZO$i-&@Y-q@v!pY{BT_^9TD-t6%`pX<l$(cl2mJj;CAmQ34HiGM3RB
$y)W}WZ0u0i!ZGE(R8C+4{MhKD;qp~Ahqzysr~d2?$e@v9LDfa1d>VgrMl#GVSbJrd{i~5(B&6O|3tm^W#my3)dLwa!*k_!oHPt}
bsBBd-g9+fAAZ?*(~n`V;ckG{;l!PyE~Q9I#+IfW(4AJ%;ES8bdks3HgF#)qJ?eRUYMJ<Xoy`fek#u2mD40frL2CEq!(eNZ;T9LT
2Vc9xZec=oSZ3`Y%uBA1#L~LVqe>+;+MD}f(B8fx6<KfTr`deFG`lF5tDR>r9W>PwbOrSjHP{TdJ;JWQ<HoG*S0%3|6w9E!^aHLf
b6S{n*6Fie+c{p9u<g}$aVv!lp?H$-?`81@4g=Y_!5eU`JelkB*wQ!Y#nECsXr5^(i_ep`ApFWYrGHB1pY5yR|0a}$lU`oq279_{
XBVq*Rj(4g9`sq_T)c}`b%PQtHJdQ$cxmaEecDMO_55nW9+X@j`d$zZX2+$k%m?$UvlG0mH0}|)SZK0Q0r|;|*NQHOxX}gJfyfu<
!lkOq4$CO{4y6I#vYyiuRX+;nq0rlLl8HdtWA&oRX}+EC=NRXLW!s@G0#dZwmQ(l5&2rY*#bcy>{LGXrVLj?1FR?NpHj(tE^g>K5
TrT0U8V)|AF4gfLRBv`@Z=N_&o3(Tg;jpFwi;LB508dZGtwfD$+KIT+Q~Nq<bucC%TLe0NHJWsRr5?-8U_SJ+U2*GAzBbhih==A7
+@NB0P{PK|TXKMI7FJaER<dZm#JR0<;%xm)+~vCDB~E8d?+IP>#+@F3Wno7+-{3{H{-t!GSlY81C=t+DymT&r_FjnHxtY&7uG|fD
pcv!;$rM(3@>EubUpaMy-(%|kIdcd5b3^|YnW+F(tMe9vJ-tfq#=WwA>YoAa4G9v$tlCVJ`T8ih+4yy!nL5_Ex5Eyxa1nvD8&@|K
w(qii156qI%*3^%C$;hX^b&$Y85x$_DM~OeCBI>C)x3~gTAcyYWByb)mBA6|dfl+@bPFyo^h9SL-9#_dE^S+bDRs3idknr}1QnR>
c8_iMUF-SW)DZg3<W$A7k3AhMYOC-z#dsOpM_G|YCfobXcZX_ETMjKo(+c_L`)>9Hj~%Z}sx4h7<2t{<+8k6}H(kF0^T9K`Pd&}$
^kiFQvwoB|rjP0UOst#^Mm=PqK%BOX;m{<X&Fc$BZPy%h<O=^JqLF1^i9zlzy46N`>V=iV1cc>$;GBD3*|m%>F4<@Us<|Jqz3}xu
NSFwGakWk#h12&{-=~N~@cJ6zKuN=|r|V;vg{7G6`t$Ge;8oF0<ehXh8=v9E8u9lqF41iJC_V9urR}-;j-|Ku*hS~7+ZUo{T)}D7
l3}$<;<ED$is!?-UgL=YU?9Bs^wZdH5yXl-kY`Hrogyu1W0^g>;BDU3_6>!g&v-FCU9hfcXin|gE8g^9^G%uGME76S0{joP@cMvN
<94{t%7cDsX@y7d{KGddyxMA~D7ApkhN)}kLjC64t01AAtHLbiikl*xEZn=Ck<`j@oEKC92J`lD`Q=RGbEolOwY%|&m^<@i@Iwa8
mr{52=smc{#A@u@hxPc2F?yF<HhRCdMR-sL6dKvi>F$t{!<+{pz@xBdlt%Mq*tJu@3+^z?J^W3xX8Ep{3<~x#^84Z4VOA`1TSQAQ
Jszq?;gyzYZc*&kM4BGKT^}Qba{(lP<L2#dwX-ZDt{?_f=X7_72oXzmHz?2}lK^Z#T%2U-wKC4aBQ8;@cfIXB@W#;4cF7bSKzP^v
{jt>P0P8QkZXwev`Key~&OA$G6uPA?MnyIyjzMwuk>;0TFH;@XI@VVTB40)rfRBJf0sz~x!;fUOaF1oavf9j-;&DlMF-oqO&9mwz
)sxUkwcD)B^Hdb?##QHqUq_KSG8VCV=*_^!=1$mEB_gQO&wXZp>We>H+WdW|!GG+uw4PKXru}8aiO|Q3^5Y!Pw+JoGRiWqC1d?v+
)M{-yFYHPm3LM^7Yc_G*|GdcXf4B(rUoSHD#zfldB(b?3Cc7~JE(&i^ZYuKiY^}*NU}34<lw?#ve@!JF{gl-9zjLqul-0j!y!u)=
S*yf%SOBlx)<^e&<M*hXbn`&K71q8Qw~ZJ%6j3kl?_bP4qmM@WF;i;nnZ5Ptc=KZYav-KeI)fM&!Qor;!nI2Bt9k4|<<2CZvN-?R
uwQzCyvCfloJIZKjp{Cnm!M$oAKCU)nCtH-!mDRrcGl(n_Ite@^Jx~F?LBXAKgPg*KWARne3-p9|Cpv@QtYZ|tx*<)?E7!yUPdU`
&AZn{eO+B(&DAy)y%DtXX8yjmo6qn~;+&-bm9%wHblw}OKe4Uasd}4DUun=+Byep>42;$j%DOBrt@0Htg#<R=xv$k1J4TVR78k7D
J{$QP;8V>WzEa^1cSH5+4qKj}mM`w0uxn0v{PBU`dtNB&OWp`tr`8;4w`FY!4GJMq9&K;OS!-_T4`y5H^EX{Mte#nVEY>1?A`0fD
D(_DZeuunko0Zfx)B6pPo=%=Qs=m;nd-J?Le}?s5+}wUuKzuqM#a(+#VUc=S!$_y>S7G#dsY<U>>`JwkC)Kc1pR?OpO=1gvAVl%8
bP~Bkr{eXepFa88x#J3~Ab_2p4pz04@VtGK2LRndD;9`}pf%2b({Mk`R(+i6(w$PhQeUrmSmaALSqzDvvNry$6@Mjd|3fW;|3pjY
x?A4z)pxg(v+89A-sEgw{LE#D?F3%Bxh#MDExSC{RFF5@*Pp9Te&=TYD;8`0%jymvI#VDi?}tUwsQx-;(|>%w0sWVD1W5C*Koe?X
ZE|8o@?eZT<-tsCGd_~dj=|ef-MQ7?P150}dJxWsx~mMBWMkbFs~w%kyqk@k0Ya{o3*80zDfMQB!%H}s&v>u7Yw!A+6kf9r{k7Z+
V0kOl+#gkimnU>zd%dOin)r?FhHRbL5z`+YlgFX&4j$X3NrepqE`U!%FE8d1wA&CEbT97<e0*sBe7M;k9O_pX;UDk*ua<DpZniMw
4gn7u$+Yi*@k2Y~rSW(Ny0ZYE`hZQC^M}yY8WMf`o_Lx><QNR0`(pta*GVaHEB6Nu<-Ibv=wbTB{}87H^4-O$Af$U4MJp3c=LXME
IGkrdwRCWH$x)6s&T-u}N}OtVM^1-{$CJ|U3PBo8p?)X|HY-KzSE;d4(xZAc206PW!Oq(mu2;(nJ78UBU|Yeoc1R2GwsPs05uZ^j
6Y|vnZ96iD{w`GA!p?Yus56?Yr4v#dXM|mvKbpfKF2fzWA2rIR8MQ;&3|M_oKX(N_S~1*Xc}b~0?Nbsl1`5I<W4Ps{oGka#i`(<d
u}D*u7XBGufqL`Kd*qU5&*8jvZXu=k3?8a(xdg2Xo*u*ovn*?MJ&sgP;)#nFq0i%KJ5i#2ONZpwM(Fq^_H(DWKYBU+s~rE+r2IT3
w{Y#A2iO#aLf9FN<UOQbrn4+R?|Z9z;W{62<j+<4pDx5d=D_`ZQTT5?K|)@#js%J~OCLPQr|;~%jbLh4T{-3X5bonhu+iQVbvquL
m^BT<@>p{NoQ2ehmpa6*c@;GmkZC6Da+CWStr&r`r^)_SsuHAtW5s)RtMqlF7tGGakr?qwKwSH^g@+ccHOC7px7ThXIonFlt!<x-
GJmFdAAyR|*@Ge$Mh)*KU-E2Gi$hvzp9(kVvYEZ(vmCjX)`ia^50YE*Z7sEMCIpv5Rja>?x2iIpiv4?b786|Jqw*F+ilWdRt|EP1
)BF2yZnKR&wSLuCt<y8~@L~h@zwZ<?KNqA0ShKjIHv4){VJ)<50-4gB%@{`~CE&!)7tq~J6elgYmSug0mMyWcw?QVQJ9|saS-YX)
1rDau<!qW^kLd9%9WcwUZ`?Zcloq4a&|j7kg>_%7@*LPk)EA9b$tcOEe9V;YTy!4oknH~42c3pr+BN3lwX+w~erq=0_Zm>WppLv@
$zdR7=OJP`t>`NNg(x!dLLd#mlDaN6dEqk)Y5)OVt@6E3{}cz|KheYyOR<sT?9sf7b&7f0XfL9?@zC;oyE%aMdHI^drO{xB^hS3J
uU85xi!8FzRj7?URGMH!z4Vy0&IGozK#$)(_C1i?@lv!sFzbrmiW-DH8ac&N!vJPJyBX&fBXLOi`0R<mX}J^Ry|YoGkKaEOn_%Ck
+l$v>ooA7mpLXk<!{4aiVrBlAwHpv`waZX)%=0Eo#Ftg?ehbvbnrS_;47T?kGA_1@mt?91r=HlVGKpSqP!52FYsw)?{SWF{r0X}0
dW|lZ3(v)&c@mm>f!Xbi^Rx=pA5*<f=8jvZ6r%+eJI5IPOl@I4)mLKe7Dk^zWnYC}!MHVqZ-H$+fx~cspI&Thdd8)@vz+Dfu_7Gm
zhI;Iy8$uOME(VI{g(v5_xT}K$3nxY9opp!VHWQa1LT|4YGoRXJ^&Zqt8hSWwdT&UxVX>MZss_;`sJ=@+zN+aLZzQC;nZ<$8lvV9
k)nzjo2?yJEmGMr2uGJ;D+((~a#_yOm?73+U)?)}*I2X;r)GdUNh_2`S-Zd|hqP_FaUl*hxq5jiGwCGY>4u3k>q2wooSyB-anaGU
8~hoZ)I#rW7ng)U%}3-CXgl&_@4M<4r_QCpN@z!PGv8U{bf@0MvAC-*zGo&b)uei<Tm;*#hA}x|#(i}<lx6@!ZwvIN+i@bCzmE1<
(|w1lYJ-wZG<7KR@N`KWjaF-2Z@rY#vU7!0V0T+QhSC!lqziNqPpFq6tPeMLxQ@*uexA4bX6Fp|Fni=9-WHvj%e*n`cH!q%-e%-t
%~GLKYeyyD<@_2B$c|rx=iujPZJW^+K&ED<^X4+5<X*a>=^X2JSmhDo-eH65S6w&Z9)Eg_Z>!*wEC$(l#+p8jdH1?FqOo;@WEP-i
`WKX(af^Q5c0_y@=2`nns=2kH1?%|kwAIVpht>F2IW5vK^#I*(Q@A=A^eW>it#0@8D?C0T6LvF8HRV(B61WQNRdQ64MU=(2adW*)
xlPfa%Z4zWhTBc@7Vh5GMG0fH*oVpqlk$>e9<28?tjU|U;s^LP(7PUjAn=nPKL;1f1wXP)Eik0eGgth56eyc$f}E@{F{qH)Lz95m
W_KUfV;<bm+vISO>(N~+s&4HR=N}VT{S<fU53foS`Tw}dUNh&K3uWvajvGg?wd!{x?BiByWeHD1%7SQ~Pe;e%tF;1Omsc_DV0mr5
dodk0eq!OLc&sUKA$W68=g<MA>3%TlzT+PyEiwxhdsWFCueD<%TASX)g^jU&C;ba`2#!*)8j5hz;M{I$ET`RQC0UQB{UY@WxCbVX
vJ<4CYhDM^0W2R2iP>>3pME`lq|!}MyHHg;F!vD-CZF-3UdyDJn<^A$S1){r0kN>221qgVB48yBp4qqo@|eANFoLgegJC<FB*wlw
xR<*VX+Sq2S`0_<&lflUpY;U%w^aFNclVc`AkCU^m-dq|T(?`vt7Kx&w)c8Y7u%ydRTf#9*}bN_K_u=jc6GPCZ`;tJ#MMSEm22lU
Ue3DL`~*-!E4n&a+lqO`ghwxGKbkdFemTsZRPGz8{$cY=B4R_czp#kdJwsQj^_fZ-FAb^BzSHSN)~e3H@b)~3@w~S@XL!B6mK*_l
G!)twCECLeZE|r-SLH&PY|v?k(i$&zSEmf(F&Nv&W`Eh2=K}0mvbFgjglO-Ok#{-sU^x?!^L3AOn96N(8gy~Rse{nlkpiKs@?~I?
fa%({aFU*@dJ08jNLUsYQPY?ZviR6o=NnbSv~d8{A`nTjcz}%?R&Q+FdRA+*7C6*>#@Pp_&ut!bI<>htuG2TPIFDkNUeBdXZRMr}
H)>z8zm$bf5L3I`rS9q&<vUqttN0}<e&_9?%G+&onF7=X_F;F_{*h$1Qg@9-@3a?IQ|EGQU+qtGKkGia&;tz%ZWoBN(`#2tky<$&
OZ%Qcpb8()I8?ScDCp{;C}L{&!rCj@0YM2aNYfL|ZtBijZ8f8$Q&s#GtZu)$`hE&+zQiM3tByf{tCiKqT#e8bIvr<&t5e()B8WaC
_}+K<9Am#mgFY%7Vd-c`ivfB|r@Ihl+ylDUDLt=rCWx@w=bx%V%+7jt%-^Gzg1$TN^C7%d7i|bu!NrtjJN9JL2Qr-*mgyA~*|Ff_
59gzWdlz=+kQ!^F1}xC!{WaQ%v}k2YGCqD<)$8EeTfMl#t8uG?HIfqd`_g4z&S#@il^G0>iGuIflFWNWR&Li$OJS{*Sj((uTj!ki
@Pe1OW@xq0sFgFnR8!(LyA)CSJazT!Eq}VrDbO8gzkDC^Z&K9$H}3nt!yvkRiU%^9tq)JH0qSI1K0Sf@`(_#ShC;q14g#8H!y-=Y
x6`^3P8Fk2f1Ah1;rQx9MeLlP9iWGzFTUR;F;0J9Hlv<kr+&KI^evHe61&3{W}C|R*_^IJx)b)f?e<l)s+opuw3?-2)epVuqP44y
SJucRSuC8lA2nptdL&7CvzszhxV`CQ;c1(9K&qopwf(M0>ZHCJE9n%HH`$|8D_0xcoe-JQdvAViH5G&Paix4}MW2!Ten0Yjdf7ax
-kn^GmfhiOcQZB)VX$~D+3-HTa`yUV#1{H^BB1Ez70xHsbJz)L@^zdPoMZYp=Bv{5$v;czKprYwiof1eq41opptEgIIKtgK@*ZUh
p=_)NUIWwhhXGY7cRfEYz5A{m?YggvtTFSFSfrCrYu>0TP+=Ct;&-3zm2};VQ8k_)hFZzJUT??t<|_h2r!(%(#{SgVYR~=P@ypeq
{5Cnwzo*Up+pN(qxTtrEI*4a0Cc_AR-A5F@w>TAVJPsQ=<Mhq}*nT{=*G#Lj(`w|s+H!wM#2v5EW*}~(mK!@@y3?dREKJ^cIs)G>
ygTjQnQgL_FBdqJX)B*kHb1~o?$3oAWO3<pZHy!oN@~>Ustm2>i4Wad=d*qU{cgrdyDzEl?C%lV+SfOiqz~sn%T%6DPvh7gwdO9+
_XV^$5O!RJDEaXN^@<lGXda@6)2+vy+qtq>pvs*Y%YMh+CE{hHFfV7hT3;@1<3+j87Y-l{GvDX}$Gylpa1;o(dl=+-XFs)pvb>JW
5WRFId=oW_kq%Sq{v)@5>U8A55!prkHnYL)kXWO;Z5iE62=KgMho};72islyUIJS7MTgU%CMA`5ri|G~-Gm-Dxdqgb81vUKaTHIq
9LX%APLO`So3(0YgQV|aIIt^lwly>PTq=FZ`()MsObZKqTs@3}rl0n&QN4{E@n@7r1yvay4ERQ*p7`8uHf>MG%MhTJwMptR1lB|Z
A6pi1f9`GY0&+r3P{#NYT<_5BzB{Lt+g)$I8zDp;M<p+ohL3jz(%xF*n6yet9p8}0)l+X4Daf^(&+(P?!lYX?BawXjvtv`zwG1ob
hnL3s2Yr!ibam$c6u`xAr!De}V*Nd64gKY`J#Sa>v|3%NLcbnXUAfY1HOWm5vFd$ZXJ<mFF?O9#?h9;s{{akUt>{<B=jBgi(E1}#
^$*q6{;TZkx0j%T*18kHk+6M;>h-34P_Wo7@zlG#V7%(`dG{gUFhQj<xfggY1HA^v8nu{{$Ac%kUN%ugSLXeskmtu$S}Bh=VH*bg
YB4Si17apu-)r#BAq$f!e%|Y(Uw_shq==y6-TYz;q}GcHwf$n+c1|6wLx8(s{OmJ+%Y}^H7bz=Vg;8aDN{s81+HjA<Evv5f^Fel2
k9xML@lkvY8ytR&5r2HMd!SluKBFw#;H$&BRVu|G1TCuD^a9JmRYUf2UX(^qvut{7V^wh1l)spCc73B4kCLXGg3MGk`E9lq*RdcG
KAkcq(YR@L&~)UQf7-XIrb~x@v2)3P)xoI$QU1Y+ltgA`6UhBSZZE52+;wR?wfsJoUd8JaecWDWbHyOFgU*k-js8@NgO~rPZ@2!&
R@&g>DUL3CpNHG|px}9Ql^`3}TFa?kZ*G$9G#rX7X}fInv^AYY)Av-TdOH#*m7A?m<!QUHG<`??Rf<``X;GCs^S2v25m_g8LSryR
Zk6Kjtc^ENy}oId*hq_(9JY(g%}A@xAbbXwg}Jx)_|HYw59$y<k1a}@!IC<~%W*RXTcIcO*I@nNnjTgc5Jv<Cw{R~>G=<pUR{Qj8
rrS;eB*!+PSh}l~XteNuoC+6et_ux$(kih1PD5lX8?t9g$0M!fr&hHI43?!O1Md-Oyh{qMoQd71(pJDWS%KGaJ3!m70G<?N9#3<4
pdyHtSbLN`4($cVO~vmS*XY$804~B4{Ne}aLkG}i+}5h|tUvG43yLh1+s)nRSZdV<hXFwMYoa$eZ)-dAdnkN!c$yZoc3GFYujk5r
w`Pcmjsck7M_iwU>!P|k)0d$moBGIma*n|??(*?Gx)K3h1JREw0gHT9X?*UgH}22UjZ&GTz?z7)!GO3zA&2zKN&DjJ(y6k(SKriX
WVa)&z)IEa16)mvZWmERW%wRR-WLeg8kM)%6tTui8HlG;$F^Ik9+JcP@pL)%sv{ADovD3%4q=dpkTMC9r@nmHR*lb!JK*u)r@*d$
2rT;NoWIuJ1Qx;m64*JuPzuEqiHi3t0zSmuDZ0;Raq+c>cpf6(h@CY*Y!jaYqLn`;;B39$*gf(i$96%=3(Hh9sGbRogOVuouGA`)
1r<(>Q>+Zd2XcU^n`YGklHEbGUJtBy%H>)Zsdy*1%pl`NoYPyXc@saZU3WK>*E_N>QM-1pxR=d&j8v@N4%Ir>?WA`jxBdF^bvn!%
*Y~w!ujxoX0FQu=*6(D!;*WzU*%@mj8)fr|k$obzt`Bvb7NaxVKux{AO$u!^QvHM9r@DMNbm7GI>ocHgF5+TRsaat@*nv-FQa8%p
`|e><XN%5zQ{SJu<<%Z|nw?&`a%d-O#jCxPtyv;-sr<Q76H({3g`JqpKj-V%gVEX6$NiAPW8^~WyG4w4ENGWlHR*&5N99+$QRePr
u@e{tjyo$eLvG(pQeCBk)wy$R+4G0VX=Sqcc@EtUn@-Wb#b?(&)!e;$=RWcj@^eomkcoK`pzOQI+K)c^es=CaNUOS{muj_XTvWW<
K6KWtm69A&-AKeF>!=36%+eONjj^l5e|DWo=~SA~ll|6&jPemIv8DO8e*>V09Ll9^N7u>))|UnEGvUOh8<SU%ayJ>*?s7&5LKgp6
L65nvk`)$!^5@up5tSmuaJO{euZ|kwVbpA5xiTeh4XtX7lIVs%?t>(I7Q;tdawR+K6|Y~m_eCy`Q30CtNjXJL2W|o4z(boA_TDJp
&~yx(MAJAVozno5FY-yJ!sv@y2ehmg^Cdoek0q)od_Gvm7(VlBEgH1VeeIbUL;unoP3U@@cVeW~9o-h*KHpsPtp|(M(heS?V|2K-
YpJ}f<oxR0-~idci`6`qih_%EIZVeylU`A4yw3O}PmVszl&WjN4Dv=Z+~@)iMzJ4@^mIL<J<Cpx_k2sPh`U($a_peXEDr2o*%gM!
Nd}|gebkw(`&FeNDcEy9z4Jb&SKFvGK0VCsl`@ZBdsvs}+;*{<>eusq2JztAu7D`XDl6qCMFVR^6qz-<U!rh-#9X6txVWT?2RVeO
3DU5tV2K{7)s!kPjMW=bDw0ta)>v(vc{2{&B<;^NpPslbBQXtf4vHZm<Bw_sDE!nI>)$5scPsAJzYh<E*P8KMkkjEl1uNDo>{W}~
@~7@co7_lxBeyI>0?n4Nk3$7@&-NEr|1koK;rufhx=ZRy3h;s;j+Q_Hzw~wAZ5$98j~7JHI*L;i-`m-|cy$K5eo}f)p?9C9Y%*t7
#xr{g<`CyQ!G8Sxn!W@Jhv20i{A}<jy^@I;7YoIAHnW6%Gdj}PQyg56w<KRQXw3Uqd_Cq}A5!GzvNz~6mxfj<@PtD9LtG`C-YaxA
NLiUQT95r^f~8-bM|Y!P3Jv5d;dkQ<sCUE4BUg=SmkWaIxp^U%=QA2q?5x)Ke2O73_L{gbIp2c3E#TK}S{-^JFhV;wXs)awPXpW@
O<`lzq9k;B1)$IH_WEMHOMCSG!sq@7KYNGEUa`katG1d(ZYsT67jtX(Zc_IKcf3|ldBrZSXHL5qwb>y@)|$Qk6KWwQ^L`aZ@uSq7
Sa%dfPJ#U;L>-4}zqUT6+a<a_ur6lts$qAAI!cZ435SpP;d44UdGWkyR-IaRya7=M*cF&jPQgR=iDjNYxdF#Ku<&ii-4vhYR&(R$
g~8x4ZLG9xN+u`t>2>7;x>(FK&Eg3AbHqvYxZ!vW@ae2XyzP6n?jp`Xq!w8R1(deeYOb_m^GMu_z3n)-8Rv<;svkkDFX1!=HqD3G
ITCPvB8PgcO{cf7X}UGqeY4I#U!{DQmY&_=K(Eqm`dYlzw?f!l=PtR(tIh5OLFWY~TtEFOIETk}6PCES_p2YP_L~d-7VgGBr28*>
cq!Ms7lf@wquHafVn?lI$Q?CrxV>N)f6qC$6o+=hU2Hq~B5xdtmDL$2G$i=Cu{Dh!rR@|60w0|hh`Tr1t`+7I*&bBy*W~{0$E>W<
!gTQJQKMB4j4Z>&tBdXdUrj%<LR#8$K^S_vEehD=v5ViOzMXdJ{q$Z$R$siFAF8AC1yR0yoX-4rD0p4GMHlPj2A&SucR|t%A1R-C
Bu0o$2o>wS!+o>!PW|ATca-z4+Q_Tpi|lXxIU|{s4l7&nax<w`x5xQ&nOD2xNj`1p$=&dFUONt#+@f-or4~yI!=0TbhnflpVxABR
VrT%vO5BS#p837sMYnjgyzwg5e@}^~{n+i>uXxZr_D^bchFl0}Iy=s?WUQdmKB3OGO{%Hx8TfUt6;HP=j(yt3HpBaw^ASJE(XWFP
mz=ldy{p9i^9OQFy#{?UtaGj?^1647y)AcjW@_nIE%fI1-v0KGw*M;+LjRm8Rdvr?W)yCy|7w!Wt7jq<sMo*Ne&?gwgVASuE}3K;
#=H4$xLhVy2jHDOg*d^wp7BGSQfjByap)EE)qH>frh3gn*?8%fwC6mzq9T|lwi)>I>mgw^&OB#dC5u#AGB*xuN_R7Z>Xj#<Fz*&0
EOt{7qPv$Gczsky(tRxw9#ZU-$}$NLaGL1j(5|Rgff8$ElX&F3)~D9SVxJ6@_*J4Uz5pHR?u@&rv#3WIueB&|?ZQ(ztxM*_&pWfi
8wKUE+#AnVel@=*wMI7uM6O!5KA|}4u8rr{CQgRk&9m_oo8@MQygZ;Ek9yNuU&Z9l`EoPUOCPPhR<mx~Z-_-6CT7o>E%rR2eAbuq
)h`eA|Nj5?T@7E1mjmGjLXDhleg;q9+XGoRr;XiSXTz$)l%~JJV*ls={3q@8=JjEvH=Lqf<_bsZx_pAbTeVG}?(i0Z*|+3&UsLR~
S|Zmo@{ZCFDz`@{*XekbWh`8RW?;2f!}(|sKF@ri*nhpN!&Nu%?ON+ne10;vEZ)lEVl9=R;lewR;`U-!)Kkl*5~_G!EIbS28o6!`
4}344mS*w&QQfz`BzJlqFYaBmQd8|UM5qc-6`X5zAFoh-&GU$g%cMT*TEp2Z>us6cmJpxk+1bQt2dZ9fE3r++9}?KD$<daX&rXeE
VMroMf0?~Y`_~I2`(`q*wc;oKuDnj>MceM9`t(}ZS&v3(-0s1ZTUk*PygmVFYs}GaeAbD$3RGtkn_FgfPwp3}Sr7BsS!>Y3q|<A=
gVw9tp<e~Z6Ng@*2kpr#$TH#M(eB_ZZW*`VvD8`l!v4dfHoGtJnxS*gn}<-0-ff<+I`w;&$N&AC7(oAx7_7VaYjP+J>xa>0nB~q<
tL>()H=-s~yL}28O-51cL-Xf)`oHOI`RAc-{T22I^U{LqI-fy{vak*QI>*({hG<>zSNoB5Hg<D?e@>${;F4iyCY|;B;V6zuv-#tW
Qxl#fu(sSM+DynRytMlw(cOv3E3Pptfa=Lyu1Z%;%lvG2bIFaX=J|e+F6m<NO&wi3(a#R_<Tica?BZ=XX@+~y!PVp4L>}3aNpC^H
UTsUfvO}}_yuwZc=FSC2#hTPM&4{V23cB4s!1GW4G-{ZDJ-$OO@sYY@+)+;%xi}36VzzK8yIw{P%_<l2(V%p10Wkr1cp>S{>yw~c
JI`tvf{D(d;0~NZMfz1|x&3SA&d*bX|IwHg`C|~6V?=rpA59Ox@&Sy$zVIu^1phRWE$q*Rn9&WuU&GOQG${4j)5G9gWM92$)9k2=
&KFD8=JtlTmKTNI?8XmJ{PX>^)A)gHUl#=<AbI%Qj|!1?#aYY1x72mRi0lr>!|$h~!m5&Oem^+@%R!!^3hu~9uw~n7LQvJSel;aE
e|yyaF+C9Zb9(dNDiMjm*tPmw^nT>fz76QN>?LfT_H)&)lR@J=no#0N$Q2hjN38Ls5d|cl(+IGKM}h(5%4^WCuk=GSIPmMt*t_@P
gbx?^+Ab0>nDq3PXe&<#aw@xJ)(UR*-uuvjOcq1Pyk33T&TS27i~O#PykMXdmNP_o3gAXaepCZ1mzl)O4hFy335PTM8u@P8k4Zxb
(=XOzT)A(eg@y}U;lk{F<NTTX`SixqcUPc8M--tIm(}tcEH_>tvV9o0kGdZf+GOhsHFh0*UE6Bzdh!At(nxE`o<CS<R|1cW38E#W
yqXA>t&V)^ZMVjSajWB^+uM?(fh!_-%6Ti$0NKJ!*z_)Q=nXLDy4Fjoq4LH+U}+Yg_B@z7aDGTx`XlWx@ztJjTES_{HROGDZFskw
bFbq<R$g6hoHkCTG8gfD1UlA}$%`ct!?5DLud!*_VC8wt`yIW08)jW2=E29LSE*h1yh+|?O;Kd^^RL*k^>f$Ze`fXJfB5m?-${9E
5`V8Re&a)!iTvGIwDhQ==q%K1tvr-2uj`kS6<1y|0iF)e(@A0M@14fI(+8i+qp%A(lp0)Gk%bEAMcOY90F?A8{qDUcqdS*Zw_3MH
Pfjn0pwaX*LF>EA+jJ<Kh5>G_ml$L{#cqaBlZVN;YQlx(V4}7L3Bx1av9f{PTRMRzr2>LXB6(*fwILJ0-m|t!n$e{F&InW}K(@Bx
pwA8-yA~mjLh&#M7Q7}j!DleL2a^^BRJv((Z}@dh%NKk9IfG2uH*Zy4^tSzD=ei0U9}I3L%XTjJjZu?2+s@=T_tUk^=q*EE)@`cR
on6Hz6U6terXC9vx+om;=MuMh{CcI8%PXuKK9^C?GE=6DKPsK@;hogL?MB^0h{TRF1GY`J<bvpmJEU-5;LDRD)|*ytfIZyDsDrP7
DM;mL47?AVH1vLTVcq>MBL3x&`p4OA|NZRF!mA*&hxw=Z66Q#|{<v^TC`*=Dn!`r`PZmVdD(aJbK+K9pQkg1`?}4<oJ4W3dXW}{u
zFRIB;}6i0CA(KcmdpJAQTDFeigL@A=&O_)^(dCRxCm&&8wiMkTm-M}90e5+k&7sZqCWfa%gpty%(YkTR@K^^KjsgeFd{~b-eW}c
m`?X!<XyXbp;@IVWc?=dcvXV#Y4ciP9ftaFPT>MV?+a{}{pWFbdKR_eQEYaPYsR%iw7b79q*Crr;-o#C7#KO<9ToZEENAHOBUZ@!
$pyFR+hCbe*nw%B(R{nZw@qwaSFRx>LPlf%vfhW=q&1}=z;VbH?L(h~JtHUH?jm{DF;z-)<1opzV|&D6N60)8%W``$&17Bat^-aD
uI;OqJ;W25%<Qbzep|ODQ?AW7?Z7^sbdhM6;R1Uej5e845pn*E%)l+AyqHFP)|Ha(a~MJDE~@@&=Rf?hrI6pZRO_ExDv_Q~{?<93
k))t9_nXyZMpIHAXiRpX<Sm9&n_;USb?pcjz{)1e=4}|N-K&z?4j5064D@;;wTKmzQMc+qExpEPTd3LC#%CO;1Ralx&gM5_zESO>
yA4@s)y*Li3E>1-?+0?JTsqMEyD}z&v)kjO^}bdP#c+0C7+LH1?C!?n$>xUf(xO4^{jC_cR^>rmR!nH2Vb@Xbj?~UbWw(0Hn%!RS
zG*$Tua6+VYQ7|Y;>+LwT94vuN(lEk2tV9T8;K>qvOT2-2NNb)A7l)8FuIZ+Yv_b@-jGm@v9^oB%a$IcL7FtB*QD6q_1ktMICMEa
f3?mCRmMPOZKz^nTfg7L^DM=(8sO?QZC6EU^-32$a%d9mj`_m$GJ5(rkL@C=)$&1&Y!i6=YDJSlMl`8+Hc$=nuW5-tEN1;W`u<=!
zxGe-&;9cRr45B&;{MM25XZA~(u(h%$x82aV|DQ!nH#e6LE1T&#ws+6l<;al(=`Pj_lIMD)24dee7A0xUxt-$#v^(Fw*c@Zcs#3J
U$s%5#y9c^PUY>CxRE8g-a;W@|Djub@{2Q}1=tI1B*Q?gdLCgcQx|6^?Xhl<MWL}^A)0L(*{b%GDL%oGG=8nb`Kn>kO@p;s-La11
SO;&}kM~w=ZUjzInbPTNc8%Kf{8(`$CHAiQtGwu`*FvRzjy-L85%*wkIod1HdM*L@b>WqbK3lpYm+=KFE}}rMuPknt19laub6X{h
`}X0GUeKWD6JvOc&&I$qU96WDei}V!rObyeii|!$x~gZl)+9iYrm*J*Xmj{t!?L?qX5a|=y!4rT+s><d*2c#3RSb1Y;jEa$B|PS%
&(M8d2RrmF>bV-p^;xHf<z)gGdvk6ablu%59&{U9vv~uIomBink729cp(eBO@xh7m1Z4M9$kaZ!9Sr}lzWoDS6aU%#BRTgIUpN1(
7PN%M@&hK3p`B~WkVyGc?ZHe|&_Th{6;|cPMR;%O+r=Zc%ywy8Ej0<Z!1@J%%!oFJ6y1?8*D8h?%-QnL?%qxuFb|CSJ^Iw4UNKn)
<6soJadfP8W}en5DS}F<Dr@dK4?pfG?JODEH%J5@<GTLi*`0qAYyRoDzhX_u(%LP(AMo9nt`*BAhls3|YwZE@`kL^A{=DDDun$W2
nbDa6R#*IS=&TzX|EX))k_chrL{Ew*>Z1ihOZ~Eo!1#nN2e|oqILvE@-G2JzV_>^1Z0LTaz~5KhQn4Ymm)ESDEDuDYGX+LlA21wl
lqL&zWUkxFzSN)ZwAAYGIGeZZ3fi|JcWx9eLG`7m;JT*-#?&=G<I%@WoAK?=&bEV*AyteGrTK-`ZEJji;y`V>3nBlQ7VzF712i5U
+S^{!eZ)n+US+v8Z8eklR7VQ?f(K;gPH(H=rn{|9$)fJUs}lsYUo_Xh+VY+auNq7H4G!NB3sZ<^6<q8u`kOWXnsMWi_$F3MA2(95
vipcE=F7~{lKJY%eqL>yQNNp{X7;L+Wmqi24Z2`hZPnsFZs|2>F7xd+zp`b++MD4t@ynlR%za+sqK)W?4cCZsAZ(MUuioxcy0w~C
PR)6vkzC4~Qe0XjRj|s~<)T#Mp4HEAVo@ekBuvUVq>=Rsq%YDv!0q+>WSrA|i6uH6Ki`k%{Sa(&p@JeuXR5Cod^{#8x8B5SC){>E
o^L47^f9~K!pmsOcNOlV3n|zUJS0<4dsCtrpis}k1$I71FX_Iy%~vIHJu2R63*k5qjW#uS^zLKVrq)&iq&2G`8DXiSyslJV0AwOB
{FJjk{_@a2N}*f-DsB8Xz}yYOswM8CBQY$>mYqNOn$d^(7OhEjT1<+g9nmm=tm$0ROg}5>r1~ihczAp`$eV0R=kHfaGaskA_aq=D
d15qPJG>%aswI*yi-)|P@bpU97@VH+`KmEDN`(=`upV*j)Q9NpvYHsDq=2TaEzvUM$AS+EO;W5n5nbW}GG45*q9B(_yw`rqovU~6
zI%Q#TeKbpt0X>JEs@uOQ>E8D@H1vbuTt=SP0G{u>3(T?T#ueh@1xsX)gM);HBBa!pRF<Ouj$l(G>^3YA!YUF8adGcG_Di;h#za^
sY`^FQW{>B%FjN8(;wedNB<>PfTMrc<tSDiC(RGg#8?-Fh|;Z$G5)X=8dj?vV?j^br<j9o=J#{;<eZKWd;HYQwB&Q6i(Q>m@&?}s
fs>Z8F^;9lGrKb4dsg0HeCs`p#sHjtUe9M99o%KW2wt=(g^B;3!C+dN?2smLLqYar`nBErbAup+yj-)Nle)bh{(}5Fe`);}e<2~<
PkbzxWU6rO;MAsY>=T6{y)WAD2~9SF-V3e>{Y9-jAOm&6f8=B04Bykak-_A2HglyJ>&?k+whFI+Id5Hr@+8Dhg)dc-r0I-#1;aSE
?PUv%N*4Bb+KmlmG<;&<je2=jou_48HyZWRtJ$ax*Qj&|t17LQ2C&-2bg!{R^gLOuD{r`1!z@e?`z&G~am~rP<Ot8%;FFXW_lddG
ZNG6^^4sAx#EwH9ZhZk!@SYYnWo6i|9PLe0m-^G@Xf$9Z4sUI9as(qErLc+VmB|(EyN*eX*)~iW!urvr2*A|Vv;bq%B{!fRi<n<k
_Ah9bT<UM3db-B<>n1%viM{(}Dl*e5aa?ayC760T0^FkK*M3;y{D0$>MBOfnj4~B&F{e@6A79}AXo|uAXo~rHIQ^Bg`lo1_;Flby
`DT@9i_(b)*AimZX_1@I>J88#eQ%<Z)ULvyY|2e#FhAbsN@50G1xxl)9`3W_WZ~4nSEGqX!yO7g%E9#<yyyt&4m%%&I=u=d<xIx4
F+Mpwr}0Hxll6~TXrP@zz3Ma{CH69`)JBbHW!(qZ_<6p3G0=HfN8>@OM0cNzG&&a=X`2UtECpZMaEEtpm>0<EyKJPP59vj^I2gB;
CicKYzw+HHkzCV=S_@uj;8<1x;1jP$4ss~zkuESEbZl9-AZ(<vSG{OJIS6uE?{^*1GF(QvRm}J@c{X2#V`Cj+otUysFP(YqKtH~`
sEkgVRFZ(ylHZq?RsMEUtP9>1YCWb9)t1uZvhI2&joU8*8zz{;L%ygk$DDR*EN0ENlw>PMP!ZmPyuqYFyjPdKX%cS=Y^|4aIXeAp
Xbb*L*!~49@IP!9j1d1pch^wAwCcy}Pj{1im$b5me0jJ&CB(a4&c>Bjy>9HD<WPMi%_|55l{K4^!?FU{FMJ!EZyHl83g?<>RyCj$
Hv+1&pBjrZja<cdTs<x8X}g=vD_deaEe_YS%Jpuiw7uH|yTg@P-6KS)>s`IoWJu4;fVu6J8TpL4{4%)k)oX6)ho_kLK>P9`;Zrt1
H0uDKyARv~aiVI18I}6zX&1}T`aYKhv8A<@V7F>@2m-7wche~>&`SuyPRdGVeymUUi!%Hw5c?f@HK0E!gE^>Q)Dp9?Y_cL%o00X9
r<(Ig{Pppi_{74#cdC{(J&pLr>BY^DLaG!l`EoZqUzQz6t@&<{7aDdd4`(MJ?O#rIoAawUL*_=fTmaC>%Ht2(o_3=U()vgvg5Mt$
C~HTrqaPOEP~m&0!A%Jc#(1E<hPG3~o}Rp4b>{*Wp0S#U&)lIpfTK;g>z|2RClNi*EyE~2I(j$i%f;Xg4?QhyGLgz_4qnwK$kASx
-{q5^Hdn!64-F+fYcNyqI;GtmtLv3_2c^+?`X0B~;IhAx6}nvjtKobF?$5a-lyy7^idO8xryWJE7LZD^hx4VnZ(0PmVqceVVz6`Y
`O3klQF%<WgZ}O`##nbmL0$8GHHQ3fkz|XH#IE|wGYLm&$sQKjb5A9dcKpfDm+4q`nkj<ZA4g=8pxp~WGW(;EX^-(Kv);!_zbv&T
tA5>^i|pv?eKv|c(IaKa^cKeHvx8okT(XNlcSH1VvShz@!@n>DP_S_-km&6!`hWrZS}_Hb>%3=VcQ2gV{lcrSb)NPO#$SI8_VsV9
+uGvw1T+p2{Rm20@j2$8b6gx=&4^C~=>%k07fj*=sM*pBwcS~ruo#659H;Ft?(l<r*gR4MYaDmv{pN9r7*|4qlC^J4`iq7Fy5wcj
%P%5df98rZ3}#?4a3x;K-d_T}eL=NBpm}pTy&OXCvA9>n0TG$1b45QWYjwaD-gAZ!P$}b1+Sxy+ht)^9-7ji?@&(4vY0&XUrL;DQ
Xs+#y4L;}N!V=TnqW!5eZX~%4Nt)o|?L%aDYdM3*w`QBD-FU24yb9v-pcRMRTDLb{BKvLss)cj5S`ZG88OgI{8dhoE-93w*+^Sa!
JznATTel6&7dLi8<qrDnVmGQ{l@T!YBVx`hOYA1;_MAR0^X0{&V7la$E(QqG)k{=HYswE>UjAFk^t;|Iv{d6!akVxyX|zhuKzl}=
XM0zW2cr_CP0<$;K0G4JY#fJxK8dJp|84)3nR&PZfH(fi%mA*R49mYVGxe+q<cLWA$joev7BMFKn@;1;%#8VaX2zPW{Pbq?ZMoiG
;)9Q=?4dk+U8vEBB{!}X)In~xSgj$VQUR7hP3bKwgh{)zEz+=ON&Vi{PE2b_K-BHC*DB{#|FNFrk~mmY&oKNb3J*F{p=yZ^H9~(g
PfaA&X#*H5-3l7_^!`L1hn-AHQVQP%HD>`=gYpP-YrIq5PDY9+o{qHgHOR3YCjuJJMuy#f15?hwNSNAuoy*2Uim$}WvKHqrNWw{S
v*<B;eR7U<p!D2jr;%k$8*cP<BuTls-RWf35g8$~qjonXYZm9kg`$`n=~`NM6YdO+U!N^^weub0JTk7bL4P9X_(uX1{x`=J@-I-M
{N}^b1|H;bsq5!fg4H<FJfyqGIWB~v4%(-%ry!C{VTJxaF+6FuS5^jA3ax3(EaB?P_A2Un5hP@uI!3I5?N50b$wZp<;p_CG`>fCN
&ieQqSNW?W@&)m`%|GRPb`J*amar!JnoDd+jN}&>enwjz?slkEUwS0-gGsHKj%?w^;Mz~}bp7#K&3}~HqrW>V`uizk(>=MU70*r7
&@Y3@)<@sF2xD0Ax!00a!1pQ;b^c_&pl%8_%@xIa&#osQbb5`uFZv?Bon|S@vVBmnNazuh{R(xTD#PBhxo96EqXRG#fSlH6pFT-B
O-vyVI;odL51HfM8~T9fAQ-Mfs*u^<cGezU>gZTQYd(2VZanWEDZAzt-A8+TzFxcA9sC4%>SI&QcF(0}AxNtBta=1)-NIb!xCf^S
BkUJ2J*LH-@>y4a(bZut6Z<)(d)vv)z0DY<N&8IMzQ&cKCH43KnhafH0JilD)-8|DH&F@0ZF<_yx=l4er|BV`Z0uUTdbB=+iSV8o
=qH@n1*(j3FV0RoZf<~{i5wSf5DXykHF-woiFC#H*r0AV7>;@!J11#Ccj>k^O#)tfMjY8vIWpv^{ums*?H;y_(OH!(YFtp;L9X_~
ntcD`;BiZB*_WY{m(=b7wXtYW_LB`N7%x-hIDRLp-S)CMMkdO^2&z-@hv9EO4F7kDDfF8xCHhM`<kv(Xri_AL9!GZJ{1m4U#~`@9
xPW@gSs@)78q}OsWjNuW6Q15gS9yc0f{YCAb#3>eu={}Y3#uP5XVj6kLUOk#fix>c7|R6QxT7YG_P^o8taT4f(Ts+LCp4c$m(x7W
r7H<~&;Ieg?iZ>*o;mq<kP-VA$auxJU%ns>Jju8&pYho&-MAg9oo19Og1dI_eZ-?gonT)WCN5hab;Z1_Y~C+;8(QwfVL3<2d(UvU
&%B`=Xlvj^l{Ou1o{dYRafWAs0G6R~MM)-4T6Xr$pi^8A=`#3uHG$P)b4W(kJDPgCusq3`r*R{iNX6%iq-%6Zc41diyH><L8c&Vm
KC$)KQnnT}EbEz!EuZ(V{)K!BT^J<}@Vq<^U%Ln9suOxXo}AO-&gqoCL`}`Mg$EP^ojZ#?sC1rKi||eH>rT(BNrT?x`GCrsnji)-
Yz*y@B=@&JnQ!`I{osG-(7?YfU<3M1(VA*~F?&=Y>ZMohRlW5OXO+ZHpm(5P5$SZcltTu)XL7E_*;YGKyG8@-O3P|qaZfc0TTD=|
M4Y8;K(if!`vQvdAO}*#&t}jH1ruRxz-pm?O1oN5cs@MCRND`Dac&8^@87*{MHq8YYo!K#dITT4ftF2DoW-#+a+xpytjoHD=gts_
dJ>V{<Yk3J&k<a}WOI=)&iHk^l_p<E7ovA(o~-9hzOt`(sKywL=5q0Y`o@*3v*XFUI>P(OY;_^q@5CQLr)<HiY|_3<!D}$OM&!Hs
IZ@8(74Jsr^1U?`en~!>Crq+M@^+gek9Ys@5XmNX+Ai`@BlSjY92#Hu@n)N*6yM%B<Bi4<?JiNQtvR7P>PtHg;#!gU!8$WZ_QQ9>
AhmSxUg?fJ@Q;SF?hzgZxwt#)$I+WR+yn@o5$k|>DNlXAIhs|xoiwY{(zs4Tknbl|XP=a2pIGOSS$e**<+=(J>*Ef~BKRb+8)8+C
^zL#yMHk9PT)NYvXpBog<yP)LN;F#k`8!JaDNBp}?F)XPuULKC!_)8(pF@8g6&%&!N|F00Ud}9OUEdp3#=2YGu8g2hysQLwB9+d=
25whMlAtZngW4b}?DW2{k2>u5L#Zn~If<+4#jVr3oQ9{1RB1P%PV0H^b~~1!*N92bSte&>M4pIaxCR}rnPavtoacOg2y^{doIOc-
*giJ3XkEa;$zZVizOpKRxcfQ9fKEkuN>BrY5NE7bof8JGUux}&z>o2CbT{hj*$u=>@V%U*4?&voc07C~6{e+QJP34;Lum6E3Jl?h
gH~XdhDezqO}=st<h|xsdW(5W?`0ma%ai*gw3Z6g2y&;Zk1IlD<KRO5$WtW)kPelFi?<L}n<W(^boRxY>2Ut3$W1$UiEn7f%COxp
V$V^(*=4RmJdW>lLGPZGT4vfMdhx21*yn0HIS(qmv10{!n@0@?)b_Q4yKz;vqR?h7->%OK0Q1lH)0g`pR_(b&Oke6o^0FFH*TjV&
z?ikRoe7{6NuG?V0GsX>?O1I(y>)w@%(cf5t+#GcHfoy2+X_OyoK9Vi8}8}zCJ_2pb-o%oJxT{IUcS5^!!4y}8#$tq^Qk-Cg(el>
-}Cj&Wnp_$FFT9rLOHHvZ{#KHJA6d7PC*qbpa5#~%H`gU#FMA)CaIV83vFz6u5U^>bNPJN>hW~K2{km45Fb=bD=xL?l{whbmrc~=
Lgd+M-^Px&+t$0RyL&YG_kEWxM&N_*lmf^}xLXCtmvtl7+RZMs9~mX|h8+FblUt4K>H3JiTDR%4?H%slU@PwWHQFTDVQQ|hjiBP&
{%tE>2I0p|7T!mh-Faodj(b1$N%kvh{%SJ)-$c!DPH*U{g>km`KnDw1SB0RlgXzbp;tYlA9P2;SP1E{fN=HB=2wo43m9}p|P_fAm
@aw*{X|EBGn<^OhWOAf(fV1K70W}M^tvUnL%wA5``7w4LH*-9mB75@m!HGSx-AM~vRSq}QG^;TjX8G6zDvg#{2GQGfP}?A0&cGR}
OnWTwwP=swR(AUYW|!rhUiMgRgxpVpBC=v}w^LoqK=$Yofe#UPVYAcoseU%hx*-BH!qKYuS-|in`(^QhbE2MRgO>X_2yJ<oA*uu{
Z{W%f*v*f&x!y2(T9K>Y0KBQLUZ}dCC!vwW>$#k0K3BPrpnuG)oI*Fv4(2&ecUzoWkG4V%3P3a57l>E9p!l+0;Xg;VlH=r+>m0A<
bz0x#+D&3+NM|MjQ6aDGDBx7Btl|;ebU1UkTy><Q4ZM~vp=@_fi``AhOe}xCOBbsh@j)%a8F1FX4N}CfO>->GpFS$6w0)Sfb!8$}
@;hh>I-|C*!$UepK|5`$^rbL`u>pOZohrpfU+)nOD82wrW${IFkBW=@aFoZN$1C)^qriU?zmQqTmD<23@?K$a+ijZ^ANy}~)v&CU
Sw09wyx$)m59t$=))U0O>yd_1<OZ7E1s=C1lJ{2q<-iBnY|jmWk_WZVrR#pT2-s&Iex}J>S>KZJ<{Du7fo>@qWzlK#(_t&shO0&p
ci<cISQSB!ev)mqj!s)A*YGsxt=y#)@Mm&ZUl)LiXW2sI)O6wEf<V^jw6HJiJ7cVD2(GkS+aIvA(joK<k?g?^yAJ8Ki$C}8)gW8F
>u{{pqJ*xLU)e-YK($)7#d)UEaNO;L)^iJc*V%GVntl}VIRX#M?Je#n>xDO4FliV`8GqpK-@VD2tlcOdTBE6IR;!=(23&*7)#tV%
sB`0~LN@VkcKXk|{6u(~;QHIR${yUN_c*9x`FSl}&*@~JbT_T7HHZ!*2V#?b`2)(w;3J;~wfiPfD00<8=3oxc_2MA99~~K}wwgVc
x@D#eQOxcD_h)tMy6#Rf`lW{9`l5ET@MYW&n+tu%yjkJYYHrwpo4w5@OV@l_pdYk$Ew?YaB~}qJ-TP~Npsp{>2CpZ=X|t+Fk9O4<
ZFh0)TA+(nODnX9Q>M|!#&*Id>g!fi$y&3A?K5i*lEqz##hhvYZmYhu>mgHPVMwpaA-DiPO9h|5Ds%qz6#qfr{(<6wZFe?ixJZ=d
HN09E^G5p!G`lN>J_PKlA25se#Oq#|Vu`*#@-tdyGODI5=F$Z?`A4P46u-peQE9?1z4d%0ZZEJ63W&>F;5ikzTxssPO~6U&1yJ$Q
hqXbf@i{yy%bsg_sjzOn9F&dUw^urr?UwCuYr4|8j?8!icB~Wq9xP|c^*wzS7C5<IA&I5GcPB=!b^yog-lTMa59vp-n4Q9Nam_C%
&rRQGdluhYAxZsMh5Qd{(ER;U=PyL_bL(9Om2!|8JT~CRzR&FEPt`vo+e&+$y^Y3gxn?239;-Xa?N$Zjd!n9z=gPNR>gP;e-=E3&
Q*f{g66yRV!j`OhYV^*vo)Ic~hE<D`J~=uJIk=6?k7zF^%9$JU%<RM49T*=gwjNBbg=^-L&9!wAhq2r(yfC=g&jU>yG4V_nloH$q
BK<xrEUM_>;%w6A;Mim2x^~OIZ+@CopDOd99#Jnlh6Pq>gu)u>4PVQb^k{W*gj`@wJjdy<#Rx%GOJiDE6qZGDrkKMX$p=%m-Gx|X
+(YLUdVA^@_vWpY{ym{4TWxoo)twf6m@PLP=ypEOa;=#|E9bu57|qv!-c+)8!gYy*H>*7Fpi&dnqqK2j%)36;H*iwmjL;tjm#0(U
(a|#KoLZ0ZA$)7aaC_P9mrr|Obu>+{dE9Dxx>j!ZIin`<bzJ@6@hRxHttcCmpKoe*B1g(k5rEh4<>bE`wfR5)2mW(#PH+-iZ!TM$
CRi@Qo6V#Sus=Wi{y%YvA8b+RzOy-Y>xU{sg*m>>KLoWHHsSWDgrCoEci&iUs2NO6%n)3V%yy7<kNGfEK303dYTJ}kxm;<7R3VHd
aj1003E-~wQS8m^i(m5e6g+sz2A1El2eEU?VoQ{~uY<rlCOuxa%kva;AS9Mp0qoubT-Qeh$T?rT?g|hR(V<#L8J(iljZd$y#+<HH
-WPQ*a;)U_EA$$q@1DWzZ6z2h-9mHcJR9%;IGCcm^`7d^@@Qh<%Q<_Siw2S5jpQW7uy`P$g7zA$`_=Zb;b6vQ8ly(aFOd3U>6o6-
?R6i}yhTAK(_u8;x)>Nm=@z0Q5W#(50<ISrxBr-WLma)WGpp4cj$_-RmEDKxI?Y29s2<s4Rb@baJGHC#*J7I&CWM;YDg@aecE>I|
DU}LkY%I&j84;|;x_!KhyF<2V;P1LZ>Kg%q&~*`2f6ht${MU+dg!sqV3jclWOer#W6@4nIH+$o(wpp{w4ZnC$dUws<QmFYLb>gv4
wmx`Gt*bb+0pa{EN~gh_QW|RsUjWm`xrA+#(QLQ-^ybfYZI}R#iHVq9fsZ6_FZVg3ZJGS7`+*iAO{@@N71)0k-8p!B;;q%{DQEGG
S>Vk|6Wgq;wXy+9rJI;w^78_{)MWxg+J?ca1@9e0^Q<n*dae9o-js1^X-B7j{aEA!?1xk38&`|rxYBwLmy_L2*z{&U`z#U!f*b!F
D)KXJhx`ctSo6pB_)+m4N5h(770#XF{t8EI_ws$=zrO%MehC%+Qgv$mc6cD@PtDAK427n4gJK*i1q*JxOt1V%b`B&A7~74xw}`zf
bMMYobnTE=cx!XI2CLWeI_#9N=Ab*jNb!q<qgo-`cZt_HGu@;BsL9|;SMqJU&>r91fVPs}=^Ic@LO9U_DLF6vTY9+T!n%S5mE<y+
R{M(6YW5kO9j!XHlSve+j6`Y~?>o23n%TzmOIXzVwm7iZZOOPXf~7TMivo__>hLrhf6;GxsH?r`p9}b7FdfqP&;L3d6K?#hX83I|
7lMdg$WQyPlMT!tx?k?`n0@thcaGMDdoI4W<wxs&j3Auew99I_wBsnj_^g&d*<W?m<EFz_?jdD$UK7eD7PVr&kO!S-<)PW9@nH7s
^=3DWQ|eN^znJ`bMhMzL|E%l(eNOvdw)r);>4$x|?do*62l7*y5v9`<KgIF_eBe%VY8*wnF_yi0u_>AD%DAUW`mOEx#cgdFi&TAC
;Ol`A=+xwR)gV**!c!RLD=gn`3OCm^8zjyQ=R7W=txB=|X;pP*VQq9HH1AP68uae&%)tXJ5^aX;U}RXdm#m%?7UL>q&L6=}<NE?R
9qM(nQ?Jzof{Z)0av#IttSp<r;Gr)d*voWCZ?zOb4#61S`sm4~?*+Sal1DeB(;bon;?1r$=c?s&S!X9O1tPt#dMP$iN|q-cqp0f0
&x7R@t_6E~U|wd;01ubtuvjswP;0Te+vWfG|K5M4yUpOQjCcMY|Ko@4p?|a#LVtH!{QUWk9~LP58r}9w0;Khuhx{hF+B`LCX8f_O
3C9YJR<5^>F6&~5H}2Vb*M?^A?TGPT%mZsuYT>!}y{Izeil2L_SGeA$4WYnb8sSmQsW%rOCc_q&pRHN{?|=Mi%K7<>zjx96=<6W<
9zgdh>Vi<fUQsUhuhJBfmqVy=ydRODJ$AtFq4SrY<9`c8|4f@+9)etD;~CLKjk58XFA(oF9MMDjZCOl*7(r-ofV{EsSPeM(3ho&-
slnBeF+r8yd*gdsuIr|0JB|+oQZ1EBbSU+(j#+iPDN?VK@}7#fBa?Ud<*5_Fg^~D0Lvi4Mv0J&VCFQED*tl8kdj@Kr=DXgN?Go*~
<@wc>b8c6eX>GQ@3aRbPM&nPr|4FI=EOF4(;lr*ApSj-gOXg587SdjgSym_aB^c*^IWp2oH*ldxqaqvQAg0bn`*D*;4LWJ*v1!!h
(gN<?MCG30^#Tm_gwt+2=w59{?l$Lkel9IK`mxX{(jv>2Hpc_%qdjPKXnQNrO{_}cG~9t{n3QXIT3Zdep@)0#{RjpgMYUwTHvZzm
S4Imczs-kH)|f$Off?6Lfa(X1WrqFAEoww1cUax-o|FfjX+=@0b;V_;?J9a{5<NBQG<wi-xNjZp7Gz`P?GjiH>!UG5FfXucxrcqZ
Qx@ycaHEV&s|{A1-C})ne%QVE4<*_^bjN>cD8YZI&-w9s`-10XqrtVOq6tKk7rN-rih`g$I|!*+ohs8Wj@ae&uX40Fo+R7S+hi*4
EEUwwFsIR5ZzRY|eEyQ+%e`CgPW}46b?4Tf<+T*`v5q%kaL?tQ!ay#j_4)Iv0<FcYnnEQy>UD19OEF4GTdxxrn7eCxR`)d|p7;-0
G_0Fui2V+Hq{TOfd)v;&DHn$(2%JNpitLZ~UNq(=%i5?65)UsUd+fQd5mb7nO7uk}cQp7$%~dI9(a!|s?kTjDf|*;ys9t{Y7i+u^
$PwYPjrC+0xZb=NmZ@d_f=f<G+|TbLzOv^-UG10<xPyBAg1de0h`xU!z{Rbqg#*8R<H4XK1j{459zeISJ2Gz{*H68?IJynDy-^jN
&T{5iJIKP03x>yXuz&(6mBDAYRdAJL=`okh;;6vNMNl&FO$_&oUt8-Ni9OJ<lbonMD8s4B1A2TJ3EF7#{jb8gH#y)+HrQZ?Ch{@5
2|L+9+1V@cy8-mkSG9UlC`0E{D22G#8@H0s#!9-FFB=<DL`tpwB`5oX&8h)@S;Ux{nde-r7nbqB+&%fcCN2xBS3zD4gZ18A>BR1b
PnCY44(QkA_V0p**gw_ggZ5b-UXheAK5%E4wdFDesV_B1_xDRBGrA8Lo*y6dt8)~hIyNJ{D>JWUhh9xkDMl<i;j6VzfT5VE`%RYs
h71QbplQ!zeTAgzH{s%zS5Bkx=zdO9qh`Bi_?U_53&s7MJFY)cx!H!I!-pZ}!!B~9@YEE#n)5R8B3>S8H}(Ds*1n*5O|J`AtJzr^
^oLwxA1<!dGJ&NQ_GfL-k=|+zn-{UO)rvtcC<xK0NIw~UZ&LA4K}@!iuaQrkn@*+n;Qo4L<hs9|SyMvJXI2tD5uZJLpw?N9@3FjY
5c?uDrIQ50m<HY)tOtyW>N3#Zq{~fNaklUct_wg?<QYY~fB)aYY=h+++6H=9KHdX^Fhy|WKK1gIk1)#j*i(o1dTK4PauMkYg9bIN
X7icAkto2@BJ-H{8??6Vv*~EV6)5(xL^)&dywp7*@1$qwdr~%6lZRSn*VDiN_xtWHm}d{+^7Zst!{)V0g0ooxROCIJ_*}44i|Rh)
7gqZeYK=px$jEDSAlJB1-4pP!RIO>1^gRqOA6S{Y>ormF>SLq422m`LR_v5mwITgI2I?>;-t@e-3H^J8xDnekwMX%aH6Pwq^G!E?
b&Tg`Tje~EBZI<f1}ggb%WZH42V-mnWXs;pC)=~vnZR#8y);L!OL6)|VBlsl<)Y<1Zq=jl%@Ocf_#R8geN`Jm<PbxEcY!U)L$+z%
Psc~I`<ULJ+sD(wu{BcfoW$`6A%?f(lkJ7O^qmcht$V*&&B5DB(=L^^MV#cSOlO7B{!R_Y7@+~k9oI7jEfWTN-SDHfFdMR;?X1Ni
t<6bxPJ>nkt~31EA>+pCSVj7CTdcC9x?nyIFWo!izHrIbTj{;Q59jBq+KqO1d5jv&DL;3&-2l4P&$e0{L}7nRi40r>4q2z{*VmaJ
v(7XvwV?8?H(LRGWRY}jb3hBnR$R+=k~mPb(oAIHs1*~V1$zlw2o_3x*}>yjfwMxjX{Foq(7i>9oepWQV3I!li5(G8hO@%7Te_WN
gOhj4E48X%DShq7<<({^bmz5F|DDX>>J4|Q?;YB|kNM%poH$FIXZlS5Z<Ub3wBmM72`X;2QZ28Z3hQ@cS+dzNvf3a;ho!j6OMfjl
2jI}SIEb7)rYZj;xRigXnEYZSzl;9;&|Lei49Xc5Ye?Iq^2??NJVgV($vdCT3kfuRdG#7O%TsJWp4>Y8ws8zt{I-$gu68`gCztNB
FkUe|pwj=$I8FC<vsPGI_rzsCt~p`;N^)>0$%rFNIEF4CnDFunr+fvO-oIZC2o3oPGxIxkT_A%|ftK-JovvX)=e5<3pWBpU&g4VN
ghL4}+^$~+47)Az6~1WI%uiHbil|d-N>ng$@v$!nRjzA6Ez;?s&()5~K`=1S6jvI7l;o4P|CEtIc-iGlFwBa>;<nO|uELE$AAEaS
uAn6v9_IMS9LmRp+%C=Y8MU@fDH`HDe-s0Cb&y}r&ftArR4>6mMaO;OVY=*H??dMb#P+h5ds+|u1xQ`b?c6uA$>?Mhs{!X>`$~B^
WM27-z~h}BUL|JR--j0)6yTH7Yi#<x9=7DO$*ec6`%tMZ+IaDZmh9nccc$NrL?{xO;eK}}&&zbf5=Z6P;IluxF8p~~N*2`mAqBum
pCD^p;12uv*|~Q~*>4>>dbg@A_oYCnsdnl<x{oD&*5=Py3Dn8z_Y}xo<XHLu0(u{Nv0t{}t>8lzd?LR-PnAe`uqgJMh1H-HwvA&^
2;<WsM1h4J0h3yjHF>I`#_hg)1WUd8*8kiKW+2_f8vl|bybo5tf0cGap*TIuM0W(TvpyWR@+Z=`7ItbkhjJJO&&GChtvXTXUhQbh
-5jYZ>)xa}!<%Q}5l<rmyIcwzF%g@k%$pzRwD!>6t7+BdpQGvE#7rAiTTTYAw0#cusx<m~s=A8G>k;KJ!*|^wgN3KOhqcdWK3IGx
gEH^eLAxeh&$n~$Vnw~I_dTfYFY%nbCWc8~{DH*icaR#RvwKG}>V?neiN2yQ9vPd(mGg6`(f{+;_JWCj)O`F-DDZ#b6Em@bdWOuQ
_bd0~vz1?D`A@yV)<4Er{{u@N&Lu^E*NNxSDlf>PWycM&ARKEwe*l(&Ew*ZodO*}auI9BISR#}05-`*7jQXxSacs4X%{c0|`OGI5
!y;PSNqrLJ3#@t=JhMj`e1v4c^edt)Xwtb`#P?5HR{*B`xmfI=9isadYp(Wo*6)Yu-VTu@TdA>_EQ9Jm)K4GP_QN&4-2)Xo;g@iA
kuF>M1%54LwUdvoQs^tps96CLh8YJy)BK)qy=etwnAh_VUX*uGOoHuZtYXt?X{5y*rL%Q{td$+@uxW2bHS(E1`2;T<24fZK`QNu2
7MEma7P5nW!&-vdtOHdGGj;{uDz_=tnif?<GZ3neo)M;AF7F%tPS9Z1<x6YVFZF=<`R0Hd&qNCQF|}kieRZv3yV&XLdADUD<8i$_
wS+C>EQD)*oofqG|Ct}E{+}6(J3N@Ij^k#2SlrS;cs6)S=B(aqohKJi=&s7JmsXh~r}0f^jogVfcLFe&im%POanWkG&AUIug$z%Z
JEsl^Sz3A=FJy@2z1_HRFSX_`SCnSaHX};CNM}!O+8m_7b?yTE>bh4h{V0Q1E8gB+A@<aFX&E^&`{_ap(gUy6cVOvwg%{6}#d*l%
CgyY-vdfK-$<f_8on0Qi?NhFsZl~NXFO;eJ)W_)tW2Tjs?AC^dTG7E4$6hq=0Mp^%UL)0NPhrL6wmwpA@mP!{ai5&#YBE2cS9Y%<
XPe?tsn@LSt79&fO!15;B`!RYypvsYcRwhv>*tAMrO)0f$Dr)X+NGtv-P&s&TI=gZOg2#9T9><>r#)(J-9A4kcFzPWn=be8mYxF)
EW}gSq>+OcS#WGf!K97T`^nM4e<ph1-+9`v-+vr?SAG0KDc!}XS#$biHidF3kF$=DPHxN#IvIJooaE2fD6y&|wb&-Uyf@*x0%$y2
B^%TpMGQ3~r2G!s)u!sxPlBYq5{66L<!tE<MU&~3b{M7tOl#9a1|-;PzvygKD-_i8p?hf&O1_Xs_k5YE(OnHEFDZ!jXfjR$%=6hV
(`%7EDrlnw`Udn#vWi4YmGQl^k{P{3cZ(mh&_?HhflYIz4+X^8tO{D)TN>U&JS`Mg+t?d_(yj%y{b{dLqoc(2NHIYUPOY0whW(@K
K<FEC?JYRFkLJh+x2A!E*u_raq|ML(8k32CGGMQ!GOg38dT{S4MwLH<tgvLmyQQ`5HwhL``?ao>e~L@h{>@19*54z||A{yPmTtmm
*C6Kt^+cvpCtlo{o~dNR{(W@n9*gb5a^EE(?s*!Xe_qY~&p(q)KjF*|v%>Jto%l=e;tfvsuu-4QxJo^W6Sa=V%=Yv0y=i-^j|)`A
zr+a(QwKab9?8B20)qkxAIDd3K%Mb>3FEyTy;*k$!t}3^NCjdVmW1-aq>ygs{Y6(ld-&_WZd3lK^+bMTz5a^**x&alpYh`(_y$`e
Xpl;OeD**8d=>nkukv@g`Epw{YUc2=SSeNrJ;a}v;{WSckI#Qq(fuoj`AZVWKe&o@YNEt9uGxZ4g|f7G0UD#%-tFW1YBi3<>{Al^
FQ3JH%6?&wQ@(4>wyP#4l*rSuR>y|e;{c!VZCr()D%9t;nONi_9QBnPFx+e-j-Tcb7FVn8T6i_&eP_llB^30Pi$1tKd>3wHb*x&y
;7`o(`_x{)1kqqIJRH(JGVZij!*)hgw#VLn(fF`9v>AcE*5nqKHhKbenSL&gm>6!Cd3jCU`{HoMne|o`Xwmr=|9U7LSQS@Y8;@>t
Ow1>_dJ*!?@;;JE<<pmzy~nraX4X1NyDEQeH_^N|V_Mr}p3<G&JhFIaceyDAaa>toTe9!-ui0_P*nTwH$&cmdSxiawrZj{(3zk}{
dp=(Z!Q)--_GZB{U+0@Oxm&7{a_pXAumF{;4vpvH6<jVa6XMocJc6I;BIwU_(I1lA=)XvA@16Q_Xu-MiR;@*2I=c?Eh3Rh&RCE1M
daJ75<@~yTtdZR>Ki?6JXUljM>&)qRdPR?W;i{hMVrG|{A!YXGhfrV$@-iHJ$$w+N)J{Zg+`WSQ2|upAF1B-`dNyTV2fRX<{Mg=h
=JnYEw<kt#5xZ|U%7p%ofz`>|1c^meT<z4HseX_1oP?8EbDfU&uPb%5L>T%kAIM^?(m}*_CgV(r%p%N#Lo~oE&8+tYUroSbFZ1;g
xX8pdluGQndIxiTbbl3S)~*nGH<ugL?>T!MU$SUh{cNTjpt8JO5KeGjCi?X*{ypo@5#YX*<t;+FQvcS+vpuG(uS+J13IL-u{Fe3R
;U^Z@Y2{gv-BZx0e|&@PD5Tsy5rkh$5)C#uJMY%*cY`zs8n}yuJX-80LqfS%d+~k;y}PZ!^F^*As<-$6?n6S_=jfu62pG~+yCm(~
_Q9Bs!{Hlng;bgc&+1@mblcdzhY5t!=*uKNjze?);nv=v%+&Y0&T2cQsuTL~^nIz&*lz~kM*)U;d_YB{Vetl5K|4~i|FVd5%0G&q
2_87j-9`e%6Nn9V!?3hZ+53<&%;&0U4Vm^6uL&DyjK4|+_t-puN_FmV1NYf~_a@a#)+O~C|20c}%@>Km{`?48pyV%FcTM=1zBWE+
Po*x7BVnMo#Zr^1F*2Ts%?p$Ka9Q|ImnD7=FaHz<{BcDhmbyui`E2qk<Y+JiQ8(hIOUrz@no-3K4;ctewwK#<RXRhm-F}(iV^f#-
<$xZpwrqncO<h!-ME+zxn&njrrhH%xSfE_kG=2^vK>nNU1OKh)eHm2bO0N&LpwfGPPrX%C71jEfZrN&U#`X8cxm7gN_B4nuax+1$
S|J|T<mNF+2FkH!v`)j%O1hSHe)W7+TLnq?1AgfA%grxRX7*#!dmE;DiDUJ<${u@{cmvlhV!UeH*I7*ygoLXn6K%+Z^x{Z)Xa_lu
(Pa<$GTB~})~9{mvg}sz`2-f*HS0{UP0JWJW-EWyQH5T?8pC~=SUf?V@07?EcV@f~Q33GB;N~<3Mc1$LiI5Kt)-l)n=QVD*vvOtH
pBL(_V?UX4kafE%@}Yb08QYm?->!3_jubhyn|_Ksm&qW~cV4uZwl~ZD@_Ltq#$0!!Mi$~?)vU)>(>H@l=dqdBvi4Jc)6FdA<L?T+
FVH^fo}T;>zdXUGTqfSwQue@>wrA_u=y1uQ6L)@=D|~oBk*^Cu$J0bN-QB(#wkVG*^^55ZcvZOx4M|?-W8yt}aAYVMyA+Cj$0olN
H}cAh;_A_`8V5m?6OXF>Z1+L`8@nUFhfN4-g~^?GrbeW7Mz1`cwQ9Nl&NFG$esB6jWi?{xBK*|!URFKjLCNA<N|Am^anUB7;$dZV
fFYlAis}1{b72dCd-AH`pQRK%^FiF998ocv7h~lI_o|!dI2ksk!*Y#jU_1j)Li<))O<&U(M~_dN8PhSjJOcaaUxO??URgFq^5V<D
$U;)7r-k9EJ-`AKI<Ce;dfSpNd3X6L24!ERpUs@AR(dOyKLnY^Y1;$WY_Y=T!G;$fC6VvqbHg{oMCrVtR%h#FOW28@;%<py{q1!0
nzeUl%}K$D<i4b6e~E9~G3WDMuP$sFXa|6Gs!Nz{X35Z1c*-x_w+W%ubP;fVh`4L#8Q7-UcICsF24H?OLS?RaH;Ik4ULzN)RGhQp
$8giQyieyPTvQP*7M%05IAqJ^$xKA+GO2J)Q3{%iWuIe9GMzwY==ml)v|u!#2B~xL7S~X|4Mqh1aC-SGFG`nPvmRpj=d|~t+4IX$
BHUdIAwU(cm9wTD=e)tH6XGtA8wuxU{QyqnUETlx8GExXWwm5$__sI&hvM)IK-$j+R2mUMQAG3tP?1Kk!<I&W`<MH9c2(_NRp%Y&
BJ(B_(p)QI#+<QYMF1D{(7|9MK9;07ah@ShZ=)G?TvOL4SL$S+MpTHK7P?snp(d4Q<0?E;n}X{8GA-=yrq%pkMhX7GPKA${XS{tz
5N2y$ek?qDjHiQJzU~*-t}*O0*Gi$CvquZdQM-!F;AiU*_WW5f-2pwcfJ?!m)}jWLdcS&$Mu*QK%F9SEgC<lT=KAm2sLEmF@|@i$
_#3L>@xV&cURtjaN86h^ai>LbmWVr)1S;RfK91HXvs|wz^DxE|L1l%;_YjKsT)*z;Dx)rzv+UI{8nvFc-adE0k6|c$-B`D%=Ox5O
aB9I(D^2&(oSyID6%+aN{Pfsh1{tEQw4!9}W0Oln2XHkEz-_WWFMECYFv>>~Jq>{b6}&?cvqGQUs6&(;6hHB`*e}%m>_;(tCT(cg
Ek!rA@<RL5Z}Mxc@&D?^<Uie*`o~&F=WS=cs=vlgi69n-MXQRjwHbc=A(PMV6=;sd86DzfFKT`$_B?v&Lw<lh0(xCZ$U=>~WcjTa
%jR*tlb8~`u$LaXb~vA_s6A2+%`sGwM==zmuOpa*?2IV)-JZa|(H{p2nF~vEp+e2pb7Mro7v7zIqT?I?aIijX<8ME1zr#|^?0Os3
-NbbrTfxK5a8vrGwO!j6F1dD#KM=^WB9INeFP*#FuxkTtslPZd?=LC)lh_65{*hMGP8W$TE0_Fiz6~L1e_vxtQ#OLPsfh(`mp1tE
vn7b@vc{6RoDMd9$p4<7QYfVwUnNV%fmywi>DxbiP*zBwers5Wf*Bxvw|1l2oi|~@H+vk%jjz|N#CoHvsmFNg-il9qT(}R?RkNMd
{|>J3aCG@5zx4$1e<i8%@#U=-e6R6G@4$uIexzVn&kieTt<kusuJay5xDL|H)Hk!gM#VH{S?=x>!vs5aLNb7xlLy=^Mz>ZpaDn;F
l-4md5^7Gha$g{^mTgd|>BsJdr`~vYH1^K6t7xdoH(=1@-5=@*&j&>`k}IW@w{OGeq76^0@$=N^#&Q*DXuv9WJrzSJikN%5Q$IxF
CSenn)-hkr`--M&NF#}F+7`BhD>I4m+<9&)>~epq`DY9&Blr8QS~?`9$8~W8#)zrDCw+b$l`NVgV0l;1-t!&FLZl4{p~5-WQM9e0
AE(YSFmHyliz-=s(?L5TT^ZHW`cyr5w!9O(t2bc48D$>djma9HEc1&Cx5a$9TmdtcQ(xgv<c(M9dOA25i?`(7n8E}$d2{&_Kh4@!
?Nu0vPD8z4TBwVys1BOl(M+08H2;YIC?RBX%$tk{;b(dC;3_&iw2I|{CS8u4q|cbUW?XyybxvoZ-)Rm-M9TdKglo|>h|nYn>MuD|
U?4*Q#&~4wdL?YD<CBA3Uzv`U!Y5PU*#yCtT^Yko`+(nb2GnJ6b_kIS40Uv`p6A|NSnJE?(|@hc4wyd3G1voF>5T2azall|PvNV-
6iW@a{toAfl>*&qXC_hPm)yT9Zp%MmY{$jx^@DPXNa6=sIlG`spD!19_*?$C=ybkn``dhtRFX5W6xw2GuB(+Puk1q_5=<paZ|n>p
T&7lb1j74$C6D~C$Mxht3FM#oS!69V7A!@aF9l#%iL!TJw7}z)YwE6=NXfcxX;7asiL)`x`O}%aiQg=sdR2ayoI40&zjiIfNV|Z#
JRSX3_D<K-N1Tg|Pqz&-va=&?Y@M`PdrPwqU8rm2{tX|d6vD2s=RodG$x=@5{SQp#`|a>Ko!!uG$?cl)o&2opqg}mUal{J#q0nRL
Ma)}=_q*TXi|rNs7`pPgh`Zh_V4bae;#&7@b<k-a>53OWKtG&xru`TX3CAMn(hgPAVj9JB_~0(hwvX3|M|a#a`mH+y8w}FuF3*W3
SaH4MYW8|J@HcuXtz#Ae?jmeR;-TFGBR6yHQDcg~w{e;3lIvZz^lhfM$OWU(qg(-SUp2b+7WTMME^YjMpS5o`^lLk)|Faw(5PIAy
{}B5<BnbVAE6792c+~AQ{UNJMwM|tp<=`Dk^-5(A0XVoz@vg+M!v^9wMQ>OxDUM=!?5Zd#*G;j@hm|Cgj{Az`5xW|qw&(7tF|ieL
K}P0e+E+F|x{OHXli)KH+*VXMpdJoxPVjcuC~vMtma(B!n?$hQM}k8tN*Z`~Vx}=A@Mxm;;L~j?XEku>>UV3#Ar*RbMkxgeS|7ej
@VRh&qSRPZTi;q;t@j?@`Y913Yb|2S1Sw674XS}_h`5yuYl<_-vNTz}P>#Fx58m#`d&cc*igyA&py%oEicV#9+{i|&6ENV}%_SO2
&HfHFx38c}t6Av)8NR=brO)_vYwh9o$b#^qB{)GgY!*o*w}#Kj(dMp86KuHha0bTH_0F9b`U<7$6XxDt)^cD{RI=(NW54}L35LIs
>t8pw{)(;0O3U2j^c@oH<EUx0h|g0|lCUZw9bnTd(4nT!(amfvrU3H5Rd{YKO$dZ|Xx^2(cXc|qvbMr+Hrw-7y7lM<a9Y$!Rk7?<
)eb5p;?dk4)OOJ5Nb^9@nrKsJq+a<;!cRmmvt7G{9d;I06IWbsIfHbr%m4$H!tiGPCPFU&3)%0pT(3<L!n(Vb_pi>^LyY(}Iz8Y*
Z|(Bg2z}*TLxo=;;XT^l-kas)D-Rwzb$sRV_9<z0q)~hZT8)I)wJ;bLu=HZvT2lyBN?n#;`$GZaJFj5k1c99Ru~uB}sW#6VNC-pm
&8)&~6F&M6VU`RH(CXq(zRffa9hQDV@dDwGwmY;R4Yu=J<kJ6lr@-zb<}P1_LiwJxJO@4?;tcPC^ML!8G_Ew7@rEZ0lzbgKK%`FU
1!150!>nEJllUiUnTWK-Z}L|w>B}*!wg=W!+(#H2bgai|72@3Eradw7$x7_{?(r$%;PuOg8Q)f%zB{URj7Z2rz(+V$c2eg=#izPh
ZWGW>V5|A)X>N=`lQdDE$hv26l>3*|E1|vaXW^RGgtB+_00)6}x#hHv!lCMXFT!p&I+piq78p&qAujB;_e=d-*(~W22=oVE;0+Ew
W%-dDZYBR{Ym4b}w@OF8TW726ivjpjcADTl44>HwH7S&!{k={G#h@|S_V%NfI<n$IbnAO_+Hof}xWtZFe*7(VW3&BY<!@*3gWuk?
*6iPidcOxv^wad&#V&*C)aYk!7uvw%?HL<PwNFoagrz-F+Uzmu@l4{b@|`J9QgUvSxP$DJ{$+)2D{)AAE9=@S;HYt*O=jW)L%rH?
oFiW?EbTOFQ8{h6F7Gy}$(TF7!0QI+S?7TCS=k<e0PxCA7k)dkWRp(zcl}Mu6LiC3X7FCZIyC4Y#E{%;4f#;YpLrEP%F69f&1d_`
XmS$g<*;4U_~}^{MhElS@a$QY85o`6P<%!=%P%t(IIhWp&+nyraDfgBl3lkCj=)g{=+I_sBA(dn{6nZ`7y3YQSjpVy^SuyUWUS#6
J9Phwn*o(+81f_MGgip2M<1Nuo|s9NjeRsA+W@@x2MqCjzM(~C51`?DJSsn972SEm-(>Uu`&;t*cXp}S{4?v_Z2qG=K33n{|44f?
b3|_ya|~)IfLZ<B*roNiS73j6#UEz?82s;N0Q!1a!^cW;km%dIPCzPneUY+Eb9iUjCZ56%bA1c_a?9__70~v3$4V0y*ZT^M)Q=0!
D_-kwvH$_@-ZKnp(ZwpuUQ|+!$YlDntH<BRgYExv<nhl^`X=_zQu;|Ztge9MsO-A#XHZbQ>z4KJqg`pu(J$duC$aNLHd9uxrKj7{
sbYgE^f4_-n^R8rI+wWE-VPpaf#6)~LHn{UrxCiJE)+(tEqoCvT6u8sYvZlPq=%MUIs3Ic(Hh=^V=sgEwZiT29;pdo8I%ZAzjYT$
s||5#c*p-ZcWU0enGweiXxsvs7qt6f^{rS#-k+twJ$JcZ?dCF{+yfu3t)XwYxrmT1mvM+TQ1^Nhy(zFvfMaW8R!LB=T)Ug|Eqtu6
X0RN)?elrqUt(gDC?Bf{;NqJG;TT8H*1)cfRZzess;Qdmty%J(aEk{qxsvk0c-EQLlFS_S(!o0o{`eUH&Gq}u1F7|(mJ{TrJSMw2
Z9F<Aqlo0Ff?k@d%8Bf6uMcL-uc%k?K(1D68Sf<h@Vnt&=fB*0_~-c)@>`W&LU_6vcaH*qi@We^!_P1`86O_;{R{Uyx!?Ui?0NJN
&UovlVniDCi&4fMXN_zklxDX>rQGZ^jQUExA2=aaN>GKdjayo-2acYS{Dva#5Jk{BIlkQ~G9wdy^wQ++CZo-Fzxqzf9?}3zEq{9I
W!7Zm{0<OxYpF-IU3qVJvLEXANS3&cFDV7yvcgxhdj;I9A6>S!3!VY@A?oBgTa3qkyI4T4%QDOk?@efL;$7pc1D43rom~R9zX;E@
Bu4w#+H6(nchPdAUt^tNG_3N%B$IpB#X_Z}#iu%)>8HmnJq}HTXn-Ag&=B`O!A3nrpOJ>%kJf7>FQ3Ay-wA?Nd$oJVP52^i4;FEa
27HG{Ci8^UKu@S-es?&#oHo7>=|%?h$N^gS^~#~`&Tb-DEA<T2*)$D^4!TZVc+ZQf20h-}Z?BStBEkcuIss-sd`}=NzYh+XUx&f}
?EUrED2oz*%|*cQD4@?PYkJR?iu-AWt=b8`+m&x8(Hhyly$$W#%TY}+)#t12DcO(ufC4P2?iHjhL3#}>nXAGfw!&*>Gykr^H*WG^
<EHoDlh#!jmsrhS0uN;%RGXnFjHc3!Ul|^N;ZPmD&iH;C=^u+H=)GE!@G#bV{7Nfmb0rNPaf|EyAlKa|n~Q1kOd_O(g`8$3<iHw7
20Kj${l;QpiPdtPpy0i}ACE0&+TvToN?20beC_&Xdd&=d%Lk(vHqiC!``ikL^Ja8ykeojNKUXC<AJ&h@Sc)$P7wFI_HuIO$+UjCF
oN@i<2m0f*`QhJ9HsV?tc=n8?$3J=TRm^B84yQ@F9aUFiL;pR#g#Fiz8tgCqP;lb+*B{0HTi<M4#2)c{y{Dcvkb;{rx*7dvpRXRi
!n<2}z4t6#-MzaiFQ5<!OqaK4F1FqWd0e^)og8Y6^fig&;<+^OI!g^NeVt{Gs7CB+J<4OUQA^qCv-U2Y##riNPPM%$9Gi1M_47&!
OIE__E;fQH_3&MS7**$QKG+vR19XvK{<2tY@WDiDLEVL5X|IRtVRHOBt;dsT*wFf>RHzf78povdLLawHey?l$6dk8fT;bu(?&t*{
U~VqyFVj2?8t(v>C@OA3v51^Ur>NJ_JG@>s^-2NHF;jb-Zt+TY%5AY-L9LY>4u<$Od7pF?0NMN|ibmVgPtAr)Be(DMID2m@b;Rnf
z7t^aURK^==aY@^$zuPqSAd8BwLj`oN9nEY2mRm%xB5W(qfj2`6mN$ECZnr(ds>X6tE9y6N9o7v@%F}-t%3FKaVvzINq0ju?sH{v
{G+c%rOBi%wxwz$S(eA&t;JkvHwf#uSo@A|z8@Zu{%y+{RIzZG4Y5|Xs}xsM^`hLWYf7gZ*wG!H=t`sxP=&0gONe{}4|)&m(~Hf@
M`D%^W~1S<y{IKwu3s_6CVoU_<WxH6niU(-hUw1E=MC_+=0k&^KK!s+B=Hdpe7>A9k4L%`z@D^)0^i8T?Z;x09V6%Q(k%7u8gHQo
rulZwSW&fmy#73bm$1p^xsXU-{8<N+a4v7{K&N`1uDwU*E{-O_AWe^koxx|cZu>L89XAMJ5iFdpu`{b3#T9T-a}eo9&&J`pmikL)
7UD<jBLvo`FP6!ncTq)P+^G0MqN|^Eb{ekxLu_>)Nvc8uNWdD}^anNWL2dOTzfGI_mdx&X$aU7&O?Pla0Ra)fk+GPLoEkNo1swQn
ztXvxMzYi?4-56qjf`{uD-o-oZD`Bua=o;wF7bsjY`-DRRleq;mk5_x0!#jiHXrJZ?x(s3g|~GD?mdif7844cgIDu12NyWS)t;44
yR1#EV?IDXRI}aO^sRd_hF1$yXAbtFGZL>_>Xnz2?}%^pb6+o+S=;a1HEq?NN_|Jz43!m6EKc85Ax#HMs{}P!RE)WgI*Y?syqp*M
a&tz1<Tyu7fD1)-7zB#z3IV@?jjw1Dxb8`F6S%IU88m&%BTB!NN6umL;pOwjx(t@RYweW#yPhw**_v2iszX;?-ryQ$eURO8(*ulV
Kwtw-Dw{^F-Six-I^YTl6VA2QP@VR|9W$st$42U}deiEQJb<Oa2x{py%L9mMMPHS`l`3`R=y<3<L6O;q-9_W^Sa;!$QoUVU%^r0U
o@y<!SULU}R&d`n_ET%P<tPHOp&oW^&Vk>9fO>znog^vb|1tLXccZhfUi6k6hw^VOyBal5fRFeI8rOzm)~~ol&au|~>9Mu(PlPMd
#%rB7ST~}Y2<pb}fC8MgR~k<z!9CFK`xCbu6>+Bm!WH<mYdjiTc~iT5Yen}X4^JrAt<$YC><;ewlWG|w#@=`%_fnZ2uX}AYUEer^
u<OQcybIj<lzXT+zOsROBj&3F6D#?eqk`#qRNlAQ#@NVLwP*6?{qZ~`^!rf5R}{A&94rZkFy;FOk1grbDqWAoaR=XPp%`VQ!>3Z&
o^ia<GIsk9v)+h+g|khg12n2-z#x%p=k`WcA4Vr9th{P{8c!--ua8sU8iU8>xG0MqpcxfrMd{N`{3jx5=h#%D*y>AX$1$+R*i7*2
X&9Rqs%>tecEk}kFPnk1J$*EWLS-8)%auerFYOWqY=TYoW1F464&M!GvLD|>`#q>mR+C|fp1gAXEJys#wYtm4>A>YMxf=}SS?$zD
7xj&k#)fP4?%&Awm=}BMSL^Z`?RHYOt}QR@t8^B)u@sqBqS*eXrU-R2TaUhjU{|JzJl8W~-1A>y)opV~Hwov;ZtdFoqp}>~w_Sf#
c7@51TR-L(X*kTwg)&0j$q8PMUK7wlba1#3%LnSM<_dtHL~j83QZcS``|S-{O*R6<Zwlg7c?wf)GsKNYn<%7HyUx}G-j9TtK*NVR
HSSeE0Ce+u-DpudMO3vJHGUaz{~vu*;s2OD)%@$+Zj=6wGOUm_3sY@<Tar{5SaC%JAA<;-WQCfPB;rRB!Ugi70}eV=>f`dlIPO#z
!wk1K<)=WTwQd^Iyw&1;jJ@RtH<_IM%|0Bg`2M8Wt`@_nJ04dL+o{xAJM>7?n5lwv+YvoxC8E*%mUG)If1g!=cb>D>{cM@sWkfEs
2ORedvRi*Q8Y4<@%pv8s)<H`|yvsy-y{55I)tx7YEyL<eIP=}+LfQ!@=Y$;2`))P9cR?4^2NIcm0gPiW%oBV(ng+i$YOwClIWoxJ
;!W6C`E5x}I$Vx-s-kguv5&P>dq6no*MZx%<DEXG*{n;!KTj5!9vYvL-Cj53#Cy_l@80Mze$Up;(R`OQN_8OHHMsk8JcYL6?GSjm
<&oE6&-`Nz)?<@6o<;YmtvJcw^Yz-nYc<f#w0C6DOJ{OGoLdb~{CC-TH`PKct;gC;GIQ9DYRCM6eA2DH7e}p&AI;54v2=R#*CnqA
oS^;M^ue!9$Np>t{nuMbe{Z=dACHaCZMg)mZeT}YI&Nja4#9Om6vcs+0v~SX6Lbx(bdsX#v@~f68e2>+<9jXHw@&79q(7>C{WzD{
6TP~B7tHu&wZGTPMd;>3ee8Tz$K+CLUE&NJ=!h(icB9(9f!^Y|G<BlQ;ReGKwPw(wyO+U{J>c)c$R4k-kvJn3^K+KXho919&^CLl
I>}(YHYvl8J7fmpL4=W76UIAR5^8l{_L(gm&+U}>X4nZMKKo|P!GzWLkd`<7u5*z}GAN($?s7uhPnbTL?LU?E&s%$QRA)n021@Pi
{0?{Tt+{_eko};;#8t;7k5Vx5RjIB$6%2*P>jz5jz%qzF#yiWtc|(3mK4;3z7Cx_=K5BOT4t5?mYOnUN;rA9WDZQ;TE;cb98~L?w
XTkbf|H?plHE<+(+8P(vBfosp#iKnp@25UQ0BR#&4E<BjhQ%QynZvkzxW*H;*s<H%bhB1FPsZtCm#?&2_MeGhOYtjuRgF9@w;^s}
UTTXoQ*iZ?MP~!Td&h0p0M@F9Q1u9Qh2xO)@nx^OA(j^s)x5(ra0oS$zOLTMn-fOWK7H%i*ocVzBrb)MmxXQc^O0KU@k%=!`@8y`
`}1PTpFN=dHqZ|K8>kdccWp24OfY)K<oz`?JABslwna%fYz3n%5BFYMg`EKEx$mSzXM~*+eP-)G#O2~|<C8I}zxdAgj`U*4Jc($3
+Yw3_2(&ZyX&c^QwgF~pT{ZTDFsk@oR~%J#4DNYXytBVl`zVjmFE{AAiL{vyzix?&9~aM)@C_9>+P7a@gmU|uvDmyT504ZoVB@1n
mzHb);>kcz>+m)0vIN%*`FKuh3+Kev>Pl}z$@*pyE&ABuT^DWx@ba9PXyuZKH%u6JrX&r)$LTd`p_K>szWs>wQbh`gJgU67Q&72-
-L6`vPtW$IR7F0T9iWwP{A_0D$l}N^EZ@x<nd$6A=ZWOu+OSobbFiK2a2c$8EBiKeY%=ViC2shgGL&AYFJ(N9_69F8L1Vb|&ztf*
UsHu-ba+mUJB!jKSa8NAt3*mrKOGVq?=10ho{*dEiGs2<I!$i+>I~rBEuS<JhnmPlyYA>r-wbV|iJPRKX(bcb=z|+}7CZCl{&$-h
{?GLHf8NOc%L&~dX7C9X`^O9PwkD5{*Vp^DVo{sNu0&eGQ(8f8C-Tc=2PqQ^tAIt8d}zPxY=vLSpZK5uw6nj|v;F*m9zqMaP$hka
w7p|p+N+&g*ojk+YGv2f`wBTOJbu4q?6>`jf7&np*V5lVFIJ&{2gt8DZQ$EGStz@}?--A(KD~Xy=JNf1j=M^k?jfY`g3(v|`qH~_
y#HgwR0-*)oSCys+40!sCk&AE#<g;*vi5-jkatpnk82)AUR(8My??%p%HL#GUXYoUO`n9Xcywa}qO*K{w71$N+WXV(f>ux<5|{gx
n=}HdJyP8)EH1b<!y13IAiK~y;<pR2_UYZ;H(#BEeiW_-!tx@)VXELLAMeMQ16%JJXO(iKvLaASEwjBhVl-#$DT>TSa&J$$*gg=_
+?w1^FW>a*?!rpmvz~}qu1C$imnkn@SEF0=a6<S8VIfig*!1u@KGj=~pyY6Z-X@PMOjn5?<o<CZWt&#LZ-U~->%4Kv$6ejpHuw8r
p0)%Ssi%|&!0)+#kaz4P8KGo_wP<=ir;n(R#?p@(dzY^|SlsS8+=ar&F}Nnj&F#}ujhgZBoe*PIINBNYfj!S(%1%k^RX1)?VZqIe
u3xWCp6}k;Rat(kKX##CPC)Zomr)})9vTzi*@d3*nf`u5Z!n(i4;2s!$yQj~28nwh(Z;Pk<B?h}+|N#LCp)DOxtG^OG<|YAf9$k!
Hh{WZU4g##Xho|i<H~(n4a)&MEZNvs+l;Q;2i|O1J`R=1UzRugWqH*9{D(dN8qV?;++2vlqRmZ?zzv=aYl$7~#K!j^jVbnUnsSF0
dwYUL1mh4GwSEVE>DP58>VK$z_eJvG-Yl7<rQQ=*_A;=x`}OSTug^CA*8Ah<Ndo@Y6q7Sx{BS@^xygNFzd;p_CzVOjmf(QT#?eHq
H7^7rER36kwDxFN6m$nYWm&j+A-5i_Tl4O>uye=g!5O;ns)yjwH#}>e<APY%hVi4??M|)=nHSI)@?2c_@(p0T&>$*1de04n026F|
pKDc6mbc&WY+m}K=b1SBqf05l|N39#Kl{%8nJxU=BL53C&U|lDWtbP4nSQ9EVw5}*Czytw#MIk|1v(+Z^&(a~!KD<S$?AHu$}6%R
w?be3oMguYibvhV>VwU+D%|{CYmhRIv*_vjFI<I2Gio}?r`?JQhUdcx+I+VaAg6qN+q^X%XklO0k%@-hG;jBV*LXJuo|D8)1+^Ef
B9j!6OJ0BCtK}Tgb$H=FoV2_aoA>4r66}<&-|0PXn$C|4-VOPRL?&@cuZNyNt=r3ZLtgce8Dw*zHp@C-zVNOY=aM&<LJh~f;4-l+
X6$%bZM|&OTsrT=l<2Fg?nv>!-MVad?(bpKI;00r&eql}t(|HJ`6%nxD<qKo3GlTOQtjo+Y($(~9<Q-GpXv>v#ryPV{s6?7VG?t^
pGKUxOHU=J29%<hCgEh=FC=-u=3>eE?7YcWMo9Cu56dS^Q9I4`wS&nu3D}kGmBecwDkQ|AF}{JP(+|)9Yds%mhAlzNyLu6xMn{@2
KWFE4fuaOV_BNKo$n|gyf5ZFuSJe1tqmsW_0Q_IvYzdZ@QGJH}@vRo!?axUFE$ouUhp+VOh03qf0{nka<UdRbYyNBC`cau~-NlNA
!EZa5_Al#+d^UiFs0ipW<fEid?#rN3U*FGp9X4vKMoKR>7KlurbmL%`wJ%k9P4FIb%I&X&?TY>+d0gsFxjPnt^bHx;o6AxUn_eUN
4~WT??h%f`o&6)qp5ZHn2(eeDn<#cwt{UqO6v4LvaK3HDNt0xH3qgE8v<!`<`?qOBuUT(=cl%|fwX&<Y6a>$-HR;-Ismg$Q?YV~u
v$2H0Kx6e$KD=(rPq#h1b=mRy+fkfKjqpJBV~w8Aas$gcy|M{@Kv1QZlik1)M5sKdt@n*sgd}2o3`?gifnHx1Of-oQ9<DBV(k>#v
TIBqqnHA){c%CL$GGMtwPzyC;T^<8^pOBJW$TN}2r~W-94H<4#O5k9KS81-`$i?+Riru?-9=p5gXzY7-1fb_6eJhRXvRm_=oj{%o
(iPa!vz2Ac9^MR7@j0x7p=X}A=ka>=dg<0ZJ0Y`VSzJsy?Dlc0EFIUK>VAgI`l;9Q_q2nub~zZG&YNIC5Sjl{#E`#MPargDfc96u
)ooO@AGLN@CFBaSn14I>yL;0wUQv`b`T7=P9uj%K@n8J~PUL@r^k4A*%=dfm#|R;wmj~4BMyXlp*+X-<M!lhqL1T;@#$%N@qVyOk
s{{7*7X9vEYwU^fIHTzW)11wrxRXJw$?v-q_Nd)h?5s`Sz$HjLjM@ZNubOnH>)@81%GxABwG`e{&XP&n14X;;ls#FRR?u%Hssi7B
yAQp0eCqMnR9L?W5L!P@g9=>ShVA1q+tft7XC%T~y0?yQ<tbif;Mm^h<_Rr^y?jnDTe8cJk|-4uK*E=6JmHETkM0)a`R7-r*tYa^
9xo;Oc1#CQhl8bP>_=ZkURYGU4Xl}LL8sWsy15`{W#Z%8^_TXmU9F`P3{Bb6N2q!8XfeksGBJCPF?W4b6nkYQ_+wV-t(=yKv+`5c
uU$PIMtz73aYV-tn{$a9MVp(?`WUm-Fa=9D*zZX*lV8pb|IdF?!+*PTAJ4V?Ov$A4Lo2j+ryg$2uGwkA9l9cV{U0T*w5q;7TLvrD
2|v$XCH?MJGp)0S?{UR#27Fw}3Tl&}E6XfedFpfoX0*Eq?bWgqgdL(3CO+7to_pb3zpR<QHkOL6J=*mLi_%c7rg^@}9_D2X?3l*z
{7^4)i!6Ue%TDW&MTcN}s8*YUH^(v`aB)9Z?Xxr)Y|jjl9%qEa9xJWQk|>8_=1n*Ln}p`!^)(nQuZ{Lu8g#kQZbm#)w{y0#-mqOh
85?Dd4&Y}rc1Jq2U3OGd?(l~?*nx$4X;Ih`t3=ACgf3>m)O*Zc%%&U5`_@96n{aXW(P;JLeh}h=?>86De3cND_^Qx^##RIEy|Th9
5jBWrxVSj+do{g0uGGYWq8~lC*lci=ex?!+&xc7{vF|C|MxxqoIl#e4kH<^q>8Y*WSTo>q+w602Zz6+b8pJZ>@$6w=k<H6oK2dOO
v|RqY`9w~@-DD!1?w@g;NJ8D{J#LbMj!YM?(MTSU;BA7nhs{3H%LSIv#AA5xlCNPSI5)7j`rcz?KYMT;RJ)p3;=vROTym4UFcP^M
zQt(zu|s6^`Rd6=9Kq>qZ?8D{aCxnoDShBimos+di`cFhl1Ta5YdKR%`C86TSg&N~_}8yoidb0WJ&6Y5lHY&My>%m*gO+m_cP^mZ
2iI^J-OHE874WA*GaBmVeDT!K>9GW4s0Q>}wsoK)SBLA&W`R80=DJ;e)8|Hn4xXn6eLFXU9K4PX_qOsqkGi31pas@_KA5x9ug~Nz
fHB0koB^E65z!BE)5p43t-u4MG=guxykz?4q>TS^dH&zD-}ix>*sZ+VDTkZnlAoG^He1*r#viM0hiS^uB2OH@yYL<F%=E{acR5Iv
)9pC8x0^&AnFZjaZ&X9J6HaC&bR(2b5Lb-n@NLPo=UBwld-Do>jmFtXJ?kxfR*w|z1NG(VtGS5WK3Z|175DaoHg87fky-!)l6-NW
(fVSq^-@E?t9(^wU8T>^<+Bx6i0N={SFkzw^MSrvf7xo|Vc%&@bM;u=AKiVr+IYk7pbvd-Z?5KIFH`r7=WeS_BP3ol?7@q($j&zV
jP8Y~iRtsz)4TIui>Cd*pam!XcW4Rw7FfGg{{=0<OLv=pffn3?CVxUpEjauWT2^<j_G6m=6<UCO_}`!fB&R}_=OKg*$K;_m(J)bO
nbm8*cjwAW;gc<_*@Eg{j_tfD;VDX)w2oFc@M9g6%XBtrK1%xFyI7tsBYYcfv&Yy}YPTER+vJd;la@QK*c&Uf4uj>Z`3fpsB0Y3Z
>)Tu43BM_Ws1(h%=lx;1<qw`$japfKe|=T@t`c4LQ9Ka5F8!@+e}eaDl4N!TJOZ`I?q2B|?YC-EnH{JnvesX6io6Q$)ofQ?EKAXQ
gi+PC*oGtg=C^uESG+vVQc~*KW6s#J!F@Jw*2H2_x9^vIS8gSpTGqIob$p-qqJXxIs`8y6&M37$650Y@ajihR-rVC|%|UcB?OdDa
>D`_;5>bP}Ikfs&Gf#&)6=>7?+Ch!t@ke{LBURd7m%?Dw=*km}6u9q%)Jv$uEWr+>N?K7f8@17=9Ji@0Z$yMsWiFR%lPjIpKf$W6
kiB6e8f<$tf!(Ry7rgBx-33#LX4xt~Eh}eIO1|3ZIf(lwCK&f$$K2Yo%gySl?#jw|N;L_A_`sGlHtpKy8SFdxWatR<W+@Zf2Hq)F
Ttu&)YHZEQ4`WhKdbg3*$<NbOiN{T1_fXos%5bc7j^&y+hUGx$GmF#yVF>&=h39I3r}}DxNhEZMJ#z4b^IQwX=Zdt+Y<6X)$cRcn
kp;EeDfm2VM$_phM(_<sOu5+@mNXp@Q!;;R6dZ=oNJk`LEH8M*60sQIT29A@2cPGKnH2PTHTaYyLlg1$;@JvWM{52aiZc5%^^N@(
^+*0y{iTiR>yO49etPFsiP0yEF$J$0#{qvpm%%c69MAphSzNn^=je)$s(vt}9toAovjgiJ=rZ4nwa+#_ooZgqEe>XXnrqa4<<r}q
;#%5y<GwxByVjp*_}Forc`5pH{<gZ<+)$WR1@I%UPR(X$r=2G`J+2r*L$(9gvT^J&+H7**9xbVjb;4POWMteSf)=bb1V@46W`w3m
7M>k7wr9sl*uCO080@F`54=v_^-PY36k2N30NE8zO3h4{x;1X@)^)9nuvaF2G$+NR($yc!lh&C&psH&+wH7(f3G4e<u&^14kKo`2
+3}Ezt5m>7+3rVwU7X&)sPDCtd#67qz72Dfa$-N&C=_6{l)1EIr^tT)!_MJ0lX^7$gOiI()2vy?#Y(1~b8Db6J~rKOwZ1@YW00R{
!IB&fQzd-+dD)lzsePNTlr3GQ+7-OoWoCT2dGy<%DG60Sxt!igIlL#gTi$e%-MHKd<KFd~{hmlQ|1%f)AFYy_*xw6ro3%@LTHhxb
&TSE9*HUjugp@!bSq5`yyRN*wyPmQZ*pT?@>#Dk_0vyLewYj^_aW84ft7zUXIB!ta^7mx)9*_Kx&+OAQ_kg6x@4*0*SA}GEhw5_P
*nphs?{|I|T&<`}2`b78XFlCCQmwWh>u*bZ;)mg-EF4SqS3MuEc7}xS8>@j-Ts_&EzOPSu^(`;<YpdprKMcSzls7-neo_Z+_A46*
@keVsZd1*8^p%-Zc@NsrYdW0SiDu`W*S*u09c3;%yX3A(=e&|ATOl_?;`;7`(tf%(q`W8(Ak$t9fE^rF`TfudLQ<glr!V@Q4c!9o
$<W&KVWm-E7QA0BPe7Cf@rpZM+a>!^I?wLiV`-uLfFmsy*L~|%dbicQvjsQTjd7x!rq+JmM#QXcr|cwTx(|5w1n6m~?*?w$+&wjR
J`b%gqDXVA$y7AoLj3H&(|~5SX6J{?%IA3st=3uXxEYqdk<>gto$Fiv3G>wqD<@B)KeezDay-iB2ksqb@JgsHRv#c~7N1u)tPia~
FdD7g#Ml973`u22mUkqoApKH{RXhZP`R+6~pdXT34SbN=2|gkg!kxRB2^PR7^(9c5@Zs%p8u7>!T-&pub@s5ENADfCKhm!K?XGnz
s@X3?)PFG}`X7BI8pvO>1^=Q((Z`=|)b{-+b~LjpX;mRRI|Z*r{-n#L-4V^2Q?SwD4$G4F1GEogeE9YD#V<1_{xLiq|95=*T?-ez
S6CfcH6O=$TWD`*vZ?hHMN`5nJA&WC`A1`<U4lDK`3%aSCqJ%W7vhK-+o<B%9Ox9|i=MjCeLl<DJg!E!thOE|tBzFu)ViZlwa)g{
*ZN|%Yu>ln=~LnXv37#a@Qb54;waffl8SZZ22wfBHcx$DH)1X9-0OOLE^fVgsD?ac{P4Nf+?)f%Aar{Qg3co9h~4TTSKYN)iE>YY
YJCs=4;QM$R3A55N#o)9$@6yMM<zV%e`|^}Q_khXmc4xhep%sk#+?rM0(Sg5<dst&xj&YZWx<XU0IJM7<~U!)*M(9KPLCK{V9=R4
FK=w{BLHv5m1B+NRv|u>$8#eaGU@f8;bk;x?tiVj@qa1=Id!J<`!kym=gLBFSHouG9n%MulY7m<m?gFY!P@WQ9qaDyNnf5Zy>x;e
(x+ZZuLDZ8!`F4cSJcJ;faGf>+Md=L#pEZFcb-l8hdx2x>-p>`(|&I=Rmfw?E5X_cx71O)^1uY`kg9^X-&J{1>Mw)*yrkBVc55ls
!Ky)f*YCJ^u0iW??e6E_bif?7$~6QUi!*D-r|T}R0%L9r-^fwb+{dTYKBp$JjtI7Tx$oTNh20sY^gJUNFVxP98f34Us{KQBXEu$}
sU`Olr7X3{a<t#Huk2ie@@cjCqi2rBYyo~OW~jcn(-ogIv~Sb_F%{p7f#8|Xq`x&L1D<#KkX<-4Zbazdvo&qJpU=b_E~u`Bf+<S+
ji$fLLA)nB3qPs$$BmDYK5A#`mVy%oKT<`IrQdZ-%#wLqnvJ{jlY0uCCi~)C7V5Y(Z}h+K%*k}|Rem6Rzj3WE)#`g)%Hv&Q{)&{=
!MLXqz(*7C?XB)E=$CKBNs@a;GLXFKqFR%?cXQiV@uwP?q_wb5G*59kV24%h@*@ktQ8583K<}D%BWSP{lWmvZuzJtf|9BZrRo&~P
dU!h$E&y%p4dE@J8q&egGC+M<t~}WVcC)hai6*+&Pq|(WnM`ZejMt(*nAK`Ea|T`ylcLf$l*VY*)CU*yg*3VL@HjJ9Ot=0NnEJjr
5`*5j?N-EgZIWTTXh)4%)vLw?1ghTebAsisvd-o|4sX%Fwmth-cJy>|^?B;|h!nj?Y!hgrI6r5i>SH|tOA~$inbcNkX)pM@ANADV
z=YTGMzzJYapKT<<jGVPasBu0YMPzW%%4xIY|Zq9PumSPZ|yQhZv8XA-Ak33ekw+7SE+QZR=wMbF8G&hx-AiO3;V2Ylj*0*9j=e)
5O_Rwp8G&)BTheu?u=baCxiNS6zLqI-euIZ=YF+4ipi_TU2x_NgJlNR^YtoX$3}ek0aRFPX%Lw0)%x?(M?bG+B0Tp8V{*B;9iZ9C
6TmCwiI|S(rTn(UNzz;Z%g)UVC&=X1c#bZbzk4p8yM)|1bG^sGCu+8`TfL{lb@3KKmcbD|jVJS2JLolThLQTUQPptY`+Dyb4Qnq8
sc;1>W&3z|n#%TIe{1e<@_~)n>1J^Mx|iq<daWJVT}ElS_Zf>S`x;+_p!UbrNxQBew4_<b^rkVHk>gQX(e{<MhAX&%^|i3#oW1lq
7Uq<L)HfGsetnbg4H4ZJcKt<KCk3o8PODjrYiFDr?D<zzpqP5~EQcx3*bz@{03|vVS^9R4D|x#Tj{~CdSSKKu_VIVw3K>z{EVKE(
VEgA<U0sg*b>45pd@FJZDDO8RVLE!Al??Ysis8s@@H*}x2P^1v4+69pPb?!~v<BE~og1QufpkGV)D@9{Y^F>kF2#brw|3g$hr4)}
Thf}#=0^IVVbG2-uiJn|y1Pfzb(PXuitkf^-!2EOm$#&w%%x`zl|{T+T!(pHo$Smixsuz*79y`rrvLGB(v!HyVYr<Dt<Q$}w(Q6B
MGQlGb>?4l2XFVGP9IgI1nEeP{-8qV*{lz!3L#zQaIm@$y3<;!OgU+FFKlm7kEVV7Qa>)*r#6!awe_O|EcZ}pv)jDfZs&SK)w5ps
bF|(o<D=Plgrv26jy;Qcwi6jB{Xy;S;4!o+P0aAG^7wRVh1+3Zc@?|2LAcQ+y|}X2*t%;QDt~#M6(}twpenn1z=tIb#;^4x6b~8g
2`3{3^bdJ<-@5jA4kr8^!Q|co`3VoVXdhHb*=+?ga_Uxtrspp4-g8CC2l>o73)aaY%oR3Af_%kicb3?b?#ov0)us4Gau90MgvDGS
GD}`Rd$~F+g4w>AT2$5NHLY7Bs|>?~oBEV5)s}dd2wR2!sZ8t29FGg~yp3u$Nt`a7fVh5VTGwJt$7^gWNw8w_??Gawzpu}ke+Jb*
$;|)4l>WF5R8XHKvIVK-qUE@Ez*?ip3y@b6CuItG3rZV$11^JB>Ta5{*t=C>@AN$m$34$)=xN>k^b)yyHDG&rGWb$=Ahx+$o_+Q6
uw{|1?sozx_M)(Q>e(IR)O>YvU6Y)xe9k!p*4NSb#~#9gRN^SkSr0d@L1pq%7L2c&uVX(fo&xR6<uP!XUxRogkdIChb=wRH%yVIO
zn|*UQkRauTG$k}%Ubz?zs9Bh!m4IWcMcEDV}%xa%3PX~PjN<`P77+aAG)YN#Ttvu0asJ7`t3h-TcP`p4lgJHPwYw;L3;I@?fkZC
Ztvt2>2O_6BA~s&Rv`|S?vpq<z`lW$_{}&O8F<R*uXpRY(1IJf+vMNJcwG+~+ZQb#(2{~4OMybyLbX@*>D57qlvg~!&{oZkf^2f}
?V`FFk69eXg6#z4$73*JPjEo1T86-Ffb1l<YCY&%zIMK~S!LS((VSq#&Q=||vasHJQkG1xgsa<b8d%+|;#X!%o#beh#udu#bywgZ
5$daj;z|y*&N`|NHZyU#Rl+YPG?SavK=qh&Z~-jv^FFzj-`i1vt)Uk+Y9|c^<Xh(#MRC)~_UKB{2bX)g6|&Um2wjNO!11y_xY{eE
KR?!&(_5y)s?mSUUmIckeVk6`)g{<LS<S8bj=}+Q3ZuY7X?i!PL;tMYkMO!Trn84FN6Us?V}kq8;4gwUEcyaz#~wDMW13x@4n^Or
RR|nkBrnL(>_q7TjS~d!Ka^;y*?nGOf0_O2|E3U*_fG!Q)F52*o0VR5j*DSAsnA(uJ@pNSjgn*7Inzsi0#%A;gtnh8QUCsg(B11$
`(cX;aZ3;BCQ9VWkRkhf|00@(`gml=aEGGpWF?GoJQ*cOJwEDXkeeGFuJnR6>yJsQ(?gr$zZe_w2D(2R;&oclvLy}&Uq~vt%AB-b
?Pdw2@7P+wV?v{TltG!KTFXcfMl&%~N7P^ub$fi5DX-9szSE0wp5L3H5?J+ZzC{HJ?@p_YA=Ssu6gU{J_dfHLya`-}(rB=9j6-E*
?HHQ~(Lv`q*JE4T!Y5o<AZDGefj7Vqhw|B6!;J2hM17V+T}V8X%paQLk+lj2LEKlVr1}Wy5ygg&pQjpe00|2z@O#<+ajI23$cgVH
Mo9r$=#7FF(k(t3%MH2lGEu~8U4YHBh8|y@mo6k|-I_HOl%Aj8q0(@$@s&Y(TNb>^znclJ|BhsTB~`ylF8@r2Z@Qy5$4+71+{>Jl
7F6#>mlNdL$06vVy2Lw6Z&<7YM7bLFrf*#QYEQgzeeB0)y<YtPmA&WEvf8#adMzBqGL*Xrk_r$(f(T~CaQ26&NDwff7y!NY;~UnT
@7!zESNr^+>iL7kGkR*Rk1=|qO<g$pMYlB74F**E^5OAyu&A7w{lz@q--uC}oj<}$b}Il6az7~7%ktBJ(Y~NLArg%0cj{Fb^u~w5
hcirf7fTDCsE){@czIV=<B7HFM5CKMHS9#~8P~#iP-~peQZT-Jv?iVn`SF1|Q)jbRq{<m8NUU_<64|JH-Rkm~?AFKp?0NiFfKy>i
oLW2L?R30~@B!NX<@v0Jtb{G?pcphpabZpP-RsP~HivYtG<d}k-vWCFrobVjjGYAh!i=YO&8-vEcvzT(L%Y}K+hZjozJxLDpyI80
BieK4L>)%Y4($+=TK~oNaVyxleDAeazK*rok6s}iSrNlvhoC)e{4~`6`+u1Q+xUAHY%U&h#PWvOegil|&p)<5H^OXZ*s!IKa`@K(
;s5^c|K&7C?TwvT{3N8;`)mE`6eP03`O9gid_aez10Gk9g8b#r{ACqFmVX7$O~c=-+C`HGY{4McQ~W{_hp_Y%M!9xnbZsYmmb-()
aEXV{SFCsVs4>{6L>|TE_sgPcBxc-g-mM2zYH2Xpe1(U^8r0^iS)^)WvbkNhv-Lya)BIR|UW?7+UgbEwa&5=Lt22JCTIZl%n9cD?
qt3Qye78KZV8Jn@XgUpn4sxE)0B07Fr^5+@$5)>*7o+xtTGT4nQbyHY`(*Rk-K(vr*MPeX@|zYe9{sk1@OYG{xAgn~IFl{&-83)6
h0-`Dp>IS@iO#x2AP{xmGrbapBSk9q4#(s2fRtm*N>$t~12^|`&Pn4fNS$msSS%NH=e`rjs<2>tlc6=^xeLLCKdtkB{%L9aKU+HN
c~s7tL*CBoJ80~@#nI@Z*H4LbF2km|l)}#E=g*n{eq;3Sj1B)WdJ6RhSp`E@I<q-W_f8St6gtj~hGhX$;wsUv=ba%_zsC19LJFJ1
vD?3{MG=e#?--(qNDc{gbd^rmI+rlQiw%+VHh|F)uuVw=+T(Xq7>8V6G2q-Q*XxZ+so-C61z%6{<4AyX_Jm>K=i=Oj(``pxR2`zK
IhKz1-OP{GX;WjKJ_7f{@F<-l_=eQqHR(K?#XxBS-68r-H2p#=iRzv!4SVD<faXu;s*Z<aB7m-dtJA08=X$LFp3wWNfWgqex~;z_
xh~i<34GoL+89+Js<B<2e}#?pKSi9dU+@1Iy8TOJ>!?pmq0%cPRuR1u+7+4!eDu~Zze8`?k%(Md0I<d3;wlN?VOb_%V4~mPaf6*7
AyX1_#P3rsnb7Bx)pDESaV8M5y-re>>iDfaKVN_uut%@X65))r&Mj`qDvW=5&E|J)M*f^JhT{L)*F=fGr+(I~sr6Z>=Y3VGK}8T8
w>P(&VHbfjsOO#M86fs6ROY0WvrHaX*XlN(MX;s0704{`Jl0?CHJ4RNESs>%I*W)y^~e))(M<2<{c<OO1H)tDhF$Gk8cwsj)r0YN
hYP4#>CHC>j?|>}WeIPmNbiZX%jLp`NT$?<G4E0+2Rf3FLZyrL-qDVolgnYNf$b6oKQ+339ji_&N3aSUYg4&ent?s3S`gU=u<xvn
({r)C-}%O6T}}(?ke%cXS165yJlK>Ht)Dr>zP|~Y;O>%N9w%Fix69spUgY6zwyCz{<F$bTXgPD1VA1Xy`3=UX2#Id*APmYn>6o+P
WO^>07oSnHGMMisn0N<<N~1L?^uv1h08P_N%|{1BIBdzbH4Ja-rQb9mezmYX@$`75?QG%qVyDNX6!H|pX>F>~xn<Xg0=#9@b4?MD
Z`LjnZ-Vk-;AOL<HsL0HOQ0aFXrt0(H+ma;c3V)i;?$}SL2o%VXPeee?kox(v42*3(6HD)V5Oh_u>Ese;m>OEW8MJ<{i~JRsKEiT
`n;1m44zYB00ip`m%l*mf!!10SWUx~BRq@-m8R3F-(C;eu6#zZE0mz8OV~*6#X;*aH{Q-WN4LqQ6tG`}(H5;S)ZXnRt>2xj1?Tim
4?|{TpPV>-Q`-HpgvfLKOk+mFpQGxwaapvzAEzr+WktsDU}$%hQ|#_bb<P9I?As6?_EFxLWd9P}&`lDdUJt%RsCcJWw*qqCFYR-w
xPF|p!Mr2K<&hu_$Qe$fpiS)HDS+b5As3BKuVXI?ksKB~8%hI+_Zo(4pq)P3SmWN_A5eF-IJFNh=H#yMy3{x<EjRCo&#vHyXkSLX
;rw&Sv7PdGbYLdr%Ms7#M6u${Y9HfP91SvYTYKGV2f}I^Q0+C-1-({%pT-!yy}^acAOZIqQ{1(nPmYi`J~|CrWDY@T+5>ltZuJ78
qD90k-o4&3Pof@z)7AOnr#W}Oj|TpGbR*P1qPyK59@n#)Q_uUO&Cx_Jr3ai*X+2jFZnVJ;dr+!9a;si@xS>$2`X(F9mpY;JWC^8T
*(zq~H71INxZ|<5yiuSN7DTrQ12`Hyk>OT_eC5>L79;~?gx%B>35zJhC8D4i$tDwPdXkoN{^^@9f^pZlJ4b`IqLep{kJF5e&BVhY
muj3oZ5Ao4LqGybT$1qMqTM#%MWdyI83!zPH%LL7#*DhLv^s%gL4$UF*@C7SILT<3p6@JNaCfhwh(gzPwXb#`ib$W-Md&wuEv%F}
rSj5i%jCX3Z3p*aYZCcqU^RNxlKFJ5inKn0)4230@9V8L_}Xx-gK;3dN?UHU!Na3CSwv{7tT_P#L;AUaZg}fbIPNy>uyc2N;jJvf
>$EY0>2JZ?v32UnP6moIzbldp$>j9V{<Y^}{~3empD~F16@y=!rLU3&BP(j$ygZl&d2Sp{t$0U2ZfZ}SgJAfMilPI|4YmC&91oA#
hNN-vn8XK?B}|M24!h^5c9VPHXq)$gCgBzk>0FKTo{jC-!b{ycgT-bvYTY>gt{Rh00T2&kQF)}@O5jsbx$O40jFc6gvM41Fue6I2
r6u3iI(;nQqc&W}$#Sd*ak@B43v<-H+_u|xXDzeCP@R<z184mSfXNftX22n~*(%N>$un3SsC1jW_A=r7%cW8XO73+Pjym#&Z><{A
HF5St%WJ_2JcZ0@yP+sxpP9HB%HJP!mQNOF$y)%97WHG4mdf1LD1!8vGL&;br<Ega0<lK-1;ZNU4g8)oUyI{I(0S!ru1EW9qx8n9
x`+y`^nODJmQdEZFJd_{!zQI%F};5x+J@%(PIIrSt5HF1XO=4kS&V$_31r=R8+3}WP@h6e@h=>;|6O3we=D!(KLb#!&WdNcIk0X;
-uK&`u!lD7A3MW~&A!!V2lFfALtajJQyfNY{tNSOdOqXI+_-*|@%{2MWy<6Ju_slQT6b@|Bywxc2jf^*qwSd4=E}wHFvTu#fG`n3
!hFoU+li4L(l>a#?aZhpB-nGmuCJ~Qv+RUtvO3<w;*ek6CeSe{%OW`!BKpZv?}z;&_Dx5X#=)!(^}<T1ndgk__tM!tHm0hHG;ij6
5Ikt|GR$U-czL*FsFVtW&Q%B*yOF!#(OAwZFxY9p7R0?LiGeg)dEdWArApJS<b5MLt?yQRT3dxt1G*KL2G;Zgv#)aY{s<Jks#X<;
(Q0<}MsRVG4e23QO!?9x6a`wD<f7H8vj_Vbb7=J{v$bLYaS24;jjrKhkQ5rLnk7CqJCs9rz83&N<JAUqgup9R;e>tM8*at%sIHYA
FIgnOymrLud8v5oqC}V(fT3a(F=WN_BBpPh*Fcx$>j%D=>i#^wWE+uIyjMSIc8KeGHy^F8Y?V1jxVUC#t=`y1Z(J~pd-eiri%_oi
e(8NWKjAy_U)V1_QuvRsNB+lXEj4(O;v1f2w=>qK#YORbUNr$}dau>KD|d46>E%8t(Q($4UEmHzvk@#^=FDt!GN`vAHn4KooP@mk
2<a|hnY-uy-0Gg1-8QPi6CPUl6&4(Ef=1%JYb3V0G^&qT125N=_!1W?OBgPiFE(}r`sbIs|DLXXdpPpX?-q8vy6g4aEbF+2|G7<?
4RTskSO}*-*Ww);?Iree*1#;}v!&jeRkZ2I)S|9<=02)XZ|FIvK|Rq&S~;fx#?Ah+U$;-`?Q`8d>?E}t@U>{18VF+yv)sE>MEqd*
VA+JO%sw<;NV9`X3gD^z$h#WuTD`gt6|20`vvqhzLI<i5U-0ft85|$LDuE6+>ye%*2{F7h5?sEUGJa)UoVw-p#hrC3pKHiJ>3L<K
k7OsWI5Ty%-#{G@%bC{!e8XvL8jRSL6@_@EU$VyQ=5U=nSPmkU<iuwA4g~4>w5om)+(rpJ<mt5ThXFl)-$wm%&SlOExQx9Y`@{4{
X^17^ZZiY`-8QAjoFqkNxFPE9_ULm>vrd-ymOTcQ>$KDsfE`qZ%Vt1S>Pb*c^=ikGUhCb-|K@T#$_o04{-*TN40~S9ZAaJJo0bje
Ku7$TpaVGZK~z6l%kOOuMvszNzDMMiIR#NA>^+Zm^JUj{X4cFwYtmRTWyQa*BwD1LTq6gK%ly<d+Midoe>khD!1<@oskShdoSX&W
sGv_T^c72j_K@A2r>z~`EYon^(_TyF>|Xej^Z1NS;(9-y1+~fX*ddSDf^zRVD$gVjDO(50<~d+4+G47&(JVw;#Y!NIyk?uJcXsT0
PnYV8`Fy+XFqqJ!Yf)wYt6}B+c2ex$fi3)(m;McGLBGm2_k`Mb_TEy766{gXM>W>yCA;?v$YwhX!L3Qmua|MJTB;p`3g;R*%88je
#b2-%Y0`4Geck8@)We~mvNHF{t^MOh)vlpLCPEw^N$}8aS8PwCBP4jpgUdm1Mwl(9t(JBaNPSV-FCJuh0OXa&QpuWd_iUl@VQMsM
24%H`MP00Q_U?D>kYc!^9G{%ULUZ$y1wtX*>kHXC77ojloGD_tu)TB*Q!IZ;;GFI)+L&gfBMC2!p&TN*vTOcaB>%TU6!DMyhtzL{
sK&oE(?Kc+Z&QB93pROI3MvTpzTwjyBD3l*#(VhZ@6?h1(Tl*5zb{xh#ko^J6Rj~3Mx}>Xx67;QuCsQ|`SV8c)zUU6&1&#XR%?!F
TGM$24mOzVj339TUeuRbRvKd(NL*(qE7V>Uy1wQ|2>}8b+YC*?V0j&Sn?6m}k2TsE51O&{(Q>HC1uj!9sL#=GHU9a{!OuEP{1^1^
4ubp#2VqY&3$w)O>I2x7bc1J5tvWm}&bqwI8gq<4rO$ZzsegEt;ZVs|ExP2q+@>`3b_V4K^VeQqJ>TQt+=BpUHO_$a=6V%w4_up9
&Qxn#db5tfhgmd@CE2+gPMkp5F7>fOW0e)3j@f_bWJ~!n`8nq$2DwFBCLdF)leep4_DW%Qno$_6aLgF3cC>S#7*$K34n-GVkXRor
OzUOqr-YvOU#FD}QmnI?KdX<zil7F325aa<ncy+fyadHU%8ry3ckT<b`oWu)gvpc{K#R*Xp41Y}zWXDo%DR)jsdyq3JGS_qCALdU
E>xmzZve3q+BtH!;G%^TRV3O*9#NbyWq;9wTKC%BsjgZRVgYA^Tw$eMSzk~3Gfgel*_ynOuSAWbujYpQWE+pnk3Ve{{{Qh)qWDbv
KiE<k{Z+4`p9cbve~H;(e^e|C`E@hpZ<#@kDR&v%O14eItw@W$t4x-)m+<lW&)J^h@peidseC41Ce5fc%ET%&zF+1_x`M%{o}=VO
s1)=Ku8sD46H*#Fkn=#b6EXJm(RBRljP7tPGn(pv$u{-rqHErgZ+#pTFQE9ILwbG3FoVZxsB82^IIHccuGSD`d9Bh=<Y2pjS3Fj4
Z@E_-6-oATtevT3IF=iZhz5)COXj9Kg}T*LcTtwqAgs*y#MY~BZ{Px&3JWKjyd|6kYDe_TMcIK<wJFR{KdJVO7qjT+st;%6Obq7R
un$DRC&7&q*WpXI{mDg?YF;<`3-)E;PISE@)$i)WXB6<t6@b@T?<~bf+aw@a%8(7=y4qgE8rHZ_bzV8tUor|tSVKP-qp9zYHf6iY
v8mYTxZ4#GluFcIfsI>ZUD_|DZJ%0MpN(!{LwMAqs?hmz36L)*MZKWh)IZv<dyvQfkm3JmWc^`PPlui-yqsGehNj7I8M4Lj)vtjO
Z;52KJbEs5t^n5_gjTZp_G6tEa+|Av7JJMcZq!%d^QCQCY|m?77CV2R?~Cj;gzs&tajZ!>DG*j5WBh<k-&iJ0zHp=GKN+`$Pa_NJ
?LKEql?|Y-4p$C7Dpwl#c66*y)njeNHAS*8Mw#`J9s#j=QR?+4&Igfhv*yK=%E^)<^LAie+vSqG?D*1p#WU8Zc;W2$Fn6n7OU{IN
P?%!tOnpLw#ef-&RXKjxzvNO*zo`g}{X10qCm9hwwH?C62RO5kT9SM|xP~@YdQzM9oq4MdGsWw(oV3=jM#tyYEi|*G=@XYf{r32&
%7;zf-SHgR)e&RJVHKit96h`7af*7Gx;IXih?lA1cCI_U=^&o#2V%4?<>dG%pED&*+wL{o$J<r6G`N_hBC1!*>OH^RJ6*-hq+@Se
@44LyBLn62qO?xg3({uZiF0%(ugz4xb%<~fSCrj8Cg|(np*RPLaf!P<(@<u)Pg9_iD@OZ#;1)!Dg}}k_`;LFLLTfc>>2PWPB_q}M
=_B9b$=+E9_ifgAWd)LUhtH(ChVpio?Ux}%t2KJ7GbRu0>HMQLcre<wi8<uNgBtI(yQO!(oA@l$QWykXwoEoX)b65Fl_zif(V1{1
)%B_m>e0kB;_^H?1LxAd-wPxcG1itr3=_D8NYF7~DP~DDqDq~X2#vB-G-^Vy%TXS~k58C{cN*X5zG8a4f?EwVEP+SxE!oH|U6a@#
0~dg$^=>bJTpIOX5eJ=COQgQ3fv{N6sDya(d~`9z5>Z}^wzv7*1PoB-*xv4;Sx>XO?s%Z^({;}O-WL4ZasIp{w$~<|cK@Yk)({a6
(+S(AanWO;E;O2D!!;w?fgdjg0C`0X87_9uWe%Af-lCK86MC>e<TtA+?z%Cr=Or_YCT$Ekiq^>FvvxUv{qRES&g(Ko1{tu0it6;U
+~gZUFO6YOtep=IoWZp;#|Fny<-H_l8@#(J?4&8w9P#`X#>7`h6)(#BfX3zS3SW*ath1U94fcqM3uj($k*GG6Md5ZNva3mb^sggp
4*d{s#)!A1N8lF6<?5+fc|fx{fRea7i+)Hs^`v?IW68E=HM#_5%>)EjR|vsGDgm?~1FQw^3YdGGG3ECC8V`71B5>fgxX;4ygnom7
B8`(E`04#%lW>cNQJV&)%?Z31xYgihWClfsZ6oEav4s~ZC3Lvx?Zk}d=B?^bwpOXIo}=WX2FslSRdx@jZCAb*w)Yg<L&NnIH`Syl
wRfp0PIjV<e<{rS{cBs}^1mf-__Vwz1GRybtnnv!ZJF%`ITtAQn&NQMFj~9c<js5zGkjf{e#zTVpfbl-xLP=y3fAYxl>Fx03&M2s
?6%7g283<&gp8n0Lwa8~>b_IB4sR!e59FGMs*gH}E5fp^Nd0H{F0N~)YR?3Aqwm&Fqiv6T&(2W3)uhgIiM-Q$@lkvp$ojq9uN>*y
3#lp`y>B32?4sHV$BwIGr$kLq&=k^~t>z?r^>F(sX|1C;?MoI<Dc{`9@k@cPDwD|v;p3bi%qReEf8)38G+*V@KGSs1*3vz9<vr!q
*~bC8k)ZWwAsAHv!f(hF-z?N#pM$gDqwIrXX>io~ji#iU=GrXIe0;Ut^%p>`PAZR5cToN@FQfmZWc&h?$>O!!R?$n+Lld{;x5q>-
$7buwlLhitCY!8fjc!BPeD-_Q*|PjCwX@}G7P{2^V-kJXg&JTwZ2rPH@y~7o{$IbE34aDG@;@MsSD98n?o-d=kJ<I&ryWG}k?Wm=
j@H4CJ*S{odus?rQ1nbM4)AeLvoQvHv%Eiha_dt7@$mQ=U#0Gqdh+VEJ3;AE@O($l&E8uf2(`@&FERw7&jIt<w1FX0(jMO_ui2aR
;#Q?j>Xp0?EWa^))2H6Fte^WdgdL3%_-h#I_4hE;-)QY0Eo}17q6I<Ib`UR%g^%+^O5(cr7<;}kMh&C1;jZ5bZ~JnGVgaC5D!-rE
V_m3#7enw~OH|C7y4^R6lIK;i&2nD?Q*#lu9<ANrT16jb+pPDBK=H6UPc?_vK8KD=RJGD+b{Hy8;+v2)1hWHMnslUZV!vac=XPRI
nkb+8keJt@NM+(^j_y#XaYbd1Pvdn|aLJvOy=SAjwts;$*|PM2AJobX>Vy>*McZJY5!yZuH}`vFyv8M&Y01zBmQi(5Z~0}n*Du`O
L##7yargb2%Z4={m#R&h{tN)zT6;Q;;Q^Y6@x75esKq!Hn>T+4+#>&Ow1~ny%LJ23pxUbl!G#8rJCdTSd;jLGSIyqtY6?eI=B}%K
CCx@RKSSI>VYF*4;n3MgZ(H7n`(*59;IcT@)K8&3(t7tn`NRWQ!zZS%Bg&C7^y)!T*q_?<1n*yAe|&tpVfVdQ*T5Qh=$ZGdJixn4
cYD_O`M7v)NL;=9)9AOK?u-5F#1Q<)IM$!du)no4b0#vrl&mI~iTcD@8~Nk*g%sTZP=B5e=L*045Yr-ufYAxudEjhqlc`%#XLx>s
`@1i;YpKDY-FCCd!w}-Iwn&<bg8q3cC0FP@91FX@SA}rgSj=#1)O?8*j>mJM_e9@-F-XK)G{lROJCO$Q`sary{|SU*e@VIi9wVE?
R6hFDOZ2|KO4;dYJZc+Bd>>?z2dJ}0={ACi4z$|&HrPMhuYQXj;?EY{_B)13w9ogVOBWa0uGO$V%Y}P))GoAXfc{8~+eh!Z(k@U-
Y<7c;xpnS+yHUQr*R09(`;0OH626+_4!2^w*`uCSoO=iYlmy)_L-oka-(`JY>zY^h!`w?2Jp`kTX18&Ucy-FBN>VO^BViBsW>y<7
>|O23&)jiO_q-#@uLIx^zLUAoRICF!e8zp0FD8oQm@nX$RNDPF#U}r@>F>3{emy_7!bi0ntr|rlb;D)1&+fP&5lfSAGC~DmQ|zTq
oKo&~eH+}3Ttdel*P|3H*XPAX$h0ojF)hbs`?+B5bt+D?7uKz@p}&5vpD%bloJiIF{jyw*8RxTZwPry7R);ckAc2?>flu(1Rl+vF
R2~I%JLZt8jA#CHG2LIWiErT*BY3J~^ff;3hF^G`&Pu9tsDo0v@vGA1@GZOM&fm&+{Og)(xjquZ+0{7j7iin$+hdeUU=SB{c9*?2
#+R|D2c6p+b$0bw2<whCQo>%(%k^GuxoYZzw>Vzk^G^?3o=Uz|uV%55acOa3MW?069BOhP^zAKZ*W3*P;@lz{?g!Iy9%OWPhP(4%
SqBD!-ddC?v#|Q8kMiLhaa&CsHuE~l*1hUNp?8|kJUUYhIIy4j5{kq}o7rbDmD@%<Y;thB5Kp@H&%a=xUKu$8{{(UBr!gNt&xicQ
qLDw$`QuW~Z*xXKYbCZafynZA7JVcOi~52l_ZmXe(H)S}FZZK5*5BEFzHqCQ(c{(0M^OOA5vGf!Eh$w-H`P|-!*`%b%2&{>c9*Mz
SFW#s_cIm3jmCRcEsLA<gVXWja!b9j_WYhFST@+wK>tK@tqwEyc(u7KA(*>tgPr{j(x{zNwABkZ{LqW>z{C%G`bM5}IAi)=GKtRw
SNE7>n)pkoL^$Qgt`R1{xH4%S^V^Xgh*=M_ch63yALfwtBqP8hi`CM+>zap1CU~oPIZ4nst$qK;Ir2<Ls--Rbd(PDN)0KfvYx$y4
ZA|T(u{gd%0=fZCW3#)2pkkaoRYnv9Us6)1c%LBCi`xU(%4E>i{S?KH(}v%@9yWqN9=u5FjViRW2(19d;4aV~)B;tYH``^qIv2^j
K7e;Ut$f(ZRlF!g4a#ECgPw8~=?#>+*&u)DP+3@j9$>GIb<<<*zR<k^a4GNA`fqS|9`<+lQ?Uw{i4{&C-rw|rZV;z+_h!l2hiX3R
B*EN3yIukx`DRZ-uC>qM$u|S45`ss)HXCi)$DI?H&#hVJie3dLu7>A#@gBxu_jR@P*mIYvicVl796*EJ`~8>!lQUoK>cio=UhH(9
Zl9Y~R%4_)D`00Gt$w6SybW8AaL+vS>Ia{u-ld`LL%DPqf_U<osMV^`rMPw=HssBCtZ*xsJTKUgZE5`JsC_FoN1oSwl;t;a-aPg+
wwCnj<8GJUGnu^Jl@C5Z?Vlc{y6RFAi$}9mJ@WvZGJCBr`%JHU8n%>X<O)~Ry}xKTA1^24L!mL&7ZJTfx~tf2O>T!HpYWVgQG2V(
tcx@#`2Y)J$kitzyp1t^TUk7d$J`h^CYK%GH}RYQYsc{Uzetnc(l<FBawDBRP7ZYGt1Dl@Fuoxy_Wn1EJ(l9*Qh2+}(I!+}$h)U`
eG5&cX^p8BZu&}2e^6r8R6hppUxYogE~VpHBmU5jM#{)r??|%!hH?{qwk$0whqHZ{^u-a-P)m7t1lCUUt=w7M;P-mtE1@{Z%CBMj
ic}jLV*b`w#+_P)TMS40Vrl=G6C<O^r&f8Fg6ZtCp=wN~0u3iH2(bNJ!ynlnba(fsVX~jY-Yxi10ohKq7d+n?SyAfrfvg;@u}juc
v7-bOYreQ$V*cLv*bJru((YupRD~C6OHXg#&-+jJ(?*@#XZ=rOF`s~?t=P!t&kAy?lw=5!!0T2GiGpz{Ph&tvoz=D?4j;Uz*xGe_
QpU;Q_*_5W&Rm|gn`c_9Tf0s%yH8Kx={y*TAe!`Cy1<n0)5p=P^9eUq8`TtS@mT4U5~Bkhl%?|)rF~OtfvJpWBf6BHLBiEmA8wTy
us!d~8wYwC@CscP9{0r*y(`zQI<ABg#xO_~eSZs;f99p_{!!bUvaQ$LXQ)XKH1q1o>8Ms%y8#{{&b==!rP-S(FlVc`nx3aYlfK`_
C+M24lb82v>*Mu*^QXVW1dc7KUT%KT_!UcPWojUX0Suj>2KHU9k7u0Q>U)JD?kn2UZ@JTCg7FRzn=L$|N@VS6k*lGcF2n}99MJF9
WrK9q%FwojMW{Q5@LGG@47EiV&yiK~B8P=iM_M>;d)CJb*B#X=>S(Dnhh^zBwOD{4#<R`TU50Q}aa`w#aD*GU#IC?nlgO$QC#=3j
y_Ga}x9Zm6?RyJDiukB^szmfsTub`~w4F$}8>BaCZ3UowV}Fd#M5K{<X>jmT>QoN3I&x2-bNM!VB7J>*KI~4|?ascnbo;Kc)80rJ
zV@`4PB)iclQU1V(y7wg@hya)`>1@NKJ;WeLYGfhGSLE&SlEn}oOZX5vqkfAk5(tV|5!s{_zp+?*c=M4Y8z&5HUfe`i)arvTjv|F
Ai5&f>^7?(VA#br@U!5J_)(q!VoBY|LUZ{;9lY!(n=2CD$QBKcrsb1?5_)y)?<OuPytJA>TN*X_C@}k;aIx-~ARJbm&Fyq*r3d~2
(<?O(Dn}o3OHx37F;T+|pG#>u=GQD?F}={iSbsY$il(7p%uEa~+`ZMTlH){asuBALE=s;)pyBS7=sfESS#v%Nug_<cn(aPVS66R%
;@lhRc}c=Q-7Wo1*nUq+`4brYJadHo7D5K)Vg&*y$QuUjxHq?Be4VGGM%yvrEH2kv(TPR?Uq0vevA3Py@x(e18q(PJy$8vSPVjLz
lm?I0<ak{O^@x<nL4GTqNM_hP<8VcF!Fy{#mMlM+yR$;I;chfDH0HC&>-3w^+dfX)^V!!)7ROah&p=sT!;^gizzr3%`AN0!-drI&
=TtaTt;TtBwEFczdoN8lIst+P`Z;(D&1jw`cRB&U)`rr+3N7Z-k)!Q93{QcQjxHDk&2dJ+3ghB^?sC!oM#{bizO;^gT0#V{j+I{*
gR+0>YLS0#{{P?+e>B*F=@NZ01iQWyUpgDza<_?6?G2=UKyp0?rFWmLl8b3xIe3jbNj-|8QJgMH&x?9}%S>apK$aaSvdajPMYRq5
o>c-IMDVh(M|fedRdP}1u;HC7W3}<fl;Uc+TRCjAE}caYyRV%5#?_mQqAVQ5Cx#DP7rt(5E1>-d&e7cUsNPj+beV2%Qko^CK)<#x
zJ3!s$Yq#<rK5Qjg)9aV106@T19%}i04p!>s=W^KeWo;qo(n-@{d1p4G1j#LWzlI4)Mu$*fs=*ojq1~Ix{Z(L@qnrHpMw+2BRaG2
V~9}=w~*}bgtT4RhAWlVL}|9B4kTf&Sov6cU-;5n0M-2BiIS(@MoBy9ALdNmdaYSux}HO{>Nuq;frDbMe^R(mX;gC-DBU|++=Nz!
)NVYw*Y{6z<^MPbPyTcJ3IC<0b3Eu&Ug)e3a(B>yuF3v9dj8s|c>k}AeZ|(f>TQkAySg4n6M9$9wG~(H#?aKwJLV+JMt5yDSfG|`
Y>Iq*s%(eRe7gopPSLPay_IhuJuH+pQY+xANu*qG_#m7d;8PFrPH~QGlD9H1^)DwE-Hdyi%N(<mC)}X7vd{)@pUJ}N@~4J*A4cqE
rhmO5KEo;3;Ujj}e)*F@YGYY(+*c-VM4rnB=}E_@@^yQ*iP~|1Ewwvc{GmQqaY00;cJIlA8k@#;oy>`N_`2sxwJuf>-`DPur%ITw
S{U)sg(kL}%2?J+CjDiG2G3%;$XbI_t2jj7jpg#i_@YI%iMMYHAFjSZ;k7-0q}kK#WhobSY)*B{v;aoqf#iqRGrtJINpJDm^5l%8
OUo|bu&*zwum(dNnx=(fKihn=SeX6D9Z8Nql6Vf`WAt$Rr2_f+5AsX+U#H;VzqGQ3gW6m(SA{Lfb)OY;u@h#U`JFyByL9eB<Rg3$
uMn`Ri-!Ha>XPbf+M5|3+HZc?SoM{6LA+$xuJ>8ku3Yqc`;5mG5I)FfqEidzq{K~XWV0G7ICTvHjnNmSp_Fb5=%BKm=J=@s-P%k_
Y&zjdVXjHE&&9}d&L5WW$D@g^Oa9@L45>TVyH`L?U8L(TVQ*VIqkjud3B!oPuw*+X=fsK3V^wvfLozW@cE4J1|D7NZ-1u7^=T{F7
`FZ{wBmZ^&{p;{&r3H2Y)Y+^d>3DxXg}+`$kl!HWhsRTY$e<xVjs*Onk=}RwaU68x=a<#+(1bR^%xOc5=BTS^TC_-!ldDvpY`w<z
Tk76Zh34ZzpaU)2q~LD2Bn{aDY=fhdGyD$wY*R)38Iw<D`j88ceQRS(po$eF)W@3#m$0b=Mte!-=CtOm`q$?cnkkp6L_wA4gazIz
Iv<<rrol891^CKbl2*aeS2+oQckx{rD7AL!YW=-LKh+Vx%Yy#<tP1$Y^A~hCAYTIDO>?glyOq!d;1hZ4x5&;L{_LKS>>S$O<YLUo
g$!&J?Si)F{9>_BibGq2ikB4-IniYVA`+NN402@p{AHQHkXHG)RR)prb+!8$9ebPKUj{*2=<h2C_@8Q0zn_0C{)l~z?b<a?httIQ
0`aBHRVB<M%Qw7QsAu53HB;@&*eXA!VPuD^EZag2Yx_~};6<IX%0gbya?q{Ir5BD@js#8bN_`dW7TNXl3)^kF{`7JpD<DySO%xzL
&6WeIgv9l&2XJ7=N7vjHFM6L;=yz}C;=+m(t^L$3UAL=F(7mg*`M|q@>Nh#}B*=xfYuR2eD_ZGOdX8RiPCy3cr;k+g=mQ+OG|hMe
I9NGNeYAQtooGnk*(<>i18}2~yJd5-3w?v^uA4>woX*hzDy_Pw=WSQA2fePmE2e!6hYtVG|9QXvKedpA2L
"""


if __name__ == "__main__":
    main()
