#!/usr/bin/env python3
"""The Fridge at 3 A.M. -- one PNG, stdlib only, deterministic.

Scene: the fridge door has just opened on the pickles' secret poker game.
The milk carton deals, the pot is the last slice of cake, the eggs watch
from the top shelf, and every player has frozen mid-hand, staring straight
at whoever opened the door.  A wall clock inside the fridge reads 3:00.

Rendered with a tiny scanline rasteriser (spans, ellipses, polygons,
stamped thick lines) at 2x supersampling, box-downsampled to 1024x1024,
and encoded as PNG with zlib/struct.  No third-party imports, no random,
no fonts: the joke is told by the food, not by words.
"""

import math
import os
import struct
import sys
import zlib

W = H = 1024
SS = 2                      # supersampling factor
CW, CH = W * SS, H * SS    # canvas size


def C(hexstr):
    h = hexstr.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.buf = bytearray(w * h * 3)

    # -- low level -----------------------------------------------------
    def span(self, x0, x1, y, color, alpha=255):
        if y < 0 or y >= self.h or alpha <= 0:
            return
        x0 = max(0, int(round(x0)))
        x1 = min(self.w - 1, int(round(x1)))
        if x1 < x0:
            return
        base = (y * self.w + x0) * 3
        n = x1 - x0 + 1
        if alpha >= 255:
            self.buf[base:base + n * 3] = bytes(color) * n
        else:
            buf = self.buf
            ia = 255 - alpha
            r, g, b = color
            for i in range(base, base + n * 3, 3):
                buf[i] = (r * alpha + buf[i] * ia) // 255
                buf[i + 1] = (g * alpha + buf[i + 1] * ia) // 255
                buf[i + 2] = (b * alpha + buf[i + 2] * ia) // 255

    def vgrad(self, x0, y0, x1, y1, top, bottom):
        for y in range(int(y0), int(y1) + 1):
            t = (y - y0) / max(1.0, (y1 - y0))
            self.span(x0, x1, y, mix(top, bottom, t))

    # -- shapes (coordinates in 1024-space, scaled by SS) --------------
    def rect(self, x0, y0, x1, y1, color, alpha=255):
        for y in range(int(y0 * SS), int(y1 * SS) + 1):
            self.span(x0 * SS, x1 * SS, y, color, alpha)

    def rrect(self, x0, y0, x1, y1, rad, color, alpha=255):
        for yy in range(int(y0 * SS), int(y1 * SS) + 1):
            y = yy / SS
            dy = max(y0 + rad - y, y - (y1 - rad), 0.0)
            inset = rad - math.sqrt(max(0.0, rad * rad - dy * dy)) if dy else 0.0
            self.span((x0 + inset) * SS, (x1 - inset) * SS, yy, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=255):
        for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            y = (yy / SS - cy) / ry
            if abs(y) >= 1.0:
                continue
            dx = rx * math.sqrt(1.0 - y * y)
            self.span((cx - dx) * SS, (cx + dx) * SS, yy, color, alpha)

    def circle(self, cx, cy, r, color, alpha=255):
        self.ellipse(cx, cy, r, r, color, alpha)

    def poly(self, pts, color, alpha=255):
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
            y = yy / SS
            xs = []
            n = len(pts)
            for i in range(n):
                x_a, y_a = pts[i]
                x_b, y_b = pts[(i + 1) % n]
                if (y_a <= y < y_b) or (y_b <= y < y_a):
                    xs.append(x_a + (y - y_a) * (x_b - x_a) / (y_b - y_a))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(xs[i] * SS, xs[i + 1] * SS, yy, color, alpha)

    def line(self, x0, y0, x1, y1, width, color, alpha=255):
        steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * SS))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                        width / 2.0, color, alpha)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color, alpha=255):
        steps = max(8, int(abs(a1 - a0) * max(rx, ry)))
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            self.circle(cx + rx * math.cos(a), cy + ry * math.sin(a),
                        width / 2.0, color, alpha)

    def capsule(self, cx, y0, y1, r, color, alpha=255):
        self.rect(cx - r, y0 + r, cx + r, y1 - r, color, alpha)
        self.circle(cx, y0 + r, r, color, alpha)
        self.circle(cx, y1 - r, r, color, alpha)


