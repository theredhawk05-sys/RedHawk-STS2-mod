"""Code-drawn art for RedHawkMod (layered PIL vectors, no generated pictures).
Run from anywhere:  python tools/gen_art.py [--sheet out.png]
Each card/power gets its own shape word; style = dark copy under bright strokes, white-hot core, colour at the edge.
Relics (ash piles) are kept from the first pass.
"""
import math, random, sys, os, zlib
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "RedHawkMod", "RedHawkMod", "images")
DARK = (20, 6, 6)
RED, ORANGE, GOLD, HOT = (217, 56, 30), (240, 120, 30), (255, 200, 80), (255, 250, 228)
S = 4  # supersample


class Cv:
    """Canvas in a 100-unit-high space; x runs 0..100*w/h. Everything is drawn at S x then downscaled."""
    def __init__(self, w, h, bg=None, seed=0):
        self.w, self.h = w, h
        self.k = h * S / 100.0
        self.im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
        self.rnd = random.Random(seed)
        if bg:
            self.bg(*bg)

    def P(self, p):
        return (p[0] * self.k, p[1] * self.k)

    def bg(self, top, bot, glow_at=(50, 55), glow=(120, 30, 20)):
        d = ImageDraw.Draw(self.im)
        W, H = self.im.size
        for y in range(H):
            t = y / H
            d.line([(0, y), (W, y)], fill=tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3)) + (255,))
        g = Image.new("RGBA", self.im.size, (0, 0, 0, 0))
        gd = ImageDraw.Draw(g)
        cx, cy = self.P(glow_at)
        for i in range(10, 0, -1):
            r = self.k * (14 + i * 6)
            gd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=glow + (int(14 * (11 - i) / 10 * 3),))
        self.im = Image.alpha_composite(self.im, g.filter(ImageFilter.GaussianBlur(self.k * 6)))

    def layer(self):
        return Image.new("RGBA", self.im.size, (0, 0, 0, 0))

    def poly(self, pts, col, dark=1.0):
        """Filled polygon; dark>0 draws a dark copy (fill + outline stroke of that many units) underneath."""
        pts = [self.P(p) for p in pts]
        if dark:
            l = self.layer(); d = ImageDraw.Draw(l)
            d.polygon(pts, fill=DARK + (215,))
            d.line(pts + [pts[0]], fill=DARK + (215,), width=max(1, int(dark * 2 * self.k)), joint="curve")
            self.im = Image.alpha_composite(self.im, l)
        l = self.layer(); ImageDraw.Draw(l).polygon(pts, fill=col + (255,))
        self.im = Image.alpha_composite(self.im, l)

    def line(self, a, b, w, col, dark=1.2):
        a, b = self.P(a), self.P(b)
        if dark:
            l = self.layer(); ImageDraw.Draw(l).line([a, b], fill=DARK + (215,), width=int((w + dark * 2) * self.k))
            self.im = Image.alpha_composite(self.im, l)
        l = self.layer(); ImageDraw.Draw(l).line([a, b], fill=col + (255,), width=max(1, int(w * self.k)))
        self.im = Image.alpha_composite(self.im, l)

    def circle(self, c, r, col, dark=0):
        cx, cy = self.P(c); rr = r * self.k
        if dark:
            l = self.layer(); ImageDraw.Draw(l).ellipse([cx - rr - dark * self.k, cy - rr - dark * self.k, cx + rr + dark * self.k, cy + rr + dark * self.k], fill=DARK + (215,))
            self.im = Image.alpha_composite(self.im, l)
        l = self.layer(); ImageDraw.Draw(l).ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=col + (255,))
        self.im = Image.alpha_composite(self.im, l)

    def ring(self, c, r, w, col, a0=0, a1=360, squash=1.0, dark=1.0):
        pts = [(c[0] + math.cos(math.radians(a)) * r, c[1] + math.sin(math.radians(a)) * r * squash)
               for a in [a0 + (a1 - a0) * i / 60 for i in range(61)]]
        for i in range(len(pts) - 1):
            pass
        if dark:
            l = self.layer(); d = ImageDraw.Draw(l)
            d.line([self.P(p) for p in pts], fill=DARK + (215,), width=int((w + dark * 2) * self.k), joint="curve")
            self.im = Image.alpha_composite(self.im, l)
        l = self.layer(); ImageDraw.Draw(l).line([self.P(p) for p in pts], fill=col + (255,), width=max(1, int(w * self.k)), joint="curve")
        self.im = Image.alpha_composite(self.im, l)

    def glow(self, c, r, col, a=150):
        l = self.layer(); cx, cy = self.P(c); rr = r * self.k
        ImageDraw.Draw(l).ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=col + (a,))
        self.im = Image.alpha_composite(self.im, l.filter(ImageFilter.GaussianBlur(rr * .45)))

    def out(self):
        return self.im.resize((self.w, self.h), Image.LANCZOS)


# ---------------------------------------------------------------- shape helpers (100-unit space)
def rot(p, c, a):
    ca, sa = math.cos(a), math.sin(a)
    x, y = p[0] - c[0], p[1] - c[1]
    return (c[0] + x * ca - y * sa, c[1] + x * sa + y * ca)


def teardrop(c, r, tail, ang, wob=0.0, seed=0):
    """Round head at c (heading along +ang), tail trailing behind it. Slightly uneven."""
    rnd = random.Random(seed)
    pts = []
    for i in range(0, 21):
        a = -math.pi / 2 + math.pi * i / 20
        pts.append((c[0] + math.cos(a) * r, c[1] + math.sin(a) * r * (1 + .06 * math.sin(i + seed))))
    for k in (.25, .5, .75):
        pts.append((c[0] - tail * k, c[1] + r * (1 - k) ** .8 * (1 + rnd.uniform(-wob, wob))))
    pts.append((c[0] - tail, c[1]))
    for k in (.75, .5, .25):
        pts.append((c[0] - tail * k, c[1] - r * (1 - k) ** .8 * (1 + rnd.uniform(-wob, wob))))
    return [rot(p, c, ang) for p in pts]


def flame(cv, c, h, w, ang=-math.pi / 2, seed=0, layers=True):
    """Upright flame (tip along ang) built from stacked teardrops: red edge, orange, gold, white-hot core."""
    specs = [(RED, 1.0), (ORANGE, .78), (GOLD, .55), (HOT, .3)] if layers else [(ORANGE, 1.0)]
    for i, (col, s) in enumerate(specs):
        base = (c[0] - math.cos(ang) * h * (1 - s) * .15, c[1] - math.sin(ang) * h * (1 - s) * .15)
        pts = teardrop(base, w * s, h * s * .95, ang + math.pi, wob=.25, seed=seed + i)
        cv.poly(pts, col, dark=1.0 if i == 0 else 0)


def spark_star(cv, c, ln, sh, ang, col, dark=True):
    for i in range(8):
        a = ang + i * math.pi / 4 + (.07 if i % 2 else -.05)
        L = (ln if i % 2 == 0 else sh) * (1 + .12 * math.sin(i * 1.7)); w = 4.5 if i % 2 == 0 else 2.6
        pts = [(c[0] + math.cos(a) * L, c[1] + math.sin(a) * L),
               (c[0] + math.cos(a + math.pi / 2) * w, c[1] + math.sin(a + math.pi / 2) * w),
               (c[0] + math.cos(a - math.pi / 2) * w, c[1] + math.sin(a - math.pi / 2) * w)]
        cv.poly(pts, col, dark=1.0 if dark else 0)


def embers(cv, rnd, n, box, rmax=1.6):
    for _ in range(n):
        x, y = rnd.uniform(box[0], box[2]), rnd.uniform(box[1], box[3])
        r = rnd.uniform(.5, rmax)
        cv.circle((x, y), r, (255, rnd.randint(150, 215), 70), dark=.7)


def feather_wing(cv, root, side, length, rot0, n=6, seed=0, cols=(RED, ORANGE, GOLD)):
    """One fanned fire wing: n broad torn feathers radiating from the shoulder, asymmetric lengths."""
    for pass_i, col in enumerate(cols):
        sc = 1 - pass_i * .2
        for i in range(n):
            ang = -math.pi / 2 + side * (.25 + 1.2 * i / (n - 1)) + rot0
            ln = length * (1 - .08 * i) * (1 + .1 * math.sin(i * 2.3 + seed)) * sc
            tip = (root[0] + math.cos(ang) * ln, root[1] + math.sin(ang) * ln)
            base = (root[0] + math.cos(ang) * ln * .12, root[1] + math.sin(ang) * ln * .12)
            pts = teardrop(base, 5.2 * sc + (n - i) * .35, ln * .88, ang + math.pi, wob=.3, seed=seed + i + pass_i)
            # round base near the shoulder, flame-pointed tip outward
            cv.poly(pts, col, dark=1.0 if pass_i == 0 else 0)
    cv.circle(root, 3.2, HOT, dark=1.0)


WINGS = os.path.join(ROOT, "character")


def wings(cv, name, cx, cy, width):
    """Paste the physical feathered wings (images/character/wings_*.png, user-supplied art) centred at (cx,cy), width in units."""
    im = Image.open(os.path.join(WINGS, name + ".png")).convert("RGBA")
    w = int(width * cv.k); h = int(im.height * w / im.width)
    im = im.resize((w, h), Image.LANCZOS)
    x, y = cv.P((cx, cy))
    cv.im.alpha_composite(im, (int(x - w / 2), int(y - h / 2)))


# ---------------------------------------------------------------- cards (250x190 base; coordinates in 100-high units, width 131.6)
def card_fireball(cv):
    cv.glow((70, 52), 40, RED, 170)
    ang = math.radians(24)   # head heads down-right toward the target, tail streams back up-left
    for i, (col, r, t) in enumerate([(RED, 22, 78), (ORANGE, 17, 62), (GOLD, 12, 44), (HOT, 6, 24)]):
        pts = teardrop((92, 50 + i * 0.3), r, t, ang, wob=.2, seed=i)
        cv.poly(pts, col, dark=1.2 if i == 0 else 0)
    embers(cv, cv.rnd, 12, (8, 50, 80, 90))


def card_flame_shield(cv):
    cv.glow((66, 56), 45, RED, 150)
    for i, (col, w, off) in enumerate([(RED, 9, 0), (ORANGE, 6.5, 1.5), (GOLD, 3.5, 2.5), (HOT, 1.4, 3)]):
        cv.ring((66, 82), 46 - off, w, col, a0=188, a1=352, squash=1.0, dark=1.2 if i == 0 else 0)
    for i in range(7):  # flames licking the dome rim
        a = math.radians(200 + i * 22)
        p = (66 + math.cos(a) * 46, 82 + math.sin(a) * 46)
        flame(cv, p, 14 + (i % 3) * 3, 3.6, ang=a, seed=i, layers=False)
    cv.poly([(66, 72), (82, 60), (82, 82), (66, 92), (50, 82), (50, 60)], (60, 24, 24), dark=1.2)  # core crest
    flame(cv, (66, 84), 20, 6.5, seed=3)


def card_ignite(cv):
    cv.glow((66, 64), 30, ORANGE, 140)
    spark_star(cv, (66, 44), 28, 15, .3, (255, 214, 120))
    spark_star(cv, (66, 44), 15, 8, .3, HOT, dark=False)
    flame(cv, (66, 94), 40, 9, seed=5)
    cv.line((44, 96), (88, 96), 3, (90, 40, 30), dark=1.0)
    embers(cv, cv.rnd, 10, (30, 8, 100, 60), 1.3)


def card_talon_dash(cv):
    cv.glow((66, 52), 40, (140, 40, 20), 130)
    for i, (dx, col) in enumerate([(-22, RED), (0, ORANGE), (22, GOLD)]):
        a = (dx + 40, 6 + i * 2); b = (dx + 100, 96 - i * 2)
        for (w, c2, dk) in [(15 - i, col, 1.5), (8, tuple(min(255, v + 30) for v in col), 0), (3, HOT, 0)]:
            n = 22; pts_top, pts_bot = [], []
            for j in range(n + 1):
                t = j / n; x = a[0] + (b[0] - a[0]) * t; y = a[1] + (b[1] - a[1]) * t
                th = w * math.sin(math.pi * t) ** .8 * (1 - .4 * t)
                pts_top.append((x + th * .6, y - th * .3)); pts_bot.append((x - th * .6, y + th * .3))
            cv.poly(pts_top + pts_bot[::-1], c2, dark=dk)
    embers(cv, cv.rnd, 10, (10, 50, 120, 95), 1.4)


def card_flame_orbs(cv):
    cv.glow((66, 52), 45, RED, 130)
    for i, (x, y, r) in enumerate([(30, 66, 15), (68, 38, 21), (104, 70, 12)]):
        cv.glow((x, y), r * 1.9, RED, 150)
        cv.circle((x, y), r + 2, DARK)
        for col, s in [(RED, 1), (ORANGE, .8), (GOLD, .58), (HOT, .32)]:
            cv.circle((x, y), r * s, col)
        for j in range(4):  # little flame tongues off each orb, each its own angle
            a = -math.pi / 2 + (j - 1.5) * .5 + .3 * math.sin(i + j)
            flame(cv, (x + math.cos(a) * r * .8, y + math.sin(a) * r * .8), r * .9, r * .27, ang=a, seed=i * 5 + j, layers=False)
    embers(cv, cv.rnd, 8, (10, 5, 125, 95), 1.2)


def card_shockwave(cv):
    cv.glow((66, 72), 50, RED, 130)
    for i, (r, w, col) in enumerate([(14, 7, HOT), (28, 8, GOLD), (44, 9, ORANGE), (62, 10, RED)]):
        cv.ring((66, 72), r, w, col, squash=.42, a0=0, a1=360, dark=1.3)
    for i in range(9):  # cracks radiating along the ground, uneven
        a = math.radians(-8 + i * 22.5 + (i % 3) * 3)
        r0, r1 = 8 + (i % 2) * 6, 56 + (i % 4) * 8
        p0 = (66 + math.cos(a) * r0, 72 + math.sin(a) * r0 * .42); p1 = (66 + math.cos(a) * r1, 72 + math.sin(a) * r1 * .42)
        cv.line(p0, p1, 1.6, HOT if i % 2 else GOLD, dark=1.0)
    flame(cv, (66, 72), 34, 8, seed=2)


def card_fire_wings(cv):
    cv.glow((66, 52), 50, RED, 150)
    wings(cv, "wings_spread", 66, 52, 122)
    for i in range(7):  # fire licking along the trailing edge
        flame(cv, (30 + i * 12, 82 + (i % 2) * 3), 14 + (i % 3) * 4, 3.4, seed=i, layers=False)
    embers(cv, cv.rnd, 12, (10, 10, 125, 90), 1.4)


def card_detonate(cv):
    cv.glow((66, 52), 55, RED, 190)
    cv.circle((66, 52), 36, DARK)
    for col, r in [(RED, 34), (ORANGE, 27), (GOLD, 19), (HOT, 10)]:
        pts = [(66 + math.cos(a) * r * (1 + .17 * math.sin(a * 5 + r)), 52 + math.sin(a) * r * (1 + .17 * math.sin(a * 5 + r)))
               for a in [math.tau * i / 40 for i in range(40)]]
        cv.poly(pts, col, dark=0)
    spark_star(cv, (66, 52), 62, 38, .1, (255, 214, 120))
    spark_star(cv, (66, 52), 40, 24, .1, HOT, dark=False)
    for i in range(14):  # shrapnel
        a = i * .46 + .2 * math.sin(i); d = 40 + (i % 5) * 7
        cv.poly([(66 + math.cos(a) * d * 1.3, 52 + math.sin(a) * d * .9),
                 (66 + math.cos(a + 2.4) * 2.4 + math.cos(a) * d, 52 + math.sin(a + 2.4) * 2.4 + math.sin(a) * d * .7),
                 (66 + math.cos(a - 2.4) * 2.4 + math.cos(a) * d, 52 + math.sin(a - 2.4) * 2.4 + math.sin(a) * d * .7)], ORANGE)


def card_fan_the_flames(cv):
    cv.glow((84, 70), 38, RED, 150)
    flame(cv, (86, 94), 56, 13, ang=-math.pi / 2 + .25, seed=7)       # flame leaning away from the wind
    flame(cv, (104, 94), 32, 8, ang=-math.pi / 2 + .35, seed=9)
    for i, y in enumerate([30, 48, 66]):                                  # wind streaks: curling swooshes from the left
        pts = []
        for j in range(30):
            t = j / 29; pts.append((6 + 62 * t, y + 9 * math.sin(t * 5 + i) - 14 * t * t))
        pts_b = [(x, yy + 4) for (x, yy) in pts[::-1]]
        cv.poly(pts + pts_b, (255, 220, 170) if i != 1 else (255, 244, 220), dark=1.0)
    embers(cv, cv.rnd, 10, (60, 10, 128, 80), 1.3)


