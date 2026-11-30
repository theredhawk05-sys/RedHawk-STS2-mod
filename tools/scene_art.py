"""Scene card art v2: painted-light scenes for the book-moment cards (replaces their gen_art icons).

Everything code-drawn is lit: soft additive glows, bloom on hot colours, rim light, vignette, film grain.
RedHawk and Kouji are never drawn: they come from the user's own art (rh_sprite layers, art/kouji cut-outs),
only placed, scaled, rotated, recombined or hue-shifted.

Each card is a function f(s, u) with u in [0,1) the loop phase; every motion is periodic in u so the hover
loop closes, and u=0 is the static portrait.

    python tools/scene_art.py                # all scene cards -> card_portraits (+big) and card_anim sheets
    python tools/scene_art.py final_gem      # one card, plus tools/out/scene/<name>.gif and _big.png
    python tools/scene_art.py --sheet out.png
"""
import math, os, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rh_sprite as R

ROOT = os.path.join(HERE, "..", "RedHawkMod", "RedHawkMod", "images")
KOUJI = os.path.join(HERE, "..", "art", "kouji")
TAU = 2 * math.pi
FRAMES, FPS = 12, 10
WU = 131.6  # design width in units (height is 100)

RED, ORANGE, GOLD, HOT = (217, 56, 30), (240, 120, 30), (255, 200, 80), (255, 250, 228)
BLUE_FIRE = ((40, 80, 220), (70, 150, 255), (160, 220, 255), (235, 250, 255))
FIRE = (RED, ORANGE, GOLD, HOT)
PURPLE = (150, 90, 230)


def c01(col, a=1.0):
    return np.array(col[:3], np.float32) / 255.0 * a


def osc(u, k=1, ph=0.0):
    return math.sin(TAU * k * u + ph)


