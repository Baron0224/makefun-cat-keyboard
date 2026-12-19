#!/usr/bin/env python3
"""THE MOUSE DID IT! -- a cat caught on a keyboard blames the mouse.

Standard-library-only, deterministic renderer. Draws a 1024x1024 scene
with its own span-fill rasterizer at 2x supersampling, encodes the PNG
with zlib/struct, validates the bytes (signature, size, dimensions),
then writes entry.png. No third-party imports.
"""

import binascii
import math
import os
import struct
import zlib

SIZE = 1024
SS = 2
LIMIT = 1024 * 1024

INK = (26, 18, 16)
WALL = (57, 32, 47)
DESK = (124, 74, 30)
DESK_EDGE = (150, 96, 44)
FRAME = (16, 19, 26)
SCREEN = (10, 59, 56)
SCREEN_LINE = (46, 196, 182)
MINT = (124, 242, 192)
PALE = (247, 224, 139)
SKY = (143, 211, 247)
PINK_TXT = (247, 168, 200)
WHITE = (255, 255, 255)
ORANGE = (247, 154, 29)
ORANGE_D = (217, 126, 15)
CREAM = (255, 231, 196)
PINK = (247, 143, 176)
GREEN = (31, 168, 85)
DROP = (49, 168, 232)
DROP_D = (20, 110, 170)
KB = (36, 44, 63)
KEY = (232, 236, 245)
KEY_SH = (178, 187, 205)
KEY_TXT = (43, 52, 70)
YELLOW = (255, 216, 61)
YELLOW_SOFT = (255, 224, 94)
MOUSE_F = (233, 237, 245)
MOUSE_LINE = (90, 100, 120)
WHEEL = (46, 196, 182)
RED = (242, 109, 109)
PRINT_D = (40, 24, 12)
MOUTH = (91, 35, 48)

FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "J": ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"],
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
    "!": ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
    ";": [".....", "..#..", "..#..", ".....", "..#..", "..#..", ".#..."],
    ",": [".....", ".....", ".....", ".....", "..#..", "..#..", ".#..."],
    ".": [".....", ".....", ".....", ".....", ".....", ".....", "..#.."],
    "/": ["....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."],
    " ": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
}


