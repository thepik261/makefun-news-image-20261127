#!/usr/bin/env python3
"""Newspaper front page summing up Friday 27 November 2026 -- make.fun
bounty news-image-20261127.

Pure Python standard library. Draws a 1024x1024 PNG front page and writes
it to $MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png).

Stories researched from reports published on 27 November 2026 (Reuters,
BBC, The Times, Newswire NZ, Newstalk ZB, Mint):
  * Gaza: overnight strikes kill 10 people, including a Hamas-appointed
    deputy minister; a third straight night of attacks despite a
    year-old ceasefire; Hamas weighs its response.
  * New Zealand: the official count of the 7 November election lands
    at 2pm, with about 400,000 special votes; the incumbent coalition's
    two-seat majority (67 of 131) is on the line.
  * Black Friday: shoppers chase the year's biggest sales, with
    discounts deeper than last year, though watchdogs warn many
    "deals" are no bargain.
  * A diesel tanker carrying up to 7,000 tonnes capsizes off Ibiza;
    one person is killed.
  * A blast at a Bangkok oil refinery injures nine people, three
    critically; the plant shuts all its units.
  * Trump seeks a probe into "fake" US GDP figures after growth is
    revised up to 4.3%.
  * A French court orders Gerard Depardieu to stand trial over an
    alleged rape of an actress in 2018.
  * Also: Jannik Sinner out of the Australian Open 2027 with a knee
    injury; the Steelers release Aaron Rodgers; Pakistan, Saudi
    Arabia and Turkey open talks in Islamabad.

Everything is drawn with a hand-built 5x7 bitmap font (glyphs stored as
seven 5-bit rows) and a tiny PNG encoder (zlib + struct). No network, no
randomness, no third-party code: two runs produce byte-identical output.
"""