def card_dive(cv):
    cv.glow((84, 78), 40, RED, 150)
    # diagonal streak: tapered band from top-left to impact bottom-right, with a hawk-head spearpoint
    a, b = (-6, 2), (88, 84)
    for w, col, dk in [(26, RED, 1.5), (18, ORANGE, 0), (10, GOLD, 0), (4, HOT, 0)]:
        n = 24; top, bot = [], []
        for j in range(n + 1):
            t = j / n; x = a[0] + (b[0] - a[0]) * t; y = a[1] + (b[1] - a[1]) * t
            th = w * (t ** .7) * (1 - .15 * t)
            top.append((x + th * .55, y - th * .45)); bot.append((x - th * .55, y + th * .45))
        cv.poly(top + bot[::-1], col, dark=dk)
    for i in range(5):
        y0 = 18 + i * 14
        cv.line((18 + i * 12, y0 + 18), (50 + i * 12, y0 + 40), 1.5, (255, 220, 170), dark=.8)
    spark_star(cv, (92, 86), 30, 17, .6, (255, 214, 120))
    spark_star(cv, (92, 86), 16, 9, .6, HOT, dark=False)
    cv.ring((92, 94), 22, 4, ORANGE, squash=.4, dark=1.0)


def card_wings_form(cv):
    cv.glow((66, 52), 50, RED, 150)
    cv.ring((66, 54), 42, 3, GOLD, dark=1.0)                   # halo behind the form
    wings(cv, "wings_spread", 66, 56, 112)
    cv.poly([(66, 30), (77, 54), (66, 92), (55, 54)], (60, 22, 20), dark=1.2)
    cv.poly([(66, 42), (72, 56), (66, 80), (60, 56)], ORANGE, dark=0)
    cv.circle((66, 32), 6.5, GOLD, dark=1.0)
    cv.poly([(66, 30), (74, 35), (66, 44)], HOT, dark=0)  # beak
    cv.glow((66, 56), 12, HOT, 170)


# ---------------------------------------------------------------- batch 1 cards (one distinct shape each)
def ball(cv, c, r, seed=0):
    cv.glow(c, r * 1.9, RED, 150)
    cv.circle(c, r + 1.5, DARK)
    for col, s in [(RED, 1), (ORANGE, .78), (GOLD, .55), (HOT, .3)]:
        cv.circle(c, r * s, col)


def card_cinder_toss(cv):
    cv.glow((66, 55), 45, RED, 120)
    pts = [(10 + 100 * t, 78 - 150 * t * (1 - t) * 1.1) for t in [i / 24 for i in range(25)]]   # lobbed arc
    for a, b in zip(pts[:-1:2], pts[1::2]):
        cv.line(a, b, 2.2, (255, 214, 120), dark=.8)
    ball(cv, (112, 78), 11)
    flame(cv, (16, 80), 22, 5, seed=2, layers=False)
    embers(cv, cv.rnd, 12, (20, 40, 118, 92), 1.3)


def card_spark_volley(cv):
    cv.glow((66, 52), 45, RED, 120)
    for i, y in enumerate([34, 66]):
        cv.poly([(14, y - 3), (92, y), (14, y + 3)], ORANGE if i else GOLD, dark=1.0)
        cv.poly([(14, y - 1.2), (92, y), (14, y + 1.2)], HOT, dark=0)
        spark_star(cv, (100, y), 16, 9, .4 + i, (255, 214, 120))
        spark_star(cv, (100, y), 8, 5, .4 + i, HOT, dark=False)
    embers(cv, cv.rnd, 10, (30, 20, 120, 80), 1.2)


def card_smolder(cv):
    cv.glow((66, 80), 40, RED, 150)
    for i, (x, y, r) in enumerate([(46, 84, 11), (68, 86, 13), (90, 84, 10), (57, 76, 9), (79, 76, 9)]):
        cv.circle((x, y), r, (46, 36, 36), dark=1.0)
        cv.glow((x, y + 2), r * .9, ORANGE, 150 if i % 2 else 90)
    for k, x0 in enumerate([52, 68, 84]):                            # thin smoke wisps
        pts = [(x0 + 5 * math.sin(t * 5 + k), 66 - t * 54) for t in [i / 20 for i in range(21)]]
        for a, b in zip(pts[:-1], pts[1:]):
            cv.line(a, b, 2.4 - k * .3, (150, 140, 138), dark=.6)
    cv.circle((68, 70), 3, GOLD, dark=.6)


def card_kindle(cv):
    cv.glow((66, 70), 40, ORANGE, 140)
    cv.line((34, 90), (96, 62), 6, (92, 58, 36), dark=1.2)          # crossed kindling sticks
    cv.line((98, 90), (36, 62), 6, (110, 70, 40), dark=1.2)
    flame(cv, (66, 78), 40, 9, seed=11)
    embers(cv, cv.rnd, 8, (44, 10, 90, 50), 1.1)


def card_swoop(cv):
    cv.glow((66, 56), 45, RED, 120)
    for w, col, dk in [(14, RED, 1.4), (9, ORANGE, 0), (5, GOLD, 0), (1.6, HOT, 0)]:
        top, bot = [], []
        for j in range(31):                                           # crescent: dive in from upper-left, pull up to the right
            t = j / 30; x = 6 + 120 * t; y = 18 + 64 * math.sin(math.pi * t) ** .9 * (1 - .15 * t) + 8 * t
            th = w * math.sin(math.pi * t) ** .6
            top.append((x, y - th * .5)); bot.append((x, y + th * .5))
        cv.poly(top + bot[::-1], col, dark=dk)
    for k in range(3):
        cv.line((104 + k * 5, 30 + k * 6), (126, 20 + k * 6), 1.6, (255, 220, 170), dark=.8)


def card_feather_dart(cv):
    cv.glow((70, 52), 40, ORANGE, 120)
    a = math.radians(-24)
    pts = []
    for i in range(0, 21):
        t = i / 20; w = 9 * math.sin(math.pi * t) ** .8
        pts.append(rot((18 + 100 * t, 52 - w), (66, 52), a))
    for i in range(20, -1, -1):
        t = i / 20; w = 9 * math.sin(math.pi * t) ** .8
        pts.append(rot((18 + 100 * t, 52 + w * .8), (66, 52), a))
    cv.poly(pts, ORANGE, dark=1.2)
    cv.line(rot((14, 52), (66, 52), a), rot((118, 52), (66, 52), a), 1.6, HOT, dark=0)
    flame(cv, rot((116, 52), (66, 52), a), 20, 5, ang=a, seed=3, layers=False)
    embers(cv, cv.rnd, 8, (14, 56, 70, 92), 1.1)


def card_updraft(cv):
    cv.glow((66, 60), 45, ORANGE, 120)
    for i, (x, y, s, col) in enumerate([(36, 62, .8, ORANGE), (66, 44, 1.15, GOLD), (96, 62, .8, ORANGE)]):
        for k in range(3):
            yy = y + k * 15 * s
            cv.poly([(x, yy - 14 * s), (x + 20 * s, yy + 2 * s), (x + 20 * s, yy + 10 * s), (x, yy - 6 * s),
                     (x - 20 * s, yy + 10 * s), (x - 20 * s, yy + 2 * s)], col if k == 0 else RED, dark=1.0)
    flame(cv, (66, 100), 24, 6, seed=4, layers=False)
    embers(cv, cv.rnd, 10, (20, 6, 112, 50), 1.2)


def card_wing_guard(cv):
    cv.glow((66, 54), 48, RED, 140)
    wings(cv, "wings_spread", 66, 54, 112)
    cv.poly([(66, 22), (92, 34), (88, 66), (66, 90), (44, 66), (40, 34)], (60, 24, 24), dark=1.4)   # shield over the wings
    cv.poly([(66, 30), (84, 39), (81, 63), (66, 80), (51, 63), (48, 39)], ORANGE, dark=0)
    cv.poly([(66, 38), (76, 44), (74, 60), (66, 70), (58, 60), (56, 44)], GOLD, dark=0)


def card_searing_counter(cv):
    cv.glow((66, 56), 45, RED, 130)
    for i, (col, w) in enumerate([(RED, 7), (ORANGE, 4.5), (HOT, 1.8)]):
        cv.ring((66, 52), 36, w, col, a0=-50, a1=230, dark=1.2 if i == 0 else 0)      # flame ring, open at the lower right
    cv.line((126, 98), (88, 72), 4, (210, 210, 220), dark=1.2)                           # bullet burned out of the air
    cv.poly([(86, 70), (76, 60), (90, 62)], (230, 230, 240), dark=1.0)
    spark_star(cv, (80, 62), 22, 12, .5, (255, 214, 120))
    spark_star(cv, (80, 62), 10, 6, .5, HOT, dark=False)
    flame(cv, (40, 76), 22, 6, seed=2, layers=False)


def card_flame_screen(cv):
    cv.glow((66, 56), 50, RED, 150)
    cv.line((10, 96), (122, 96), 4, (90, 40, 30), dark=1.0)
    for i, x in enumerate([14, 32, 50, 66, 82, 100, 118]):
        flame(cv, (x, 96), 62 - abs(i - 3) * 8, 9 - abs(i - 3) * .6, ang=-math.pi / 2 + (i - 3) * .04, seed=i, layers=True)
    embers(cv, cv.rnd, 10, (10, 10, 122, 60), 1.2)


def card_cinder_wall(cv):
    cv.glow((66, 58), 48, RED, 120)
    rows = [(22, 0), (46, 1), (70, 0)]
    for y, off in rows:
        for k in range(-1, 4):
            x0 = 6 + k * 40 + off * 20
            cv.poly([(x0, y), (x0 + 38, y), (x0 + 38, y + 21), (x0, y + 21)], (84, 40, 34), dark=1.2)
            cv.poly([(x0 + 3, y + 3), (x0 + 35, y + 3), (x0 + 35, y + 18), (x0 + 3, y + 18)], (120, 58, 40), dark=0)
    for (x, y) in [(46, 44), (86, 44), (26, 68), (66, 68), (106, 68), (66, 22), (106, 22)]:
        cv.glow((x, y), 7, ORANGE, 190)
    embers(cv, cv.rnd, 10, (10, 6, 122, 96), 1.2)


def card_slow_fireball(cv):
    cv.glow((66, 54), 50, RED, 160)
    ball(cv, (66, 54), 26)
    for r, a0 in [(38, 20), (47, 100)]:                                                     # slow rings = patience
        cv.ring((66, 54), r, 3, GOLD, a0=a0, a1=a0 + 250, dark=1.0)
    cv.line((66, 54), (66, 36), 3, DARK, dark=0)                                           # clock hand
    cv.line((66, 54), (78, 60), 3, DARK, dark=0)
    embers(cv, cv.rnd, 8, (10, 6, 122, 98), 1.1)


def card_banked_strike(cv):
    cv.glow((66, 52), 45, ORANGE, 130)
    pts = []
    for i in range(19):                                                                     # coiled spring
        pts.append((20 + i * 3.4, 54 + (14 if i % 2 else -14)))
    for a, b in zip(pts[:-1], pts[1:]):
        cv.line(a, b, 3.2, GOLD if pts.index(a) % 4 else ORANGE, dark=1.1)
    cv.poly([(84, 28), (122, 54), (84, 80), (92, 54)], (214, 214, 224), dark=1.4)           # blade held back, ready
    cv.poly([(92, 40), (112, 54), (92, 68), (96, 54)], HOT, dark=0)
    embers(cv, cv.rnd, 8, (16, 20, 70, 90), 1.1)


def card_sit_still(cv):
    cv.glow((66, 56), 45, ORANGE, 130)
    cv.ring((66, 52), 42, 3, GOLD, dark=1.0)
    cv.circle((66, 30), 9, (60, 28, 24), dark=1.2)                                          # head
    cv.poly([(66, 40), (92, 80), (40, 80)], (60, 28, 24), dark=1.3)                           # crossed-leg body
    cv.poly([(66, 46), (82, 76), (50, 76)], ORANGE, dark=0)
    cv.poly([(34, 84), (98, 84), (92, 92), (40, 92)], (60, 28, 24), dark=1.2)
    flame(cv, (66, 16), 18, 4.5, seed=6, layers=False)
    embers(cv, cv.rnd, 6, (26, 8, 106, 80), 1.0)


def card_scan_strike(cv):
    cv.glow((66, 52), 45, RED, 120)
    cv.ring((66, 52), 34, 3, GOLD, dark=1.0)
    cv.ring((66, 52), 18, 2.2, ORANGE, dark=.8)
    for x0, y0, x1, y1 in [(66, 8, 66, 28), (66, 76, 66, 96), (14, 52, 36, 52), (96, 52, 118, 52)]:
        cv.line((x0, y0), (x1, y1), 3, GOLD, dark=1.0)
    cv.line((12, 94), (118, 12), 5, (230, 230, 240), dark=1.4)                              # the strike
    cv.line((12, 94), (118, 12), 1.6, HOT, dark=0)
    cv.circle((66, 52), 4, RED, dark=1.0)


def card_gem_smash(cv):
    cv.glow((66, 54), 48, (120, 60, 160), 150)
    cv.poly([(66, 14), (100, 36), (92, 74), (66, 92), (40, 74), (32, 36)], (110, 70, 150), dark=1.4)
    cv.poly([(66, 14), (100, 36), (66, 50), (32, 36)], (170, 130, 210), dark=0)
    cv.poly([(66, 50), (100, 36), (92, 74)], (90, 54, 130), dark=0)
    for a, b in [((66, 14), (72, 40)), ((72, 40), (60, 58)), ((60, 58), (70, 90))]:           # crack
        cv.line(a, b, 2.4, HOT, dark=.9)
    for i in range(10):
        a = i * 0.63; d = 44 + (i % 4) * 8
        cv.poly([(66 + math.cos(a) * d, 54 + math.sin(a) * d * .8),
                 (66 + math.cos(a + .25) * (d + 9), 54 + math.sin(a + .25) * (d + 9) * .8),
                 (66 + math.cos(a - .25) * (d + 9), 54 + math.sin(a - .25) * (d + 9) * .8)], (190, 150, 230))
    spark_star(cv, (66, 54), 20, 11, .2, (255, 214, 120), dark=False)


def card_threat_check(cv):
    cv.glow((50, 62), 45, (30, 100, 90), 130)
    for r in (16, 30, 44):
        cv.ring((50, 82), r, 2, (110, 200, 170), a0=180, a1=360, dark=.8)                   # radar arcs
    cv.poly([(50, 82), (50 + 46 * math.cos(math.radians(-62)), 82 + 46 * math.sin(math.radians(-62))),
             (50 + 46 * math.cos(math.radians(-100)), 82 + 46 * math.sin(math.radians(-100)))], (60, 150, 130), dark=0)
    for i, h in enumerate([8, 18, 30, 44, 58]):                                             # F..A threat bars, rising
        x = 86 + i * 9
        cv.poly([(x, 94), (x + 7, 94), (x + 7, 94 - h), (x, 94 - h)], [GOLD, GOLD, ORANGE, ORANGE, RED][i], dark=1.0)
    cv.circle((40, 56), 3.4, RED, dark=.8)
    cv.circle((62, 68), 2.6, ORANGE, dark=.6)


# ---------------------------------------------------------------- batch 2 cards (one distinct shape each)
def wavy(cv, p0, p1, amp, freq, w, col, ph=0.0, dark=.8, n=24):
    pts = []
    for i in range(n + 1):
        t = i / n
        pts.append((p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t + amp * math.sin(freq * t * math.pi * 2 + ph)))
    for a, b in zip(pts[:-1], pts[1:]):
        cv.line(a, b, w, col, dark=dark)


def card_wildfire(cv):                                  # one big flame seeding smaller ones along the ground
    cv.glow((66, 62), 50, RED, 150)
    cv.line((6, 92), (126, 92), 3, (80, 40, 30), dark=1.0)
    flame(cv, (66, 92), 62, 14, seed=1)
    for i, (x, h) in enumerate([(24, 30), (44, 40), (90, 38), (110, 26)]):
        flame(cv, (x, 92), h, 7 - i % 2, ang=-math.pi / 2 + (-.15 if x < 66 else .15), seed=3 + i, layers=False)
    for x, y in [(34, 36), (96, 30), (116, 56)]:
        spark_star(cv, (x, y), 9, 5, .3, (255, 214, 120))
    embers(cv, cv.rnd, 10, (10, 20, 122, 80), 1.3)


def card_scorching_ray(cv):                             # long beam ending in a target ring
    cv.glow((84, 52), 46, RED, 150)
    for w, col, dk in [(11, RED, 1.2), (7, ORANGE, 0), (4, GOLD, 0), (1.6, HOT, 0)]:
        cv.poly([(6, 52 - w * .15), (92, 52 - w), (92, 52 + w), (6, 52 + w * .15)], col, dark=dk)
    for r, w, col in [(24, 5, RED), (14, 3.4, ORANGE)]:
        cv.ring((98, 52), r, w, col, dark=1.0)
    cv.circle((98, 52), 6, HOT, dark=.8)
    spark_star(cv, (98, 52), 20, 10, .2, (255, 214, 120), dark=False)


def card_backdraft(cv):                                 # flame bursts out of a door frame
    cv.glow((84, 54), 50, RED, 160)
    cv.poly([(10, 12), (40, 12), (40, 92), (10, 92)], (46, 30, 28), dark=1.4)
    cv.poly([(16, 20), (34, 20), (34, 92), (16, 92)], (18, 8, 8), dark=0)
    for i, (y, h) in enumerate([(30, 70), (52, 96), (72, 76)]):
        flame(cv, (36, y), h, 11 - i, ang=0.0 + (i - 1) * .12, seed=i, layers=True)
    embers(cv, cv.rnd, 12, (50, 12, 126, 92), 1.4)