class Canvas:
    """Supersampled span-fill rasterizer (coordinates in 1024 space)."""

    def __init__(self):
        self.w = SIZE * SS
        self.h = SIZE * SS
        self.rows = [bytearray(self.w * 3) for _ in range(self.h)]

    def span(self, y, x0, x1, c):
        if y < 0 or y >= self.h:
            return
        if x0 < 0:
            x0 = 0
        if x1 >= self.w:
            x1 = self.w - 1
        if x1 < x0:
            return
        row = self.rows[y]
        row[x0 * 3:(x1 + 1) * 3] = bytes(c) * (x1 - x0 + 1)

    @staticmethod
    def s(v):
        return int(round(v * SS))

    def rect(self, x0, y0, x1, y1, c):
        X0, X1 = self.s(x0), self.s(x1)
        for y in range(self.s(y0), self.s(y1) + 1):
            self.span(y, X0, X1, c)

    def rrect(self, x0, y0, x1, y1, r, c):
        X0, Y0, X1, Y1, R = self.s(x0), self.s(y0), self.s(x1), self.s(y1), self.s(r)
        for y in range(Y0, Y1 + 1):
            dy = min(y - Y0, Y1 - y)
            if dy < R:
                inset = R - int(math.sqrt(max(0, R * R - (R - dy) ** 2)))
            else:
                inset = 0
            self.span(y, X0 + inset, X1 - inset, c)

    def rrect_o(self, x0, y0, x1, y1, r, fill, ow=5):
        self.rrect(x0, y0, x1, y1, r, INK)
        self.rrect(x0 + ow, y0 + ow, x1 - ow, y1 - ow, max(1, r - ow), fill)

    def ellipse(self, cx, cy, rx, ry, c):
        CX, CY, RX, RY = self.s(cx), self.s(cy), self.s(rx), self.s(ry)
        for y in range(CY - RY, CY + RY + 1):
            t = (y - CY) / RY
            if t < -1.0 or t > 1.0:
                continue
            dx = int(RX * math.sqrt(1.0 - t * t))
            self.span(y, CX - dx, CX + dx, c)

    def ellipse_o(self, cx, cy, rx, ry, fill, ow=5):
        self.ellipse(cx, cy, rx + ow, ry + ow, INK)
        self.ellipse(cx, cy, rx, ry, fill)

    def circle(self, cx, cy, r, c):
        self.ellipse(cx, cy, r, r, c)

    def poly(self, pts, c):
        P = [(self.s(x), self.s(y)) for x, y in pts]
        ys = [p[1] for p in P]
        for y in range(min(ys), max(ys) + 1):
            yc = y + 0.5
            nodes = []
            n = len(P)
            for i in range(n):
                x0, y0 = P[i]
                x1, y1 = P[(i + 1) % n]
                if (y0 <= yc < y1) or (y1 <= yc < y0):
                    nodes.append(x0 + (yc - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(y, int(round(nodes[i])), int(round(nodes[i + 1])), c)

    def line(self, p0, p1, w, c):
        x0, y0 = p0
        x1, y1 = p1
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(dist / 2.0))
        r = w / 2.0
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, c)

    def pline(self, pts, w, c, close=False):
        seq = list(pts) + ([pts[0]] if close else [])
        for i in range(len(seq) - 1):
            self.line(seq[i], seq[i + 1], w, c)

    def poly_o(self, pts, fill, ow=6):
        self.poly(pts, fill)
        self.pline(pts, ow, INK, close=True)

    def text_w(self, text, scale):
        return len(text) * 6 * scale - scale

    def text(self, x, y, text, scale, c):
        cx = x
        for ch in text:
            glyph = FONT.get(ch, FONT[" "])
            for gy, row in enumerate(glyph):
                for gx, px in enumerate(row):
                    if px == "#":
                        self.rect(cx + gx * scale, y + gy * scale,
                                  cx + (gx + 1) * scale - 1,
                                  y + (gy + 1) * scale - 1, c)
            cx += 6 * scale

    def text_c(self, cx, y, text, scale, c):
        self.text(cx - self.text_w(text, scale) / 2.0, y, text, scale, c)

    def paw_print(self, cx, cy, k, c):
        self.ellipse(cx, cy, 15 * k, 11 * k, c)
        for dx, dy in ((-14, -12), (0, -16), (14, -12)):
            self.circle(cx + dx * k, cy + dy * k, 5.5 * k, c)

    def downsample(self):
        out = bytearray(SIZE * SIZE * 3)
        rows = self.rows
        for y in range(SIZE):
            r0 = rows[2 * y]
            r1 = rows[2 * y + 1]
            base = y * SIZE * 3
            for x in range(SIZE):
                i = x * 6
                o = base + x * 3
                out[o] = (r0[i] + r0[i + 3] + r1[i] + r1[i + 3]) // 4
                out[o + 1] = (r0[i + 1] + r0[i + 4] + r1[i + 1] + r1[i + 4]) // 4
                out[o + 2] = (r0[i + 2] + r0[i + 5] + r1[i + 2] + r1[i + 5]) // 4
        return out


def draw_keyboard(cv):
    cv.rrect_o(16, 598, 784, 992, 22, KB, 5)
    rows = ["QWERTYUIOP", "ASDFGHJKL;", "ZXCVBNM,./"]
    ys = [622, 702, 782]
    for ri, letters in enumerate(rows):
        ky = ys[ri]
        for ki, ch in enumerate(letters):
            kx = 40 + ki * 70
            cv.rrect(kx, ky + 5, kx + 62, ky + 75, 9, KEY_SH)
            cv.rrect(kx, ky, kx + 62, ky + 70, 9, KEY)
            cv.text(kx + 21, ky + 21, ch, 4, KEY_TXT)
    # bottom row: blanks + spacebar
    cv.rrect(40, 867, 180, 947, 9, KEY_SH)
    cv.rrect(40, 862, 180, 942, 9, KEY)
    cv.rrect(192, 867, 560, 947, 9, KEY_SH)
    cv.rrect(192, 862, 560, 942, 9, KEY)
    cv.rrect(572, 867, 732, 947, 9, KEY_SH)
    cv.rrect(572, 862, 732, 942, 9, KEY)


