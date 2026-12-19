#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard — make.fun entry program.

The scene: an orange cat caught sitting on a keyboard, one paw still
planted on the glowing D key, tail tip pressing the spacebar, the
monitor behind it full of gibberish that already carries a SENT stamp.
The cat denies everything: irises shoved into the corners of the eyes
in a hard side-glance, one ear flattened back, brows hitched up in
overacted innocence, sweat drops flying, the free paw raised pad-first
in the universal "stop, not me", and a speech bubble that says the
quiet part out loud: NOT ME!

Judging order this picture is built against:
  1. a cat caught on a keyboard, denying it, paw on keys, gibberish
     on screen;
  2. readable at a glance, thumbnail included;
  3. the denial lives in the face — side-glance, flat ear, sweat;
  4. close-up and clean, one subject, no clutter;
  5. one extra joke: the gibberish was already SENT.

Round 1 scored 4829/6082 with eyes staring straight at the viewer
(no denial in the face), a clipped yellow exclamation strip at the
left edge reading as noise, bubble text too small to survive a
thumbnail, and an empty right half of the screen. This revision
rebuilds the scene around the denial: the glance, the ear, the
sweat, the raised pad, big NOT ME! lettering, the D key kept fully
readable beside the planted paw, and the SENT stamp as the memory
point. Every element is drawn by this program from span-fill
primitives on a canvas supersampled 2x, box-downsampled to
1024x1024 and encoded as PNG with zlib/struct — standard library
only, fully deterministic.
"""

import math
import os
import struct
import zlib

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
}

OUTLINE = PALETTE["ink"]


class Canvas:
    """RGB raster drawn in output coordinates, stored supersampled.

    All primitives take logical (1024-space) coordinates and fill
    horizontal spans on the 2x buffer; downsample() box-averages
    back to output size, which is what gives the outlines their
    smooth anti-aliased edges without any image library.
    """

    SS = 2

    def __init__(self, width, height, background):
        self.width = width
        self.height = height
        self.sw = width * self.SS
        self.sh = height * self.SS
        self.pixels = bytearray(background * (self.sw * self.sh))

    def _span(self, y, x0, x1, color):
        """Fill one supersampled scanline span, clipped to the canvas."""
        if y < 0 or y >= self.sh:
            return
        if x1 < 0 or x0 >= self.sw:
            return
        x0 = max(0, x0)
        x1 = min(self.sw - 1, x1)
        if x1 < x0:
            return
        row = y * self.sw * 3
        start = row + x0 * 3
        end = row + (x1 + 1) * 3
        self.pixels[start:end] = bytes(color) * (x1 - x0 + 1)

    def _s(self, value):
        return int(round(value * self.SS))

    def rect(self, x, y, w, h, color):
        x0, x1 = self._s(x), self._s(x + w) - 1
        for yy in range(self._s(y), self._s(y + h)):
            self._span(yy, x0, x1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        if rx <= 0 or ry <= 0:
            return
        scx, scy = self._s(cx), self._s(cy)
        srx, sry = self._s(rx), self._s(ry)
        for yy in range(scy - sry, scy + sry + 1):
            t = (yy - scy) / sry
            if abs(t) > 1.0:
                continue
            half = int(srx * math.sqrt(1.0 - t * t))
            self._span(yy, scx - half, scx + half, color)

    def ellipse_outlined(self, cx, cy, rx, ry, color, outline=OUTLINE, width=4):
        self.ellipse(cx, cy, rx + width, ry + width, outline)
        self.ellipse(cx, cy, rx, ry, color)

    def rounded_rect(self, x, y, w, h, radius, color):
        r = min(radius, w / 2.0, h / 2.0)
        y0, y1 = self._s(y), self._s(y + h) - 1
        x0, x1 = self._s(x), self._s(x + w) - 1
        sr = self._s(r)
        for yy in range(y0, y1 + 1):
            if yy < y0 + sr:
                dy = (y0 + sr - yy) / sr if sr else 0.0
                inset = sr - int(sr * math.sqrt(max(0.0, 1.0 - dy * dy)))
            elif yy > y1 - sr:
                dy = (yy - (y1 - sr)) / sr if sr else 0.0
                inset = sr - int(sr * math.sqrt(max(0.0, 1.0 - dy * dy)))
            else:
                inset = 0
            self._span(yy, x0 + inset, x1 - inset, color)

    def rounded_rect_outlined(self, x, y, w, h, radius, color,
                                outline=OUTLINE, width=4):
        self.rounded_rect(x - width, y - width, w + 2 * width, h + 2 * width,
                          radius + width, outline)
        self.rounded_rect(x, y, w, h, radius, color)

    def polygon(self, points, color):
        pts = [(self._s(px), self._s(py)) for px, py in points]
        ys = [p[1] for p in pts]
        n = len(pts)
        for yy in range(min(ys), max(ys) + 1):
            nodes = []
            for i in range(n):
                x_a, y_a = pts[i]
                x_b, y_b = pts[(i + 1) % n]
                if y_a == y_b:
                    continue
                lo, hi = min(y_a, y_b), max(y_a, y_b)
                if lo <= yy < hi:
                    nodes.append(x_a + (yy - y_a) * (x_b - x_a) / (y_b - y_a))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(yy, int(math.floor(nodes[i])),
                           int(math.ceil(nodes[i + 1])), color)

    def polygon_outlined(self, points, color, outline=OUTLINE, width=4):
        # Fill, stamp the edges thick, then fill again so the interior
        # stays clean right up to the stamped outline.
        self.polygon(points, color)
        n = len(points)
        for i in range(n):
            self.thick_line(points[i], points[(i + 1) % n], width, outline)
        self.polygon(points, color)

    def thick_line(self, start, end, width, color):
        x0, y0 = start
        x1, y1 = end
        length = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(length * 2))
        r = width / 2.0
        for i in range(steps + 1):
            t = i / steps
            self.ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, r, color)

    def polyline(self, points, width, color):
        for i in range(len(points) - 1):
            self.thick_line(points[i], points[i + 1], width, color)

    def arc(self, cx, cy, rx, ry, start_deg, end_deg, width, color):
        steps = max(8, int(abs(end_deg - start_deg) * 1.5))
        pts = []
        for i in range(steps + 1):
            ang = math.radians(start_deg + (end_deg - start_deg) * i / steps)
            pts.append((cx + rx * math.cos(ang), cy + ry * math.sin(ang)))
        self.polyline(pts, width, color)

    def downsample(self):
        """Box-average each 2x2 supersampled block into one output pixel."""
        ss = self.SS
        out = bytearray(self.width * self.height * 3)
        src = self.pixels
        sw = self.sw
        for y in range(self.height):
            base_a = (y * ss) * sw * 3
            base_b = (y * ss + 1) * sw * 3
            dst = y * self.width * 3
            for x in range(self.width):
                i = x * ss * 3
                o = dst + x * 3
                for c in range(3):
                    total = (src[base_a + i + c] + src[base_a + i + 3 + c]
                             + src[base_b + i + c] + src[base_b + i + 3 + c])
                    out[o + c] = total // 4
        return bytes(out)


def encode_png(width, height, rgb):
    """Encode raw RGB rows as PNG bytes (filter 0 on every row)."""
    stride = width * 3
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        raw.extend(rgb[y * stride:(y + 1) * stride])

    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body
                + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


# 5x7 pixel font: seven 5-bit rows per glyph, bit 4 is the leftmost
# column. Only the glyphs the scene prints are defined.
GLYPHS = {
    "A": (14, 17, 17, 31, 17, 17, 17),
    "B": (30, 17, 17, 30, 17, 17, 30),
    "C": (14, 17, 16, 16, 16, 17, 14),
    "D": (30, 17, 17, 17, 17, 17, 30),
    "E": (31, 16, 16, 30, 16, 16, 31),
    "F": (31, 16, 16, 30, 16, 16, 16),
    "G": (14, 17, 16, 23, 17, 17, 15),
    "H": (17, 17, 17, 31, 17, 17, 17),
    "I": (14, 4, 4, 4, 4, 4, 14),
    "J": (7, 2, 2, 2, 2, 18, 12),
    "K": (17, 18, 20, 24, 20, 18, 17),
    "L": (16, 16, 16, 16, 16, 16, 31),
    "M": (17, 27, 21, 21, 17, 17, 17),
    "N": (17, 25, 21, 19, 17, 17, 17),
    "O": (14, 17, 17, 17, 17, 17, 14),
    "P": (30, 17, 17, 30, 16, 16, 16),
    "Q": (14, 17, 17, 17, 21, 18, 13),
    "R": (30, 17, 17, 30, 20, 18, 17),
    "S": (15, 16, 16, 14, 1, 1, 30),
    "T": (31, 4, 4, 4, 4, 4, 4),
    "U": (17, 17, 17, 17, 17, 17, 14),
    "V": (17, 17, 17, 17, 17, 10, 4),
    "W": (17, 17, 17, 21, 21, 27, 17),
    "X": (17, 10, 4, 4, 4, 10, 17),
    "Y": (17, 10, 4, 4, 4, 4, 4),
    "Z": (31, 1, 2, 4, 8, 16, 31),
    "a": (0, 0, 14, 1, 15, 17, 15),
    "b": (16, 16, 22, 25, 17, 17, 30),
    "c": (0, 0, 14, 16, 16, 17, 14),
    "d": (1, 1, 15, 17, 17, 17, 15),
    "e": (0, 0, 14, 17, 31, 16, 14),
    "f": (6, 8, 30, 8, 8, 8, 8),
    "g": (0, 0, 15, 17, 15, 1, 14),
    "h": (16, 16, 22, 25, 17, 17, 17),
    "i": (4, 0, 12, 4, 4, 4, 14),
    "j": (2, 0, 6, 2, 2, 18, 12),
    "k": (16, 16, 18, 20, 24, 20, 18),
    "l": (12, 4, 4, 4, 4, 4, 14),
    "m": (0, 0, 26, 21, 21, 21, 21),
    "n": (0, 0, 22, 25, 17, 17, 17),
    "o": (0, 0, 14, 17, 17, 17, 14),
    "p": (0, 0, 30, 17, 30, 16, 16),
    "q": (0, 0, 15, 17, 17, 15, 1),
    "r": (0, 0, 22, 25, 16, 16, 16),
    "s": (0, 0, 15, 16, 14, 1, 30),
    "t": (8, 8, 30, 8, 8, 9, 6),
    "u": (0, 0, 17, 17, 17, 19, 13),
    "v": (0, 0, 17, 17, 17, 10, 4),
    "w": (0, 0, 17, 17, 21, 27, 17),
    "x": (0, 0, 17, 10, 4, 10, 17),
    "y": (0, 0, 17, 17, 15, 1, 14),
    "z": (0, 0, 31, 2, 4, 8, 31),
    "'": (4, 4, 8, 0, 0, 0, 0),
    "!": (4, 4, 4, 4, 4, 0, 4),
    ";": (0, 4, 0, 0, 4, 4, 8),
    "✓": (0, 0, 1, 2, 20, 8, 0),
    ",": (0, 0, 0, 0, 4, 4, 8),
    ".": (0, 0, 0, 0, 0, 0, 4),
    " ": (0, 0, 0, 0, 0, 0, 0),
}


def text_width(text, pixel):
    if not text:
        return 0
    return len(text) * 6 * pixel - pixel


def draw_text(canvas, text, x, y, pixel, color):
    """Draw pixel-font text with (x, y) at the first glyph's top-left."""
    cursor = x
    for ch in text:
        rows = GLYPHS.get(ch, GLYPHS[" "])
        for row_idx, bits in enumerate(rows):
            for col in range(5):
                if bits & (1 << (4 - col)):
                    canvas.rect(cursor + col * pixel, y + row_idx * pixel,
                                pixel, pixel, color)
        cursor += 6 * pixel