def card_ember_storm(cv):                               # a spiral of embers and three small flames
    cv.glow((66, 52), 50, RED, 140)
    pts = []
    for i in range(70):
        t = i / 69; a = t * 5.2 * math.pi; r = 4 + 40 * t
        pts.append((66 + math.cos(a) * r * 1.35, 52 + math.sin(a) * r * .9, t))
    for i, (x, y, t) in enumerate(pts):
        if i % 2 == 0:
            cv.circle((x, y), 1 + 3.2 * t, [GOLD, ORANGE, RED][i % 3], dark=.8)
    for x, y in [(30, 78), (66, 52), (106, 30)]:
        flame(cv, (x, y + 8), 24, 6, seed=int(x), layers=False)
    cv.circle((66, 52), 4, HOT)


def card_heat_haze(cv):                                 # shimmering wavy air over a small flame
    cv.glow((66, 74), 40, RED, 150)
    flame(cv, (66, 92), 38, 10, seed=5)
    for i, y in enumerate([28, 40, 52, 64]):
        wavy(cv, (18, y), (114, y), 3.4, 3 + i % 2, 2.4, [(255, 214, 120), (240, 170, 90)][i % 2], ph=i * 1.3, dark=.7)


def card_slow_roast(cv):                                # a roasting spit over low coals
    cv.glow((66, 80), 44, RED, 150)
    cv.line((10, 48), (122, 48), 3.2, (150, 140, 130), dark=1.0)
    cv.circle((66, 46), 17, (150, 76, 40), dark=1.2)
    cv.circle((60, 40), 8, (190, 110, 60))
    for x in [34, 52, 70, 88, 100]:
        flame(cv, (x, 94), 22 + (x % 7) * 2, 6, seed=x, layers=False)
    for x, y, r in [(40, 92, 6), (66, 94, 7), (92, 92, 6)]:
        cv.circle((x, y), r, (50, 30, 28), dark=.8)
    cv.line((124, 48), (130, 38), 3, (150, 140, 130), dark=1.0)


def card_lingering_flame(cv):                           # a candle flame that is still going
    cv.glow((66, 40), 40, ORANGE, 150)
    cv.poly([(52, 56), (80, 56), (82, 96), (50, 96)], (210, 200, 180), dark=1.4)
    cv.poly([(52, 56), (62, 56), (62, 96), (50, 96)], (170, 160, 142), dark=0)
    cv.line((66, 56), (66, 46), 1.8, (40, 30, 30), dark=.6)
    flame(cv, (66, 48), 46, 9, seed=7)
    cv.circle((82, 80), 3.4, (230, 220, 200), dark=.8)       # wax drip
    for r, a in [(30, 110), (20, 150)]:
        cv.glow((66, 30), r, GOLD, a)


def card_conflagration(cv):                             # a pyre of crossed logs with towering flames
    cv.glow((66, 56), 56, RED, 170)
    cv.line((22, 94), (112, 74), 7, (96, 58, 36), dark=1.2)
    cv.line((110, 94), (24, 74), 7, (116, 68, 40), dark=1.2)
    for i, (x, h, w) in enumerate([(30, 56, 11), (48, 84, 14), (68, 98, 17), (88, 80, 14), (106, 54, 11)]):
        flame(cv, (x, 86), h, w, ang=-math.pi / 2 + (i - 2) * .06, seed=i, layers=True)
    for x, y in [(40, 14), (96, 20), (118, 40)]:
        spark_star(cv, (x, y), 10, 6, .4, (255, 214, 120))
    embers(cv, cv.rnd, 12, (10, 4, 122, 50), 1.4)


def card_meltdown(cv):                                  # a slumping molten orb dripping onto the floor
    cv.glow((66, 56), 50, RED, 170)
    cv.circle((66, 42), 28, RED, dark=1.4)
    cv.circle((66, 42), 22, ORANGE); cv.circle((64, 40), 14, GOLD); cv.circle((62, 38), 6, HOT)
    for x, ln in [(46, 26), (62, 40), (80, 30)]:
        cv.poly([(x - 4, 56), (x + 4, 56), (x + 3, 56 + ln), (x - 3, 56 + ln)], ORANGE, dark=1.0)
        cv.circle((x, 56 + ln), 4.4, GOLD, dark=1.0)
    cv.poly([(24, 94), (110, 94), (118, 100), (16, 100)], (90, 36, 20), dark=1.0)
    cv.line((50, 22), (60, 34), 1.8, (40, 10, 10), dark=0); cv.line((72, 26), (78, 38), 1.8, (40, 10, 10), dark=0)


def card_flashover(cv):                                 # everything ignites at once: radial burst of flames
    cv.glow((66, 52), 56, RED, 170)
    for i in range(9):
        a = i * 2 * math.pi / 9 + .2
        c = (66 + math.cos(a) * 20, 52 + math.sin(a) * 18)
        flame(cv, c, 34 + (i % 3) * 8, 7, ang=a, seed=i, layers=(i % 2 == 0))
    cv.circle((66, 52), 14, GOLD, dark=1.2); cv.circle((66, 52), 8, HOT)
    cv.ring((66, 52), 44, 2.4, (255, 214, 120), a0=20, a1=300, dark=.8)


def card_everburn(cv):                                  # an infinity loop of fire with a flame in the middle
    cv.glow((66, 54), 50, RED, 150)
    for i, (col, w) in enumerate([(RED, 8), (ORANGE, 5), (HOT, 1.8)]):
        d = 1.2 if i == 0 else 0
        cv.ring((38, 56), 24, w, col, dark=d); cv.ring((94, 56), 24, w, col, dark=d)
    flame(cv, (66, 78), 50, 10, seed=9)
    embers(cv, cv.rnd, 8, (14, 20, 118, 40), 1.2)


def card_flashpoint(cv):                                # a zigzag bolt that ends in a spark
    cv.glow((66, 52), 48, ORANGE, 140)
    pts = [(24, 4), (70, 4), (50, 40), (88, 40), (36, 96), (56, 54), (22, 54)]
    cv.poly(pts, RED, dark=1.4)
    cv.poly([(34, 12), (62, 12), (44, 46), (74, 46), (42, 84), (58, 50), (32, 50)], GOLD, dark=0)
    spark_star(cv, (100, 62), 20, 11, .4, (255, 214, 120))
    spark_star(cv, (100, 62), 9, 5, .4, HOT, dark=False)
    cv.line((60, 52), (92, 62), 3, ORANGE, dark=.8)


def card_pinion_barrage(cv):                            # five feather darts converging on one point
    cv.glow((100, 52), 44, RED, 130)
    for i in range(5):
        a = (i - 2) * .17
        c, s = math.cos(a), math.sin(a)
        tail = (100 - c * 90, 52 - s * 90 + (i - 2) * 6)
        cv.poly([tail, (100 - c * 12 + s * 5, 52 - s * 12 - c * 5), (100, 52), (100 - c * 12 - s * 5, 52 - s * 12 + c * 5)], [RED, ORANGE, GOLD, ORANGE, RED][i], dark=1.0)
        cv.line(tail, (100 - c * 12, 52 - s * 12), 1.4, HOT, dark=0)
    spark_star(cv, (102, 52), 18, 10, .3, (255, 214, 120))
    spark_star(cv, (102, 52), 8, 5, .3, HOT, dark=False)


def card_talon_flurry(cv):                              # four parallel claw slashes
    cv.glow((66, 52), 46, RED, 130)
    for i in range(4):
        x0 = 28 + i * 20
        top, bot = [], []
        for j in range(21):
            t = j / 20; th = 6 * math.sin(math.pi * t) ** .7
            x = x0 + 36 * t + 6 * math.sin(math.pi * t) * -.4; y = 6 + 90 * t
            top.append((x - th, y)); bot.append((x + th * .4, y))
        cv.poly(top + bot[::-1], [RED, ORANGE, GOLD, ORANGE][i], dark=1.0)
    embers(cv, cv.rnd, 10, (20, 10, 120, 90), 1.2)


def card_hawks_eye(cv):                                 # a raptor's eye
    cv.glow((66, 52), 46, GOLD, 120)
    lens = []
    for j in range(25):
        t = j / 24; lens.append((14 + 104 * t, 52 - 30 * math.sin(math.pi * t)))
    for j in range(24, -1, -1):
        t = j / 24; lens.append((14 + 104 * t, 52 + 30 * math.sin(math.pi * t)))
    cv.poly(lens, (236, 230, 210), dark=1.4)
    cv.circle((66, 52), 24, GOLD, dark=1.2)
    cv.circle((66, 52), 17, ORANGE); cv.circle((66, 52), 9, (14, 8, 8)); cv.circle((60, 46), 3, HOT)
    cv.line((18, 26), (112, 26), 3, (40, 20, 20), dark=0)


def card_slipstream(cv):                                # speed lines trailing behind a small feather
    cv.glow((84, 52), 40, ORANGE, 110)
    for i, (y, w) in enumerate([(30, 3), (42, 2.4), (56, 3.4), (70, 2.4)]):
        wavy(cv, (6 + i * 6, y), (80 + i * 6, y), 2.6, 1.5, w, [GOLD, ORANGE, (255, 224, 150), ORANGE][i], ph=i, dark=.8)
    cv.poly([(84, 52), (118, 34), (126, 44), (100, 66), (88, 64)], RED, dark=1.2)
    cv.poly([(88, 52), (116, 38), (120, 44), (98, 60)], GOLD, dark=0)
    cv.line((84, 58), (124, 40), 1.6, HOT, dark=0)


def card_lift_off(cv):                                  # a big arrow of fire, launching up
    cv.glow((66, 56), 50, RED, 150)
    cv.poly([(66, 4), (100, 42), (78, 42), (78, 76), (54, 76), (54, 42), (32, 42)], RED, dark=1.4)
    cv.poly([(66, 14), (90, 40), (74, 40), (74, 72), (58, 72), (58, 40), (42, 40)], GOLD, dark=0)
    cv.line((66, 22), (66, 70), 2.6, HOT, dark=0)
    flame(cv, (66, 100), 30, 10, ang=-math.pi / 2, seed=2, layers=False)
    for x in [44, 88]:
        flame(cv, (x, 98), 20, 5, seed=x, layers=False)
    embers(cv, cv.rnd, 8, (30, 76, 100, 100), 1.3)


def card_tailwind(cv):                                  # curling wind streams
    cv.glow((66, 52), 44, ORANGE, 100)
    for i, (y, amp, w) in enumerate([(26, 8, 3.2), (50, 12, 3.8), (74, 8, 3.2)]):
        wavy(cv, (8, y), (110, y - 6), amp, 1.2, w, [GOLD, HOT, ORANGE][i], ph=i * 1.5, dark=1.0)
        cv.ring((112, y - 6 + (i - 1) * 2), 8 - i, 2.8, [GOLD, HOT, ORANGE][i], a0=-80 + i * 20, a1=200, dark=.8)
    cv.poly([(26, 38), (40, 34), (34, 44)], RED, dark=1.0)
    cv.poly([(62, 62), (76, 58), (70, 68)], RED, dark=1.0)


def card_thermal(cv):                                   # warm air rising in a column
    cv.glow((66, 84), 46, RED, 170)
    for i, x in enumerate([44, 66, 88]):
        for j in range(6):
            y = 84 - j * 14 - i * 3
            cv.circle((x + 5 * math.sin(j * 1.6 + i), y), 3 + j * .8, [GOLD, ORANGE, RED][(i + j) % 3], dark=.8)
    flame(cv, (66, 98), 26, 22, seed=3, layers=True)
    for k, x in enumerate([30, 102]):
        wavy(cv, (x, 90), (x + 6, 10), 4, 2, 2.2, (255, 214, 120), ph=k * 2, dark=.7, n=30)


def card_skyfall(cv):                                   # a steep comet, head low, tail high
    cv.glow((100, 74), 46, RED, 170)
    for i, (dx, w) in enumerate([(-14, 4), (0, 8), (14, 4)]):
        cv.poly([(12 + dx, 2), (92 + dx * .3, 70), (88 + dx * .3 + 6, 72)], [ORANGE, RED, ORANGE][i], dark=1.0)
    cv.poly([(26, 2), (98, 66), (92, 78)], RED, dark=1.2)
    ball(cv, (100, 74), 17)
    spark_star(cv, (100, 74), 26, 14, .3, (255, 214, 120), dark=False)
    cv.poly([(80, 86), (96, 80), (92, 92)], HOT, dark=0)
    embers(cv, cv.rnd, 10, (10, 10, 100, 70), 1.3)


def card_stormfront(cv):                                # a dark cloud with fire bolts and flames below
    cv.glow((66, 60), 50, RED, 130)
    for x, y, r in [(34, 28, 16), (56, 20, 20), (82, 22, 20), (102, 30, 15), (66, 34, 22)]:
        cv.circle((x, y), r, (62, 56, 78), dark=1.2)
    for x, y, r in [(56, 22, 12), (84, 24, 12)]:
        cv.circle((x, y), r, (88, 80, 104))
    cv.poly([(50, 40), (64, 40), (58, 62), (72, 62), (46, 96), (56, 68), (44, 68)], GOLD, dark=1.2)
    cv.poly([(86, 40), (96, 40), (92, 58), (102, 58), (84, 88), (88, 62), (80, 62)], ORANGE, dark=1.0)
    for x in [18, 112]:
        flame(cv, (x, 98), 34, 8, seed=x, layers=False)


def card_wingspan(cv):                                  # a pair of wings spread to the edges
    cv.glow((66, 56), 56, RED, 160)
    feather_wing(cv, (62, 66), -1, 62, -.15, n=7, seed=1)
    feather_wing(cv, (70, 66), 1, 62, .15, n=7, seed=2)
    cv.circle((66, 56), 7, GOLD, dark=1.2)
    cv.poly([(66, 52), (74, 58), (66, 66)], HOT, dark=0)


def card_ascendant(cv):                                 # nested rising chevrons under a halo
    cv.glow((66, 46), 46, GOLD, 140)
    cv.ring((66, 22), 14, 3, GOLD, dark=1.0)
    for i, (y, col) in enumerate([(30, GOLD), (52, ORANGE), (74, RED)]):
        cv.poly([(66, y), (116, y + 28), (66, y + 14), (16, y + 28)], col, dark=1.2)
        cv.poly([(66, y + 4), (100, y + 22), (66, y + 12), (32, y + 22)], HOT if i == 0 else GOLD, dark=0)
    embers(cv, cv.rnd, 8, (16, 60, 116, 100), 1.2)


def card_apex_predator(cv):                             # the hawk's head in profile, hooked beak
    cv.glow((66, 50), 46, RED, 150)
    cv.circle((62, 52), 34, (124, 52, 34), dark=1.4)
    cv.circle((56, 44), 24, (160, 76, 44))
    cv.poly([(88, 40), (124, 58), (112, 62), (96, 74), (92, 62)], GOLD, dark=1.4)
    cv.poly([(100, 56), (124, 60), (116, 70)], ORANGE, dark=0)
    cv.circle((72, 42), 6.5, GOLD, dark=1.0); cv.circle((74, 42), 3, (14, 8, 8))
    cv.line((54, 34), (86, 34), 3.4, (30, 10, 10), dark=0)           # brow
    for k in range(4):
        flame(cv, (30 + k * 12, 28 - k * 3), 30, 5, ang=-math.pi / 2 - .5, seed=k, layers=False)



# ---------------------------------------------------------------- batch 3 cards (Intercept)
def card_retaliate(cv):                                 # a bolt flung back along its own path
    cv.glow((66, 52), 46, RED, 140)
    cv.ring((84, 52), 30, 5, ORANGE, a0=100, a1=260, dark=1.2)
    cv.line((124, 78), (90, 60), 3.4, (210, 210, 224), dark=1.2)
    cv.poly([(40, 36), (10, 52), (40, 68), (30, 52)], RED, dark=1.2)
    cv.poly([(38, 42), (20, 52), (38, 62), (32, 52)], GOLD, dark=0)
    cv.line((40, 52), (96, 52), 3, GOLD, dark=1.0)
    spark_star(cv, (96, 52), 16, 9, .2, (255, 214, 120))


def card_sear_the_air(cv):                              # a ring of fire catching a bullet mid-air, tall flame arc
    cv.glow((66, 56), 50, RED, 150)
    cv.ring((66, 54), 38, 7, RED, a0=190, a1=350, dark=1.2)
    cv.ring((66, 54), 38, 3, GOLD, a0=190, a1=350, dark=0)
    for i, x in enumerate([34, 52, 66, 80, 98]):
        flame(cv, (x, 94), 26, 6, seed=i, layers=False)
    cv.line((4, 40), (60, 40), 2.4, (210, 210, 224), dark=1.0)
    spark_star(cv, (62, 40), 12, 6, .3, HOT, dark=False)


def card_bullet_burn(cv):                               # a single bullet turning to ash
    cv.glow((66, 52), 42, ORANGE, 150)
    cv.poly([(26, 44), (78, 44), (96, 52), (78, 60), (26, 60)], (190, 150, 90), dark=1.4)
    cv.poly([(78, 44), (96, 52), (78, 60)], RED, dark=0)
    cv.line((30, 52), (74, 52), 2, HOT, dark=0)
    for i, (x, y) in enumerate([(34, 34), (52, 28), (70, 36), (46, 74), (64, 72)]):
        flame(cv, (x, y + 10), 16, 4, seed=i, layers=False)
    embers(cv, cv.rnd, 12, (20, 20, 110, 84), 1.2)