class Sc:
    """Float RGB canvas in a 100-unit-high design space, supersampled."""

    def __init__(self, w, h, ss=2, seed=0, units_h=100.0, origin=(0.0, 0.0), transparent=False):
        """w,h output pixels; the canvas spans units_h units vertically starting at `origin` (top-left, in units).
        transparent=True keeps an alpha channel (VFX sheets); otherwise the art is opaque (card portraits)."""
        self.w, self.h, self.ss = w, h, ss
        self.W, self.H = w * ss, h * ss
        self.k = self.H / float(units_h)
        self.ox, self.oy = origin
        self.rgb = np.zeros((self.H, self.W, 3), np.float32)
        self.al = np.zeros((self.H, self.W), np.float32) if transparent else None
        self.rnd = random.Random(seed)
        yy, xx = np.mgrid[0:self.H, 0:self.W].astype(np.float32)
        self.xx, self.yy = xx / self.k + self.ox, yy / self.k + self.oy   # unit coordinates per pixel

    # ---------------------------------------------------------------- coordinates
    def P(self, p):
        return ((p[0] - self.ox) * self.k, (p[1] - self.oy) * self.k)

    # ---------------------------------------------------------------- fills
    def vgrad(self, stops):
        """stops: [(t, col)] top->bottom."""
        t = self.yy / 100.0
        ts = [s[0] for s in stops]
        for ch in range(3):
            self.rgb[..., ch] = np.interp(t, ts, [s[1][ch] / 255.0 for s in stops])

    def radial(self, c, r, col, a=1.0, add=True, power=2.0, squash=1.0):
        d = np.sqrt((self.xx - c[0]) ** 2 + ((self.yy - c[1]) / squash) ** 2) / max(r, 1e-3)
        m = np.clip(1 - d, 0, 1) ** power * a
        self._apply(m, col, add)

    def _apply(self, m, col, add=False, a=1.0):
        cc = c01(col)
        m = m * a
        if add:
            self.rgb += m[..., None] * cc
        else:
            self.rgb = self.rgb * (1 - m[..., None]) + m[..., None] * cc
            if self.al is not None:
                self.al = self.al * (1 - m) + m

    def mask(self):
        im = Image.new("L", (self.W, self.H), 0)
        return im, ImageDraw.Draw(im)

    def fill(self, mim, col, a=1.0, add=False, blur=0.0):
        if blur > 0:
            mim = mim.filter(ImageFilter.GaussianBlur(blur * self.k))
        m = np.asarray(mim, np.float32) / 255.0
        self._apply(m, col, add, a)

    def poly(self, pts, col, a=1.0, add=False, blur=0.0, outline=None, ow=0.6):
        if outline is not None:
            im, d = self.mask(); q = [self.P(p) for p in pts]
            d.polygon(q, fill=255); d.line(q + [q[0]], fill=255, width=max(1, int(ow * 2 * self.k)), joint="curve")
            self.fill(im, outline, a)
        im, d = self.mask(); d.polygon([self.P(p) for p in pts], fill=255)
        self.fill(im, col, a, add, blur)

    def circle(self, c, r, col, a=1.0, add=False, blur=0.0, outline=None, ow=0.6):
        if outline is not None:
            self.circle(c, r + ow, outline, a)
        im, d = self.mask(); x, y = self.P(c); rr = r * self.k
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=255)
        self.fill(im, col, a, add, blur)

    def ellipse(self, c, rx, ry, col, a=1.0, add=False, blur=0.0):
        im, d = self.mask(); x, y = self.P(c)
        d.ellipse([x - rx * self.k, y - ry * self.k, x + rx * self.k, y + ry * self.k], fill=255)
        self.fill(im, col, a, add, blur)

    def line(self, pts, w, col, a=1.0, add=False, blur=0.0):
        im, d = self.mask()
        d.line([self.P(p) for p in pts], fill=255, width=max(1, int(w * self.k)), joint="curve")
        self.fill(im, col, a, add, blur)

    def ring(self, c, r, w, col, a=1.0, add=False, blur=0.0, squash=1.0, a0=0, a1=360):
        n = 90
        pts = [(c[0] + math.cos(math.radians(a0 + (a1 - a0) * i / n)) * r,
                c[1] + math.sin(math.radians(a0 + (a1 - a0) * i / n)) * r * squash) for i in range(n + 1)]
        self.line(pts, w, col, a, add, blur)

    def glow(self, c, r, col, a=1.0):
        """Soft additive light (two falloffs: wide halo + tight core)."""
        self.radial(c, r, col, a * .55, power=2.2)
        self.radial(c, r * .45, col, a * .6, power=1.6)

    # ---------------------------------------------------------------- fire
    def tongue(self, base, h, w, ang=-90.0, u=0.0, ph=0.0, sway=0.18, n=16):
        """Flame tongue polygon: base point, height, half-width, direction (deg), animated sway."""
        a = math.radians(ang); ca, sa = math.cos(a), math.sin(a)
        nx, ny = -sa, ca
        L, Rr = [], []
        for i in range(n + 1):
            t = i / n
            wid = w * (math.sin(math.pi * min(1, t * 1.15 + .02)) ** .8) * (1 - t) ** .35 * (1.2 - .4 * t)
            off = h * sway * t ** 1.6 * (math.sin(TAU * u + ph + t * 3.1) + .35 * math.sin(2 * TAU * u + ph * 1.7 + t * 6))
            cx, cy = base[0] + ca * h * t + nx * off, base[1] + sa * h * t + ny * off
            L.append((cx + nx * wid, cy + ny * wid)); Rr.append((cx - nx * wid, cy - ny * wid))
        return L + Rr[::-1]

    def flame(self, base, h, w, ang=-90.0, u=0.0, ph=0.0, pal=FIRE, a=1.0, glow=True, sway=0.18):
        if glow:
            a_ = math.radians(ang)
            self.glow((base[0] + math.cos(a_) * h * .35, base[1] + math.sin(a_) * h * .35), h * .9, pal[0], .55 * a)
        self.poly(self.tongue(base, h * 1.05, w * 1.15, ang, u, ph, sway), pal[0], a, blur=.5)
        self.poly(self.tongue(base, h, w, ang, u, ph, sway), pal[1], a, blur=.25)
        self.poly(self.tongue(base, h * .7, w * .62, ang, u, ph + .4, sway), pal[2], a, blur=.2)
        self.poly(self.tongue(base, h * .36, w * .3, ang, u, ph + .8, sway * .6), pal[3], a, add=True, blur=.2)

    def fireball(self, c, r, u=0.0, pal=FIRE, a=1.0, spin=0.0):
        self.glow(c, r * 3.2, pal[0], .9 * a)
        self.circle(c, r * 1.05, pal[0], a, blur=.6)
        for i in range(7):  # licks around the rim
            ang = i / 7 * 360 + spin + 14 * osc(u, 1, i)
            b = (c[0] + math.cos(math.radians(ang)) * r * .6, c[1] + math.sin(math.radians(ang)) * r * .6)
            self.poly(self.tongue(b, r * (.9 + .25 * osc(u, 2, i * 1.3)), r * .42, ang, u, i), pal[1], a, blur=.3)
        self.circle(c, r * .78, pal[2], a, blur=.4)
        self.circle(c, r * .45, pal[3], a, add=True, blur=.5)

    # ---------------------------------------------------------------- particles
    def stream(self, seed, n, u, path, draw):
        """n looping particles: t=(u+offset)%1 along path(t, rnd)->(x,y); draw(x,y,t,i,rnd) with fade in/out."""
        rnd = random.Random(seed)
        for i in range(n):
            o = rnd.random(); r2 = random.Random(seed * 1000 + i)
            t = (u + o) % 1.0
            x, y = path(t, r2)
            draw(x, y, t, i, r2)

    def embers(self, seed, n, u, box, col=GOLD, rise=30, size=(.35, .9), drift=4, a=1.0):
        x0, y0, x1, y1 = box

        def path(t, r):
            return (r.uniform(x0, x1) + drift * math.sin(TAU * t + r.random() * 6), r.uniform(y0, y1) - rise * t)

        def draw(x, y, t, i, r):
            fade = min(1, t * 5) * min(1, (1 - t) * 3)
            s = r.uniform(*size)
            self.circle((x, y), s * 2.4, col, .25 * fade * a, add=True, blur=s)
            self.circle((x, y), s, HOT, .9 * fade * a, add=True)
        self.stream(seed, n, u, path, draw)

    def ash(self, seed, n, u, box, col=(30, 26, 28), fall=20, a=1.0):
        x0, y0, x1, y1 = box

        def path(t, r):
            return (r.uniform(x0, x1) + 3 * math.sin(TAU * t * 2 + r.random() * 6), r.uniform(y0, y1) + fall * t)

        def draw(x, y, t, i, r):
            fade = min(1, t * 5) * min(1, (1 - t) * 4)
            s = r.uniform(.3, .8); ang = r.random() * 6 + TAU * t
            pts = [(x + math.cos(ang + j * 2.1) * s * (1.4 if j == 0 else 1), y + math.sin(ang + j * 2.1) * s) for j in range(3)]
            self.poly(pts, col, .85 * fade * a)
        self.stream(seed, n, u, path, draw)

    def rays(self, c, n, r0, r1, col, a=.3, width=4.0, rot=0.0, seed=0, blur=1.2):
        rnd = random.Random(seed); im, d = self.mask()
        for i in range(n):
            ang = math.radians(i / n * 360 + rot + rnd.uniform(-6, 6)); w = math.radians(width * rnd.uniform(.5, 1.3))
            p = [c, (c[0] + math.cos(ang - w) * r1, c[1] + math.sin(ang - w) * r1),
                 (c[0] + math.cos(ang + w) * r1, c[1] + math.sin(ang + w) * r1)]
            d.polygon([self.P(q) for q in p], fill=int(255 * rnd.uniform(.4, 1)))
        m = np.asarray(im.filter(ImageFilter.GaussianBlur(blur * self.k)), np.float32) / 255
        dist = np.sqrt((self.xx - c[0]) ** 2 + (self.yy - c[1]) ** 2)
        m *= np.clip((dist - r0) / max(r1 * .15, 1), 0, 1) * np.clip(1 - dist / r1, 0, 1)
        self._apply(m, col, True, a)

    def speedlines(self, focus, n, r0, col, a=.5, seed=0, w=.5, length=60):
        rnd = random.Random(seed); im, d = self.mask()
        for i in range(n):
            ang = rnd.random() * TAU; rr = r0 + rnd.random() * 10
            p0 = (focus[0] + math.cos(ang) * rr, focus[1] + math.sin(ang) * rr)
            p1 = (focus[0] + math.cos(ang) * (rr + length), focus[1] + math.sin(ang) * (rr + length))
            ww = w * rnd.uniform(.4, 1.6)
            nx, ny = -math.sin(ang) * ww, math.cos(ang) * ww
            d.polygon([self.P(p0), self.P((p1[0] + nx, p1[1] + ny)), self.P((p1[0] - nx, p1[1] - ny))], fill=255)
        self.fill(im, col, a)

    # ---------------------------------------------------------------- sprites (user art)
    def sprite(self, img, c, h, rot=0.0, flip=False, a=1.0, rim=None, rim_a=.8, shadow=True, anchor=(.5, .5)):
        """Place an RGBA image: anchor point (fraction of image) at c, height h units, rotated (deg, CCW)."""
        if flip:
            img = img.transpose(Image.FLIP_LEFT_RIGHT)
        sc = h * self.k / img.height
        im = img.resize((max(1, int(img.width * sc)), max(1, int(img.height * sc))), Image.LANCZOS)
        ax, ay = anchor[0] * im.width, anchor[1] * im.height
        pad = int(max(im.size) * .8)
        big = Image.new("RGBA", (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0)); big.paste(im, (pad, pad))
        cx, cy = pad + ax, pad + ay
        if rot:
            big = big.rotate(rot, resample=Image.BICUBIC, center=(cx, cy))
        X, Y = int(round(self.P(c)[0] - cx)), int(round(self.P(c)[1] - cy))
        layer = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0)); layer.alpha_composite(big, (max(X, 0), max(Y, 0)),
                                                                                         (max(-X, 0), max(-Y, 0)))
        al = np.asarray(layer.getchannel("A"), np.float32) / 255 * a
        if shadow:  # dark contact edge so the art separates from busy backgrounds
            sh = np.asarray(layer.getchannel("A").filter(ImageFilter.GaussianBlur(1.2 * self.k)), np.float32) / 255
            self.rgb *= (1 - .45 * sh * a)[..., None]
        if rim is not None:
            g = np.asarray(layer.getchannel("A").filter(ImageFilter.GaussianBlur(2.2 * self.k)), np.float32) / 255
            self._apply(np.clip(g - al, 0, 1) * 1.6, rim, True, rim_a)
        col = np.asarray(layer.convert("RGB"), np.float32) / 255
        self.rgb = self.rgb * (1 - al[..., None]) + col * al[..., None]
        if self.al is not None:
            self.al = self.al * (1 - al) + al
        return al

    def text(self, s, c, size, col, a=1.0, rot=0.0, stroke=None, sw=1.2, font="impact.ttf", add=False):
        f = ImageFont.truetype(os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts", font), int(size * self.k))
        tw = int(f.getlength(s)) + int(sw * self.k * 4) + 10
        im = Image.new("L", (tw, int(size * self.k * 1.5)), 0); d = ImageDraw.Draw(im)
        st = Image.new("L", im.size, 0); ds = ImageDraw.Draw(st)
        if stroke is not None:
            ds.text((im.width / 2, im.height / 2), s, font=f, fill=255, anchor="mm", stroke_width=int(sw * self.k), stroke_fill=255)
        d.text((im.width / 2, im.height / 2), s, font=f, fill=255, anchor="mm")
        for m_, cc in ((st, stroke), (im, col)):
            if cc is None:
                continue
            m2 = m_.rotate(rot, resample=Image.BICUBIC, expand=True)
            full = Image.new("L", (self.W, self.H), 0)
            full.paste(m2, (int(self.P(c)[0] - m2.width / 2), int(self.P(c)[1] - m2.height / 2)))
            self.fill(full, cc, a, add and cc is col)

    # ---------------------------------------------------------------- finish
    def _bloom(self, x, bloom):
        lum = x.max(-1)
        hot = np.clip(lum - .62, 0, None)[..., None] * x / np.maximum(lum[..., None], 1e-4)
        b = Image.fromarray((np.clip(hot, 0, 1) * 255).astype(np.uint8))
        acc = np.zeros_like(x)
        for r, wgt in ((1.5, .5), (5, .35), (14, .3)):
            acc += np.asarray(b.filter(ImageFilter.GaussianBlur(r * self.k)), np.float32) / 255 * wgt
        return x + acc * bloom * 2

    def finish_rgba(self, bloom=.6):
        """Transparent output for VFX: additive light becomes alpha (alpha = max(coverage, brightest channel))."""
        x = self._bloom(np.clip(self.rgb, 0, None), bloom) if bloom else np.clip(self.rgb, 0, None)
        x = x / (1 + np.maximum(x - .85, 0) * .9)
        a = np.clip(np.maximum(self.al, x.max(-1)), 0, 1)
        col = np.clip(x / np.maximum(a[..., None], 1e-4), 0, 1)
        im = Image.fromarray((np.concatenate([col, a[..., None]], -1) * 255 + .5).astype(np.uint8), "RGBA")
        return im.resize((self.w, self.h), Image.LANCZOS)

    def finish(self, vignette=.55, bloom=.65, grain=.01, seed=0):
        x = self.rgb
        if bloom:
            lum = x.max(-1)
            hot = np.clip(lum - .62, 0, None)[..., None] * x / np.maximum(lum[..., None], 1e-4)
            b = Image.fromarray((np.clip(hot, 0, 1) * 255).astype(np.uint8))
            acc = np.zeros_like(x)
            for r, wgt in ((1.5, .5), (5, .35), (14, .3)):
                acc += np.asarray(b.filter(ImageFilter.GaussianBlur(r * self.k)), np.float32) / 255 * wgt
            x = x + acc * bloom * 2
        if vignette:
            d = np.sqrt(((self.xx - WU / 2) / (WU * .62)) ** 2 + ((self.yy - 50) / 62) ** 2)
            x = x * (1 - vignette * np.clip(d - .55, 0, 1) ** 1.3)[..., None]
        x = 1 - np.exp(-np.clip(x, 0, None) * 1.25) * (x > 0) if False else np.clip(x, 0, None)
        x = x / (1 + np.maximum(x - .85, 0) * .9)   # soft shoulder: hot whites roll off instead of clipping flat
        if grain:
            g = np.random.default_rng(seed).normal(0, grain, x.shape[:2]).astype(np.float32)
            x = x + g[..., None]
        im = Image.fromarray((np.clip(x, 0, 1) * 255 + .5).astype(np.uint8), "RGB")
        return im.resize((self.w, self.h), Image.LANCZOS).convert("RGBA")


def at(img, c, h, anchor, frac):
    """Unit position of image fraction point `frac` when img is placed by Sc.sprite(img, c, h, anchor=anchor)."""
    w = h * img.width / img.height
    return (c[0] + (frac[0] - anchor[0]) * w, c[1] + (frac[1] - anchor[1]) * h)


def outline(s, mim, w, col, a=1.0, glow=True):
    """Glowing outline of a filled mask: dilate minus original (white-line 'signature' look)."""
    r = max(3, int(w * s.k) | 1)
    edge = np.asarray(mim.filter(ImageFilter.MaxFilter(r)), np.float32) / 255 - np.asarray(mim, np.float32) / 255
    edge = np.clip(edge, 0, 1)
    if glow:
        g = np.asarray(Image.fromarray((edge * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2 * s.k)), np.float32) / 255
        s._apply(g, col, True, a * .8)
    s._apply(edge, col, True, a)


# ==================================================================== assets
_cache = {}


def rh(key, **kw):
    ck = (key, repr(sorted(kw.items())))
    if ck not in _cache:
        _cache[ck] = R.pose(key, **kw)
    return _cache[ck]


def kouji(view):
    if view not in _cache:
        _cache[view] = Image.open(os.path.join(KOUJI, view + ".png")).convert("RGBA")
    return _cache[view]


def back_view():
    if "back_view" not in _cache:
        _cache["back_view"] = Image.open(os.path.join(HERE, "..", "art", "redhawk_back.png")).convert("RGBA")
    return _cache["back_view"]


WINGS = {"wing_2", "Wing_1", "Wing1", "wing2"}
STILL = WINGS | {"Arm_1"}          # meditation: raised forearm tucked out of view
CLOSED_EYES = {"Face": ("hurt_light", "Face", (0, 0)), "EYEbrow": ("hurt_light", "EYEbrow", (0, 0))}


def blue_jacket(im):
    return R.hue_shift(im, 0.60, min_sat=.3, hue_range=(0.93, 0.06), sat_mul=1.0, val_mul=1.05)


def icy_eye(im):
    return R.hue_shift(im, 0.55, min_sat=.15, hue_range=(0.0, 1.0), sat_mul=.7, val_mul=1.1)


def blue_wing(im):
    return R.hue_shift(im, 0.58, min_sat=.2, hue_range=(0.0, 0.2), sat_mul=1.0, val_mul=1.15)


# ==================================================================== cards
def koujis_tip(s, u):
    """Empty the Trash: Kouji (wings flared, fire in his mouth) blasts the overflowing trash can of Koya's thoughts."""
    s.vgrad([(0, (60, 110, 160)), (.45, (240, 170, 110)), (.72, (250, 140, 80)), (.73, (60, 92, 44)), (1, (26, 44, 22))])
    s.glow((100, 30), 60, (255, 220, 150), .5)
    s.rays((100, 30), 18, 4, 110, (255, 230, 170), .18, rot=8 * osc(u), seed=3)
    # trash can (dented metal), lid knocked off
    can = (96, 88)
    s.ellipse((can[0], can[1] + 2), 17, 3, (0, 0, 0), .35, blur=1)
    body = [(can[0] - 13, can[1] - 30), (can[0] + 13, can[1] - 30), (can[0] + 11, can[1]), (can[0] - 11, can[1])]
    s.poly(body, (118, 124, 132), outline=(18, 14, 16), ow=.7)
    for i in range(5):
        x = can[0] - 9 + i * 4.5
        s.line([(x, can[1] - 28), (x * .98 + can[0] * .02, can[1] - 2)], 1.1, (80, 86, 96))
        s.line([(x + 1.2, can[1] - 28), (x + 1.2, can[1] - 2)], .5, (180, 186, 196), .7)
    s.ellipse((can[0], can[1] - 30), 13.5, 3.2, (60, 62, 70)); s.ring((can[0], can[1] - 30), 13.5, .9, (20, 16, 18), squash=.24)
    s.radial((can[0] - 2, can[1] - 33), 16, ORANGE, .8)  # the fire inside lights the rim
    lid_a = -28 + 6 * osc(u, 1)
    lc = (can[0] + 19, can[1] - 47 + 1.5 * osc(u, 1, 1))
    lid = [(lc[0] + math.cos(math.radians(lid_a + t)) * 13 * (1 if abs(t) < 90 else 1), lc[1] + math.sin(math.radians(lid_a + t)) * 3.4)
           for t in range(0, 361, 20)]
    s.poly(lid, (150, 156, 166), outline=(18, 14, 16), ow=.6)
    # crumpled thoughts flying up out of the can, catching fire, burning to ash
    labels = ["MEMES", "MATH", "WAVE?", "HW", "???"]

    def path(t, r):
        sx = can[0] + r.uniform(-8, 8)
        return (sx + r.uniform(-20, 14) * t, can[1] - 32 - 62 * t + 22 * t * t)

    def draw(x, y, t, i, r):
        fade = min(1, t * 8) * min(1, (1 - t) * 4)
        sz = r.uniform(3.2, 4.6) * (1 - .35 * t)
        if t < .72:
            pts = [(x + math.cos(j / 9 * TAU + r.random() * .5 + t * 4) * sz * r.uniform(.75, 1.1),
                    y + math.sin(j / 9 * TAU + r.random() * .5 + t * 4) * sz * r.uniform(.75, 1.1)) for j in range(9)]
            burn = max(0, (t - .28) / .44)
            paper = tuple(int(240 - 200 * burn ** 1.5 * (c / 240)) for c in (240, 232, 210))
            s.poly(pts, paper, fade, outline=(30, 24, 22), ow=.35)
            s.line([(x - sz * .5, y - sz * .2), (x + sz * .1, y + sz * .3), (x + sz * .5, y - sz * .1)], .3, (150, 140, 120), fade * (1 - burn))
            if burn > 0:
                s.flame((x, y + sz * .4), sz * (1.6 + 1.6 * burn), sz * .8, -90, u * 2, i, a=fade * min(1, burn * 3))
        else:
            s.ash(9000 + i, 1, 0, (x - 3, y - 3, x + 3, y + 3), a=fade)
    s.stream(11, 9, u, path, draw)
    s.flame((can[0], can[1] - 30), 18, 8, -90, u, 0.5)
    # Kouji, wings flared, fireball from the beak
    s.glow((32, 50), 34, (255, 240, 220), .35)
    s.sprite(kouji("front"), (32, 92 + .6 * osc(u, 1)), 66, rot=2 * osc(u, 1, .3), anchor=(.5, 1), rim=(255, 210, 150), rim_a=.7)
    beak = (33.5, 61 + .6 * osc(u, 1))
    fb = (beak[0] + 22 + 4 * osc(u, 1, 2), beak[1] - 6)
    s.line([beak, (fb[0] - 6, fb[1] + 1)], 4, ORANGE, .7, blur=1)
    s.line([beak, (fb[0] - 6, fb[1] + 1)], 1.6, HOT, .9, add=True, blur=.4)
    s.fireball(fb, 4.2, u, spin=360 * u)
    s.embers(5, 16, u, (60, 30, 120, 80), rise=24)


def deep_focus(s, u):
    """Empty Mind: eyes shut, sitting still in the dark; one calm ripple; Kouji circling, waiting for a flinch."""
    s.vgrad([(0, (8, 6, 14)), (1, (20, 12, 22))])
    s.text("EMPTY MIND!!", (66, 16), 20, (90, 60, 70), .6, rot=-4)
    c = (60, 58)
    for i in range(4):  # ripples expand outward forever
        t = (u + i / 4) % 1
        s.ring(c, 16 + 60 * t, .5 + .8 * (1 - t), (220, 230, 255), .55 * (1 - t) ** 1.4, add=True, blur=.25, squash=.36)
    s.glow((60, 60), 46, (255, 150, 70), .3)
    body = rh("idle", hide=STILL | {"legs", "EYE"}, swap=CLOSED_EYES)
    s.sprite(body, (60, 116 + .25 * osc(u, 1)), 118, anchor=(.5, 1), rim=(255, 190, 120), rim_a=.6)
    ang = TAU * u   # Kouji circling like a hawk over a mouse
    kx, ky = 66 + math.cos(ang) * 50, 40 + math.sin(ang) * 14
    for j in range(12):
        aj = ang - j * .07
        s.circle((66 + math.cos(aj) * 50, 40 + math.sin(aj) * 14), 1.6 - j * .1, (255, 230, 200), .22 * (1 - j / 12), add=True, blur=.5)
    s.glow((kx, ky), 8, (255, 220, 170), .7)
    s.sprite(kouji("side"), (kx, ky), 18, flip=math.sin(ang) > 0, rim=(255, 220, 170), shadow=False)


def steady_breath(s, u):
    """Waterfall Training: crashing water on his head and shoulders, teeth gritted, steam rising as heat fights cold."""
    s.vgrad([(0, (18, 30, 44)), (.6, (30, 56, 70)), (1, (14, 26, 34))])
    s.poly([(0, 0), (30, 0), (34, 30), (26, 70), (32, 100), (0, 100)], (24, 28, 34), outline=(8, 8, 10))
    s.poly([(WU, 0), (102, 0), (98, 40), (105, 72), (100, 100), (WU, 100)], (22, 26, 32), outline=(8, 8, 10))
    s.poly([(30, 0), (102, 0), (100, 100), (32, 100)], (120, 170, 200), .35, blur=2)  # the curtain of water
    rnd = random.Random(4)
    for i in range(110):  # falling streaks, scrolling down (loop: whole number of screen heights per u)
        x = rnd.uniform(32, 100); ln = rnd.uniform(14, 34); sp = rnd.choice((1, 2))
        y0 = ((rnd.random() + u * sp) % 1) * 134 - 34
        w = rnd.uniform(.4, 1.6); col = rnd.choice(((160, 210, 235), (225, 242, 252), (110, 170, 205)))
        s.line([(x, y0), (x + .3, y0 + ln)], w, col, rnd.uniform(.35, .85))
    s.rays((66, -10), 10, 0, 110, (180, 220, 255), .14, seed=7, width=3)
    s.glow((66, 66), 34, (255, 120, 50), .6)   # his heat
    img = rh("idle", hide=STILL | {"legs", "EYE"}, swap=CLOSED_EYES)
    c = (66, 104 + .3 * osc(u, 2))
    s.sprite(img, c, 86, anchor=(.5, 1), rim=(255, 150, 80), rim_a=.9)
    hb = img.info["boxes"]["Hair"]; head = at(img, c, 86, (.5, 1), ((hb[0] + hb[2]) / 2, hb[1]))
    for i in range(22):  # water pounding his head, splashing off
        rr = random.Random(30 + i); t = (u * 2 + rr.random()) % 1
        a = math.radians(rr.uniform(200, 340)); d = 4 + 16 * t
        p = (head[0] + math.cos(a) * d, head[1] + 4 + math.sin(a) * d * .6 + 30 * t * t)
        s.circle(p, rr.uniform(.5, 1.1), (230, 245, 255), .85 * (1 - t))
    for i in range(10):
        rr = random.Random(50 + i); x = head[0] + rr.uniform(-12, 12); y = ((rr.random() + u * 2) % 1) * 40 + head[1] - 10
        s.line([(x, y), (x + rr.uniform(-2, 2), y + rr.uniform(8, 14))], rr.uniform(.8, 2), (230, 245, 255), .55)
    s.ellipse((66, 97), 44, 5, (230, 244, 252), .75, blur=2)
    for i in range(30):  # churning pool round his waist
        rr = random.Random(60 + i); x = rr.uniform(26, 106); y = rr.uniform(88, 99)
        r = rr.uniform(1.5, 4) * (1 + .15 * osc(u, 1, i))
        s.circle((x, y), r, (225, 240, 250), .55, blur=.4)
        s.circle((x - r * .3, y - r * .3), r * .4, (255, 255, 255), .5)

    def path(t, r):  # steam off his skin
        return (r.uniform(48, 84) + 6 * math.sin(TAU * t + r.random() * 6), 70 - r.uniform(0, 30) - 36 * t)

    def draw(x, y, t, i, r):
        s.circle((x, y), 2 + 7 * t, (240, 236, 232), .32 * math.sin(math.pi * t) ** 1.2, blur=2 + 3 * t)
    s.stream(21, 20, u, path, draw)


def final_gem(s, u):
    """Tear, Fire, Impact: the grief dive onto the stone colossus; the tear, the flame, the gem shattering."""
    s.vgrad([(0, (44, 40, 48)), (.55, (70, 60, 66)), (1, (30, 24, 30))])
    s.ash(1, 40, u, (0, -20, WU, 90), (40, 34, 38), 30)
    # stone colossus head, bottom right: cracked grey stone, ember eyes, purple smoke
    for i in range(12):
        rr = random.Random(i); t = (u + rr.random()) % 1
        s.circle((rr.uniform(64, 130) + 8 * t, 66 - 40 * t), 4 + 12 * t, PURPLE, .25 * math.sin(math.pi * t), blur=3)
    head = [(56, 100), (58, 84), (62, 70), (70, 60), (78, 54), (90, 50), (104, 49), (118, 53), (128, 60), (131.6, 66), (131.6, 100)]
    s.poly(head, (78, 74, 84), outline=(12, 10, 14), ow=1.0)
    s.radial((84, 62), 34, (150, 140, 160), .3)                    # lit from the gem / his fire, top-left
    s.poly([(118, 53), (128, 60), (131.6, 66), (131.6, 100), (112, 100), (116, 76)], (60, 56, 66), .8)  # shadow side
    s.poly([(62, 72), (100, 66), (128, 70), (128, 73), (100, 70), (63, 76)], (54, 50, 58))        # brow ridge
    s.poly([(58, 92), (131.6, 88), (131.6, 92), (60, 96)], (50, 46, 54))                           # jaw line
    for e in ((76, 79), (112, 77)):
        s.poly([(e[0] - 6, e[1] - 2), (e[0] + 6, e[1] - 3), (e[0] + 5, e[1] + 2), (e[0] - 5, e[1] + 2)], (16, 10, 12))
        s.glow(e, 7, (255, 110, 40), 1.0); s.ellipse(e, 2.2, 1.2, (255, 200, 120), add=True)
    rnd = random.Random(11)
    for i in range(7):                                               # old cracks in the stone
        x0 = rnd.uniform(62, 128); pts = [(x0, rnd.uniform(56, 66))]
        for j in range(3):
            pts.append((pts[-1][0] + rnd.uniform(-5, 5), pts[-1][1] + rnd.uniform(4, 9)))
        s.line(pts, .6, (30, 26, 34))
    # the gem in the forehead, shattering
    g = (94, 61)
    s.glow(g, 26, PURPLE, 1.1)
    s.poly([(g[0], g[1] - 6), (g[0] + 5, g[1] - 1), (g[0] + 3, g[1] + 5), (g[0] - 3, g[1] + 5), (g[0] - 5, g[1] - 1)], (170, 120, 240), outline=(30, 10, 40))
    rnd = random.Random(5)
    for i in range(12):  # crack web, glowing with fire from within
        a = rnd.uniform(0, TAU); L = rnd.uniform(12, 30); pts = [g]
        for j in range(1, 4):
            pts.append((g[0] + math.cos(a + rnd.uniform(-.3, .3)) * L * j / 3, g[1] + abs(math.sin(a + rnd.uniform(-.3, .3))) * L * j / 3 * .9))
        s.line(pts, 1.2, (20, 8, 10))
        s.line(pts, .6, ORANGE, .7 + .3 * osc(u, 2, i), add=True)
    for i in range(14):  # gem shards bursting out
        a = rnd.uniform(-3.0, .3); d = 7 + 12 * rnd.random() + 3 * osc(u, 1, i)
        p = (g[0] + math.cos(a) * d, g[1] + math.sin(a) * d)
        sz = rnd.uniform(1, 2.4)
        s.poly([(p[0], p[1] - sz), (p[0] + sz * .7, p[1]), (p[0], p[1] + sz * .9), (p[0] - sz * .6, p[1])], (200, 160, 255), outline=(40, 10, 60), ow=.2)
    s.rays(g, 18, 3, 60, (255, 210, 160), .28, rot=20 * osc(u), seed=2)
    # RedHawk diving fist-first onto the gem (charge lunge tipped down), one long fire trail behind him
    ang = -36; ar = math.radians(-ang)
    back = (-math.cos(ar), -math.sin(ar))                            # unit vector from fist back along his body
    for i in range(6):
        d = 30 + i * 9
        base = (g[0] + back[0] * (d - 26), g[1] + back[1] * (d - 26))
        s.flame(base, 34 - i * 2, 9 - i * .8, math.degrees(math.atan2(back[1], back[0])) + 6 * osc(u, 1, i), u, i, a=.85, sway=.1)
    s.sprite(rh("charge"), (g[0] - 2 + .5 * osc(u, 2), g[1] - 1 + .5 * osc(u, 2)), 34, rot=ang, anchor=(.99, .6), rim=(255, 150, 60), rim_a=1)
    s.radial(g, 12, HOT, 1.2, power=1.5)
    # the tear: lifted off his face by the dive, trailing behind his head
    tx, ty = 54 + 1.0 * osc(u, 1, 1), 27 - 1.2 * osc(u, 1, 1)
    s.glow((tx, ty), 7, (150, 200, 255), 1.0)
    s.poly([(tx - 4, ty - 2), (tx + 1.6, ty - .6), (tx + 2.1, ty + 1.2), (tx, ty + 2)], (200, 230, 255), outline=(20, 30, 60), ow=.3)
    s.circle((tx + .5, ty + .3), .35, (255, 255, 255), add=True)
    s.text("TEAR + FIRE + IMPACT", (34, 90), 7, (255, 230, 200), .9, rot=6, stroke=(20, 8, 8), sw=.9)


def stare_down(s, u):
    """Bombastic Side-Eye: Kouji, side-on, giving the most bombastic side-eye of all time."""
    s.vgrad([(0, (34, 20, 40)), (1, (14, 8, 18))])
    s.radial((80, 40), 70, (120, 70, 140), .5, add=True)
    s.speedlines((84, 36), 70, 30, (255, 240, 250), .35 + .1 * osc(u, 2), seed=1, w=.6, length=90)
    s.glow((80, 46), 36, (255, 200, 120), .35)
    s.sprite(kouji("side"), (78, 104), 112, anchor=(.5, 1), rim=(255, 210, 150), rim_a=.8)
    # the glint in the side-eye
    ex, ey = 66.5, 37.2
    gl = .6 + .4 * max(0, osc(u, 1))
    s.glow((ex, ey), 5, (255, 220, 120), .7 * gl)
    for a in (0, 90):
        s.line([(ex - 3.5 * math.cos(math.radians(a)) * gl, ey - 3.5 * math.sin(math.radians(a)) * gl),
                (ex + 3.5 * math.cos(math.radians(a)) * gl, ey + 3.5 * math.sin(math.radians(a)) * gl)], .5, HOT, gl, add=True)
    s.text("...", (26, 34 + .5 * osc(u, 1)), 22, (255, 250, 250), .95, stroke=(20, 10, 20), sw=1)


def full_scan(s, u):
    """Flame Signatures: the world goes black; people are white outlines with a flame inside (yellow good, purple bad)."""
    s.vgrad([(0, (0, 0, 0)), (1, (4, 4, 6))])
    for x0, w, h in ((2, 16, 44), (20, 12, 60), (34, 18, 36), (92, 14, 54), (108, 22, 46), (60, 12, 28)):  # faint outline city
        s.line([(x0, 100), (x0, 100 - h), (x0 + w, 100 - h), (x0 + w, 100)], .35, (80, 80, 96), .55)
    people = [(12, 92, 30, False), (30, 96, 38, False), (50, 90, 30, True), (68, 98, 44, False), (88, 91, 32, False),
              (104, 94, 38, True), (122, 92, 32, False), (40, 78, 16, False), (112, 77, 15, False), (78, 76, 14, True)]
    for i, (x, y, h, bad) in sorted(enumerate(people), key=lambda e: e[1][2]):
        im, d = s.mask(); P = s.P; k = s.k
        bob = .3 * osc(u, 1, i)
        hr = h * .12; hc = (x, y - h + hr + bob)
        d.ellipse([P(hc)[0] - hr * k, P(hc)[1] - hr * k * 1.1, P(hc)[0] + hr * k, P(hc)[1] + hr * k * 1.1], fill=255)
        sh = y - h * .72 + bob
        d.polygon([P(q) for q in ((x - h * .06, sh - h * .05), (x + h * .06, sh - h * .05), (x + h * .2, sh), (x + h * .22, sh + h * .1),
                                   (x + h * .15, y - h * .32), (x + h * .13, y), (x + h * .03, y), (x, y - h * .3), (x - h * .03, y),
                                   (x - h * .13, y), (x - h * .15, y - h * .32), (x - h * .22, sh + h * .1), (x - h * .2, sh))], fill=255)
        for sg in (-1, 1):
            d.polygon([P(q) for q in ((x + sg * h * .2, sh + h * .02), (x + sg * h * .25, sh + h * .05), (x + sg * h * .27, y - h * .32),
                                       (x + sg * h * .22, y - h * .32), (x + sg * h * .18, sh + h * .12))], fill=255)
        s.fill(im, (0, 0, 0), 1.0)
        outline(s, im, .35 + h * .012, (235, 240, 255), .95)
        pal = ((90, 30, 150), (140, 60, 220), (200, 140, 255), (240, 220, 255)) if bad else ((200, 120, 20), (250, 190, 40), (255, 235, 120), HOT)
        s.flame((x, y - h * .42 + bob), h * .3, h * .08, -90, u, i * 1.3, pal=pal, sway=.12)
        if bad:
            s.radial((x, y - h * .5), h * .55, (120, 40, 200), .3 + .1 * osc(u, 2, i))
    t = u   # scan pulse sweeping out
    s.ring((66, 120), 20 + 140 * t, 1.5, (255, 200, 80), .5 * (1 - t), add=True, blur=1)
    d = np.sqrt(((s.xx - WU / 2) / (WU * .55)) ** 2 + ((s.yy - 50) / 55) ** 2)   # gold iris edge of his vision
    m = np.clip((d - .92) * 4, 0, 1) * (1 - np.clip((d - 1.25) * 3, 0, 1))
    s._apply(m, (255, 180, 40), True, .45)


def phoenix_rebirth(s, u):
    """Blue Inferno: bursting out of the goblin pile in blue fire, blue jacket, icy blue eyes."""
    s.vgrad([(0, (6, 10, 30)), (1, (2, 4, 14))])
    c = (66, 58)
    s.rays(c, 26, 6, 120, (120, 190, 255), .5, rot=40 * u, seed=4, width=3)
    s.glow(c, 60, (60, 120, 255), 1.0)
    # goblins flung outward from the pile
    rnd = random.Random(8)
    for i in range(9):
        a = math.radians(rnd.uniform(-200, 20)); d = 34 + rnd.uniform(0, 18) + 2 * osc(u, 1, i)
        p = (c[0] + math.cos(a) * d * 1.3, c[1] + 20 + math.sin(a) * d * .7)
        r = rnd.uniform(5, 8); rot = rnd.uniform(0, TAU) + .3 * osc(u, 1, i)
        body = [(p[0] + math.cos(rot + j / 10 * TAU) * r * (1.25 if j % 5 == 0 else .9), p[1] + math.sin(rot + j / 10 * TAU) * r) for j in range(10)]
        s.poly(body, (40, 56, 40), outline=(4, 6, 4))
        for sgn in (-1, 1):  # pointed ears
            ea = rot + sgn * 1.0
            s.poly([(p[0] + math.cos(ea) * r * .8, p[1] + math.sin(ea) * r * .8), (p[0] + math.cos(ea + sgn * .25) * r * 1.9, p[1] + math.sin(ea + sgn * .25) * r * 1.9),
                    (p[0] + math.cos(ea + sgn * .5) * r * .8, p[1] + math.sin(ea + sgn * .5) * r * .8)], (40, 56, 40), outline=(4, 6, 4))
        s.circle((p[0] + math.cos(rot) * r * .4, p[1] + math.sin(rot) * r * .4), .7, (255, 230, 60), add=True)
        s.radial(p, r * 1.6, (80, 160, 255), .5)
    # pile under him
    for i in range(7):
        x = 30 + i * 12; s.circle((x, 104), 10, (30, 40, 30), outline=(4, 6, 4))
    for i in range(10):
        s.flame((26 + i * 9, 100), 16 + 6 * osc(u, 1, i), 5, -90 + 8 * math.sin(i), u, i, pal=BLUE_FIRE)
    hero = rh("fly", tint={"Jacket_1": blue_jacket, "Jacket_2": blue_jacket, "Arm_1": blue_jacket, "Arm_2": blue_jacket,
                           "EYE": icy_eye, "Wing_1": blue_wing, "wing_2": blue_wing})
    s.sprite(hero, (66, 60 + .5 * osc(u, 1)), 86, rim=(140, 200, 255), rim_a=1)
    s.embers(6, 26, u, (10, 20, 122, 100), col=(120, 190, 255), rise=34)


def talon_flurry(s, u):
    """Nanobot Gauntlets: silver nanobots forming flame-lined gauntlets around his fists; a flurry of punches."""
    s.vgrad([(0, (40, 16, 14)), (1, (14, 6, 8))])
    img = rh("shoot", hide=WINGS)
    c, h, an = (54, 54), 94, (.5, .5)
    bx = img.info["boxes"]; pa = bx["Paint_Layer_6"]
    front = at(img, c, h, an, (pa[2] - .035, (pa[1] + pa[3]) / 2 - .02))
    back = at(img, c, h, an, (bx["Arm_1"][0] + .035, bx["Arm_1"][3] - .045))
    s.speedlines(front, 60, 12, (255, 200, 150), .25, seed=3, w=.5, length=80)
    arm = rh("shoot", only={"Paint_Layer_6"})
    ac = at(img, c, h, an, ((pa[0] + pa[2]) / 2, (pa[1] + pa[3]) / 2)); ah = h * (pa[3] - pa[1])
    for j in range(3):  # afterimage punches: ghosts of his own arm layer, offset along the punch
        ph = (u + j / 3) % 1
        s.sprite(arm, (ac[0] - 8 + 12 * ph, ac[1] + (-7, 6, 0)[j]), ah, a=.35 * (1 - ph), shadow=False)
    s.sprite(img, c, h, anchor=an, rim=(255, 150, 80), rim_a=.8)
    for gc, r in ((front, 4.2), (back, 3.8)):  # nanobot shells over the gloves, flame-lined
        s.glow(gc, 12, (255, 140, 60), .8)
        rnd = random.Random(int(gc[0] * 10))
        for q in range(60):
            a = rnd.uniform(0, TAU); d = r * math.sqrt(rnd.random())
            p = (gc[0] + math.cos(a) * d, gc[1] + math.sin(a) * d * .9)
            sz = rnd.uniform(.35, .7)
            s.poly([(p[0] - sz, p[1] - sz), (p[0] + sz, p[1] - sz), (p[0] + sz, p[1] + sz), (p[0] - sz, p[1] + sz)],
                   rnd.choice(((180, 186, 200), (220, 226, 238), (140, 146, 160))), .95)
        for kk in range(3):
            yy = gc[1] - r * .5 + kk * r * .5
            s.line([(gc[0] - r * .85, yy), (gc[0] + r * .85, yy)], .5, ORANGE, .9 + .1 * osc(u, 2, kk), add=True)

    def path(t, r):  # more nanobots streaming in to build them
        tgt = front if r.random() < .6 else back
        a0 = r.uniform(0, TAU) + TAU * t * .8; d = 30 * (1 - t) ** 1.3 + 3
        return (tgt[0] + math.cos(a0) * d, tgt[1] + math.sin(a0) * d * .8)

    def draw(x, y, t, i, r):
        fade = min(1, t * 6) * min(1, (1 - t) * 6); sz = r.uniform(.4, .8)
        s.poly([(x - sz, y - sz), (x + sz, y - sz), (x + sz, y + sz), (x - sz, y + sz)], (210, 216, 230), fade)
        s.circle((x, y), sz * .4, (255, 255, 255), fade * .8, add=True)
    s.stream(41, 70, u, path, draw)
    for j in range(4):  # impact stars ahead of the fist
        ph = (u + j / 4) % 1
        p = (front[0] + 6 + 14 * ph, front[1] - 6 + j * 4)
        s.glow(p, 4 + 4 * ph, GOLD, .9 * (1 - ph))
        for a in (0, 60, 120):
            ar = math.radians(a + 30 * j); L = 3 * (1 - ph)
            s.line([(p[0] - math.cos(ar) * L, p[1] - math.sin(ar) * L), (p[0] + math.cos(ar) * L, p[1] + math.sin(ar) * L)], .5, HOT, 1 - ph, add=True)


def blaze_net(s, u):
    """Blazing Chain: a burning nanobot chain wrapped round a shadow-orc's thick neck, pulled taut."""
    s.vgrad([(0, (26, 12, 20)), (1, (8, 4, 8))])
    s.glow((88, 46), 54, (110, 30, 100), .6)
    for i in range(14):   # shadow smoke peeling off him
        rr = random.Random(70 + i); t = (u + rr.random()) % 1
        s.circle((rr.uniform(50, 130), rr.uniform(30, 96) - 20 * t), 3 + 8 * t, (40, 12, 50), .4 * math.sin(math.pi * t), blur=2)
    s.poly([(44, 100), (50, 78), (62, 64), (76, 58), (100, 58), (116, 62), (128, 72), (131.6, 84), (131.6, 100)], (14, 8, 18), outline=(70, 24, 80), ow=.6)
    s.poly([(76, 60), (74, 44), (78, 32), (88, 26), (98, 28), (104, 36), (104, 50), (100, 60)], (18, 10, 22), outline=(70, 24, 80), ow=.6)
    s.poly([(75, 38), (90, 34), (105, 37), (104, 41), (90, 38), (76, 42)], (8, 4, 10))
    for e in ((83, 41), (97, 41)):
        s.glow(e, 6, (255, 40, 30), 1.0); s.ellipse(e, 1.8, .8, (255, 130, 100), add=True)
    for tx, sg in ((84, -1), (96, 1)):
        s.poly([(tx - 1.6, 52), (tx + 1.6, 52), (tx + sg * 1.5, 44)], (225, 215, 195), outline=(20, 10, 10), ow=.3)
    neck, rx, ry = (89, 58), 15, 4
    links = []
    for wrap, yo in ((0, -2.5), (1, 2.5)):     # wrapped twice round the neck
        for i in range(16):
            a = i / 16 * TAU + wrap * .2
            links.append(((neck[0] + math.cos(a) * rx, neck[1] + yo + math.sin(a) * ry), (90 if i % 2 else 0) - math.degrees(math.cos(a)) * .3, math.sin(a) > -.15))
    for i in range(13):                        # then taut off to the left, back to RedHawk
        t = i / 12
        links.append(((neck[0] - rx - t * 82, neck[1] + 4 + t * 26 + 2.5 * math.sin(t * 4 + TAU * u) * (1 - t)), 18 + (90 if i % 2 else 0), True))

    def link(p, ang, front):
        a = math.radians(ang); w, h = 3.4, 1.9
        pts = [(p[0] + math.cos(q) * w * math.cos(a) - math.sin(q) * h * math.sin(a), p[1] + math.cos(q) * w * math.sin(a) + math.sin(q) * h * math.cos(a)) for q in np.linspace(0, TAU, 24)]
        s.line(pts, 1.6, (24, 14, 16))
        s.line(pts, 1.0, (205, 212, 226) if front else (100, 100, 112))
        if front:
            s.line(pts[3:9], .4, (255, 255, 255), .8, add=True)
    for p, ang, front in links:
        if not front:
            link(p, ang, front)
    for i, (p, ang, front) in enumerate(links):
        if front:
            s.glow(p, 5, ORANGE, .35)
            link(p, ang, front)
            if i % 2 == 0:
                s.flame((p[0], p[1] - 1), 7 + 2.5 * osc(u, 1, i), 2.2, -90, u, i, a=.95)
    s.embers(13, 26, u, (10, 20, 120, 90), rise=28)


def rallying_flame(s, u):
    """Lead With Your Heart: Dad's chipped mug with the faded cartoon hawk, morning light, steam curling into a heart."""
    s.vgrad([(0, (120, 70, 40)), (.62, (190, 120, 70)), (.63, (110, 66, 40)), (1, (60, 34, 22))])
    # window light
    s.poly([(88, 0), (122, 0), (131.6, 62), (100, 62)], (255, 220, 160), .2, add=True, blur=3)
    s.rays((112, 4), 8, 0, 110, (255, 220, 170), .14, seed=2, width=4)
    for i in range(16):  # dust in the sunbeam
        rr = random.Random(80 + i); t = (u + rr.random()) % 1
        s.circle((rr.uniform(90, 128) + 3 * math.sin(TAU * t), rr.uniform(6, 60) + 6 * t), .35, (255, 240, 200), .8 * math.sin(math.pi * t), add=True)
    # the mug
    m = (60, 70)
    s.ellipse((m[0] + 2, m[1] + 20), 26, 4, (20, 10, 6), .45, blur=1.5)
    s.ring((m[0] + 20, m[1] + 2), 8, 3.4, (20, 12, 10), a0=-80, a1=80)
    s.ring((m[0] + 20, m[1] + 2), 8, 2.2, (232, 222, 206), a0=-80, a1=80)
    body = [(m[0] - 18, m[1] - 18), (m[0] + 18, m[1] - 18), (m[0] + 17, m[1] + 18), (m[0] - 17, m[1] + 18)]
    s.poly(body, (232, 222, 206), outline=(30, 20, 16), ow=.7)
    s.poly([(m[0] - 18, m[1] - 18), (m[0] - 8, m[1] - 18), (m[0] - 8, m[1] + 18), (m[0] - 17, m[1] + 18)], (190, 176, 160), .6)
    s.poly([(m[0] + 9, m[1] - 18), (m[0] + 14, m[1] - 18), (m[0] + 14, m[1] + 18), (m[0] + 9, m[1] + 18)], (255, 250, 240), .5)
    s.ellipse((m[0], m[1] - 18), 18, 3.4, (60, 34, 20)); s.ring((m[0], m[1] - 18), 18, .7, (30, 20, 16), squash=.19)
    s.poly([(m[0] - 6, m[1] - 21.4), (m[0] - 2, m[1] - 18.2), (m[0] - 4.6, m[1] - 16.6), (m[0] - 8, m[1] - 20.6)], (150, 120, 100))  # the chip
    # faded cartoon hawk on the mug (simple, faded)
    hk = (m[0] - 1, m[1] + 2)
    fa = .45
    s.circle(hk, 6, (200, 80, 50), fa)
    s.poly([(hk[0] - 6, hk[1]), (hk[0] - 15, hk[1] - 6), (hk[0] - 10, hk[1] + 3)], (200, 80, 50), fa)
    s.poly([(hk[0] + 6, hk[1]), (hk[0] + 15, hk[1] - 6), (hk[0] + 10, hk[1] + 3)], (200, 80, 50), fa)
    s.circle((hk[0] + 1.5, hk[1] - 1.5), 1.2, (255, 240, 200), fa)
    s.poly([(hk[0] + 4, hk[1]), (hk[0] + 7.5, hk[1] + 1), (hk[0] + 4, hk[1] + 2.2)], (250, 190, 60), fa)
    # steam rising and curling into a heart, then dissolving
    def heart(t):
        x = 16 * math.sin(t) ** 3
        y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        return x, y
    hc = (m[0], m[1] - 52)
    for i in range(40):
        t = i / 40 * TAU
        hx, hy = heart(t)
        k = (u + i / 40) % 1
        p = (hc[0] + hx * .9, hc[1] + hy * .9 - 2 * osc(u, 1))
        s.circle(p, 1.6, (255, 240, 225), .22 + .1 * math.sin(TAU * k), blur=1.2)
    for i in range(3):
        pts = [(m[0] - 8 + i * 8 + 3 * math.sin(TAU * u + y * .2 + i), m[1] - 22 - y) for y in range(0, 22, 2)]
        s.line(pts, 1.4, (255, 240, 225), .25, blur=.8)
    s.glow(hc, 26, (255, 190, 120), .35)


def gathering_blast(s, u):
    """Second Sunrise: a spinning nova over the block lights it like dawn; the zombie horde burns to ash."""
    s.vgrad([(0, (40, 20, 60)), (.35, (220, 110, 120)), (.6, (255, 170, 110)), (1, (60, 30, 30))])
    nova = (78, 40)
    s.rays(nova, 30, 8, 140, (255, 220, 170), .55, rot=4 * osc(u), seed=6, width=2.5)
    # skyline silhouettes lit from the nova side
    rnd = random.Random(3)
    x = 0
    while x < WU:
        w = rnd.uniform(8, 16); h = rnd.uniform(24, 46)
        s.poly([(x, 100), (x, 100 - h), (x + w, 100 - h), (x + w, 100)], (40, 20, 30), outline=(20, 10, 16), ow=.3)
        edge = x + w if x + w < nova[0] else x
        s.line([(edge, 100 - h), (edge, 100)], .7, (255, 170, 90), .7, add=True)
        for wy in range(int(100 - h + 4), 96, 6):
            if rnd.random() < .35:
                s.poly([(x + 2, wy), (x + 4, wy), (x + 4, wy + 2.4), (x + 2, wy + 2.4)], (255, 210, 140), .8)
        x += w + rnd.uniform(0, 3)
    # the horde in the street: silhouettes burning to ash from the top down
    for i in range(16):
        rr = random.Random(200 + i); zx = rr.uniform(6, 126); zh = rr.uniform(9, 13)
        burn = (.5 + .5 * osc(u, 1, i * .7))
        top = 100 - zh * (1 - .5 * burn)
        s.poly([(zx - 2, 100), (zx - 1.6, top + 3), (zx - 2.6, top + 4.5), (zx - 1.4, top + 2.6), (zx, top), (zx + 1.4, top + 2.6), (zx + 3, top + 5), (zx + 1.6, top + 3), (zx + 2, 100)], (16, 8, 10))
        s.flame((zx, top + 1), 4 + 3 * burn, 1.6, -90, u, i, a=.9)
    s.ash(2, 50, u, (0, 30, WU, 100), (20, 14, 16), -26)
    # the nova itself, spinning
    s.glow(nova, 50, (255, 160, 80), 1.2)
    s.fireball(nova, 11, u, spin=360 * u)
    s.ring(nova, 16, 1.4, (255, 230, 180), .7, add=True, blur=.5, a0=360 * u, a1=360 * u + 250)
    s.ring(nova, 20, .8, (255, 200, 120), .5, add=True, blur=.5, a0=-360 * u + 60, a1=-360 * u + 260)
    # RedHawk hovering above, palm out
    s.sprite(rh("fly_shoot"), (40, 32 + .6 * osc(u, 1)), 44, rim=(255, 190, 120), rim_a=.9)


def everburn(s, u):
    """Never Goes Out: student and mentor stand above the shattered world; flames flicker at his feet like a quiet vigil."""
    s.vgrad([(0, (26, 26, 34)), (.7, (50, 40, 44)), (1, (18, 14, 16))])
    s.ash(3, 34, u, (0, -10, WU, 80), (70, 64, 68), 24, a=.8)
    s.poly([(0, 84), (30, 80), (48, 86), (80, 82), (104, 87), (WU, 82), (WU, 100), (0, 100)], (30, 26, 28), outline=(10, 8, 10))
    rnd = random.Random(9)
    for i in range(10):
        x0 = rnd.uniform(4, 126); pts = [(x0, 84)]
        for j in range(3):
            pts.append((pts[-1][0] + rnd.uniform(-6, 6), pts[-1][1] + rnd.uniform(3, 6)))
        s.line(pts, .6, (10, 6, 8))
    s.glow((60, 82), 32, ORANGE, .55)
    # both seen from behind, looking out over the ruins (the user's turnaround back view, art/redhawk_back.png)
    s.sprite(back_view(), (58, 89), 76, anchor=(.5, 1), rim=(255, 160, 80), rim_a=.7)
    s.sprite(kouji("back"), (90, 88), 20, anchor=(.5, 1), rim=(255, 200, 150), rim_a=.6)
    for i, (x, h) in enumerate(((36, 6), (43, 9), (50, 5), (66, 7), (73, 10), (80, 6), (40, 4), (70, 4))):
        s.flame((x, 89 + (i % 3) * .8), h * (1 + .12 * osc(u, 1, i * 1.9)), h * .3, -90, u, i * 2.3, sway=.25)
    s.text("A FIRE THAT WOULD NEVER GO OUT", (66, 10), 5.6, (230, 210, 200), .7)


def pick_your_moment(s, u):
    """Checkmate: nanobots carry the hostages (white pawns) out to safety; the red knight checks the black king."""
    s.vgrad([(0, (18, 14, 22)), (1, (8, 6, 10))])
    s.glow((84, 50), 50, (255, 130, 60), .3)
    # board in perspective
    def bp(i, j):
        y = 52 + j * 6.5 + j * j * .5; sx = 1 + j * .09
        return (66 + (i - 4) * 12 * sx, y)
    for j in range(7):
        for i in range(8):
            a, b, c, d = bp(i, j), bp(i + 1, j), bp(i + 1, j + 1), bp(i, j + 1)
            col = (200, 180, 150) if (i + j) % 2 == 0 else (60, 40, 34)
            s.poly([a, b, c, d], col, .95)
    s.line([bp(0, 0), bp(8, 0)], .5, (20, 10, 8))
    # black king toppling
    kb = bp(5.5, 2.5)
    tilt = 26 + 4 * osc(u, 1)
    def piece(base, h, col, rot, crown=False, knight=False):
        a = math.radians(rot); up = (math.sin(a), -math.cos(a)); rt = (math.cos(a), math.sin(a))
        def Q(x, y): return (base[0] + rt[0] * x + up[0] * y, base[1] + rt[1] * x + up[1] * y)
        body = [Q(-h * .28, 0), Q(h * .28, 0), Q(h * .16, h * .2), Q(h * .1, h * .65), Q(h * .18, h * .72), Q(-h * .18, h * .72), Q(-h * .1, h * .65), Q(-h * .16, h * .2)]
        if knight:
            body = [Q(-h * .28, 0), Q(h * .28, 0), Q(h * .2, h * .3), Q(h * .1, h * .55), Q(h * .34, h * .7), Q(h * .2, h * .95), Q(-h * .05, h * 1.0), Q(-h * .25, h * .8), Q(-h * .16, h * .3)]
        s.poly(body, col, outline=(14, 8, 8), ow=.5)
        if crown:
            s.poly([Q(-h * .15, h * .72), Q(h * .15, h * .72), Q(h * .05, h * .95), Q(-h * .05, h * .95)], col, outline=(14, 8, 8), ow=.5)
            s.line([Q(0, h * .95), Q(0, h * 1.12)], .8, col); s.line([Q(-h * .07, h * 1.05), Q(h * .07, h * 1.05)], .8, col)
        return Q
    piece(kb, 26, (24, 18, 22), tilt, crown=True)
    # the red knight (RedHawk's piece), fire at its mane
    kn = bp(2.6, 3.2)
    s.glow((kn[0], kn[1] - 14), 18, ORANGE, .7)
    piece(kn, 24, (190, 40, 26), -4, knight=True)
    s.flame((kn[0] + 2, kn[1] - 22), 9, 3, -100, u, 1)
    # hostages: white pawns carried off the left edge by silver nanobot swarms (looping conveyor)
    for k in range(4):
        t = (u + k / 4) % 1
        p = (46 - 60 * t, 70 + (k % 2) * 8 - 10 * t)
        fade = min(1, t * 6) * min(1, (1 - t) * 6)
        piece(p, 15, (235, 230, 220), -6 * osc(u, 2, k))
        for b in range(14):
            rr = random.Random(k * 31 + b)
            q = (p[0] + rr.uniform(-5, 5) + math.cos(TAU * u * 2 + b) * .8, p[1] + rr.uniform(-1, 2.5))
            s.poly([(q[0] - .4, q[1] - .4), (q[0] + .4, q[1] - .4), (q[0] + .4, q[1] + .4), (q[0] - .4, q[1] + .4)], (210, 216, 230), fade)
            s.circle(q, .25, (255, 255, 255), fade, add=True)
    s.text("CHECKMATE.", (88, 16), 13, (255, 236, 220), .95, stroke=(20, 8, 8), sw=.8)


def lift_off(s, u):
    """LET'S DO THIS!: end of the training montage; he takes off over the canyon in a burst of flame."""
    s.vgrad([(0, (60, 40, 90)), (.5, (240, 140, 90)), (.75, (255, 190, 120)), (1, (100, 50, 40))])
    s.glow((66, 80), 60, (255, 200, 140), .6)
    # canyon walls
    s.poly([(0, 100), (0, 40), (16, 46), (24, 62), (30, 78), (40, 100)], (90, 44, 34), outline=(30, 12, 10))
    s.poly([(WU, 100), (WU, 36), (116, 44), (108, 60), (100, 80), (94, 100)], (84, 40, 32), outline=(30, 12, 10))
    s.poly([(36, 100), (50, 92), (84, 92), (98, 100)], (70, 34, 28))
    s.speedlines((80, 30), 50, 22, (255, 240, 220), .3, seed=8, w=.5, length=90)
    # launch burst on the ground + fire trail up to him
    s.flame((60, 98), 30, 12, -70, u, 0, sway=.12)
    for i in range(4):
        t = i / 4
        s.flame((60 + t * 22, 92 - t * 40), 26 - i * 4, 7 - i * 1.2, -70 + 180, u, i + 1, a=.85)
    s.ring((60, 96), 18 + 8 * ((u * 2) % 1), 1.2, (255, 230, 180), .7 * (1 - (u * 2) % 1), add=True, squash=.25)
    # RedHawk launching up and away, fist first
    s.sprite(rh("charge"), (86, 40 + .8 * osc(u, 1)), 50, rot=40, rim=(255, 200, 120), rim_a=1)
    s.embers(7, 24, u, (30, 20, 120, 100), rise=40)
    s.text("LET'S DO THIS!", (50, 16), 15, (255, 244, 220), 1, rot=6, stroke=(120, 20, 10), sw=1.2)


# ==================================================================== batch 1 (Flight / fire core)
# pose anchor points (fractions of rh(<pose>) with all layers), read off the layer boxes
FIST_CH, BACKFIST_CH, EYE_CH = (.975, .6), (.42, .5), (.72, .52)        # charge: front fist, back fist, eye
PALM_SH, BACK_SH, EYE_SH = (.94, .28), (.31, .48), (.61, .235)         # shoot: open palm, back hand, eye
PALM_FS, EYE_FL = (.93, .275), (.595, .155)                            # fly_shoot palm; eye in fly / fly_shoot
HANDS_FL = ((.455, .575), (.69, .57))                                  # fly: both hands at his sides


def _rot(p, c, deg):
    """Rotate point p about c by deg (CCW on screen, like Sc.sprite rot)."""
    a = math.radians(deg); dx, dy = p[0] - c[0], p[1] - c[1]
    return (c[0] + dx * math.cos(a) + dy * math.sin(a), c[1] - dx * math.sin(a) + dy * math.cos(a))


def at_r(img, c, h, anchor, frac, rot=0.0):
    """at() for a rotated sprite (rotation is about the anchor point c)."""
    return _rot(at(img, c, h, anchor, frac), c, rot)


def wing_edges(key, n=14):
    """Top-edge points of the two wing layers of a pose, as image fractions (where his wings would catch fire)."""
    ck = ("edges", key, n)
    if ck not in _cache:
        img = rh(key); a = np.asarray(img.getchannel("A")) > 40; pts = []
        for lid, b in img.info["boxes"].items():
            if lid.lower().replace("_", "") not in ("wing1", "wing2"):
                continue
            x0, y0, x1, y1 = [int(v * s_) for v, s_ in zip(b, (img.width, img.height, img.width, img.height))]
            for i in range(n):
                x = int(x0 + (x1 - x0) * (i + .5) / n)
                col = np.nonzero(a[y0:y1, min(x, img.width - 1)])[0]
                if len(col):
                    pts.append((x / img.width, (y0 + col[0]) / img.height))
        _cache[ck] = pts
    return _cache[ck]


def skyline(s, seed, base, hmin, hmax, col, edge=None, win=.3):
    rnd = random.Random(seed); x = -2
    while x < WU:
        w = rnd.uniform(7, 15); h = rnd.uniform(hmin, hmax)
        s.poly([(x, base), (x, base - h), (x + w, base - h), (x + w, base)], col)
        if edge:
            s.line([(x, base - h), (x + w, base - h)], .5, edge, .7, add=True)
        for wy in range(int(base - h + 3), int(base) - 2, 5):
            if rnd.random() < win:
                s.poly([(x + 2, wy), (x + 3.6, wy), (x + 3.6, wy + 2), (x + 2, wy + 2)], (255, 200, 120), .7)
        x += w + rnd.uniform(0, 2)


def shade(s, x, y, h, a=1.0, lean=0.0, eyes=(200, 120, 255)):
    """Shadow zombie: hunched black silhouette, purple rim and eyes."""
    L = lean * h
    pts = [(x - h * .18, y), (x - h * .14, y - h * .45), (x - h * .3 + L * .5, y - h * .58), (x - h * .12 + L * .7, y - h * .74),
           (x - h * .04 + L, y - h * .97), (x + h * .12 + L, y - h * .92), (x + h * .14 + L * .7, y - h * .72),
           (x + h * .3 + L * .5, y - h * .55), (x + h * .15, y - h * .45), (x + h * .18, y)]
    s.radial((x + L * .5, y - h * .5), h * .7, (90, 30, 140), .3 * a)
    s.poly(pts, (14, 8, 18), a, outline=(80, 30, 110), ow=.3)
    for e in (-1, 1):
        s.circle((x + L + h * .04 + e * h * .045, y - h * .86), max(.35, h * .022), eyes, a, add=True)


def feather(s, c, L, ang, a=1.0, w=None, glow=True):
    """A fire feather (red vane, orange core, gold tip like his wings) pointing at ang (deg), centred on c."""
    w = w or L * .17; ar = math.radians(ang); ca, sa = math.cos(ar), math.sin(ar); nx, ny = -sa, ca

    def shape(sc):
        P, Q = [], []
        for i in range(13):
            t = i / 12; ww = w * sc * math.sin(math.pi * min(1, t * 1.04)) ** .7 * (1.1 - .45 * t)
            cx, cy = c[0] - ca * L * (.5 - t), c[1] - sa * L * (.5 - t)
            P.append((cx + nx * ww, cy + ny * ww)); Q.append((cx - nx * ww, cy - ny * ww))
        return P + Q[::-1]
    if glow:
        s.glow(c, L * .8, ORANGE, .4 * a)
    s.poly(shape(1.0), RED, a, blur=.15, outline=(40, 8, 6), ow=.22)
    s.poly(shape(.58), ORANGE, a, blur=.15)
    s.line([(c[0] - ca * L * .58, c[1] - sa * L * .58), (c[0] + ca * L * .5, c[1] + sa * L * .5)], max(.22, L * .022), GOLD, a, add=True)
    s.circle((c[0] + ca * L * .36, c[1] + sa * L * .36), w * .5, GOLD, a * .9, add=True, blur=.25)


def wing_fire(s, key, img, c, h, an, u, size=1.0, pal=FIRE, rot=0.0, seed=0):
    """Living fire licking up off the top edges of his own wing layers."""
    for i, fr in enumerate(wing_edges(key)):
        p = at_r(img, c, h, an, fr, rot)
        hh = h * .12 * size * (.75 + .35 * random.Random(seed * 50 + i).random())
        s.flame((p[0], p[1] + h * .015), hh * (1 + .15 * osc(u, 1, i * 1.7)), hh * .28, -90 + 10 * math.sin(i), u, i * 1.3, pal=pal, a=.9, sway=.22)


def streaks(s, seed, n, u, origin, d, spread, length=(8, 20), reach=90, col=(255, 235, 220), a=.5, speed=2):
    """Wind streaks flowing back along -d past origin (looping)."""
    for i in range(n):
        rr = random.Random(seed * 100 + i); t = (u * speed + rr.random()) % 1
        o = rr.uniform(-spread, spread)
        b = (origin[0] - d[0] * reach * t - d[1] * o, origin[1] - d[1] * reach * t + d[0] * o)
        L = rr.uniform(*length)
        s.line([b, (b[0] - d[0] * L, b[1] - d[1] * L)], rr.uniform(.3, .8), col, a * math.sin(math.pi * t), add=True)


def dive(s, u):
    """Dive: every bit of Flight turned into speed; fist first out of a burning sky onto a shadow brute."""
    s.vgrad([(0, (26, 16, 44)), (.45, (110, 44, 60)), (.78, (226, 112, 70)), (1, (60, 24, 24))])
    s.glow((104, 96), 50, (255, 150, 80), .6)
    skyline(s, 4, 100, 12, 30, (34, 16, 24), edge=(255, 150, 80))
    ang = -34; d = (math.cos(math.radians(34)), math.sin(math.radians(34)))
    c = (84 + .8 * osc(u, 1), 58 + .55 * osc(u, 1))
    streaks(s, 1, 30, u, (c[0] + 10, c[1] + 6), d, 46)
    for i in range(6):   # comet trail of fire behind him
        b = (c[0] - d[0] * (10 + i * 10), c[1] - d[1] * (10 + i * 10))
        s.flame(b, 34 - i * 3, 9 - i, math.degrees(math.atan2(-d[1], -d[0])) + 5 * osc(u, 1, i), u, i, a=.8, sway=.1)
    img = rh("charge")
    s.sprite(img, c, 50, rot=ang, anchor=FIST_CH, rim=(255, 170, 90), rim_a=1)
    s.glow(c, 14, HOT, .9)
    s.flame(c, 12, 4, math.degrees(math.atan2(d[1], d[0])) + 180, u, 2, a=.8)
    shade(s, 112, 101, 44, lean=-.15)
    tgt = (110, 96)
    for i in range(2):   # ground already buckling under the incoming hit
        t = (u + i / 2) % 1
        s.ring(tgt, 6 + 30 * t, 1.2 * (1 - t) + .2, (255, 220, 170), .8 * (1 - t), add=True, squash=.22)
    s.embers(14, 22, u, (40, 30, 130, 100), rise=26)


def skyfall(s, u):
    """Skyfall: straight down out of the night, a pillar of fire behind him, the street below about to crater."""
    s.vgrad([(0, (6, 8, 22)), (.55, (40, 22, 50)), (.85, (200, 90, 60)), (1, (50, 20, 20))])
    rnd = random.Random(2)
    for i in range(40):
        s.circle((rnd.uniform(0, WU), rnd.uniform(0, 50)), rnd.uniform(.15, .4), (255, 250, 240), .5 + .4 * osc(u, 1, i), add=True)
    skyline(s, 9, 100, 8, 22, (30, 14, 20), edge=(255, 140, 70), win=.4)
    c = (66 + .3 * osc(u, 1), 70 + 1.2 * osc(u, 1))
    s.glow((66, 30), 60, (255, 120, 50), .55)
    for i in range(7):   # the pillar of fire he drags down with him
        b = (c[0] + 1.2 * osc(u, 1, i), c[1] - 46 - i * 9)
        s.flame(b, 30 - i * 2, 7 - i * .5, -90 + 4 * osc(u, 1, i * 2), u, i, a=.85, sway=.08)
    streaks(s, 2, 34, u, (66, 70), (0, 1), 34, length=(10, 26), reach=110)
    img = rh("charge")
    s.sprite(img, c, 36, rot=-90, anchor=FIST_CH, rim=(255, 180, 100), rim_a=1)
    s.glow(c, 16, HOT, 1.0)
    g = (66, 98)
    s.glow(g, 40, (255, 180, 100), .7 + .2 * osc(u, 2))
    for i in range(3):
        t = (u + i / 3) % 1
        s.ring(g, 8 + 50 * t, 1.6 * (1 - t) + .2, (255, 230, 190), .9 * (1 - t), add=True, squash=.18)
    for i in range(10):   # rubble lifting off the street in the pressure
        rr = random.Random(30 + i); t = (u + rr.random()) % 1
        p = (66 + rr.uniform(-40, 40), 99 - 16 * t)
        sz = rr.uniform(.8, 1.8)
        s.poly([(p[0] - sz, p[1]), (p[0], p[1] - sz), (p[0] + sz, p[1] + sz * .4)], (60, 34, 30), math.sin(math.pi * t), outline=(16, 8, 8), ow=.2)
    s.text("SKYFALL", (102, 14), 12, (255, 240, 220), .9, rot=-4, stroke=(120, 20, 10), sw=.9)


def talon_dash(s, u):
    """Talon Dash: fire talons on his fist, he blurs across the rooftops and is already past you."""
    s.vgrad([(0, (40, 24, 56)), (.6, (200, 100, 80)), (.61, (40, 20, 26)), (1, (18, 10, 14))])
    s.glow((96, 52), 50, (255, 150, 90), .5)
    skyline(s, 5, 70, 6, 18, (60, 30, 44), win=.15)
    streaks(s, 3, 40, u, (120, 50), (1, 0), 40, length=(10, 30), reach=130, speed=3)
    img = rh("charge"); c, h = (104, 52 + .4 * osc(u, 2)), 42
    for j in range(3):   # afterimages of his own sprite, left behind by the dash
        ph = (u + j / 3) % 1
        s.sprite(img, (c[0] - 26 - 30 * ph, c[1]), h, anchor=FIST_CH, a=.32 * (1 - ph), shadow=False)
    s.line([(c[0] - 120, c[1] - 6), (c[0] - 20, c[1] - 4)], 10, ORANGE, .25, add=True, blur=3)
    s.sprite(img, c, h, anchor=FIST_CH, rim=(255, 170, 90), rim_a=.9)
    for p0 in (c, at(img, c, h, FIST_CH, BACKFIST_CH)):   # three fire talons off each fist
        s.glow(p0, 10, ORANGE, .8)
        for k in (-1, 0, 1):
            pts = [(p0[0] + t * 15, p0[1] + k * 2.6 + k * t * t * 3 - t * t * 4) for t in np.linspace(0, 1, 10)]
            s.line(pts, 2.2, ORANGE, .8, add=True, blur=.6)
            s.line(pts, .8, HOT, .95 + .05 * osc(u, 3, k), add=True)
    s.embers(15, 20, u, (10, 30, 130, 80), rise=12, drift=10)


def swoop(s, u):
    """Swoop: a low banking pass; the fire arc he carves, three talon marks left glowing on a shadow."""
    s.vgrad([(0, (60, 30, 70)), (.5, (220, 120, 90)), (.72, (255, 180, 120)), (.73, (50, 26, 30)), (1, (22, 12, 16))])
    s.glow((70, 60), 60, (255, 190, 130), .4)
    arc = [((1 - t) ** 2 * 4 + 2 * (1 - t) * t * 50 + t * t * 92, (1 - t) ** 2 * 26 + 2 * (1 - t) * t * 112 + t * t * 38) for t in np.linspace(0, 1, 24)]
    for i in range(1, len(arc)):   # the fire arc of the swoop
        a = math.degrees(math.atan2(arc[i - 1][1] - arc[i][1], arc[i - 1][0] - arc[i][0]))
        k = i / len(arc)
        if k < .9:
            s.flame(arc[i], 12 + 14 * k, 3 + 3 * k, a + 6 * osc(u, 1, i), u, i, a=.35 + .55 * k, glow=i % 3 == 0, sway=.12)
    sh = (64, 92)
    shade(s, sh[0], sh[1] + 8, 46, lean=.2)
    for k in range(3):   # talon marks across its back
        y = sh[1] - 30 + k * 5
        pts = [(sh[0] - 12 + t * 24, y + t * 8 - 4 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 8)]
        s.line(pts, 2.4, ORANGE, .8 + .2 * osc(u, 2, k), add=True, blur=.6); s.line(pts, .8, HOT, 1, add=True)
    img = rh("fly_shoot"); c, h = (100, 30 + .8 * osc(u, 1)), 50
    s.sprite(img, c, h, rot=10 + 2 * osc(u, 1, .5), rim=(255, 190, 120), rim_a=.9)
    p = at_r(img, c, h, (.5, .5), PALM_FS, 10 + 2 * osc(u, 1, .5))
    s.glow(p, 8, ORANGE, .8)
    streaks(s, 4, 22, u, (100, 32), (.9, -.3), 30, reach=70)


def fireball(s, u):
    """Fireball: the first trick he ever learned, a ball of fire spinning in his open palm in a dark alley."""
    s.vgrad([(0, (20, 12, 22)), (.7, (44, 24, 30)), (1, (16, 10, 12))])
    s.poly([(0, 0), (16, 0), (20, 100), (0, 100)], (30, 20, 26), outline=(8, 6, 8))
    s.poly([(WU, 0), (118, 0), (114, 100), (WU, 100)], (30, 20, 26), outline=(8, 6, 8))
    img = rh("shoot"); c, h = (82, 46), 80
    p = at(img, c, h, PALM_SH, PALM_SH)
    fb = (p[0] + 13, p[1] - 1 + .6 * osc(u, 1))
    s.glow(fb, 70, (255, 130, 60), .8)
    for x in (104, 116, 126):
        shade(s, x + 1.2 * osc(u, 1, x), 100, 30 + (x % 7), a=.95, lean=-.1)
    s.sprite(img, c, h, anchor=PALM_SH, rim=(255, 170, 90), rim_a=1)

    def path(t, r):   # embers drawn into the ball
        a = r.uniform(0, TAU) + t * 2; d = 30 * (1 - t) + 6
        return (fb[0] + math.cos(a) * d, fb[1] + math.sin(a) * d * .8)

    def draw(x, y, t, i, r):
        s.circle((x, y), r.uniform(.4, .9), GOLD, min(1, t * 4) * (1 - t) ** .3, add=True)
    s.stream(16, 30, u, path, draw)
    s.fireball(fb, 8.5, u, spin=360 * u)
    s.ring(fb, 13, .8, (255, 230, 180), .6, add=True, a0=360 * u, a1=360 * u + 220)


def wrath_of_the_fireball(s, u):
    """Wrath of the Fireball: a fireball bigger than he is, the street cracking under the heat, a whole swarm in its path."""
    s.vgrad([(0, (30, 10, 20)), (.5, (110, 30, 30)), (.75, (60, 20, 24)), (1, (20, 8, 10))])
    fb = (90, 42)
    s.rays(fb, 30, 10, 140, (255, 200, 140), .5, rot=10 * osc(u), seed=8, width=2.5)
    s.glow(fb, 90, (255, 120, 50), 1.0)
    for i in range(14):   # the swarm, far side, lit from the front
        x = 64 + i * 5.2; shade(s, x, 100 - (i % 3), 16 + (i * 7) % 6, lean=-.2 * osc(u, 1, i) - .1)
    rnd = random.Random(6)
    for i in range(9):   # cracks in the asphalt glowing with heat
        x0 = rnd.uniform(10, 120); pts = [(x0, 86)]
        for j in range(4):
            pts.append((pts[-1][0] + rnd.uniform(-7, 7), pts[-1][1] + rnd.uniform(2, 4)))
        s.line(pts, 1.4, (20, 8, 8)); s.line(pts, .6, ORANGE, .6 + .4 * osc(u, 1, i), add=True)
    img = rh("shoot"); c, h = (30, 50), 56
    s.sprite(img, c, h, anchor=(.5, .5), rim=(255, 160, 80), rim_a=1)
    p = at(img, c, h, (.5, .5), PALM_SH)
    s.line([p, fb], 6, ORANGE, .5, add=True, blur=2)
    for k in range(3):   # heat shells wobbling off it
        t = (u + k / 3) % 1
        s.ring(fb, 28 + 26 * t, 1.2 * (1 - t), (255, 220, 180), .5 * (1 - t), add=True, blur=.4)
    s.fireball(fb, 21, u, spin=360 * u)
    s.ring(fb, 27, 1.6, (255, 230, 190), .7, add=True, a0=360 * u, a1=360 * u + 250)
    s.ring(fb, 32, .8, (255, 200, 130), .5, add=True, a0=-360 * u + 90, a1=-360 * u + 300)
    s.embers(17, 30, u, (0, 20, WU, 100), rise=34)


def detonate(s, u):
    """Detonate: every Burn on the brute pulled into one point in its chest, and set off."""
    s.vgrad([(0, (24, 10, 20)), (1, (10, 4, 8))])
    core = (98, 54)
    s.rays(core, 34, 8, 150, (255, 210, 150), .55, rot=6 * osc(u), seed=5, width=2.2)
    s.glow(core, 80, (255, 130, 60), 1.0)
    s.poly([(68, 100), (72, 74), (80, 60), (90, 50), (106, 50), (116, 60), (124, 74), (128, 100)], (18, 8, 14), outline=(120, 40, 60), ow=.5)
    s.poly([(88, 50), (88, 34), (96, 28), (104, 30), (108, 38), (106, 50)], (18, 8, 14), outline=(120, 40, 60), ow=.5)
    for e in ((94, 38), (103, 38)):
        s.glow(e, 4, (255, 60, 40), .9)
    rnd = random.Random(3)
    for i in range(12):   # burn brands across its body, each one streaming into the core
        b = (rnd.uniform(74, 124), rnd.uniform(56, 96)); ph = rnd.random()
        s.flame(b, 5 + 1.5 * osc(u, 1, i), 1.6, -90, u, i, a=.8, glow=False)
        for j in range(4):
            t = (u * 2 + ph + j / 4) % 1
            q = (b[0] + (core[0] - b[0]) * t ** 1.6, b[1] + (core[1] - b[1]) * t ** 1.6)
            s.circle(q, .7 * (1 - t) + .3, GOLD, .9 * math.sin(math.pi * t), add=True)
    s.circle(core, 9 + 1.5 * osc(u, 2), HOT, .9, add=True, blur=2)
    for k in range(2):
        t = (u + k / 2) % 1
        s.ring(core, 10 + 40 * t, 2 * (1 - t), (255, 230, 190), .9 * (1 - t), add=True, blur=.4)
    img = rh("shoot"); c, h = (32, 52), 60
    s.sprite(img, c, h, rim=(255, 160, 80), rim_a=.9)
    p = at(img, c, h, (.5, .5), PALM_SH)
    s.glow(p, 8, GOLD, .9)
    s.text("DETONATE", (40, 90), 12, (255, 240, 220), .95, rot=4, stroke=(120, 20, 10), sw=.9)


def fire_wings(s, u):
    """Fire Wings: 'wings of living fire'; his wings catch, the flames rising with whatever he feels."""
    s.vgrad([(0, (14, 8, 18)), (.7, (40, 16, 18)), (1, (16, 8, 10))])
    c, h = (66, 56 + .6 * osc(u, 1)), 96
    s.glow((66, 46), 80, (255, 110, 40), .8)
    img = rh("fly")
    wing_fire(s, "fly", img, c, h, (.5, .5), u, size=1.5, seed=1)
    s.sprite(img, c, h, rim=(255, 150, 70), rim_a=1)
    wing_fire(s, "fly", img, c, h, (.5, .5), u + .5, size=.8, seed=2)
    for p in ((c[0] - 30, c[1] - 6), (c[0] + 30, c[1] - 6)):
        s.radial(p, 30, ORANGE, .28 + .08 * osc(u, 2))

    def path(t, r):   # loose fire feathers drifting off the wing tips
        x0 = r.choice((10, 122)) + r.uniform(-8, 8)
        return (x0 + r.uniform(-14, 14) * t, 30 + r.uniform(0, 30) + 50 * t)

    def draw(x, y, t, i, r):
        feather(s, (x, y), 7, 90 + 60 * math.sin(TAU * t + i), a=math.sin(math.pi * t), glow=False)
    s.stream(18, 6, u, path, draw)
    s.embers(19, 30, u, (0, 10, WU, 100), rise=40)


def wings_form(s, u):
    """Wings Form: the stance he learns to hold; wings spread wide in front of a rising sun of his own fire."""
    s.vgrad([(0, (40, 14, 30)), (.6, (150, 50, 40)), (.62, (40, 16, 20)), (1, (16, 8, 10))])
    sun = (66, 52)
    s.glow(sun, 70, (255, 150, 70), 1.0)
    s.circle(sun, 30, (255, 170, 80), .55, blur=2)
    s.circle(sun, 26, (255, 220, 150), .4, add=True, blur=2)
    s.rays(sun, 24, 30, 140, (255, 210, 150), .4, rot=30 * u, seed=9, width=3)
    s.poly([(0, 100), (0, 74), (20, 70), (40, 76), (56, 82), (76, 82), (96, 74), (118, 70), (WU, 72), (WU, 100)], (26, 10, 14), outline=(8, 4, 6))
    img = rh("fly"); c, h = (66, 52 + .8 * osc(u, 1)), 74
    wing_fire(s, "fly", img, c, h, (.5, .5), u, size=1.1, seed=3)
    s.sprite(img, c, h, rim=(255, 190, 110), rim_a=1)
    for i in range(6):   # fire feathers circling him, slow
        a = TAU * (u + i / 6)
        p = (66 + math.cos(a) * 54, 52 + math.sin(a) * 18)
        if math.sin(a) > -.2 or True:
            feather(s, p, 8, math.degrees(a) + 90, a=.85)
    s.ring((66, 92), 40, 1, GOLD, .6 + .2 * osc(u, 1), add=True, squash=.18)
    s.embers(20, 26, u, (10, 20, 122, 100), rise=30)


def ascendant(s, u):
    """Ascendant: higher than the clouds, light falling on him from above, the air itself carrying him."""
    s.vgrad([(0, (30, 40, 90)), (.5, (120, 120, 170)), (.8, (255, 200, 150)), (1, (255, 230, 200))])
    s.rays((66, -20), 14, 0, 140, (255, 240, 200), .3, rot=3 * osc(u), seed=10, width=3.5)
    s.glow((66, 30), 50, (255, 220, 160), .7)
    for row, (y, col, sp) in enumerate(((86, (240, 220, 220), 1), (94, (255, 240, 236), 2), (100, (255, 250, 248), 1))):
        rnd = random.Random(30 + row)
        for i in range(10):   # cloud banks scrolling past below him (whole width per loop)
            x = (rnd.uniform(0, WU + 40) + (WU + 40) * u * sp) % (WU + 40) - 20
            s.ellipse((x, y + rnd.uniform(-3, 3)), rnd.uniform(12, 22), rnd.uniform(4, 7), col, .9, blur=1.5)
    streaks(s, 5, 26, u, (66, 20), (0, -1), 50, length=(8, 18), reach=90, col=(255, 250, 240), a=.4)
    img = rh("fly"); c, h = (66, 42 + 1.0 * osc(u, 1)), 60
    s.ring((c[0] + 2, c[1] - 26), 9, 1, (255, 236, 170), .8, add=True, squash=.3)   # halo of light above his head
    wing_fire(s, "fly", img, c, h, (.5, .5), u, size=1.0, pal=((240, 150, 40), (255, 210, 80), (255, 240, 170), HOT), seed=4)
    s.sprite(img, c, h, rim=(255, 240, 200), rim_a=1)
    s.embers(21, 24, u, (20, 20, 112, 90), col=(255, 240, 190), rise=40)


def apex_predator(s, u):
    """Apex Predator: hanging in the air over the street like a hawk over a field; his gold eyes pick one out."""
    s.vgrad([(0, (40, 8, 14)), (.6, (100, 24, 20)), (1, (30, 8, 10))])
    s.glow((40, 34), 50, (255, 120, 50), .55)
    skyline(s, 7, 100, 10, 26, (20, 6, 10), edge=(200, 60, 40), win=.2)
    prey = (104, 96)
    s.speedlines(prey, 50, 18, (255, 220, 200), .18 + .06 * osc(u, 2), seed=3, w=.5, length=100)
    for i, x in enumerate((84, 94, 114, 124)):
        shade(s, x, 99 + (i % 2), 13, a=.9)
    shade(s, prey[0], 99, 15)
    k = .5 + .5 * osc(u, 1)
    s.ring((prey[0], prey[1] - 7), 12 - 2 * k, .8, GOLD, .9, add=True)
    for a in (0, 90, 180, 270):
        ar = math.radians(a + 45 * u)
        s.line([(prey[0] + math.cos(ar) * 8, prey[1] - 7 + math.sin(ar) * 8), (prey[0] + math.cos(ar) * 15, prey[1] - 7 + math.sin(ar) * 15)], .7, GOLD, .9, add=True)
    img = rh("fly_shoot"); c, h = (40, 40 + .6 * osc(u, 1)), 66
    wing_fire(s, "fly_shoot", img, c, h, (.5, .5), u, size=.9, seed=5)
    s.sprite(img, c, h, rim=(255, 140, 70), rim_a=1)
    e = at(img, c, h, (.5, .5), EYE_FL)
    s.glow(e, 6, GOLD, .9)
    for a in (0, 90):
        L = 6 + 2 * osc(u, 2)
        s.line([(e[0] - math.cos(math.radians(a)) * L, e[1] - math.sin(math.radians(a)) * L * .5),
                (e[0] + math.cos(math.radians(a)) * L, e[1] + math.sin(math.radians(a)) * L * .5)], .45, HOT, .95, add=True)
    s.line([e, (prey[0], prey[1] - 7)], .5, GOLD, .25, add=True, blur=.4)


def pinion_barrage(s, u):
    """Pinion Barrage: he flares his wings and they shed a storm of fire feathers, all into one target."""
    s.vgrad([(0, (20, 10, 30)), (.7, (60, 20, 30)), (1, (16, 8, 12))])
    img = rh("fly_shoot"); c, h = (36, 50 + .6 * osc(u, 1)), 74
    s.glow(c, 60, (255, 120, 50), .6)
    tgt = (112, 62)
    s.glow(tgt, 30, (255, 170, 90), .7)
    shade(s, 116, 100, 50, lean=.15)
    wing_fire(s, "fly_shoot", img, c, h, (.5, .5), u, size=.8, seed=6)
    s.sprite(img, c, h, rim=(255, 160, 80), rim_a=1)
    edges = wing_edges("fly_shoot")

    def path(t, r):   # feathers peel off his wings and converge
        st = at(img, c, h, (.5, .5), edges[r.randrange(len(edges))])
        k = t ** 1.3; mid = (st[0] + 30, st[1] - r.uniform(10, 30))
        return ((1 - k) ** 2 * st[0] + 2 * (1 - k) * k * mid[0] + k * k * tgt[0],
                (1 - k) ** 2 * st[1] + 2 * (1 - k) * k * mid[1] + k * k * tgt[1])

    def draw(x, y, t, i, r):
        feather(s, (x, y), 13, math.degrees(math.atan2(tgt[1] - y, tgt[0] - x)), a=min(1, t * 6) * min(1, (1 - t) * 8), glow=False)
        s.line([(x, y), (x - (tgt[0] - x) * .08, y - (tgt[1] - y) * .08)], 1.5, ORANGE, .4 * (1 - t), add=True, blur=.5)
    s.stream(22, 18, u, path, draw)
    for j in range(3):
        k = (u * 3 + j / 3) % 1
        s.ring(tgt, 4 + 14 * k, 1 * (1 - k), HOT, (1 - k), add=True)
    s.circle(tgt, 4, HOT, .8, add=True, blur=1)


def shockwave(s, u):
    """Shockwave: the palm fireball let go; it swells into a blast that wipes the shadow-zombie swarm off the street."""
    s.vgrad([(0, (30, 14, 34)), (.6, (90, 40, 50)), (.61, (40, 20, 26)), (1, (20, 10, 14))])
    skyline(s, 11, 62, 10, 34, (26, 12, 22), win=.25)
    o = (6, 74)
    s.glow(o, 70, (255, 150, 70), 1.1)
    s.rays(o, 22, 10, 150, (255, 210, 150), .45, rot=-20 + 5 * osc(u), seed=12, width=3)
    for k in range(3):   # the wave fronts rolling out across the street
        t = (u + k / 3) % 1; r = 20 + 130 * t
        s.ring(o, r, 6 * (1 - t) + .8, ORANGE, .7 * (1 - t), add=True, blur=1.5, squash=.55, a0=-80, a1=80)
        s.ring(o, r, 2 * (1 - t) + .3, HOT, .9 * (1 - t), add=True, squash=.55, a0=-80, a1=80)
    for i in range(12):   # the swarm caught in it, flung back and crumbling
        rr = random.Random(60 + i); x = 50 + i * 7 + rr.uniform(-2, 2)
        y = 96 + rr.uniform(-4, 4)
        k = .5 + .5 * osc(u, 1, i * .9)
        shade(s, x + 3 * k, y, rr.uniform(16, 24) * (1 - .25 * k), a=1 - .3 * k, lean=.5 + .3 * k)
    s.ash(23, 60, u, (40, 50, WU, 100), (24, 12, 22), -30)
    s.fireball(o, 12, u, spin=360 * u)
    s.embers(24, 20, u, (0, 40, 80, 100), rise=24, drift=10)


def flame_orbs(s, u):
    """Flame Orbs: months of training; six perfect orbs at once, every target hit dead centre."""
    s.vgrad([(0, (60, 34, 70)), (.5, (220, 120, 90)), (.66, (240, 160, 100)), (.67, (90, 54, 40)), (1, (40, 24, 20))])
    s.poly([(0, 100), (0, 46), (12, 52), (22, 66), (28, 100)], (80, 40, 34), outline=(30, 12, 10))
    targets = [(96, 52), (114, 72), (90, 82)]
    for i, tc in enumerate(targets):   # wooden target boards, scorched bullseyes
        s.line([(tc[0], tc[1] + 8), (tc[0], 100)], 1.6, (60, 36, 24))
        s.circle(tc, 9, (210, 180, 140), outline=(40, 24, 16), ow=.5)
        for r_, col in ((7, (180, 40, 30)), (5, (230, 210, 180)), (3, (180, 40, 30))):
            s.circle(tc, r_, col)
        s.circle(tc, 1.8, (20, 10, 8)); s.glow(tc, 6, ORANGE, .6 + .3 * osc(u, 2, i))
    c = (40, 50)
    s.glow(c, 34, (255, 150, 80), .7)
    for i in range(6):   # the hexagon of orbs, turning (1/6 turn per loop closes the loop)
        a = TAU * (i / 6 + u / 6)
        p = (c[0] + math.cos(a) * 16, c[1] + math.sin(a) * 16)
        s.fireball(p, 3.6, u, spin=360 * u + i * 60)
    s.ring(c, 16, .5, (255, 230, 180), .5, add=True)
    for j in range(3):   # orbs launched at the boards, one per target
        t = (u + j / 3) % 1; tc = targets[j]
        st = (c[0] + 16, c[1])
        p = (st[0] + (tc[0] - st[0]) * t, st[1] + (tc[1] - st[1]) * t - 8 * math.sin(math.pi * t))
        for q in range(4):
            tq = max(0, t - q * .03)
            pq = (st[0] + (tc[0] - st[0]) * tq, st[1] + (tc[1] - st[1]) * tq - 8 * math.sin(math.pi * tq))
            s.circle(pq, 2.6 - q * .5, ORANGE, .5 * (1 - q / 4), add=True, blur=.5)
        s.fireball(p, 3, u, a=min(1, t * 8) * min(1, (1 - t) * 10))
    s.text("DEAD CENTRE", (70, 14), 10, (255, 240, 220), .9, rot=-3, stroke=(120, 20, 10), sw=.8)


def feather_dart(s, u):
    """Feather Dart: one feather off his wing, thrown hard and burning, pinning a shadow to the wall."""
    s.vgrad([(0, (10, 12, 30)), (.7, (30, 20, 40)), (1, (14, 10, 16))])
    s.circle((26, 20), 9, (250, 240, 220), .9, blur=.5); s.glow((26, 20), 30, (200, 210, 255), .4)
    s.poly([(96, 0), (WU, 0), (WU, 100), (96, 100)], (40, 30, 38), outline=(10, 6, 10))
    for y in range(4, 100, 7):   # brick wall
        off = 4 if (y // 7) % 2 else 0
        for x in range(96 + off, 132, 9):
            s.line([(x, y), (x, y + 7)], .3, (20, 14, 18))
        s.line([(96, y), (WU, y)], .3, (20, 14, 18))
    shade(s, 104, 100, 56, lean=-.05)
    hit = (106, 54)
    y = 54 + .8 * osc(u, 1)
    p = (78 + 3 * osc(u, 1, .4), y)
    streaks(s, 6, 20, u, (p[0] - 8, y), (1, 0), 6, length=(10, 30), reach=60, speed=3)
    s.line([(4, y + 3), (p[0] - 6, y)], 5, ORANGE, .35, add=True, blur=2)
    for i in range(4):
        s.flame((p[0] - 8 - i * 8, y), 14 - i * 2, 3 - i * .4, 180 + 4 * osc(u, 2, i), u, i, a=.8, glow=False)
    feather(s, p, 34, 0)
    s.glow(hit, 14, GOLD, .5 + .2 * osc(u, 2))
    for k in range(6):
        a = TAU * k / 6 + .3
        s.line([hit, (hit[0] + math.cos(a) * (6 + 2 * osc(u, 2, k)), hit[1] + math.sin(a) * (6 + 2 * osc(u, 2, k)))], .5, HOT, .8, add=True)


def updraft(s, u):
    """Updraft: a column of hot air off the burning rooftop; Kouji rides it up, wings out, lazy as anything."""
    s.vgrad([(0, (60, 70, 130)), (.6, (250, 170, 120)), (.75, (240, 130, 90)), (.76, (50, 30, 34)), (1, (24, 14, 18))])
    s.poly([(0, 100), (0, 78), (WU, 78), (WU, 100)], (40, 24, 28), outline=(14, 8, 10))
    for i in range(6):
        s.flame((44 + i * 9, 79), 9 + 3 * osc(u, 1, i), 3, -90, u, i, a=.9)
    for k in range(9):   # heat shimmer bands climbing the column
        x = 44 + k * 5.6
        pts = [(x + 2.4 * math.sin(y * .18 + TAU * u * 2 + k), y) for y in range(78, -4, -3)]
        s.line(pts, 1.2, (255, 230, 200), .12, add=True, blur=.6)
    s.glow((66, 50), 40, (255, 180, 120), .25)

    def path(t, r):   # feathers and embers spiralling up the column
        a = r.uniform(0, TAU) + TAU * 1.5 * t
        return (66 + math.cos(a) * r.uniform(10, 22), 80 - 90 * t)

    def draw(x, y, t, i, r):
        if i % 3 == 0:
            feather(s, (x, y), 6, -90 + 40 * math.sin(TAU * t * 2 + i), a=math.sin(math.pi * t), glow=False)
        else:
            s.circle((x, y), .6, HOT, math.sin(math.pi * t), add=True); s.circle((x, y), 1.6, GOLD, .25 * math.sin(math.pi * t), add=True, blur=.6)
    s.stream(25, 30, u, path, draw)
    kp = (66 + 6 * osc(u, 1), 34 + 3 * osc(u, 1, 1.2))
    s.glow(kp, 20, (255, 190, 120), .25)
    s.sprite(kouji("front"), kp, 36, rot=4 * osc(u, 1, .3), rim=(255, 220, 170), shadow=False)


def wing_guard(s, u):
    """Wing Guard: wings swept round in front of him like a wall; the shots hit feathers of fire and burn up."""
    s.vgrad([(0, (20, 10, 18)), (1, (10, 6, 10))])
    wings = rh("fly", only={"wing_2", "Wing_1"}, move={"wing_2": (70, 10), "Wing_1": (-70, 10)})
    c = (66, 50)
    s.glow(c, 70, (255, 110, 40), .8)
    s.sprite(wings, (c[0], c[1] + .4 * osc(u, 1)), 92, rim=(255, 150, 70), rim_a=1)
    s.radial((c[0], c[1] + 4), 46, ORANGE, .25 + .08 * osc(u, 2), squash=.8)
    s.ring((c[0], c[1] + 6), 46, 1.4, (255, 210, 150), .5 + .2 * osc(u, 1), add=True, squash=.85, blur=.5)
    for j in range(5):   # shots coming in and burning up against the guard
        rr = random.Random(70 + j); t = (u + j / 5) % 1
        hy = rr.uniform(26, 76); hx = 66 + (hy - 50) * .1 + 30 * rr.choice((-1, 1)) * rr.random()
        if t < .5:
            k = t / .5; p = (WU + 10 - (WU + 10 - hx) * k, hy)
            s.line([(p[0] + 10, p[1]), p], 1.2, (200, 200, 210), .8)
            s.circle(p, .9, (230, 230, 240))
        else:
            k = (t - .5) / .5
            s.glow((hx, hy), 6 + 6 * k, GOLD, (1 - k))
            s.circle((hx, hy), 1.4 * (1 - k), ORANGE, 1 - k, add=True)
            for q in range(5):
                a = rr.uniform(-1.2, 1.2)
                s.line([(hx, hy), (hx + math.cos(a) * 8 * k, hy + math.sin(a) * 8 * k)], .4, HOT, 1 - k, add=True)
    s.embers(26, 24, u, (10, 10, 122, 100), rise=26)


def slipstream(s, u):
    """Slipstream: riding the wake of the wind; Kouji tucked in behind a ribbon of fire."""
    s.vgrad([(0, (40, 50, 110)), (.6, (200, 130, 150)), (1, (255, 190, 140))])
    for k in range(7):   # wind ribbons flowing left to right
        y0 = 12 + k * 13
        pts = [(x, y0 + 4 * math.sin(x * .07 + TAU * u + k)) for x in range(-4, 136, 3)]
        s.line(pts, 1.4, (255, 250, 245), .25, add=True, blur=.6)
        s.line(pts, .4, (255, 255, 255), .4, add=True)
    rib = [(x, 56 + 16 * math.sin(x * .05 - TAU * u)) for x in np.linspace(-4, 136, 60)]
    for i in range(1, len(rib), 2):   # the fire ribbon
        a = math.degrees(math.atan2(rib[i - 1][1] - rib[i][1], rib[i - 1][0] - rib[i][0]))
        s.flame(rib[i], 10, 3.4, a, u, i, a=.85, glow=i % 6 == 1, sway=.1)
    x = 80; y = 56 + 16 * math.sin(x * .05 - TAU * u) - 9
    s.glow((x, y), 14, (255, 190, 120), .2)
    s.sprite(kouji("side"), (x, y), 26, rot=-8 * math.cos(x * .05 - TAU * u), rim=(255, 220, 170), shadow=False)
    streaks(s, 7, 20, u, (110, 50), (1, 0), 40, reach=120, speed=2, a=.5)


def spark_volley(s, u):
    """Spark Volley: a spray of quick sparks down a dark alley, each one landing with a burn."""
    s.vgrad([(0, (16, 12, 24)), (1, (8, 6, 10))])
    s.poly([(0, 0), (22, 0), (30, 100), (0, 100)], (28, 20, 26), outline=(8, 6, 8))
    s.poly([(WU, 0), (110, 0), (102, 100), (WU, 100)], (28, 20, 26), outline=(8, 6, 8))
    src = (10, 60)
    s.glow(src, 30, (255, 170, 90), .9)
    tg = [(96, 50), (106, 74), (88, 86), (112, 40)]
    for x, y in ((98, 100), (110, 100)):
        shade(s, x, y, 42 if x == 98 else 54, lean=-.1)
    for j in range(10):
        rr = random.Random(90 + j); t = (u * 2 + j / 10) % 1; tc = tg[j % 4]
        p = (src[0] + (tc[0] - src[0]) * t, src[1] + (tc[1] - src[1]) * t + rr.uniform(-6, 6) * math.sin(math.pi * t))
        L = 9
        d = ((tc[0] - src[0]), (tc[1] - src[1])); n = math.hypot(*d); d = (d[0] / n, d[1] / n)
        s.line([(p[0] - d[0] * L, p[1] - d[1] * L), p], 1.6, ORANGE, .7, add=True, blur=.5)
        s.line([(p[0] - d[0] * L * .6, p[1] - d[1] * L * .6), p], .5, HOT, 1, add=True)
        s.circle(p, .9, HOT, 1, add=True)
    for i, tc in enumerate(tg):
        k = (u * 2 + i / 4) % 1
        s.glow(tc, 5 + 5 * k, GOLD, .8 * (1 - k))
        s.flame((tc[0], tc[1] + 2), 4 + 2 * osc(u, 1, i), 1.4, -90, u, i, a=.9, glow=False)
    s.embers(27, 18, u, (60, 30, 120, 96), rise=18)


def flame_shield(s, u):
    """Flame Shield: flames burst out on instinct and burn the bullet out of the air; the shooter gets blown back."""
    s.vgrad([(0, (26, 14, 20)), (.7, (50, 24, 26)), (1, (18, 10, 12))])
    c = (36, 56)
    s.glow(c, 70, (255, 130, 60), 1.0)
    for i in range(18):   # the burst: a dome of flame tongues facing the gun
        a = -90 + (i - 8.5) * 11
        b = (c[0] + math.cos(math.radians(a)) * 14, c[1] + math.sin(math.radians(a)) * 20)
        s.flame(b, 18 + 5 * osc(u, 1, i * 1.7), 4.5, a, u, i, a=.9, glow=i % 4 == 0, sway=.15)
    s.ring(c, 30, 2, (255, 220, 160), .6 + .2 * osc(u, 2), add=True, a0=-100, a1=100, squash=1.3, blur=.6)
    b = (64 + 1.2 * osc(u, 1), 54)   # the bullet, stopped and melting
    s.glow(b, 9, GOLD, .9)
    s.ellipse(b, 3.4, 2, (255, 160, 60))
    s.ellipse((b[0] - .6, b[1] - .4), 2, 1, (255, 240, 200), add=True)
    for d_ in range(3):   # molten drips falling off it
        t = (u + d_ / 3) % 1
        s.circle((b[0] - 1 + d_, b[1] + 2 + 16 * t * t), .7 * (1 - t) + .2, ORANGE, 1 - t, add=True)
    for i in range(3):
        t = (u + i / 3) % 1
        s.line([(b[0] + 6 + 30 * t, b[1] + (i - 1) * 3), (b[0] + 14 + 30 * t, b[1] + (i - 1) * 3)], .6, (255, 240, 220), (1 - t) * .7, add=True)
    g = (112 + 1.5 * osc(u, 1), 96)   # the shooter, rocked back by the blast
    s.poly([(g[0] - 6, 100), (g[0] - 4, g[1] - 26), (g[0] + 2, g[1] - 34), (g[0] + 8, g[1] - 30), (g[0] + 6, g[1] - 14), (g[0] + 8, 100)], (16, 10, 14), outline=(60, 30, 40), ow=.3)
    s.circle((g[0] + 4, g[1] - 38), 4, (16, 10, 14), outline=(60, 30, 40), ow=.3)
    s.line([(g[0] - 2, g[1] - 28), (g[0] - 12, g[1] - 32)], 1.8, (16, 10, 14))
    s.line([(g[0] - 12, g[1] - 32), (g[0] - 18, g[1] - 33)], 1.2, (60, 60, 70))
    s.embers(28, 22, u, (10, 20, 80, 90), rise=26)


BATCH1 = ["dive", "skyfall", "talon_dash", "swoop", "fireball", "wrath_of_the_fireball", "detonate", "fire_wings", "wings_form",
          "ascendant", "apex_predator", "pinion_barrage", "shockwave", "flame_orbs", "feather_dart", "updraft", "wing_guard",
          "slipstream", "spark_volley", "flame_shield"]

# ==================================================================== batch 2 (Burn / fire shots)
SMOKE = (46, 40, 46)


def burning(s, x, y, h, u, seed=0, n=5, size=1.0, a=1.0, pal=FIRE):
    """Burn on a figure (feet at x,y, height h): flame tongues licking up its body."""
    rnd = random.Random(seed)
    for i in range(n):
        b = (x + rnd.uniform(-.14, .14) * h, y - rnd.uniform(.12, .8) * h)
        hh = h * rnd.uniform(.18, .32) * size
        s.flame(b, hh * (1 + .15 * osc(u, 1, i * 1.9 + seed)), hh * .3, -90 + rnd.uniform(-12, 12), u, i + seed, pal=pal, a=a,
                glow=i % 2 == 0, sway=.22)


def gem_monster(s, x, y, h, u, a=1.0, gem=PURPLE, ph=0.0, lit=(150, 140, 160)):
    """Gem monster: hulking cracked-stone brute with a glowing gem set in its forehead. Returns the gem point."""
    w = h * .62
    pts = [(x - w * .5, y), (x - w * .55, y - h * .35), (x - w * .64, y - h * .55), (x - w * .42, y - h * .72), (x - w * .22, y - h * .78),
           (x - w * .2, y - h * .95), (x + w * .02, y - h * 1.02), (x + w * .22, y - h * .94), (x + w * .26, y - h * .78),
           (x + w * .46, y - h * .72), (x + w * .66, y - h * .54), (x + w * .56, y - h * .34), (x + w * .5, y)]
    s.poly(pts, (74, 70, 82), a, outline=(14, 12, 16), ow=.6)
    s.radial((x - w * .25, y - h * .6), h * .5, lit, .25 * a)
    s.poly([(x + w * .12, y), (x + w * .5, y), (x + w * .56, y - h * .34), (x + w * .66, y - h * .54), (x + w * .3, y - h * .5)], (50, 46, 58), .7 * a)
    rnd = random.Random(int(x * 7 + h))
    for i in range(6):
        p = [(x + rnd.uniform(-.4, .4) * w, y - rnd.uniform(.15, .7) * h)]
        for j in range(3):
            p.append((p[-1][0] + rnd.uniform(-.08, .08) * w, p[-1][1] + rnd.uniform(.03, .08) * h))
        s.line(p, max(.3, h * .008), (24, 20, 28), a)
    for e in (-1, 1):
        ep = (x + w * .02 + e * w * .14, y - h * .79)
        s.ellipse(ep, h * .03, h * .014, (255, 150, 60), a, add=True); s.glow(ep, h * .06, (255, 110, 40), .6 * a)
    g = (x + w * .02, y - h * .9); r = h * .055
    s.glow(g, h * .28, gem, (.8 + .2 * osc(u, 2, ph)) * a)
    s.poly([(g[0], g[1] - r), (g[0] + r * .8, g[1]), (g[0], g[1] + r * .8), (g[0] - r * .8, g[1])],
           tuple(min(255, c + 50) for c in gem), a, outline=(30, 10, 40), ow=.3)
    return g


def haze(s, y0, y1, amp, u, freq=.35, k=1):
    """Heat shimmer: rows between y0 and y1 (units) slide sideways in a travelling sine (periodic in u)."""
    r0, r1 = int(max(0, (y0 - s.oy) * s.k)), int(min(s.H, (y1 - s.oy) * s.k))
    xs = np.arange(s.W)
    for r in range(r0, r1):
        yu = r / s.k + s.oy
        fade = math.sin(math.pi * (yu - y0) / max(1e-3, y1 - y0))
        sh = amp * s.k * fade * math.sin(yu * freq * TAU / 4 - TAU * k * u)
        i0 = math.floor(sh); fr = sh - i0
        row = s.rgb[r]
        s.rgb[r] = row[np.clip(xs - i0, 0, s.W - 1)] * (1 - fr) + row[np.clip(xs - i0 - 1, 0, s.W - 1)] * fr


def rain(s, seed, n, u, box, a=.35, L=5, slant=1.5):
    x0, y0, x1, y1 = box
    for i in range(n):
        rr = random.Random(seed * 100 + i); t = (u * 3 + rr.random()) % 1
        x = rr.uniform(x0, x1) + slant * t * (y1 - y0) / L * .2; y = y0 + (y1 - y0) * t
        s.line([(x, y), (x - slant, y - L)], .25, (200, 210, 240), a, add=True)


def smoke(s, seed, n, u, box, rise=40, col=SMOKE, a=.5, size=(3, 9)):
    x0, y0, x1, y1 = box

    def path(t, r):
        return (r.uniform(x0, x1) + 6 * t + 2 * math.sin(TAU * t + r.random() * 6), r.uniform(y0, y1) - rise * t)

    def draw(x, y, t, i, r):
        s.circle((x, y), r.uniform(*size) * (.5 + t), col, a * math.sin(math.pi * t), blur=2)
    s.stream(seed, n, u, path, draw)


def street(s, y, col=(22, 14, 18), edge=None):
    s.poly([(0, y), (WU, y), (WU, 100), (0, 100)], col)
    if edge:
        s.line([(0, y), (WU, y)], .4, edge, .5, add=True)


def ignite(s, u):
    """Ignite: one spark flicked off his fingertips lands on a shadow zombie's shoulder and catches: the first Burn."""
    s.vgrad([(0, (14, 10, 24)), (.72, (40, 22, 36)), (1, (14, 8, 12))])
    skyline(s, 21, 80, 14, 42, (26, 14, 26), win=.2)
    street(s, 80, edge=(255, 140, 80))
    zx, zy, zh = 88, 99, 66
    sh = (zx - 7, zy - zh * .66)
    s.glow(sh, 34, (255, 120, 50), .7 + .1 * osc(u, 2))
    shade(s, zx, zy, zh, lean=-.08)
    for i in range(4):   # the burn catching on its shoulder
        s.flame((sh[0] - 2 + i * 2.4, sh[1] + 1.5), 9 + 4 * osc(u, 1, i * 1.6) - abs(i - 1.5) * 1.5, 2.6, -95 + i * 4, u, i, a=.95,
                glow=i == 1, sway=.24)
    st = (4, 26)

    def arc(t):
        return (st[0] + (sh[0] - st[0]) * t, st[1] + (sh[1] - st[1]) * t - 26 * math.sin(math.pi * t))
    for j in range(2):   # a spark every half loop
        t = (u * 2 + j * .5) % 1
        k = ramp_(t, 0, .55)
        if t < .55:
            fade = min(1, t * 12)
            for q in range(10):
                tq = max(0, k - q * .025)
                s.circle(arc(tq), 1.1 - q * .09, GOLD if q else HOT, fade * (1 - q / 10), add=True, blur=.2)
            s.glow(arc(k), 6, ORANGE, .8 * fade)
        else:
            kk = (t - .55) / .45
            s.ring(sh, 3 + 14 * kk, 1.2 * (1 - kk) + .2, HOT, .9 * (1 - kk), add=True, blur=.3)
            s.glow(sh, 12 * (1 - kk) + 2, HOT, .8 * (1 - kk))
    s.embers(31, 18, u, (60, 20, 120, 70), rise=22)


def ramp_(x, a, b):
    return max(0.0, min(1.0, (x - a) / (b - a)))


def kindle(s, u):
    """Kindle: Kouji's lesson in patience; a breath at a time, he coaxes a spark in the kindling into a flame."""
    s.vgrad([(0, (8, 12, 30)), (.6, (24, 22, 46)), (.78, (40, 26, 34)), (1, (16, 10, 12))])
    rnd = random.Random(3)
    for i in range(34):
        s.circle((rnd.uniform(0, WU), rnd.uniform(0, 55)), rnd.uniform(.15, .35), (255, 250, 240), .45 + .35 * osc(u, 1, i), add=True)
    for i in range(9):   # pine silhouettes
        x = i * 16 + rnd.uniform(-3, 3); hh = rnd.uniform(26, 44)
        s.poly([(x - 8, 80), (x, 80 - hh), (x + 8, 80)], (12, 14, 22))
    street(s, 80, (20, 14, 14))
    fc = (78, 88)
    s.glow(fc, 46, (255, 140, 60), .75 + .12 * osc(u, 1))
    for a_, d in ((-18, 1), (18, -1), (0, 0)):   # kindling sticks
        ar = math.radians(a_)
        s.line([(fc[0] - math.cos(ar) * 12, fc[1] + 4 + math.sin(ar) * 2), (fc[0] + math.cos(ar) * 12, fc[1] + 4 - math.sin(ar) * 2)], 2.2, (70, 40, 26))
        s.line([(fc[0] - math.cos(ar) * 10, fc[1] + 3 + math.sin(ar) * 2), (fc[0] + math.cos(ar) * 10, fc[1] + 3 - math.sin(ar) * 2)], .5, (255, 150, 60), .5, add=True)
    for r_ in range(7):   # stone ring
        s.circle((fc[0] - 16 + r_ * 5.3, fc[1] + 8), 2.4, (64, 58, 66))
    gust = .5 + .5 * osc(u, 1)
    s.flame((fc[0] + 1, fc[1] + 2), 12 + 8 * gust, 4 + 1.5 * gust, -90 + 10 * gust, u, 1, sway=.2)
    kp = (36, 72 + .6 * osc(u, 1, 1))
    s.glow((kp[0] + 4, kp[1]), 20, (255, 200, 140), .35)
    s.sprite(kouji("side").transpose(Image.FLIP_LEFT_RIGHT), kp, 30, rim=(255, 190, 120), rim_a=.9)
    beak = (kp[0] + 9, kp[1] - 4)
    for j in range(5):   # his breath, little puffs towards the spark
        t = (u * 2 + j / 5) % 1
        p = (beak[0] + (fc[0] - 4 - beak[0]) * t, beak[1] + (fc[1] - 2 - beak[1]) * t + 2 * math.sin(TAU * t))
        s.ring(p, 1.2 + 2.2 * t, .35, (230, 240, 255), .55 * math.sin(math.pi * t), add=True, a0=-60, a1=60)
    s.embers(32, 16, u, (60, 50, 100, 86), rise=34, size=(.25, .6))


def smolder(s, u):
    """Smolder: no big blaze, just heat working into the cracks of a gem monster and refusing to leave."""
    s.vgrad([(0, (26, 22, 28)), (.7, (44, 34, 38)), (1, (18, 14, 16))])
    smoke(s, 33, 18, u, (40, 20, 110, 70), rise=40, a=.35, size=(4, 10))
    street(s, 88, (26, 20, 22))
    gx, gy, gh = 70, 98, 86
    g = gem_monster(s, gx, gy, gh, u, lit=(200, 120, 90))
    w = gh * .62
    rnd = random.Random(9)
    for i in range(9):   # cracks glowing from the heat inside, pulsing slowly
        p = [(gx + rnd.uniform(-.42, .42) * w, gy - rnd.uniform(.1, .7) * gh)]
        for j in range(4):
            p.append((p[-1][0] + rnd.uniform(-3, 3), p[-1][1] + rnd.uniform(2, 5)))
        k = .55 + .45 * osc(u, 1, i * 1.3)
        s.line(p, 1.4, (255, 90, 30), .5 * k, add=True, blur=.6)
        s.line(p, .5, GOLD, .9 * k, add=True)
    for i in range(6):   # low red embers clinging round its feet
        s.flame((gx - 24 + i * 10, gy - 2), 6 + 2 * osc(u, 1, i), 2.4, -90, u, i, pal=(RED, (200, 60, 30), ORANGE, GOLD), a=.75, glow=False, sway=.1)
    smoke(s, 34, 22, u, (gx - 26, gy - 70, gx + 26, gy - 10), rise=36, a=.45, size=(2, 6))
    s.embers(35, 14, u, (gx - 30, 30, gx + 30, 96), rise=30, size=(.25, .55), a=.7)


def fan_the_flames(s, u):
    """Fan the Flames: Kouji beats his wings at a burning shadow zombie and the fire doubles."""
    s.vgrad([(0, (30, 14, 26)), (.6, (90, 34, 40)), (.61, (36, 18, 22)), (1, (18, 10, 12))])
    skyline(s, 36, 62, 8, 26, (30, 14, 24), win=.18)
    zx, zy = 96, 99
    s.glow((zx, zy - 30), 60, (255, 120, 50), 1.0)
    shade(s, zx, zy, 56, lean=.15)
    for i in range(9):   # flames, leaning with the gusts
        rr = random.Random(40 + i)
        b = (zx - 14 + i * 3.5, zy - rr.uniform(6, 40))
        s.flame(b, 18 + 6 * osc(u, 2, i), 4.5, -70 + 6 * osc(u, 2, i * .7), u, i, a=.95, glow=i % 3 == 0, sway=.25)
    kc = (28, 46 + 2 * osc(u, 2))
    s.glow(kc, 22, (255, 220, 190), .3)
    s.sprite(kouji("front"), kc, 36, rot=8 * osc(u, 2), rim=(255, 210, 160), rim_a=.8)
    for j in range(6):   # gusts off his wings
        t = (u * 2 + j / 6) % 1; yy = kc[1] - 10 + j * 4
        pts = [(kc[0] + 12 + 60 * t + q * 3, yy + 6 * t + 3 * math.sin(q * .6 + j)) for q in range(8)]
        s.line(pts, .7, (255, 245, 235), .6 * math.sin(math.pi * t), add=True)
    s.text("x2", (zx + 2, 22 + 1.2 * osc(u, 2)), 18, (255, 240, 200), .95, rot=-6, stroke=(130, 30, 10), sw=1.2)
    s.embers(36, 26, u, (60, 20, 130, 96), rise=30, drift=10)


def backdraft(s, u):
    """Backdraft: the door gives and every bit of Burn inside goes off at once, blowing out into the street."""
    s.vgrad([(0, (20, 14, 22)), (1, (12, 8, 10))])
    s.poly([(0, 0), (70, 0), (70, 100), (0, 100)], (44, 30, 30), outline=(14, 10, 10))
    for r in range(10):   # bricks
        y = r * 10
        for c in range(8):
            x = c * 10 + (5 if r % 2 else 0)
            s.poly([(x, y), (x + 9.4, y), (x + 9.4, y + 9.4), (x, y + 9.4)], (60, 38, 36), .7)
    d = (36, 34, 60, 100)
    s.poly([(d[0], d[1]), (d[2], d[1]), (d[2], d[3]), (d[0], d[3])], (255, 200, 120))
    s.glow(((d[0] + d[2]) / 2, 66), 50, (255, 140, 60), 1.2)
    s.poly([(d[2], d[1]), (d[2] + 14, d[1] + 6 + osc(u, 4) * .5), (d[2] + 14, d[3] - 2), (d[2], d[3])], (50, 30, 24), outline=(14, 8, 8))  # door hanging open
    o = (60, 66)
    for i in range(12):   # the fire jet rolling out of the doorway
        a = -10 + (i - 5.5) * 7
        s.flame((o[0] - 4, o[1] + (i - 5.5) * 2.4), 46 + 10 * osc(u, 1, i * 1.3), 9, a, u, i, a=.9, glow=i % 4 == 0, sway=.12)
    for k in range(3):   # smoke rings blown out
        t = (u + k / 3) % 1
        c = (78 + 56 * t, 62 - 10 * t)
        s.ring(c, 8 + 18 * t, 3, SMOKE, .7 * math.sin(math.pi * t), blur=1.5, squash=1.5)
    sh = (110 + 2 * osc(u, 1), 99)
    shade(s, sh[0], sh[1], 50, lean=.45 + .05 * osc(u, 1))
    burning(s, sh[0], sh[1], 50, u, seed=3, n=6)
    s.embers(37, 28, u, (60, 20, WU, 96), rise=10, drift=12)


def flashover(s, u):
    """Flashover: the fire rolls along the ceiling and the whole room lights at once; every one of them is caught."""
    s.vgrad([(0, (60, 20, 16)), (.4, (40, 18, 18)), (1, (16, 10, 10))])
    s.poly([(10, 24), (30, 24), (30, 54), (10, 54)], (255, 210, 140))   # window, blown out
    s.line([(20, 24), (20, 54)], 1, (40, 20, 20)); s.line([(10, 39), (30, 39)], 1, (40, 20, 20))
    s.poly([(100, 30), (126, 30), (126, 100), (100, 100)], (36, 20, 18), outline=(10, 6, 6))   # doorway
    s.glow((66, 8), 90, (255, 130, 50), 1.1)
    for i in range(24):   # the fire rolling across the ceiling
        x = -4 + i * 6 + 1.5 * osc(u, 1, i)
        s.flame((x, -2), 22 + 6 * osc(u, 1, i * 1.7), 6, 75 + 15 * osc(u, 1, i), u, i, a=.95, glow=i % 5 == 0, sway=.2)
    s.radial((66, 60), 70, (255, 200, 120), .25 + .1 * osc(u, 2))
    for j, (x, h) in enumerate(((40, 50), (64, 58), (88, 48))):
        shade(s, x, 99, h, lean=.1 * (j - 1))
        burning(s, x, 99, h, u, seed=10 + j, n=5)
    street(s, 96, (30, 16, 14))
    for i in range(12):   # floor catching between them
        s.flame((4 + i * 11, 97), 8 + 3 * osc(u, 1, i), 3, -90, u, i + 30, a=.8, glow=False)
    s.text("FWOOMP", (66, 50), 13, (255, 244, 220), .7 + .2 * osc(u, 2), rot=-3, stroke=(120, 20, 10), sw=1)


def ember_storm(s, u):
    """Ember Storm: a whirlwind of embers over the rooftops, raining sparks onto every one of them."""
    s.vgrad([(0, (10, 8, 22)), (.5, (54, 22, 40)), (1, (20, 10, 14))])
    vc = (66, 36)
    s.glow(vc, 50, (255, 120, 50), .7)

    def path(t, r):   # spiral round the vortex, falling out the bottom
        a = r.uniform(0, TAU) + TAU * 2 * t; rad = 10 + 34 * r.random() * (1 - .3 * t)
        return (vc[0] + math.cos(a) * rad, vc[1] + math.sin(a) * rad * .35 + 50 * t * t * r.random())

    def draw(x, y, t, i, r):
        fade = min(1, t * 6) * min(1, (1 - t) * 4)
        s.circle((x, y), 1.4, ORANGE, .3 * fade, add=True, blur=.6)
        s.circle((x, y), r.uniform(.3, .7), HOT, fade, add=True)
    s.stream(38, 160, u, path, draw)
    for k in range(3):
        s.ring(vc, 18 + k * 12, .6, GOLD, .35, add=True, squash=.35, a0=360 * u + k * 90, a1=360 * u + k * 90 + 200)
    skyline(s, 39, 100, 14, 34, (24, 12, 20), edge=(255, 140, 80), win=.25)
    for j, x in enumerate((20, 50, 84, 112)):
        y = 100 - random.Random(39 + j).uniform(14, 20)
        shade(s, x, 100, 24, lean=.1 * (-1) ** j)
        burning(s, x, 100, 24, u, seed=40 + j, n=3, size=.9)
    for i in range(30):   # sparks raining down onto them
        rr = random.Random(500 + i); t = (u * 2 + rr.random()) % 1
        x = rr.uniform(0, WU) + 6 * t; y = 50 + 50 * t
        s.line([(x, y), (x - 1.5, y - 4)], .4, GOLD, math.sin(math.pi * t), add=True)


def conflagration(s, u):
    """Conflagration: everything that was burning goes up at once; the whole block is a wall of fire."""
    s.vgrad([(0, (40, 10, 10)), (.5, (140, 40, 20)), (1, (30, 10, 10))])
    s.glow((66, 70), 100, (255, 130, 50), 1.0)
    smoke(s, 41, 20, u, (0, 0, WU, 40), rise=30, col=(30, 18, 18), a=.6, size=(6, 14))
    skyline(s, 42, 82, 16, 46, (30, 10, 12), win=.5)
    rnd = random.Random(43)
    for i in range(22):   # the skyline ablaze
        x = i * 6.3; base = 82 - rnd.uniform(16, 46) * .7
        s.flame((x, base + 6), 26 + 10 * osc(u, 1, i * 1.3), 7, -90 + 6 * osc(u, 1, i), u, i, a=.9, glow=i % 4 == 0, sway=.15)
    street(s, 82, (24, 10, 10))
    for j, x in enumerate((16, 40, 66, 92, 116)):
        h = 30 + 6 * (j % 2)
        shade(s, x, 99, h, lean=.1 * (j - 2))
        burning(s, x, 99, h, u, seed=50 + j, n=5, size=1.2)
    s.rays((66, 60), 20, 10, 110, (255, 210, 150), .2, rot=8 * osc(u), seed=4)
    s.embers(44, 40, u, (0, 10, WU, 100), rise=40, drift=8)


def meltdown(s, u):
    """Meltdown: all the Burn poured into one gem; it goes white-hot and melts out of the monster's head."""
    s.vgrad([(0, (30, 14, 18)), (1, (14, 8, 10))])
    gx, gy, gh = 66, 152, 128
    s.glow((gx, gy - gh * .9), 80, (255, 120, 50), 1.0)
    g = gem_monster(s, gx, gy, gh, u, gem=(255, 220, 180), lit=(255, 150, 90))
    s.radial(g, 30, (255, 90, 40), .5)
    s.rays(g, 26, 4, 70, (255, 230, 190), .4, rot=15 * osc(u), seed=8)
    s.circle(g, 6.5, HOT, add=True, blur=1)
    s.circle(g, 4, (255, 255, 255), add=True)
    for i in range(6):   # molten gem running down its face
        rr = random.Random(60 + i); x = g[0] - 6 + i * 2.4
        L = 10 + rr.uniform(4, 16)
        pts = [(x + .8 * math.sin(q * .8 + i), g[1] + 3 + q * L / 8) for q in range(9)]
        s.line(pts, 1.6, ORANGE, .9, add=True, blur=.3); s.line(pts, .6, HOT, 1, add=True)
        t = (u + rr.random()) % 1   # a drip falling off the end
        s.circle((pts[-1][0], pts[-1][1] + 22 * t * t), .9, GOLD, 1 - t, add=True)
    for i in range(8):   # fire jetting out of the cracks
        a = -160 + i * 20
        b = (g[0] + math.cos(math.radians(a)) * 16, g[1] + math.sin(math.radians(a)) * 10)
        s.flame(b, 14 + 5 * osc(u, 1, i * 1.4), 3.4, a, u, i, a=.9, glow=False)
    s.text("MELTDOWN", (66, 90), 12, (255, 240, 210), .9, rot=-3, stroke=(120, 20, 10), sw=1)
    s.embers(45, 26, u, (20, 10, 110, 90), rise=30)


def cinder_toss(s, u):
    """Cinder Toss: a glowing lump of cinder lobbed over a wall into the pack, bursting on the closest one."""
    s.vgrad([(0, (20, 18, 40)), (.62, (70, 40, 60)), (.63, (34, 22, 28)), (1, (16, 10, 12))])
    skyline(s, 46, 63, 6, 22, (28, 16, 30), win=.2)
    s.poly([(0, 100), (0, 54), (24, 54), (24, 100)], (56, 44, 46), outline=(16, 12, 12))   # the wall it's thrown over
    for r in range(5):
        s.line([(0, 58 + r * 9), (24, 58 + r * 9)], .4, (30, 22, 24))
    tg = (96, 70)
    for j, (x, h) in enumerate(((84, 40), (100, 46), (116, 38))):
        shade(s, x, 99, h, lean=-.1)
    burning(s, 100, 99, 46, u, seed=7, n=5)
    st = (14, 50)

    def arc(t):
        return (st[0] + (tg[0] - st[0]) * t, st[1] + (tg[1] - st[1]) * t - 46 * math.sin(math.pi * t))
    t = (u + .45) % 1
    if t < .7:
        k = t / .7; fade = min(1, t * 10)
        for q in range(14):
            tq = max(0, k - q * .02)
            s.circle(arc(tq), 1.5 - q * .08, ORANGE, .6 * fade * (1 - q / 14), add=True, blur=.4)
        p = arc(k)
        s.glow(p, 9, ORANGE, .9 * fade)
        rot = 720 * k
        pts = [(p[0] + math.cos(math.radians(rot + a)) * r_, p[1] + math.sin(math.radians(rot + a)) * r_)
               for a, r_ in ((0, 2.6), (70, 2), (140, 2.8), (220, 2.2), (290, 2.5))]
        s.poly(pts, (60, 20, 14), fade, outline=(255, 120, 40), ow=.4)
        s.circle(p, 1, GOLD, fade, add=True)
    else:
        kk = (t - .7) / .3
        s.glow(tg, 26 * (1 - kk) + 6, HOT, (1 - kk))
        s.ring(tg, 4 + 20 * kk, 1.4 * (1 - kk) + .2, GOLD, 1 - kk, add=True)
    s.embers(47, 20, u, (70, 40, 130, 100), rise=20)


def slow_fireball(s, u):
    """Slow Fireball: a big lazy fireball drifting down the street, heat hanging behind it; no rush, it'll get there."""
    s.vgrad([(0, (26, 16, 40)), (.62, (110, 50, 60)), (.63, (40, 22, 26)), (1, (18, 10, 12))])
    skyline(s, 48, 63, 12, 34, (30, 16, 30), win=.3)
    street(s, 63, (34, 20, 24))
    for i in range(4):   # road lines
        s.poly([(10 + i * 34, 82), (26 + i * 34, 82), (24 + i * 34, 84), (8 + i * 34, 84)], (200, 150, 100), .4)
    fb = (60 + 1.2 * osc(u, 1), 42 + 1.5 * osc(u, 1, 1))
    for i in range(8):   # long lazy trail
        b = (fb[0] - 8 - i * 7, fb[1] + i * .6 + .8 * osc(u, 1, i))
        s.flame(b, 30 - i * 2.6, 10 - i * .9, 180 + 3 * osc(u, 1, i), u, i, a=.85 - i * .07, glow=i % 3 == 0, sway=.08)
    haze(s, 20, 62, .5, u, freq=.15)
    s.glow((fb[0], 80), 50, (255, 140, 70), .5)
    s.fireball(fb, 14, u, spin=360 * u)
    for x, h in ((104, 40), (118, 46)):   # shadow zombies watching it come, too slow to dodge
        shade(s, x, 99, h, lean=-.15)
    s.text("...", (100, 50), 10, (255, 240, 220), .8, stroke=(40, 10, 10), sw=.6)
    s.embers(49, 18, u, (20, 20, 100, 70), rise=12, drift=6)


def scorching_ray(s, u):
    """Scorching Ray: a thin white-hot beam across the rooftop; anything already burning takes it twice as hard."""
    s.vgrad([(0, (40, 22, 60)), (.55, (190, 90, 80)), (.56, (40, 24, 30)), (1, (18, 10, 14))])
    skyline(s, 51, 56, 6, 20, (60, 30, 50), win=.1)
    for x in range(0, 140, 14):   # rooftop ledge
        s.poly([(x, 56), (x + 12, 56), (x + 12, 58), (x, 58)], (60, 40, 40))
    tg = (104, 60)
    shade(s, 106, 99, 62, lean=-.1)
    burning(s, 106, 99, 62, u, seed=5, n=7, size=1.1)
    y0 = 58; w = 1 + .25 * osc(u, 3)
    s.line([(-4, y0 + 2), tg], 7 * w, ORANGE, .4, add=True, blur=3)
    s.line([(-4, y0 + 2), tg], 2.6 * w, GOLD, .9, add=True, blur=.6)
    s.line([(-4, y0 + 2), tg], 1 * w, HOT, 1, add=True)
    sc = [(x, 92 + .5 * math.sin(x)) for x in np.linspace(0, tg[0] - 6, 30)]   # line scorched into the roof
    s.line(sc, 2, (20, 10, 10), .9)
    s.line(sc, .6, ORANGE, .5 + .2 * osc(u, 2), add=True)
    s.glow(tg, 16, HOT, 1.0)
    for i in range(14):   # sparks spraying off the contact
        rr = random.Random(70 + i); t = (u * 2 + rr.random()) % 1
        a = math.radians(rr.uniform(-170, -100) if i % 2 else rr.uniform(100, 170)); v = rr.uniform(10, 24)
        p = (tg[0] + math.cos(a) * v * t, tg[1] + math.sin(a) * v * t + 12 * t * t)
        s.line([p, (p[0] - math.cos(a) * 2, p[1] - math.sin(a) * 2)], .5, HOT, 1 - t, add=True)
    s.text("x2", (112, 24 + osc(u, 2)), 14, (255, 240, 210), .9, rot=-6, stroke=(130, 30, 10), sw=1)


def wildfire(s, u):
    """Wildfire: the fire on one jumps to every other one nearby; dry grass, dusk wind, flames leaping body to body."""
    s.vgrad([(0, (60, 30, 50)), (.55, (230, 120, 70)), (.66, (120, 50, 40)), (1, (40, 20, 16))])
    s.glow((66, 64), 70, (255, 160, 80), .5)
    rnd = random.Random(52)
    for i in range(80):   # dry grass
        x = rnd.uniform(0, WU); y = rnd.uniform(68, 100)
        s.line([(x, y), (x + rnd.uniform(-1, 1) + .6 * osc(u, 1, i), y - rnd.uniform(3, 6))], .3, (90, 60, 30), .8)
    src = (64, 99, 52)
    shade(s, src[0], src[1], src[2])
    burning(s, src[0], src[1], src[2], u, seed=8, n=8, size=1.2)
    others = ((20, 94, 30), (40, 99, 36), (96, 98, 38), (118, 94, 30))
    for j, (x, y, h) in enumerate(others):
        shade(s, x, y, h, lean=.15 * (1 if x < 64 else -1))
        burning(s, x, y, h, u, seed=20 + j, n=3, size=.8)
        t = (u + j / 4) % 1   # a flame leaping across to it
        p0 = (src[0], src[1] - src[2] * .7); p1 = (x, y - h * .7)
        p = (p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t - 20 * math.sin(math.pi * t))
        ang = math.degrees(math.atan2(-(p1[1] - p0[1]) + 60 * math.cos(math.pi * t), -(p1[0] - p0[0])))
        s.flame(p, 10, 3, ang, u, j, a=math.sin(math.pi * t), glow=True, sway=.1)
    s.embers(53, 30, u, (0, 40, WU, 100), rise=30, drift=12)


def shockwave_rising(s, u):
    """Shockwave Rising: the blast goes up instead of out; a ring of fire erupts from the street under all of them."""
    s.vgrad([(0, (16, 10, 30)), (.6, (70, 30, 50)), (.61, (36, 20, 26)), (1, (16, 10, 12))])
    skyline(s, 54, 61, 10, 30, (28, 14, 26), win=.2)
    c = (66, 84)
    s.glow(c, 70, (255, 140, 60), 1.0)
    for k in range(2):   # ground rings
        t = (u + k / 2) % 1
        s.ring(c, 10 + 70 * t, 2 * (1 - t) + .3, HOT, .9 * (1 - t), add=True, squash=.2)
    for i in range(20):   # the erupting ring of pillars
        a = i / 20 * TAU
        b = (c[0] + math.cos(a) * 46, c[1] + math.sin(a) * 9)
        front = math.sin(a) > 0
        s.flame(b, (40 if front else 32) + 8 * osc(u, 1, i * 1.1), 6, -90, u, i, a=.95 if front else .7, glow=i % 4 == 0, sway=.12)
    for j in range(4):   # shadow zombies thrown up by it, tumbling
        rr = random.Random(80 + j); t = (u + j / 4) % 1
        x = 30 + j * 24 + rr.uniform(-4, 4); y = 86 - 70 * math.sin(math.pi * t * .9)
        s.radial((x, y - 10), 14, (255, 120, 60), .2)
        shade(s, x, y, 22, a=math.sin(math.pi * t) ** .5, lean=.6 * math.sin(TAU * t))
    for i in range(16):   # rubble going up
        rr = random.Random(100 + i); t = (u * 1.0 + rr.random()) % 1
        p = (c[0] + rr.uniform(-44, 44), 90 - 80 * t); sz = rr.uniform(.6, 1.4)
        s.poly([(p[0] - sz, p[1]), (p[0], p[1] - sz), (p[0] + sz, p[1] + sz * .4)], (60, 36, 30), math.sin(math.pi * t))
    s.embers(55, 30, u, (10, 40, 120, 100), rise=50)


def pressure_wave(s, u):
    """Pressure Wave: a wall of superheated air rolling off a fireball; you see the air bend before it hits."""
    s.vgrad([(0, (40, 26, 50)), (.6, (150, 80, 70)), (.61, (50, 30, 30)), (1, (20, 12, 14))])
    skyline(s, 56, 61, 10, 30, (40, 22, 34), edge=(255, 170, 110), win=.25)
    street(s, 61, (40, 24, 26))
    o = (-6, 56)
    s.glow(o, 50, (255, 150, 70), 1.0)
    s.fireball(o, 14, u, spin=360 * u)
    for k in range(4):   # the pressure fronts
        t = (u + k / 4) % 1; r = 20 + 140 * t
        s.ring(o, r, 7 * (1 - t) + 1, (255, 200, 150), .25 * (1 - t), add=True, blur=2, squash=1.0, a0=-60, a1=60)
        s.ring(o, r, .6, (255, 245, 230), .7 * (1 - t), add=True, a0=-60, a1=60)
    haze(s, 0, 100, .6, u, freq=.12)
    for j, (x, h) in enumerate(((96, 52), (118, 44))):
        lean = .35 + .1 * osc(u, 4, j)
        shade(s, x, 99, h, lean=lean)
    for i in range(24):   # grit blown along the street
        rr = random.Random(120 + i); t = (u * 2 + rr.random()) % 1
        p = (20 + 120 * t, rr.uniform(64, 98))
        s.line([p, (p[0] - 6, p[1])], .4, (230, 200, 170), .6 * math.sin(math.pi * t), add=True)


def heat_haze(s, u):
    """Heat Haze: the air shimmers so hard the shadow zombie can't see straight; it staggers, swinging at mirages."""
    s.vgrad([(0, (200, 110, 60)), (.5, (250, 180, 110)), (.62, (230, 140, 80)), (.63, (110, 60, 40)), (1, (60, 30, 24))])
    s.glow((90, 16), 30, (255, 250, 220), 1.0)
    skyline(s, 57, 63, 8, 26, (150, 80, 60), win=0)
    street(s, 63, (100, 54, 36))
    for i in range(5):   # mirage puddles on the road
        s.ellipse((14 + i * 26, 70 + i % 2 * 4), 10, 1.2, (255, 220, 170), .35 + .15 * osc(u, 1, i), add=True, blur=.6)
    zx = 70 + 2 * osc(u, 1)
    for k, a_ in ((-8, .25), (8, .25)):   # its blurred double vision
        shade(s, zx + k, 99, 54, a=a_, lean=.1 * osc(u, 1, k))
    shade(s, zx, 99, 54, lean=.18 * osc(u, 1))
    burning(s, zx, 99, 54, u, seed=12, n=3, size=.7)
    for i in range(3):   # dizzy swirl
        a = TAU * (u + i / 3)
        s.circle((zx + 2 + math.cos(a) * 7, 42 + math.sin(a) * 2), .9, (255, 250, 230), .9, add=True)
    haze(s, 0, 100, .9, u, freq=.16, k=2)
    smoke(s, 58, 10, u, (0, 60, WU, 100), rise=50, col=(255, 220, 180), a=.08, size=(6, 12))


def flashpoint(s, u):
    """Flashpoint: the instant it catches; every new Burn goes off with a flash of its own."""
    s.vgrad([(0, (16, 10, 20)), (1, (8, 6, 10))])
    shade(s, 66, 110, 110, lean=0)
    pts = [(52, 52), (78, 46), (70, 66)]
    for i, p in enumerate(pts):
        t = (u + i / 3) % 1
        k = min(1, t * 8) * (1 - t)
        s.rays(p, 14, 1, 10 + 26 * k ** 2, (255, 240, 200), .7 * k ** 1.5, rot=30 * i, seed=60 + i, width=3, blur=.6)
        s.glow(p, 6 + 14 * k, HOT, k)
        s.circle(p, 1.4, (255, 255, 255), .5 + .5 * k, add=True)
        s.flame((p[0], p[1] + 2), 8 + 4 * k, 2.4, -90, u, i, a=.9, glow=False)
        s.ring(p, 2 + 18 * t, 1 * k + .2, GOLD, k, add=True)
    for j in range(3):   # the sparks arriving
        t = (u + j / 3 + .82) % 1
        if t < .18:
            p = pts[(j + 1) % 3]; kk = t / .18
            q = (p[0] - 50 * (1 - kk), p[1] - 30 * (1 - kk))
            s.line([q, (q[0] - 5, q[1] - 3)], .6, HOT, 1, add=True); s.circle(q, .8, HOT, 1, add=True)
    s.text("FLASH!", (104, 20), 12, (255, 244, 220), .9, rot=8, stroke=(120, 20, 10), sw=1)


def slow_roast(s, u):
    """Slow Roast: Kouji toasts a marshmallow while a shadow zombie sits in the low flames, glaring. No hurry."""
    s.vgrad([(0, (10, 12, 30)), (.65, (30, 22, 40)), (.66, (26, 18, 18)), (1, (14, 10, 10))])
    rnd = random.Random(61)
    for i in range(30):
        s.circle((rnd.uniform(0, WU), rnd.uniform(0, 50)), rnd.uniform(.15, .35), (255, 250, 240), .4 + .3 * osc(u, 1, i), add=True)
    fc = (82, 92)
    s.glow(fc, 50, (255, 130, 50), .8 + .1 * osc(u, 1))
    zx = 92
    shade(s, zx, 96, 40, lean=-.05)   # sitting in it, arms folded, not impressed
    s.line([(zx - 6, 74), (zx + 6, 75)], 2, (14, 8, 18))
    for i in range(9):   # low steady fire
        s.flame((fc[0] - 18 + i * 4.6, fc[1] + 4), 9 + 3 * osc(u, 1, i * 1.5), 3, -90, u, i, a=.9, glow=i % 3 == 0, sway=.12)
    for i in range(5):
        s.line([(fc[0] - 18 + i * 9, 98), (fc[0] - 10 + i * 9, 95)], 2, (60, 34, 22))
    for k in range(3):   # sweat drop / steam puffs off it
        t = (u + k / 3) % 1
        s.circle((zx + 8 + 3 * k, 60 - 14 * t), 1.5 + 2 * t, (220, 220, 230), .3 * math.sin(math.pi * t), blur=1)
    kp = (34, 80 + .5 * osc(u, 1))
    s.glow(kp, 18, (255, 200, 150), .3)
    s.sprite(kouji("side").transpose(Image.FLIP_LEFT_RIGHT), kp, 38, rim=(255, 190, 120), rim_a=.8)
    beak = (kp[0] + 11, kp[1] - 5)
    tip = (fc[0] - 14, fc[1] - 16 + .8 * osc(u, 1))
    s.line([beak, tip], .8, (110, 70, 40))
    s.circle((tip[0] + 1.5, tip[1]), 2, (250, 232, 200))
    s.circle((tip[0] + 2.4, tip[1] + .8), 1.2, (200, 140, 70), .6 + .2 * osc(u, 1))
    s.text("no rush.", (40, 40), 8, (255, 240, 220), .85, rot=-4, stroke=(30, 10, 10), sw=.6)
    s.embers(62, 16, u, (60, 50, 110, 92), rise=30, size=(.25, .55))


def lingering_flame(s, u):
    """Lingering Flame: rain coming down on the rooftop and the fire on it just won't go out."""
    s.vgrad([(0, (14, 18, 30)), (.6, (30, 36, 52)), (.61, (20, 22, 30)), (1, (10, 12, 16))])
    skyline(s, 63, 61, 10, 30, (20, 24, 36), win=.3)
    rain(s, 64, 120, u, (-6, -6, WU + 6, 100), a=.35)
    street(s, 88, (24, 26, 34), edge=(120, 140, 170))
    zx = 70
    s.glow((zx, 60), 46, (255, 130, 60), .9 + .1 * osc(u, 1))
    shade(s, zx, 99, 64)
    burning(s, zx, 99, 64, u, seed=14, n=9, size=1.2)
    for i in range(10):   # rain hissing into steam on the flames
        rr = random.Random(140 + i); t = (u * 2 + rr.random()) % 1
        p = (zx + rr.uniform(-14, 14), 40 + rr.uniform(0, 40) - 10 * t)
        s.circle(p, 1 + 3 * t, (200, 210, 230), .3 * math.sin(math.pi * t), blur=1)
    for i in range(6):   # ripples in the puddles
        t = (u * 2 + i / 6) % 1
        s.ring((10 + i * 22, 94 + (i % 2) * 3), 1 + 5 * t, .3, (170, 190, 220), .6 * (1 - t), add=True, squash=.3)
    s.ellipse((zx, 96), 20, 2.2, (255, 140, 60), .4 + .1 * osc(u, 1), add=True, blur=1)   # its reflection


def white_heat(s, u):
    """White Heat: past red, past gold; the fireball in his palm burns white, and the basics cost him nothing now."""
    s.vgrad([(0, (16, 20, 34)), (.7, (30, 34, 52)), (1, (12, 12, 18))])
    s.poly([(0, 84), (WU, 84), (WU, 100), (0, 100)], (26, 28, 36))
    img = rh("shoot"); c, h = (64, 48), 82
    p = at(img, c, h, PALM_SH, PALM_SH)
    fb = (p[0] + 12, p[1] - 1 + .6 * osc(u, 1))
    s.glow(fb, 80, (200, 230, 255), .7)
    s.rays(fb, 24, 6, 90, (230, 245, 255), .3, rot=10 * osc(u), seed=9)
    s.sprite(img, c, h, anchor=PALM_SH, rim=(220, 240, 255), rim_a=1)
    s.fireball(fb, 9, u, pal=((120, 170, 255), (200, 230, 255), (240, 250, 255), (255, 255, 255)), spin=360 * u)
    s.radial(fb, 8, (255, 255, 255), .8)
    for k in range(3):
        t = (u + k / 3) % 1
        s.ring(fb, 10 + 26 * t, 1.2 * (1 - t) + .2, (220, 240, 255), .8 * (1 - t), add=True)
    for i in range(3):   # the three it frees up: fireball, orbs, shockwave, orbiting as tiny marks
        a = TAU * (u + i / 3)
        q = (fb[0] + math.cos(a) * 20, fb[1] + math.sin(a) * 8)
        s.circle(q, 1.6, (240, 250, 255), .9, add=True, blur=.3)
    s.embers(65, 24, u, (60, 10, 130, 90), col=(200, 230, 255), rise=30)


BATCH2 = ["ignite", "kindle", "smolder", "fan_the_flames", "backdraft", "flashover", "ember_storm", "conflagration", "meltdown",
          "cinder_toss", "slow_fireball", "scorching_ray", "wildfire", "shockwave_rising", "pressure_wave", "heat_haze", "flashpoint",
          "slow_roast", "lingering_flame", "white_heat"]


# ==================================================================== batch 3 (defence / counter / powers)
SHADOW = (160, 80, 230)


def ease(t):
    return 1 - (1 - t) ** 3


def lerp3(a, b, c, t):
    t = max(0, min(1, t))
    if t < .5:
        return tuple(int(a[i] + (b[i] - a[i]) * t * 2) for i in range(3))
    return tuple(int(b[i] + (c[i] - b[i]) * (t - .5) * 2) for i in range(3))


def shadow_bolt(s, p, d, k, L=14, a=1.0, col=SHADOW):
    """A purple shadow bolt at p flying along unit d; k = life 0..1 (fades in and out)."""
    fa = math.sin(math.pi * max(0, min(1, k))) * a
    if fa <= 0:
        return
    for q in range(8):
        t = q / 8
        s.circle((p[0] - d[0] * L * t, p[1] - d[1] * L * t), 2.2 * (1 - t) + .3, col, fa * (1 - t), add=True, blur=.5)
    s.circle(p, 1.2, (240, 220, 255), fa, add=True)
    s.glow(p, 7, col, .6 * fa)


def splash(s, c, k, col=SHADOW, n=8, r=10, seed=0, ang=180, spread=140):
    """Something breaking up against a wall at c: droplets fanning out towards ang (deg)."""
    if k <= 0 or k >= 1:
        return
    rnd = random.Random(seed)
    s.glow(c, r * (1 + k), col, .9 * (1 - k))
    for i in range(n):
        a = math.radians(ang + rnd.uniform(-spread / 2, spread / 2)); d = r * (.3 + 1.2 * ease(k)) * rnd.uniform(.6, 1.2)
        p = (c[0] + math.cos(a) * d, c[1] + math.sin(a) * d + 6 * k * k)
        s.line([p, (p[0] - math.cos(a) * 2.5, p[1] - math.sin(a) * 2.5)], .6, col, 1 - k, add=True)


def fire_wall(s, x0, x1, y, h, u, n=None, seed=0, a=1.0, pal=FIRE, w=None):
    """A row of flame tongues from x0 to x1 standing on y."""
    n = n or max(3, int((x1 - x0) / 4))
    rnd = random.Random(seed)
    for i in range(n):
        x = x0 + (x1 - x0) * (i + .5) / n + rnd.uniform(-1, 1)
        hh = h * (.75 + .35 * rnd.random()) * (1 + .12 * osc(u, 1, i * 1.7 + seed))
        s.flame((x, y), hh, w or (x1 - x0) / n * .8, -90 + rnd.uniform(-6, 6), u, i + seed, pal=pal, a=a, glow=i % 3 == 0, sway=.16)


def clock(s, c, r, hand, col=(230, 220, 200), a=1.0):
    s.circle(c, r, (20, 16, 20), a, outline=col, ow=.5)
    for i in range(12):
        an = TAU * i / 12
        s.line([(c[0] + math.cos(an) * r * .8, c[1] + math.sin(an) * r * .8), (c[0] + math.cos(an) * r * .92, c[1] + math.sin(an) * r * .92)], .35, col, a)
    for L, an, w in ((r * .5, 5 / 12, .7), (r * .78, hand, .4)):
        aa = TAU * an - math.pi / 2
        s.line([c, (c[0] + math.cos(aa) * L, c[1] + math.sin(aa) * L)], w, col, a)


def flame_screen(s, u):
    """Flame Screen: a thin curtain of flame drops in front of the one he's covering; shadow bolts splash out against it."""
    s.vgrad([(0, (12, 10, 24)), (.7, (32, 20, 36)), (.71, (22, 14, 20)), (1, (12, 8, 10))])
    skyline(s, 70, 71, 12, 36, (22, 14, 26), win=.25)
    street(s, 86, edge=(255, 140, 80))
    shade(s, 112, 96, 50, lean=-.12)
    shade(s, 124, 97, 40, lean=-.08, eyes=(180, 110, 240))
    wx = 64
    s.glow((wx, 58), 40, (255, 130, 60), .7 + .1 * osc(u, 1))
    for i in range(14):   # the screen: a sheet of thin tall tongues, see-through
        s.flame((wx + (i - 7) * .9 + 1.2 * osc(u, 1, i), 90), 58 + 6 * osc(u, 1, i * 1.3), 2.2, -90 + (i - 7) * .6, u, i, a=.45, glow=False, sway=.08)
    s.line([(wx, 30), (wx, 90)], 1.6, (255, 230, 180), .25 + .08 * osc(u, 2), add=True, blur=1.5)
    for j in range(3):   # bolts flying in and bursting on it
        t = (u + j / 3) % 1; yy = 46 + j * 12
        if t < .6:
            k = t / .6
            shadow_bolt(s, (108 - 40 * k, yy - 6 * (1 - k)), (-1, .15), k ** .5)
        else:
            splash(s, (wx + 2, yy), (t - .6) / .4, seed=j, ang=0)
    s.sprite(kouji("front"), (34, 78 + .5 * osc(u, 1)), 22, rim=(255, 190, 120), rim_a=.7)   # who it's covering
    s.embers(71, 18, u, (50, 30, 80, 90), rise=34, size=(.25, .55))


def wall_of_flame(s, u):
    """Wall of Flame: a whole street of fire goes up in one line; the shadow horde stops dead behind it."""
    s.vgrad([(0, (20, 8, 16)), (.5, (70, 24, 30)), (.74, (160, 60, 40)), (.75, (30, 14, 14)), (1, (12, 6, 8))])
    skyline(s, 72, 74, 16, 44, (30, 12, 20), win=.2)
    for i in range(9):   # the horde, held back
        x = 6 + i * 15 + random.Random(i).uniform(-3, 3)
        shade(s, x, 76, 22 + 6 * random.Random(i + 9).random(), a=.85, lean=.1)
    street(s, 76, (24, 12, 12))
    s.glow((66, 80), 80, (255, 120, 40), .9 + .1 * osc(u, 1))
    fire_wall(s, -6, WU + 6, 84, 34, u, n=26, seed=3)
    fire_wall(s, -6, WU + 6, 92, 20, u, n=18, seed=11, a=.9)
    s.poly([(0, 92), (WU, 92), (WU, 100), (0, 100)], (14, 6, 6))
    s.ellipse((66, 92), 70, 3, (255, 170, 80), .6 + .1 * osc(u, 1), add=True, blur=1)
    smoke(s, 73, 14, u, (0, 20, 132, 50), rise=30, a=.35)
    s.embers(74, 40, u, (0, 30, 132, 90), rise=40)


def cinder_wall(s, u):
    """Cinder Wall: a low wall of packed, glowing cinders; the shadow that swung at it pulls back a hand on fire."""
    s.vgrad([(0, (16, 12, 20)), (.68, (36, 26, 32)), (.69, (24, 16, 16)), (1, (12, 8, 8))])
    street(s, 80, (22, 14, 14))
    s.glow((60, 72), 50, (255, 110, 40), .6 + .1 * osc(u, 1))
    rnd = random.Random(75)
    for row in range(4):   # cinder bricks, each glowing in its own rhythm
        for col in range(10):
            x = 22 + col * 8 + (4 if row % 2 else 0); y = 92 - row * 6
            if x > 96:
                continue
            g = .55 + .45 * osc(u, 1, rnd.random() * 6)
            s.poly([(x, y), (x + 7.4, y), (x + 7.4, y - 5.4), (x, y - 5.4)], (40, 22, 20), 1, outline=(255, 120, 50), ow=.25)
            s.poly([(x + 1, y - 1), (x + 6.4, y - 1), (x + 6.4, y - 4.4), (x + 1, y - 4.4)], (255, 90 + int(60 * g), 30), .25 + .35 * g, add=True, blur=.6)
    fire_wall(s, 22, 100, 68, 8, u, n=12, seed=5, a=.8)
    zx = 116
    shade(s, zx, 99, 48, lean=.12)
    hand = (zx - 10, 60 + 1.5 * osc(u, 1))   # the hand it touched it with
    s.line([(zx - 2, 64), hand], 2.2, (14, 8, 18))
    burning(s, hand[0] + 2, hand[1] + 6, 20, u, seed=7, n=3, size=.9)
    smoke(s, 76, 10, u, (hand[0] - 4, hand[1] - 6, hand[0] + 4, hand[1]), rise=24, a=.4, size=(1.5, 4))
    s.text("HOT!!", (108, 26), 11, (255, 244, 220), .85, rot=10, stroke=(120, 20, 10), sw=.8)
    s.embers(77, 22, u, (24, 50, 100, 88), rise=28, size=(.25, .55))


def sear_the_air(s, u):
    """Sear the Air: the air in front of him gets so hot the bullets slow, glow, and drip out of the sky."""
    s.vgrad([(0, (40, 18, 18)), (.6, (120, 50, 36)), (.61, (50, 24, 22)), (1, (20, 10, 10))])
    skyline(s, 78, 61, 14, 30, (44, 18, 20), win=.15)
    street(s, 88, (30, 14, 12), edge=(255, 160, 80))
    s.glow((66, 50), 70, (255, 150, 70), .7)
    for i in range(6):   # bullets, each going hotter as it crosses the band
        t = (u + i / 6) % 1; y = 30 + i * 9
        x = 124 - 90 * t
        heat = ramp_(x, 100, 50)
        col = lerp3((90, 90, 100), (255, 140, 50), (255, 240, 200), heat)
        a = math.sin(math.pi * t)
        s.glow((x, y), 3 + 8 * heat, ORANGE, .8 * heat * a)
        s.ellipse((x, y + 6 * heat * heat), 3.4 * (1 - .4 * heat), 1.8 * (1 + .6 * heat), col, a, blur=.2 * heat)
        if heat > .5:
            for d_ in range(2):
                tt = (u * 2 + i / 6 + d_ / 2) % 1
                s.circle((x + 2 + d_, y + 6 + 14 * tt), .5 * (1 - tt) + .2, ORANGE, (heat - .5) * 2 * (1 - tt) * a, add=True)
        s.line([(x + 3, y), (x + 9, y)], .4, (255, 240, 220), .4 * (1 - heat) * a, add=True)
    for i in range(6):   # the searing band: heat ribbons wavering in the air
        x = 52 + i * 6
        pts = [(x + 1.6 * math.sin(TAU * u + y * .15 + i), y) for y in range(14, 90, 3)]
        s.line(pts, 2.4, (255, 120, 50), .18, add=True, blur=1.6)
        s.line(pts, .4, (255, 220, 170), .3, add=True, blur=.3)
    s.text("FSSSHH", (92, 16), 10, (255, 240, 220), .7, rot=-6, stroke=(120, 30, 10), sw=.6)
    s.embers(79, 20, u, (20, 20, 100, 90), rise=30, size=(.25, .55))


def mirror_flame(s, u):
    """Mirror Flame: a flame shield as smooth as glass; the shadow's own bolt comes straight back off it."""
    s.vgrad([(0, (10, 10, 26)), (.66, (26, 22, 44)), (.67, (14, 12, 22)), (1, (8, 8, 14))])
    c = (52, 56)
    s.glow(c, 46, (255, 140, 70), .8)
    s.ellipse(c, 14, 30, (255, 120, 50), .35, add=True, blur=2)
    s.ellipse(c, 11, 27, (255, 220, 170), .35, add=True, blur=.6)
    for i in range(16):   # the rim, burning
        a = TAU * i / 16
        b = (c[0] + math.cos(a) * 12, c[1] + math.sin(a) * 28)
        s.flame(b, 7 + 2 * osc(u, 1, i), 1.8, math.degrees(math.atan2(math.sin(a) * 28, math.cos(a) * 12)), u, i, a=.85, glow=False)
    sh = .5 + .5 * osc(u, 1)   # a glint sliding across the glass
    s.line([(c[0] - 6 + 8 * sh, c[1] - 20), (c[0] - 2 + 8 * sh, c[1] + 16)], 1.2, (255, 255, 255), .35, add=True, blur=.8)
    shade(s, 112, 98, 46, lean=-.1)
    if u < .5:   # one bolt: in, bounce, back
        k = u / .5; shadow_bolt(s, (104 - 40 * k, 56), (-1, 0), min(1, k * 3) * .5)
    else:
        k = (u - .5) / .5
        shadow_bolt(s, (66 + 40 * k, 56 - 4 * k), (1, -.1), .5 + .5 * min(1, (1 - k) * 3), col=(255, 160, 220))
        if k < .3:
            splash(s, (64, 56), k / .3, col=(255, 200, 230), seed=3, ang=0)
    s.ellipse((c[0], 92), 16, 2, (255, 150, 70), .4, add=True, blur=1)   # reflection in the wet ground
    s.embers(80, 16, u, (30, 20, 80, 90), rise=30, size=(.25, .55))


def five_hours(s, u):
    """Five Hours: the meditation lesson; eyes shut, perfectly still while the clock grinds round. FIVE. HOURS."""
    s.vgrad([(0, (10, 10, 22)), (1, (26, 16, 26))])
    clock(s, (106, 22), 12, u)
    s.text("5:00:00", (106, 40), 7, (255, 230, 200), .8, font="consola.ttf")
    c = (52, 60)
    for i in range(3):   # a calm dome of fire building round him (Block + Intercept)
        t = (u + i / 3) % 1
        s.ring((c[0], 96), 30 + 6 * t, .6, (255, 190, 110), .5 * math.sin(math.pi * t), add=True, squash=.22)
    s.ring(c, 38, 1.6, (255, 150, 70), .45 + .1 * osc(u, 1), add=True, a0=180, a1=360, squash=1.05, blur=.8)
    s.glow(c, 50, (255, 140, 70), .35)
    body = rh("idle", hide=STILL | {"legs", "EYE"}, swap=CLOSED_EYES)
    s.sprite(body, (52, 118 + .2 * osc(u, 1)), 116, anchor=(.5, 1), rim=(255, 190, 120), rim_a=.6)
    kp = (100, 82)   # Kouji has already fallen asleep
    s.sprite(kouji("front"), kp, 20, rim=(255, 200, 150), rim_a=.5)
    for j in range(3):
        t = (u + j / 3) % 1
        s.text("z", (kp[0] + 6 + 8 * t, kp[1] - 10 - 14 * t), 4 + 4 * t, (230, 230, 255), .8 * math.sin(math.pi * t))
    for j in range(2):   # sweat
        t = (u + j / 2) % 1
        s.ellipse((40 + j * 22, 30 + 10 * t), .8, 1.3, (180, 210, 255), .8 * math.sin(math.pi * t))


def cover_fire(s, u):
    """Cover Fire: he takes the sky over his friends and spreads a canopy of flame over all of them."""
    s.vgrad([(0, (14, 10, 30)), (.5, (54, 26, 52)), (.75, (110, 50, 50)), (.76, (24, 14, 18)), (1, (10, 8, 10))])
    skyline(s, 82, 76, 10, 30, (26, 14, 24), win=.25)
    street(s, 92, (18, 12, 14))
    img = rh("fly"); c, h = (66, 22 + .6 * osc(u, 1)), 36
    s.glow((66, 46), 70, (255, 140, 60), .55)
    for i in range(22):   # the canopy: an arc of flame below him
        a = math.pi * (i + .5) / 22
        b = (66 - math.cos(a) * 58, 56 - math.sin(a) * 12)
        s.flame(b, 8 + 2 * osc(u, 1, i * 1.3), 2.4, -90, u, i, a=.85, glow=i % 4 == 0, sway=.2)
    s.ring((66, 58), 58, 1, (255, 220, 160), .5 + .15 * osc(u, 2), add=True, a0=180, a1=360, squash=.22, blur=.5)
    s.sprite(img, c, h, rim=(255, 190, 120), rim_a=.9)
    for i, x in enumerate((24, 50, 82, 108)):   # people sheltering under it
        hh = 18 + (i % 2) * 4
        s.poly([(x - 3, 92), (x - 2.6, 92 - hh * .7), (x + 2.6, 92 - hh * .7), (x + 3, 92)], (30, 22, 28), outline=(255, 160, 90), ow=.25)
        s.circle((x, 92 - hh * .82), 2.4, (30, 22, 28), outline=(255, 160, 90), ow=.25)
    for j in range(6):   # shadow bolts raining in, bursting on the canopy
        t = (u + j / 6) % 1; x = 14 + j * 21
        if t < .7:
            k = t / .7; shadow_bolt(s, (x + 8 * (1 - k), -4 + 50 * k), (-.18, 1), k ** .5, L=10)
        else:
            splash(s, (x, 47), (t - .7) / .3, seed=j, ang=-90, n=6, r=7)
    s.embers(83, 24, u, (6, 30, 126, 60), rise=24, size=(.25, .55))


def ring_of_fire(s, u):
    """Ring of Fire: a ring burns itself into the ground round Kouji's pupil and keeps relighting; nothing gets in."""
    s.vgrad([(0, (8, 8, 18)), (.55, (24, 16, 30)), (.56, (20, 12, 14)), (1, (10, 6, 8))])
    c = (66, 76)
    s.glow(c, 70, (255, 120, 40), .7 + .1 * osc(u, 1))
    s.ellipse(c, 52, 13, (255, 110, 40), .4, add=True, blur=2)
    n = 30
    for half in (0, 1):   # back half, then the front half so the ring wraps round
        for i in range(n):
            a = TAU * (i + .5) / n
            if (math.sin(a) < 0) != (half == 0):
                continue
            b = (c[0] + math.cos(a) * 50, c[1] + math.sin(a) * 12)
            hh = (14 + 4 * osc(u, 1, i * .9)) * (.8 + .25 * (math.sin(a) + 1))
            s.flame(b, hh, 3.2, -90, u, i, a=.9, glow=i % 5 == 0, sway=.18)
        if half == 0:
            shade(s, 10, 62, 24, a=.7, lean=.15); shade(s, 122, 63, 26, a=.7, lean=-.15)
            s.radial((66, 64), 12, (255, 220, 160), .4)
            s.sprite(kouji("back"), (66, 66 + .4 * osc(u, 1)), 18, rim=(255, 200, 150), rim_a=.7)
    a = TAU * u   # the relight pulse travelling round
    s.glow((c[0] + math.cos(a) * 50, c[1] + math.sin(a) * 12), 12, HOT, .7)
    s.embers(85, 30, u, (14, 40, 118, 90), rise=32, size=(.25, .55))


def cinder_aura(s, u):
    """Cinder Aura: cinders circle him like a swarm; every one that catches a hit flares and turns into a new card."""
    s.vgrad([(0, (16, 10, 20)), (1, (30, 16, 22))])
    c = (66, 54)
    s.glow(c, 46, (255, 120, 40), .6)
    body = rh("idle")
    orbit = []
    for i in range(40):   # the orbit, tilted, back and front
        r = random.Random(860 + i)
        ph = r.random(); rr = 30 + 14 * r.random(); tilt = r.uniform(.25, .45)
        a = TAU * (u + ph)
        orbit.append(((c[0] + math.cos(a) * rr, c[1] + 10 + math.sin(a) * rr * tilt), math.sin(a) > 0, r.uniform(.5, 1.1)))

    def dots(front):
        for p, f, sz in orbit:
            if f == front:
                sz *= 1.2 if f else .8
                s.circle(p, sz * 2.4, ORANGE, .3, add=True, blur=sz)
                s.circle(p, sz, HOT if f else GOLD, .9 if f else .5, add=True)
    dots(False)
    s.sprite(body, (66, 102), 90, anchor=(.5, 1), rim=(255, 180, 110), rim_a=.7)
    dots(True)
    for j in range(3):   # hits: a bolt meets a cinder, it flares, a card of light floats up
        t = (u + j / 3) % 1; ang = -.6 + j * .6
        p = (c[0] + 40 * math.cos(ang), c[1] + 10 + 14 * math.sin(ang))
        if t < .3:
            k = t / .3; shadow_bolt(s, (p[0] + 30 * (1 - k), p[1] - 10 * (1 - k)), (-.95, .3), k ** .5, L=9)
        else:
            k = (t - .3) / .7
            s.glow(p, 6 + 10 * (1 - k), HOT, (1 - k))
            q = (p[0], p[1] - 24 * ease(k))
            s.poly([(q[0] - 3.2, q[1] - 4.6), (q[0] + 3.2, q[1] - 4.6), (q[0] + 3.2, q[1] + 4.6), (q[0] - 3.2, q[1] + 4.6)],
                   (255, 230, 180), .7 * math.sin(math.pi * k), add=True, blur=.4)
    s.embers(87, 14, u, (30, 20, 100, 90), rise=26, size=(.25, .55))


def pyre_guard(s, u):
    """Pyre Guard: a pyre of logs keeps burning; its fire stands up like a guard and the hits only feed it."""
    s.vgrad([(0, (10, 10, 22)), (.7, (30, 20, 32)), (.71, (20, 12, 12)), (1, (10, 6, 6))])
    pc = (66, 90)
    s.glow((66, 60), 70, (255, 130, 50), .8 + .1 * osc(u, 1))
    sh = [(50, 26), (82, 26), (80, 50), (66, 66), (52, 50)]
    s.poly(sh, (255, 200, 120), .2 + .06 * osc(u, 2), add=True, blur=1.4)
    s.flame((66, 76), 50 + 3 * osc(u, 1), 13, -90, u, 3, sway=.1)   # the guard: one tall flame filling a shield
    fire_wall(s, 44, 88, 80, 18, u, n=9, seed=21)
    for i in range(5):   # stacked logs
        y = pc[1] - i * 3.2; w = 30 - i * 4.5
        s.line([(pc[0] - w, y + (1 if i % 2 else -1)), (pc[0] + w, y - (1 if i % 2 else -1))], 3, (58, 34, 22))
        s.line([(pc[0] - w + 2, y - 1), (pc[0] + w - 2, y - 2)], .5, (255, 140, 60), .5, add=True)
    s.line(sh + [sh[0]], .6, (255, 230, 180), .7 + .2 * osc(u, 2), add=True)
    for j in range(3):   # bolts hitting the shield and being swallowed
        t = (u + j / 3) % 1; y = 32 + j * 9; side = 1 if j % 2 == 0 else -1
        if t < .5:
            k = t / .5; shadow_bolt(s, (66 + side * (60 - 44 * k), y), (-side, 0), k ** .5, L=10)
        else:
            k = (t - .5) / .5
            s.glow((66 + side * 15, y), 4 + 8 * (1 - k), GOLD, 1 - k)
            s.ring((66 + side * 15, y), 2 + 8 * k, .5, GOLD, 1 - k, add=True)
    s.embers(89, 30, u, (40, 10, 92, 80), rise=36)


def scald(s, u):
    """Scald: every shadow that winds up to swing gets a geyser of boiling steam right in the face."""
    s.vgrad([(0, (14, 14, 26)), (.7, (32, 30, 44)), (.71, (20, 18, 24)), (1, (10, 10, 12))])
    street(s, 88, (22, 22, 28), edge=(140, 160, 190))
    for i, (x, h) in enumerate(((26, 46), (70, 54), (110, 44))):
        shade(s, x, 96, h, lean=-.15 + .06 * osc(u, 1, i * 2))
        s.ellipse((x, 93), 12, 2, (255, 120, 60), .5, add=True, blur=.8)   # boiling puddle under it
        for b_ in range(4):
            t = (u * 2 + b_ / 4 + i * .3) % 1
            s.circle((x - 8 + b_ * 5, 93 - 1.5 * t), .6 + .8 * t, (255, 200, 170), .7 * (1 - t), add=True)
        for k in range(8):   # geyser of steam blasting up its front
            t = (u + k / 8 + i * .37) % 1
            p = (x - h * .12 + 3 * math.sin(TAU * t + k), 93 - h * 1.05 * t)
            s.circle(p, 2 + 6 * t, (220, 225, 240), .45 * math.sin(math.pi * t), blur=1.5)
        s.glow((x, 93 - h * .5), h * .6, (255, 120, 60), .25)
        burning(s, x, 96, h, u, seed=30 + i, n=2, size=.7, a=.8)
    s.text("HSSSS!", (70, 16), 13, (240, 245, 255), .85, rot=-5, stroke=(40, 60, 90), sw=.8)


def sit_still(s, u):
    """Sit Still: the meditation lesson goes badly; he's trying so hard to sit still his hair's on fire. Kouji is not impressed."""
    s.vgrad([(0, (16, 14, 30)), (1, (34, 22, 36))])
    s.text("SIT. STILL.", (104, 86), 13, (255, 240, 220), .9, rot=-4, stroke=(120, 20, 10), sw=1)
    s.glow((52, 60), 40, (255, 140, 70), .35)
    img = rh("idle", hide=STILL | {"legs", "EYE"}, swap=CLOSED_EYES)
    bc, bh = (52 + .4 * osc(u, 6), 118), 116   # the fidget
    head = at(img, bc, bh, (.5, 1), (.64, .05))
    s.sprite(img, bc, bh, anchor=(.5, 1), rim=(255, 190, 120), rim_a=.6)
    for i in range(5):   # the fire on his head he can't keep down
        s.flame((head[0] - 8 + i * 4, head[1] + 4), 9 + 4 * osc(u, 2, i * 1.7), 2.4, -90 + 8 * osc(u, 1, i), u, i, a=.9, glow=i == 2, sway=.3)
    for j in range(3):   # irritation marks
        t = (u + j / 3) % 1; p = (head[0] + 18 + j * 4, head[1] + 10 - j * 5)
        s.line([(p[0] - 1.5, p[1]), (p[0] + 1.5, p[1])], .5, (255, 120, 90), .9 * math.sin(math.pi * t), add=True)
        s.line([(p[0], p[1] - 1.5), (p[0], p[1] + 1.5)], .5, (255, 120, 90), .9 * math.sin(math.pi * t), add=True)
    kp = (104, 58 + 1.2 * osc(u, 1))   # Kouji, staring
    s.glow(kp, 14, (255, 220, 170), .35)
    s.sprite(kouji("side"), kp, 24, rim=(255, 210, 160), rim_a=.7)
    s.text("...", (106, 42), 8, (255, 240, 220), .8)
    for j in range(2):
        t = (u + j / 2) % 1
        s.ellipse((head[0] - 30 + j * 7, head[1] + 22 + 10 * t), .8, 1.3, (180, 210, 255), .8 * math.sin(math.pi * t))


def retaliate(s, u):
    """Retaliate: every hit he took for someone comes back at once; a fist of fire into the shadow that started it."""
    s.vgrad([(0, (20, 10, 18)), (.68, (60, 24, 30)), (.69, (26, 14, 14)), (1, (12, 6, 8))])
    s.glow((84, 50), 60, (255, 140, 60), .8)
    img = rh("charge"); c, h = (78, 52 + .5 * osc(u, 1)), 60
    fist = at(img, c, h, FIST_CH, FIST_CH)
    s.speedlines((fist[0] + 6, fist[1]), 40, 30, (255, 230, 200), .3, seed=91, length=70)
    shade(s, fist[0] + 28, 100, 56, lean=-.3)
    for i in range(6):   # the stored-up hits, streaming into the fist as gold
        t = (u + i / 6) % 1
        p = (fist[0] - 50 * (1 - t), fist[1] - 26 * math.sin(TAU * i / 6) * (1 - t))
        s.circle(p, 1.2, GOLD, math.sin(math.pi * t), add=True, blur=.3)
    s.sprite(img, c, h, anchor=FIST_CH, rim=(255, 180, 110), rim_a=1)
    s.fireball((fist[0] + 2, fist[1]), 6 + .6 * osc(u, 2), u, spin=360 * u)
    for i in range(3):
        t = (u + i / 3) % 1
        s.ring((fist[0] + 6, fist[1]), 6 + 20 * t, 1 * (1 - t) + .2, HOT, .8 * (1 - t), add=True, squash=1.4)
    s.text("BACK AT YOU!", (38, 14), 12, (255, 244, 220), .9, rot=-6, stroke=(120, 20, 10), sw=.9)


def searing_counter(s, u):
    """Searing Counter: a gem monster's punch stops dead on a flame guard; the guard snaps back as a searing lance."""
    s.vgrad([(0, (18, 14, 24)), (.7, (40, 30, 40)), (.71, (24, 18, 20)), (1, (12, 10, 10))])
    street(s, 92, (24, 18, 20))
    g = gem_monster(s, 100, 98, 76, u)
    fist = (66, 58 + .6 * osc(u, 1))
    s.line([(86, 50), fist], 9, (74, 70, 82))
    s.circle(fist, 7, (74, 70, 82), outline=(14, 12, 16), ow=.5)
    gc = (54, 58)
    s.glow(gc, 30, (255, 140, 60), .9)
    s.ring(gc, 13, 2.2, (255, 200, 120), .9, add=True, a0=-80, a1=80, blur=.6)
    for i in range(9):
        a = -70 + i * 17.5
        s.flame((gc[0] + math.cos(math.radians(a)) * 12, gc[1] + math.sin(math.radians(a)) * 12), 7 + 2 * osc(u, 1, i), 2, a, u, i, a=.85, glow=False)
    k = (u * 2) % 1   # the lance, firing past the fist into the gem, twice a loop
    e = math.sin(math.pi * k)
    p0 = (gc[0] + 10, gc[1] - 10); p1 = g
    q = (p0[0] + (p1[0] - p0[0]) * ease(k), p0[1] + (p1[1] - p0[1]) * ease(k))
    s.line([p0, q], 1.6 * e + .2, HOT, e, add=True, blur=.4)
    s.glow(q, 6, GOLD, e)
    s.glow(g, 8 + 8 * e, (255, 220, 160), .6 * e)
    s.embers(93, 20, u, (30, 20, 90, 90), rise=28, size=(.25, .55))


def returned_to_sender(s, u):
    """Returned to Sender: every bullet he burned out of the air turns round and goes home. Stamped and everything."""
    s.vgrad([(0, (22, 14, 22)), (.7, (54, 30, 36)), (.71, (28, 18, 18)), (1, (14, 8, 8))])
    skyline(s, 95, 71, 12, 34, (28, 16, 24), win=.2)
    street(s, 90, edge=(255, 150, 80))
    gx = 112   # the gunman, about to regret it
    s.poly([(gx - 6, 96), (gx - 4, 70), (gx + 2, 62), (gx + 8, 66), (gx + 6, 82), (gx + 8, 96)], (16, 10, 14), outline=(60, 30, 40), ow=.3)
    s.circle((gx + 4, 58), 4, (16, 10, 14), outline=(60, 30, 40), ow=.3)
    s.line([(gx - 2, 68), (gx - 12, 64)], 1.8, (16, 10, 14))
    for e in (-1, 1):
        s.circle((gx + 4 + e * 1.4, 58), .7, (255, 255, 255), .9)

    def pos(t, y0):
        return (14 + 90 * t, y0 + (64 - y0) * t - 10 * math.sin(math.pi * t))
    for i in range(5):   # the bullets coming back along burning arcs
        t = (u + i / 5) % 1; y0 = 40 + i * 8
        a = math.sin(math.pi * t)
        for q in range(8):
            s.circle(pos(max(0, t - q * .02), y0), 1.2 - q * .1, GOLD if q else HOT, a * (1 - q / 8), add=True, blur=.2)
        s.glow(pos(t, y0), 6, ORANGE, .7 * a)
    st = (52, 20)   # the postal stamp
    s.poly([(st[0] - 36, st[1] - 8), (st[0] + 36, st[1] - 6), (st[0] + 35, st[1] + 9), (st[0] - 37, st[1] + 7)], (220, 50, 40), .9, outline=(220, 50, 40), ow=1.0)
    s.poly([(st[0] - 34, st[1] - 6), (st[0] + 34, st[1] - 4.2), (st[0] + 33, st[1] + 7), (st[0] - 35, st[1] + 5.2)], (40, 20, 24), 1)
    s.text("RETURN TO SENDER", (st[0], st[1] + .5), 8.5, (230, 60, 50), .95, rot=2)
    s.embers(96, 16, u, (10, 30, 110, 90), rise=26, size=(.25, .55))


def banked_strike(s, u):
    """Banked Strike: a fire banked under its ash, holding its heat till it's needed, then one blow of it straight up."""
    s.vgrad([(0, (10, 8, 14)), (.7, (26, 18, 22)), (1, (12, 8, 8))])
    c = (60, 86)
    s.glow(c, 50, (255, 90, 30), .6 + .15 * osc(u, 1))
    k = (u * 2) % 1   # the strike: a pillar punching up out of it, twice a loop
    a = math.sin(math.pi * k) ** 2
    s.flame((c[0], c[1] - 2), 26 + 44 * a, 6 + 4 * a, -90, u, 1, a=.4 + .6 * a, sway=.08)
    s.glow((c[0], c[1] - 44 * a - 10), 16 + 20 * a, HOT, .6 * a)
    s.ring((c[0], c[1] - 54 * a - 8), 4 + 10 * a, .8, HOT, a, add=True, squash=.5)
    s.ellipse((c[0], c[1] + 4), 40, 8, (40, 34, 36))   # the ash heap
    s.ellipse((c[0], c[1] + 2), 34, 6, (70, 62, 62))
    rnd = random.Random(97)
    for i in range(26):   # coals glowing through cracks in the ash
        p = (c[0] + rnd.uniform(-30, 30), c[1] + rnd.uniform(-2, 6))
        g = .5 + .5 * osc(u, 1, rnd.random() * 6)
        s.circle(p, rnd.uniform(.8, 2), (255, 80 + int(90 * g), 30), .4 + .5 * g, add=True, blur=.3)
    for i in range(4):
        t = (u + i / 4) % 1
        s.ring((c[0], c[1] + 2), 10 + 30 * t, .5, (255, 160, 80), .6 * (1 - t), add=True, squash=.2)
    s.sprite(kouji("side"), (112, 82 + .5 * osc(u, 1)), 20, rim=(255, 200, 150), rim_a=.7)
    s.text("wait for it...", (108, 64), 6, (255, 240, 220), .8, rot=-4)
    s.ash(98, 16, u, (20, 10, 112, 60), col=(90, 84, 84), fall=24, a=.7)


def bullet_burn(s, u):
    """Bullet Burn: the gunfire never arrives; every bullet goes up like a little meteor and is gone."""
    s.vgrad([(0, (12, 10, 22)), (.68, (34, 22, 34)), (.69, (22, 14, 16)), (1, (10, 8, 8))])
    skyline(s, 99, 69, 10, 30, (22, 14, 24), win=.25)
    street(s, 90, edge=(255, 150, 80))
    s.glow((40, 60), 40, (255, 140, 60), .5)
    for i in range(9):   # the bullets: grey, then on fire, then ash
        r = random.Random(990 + i); t = (u + i / 9) % 1
        y = 28 + r.uniform(0, 40); x = 128 - 100 * t
        k = ramp_(x, 98, 54)
        if x < 54:
            kk = min(1, (54 - x) / 18)
            s.circle((54 - 6 * kk, y + 4 * kk), 1 + 3 * kk, (80, 74, 76), .5 * (1 - kk), blur=1)   # puff of ash
            continue
        a = min(1, t * 6)
        if k > 0:
            s.flame((x, y), 6 + 12 * k, 1.6 + 1.4 * k, 0, u, i, a=a * min(1, (1 - k) * 4 + .3), glow=True, sway=.05)
        s.ellipse((x, y), 1.8, 1, lerp3((120, 120, 130), (255, 160, 60), (255, 240, 200), k), a * (1 - k * .8))
        s.line([(x + 2, y), (x + 9, y)], .35, (255, 240, 220), .5 * (1 - k) * a, add=True)
    s.sprite(kouji("front"), (24, 78 + .5 * osc(u, 1)), 20, rim=(255, 200, 150), rim_a=.7)
    s.embers(100, 18, u, (20, 20, 100, 90), rise=26, size=(.25, .55))


def masters_flame(s, u):
    """Master's Flame: the Master's ashes; from the glowing coals his fire rises as wings, and feathers of it drift down."""
    s.vgrad([(0, (8, 6, 18)), (.6, (30, 16, 34)), (1, (16, 8, 10))])
    rnd = random.Random(101)
    for i in range(30):
        s.circle((rnd.uniform(0, WU), rnd.uniform(0, 50)), rnd.uniform(.15, .35), (255, 250, 240), .4 + .3 * osc(u, 1, i), add=True)
    c = (66, 86)
    s.glow((66, 52), 70, (255, 170, 80), .8 + .1 * osc(u, 1))
    s.rays((66, 70), 18, 4, 70, (255, 220, 160), .18, rot=6 * osc(u, 1), seed=101)
    for side in (-1, 1):   # wings of fire spreading off the flame
        for j in range(9):
            a = math.radians(-90 + side * (24 + j * 9))
            b = (66 + math.cos(a) * 6, 70 + math.sin(a) * 4)
            s.flame(b, 22 + 14 * (1 - j / 9) + 3 * osc(u, 1, j * 1.4 + side), 3, math.degrees(a), u, j + (10 if side > 0 else 0), a=.75, glow=j % 3 == 0, sway=.1)
    s.flame((66, 82), 36 + 3 * osc(u, 1), 8, -90, u, 7, sway=.12)
    s.ellipse((c[0], c[1] + 2), 18, 5, (60, 54, 56))   # the ashes, with coals
    for i in range(10):
        p = (c[0] + rnd.uniform(-14, 14), c[1] + rnd.uniform(-1, 4))
        s.circle(p, rnd.uniform(.6, 1.4), (255, 120 + int(60 * (.5 + .5 * osc(u, 1, i))), 40), .9, add=True, blur=.2)
    for i in range(5):   # Flight: feathers drifting down
        t = (u + i / 5) % 1
        p = (16 + i * 25 + 6 * math.sin(TAU * t + i), 6 + 70 * t)
        feather(s, p, 8, 70 + 30 * math.sin(TAU * t + i), a=math.sin(math.pi * t))
    s.embers(102, 26, u, (36, 30, 96, 86), rise=40)


def pilot_light(s, u):
    """Pilot Light: one small flame that never goes out, low and blue at the base, keeping the held cards warm."""
    s.vgrad([(0, (6, 6, 12)), (1, (16, 12, 18))])
    c = (60, 72)
    s.glow(c, 46, (255, 150, 70), .45 + .05 * osc(u, 1))
    s.glow((c[0], c[1] + 4), 14, (80, 140, 255), .5)
    s.ellipse((c[0], c[1] + 8), 16, 3, (40, 40, 48))   # the little burner
    s.ellipse((c[0], c[1] + 7), 4, 1.2, (20, 20, 24))
    s.flame((c[0], c[1] + 4), 16 + 1.2 * osc(u, 1), 3.4, -90, u, 2, sway=.08)
    s.flame((c[0], c[1] + 7), 8, 2.2, -90, u, 1, pal=BLUE_FIRE, a=.9, glow=False, sway=.05)
    for i, p in enumerate(((26, 34), (60, 22), (94, 34))):   # the cards it keeps warm: three retained, each fed a little heat
        s.poly([(p[0] - 5, p[1] - 7), (p[0] + 5, p[1] - 7), (p[0] + 5, p[1] + 7), (p[0] - 5, p[1] + 7)], (40, 28, 30), .9, outline=(255, 170, 90), ow=.3)
        s.flame((p[0], p[1] + 3), 6 + 1.5 * osc(u, 1, i * 2), 1.8, -90, u, i + 5, a=.85, glow=False)
        for j in range(4):
            t = (u + j / 4 + i * .3) % 1
            q = (c[0] + (p[0] - c[0]) * t, c[1] - 6 + (p[1] + 14 - c[1]) * t - 8 * math.sin(math.pi * t))
            s.circle(q, .7, GOLD, .8 * math.sin(math.pi * t), add=True, blur=.2)
    s.sprite(kouji("side"), (108, 84 + .4 * osc(u, 1)), 20, rim=(255, 200, 150), rim_a=.6)


def patient_flame(s, u):
    """Patient Flame: a candle burning slowly beside the hourglass; it waits, and when it's finally used it burns."""
    s.vgrad([(0, (12, 10, 20)), (.72, (30, 20, 26)), (.73, (22, 14, 14)), (1, (12, 8, 8))])
    s.poly([(0, 82), (WU, 82), (WU, 100), (0, 100)], (30, 20, 18))
    cc = (44, 60)
    s.glow((cc[0], cc[1] - 8), 50, (255, 160, 80), .7 + .05 * osc(u, 1))
    s.poly([(cc[0] - 5, 82), (cc[0] - 5, cc[1]), (cc[0] + 5, cc[1]), (cc[0] + 5, 82)], (230, 210, 180))
    s.radial((cc[0] - 2, 70), 8, (255, 200, 150), .3)
    for d_ in range(2):   # wax running
        t = (u + d_ / 2) % 1
        s.ellipse((cc[0] - 4 + 8 * d_, cc[1] + 2 + 10 * t), .8, 1.4, (240, 220, 190), math.sin(math.pi * t))
    s.line([(cc[0], cc[1]), (cc[0], cc[1] - 2)], .4, (30, 20, 20))
    s.flame((cc[0], cc[1] - 1.5), 12 + .8 * osc(u, 1), 2.4, -90, u, 1, sway=.05)
    hg = (80, 62)   # hourglass, sand running
    for sgn in (-1, 1):
        s.poly([(hg[0] - 10, hg[1] + sgn * 18), (hg[0] + 10, hg[1] + sgn * 18), (hg[0] + 1, hg[1]), (hg[0] - 1, hg[1])], (200, 220, 255), .12, add=True, outline=(200, 210, 230), ow=.3)
    s.line([(hg[0] - 12, hg[1] - 19), (hg[0] + 12, hg[1] - 19)], 1.4, (90, 60, 40)); s.line([(hg[0] - 12, hg[1] + 19), (hg[0] + 12, hg[1] + 19)], 1.4, (90, 60, 40))
    s.poly([(hg[0] - 6, hg[1] - 7), (hg[0] + 6, hg[1] - 7), (hg[0], hg[1])], (230, 190, 120), .9)
    s.poly([(hg[0] - 8, hg[1] + 17), (hg[0] + 8, hg[1] + 17), (hg[0], hg[1] + 10)], (230, 190, 120), .9)
    for j in range(6):
        t = (u * 2 + j / 6) % 1
        s.circle((hg[0], hg[1] + 10 * t), .35, (240, 210, 140), .9)
    shade(s, 116, 96, 38, a=.7, lean=-.1)   # something waiting out there, and so is he
    for j in range(3):   # when it's used: a spark leaves and Burn catches on the shade
        t = (u + j / 3) % 1
        p = (cc[0] + (114 - cc[0]) * t, cc[1] - 12 - 14 * math.sin(math.pi * t))
        s.circle(p, .8, HOT, math.sin(math.pi * t), add=True)
    burning(s, 116, 96, 38, u, seed=104, n=2, size=.7, a=.7)
    s.embers(105, 10, u, (30, 30, 60, 60), rise=20, size=(.2, .45))


BATCH3 = ["flame_screen", "wall_of_flame", "cinder_wall", "sear_the_air", "mirror_flame", "five_hours", "cover_fire", "ring_of_fire",
          "cinder_aura", "pyre_guard", "scald", "sit_still", "retaliate", "searing_counter", "returned_to_sender", "banked_strike",
          "bullet_burn", "masters_flame", "pilot_light", "patient_flame"]


# ==================================================================== batch 4 (gems / threat scanner / Flight / team / lessons)
TIERS = "FEDCBA"
TIER_COL = {"F": (120, 220, 120), "E": (180, 230, 100), "D": (250, 220, 80), "C": (255, 160, 60), "B": (255, 80, 60), "A": (200, 90, 255)}
HUD = (255, 200, 80)          # Kouji's watch readout: his gold


def card_rect(s, c, w, h, rot, col=(40, 28, 30), edge=(255, 170, 90), a=1.0, ow=.3):
    """A face-down card (rotated rectangle); returns its corners."""
    ar = math.radians(rot); ca, sa = math.cos(ar), math.sin(ar)
    pts = [(c[0] + x * ca - y * sa, c[1] + x * sa + y * ca) for x, y in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
    s.poly(pts, col, a, outline=edge, ow=ow)
    s.circle(c, min(w, h) * .18, edge, .5 * a, add=True, blur=.2)
    return pts


def reticle(s, c, r, rot, col=HUD, a=1.0, w=.5):
    """Targeting reticle: broken ring, ticks, crosshair gap."""
    for q in range(4):
        a0 = rot + q * 90 + 12
        s.ring(c, r, w, col, a, add=True, a0=a0, a1=a0 + 66)
    for q in range(4):
        an = math.radians(rot + q * 90)
        s.line([(c[0] + math.cos(an) * r * .55, c[1] + math.sin(an) * r * .55), (c[0] + math.cos(an) * r * 1.3, c[1] + math.sin(an) * r * 1.3)], w, col, a, add=True)
    s.ring(c, r * .22, w * .8, col, a * .9, add=True)


def badge(s, c, letter, size, a=1.0, col=None):
    """Threat-tier letter in a hex badge (F..A)."""
    col = col or TIER_COL[letter]
    pts = [(c[0] + math.cos(math.radians(60 * i + 30)) * size, c[1] + math.sin(math.radians(60 * i + 30)) * size) for i in range(6)]
    s.glow(c, size * 2.2, col, .5 * a)
    s.poly(pts, (16, 10, 18), .85 * a, outline=col, ow=size * .08)
    s.text(letter, (c[0], c[1] + size * .05), size * 1.25, col, a, font="impact.ttf")


def watch(s, c, r, u, a=1.0):
    """Kouji's watch: chunky round communicator, gold bezel, dark glass screen. Returns the screen radius."""
    for sg in (-1, 1):   # strap
        s.poly([(c[0] - r * .6, c[1] + sg * r * .7), (c[0] + r * .6, c[1] + sg * r * .7), (c[0] + r * .5, c[1] + sg * r * 1.9), (c[0] - r * .5, c[1] + sg * r * 1.9)],
               (40, 30, 34), a, outline=(10, 8, 10), ow=.4)
    s.circle(c, r * 1.12, (120, 90, 40), a, outline=(20, 14, 8), ow=.5)
    s.ring(c, r * 1.04, r * .08, GOLD, .8 * a, add=True)
    s.circle(c, r, (6, 10, 14), a)
    s.radial(c, r, (40, 80, 70), .35 * a)
    for i in range(3):   # scan lines rolling down the glass
        y = c[1] - r + 2 * r * ((u + i / 3) % 1)
        hw = math.sqrt(max(0, r * r - (y - c[1]) ** 2))
        s.line([(c[0] - hw, y), (c[0] + hw, y)], .3, HUD, .25 * a, add=True)
    s.line([(c[0] - r * .55, c[1] - r * .78), (c[0] - r * .1, c[1] - r * .95)], r * .06, (255, 255, 255), .25 * a, add=True)   # glass glint
    return r


def shard(s, p, sz, rot, col=(200, 160, 255), a=1.0):
    pts = [(p[0] + math.cos(rot + q * TAU / 4) * sz * (1 if q % 2 == 0 else .55), p[1] + math.sin(rot + q * TAU / 4) * sz * (1 if q % 2 == 0 else .55)) for q in range(4)]
    s.poly(pts, col, a, outline=(40, 10, 60), ow=.2)


def ankokus_shadow(s, u):
    """Ankoku's Shadow: his shadow falls across the whole street, purple eyes and purple fire; under it everything weakens and burns."""
    s.vgrad([(0, (16, 6, 26)), (.6, (44, 18, 50)), (.74, (70, 30, 60)), (.75, (16, 8, 18)), (1, (8, 4, 10))])
    skyline(s, 90, 75, 14, 40, (24, 10, 28), win=.18)
    street(s, 75, (14, 8, 16), edge=(160, 80, 230))
    c = (82, 50)
    s.glow((c[0], 40), 70, (110, 40, 180), .7 + .08 * osc(u, 1))
    sh = [(c[0] - 46, 100), (c[0] - 40, 64), (c[0] - 30, 40), (c[0] - 16, 24), (c[0] - 12, 10), (c[0] + 2, 2), (c[0] + 16, 10),
          (c[0] + 18, 24), (c[0] + 34, 40), (c[0] + 44, 62), (c[0] + 50, 100)]
    sh = [(x + 1.2 * osc(u, 1, y * .08), y) for x, y in sh]   # the shadow ripples like cloth
    s.poly(sh, (8, 2, 12), .92, outline=(150, 70, 220), ow=.5, blur=.6)
    for side in (-1, 1):   # long shadow fingers reaching down the street
        for j in range(4):
            x0 = c[0] + side * (26 + j * 7); base = (x0, 56 + j * 4)
            tip = (x0 + side * (14 + 6 * j) + 2 * osc(u, 1, j + side), 92 + 3 * osc(u, 1, j * 1.3))
            s.line([base, ((base[0] + tip[0]) / 2 + side * 3, (base[1] + tip[1]) / 2), tip], 2.4 - j * .3, (10, 2, 14), .85)
    for e in (-1, 1):
        ep = (c[0] + e * 6, 18)
        s.glow(ep, 7, SHADOW, 1.0)
        s.ellipse(ep, 2.6, 1.0, (240, 210, 255), add=True)
    pal = ((70, 20, 120), (140, 60, 220), (200, 140, 255), (240, 225, 255))
    for i in range(12):   # purple fire licking off the shadow's edges
        q = sh[1 + i % 9]
        s.flame(q, 8 + 4 * osc(u, 1, i * 1.7), 2.4, -90 + 10 * math.sin(i), u, i, pal=pal, a=.75, glow=i % 4 == 0, sway=.2)
    for i, x in enumerate((20, 40, 114)):   # people caught under it: weakened, burning purple
        shade(s, x, 86 + i % 2 * 2, 18 + i * 2, a=.9, lean=.15 * (-1 if x > 66 else 1))
        burning(s, x, 86, 18 + i * 2, u, seed=400 + i, n=2, size=.8, pal=pal)
    s.embers(401, 28, u, (0, 20, WU, 100), col=(200, 140, 255), rise=30, size=(.2, .5))


def crack_the_gem(s, u):
    """Crack the Gem: fist of fire into a gem monster's forehead; the crack runs through the gem and it comes apart."""
    s.vgrad([(0, (28, 22, 34)), (.6, (54, 42, 50)), (1, (20, 14, 20))])
    s.ash(410, 30, u, (0, -10, WU, 90), (50, 44, 50), 26)
    g = gem_monster(s, 88, 122, 92, u, gem=PURPLE)
    s.glow(g, 34, (255, 150, 60), .6 + .15 * osc(u, 2))
    r = 8
    s.poly([(g[0], g[1] - r), (g[0] + r * .8, g[1]), (g[0], g[1] + r * .8), (g[0] - r * .8, g[1])], (190, 140, 250), outline=(30, 10, 40), ow=.4)
    rnd = random.Random(411)
    for i in range(9):   # the crack: runs from the gem out through the stone, fire glowing inside
        an = rnd.uniform(.15, math.pi - .15); pts = [g]
        for j in range(1, 5):
            pts.append((g[0] + math.cos(an + rnd.uniform(-.35, .35)) * 4.5 * j, g[1] + math.sin(an + rnd.uniform(-.2, .35)) * 5 * j))
        s.line(pts, 1.3, (16, 6, 10))
        s.line(pts, .6, ORANGE, .6 + .4 * osc(u, 2, i), add=True)
    for i in range(10):   # chips spalling off and tumbling (looping)
        rr = random.Random(420 + i); t = (u + rr.random()) % 1
        an = rr.uniform(-2.8, -.3); d = 6 + 26 * t
        shard(s, (g[0] + math.cos(an) * d, g[1] + math.sin(an) * d + 18 * t * t), rr.uniform(1, 2.2), TAU * t * rr.choice((-1, 1)) + i, a=math.sin(math.pi * t))
    img = rh("charge")
    s.sprite(img, (g[0] - 4 + .6 * osc(u, 2), g[1] + 1), 40, rot=-8, anchor=FIST_CH, rim=(255, 160, 70), rim_a=1)
    s.radial(g, 10, HOT, 1.0 + .2 * osc(u, 2), power=1.5)
    s.rays(g, 14, 4, 50, (255, 210, 150), .25, rot=10 * osc(u, 1), seed=412)
    s.text("CRACK!", (30, 84), 16, (255, 236, 210), .95, rot=8, stroke=(90, 20, 10), sw=1.2)


def gem_smash(s, u):
    """Gem Smash: gem monsters die when the gem is smashed; a fireball takes it dead centre and the gem bursts."""
    s.vgrad([(0, (40, 30, 54)), (.7, (70, 50, 70)), (.71, (34, 26, 30)), (1, (18, 14, 16))])
    s.poly([(0, 86), (WU, 82), (WU, 100), (0, 100)], (30, 24, 28))
    g = gem_monster(s, 92, 98, 84, u, gem=(120, 220, 160), lit=(255, 170, 100))
    for i in range(5):   # the fireball's trail coming in from the left, one shot
        t = (u + i / 5) % 1
        p = (8 + (g[0] - 8) * t, 60 + (g[1] - 60) * t)
        s.circle(p, 1.4 * math.sin(math.pi * t), GOLD, .7 * math.sin(math.pi * t), add=True, blur=.4)
    s.fireball((g[0] - 8, g[1] + 2), 7.5 + .5 * osc(u, 2), u, spin=TAU * u)
    for q in range(6):
        b = (g[0] - 14 - q * 6, g[1] + 3 + q * 1.3)
        s.flame(b, 10 - q, 4 - q * .5, 180 + 12, u, q, a=.8 - q * .1, glow=False, sway=.1)
    s.glow(g, 26, (160, 255, 200), .9)
    for i in range(16):   # emerald shards bursting out the far side, looping
        rr = random.Random(430 + i); t = (u + rr.random()) % 1
        an = rr.uniform(-1.4, 1.2); d = 4 + 40 * ease(t)
        shard(s, (g[0] + math.cos(an) * d, g[1] + math.sin(an) * d + 14 * t * t), rr.uniform(1.2, 2.8) * (1 - .4 * t), TAU * t + i,
              col=(160, 255, 200), a=math.sin(math.pi * t))
    s.ring(g, 10 + 4 * osc(u, 2), 1, HOT, .6, add=True)
    s.radial(g, 9, HOT, 1.1, power=1.5)
    s.embers(431, 20, u, (60, 30, 130, 100), rise=26)


def hawks_eye(s, u):
    """Hawk's Eye: high over the city; the higher he flies the more he sees. Gold eye-light picks out everything below."""
    s.vgrad([(0, (14, 18, 46)), (.5, (60, 50, 90)), (.8, (200, 110, 90)), (1, (40, 20, 30))])
    skyline(s, 440, 100, 10, 24, (20, 14, 26), edge=(255, 160, 90), win=.35)
    for row, y in enumerate((64, 72)):   # cloud deck below him, drifting (one width per loop)
        rnd = random.Random(441 + row)
        for i in range(7):
            x = (rnd.uniform(0, WU + 40) + (WU + 40) * u * (row + 1)) % (WU + 40) - 20
            s.ellipse((x, y + rnd.uniform(-2, 2)), rnd.uniform(12, 20), 3.2, (230, 180, 170), .45, blur=1.5)
    c, h = (40, 28 + .6 * osc(u, 1)), 40
    img = rh("fly")
    wing_fire(s, "fly", img, c, h, (.5, .5), u, size=.8, seed=44)
    s.sprite(img, c, h, rim=(255, 200, 130), rim_a=1)
    eye = at(img, c, h, (.5, .5), (.6, .155))
    s.poly([eye, (70, 100), (124, 100)], (255, 210, 110), .1 + .03 * osc(u, 2), add=True, blur=2)   # his line of sight
    for i, (x, y, l) in enumerate(((84, 92, "C"), (102, 96, "D"), (118, 91, "B"))):
        k = .5 + .5 * osc(u, 1, i * 2)
        reticle(s, (x, y), 4 + k, 90 * u * (1 if i % 2 else -1), a=.7)
        badge(s, (x, y - 10), l, 2.6, a=.6 + .4 * k)
    s.glow(eye, 6, (255, 220, 120), .8 + .2 * osc(u, 2))
    for i in range(4):   # what he sees comes back up as cards
        t = (u + i / 4) % 1
        p = (96 - 40 * t + 4 * math.sin(TAU * t + i), 86 - 54 * t)
        card_rect(s, p, 5, 7, 20 * math.sin(TAU * t + i), a=math.sin(math.pi * t) * .9)
    s.embers(442, 14, u, (20, 10, 70, 50), rise=20, size=(.2, .45))


def hold_the_flame(s, u):
    """Hold the Flame: he keeps the fire small and steady over his fist; every simmering card in hand keeps cooking."""
    s.vgrad([(0, (12, 8, 16)), (1, (26, 14, 18))])
    img = rh("idle"); c, h = (44, 102), 96
    s.glow((44, 60), 40, (255, 140, 60), .35)
    s.sprite(img, c, h, anchor=(.5, 1), rim=(255, 180, 110), rim_a=.7)
    fist = at(img, c, h, (.5, 1), (.70, .245))
    fp = (fist[0], fist[1] - 4)
    s.glow(fp, 16, (255, 190, 100), .9 + .1 * osc(u, 2))
    s.flame((fp[0], fp[1] + 2), 10 + .4 * osc(u, 2), 3, -90, u, 3, sway=.03)   # held still, tight and bright
    for i in range(3):
        t = (u + i / 3) % 1
        s.ring(fp, 4 + 10 * t, .4, (255, 230, 180), .6 * (1 - t), add=True)
    for i in range(4):   # simmering cards fanned beside him, each with a low blue-based flame and steam
        p = (84 + i * 12, 70 - abs(i - 1.5) * 3)
        card_rect(s, p, 10, 14, (i - 1.5) * 8, a=.95)
        s.flame((p[0], p[1] + 5), 5 + 1.2 * osc(u, 1, i * 1.6), 2.2, -90, u, i + 8,
                pal=((40, 80, 220), ORANGE, GOLD, HOT), a=.9, glow=False, sway=.1)
        for j in range(2):
            t = (u + j / 2 + i * .25) % 1
            s.circle((p[0] + 2 * math.sin(TAU * t + i), p[1] - 8 - 16 * t), 1.2 + 2.5 * t, (230, 226, 224), .3 * math.sin(math.pi * t), blur=1.5)
        q = ((u + i * .25) % 1)   # a thread of heat from his fist to each card
        a0 = (fp[0] + (p[0] - fp[0]) * q, fp[1] + (p[1] - fp[1]) * q - 8 * math.sin(math.pi * q))
        s.circle(a0, .7, GOLD, math.sin(math.pi * q), add=True)
    s.embers(450, 12, u, (30, 30, 70, 70), rise=18, size=(.2, .45))


def koujis_lesson(s, u):
    """Kouji's Lesson: the bird at the blackboard. LESSON 1: BIRD KNOWS BEST. LESSON 2: SHUT UP. You keep what's in your hand."""
    s.vgrad([(0, (40, 30, 26)), (.78, (70, 50, 36)), (.79, (50, 34, 24)), (1, (30, 20, 14))])
    s.poly([(8, 8), (110, 8), (110, 66), (8, 66)], (90, 60, 30), outline=(30, 18, 8), ow=.8)   # blackboard
    s.poly([(10, 10), (108, 10), (108, 64), (10, 64)], (26, 44, 34))
    s.radial((50, 30), 50, (60, 90, 70), .25)
    chalk = (235, 240, 230)
    s.text("LESSON 1: BIRD KNOWS BEST", (58, 20), 6.4, chalk, .9, font="consola.ttf")
    s.text("LESSON 2: SHUT UP", (46, 32), 6.4, chalk, .9, font="consola.ttf")
    s.line([(20, 37), (72, 37)], .4, chalk, .7)
    for i in range(3):   # the hand, pinned up so nothing gets thrown away
        p = (26 + i * 16, 52)
        card_rect(s, p, 11, 15, (i - 1) * 4, a=.95)
        s.circle((p[0], p[1] - 7), .9, (220, 60, 40))
    s.ring((82, 52), 9, .5, chalk, .7, a0=200, a1=520)   # a circled "KEEP"
    s.text("KEEP", (82, 52), 5, chalk, .85, font="consola.ttf")
    kp = (112, 92 + .4 * osc(u, 1))
    s.poly([(96, 100), (98, 88), (128, 88), (130, 100)], (110, 70, 40), outline=(30, 18, 8), ow=.5)   # podium of books
    s.poly([(97, 88), (129, 88), (128, 84), (98, 84)], (150, 40, 34), outline=(30, 10, 8), ow=.3)
    s.glow((kp[0], kp[1] - 14), 22, (255, 220, 170), .5)
    s.sprite(kouji("front"), (kp[0], kp[1] - 4), 26, anchor=(.5, 1), rim=(255, 220, 170), rim_a=.7)
    tip = (78 + 2 * osc(u, 2), 22 + 1.5 * osc(u, 2))   # a pointer of fire, tapping the board
    s.line([(kp[0] - 8, kp[1] - 18), tip], .7, (120, 80, 40))
    s.flame(tip, 5 + osc(u, 2), 1.6, -150, u, 4, sway=.1)
    k = max(0, osc(u, 2))
    s.glow(tip, 5, GOLD, .5 * k)
    for i in range(6):   # chalk dust
        t = (u + i / 6) % 1
        s.circle((76 + 6 * math.sin(i * 2.3), 24 + 30 * t), .35, chalk, .6 * (1 - t))


def mark_the_weak_spot(s, u):
    """Mark the Weak Spot: the watch's reticle snaps onto the soft point in a brute's armour and it lights up: hit here."""
    s.vgrad([(0, (8, 10, 14)), (1, (16, 18, 22))])
    s.radial((80, 50), 70, (40, 60, 60), .4)
    g = gem_monster(s, 80, 118, 86, u, gem=(255, 120, 60), lit=(120, 160, 150))
    for i in range(3):   # scan grid sweeping over it
        y = 6 + 94 * ((u + i / 3) % 1)
        s.line([(30, y), (130, y)], .3, HUD, .25, add=True)
    rot = 45 * math.sin(TAU * u)
    lock = .5 + .5 * osc(u, 1)
    reticle(s, g, 10 + 4 * (1 - lock), rot, a=.95)
    s.ring(g, 4 + 18 * ((u * 2) % 1), .6, HUD, .7 * (1 - (u * 2) % 1), add=True)
    s.glow(g, 14, (255, 170, 80), .6 + .4 * lock)
    for sg in (-1, 1):   # bracket corners
        for sv in (-1, 1):
            p = (g[0] + sg * 22, g[1] + sv * 18)
            s.line([(p[0], p[1] - sv * 5), p, (p[0] - sg * 5, p[1])], .6, HUD, .9, add=True)
    s.line([(g[0] + 22, g[1] - 18), (g[0] + 28, g[1] - 12), (WU - 4, g[1] - 12)], .4, HUD, .8, add=True)
    s.text("WEAK SPOT", (g[0] + 32, g[1] - 26), 6, HUD, .8 + .2 * lock, font="consola.ttf")
    s.text("HIT HERE", (g[0] + 32, g[1] - 18), 4.4, (255, 230, 190), .7, font="consola.ttf")
    watch(s, (20, 80), 12, u)
    reticle(s, (20, 80), 6, -rot, a=.8, w=.4)


def masters_eye(s, u):
    """Master's Eye: from the Master's ashes an eye of fire opens and reads each threat for what it is."""
    s.vgrad([(0, (8, 6, 16)), (.65, (26, 14, 30)), (1, (14, 8, 10))])
    c = (66, 84)
    s.glow((66, 46), 60, (255, 160, 70), .55 + .05 * osc(u, 1))
    s.ellipse((c[0], c[1] + 4), 22, 6, (56, 50, 52))   # the ashes, coals glowing
    rnd = random.Random(460)
    for i in range(12):
        p = (c[0] + rnd.uniform(-17, 17), c[1] + rnd.uniform(0, 6))
        s.circle(p, rnd.uniform(.6, 1.3), (255, 110 + int(70 * (.5 + .5 * osc(u, 1, i))), 40), .9, add=True, blur=.2)
    for i in range(6):   # smoke rising into the eye
        t = (u + i / 6) % 1
        s.circle((c[0] + 4 * math.sin(TAU * t + i), c[1] - 4 - 30 * t), 3 + 5 * t, (60, 50, 60), .3 * math.sin(math.pi * t), blur=2)
    e = (66, 40)
    op = .85 + .15 * osc(u, 1)
    s.glow(e, 30, ORANGE, .8)
    lid = [(e[0] + 26 * math.cos(a), e[1] + 11 * op * math.sin(a) * (1 if a < math.pi else 1)) for a in np.linspace(0, TAU, 40)]
    s.poly(lid, (255, 140, 50), .5, add=True, blur=.6)
    for i in range(14):   # lashes of flame
        a = math.pi + math.pi * (i + .5) / 14
        b = (e[0] + 26 * math.cos(a), e[1] + 11 * op * math.sin(a))
        s.flame(b, 6 + 2 * osc(u, 1, i), 1.8, math.degrees(a), u, i, a=.8, glow=False, sway=.15)
    s.circle(e, 8, GOLD, .95, add=True, blur=.3)
    s.circle(e, 3.6, (40, 10, 4), .95)
    s.circle((e[0] - 2, e[1] - 2), 1.2, HOT, 1, add=True)
    s.ring(e, 8, .5, HOT, .7, add=True)
    for i, l in enumerate("FEDCBA"):   # every tier, read in turn: the one in view lights up
        p = (e[0] + 52 * math.cos(math.pi * (i + .5) / 6 + math.pi), 70 - 10 * math.sin(math.pi * (i + .5) / 6))
        k = max(0, math.cos(TAU * (u - i / 6))) ** 4
        badge(s, p, l, 4 + 1.2 * k, a=.45 + .55 * k)
        if k > .3:
            s.line([e, p], .4, TIER_COL[l], .5 * k, add=True)
    s.embers(461, 20, u, (30, 40, 100, 90), rise=34, size=(.2, .5))


def meditation(s, u):
    """Meditation: eyes shut on a rooftop at night; the whole hand floats still round him, held, not let go."""
    s.vgrad([(0, (6, 8, 22)), (.7, (24, 20, 44)), (.71, (16, 12, 20)), (1, (10, 8, 12))])
    rnd = random.Random(470)
    for i in range(30):
        s.circle((rnd.uniform(0, WU), rnd.uniform(0, 60)), rnd.uniform(.15, .35), (240, 240, 255), .3 + .3 * osc(u, 1, i), add=True)
    s.circle((108, 18), 8, (240, 236, 220), .9, blur=.4); s.glow((108, 18), 20, (200, 210, 255), .4)
    skyline(s, 471, 72, 8, 22, (14, 12, 22), win=.15)
    s.poly([(0, 72), (WU, 72), (WU, 100), (0, 100)], (22, 18, 24))
    c = (66, 58)
    s.ring((66, 96), 30, .5, (220, 230, 255), .4 + .1 * osc(u, 1), add=True, squash=.2)
    s.glow(c, 34, (255, 150, 70), .3)
    body = rh("idle", hide=STILL | {"legs", "EYE"}, swap=CLOSED_EYES)
    bc, bh = (54, 112), 92
    hb = body.info["boxes"]["Face"]; head = at(body, bc, bh, (.5, 1), ((hb[0] + hb[2]) / 2, (hb[1] + hb[3]) / 2))
    orbit = [(TAU * i / 5 + .25 * osc(u, 1)) for i in range(5)]
    for front in (False, True):   # the retained hand, a still ring round him: back half behind, front half in front
        if front:
            s.sprite(body, bc, bh, anchor=(.5, 1), rim=(200, 210, 255), rim_a=.6)
        for an in orbit:
            if (math.sin(an) >= 0) == front:
                p = (head[0] + math.cos(an) * 46, head[1] + 46 + math.sin(an) * 8)
                card_rect(s, p, 9 if front else 8, 12.5 if front else 11, math.degrees(an) * .1, edge=(200, 210, 255), a=.95 if front else .7)


def order_of_the_aviators(s, u):
    """Order of the Aviators: the secret society of aliens and monsters, and a bird in charge. Kouji presides."""
    s.vgrad([(0, (16, 10, 24)), (.6, (40, 26, 40)), (1, (14, 10, 14))])
    for x in (12, 120):   # banners with the Order's crest, a winged flame
        s.poly([(x - 8, 0), (x + 8, 0), (x + 8, 46), (x, 52), (x - 8, 46)], (120, 26, 30), outline=(40, 8, 10), ow=.4)
        s.flame((x, 30), 10 + osc(u, 1, x), 2.4, -90, u, x, a=.9, glow=False)
        for sg in (-1, 1):
            feather(s, (x + sg * 4, 26), 7, -90 + sg * 50, a=.9, glow=False)
    c = (66, 40)
    s.glow(c, 46, (255, 200, 120), .45 + .05 * osc(u, 1))
    s.rays(c, 16, 6, 60, (255, 220, 160), .14, rot=10 * osc(u, 1), seed=480)
    s.ellipse((66, 78), 54, 11, (60, 40, 30))   # the round table
    s.ellipse((66, 76), 52, 9, (90, 60, 40))
    s.ring((66, 76), 26, .6, GOLD, .6, add=True, squash=.18)
    s.flame((66, 76), 8 + osc(u, 2), 2.6, -90, u, 1, sway=.1)
    members = [(18, 70, "alien"), (36, 66, "horns"), (96, 66, "tall"), (114, 70, "blob")]
    for i, (x, y, kind) in enumerate(members):   # the members, silhouettes round the table
        b = .4 * osc(u, 1, i * 1.7)
        col, rim = (18, 12, 22), (255, 180, 110)
        if kind == "alien":
            s.ellipse((x, y - 18 + b), 6, 8, col); s.ellipse((x - 2.2, y - 19 + b), 1.6, 1, (120, 255, 160), add=True)
            s.ellipse((x + 2.2, y - 19 + b), 1.6, 1, (120, 255, 160), add=True)
            for sg in (-1, 1):
                s.line([(x + sg * 2, y - 25 + b), (x + sg * 5, y - 31 + b)], .4, col); s.circle((x + sg * 5, y - 31 + b), .8, (120, 255, 160), add=True)
        elif kind == "horns":
            s.circle((x, y - 18 + b), 6, col)
            for sg in (-1, 1):
                s.poly([(x + sg * 3, y - 22 + b), (x + sg * 9, y - 30 + b), (x + sg * 5, y - 21 + b)], col)
            s.circle((x - 2, y - 18 + b), .7, (255, 120, 40), add=True); s.circle((x + 2, y - 18 + b), .7, (255, 120, 40), add=True)
        elif kind == "tall":
            s.ellipse((x, y - 24 + b), 4, 9, col); s.circle((x, y - 26 + b), 1.4, (120, 200, 255), add=True)
        else:
            s.ellipse((x, y - 12 + b), 9, 7, col)
            for j in range(3):
                s.circle((x - 4 + j * 4, y - 14 + b), .8, (255, 230, 90), add=True)
        s.poly([(x - 8, y), (x - 6, y - 12 + b), (x + 6, y - 12 + b), (x + 8, y)], col, outline=rim, ow=.25)
    s.sprite(kouji("front"), (66, 64 + .5 * osc(u, 1)), 28, anchor=(.5, 1), rim=(255, 220, 170), rim_a=.8)   # the bird in charge
    s.ring((66, 30 + .5 * osc(u, 1)), 6, .6, GOLD, .7, add=True, squash=.3)
    for i in range(4):   # the first Skill each turn: free; a card drifts in to him and lights up
        t = (u + i / 4) % 1
        p = (20 + 92 * t, 92 - 10 * math.sin(math.pi * t))
        card_rect(s, p, 6, 8, 10 * math.sin(TAU * t), edge=GOLD, a=.8 * math.sin(math.pi * t))
    s.embers(481, 16, u, (20, 20, 110, 90), rise=26, size=(.2, .45))


def phoenix_embers(s, u):
    """Phoenix Embers: Kouji, the little phoenix, flies over his friends and his embers fall on them like warm rain, healing."""
    s.vgrad([(0, (20, 16, 40)), (.6, (70, 46, 60)), (.76, (150, 90, 70)), (.77, (26, 18, 20)), (1, (12, 10, 12))])
    street(s, 90, (22, 16, 18))
    an = TAU * u
    kp = (66 + 40 * math.cos(an), 26 + 6 * math.sin(an * 2))
    for j in range(16):   # his trail
        aj = an - j * .06
        s.circle((66 + 40 * math.cos(aj), 26 + 6 * math.sin(aj * 2)), 2.2 - j * .12, (255, 210, 120), .35 * (1 - j / 16), add=True, blur=.6)
    s.glow(kp, 16, (255, 210, 140), .8)
    s.sprite(kouji("side"), kp, 18, flip=math.sin(an) > 0, rim=(255, 220, 150), shadow=False)
    for i in range(30):   # embers falling from the trail, healing as they land
        rr = random.Random(490 + i); t = (u * 2 + rr.random()) % 1
        x = rr.uniform(20, 112) + 4 * math.sin(TAU * t + i)
        y = 30 + 58 * t
        s.circle((x, y), .6 + .4 * (1 - t), (255, 220, 120), math.sin(math.pi * t) * .9, add=True, blur=.2)
    for i, x in enumerate((30, 54, 80, 104)):   # friends below, lit warm, a soft green-gold glow rising off each
        hh = 22 + (i % 2) * 4
        k = .5 + .5 * osc(u, 1, i * 1.6)
        s.radial((x, 90 - hh * .5), hh * .8, (180, 255, 150), .25 + .15 * k)
        s.poly([(x - 3.4, 90), (x - 3, 90 - hh * .7), (x + 3, 90 - hh * .7), (x + 3.4, 90)], (30, 22, 28), outline=(255, 200, 130), ow=.3)
        s.circle((x, 90 - hh * .82), 2.6, (30, 22, 28), outline=(255, 200, 130), ow=.3)
        for j in range(2):
            t = (u + j / 2 + i * .2) % 1
            s.text("+", (x + 5 * math.sin(i + j), 90 - hh - 4 - 12 * t), 4, (180, 255, 150), math.sin(math.pi * t), font="impact.ttf")
    s.embers(491, 16, u, (10, 40, 120, 90), rise=24, size=(.2, .45))


def scan_strike(s, u):
    """Scan Strike: the watch reads the threat, then he hits it harder the bigger it is: talons through the readout."""
    s.vgrad([(0, (10, 8, 14)), (.75, (30, 22, 30)), (.76, (18, 14, 16)), (1, (10, 8, 10))])
    shade(s, 100, 98, 64, lean=-.1)
    reticle(s, (100, 52), 22, 30 * u, a=.6)
    for i in range(3):
        y = 24 + 74 * ((u + i / 3) % 1)
        s.line([(72, y), (128, y)], .3, HUD, .3, add=True)
    badge(s, (116, 22), "B", 7, a=.95)
    s.text("THREAT", (116, 10), 4.4, HUD, .8, font="consola.ttf")
    img = rh("charge"); c = (64 + 1.5 * osc(u, 1), 56 + .5 * osc(u, 1))
    d = (1, .05)
    streaks(s, 495, 18, u, (c[0] - 10, c[1]), d, 14, length=(10, 24), reach=60)
    s.sprite(img, c, 52, rot=-2, anchor=FIST_CH, rim=(255, 170, 90), rim_a=1)
    for j in range(3):   # three talon slashes across the target, glowing gold-to-red
        y0 = 36 + j * 9
        t = (u * 2 + j * .22) % 1
        k = math.sin(math.pi * t)
        s.line([(84, y0 - 6), (118, y0 + 8)], 1.6 * k + .2, HOT, .9 * k, add=True, blur=.3)
        s.line([(84, y0 - 6), (118, y0 + 8)], 3.6 * k + .2, ORANGE, .4 * k, add=True, blur=1)
    s.glow(c, 12, HOT, .6)


def shared_skies(s, u):
    """Shared Skies: the sky is everybody's; his fire puts wings on his friends and they fly up beside him."""
    s.vgrad([(0, (40, 60, 120)), (.55, (160, 130, 170)), (.8, (255, 190, 140)), (1, (255, 220, 180))])
    s.glow((66, 80), 60, (255, 230, 180), .5)
    for row, (y, sp) in enumerate(((84, 1), (94, 2))):
        rnd = random.Random(500 + row)
        for i in range(8):
            x = (rnd.uniform(0, WU + 40) - (WU + 40) * u * sp) % (WU + 40) - 20
            s.ellipse((x, y + rnd.uniform(-2, 2)), rnd.uniform(12, 20), 4, (255, 240, 230), .8, blur=1.5)
    img = rh("fly"); c, h = (66, 38 + .8 * osc(u, 1)), 52
    wing_fire(s, "fly", img, c, h, (.5, .5), u, size=.8, seed=50)
    for i, (x, y) in enumerate(((26, 54), (106, 54))):   # friends flying with him on wings of his fire
        y = y + 1.2 * osc(u, 1, i * 2.3)
        for sg in (-1, 1):
            for j in range(5):
                feather(s, (x + sg * (5 + j * 2.6), y - 4 - j * 1.4 + .8 * osc(u, 2, j + sg)), 7 - j * .5, -90 + sg * (40 + j * 12), a=.9, glow=j == 0)
        s.poly([(x - 2.4, y + 9), (x - 2, y - 3), (x + 2, y - 3), (x + 2.4, y + 9)], (36, 26, 36), outline=(255, 200, 130), ow=.3)
        s.circle((x, y - 5.5), 2.2, (36, 26, 36), outline=(255, 200, 130), ow=.3)
        for q in range(3):   # a ribbon of fire tying each friend to him
            t = (u + q / 3) % 1
            p = (c[0] + (x - c[0]) * t, c[1] + 4 + (y - c[1] - 4) * t - 6 * math.sin(math.pi * t))
            s.circle(p, .9, GOLD, math.sin(math.pi * t), add=True, blur=.2)
    s.sprite(img, c, h, rim=(255, 220, 170), rim_a=1)
    streaks(s, 501, 18, u, (66, 10), (0, -1), 60, length=(6, 14), reach=90, col=(255, 250, 240), a=.35)


def stormfront(s, u):
    """Stormfront: he rides a wall of storm in over them; it rains fire on every enemy below."""
    s.vgrad([(0, (16, 10, 18)), (.4, (50, 22, 26)), (.75, (90, 40, 30)), (.76, (20, 12, 14)), (1, (10, 6, 8))])
    for i in range(16):   # the front: a rolling bank of dark cloud lit red from inside
        rr = random.Random(510 + i)
        x = (rr.uniform(0, WU + 70) + (WU + 70) * u) % (WU + 70) - 35
        y = 22 + rr.uniform(-6, 8)
        s.ellipse((x, y), rr.uniform(10, 18), rr.uniform(6, 10), (34, 20, 24), .95, blur=1.5)
        s.radial((x, y + 4), 12, (255, 90, 40), .12 + .08 * osc(u, 1, i))
    fl = max(0, osc(u, 2, -math.pi / 2)) ** 6   # fire lightning
    if fl > .05:
        pts = [(84, 26)]
        rnd = random.Random(511)
        for j in range(6):
            pts.append((pts[-1][0] + rnd.uniform(-5, 5), pts[-1][1] + 9))
        s.line(pts, 1.2, HOT, fl, add=True, blur=.3); s.line(pts, 3.4, ORANGE, .5 * fl, add=True, blur=1.5)
        s.glow((84, 30), 40, (255, 150, 70), .5 * fl)
    for i in range(50):   # burning rain
        rr = random.Random(520 + i); t = (u * 3 + rr.random()) % 1
        x = rr.uniform(0, WU) - 8 * t; y = 28 + 64 * t
        s.line([(x, y), (x + 1.5, y - 5)], .4, (255, 170, 80), .7, add=True)
    for i, x in enumerate((40, 66, 92, 118)):
        shade(s, x, 92, 20 + (i % 2) * 6, a=.95, lean=-.1 + .05 * i)
        burning(s, x, 92, 20 + (i % 2) * 6, u, seed=530 + i, n=3, size=.8)
    img = rh("fly"); c, h = (24, 32 + .8 * osc(u, 1)), 38
    wing_fire(s, "fly", img, c, h, (.5, .5), u, size=1.0, seed=53)
    s.sprite(img, c, h, rim=(255, 170, 90), rim_a=1)
    streaks(s, 531, 16, u, (36, 34), (1, .1), 18, length=(8, 18), reach=60, a=.35)


def sunpo_gem(s, u):
    """Sunpo Gem: the powerful gem in its case; a small sun of light pouring out of it, warm power for whoever holds it."""
    s.vgrad([(0, (10, 8, 16)), (1, (24, 16, 20))])
    c = (66, 44)
    s.glow(c, 70, (255, 180, 80), .9 + .1 * osc(u, 1))
    s.rays(c, 22, 6, 90, (255, 220, 140), .3, rot=4 * osc(u, 1), seed=540, width=3)
    s.poly([(46, 100), (50, 74), (82, 74), (86, 100)], (50, 40, 44), outline=(14, 10, 12), ow=.5)   # pedestal
    s.poly([(44, 74), (88, 74), (86, 70), (46, 70)], (80, 66, 70), outline=(14, 10, 12), ow=.4)
    s.poly([(48, 70), (48, 20), (84, 20), (84, 70)], (200, 220, 255), .08, add=True, outline=(200, 220, 255), ow=.3)   # glass case
    s.line([(52, 24), (56, 64)], .5, (255, 255, 255), .2, add=True)
    rr = .4 * osc(u, 1)
    pts = [(c[0], c[1] - 14 - rr), (c[0] + 10, c[1] - 4), (c[0] + 7, c[1] + 10), (c[0] - 7, c[1] + 10), (c[0] - 10, c[1] - 4)]
    s.poly(pts, (255, 180, 60), outline=(90, 40, 10), ow=.5)
    for i in range(5):   # facets
        s.poly([c, pts[i], pts[(i + 1) % 5]], (255, 220 - i * 18, 110 + i * 10), .6, add=True)
    s.radial((c[0] - 2, c[1] - 4), 8, HOT, .9 + .2 * osc(u, 2), power=1.5)
    for i in range(3):
        t = (u + i / 3) % 1
        s.ring(c, 14 + 30 * t, .6, (255, 230, 160), .6 * (1 - t), add=True)
    for i in range(3):   # Energy + cards, drawn out of it
        t = (u + i / 3) % 1
        p = (c[0] + (20 + 30 * t) * (1 if i % 2 else -1), c[1] - 10 - 20 * t)
        card_rect(s, p, 6, 8.5, 20 * (1 if i % 2 else -1) * t, edge=GOLD, a=math.sin(math.pi * t))
    for i in range(12):
        rr = random.Random(541 + i); t = (u + rr.random()) % 1
        s.circle((c[0] + rr.uniform(-30, 30), c[1] + 20 - 50 * t), .5, (255, 240, 200), math.sin(math.pi * t), add=True)


def tailwind(s, u):
    """Tailwind: a wind at his back every morning; streams of air and fire feathers carrying him on."""
    s.vgrad([(0, (60, 90, 160)), (.5, (170, 170, 200)), (.85, (255, 200, 150)), (1, (255, 170, 120))])
    s.glow((10, 80), 50, (255, 220, 170), .6)
    for row, (y, sp) in enumerate(((70, 1), (84, 2), (96, 3))):
        rnd = random.Random(550 + row)
        for i in range(7):
            x = (rnd.uniform(0, WU + 40) - (WU + 40) * u * sp) % (WU + 40) - 20
            s.ellipse((x, y), rnd.uniform(14, 22), 3 + row, (255, 240, 236), .7, blur=1.5)
    img = rh("fly"); c, h = (72, 44 + 1.0 * osc(u, 1)), 62
    for i in range(6):   # wind ribbons curling round behind him and pushing
        rr = random.Random(560 + i)
        y0 = c[1] - 20 + i * 8
        pts = [(x, y0 + 4 * math.sin(x * .08 + TAU * u + i)) for x in np.linspace(0, c[0] - 10, 18)]
        s.line(pts, .7, (255, 255, 255), .45, add=True, blur=.3)
        t = (u + rr.random()) % 1
        hx = (c[0] - 10) * t
        s.circle((hx, y0 + 4 * math.sin(hx * .08 + TAU * u + i)), 1.2, (255, 255, 255), math.sin(math.pi * t), add=True, blur=.3)
    wing_fire(s, "fly", img, c, h, (.5, .5), u, size=.9, seed=55)
    s.sprite(img, c, h, rim=(255, 230, 190), rim_a=1)

    def path(t, r):   # feathers blown past from behind
        return (-10 + (WU + 20) * t, r.uniform(10, 90) + 6 * math.sin(TAU * t + r.random() * 6))

    def draw(x, y, t, i, r):
        feather(s, (x, y), 6, 10 + 30 * math.sin(TAU * t + i), a=math.sin(math.pi * t) * .9, glow=False)
    s.stream(561, 7, u, path, draw)


def thermal(s, u):
    """Thermal: the heat off everything that's burning goes up in a column, and he rides it higher."""
    s.vgrad([(0, (20, 12, 30)), (.5, (70, 30, 40)), (.8, (160, 70, 40)), (1, (60, 20, 16))])
    skyline(s, 570, 100, 10, 28, (26, 12, 16), edge=(255, 140, 70), win=.3)
    for i, x in enumerate((30, 52, 78, 102)):   # burning below
        burning(s, x, 100, 30, u, seed=570 + i, n=3, size=1.2)
    s.poly([(36, 100), (94, 100), (84, 0), (48, 0)], (255, 140, 60), .12 + .03 * osc(u, 1), add=True, blur=4)   # the column of rising heat
    for i in range(24):   # heat swirls rising (loop)
        rr = random.Random(580 + i); t = (u + rr.random()) % 1
        y = 100 - 104 * t; x = 66 + (16 - 6 * t) * math.sin(TAU * (t * 2 + rr.random()))
        s.circle((x, y), .7, GOLD, math.sin(math.pi * t) * .9, add=True, blur=.3)
    for i in range(3):
        t = (u + i / 3) % 1
        s.ring((66, 96 - 80 * t), 16 - 6 * t, .5, (255, 200, 140), .5 * math.sin(math.pi * t), add=True, squash=.3)
    img = rh("fly"); c, h = (66, 32 + 1.2 * osc(u, 1)), 50
    wing_fire(s, "fly", img, c, h, (.5, .5), u, size=1.2, seed=57)
    s.sprite(img, c, h, rim=(255, 190, 110), rim_a=1)
    haze(s, 50, 100, .6, u)
    for i in range(3):   # feathers lifted up with him
        t = (u + i / 3) % 1
        feather(s, (46 + i * 18 + 4 * math.sin(TAU * t + i), 90 - 70 * t), 6, -90 + 20 * math.sin(TAU * t + i), a=math.sin(math.pi * t))


def threat_assessment(s, u):
    """Threat Assessment: the watch reads every threat on the field at once, totals it up and he braces behind a guard of fire."""
    s.vgrad([(0, (6, 8, 12)), (1, (14, 16, 20))])
    for i in range(4):
        s.line([(0, 20 + i * 20), (WU, 20 + i * 20)], .2, (60, 120, 100), .4)
    targets = [(84, 54, 26, "C"), (104, 60, 34, "B"), (124, 52, 22, "D")]
    for i, (x, y, h, l) in enumerate(targets):
        shade(s, x, y + 30, h, a=.8)
        k = max(0, math.cos(TAU * (u - i / 3))) ** 3
        reticle(s, (x, y + 30 - h * .6), 5 + 2 * k, 60 * u, a=.4 + .5 * k)
        badge(s, (x, y + 30 - h - 6), l, 3.4, a=.6 + .4 * k)
        s.line([(40, 50), (x, y + 30 - h * .6)], .3, HUD, .25 + .5 * k, add=True)
    wc = (36, 50)
    watch(s, wc, 16, u)
    s.text("ΣTHREAT", (wc[0], wc[1] - 5), 4.2, HUD, .9, font="consola.ttf")
    s.text("8", (wc[0], wc[1] + 5), 11 + .5 * osc(u, 1), HUD, 1, font="impact.ttf")
    s.ring(wc, 22 + 2 * osc(u, 1), 2.4, (255, 150, 60), .5, add=True, blur=1)   # the guard of fire it buys him
    for i in range(16):
        an = TAU * (i / 16) + .1 * osc(u, 1)
        s.flame((wc[0] + math.cos(an) * 24, wc[1] + math.sin(an) * 24), 5 + 1.5 * osc(u, 1, i), 1.8, math.degrees(an), u, i, a=.7, glow=False)
    s.text("BLOCK", (wc[0], 84), 6, (255, 220, 170), .8, font="impact.ttf")


def threat_check(s, u):
    """Threat Check: one quick look at the watch: the biggest thing on the field, its tier, and the cards to deal with it."""
    s.vgrad([(0, (10, 10, 16)), (1, (20, 16, 22))])
    s.radial((90, 50), 60, (80, 40, 100), .3)
    shade(s, 96, 100, 80, lean=-.08)
    wc = (40, 56)
    watch(s, wc, 22, u)
    for i in range(6):   # the tier needle sweeps up and holds on C
        an = math.radians(200 + i * 28)
        p = (wc[0] + math.cos(an) * 15, wc[1] + math.sin(an) * 15)
        s.text(TIERS[i], p, 4.4, TIER_COL[TIERS[i]], .55 if TIERS[i] != "C" else 1, font="impact.ttf")
    nd = math.radians(200 + 3 * 28 + 4 * osc(u, 2))
    s.line([wc, (wc[0] + math.cos(nd) * 11, wc[1] + math.sin(nd) * 11)], .7, HUD, 1, add=True)
    s.circle(wc, 1.4, HUD, 1, add=True)
    s.line([(wc[0] + 22, wc[1] - 8), (86, 34)], .4, HUD, .7, add=True)
    badge(s, (100, 30), "C", 8 + .4 * osc(u, 2))
    for i in range(2):   # two cards, drawn
        t = (u + i / 2) % 1
        p = (40 + (i * 14 - 7) + 6 * t * (1 if i else -1), 96 - 14 * ease(t))
        card_rect(s, p, 9, 12, (i * 2 - 1) * 10, a=math.sin(math.pi * t))
    s.ring(wc, 28, 1.2, (255, 160, 70), .3 + .1 * osc(u, 1), add=True, blur=.6)


def threat_scanner(s, u):
    """Threat Scanner: the watch's radar sweeps the field; everything C-tier or worse that it passes catches fire."""
    s.vgrad([(0, (2, 8, 8)), (1, (6, 14, 14))])
    c, R = (66, 52), 44
    s.circle(c, R, (4, 18, 16), .9)
    for r in (12, 24, 36, 44):
        s.ring(c, r, .3, (60, 200, 150), .45, add=True)
    s.line([(c[0] - R, c[1]), (c[0] + R, c[1])], .25, (60, 200, 150), .35, add=True)
    s.line([(c[0], c[1] - R), (c[0], c[1] + R)], .25, (60, 200, 150), .35, add=True)
    sw = TAU * u   # the sweep (one turn per loop) with its fading wedge
    for q in range(14):
        a0 = sw - q * .05
        s.line([c, (c[0] + math.cos(a0) * R, c[1] + math.sin(a0) * R)], 1.2, (90, 255, 180), .35 * (1 - q / 14), add=True, blur=.4)
    blips = [(.6, 20, "F"), (1.4, 34, "C"), (2.3, 26, "B"), (3.3, 38, "E"), (4.2, 18, "A"), (5.3, 30, "D")]
    for i, (an, d, l) in enumerate(blips):
        p = (c[0] + math.cos(an) * d, c[1] + math.sin(an) * d)
        since = ((sw - an) / TAU) % 1   # 0 right as the sweep passes
        k = (1 - since) ** 2
        hot = TIERS.index(l) >= TIERS.index("C")
        col = TIER_COL[l]
        s.circle(p, 1.4, col, .4 + .6 * k, add=True)
        s.glow(p, 5, col, .5 * k)
        s.text(l, (p[0] + 4, p[1] - 3), 3.6, col, .3 + .7 * k, font="impact.ttf")
        if hot:
            s.flame((p[0], p[1] + 1), 6 * (.4 + .6 * k), 1.8, -90, u, i, a=.5 + .5 * k, glow=True, sway=.2)
    s.ring(c, R + 1.2, 1.6, GOLD, .8, add=True)   # gold bezel: it's the watch
    s.text("C+ = BURN", (110, 92), 5, (255, 170, 90), .85, font="consola.ttf")


def wingspan(s, u):
    """Wingspan: his wings spread twice as wide as they've ever gone; two pairs of fire across the whole sky."""
    s.vgrad([(0, (16, 8, 22)), (.6, (90, 30, 40)), (1, (30, 12, 16))])
    c, h = (66, 52 + .6 * osc(u, 1)), 70
    s.glow(c, 90, (255, 120, 50), .8)
    big = rh("fly", only={"wing_2", "Wing_1"}, move={"wing_2": (-40, -10), "Wing_1": (40, -10)})
    s.sprite(big, (c[0], c[1] - 4 + .6 * osc(u, 1, .5)), h * 1.3, a=.55 + .08 * osc(u, 2), rim=(255, 200, 120), rim_a=1, shadow=False)   # the doubled pair, echo of fire
    img = rh("fly")
    wing_fire(s, "fly", img, c, h, (.5, .5), u, size=1.3, seed=59)
    s.sprite(img, c, h, rim=(255, 190, 110), rim_a=1)
    for side in (-1, 1):   # span marks out to the edges: x2
        s.line([(c[0] + side * 10, 92), (c[0] + side * 62, 92)], .5, GOLD, .7, add=True)
        s.line([(c[0] + side * 62, 89), (c[0] + side * 62, 95)], .5, GOLD, .7, add=True)
    s.text("x2", (c[0], 92), 8 + .5 * osc(u, 2), (255, 236, 200), .95, stroke=(90, 20, 10), sw=.8)
    for i in range(6):
        t = (u + i / 6) % 1
        p = (c[0] + (i % 2 * 2 - 1) * (20 + 50 * t), c[1] - 20 + 30 * t)
        feather(s, p, 7, 90 * (i % 2 * 2 - 1) + 40 * t, a=math.sin(math.pi * t), glow=False)
    s.embers(591, 26, u, (0, 10, WU, 100), rise=36)


BATCH4 = ["ankokus_shadow", "crack_the_gem", "gem_smash", "hawks_eye", "hold_the_flame", "koujis_lesson", "mark_the_weak_spot",
          "masters_eye", "meditation", "order_of_the_aviators", "phoenix_embers", "scan_strike", "shared_skies", "stormfront",
          "sunpo_gem", "tailwind", "thermal", "threat_assessment", "threat_check", "threat_scanner", "wingspan"]


def _hex_dome(s, c, r, u, col, a):
    """Kouji's Barrier: a dome of hexagons (same look as the Kouji's Barrier relic)."""
    s.radial(c, r, col, .18 * a, squash=.9)
    s.ring(c, r, 1.6, (200, 235, 255), .8 * a, add=True, a0=180, a1=360, blur=.4)
    hr = r / 6
    for row in range(-6, 1):
        for q in range(-7, 8):
            hx = c[0] + q * hr * 1.75 + (row % 2) * hr * .875
            hy = c[1] + row * hr * 1.5
            if math.hypot(hx - c[0], hy - c[1]) > r - hr * .6: continue
            shine = .25 + .35 * max(0, osc(u, 1, (q * .07 + row * .11)))
            pts = [(hx + hr * .9 * math.cos(math.radians(30 + 60 * k)), hy + hr * .9 * math.sin(math.radians(30 + 60 * k))) for k in range(7)]
            s.line(pts, .45, (190, 230, 255), shine * a, add=True)


def kouji_shield(s, u):
    """Kouji, Shield!: Kouji lands wings-out in front of you and the hex barrier slams down; shots splash off it."""
    s.vgrad([(0, (18, 22, 40)), (.7, (34, 30, 48)), (.71, (26, 22, 30)), (1, (14, 12, 18))])
    c = (66, 80)
    s.glow((66, 56), 60, (120, 190, 255), .55)
    _hex_dome(s, c, 52, u, (110, 180, 255), 1.0)
    s.sprite(kouji("front"), (66, 82 + .6 * osc(u, 1)), 52, anchor=(.5, 1), rim=(170, 220, 255), rim_a=.9)
    for j in range(4):   # shots hitting the dome and splashing
        rr = random.Random(140 + j); t = (u + j / 4) % 1
        ang = math.radians(rr.uniform(200, 340)); hit = (c[0] + 52 * math.cos(ang), c[1] + 52 * math.sin(ang))
        if t < .45:
            k = t / .45; d = 40 * (1 - k)
            p = (hit[0] + d * math.cos(ang), hit[1] + d * math.sin(ang))
            s.line([(p[0] + 6 * math.cos(ang), p[1] + 6 * math.sin(ang)), p], 1.1, (230, 200, 200), .8)
        else:
            k = (t - .45) / .55
            s.glow(hit, 4 + 8 * k, (170, 220, 255), 1 - k)
            s.ring(hit, 2 + 6 * k, .6, (220, 245, 255), 1 - k, add=True)
    s.embers(141, 14, u, (10, 10, 122, 100), col=(170, 220, 255), rise=18)


def koujis_perch(s, u=0.0):
    """Kouji's Perch (event): a small white bird glaring down from a broken lamp post at dusk."""
    s.vgrad([(0, (40, 46, 90)), (.5, (200, 110, 90)), (.72, (240, 160, 100)), (.73, (40, 34, 40)), (1, (20, 16, 22))])
    skyline(s, 9, 73, 8, 26, (30, 26, 36))
    s.glow((104, 60), 40, (255, 190, 120), .5)
    s.poly([(58, 100), (62, 100), (61.2, 40), (58.8, 40)], (50, 50, 56), outline=(14, 12, 16), ow=.6)   # bent lamp post
    s.poly([(58.8, 40), (61.2, 40), (78, 31), (77, 29.6)], (50, 50, 56), outline=(14, 12, 16), ow=.6)
    s.poly([(74, 31), (82, 31), (80, 35), (76, 35)], (70, 70, 76), outline=(14, 12, 16), ow=.5)         # cracked lamp
    s.line([(77, 33), (78.5, 34.5), (77.5, 35)], .3, (20, 20, 24))
    s.sprite(kouji("side"), (72, 30.6), 24, flip=True, anchor=(.5, 1), rim=(255, 200, 150), rim_a=.45, shadow=False)
    s.embers(9, 10, u, (10, 10, 122, 100), col=(255, 210, 160), rise=10)


CARDS = {
    "kouji_shield": kouji_shield,
    "koujis_tip": koujis_tip, "deep_focus": deep_focus, "steady_breath": steady_breath, "final_gem": final_gem,
    "stare_down": stare_down, "full_scan": full_scan, "phoenix_rebirth": phoenix_rebirth, "talon_flurry": talon_flurry,
    "blaze_net": blaze_net, "rallying_flame": rallying_flame, "gathering_blast": gathering_blast, "everburn": everburn,
    "pick_your_moment": pick_your_moment, "lift_off": lift_off,
}
CARDS.update({n: globals()[n] for n in BATCH1})
CARDS.update({n: globals()[n] for n in BATCH2})
CARDS.update({n: globals()[n] for n in BATCH3})
CARDS.update({n: globals()[n] for n in BATCH4})


def render(name, w, h, u=0.0, ss=2):
    s = Sc(w, h, ss=ss, seed=hash(name) & 0xFFFF)
    CARDS[name](s, u)
    return s.finish(seed=int(u * 1000))


def frames(name, w=250, h=190, n=FRAMES):
    return [render(name, w, h, f / n) for f in range(n)]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    names = [a for a in args if a in CARDS] or list(CARDS)
    out = os.path.join(HERE, "out", "scene"); os.makedirs(out, exist_ok=True)
    preview = "--preview" in sys.argv
    big_dir = os.path.join(ROOT, "card_portraits", "big")
    for n in names:
        fr = frames(n)
        big = render(n, 1000, 760, 0.0, ss=1)
        if preview:
            big.save(os.path.join(out, n + "_big.png"))
            fr[0].save(os.path.join(out, n + ".gif"), save_all=True, append_images=fr[1:], duration=1000 // FPS, loop=0)
        else:
            sheet = Image.new("RGBA", (250, 190 * len(fr)))
            for i, f in enumerate(fr):
                sheet.paste(f, (0, i * 190))
            sheet.save(os.path.join(ROOT, "card_anim", n + ".png"), optimize=True)
            fr[0].save(os.path.join(ROOT, "card_portraits", n + ".png"))
            big.save(os.path.join(big_dir, n + ".png"))
        print("done", n, flush=True)
    if "--sheet" in sys.argv:
        p = sys.argv[sys.argv.index("--sheet") + 1]
        cols = 4; W, H = 500, 380
        im = Image.new("RGB", (cols * W, ((len(names) + cols - 1) // cols) * H), (20, 20, 20))
        for i, n in enumerate(names):
            t = Image.open(os.path.join(out, n + "_big.png")).resize((W, H), Image.LANCZOS)
            im.paste(t.convert("RGB"), ((i % cols) * W, (i // cols) * H))
        im.save(p)


if __name__ == "__main__":
    main()
