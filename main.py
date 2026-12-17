#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard - deterministic PIL entry.

Gag: an orange tabby caught sitting ON the keyboard denies everything -
one paw shrugs "wasn't me", the other is planted on the keys, and its
tail is secretly pressing the spacebar while gibberish fills the screen.
"""
import sys, os
from PIL import Image, ImageDraw, ImageFont

W = H = 1024
MONO_B = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()

def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    img = Image.new("RGB", (W, H), (38, 28, 52))
    d = ImageDraw.Draw(img, "RGBA")

    # --- warm wall background + lamp glow ---
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(58 + 40 * (1 - t)), int(38 + 22 * (1 - t)), int(72 - 18 * t)))
    d.ellipse([-220, -220, 520, 420], fill=(255, 190, 90, 70))
    d.ellipse([-120, -160, 380, 300], fill=(255, 210, 120, 60))

    OUTLINE = (43, 24, 16)
    ORANGE = (245, 145, 32)
    ORANGE_D = (204, 102, 18)
    CREAM = (255, 226, 170)
    PINK = (255, 150, 150)

    # --- monitor: gibberish fully visible ABOVE the cat's head ---
    d.rounded_rectangle([62, 30, 962, 420], radius=28, fill=(18, 20, 28), outline=(8, 8, 12), width=6)
    d.rounded_rectangle([88, 54, 936, 396], radius=16, fill=(10, 32, 38), outline=(40, 180, 170), width=4)
    for i, c in enumerate([(255, 90, 90), (255, 200, 70), (90, 220, 120)]):
        x = 118 + i * 34
        d.ellipse([x, 72, x + 20, 92], fill=c)
    f_gib = font(MONO_B, 64)
    # three big lines, all above head top (~y258)
    d.text((116, 102), "asdfjkl; qwerty", font=f_gib, fill=(140, 255, 190))
    d.text((116, 172), "zxcvbnm asdfgh", font=f_gib, fill=(255, 240, 140))
    # side fragments beside the head so the screen reads full
    f_side = font(MONO_B, 52)
    d.text((116, 316), "qwer", font=f_side, fill=(140, 220, 255))
    d.text((760, 316), "jkl;", font=f_side, fill=(255, 170, 220))
    d.rectangle([116, 372, 148, 388], fill=(140, 255, 190))

    # --- desk ---
    d.rectangle([0, 560, W, H], fill=(92, 58, 34))
    d.rectangle([0, 560, W, 578], fill=(122, 78, 44))

    # --- keyboard fills lower foreground ---
    d.rounded_rectangle([28, 628, 996, 1000], radius=36, fill=(32, 34, 48), outline=(10, 10, 16), width=7)
    d.rounded_rectangle([48, 648, 976, 982], radius=26, fill=(52, 56, 76))
    key_fill = (225, 230, 240)
    key_shadow = (150, 158, 178)
    f_key = font(SANS_B, 34)
    rows = [
        (668, ["Q", "W", "E", "R", "T", "Y", "U", "I", "O", "P"]),
        (750, ["A", "S", "D", "F", "G", "H", "J", "K", "L", ";"]),
        (832, ["Z", "X", "C", "V", "B", "N", "M", ",", ".", "/"]),
    ]
    # D and F keys depressed amber under the planted paw (edges peek out below paw)
    depressed = {(1, 2), (1, 3)}
    for ri, (ry, keys) in enumerate(rows):
        x = 68
        for ci, ch in enumerate(keys):
            w = 82
            is_dep = (ri, ci) in depressed
            off = 10 if is_dep else 0
            fill = (255, 205, 80) if is_dep else key_fill
            d.rounded_rectangle([x, ry + 8, x + w, ry + 64], radius=12, fill=key_shadow)
            d.rounded_rectangle([x, ry + off, x + w, ry + 56 + off], radius=12, fill=fill, outline=(70, 76, 96), width=3)
            bbox = d.textbbox((0, 0), ch, font=f_key)
            d.text((x + (w - (bbox[2] - bbox[0])) / 2, ry + off + (56 - (bbox[3] - bbox[1])) / 2 - 2), ch, font=f_key, fill=(30, 34, 52))
            x += 90
    d.rounded_rectangle([68, 922, 238, 976], radius=12, fill=key_fill, outline=(70, 76, 96), width=3)
    d.rounded_rectangle([788, 922, 956, 976], radius=12, fill=key_fill, outline=(70, 76, 96), width=3)
    # spacebar depressed amber (tail presses its left end)
    d.rounded_rectangle([258, 932, 768, 986], radius=14, fill=key_shadow)
    d.rounded_rectangle([258, 924, 768, 978], radius=14, fill=(255, 205, 80), outline=(70, 76, 96), width=3)
    f_space = font(SANS_B, 28)
    bbox = d.textbbox((0, 0), "SPACE", font=f_space)
    d.text((560 - (bbox[2] - bbox[0]) / 2, 938), "SPACE", font=f_space, fill=(30, 34, 52))

    # --- tail: smooth thick curve from right hip to spacebar ---
    p0 = (725, 735); p1 = (905, 780); p2 = (885, 935); p3 = (400, 945)
    pts = []
    for i in range(61):
        t = i / 60
        x = (1-t)**3*p0[0] + 3*(1-t)**2*t*p1[0] + 3*(1-t)*t*t*p2[0] + t**3*p3[0]
        yy = (1-t)**3*p0[1] + 3*(1-t)**2*t*p1[1] + 3*(1-t)*t*t*p2[1] + t**3*p3[1]
        pts.append((x, yy))
    for (x, yy) in pts:  # stamp circles for a smooth, scallop-free tail
        d.ellipse([x - 32, yy - 32, x + 32, yy + 32], fill=OUTLINE)
    for (x, yy) in pts:
        d.ellipse([x - 24, yy - 24, x + 24, yy + 24], fill=ORANGE)
    # sparse stripes, oriented across the tail's local direction, kept inside its width
    x, yy = pts[16]
    d.line([(x - 18, yy), (x + 18, yy)], fill=ORANGE_D, width=10)
    for idx in (32, 44):
        x, yy = pts[idx]
        d.line([(x, yy - 18), (x, yy + 18)], fill=ORANGE_D, width=10)
    # tail tip flattened ON the spacebar left end
    d.ellipse([292, 910, 432, 972], fill=ORANGE, outline=OUTLINE, width=6)
    d.line([(322, 928), (322, 954)], fill=OUTLINE, width=5)
    d.line([(362, 928), (362, 954)], fill=OUTLINE, width=5)
    # press starburst at tail tip
    for (x1, y1, x2, y2) in [(280, 896, 262, 874), (362, 892, 362, 866), (444, 896, 462, 874)]:
        d.line([(x1, y1), (x2, y2)], fill=(255, 230, 120), width=7)

    # --- body sitting ON the keyboard (deeper overlap) ---
    d.ellipse([252, 486, 772, 856], fill=ORANGE, outline=OUTLINE, width=8)
    d.ellipse([382, 606, 642, 830], fill=CREAM)
    for sx, sy in [(292, 600), (302, 668), (698, 600), (688, 668)]:
        d.line([(sx, sy), (sx + 50 if sx < 500 else sx - 50, sy + 16)], fill=ORANGE_D, width=12)

    # --- planted paw pressing D/F keys (amber keys peek out both sides) ---
    d.line([(372, 700), (352, 782)], fill=ORANGE, width=58)
    d.ellipse([292, 742, 432, 828], fill=ORANGE, outline=OUTLINE, width=7)
    for tx in (330, 362, 394):
        d.line([(tx, 760), (tx, 796)], fill=OUTLINE, width=5)
    # press marks above paw
    for (x1, y1, x2, y2) in [(296, 726, 282, 704), (362, 720, 362, 694), (428, 726, 442, 704)]:
        d.line([(x1, y1), (x2, y2)], fill=(255, 230, 120), width=7)

    # --- raised "wasn't me" shrug paw (viewer right) ---
    d.line([(648, 680), (796, 556)], fill=OUTLINE, width=80)
    d.line([(648, 680), (796, 556)], fill=ORANGE, width=62)
    d.ellipse([744, 484, 886, 608], fill=ORANGE, outline=OUTLINE, width=7)
    d.ellipse([778, 518, 854, 578], fill=PINK, outline=OUTLINE, width=4)
    for tx, ty in [(788, 506), (815, 498), (842, 506)]:
        d.ellipse([tx, ty, tx + 22, ty + 22], fill=PINK, outline=OUTLINE, width=3)
    d.arc([726, 456, 904, 616], start=300, end=40, fill=(255, 230, 120), width=7)

    # --- head (lowered so screen gibberish stays visible) ---
    # ears flattened slightly back/outward
    d.polygon([(338, 352), (252, 258), (436, 282)], fill=ORANGE, outline=OUTLINE, width=7)
    d.polygon([(686, 352), (772, 258), (588, 282)], fill=ORANGE, outline=OUTLINE, width=7)
    d.polygon([(344, 332), (296, 282), (402, 296)], fill=PINK)
    d.polygon([(680, 332), (728, 282), (622, 296)], fill=PINK)
    d.ellipse([292, 252, 732, 610], fill=ORANGE, outline=OUTLINE, width=8)
    for sx in (452, 512, 572):
        d.line([(sx, 272), (sx, 326)], fill=ORANGE_D, width=13)
    d.line([(314, 468), (374, 480)], fill=ORANGE_D, width=11)
    d.line([(710, 468), (650, 480)], fill=ORANGE_D, width=11)
    d.ellipse([412, 458, 612, 580], fill=CREAM)
    # raised eyebrows
    d.arc([356, 340, 478, 412], start=180, end=340, fill=OUTLINE, width=10)
    d.arc([546, 340, 668, 412], start=200, end=360, fill=OUTLINE, width=10)
    # huge innocent eyes straight at viewer
    for cx in (417, 607):
        d.ellipse([cx - 62, 372, cx + 62, 492], fill=(255, 255, 255), outline=OUTLINE, width=7)
        d.ellipse([cx - 34, 402, cx + 34, 470], fill=(28, 160, 90), outline=OUTLINE, width=4)
        d.ellipse([cx - 18, 414, cx + 18, 458], fill=(12, 12, 16))
        d.ellipse([cx - 8, 410, cx + 10, 428], fill=(255, 255, 255))
        d.ellipse([cx + 8, 438, cx + 20, 450], fill=(255, 255, 255))
    d.polygon([(492, 488), (532, 488), (512, 514)], fill=(230, 90, 110), outline=OUTLINE, width=4)
    d.ellipse([488, 526, 536, 570], fill=(70, 24, 24), outline=OUTLINE, width=5)
    d.ellipse([498, 544, 526, 564], fill=(255, 140, 150))
    for (x1, y1, x2, y2) in [(410, 496, 300, 480), (410, 520, 306, 528), (614, 496, 724, 480), (614, 520, 718, 528)]:
        d.line([(x1, y1), (x2, y2)], fill=(255, 255, 255), width=5)
    # sweat drop, clear of the eye
    d.polygon([(706, 318), (732, 372), (680, 372)], fill=(110, 210, 255), outline=(30, 110, 170), width=4)
    d.ellipse([680, 354, 732, 396], fill=(110, 210, 255), outline=(30, 110, 170), width=4)
    # single caught "!" on the empty wall, clear of screen text
    f_bang = font(SANS_B, 84)
    d.text((148, 436), "!", font=f_bang, fill=(255, 230, 90), stroke_width=4, stroke_fill=OUTLINE)

    try:
        os.makedirs(os.path.dirname(os.path.abspath(out)) or ".", exist_ok=True)
        img.save(out, format="PNG", optimize=False)
    except Exception:
        fallback = os.path.join(os.getcwd(), "output", "entry.png")
        os.makedirs(os.path.dirname(fallback), exist_ok=True)
        img.save(fallback, format="PNG", optimize=False)
        print(fallback)
        return
    print(out)

if __name__ == "__main__":
    main()