def card_mirror_flame(cv):                              # a mirror-shield of fire
    cv.glow((66, 54), 50, RED, 150)
    cv.poly([(66, 4), (110, 24), (104, 70), (66, 98), (28, 70), (22, 24)], (80, 60, 70), dark=1.6)
    cv.poly([(66, 12), (100, 28), (96, 66), (66, 90), (36, 66), (32, 28)], (200, 190, 200), dark=0)
    cv.poly([(66, 12), (50, 28), (46, 66), (66, 90)], (230, 226, 236), dark=0)
    flame(cv, (66, 84), 46, 14, seed=3)
    cv.line((44, 24), (60, 18), 2.2, HOT, dark=0)


def card_scald(cv):                                     # steam burst from a kettle of boiling water
    cv.glow((66, 70), 46, RED, 130)
    cv.poly([(34, 50), (98, 50), (92, 88), (40, 88)], (96, 70, 70), dark=1.4)
    cv.poly([(34, 50), (98, 50), (96, 60), (36, 60)], (140, 110, 100), dark=0)
    cv.poly([(98, 56), (118, 44), (122, 50), (100, 66)], (96, 70, 70), dark=1.2)
    for k, x in enumerate([112, 120, 108]):
        wavy(cv, (x, 40), (x + 8, -4), 3, 1.5, 2.8 - k * .4, (240, 230, 220), ph=k, dark=.6)
    flame(cv, (66, 100), 22, 14, seed=2, layers=False)
    for x in [20, 50, 80]:
        cv.circle((x, 30 + (x % 3) * 8), 2.6, (255, 200, 150), dark=.8)


def card_cinder_aura(cv):                               # a halo of embers around a drawn card
    cv.glow((66, 52), 48, ORANGE, 150)
    cv.poly([(46, 24), (86, 24), (86, 80), (46, 80)], (214, 200, 170), dark=1.6)
    cv.poly([(52, 30), (80, 30), (80, 74), (52, 74)], (90, 36, 24), dark=0)
    flame(cv, (66, 70), 26, 7, seed=5, layers=False)
    for i in range(14):
        a = i * 2 * math.pi / 14
        cv.circle((66 + math.cos(a) * 44, 52 + math.sin(a) * 40), 2.2 + (i % 3), [GOLD, ORANGE, RED][i % 3], dark=.8)


def card_ring_of_fire(cv):                              # a full ring, flames licking inward
    cv.glow((66, 54), 52, RED, 160)
    for col, w, d in [(RED, 12, 1.4), (ORANGE, 8, 0), (GOLD, 4, 0)]:
        cv.ring((66, 54), 36, w, col, dark=d)
    for i in range(10):
        a = i * 2 * math.pi / 10 + .2
        c = (66 + math.cos(a) * 36, 54 + math.sin(a) * 36)
        flame(cv, c, 14, 4, ang=a + math.pi, seed=i, layers=False)
    cv.circle((66, 54), 5, HOT)


def card_returned_to_sender(cv):                        # a boomerang-envelope: arrow doubling back, stamped
    cv.glow((66, 52), 46, RED, 140)
    cv.poly([(26, 28), (106, 28), (106, 76), (26, 76)], (222, 206, 176), dark=1.6)
    cv.poly([(26, 28), (66, 56), (106, 28), (106, 34), (66, 62), (26, 34)], (170, 140, 100), dark=0)
    cv.poly([(86, 6), (118, 18), (96, 20), (90, 40), (80, 22)], RED, dark=1.4)
    cv.ring((54, 78), 14, 3.4, RED, dark=.8)
    flame(cv, (54, 86), 20, 6, seed=2, layers=False)
    spark_star(cv, (22, 24), 12, 6, .3, (255, 214, 120))


def card_wall_of_flame(cv):                             # a tall wall of fire across the card
    cv.glow((66, 56), 56, RED, 170)
    cv.poly([(4, 70), (128, 70), (128, 98), (4, 98)], (84, 46, 36), dark=1.4)
    for i in range(7):
        flame(cv, (10 + i * 18, 76), 74 - abs(i - 3) * 8, 11, seed=i, layers=True)
    embers(cv, cv.rnd, 10, (8, 6, 124, 50), 1.3)


def card_blaze_net(cv):                                 # a net woven from fire lines
    cv.glow((66, 52), 50, RED, 150)
    for i in range(7):
        x = 14 + i * 17
        cv.line((x, 4), (x + 8, 98), 3, [RED, ORANGE, GOLD][i % 3], dark=1.0)
    for j in range(6):
        y = 10 + j * 16
        cv.line((4, y), (128, y + 8), 3, [GOLD, ORANGE, RED][j % 3], dark=1.0)
    for i in range(7):
        for j in range(6):
            if (i + j) % 2 == 0:
                cv.circle((14 + i * 17 + 8 * (j / 6), 10 + j * 16 + 4 * (i / 7)), 2.8, HOT, dark=.6)


def card_pyre_guard(cv):                                # a stacked pyre behind a shield
    cv.glow((66, 56), 52, RED, 160)
    for i, x in enumerate([32, 66, 100]):
        flame(cv, (x, 70), 56 - abs(i - 1) * -14, 12, seed=i, layers=True)
    cv.poly([(66, 40), (100, 52), (96, 82), (66, 98), (36, 82), (32, 52)], (96, 80, 90), dark=1.6)
    cv.poly([(66, 48), (92, 58), (90, 80), (66, 92), (42, 80), (40, 58)], (60, 44, 60), dark=0)
    flame(cv, (66, 84), 28, 8, seed=6, layers=False)


def card_phoenix_rebirth(cv):                           # a firebird rising from a ring of ash
    cv.glow((66, 50), 56, GOLD, 170)
    feather_wing(cv, (62, 62), -1, 56, -.1, n=6, seed=3)
    feather_wing(cv, (70, 62), 1, 56, .1, n=6, seed=4)
    flame(cv, (66, 84), 64, 14, seed=1)
    cv.circle((66, 40), 8, GOLD, dark=1.2); cv.poly([(66, 38), (78, 44), (66, 50)], HOT, dark=0)
    cv.poly([(24, 92), (108, 92), (118, 100), (14, 100)], (84, 80, 78), dark=1.0)


CARDS = {
    "fireball": ("Fireball", card_fireball), "flame_shield": ("Flame Shield", card_flame_shield),
    "ignite": ("Ignite", card_ignite), "talon_dash": ("Talon Dash", card_talon_dash),
    "flame_orbs": ("Flame Orbs", card_flame_orbs), "shockwave": ("Shockwave", card_shockwave),
    "fire_wings": ("Fire Wings", card_fire_wings), "detonate": ("Detonate", card_detonate),
    "fan_the_flames": ("Fan the Flames", card_fan_the_flames), "dive": ("Dive", card_dive),
    "wings_form": ("Wings Form", card_wings_form),
    "cinder_toss": ("Cinder Toss", card_cinder_toss), "spark_volley": ("Spark Volley", card_spark_volley),
    "smolder": ("Smolder", card_smolder), "kindle": ("Kindle", card_kindle), "swoop": ("Swoop", card_swoop),
    "feather_dart": ("Feather Dart", card_feather_dart), "updraft": ("Updraft", card_updraft),
    "wing_guard": ("Wing Guard", card_wing_guard), "searing_counter": ("Searing Counter", card_searing_counter),
    "flame_screen": ("Flame Screen", card_flame_screen), "cinder_wall": ("Cinder Wall", card_cinder_wall),
    "slow_fireball": ("Slow Fireball", card_slow_fireball), "banked_strike": ("Banked Strike", card_banked_strike),
    "sit_still": ("Sit Still", card_sit_still), "scan_strike": ("Scan Strike", card_scan_strike),
    "gem_smash": ("Gem Smash", card_gem_smash), "threat_check": ("Threat Check", card_threat_check),
}
# background (top, bottom, glow) per card so a deck of them reads at a glance
BG = {
    "fireball": ((38, 14, 14), (84, 30, 20)), "flame_shield": ((24, 22, 40), (70, 28, 28)),
    "ignite": ((26, 16, 18), (62, 26, 16)), "talon_dash": ((34, 14, 22), (88, 36, 22)),
    "flame_orbs": ((22, 14, 34), (72, 26, 30)), "shockwave": ((36, 18, 12), (92, 44, 20)),
    "fire_wings": ((20, 24, 44), (76, 30, 26)), "detonate": ((30, 10, 10), (98, 34, 14)),
    "fan_the_flames": ((22, 26, 36), (70, 30, 20)), "dive": ((24, 20, 38), (92, 40, 26)),
    "wings_form": ((34, 20, 12), (84, 44, 20)),
    "cinder_toss": ((38, 14, 14), (84, 34, 22)), "spark_volley": ((30, 12, 20), (88, 40, 24)),
    "smolder": ((22, 18, 20), (60, 30, 24)), "kindle": ((26, 16, 14), (78, 34, 18)),
    "swoop": ((24, 22, 42), (88, 38, 28)), "feather_dart": ((22, 20, 38), (80, 40, 26)),
    "updraft": ((20, 26, 46), (76, 36, 28)), "wing_guard": ((22, 24, 44), (74, 30, 28)),
    "searing_counter": ((30, 16, 28), (80, 30, 24)), "flame_screen": ((28, 14, 22), (90, 36, 20)),
    "cinder_wall": ((26, 18, 18), (70, 34, 22)), "slow_fireball": ((34, 14, 16), (92, 40, 20)),
    "banked_strike": ((24, 20, 30), (84, 40, 22)), "sit_still": ((26, 20, 36), (74, 38, 24)),
    "scan_strike": ((18, 24, 34), (70, 30, 26)), "gem_smash": ((28, 16, 40), (66, 34, 52)),
    "threat_check": ((14, 28, 32), (40, 40, 38)),
}

CARDS.update({
    "wildfire": ("Wildfire", card_wildfire),
    "scorching_ray": ("Scorching Ray", card_scorching_ray),
    "backdraft": ("Backdraft", card_backdraft),
    "ember_storm": ("Ember Storm", card_ember_storm),
    "heat_haze": ("Heat Haze", card_heat_haze),
    "slow_roast": ("Slow Roast", card_slow_roast),
    "lingering_flame": ("Lingering Flame", card_lingering_flame),
    "conflagration": ("Conflagration", card_conflagration),
    "meltdown": ("Meltdown", card_meltdown),
    "flashover": ("Flashover", card_flashover),
    "everburn": ("Everburn", card_everburn),
    "flashpoint": ("Flashpoint", card_flashpoint),
    "pinion_barrage": ("Pinion Barrage", card_pinion_barrage),
    "talon_flurry": ("Talon Flurry", card_talon_flurry),
    "hawks_eye": ("Hawk's Eye", card_hawks_eye),
    "slipstream": ("Slipstream", card_slipstream),
    "lift_off": ("Lift Off", card_lift_off),
    "tailwind": ("Tailwind", card_tailwind),
    "thermal": ("Thermal", card_thermal),
    "skyfall": ("Skyfall", card_skyfall),
    "stormfront": ("Stormfront", card_stormfront),
    "wingspan": ("Wingspan", card_wingspan),
    "ascendant": ("Ascendant", card_ascendant),
    "apex_predator": ("Apex Predator", card_apex_predator),
})
BG.update({
    "wildfire": ((34, 12, 12), (92, 36, 18)),
    "scorching_ray": ((30, 12, 18), (96, 40, 20)),
    "backdraft": ((20, 14, 16), (94, 34, 16)),
    "ember_storm": ((26, 12, 20), (84, 32, 22)),
    "heat_haze": ((34, 22, 22), (88, 46, 26)),
    "slow_roast": ((22, 16, 18), (78, 34, 18)),
    "lingering_flame": ((16, 14, 26), (60, 30, 24)),
    "conflagration": ((30, 8, 8), (100, 38, 14)),
    "meltdown": ((34, 10, 10), (104, 40, 14)),
    "flashover": ((36, 12, 10), (100, 44, 16)),
    "everburn": ((20, 14, 28), (80, 30, 24)),
    "flashpoint": ((20, 14, 30), (92, 40, 20)),
    "pinion_barrage": ((20, 22, 42), (84, 36, 28)),
    "talon_flurry": ((24, 16, 30), (90, 36, 24)),
    "hawks_eye": ((24, 22, 38), (70, 44, 30)),
    "slipstream": ((22, 28, 46), (74, 40, 32)),
    "lift_off": ((18, 22, 44), (90, 38, 22)),
    "tailwind": ((22, 30, 46), (70, 42, 34)),
    "thermal": ((26, 20, 36), (96, 44, 22)),
    "skyfall": ((16, 18, 40), (90, 34, 22)),
    "stormfront": ((22, 22, 36), (66, 34, 36)),
    "wingspan": ((20, 20, 44), (88, 38, 26)),
    "ascendant": ((26, 22, 44), (92, 50, 28)),
    "apex_predator": ((30, 14, 18), (86, 32, 20)),
})


CARDS.update({
    "retaliate": ("Retaliate", card_retaliate),
    "sear_the_air": ("Sear the Air", card_sear_the_air),
    "bullet_burn": ("Bullet Burn", card_bullet_burn),
    "mirror_flame": ("Mirror Flame", card_mirror_flame),
    "scald": ("Scald", card_scald),
    "cinder_aura": ("Cinder Aura", card_cinder_aura),
    "ring_of_fire": ("Ring of Fire", card_ring_of_fire),
    "returned_to_sender": ("Returned to Sender", card_returned_to_sender),
    "wall_of_flame": ("Wall of Flame", card_wall_of_flame),
    "blaze_net": ("Blaze Net", card_blaze_net),
    "pyre_guard": ("Pyre Guard", card_pyre_guard),
    "phoenix_rebirth": ("Phoenix Rebirth", card_phoenix_rebirth),})
BG.update({
    "retaliate": ((30, 12, 18), (92, 38, 22)),
    "sear_the_air": ((24, 18, 34), (88, 36, 24)),
    "bullet_burn": ((26, 16, 16), (80, 36, 20)),
    "mirror_flame": ((26, 24, 40), (80, 34, 30)),
    "scald": ((30, 22, 26), (84, 40, 28)),
    "cinder_aura": ((24, 14, 28), (78, 34, 26)),
    "ring_of_fire": ((30, 12, 14), (98, 40, 18)),
    "returned_to_sender": ((28, 16, 22), (90, 40, 24)),
    "wall_of_flame": ((30, 10, 10), (100, 40, 16)),
    "blaze_net": ((26, 12, 22), (88, 36, 22)),
    "pyre_guard": ((24, 20, 34), (92, 38, 20)),
    "phoenix_rebirth": ((34, 16, 12), (104, 52, 20)),})


# ---------------------------------------------------------------- batch 4: Simmer art
def card_gathering_blast(cv):                           # embers drawn inward to a blazing core
    cv.glow((66, 54), 56, RED, 170)
    for i in range(8):
        a = i * math.pi / 4 + .3
        cv.line((66 + math.cos(a) * 52, 54 + math.sin(a) * 40), (66 + math.cos(a) * 18, 54 + math.sin(a) * 14), 4, ORANGE, dark=.8)
    cv.circle((66, 54), 16, GOLD, dark=1.2); cv.circle((66, 54), 8, HOT)


def card_pressure_wave(cv):                             # concentric arcs squeezing to a point
    cv.glow((40, 54), 44, RED, 150)
    for r, w in [(54, 5), (40, 6), (26, 7)]:
        cv.ring((40, 54), r, w, [RED, ORANGE, GOLD][[54, 40, 26].index(r)], dark=.8)
    cv.circle((40, 54), 9, HOT)
    cv.poly([(80, 46), (122, 54), (80, 62)], ORANGE, dark=1.2)


def card_steady_breath(cv):                             # a calm breath: flame and soft swirls
    cv.glow((66, 56), 48, ORANGE, 140)
    flame(cv, (66, 84), 46, 10, seed=2, layers=True)
    for y, x0 in [(30, 20), (44, 28)]:
        cv.line((x0, y), (x0 + 70, y), 4, (230, 220, 210), dark=.6)
    cv.ring((100, 40), 12, 3, (230, 220, 210), dark=.6)


def card_meditation(cv):                                # a seated figure ringed by a halo
    cv.glow((66, 52), 50, GOLD, 150)
    cv.ring((66, 44), 30, 4, GOLD, dark=.8)
    cv.circle((66, 32), 9, (230, 190, 150), dark=1.0)
    cv.poly([(66, 42), (84, 76), (48, 76)], (150, 40, 34), dark=1.2)
    cv.poly([(32, 82), (100, 82), (92, 94), (40, 94)], (110, 70, 50), dark=1.0)


def card_hold_the_flame(cv):                            # a cupped hand around a small flame
    cv.glow((66, 50), 46, ORANGE, 160)
    flame(cv, (66, 66), 40, 9, seed=3, layers=True)
    cv.poly([(24, 60), (44, 94), (88, 94), (108, 60), (96, 70), (66, 80), (36, 70)], (214, 170, 130), dark=1.2)