def draw_text_centered(canvas, text, cx, y, pixel, color):
    draw_text(canvas, text, cx - text_width(text, pixel) / 2.0, y, pixel, color)


def draw_room(canvas):
    """Wall behind, desk below, one dark seam where they meet."""
    p = PALETTE
    canvas.rect(0, 0, 1024, 580, p["wall"])
    canvas.rect(0, 0, 1024, 70, p["wall_dark"])
    canvas.rect(0, 580, 1024, 444, p["desk"])
    canvas.rect(0, 580, 1024, 14, p["desk_dark"])
    canvas.rect(0, 990, 1024, 34, p["desk_dark"])


def draw_paw_print(canvas, cx, cy, scale, color):
    """A small paw print stamped on the screen, part of the evidence."""
    canvas.ellipse(cx, cy + 10 * scale, 16 * scale, 12 * scale, color)
    for dx, dy in ((-18, -6), (-7, -14), (7, -14), (18, -6)):
        canvas.ellipse(cx + dx * scale, cy + dy * scale,
                       6 * scale, 8 * scale, color)


def draw_monitor(canvas):
    """The monitor: window dots, keyboard-mash gibberish, SENT stamp."""
    p = PALETTE
    canvas.rounded_rect_outlined(40, 38, 944, 392, 26, p["monitor_frame"],
                                 outline=p["black"], width=4)
    canvas.rounded_rect(66, 62, 892, 344, 16, p["screen"])
    canvas.rounded_rect(66, 62, 892, 6, 3, p["screen_edge"])
    canvas.rounded_rect(66, 400, 892, 6, 3, p["screen_edge"])
    for cx, key in ((108, "dot_red"), (152, "dot_yellow"), (196, "dot_green")):
        canvas.ellipse(cx, 98, 14, 14, p[key])
    # The mash itself: three home-row runs in three terminal colours.
    draw_text(canvas, "asdfasd", 96, 132, 9, p["mint"])
    draw_text(canvas, "qwertyu", 96, 208, 9, p["screen_yellow"])
    draw_text(canvas, "zxcv", 96, 296, 6, p["screen_cyan"])
    draw_text(canvas, "jkl;", 812, 268, 6, p["pink_soft"])
    draw_paw_print(canvas, 150, 376, 1.0, p["mint"])
    # The extra joke, top right where the eye lands after the bubble:
    # the gibberish has already been sent.
    canvas.rounded_rect_outlined(800, 208, 150, 46, 10, p["screen"],
                                 outline=p["glow"], width=4)
    draw_text_centered(canvas, "SENT✓", 875, 214, 5, p["glow"])


