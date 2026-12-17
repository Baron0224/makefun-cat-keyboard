#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard.

Draws a big orange tabby caught sitting ON a keyboard, denying
everything with a raised shrug paw while its other paw stays planted
on a glowing key and its tail secretly holds the spacebar.
Deterministic Pillow drawing; writes a 1024x1024 PNG.
"""

import os
import sys

from PIL import Image, ImageDraw, ImageFont

OUT_W = 1024
OUT_H = 1024
S = 3  # supersampling factor for smooth edges


def _font(names, size):
    for path in names:
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            continue
    return ImageFont.load_default()


MONO_BOLD = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
]
SANS_BOLD = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]

# Palette: big shapes, high contrast, thumbnail-first.
WALL = (74, 44, 62)
WALL_DARK = (58, 34, 50)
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
KEY_HOT = (255, 205, 62)
KEY_HOT_EDGE = (196, 132, 10)
INK = (32, 22, 30)
ORANGE = (245, 148, 28)
ORANGE_DARK = (198, 104, 8)
ORANGE_LIGHT = (255, 170, 60)
CREAM = (255, 227, 176)
OUTLINE = (43, 20, 0)
NOSE_PINK = (244, 114, 140)
PAD_PINK = (255, 160, 165)
EAR_PINK = (255, 150, 150)
EYE_GREEN = (18, 154, 88)
SWEAT = (96, 190, 255)
SWEAT_EDGE = (30, 110, 190)
SPARK = (255, 220, 80)


def sc(v):
    return int(round(v * S))


def box(x0, y0, x1, y1):
    return [sc(x0), sc(y0), sc(x1), sc(y1)]


def draw_scene():
    img = Image.new("RGB", (OUT_W * S, OUT_H * S), WALL)
    d = ImageDraw.Draw(img)

    # --- Room: wall + desk -------------------------------------------
    d.rectangle([0, 0, OUT_W * S, sc(580)], fill=WALL)
    d.rectangle([0, sc(580), OUT_W * S, OUT_H * S], fill=DESK)
    d.rectangle([0, sc(572), OUT_W * S, sc(588)], fill=DESK_DARK)
    # soft wall shapes for depth (flat, deterministic)
    d.ellipse(box(-160, -180, 330, 250), fill=(92, 58, 66))
    d.ellipse(box(820, 300, 1150, 560), fill=WALL_DARK)

    # --- Monitor with gibberish --------------------------------------
    d.rounded_rectangle(box(58, 38, 966, 434), radius=sc(34), fill=FRAME)
    d.rounded_rectangle(box(86, 64, 938, 408), radius=sc(22), fill=SCREEN,
                        outline=SCREEN_EDGE, width=sc(4))
    for i, col in enumerate([(255, 92, 92), (255, 196, 86), (92, 220, 120)]):
        cx = 126 + i * 46
        d.ellipse(box(cx - 13, 86, cx + 13, 112), fill=col)

    gib = _font(MONO_BOLD, sc(64))
    gib_small = _font(MONO_BOLD, sc(54))
    d.text((sc(114), sc(118)), "asdfjkl; qwerty", font=gib, fill=MINT)
    d.text((sc(114), sc(190)), "zxcvbnm asdfgh", font=gib, fill=PALE_YELLOW)
    d.text((sc(114), sc(316)), "qwer", font=gib_small, fill=SKY)
    d.text((sc(768), sc(316)), "jkl;", font=gib_small, fill=PINK_TXT)
    # blinking cursor block under "qwer"
    d.rectangle(box(114, 378, 156, 396), fill=MINT)

    # caught-reaction exclamation, left of the cat
    ex_font = _font(SANS_BOLD, sc(96))
    d.text((sc(148), sc(452)), "!", font=ex_font, fill=(255, 224, 84),
           stroke_width=sc(3), stroke_fill=OUTLINE)

    # --- Chunky keyboard ---------------------------------------------
    d.rounded_rectangle(box(26, 622, 998, 992), radius=sc(30), fill=KB_BASE,
                        outline=KB_EDGE, width=sc(6))

    key_font = _font(SANS_BOLD, sc(38))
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
            d.rounded_rectangle(box(x0, y0 + 6, x1, y1 + 6), radius=sc(12),
                                fill=KEY_SHADOW)
            d.rounded_rectangle(
                box(x0, y0, x1, y1), radius=sc(12),
                fill=KEY_HOT if hot else KEY,
                outline=KEY_HOT_EDGE if hot else (90, 100, 125),
                width=sc(3),
            )
            tw = d.textlength(ch, font=key_font)
            d.text((sc(x0 + key_w / 2) - tw / 2, sc(y0 + 10)), ch,
                   font=key_font, fill=INK)
    # space row: side keys + glowing spacebar
    d.rounded_rectangle(box(start_x, 912, start_x + 164, 972), radius=sc(12),
                        fill=KEY, outline=(90, 100, 125), width=sc(3))
    d.rounded_rectangle(box(856, 912, 996 - 26, 972), radius=sc(12),
                        fill=KEY, outline=(90, 100, 125), width=sc(3))
    d.rounded_rectangle(box(256, 918, 768, 978), radius=sc(12),
                        fill=KEY_SHADOW)
    d.rounded_rectangle(box(256, 912, 768, 972), radius=sc(12),
                        fill=KEY_HOT, outline=KEY_HOT_EDGE, width=sc(3))

    # --- Tail: curls from behind the body onto the spacebar ----------
    # Catmull-Rom sampling keeps the curl smooth (no kinked joints).
    ctrl = [
        (716, 700), (796, 736), (842, 800), (828, 870),
        (752, 918), (620, 940), (480, 944), (366, 940),
    ]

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

    tail_xy = []
    for i in range(len(ctrl) - 1):
        p0 = ctrl[max(i - 1, 0)]
        p1, p2 = ctrl[i], ctrl[i + 1]
        p3 = ctrl[min(i + 2, len(ctrl) - 1)]
        for step in range(14):
            px, py = _catmull(p0, p1, p2, p3, step / 14)
            tail_xy.append((sc(px), sc(py)))
    tail_xy.append((sc(ctrl[-1][0]), sc(ctrl[-1][1])))
    d.line(tail_xy, fill=OUTLINE, width=sc(58), joint="curve")
    d.line(tail_xy, fill=ORANGE, width=sc(44), joint="curve")
    # tail stripes
    for (x, y) in [(822, 812), (772, 894), (648, 932)]:
        d.line([(sc(x), sc(y - 16)), (sc(x + 14), sc(y + 16))],
               fill=ORANGE_DARK, width=sc(9))

    # --- Body sitting ON the keyboard --------------------------------
    d.ellipse(box(250, 536, 774, 872), fill=ORANGE, outline=OUTLINE, width=sc(7))
    # belly
    d.ellipse(box(372, 622, 652, 848), fill=CREAM)
    # body stripes
    for (x0, y0, x1, y1) in [
        (292, 614, 344, 630), (300, 688, 348, 702),
        (684, 620, 728, 636), (330, 560, 372, 572),
    ]:
        d.line([(sc(x0), sc(y0)), (sc(x1), sc(y1))], fill=ORANGE_DARK, width=sc(10))

    # --- Planted paw pressing the glowing D key ----------------------
    # press sparks around the D key area
    for (x0, y0, x1, y1) in [
        (292, 712, 278, 692), (452, 712, 466, 692),
        (288, 820, 272, 842), (372, 828, 372, 852), (456, 820, 472, 842),
    ]:
        d.line([(sc(x0), sc(y0)), (sc(x1), sc(y1))], fill=SPARK, width=sc(7))
    # redraw the hot D key in the foreground (the body ellipse would
    # otherwise swallow its glyph), then plant the paw on its right edge
    d.rounded_rectangle(box(242, 742, 322, 806), radius=sc(12),
                        fill=KEY_SHADOW)
    d.rounded_rectangle(box(242, 736, 322, 800), radius=sc(12),
                        fill=KEY_HOT, outline=KEY_HOT_EDGE, width=sc(3))
    _dw = d.textlength("D", font=key_font)
    d.text((sc(282) - _dw / 2, sc(746)), "D", font=key_font, fill=INK)
    d.ellipse(box(312, 742, 452, 818), fill=ORANGE, outline=OUTLINE, width=sc(6))
    for tx in (350, 384, 418):
        d.line([(sc(tx), sc(758)), (sc(tx), sc(794))], fill=OUTLINE, width=sc(5))

    # --- Raised shrug paw ("wasn't me") ------------------------------
    # arm: thick diagonal band with outline
    d.line([(sc(640), sc(668)), (sc(792), sc(552))], fill=OUTLINE, width=sc(86))
    d.line([(sc(640), sc(668)), (sc(792), sc(552))], fill=ORANGE, width=sc(68))
    # motion arc beside the paw
    d.arc(box(782, 462, 920, 604), start=300, end=60, fill=SPARK, width=sc(8))
    # paw with pink pads facing the viewer
    d.ellipse(box(746, 480, 878, 612), fill=ORANGE, outline=OUTLINE, width=sc(6))
    d.ellipse(box(776, 528, 848, 584), fill=PAD_PINK, outline=OUTLINE, width=sc(4))
    for (px, py) in [(786, 506), (814, 496), (840, 506)]:
        d.ellipse(box(px - 11, py - 11, px + 11, py + 11), fill=PAD_PINK,
                  outline=OUTLINE, width=sc(3))

    # --- Head (lowered 12px so the gibberish line clears the ears) ----
    # ears (behind head circle)
    d.polygon([(sc(330), sc(342)), (sc(252), sc(250)), (sc(414), sc(284))],
              fill=ORANGE, outline=OUTLINE, width=sc(6))
    d.polygon([(sc(694), sc(342)), (sc(772), sc(250)), (sc(610), sc(284))],
              fill=ORANGE, outline=OUTLINE, width=sc(6))
    d.polygon([(sc(332), sc(324)), (sc(292), sc(274)), (sc(384), sc(294))],
              fill=EAR_PINK)
    d.polygon([(sc(692), sc(324)), (sc(732), sc(274)), (sc(640), sc(294))],
              fill=EAR_PINK)
    # head
    d.ellipse(box(288, 260, 736, 640), fill=ORANGE, outline=OUTLINE, width=sc(7))
    # forehead stripes
    for sx in (452, 506, 560):
        d.line([(sc(sx), sc(284)), (sc(sx), sc(334))], fill=ORANGE_DARK, width=sc(12))
    # cheek stripes
    d.line([(sc(316), sc(482)), (sc(372), sc(496))], fill=ORANGE_DARK, width=sc(9))
    d.line([(sc(708), sc(482)), (sc(652), sc(496))], fill=ORANGE_DARK, width=sc(9))

    # raised innocent brows
    d.arc(box(352, 342, 470, 416), start=200, end=340, fill=OUTLINE, width=sc(10))
    d.arc(box(554, 342, 672, 416), start=200, end=340, fill=OUTLINE, width=sc(10))

    # huge wide eyes staring at the viewer
    for cx in (412, 612):
        d.ellipse(box(cx - 66, 384, cx + 66, 516), fill=(255, 255, 255),
                  outline=OUTLINE, width=sc(6))
        d.ellipse(box(cx - 38, 412, cx + 38, 494), fill=EYE_GREEN,
                  outline=OUTLINE, width=sc(4))
        d.ellipse(box(cx - 20, 430, cx + 20, 478), fill=(10, 10, 14))
        d.ellipse(box(cx - 26, 416, cx - 4, 440), fill=(255, 255, 255))
        d.ellipse(box(cx + 12, 456, cx + 26, 470), fill=(255, 255, 255))

    # muzzle, nose, small "o" mouth
    d.ellipse(box(406, 484, 618, 604), fill=CREAM)
    d.polygon([(sc(486), sc(506)), (sc(538), sc(506)), (sc(512), sc(534))],
              fill=NOSE_PINK, outline=OUTLINE, width=sc(4))
    d.ellipse(box(486, 540, 538, 592), fill=(70, 28, 34), outline=OUTLINE, width=sc(5))
    d.ellipse(box(496, 564, 528, 586), fill=(255, 140, 160))

    # whiskers
    for (x0, y0, x1, y1) in [
        (300, 490, 416, 508), (306, 534, 416, 532),
        (724, 490, 608, 508), (718, 534, 608, 532),
    ]:
        d.line([(sc(x0), sc(y0)), (sc(x1), sc(y1))], fill=(255, 255, 255), width=sc(5))

    # sweat drop: caught!
    d.polygon([(sc(706), sc(330)), (sc(680), sc(388)), (sc(732), sc(388))],
              fill=SWEAT, outline=SWEAT_EDGE, width=sc(4))
    d.ellipse(box(676, 376, 736, 426), fill=SWEAT, outline=SWEAT_EDGE, width=sc(4))
    d.ellipse(box(688, 386, 704, 406), fill=(220, 242, 255))

    # --- Tail tip pressing the spacebar (the twist, on top) ----------
    d.ellipse(box(296, 912, 432, 968), fill=ORANGE, outline=OUTLINE, width=sc(6))
    for tx in (340, 376):
        d.line([(sc(tx), sc(926)), (sc(tx), sc(954))], fill=OUTLINE, width=sc(5))
    # tiny press sparks at the spacebar
    for (x0, y0, x1, y1) in [(300, 902, 288, 884), (428, 902, 440, 884)]:
        d.line([(sc(x0), sc(y0)), (sc(x1), sc(y1))], fill=SPARK, width=sc(6))

    return img.resize((OUT_W, OUT_H), Image.LANCZOS)


def main(argv):
    out_path = argv[1] if len(argv) > 1 else "/output/entry.png"
    img = draw_scene()
    parent = os.path.dirname(out_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    img.save(out_path, format="PNG", optimize=False, compress_level=6)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
