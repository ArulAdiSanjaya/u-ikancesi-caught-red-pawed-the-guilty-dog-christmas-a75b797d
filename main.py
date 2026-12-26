#!/usr/bin/env python3
"""Caught Red-Pawed: The Guilty Dog Christmas Picture Contest.

A golden dog sits beside a ruined Christmas dinner wearing its most
innocent face -- eyes slid sideways, brows up, Santa hat askew --
while a turkey drumstick bone pokes out of its mouth, gravy drips
off its chin, and a trail of cranberry-red paw prints leads from
the toppled turkey platter straight to its stained red paw.
Pure Python standard library: a small scanline rasterizer draws at
2048x2048, box-downscales to 1024x1024 for anti-aliasing, and
writes a deterministic PNG via zlib/struct. No network, no assets,
no fonts, no lettering.
"""
import math
import os
import struct
import zlib

SS = 2                 # supersampling
SIZE = 1024            # final square edge
RW = SIZE * SS


def rgb(h):
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


class Art:
    """RGB framebuffer with scanline shape primitives (1024-space)."""

    def __init__(self):
        self.buf = bytearray(RW * RW * 3)

    def _row(self, y, x0, x1, col, alpha):
        if y < 0 or y >= RW:
            return
        x0 = max(0, x0)
        x1 = min(RW - 1, x1)
        if x1 < x0:
            return
        i = (y * RW + x0) * 3
        n = x1 - x0 + 1
        if alpha >= 255:
            self.buf[i:i + 3 * n] = bytes(col) * n
        else:
            a = alpha / 255.0
            keep = 1.0 - a
            buf = self.buf
            r, g, b = col
            for j in range(i, i + 3 * n, 3):
                buf[j] = int(buf[j] * keep + r * a)
                buf[j + 1] = int(buf[j + 1] * keep + g * a)
                buf[j + 2] = int(buf[j + 2] * keep + b * a)

    def _dot(self, x, y, col, alpha):
        if 0 <= x < RW and 0 <= y < RW:
            i = (y * RW + x) * 3
            if alpha >= 255:
                self.buf[i:i + 3] = bytes(col)
            else:
                a = alpha / 255.0
                keep = 1.0 - a
                for k in range(3):
                    self.buf[i + k] = int(self.buf[i + k] * keep + col[k] * a)

    # -- shapes ---------------------------------------------------------
    def gradient(self, y0, y1, top, bottom):
        for yy in range(int(y0 * SS), int(y1 * SS)):
            t = (yy / SS - y0) / max(1.0, y1 - y0)
            col = tuple(int(top[k] + (bottom[k] - top[k]) * t)
                        for k in range(3))
            self._row(yy, 0, RW - 1, col, 255)

    def box(self, x0, y0, x1, y1, col, alpha=255):
        for yy in range(int(y0 * SS), int(y1 * SS) + 1):
            self._row(yy, int(x0 * SS), int(x1 * SS), col, alpha)

    def blob(self, cx, cy, rx, ry, col, alpha=255):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        for yy in range(int(cy - ry), int(cy + ry) + 1):
            d = (yy - cy) / ry
            if abs(d) <= 1.0:
                dx = rx * math.sqrt(1.0 - d * d)
                self._row(yy, int(cx - dx), int(cx + dx), col, alpha)

    def ring(self, cx, cy, rx, ry, thick, col, alpha=255, lo=0.0, hi=360.0):
        cx, cy = cx * SS, cy * SS
        rx, ry, thick = rx * SS, ry * SS, thick * SS
        reach = max(rx, ry)
        inner = (1.0 - thick / reach) ** 2
        outer = (1.0 + thick / reach) ** 2
        for yy in range(int(cy - ry - thick), int(cy + ry + thick) + 1):
            for xx in range(int(cx - rx - thick), int(cx + rx + thick) + 1):
                v = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
                if inner <= v <= outer:
                    if lo != 0.0 or hi != 360.0:
                        ang = math.degrees(
                            math.atan2(-(yy - cy), xx - cx)) % 360
                        if not lo <= ang <= hi:
                            continue
                    self._dot(xx, yy, col, alpha)

    def poly(self, pts, col, alpha=255):
        pts = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in pts]
        n = len(pts)
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            hits = []
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    hits.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            hits.sort()
            for i in range(0, len(hits) - 1, 2):
                self._row(yy, int(hits[i]), int(hits[i + 1]), col, alpha)

    def rbox(self, x0, y0, x1, y1, r, col, alpha=255):
        self.box(x0 + r, y0, x1 - r, y1, col, alpha)
        self.box(x0, y0 + r, x1, y1 - r, col, alpha)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.blob(cx, cy, r, r, col, alpha)

    def limb(self, x1, y1, x2, y2, width, col, alpha=255):
        """Thick segment with round caps (legs, tail, garland)."""
        x1, y1, x2, y2 = x1 * SS, y1 * SS, x2 * SS, y2 * SS
        r = width * SS / 2.0
        dx, dy = x2 - x1, y2 - y1
        ll = dx * dx + dy * dy or 1.0
        for yy in range(int(min(y1, y2) - r), int(max(y1, y2) + r) + 1):
            for xx in range(int(min(x1, x2) - r), int(max(x1, x2) + r) + 1):
                t = max(0.0, min(1.0, ((xx - x1) * dx + (yy - y1) * dy) / ll))
                ex, ey = xx - (x1 + t * dx), yy - (y1 + t * dy)
                if ex * ex + ey * ey <= r * r:
                    self._dot(xx, yy, col, alpha)

    def path(self, pts, width, col, alpha=255):
        for i in range(len(pts) - 1):
            self.limb(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                      width, col, alpha)

    def shadow(self, cx, cy, rx, ry, alpha=64):
        for i in range(5, 0, -1):
            grow = 0.72 + 0.07 * i
            self.blob(cx, cy, rx * grow, ry * grow, rgb("#2a1408"),
                      alpha // 3)


# ------------------------------------------------------------------ scene
def paint():
    a = Art()
    cream = rgb("#fff6e6")
    red = rgb("#c1272d")
    red_dark = rgb("#8f1d22")
    cranberry = rgb("#a41623")
    gold = rgb("#f2b33d")
    green = rgb("#1e6b46")
    green_lit = rgb("#2e8b57")

    # deep-green dining-room wall, warm halo behind the dog
    a.gradient(0, 712, rgb("#14532d"), rgb("#1d6a41"))
    a.blob(410, 400, 380, 400, rgb("#f7d774"), 22)
    a.blob(410, 400, 280, 310, rgb("#ffe9a8"), 22)
    # wall panels
    for x in (60, 880):
        a.rbox(x, 150, x + 120, 560, 14, rgb("#0f4225"), 120)
        a.rbox(x + 12, 162, x + 108, 548, 10, rgb("#1d6a41"), 120)

    # garland + string lights across the top
    for sway, ybase in ((0, 26), (1, 84)):
        pts = []
        for i in range(41):
            x = i * 1024 / 40
            y = ybase + 46 * abs(math.sin(i * math.pi / 10 + sway))
            pts.append((x, y))
        a.path(pts, 13, green)
        a.path(pts, 6, green_lit)
        bulb_cols = [rgb("#ff595e"), gold, rgb("#6ee7a0"),
                     rgb("#6ec6ff"), rgb("#ff9f1c")]
        for i in range(2, 40, 3):
            x, y = pts[i]
            col = bulb_cols[(i // 3 + sway) % len(bulb_cols)]
            a.blob(x, y + 16, 17, 17, col, 70)
            a.blob(x, y + 16, 9, 12, col)
            a.blob(x - 3, y + 11, 3, 4, cream, 235)

    # Christmas tree, far left, leaning a little from the chaos
    a.poly([(96, 690), (128, 690), (120, 620), (104, 620)], rgb("#7a4a21"))
    for cy, half, top in ((620, 128, 470), (520, 108, 380),
                          (425, 86, 300), (340, 62, 225)):
        a.poly([(112 - half, cy), (112 + half, cy), (118, top)], green)
        a.poly([(112 - half * 0.62, cy - 8), (112 + half * 0.4, cy - 8),
                (118, top + 26)], green_lit, 150)
    for cx, cy, col in ((70, 580, red), (150, 600, gold), (105, 505, gold),
                        (160, 470, red), (72, 440, rgb("#6ec6ff")),
                        (128, 392, red), (92, 345, gold), (140, 318, gold)):
        a.blob(cx, cy, 13, 13, col)
        a.blob(cx - 4, cy - 4, 4, 4, cream, 230)
    # star, knocked crooked
    sx, sy, sr = 126, 196, 34
    star = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5 + 0.35
        rr = sr if i % 2 == 0 else sr * 0.45
        star.append((sx + rr * math.cos(ang), sy + rr * math.sin(ang)))
    a.poly(star, gold)
    # presents under the tree, one squashed
    a.rbox(18, 664, 104, 724, 8, red)
    a.box(54, 664, 68, 724, gold)
    a.rbox(112, 688, 196, 730, 8, rgb("#2a6f97"))
    a.box(112, 704, 196, 716, cream)

    # wooden floor + red rug
    a.gradient(712, 1024, rgb("#b07a3f"), rgb("#7c4f22"))
    a.box(0, 712, 1024, 726, rgb("#d9a05e"))
    for y in (806, 896, 972):
        a.box(0, y, 1024, y + 5, rgb("#5f3a16"), 130)
    a.blob(512, 928, 470, 96, red_dark)
    a.blob(512, 922, 440, 84, red)
    a.ring(512, 922, 408, 72, 7, gold, 190)

    # ---------- ruined dinner table, right, cloth sliding off -------
    wood, wood_dark = rgb("#8a5a33"), rgb("#5f3a1e")
    # table legs: one kicked sideways
    a.limb(668, 620, 650, 872, 34, wood_dark)
    a.limb(958, 560, 1006, 820, 34, wood_dark)
    a.limb(668, 620, 560, 800, 26, wood)          # kicked-out leg
    # tilted tabletop
    a.poly([(612, 606), (1010, 512), (1024, 566), (632, 668)], wood)
    a.poly([(612, 606), (1010, 512), (1014, 532), (620, 630)], rgb("#a8743f"))
    # tablecloth sliding toward the dog, dragging everything with it
    a.poly([(640, 612), (1006, 522), (1002, 600), (820, 648),
            (700, 700), (618, 884), (552, 866), (628, 706),
            (636, 648)], cream)
    a.poly([(640, 612), (1006, 522), (1002, 556), (760, 630),
            (660, 690), (604, 848), (580, 840), (652, 684)], rgb("#f3dfba"), 170)
    for x1, y1, x2, y2 in ((760, 632, 724, 700), (880, 596, 862, 652),
                           (676, 664, 640, 800)):
        a.limb(x1, y1, x2, y2, 5, rgb("#d9bd8a"), 120)  # cloth folds
    for cx, cy in ((700, 640), (800, 612), (900, 584), (660, 740),
                   (630, 812)):
        a.blob(cx, cy, 12, 8, red, 200)           # holly-red cloth dots
    # surviving place setting, sliding: plate + toppled glass + candle
    a.blob(916, 548, 66, 20, rgb("#e8eef2"))
    a.blob(916, 545, 46, 13, rgb("#cfe0ea"))
    a.blob(916, 543, 30, 9, rgb("#e8a13a"))       # abandoned mash
    a.path([(826, 566), (788, 592)], 10, rgb("#cfe8f2"), 220)
    a.blob(782, 596, 20, 14, rgb("#cfe8f2"), 200)
    a.blob(748, 612, 34, 10, rgb("#7b1e3b"), 220)  # spilt wine
    a.limb(986, 520, 1014, 566, 20, cream)         # fallen candle
    a.blob(1018, 574, 9, 13, gold, 160)
    # peas + sprouts raining off the cloth edge
    for cx, cy, r in ((700, 690, 11), (742, 724, 10), (672, 744, 9),
                      (790, 682, 10), (716, 786, 11), (820, 730, 9)):
        a.blob(cx, cy, r, r, rgb("#58a447"))
        a.blob(cx - 3, cy - 3, 3, 3, cream, 200)

    # ---------- turkey platter on the floor, foreground right -------
    a.shadow(812, 918, 240, 44, 80)
    # cranberry sauce splat under and around the platter
    for cx, cy, rx, ry in ((812, 912, 238, 52), (640, 940, 110, 30),
                           (962, 882, 92, 30), (760, 958, 150, 28)):
        a.blob(cx, cy, rx, ry, cranberry)
    a.blob(800, 900, 180, 34, rgb("#c1272d"), 170)
    for cx, cy, r in ((590, 918, 13), (1006, 932, 12), (700, 976, 11),
                      (934, 962, 13), (626, 876, 9)):
        a.blob(cx, cy, r, r * 0.6, cranberry)
    # tilted platter
    a.blob(812, 884, 216, 54, rgb("#d7dee6"))
    a.blob(812, 876, 196, 46, rgb("#f4f7fa"))
    a.blob(812, 874, 160, 34, rgb("#e3d5b8"))
    # the turkey, upside down, legs in the air, one leg missing
    turkey, turkey_dark, turkey_lit = (rgb("#b45f22"), rgb("#8a4214"),
                                       rgb("#d98a3d"))
    a.blob(800, 806, 168, 104, turkey)
    a.blob(770, 776, 128, 76, turkey_lit, 170)
    a.blob(842, 846, 120, 58, turkey_dark, 150)
    a.blob(726, 748, 52, 30, cream, 120)           # glossy highlight
    # bite taken out of the near side
    a.blob(946, 824, 30, 26, rgb("#e8c491"))
    a.blob(934, 848, 22, 18, rgb("#e8c491"))
    for cx, cy in ((940, 816), (928, 838), (950, 842)):
        a.blob(cx, cy, 5, 4, turkey_dark, 200)
    # one drumstick still on, waving at the ceiling
    a.limb(862, 742, 902, 648, 58, turkey_dark)
    a.blob(866, 726, 46, 52, turkey)
    a.blob(852, 706, 26, 30, turkey_lit, 170)
    a.limb(902, 648, 928, 600, 30, rgb("#d9bd8a"))  # bone outline
    a.blob(916, 594, 22, 22, rgb("#d9bd8a"))
    a.blob(940, 602, 21, 21, rgb("#d9bd8a"))
    a.limb(902, 648, 928, 600, 20, cream)          # bone
    a.blob(916, 594, 17, 17, cream)
    a.blob(940, 602, 16, 16, cream)
    # empty socket where the other drumstick was (see: the dog)
    a.blob(706, 730, 24, 18, rgb("#e8c491"))
    a.blob(706, 732, 13, 9, turkey_dark, 220)
    # wing curve + skin sheen so the bird reads as a roast turkey
    a.ring(782, 812, 96, 62, 9, turkey_dark, 170, 190, 330)
    a.ring(782, 806, 70, 44, 7, turkey_lit, 190, 200, 320)
    # garnish scattered: orange slices, rosemary, sprouts
    for cx, cy in ((668, 862), (946, 868), (742, 892)):
        a.blob(cx, cy, 30, 16, rgb("#e06f10"))
        a.blob(cx, cy, 23, 12, rgb("#ffb85c"))
        a.blob(cx - 8, cy - 2, 6, 4, cream, 200)
        a.blob(cx + 9, cy + 2, 6, 4, cream, 200)
    for cx, cy, r in ((640, 898, 12), (978, 906, 12), (706, 930, 11),
                      (896, 936, 11), (770, 946, 10)):
        a.blob(cx, cy, r, r, rgb("#58a447"))
        a.blob(cx - 3, cy - 3, 3, 3, cream, 200)
    # broken plate shards + overturned gravy boat
    a.poly([(596, 856), (652, 884), (600, 902)], rgb("#e8eef2"))
    a.poly([(972, 796), (1018, 824), (966, 842)], rgb("#d7dee6"))
    a.blob(618, 820, 44, 30, rgb("#f4f7fa"))
    a.blob(592, 806, 22, 18, rgb("#8a5a2b"))       # gravy pouring out
    a.path([(592, 820), (566, 872), (574, 916)], 17, rgb("#8a5a2b"))
    a.blob(576, 928, 40, 13, rgb("#8a5a2b"))

    def paw_print(cx, cy, scale, ang, col):
        ca, sa = math.cos(ang), math.sin(ang)

        def place(dx, dy, rx, ry):
            a.blob(cx + (dx * ca - dy * sa) * scale,
                   cy + (dx * sa + dy * ca) * scale,
                   rx * scale, ry * scale, col, 235)
        place(0, 10, 20, 15)
        for dx, dy in ((-23, -8), (-8, -17), (8, -17), (23, -8)):
            place(dx, dy, 8.5, 11)

    # ---------- the guilty dog, centre-left, sitting very still -----
    a.shadow(392, 944, 280, 46, 84)
    fur, fur_dark, fur_lit = rgb("#d99a4e"), rgb("#b5772f"), rgb("#efbc76")
    muzzle = rgb("#f7e3c2")
    ear = rgb("#8a5a2b")

    # tail thumping guiltily, curled round the front
    a.path([(232, 896), (138, 918), (104, 868), (128, 812)], 54, fur_dark)
    a.blob(132, 806, 25, 22, muzzle)
    a.blob(142, 820, 10, 7, cranberry, 230)        # sauce on tail tip

    # sitting body: haunches, torso, cream chest
    a.blob(256, 834, 118, 120, fur)
    a.blob(534, 834, 112, 116, fur)
    a.blob(394, 718, 182, 244, fur)
    a.blob(394, 706, 154, 218, fur_lit, 110)
    a.blob(394, 752, 102, 188, muzzle)
    # gravy + cranberry splashes down the chest -- Exhibit A
    for cx, cy, r, col in ((446, 716, 17, rgb("#8a5a2b")),
                           (470, 764, 12, cranberry),
                           (416, 796, 11, rgb("#8a5a2b")),
                           (462, 692, 9, cranberry),
                           (448, 826, 10, rgb("#8a5a2b")),
                           (356, 742, 9, cranberry)):
        a.blob(cx, cy, r, r * 0.85, col, 240)
    # tinsel garland tangled round the neck, dragged from the tree
    for i in range(13):
        ang = math.pi * (0.08 + 0.84 * i / 12)
        cx, cy = 394 + 138 * math.cos(ang), 600 + 62 * math.sin(ang)
        a.blob(cx, cy, 15, 15, gold if i % 2 else red)
        a.blob(cx - 4, cy - 4, 4, 4, cream, 220)
    a.path([(520, 640), (584, 700), (560, 772)], 13, gold)  # trailing end
    a.blob(558, 782, 14, 14, red)

    # hind feet wide of the front paws
    for cx in (212, 580):
        a.blob(cx, 924, 74, 30, fur_dark)
        a.blob(cx, 930, 56, 21, muzzle)
        for dx in (-27, 0, 27):
            a.limb(cx + dx, 916, cx + dx, 940, 5, fur_dark, 170)

    # left front leg planted neatly; right paw raised, stained RED
    a.limb(348, 806, 344, 902, 58, fur)
    a.blob(344, 912, 48, 27, muzzle)
    for dx in (-22, 0, 22):
        a.limb(344 + dx, 898, 344 + dx, 922, 5, fur_dark, 160)
    a.limb(462, 790, 566, 706, 56, fur)            # raised "who, me?" leg
    a.blob(588, 694, 52, 44, muzzle)
    a.blob(588, 700, 46, 36, cranberry, 235)       # the red paw itself
    for dx, dy in ((-30, -26), (-10, -36), (12, -36), (32, -24)):
        a.blob(588 + dx, 694 + dy, 13, 16, muzzle)
        a.blob(588 + dx, 698 + dy, 10, 12, cranberry, 240)
    a.blob(612, 742, 8, 15, cranberry)             # drip off the paw
    a.blob(612, 768, 6, 8, cranberry)

    # floppy ears, pinned back in guilt
    a.poly([(252, 330), (176, 470), (206, 624), (292, 560), (300, 400)], ear)
    a.poly([(540, 330), (620, 462), (596, 618), (504, 560), (494, 400)], ear)
    a.poly([(244, 392), (212, 500), (232, 590), (278, 528)], rgb("#a8743f"))
    a.poly([(550, 392), (584, 496), (566, 586), (518, 528)], rgb("#a8743f"))

    # big round head
    a.blob(396, 424, 196, 180, fur)
    a.blob(396, 396, 168, 150, fur_lit, 120)
    # cream muzzle, wide and low
    a.blob(396, 516, 118, 84, muzzle)
    a.blob(330, 492, 62, 52, muzzle)
    a.blob(462, 492, 62, 52, muzzle)
    # gravy beard + cranberry on the cheek -- Exhibit B
    for cx, cy, r, col in ((478, 492, 10, cranberry),
                           (498, 520, 7, cranberry),
                           (352, 566, 9, rgb("#8a5a2b")),
                           (420, 578, 8, rgb("#8a5a2b"))):
        a.blob(cx, cy, r, r * 0.85, col, 240)

    # Santa hat slipped sideways, tip flopping over the right ear
    a.poly([(286, 308), (330, 196), (452, 132), (566, 196),
            (612, 286), (540, 300), (512, 232), (420, 206),
            (356, 286)], red)
    a.blob(452, 224, 118, 76, red)
    a.poly([(452, 132), (566, 196), (612, 286), (540, 300),
            (512, 232), (452, 206)], red_dark, 130)
    a.blob(618, 300, 36, 36, cream)                # pompom, dangling
    a.blob(606, 288, 13, 13, rgb("#ffffff"))
    a.path([(278, 322), (396, 288), (522, 318)], 48, cream)   # brim
    a.path([(278, 322), (396, 288), (522, 318)], 20, rgb("#ffffff"))

    # nose, and a small wavy mouth with the missing drumstick in it
    a.blob(396, 478, 44, 32, rgb("#33333d"))
    a.blob(380, 466, 14, 10, rgb("#6b6b78"))
    # drumstick bone poking out of the right corner of the mouth
    a.limb(452, 548, 534, 580, 40, turkey_dark)
    a.blob(464, 550, 46, 38, turkey)
    a.blob(450, 536, 27, 20, turkey_lit, 190)
    a.limb(534, 580, 574, 598, 20, cream)
    a.blob(582, 586, 17, 17, cream)
    a.blob(590, 612, 16, 16, cream)
    # wavy guilty mouth line, left of the drumstick
    pts = [(318 + i * 11, 552 + (7 if i % 2 else -7)) for i in range(11)]
    a.path(pts, 8, rgb("#7a4a21"))
    a.limb(396, 510, 396, 540, 7, rgb("#7a4a21"))
    # gravy drip off the chin
    a.blob(404, 604, 9, 16, rgb("#8a5a2b"))
    a.blob(404, 630, 6, 8, rgb("#8a5a2b"))

    # HUGE eyes slid hard LEFT, away from the ruined dinner
    for cx in (308, 484):
        a.blob(cx, 420, 58, 66, rgb("#ffffff"))
        a.blob(cx - 22, 414, 40, 50, rgb("#5a3a1a"))   # iris, hard left
        a.blob(cx - 26, 416, 25, 36, rgb("#1c1c22"))   # pupil
        a.blob(cx - 40, 390, 13, 17, rgb("#ffffff"))
        a.blob(cx - 8, 444, 8, 10, rgb("#ffffff"), 230)
        a.ring(cx, 420, 58, 66, 7, fur_dark, 255, 10, 170)  # lid line
    # raised, uneven innocent brows
    a.limb(262, 352, 346, 334, 13, ear)
    a.limb(450, 330, 534, 350, 13, ear)
    # blush + guilty sweat drops flying off
    a.blob(256, 500, 34, 19, rgb("#f2a0ae"), 150)
    a.blob(536, 500, 34, 19, rgb("#f2a0ae"), 150)
    for cx, cy, r in ((178, 330, 13), (150, 402, 10), (656, 420, 11)):
        a.poly([(cx, cy - r * 1.7), (cx + r, cy + r * 0.5),
                (cx, cy + r), (cx - r, cy + r * 0.5)], rgb("#8fd8f2"), 235)
        a.blob(cx - 3, cy, 3, 5, cream, 230)

    # cranberry paw prints: platter -> across the rug -> the red paw
    paw_print(676, 958, 1.0, -0.5, rgb("#f25c6b"))
    paw_print(588, 984, 1.05, 0.2, rgb("#f25c6b"))
    paw_print(496, 956, 1.0, -0.35, rgb("#f25c6b"))
    paw_print(420, 986, 0.95, 0.15, rgb("#f25c6b"))

    # innocent sparkles round the head (buttering up the owner)
    for cx, cy, r in ((196, 238, 17), (648, 220, 14), (610, 150, 11)):
        a.poly([(cx, cy - r), (cx + r * 0.28, cy - r * 0.28), (cx + r, cy),
                (cx + r * 0.28, cy + r * 0.28), (cx, cy + r),
                (cx - r * 0.28, cy + r * 0.28), (cx - r, cy),
                (cx - r * 0.28, cy - r * 0.28)], gold, 235)
    return a


def shrink(art):
    """Box-downscale the 2x buffer to 1024x1024 RGB bytes."""
    out = bytearray(SIZE * SIZE * 3)
    buf, row = art.buf, RW * 3
    for y in range(SIZE):
        src, dst = 2 * y * row, y * SIZE * 3
        for x in range(SIZE):
            i, j = src + 6 * x, dst + 3 * x
            for k in range(3):
                out[j + k] = (buf[i + k] + buf[i + 3 + k]
                              + buf[i + row + k]
                              + buf[i + row + 3 + k] + 2) // 4
    return bytes(out)


def png_bytes(rgb_data):
    raw = bytearray()
    stride = SIZE * 3
    for y in range(SIZE):
        raw.append(0)
        raw += rgb_data[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def validate(data):
    """Gate check: whole PNG, 1024x1024, at most 1 MiB."""
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    assert data[12:16] == b"IHDR", "missing IHDR"
    width, height = struct.unpack(">II", data[16:24])
    assert (width, height) == (SIZE, SIZE), (width, height)
    assert len(data) <= 1048576, len(data)
    return width, height


def main():
    data = png_bytes(shrink(paint()))
    width, height = validate(data)
    for path in ("/output/entry.png", "output/entry.png"):
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as fh:
                fh.write(data)
            print("wrote %s (%d bytes, %dx%d)"
                  % (path, len(data), width, height))
            return
        except OSError:
            continue
    raise SystemExit("could not write entry.png")


if __name__ == "__main__":
    main()