KEY_ROWS = (
    ("QWERTYUIOP", 634),
    ("ASDFGHJKL;", 721),
    ("ZXCVBNM,.", 808),
)
KEY_X0 = 52
KEY_W = 80
KEY_H = 72
KEY_GAP = 9


def key_position(row_idx, col_idx):
    y = KEY_ROWS[row_idx][1]
    return KEY_X0 + col_idx * (KEY_W + KEY_GAP), y


def draw_key(canvas, x, y, w, h, label, glowing=False):
    p = PALETTE
    if glowing:
        canvas.rounded_rect(x - 7, y - 7, w + 14, h + 14, 14, p["glow_soft"])
    canvas.rounded_rect(x, y + 5, w, h, 11, p["key_shadow"])
    canvas.rounded_rect(x, y, w, h, 11, p["glow"] if glowing else p["key"])
    if label:
        draw_text_centered(canvas, label, x + w / 2.0, y + h / 2.0 - 14, 4,
                           p["key_text"])


def draw_keyboard(canvas):
    """Keyboard slab; the D key and spacebar glow where paws press."""
    p = PALETTE
    canvas.rounded_rect_outlined(26, 606, 972, 372, 26, p["keyboard"],
                                 outline=p["keyboard_edge"], width=5)
    for row_idx, (labels, y) in enumerate(KEY_ROWS):
        for col_idx, label in enumerate(labels):
            x, _ = key_position(row_idx, col_idx)
            draw_key(canvas, x, y, KEY_W, KEY_H, label,
                     glowing=(label == "D"))
    draw_key(canvas, 52, 895, 150, 62, "")
    canvas.rounded_rect(243, 888, 514, 76, 14, p["glow_soft"])
    canvas.rounded_rect(250, 895, 500, 62, 11, p["glow"])
    canvas.rounded_rect(250, 895, 500, 10, 5, p["glow_soft"])
    draw_key(canvas, 822, 895, 150, 62, "")