import math
import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------------------
# 5x7 bitmap font. Each glyph is 7 rows; each row is a 5-bit integer, bit 4
# is the leftmost column. Lowercase letters sit on the x-height with
# descenders on rows 6-7.
# ---------------------------------------------------------------------------
FONT = {
    "A": (0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    "B": (0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E),
    "C": (0x0F, 0x10, 0x10, 0x10, 0x10, 0x10, 0x0F),
    "D": (0x1E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x1E),
    "E": (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F),
    "F": (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10),
    "G": (0x0F, 0x10, 0x10, 0x17, 0x11, 0x11, 0x0E),
    "H": (0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    "I": (0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x1F),
    "J": (0x07, 0x02, 0x02, 0x02, 0x02, 0x09, 0x06),
    "K": (0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11),
    "L": (0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F),
    "M": (0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11),
    "N": (0x11, 0x19, 0x19, 0x15, 0x13, 0x13, 0x11),
    "O": (0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    "P": (0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10),
    "Q": (0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D),
    "R": (0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11),
    "S": (0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E),
    "T": (0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04),
    "U": (0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    "V": (0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04),
    "W": (0x11, 0x11, 0x11, 0x15, 0x15, 0x1B, 0x11),
    "X": (0x11, 0x11, 0x0A, 0x04, 0x0A, 0x11, 0x11),
    "Y": (0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04),
    "Z": (0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F),
    "0": (0x0E, 0x13, 0x15, 0x19, 0x11, 0x11, 0x0E),
    "1": (0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E),
    "2": (0x0E, 0x11, 0x01, 0x02, 0x04, 0x08, 0x1F),
    "3": (0x1E, 0x01, 0x01, 0x0E, 0x01, 0x01, 0x1E),
    "4": (0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02),
    "5": (0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E),
    "6": (0x0E, 0x10, 0x10, 0x1E, 0x11, 0x11, 0x0E),
    "7": (0x1F, 0x01, 0x02, 0x02, 0x04, 0x04, 0x04),
    "8": (0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E),
    "9": (0x0E, 0x11, 0x11, 0x1E, 0x01, 0x01, 0x0E),
    "a": (0x00, 0x00, 0x0F, 0x01, 0x0F, 0x11, 0x0F),
    "b": (0x10, 0x10, 0x1E, 0x11, 0x11, 0x11, 0x1E),
    "c": (0x00, 0x00, 0x0F, 0x10, 0x10, 0x10, 0x0F),
    "d": (0x01, 0x01, 0x0F, 0x11, 0x11, 0x11, 0x0F),
    "e": (0x00, 0x00, 0x0E, 0x11, 0x1F, 0x10, 0x0E),
    "f": (0x06, 0x09, 0x08, 0x1E, 0x08, 0x08, 0x08),
    "g": (0x00, 0x0F, 0x11, 0x11, 0x0F, 0x01, 0x0E),
    "h": (0x10, 0x10, 0x1E, 0x11, 0x11, 0x11, 0x11),
    "i": (0x04, 0x00, 0x06, 0x04, 0x04, 0x04, 0x0E),
    "j": (0x02, 0x00, 0x06, 0x02, 0x02, 0x02, 0x06),
    "k": (0x10, 0x10, 0x12, 0x14, 0x18, 0x14, 0x12),
    "l": (0x06, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E),
    "m": (0x00, 0x00, 0x1A, 0x15, 0x15, 0x15, 0x15),
    "n": (0x00, 0x00, 0x1E, 0x11, 0x11, 0x11, 0x11),
    "o": (0x00, 0x00, 0x0E, 0x11, 0x11, 0x11, 0x0E),
    "p": (0x00, 0x00, 0x1E, 0x11, 0x11, 0x1E, 0x10),
    "q": (0x00, 0x00, 0x0F, 0x11, 0x11, 0x0F, 0x01),
    "r": (0x00, 0x00, 0x16, 0x19, 0x10, 0x10, 0x10),
    "s": (0x00, 0x00, 0x0F, 0x10, 0x0E, 0x01, 0x1E),
    "t": (0x08, 0x08, 0x1E, 0x08, 0x08, 0x08, 0x06),
    "u": (0x00, 0x00, 0x11, 0x11, 0x11, 0x13, 0x0D),
    "v": (0x00, 0x00, 0x11, 0x11, 0x11, 0x0A, 0x04),
    "w": (0x00, 0x00, 0x11, 0x15, 0x15, 0x15, 0x0A),
    "x": (0x00, 0x00, 0x11, 0x0A, 0x04, 0x0A, 0x11),
    "y": (0x00, 0x11, 0x11, 0x11, 0x0F, 0x01, 0x0E),
    "z": (0x00, 0x00, 0x1F, 0x02, 0x04, 0x08, 0x1F),
    " ": (0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00),
    ".": (0x00, 0x00, 0x00, 0x00, 0x00, 0x06, 0x06),
    ",": (0x00, 0x00, 0x00, 0x00, 0x06, 0x06, 0x04),
    ":": (0x00, 0x06, 0x06, 0x00, 0x06, 0x06, 0x00),
    ";": (0x00, 0x06, 0x06, 0x00, 0x06, 0x06, 0x04),
    "!": (0x04, 0x04, 0x04, 0x04, 0x04, 0x00, 0x04),
    "?": (0x0E, 0x11, 0x01, 0x02, 0x04, 0x00, 0x04),
    "'": (0x04, 0x04, 0x08, 0x00, 0x00, 0x00, 0x00),
    '"': (0x0A, 0x0A, 0x0A, 0x00, 0x00, 0x00, 0x00),
    "-": (0x00, 0x00, 0x00, 0x1F, 0x00, 0x00, 0x00),
    "(": (0x03, 0x04, 0x08, 0x08, 0x08, 0x04, 0x03),
    ")": (0x18, 0x04, 0x02, 0x02, 0x02, 0x04, 0x18),
    "/": (0x01, 0x01, 0x02, 0x04, 0x08, 0x10, 0x10),
    "%": (0x11, 0x12, 0x02, 0x04, 0x08, 0x12, 0x11),
    "&": (0x0E, 0x11, 0x11, 0x0A, 0x14, 0x12, 0x0D),
    "+": (0x00, 0x04, 0x04, 0x1F, 0x04, 0x04, 0x00),
    "=": (0x00, 0x00, 0x1F, 0x00, 0x1F, 0x00, 0x00),
    "*": (0x00, 0x0A, 0x04, 0x1F, 0x04, 0x0A, 0x00),
    "#": (0x0A, 0x0A, 0x1F, 0x0A, 0x1F, 0x0A, 0x0A),
    "_": (0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x1F),
    "$": (0x04, 0x0F, 0x14, 0x0E, 0x05, 0x1E, 0x04),
}

for _ch, _rows in FONT.items():
    assert len(_rows) == 7 and all(0 <= _r <= 0x1F for _r in _rows), _ch


# ---------------------------------------------------------------------------
# Sheet: an RGB pixel buffer with flat-colour drawing primitives.
# ---------------------------------------------------------------------------
PAPER = (248, 244, 233)
INK = (24, 24, 24)
WHITE = (255, 255, 255)
NIGHT = (14, 22, 52)
NAVY = (18, 38, 84)
BLUE = (32, 70, 150)
SEA = (28, 90, 150)
SKY = (140, 195, 235)
RED = (178, 34, 34)
ORANGE = (216, 110, 30)
GOLD = (214, 164, 32)
GREEN = (34, 120, 60)
GREY = (96, 96, 96)
SMOKE = (120, 120, 120)
LIGHT = (238, 232, 216)
DARK = (10, 16, 40)


class Sheet:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.buf = bytearray(bg) * (w * h)

    def put(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i], self.buf[i + 1], self.buf[i + 2] = c

    def fill(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(c) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.buf[i:i + (x1 - x0) * 3] = row

    def edge(self, x, y, w, h, c, t=2):
        self.fill(x, y, w, t, c)
        self.fill(x, y + h - t, w, t, c)
        self.fill(x, y, t, h, c)
        self.fill(x + w - t, y, t, h, c)

    def hbar(self, x, y, w, c, t=1):
        self.fill(x, y, w, t, c)

    def seg(self, x0, y0, x1, y1, c, t=1):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        x, y = x0, y0
        while True:
            if t == 1:
                self.put(x, y, c)
            else:
                self.fill(x - t // 2, y - t // 2, t, t, c)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    def disc(self, cx, cy, r, c):
        for yy in range(cy - r, cy + r + 1):
            dy = yy - cy
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            self.fill(cx - dx, yy, 2 * dx + 1, 1, c)

    def oval(self, cx, cy, rx, ry, c):
        for yy in range(cy - ry, cy + ry + 1):
            dy = (yy - cy) / ry
            dx = int(rx * math.sqrt(max(0.0, 1.0 - dy * dy)))
            self.fill(cx - dx, yy, 2 * dx + 1, 1, c)

    def poly(self, pts, c):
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
            for i in range(0, len(xs) - 1, 2):
                xa = int(math.ceil(xs[i]))
                xb = int(math.floor(xs[i + 1]))
                self.fill(xa, y, xb - xa + 1, 1, c)

    def burst(self, cx, cy, r, c):
        pts = []
        for i in range(12):
            ang = -math.pi / 2 + i * math.pi / 6
            rr = r if i % 2 == 0 else r * 0.45
            pts.append((cx + int(rr * math.cos(ang)),
                        cy + int(rr * math.sin(ang))))
        self.poly(pts, c)

    # -- text ---------------------------------------------------------------
    def measure(self, s, scale):
        return len(s) * 6 * scale - scale if s else 0

    def draw_text(self, x, y, s, scale, c):
        cx = x
        for ch in s:
            rows = FONT.get(ch)
            if rows is None:
                cx += 6 * scale
                continue
            for row, bits in enumerate(rows):
                for col in range(5):
                    if bits & (1 << (4 - col)):
                        self.fill(cx + col * scale, y + row * scale,
                                  scale, scale, c)
            cx += 6 * scale
        return cx

    def centred(self, cx, y, s, scale, c):
        self.draw_text(cx - self.measure(s, scale) // 2, y, s, scale, c)

    def wrap(self, x, y, s, max_w, scale, c, leading=None):
        leading = leading or int(9 * scale)
        words, lines, cur = s.split(" "), [], ""
        for word in words:
            trial = (cur + " " + word).strip()
            if self.measure(trial, scale) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        for line in lines:
            self.draw_text(x, y, line, scale, c)
            y += leading
        return y


def encode_png(sh):
    raw = bytearray()
    stride = sh.w * 3
    for y in range(sh.h):
        raw.append(0)
        raw += sh.buf[y * stride:(y + 1) * stride]

    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", sh.w, sh.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


# ---------------------------------------------------------------------------
# Illustrations (flat vector shapes, no images needed).
# ---------------------------------------------------------------------------
def art_gaza(sh, x0, y0, x1, y1):
    """Night skyline over Gaza with an explosion burst."""
    sh.fill(x0, y0, x1 - x0, y1 - y0, NIGHT)
    for sx, sy in ((x0 + 30, y0 + 18), (x0 + 90, y0 + 34), (x0 + 160, y0 + 14),
                   (x0 + 240, y0 + 30), (x0 + 300, y0 + 16)):
        sh.put(sx, sy, WHITE)
        sh.put(sx + 1, sy, WHITE)
    # Skyline silhouettes.
    base = y1 - 14
    heights = (52, 84, 64, 100, 72, 92, 58, 78)
    bw = (x1 - x0) // len(heights)
    for i, hh in enumerate(heights):
        bx = x0 + i * bw + 4
        sh.fill(bx, base - hh, bw - 8, hh, DARK)
        for wy in range(base - hh + 8, base - 6, 14):
            sh.fill(bx + 6, wy, 4, 5, GOLD)
    sh.fill(x0, base, x1 - x0, 14, DARK)
    # Explosion burst above the skyline.
    cx, cy = x0 + (x1 - x0) * 2 // 3, y0 + 88
    sh.burst(cx, cy, 46, ORANGE)
    sh.burst(cx, cy, 26, GOLD)
    sh.disc(cx, cy, 12, WHITE)
    sh.disc(cx - 58, cy - 26, 12, SMOKE)
    sh.disc(cx - 44, cy - 38, 9, SMOKE)
    sh.disc(cx + 52, cy - 30, 10, SMOKE)


def art_ballot(sh, x0, y0, x1, y1):
    """A ballot box with a marked ballot and the 67-of-131 count."""
    sh.fill(x0, y0, x1 - x0, y1 - y0, LIGHT)
    cx = (x0 + x1) // 2
    # Ballot paper sticking out of the slot.
    sh.fill(cx - 26, y0 + 6, 52, 34, WHITE)
    sh.edge(cx - 26, y0 + 6, 52, 34, NAVY, 2)
    sh.seg(cx - 18, y0 + 26, cx - 8, y0 + 34, RED, 3)
    sh.seg(cx - 8, y0 + 34, cx + 14, y0 + 14, RED, 3)
    # Box.
    sh.fill(cx - 52, y0 + 38, 104, 52, NAVY)
    sh.fill(cx - 52, y0 + 38, 104, 6, RED)
    sh.fill(cx - 16, y0 + 44, 32, 5, INK)
    sh.draw_text(cx - sh.measure("67 / 131", 2) // 2, y0 + 58, "67 / 131",
                 2, WHITE)


def art_bag(sh, x0, y0, x1, y1):
    """A red shopping bag with a percent tag."""
    sh.fill(x0, y0, x1 - x0, y1 - y0, LIGHT)
    cx = (x0 + x1) // 2
    sh.seg(cx - 22, y0 + 26, cx - 22, y0 + 12, INK, 3)
    sh.seg(cx + 22, y0 + 26, cx + 22, y0 + 12, INK, 3)
    sh.seg(cx - 22, y0 + 12, cx + 22, y0 + 12, INK, 3)
    sh.poly([(cx - 46, y0 + 26), (cx + 46, y0 + 26), (cx + 40, y0 + 88),
             (cx - 40, y0 + 88)], RED)
    sh.seg(cx - 46, y0 + 26, cx + 46, y0 + 26, INK, 2)
    sh.disc(cx + 28, y0 + 54, 18, GOLD)
    sh.draw_text(cx + 28 - sh.measure("%", 3) // 2, y0 + 45, "%", 3, INK)


def art_tanker(sh, x0, y0, x1, y1):
    """A capsized tanker in a blue sea."""
    sh.fill(x0, y0, x1 - x0, y1 - y0, SEA)
    sh.fill(x0, y0, x1 - x0, 26, SKY)
    cx = (x0 + x1) // 2
    mid = y0 + 56
    # Capsized hull, tilted.
    sh.poly([(cx - 78, mid - 6), (cx + 78, mid - 26), (cx + 86, mid - 6),
             (cx + 70, mid + 8), (cx - 70, mid + 16)], INK)
    sh.poly([(cx - 78, mid - 6), (cx + 78, mid - 26), (cx + 82, mid - 16),
             (cx - 72, mid + 2)], RED)
    sh.fill(cx - 8, mid - 36, 16, 18, GREY)
    sh.disc(cx - 60, mid - 34, 10, SMOKE)
    sh.disc(cx - 46, mid - 46, 8, SMOKE)
    # Waves.
    for wx in range(x0 + 6, x1 - 6, 26):
        sh.seg(wx, y1 - 16, wx + 12, y1 - 16, WHITE, 2)
        sh.seg(wx + 4, y1 - 8, wx + 16, y1 - 8, WHITE, 2)
    sh.draw_text(cx - sh.measure("7,000 t", 2) // 2, y1 - 34, "7,000 t",
                 2, WHITE)


def art_refinery(sh, x0, y0, x1, y1):
    """Refinery towers with a flame."""
    sh.fill(x0, y0, x1 - x0, y1 - y0, LIGHT)
    base = y1 - 8
    # Towers and pipes.
    for tx, th in ((x0 + 22, 52), (x0 + 58, 70), (x0 + 96, 58)):
        sh.fill(tx, base - th, 22, th, GREY)
        sh.fill(tx, base - th, 22, 5, INK)
    sh.fill(x0 + 44, base - 30, 52, 6, GREY)
    sh.fill(x0 + 80, base - 44, 52, 6, GREY)
    # Flame.
    fx = x0 + 210
    sh.poly([(fx - 22, base), (fx - 26, base - 34), (fx - 8, base - 52),
             (fx + 6, base - 66), (fx + 16, base - 40), (fx + 26, base - 30),
             (fx + 20, base)], ORANGE)
    sh.poly([(fx - 10, base), (fx - 12, base - 26), (fx, base - 38),
             (fx + 10, base - 22), (fx + 12, base)], GOLD)
    sh.disc(fx - 30, base - 62, 10, SMOKE)
    sh.disc(fx - 16, base - 74, 8, SMOKE)


def art_chart(sh, x0, y0, x1, y1):
    """Rising bars with a 4.3% label."""
    sh.fill(x0, y0, x1 - x0, y1 - y0, LIGHT)
    base = y1 - 14
    bars = ((x0 + 30, 20, GREEN), (x0 + 90, 32, GOLD), (x0 + 150, 46, GREEN),
            (x0 + 210, 60, RED))
    for bx, bh, col in bars:
        sh.fill(bx, base - bh, 40, bh, col)
        sh.edge(bx, base - bh, 40, bh, INK, 2)
    sh.hbar(x0 + 16, base, x1 - x0 - 32, INK, 3)
    sh.seg(x0 + 34, base - 24, x0 + 238, base - 62, NAVY, 3)
    sh.poly([(x0 + 238, base - 62), (x0 + 222, base - 62),
             (x0 + 238, base - 48)], NAVY)
    sh.draw_text(x0 + 16, y0 + 4, "4.3%", 3, NAVY)


def art_court(sh, x0, y0, x1, y1):
    """A courthouse front: pediment and columns."""
    sh.fill(x0, y0, x1 - x0, y1 - y0, LIGHT)
    cx = (x0 + x1) // 2
    base = y1 - 8
    sh.poly([(cx - 110, y0 + 34), (cx + 110, y0 + 34), (cx, y0 + 8)], NAVY)
    sh.disc(cx, y0 + 22, 6, GOLD)
    for i in range(3):
        colx = cx - 78 + i * 66
        sh.fill(colx, y0 + 38, 18, 44, WHITE)
        sh.edge(colx, y0 + 38, 18, 44, NAVY, 2)
    sh.fill(cx - 104, y0 + 82, 208, 5, NAVY)
    sh.fill(cx - 96, base - 4, 192, 4, NAVY)


# ---------------------------------------------------------------------------
# The front page.
# ---------------------------------------------------------------------------
def panel(sh, x, y, w, h, kicker, head1, head2, body, art):
    sh.fill(x, y, w, h, PAPER)
    sh.edge(x, y, w, h, INK, 2)
    art(sh, x + 2, y + 2, x + w - 2, y + 86)
    sh.draw_text(x + 12, y + 94, kicker, 2, RED)
    sh.draw_text(x + 12, y + 114, head1, 3, INK)
    sh.draw_text(x + 12, y + 136, head2, 3, INK)
    sh.wrap(x + 12, y + 166, body, w - 24, 2, INK, leading=16)


def compose():
    sh = Sheet(W, H, PAPER)

    # Masthead.
    sh.centred(W // 2, 16, "THE WORLD IN ONE DAY", 6, INK)
    sh.fill(24, 64, 976, 4, RED)
    sh.centred(W // 2, 76, "FRIDAY, 27 NOVEMBER 2026", 3, RED)
    sh.draw_text(24, 106, "ONE DAY - ONE IMAGE", 2, GREY)
    right = "THE WORLD'S NEWS"
    sh.draw_text(1000 - sh.measure(right, 2), 106, right, 2, GREY)
    sh.hbar(24, 128, 976, INK, 2)

    # Lead story: Gaza.
    sh.fill(24, 140, 976, 250, NIGHT)
    sh.edge(24, 140, 976, 250, INK, 3)
    sh.draw_text(44, 156, "MIDDLE EAST - GAZA", 2, GOLD)
    sh.draw_text(44, 180, "10 KILLED IN GAZA", 5, WHITE)
    sh.draw_text(44, 220, "AS CEASEFIRE FRAYS", 5, WHITE)
    sh.wrap(44, 272,
            "Overnight strikes kill 10 people in Gaza, including a "
            "Hamas deputy minister. It is the third night of attacks "
            "despite a year-old ceasefire, and Hamas weighs its response.",
            560, 2, WHITE, leading=18)
    art_gaza(sh, 640, 156, 980, 374)

    # Row one: three stories.
    panel(sh, 24, 404, 312, 252, "POLITICS - WELLINGTON",
          "NZ DECIDES", "TODAY",
          "Final count due at 2pm, with 400,000 special votes. The "
          "coalition's majority is on the line.",
          art_ballot)
    panel(sh, 356, 404, 312, 252, "ECONOMY - BLACK FRIDAY",
          "BLACK FRIDAY", "BARGAIN HUNT",
          "Shoppers chase the year's biggest sales, with discounts "
          "deeper than last year.",
          art_bag)
    panel(sh, 688, 404, 312, 252, "EUROPE - IBIZA",
          "TANKER SINKS", "OFF IBIZA",
          "A diesel tanker carrying up to 7,000 tonnes capsizes off "
          "Ibiza. One person is killed.",
          art_tanker)

    # Row two: three stories.
    panel(sh, 24, 670, 312, 234, "ASIA - BANGKOK",
          "REFINERY BLAST", "IN BANGKOK",
          "A blast at a Bangkok refinery injures nine, three "
          "critically; the plant shuts down.",
          art_refinery)
    panel(sh, 356, 670, 312, 234, "AMERICA - WASHINGTON",
          "TRUMP CALLS", "GDP 'FAKE'",
          "The president seeks a probe into 'fake' GDP figures after "
          "US growth is revised up to 4.3%.",
          art_chart)
    panel(sh, 688, 670, 312, 234, "EUROPE - PARIS",
          "DEPARDIEU TO", "FACE TRIAL",
          "A French court orders Gerard Depardieu to stand trial over "
          "an alleged rape in 2018.",
          art_court)

    # Ticker.
    sh.fill(24, 918, 976, 56, INK)
    ticker = ("ALSO TODAY: SINNER OUT OF AUSTRALIAN OPEN 2027 | STEELERS "
              "RELEASE RODGERS | PAKISTAN-SAUDI-TURKEY TALKS OPEN IN "
              "ISLAMABAD")
    words, lines, cur = ticker.split(" "), [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if sh.measure(trial, 2) <= 970 or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    lines = lines[:2]
    y = 928
    for line in lines:
        sh.centred(W // 2, y, line, 2, WHITE)
        y += 18

    # Credit line.
    sh.centred(W // 2, 984,
               "SOURCES: REUTERS, BBC, THE TIMES, NEWSWIRE NZ - REPORTS "
               "OF 27 NOVEMBER 2026", 1, GREY)
    return sh


def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    data = encode_png(compose())
    path = os.path.join(outdir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    os.chmod(path, 0o644)
    print(f"wrote {path}: {W}x{H} PNG, {len(data)} bytes")


if __name__ == "__main__":
    main()