def card_patient_flame(cv):                             # a candle flame on a sundial-like stub
    cv.glow((66, 46), 44, GOLD, 150)
    flame(cv, (66, 62), 44, 9, seed=5, layers=True)
    cv.poly([(56, 62), (76, 62), (78, 96), (54, 96)], (222, 206, 176), dark=1.2)
    cv.ring((66, 96), 22, 3, (150, 110, 80), dark=.6)


def card_pilot_light(cv):                               # a tiny blue-white pilot flame on a nozzle
    cv.glow((66, 56), 40, (90, 140, 255), 150)
    flame(cv, (66, 74), 30, 7, seed=4, layers=False)
    cv.circle((66, 60), 6, HOT)
    cv.poly([(56, 76), (76, 76), (82, 96), (50, 96)], (96, 90, 100), dark=1.4)


def card_wrath_of_the_fireball(cv):                     # a huge fireball with a furious face of flame
    cv.glow((66, 54), 60, RED, 190)
    cv.circle((66, 54), 38, RED, dark=1.6); cv.circle((66, 54), 28, ORANGE); cv.circle((66, 54), 16, GOLD)
    for i in range(7):
        flame(cv, (28 + i * 12, 30), 34, 6, ang=-math.pi / 2 - .5 + i * .17, seed=i, layers=False)
    cv.poly([(50, 50), (62, 56), (50, 58)], (40, 10, 10), dark=0)
    cv.poly([(82, 50), (70, 56), (82, 58)], (40, 10, 10), dark=0)


def card_shockwave_rising(cv):                          # rising shock rings above a crater
    cv.glow((66, 70), 56, RED, 170)
    for r, c in [(54, RED), (40, ORANGE), (26, GOLD)]:
        cv.ring((66, 82), r, 6, c, dark=.8)
    cv.poly([(20, 88), (112, 88), (122, 100), (10, 100)], (84, 50, 40), dark=1.2)
    flame(cv, (66, 88), 40, 12, seed=7, layers=True)


def card_five_hours(cv):                                # an hourglass with a ring of five marks
    cv.glow((66, 54), 48, GOLD, 150)
    cv.poly([(40, 12), (92, 12), (70, 54), (92, 96), (40, 96), (62, 54)], (230, 210, 150), dark=1.4)
    cv.poly([(48, 16), (84, 16), (66, 46)], ORANGE, dark=0)
    cv.poly([(48, 92), (84, 92), (66, 70)], RED, dark=0)
    for i in range(5):
        a = -math.pi / 2 + i * 2 * math.pi / 5
        cv.circle((66 + math.cos(a) * 52, 54 + math.sin(a) * 42), 3.4, HOT, dark=.6)


def card_deep_focus(cv):                                # a single steady eye of fire
    cv.glow((66, 54), 54, RED, 160)
    cv.poly([(10, 54), (66, 18), (122, 54), (66, 90)], (230, 200, 150), dark=1.4)
    cv.circle((66, 54), 22, ORANGE, dark=1.2); cv.circle((66, 54), 12, (60, 20, 20)); cv.circle((60, 48), 4, HOT)


def card_koujis_lesson(cv):                             # a scroll bearing a flame seal
    cv.glow((66, 54), 50, GOLD, 140)
    cv.poly([(26, 18), (106, 18), (106, 90), (26, 90)], (226, 208, 170), dark=1.4)
    cv.ring((26, 54), 14, 5, (150, 110, 80), dark=.8); cv.ring((106, 54), 14, 5, (150, 110, 80), dark=.8)
    for y in (32, 44, 76):
        cv.line((40, y), (92, y), 3, (130, 100, 80), dark=.4)
    flame(cv, (66, 70), 28, 8, seed=2, layers=False)


NEW4 = [("gathering_blast", "Gathering Blast", card_gathering_blast, ((30, 12, 14), (96, 38, 18))),
        ("pressure_wave", "Pressure Wave", card_pressure_wave, ((28, 14, 20), (92, 40, 24))),
        ("steady_breath", "Steady Breath", card_steady_breath, ((24, 20, 30), (84, 44, 28))),
        ("meditation", "Meditation", card_meditation, ((22, 18, 34), (78, 44, 36))),
        ("hold_the_flame", "Hold the Flame", card_hold_the_flame, ((26, 16, 18), (88, 42, 22))),
        ("patient_flame", "Patient Flame", card_patient_flame, ((24, 18, 26), (88, 46, 26))),
        ("pilot_light", "Pilot Light", card_pilot_light, ((18, 18, 34), (60, 44, 70))),
        ("wrath_of_the_fireball", "Wrath of the Fireball", card_wrath_of_the_fireball, ((34, 8, 10), (110, 34, 14))),
        ("shockwave_rising", "Shockwave Rising", card_shockwave_rising, ((30, 10, 12), (100, 38, 16))),
        ("five_hours", "Five Hours", card_five_hours, ((24, 18, 22), (90, 56, 28))),
        ("deep_focus", "Deep Focus", card_deep_focus, ((28, 12, 16), (96, 40, 22))),
        ("koujis_lesson", "Kouji's Lesson", card_koujis_lesson, ((26, 16, 20), (92, 52, 28)))]
CARDS.update({k: (t, f) for k, t, f, b in NEW4})
BG.update({k: b for k, t, f, b in NEW4})



# ---------------------------------------------------------------- batch 5: Threat + Ancient art
GEM = (150, 110, 230)


def card_crack_the_gem(cv):                             # a gem split by a bright crack
    cv.glow((66, 54), 52, GEM, 150)
    cv.poly([(66, 8), (110, 38), (96, 92), (36, 92), (22, 38)], GEM, dark=1.6)
    cv.poly([(66, 8), (78, 50), (66, 96), (56, 52)], (30, 20, 50), dark=0)
    cv.line((66, 12), (60, 94), 3, HOT, dark=0)


def card_pick_your_moment(cv):                          # a clock hand striking at the right instant
    cv.glow((66, 54), 48, GOLD, 150)
    cv.ring((66, 54), 38, 6, GOLD, dark=1.0)
    cv.line((66, 54), (66, 24), 5, HOT, dark=.8); cv.line((66, 54), (88, 66), 4, ORANGE, dark=.8)
    cv.circle((66, 54), 6, RED)
    cv.poly([(100, 8), (122, 30), (104, 26)], RED, dark=1.2)


def card_mark_the_weak_spot(cv):                        # a crosshair on a cracked plate
    cv.glow((66, 54), 48, RED, 150)
    cv.poly([(20, 24), (112, 24), (112, 88), (20, 88)], (110, 90, 90), dark=1.4)
    cv.line((50, 30), (76, 60), 3, (40, 20, 20), dark=0); cv.line((76, 60), (62, 84), 3, (40, 20, 20), dark=0)
    cv.ring((76, 58), 18, 4, RED, dark=.8)
    cv.line((76, 34), (76, 82), 3, RED, dark=.4); cv.line((52, 58), (100, 58), 3, RED, dark=.4)


def card_threat_assessment(cv):                         # rising bars over a shield
    cv.glow((66, 54), 50, ORANGE, 140)
    for i, h in enumerate([24, 40, 58, 76]):
        cv.poly([(18 + i * 24, 98), (36 + i * 24, 98), (36 + i * 24, 98 - h), (18 + i * 24, 98 - h)], [GOLD, ORANGE, RED, (150, 30, 30)][i], dark=1.2)
    cv.poly([(66, 6), (88, 14), (84, 34), (66, 44), (48, 34), (44, 14)], (96, 80, 90), dark=1.4)


def card_stare_down(cv):                                # a hard eye with burning pupil
    cv.glow((66, 54), 52, RED, 160)
    cv.poly([(8, 54), (66, 22), (124, 54), (66, 86)], (230, 210, 180), dark=1.4)
    cv.circle((66, 54), 20, RED, dark=1.2); cv.circle((66, 54), 9, (30, 10, 10))
    cv.line((10, 30), (110, 46), 5, (60, 30, 30), dark=0)


def card_koujis_tip(cv):                                # a folded note with a flame corner
    cv.glow((66, 54), 46, GOLD, 130)
    cv.poly([(30, 20), (96, 20), (106, 32), (106, 90), (30, 90)], (230, 214, 178), dark=1.4)
    for y in (38, 52, 66):
        cv.line((40, y), (94, y), 3, (130, 100, 80), dark=.4)
    flame(cv, (100, 34), 22, 7, seed=3, layers=False)


def card_final_gem(cv):                                 # a huge gem struck by a falling bolt
    cv.glow((66, 56), 58, GEM, 190)
    cv.poly([(66, 22), (112, 50), (98, 96), (34, 96), (20, 50)], GEM, dark=1.6)
    cv.poly([(66, 22), (74, 56), (66, 96), (58, 56)], (240, 230, 255), dark=0)
    cv.poly([(90, 0), (100, 4), (74, 40), (82, 40), (60, 70), (66, 44), (58, 44)], HOT, dark=1.2)


def card_ankokus_shadow(cv):                            # a dark figure with burning eyes
    cv.glow((66, 54), 56, (90, 30, 120), 180)
    cv.poly([(66, 6), (106, 96), (26, 96)], (28, 16, 40), dark=1.6)
    cv.circle((54, 40), 5, RED); cv.circle((78, 40), 5, RED)
    flame(cv, (66, 98), 26, 8, seed=6, layers=False)


def card_sunpo_gem(cv):                                 # a gem leaving afterimages (flash step)
    cv.glow((66, 54), 50, GEM, 150)
    for i, a in enumerate([60, 100, 160, 255]):
        x = 20 + i * 24
        cv.poly([(x, 36), (x + 14, 54), (x, 72), (x - 14, 54)], (GEM[0], GEM[1], GEM[2]), dark=1.0 if i == 3 else .2)
    cv.line((10, 54), (40, 54), 3, HOT, dark=0)


def card_full_scan(cv):                                 # a radar sweep over many blips
    cv.glow((66, 54), 52, (60, 200, 170), 130)
    for r in (22, 40, 58):
        cv.ring((66, 56), r, 3, (60, 200, 170), dark=.6)
    cv.poly([(66, 56), (114, 30), (118, 46)], (130, 240, 210), dark=.4)
    for c in [(40, 36), (90, 70), (54, 80), (96, 40)]:
        cv.circle(c, 4, RED, dark=.6)


def card_order_of_the_aviators(cv):                     # a winged badge
    cv.glow((66, 54), 50, GOLD, 150)
    cv.poly([(66, 22), (92, 32), (88, 66), (66, 84), (44, 66), (40, 32)], (96, 80, 90), dark=1.6)
    feather_wing(cv, (44, 48), -1, 40, -.1, n=5, seed=2)
    feather_wing(cv, (88, 48), 1, 40, .1, n=5, seed=3)
    flame(cv, (66, 70), 26, 8, seed=1, layers=False)


def card_masters_eye(cv):                               # an eye ringed with tier bars
    cv.glow((66, 54), 52, GOLD, 150)
    cv.poly([(14, 54), (66, 24), (118, 54), (66, 84)], (232, 212, 170), dark=1.4)
    cv.circle((66, 54), 17, ORANGE, dark=1.2); cv.circle((66, 54), 8, (50, 20, 20))
    for i in range(5):
        cv.poly([(14 + i * 8, 100), (20 + i * 8, 100), (20 + i * 8, 100 - 6 - i * 4), (14 + i * 8, 100 - 6 - i * 4)], [GOLD, ORANGE, ORANGE, RED, RED][i], dark=.6)


def card_white_heat(cv):                                # a white-hot core in layered flame
    cv.glow((66, 54), 60, (255, 240, 220), 200)
    for i, x in enumerate([34, 66, 98]):
        flame(cv, (x, 96), 80 - abs(i - 1) * 24, 18, seed=i, layers=True)
    cv.circle((66, 56), 16, (255, 252, 240), dark=.4)


def card_masters_flame(cv):                             # a flame crowned by wings and a ring
    cv.glow((66, 54), 60, GOLD, 200)
    feather_wing(cv, (56, 62), -1, 56, -.1, n=6, seed=1)
    feather_wing(cv, (76, 62), 1, 56, .1, n=6, seed=2)
    cv.ring((66, 44), 28, 5, GOLD, dark=1.0)
    flame(cv, (66, 92), 62, 14, seed=4, layers=True)


def card_threat_scanner(cv):                            # a radar sweep that sets the biggest threats alight
    cv.glow((66, 56), 54, (60, 200, 170), 150)
    for r in (18, 34, 50):
        cv.ring((66, 58), r, 4, (60, 200, 170), dark=.8)
    cv.poly([(66, 58), (110, 22), (116, 42)], (130, 240, 210), dark=.4)
    cv.circle((66, 58), 6, (130, 240, 210))
    for (x, y, h) in ((96, 40, 20), (38, 78, 16)):
        flame(cv, (x, y + h * .4), h, 5, seed=x, layers=False)
        cv.circle((x, y + h * .35), 4, RED)

NEW5 = [("crack_the_gem", "Crack the Gem", card_crack_the_gem, ((28, 14, 40), (84, 44, 70))),
        ("pick_your_moment", "Pick Your Moment", card_pick_your_moment, ((26, 16, 22), (90, 46, 28))),
        ("mark_the_weak_spot", "Mark the Weak Spot", card_mark_the_weak_spot, ((28, 14, 18), (90, 38, 30))),
        ("threat_assessment", "Threat Assessment", card_threat_assessment, ((24, 18, 26), (84, 42, 28))),
        ("threat_scanner", "Threat Scanner", card_threat_scanner, ((10, 24, 26), (30, 70, 64))),
        ("stare_down", "Stare Down", card_stare_down, ((30, 12, 14), (96, 34, 22))),
        ("koujis_tip", "Kouji's Tip", card_koujis_tip, ((26, 20, 22), (88, 54, 30))),
        ("final_gem", "Final Gem", card_final_gem, ((26, 12, 44), (92, 44, 90))),
        ("ankokus_shadow", "Ankoku's Shadow", card_ankokus_shadow, ((20, 10, 30), (70, 30, 90))),
        ("sunpo_gem", "Sunpo Gem", card_sunpo_gem, ((24, 14, 40), (80, 40, 80))),
        ("full_scan", "Full Scan", card_full_scan, ((12, 24, 28), (30, 70, 70))),
        ("order_of_the_aviators", "Order of the Aviators", card_order_of_the_aviators, ((26, 18, 26), (96, 62, 30))),
        ("masters_eye", "Master's Eye", card_masters_eye, ((28, 16, 20), (104, 60, 26))),
        ("white_heat", "White Heat", card_white_heat, ((40, 20, 16), (140, 90, 50))),
        ("masters_flame", "Master's Flame", card_masters_flame, ((36, 14, 12), (120, 64, 24)))]
CARDS.update({k: (t, f) for k, t, f, b in NEW5})
BG.update({k: b for k, t, f, b in NEW5})



# ---------------------------------------------------------------- multiplayer team cards
def team_figure(cv, x, y, h, col):                      # a small ally silhouette
    cv.circle((x, y - h * .78), h * .17, col, dark=1.2)
    cv.poly([(x - h * .24, y), (x - h * .17, y - h * .55), (x + h * .17, y - h * .55), (x + h * .24, y)], col, dark=1.2)


def card_shared_skies(cv):                              # one great pair of wings over three allies
    cv.glow((66, 40), 50, ORANGE, 160)
    wings(cv, "wings_spread", 66, 36, 112)
    for i, x in enumerate((40, 66, 92)):
        team_figure(cv, x, 92 - (i == 1) * 5, 28, (70, 28, 26))
    embers(cv, cv.rnd, 10, (14, 52, 118, 92), 1.3)


def card_cover_fire(cv):                                # a dome of flame over three allies
    cv.glow((66, 62), 48, RED, 150)
    for i, x in enumerate((46, 66, 86)):
        team_figure(cv, x, 92, 30, (60, 26, 28))
    for i, (col, w, off) in enumerate([(RED, 8, 0), (ORANGE, 5.5, 1.5), (GOLD, 3, 2.5)]):
        cv.ring((66, 90), 54 - off, w, col, a0=186, a1=354, squash=1.0, dark=1.2 if i == 0 else 0)
    for i in range(7):
        a = math.radians(200 + i * 23)
        flame(cv, (66 + math.cos(a) * 54, 90 + math.sin(a) * 54), 13 + (i % 3) * 3, 3.4, ang=a, seed=i, layers=False)


def card_rallying_flame(cv):                            # a raised torch flame the others gather round
    cv.glow((66, 38), 52, GOLD, 160)
    flame(cv, (66, 62), 54, 15, seed=11)
    cv.line((66, 62), (66, 92), 5, (90, 44, 28), dark=1.2)
    for x, h in ((30, 30), (46, 24), (88, 25), (104, 31)):
        team_figure(cv, x, 94, h, (74, 32, 24))
    for i in range(3):
        spark_star(cv, (34 + i * 32, 18 + (i % 2) * 8), 8, 4, .3 + i, HOT, dark=False)


def card_phoenix_embers(cv):                            # warm embers drifting down onto the team
    cv.glow((66, 30), 46, ORANGE, 150)
    wings(cv, "wings_folded", 66, 28, 46)
    for x, y, h in ((36, 26, 15), (98, 34, 17), (52, 58, 12), (84, 62, 13)):
        flame(cv, (x, y + h * .5), h, h * .24, seed=x)
    for i, x in enumerate((42, 66, 90)):
        team_figure(cv, x, 94, 24, (78, 36, 28))
    embers(cv, cv.rnd, 22, (16, 14, 116, 84), 1.7)