# ----------------------------------------------------------------------
# palette
INK      = C("#17202b")
NAVY_T   = C("#141c3a")
NAVY_B   = C("#05070f")
FRAME    = C("#2e4a56")
FRAME_HI = C("#4d7484")
ICE_T    = C("#cfe9f0")
ICE_B    = C("#7fa9ba")
SHELF    = C("#cfe7ec")
SHELF_ED = C("#7fa8b5")
BULB     = C("#ffe9a8")
GLOW     = C("#ffdf8e")
FELT     = C("#0b4f36")
FELT_D   = C("#073d29")
WOOD     = C("#7a4a2b")
WOOD_D   = C("#57331c")
PICKLE   = C("#49a84f")
PICKLE_D = C("#2c7a38")
PICKLE_L = C("#7cc46a")
WHITE    = C("#ffffff")
CREAM    = C("#fff6e8")
PINK     = C("#ff8fab")
PINK_D   = C("#e85d84")
CHERRY   = C("#d90429")
RED      = C("#e63946")
BLUE     = C("#277da1")
YELLOW   = C("#f9c74f")
MILK_BL  = C("#4cc9f0")
EGG      = C("#fdf3e3")
ORANGE   = C("#f4842c")
CHEESE   = C("#ffd166")
PURPLE   = C("#7b5ea7")


def eyes(cv, cx, cy, gap, r, look=(0, 2), lid=0.0):
    """Two big cartoon eyes; pupils aimed at the viewer (caught!)."""
    for s in (-1, 1):
        ex = cx + s * gap
        cv.ellipse(ex, cy, r, r * 1.18, WHITE)
        cv.circle(ex + look[0], cy + look[1], r * 0.46, INK)
        cv.circle(ex + look[0] - r * 0.16, cy + look[1] - r * 0.18,
                  r * 0.15, WHITE)
    if lid > 0:
        for s in (-1, 1):
            ex = cx + s * gap
            cv.ellipse(ex, cy - r * (1.18 - lid), r, r * 0.62, INK, 70)


def mouth_o(cv, cx, cy, r):
    cv.ellipse(cx, cy, r, r * 1.25, C("#5b2333"))
    cv.ellipse(cx, cy + r * 0.45, r * 0.55, r * 0.4, PINK)