def _bezier(p0, p1, p2, steps=24):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        u = 1.0 - t
        pts.append((u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
                    u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]))
    return pts


def draw_tail(canvas):
    """Tail curls down the right side and ends pressing the spacebar."""
    p = PALETTE
    path = (_bezier((772, 726), (862, 800), (836, 888))
            + _bezier((836, 888), (800, 946), (640, 950))[1:]
            + _bezier((640, 950), (520, 952), (448, 942))[1:])
    canvas.polyline(path, 54, p["ink"])
    canvas.polyline(path, 44, p["fur"])
    for x, y in ((832, 846), (788, 912), (684, 942), (556, 946)):
        canvas.thick_line((x - 6, y - 14), (x + 8, y + 14), 8, p["fur_dark"])
    # The tip itself, flattened onto the glowing spacebar.
    canvas.ellipse_outlined(388, 934, 74, 33, p["fur"], width=4)
    for dx in (-20, 4):
        canvas.thick_line((388 + dx, 918), (388 + dx, 948), 5, p["ink"])
    for sx, sy in ((312, 892), (388, 884), (464, 892)):
        canvas.thick_line((sx, sy), (sx, sy - 18), 6, p["glow"])


def draw_body(canvas):
    """Round body with cream belly and side stripes, seated on the keys."""
    p = PALETTE
    canvas.ellipse_outlined(512, 738, 302, 192, p["fur"], width=5)
    canvas.ellipse(512, 782, 168, 118, p["cream"])
    for x, y, tilt in ((268, 700, -8), (292, 752, 6), (756, 700, 8),
                       (732, 752, -6)):
        canvas.thick_line((x - 20, y), (x + 20, y + tilt), 9, p["fur_dark"])


