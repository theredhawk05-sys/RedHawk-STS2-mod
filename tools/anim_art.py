"""Hover animation for the code-drawn card art (follows the image-animation rules).

Nothing is redrawn: gen_art's own drawing calls are recorded as separate layers (each flame, ember, glow, ring, star,
wing is its own real layer, grouped the way it was drawn) and then moved with independent, phase-shifted transforms
around their natural pivots (flame base, wing shoulder, ring centre ...). Every motion is zero at u=0, so frame 0 is the
static art and the loop closes cleanly. Sizes follow the rules: body 0.1-0.5% of height, flames/wings a few degrees.

    python tools/anim_art.py            # all cards -> images/card_anim/<name>.png (vertical sheet, FRAMES frames) + static art
    python tools/anim_art.py fireball   # one card, plus a preview GIF in tools/out/
"""
import math, os, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_art

FRAMES = 12
FPS = 10
W, H = 250, 190
TAU = 2 * math.pi


def g(u, ph, harm=1):
    """Periodic wiggle that is exactly 0 at u=0 for any phase."""
    return math.sin(TAU * harm * u + ph) - math.sin(ph)


class RecCv(gen_art.Cv):
    """Cv that keeps every primitive as its own cropped layer instead of flattening it."""

    def __init__(self, w, h, bg=None, seed=0):
        self._on = False
        super().__init__(w, h, bg=bg, seed=seed)
        self.base = self.im
        self.im = self.layer()
        self.items, self.ctx, self.gid = [], None, 0
        self._on = True

    # ---- grouping
    def begin(self, kind, pivot, each=False, **info):
        self.gid += 1
        self.ctx = dict(kind=kind, pivot=pivot, each=each, gid=self.gid, n=0, **info)

    def end(self):
        self.ctx = None

    def _push(self, kind, pivot):
        im = self.im
        box = im.getchannel("A").getbbox()
        self.im = self.layer()
        if box is None:
            return
        c = self.ctx
        if c is not None:
            if c["each"]:
                self.gid += 1; gid = self.gid
            else:
                gid = c["gid"]
            it = dict(kind=c["kind"], pivot=c["pivot"], gid=gid, idx=c["n"], info=c)
            c["n"] += 1
        else:
            self.gid += 1
            it = dict(kind=kind, pivot=(66, 50) if kind == "shape" else pivot, gid=self.gid, idx=0, info={})
        it["im"] = im.crop(box).convert("RGBa")
        it["box"] = box
        self.items.append(it)

    def _centroid(self, pts):
        return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))

    def glow(self, c, r, col, a=150):
        super().glow(c, r, col, a); self._push("glow", c)

    def poly(self, pts, col, dark=1.0):
        super().poly(pts, col, dark); self._push("shape", self._centroid(pts))

    def line(self, a, b, w, col, dark=1.2):
        super().line(a, b, w, col, dark); self._push("shape", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2))

    def circle(self, c, r, col, dark=0):
        super().circle(c, r, col, dark); self._push("shape", c)

    def ring(self, c, r, w, col, a0=0, a1=360, squash=1.0, dark=1.0):
        super().ring(c, r, w, col, a0, a1, squash, dark); self._push("ring", c)


# ---- wrap gen_art's helpers so their primitives come back grouped
def _wrap(name, begin):
    orig = getattr(gen_art, name)

    def f(cv, *a, **k):
        if not isinstance(cv, RecCv):
            return orig(cv, *a, **k)
        begin(cv, *a, **k)
        try:
            return orig(cv, *a, **k)
        finally:
            if name == "wings":
                cv._push("shape", cv.ctx["pivot"])
            cv.end()
    f.__wrapped__ = orig
    return f


def _install():
    if getattr(gen_art, "_anim_installed", False):
        return
    gen_art._anim_installed = True
    gen_art.flame = _wrap("flame", lambda cv, c, h, w, ang=-math.pi / 2, seed=0, layers=True: cv.begin("flame", c, ang=ang))
    gen_art.spark_star = _wrap("spark_star", lambda cv, c, ln, sh, ang, col, dark=True: cv.begin("star", c))
    gen_art.feather_wing = _wrap("feather_wing", lambda cv, root, side, length, rot0, n=6, seed=0, cols=None: cv.begin("wing", root, side=side))
    gen_art.embers = _wrap("embers", lambda cv, rnd, n, box, rmax=1.6: cv.begin("ember", (0, 0), each=True))
    gen_art.wavy = _wrap("wavy", lambda cv, p0, p1, *a, **k: cv.begin("wave", p0))
    gen_art.ball = _wrap("ball", lambda cv, c, r, seed=0: cv.begin("blob", c))
    gen_art.wings = _wrap("wings", lambda cv, name, cx, cy, width: cv.begin("wings", (cx, cy)))


# ---- motion: returns (rotation rad, 2x2 scale matrix, translate in units, alpha) for one layer at loop position u
def _axis_scale(ang, sa, sp):
    c, s = math.cos(ang), math.sin(ang)
    R = np.array([[c, -s], [s, c]])
    return R @ np.diag([sa, sp]) @ R.T