def pickle(cv, cx, top, h, r, flip=1, shades=False, grin=False):
    """A poker-playing pickle: capsule body, bumps, arms, caught face."""
    bot = top + h
    cv.capsule(cx, top - 4, bot + 4, r + 4, PICKLE_D)          # outline
    cv.capsule(cx, top, bot, r, PICKLE)
    cv.capsule(cx - r * 0.38, top + 8, bot - 14, r * 0.34, PICKLE_L, 130)
    for bx, by in ((-0.45, 0.30), (0.42, 0.42), (-0.30, 0.58),
                   (0.48, 0.70), (-0.50, 0.82), (0.15, 0.88)):
        cv.circle(cx + bx * r, top + by * h, r * 0.13, PICKLE_D, 170)
    cv.arc(cx, top + 6, r * 0.55, r * 0.3, math.pi * 1.08, math.pi * 1.92,
           5, PICKLE_D)                                        # stem curl
    face_y = top + h * 0.30
    if shades:
        cv.rrect(cx - r * 0.85, face_y - r * 0.34, cx + r * 0.85,
                 face_y + r * 0.30, r * 0.22, INK)
        cv.line(cx - r * 0.6, face_y - r * 0.18, cx - r * 0.25,
                face_y + r * 0.12, 5, WHITE, 200)
        cv.line(cx + r * 0.25, face_y - r * 0.18, cx + r * 0.55,
                face_y + r * 0.12, 5, WHITE, 200)
    else:
        eyes(cv, cx, face_y, r * 0.42, r * 0.30)
        for s in (-1, 1):                                      # raised brows
            cv.arc(cx + s * r * 0.42, face_y - r * 0.42, r * 0.30, r * 0.22,
                   math.pi * 1.15, math.pi * 1.85, 5, PICKLE_D)
    if grin:
        cv.arc(cx, face_y + r * 0.42, r * 0.42, r * 0.34,
               math.pi * 0.15, math.pi * 0.85, 6, C("#1d4d26"))
    else:
        mouth_o(cv, cx, face_y + r * 0.78, r * 0.20)
    # arms reaching to the table
    ay = top + h * 0.66
    cv.line(cx - r * 0.8, ay, cx - r * 1.55, ay + h * 0.20, 13, PICKLE_D)
    cv.line(cx + r * 0.8, ay, cx + r * 1.55, ay + h * 0.20, 13, PICKLE_D)
    cv.circle(cx - r * 1.58, ay + h * 0.21, 10, PICKLE)
    cv.circle(cx + r * 1.58, ay + h * 0.21, 10, PICKLE)
    return bot


def card(cv, cx, cy, w, h, ang, suit):
    ca, sa = math.cos(ang), math.sin(ang)
    pts = []
    for dx, dy in ((-w/2, -h/2), (w/2, -h/2), (w/2, h/2), (-w/2, h/2)):
        pts.append((cx + dx * ca - dy * sa, cy + dx * sa + dy * ca))
    shadow = [(x + 3, y + 5) for x, y in pts]
    cv.poly(shadow, INK, 70)
    cv.poly(pts, WHITE)
    col = RED if suit in ("heart", "diamond") else INK
    if suit == "diamond":
        cv.poly([(cx, cy - h * 0.22), (cx + w * 0.20, cy),
                 (cx, cy + h * 0.22), (cx - w * 0.20, cy)], col)
    elif suit == "heart":
        cv.circle(cx - w * 0.13, cy - h * 0.08, w * 0.16, col)
        cv.circle(cx + w * 0.13, cy - h * 0.08, w * 0.16, col)
        cv.poly([(cx - w * 0.27, cy - h * 0.02), (cx + w * 0.27, cy - h * 0.02),
                 (cx, cy + h * 0.28)], col)
    elif suit == "spade":
        cv.circle(cx - w * 0.13, cy + h * 0.06, w * 0.16, col)
        cv.circle(cx + w * 0.13, cy + h * 0.06, w * 0.16, col)
        cv.poly([(cx - w * 0.27, cy + h * 0.10), (cx + w * 0.27, cy + h * 0.10),
                 (cx, cy - h * 0.30)], col)
    else:  # club
        for dx, dy in ((0, -0.14), (-0.16, 0.08), (0.16, 0.08)):
            cv.circle(cx + dx * w, cy + dy * h, w * 0.17, col)


def chips(cv, cx, cy, color, n):
    for i in range(n):
        y = cy - i * 9
        cv.ellipse(cx, y + 4, 26, 9, mix(color, INK, 0.35))
        cv.ellipse(cx, y, 26, 9, color)
        for a in (0.4, 1.5, 2.7, 4.0, 5.3):
            cv.circle(cx + 21 * math.cos(a), y + 7 * math.sin(a), 3.4, WHITE)


