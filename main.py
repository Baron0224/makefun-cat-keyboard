#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard — make.fun entry program.

The scene: an orange cat caught sitting on a keyboard, left paw still
planted on the glowing D key, tail pressed over the spacebar, the
monitor behind it full of gibberish that already carries a SENT stamp.
The cat denies everything with a new alibi: it side-glances hard at
the computer mouse on the desk, points one toe straight at it, and
the speech bubble shouts the accusation — THE MOUSE DID IT! A paw
print sits on the mouse and a trail of prints leads from the keyboard
to it, so the evidence and the accused share the frame.

Judging order this picture is built against:
  1. a cat caught on a keyboard, denying it, paw on keys, gibberish
     on screen;
  2. readable at a glance, thumbnail included;
  3. the denial lives in the face — side-glance, flat ear, sweat;
  4. close-up and clean, one subject, no clutter;
  5. one extra joke: the cat blames the mouse, and the mouse wears
     the paw print.

Round 2 scored 3700/6987 in a band crowded with identical
"NOT ME / paw on ENTER / SENT" gags, so this revision keeps the
proven close-up (big face, glowing D key, SENT stamp) and swaps the
mechanism: pointing paw, accused mouse, accusation bubble. Every
element is drawn by this program from span-fill primitives on a
canvas supersampled 2x, box-downsampled to 1024x1024 and encoded as
PNG with zlib/struct — standard library only, fully deterministic.
Before writing, the program validates its own PNG (signature,
1024x1024, at most 1 MiB) and falls back to a writable output
directory if the first choice refuses.
"""

import math
import os
import struct
import zlib

# ------------------------------------------------------------------
# Palette: warm room, teal screen, orange cat. Every colour the scene
# uses lives here so the picture can be re-graded in one place.
PALETTE = {
    "wall": (58, 34, 48),
    "wall_dark": (44, 25, 38),
    "desk": (107, 58, 20),
    "desk_dark": (82, 42, 14),
    "ink": (38, 20, 10),
    "monitor_frame": (18, 18, 24),
    "screen": (4, 46, 46),
    "screen_edge": (42, 196, 190),
    "mint": (126, 255, 196),
    "screen_yellow": (255, 233, 140),
    "screen_cyan": (120, 220, 255),
    "screen_pink": (255, 170, 205),
    "dot_red": (255, 96, 84),
    "dot_yellow": (255, 196, 66),
    "dot_green": (92, 224, 110),
    "keyboard": (35, 42, 61),
    "keyboard_edge": (16, 20, 32),
    "key": (232, 236, 245),
    "key_shadow": (150, 158, 178),
    "key_text": (30, 34, 48),
    "glow": (255, 209, 46),
    "glow_soft": (255, 236, 150),
    "fur": (247, 147, 30),
    "fur_dark": (205, 105, 12),
    "fur_light": (255, 176, 72),
    "cream": (255, 227, 178),
    "pink": (255, 150, 165),
    "pink_soft": (255, 170, 180),
    "eye_green": (18, 168, 92),
    "eye_green_dark": (10, 110, 58),
    "white": (255, 255, 255),
    "black": (16, 14, 14),
    "sweat": (64, 170, 255),
    "sweat_dark": (30, 110, 210),
    "bubble": (255, 255, 255),
    "mouse_body": (238, 240, 246),
    "mouse_edge": (150, 158, 178),
    "mouse_wheel": (42, 196, 190),
    "print_gray": (110, 116, 132),
    "print_desk": (52, 30, 12),
}

INK = PALETTE["ink"]

# The picture is composed in a 1024x1024 space and rasterised at
# twice that size, then box-downsampled, so edges stay smooth.
OUT = 1024
SCALE = 2
W = OUT * SCALE
H = OUT * SCALE


def _px(x):
    """Scale one 1024-space coordinate to raster pixels."""
    return int(round(x * SCALE))


class Canvas:
    """A span-fill rasteriser over an RGB byte buffer."""

    def __init__(self, width, height, colour):
        self.width = width
        self.height = height
        self.buf = bytearray(colour * (width * height))

    def span(self, y, x0, x1, colour):
        """Fill one horizontal run, clipped to the canvas."""
        if y < 0 or y >= self.height:
            return
        if x0 > x1:
            x0, x1 = x1, x0
        x0 = max(0, x0)
        x1 = min(self.width - 1, x1)
        if x0 > x1:
            return
        row = y * self.width * 3
        run = bytes(colour) * (x1 - x0 + 1)
        self.buf[row + x0 * 3: row + (x1 + 1) * 3] = run

    def rect(self, x0, y0, x1, y1, colour):
        """Fill an axis-aligned rectangle (1024-space coords)."""
        for y in range(_px(y0), _px(y1) + 1):
            self.span(y, _px(x0), _px(x1), colour)

    def rounded_rect(self, x0, y0, x1, y1, radius, colour):
        """Fill a rectangle with rounded corners."""
        r = _px(radius)
        for y in range(_px(y0), _px(y1) + 1):
            dy = 0
            if y < _px(y0) + r:
                dy = _px(y0) + r - y
            elif y > _px(y1) - r:
                dy = y - (_px(y1) - r)
            inset = 0
            if dy:
                inset = r - int(math.sqrt(max(0, r * r - dy * dy)))
            self.span(y, _px(x0) + inset, _px(x1) - inset, colour)

    def ellipse(self, cx, cy, rx, ry, colour):
        """Fill an ellipse centred at (cx, cy)."""
        cxp, cyp, rxp, ryp = _px(cx), _px(cy), _px(rx), _px(ry)
        for y in range(cyp - ryp, cyp + ryp + 1):
            t = (y - cyp) / ryp if ryp else 0.0
            if abs(t) > 1.0:
                continue
            dx = int(rxp * math.sqrt(1.0 - t * t))
            self.span(y, cxp - dx, cxp + dx, colour)

    def ellipse_ring(self, cx, cy, rx, ry, width, colour):
        """Stroke an ellipse outline of the given width."""
        cxp, cyp, rxp, ryp = _px(cx), _px(cy), _px(rx), _px(ry)
        wp = _px(width)
        for y in range(cyp - ryp - wp, cyp + ryp + wp + 1):
            t = (y - cyp) / ryp if ryp else 0.0
            if abs(t) > 1.0:
                continue
            dx = int(rxp * math.sqrt(1.0 - t * t))
            self.span(y, cxp - dx - wp, cxp - dx + wp, colour)
            self.span(y, cxp + dx - wp, cxp + dx + wp, colour)

    def polygon(self, points, colour):
        """Fill a polygon given as 1024-space (x, y) points."""
        pts = [(_px(x), _px(y)) for x, y in points]
        ys = [p[1] for p in pts]
        for y in range(min(ys), max(ys) + 1):
            hits = []
            for i in range(len(pts)):
                x_a, y_a = pts[i]
                x_b, y_b = pts[(i + 1) % len(pts)]
                if y_a == y_b:
                    continue
                if min(y_a, y_b) <= y < max(y_a, y_b):
                    t = (y - y_a) / (y_b - y_a)
                    hits.append(int(x_a + t * (x_b - x_a)))
            hits.sort()
            for i in range(0, len(hits) - 1, 2):
                self.span(y, hits[i], hits[i + 1], colour)

    def thick_line(self, x0, y0, x1, y1, width, colour):
        """Draw a round-capped line segment."""
        steps = max(abs(_px(x1) - _px(x0)), abs(_px(y1) - _px(y0)), 1)
        r = max(1, _px(width) // 2)
        for i in range(steps + 1):
            t = i / steps
            cx = int(_px(x0) + t * (_px(x1) - _px(x0)))
            cy = int(_px(y0) + t * (_px(y1) - _px(y0)))
            for y in range(cy - r, cy + r + 1):
                dy = y - cy
                dx = int(math.sqrt(max(0, r * r - dy * dy)))
                self.span(y, cx - dx, cx + dx, colour)

    def arc(self, cx, cy, rx, ry, start_deg, end_deg, width, colour):
        """Stroke an elliptical arc between two angles."""
        steps = 90
        prev = None
        for i in range(steps + 1):
            ang = math.radians(start_deg + (end_deg - start_deg) * i / steps)
            x = cx + rx * math.cos(ang)
            y = cy + ry * math.sin(ang)
            if prev is not None:
                self.thick_line(prev[0], prev[1], x, y, width, colour)
            prev = (x, y)

    def downsample(self):
        """Box-downsample the 2x buffer to the 1024 output."""
        out = bytearray(OUT * OUT * 3)
        for y in range(OUT):
            for x in range(OUT):
                r = g = b = 0
                for dy in (0, 1):
                    base = ((2 * y + dy) * W + 2 * x) * 3
                    r += self.buf[base] + self.buf[base + 3]
                    g += self.buf[base + 1] + self.buf[base + 4]
                    b += self.buf[base + 2] + self.buf[base + 5]
                o = (y * OUT + x) * 3
                out[o] = r // 4
                out[o + 1] = g // 4
                out[o + 2] = b // 4
        return bytes(out)


# ------------------------------------------------------------------
# A hand-encoded 5x7 pixel font: each glyph is seven rows of five
# bits, written as strings so the letterforms stay readable here.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11100", "10010", "10001", "10001", "10001", "10010", "11100"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "01010", "00100", "00100", "00100", "01010", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    ";": ("00000", "00100", "00100", "00000", "00100", "00100", "01000"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}


def text_width(text, cell):
    """Pixel width of a string at the given glyph cell size."""
    return len(text) * 6 * cell - cell


def draw_text(canvas, text, x, y, cell, colour):
    """Draw text with its top-left corner at (x, y)."""
    cx = x
    for ch in text.upper():
        glyph = FONT.get(ch, FONT[" "])
        for row_i, row in enumerate(glyph):
            for col_i, bit in enumerate(row):
                if bit == "1":
                    canvas.rect(cx + col_i * cell, y + row_i * cell,
                                cx + (col_i + 1) * cell - 1,
                                y + (row_i + 1) * cell - 1, colour)
        cx += 6 * cell


def draw_text_centred(canvas, text, cx, y, cell, colour):
    """Draw text centred horizontally on cx."""
    draw_text(canvas, text, cx - text_width(text, cell) / 2, y, cell, colour)


def paw_print(canvas, cx, cy, size, colour):
    """A small paw print: one pad and four toes."""
    canvas.ellipse(cx, cy + size * 0.35, size * 0.62, size * 0.48, colour)
    for dx, dy in ((-0.72, -0.28), (-0.26, -0.52), (0.26, -0.52), (0.72, -0.28)):
        canvas.ellipse(cx + dx * size, cy + dy * size,
                       size * 0.24, size * 0.3, colour)


def outlined_ellipse(canvas, cx, cy, rx, ry, fill, outline=INK, width=4):
    """An ellipse with a dark outline drawn underneath."""
    canvas.ellipse(cx, cy, rx + width, ry + width, outline)
    canvas.ellipse(cx, cy, rx, ry, fill)


def build_scene():
    """Compose the whole picture and return the canvas."""
    p = PALETTE
    c = Canvas(W, H, p["wall"])

    # Room: dark wall above, wooden desk below.
    c.rect(0, 560, 1024, 1024, p["desk"])
    c.rect(0, 560, 1024, 576, p["desk_dark"])
    c.rect(0, 0, 1024, 18, p["wall_dark"])

    # Monitor: frame, glowing screen, window dots.
    c.rounded_rect(36, 36, 988, 452, 26, p["monitor_frame"])
    c.rounded_rect(56, 56, 968, 432, 18, p["screen"])
    c.rect(56, 56, 968, 62, p["screen_edge"])
    c.rect(56, 424, 968, 430, p["screen_edge"])
    for i, name in enumerate(("dot_red", "dot_yellow", "dot_green")):
        c.ellipse(104 + i * 46, 100, 14, 14, p[name])

    # Gibberish the cat typed, three loud lines and a paw print.
    draw_text(c, "ASDFASDF", 92, 138, 9, p["mint"])
    draw_text(c, "QWERTYUI", 92, 212, 9, p["screen_yellow"])
    draw_text(c, "ZXCV", 92, 286, 9, p["screen_cyan"])
    paw_print(c, 140, 372, 26, p["mint"])
    draw_text(c, "HJKL", 806, 356, 8, p["screen_pink"])

    # The SENT stamp: the gibberish already went out.
    c.rounded_rect(792, 268, 950, 330, 12, p["screen"])
    c.rounded_rect(792, 268, 950, 330, 12, p["glow"])
    c.rounded_rect(798, 274, 944, 324, 9, p["screen"])
    draw_text(c, "SENT", 808, 286, 5, p["glow"])
    c.thick_line(902, 302, 912, 312, 5, p["glow"])
    c.thick_line(912, 312, 928, 290, 5, p["glow"])

    # Keyboard: dark board, three letter rows, glowing D, spacebar.
    c.rounded_rect(22, 608, 786, 984, 24, p["keyboard_edge"])
    c.rounded_rect(30, 616, 778, 976, 20, p["keyboard"])
    rows = (("Q", "W", "E", "R", "T", "Y", "U", "I", "O", "P"),
            ("A", "S", "D", "F", "G", "H", "J", "K", "L", ";"),
            ("Z", "X", "C", "V", "B", "N", "M", ",", ".", "/"))
    key_w, key_h, gap = 66, 84, 8
    for r_i, row in enumerate(rows):
        y0 = 640 + r_i * (key_h + gap)
        for k_i, letter in enumerate(row):
            x0 = 48 + k_i * (key_w + gap)
            if letter == "D":
                c.rounded_rect(x0, y0 + 6, x0 + key_w, y0 + key_h + 6, 10,
                               p["glow"])
                c.rounded_rect(x0, y0, x0 + key_w, y0 + key_h, 10,
                               p["glow_soft"])
                # The D letter itself is drawn later, above the paw
                # that presses this key, so it stays readable.
            elif letter in (",", ".", "/"):
                c.rounded_rect(x0, y0 + 6, x0 + key_w, y0 + key_h + 6, 10,
                               p["key_shadow"])
                c.rounded_rect(x0, y0, x0 + key_w, y0 + key_h, 10, p["key"])
            else:
                c.rounded_rect(x0, y0 + 6, x0 + key_w, y0 + key_h + 6, 10,
                               p["key_shadow"])
                c.rounded_rect(x0, y0, x0 + key_w, y0 + key_h, 10, p["key"])
                draw_text_centred(c, letter, x0 + key_w / 2, y0 + 22, 6,
                                  p["key_text"])
    c.rounded_rect(48, 916, 210, 968, 10, p["key_shadow"])
    c.rounded_rect(48, 910, 210, 962, 10, p["key"])
    c.rounded_rect(560, 916, 760, 968, 10, p["key_shadow"])
    c.rounded_rect(560, 910, 760, 962, 10, p["key"])

    # The accused mouse, big on the desk at lower right, cable
    # escaping off-frame, a paw print on its back.
    c.thick_line(950, 742, 1024, 672, 9, p["black"])
    c.thick_line(950, 742, 1010, 700, 9, p["black"])
    outlined_ellipse(c, 906, 838, 92, 108, p["mouse_body"],
                     outline=p["mouse_edge"], width=3)
    c.ellipse_ring(906, 838, 92, 108, 3, INK)
    c.thick_line(824, 838, 988, 838, 4, p["mouse_edge"])
    c.rounded_rect(894, 756, 918, 806, 10, p["mouse_wheel"])
    c.ellipse_ring(906, 838, 92, 108, 2, INK)
    paw_print(c, 906, 896, 30, p["print_gray"])
    paw_print(c, 796, 934, 16, p["print_desk"])
    paw_print(c, 760, 962, 13, p["print_desk"])

    # Cat body: round orange loaf over the keyboard, cream belly.
    outlined_ellipse(c, 404, 800, 296, 188, p["fur"], width=5)
    c.ellipse(404, 824, 190, 132, p["cream"])
    for x, y, ln in ((250, 742, 34), (560, 736, 34), (586, 812, 30)):
        c.thick_line(x, y, x + ln, y, 7, p["fur_dark"])

    # Tail pressed along the spacebar.
    c.thick_line(300, 952, 620, 952, 34, p["fur"])
    c.thick_line(620, 952, 700, 880, 34, p["fur"])
    c.thick_line(300, 952, 620, 952, 38, INK)
    c.thick_line(300, 952, 620, 952, 30, p["fur"])
    c.thick_line(620, 952, 700, 880, 30, p["fur"])
    for x in (380, 470, 560):
        c.thick_line(x, 938, x + 10, 962, 6, p["fur_dark"])

    # Ears: left up, right flattened sideways in guilt.
    c.polygon([(196, 330), (238, 196), (330, 286)], INK)
    c.polygon([(206, 322), (240, 216), (316, 284)], p["fur"])
    c.polygon([(226, 306), (244, 244), (292, 282)], p["pink_soft"])
    c.polygon([(560, 292), (716, 322), (600, 380)], INK)
    c.polygon([(568, 300), (692, 326), (598, 368)], p["fur"])
    c.polygon([(584, 310), (660, 330), (600, 352)], p["pink_soft"])

    # Head: one big close-up face.
    outlined_ellipse(c, 404, 478, 286, 232, p["fur"], width=5)
    for x in (356, 404, 452):
        c.thick_line(x, 292, x, 330, 8, p["fur_dark"])
    c.thick_line(196, 548, 252, 540, 7, p["fur_dark"])
    c.thick_line(556, 540, 612, 548, 7, p["fur_dark"])

    # Brows hitched up in overacted innocence.
    c.arc(316, 420, 62, 30, 200, 340, 9, INK)
    c.arc(492, 420, 62, 30, 200, 340, 9, INK)

    # Eyes: big whites, irises shoved toward the mouse.
    for cx in (316, 492):
        outlined_ellipse(c, cx, 494, 74, 88, p["white"], width=4)
        c.ellipse(cx + 26, 512, 40, 48, p["eye_green"])
        c.ellipse(cx + 30, 516, 24, 30, p["eye_green_dark"])
        c.ellipse(cx + 34, 520, 15, 20, p["black"])
        c.ellipse(cx + 22, 498, 9, 11, p["white"])
        c.ellipse(cx + 44, 536, 5, 6, p["white"])

    # Muzzle, nose, small caught "o" mouth, whiskers.
    c.ellipse(404, 588, 128, 74, p["cream"])
    c.polygon([(384, 562), (424, 562), (404, 586)], p["pink"])
    c.ellipse_ring(404, 574, 20, 12, 2, INK)
    outlined_ellipse(c, 404, 624, 22, 26, (122, 44, 52), width=3)
    c.ellipse(404, 636, 12, 9, p["pink"])
    for y0, y1 in ((576, 566), (596, 600)):
        c.thick_line(268, y0, 382, y1, 4, p["white"])
        c.thick_line(540, y0, 426, y1, 4, p["white"])

    # One sweat drop flying off the guilty side.
    c.polygon([(150, 452), (176, 510), (124, 510)], p["sweat_dark"])
    c.ellipse(150, 514, 26, 30, p["sweat"])
    c.ellipse(141, 504, 7, 10, p["white"])

    # Left paw planted on the glowing D key: the key is redrawn
    # over the body's edge so it stays visible, the paw presses
    # its lower half while the D letter stays readable above the
    # paw; spark ticks sell the press.
    c.rounded_rect(196, 738, 262, 822, 10, p["glow"])
    c.rounded_rect(196, 732, 262, 816, 10, p["glow_soft"])
    c.thick_line(322, 776, 240, 812, 38, p["fur"])
    outlined_ellipse(c, 222, 812, 54, 30, p["fur"], width=4)
    for dx in (-22, 0, 22):
        c.thick_line(222 + dx, 798, 222 + dx, 824, 5, INK)
    draw_text_centred(c, "D", 229, 744, 5, p["key_text"])
    for x, y, dx, dy in ((152, 772, -16, -14), (292, 768, 16, -14),
                          (146, 848, -18, 12), (298, 852, 18, 12)):
        c.thick_line(x, y, x + dx, y + dy, 6, p["glow"])

    # Right arm stretched out, one toe pointing at the mouse.
    c.thick_line(620, 768, 800, 836, 42, p["fur"])
    c.thick_line(620, 768, 800, 836, 46, INK)
    c.thick_line(620, 768, 800, 836, 38, p["fur"])
    outlined_ellipse(c, 806, 842, 34, 30, p["fur"], width=4)
    c.thick_line(826, 850, 872, 862, 16, p["fur"])
    c.thick_line(826, 850, 872, 862, 18, INK)
    c.thick_line(826, 850, 870, 861, 13, p["fur"])
    for x, y, dx, dy in ((812, 742, 14, -16), (852, 764, 18, -10)):
        c.thick_line(x, y, x + dx, y + dy, 6, p["glow"])

    # Speech bubble: the accusation, huge enough for a thumbnail.
    c.polygon([(586, 252), (540, 330), (664, 258)], p["bubble"])
    c.polygon([(586, 252), (540, 330), (664, 258)], INK)
    c.polygon([(592, 250), (552, 318), (652, 256)], p["bubble"])
    c.rounded_rect(452, 20, 1006, 256, 26, INK)
    c.rounded_rect(458, 26, 1000, 250, 22, p["bubble"])
    draw_text_centred(c, "THE MOUSE", 729, 56, 9, p["black"])
    draw_text_centred(c, "DID IT!", 729, 150, 12, p["black"])

    return c


def encode_png(rgb):
    """Encode raw RGB bytes as a 1024x1024 PNG."""
    def chunk(kind, data):
        body = kind + data
        return (struct.pack(">I", len(data)) + body
                + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    raw = bytearray()
    stride = OUT * 3
    for y in range(OUT):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", OUT, OUT, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def validate_png(data):
    """Check signature, dimensions and the 1 MiB gate."""
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("not a PNG")
    width, height = struct.unpack(">II", data[16:24])
    if (width, height) != (OUT, OUT):
        raise ValueError("wrong size: %sx%s" % (width, height))
    if len(data) > 1048576:
        raise ValueError("over 1 MiB: %d bytes" % len(data))


def output_path():
    """First writable home for the picture, grader path first."""
    candidates = []
    env_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if env_dir:
        candidates.append(os.path.join(env_dir, "entry.png"))
    candidates.append("/output/entry.png")
    candidates.append(os.path.join(os.getcwd(), "entry.png"))
    for path in candidates:
        folder = os.path.dirname(path)
        try:
            os.makedirs(folder, exist_ok=True)
            probe = os.path.join(folder, ".write-probe")
            with open(probe, "wb") as fh:
                fh.write(b"ok")
            os.remove(probe)
            return path
        except OSError:
            continue
    return candidates[-1]


def main():
    canvas = build_scene()
    data = encode_png(canvas.downsample())
    validate_png(data)
    path = output_path()
    with open(path, "wb") as fh:
        fh.write(data)
    try:
        os.chmod(path, 0o644)
    except OSError:
        pass
    print("wrote %s (%d bytes)" % (path, len(data)))


if __name__ == "__main__":
    main()
