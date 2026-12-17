#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard.

Draws a big orange tabby caught sitting ON a keyboard, denying
everything with a raised shrug paw while its other paw stays planted
on a glowing key and its tail secretly holds the spacebar.

Pure standard library (the scorer has no Pillow): a small scanline
raster canvas at 2x supersampling, box-downsampled to 1024x1024,
encoded as a true-colour PNG with zlib/struct. Deterministic.
"""

import math
import os
import struct
import zlib

OUT_W = 1024
OUT_H = 1024
SS = 2  # supersampling factor

# Palette: big shapes, high contrast, thumbnail-first.
WALL = (74, 44, 62)
WALL_DARK = (58, 34, 50)
WALL_SOFT = (92, 58, 66)
DESK = (96, 58, 28)
DESK_DARK = (70, 40, 18)
FRAME = (18, 20, 28)
SCREEN = (10, 42, 46)
SCREEN_EDGE = (38, 198, 190)
MINT = (126, 255, 190)
PALE_YELLOW = (255, 236, 150)
SKY = (140, 205, 255)
PINK_TXT = (255, 165, 205)
KB_BASE = (40, 48, 70)
KB_EDGE = (16, 20, 34)
KEY = (233, 238, 247)
KEY_SHADOW = (150, 160, 182)
KEY_EDGE = (90, 100, 125)
KEY_HOT = (255, 205, 62)
KEY_HOT_EDGE = (196, 132, 10)
INK = (32, 22, 30)
ORANGE = (245, 148, 28)
ORANGE_DARK = (198, 104, 8)
CREAM = (255, 227, 176)
OUTLINE = (43, 20, 0)
NOSE_PINK = (244, 114, 140)
PAD_PINK = (255, 160, 165)
EAR_PINK = (255, 150, 150)
EYE_GREEN = (18, 154, 88)
SWEAT = (96, 190, 255)
SWEAT_EDGE = (30, 110, 190)
SPARK = (255, 220, 80)
WHITE = (255, 255, 255)
EYE_DARK = (10, 10, 14)
MOUTH = (70, 28, 34)
TONGUE = (255, 140, 160)
SWEAT_HI = (220, 242, 255)
EXCLAIM = (255, 224, 84)

# 5x7 bitmap font (rows top->bottom, '#' = ink).
_FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "D": ["###..", "#..#.", "#...#", "#...#", "#...#", "#..#.", "###.."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "J": ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "X": ["#...#", ".#.#.", "..#..", "..#..", "..#..", ".#.#.", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    "a": [".....", ".....", ".####", "....#", ".####", "#...#", ".####"],
    "b": ["#....", "#....", "####.", "#...#", "#...#", "#...#", "####."],
    "c": [".....", ".....", ".####", "#....", "#....", "#....", ".####"],
    "d": ["....#", "....#", ".####", "#...#", "#...#", "#...#", ".####"],
    "e": [".....", ".....", ".###.", "#...#", "#####", "#....", ".###."],
    "f": ["..##.", ".#...", "####.", ".#...", ".#...", ".#...", ".#..."],
    "g": [".....", ".####", "#...#", "#...#", ".####", "....#", ".###."],
    "h": ["#....", "#....", "####.", "#...#", "#...#", "#...#", "#...#"],
    "j": ["...#.", ".....", "..##.", "...#.", "...#.", "#..#.", ".##.."],
    "k": ["#....", "#....", "#..#.", "#.#..", "##...", "#.#..", "#..#."],
    "l": [".##..", "..#..", "..#..", "..#..", "..#..", "..#..", ".####"],
    "m": [".....", ".....", "##.#.", "#.#.#", "#.#.#", "#.#.#", "#.#.#"],
    "n": [".....", ".....", "####.", "#...#", "#...#", "#...#", "#...#"],
    "q": [".....", ".....", ".####", "#...#", "#...#", ".####", "....#"],
    "r": [".....", ".....", "#.##.", "##..#", "#....", "#....", "#...."],
    "s": [".....", ".....", ".####", "#....", ".###.", "....#", "####."],
    "t": [".#...", ".#...", "####.", ".#...", ".#...", ".#..#", "..##."],
    "v": [".....", ".....", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "w": [".....", ".....", "#...#", "#.#.#", "#.#.#", "#.#.#", ".#.#."],
    "x": [".....", ".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#"],
    "y": [".....", ".....", "#...#", "#...#", ".####", "....#", ".###."],
    "z": [".....", ".....", "#####", "...#.", "..#..", ".#...", "#####"],
    ";": [".#...", ".#...", ".....", ".....", ".#...", ".#...", "#...."],
    ",": [".....", ".....", ".....", ".....", ".#...", ".#...", "#...."],
    "/": ["....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."],
    " ": ["....."] * 7,
}


class Canvas:
    """Scanline raster canvas in 1024-space coordinates, SS supersampled."""

    def __init__(self, bg):
        self.w = OUT_W * SS
        self.h = OUT_H * SS
        self.px = bytearray(bytes(bg) * (self.w * self.h))

    def _span(self, y, x0, x1, color):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        i = (y * self.w + x0) * 3
        n = x1 - x0 + 1
        self.px[i:i + n * 3] = bytes(color) * n

    def rect(self, x0, y0, x1, y1, color):
        ya, yb = int(round(y0 * SS)), int(round(y1 * SS))
        xa, xb = int(round(x0 * SS)), int(round(x1 * SS))
        for y in range(ya, yb + 1):
            self._span(y, xa, xb, color)

    def ellipse(self, cx, cy, rx, ry, color):
        cxs, cys = cx * SS, cy * SS
        rxs, rys = rx * SS, ry * SS
        ya = int(math.floor(cys - rys))
        yb = int(math.ceil(cys + rys))
        for y in range(ya, yb + 1):
            t = (y - cys) / rys
            if abs(t) > 1.0:
                continue
            dx = rxs * math.sqrt(1.0 - t * t)
            self._span(y, int(round(cxs - dx)), int(round(cxs + dx)), color)

    def ellipse_o(self, cx, cy, rx, ry, fill, outline, width):
        self.ellipse(cx, cy, rx, ry, outline)
        self.ellipse(cx, cy, rx - width, ry - width, fill)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def rrect(self, x0, y0, x1, y1, r, color):
        ya, yb = int(round(y0 * SS)), int(round(y1 * SS))
        xa, xb = int(round(x0 * SS)), int(round(x1 * SS))
        rs = r * SS
        for y in range(ya, yb + 1):
            inset = 0.0
            if y < ya + rs:
                dy = (ya + rs - y) / rs
                inset = rs * (1.0 - math.sqrt(max(0.0, 1.0 - dy * dy)))
            elif y > yb - rs:
                dy = (y - (yb - rs)) / rs
                inset = rs * (1.0 - math.sqrt(max(0.0, 1.0 - dy * dy)))
            self._span(y, int(round(xa + inset)), int(round(xb - inset)), color)

    def rrect_o(self, x0, y0, x1, y1, r, fill, outline, width):
        self.rrect(x0, y0, x1, y1, r, outline)
        self.rrect(x0 + width, y0 + width, x1 - width, y1 - width,
                   max(1, r - width), fill)

    def polygon(self, pts, color):
        sp = [(x * SS, y * SS) for (x, y) in pts]
        ys = [p[1] for p in sp]
        ya, yb = int(math.floor(min(ys))), int(math.ceil(max(ys)))
        n = len(sp)
        for y in range(ya, yb + 1):
            yc = y + 0.5
            nodes = []
            for i in range(n):
                x1, y1 = sp[i]
                x2, y2 = sp[(i + 1) % n]
                if (y1 <= yc < y2) or (y2 <= yc < y1):
                    nodes.append(x1 + (yc - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(y, int(round(nodes[i])), int(round(nodes[i + 1])), color)

    def line(self, x0, y0, x1, y1, width, color):
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(dist * SS / max(1.0, width * SS * 0.35)))
        r = width / 2.0
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, color)

    def polyline(self, pts, width, color):
        for i in range(len(pts) - 1):
            self.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                      width, color)

    def polygon_o(self, pts, fill, outline, width):
        self.polygon(pts, fill)
        ring = list(pts) + [pts[0]]
        self.polyline(ring, width, outline)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color):
        steps = 60
        prev = None
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev is not None:
                self.line(prev[0], prev[1], p[0], p[1], width, color)
            prev = p

    def text(self, x, y, s, block, color):
        cx = x
        for ch in s:
            glyph = _FONT.get(ch)
            if glyph:
                for gy, row in enumerate(glyph):
                    for gx, cell in enumerate(row):
                        if cell == "#":
                            self.rect(cx + gx * block, y + gy * block,
                                      cx + (gx + 1) * block - 1,
                                      y + (gy + 1) * block - 1, color)
            cx += 6 * block

    def text_w(self, s, block):
        return len(s) * 6 * block - block

    def downsample(self):
        out = bytearray(OUT_W * OUT_H * 3)
        src = self.px
        w = self.w
        for oy in range(OUT_H):
            for ox in range(OUT_W):
                r = g = b = 0
                base = ((oy * SS) * w + ox * SS) * 3
                for dy in range(SS):
                    i = base + dy * w * 3
                    for dx in range(SS):
                        j = i + dx * 3
                        r += src[j]
                        g += src[j + 1]
                        b += src[j + 2]
                n = SS * SS
                o = (oy * OUT_W + ox) * 3
                out[o] = r // n
                out[o + 1] = g // n
                out[o + 2] = b // n
        return bytes(out)


def _catmull(p0, p1, p2, p3, t):
    t2, t3 = t * t, t * t * t
    return (
        0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t
               + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
               + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3),
        0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t
               + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
               + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3),
    )


def draw_scene():
    c = Canvas(WALL)

    # --- Room: wall + desk -------------------------------------------
    c.rect(0, 0, 1024, 580, WALL)
    c.rect(0, 580, 1024, 1024, DESK)
    c.rect(0, 572, 1024, 588, DESK_DARK)
    c.ellipse(85, 35, 245, 215, WALL_SOFT)
    c.ellipse(985, 430, 165, 130, WALL_DARK)

    # --- Monitor with gibberish --------------------------------------
    c.rrect(58, 38, 966, 434, 34, FRAME)
    c.rrect_o(86, 64, 938, 408, 22, SCREEN, SCREEN_EDGE, 4)
    for i, col in enumerate([(255, 92, 92), (255, 196, 86), (92, 220, 120)]):
        c.circle(126 + i * 46, 99, 13, col)

    c.text(114, 128, "asdfjkl; qwerty", 9, MINT)
    c.text(114, 204, "zxcvbnm asdfgh", 9, PALE_YELLOW)
    c.text(114, 324, "qwer", 8, SKY)
    c.text(768, 324, "jkl;", 8, PINK_TXT)
    c.rect(114, 384, 156, 400, MINT)

    # caught-reaction exclamation, left of the cat
    c.rect(162, 452, 196, 526, OUTLINE)
    c.rect(168, 458, 190, 520, EXCLAIM)
    c.rect(162, 540, 196, 574, OUTLINE)
    c.rect(168, 546, 190, 568, EXCLAIM)

    # --- Chunky keyboard ---------------------------------------------
    c.rrect_o(26, 622, 998, 992, 30, KB_BASE, KB_EDGE, 6)

    rows = [
        (list("QWERTYUIOP"), 650),
        (list("ASDFGHJKL;"), 736),
        (list("ZXCVBNM,/"), 822),
    ]
    key_w, key_h, gap = 80, 64, 12
    total_w = 10 * key_w + 9 * gap
    start_x = (1024 - total_w) // 2
    hot_keys = {"D"}
    for letters, top in rows:
        for i, ch in enumerate(letters):
            x0 = start_x + i * (key_w + gap)
            x1 = x0 + key_w
            y0, y1 = top, top + key_h
            hot = ch in hot_keys
            c.rrect(x0, y0 + 6, x1, y1 + 6, 12, KEY_SHADOW)
            c.rrect_o(x0, y0, x1, y1, 12,
                      KEY_HOT if hot else KEY,
                      KEY_HOT_EDGE if hot else KEY_EDGE, 3)
            tw = c.text_w(ch, 6)
            c.text(x0 + key_w / 2 - tw / 2, y0 + 11, ch, 6, INK)
    # space row: side keys + glowing spacebar
    c.rrect_o(start_x, 912, start_x + 164, 972, 12, KEY, KEY_EDGE, 3)
    c.rrect_o(856, 912, 970, 972, 12, KEY, KEY_EDGE, 3)
    c.rrect(256, 918, 768, 978, 12, KEY_SHADOW)
    c.rrect_o(256, 912, 768, 972, 12, KEY_HOT, KEY_HOT_EDGE, 3)

    # --- Tail: curls from behind the body onto the spacebar ----------
    ctrl = [
        (716, 700), (796, 736), (842, 800), (828, 870),
        (752, 918), (620, 940), (480, 944), (366, 940),
    ]
    tail_xy = []
    for i in range(len(ctrl) - 1):
        p0 = ctrl[max(i - 1, 0)]
        p1, p2 = ctrl[i], ctrl[i + 1]
        p3 = ctrl[min(i + 2, len(ctrl) - 1)]
        for step in range(14):
            tail_xy.append(_catmull(p0, p1, p2, p3, step / 14))
    tail_xy.append(ctrl[-1])
    c.polyline(tail_xy, 58, OUTLINE)
    c.polyline(tail_xy, 44, ORANGE)
    for (x, y) in [(822, 812), (772, 894), (648, 932)]:
        c.line(x, y - 16, x + 14, y + 16, 9, ORANGE_DARK)

    # --- Body sitting ON the keyboard --------------------------------
    c.ellipse_o(512, 704, 262, 168, ORANGE, OUTLINE, 7)
    c.ellipse(512, 735, 140, 113, CREAM)
    for (x0, y0, x1, y1) in [
        (292, 614, 344, 630), (300, 688, 348, 702),
        (684, 620, 728, 636), (330, 560, 372, 572),
    ]:
        c.line(x0, y0, x1, y1, 10, ORANGE_DARK)

    # --- Planted paw pressing the glowing D key ----------------------
    for (x0, y0, x1, y1) in [
        (292, 712, 278, 692), (452, 712, 466, 692),
        (288, 820, 272, 842), (372, 828, 372, 852), (456, 820, 472, 842),
    ]:
        c.line(x0, y0, x1, y1, 7, SPARK)
    c.rrect(242, 742, 322, 806, 12, KEY_SHADOW)
    c.rrect_o(242, 736, 322, 800, 12, KEY_HOT, KEY_HOT_EDGE, 3)
    _dw = c.text_w("D", 6)
    c.text(282 - _dw / 2, 747, "D", 6, INK)
    c.ellipse_o(382, 780, 70, 38, ORANGE, OUTLINE, 6)
    for tx in (350, 384, 418):
        c.line(tx, 758, tx, 794, 5, OUTLINE)

    # --- Raised shrug paw ("wasn't me") ------------------------------
    c.line(640, 668, 792, 552, 86, OUTLINE)
    c.line(640, 668, 792, 552, 68, ORANGE)
    c.arc(851, 533, 69, 71, -60, 60, 8, SPARK)
    c.ellipse_o(812, 546, 66, 66, ORANGE, OUTLINE, 6)
    c.ellipse_o(812, 556, 36, 28, PAD_PINK, OUTLINE, 4)
    for (px, py) in [(786, 506), (814, 496), (840, 506)]:
        c.ellipse_o(px, py, 11, 11, PAD_PINK, OUTLINE, 3)

    # --- Head ----------------------------------------------------------
    c.polygon_o([(330, 342), (252, 250), (414, 284)], ORANGE, OUTLINE, 6)
    c.polygon_o([(694, 342), (772, 250), (610, 284)], ORANGE, OUTLINE, 6)
    c.polygon([(332, 324), (292, 274), (384, 294)], EAR_PINK)
    c.polygon([(692, 324), (732, 274), (640, 294)], EAR_PINK)
    c.ellipse_o(512, 450, 224, 190, ORANGE, OUTLINE, 7)
    for sx in (452, 506, 560):
        c.line(sx, 284, sx, 334, 12, ORANGE_DARK)
    c.line(316, 482, 372, 496, 9, ORANGE_DARK)
    c.line(708, 482, 652, 496, 9, ORANGE_DARK)

    # raised innocent brows (upper arcs)
    c.arc(411, 386, 59, 40, 200, 340, 10, OUTLINE)
    c.arc(613, 386, 59, 40, 200, 340, 10, OUTLINE)

    # huge wide eyes staring at the viewer
    for cx in (412, 612):
        c.ellipse_o(cx, 450, 66, 66, WHITE, OUTLINE, 6)
        c.ellipse_o(cx, 453, 38, 41, EYE_GREEN, OUTLINE, 4)
        c.ellipse(cx, 454, 20, 24, EYE_DARK)
        c.ellipse(cx - 15, 428, 11, 12, WHITE)
        c.ellipse(cx + 19, 463, 7, 7, WHITE)

    # muzzle, nose, small "o" mouth
    c.ellipse(512, 544, 106, 60, CREAM)
    c.polygon_o([(486, 506), (538, 506), (512, 534)], NOSE_PINK, OUTLINE, 4)
    c.ellipse_o(512, 566, 26, 26, MOUTH, OUTLINE, 5)
    c.ellipse(512, 575, 16, 11, TONGUE)

    # whiskers
    for (x0, y0, x1, y1) in [
        (300, 490, 416, 508), (306, 534, 416, 532),
        (724, 490, 608, 508), (718, 534, 608, 532),
    ]:
        c.line(x0, y0, x1, y1, 5, WHITE)

    # sweat drop: caught!
    c.polygon_o([(706, 330), (680, 388), (732, 388)], SWEAT, SWEAT_EDGE, 4)
    c.ellipse_o(706, 401, 30, 25, SWEAT, SWEAT_EDGE, 4)
    c.ellipse(696, 396, 8, 10, SWEAT_HI)

    # --- Tail tip pressing the spacebar (the twist, on top) ----------
    c.ellipse_o(364, 940, 68, 28, ORANGE, OUTLINE, 6)
    for tx in (340, 376):
        c.line(tx, 926, tx, 954, 5, OUTLINE)
    for (x0, y0, x1, y1) in [(300, 902, 288, 884), (428, 902, 440, 884)]:
        c.line(x0, y0, x1, y1, 6, SPARK)

    return c


def encode_png(rgb):
    raw = bytearray()
    stride = OUT_W * 3
    for y in range(OUT_H):
        raw.append(0)
        raw.extend(rgb[y * stride:(y + 1) * stride])

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", OUT_W, OUT_H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 6))
            + chunk(b"IEND", b""))


def main():
    if os.path.isdir("/output"):
        out_path = "/output/entry.png"
    else:
        out_path = os.path.join(".", "output", "entry.png")
    parent = os.path.dirname(out_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    payload = encode_png(draw_scene().downsample())
    with open(out_path, "wb") as handle:
        handle.write(payload)
    try:
        os.chmod(out_path, 0o644)
    except OSError:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
