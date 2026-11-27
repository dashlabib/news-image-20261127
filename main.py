#!/usr/bin/env python3
"""news-image-20261127: a one-page front-page image summing up the world
news of Friday 27 November 2026, drawn by hand and written to
/output/entry.png.

Pure Python 3 standard library. The PNG is encoded by hand (zlib +
CRC32), the text is set in an embedded 5x7 bitmap font, and every shape
is drawn from fixed coordinates. No network, no randomness, no clock:
two runs write byte-identical output.

Stories (all reported in the 27 November 2026 news cycle, checked
against live news pages on the morning of 27 November):
  1. A Thanksgiving storm knocks out power and disrupts flights on
     the US East Coast.
  2. Iran says two oil tankers struck sea mines near Oman's Khasab
     port in the Strait of Hormuz; oil prices rise.
  3. The US announces new tariffs of up to 20% on China, the EU and
     12 other nations (and a proposed 25% on Indian goods).
  4. A diesel tanker carrying up to 7,000 tonnes sinks off Ibiza;
     one crew member dies.
  5. North Korea's Kim Jong Un calls for an expansion of the
     nuclear programme.
  6. Russian strikes on Ukraine kill five and cut power; Ukraine
     says a laser weapon destroyed a Shahed drone in combat first.
Footer briefs: a fuel-tanker fire near Cairo kills 31; a Bangkok
oil-depot blast injures seven; SpaceX is cleared to launch a million
satellites for space data centres; UK net migration falls to its
lowest since 1997.

Run:  mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
"""

import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER = (250, 247, 238)   # warm newsprint
INK = (24, 28, 38)        # near-black
NAVY = (18, 38, 68)       # masthead
NAVY_LT = (30, 58, 96)
RED = (178, 34, 34)
GOLD = (212, 160, 32)
TEAL = (14, 110, 110)
SKY = (126, 178, 214)
SKY_DK = (70, 110, 150)
SEA = (24, 96, 140)
SEA_DK = (14, 66, 100)
GREY = (120, 126, 134)
GREY_DK = (70, 74, 82)
CLOUD = (226, 230, 235)
WHITE = (255, 255, 255)
ORANGE = (232, 110, 24)
YELLOW = (250, 204, 32)
GREEN = (34, 130, 74)
MUTED = (96, 100, 110)