def cake_slice(cv, cx, cy, s):
    """The pot: the last slice of cake, cherry on top, on a plate."""
    cv.ellipse(cx, cy + 34 * s, 78 * s, 20 * s, INK, 80)
    cv.ellipse(cx, cy + 30 * s, 82 * s, 21 * s, C("#dbeef4"))
    cv.ellipse(cx, cy + 27 * s, 82 * s, 21 * s, WHITE)
    # wedge: pointed front-left, tall frosted back
    cv.poly([(cx - 62 * s, cy + 22 * s), (cx + 40 * s, cy - 6 * s),
             (cx + 40 * s, cy + 26 * s)], CREAM)
    cv.poly([(cx - 62 * s, cy + 22 * s), (cx + 40 * s, cy - 6 * s),
             (cx + 40 * s, cy + 4 * s), (cx - 40 * s, cy + 24 * s)], PINK)
    cv.poly([(cx + 40 * s, cy - 52 * s), (cx + 58 * s, cy - 40 * s),
             (cx + 58 * s, cy + 26 * s), (cx + 40 * s, cy + 26 * s)], PINK_D)
    cv.poly([(cx - 62 * s, cy + 22 * s), (cx + 40 * s, cy - 52 * s),
             (cx + 58 * s, cy - 40 * s), (cx + 40 * s, cy - 6 * s)], PINK)
    for dx, dy in ((-30, 2), (-6, -14), (18, -28)):            # sprinkles
        cv.line(cx + dx * s, cy + dy * s, cx + (dx + 9) * s,
                cy + (dy - 4) * s, 4.5 * s, YELLOW)
        cv.line(cx + (dx + 14) * s, cy + (dy + 6) * s, cx + (dx + 20) * s,
                cy + (dy - 2) * s, 4.5 * s, MILK_BL)
    cv.line(cx + 30 * s, cy - 58 * s, cx + 44 * s, cy - 76 * s, 4 * s,
            C("#5b3a1e"))
    cv.circle(cx + 28 * s, cy - 56 * s, 15 * s, CHERRY)
    cv.circle(cx + 23 * s, cy - 62 * s, 5 * s, WHITE, 220)


def milk_dealer(cv, cx, top):
    """Milk carton dealer: gable top, green visor, bow tie, dealing arms."""
    w, h = 118, 196
    cv.poly([(cx - w/2, top + 44), (cx - w/2, top + h), (cx + w/2, top + h),
             (cx + w/2, top + 44), (cx + 26, top), (cx - 26, top)], WHITE)
    cv.poly([(cx - w/2, top + 44), (cx - 26, top), (cx + 26, top),
             (cx + w/2, top + 44)], C("#e3f2f7"))
    cv.line(cx - 26, top, cx + 26, top, 7, MILK_BL)
    cv.rect(cx - w/2, top + h - 46, cx + w/2, top + h, MILK_BL)
    for dx, dy, r in ((-40, 158, 14), (42, 132, 11)):
        cv.circle(cx + dx, top + dy, r, INK, 215)              # cow spots
    # visor
    cv.ellipse(cx, top + 62, 58, 17, FELT_D)
    cv.ellipse(cx, top + 56, 44, 20, FELT)
    eyes(cv, cx, top + 92, 24, 15)
    mouth_o(cv, cx, top + 122, 9)
    # bow tie
    cv.poly([(cx, top + 140), (cx - 26, top + 128), (cx - 26, top + 152)], RED)
    cv.poly([(cx, top + 140), (cx + 26, top + 128), (cx + 26, top + 152)], RED)
    cv.circle(cx, top + 140, 8, C("#b51f2d"))
    # arms spread over the table, one holding a card (ink outline so the
    # white carton arms read against the pale fridge wall)
    cv.line(cx - w/2, top + 120, cx - 128, top + 176, 21, C("#9dbfca"))
    cv.line(cx + w/2, top + 120, cx + 128, top + 168, 21, C("#9dbfca"))
    cv.line(cx - w/2, top + 120, cx - 128, top + 176, 14, WHITE)
    cv.line(cx + w/2, top + 120, cx + 128, top + 168, 14, WHITE)
    cv.circle(cx - 130, top + 178, 12, WHITE)
    cv.circle(cx + 130, top + 170, 12, WHITE)
    card(cv, cx + 142, top + 158, 34, 48, 0.35, "spade")