def draw_monitor(cv):
    cv.rrect_o(28, 32, 996, 464, 24, FRAME, 4)
    cv.rrect(50, 54, 974, 442, 14, SCREEN)
    cv.rect(66, 70, 958, 74, SCREEN_LINE)
    cv.circle(105, 100, 14, RED)
    cv.circle(150, 100, 14, YELLOW)
    cv.circle(195, 100, 14, GREEN)
    cv.text(75, 128, "ASDFASDF", 7, MINT)
    cv.text(75, 193, "QWERTYUI", 7, PALE)
    cv.text(75, 258, "ZXCVBNM", 7, SKY)
    cv.paw_print(118, 352, 1.0, MINT)
    cv.rect(66, 420, 958, 424, SCREEN_LINE)
    # SENT stamp
    cv.rrect(798, 298, 964, 358, 12, YELLOW)
    cv.rrect(803, 303, 959, 353, 9, SCREEN)
    cv.text(816, 315, "SENT", 5, YELLOW)
    cv.pline([(942, 330), (948, 337), (958, 322)], 4, YELLOW)
    cv.text(820, 374, "HJKL", 5, PINK_TXT)


def draw_cat_body(cv):
    # ears (behind head)
    cv.poly_o([(215, 350), (245, 198), (375, 285)], ORANGE)
    cv.poly([(248, 322), (262, 238), (335, 288)], PINK)
    # flattened right ear, pointing sideways
    cv.poly_o([(545, 295), (745, 318), (600, 390)], ORANGE)
    cv.poly([(580, 322), (690, 332), (600, 365)], PINK)
    # body + belly
    cv.ellipse_o(405, 795, 262, 182, ORANGE, 5)
    cv.ellipse(435, 822, 148, 118, CREAM)
    cv.line((188, 762), (228, 754), 8, ORANGE_D)
    cv.line((182, 802), (222, 797), 8, ORANGE_D)
    cv.line((588, 852), (628, 847), 8, ORANGE_D)


def draw_cat_head(cv):
    cv.ellipse_o(400, 468, 232, 202, ORANGE, 5)
    for sx in (358, 398, 438):
        cv.rrect(sx - 6, 296, sx + 7, 340, 6, ORANGE_D)
    # raised brows (overacted innocence: inner ends lifted highest)
    cv.pline([(258, 396), (286, 380), (316, 374), (346, 378), (366, 388)], 11, INK)
    cv.pline([(434, 388), (454, 378), (484, 374), (514, 380), (542, 396)], 11, INK)
    # eyes with hard side-glance toward lower-right (the mouse)
    for ex in (312, 488):
        cv.ellipse_o(ex, 488, 60, 80, WHITE, 5)
        cv.circle(ex + 24, 502, 33, GREEN)
        cv.circle(ex + 30, 508, 17, INK)
        cv.circle(ex + 18, 492, 7, WHITE)
        cv.circle(ex + 40, 518, 4, WHITE)
    # muzzle, nose, small "o" mouth
    cv.ellipse(400, 585, 118, 55, CREAM)
    cv.poly_o([(378, 552), (422, 552), (400, 576)], PINK, 4)
    cv.ellipse_o(400, 608, 15, 19, MOUTH, 3)
    cv.ellipse(400, 617, 8, 6, PINK)
    # whiskers
    cv.line((300, 568), (202, 554), 5, WHITE)
    cv.line((302, 590), (208, 594), 5, WHITE)
    cv.line((500, 568), (602, 554), 5, WHITE)
    cv.line((498, 590), (596, 594), 5, WHITE)
    # cheek stripes
    cv.line((218, 542), (258, 537), 7, ORANGE_D)
    cv.line((542, 537), (582, 542), 7, ORANGE_D)
    # one sweat drop, left cheek
    cv.poly([(146, 496), (178, 496), (162, 456)], DROP)
    cv.circle(162, 502, 20, DROP)
    cv.pline([(146, 496), (162, 456), (178, 496)], 4, DROP_D)
    cv.circle(154, 498, 5, WHITE)


def draw_bubble(cv):
    cv.poly([(578, 236), (538, 324), (694, 236)], INK)
    cv.poly([(588, 236), (552, 310), (682, 236)], WHITE)
    cv.rrect_o(462, 16, 1006, 254, 30, WHITE, 7)
    cv.text_c(734, 46, "THE MOUSE", 9, INK)
    cv.text_c(734, 128, "DID IT!", 12, INK)