def draw_sweat_drop(canvas, cx, cy, scale=1.0):
    """One flying sweat drop: dark shell, bright body, white glint."""
    p = PALETTE
    w = 26 * scale
    canvas.polygon([(cx, cy - 46 * scale), (cx - w, cy + 12 * scale),
                    (cx + w, cy + 12 * scale)], p["sweat_dark"])
    canvas.ellipse(cx, cy + 14 * scale, w, 26 * scale, p["sweat_dark"])
    canvas.polygon([(cx, cy - 38 * scale), (cx - w + 5, cy + 10 * scale),
                    (cx + w - 5, cy + 10 * scale)], p["sweat"])
    canvas.ellipse(cx, cy + 12 * scale, w - 5, 21 * scale, p["sweat"])
    canvas.ellipse(cx - 7 * scale, cy + 10 * scale, 6 * scale, 9 * scale,
                   p["white"])


def draw_eye(canvas, cx, cy):
    """One eye, iris shoved hard up-left: looking anywhere but at you."""
    p = PALETTE
    canvas.ellipse_outlined(cx, cy, 80, 84, p["white"], width=5)
    ix, iy = cx - 27, cy - 15
    canvas.ellipse(ix, iy, 50, 50, p["eye_green_dark"])
    canvas.ellipse(ix, iy, 44, 44, p["eye_green"])
    canvas.ellipse(ix - 8, iy - 3, 25, 25, p["black"])
    canvas.ellipse(ix - 16, iy - 13, 11, 11, p["white"])
    canvas.ellipse(ix + 8, iy + 13, 6, 6, p["white"])


def draw_head(canvas):
    """The denial, performed: flat ear, hitched brows, gasp, sweat."""
    p = PALETTE
    # Ears first so the head overlaps their bases. The right ear is
    # flattened back flat — the unmistakable caught-cat ear.
    left_ear = [(282, 372), (214, 260), (372, 292)]
    right_ear = [(742, 372), (846, 330), (668, 300)]
    canvas.polygon_outlined(left_ear, p["fur"], width=5)
    canvas.polygon_outlined(right_ear, p["fur"], width=5)
    canvas.polygon([(282, 350), (246, 290), (338, 306)], p["pink"])
    canvas.polygon([(742, 352), (812, 330), (690, 312)], p["pink"])
    canvas.ellipse_outlined(512, 472, 268, 208, p["fur"], width=5)
    for dx in (-46, 0, 46):
        canvas.thick_line((512 + dx, 292), (512 + dx, 336), 11, p["fur_dark"])
    # Innocent brows, the right one hitched higher: overacting.
    canvas.arc(408, 390, 62, 34, 198, 342, 11, p["ink"])
    canvas.arc(616, 380, 62, 38, 195, 345, 11, p["ink"])
    draw_eye(canvas, 408, 478)
    draw_eye(canvas, 616, 478)
    for sx, sy in ((292, 540), (732, 540)):
        canvas.thick_line((sx - 26, sy), (sx + 26, sy - 8), 8, p["fur_dark"])
    # Muzzle, nose, and a small round caught-in-the-act gasp.
    canvas.ellipse(512, 580, 128, 68, p["cream"])
    canvas.polygon_outlined([(488, 548), (536, 548), (512, 578)], p["pink"],
                            width=3)
    canvas.ellipse_outlined(512, 612, 27, 21, (94, 32, 36), width=4)
    canvas.ellipse(512, 622, 16, 9, p["pink"])
    for side in (-1, 1):
        canvas.thick_line((512 + side * 92, 566), (512 + side * 238, 548),
                          5, p["white"])
        canvas.thick_line((512 + side * 96, 592), (512 + side * 232, 596),
                          5, p["white"])
    draw_sweat_drop(canvas, 262, 436, 1.1)
    draw_sweat_drop(canvas, 730, 430, 0.9)