NEW_TEAM = [
    ("shared_skies", "Shared Skies", card_shared_skies, ((34, 14, 24), (110, 48, 20))),
    ("cover_fire", "Cover Fire", card_cover_fire, ((24, 10, 16), (86, 28, 18))),
    ("rallying_flame", "Rallying Flame", card_rallying_flame, ((36, 18, 14), (100, 52, 18))),
    ("phoenix_embers", "Phoenix Embers", card_phoenix_embers, ((28, 12, 20), (96, 40, 24))),
]
CARDS.update({k: (t, f) for k, t, f, b in NEW_TEAM})
BG.update({k: b for k, t, f, b in NEW_TEAM})


def make_card(name, w, h):
    top, bot = BG[name]
    cv = Cv(w, h, bg=(top, bot), seed=zlib.crc32(name.encode()) & 0xFFFF)
    # centre the 131.6-wide design space (card aspect) - design coords are authored for width ~132
    CARDS[name][1](cv)
    return cv.out()


# ---------------------------------------------------------------- power icons (transparent, bold single glyph, square)
def pw_burn(cv):
    cv.glow((50, 62), 40, RED, 160)
    flame(cv, (50, 82), 66, 19, seed=1)
    cv.circle((50, 70), 5, HOT)  # white-hot heart
    flame(cv, (24, 84), 28, 7, ang=-math.pi / 2 - .3, seed=4, layers=False)
    flame(cv, (76, 84), 22, 6, ang=-math.pi / 2 + .3, seed=6, layers=False)


def pw_flight(cv):
    cv.glow((50, 52), 40, ORANGE, 130)
    wings(cv, "wings_spread", 50, 50, 96)
    flame(cv, (50, 86), 22, 6, seed=3, layers=False)


def pw_wings_form(cv):
    cv.glow((50, 50), 40, RED, 140)
    wings(cv, "wings_folded", 50, 52, 66)
    cv.circle((50, 14), 7, GOLD, dark=1.2)


def pw_fire_intercept(cv):
    cv.glow((50, 52), 40, ORANGE, 140)
    cv.ring((50, 50), 34, 8, RED, a0=-40, a1=220, dark=1.2)
    cv.ring((50, 50), 34, 3.5, GOLD, a0=-40, a1=220, dark=0)
    cv.line((98, 96), (68, 70), 7, (220, 220, 232), dark=1.4)
    spark_star(cv, (60, 62), 24, 13, .5, (255, 214, 120))
    spark_star(cv, (60, 62), 11, 6, .5, HOT, dark=False)


def pw_cinder_wall(cv):
    cv.glow((50, 52), 42, RED, 140)
    for y, off in [(14, 0), (40, 1), (66, 0)]:
        for k in range(-1, 3):
            x0 = 2 + k * 48 + off * 24
            cv.poly([(x0, y), (x0 + 46, y), (x0 + 46, y + 22), (x0, y + 22)], (120, 58, 40), dark=1.4)
    for (x, y) in [(50, 40), (26, 66), (74, 66), (50, 14)]:
        cv.glow((x, y + 10), 8, ORANGE, 200)
    flame(cv, (50, 96), 26, 8, seed=2, layers=False)


def pw_slow_roast(cv):
    cv.glow((50, 70), 40, RED, 150)
    cv.line((8, 36), (92, 36), 5, (170, 160, 150), dark=1.4)
    cv.circle((50, 34), 17, (150, 76, 40), dark=1.4); cv.circle((45, 29), 7, (190, 110, 60))
    for x in [22, 40, 58, 76]:
        flame(cv, (x, 94), 28 + (x % 5) * 3, 8, seed=x, layers=False)


def pw_lingering_flame(cv):
    cv.glow((50, 40), 40, ORANGE, 150)
    cv.poly([(34, 58), (66, 58), (68, 98), (32, 98)], (210, 200, 180), dark=1.8)
    cv.line((50, 58), (50, 46), 3, (40, 30, 30), dark=1.0)
    flame(cv, (50, 50), 52, 15, seed=7)


def pw_everburn(cv):
    cv.glow((50, 52), 42, RED, 140)
    for col, w, d in [(RED, 10, 1.6), (ORANGE, 6, 0), (HOT, 2.4, 0)]:
        cv.ring((28, 54), 22, w, col, dark=d); cv.ring((72, 54), 22, w, col, dark=d)
    flame(cv, (50, 78), 40, 11, seed=9)


def pw_flashpoint(cv):
    cv.glow((50, 52), 44, ORANGE, 150)
    cv.poly([(30, 2), (76, 2), (58, 38), (86, 38), (36, 98), (54, 52), (24, 52)], RED, dark=1.6)
    cv.poly([(40, 12), (66, 12), (50, 44), (74, 44), (42, 84), (56, 50), (36, 50)], GOLD, dark=0)
    spark_star(cv, (82, 70), 20, 11, .4, (255, 214, 120)); spark_star(cv, (82, 70), 9, 5, .4, HOT, dark=False)


def pw_tailwind(cv):
    cv.glow((50, 52), 40, ORANGE, 110)
    for i, (y, w) in enumerate([(24, 6), (50, 7), (76, 6)]):
        wavy(cv, (6, y), (78, y - 4), 7, 1.1, w, [GOLD, HOT, ORANGE][i], ph=i * 1.5, dark=1.6)
        cv.ring((84, y - 4), 9 - i * 1.5, 4, [GOLD, HOT, ORANGE][i], a0=-80, a1=200, dark=1.2)


def pw_thermal(cv):
    cv.glow((50, 80), 42, RED, 170)
    for i, x in enumerate([30, 50, 70]):
        for j in range(5):
            cv.circle((x + 5 * math.sin(j * 1.6 + i), 76 - j * 16 - i * 3), 4 + j * 1.2, [GOLD, ORANGE, RED][(i + j) % 3], dark=1.0)
    flame(cv, (50, 98), 30, 24, seed=3)


def pw_ascendant(cv):
    cv.glow((50, 46), 40, GOLD, 140)
    cv.ring((50, 14), 11, 4, GOLD, dark=1.2)
    for i, (y, col) in enumerate([(24, GOLD), (48, ORANGE), (72, RED)]):
        cv.poly([(50, y), (96, y + 26), (50, y + 12), (4, y + 26)], col, dark=1.6)


def pw_apex_predator(cv):
    cv.glow((50, 50), 40, RED, 150)
    cv.circle((44, 52), 36, (124, 52, 34), dark=1.6); cv.circle((38, 44), 25, (160, 76, 44))
    cv.poly([(66, 38), (100, 58), (90, 62), (74, 76), (70, 62)], GOLD, dark=1.6)
    cv.circle((52, 42), 8, GOLD, dark=1.2); cv.circle((54, 42), 3.6, (14, 8, 8))
    cv.line((34, 32), (66, 32), 4.4, (30, 10, 10), dark=0)


def pw_slipstream(cv):
    cv.glow((60, 52), 40, ORANGE, 110)
    for i, (y, w) in enumerate([(26, 5), (44, 4), (62, 5), (80, 4)]):
        wavy(cv, (4 + i * 4, y), (66 + i * 4, y), 4, 1.5, w, [GOLD, ORANGE, HOT, ORANGE][i], ph=i, dark=1.4)
    cv.poly([(66, 52), (90, 36), (98, 46), (78, 66), (70, 64)], RED, dark=1.6)
    cv.poly([(70, 52), (88, 40), (92, 46), (78, 60)], GOLD, dark=0)



def pw_cinder_aura(cv):
    cv.glow((50, 50), 40, ORANGE, 150)
    cv.poly([(30, 18), (70, 18), (70, 82), (30, 82)], (214, 200, 170), dark=1.8)
    flame(cv, (50, 76), 40, 11, seed=5, layers=False)
    for i in range(10):
        a = i * 2 * math.pi / 10
        cv.circle((50 + math.cos(a) * 44, 50 + math.sin(a) * 44), 4, [GOLD, ORANGE, RED][i % 3], dark=1.0)


def pw_ring_of_fire(cv):
    cv.glow((50, 52), 42, RED, 150)
    for col, w, d in [(RED, 14, 1.6), (ORANGE, 9, 0), (GOLD, 4, 0)]:
        cv.ring((50, 52), 36, w, col, dark=d)
    cv.circle((50, 52), 7, HOT)


def pw_pyre_guard(cv):
    cv.glow((50, 52), 42, RED, 150)
    flame(cv, (50, 70), 56, 17, seed=2)
    cv.poly([(50, 36), (84, 48), (80, 80), (50, 98), (20, 80), (16, 48)], (96, 80, 90), dark=1.8)
    cv.poly([(50, 46), (74, 56), (72, 78), (50, 90), (28, 78), (26, 56)], (60, 44, 60), dark=0)
    flame(cv, (50, 84), 24, 8, seed=6, layers=False)


def pw_phoenix_rebirth(cv):
    cv.glow((50, 50), 44, GOLD, 170)
    flame(cv, (50, 90), 74, 18, seed=1)
    feather_wing(cv, (46, 60), -1, 40, -.1, n=5, seed=3)
    feather_wing(cv, (54, 60), 1, 40, .1, n=5, seed=4)
    cv.circle((50, 36), 8, GOLD, dark=1.4)


POWERS = {"burn_power": pw_burn, "flight_power": pw_flight, "wings_form_power": pw_wings_form,
          "fire_intercept_power": pw_fire_intercept, "cinder_wall_power": pw_cinder_wall}

POWERS.update({
    "slow_roast_power": pw_slow_roast,
    "lingering_flame_power": pw_lingering_flame,
    "everburn_power": pw_everburn,
    "flashpoint_power": pw_flashpoint,
    "tailwind_power": pw_tailwind,
    "thermal_power": pw_thermal,
    "ascendant_power": pw_ascendant,
    "apex_predator_power": pw_apex_predator,
    "slipstream_power": pw_slipstream,
})


POWERS.update({
    "cinder_aura_power": pw_cinder_aura,
    "ring_of_fire_power": pw_ring_of_fire,
    "pyre_guard_power": pw_pyre_guard,
    "phoenix_rebirth_power": pw_phoenix_rebirth,})


def pw_patient_flame(cv):
    cv.glow((50, 46), 42, GOLD, 150)
    flame(cv, (50, 66), 46, 12, seed=5, layers=True)
    cv.poly([(38, 66), (62, 66), (64, 98), (36, 98)], (222, 206, 176), dark=1.6)


def pw_pilot_light(cv):
    cv.glow((50, 54), 38, (90, 140, 255), 150)
    flame(cv, (50, 76), 34, 9, seed=4, layers=False)
    cv.circle((50, 62), 7, HOT)
    cv.poly([(38, 78), (62, 78), (68, 98), (32, 98)], (96, 90, 100), dark=1.6)


def pw_koujis_lesson(cv):
    cv.glow((50, 50), 42, GOLD, 140)
    cv.poly([(18, 16), (82, 16), (82, 88), (18, 88)], (226, 208, 170), dark=1.6)
    for y in (30, 42):
        cv.line((28, y), (72, y), 4, (130, 100, 80), dark=.4)
    flame(cv, (50, 78), 28, 9, seed=2, layers=False)


POWERS.update({"patient_flame_power": pw_patient_flame, "pilot_light_power": pw_pilot_light, "koujis_lesson_power": pw_koujis_lesson})


def pw_weak_spot_mark(cv):
    cv.glow((50, 52), 40, RED, 150)
    cv.ring((50, 52), 30, 6, RED, dark=1.0)
    cv.line((50, 14), (50, 90), 5, RED, dark=.6); cv.line((12, 52), (88, 52), 5, RED, dark=.6)
    cv.circle((50, 52), 6, HOT)


def pw_threat_scanner(cv):
    cv.glow((50, 52), 40, (60, 200, 170), 140)
    for r in (16, 30, 44):
        cv.ring((50, 54), r, 4, (60, 200, 170), dark=.8)
    cv.poly([(50, 54), (86, 24), (90, 40)], (130, 240, 210), dark=.4)
    cv.circle((70, 70), 5, RED)


def pw_full_scan(cv):
    cv.glow((50, 52), 40, (60, 200, 170), 140)
    cv.poly([(8, 52), (50, 24), (92, 52), (50, 80)], (232, 232, 220), dark=1.6)
    cv.circle((50, 52), 14, (60, 200, 170), dark=1.0); cv.circle((50, 52), 6, (20, 40, 40))


def pw_masters_eye(cv):
    cv.glow((50, 52), 40, GOLD, 150)
    cv.poly([(8, 52), (50, 24), (92, 52), (50, 80)], (232, 212, 170), dark=1.6)
    cv.circle((50, 52), 15, ORANGE, dark=1.2); cv.circle((50, 52), 7, (50, 20, 20))


def pw_order_of_the_aviators(cv):
    cv.glow((50, 52), 40, GOLD, 150)
    cv.poly([(50, 20), (76, 30), (72, 66), (50, 84), (28, 66), (24, 30)], (96, 80, 90), dark=1.8)
    feather_wing(cv, (30, 48), -1, 30, -.1, n=4, seed=2)
    feather_wing(cv, (70, 48), 1, 30, .1, n=4, seed=3)


def pw_white_heat(cv):
    cv.glow((50, 52), 44, (255, 240, 220), 200)
    flame(cv, (50, 92), 76, 20, seed=1, layers=True)
    cv.circle((50, 62), 11, (255, 252, 240), dark=.4)


def pw_masters_flame(cv):
    cv.glow((50, 52), 44, GOLD, 190)
    feather_wing(cv, (44, 58), -1, 38, -.1, n=5, seed=1)
    feather_wing(cv, (56, 58), 1, 38, .1, n=5, seed=2)
    flame(cv, (50, 90), 62, 16, seed=4, layers=True)
    cv.ring((50, 34), 14, 4, GOLD, dark=1.0)


POWERS.update({"weak_spot_mark_power": pw_weak_spot_mark, "threat_scanner_power": pw_threat_scanner, "full_scan_power": pw_full_scan,
               "masters_eye_power": pw_masters_eye, "order_of_the_aviators_power": pw_order_of_the_aviators,
               "white_heat_power": pw_white_heat, "masters_flame_power": pw_masters_flame})


def make_power(name, size):
    cv = Cv(size, size, seed=3)
    POWERS[name](cv)
    return cv.out()


# ---------------------------------------------------------------- relics (unchanged)
def ash(size, seed, emb):
    random.seed(seed); n = size * S
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for _ in range(260):
        a = random.random() * math.pi; r = random.random() ** 0.6
        x = n / 2 + math.cos(a) * r * n * 0.36 * random.uniform(.8, 1.2); y = n * 0.78 - math.sin(a) * r * n * 0.30 * random.uniform(.6, 1.1)
        g = int(random.uniform(70, 150)); rad = random.uniform(.02, .06) * n
        d.ellipse([x - rad, y - rad, x + rad, y + rad], fill=(g, g - 4, g - 8, 255))
    d.ellipse([n * .12, n * .74, n * .9, n * .86], fill=(55, 52, 50, 255))
    for _ in range(120):
        a = random.random() * math.pi; r = random.random() ** 0.6
        x = n / 2 + math.cos(a) * r * n * 0.33; y = n * 0.76 - math.sin(a) * r * n * 0.27
        g = int(random.uniform(110, 175)); rad = random.uniform(.01, .03) * n
        d.ellipse([x - rad, y - rad, x + rad, y + rad], fill=(g, g - 4, g - 8, 255))
    if emb:
        for _ in range(14):
            a = random.random() * math.pi; r = random.random() ** 0.7 * 0.8
            x = n / 2 + math.cos(a) * r * n * 0.33; y = n * 0.74 - math.sin(a) * r * n * 0.26; rad = random.uniform(.012, .03) * n
            d.ellipse([x - rad * 2.2, y - rad * 2.2, x + rad * 2.2, y + rad * 2.2], fill=(217, 56, 30, 110))
            d.ellipse([x - rad, y - rad, x + rad, y + rad], fill=(255, 190, 70, 255))
    return im.filter(ImageFilter.GaussianBlur(S * 0.6)).resize((size, size), Image.LANCZOS)


def card_art(name, w, h):
    """Design space is 100 high; widen the canvas by centring a 100-high design on a w/h canvas (shift = (w/h*100-131.6)/2)."""
    return make_card(name, w, h)



# ---------------------------------------------------------------- relics + potions, batch 6 (ITEMS_V1)
def _poly(d, k, pts, fill, outline=None, w=0):
    d.polygon([(x * k, y * k) for x, y in pts], fill=fill, outline=outline)