def egg(cv, cx, cy, r, hat=None):
    cv.ellipse(cx, cy, r, r * 1.22, EGG)
    cv.ellipse(cx - r * 0.3, cy - r * 0.35, r * 0.42, r * 0.55, WHITE, 150)
    eyes(cv, cx, cy - r * 0.05, r * 0.38, r * 0.26)
    mouth_o(cv, cx, cy + r * 0.48, r * 0.16)
    if hat == "party":
        cv.poly([(cx - r * 0.55, cy - r * 1.02), (cx + r * 0.55, cy - r * 1.02),
                 (cx + r * 0.12, cy - r * 1.85)], PURPLE)
        cv.circle(cx + r * 0.12, cy - r * 1.88, r * 0.2, YELLOW)
    elif hat == "cap":
        cv.ellipse(cx, cy - r * 1.02, r * 0.95, r * 0.34, RED)
        cv.ellipse(cx + r * 0.8, cy - r * 0.92, r * 0.55, r * 0.16, C("#b51f2d"))


def jar(cv, cx, top, w, h, body, lid):
    cv.rrect(cx - w/2, top + 16, cx + w/2, top + h, 14, body)
    cv.rrect(cx - w/2 - 3, top, cx + w/2 + 3, top + 22, 8, lid)
    cv.rrect(cx - w/2 + 9, top + 30, cx - w/2 + 20, top + h - 14, 5, WHITE, 110)