def draw_raised_paw(canvas):
    """Free paw raised pad-first: the universal 'stop, not me'."""
    p = PALETTE
    canvas.thick_line((700, 640), (806, 528), 66, p["ink"])
    canvas.thick_line((700, 640), (806, 528), 54, p["fur"])
    canvas.ellipse_outlined(830, 460, 82, 82, p["fur"], width=5)
    canvas.ellipse(830, 492, 46, 34, p["pink_soft"])
    for dx, dy in ((-46, -36), (0, -50), (46, -36)):
        canvas.ellipse(830 + dx, 460 + dy, 15, 15, p["pink_soft"])
    canvas.arc(830, 492, 46, 34, 0, 360, 4, p["ink"])
    for dx, dy in ((-46, -36), (0, -50), (46, -36)):
        canvas.arc(830 + dx, 460 + dy, 15, 15, 0, 360, 3, p["ink"])
    # Denial motion arcs, as if the paw is waving the accusation away.
    canvas.arc(830, 460, 112, 112, -55, 55, 7, p["glow"])
    canvas.arc(830, 460, 136, 136, -55, 55, 7, p["glow"])


def draw_planted_paw(canvas):
    """The guilty paw, planted on the glowing D key it cannot hide."""
    p = PALETTE
    # Redraw the D key over the belly fur so it stays fully readable,
    # then land the paw over its right and bottom edges only.
    dx_key, dy_key = key_position(1, 2)
    draw_key(canvas, dx_key, dy_key, KEY_W, KEY_H, "D", glowing=True)
    canvas.thick_line((452, 632), (360, 782), 62, p["ink"])
    canvas.thick_line((452, 632), (360, 782), 50, p["fur"])
    canvas.ellipse_outlined(368, 800, 78, 40, p["fur"], width=5)
    for dx in (-28, 0, 28):
        canvas.thick_line((368 + dx, 780), (368 + dx, 820), 5, p["ink"])
    for sx, sy, ex, ey in ((238, 716, 222, 698), (310, 712, 310, 694),
                           (268, 846, 256, 862), (348, 848, 348, 866)):
        canvas.thick_line((sx, sy), (ex, ey), 6, p["glow"])


def draw_bubble(canvas):
    """Speech bubble with lettering big enough to survive a thumbnail."""
    p = PALETTE
    tail = [(700, 196), (612, 300), (790, 196)]
    canvas.polygon(tail, p["ink"])
    canvas.polygon([(710, 190), (634, 282), (770, 190)], p["bubble"])
    canvas.rounded_rect_outlined(512, 20, 492, 176, 26, p["bubble"], width=5)
    draw_text_centered(canvas, "NOT ME!", 758, 70, 11, p["black"])


def check_scene_landmarks(rgb):
    """Second-pass guard: the joke's landmarks must be in the pixels.

    Probes the downsampled raster at the places the composition
    promises: bubble white top-right, screen teal behind the
    gibberish, cat orange at the head, the D key's glow beside the
    planted paw, and desk brown at the bottom edge. A future edit
    that moves a beat, recolours a mass or crops the scene fails
    here instead of shipping a picture whose denial no longer
    reads.
    """
    def pixel(x, y):
        i = (y * 1024 + x) * 3
        return tuple(rgb[i:i + 3])

    def near(actual, target, tol=40):
        return all(abs(a - b) <= tol for a, b in zip(actual, target))

    probes = [
        ("bubble", pixel(758, 60), PALETTE["bubble"]),
        ("screen", pixel(120, 380), PALETTE["screen"]),
        ("cat head", pixel(512, 352), PALETTE["fur"]),
        ("eye white", pixel(408, 520), PALETTE["white"]),
        ("raised pad", pixel(830, 492), PALETTE["pink_soft"]),
        ("D key glow", pixel(250, 740), PALETTE["glow"]),
        ("spacebar glow", pixel(720, 915), PALETTE["glow"]),
        ("desk", pixel(60, 1000), PALETTE["desk_dark"]),
    ]
    for name, actual, target in probes:
        if not near(actual, target):
            raise ValueError(
                "landmark %s reads %s, expected near %s" % (name, actual, target)
            )