def _icon(kind, size):
    """Relic icons, reworked 2026-11-30 (CARD_ROADMAP 6x): each one is a book object. Design space 100x100."""
    n = size * S; k = n / 100.0
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    INK = (34, 18, 16, 255)
    def P(pts): return [(x * k, y * k) for x, y in pts]
    def el(x0, y0, x1, y1, fill, outline=None, w=0): d.ellipse([x0 * k, y0 * k, x1 * k, y1 * k], fill=fill, outline=outline, width=int(w * k))
    def poly(pts, fill, outline=None): d.polygon(P(pts), fill=fill, outline=outline)
    def ln(pts, fill, w): d.line(P(pts), fill=fill, width=max(1, int(w * k)), joint="curve")
    def rr(x0, y0, x1, y1, r, fill, outline=None, w=0): d.rounded_rectangle([x0 * k, y0 * k, x1 * k, y1 * k], radius=int(r * k), fill=fill, outline=outline, width=int(w * k))
    def arc(x0, y0, x1, y1, a0, a1, fill, w): d.arc([x0 * k, y0 * k, x1 * k, y1 * k], a0, a1, fill=fill, width=int(w * k))
    def feather(base, ang, length, width, body, tip, tipfrac=.28):
        """One real feather (rounded vane, shaft, coloured tip). ang in radians, 0 = pointing right."""
        bx, by = base; ca, sa = math.cos(ang), math.sin(ang)
        def at(t, s): return (bx + ca * t * length - sa * s * width, by + sa * t * length + ca * s * width)
        side = [at(t, math.sin(math.pi * t ** .75) ** .5) for t in [i / 10 for i in range(11)]]
        other = [at(t, -math.sin(math.pi * t ** .75) ** .5 * .8) for t in [i / 10 for i in range(10, -1, -1)]]
        poly(side + other, body)
        tside = [p for t, p in zip([i / 10 for i in range(11)], side) if t >= 1 - tipfrac]
        tother = [p for t, p in zip([i / 10 for i in range(10, -1, -1)], other) if t >= 1 - tipfrac]
        poly(tside + tother, tip)
        ln([at(0, 0), at(.9, 0)], (110, 26, 18, 255), 1.0)
    if kind == "koujis_watch":  # the Order's sleek wristwatch, threat letter A on the screen
        rr(36, 2, 64, 30, 4, (70, 46, 34, 255)); rr(36, 70, 64, 98, 4, (70, 46, 34, 255))
        for y in (10, 18, 80, 88): ln([(40, y), (60, y)], (50, 32, 24, 255), 1.5)
        rr(18, 20, 82, 80, 14, (60, 62, 70, 255), outline=(180, 184, 196, 255), w=3)
        rr(26, 28, 74, 72, 8, (20, 40, 44, 255)); rr(28, 30, 72, 70, 7, (24, 70, 70, 255))
        poly([(50, 34), (66, 66), (59, 66), (55.5, 57), (44.5, 57), (41, 66), (34, 66)], RED)
        poly([(50, 44), (53.5, 52), (46.5, 52)], (24, 70, 70, 255))
        rr(82, 44, 88, 56, 2, (180, 184, 196, 255))
    elif kind == "cinder_charm":  # Dad's Coffee Mug: half-drunk, yellow "working late" sticky note
        for i, x in enumerate((38, 52, 64)):
            ln([(x, 30), (x - 4, 22), (x + 2, 14), (x - 2, 6)], (220, 220, 220, 150), 2.4)
        el(72, 40, 96, 72, None, outline=(236, 226, 206, 255), w=6)
        poly([(18, 34), (78, 34), (74, 92), (22, 92)], (236, 226, 206, 255))
        el(18, 28, 78, 40, (236, 226, 206, 255)); el(22, 30, 74, 38, (92, 54, 30, 255))
        poly([(60, 28), (66, 28), (63, 34)], (0, 0, 0, 0))  # the chip in the rim
        poly([(58, 29), (67, 29), (63.5, 35)], (205, 192, 168, 255))
        poly([(26, 52), (52, 48), (55, 74), (29, 78)], (250, 222, 80, 255))
        ln([(31, 58), (49, 55.5)], (90, 80, 60, 255), 1.6); ln([(32, 64), (46, 62)], (90, 80, 60, 255), 1.6)
        ln([(24, 88), (72, 88)], (205, 192, 168, 255), 2)
    elif kind == "hawks_feather":  # one red feather with a gold tip, drifting down
        feather((22, 88), -math.pi / 3.1, 84, 15, (196, 44, 32, 255), GOLD)
        for t in (.35, .55):
            x, y = 22 + math.cos(-math.pi / 3.1) * 84 * t, 88 + math.sin(-math.pi / 3.1) * 84 * t
            ln([(x, y), (x + 11, y + 4)], (0, 0, 0, 0), 2.2)
        ln([(14, 96), (24, 86)], (230, 210, 170, 255), 2.2)
    elif kind == "heat_plate":  # Kouji's Barrier: a hex-pattern dome over the house
        el(6, 76, 94, 96, (70, 90, 50, 255))
        rr(30, 56, 70, 86, 2, (232, 216, 186, 255)); poly([(24, 58), (50, 36), (76, 58)], RED)
        rr(45, 70, 55, 86, 1, (110, 70, 44, 255)); rr(33, 63, 41, 71, 1, (255, 220, 120, 255)); rr(59, 63, 67, 71, 1, (255, 220, 120, 255))
        dome = Image.new("RGBA", im.size, (0, 0, 0, 0)); dd = ImageDraw.Draw(dome)
        dd.pieslice([8 * k, 8 * k, 92 * k, 172 * k], 180, 360, fill=(255, 200, 90, 45))
        for r_ in range(14):
            for c_ in range(8):
                cx_, cy_ = 4 + c_ * 13 + (6.5 if r_ % 2 else 0), 10 + r_ * 11
                hexp = [(cx_ + 6 * math.cos(a), cy_ + 6 * math.sin(a)) for a in [i * math.pi / 3 + math.pi / 6 for i in range(6)]]
                dd.line(P(hexp + hexp[:1]), fill=(255, 220, 120, 160), width=max(1, int(1.1 * k)))
        mask = Image.new("L", im.size, 0); ImageDraw.Draw(mask).pieslice([8 * k, 8 * k, 92 * k, 172 * k], 180, 360, fill=255)
        im.paste(Image.alpha_composite(im, dome), (0, 0), mask); d = ImageDraw.Draw(im)
        arc(8, 8, 92, 172, 180, 360, GOLD, 3)
    elif kind == "sitting_stone":  # Front Yard Grass: green tufts, one flower singed by a fireball
        for i, (x, h, lean) in enumerate([(14, 46, -8), (24, 60, -4), (34, 50, 3), (46, 66, -2), (58, 54, 6), (70, 62, 2), (82, 48, 9), (90, 40, 4)]):
            g = (70 + i * 9 % 40, 150 + i * 7 % 40, 60, 255)
            poly([(x - 5, 94), (x + 5, 94), (x + lean, 94 - h)], g)
        ln([(62, 92), (60, 40)], (60, 120, 50, 255), 3)
        for a in range(6):
            ang = a * math.pi / 3
            col = (60, 40, 36, 255) if a in (0, 1) else (250, 236, 120, 255)
            el(60 + math.cos(ang) * 8 - 6, 34 + math.sin(ang) * 8 - 6, 60 + math.cos(ang) * 8 + 6, 34 + math.sin(ang) * 8 + 6, col)
        el(55, 29, 65, 39, ORANGE)
        for (x, y, r_) in ((74, 22, 2.4), (80, 14, 1.6), (70, 12, 1.2)): el(x - r_, y - r_, x + r_, y + r_, (255, 150, 60, 230))
    elif kind == "gem_fragment":  # Mini-Sunpo Shard: the purple shard, cracked
        _poly(d, k, [(50, 8), (84, 40), (62, 92), (30, 80), (16, 38)], (104, 62, 178, 255))
        _poly(d, k, [(50, 8), (84, 40), (50, 48)], (160, 112, 236, 255)); _poly(d, k, [(50, 48), (62, 92), (30, 80)], (64, 32, 116, 255))
        _poly(d, k, [(50, 8), (50, 48), (16, 38)], (214, 186, 255, 255))
        ln([(70, 28), (58, 44), (64, 54), (50, 70), (54, 82)], (245, 230, 255, 255), 2.2)
        for (x, y, r_) in ((84, 14, 4), (14, 66, 3)):
            poly([(x, y - r_ * 2), (x + r_ * .5, y - r_ * .5), (x + r_ * 2, y), (x + r_ * .5, y + r_ * .5), (x, y + r_ * 2), (x - r_ * .5, y + r_ * .5), (x - r_ * 2, y), (x - r_ * .5, y - r_ * .5)], (230, 210, 255, 255))
    elif kind == "shockwave_core":  # Alpha's Cracked Gem: the Alpha's round mini-Sunpo gem, split, a shockwave ring around it
        for r_, a_ in ((47, 90), (40, 150)):
            d.ellipse([(50 - r_) * k, (50 - r_) * k, (50 + r_) * k, (50 + r_) * k], outline=(255, 130, 50, a_), width=int(3.5 * k))
        hexo = [(50 + 30 * math.cos(a), 50 + 30 * math.sin(a)) for a in [i * math.pi / 4 + math.pi / 8 for i in range(8)]]
        poly(hexo, (110, 60, 180, 255))
        hexi = [(50 + 16 * math.cos(a), 50 + 16 * math.sin(a)) for a in [i * math.pi / 4 + math.pi / 8 for i in range(8)]]
        poly(hexi, (176, 130, 240, 255))
        for i in range(8):
            ln([hexo[i], hexi[i]], (80, 40, 140, 255), 1.4)
        poly([hexi[5], hexi[6], (50, 50)], (226, 206, 255, 255))
        ln([(50, 18), (46, 34), (55, 46), (44, 60), (51, 82)], (30, 12, 40, 255), 3.4)
        ln([(55, 46), (68, 50)], (30, 12, 40, 255), 2.2)
    elif kind == "wings_of_living_fire":  # red FEATHERED wings, gold tips; the flames only stream off behind them
        def flame_streak(x, y, length, lean, w_):
            outer = [(x - w_, y), (x - w_ * .6 + lean * .3, y + length * .45), (x + lean, y + length), (x + w_ * .6 + lean * .5, y + length * .4), (x + w_, y)]
            inner = [(x - w_ * .45, y), (x + lean * .6 - w_ * .2, y + length * .5), (x + lean * .8, y + length * .78), (x + w_ * .35 + lean * .4, y + length * .4), (x + w_ * .45, y)]
            poly(outer, (240, 110, 30, 235)); poly(inner, (255, 214, 110, 245))
        for (x, ln_, lean, w_) in ((32, 24, -8, 5), (42, 32, -4, 5.5), (50, 36, 0, 6), (58, 32, 4, 5.5), (68, 24, 8, 5)):
            flame_streak(x, 60, ln_, lean, w_)
        for sx in (-1, 1):
            sh, wr = (50 + sx * 5, 56), (50 + sx * 24, 30)
            for j in range(7):                       # long flight feathers hanging off the arm, longest at the wrist
                t = j / 6
                rx, ry = sh[0] + (wr[0] - sh[0]) * t, sh[1] + (wr[1] - sh[1]) * t
                ang = math.radians(35 - 85 * t)      # from down-out at the shoulder to up-out at the wrist (right wing)
                if sx < 0: ang = math.pi - ang
                feather((rx, ry), ang, 17 + 15 * t, 5.6, (178 + j * 8, 34 + j * 5, 28, 255), GOLD, tipfrac=.3)
            poly([sh, (wr[0] - sx * 2, wr[1] - 4), (wr[0] + sx * 4, wr[1] + 2), (sh[0] + sx * 18, sh[1] + 2), (sh[0], sh[1] + 6)], (150, 28, 22, 255))
            for j in range(4):                       # small covert feathers along the arm
                t = .15 + j * .22
                cx_, cy_ = sh[0] + (wr[0] - sh[0]) * t, sh[1] + (wr[1] - sh[1]) * t + 4
                el(cx_ - 5, cy_ - 4, cx_ + 5, cy_ + 5, (196, 48, 34, 255))
        el(44, 48, 56, 62, (120, 22, 18, 255))
    elif kind == "instinct_flame":  # Melted Bullet: a bullet whose tip has melted and is dripping
        rr(36, 50, 64, 92, 3, (200, 150, 60, 255)); rr(34, 86, 66, 94, 2, (170, 120, 46, 255))
        ln([(42, 54), (42, 84)], (240, 200, 110, 255), 2.2)
        poly([(36, 52), (64, 52), (66, 40), (60, 30), (54, 26), (46, 28), (40, 34), (34, 42)], (150, 154, 164, 255))
        poly([(46, 28), (54, 26), (60, 30), (62, 22), (58, 14), (52, 18)], (255, 150, 60, 255))
        el(51, 12, 59, 20, HOT)
        for (x, y0, y1) in ((38, 50, 62), (63, 48, 58), (49, 52, 66)):
            ln([(x, y0), (x, y1)], (150, 154, 164, 255), 3); el(x - 2.2, y1 - 2, x + 2.2, y1 + 2.6, (150, 154, 164, 255))
    elif kind == "five_hour_candle":  # 7 AM Sharp: the alarm clock, dented from the slap, hands at seven
        ln([(28, 86), (20, 96)], INK, 4); ln([(72, 86), (80, 96)], INK, 4)
        el(10, 8, 38, 34, RED, outline=INK, w=2); el(62, 8, 90, 34, RED, outline=INK, w=2)
        ln([(40, 10), (60, 10)], INK, 3); ln([(50, 10), (50, 18)], INK, 3)
        poly([(70, 10), (78, 14), (74, 6)], (0, 0, 0, 0)); poly([(68, 9), (76, 13), (73, 6)], (140, 24, 18, 255))
        el(12, 18, 88, 94, RED, outline=INK, w=2.5); el(20, 26, 80, 86, (250, 240, 215, 255))
        for i in range(12):
            a = i * math.pi / 6
            ln([(50 + math.cos(a) * 25, 56 + math.sin(a) * 25), (50 + math.cos(a) * 28, 56 + math.sin(a) * 28)], INK, 2)
        a7 = math.radians(90 + 60); ln([(50, 56), (50 + math.cos(a7) * 16, 56 + math.sin(a7) * 16)], INK, 4)
        ln([(50, 56), (50, 33)], INK, 3); el(47, 53, 53, 59, RED)
        for (x0, y0, x1, y1) in ((4, 4, 10, 12), (92, 4, 86, 12), (50, -2, 50, 4)): ln([(x0, y0), (x1, y1)], (255, 210, 90, 255), 2.4)
    elif kind == "anomaly_tracker":  # Shattered Watch: cracked face, glass flying off, fire talon marks across it
        rr(36, 2, 64, 26, 4, (70, 46, 34, 255)); rr(36, 74, 64, 98, 4, (70, 46, 34, 255))
        rr(18, 20, 82, 80, 14, (60, 62, 70, 255), outline=(180, 184, 196, 255), w=3)
        rr(26, 28, 74, 72, 8, (16, 24, 28, 255))
        for pts in ([(50, 50), (34, 30)], [(50, 50), (72, 36)], [(50, 50), (30, 64)], [(50, 50), (62, 70)], [(42, 40), (36, 46)], [(60, 42), (66, 50)]):
            ln(pts, (200, 230, 230, 255), 1.6)
        for (x, y, s_) in ((86, 18, 5), (92, 30, 3.5), (10, 76, 4)):
            poly([(x, y - s_), (x + s_, y + s_ * .4), (x - s_ * .6, y + s_)], (200, 230, 240, 220))
        for off in (-12, 0, 12):
            poly([(28 + off, 22), (32 + off, 22), (78 + off - 6, 80), (74 + off - 6, 80)], ORANGE)
            ln([(30 + off, 24), (75 + off - 6, 78)], (255, 230, 150, 255), 1.4)
    return im.filter(ImageFilter.GaussianBlur(S * 0.4)).resize((size, size), Image.LANCZOS)


def _outline(im):
    a = im.split()[3].filter(ImageFilter.MaxFilter(5))
    out = Image.new("RGBA", im.size, (0, 0, 0, 0)); out.paste((20, 6, 6, 255), mask=a)
    return out