def draw():
    cv = Canvas(CW, CH)

    # ---- dark kitchen -------------------------------------------------
    cv.vgrad(0, 0, CW - 1, CH - 1, NAVY_T, NAVY_B)
    for sx, sy, sr in ((70, 120, 3), (940, 90, 3), (60, 420, 2),
                       (965, 520, 2), (90, 760, 2), (950, 830, 3)):
        cv.circle(sx, sy, sr, WHITE, 90)
    cv.rect(0, 952, 1024, 1024, C("#0a0e20"))
    cv.ellipse(512, 978, 430, 34, GLOW, 46)                    # light spill

    # ---- fridge body --------------------------------------------------
    cv.rrect(138, 58, 892, 972, 42, C("#101c26"))              # drop shadow
    cv.rrect(128, 48, 882, 962, 42, FRAME)
    cv.rrect(128, 48, 882, 120, 42, FRAME_HI, 90)
    cv.rrect(168, 88, 842, 922, 30, ICE_B)
    cv.vgrad(168 * SS, 88 * SS, 842 * SS, 922 * SS, ICE_T, ICE_B)
    # inner side walls
    cv.poly([(168, 88), (206, 122), (206, 888), (168, 922)], C("#9dbfca"))
    cv.poly([(842, 88), (804, 122), (804, 888), (842, 922)], C("#7fa5b3"))
    cv.poly([(168, 88), (842, 88), (804, 122), (206, 122)], C("#b4d2dc"))

    # open door edge on the right, with jars in its racks
    cv.poly([(882, 70), (952, 118), (952, 906), (882, 952)], C("#3d5f6d"))
    cv.poly([(892, 108), (942, 142), (942, 872), (892, 910)], C("#c7dde5"))
    for ry in (300, 540, 780):
        cv.poly([(892, ry), (942, ry - 26), (942, ry - 8), (892, ry + 18)],
                SHELF_ED)
    jar(cv, 918, 196, 40, 84, RED, YELLOW)
    jar(cv, 918, 438, 40, 84, ORANGE, WHITE)
    jar(cv, 918, 678, 40, 84, PICKLE, RED)

    # ---- clock on the back wall: 3:00 ---------------------------------
    cv.circle(738, 196, 47, INK)
    cv.circle(738, 196, 41, WHITE)
    for a in range(12):
        ang = a * math.pi / 6
        cv.circle(738 + 33 * math.cos(ang), 196 + 33 * math.sin(ang),
                  3.2, INK)
    cv.line(738, 196, 766, 196, 8, INK)                        # hour hand at 3
    cv.line(738, 196, 738, 164, 6, RED)                        # minute at 12
    cv.circle(738, 196, 5, INK)

    # ---- top shelf: egg spectators + jam ------------------------------
    cv.rect(206, 330, 804, 346, SHELF)
    cv.rect(206, 346, 804, 354, SHELF_ED)
    cv.rrect(238, 288, 478, 332, 12, C("#d9b98c"))             # egg carton
    cv.rrect(238, 288, 478, 306, 10, C("#c7a474"))
    egg(cv, 292, 262, 34, hat="party")
    egg(cv, 362, 254, 37)
    egg(cv, 432, 262, 34, hat="cap")
    # cheese wedge spectator, leaning in
    cv.poly([(640, 332), (776, 332), (776, 252)], CHEESE)
    cv.poly([(640, 332), (776, 332), (776, 306), (676, 306)], C("#f4b942"))
    for hx, hy, hr in ((736, 292, 15), (700, 314, 10), (756, 318, 8)):
        cv.circle(hx, hy, hr, C("#e8a93c"))
    eyes(cv, 724, 282, 16, 11)

    # ---- hanging bulb + glow cone (behind the players) ----------------
    cv.line(512, 122, 512, 168, 6, INK)
    cv.rrect(496, 162, 528, 186, 6, INK)
    cv.poly([(512, 196), (252, 640), (772, 640)], GLOW, 68)
    cv.circle(512, 214, 74, GLOW, 60)
    cv.circle(512, 214, 46, GLOW, 90)
    cv.circle(512, 214, 30, BULB)
    cv.circle(502, 204, 10, WHITE)

    # ---- milk dealer behind the table ---------------------------------
    cv.ellipse(512, 566, 96, 20, INK, 60)
    milk_dealer(cv, 512, 352)

    # ---- back pickles ---------------------------------------------------
    pickle(cv, 372, 392, 168, 40, grin=True)
    pickle(cv, 652, 392, 168, 40, shades=True)

    # ---- poker table ----------------------------------------------------
    cv.rect(492, 640, 532, 716, WOOD_D)                        # pedestal
    cv.ellipse(512, 720, 96, 18, WOOD_D)
    cv.ellipse(512, 628, 292, 96, WOOD_D)
    cv.ellipse(512, 616, 292, 96, WOOD)
    cv.ellipse(512, 610, 268, 84, FELT)
    cv.ellipse(512, 606, 268, 80, FELT, 255)
    cv.arc(512, 610, 238, 68, 0, math.pi * 2, 4, C("#ffffff"), 70)
    cv.ellipse(512, 596, 170, 50, GLOW, 58)                    # bulb pool
    cv.ellipse(512, 588, 104, 34, GLOW, 66)                   # spotlight on pot

    # the pot + cards + chips on the felt
    cake_slice(cv, 512, 566, 1.0)
    card(cv, 372, 592, 46, 64, -0.28, "heart")
    card(cv, 414, 600, 46, 64, 0.12, "spade")
    card(cv, 612, 600, 46, 64, -0.12, "diamond")
    card(cv, 654, 592, 46, 64, 0.28, "club")
    card(cv, 452, 640, 46, 64, -0.18, "diamond")
    card(cv, 572, 640, 46, 64, 0.18, "heart")
    chips(cv, 318, 628, RED, 5)
    chips(cv, 706, 628, BLUE, 4)
    chips(cv, 424, 664, YELLOW, 3)
    chips(cv, 602, 664, RED, 3)
    chips(cv, 512, 656, BLUE, 2)
    # a chip caught mid-air, dropped when the door opened
    cv.ellipse(696, 548, 24, 8, YELLOW)
    cv.arc(696, 524, 30, 16, math.pi * 1.15, math.pi * 1.85, 4, WHITE, 160)
    cv.arc(696, 506, 40, 20, math.pi * 1.15, math.pi * 1.85, 4, WHITE, 100)
    # an ace fluttering down
    card(cv, 330, 500, 40, 56, 0.7, "spade")

    # ---- front pickles (bigger, flanking the table) -------------------
    pickle(cv, 262, 470, 232, 54)
    pickle(cv, 762, 470, 232, 54, grin=True)
    # front-left pickle hides an ace behind its back
    card(cv, 196, 640, 42, 58, -0.5, "heart")

    # ---- main shelf + bottom shelf life --------------------------------
    cv.rect(206, 724, 804, 740, SHELF)
    cv.rect(206, 740, 804, 748, SHELF_ED)
    # leftover tub peeking, carrot asleep, ketchup on guard duty
    cv.rrect(248, 806, 392, 892, 16, C("#8fc7d8"))
    cv.rrect(240, 788, 400, 814, 12, MILK_BL)
    eyes(cv, 320, 844, 26, 16)
    mouth_o(cv, 320, 872, 9)
    cv.poly([(498, 892), (542, 798), (578, 892)], ORANGE)     # carrot
    cv.line(536, 804, 520, 760, 10, PICKLE_D)
    cv.line(548, 800, 552, 754, 10, PICKLE)
    cv.line(558, 804, 582, 766, 10, PICKLE_D)
    cv.line(516, 852, 562, 846, 6, C("#c75b16"))
    cv.line(508, 874, 568, 868, 6, C("#c75b16"))
    eyes(cv, 538, 834, 14, 10, lid=0.7)
    for bx, by, br in ((596, 792, 9), (622, 764, 13), (654, 730, 18)):
        cv.circle(bx, by, br, WHITE, 120)                      # sleep bubbles
    jar(cv, 716, 772, 64, 120, RED, WHITE)                     # ketchup
    eyes(cv, 716, 838, 15, 10)
    cv.line(688, 852, 656, 824, 11, RED)                       # salute arm
    cv.rect(206, 892, 804, 908, SHELF)
    cv.rect(206, 908, 804, 916, SHELF_ED)

    # ---- cold mist + vignette ------------------------------------------
    for mx, my, mr in ((300, 700, 90), (720, 700, 90), (512, 880, 130)):
        cv.ellipse(mx, my, mr, mr * 0.32, WHITE, 36)
    cv.poly([(168, 88), (330, 88), (168, 300)], NAVY_B, 60)
    cv.poly([(842, 88), (680, 88), (842, 300)], NAVY_B, 60)
    cv.poly([(168, 922), (330, 922), (168, 740)], NAVY_B, 70)
    cv.poly([(842, 922), (680, 922), (842, 740)], NAVY_B, 70)
    # door light wedge from the right
    cv.poly([(842, 140), (842, 880), (560, 922), (700, 88)], C("#fff3c4"), 26)

    return cv


def downsample(cv):
    """Box-downsample SSxSS blocks to the final 1024x1024 RGB bytes."""
    out = bytearray(W * H * 3)
    src, sw = cv.buf, cv.w
    n = SS * SS
    for y in range(H):
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * sw + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += src[i]
                    g += src[i + 1]
                    b += src[i + 2]
            o = (y * W + x) * 3
            out[o] = r // n
            out[o + 1] = g // n
            out[o + 2] = b // n
    return bytes(out)


def write_png(path, rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    if len(sys.argv) > 1:
        out = sys.argv[1]
    elif os.path.isdir("/output") or os.access("/", os.W_OK):
        os.makedirs("/output", exist_ok=True)
        out = "/output/entry.png"
    else:
        out = "entry.png"
    size = write_png(out, downsample(draw()))
    print(f"wrote {out} {W}x{H} {size} bytes")


if __name__ == "__main__":
    main()