def render():
    """Paint back to front: room, screen, keys, cat, bubble."""
    canvas = Canvas(1024, 1024, PALETTE["wall"])
    draw_room(canvas)
    draw_monitor(canvas)
    draw_keyboard(canvas)
    draw_body(canvas)
    draw_tail(canvas)
    draw_planted_paw(canvas)
    draw_raised_paw(canvas)
    draw_head(canvas)
    draw_bubble(canvas)
    rgb = canvas.downsample()
    check_scene_landmarks(rgb)
    return encode_png(1024, 1024, rgb)


MAX_BYTES = 1_048_576  # sealed gate: at most 1 MiB, at most 1024x1024


def validate_png(data):
    """Gate check, second pass: whole PNG, 1024x1024, CRCs sound.

    Walks every chunk verifying its CRC, requires IHDR first and
    IEND last with nothing after it, and inflates the IDAT stream
    to prove the raster is complete — a truncated or corrupt file
    fails here instead of at the scorer.
    """
    if len(data) > MAX_BYTES:
        raise ValueError("entry.png exceeds 1 MiB gate: %d bytes" % len(data))
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("entry.png is not a PNG")
    width, height = struct.unpack(">II", data[16:24])
    if (width, height) != (1024, 1024):
        raise ValueError("entry.png is %dx%d, expected 1024x1024"
                         % (width, height))
    pos = 8
    idat = bytearray()
    saw_iend = False
    while pos < len(data):
        if pos + 12 > len(data):
            raise ValueError("entry.png has a truncated chunk header")
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        tag = data[pos + 4:pos + 8]
        body = data[pos + 4:pos + 8 + length]
        crc_stored = struct.unpack(">I", data[pos + 8 + length:pos + 12 + length])[0]
        if zlib.crc32(body) & 0xFFFFFFFF != crc_stored:
            raise ValueError("entry.png chunk %r fails CRC" % tag)
        if tag == b"IDAT":
            idat.extend(data[pos + 8:pos + 8 + length])
        if tag == b"IEND":
            saw_iend = True
            if pos + 12 + length != len(data):
                raise ValueError("entry.png has bytes after IEND")
        pos += 12 + length
    if not saw_iend:
        raise ValueError("entry.png is truncated (no IEND)")
    raw = zlib.decompress(bytes(idat))
    expected = 1024 * (1 + 1024 * 3)
    if len(raw) != expected:
        raise ValueError("entry.png raster is %d bytes, expected %d"
                         % (len(raw), expected))


def candidate_output_dirs():
    env_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if env_dir:
        yield env_dir
    if os.path.isdir("/output"):
        yield "/output"
    yield os.path.join(os.getcwd(), "output")


def main():
    data = render()
    validate_png(data)
    # Determinism lock: a second render must produce identical bytes,
    # so the scorer sees exactly the picture that was checked here.
    if render() != data:
        raise ValueError("render is not deterministic")
    last_error = None
    for out_dir in candidate_output_dirs():
        try:
            os.makedirs(out_dir, exist_ok=True)
            try:
                os.chmod(out_dir, 0o755)
            except OSError:
                pass
            out_path = os.path.join(out_dir, "entry.png")
            with open(out_path, "wb") as fh:
                fh.write(data)
            try:
                os.chmod(out_path, 0o644)
            except OSError:
                pass
            # Read back and re-validate the landed bytes.
            with open(out_path, "rb") as fh:
                landed = fh.read()
            if landed != data:
                raise ValueError("landed entry.png differs from render")
            validate_png(landed)
            return
        except OSError as exc:  # unwritable dir: fall through to the next
            last_error = exc
    raise last_error


if __name__ == "__main__":
    main()