def draw_d_key_and_paw(cv):
    # glowing D key, redrawn in front of the body edge
    cv.rrect_o(172, 694, 250, 786, 12, YELLOW, 4)
    for p0, p1 in (((160, 688), (144, 668)), ((262, 688), (278, 668)),
                   ((158, 792), (142, 808)), ((264, 792), (280, 808))):
        cv.line(p0, p1, 6, YELLOW)
    cv.text(196, 742, "D", 6, KEY_TXT)
    # arm reaching in, paw planted on top of the key (D stays readable)
    cv.line((295, 775), (212, 714), 48, INK)
    cv.line((295, 775), (212, 714), 38, ORANGE)
    cv.ellipse_o(199, 706, 53, 27, ORANGE, 4)
    for tx in (180, 199, 218):
        cv.line((tx, 691), (tx, 714), 5, INK)


def draw_spacebar_and_tail(cv):
    cv.rrect_o(198, 905, 562, 952, 12, YELLOW_SOFT, 4)
    tail = [(630, 820), (675, 875), (650, 925), (540, 952), (400, 960), (305, 952)]
    cv.pline(tail, 48, INK)
    cv.pline(tail, 38, ORANGE)
    for p0, p1 in (((600, 930), (615, 955)), ((480, 945), (490, 968)),
                   ((370, 942), (378, 965))):
        cv.line(p0, p1, 7, ORANGE_D)


def draw_mouse(cv):
    cv.pline([(905, 736), (945, 695), (988, 678), (1024, 652)], 9, INK)
    cv.ellipse_o(905, 838, 84, 104, MOUSE_F, 6)
    cv.line((905, 744), (905, 812), 5, MOUSE_LINE)
    cv.line((834, 814), (976, 814), 4, MOUSE_LINE)
    cv.rrect_o(892, 758, 918, 802, 9, WHEEL, 3)
    cv.paw_print(902, 880, 1.15, MOUSE_LINE)
    # attention ticks
    cv.line((798, 700), (780, 678), 7, YELLOW)
    cv.line((820, 724), (796, 712), 7, YELLOW)


def draw_pointing_paw(cv):
    cv.line((600, 730), (776, 806), 54, INK)
    cv.line((600, 730), (776, 806), 44, ORANGE)
    cv.line((660, 752), (672, 778), 8, ORANGE_D)
    cv.circle(782, 812, 34, INK)
    cv.circle(782, 812, 30, ORANGE)
    # one toe extended, pointing straight at the mouse
    cv.line((794, 820), (838, 836), 20, INK)
    cv.line((794, 820), (838, 836), 13, ORANGE)
    cv.line((770, 792), (778, 810), 4, INK)
    cv.line((790, 790), (794, 808), 4, INK)


def build_scene():
    cv = Canvas()
    cv.rect(0, 0, 1023, 1023, WALL)
    cv.rect(0, 575, 1023, 1023, DESK)
    cv.rect(0, 575, 1023, 583, DESK_EDGE)
    draw_monitor(cv)
    draw_keyboard(cv)
    draw_cat_body(cv)
    draw_cat_head(cv)
    draw_bubble(cv)
    draw_d_key_and_paw(cv)
    draw_spacebar_and_tail(cv)
    cv.paw_print(800, 905, 0.9, PRINT_D)
    cv.paw_print(848, 932, 0.9, PRINT_D)
    draw_mouse(cv)
    draw_pointing_paw(cv)
    return cv.downsample()


def encode_png(rgb):
    raw = b"".join(b"\x00" + bytes(rgb[y * SIZE * 3:(y + 1) * SIZE * 3])
                   for y in range(SIZE))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", binascii.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def validate(png):
    if png[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("bad PNG signature")
    w, h = struct.unpack(">II", png[16:24])
    if (w, h) != (SIZE, SIZE):
        raise ValueError("bad PNG dimensions: %sx%s" % (w, h))
    if len(png) > LIMIT:
        raise ValueError("PNG too large: %d bytes" % len(png))


def write_output(png):
    candidates = []
    env_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if env_dir:
        candidates.append(os.path.join(env_dir, "entry.png"))
    candidates.append("/output/entry.png")
    candidates.append(os.path.join(".", "entry.png"))
    last_err = None
    for path in candidates:
        try:
            parent = os.path.dirname(path)
            if parent and not os.path.isdir(parent):
                os.makedirs(parent, exist_ok=True)
            with open(path, "wb") as fh:
                fh.write(png)
            try:
                os.chmod(path, 0o644)
            except OSError:
                pass
            return path
        except OSError as err:
            last_err = err
    raise last_err


def main():
    png = encode_png(build_scene())
    validate(png)
    path = write_output(png)
    print("wrote %s (%d bytes)" % (path, len(png)))


if __name__ == "__main__":
    main()