# ------------------------------------------------------------------- font
# 5x7 bitmap font, uppercase + digits + punctuation. Each glyph is 7
# rows of 5 cells; '#' is ink, '.' is blank.
FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    '3': ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    '.': (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ',': (".....", ".....", ".....", ".....", ".##..", ".#...", "#...."),
    ':': (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ';': (".....", ".##..", ".##..", ".....", ".##..", ".#...", "#...."),
    '-': (".....", ".....", ".....", ".###.", ".....", ".....", "....."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    '(': ("...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."),
    ')': (".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."),
    '/': ("....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."),
    '%': ("##..#", "##.#.", "....#", "...#.", "..#..", ".#..#", "#..##"),
    '&': (".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"),
    '!': ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    '?': (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    '+': (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    '$': ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    '=': (".....", ".....", "#####", ".....", "#####", ".....", "....."),
    ' ': (".....", ".....", ".....", ".....", ".....", ".....", "....."),
}

CHAR_W, CHAR_H = 5, 7


class Canvas:
    """An RGB pixel buffer with tiny drawing primitives."""

    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.buf = bytearray(bg[0:1] * 0)  # placeholder, replaced below
        self.buf = bytearray(w * h * 3)
        for i in range(w * h):
            self.buf[3 * i:3 * i + 3] = bytes(bg)

    def px(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = 3 * (y * self.w + x)
            self.buf[i:i + 3] = bytes(c)

    def rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        row = bytes(c) * (x1 - x0)
        for yy in range(y0, y1):
            i = 3 * (yy * self.w + x0)
            self.buf[i:i + len(row)] = row

    def hline(self, x0, x1, y, c, t=1):
        for t_ in range(t):
            self.rect(min(x0, x1), y + t_, abs(x1 - x0) + 1, 1, c)

    def vline(self, x, y0, y1, c, t=1):
        for t_ in range(t):
            self.rect(x + t_, min(y0, y1), 1, abs(y1 - y0) + 1, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        """Bresenham line, thickness t (square brush)."""
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        x, y = x0, y0
        while True:
            self.rect(x - t // 2, y - t // 2, t, t, c)
            if x == x1 and y == y1:
                return
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    def circle(self, cx, cy, r, c):
        for dy in range(-r, r + 1):
            half = int((r * r - dy * dy) ** 0.5)
            self.rect(cx - half, cy + dy, 2 * half + 1, 1, c)

    def ring(self, cx, cy, r, c, t=3):
        for dy in range(-r, r + 1):
            half = int((r * r - dy * dy) ** 0.5)
            inner = int(max(0, (r - t) * (r - t) - dy * dy) ** 0.5) \
                if abs(dy) < r - t else 0
            self.rect(cx - half, cy + dy, half - inner + 1, 1, c)
            self.rect(cx + inner - 1, cy + dy, half - inner + 1, 1, c)

    def poly(self, pts, c):
        """Scanline fill of a simple polygon (even-odd rule)."""
        ys = [p[1] for p in pts]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                self.rect(int(xs[j]), y, int(xs[j + 1]) - int(xs[j]) + 1, 1, c)

    # ------------------------------------------------------------- text
    def glyph(self, x, y, ch, s, c):
        g = FONT.get(ch, FONT[' '])
        for r in range(CHAR_H):
            for col in range(CHAR_W):
                if g[r][col] in ('#', '1'):
                    self.rect(x + col * s, y + r * s, s, s, c)

    def text_w(self, s, scale):
        return len(s) * (CHAR_W + 1) * scale - scale

    def text(self, x, y, s, scale, c):
        s = s.upper()  # the embedded font is uppercase only
        for i, ch in enumerate(s):
            self.glyph(x + i * (CHAR_W + 1) * scale, y, ch, scale, c)

    def text_c(self, cx, y, s, scale, c):
        self.text(cx - self.text_w(s, scale) // 2, y, s, scale, c)

    def wrap(self, s, scale, max_w):
        """Greedy word wrap; returns a list of lines."""
        words = s.split(' ')
        lines, cur = [], ''
        for w in words:
            trial = (cur + ' ' + w).strip()
            if self.text_w(trial, scale) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
        return lines


def write_png(path, cv):
    """Encode the canvas as a PNG (filter 0 rows, zlib level 9)."""
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.buf[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(typ, data):
        return (struct.pack('>I', len(data)) + typ + data +
                struct.pack('>I', zlib.crc32(typ + data) & 0xffffffff))

    ihdr = struct.pack('>IIBBBBB', cv.w, cv.h, 8, 2, 0, 0, 0)
    png = (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr) +
           chunk(b'IDAT', comp) + chunk(b'IEND', b''))
    with open(path, 'wb') as f:
        f.write(png)
    return len(png)


# ---------------------------------------------------------------- layout
MARGIN = 24
MAST_H = 158
PANEL_TOP = MARGIN + MAST_H + 14          # 196
PANEL_H = 336
PANEL_GAP = 16
COL_W = (W - 2 * MARGIN - 2 * PANEL_GAP) // 3   # 314
FOOT_TOP = PANEL_TOP + 2 * PANEL_H + PANEL_GAP  # 884
FOOT_H = H - FOOT_TOP - MARGIN                  # 116


def panel_box(cv, col, row, accent):
    x = MARGIN + col * (COL_W + PANEL_GAP)
    y = PANEL_TOP + row * (PANEL_H + PANEL_GAP)
    cv.rect(x, y, COL_W, PANEL_H, WHITE)
    # thin border: four 2px lines
    cv.rect(x, y, COL_W, 2, INK)
    cv.rect(x, y + PANEL_H - 2, COL_W, 2, INK)
    cv.rect(x, y, 2, PANEL_H, INK)
    cv.rect(x + COL_W - 2, y, 2, PANEL_H, INK)
    cv.rect(x, y, COL_W, 6, accent)
    return x, y


def panel_text(cv, x, y, headline, sub, accent):
    """Headline (scale 3) + sub-caption (scale 2) under the art area."""
    inner = COL_W - 28
    lines = cv.wrap(headline, 3, inner)
    ty = y + 204
    for ln in lines:
        cv.text_c(x + COL_W // 2, ty, ln, 3, INK)
        ty += 24
    cv.rect(x + COL_W // 2 - 24, ty + 3, 48, 3, accent)
    ty += 15
    for ln in cv.wrap(sub, 2, inner):
        cv.text_c(x + COL_W // 2, ty, ln, 2, MUTED)
        ty += 18


# ------------------------------------------------------------ illustrations
def art_storm(cv, x, y):
    """Thanksgiving storm over the US East Coast."""
    ax, ay, aw, ah = x + 14, y + 14, COL_W - 28, 172
    cv.rect(ax, ay, aw, ah, NAVY)
    # storm clouds
    cv.circle(ax + 70, ay + 58, 44, GREY_DK)
    cv.circle(ax + 120, ay + 44, 52, GREY)
    cv.circle(ax + 175, ay + 60, 46, GREY_DK)
    cv.circle(ax + 225, ay + 46, 40, CLOUD)
    cv.circle(ax + 265, ay + 62, 34, GREY)
    # lightning bolt
    cv.poly([(ax + 150, ay + 78), (ax + 128, ay + 128), (ax + 146, ay + 128),
             (ax + 132, ay + 168), (ax + 168, ay + 108), (ax + 150, ay + 108)],
            YELLOW)
    # rain, slanted
    for i, rx in enumerate(range(ax + 16, ax + aw - 8, 26)):
        cv.line(rx, ay + 118 + (i % 3) * 8, rx - 8, ay + 142 + (i % 3) * 8,
                SKY, 3)
    # small plane, grounded by the storm
    cv.poly([(ax + 222, ay + 132), (ax + 282, ay + 132), (ax + 292, ay + 138),
             (ax + 222, ay + 138)], WHITE)
    cv.poly([(ax + 246, ay + 124), (ax + 262, ay + 124), (ax + 258, ay + 132),
             (ax + 250, ay + 132)], WHITE)
    cv.rect(ax + 232, ay + 140, 40, 3, WHITE)


def art_hormuz(cv, x, y):
    """Tankers struck by mines in the Strait of Hormuz."""
    ax, ay, aw, ah = x + 14, y + 14, COL_W - 28, 172
    cv.rect(ax, ay, aw, ah, SKY)
    cv.circle(ax + 232, ay + 30, 22, YELLOW)          # low sun
    cv.rect(ax, ay + 118, aw, ah - 118, SEA)          # sea
    cv.rect(ax, ay + 118, aw, 4, SEA_DK)
    for wx in range(ax + 6, ax + aw - 10, 34):        # wave marks
        cv.line(wx, ay + 142, wx + 16, ay + 142, WHITE, 2)
        cv.line(wx + 8, ay + 158, wx + 24, ay + 158, WHITE, 2)
    # tanker hull + containers
    cv.poly([(ax + 18, ay + 96), (ax + 210, ay + 96), (ax + 196, ay + 122),
             (ax + 30, ay + 122)], INK)
    cv.rect(ax + 44, ay + 72, 34, 24, RED)
    cv.rect(ax + 82, ay + 72, 34, 24, GOLD)
    cv.rect(ax + 120, ay + 72, 34, 24, TEAL)
    cv.rect(ax + 158, ay + 72, 34, 24, RED)
    cv.rect(ax + 196, ay + 66, 12, 30, WHITE)        # funnel
    # explosion burst over the second tanker
    bx, by = ax + 248, ay + 82
    cv.poly([(bx, by - 34), (bx + 8, by - 10), (bx + 32, by - 16),
             (bx + 14, by + 2), (bx + 30, by + 16), (bx + 8, by + 12),
             (bx, by + 34), (bx - 8, by + 12), (bx - 30, by + 16),
             (bx - 14, by + 2), (bx - 32, by - 16), (bx - 8, by - 10)],
            ORANGE)
    cv.circle(bx, by, 12, YELLOW)
    # sea mine, spiked
    mx, my = ax + 250, ay + 142
    for dx, dy in ((0, -16), (0, 16), (-16, 0), (16, 0),
                   (-11, -11), (11, -11), (-11, 11), (11, 11)):
        cv.line(mx, my, mx + dx, my + dy, INK, 3)
    cv.circle(mx, my, 11, INK)


def art_tariffs(cv, x, y):
    """New US tariffs: a rising bar chart."""
    ax, ay, aw, ah = x + 14, y + 14, COL_W - 28, 172
    cv.rect(ax, ay, aw, ah, PAPER)
    cv.rect(ax, ay, aw, ah, WHITE)
    base = ay + 148
    cv.hline(ax + 8, ax + aw - 8, base, INK, 3)
    bars = [(("CHINA", 20, TEAL), 62), (("EU", 20, NAVY_LT), 62),
            (("INDIA", 25, RED), 78), (("12+", 20, GOLD), 62)]
    bx = ax + 22
    for (label, pct, col), bh in bars:
        cv.rect(bx, base - bh, 52, bh, col)
        cv.text_c(bx + 26, base - bh - 26, str(pct) + "%", 3, INK)
        cv.text_c(bx + 26, base + 8, label, 2, MUTED)
        bx += 66
    # upward arrow over the bars
    cv.line(ax + 238, ay + 34, ax + 272, ay + 12, RED, 5)
    cv.line(ax + 272, ay + 12, ax + 258, ay + 14, RED, 5)
    cv.line(ax + 272, ay + 12, ax + 268, ay + 28, RED, 5)


def art_ibiza(cv, x, y):
    """A diesel tanker going down off Ibiza."""
    ax, ay, aw, ah = x + 14, y + 14, COL_W - 28, 172
    cv.rect(ax, ay, aw, ah, SKY)
    cv.circle(ax + 44, ay + 30, 20, YELLOW)
    cv.rect(ax, ay + 104, aw, ah - 104, SEA)
    cv.rect(ax, ay + 104, aw, 4, SEA_DK)
    for wx in range(ax + 6, ax + aw - 10, 34):
        cv.line(wx, ay + 128, wx + 16, ay + 128, WHITE, 2)
        cv.line(wx + 8, ay + 152, wx + 24, ay + 152, WHITE, 2)
    # sinking tanker, bow down
    cv.poly([(ax + 40, ay + 78), (ax + 190, ay + 52), (ax + 208, ay + 66),
             (ax + 196, ay + 96), (ax + 52, ay + 118)], INK)
    cv.rect(ax + 120, ay + 40, 30, 20, RED)
    cv.rect(ax + 152, ay + 34, 30, 20, GOLD)
    cv.line(ax + 44, ay + 84, ax + 190, ay + 60, WHITE, 2)
    # life ring floating clear
    rx, ry = ax + 244, ay + 128
    cv.ring(rx, ry, 20, ORANGE, 8)
    cv.rect(rx - 20, ry - 3, 8, 6, WHITE)
    cv.rect(rx + 12, ry - 3, 8, 6, WHITE)
    cv.rect(rx - 3, ry - 20, 6, 8, WHITE)
    cv.rect(rx - 3, ry + 12, 6, 8, WHITE)


def art_kim(cv, x, y):
    """North Korea's nuclear expansion: a missile climbing."""
    ax, ay, aw, ah = x + 14, y + 14, COL_W - 28, 172
    cv.rect(ax, ay, aw, ah, NAVY)
    for sx, sy in ((30, 26), (90, 52), (200, 30), (252, 66), (150, 20),
                   (270, 110), (26, 120)):
        cv.rect(ax + sx, ay + sy, 4, 4, WHITE)
    # missile body, nose up
    mx = ax + 140
    cv.poly([(mx - 14, ay + 118), (mx + 14, ay + 118), (mx + 14, ay + 44),
             (mx, ay + 18), (mx - 14, ay + 44)], WHITE)
    cv.poly([(mx - 14, ay + 118), (mx - 34, ay + 146), (mx - 14, ay + 132)],
            RED)
    cv.poly([(mx + 14, ay + 118), (mx + 34, ay + 146), (mx + 14, ay + 132)],
            RED)
    cv.rect(mx - 14, ay + 78, 28, 6, RED)
    # flame
    cv.poly([(mx - 10, ay + 146), (mx + 10, ay + 146), (mx, ay + 170)],
            ORANGE)
    cv.poly([(mx - 5, ay + 146), (mx + 5, ay + 146), (mx, ay + 162)],
            YELLOW)
    # radiation trefoil, small, lower left
    tx, ty = ax + 48, ay + 138
    cv.circle(tx, ty, 26, YELLOW)
    cv.circle(tx, ty, 8, INK)
    for ang in (90, 210, 330):
        import math
        r = math.radians(ang)
        cv.circle(tx + int(17 * math.cos(r)), ty - int(17 * math.sin(r)),
                  9, INK)


def art_laser(cv, x, y):
    """Ukraine's laser downs a Shahed drone."""
    ax, ay, aw, ah = x + 14, y + 14, COL_W - 28, 172
    cv.rect(ax, ay, aw, ah, SKY_DK)
    for sx, sy in ((24, 24), (120, 40), (230, 28), (270, 90), (60, 70)):
        cv.rect(ax + sx, ay + sy, 4, 4, WHITE)
    cv.rect(ax, ay + 140, aw, ah - 140, GREY_DK)     # ground line
    # laser beam from lower left
    cv.line(ax + 8, ay + 164, ax + 196, ay + 62, RED, 5)
    cv.line(ax + 8, ay + 164, ax + 196, ay + 62, YELLOW, 2)
    # drone body
    dx, dy = ax + 208, ay + 58
    cv.rect(dx - 26, dy - 8, 52, 16, INK)
    cv.circle(dx, dy, 7, RED)
    for ox in (-34, 34):
        cv.line(dx + ox - 12, dy - 14, dx + ox + 12, dy - 14, INK, 3)
        cv.line(dx + ox, dy - 8, dx + ox, dy - 14, INK, 3)
    cv.line(dx - 26, dy + 8, dx - 34, dy + 22, INK, 3)
    cv.line(dx + 26, dy + 8, dx + 34, dy + 22, INK, 3)
    # impact flash where the beam meets the drone
    cv.poly([(dx - 22, dy - 4), (dx - 34, dy - 16), (dx - 14, dy - 18),
             (dx - 22, dy - 30), (dx - 4, dy - 16), (dx + 8, dy - 26),
             (dx + 2, dy - 10), (dx + 16, dy - 6), (dx - 2, dy + 2)],
            YELLOW)


# ------------------------------------------------------------------- page
PANELS = [
    ("US", art_storm, NAVY_LT,
     "THANKSGIVING STORM HITS US EAST COAST",
     "Power cut, flights disrupted"),
    ("MIDDLE EAST", art_hormuz, ORANGE,
     "TANKERS HIT MINES IN HORMUZ",
     "Iran says mines struck near Khasab; oil climbs"),
    ("TRADE", art_tariffs, TEAL,
     "TRUMP SETS NEW TARIFFS OF UP TO 20%",
     "China, the EU and 12 more nations hit"),
    ("EUROPE", art_ibiza, SEA,
     "DIESEL TANKER SINKS OFF IBIZA, ONE DEAD",
     "7,000 tonnes of diesel aboard"),
    ("ASIA", art_kim, RED,
     "KIM ORDERS NUCLEAR EXPANSION",
     "Programme to widen despite US overture"),
    ("EUROPE", art_laser, GREEN,
     "UKRAINE LASER DOWNS A DRONE IN COMBAT FIRST",
     "Russian strikes kill five; power cut"),
]

TICKER = ("ALSO TODAY: CAIRO TANKER FIRE KILLS 31 - BANGKOK OIL DEPOT "
          "BLAST HURTS 7 - SPACEX CLEARED FOR 1M SATELLITES - UK "
          "MIGRATION LOWEST SINCE 1997")


def build():
    cv = Canvas(W, H, PAPER)
    # masthead
    cv.rect(0, 0, W, MAST_H, NAVY)
    cv.rect(0, MAST_H - 4, W, 4, GOLD)
    cv.text_c(W // 2, 20, "THE WORLD IN ONE IMAGE", 3, GOLD)
    cv.text_c(W // 2, 52, "FRIDAY 27 NOVEMBER 2026", 6, WHITE)
    cv.text_c(W // 2, 118, "SIX STORIES FROM THE DAY SO FAR", 2, SKY)

    # six panels
    for i, (kicker, art, accent, headline, sub) in enumerate(PANELS):
        col, row = i % 3, i // 3
        x, y = panel_box(cv, col, row, accent)
        art(cv, x, y)
        cv.text_c(x + COL_W // 2, y + 188, kicker, 2, accent)
        panel_text(cv, x, y, headline, sub, accent)

    # footer ticker
    fx = MARGIN
    fy = FOOT_TOP
    cv.rect(fx, fy, W - 2 * MARGIN, FOOT_H, WHITE)
    cv.rect(fx, fy, W - 2 * MARGIN, 2, INK)
    cv.rect(fx, fy + FOOT_H - 2, W - 2 * MARGIN, 2, INK)
    cv.rect(fx, fy, 2, FOOT_H, INK)
    cv.rect(fx + W - 2 * MARGIN - 2, fy, 2, FOOT_H, INK)
    cv.text(fx + 16, fy + 14, "ALSO TODAY:", 2, RED)
    lines = cv.wrap(TICKER[len("ALSO TODAY: "):], 2, W - 2 * MARGIN - 32 - 150)
    ty = fy + 14
    for ln in lines:
        cv.text(fx + 16 + 150, ty, ln, 2, INK)
        ty += 22
    cv.text_c(W // 2, fy + FOOT_H - 26,
              "FRIDAY 27 NOVEMBER 2026 - THE WORLD IN ONE IMAGE", 2, MUTED)
    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path, build())
    print(f"wrote {path} ({size} bytes, 1024x1024)")


if __name__ == "__main__":
    main()
