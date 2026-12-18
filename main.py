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
    "'": ["..#..", "..#..", ".....", ".....", ".....", ".....", "....."],
    "!": ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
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
    c.rrect(40, 22, 984, 424, 34, FRAME)
    c.rrect_o(66, 48, 958, 398, 22, SCREEN, SCREEN_EDGE, 4)
    for i, col in enumerate([(255, 92, 92), (255, 196, 86), (92, 220, 120)]):
        c.circle(108 + i * 46, 84, 13, col)

    # Big cat-typed gibberish: long home-row runs, readable at thumbnail.
    c.text(104, 128, "asdfasdf", 12, MINT)
    c.text(104, 232, "qwertyui", 12, PALE_YELLOW)
    c.text(104, 332, "zxcvbnm,", 10, SKY)
    c.rect(104, 384, 152, 398, MINT)
    # paw print stomped on the screen (the real author signature)
    for (px, py) in [(196, 366)]:
        c.ellipse(px, py, 20, 15, MINT)
        for (tx, ty) in [(-18, -16), (0, -21), (18, -16)]:
            c.ellipse(px + tx, py + ty, 7, 9, MINT)

    # caught-reaction exclamation, big, left of the cat
    c.rect(112, 448, 162, 546, OUTLINE)
    c.rect(120, 456, 154, 538, EXCLAIM)
    c.rect(112, 562, 162, 606, OUTLINE)
    c.rect(120, 570, 154, 598, EXCLAIM)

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

    # --- Body sitting ON the keyboard (bigger, closer) ---------------
    c.ellipse_o(512, 722, 302, 176, ORANGE, OUTLINE, 7)
    c.ellipse(512, 752, 162, 122, CREAM)
    for (x0, y0, x1, y1) in [
        (252, 628, 312, 646), (258, 706, 314, 722),
        (714, 634, 766, 652), (300, 566, 348, 580),
    ]:
        c.line(x0, y0, x1, y1, 11, ORANGE_DARK)

    # --- Planted paw pressing the glowing D key ----------------------
    for (x0, y0, x1, y1) in [
        (272, 706, 256, 682), (452, 706, 468, 682),
        (266, 828, 248, 854), (362, 840, 362, 866), (458, 828, 476, 854),
    ]:
        c.line(x0, y0, x1, y1, 8, SPARK)
    c.rrect(236, 744, 328, 808, 12, KEY_SHADOW)
    c.rrect_o(236, 736, 328, 800, 12, KEY_HOT, KEY_HOT_EDGE, 4)
    _dw = c.text_w("D", 6)
    c.text(282 - _dw / 2, 747, "D", 6, INK)
    # forearm reaching down so the paw visibly belongs to the cat
    c.line(452, 688, 378, 780, 76, OUTLINE)
    c.line(452, 688, 378, 780, 58, ORANGE)
    c.ellipse_o(366, 788, 88, 47, ORANGE, OUTLINE, 6)
    for tx in (326, 364, 402):
        c.line(tx, 762, tx, 808, 6, OUTLINE)

    # --- Raised shrug paw, high beside the head ("wasn't me") --------
    c.line(658, 662, 822, 502, 98, OUTLINE)
    c.line(658, 662, 822, 502, 78, ORANGE)
    c.arc(840, 462, 122, 122, -72, 72, 9, SPARK)
    c.arc(840, 462, 146, 146, -52, 52, 7, SPARK)
    c.ellipse_o(840, 462, 90, 90, ORANGE, OUTLINE, 7)
    c.ellipse_o(840, 476, 47, 37, PAD_PINK, OUTLINE, 4)
    for (px, py) in [(800, 412), (840, 400), (880, 412)]:
        c.ellipse_o(px, py, 14, 14, PAD_PINK, OUTLINE, 3)

    # --- Head (bigger, close-up comedy beat) ---------------------------
    c.polygon_o([(300, 368), (218, 262), (400, 296)], ORANGE, OUTLINE, 6)
    c.polygon_o([(724, 368), (806, 262), (624, 296)], ORANGE, OUTLINE, 6)
    c.polygon([(304, 346), (262, 286), (376, 308)], EAR_PINK)
    c.polygon([(720, 346), (762, 286), (648, 308)], EAR_PINK)
    c.ellipse_o(512, 488, 266, 219, ORANGE, OUTLINE, 7)
    for sx in (448, 506, 564):
        c.line(sx, 296, sx, 352, 13, ORANGE_DARK)
    c.line(278, 508, 340, 524, 10, ORANGE_DARK)
    c.line(746, 508, 684, 524, 10, ORANGE_DARK)

    # brows raised high: pure innocence
    c.arc(402, 402, 72, 48, 195, 345, 12, OUTLINE)
    c.arc(622, 402, 72, 48, 195, 345, 12, OUTLINE)

    # huge eyes glancing sideways, away from the crime scene
    for cx in (400, 624):
        c.ellipse_o(cx, 478, 77, 77, WHITE, OUTLINE, 6)
        c.ellipse_o(cx - 16, 464, 44, 48, EYE_GREEN, OUTLINE, 4)
        c.ellipse(cx - 18, 462, 22, 27, EYE_DARK)
        c.ellipse(cx - 32, 438, 12, 13, WHITE)
        c.ellipse(cx + 2, 474, 7, 7, WHITE)

    # muzzle, nose, nervous wavy denial mouth
    c.ellipse(512, 582, 124, 67, CREAM)
    c.polygon_o([(484, 540), (540, 540), (512, 572)], NOSE_PINK, OUTLINE, 4)
    c.polyline([(472, 612), (492, 600), (512, 612), (532, 600), (552, 612)],
               8, MOUTH)

    # whiskers
    for (x0, y0, x1, y1) in [
        (268, 522, 402, 544), (274, 568, 402, 566),
        (756, 522, 622, 544), (750, 568, 622, 566),
    ]:
        c.line(x0, y0, x1, y1, 5, WHITE)

    # sweat drops: caught!
    c.polygon_o([(740, 344), (712, 406), (768, 406)], SWEAT, SWEAT_EDGE, 4)
    c.ellipse_o(740, 420, 32, 26, SWEAT, SWEAT_EDGE, 4)
    c.ellipse(729, 414, 9, 11, SWEAT_HI)
    c.polygon_o([(266, 392), (246, 436), (286, 436)], SWEAT, SWEAT_EDGE, 4)
    c.ellipse_o(266, 446, 22, 18, SWEAT, SWEAT_EDGE, 4)
    c.ellipse(258, 442, 6, 7, SWEAT_HI)

    # --- Tail tip pressing the spacebar (the twist, on top) ----------
    c.ellipse_o(364, 940, 68, 28, ORANGE, OUTLINE, 6)
    for tx in (340, 376):
        c.line(tx, 926, tx, 954, 5, OUTLINE)
    for (x0, y0, x1, y1) in [(300, 902, 288, 884), (428, 902, 440, 884)]:
        c.line(x0, y0, x1, y1, 6, SPARK)

    # --- Speech bubble: the denial, readable at thumbnail size --------
    c.polygon_o([(652, 236), (736, 236), (618, 326)], WHITE, OUTLINE, 7)
    c.rrect_o(556, 20, 1006, 244, 38, WHITE, OUTLINE, 8)
    c.rect(652, 222, 736, 238, WHITE)
    _l1 = "WASN'T"
    _l2 = "ME!"
    c.text(781 - c.text_w(_l1, 11) / 2, 42, _l1, 11, INK)
    c.text(781 - c.text_w(_l2, 14) / 2, 128, _l2, 14, INK)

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
    env_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if env_dir:
        out_path = os.path.join(env_dir, "entry.png")
    elif os.path.isdir("/output"):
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