def motion(it, u):
    kind, i, gid, info = it["kind"], it["idx"], it["gid"], it["info"]
    ph = gid * 1.7
    I = np.eye(2)
    if kind == "glow":
        # alpha only: scaling a blurred glow exposes the faint edge of its crop
        return 0.0, I, (0, 0), 1 + 0.28 * min(0.0, g(u, ph + 1.0))
    if kind == "flame":
        lag = i * 0.28
        rot = math.radians(3.0 + 0.5 * i) * g(u, ph - lag)
        sa = 1 + 0.045 * g(u, ph * 1.3 - lag, 2)          # flicker along the flame
        sp = 1 - 0.02 * g(u, ph * 1.3 - lag, 2)
        return rot, _axis_scale(info.get("ang", -math.pi / 2), sa, sp), (0, 0), 1.0
    if kind == "ember":
        return 0.0, I, (1.0 * g(u, ph), -1.4 * g(u, ph + 1.3)), 1 + 0.5 * min(0.0, g(u, ph * 2.1, 2))
    if kind == "star":
        return math.radians(4.0) * g(u, ph), I * (1 + 0.05 * g(u, ph, 2)), (0, 0), 1.0
    if kind == "wing":
        return math.radians(2.4) * info.get("side", 1) * g(u, ph - i * 0.05), I, (0, 0), 1.0
    if kind == "wings":
        return math.radians(1.2) * g(u, ph), I * (1 + 0.006 * g(u, ph, 2)), (0, 0.5 * g(u, ph)), 1.0
    if kind == "ring":
        return math.radians(1.6) * g(u, ph), I * (1 + 0.012 * g(u, ph, 2)), (0, 0), 1.0
    if kind == "wave":
        return 0.0, I, (0.9 * g(u, ph), 0.0), 1.0
    if kind == "blob":
        return 0.0, I * (1 + 0.025 * g(u, ph)), (0, -0.4 * g(u, ph)), 1.0
    # plain shapes = the card's main subject: they all share one phase and one pivot so connected parts never separate
    return math.radians(0.5) * g(u, 0.0), I, (0.0, 0.6 * g(u, 0.5)), 1.0


def _is_identity(rot, L, t, a):
    return rot == 0.0 and np.allclose(L, np.eye(2)) and t == (0, 0) and a == 1.0


def render_frames(name, frames=FRAMES, w=W, h=H):
    _install()
    top, bot = gen_art.BG[name]
    cv = RecCv(w, h, bg=(top, bot), seed=gen_art.zlib.crc32(name.encode()) & 0xFFFF)
    gen_art.CARDS[name][1](cv)
    k = cv.k
    out = []
    for f in range(frames):
        u = f / frames
        canvas = cv.base.copy()
        for it in cv.items:
            rot, S, tr, alpha = motion(it, u)
            tile, (x0, y0, x1, y1) = it["im"], it["box"]
            if _is_identity(rot, S, tr, alpha):
                canvas.alpha_composite(tile.convert("RGBA"), (x0, y0))
                continue
            c, s = math.cos(rot), math.sin(rot)
            L = np.array([[c, -s], [s, c]]) @ S                     # forward linear map
            Minv = np.linalg.inv(L)
            pv = np.array([it["pivot"][0] * k, it["pivot"][1] * k])
            T = np.array([tr[0] * k, tr[1] * k])
            corners = np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], float)
            moved = (corners - pv) @ L.T + pv + T
            dx0, dy0 = int(math.floor(moved[:, 0].min())) - 1, int(math.floor(moved[:, 1].min())) - 1
            dx1, dy1 = int(math.ceil(moved[:, 0].max())) + 1, int(math.ceil(moved[:, 1].max())) + 1
            cx0, cy0, cx1, cy1 = max(dx0, 0), max(dy0, 0), min(dx1, canvas.width), min(dy1, canvas.height)
            if cx1 <= cx0 or cy1 <= cy0:
                continue
            d0 = np.array([cx0, cy0], float)
            off = Minv @ (d0 - pv - T) + pv - np.array([x0, y0])    # source-local coordinates of the region's origin
            data = (Minv[0, 0], Minv[0, 1], off[0], Minv[1, 0], Minv[1, 1], off[1])
            t = tile.transform((cx1 - cx0, cy1 - cy0), Image.AFFINE, data, resample=Image.BICUBIC).convert("RGBA")
            if alpha < 1.0:
                a = t.getchannel("A").point(lambda v: int(v * alpha + .5))
                t.putalpha(a)
            canvas.alpha_composite(t, (cx0, cy0))
        out.append(canvas.resize((w, h), Image.LANCZOS))
    return out


def sheet(frames):
    sh = Image.new("RGBA", (frames[0].width, frames[0].height * len(frames)))
    for i, fr in enumerate(frames):
        sh.paste(fr, (0, i * fr.height))
    return sh


def main():
    names = [a for a in sys.argv[1:] if not a.startswith("--")] or list(gen_art.CARDS)
    root = os.path.join(gen_art.ROOT, "card_anim")
    os.makedirs(root, exist_ok=True)
    os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), "out"), exist_ok=True)
    import scene_art   # book-moment cards: run tools/scene_art.py instead
    for n in names:
        if n in scene_art.CARDS:
            print("skip", n, "(scene_art.py)"); continue
        fr = render_frames(n)
        sheet(fr).save(os.path.join(root, n + ".png"), optimize=True)
        fr[0].save(os.path.join(gen_art.ROOT, "card_portraits", n + ".png"))   # static art == frame 0
        gen_art.make_card(n, 1000, 760).save(os.path.join(gen_art.ROOT, "card_portraits", "big", n + ".png"))
        if len(names) <= 3:
            gp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", n + "_hover.gif")
            fr[0].save(gp, save_all=True, append_images=fr[1:], duration=1000 // FPS, loop=0)
        print("done", n, flush=True)


if __name__ == "__main__":
    main()