def _potion(kind, size=256):
    """Potion icons, reworked 2026-11-30: each one is the book object its name says. Design space 100x100."""
    n = size * S; k = n / 100.0
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    INK = (34, 18, 16, 255)
    def P(pts): return [(x * k, y * k) for x, y in pts]
    def el(x0, y0, x1, y1, fill, outline=None, w=0): d.ellipse([x0 * k, y0 * k, x1 * k, y1 * k], fill=fill, outline=outline, width=int(w * k))
    def poly(pts, fill, outline=None): d.polygon(P(pts), fill=fill, outline=outline)
    def ln(pts, fill, w): d.line(P(pts), fill=fill, width=max(1, int(w * k)), joint="curve")
    def rr(x0, y0, x1, y1, r, fill, outline=None, w=0): d.rounded_rectangle([x0 * k, y0 * k, x1 * k, y1 * k], radius=int(r * k), fill=fill, outline=outline, width=int(w * k))
    def arc(x0, y0, x1, y1, a0, a1, fill, w): d.arc([x0 * k, y0 * k, x1 * k, y1 * k], a0, a1, fill=fill, width=int(w * k))
    def flame(cx, by, h, w, outer, inner):
        poly([(cx, by - h), (cx + w * .55, by - h * .45), (cx + w * .5, by - h * .1), (cx, by), (cx - w * .5, by - h * .1), (cx - w * .55, by - h * .45)], outer)
        poly([(cx, by - h * .6), (cx + w * .28, by - h * .3), (cx, by - h * .05), (cx - w * .28, by - h * .3)], inner)
    def wave(x0, x1, y, amp, fill, w, steps=14, phase=0.0):
        ln([(x0 + (x1 - x0) * i / steps, y + amp * math.sin(phase + i * 1.4)) for i in range(steps + 1)], fill, w)
    def feather(base, ang, length, width, body, tip, tipfrac=.3):
        bx, by = base; ca, sa = math.cos(ang), math.sin(ang)
        def at(t, s): return (bx + ca * t * length - sa * s * width, by + sa * t * length + ca * s * width)
        ts = [i / 10 for i in range(11)]
        side = [at(t, math.sin(math.pi * t ** .75) ** .5) for t in ts]
        other = [at(t, -math.sin(math.pi * t ** .75) ** .5 * .8) for t in reversed(ts)]
        poly(side + other, body)
        poly([q for t, q in zip(ts, side) if t >= 1 - tipfrac] + [q for t, q in zip(list(reversed(ts)), other) if t >= 1 - tipfrac], tip)
        ln([at(0, 0), at(.9, 0)], (110, 26, 18, 255), 1.0)
    if kind == "flame_tonic":  # Spiciest Ramen: red-hot broth, chillies, chopsticks, steam that turns into fire
        for x, h in ((34, 26), (50, 34), (66, 24)):
            flame(x, 44, h, 13, (240, 120, 30, 230), (255, 220, 90, 255))
        ln([(58, 8), (88, 44)], (150, 100, 60, 255), 3.4); ln([(66, 6), (92, 40)], (170, 116, 70, 255), 3.4)
        el(8, 40, 92, 58, (40, 14, 10, 255))
        poly([(8, 49), (92, 49), (84, 74), (68, 88), (32, 88), (16, 74)], (200, 40, 30, 255))
        for x in range(22, 82, 12): poly([(x, 60), (x + 5, 66), (x, 72), (x - 5, 66)], (250, 236, 220, 255))
        rr(34, 86, 66, 94, 3, (150, 30, 22, 255))
        el(12, 42, 88, 56, (180, 30, 20, 255))
        for i, y in enumerate((46, 49.5, 53)): wave(22, 78, y, 1.6, (250, 214, 130, 255), 2.0, phase=i)
        poly([(56, 44), (70, 42), (75, 46), (60, 50)], (230, 40, 30, 255)); ln([(70, 42), (74, 39)], (60, 140, 50, 255), 1.6)
        poly([(28, 46), (40, 43), (44, 47), (32, 51)], (235, 60, 25, 255)); ln([(40, 43), (43, 40)], (60, 140, 50, 255), 1.6)
        el(44, 44, 54, 50, (250, 248, 238, 255)); el(47, 45.5, 51, 48.5, (250, 190, 40, 255))
    elif kind == "feather_draught":  # Six-Legged Chicken: roast chicken with SIX drumsticks, feathers lifting off
        feather((70, 32), -math.pi / 2.6, 30, 6, (196, 44, 32, 255), GOLD)
        feather((24, 30), -math.pi / 1.6, 26, 5, (230, 225, 210, 255), (200, 196, 182, 255))
        el(8, 82, 92, 96, (226, 230, 236, 255), outline=(150, 156, 166, 255), w=1.5)
        legs = [(18, 70, -150), (24, 80, 165), (36, 86, 120), (64, 86, 60), (76, 80, 15), (82, 70, -30)]
        for x, y, a in legs:
            r = math.radians(a); ex, ey = x + math.cos(r) * 14, y + math.sin(r) * 9
            ln([(x, y), (ex, ey)], (176, 96, 40, 255), 7)
            el(ex - 4, ey - 3.5, ex + 4, ey + 3.5, (246, 236, 214, 255))
        el(16, 46, 84, 88, (186, 104, 40, 255))
        el(22, 48, 76, 78, (212, 136, 60, 255))
        el(30, 52, 58, 66, (236, 176, 96, 255))
        for x, y in ((40, 74), (56, 70), (64, 58)): ln([(x - 3, y), (x + 3, y - 2)], (150, 76, 30, 255), 1.4)
    elif kind == "ward_flask":  # Dad's Burnt Eggs: a frying pan held up like a shield, two charred eggs, smoke
        for x in (34, 52, 68):
            ln([(x, 30), (x - 4, 22), (x + 3, 14), (x - 2, 6)], (120, 120, 120, 170), 3)
        ln([(78, 70), (98, 88)], (40, 34, 34, 255), 8); ln([(90, 81), (97, 87)], (90, 60, 40, 255), 7)
        el(6, 30, 86, 98, (38, 38, 42, 255), outline=(90, 92, 100, 255), w=3)
        el(12, 36, 80, 92, (58, 58, 64, 255))
        for cx, cy in ((34, 58), (58, 70)):
            poly([(cx - 16, cy), (cx - 12, cy - 10), (cx - 2, cy - 14), (cx + 10, cy - 12), (cx + 16, cy - 2), (cx + 12, cy + 10), (cx, cy + 14), (cx - 12, cy + 10)], (34, 24, 18, 255))
            poly([(cx - 12, cy), (cx - 9, cy - 8), (cx - 1, cy - 11), (cx + 8, cy - 9), (cx + 12, cy - 1), (cx + 9, cy + 7), (cx, cy + 10), (cx - 9, cy + 7)], (226, 212, 180, 255))
            el(cx - 6, cy - 6, cx + 6, cy + 6, (150, 90, 20, 255)); el(cx - 4, cy - 5, cx + 3, cy + 2, (210, 130, 30, 255))
            el(cx - 9, cy + 2, cx - 4, cy + 6, (60, 40, 26, 255)); el(cx + 5, cy - 7, cx + 9, cy - 3, (60, 40, 26, 255))
        arc(12, 36, 80, 92, 200, 250, (130, 134, 144, 255), 2)
    elif kind == "scouts_drop":  # DNA Scan: a double helix inside the Watch's red target reticle, scan line sweeping
        el(8, 8, 92, 92, (14, 34, 38, 235), outline=(90, 200, 200, 255), w=2)
        for i in range(13):
            t = i / 12; y = 16 + t * 68; ph = t * math.pi * 2.4
            ln([(50 + 18 * math.sin(ph), y), (50 - 18 * math.sin(ph), y)], (90, 200, 200, 200), 1.6)
        for sgn, col in ((1, (120, 240, 230, 255)), (-1, (250, 120, 90, 255))):
            ln([(50 + sgn * 18 * math.sin(j / 40 * math.pi * 2.4), 16 + j / 40 * 68) for j in range(41)], col, 3.2)
        for a0 in (20, 110, 200, 290): arc(14, 14, 86, 86, a0, a0 + 50, RED, 4)
        for a, b in (((50, 2), (50, 16)), ((50, 84), (50, 98)), ((2, 50), (16, 50)), ((84, 50), (98, 50))): ln([a, b], RED, 3)
        rr(14, 56, 86, 59, 1, (150, 255, 240, 170))
        poly([(68, 20), (80, 40), (74, 40), (72, 36), (64, 36), (62, 40), (56, 40)], (255, 220, 90, 255)); poly([(68, 27), (70, 32), (66, 32)], (14, 34, 38, 255))
    elif kind == "pilot_light_vial":  # Pilot Light Vial: a corked glass vial keeping one small blue flame alive
        glow = Image.new("RGBA", im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
        gd.ellipse([24 * k, 40 * k, 76 * k, 96 * k], fill=(80, 150, 255, 120)); im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(8 * k)))
        rr(38, 4, 62, 20, 4, (170, 120, 76, 255)); ln([(41, 9), (59, 9)], (140, 96, 58, 255), 1.4); ln([(41, 14), (59, 14)], (140, 96, 58, 255), 1.4)
        rr(34, 18, 66, 24, 2, (190, 210, 222, 255))
        poly([(38, 24), (62, 24), (62, 42), (80, 62), (80, 84), (70, 96), (30, 96), (20, 84), (20, 62), (38, 42)], (150, 196, 230, 235), outline=(220, 236, 246, 255))
        poly([(24, 64), (76, 64), (76, 84), (68, 92), (32, 92), (24, 84)], (40, 70, 140, 235))
        rr(36, 86, 64, 92, 2, (70, 74, 86, 255)); rr(47, 80, 53, 87, 1, (110, 114, 126, 255))
        flame(50, 81, 30, 20, (60, 120, 255, 255), (170, 230, 255, 255))
        ln([(26, 64), (26, 82)], (255, 255, 255, 170), 2.4); ln([(42, 28), (42, 40)], (255, 255, 255, 150), 2)
    elif kind == "phoenix_ash":  # Phoenix Ash: a dish of grey ash, embers still glowing, a fire feather rising out of it
        glow = Image.new("RGBA", im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
        gd.ellipse([20 * k, 8 * k, 80 * k, 70 * k], fill=(255, 120, 40, 120)); im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(9 * k)))
        feather((40, 66), -math.pi / 2.35, 58, 12, (220, 60, 30, 255), GOLD)
        for x, y, r in ((24, 40, 2.2), (72, 30, 2.6), (64, 14, 1.8), (30, 22, 1.6), (78, 52, 1.8)):
            el(x - r, y - r, x + r, y + r, (255, 190, 70, 255))
        el(8, 76, 92, 96, (120, 80, 50, 255)); el(12, 74, 88, 88, (150, 104, 64, 255))
        poly([(16, 80), (28, 66), (42, 62), (58, 62), (72, 66), (84, 80)], (150, 146, 140, 255))
        poly([(26, 74), (36, 66), (50, 64), (64, 66), (74, 74)], (186, 182, 176, 255))
        for x, y in ((34, 74), (50, 70), (62, 75), (44, 78), (70, 79)):
            el(x - 2.4, y - 1.6, x + 2.4, y + 1.6, (255, 120, 40, 255)); el(x - 1, y - .8, x + 1, y + .8, (255, 230, 140, 255))
    out = im.filter(ImageFilter.GaussianBlur(S * 0.4)).resize((size, size), Image.LANCZOS)
    a = out.split()[3].point(lambda v: 255 if v > 40 else 0).filter(ImageFilter.MaxFilter(5))
    base = Image.new("RGBA", out.size, (0, 0, 0, 0)); base.paste(INK, mask=a)
    base.alpha_composite(out); return base


RELIC_ART = ["koujis_watch", "cinder_charm", "hawks_feather", "heat_plate", "sitting_stone", "gem_fragment"]
BOSS_RELIC_ART = ["shockwave_core", "wings_of_living_fire", "instinct_flame", "five_hour_candle", "anomaly_tracker"]
POTION_ART = ["flame_tonic", "feather_draught", "ward_flask", "scouts_drop", "pilot_light_vial", "phoenix_ash"]


def make_items(sheet=None):
    os.makedirs(os.path.join(ROOT, "potions", "outline"), exist_ok=True)
    tiles = []
    for r in RELIC_ART:
        small = _icon(r, 94); big = _icon(r, 256)
        small.save(os.path.join(ROOT, "relics", r + ".png")); big.save(os.path.join(ROOT, "relics", "big", r + ".png"))
        _outline(small).save(os.path.join(ROOT, "relics", r + "_outline.png")); tiles.append((r, big))
    for pn in POTION_ART:
        im = _potion(pn); im.save(os.path.join(ROOT, "potions", pn + ".png")); _outline(im).save(os.path.join(ROOT, "potions", "outline", pn + ".png")); tiles.append((pn, im))
    if sheet:
        W = 256; out = Image.new("RGBA", (6 * (W + 10) + 10, 2 * (W + 30) + 10), (24, 24, 28, 255)); d = ImageDraw.Draw(out)
        for i, (label, t) in enumerate(tiles):
            x, y = 10 + (i % 6) * (W + 10), 10 + (i // 6) * (W + 30)
            out.paste(t, (x, y), t); d.text((x, y + W + 4), label, fill=(240, 230, 220, 255))
        out.save(sheet)


def make_potions(sheet=None, save=True):
    """Only the 6 potion icons (--potions <sheet> [--preview]); never touches card or relic art."""
    tiles = []
    for pn in POTION_ART:
        im = _potion(pn)
        if save:
            im.save(os.path.join(ROOT, "potions", pn + ".png")); _outline(im).save(os.path.join(ROOT, "potions", "outline", pn + ".png"))
        tiles.append((pn, im, im.resize((64, 64), Image.LANCZOS)))
    if sheet:
        W = 256; out = Image.new("RGBA", (6 * (W + 10) + 10, W + 110), (24, 24, 28, 255)); d = ImageDraw.Draw(out)
        for i, (label, t, sm) in enumerate(tiles):
            x = 10 + i * (W + 10); out.paste(t, (x, 10), t); out.paste(sm, (x + 96, W + 14), sm); d.text((x, W + 90), label, fill=(240, 230, 220, 255))
        out.convert("RGB").save(sheet)


def make_boss_relics(sheet=None):
    """Only the five Rare boss relics (--boss-relics <sheet>)."""
    tiles = []
    for r in BOSS_RELIC_ART:
        small = _icon(r, 94); big = _icon(r, 256)
        small.save(os.path.join(ROOT, "relics", r + ".png")); big.save(os.path.join(ROOT, "relics", "big", r + ".png"))
        _outline(small).save(os.path.join(ROOT, "relics", r + "_outline.png")); tiles.append((r, big))
    if sheet:
        W = 256; out = Image.new("RGBA", (5 * (W + 10) + 10, W + 40), (24, 24, 28, 255)); d = ImageDraw.Draw(out)
        for i, (label, t) in enumerate(tiles):
            x = 10 + i * (W + 10); out.paste(t, (x, 10), t); d.text((x, W + 14), label, fill=(240, 230, 220, 255))
        out.save(sheet)


def make_relics(sheet=None, save=True):
    """Only the 11 reworked relic icons (--relics <sheet>); never touches card or potion art."""
    tiles = []
    for r in RELIC_ART + BOSS_RELIC_ART:
        small = _icon(r, 94); big = _icon(r, 256)
        if save:
            small.save(os.path.join(ROOT, "relics", r + ".png")); big.save(os.path.join(ROOT, "relics", "big", r + ".png"))
            _outline(small).save(os.path.join(ROOT, "relics", r + "_outline.png"))
        tiles.append((r, big, small))
    if sheet:
        W = 256; cols = 6; out = Image.new("RGBA", (cols * (W + 10) + 10, 2 * (W + 130) + 10), (24, 24, 28, 255)); d = ImageDraw.Draw(out)
        for i, (label, t, sm) in enumerate(tiles):
            x, y = 10 + (i % cols) * (W + 10), 10 + (i // cols) * (W + 130)
            out.paste(t, (x, y), t); out.paste(sm, (x + 80, y + W + 6), sm); d.text((x, y + W + 106), label, fill=(240, 230, 220, 255))
        out.convert("RGB").save(sheet)


def main():
    sheet = None
    if "--relics" in sys.argv:
        make_relics(sys.argv[sys.argv.index("--relics") + 1], save="--preview" not in sys.argv); return
    if "--sheet" in sys.argv:
        sheet = sys.argv[sys.argv.index("--sheet") + 1]
    if "--potions" in sys.argv:
        make_potions(sys.argv[sys.argv.index("--potions") + 1], save="--preview" not in sys.argv); return
    if "--boss-relics" in sys.argv:
        make_boss_relics(sys.argv[sys.argv.index("--boss-relics") + 1]); return
    if "--items" in sys.argv:
        make_items(sys.argv[sys.argv.index("--items") + 1]); return
    make_items()
    os.makedirs(os.path.join(ROOT, "card_portraits", "big"), exist_ok=True)
    thumbs = []
    import scene_art   # book-moment cards are painted by scene_art.py now; never overwrite them here
    for name in CARDS:
        if name in scene_art.CARDS:
            continue
        small = make_card(name, 250, 190); big = make_card(name, 1000, 760)
        small.save(os.path.join(ROOT, "card_portraits", name + ".png")); big.save(os.path.join(ROOT, "card_portraits", "big", name + ".png"))
        thumbs.append((CARDS[name][0], small))
    ptb = []
    for p in POWERS:
        make_power(p, 64).save(os.path.join(ROOT, "powers", p + ".png")); big = make_power(p, 256)
        big.save(os.path.join(ROOT, "powers", "big", p + ".png")); ptb.append((p, big))
    for name, emb in [("ashes_of_the_master", False), ("embers_of_the_master", True)]:
        ash(94, 5, emb).save(os.path.join(ROOT, "relics", name + ".png")); ash(256, 5, emb).save(os.path.join(ROOT, "relics", "big", name + ".png"))
    if sheet:
        cols = 7; W, H = 250, 190; rows = (len(thumbs) + cols - 1) // cols
        im = Image.new("RGBA", (cols * (W + 10) + 10, rows * (H + 30) + 10 + 150 * ((len(ptb) + 11) // 12)), (24, 24, 28, 255)); d = ImageDraw.Draw(im)
        for i, (label, t) in enumerate(thumbs):
            x, y = 10 + (i % cols) * (W + 10), 10 + (i // cols) * (H + 30)
            im.paste(t, (x, y), t); d.text((x, y + H + 4), label, fill=(240, 230, 220, 255))
        for i, (label, t) in enumerate(ptb):
            x, y = 10 + (i % 12) * 140, rows * (H + 30) + 20 + (i // 12) * 150
            im.paste(t.resize((128, 128)), (x, y), t.resize((128, 128))); d.text((x, y + 130), label, fill=(240, 230, 220, 255))
        im.convert("RGB").save(sheet)


if __name__ == "__main__":
    main()
