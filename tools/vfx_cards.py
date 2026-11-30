"""Per-card VFX previews: one GIF per RedHawk card, grouped into families with per-card params so no two look alike.
Same vault rules as vfx_fireball.py / vfx_more.py: hard-cut flash, full size on frame 1, white-hot core with colour at
the edge, dark copy under bright strokes, every layer dies at its own time, nothing symmetric, red only as flame/glow.

Draw order per frame (ported 1:1 to RedHawkVfx.cs): bodies -> DARK copies -> GLOW (blurred) -> BRIGHT -> TOP (flashes).
Shots leave PALM at frame CH (= 0.25 s at 20 fps, the body's ShotRules.Release).
Outputs tools/out/cards/<Card>.gif and tools/out/cards/index.html.
Usage: python vfx_cards.py [Card ...]   (no args = all cards)"""
import math, random, os, sys, json, re
from PIL import Image, ImageDraw, ImageFilter
from vfx_fireball import W, H, S, layer, lerp, clamp, ease_out, ease_in
from vfx_more import base, body, impact_frame, HERO, FOE

FPS = 20
CH = 5                      # release frame: 5 / 20 fps = 0.25 s
PALM = (110, 190)           # mapped onto the real hand in game (HandShot.HandPosition)
ALLY = (40, 182)            # co-op teammate stand-in
HITP = (FOE[0] - 14, FOE[1] - 5)
DARK = (20, 6, 6); RED = (217, 56, 30); ORANGE = (240, 115, 30); GOLD = (255, 200, 90); WHITE = (255, 250, 232)
STEEL = (215, 220, 235)     # enemy strike / neutral light (never red)

def P(pts): return [(x * S, y * S) for x, y in pts]
def A(col, a): return (col[0], col[1], col[2], int(clamp(a) * 255))

class Cv:
    def __init__(s):
        s.L = {k: layer() for k in ("dark", "glow", "bright", "top")}
        s.d = {k: ImageDraw.Draw(v) for k, v in s.L.items()}
        s.hero = dict(c=HERO, shove=0, alpha=255); s.foe = dict(c=FOE, shove=0, alpha=255)
        s.ally = None; s.override = None; s.blur = 7
    # ---- primitives (each mirrors a C# helper)
    def circ(s, k, c, r, col): s.d[k].ellipse([(c[0] - r) * S, (c[1] - r) * S, (c[0] + r) * S, (c[1] + r) * S], fill=col)
    def poly(s, k, pts, col): s.d[k].polygon(P(pts), fill=col)
    def line(s, k, pts, w, col): s.d[k].line(P(pts), fill=col, width=max(1, int(w * S)), joint="curve")
    def tear_pts(s, c, r, tail, ang, wob, seed):
        rnd = random.Random(seed); n = 18
        head = [(math.cos(-math.pi / 2 + math.pi * i / n) * r, math.sin(-math.pi / 2 + math.pi * i / n) * r * (1 + .08 * math.sin(i + seed))) for i in range(n + 1)]
        bot = [(-tail * q, r * (1 - q) ** .8 * (1 + rnd.uniform(-.3, .3) * wob)) for q in (.2, .4, .6, .8)]
        top = [(-tail * q, -r * (1 - q) ** .8 * (1 + rnd.uniform(-.3, .3) * wob)) for q in (.8, .6, .4, .2)]
        ca, sa = math.cos(ang), math.sin(ang)
        return [(c[0] + x * ca - y * sa, c[1] + x * sa + y * ca) for x, y in head + bot + [(-tail, 0)] + top]
    def flame(s, c, r, tail, ang, seed=0, a=1.0, hot=True, edge=ORANGE):
        """A flame lick / comet: dark copy, glow, orange edge, gold mid, white core (core shrinks first)."""
        s.poly("dark", s.tear_pts(c, r * 1.3, tail * 1.05, ang, 1, seed), A(DARK, .8 * a))
        s.poly("glow", s.tear_pts(c, r * 1.5, tail, ang, 1, seed), A(RED, .8 * a))
        s.poly("bright", s.tear_pts(c, r, tail, ang, 1, seed), A(edge, a))
        s.poly("bright", s.tear_pts(c, r * .6, tail * .6, ang, 1, seed + 9), A(GOLD, a))
        if hot: s.poly("bright", s.tear_pts(c, r * .28, tail * .28, ang, .5, seed + 3), A(WHITE, a))
    def ball(s, c, r, a=1.0, shadow=False):
        s.circ("dark", c, r + 2.5, A(DARK, .85 * a)); s.circ("glow", c, r * 1.9, A(RED, .8 * a))
        if shadow:                                   # Ankoku: black heart, ember rim
            s.circ("bright", c, r, A(ORANGE, a)); s.circ("bright", c, r * .78, A((60, 14, 20), a)); s.circ("bright", c, r * .45, A((8, 2, 6), a))
        else:
            s.circ("bright", c, r, A(ORANGE, a)); s.circ("bright", c, r * .7, A(GOLD, a)); s.circ("bright", c, r * .38, A(WHITE, a))
    def ember(s, p, rr, a=1.0, col=(255, 175, 70)):
        s.circ("dark", p, rr + 1.1, A(DARK, .66 * a)); s.circ("bright", p, rr, A(col, a))
    def flash(s, c, r, col=(255, 252, 238)): s.circ("top", c, r, A(col, 1))
    def star(s, c, ln, sh, ang, k="bright", col=(255, 225, 140), dark=True):
        def pts(scale):
            out = []
            for i in range(8):
                a = ang + i * math.pi / 4 + (.07 if i % 2 else -.05); L = (ln if i % 2 == 0 else sh) * (1 + .12 * math.sin(i * 1.7)) * scale
                w = (5 if i % 2 == 0 else 3) * scale
                out.append([(c[0] + math.cos(a) * L, c[1] + math.sin(a) * L), (c[0] + math.cos(a + 1.57) * w, c[1] + math.sin(a + 1.57) * w), (c[0] + math.cos(a - 1.57) * w, c[1] + math.sin(a - 1.57) * w)])
            return out
        if dark:
            for t in pts(1.08): s.poly("dark", t, A(DARK, .9))
        for t in pts(1.0): s.poly(k, t, A(col, 1))
        for t in pts(.55): s.poly(k, t, A(WHITE, 1))
    def ring(s, c, r, w, col, squash=.78, k="bright"):
        s.d[k].ellipse([(c[0] - r) * S, (c[1] - r * squash) * S, (c[0] + r) * S, (c[1] + r * squash) * S], outline=col, width=max(1, int(w * S)))
    def crescent(s, c, r, thick, a0, a1, col, rot=0.0, k="bright", sq=.9):
        n = 26; o, i_ = [], []
        for i in range(n + 1):
            t = i / n; a = lerp(a0, a1, t) + rot; w = thick * math.sin(math.pi * t) ** .7 * (1 - .55 * t); rr = r * (1 + .012 * math.sin(i * 1.3))
            o.append((c[0] + math.cos(a) * (rr + w), c[1] + math.sin(a) * (rr + w) * sq)); i_.append((c[0] + math.cos(a) * (rr - w * .3), c[1] + math.sin(a) * (rr - w * .3) * sq))
        s.poly(k, o + i_[::-1], col)
    def arc_layers(s, c, r, a0, a1, k, life=(16, 12, 7), thick=(10, 7, 3), rot=0.0, sq=.9):
        """Layered crescent stroke (dark copy under each), each colour dies at its own frame."""
        for lf, col, th, off in zip(life, (RED, (255, 150, 45), (255, 240, 205)), thick, (0, 2.5, 4.5)):
            if k > lf: continue
            a = 1.0 if k < lf - 2 else .55
            s.crescent(c, r + off, th + 3, a0, a1, A(DARK, .85), rot, "dark", sq); s.crescent(c, r + off, th, a0, a1, A(col, a), rot, "bright", sq)
        if k <= life[0]: s.crescent(c, r, thick[0] + 4, a0, a1, A(RED, .75), rot, "glow", sq)
    def bolt(s, p0, p1, w, a=1.0):
        s.line("dark", [p0, p1], w + 5, A(DARK, .85 * a)); s.line("glow", [p0, p1], w * 2.2, A(RED, .8 * a))
        s.line("bright", [p0, p1], w, A(ORANGE, a)); s.line("bright", [p0, p1], w * .55, A(GOLD, a)); s.line("bright", [p0, p1], max(1, w * .22), A(WHITE, a))
    def gather(s, c, f, t, count=14, far=55, near=8, period=8, ysq=1.0):
        for i in range(count):
            ph = ((f + i * 2) % period) / period; a = i * 2.3
            dd = lerp(far + (i % 3) * 9, near, ease_in(ph)); x = c[0] + math.cos(a) * dd; y = c[1] + math.sin(a) * dd * ysq
            s.ember((x, y), lerp(2.4, .6, ph), t)
    def embers(s, c, k, life, count, rise, spread, fall=False):
        for i in range(count):
            if k > life - i or k < 0: continue
            p = k / life; x = c[0] + (i - count / 2) * spread / count * 2 + math.sin(k * .45 + i) * 5
            y = c[1] + (rise if fall else -rise) * (ease_in(p) if fall else ease_out(p)) - (i % 3) * 7
            s.ember((x, y), lerp(2.6, .5, p))
    def shards(s, c, k, n, reach, size, life0=7, spread=(-3.0, .36)):
        for i in range(n):
            life = life0 + (i * 5) % 9
            if k > life or k < 0: continue
            a = spread[0] + i * spread[1] + .3 * math.sin(i * 2); p = ease_out(k / life); dd = lerp(8, reach + (i % 5) * 14, p)
            x = c[0] + math.cos(a) * dd; y = c[1] + math.sin(a) * dd * .85 + 20 * p * p; sz = lerp(size, 1.5, k / life) * (1 + (i % 3) * .35)
            tri = [(x + math.cos(a) * sz * 2.4, y + math.sin(a) * sz * 2.4), (x + math.cos(a + 2.4) * sz, y + math.sin(a + 2.4) * sz), (x + math.cos(a - 2.4) * sz, y + math.sin(a - 2.4) * sz)]
            s.poly("bright", tri, A((255, max(90, 175 - i * 4), 50), 1))
    def hit(s, c, k, big=1.0, seed=1):
        """Standard impact: 2-frame flash, star burst, white ring, red ring, shards, embers."""
        if k <= 1: s.flash(c, 46 * big)
        if k <= 4: s.star(c, 62 * big, 34 * big, .35 + seed * .2)
        if k <= 7: s.ring((c[0], c[1] + 40), lerp(20, 90 * big, ease_out(k / 7)), 3, A((255, 245, 220), 1))
        if k <= 11: s.ring((c[0] + 4, c[1] + 40), lerp(18, 120 * big, ease_out(k / 11)), lerp(7, 2, k / 11), A(RED, .9), k="glow")
        s.shards(c, k, int(10 * big), 60 * big, 6 * big)
        s.embers((c[0], c[1] + 10), k, 16, 9, 60, 50)
    def licks(s, c, f, n=6, size=10, height=60, width=40, a=1.0, seed=0):
        """Looping flame licks rising from a base line, each on its own life."""
        for i in range(n):
            life = 8 + (i * 5 + seed) % 7; ph = ((f + i * 3 + seed) % life) / life
            x = c[0] - width / 2 + i * width / max(1, n - 1) + math.sin(f * .6 + i) * 3; y = c[1] - height * ph * (.7 + .1 * (i % 3))
            sz = lerp(size, 2, ph); s.flame((x, y), sz, sz * 3, -math.pi / 2 + .15 * math.sin(i + f * .3), seed=i + seed, a=a)
    def compose(s):
        if s.override is not None: return s.override.resize((W, H), Image.LANCZOS).convert("RGB")
        out = base()
        if s.ally: out = Image.alpha_composite(out, body(s.ally["c"], s.ally.get("shove", 0), s.ally.get("alpha", 255), col=(46, 44, 56)))
        for b in (s.hero, s.foe):
            if b["alpha"] > 0: out = Image.alpha_composite(out, body(b["c"], b["shove"], b["alpha"]))
        out = Image.alpha_composite(out, s.L["dark"])
        out = Image.alpha_composite(out, s.L["glow"].filter(ImageFilter.GaussianBlur(s.blur * S)))
        out = Image.alpha_composite(out, s.L["bright"]); out = Image.alpha_composite(out, s.L["top"])
        return out.resize((W, H), Image.LANCZOS).convert("RGB")

def charge(cv, f, size=1.0, c=PALM):
    """Palm charge before release: embers pulled in, small ball grows (shots only)."""
    if f >= CH: return
    t = (f + 1) / CH
    cv.gather(c, f, t, 10, 40 * size, 6, 6)
    cv.ball(c, lerp(2, 6 * size, t))

def path(t, p0, p1, arc=0.0):
    x = lerp(p0[0], p1[0], t); y = lerp(p0[1], p1[1], t) - arc * math.sin(math.pi * t) * 90
    return (x, y)

# =================================================================== FAMILIES
def f_fireball(f, cv, p):
    r = p.get("r", 1.0); T = p.get("travel", 6); Hf = CH + T; arc = p.get("arc", 0.0); sh = p.get("shadow", False)
    charge(cv, f, r)
    if CH <= f < Hf:
        t = (f - CH) / T; pos = path(ease_in(t) if not arc else t, PALM, HITP, arc)
        prev = path(max(0, t - .1), PALM, HITP, arc); ang = math.atan2(pos[1] - prev[1], pos[0] - prev[0]) if t > 0 else -.08
        if f == CH: cv.flash(PALM, 16 * r)                                     # release pop at the hand
        cv.flame(pos, 9 * r, 70 * r, ang, seed=2)
        if sh: cv.ball(pos, 9 * r, shadow=True)
        if p.get("simmer"):                                                     # Simmer: two slow rings tighten on the ball
            for j in range(2): cv.ring(pos, lerp(34, 14, t) + j * 8, 2, A(GOLD, .9))
        if p.get("smoke"):
            for j in range(4): cv.ember((pos[0] - 18 - j * 14, pos[1] + math.sin(f + j) * 4), 3 - j * .5, .6, (120, 90, 80))
    k = f - Hf
    if k >= 0:
        if p.get("impact") and k <= 1: cv.override = impact_frame(HITP, 0, 3); return
        cv.foe["shove"] = 10 * r * ease_out(clamp(k / 4)) if k < 10 else 0
        cv.hit(HITP, k, p.get("big", r), seed=2)
        if sh and k <= 10:                                                      # shadow: dark tendrils cling to the foe
            for j in range(5):
                a = -2.6 + j * 1.1; ln = 50 * ease_out(clamp(k / 3)) * (1 - k / 12)
                cv.line("dark", [HITP, (HITP[0] + math.cos(a) * ln, HITP[1] + math.sin(a) * ln)], 7, A((10, 2, 8), .95))
        if p.get("split") and 2 <= k <= 10:                                      # splits to the other enemies
            for j, dy in enumerate((-60, 55)):
                t2 = (k - 2) / 8; cv.flame((HITP[0] + 70 * t2, HITP[1] + dy * t2), 6, 40, math.atan2(dy, 70), seed=j)
    return 6 + Hf + 14

def f_volley(f, cv, p):
    n = p["n"]; gap = p.get("gap", 2); T = p.get("travel", 5); sz = p.get("size", .5); arc = p.get("arc", 0)
    if p.get("orbit") and f < CH:                                               # orbs circle the palm before release
        for j in range(n):
            a = f * .9 + j * 2 * math.pi / n; cv.ball((PALM[0] + math.cos(a) * 16, PALM[1] + math.sin(a) * 10), 4.5 * sz / .7)
    else:
        charge(cv, f, sz + .3)
    last = 0
    for j in range(n):
        f0 = CH + j * gap; t = (f - f0) / T; tgt = (HITP[0] + ((j * 37) % 30 - 15) * p.get("scatter", 1), HITP[1] + ((j * 23) % 40 - 20) * p.get("scatter", 1))
        if 0 <= t < 1:
            pos = path(t, PALM, tgt, arc * (1 + (j % 3) * .3)); prev = path(max(0, t - .12), PALM, tgt, arc * (1 + (j % 3) * .3))
            if f == f0: cv.flash(PALM, 9)
            cv.flame(pos, 8 * sz, 55 * sz, math.atan2(pos[1] - prev[1], pos[0] - prev[0] + 1e-3), seed=j)
        k = f - f0 - T
        if 0 <= k <= 6:
            if k <= 1: cv.flash(tgt, 22 * sz + 8)
            cv.star(tgt, 36 * sz + 16, 20 * sz + 9, j * .7)
            cv.shards(tgt, k, 4, 30, 4)
        last = f0 + T
    if p.get("wild"):                                                           # Wildfire: burn jumps to the sides
        k = f - last
        if 1 <= k <= 10:
            for j, dy in enumerate((-70, 60)):
                t2 = (k - 1) / 9; cv.flame((HITP[0] + 50 * t2 + 10, HITP[1] + dy * t2), 7, 46, math.atan2(dy, 50), seed=j + 4)
    k = f - last
    if 0 <= k: cv.foe["shove"] = 6 * ease_out(clamp(k / 3)) if k < 8 else 0
    cv.embers((HITP[0], HITP[1] + 20), f - last, 16, 8, 55, 60)
    return last + 18

def f_beam(f, cv, p):
    charge(cv, f, .8)
    k = f - CH; Lf = p.get("life", 10)
    if p.get("tracer"):                                                         # Bullet Burn: tracers stop at the intercept line and hang
        stop = (PALM[0] + 80, PALM[1] - 12)
        for j in range(4):
            kk = k - j * 2
            if 0 <= kk <= 2:
                t = kk / 2; p0 = path(max(0, t - .4), PALM, stop); p1 = path(t, PALM, (stop[0], stop[1] + (j - 1.5) * 9))
                cv.bolt(p0, p1, 4)
        if k >= 2:
            for j in range(4):
                lf = 14 + j * 3
                if k - 2 - j * 2 < 0 or k > lf: continue
                c = (stop[0] + math.sin(j * 2) * 4, stop[1] + (j - 1.5) * 9); cv.flame(c, 5, 14, -math.pi / 2 + .2 * j, seed=j, a=1 if k < lf - 2 else .5)
        return CH + 22
    if 0 <= k <= Lf:
        w = p.get("w", 9) * (1 + .18 * math.sin(k * 2.1)) * (1 if k < Lf - 2 else .5)
        mid = [(lerp(PALM[0], HITP[0], q), lerp(PALM[1], HITP[1], q) + math.sin(q * 9 + k) * 2) for q in (0, .25, .5, .75, 1)]
        cv.line("dark", mid, w + 6, A(DARK, .85)); cv.line("glow", mid, w * 2.6, A(RED, .85))
        cv.line("bright", mid, w, A(ORANGE, 1)); cv.line("bright", mid, w * .55, A(GOLD, 1))
        if k < Lf - 3: cv.line("bright", mid, w * .22, A(WHITE, 1))
        if k <= 1: cv.flash(PALM, 18); cv.flash(HITP, 30)
        cv.star(HITP, 44 + 6 * math.sin(k * 3), 24, k * .4)
        cv.shards(HITP, k % 6, 4, 34, 4)
        cv.foe["shove"] = 6
    cv.embers(HITP, k - Lf, 14, 8, 50, 50)
    return CH + Lf + 14

def f_wave(f, cv, p):
    charge(cv, f, .7)
    k = f - CH; T = p.get("travel", 6); rise = p.get("rise", 0)
    if 0 <= k < T:
        t = ease_out(k / T); c = (lerp(PALM[0] - 30, HITP[0] - 40, t), lerp(PALM[1] - 10, HITP[1] - rise * 40, t) - rise * math.sin(math.pi * t) * 30)
        R = p.get("R", 38) * (1 + rise * .6 * t)
        if p.get("rings"):                                                       # Pressure Wave: stacked thin fronts compress
            for j in range(3): cv.arc_layers((c[0] + j * 9 * (1 - t), c[1]), R - j * 6, -1.0, 1.0, 0, life=(9, 9, 9), thick=(4, 3, 1.5))
        else:
            cv.arc_layers(c, R, -1.15, 1.25, 0, rot=-.2 * rise)
        cv.embers((c[0] - 20, c[1] + 10), k, T + 3, 6, 30, 40)
    kh = k - T
    if kh >= 0:
        cv.foe["shove"] = 12 * ease_out(clamp(kh / 3)) if kh < 9 else 0
        if kh <= 1: cv.flash(HITP, 50)
        if kh <= 6: cv.arc_layers((HITP[0] - 10, HITP[1]), 44 + kh * 7, -1.3, 1.3, kh, life=(6, 4, 2), rot=-.2 * rise)
        cv.shards(HITP, kh, 12, 70, 5, spread=(-1.6, .27)); cv.embers(HITP, kh, 16, 10, 60, 70)
    return CH + T + 18

def f_counter(f, cv, p):
    v = p["v"]
    if v == "returned":                                                         # enemy orb arrives, is caught, turns to flame, goes back
        if f < CH:
            t = f / CH; c = path(t, (FOE[0] - 30, FOE[1] - 10), PALM); cv.circ("dark", c, 9, A(DARK, .8)); cv.circ("bright", c, 7, A(STEEL, 1)); cv.circ("bright", c, 3, A(WHITE, 1))
        elif f == CH: cv.flash(PALM, 26); cv.star(PALM, 36, 20, .3)
    elif v == "banked":                                                         # a banked coin of flame spins at the palm
        if f < CH:
            cv.gather(PALM, f, 1, 8, 30, 8, 5)
            w = abs(math.cos(f * 1.3)) * 9 + 2; cv.d["bright"].ellipse([(PALM[0] - w) * S, (PALM[1] - 9) * S, (PALM[0] + w) * S, (PALM[1] + 9) * S], fill=A(GOLD, 1), outline=A(ORANGE, 1), width=3 * S)
    else:                                                                       # parry: steel strike line meets the palm
        if f < CH:
            t = f / CH; x0 = FOE[0] - 30; x1 = lerp(x0, PALM[0] + 30, ease_in(t))
            cv.line("dark", [(x0, PALM[1] - 8), (x1, PALM[1] - 10)], 9, A(DARK, .9)); cv.line("bright", [(x0, PALM[1] - 8), (x1, PALM[1] - 10)], 4, A(STEEL, 1))
        elif f <= CH + 1: cv.flash((PALM[0] + 26, PALM[1] - 8), 30); cv.star((PALM[0] + 26, PALM[1] - 8), 48, 26, .2)
    if v == "searing" and f >= CH:                                              # leaves a guard arc in front of him
        cv.arc_layers((HERO[0] + 18, HERO[1] - 4), 54, -1.2, 1.4, f - CH, life=(18, 14, 8))
    T = 5; k = f - CH
    if 0 <= k < T:
        t = ease_in(k / T); pos = path(t, PALM, HITP, .15 if v == "banked" else 0); ang = math.atan2(HITP[1] - PALM[1], HITP[0] - PALM[0])
        if v == "banked":
            cv.ball(pos, 8); cv.ring(pos, 13, 2.5, A(GOLD, 1))
        else:
            cv.flame(pos, 10 if v != "retaliate" else 12, 90, ang, seed=5)
            if v == "retaliate": cv.bolt(PALM, pos, 4, .8)
    kh = k - T
    if kh >= 0:
        cv.foe["shove"] = 10 * ease_out(clamp(kh / 3)) if kh < 10 else 0
        cv.hit(HITP, kh, 1.1 if v == "retaliate" else .9, seed=3)
    return CH + T + 16

def f_feather(f, cv, p):
    n = p["n"]; charge(cv, f, .6)
    k = f - CH; T = 5
    for j in range(n):
        spread = (j - (n - 1) / 2) * .22
        if 0 <= k < T:
            t = k / T; mid = (lerp(PALM[0], HITP[0], .5), lerp(PALM[1], HITP[1], .5) + spread * 160)
            x = (1 - t) ** 2 * PALM[0] + 2 * (1 - t) * t * mid[0] + t * t * HITP[0]; y = (1 - t) ** 2 * PALM[1] + 2 * (1 - t) * t * mid[1] + t * t * HITP[1]
            dx = 2 * (1 - t) * (mid[0] - PALM[0]) + 2 * t * (HITP[0] - mid[0]); dy = 2 * (1 - t) * (mid[1] - PALM[1]) + 2 * t * (HITP[1] - mid[1])
            a = math.atan2(dy, dx)
            cv.poly("dark", cv.tear_pts((x, y), 5, 44, a, 1, j), A(DARK, .85)); cv.poly("glow", cv.tear_pts((x, y), 6, 40, a, 1, j), A(RED, .8))
            cv.poly("bright", cv.tear_pts((x, y), 3.6, 40, a, 1.4, j), A(ORANGE, 1)); cv.poly("bright", cv.tear_pts((x, y), 2.2, 26, a, .5, j), A(GOLD, 1))
            cv.line("bright", [(x, y), (x - math.cos(a) * 30, y - math.sin(a) * 30)], 1, A(WHITE, 1))   # feather quill
    kh = k - T
    if kh >= 0:
        cv.foe["shove"] = (4 + n) * ease_out(clamp(kh / 3)) if kh < 9 else 0
        if kh <= 1: cv.flash(HITP, 22 + n * 4)
        if kh <= 5:
            for j in range(min(n, 5)): cv.star((HITP[0] + (j * 13) % 20 - 10, HITP[1] + (j * 17) % 30 - 15), 30 + n * 3, 15, j * .5)
        # pinned feathers burn out on the foe
        for j in range(n):
            lf = 8 + j % 4
            if kh > lf: continue
            c = (HITP[0] + 6 + (j * 11) % 18, HITP[1] - 14 + (j * 7) % 30); cv.flame(c, 3, 18, math.pi + .3 * (j - n / 2) / n, seed=j, a=1 if kh < lf - 2 else .5)
    return CH + T + 14

def f_talon(f, cv, p):
    v = p["v"]
    hitf = {"dash": 7, "swoop": 8, "flurry": 6, "scan": 8, "moment": 10}[v]
    c = HITP; k = f - hitf
    # hero blinks to the foe (afterimages), reappears behind it
    if f < 4: pass
    else: cv.hero["alpha"] = 0
    if 4 <= f <= hitf + 4:
        for g in range(4):
            if f > 4 + 4 + g * 2: continue
            t = (g + 1) / 5; x = lerp(HERO[0], FOE[0] - 40, t)
            y = HERO[1] - (math.sin(math.pi * t) * 70 if v == "swoop" else 0)
            cv.poly("glow", [(x - 20, y - 40), (x + 20, y - 40), (x + 20, y + 48), (x - 20, y + 48)], A((200, 90, 40), .35 - g * .06))
    if f >= hitf + 2: cv.hero.update(c=(FOE[0] + 50, HERO[1]), alpha=int(255 * clamp((f - hitf - 2) / 2)))
    if v == "scan" and f < hitf:                                                # reticle locks before the cut
        r = lerp(60, 26, ease_out(f / hitf)); cv.ring(c, r, 2, A(GOLD, 1), squash=1)
        for q in range(4):
            a = q * math.pi / 2 + .3; cv.line("bright", [(c[0] + math.cos(a) * (r - 8), c[1] + math.sin(a) * (r - 8)), (c[0] + math.cos(a) * (r + 10), c[1] + math.sin(a) * (r + 10))], 2, A(WHITE, 1))
    if v == "moment" and 4 <= f < hitf:                                         # held breath: still embers, one gold glint
        cv.embers((c[0], c[1]), 2, 30, 6, 4, 60)
        if f == hitf - 2: cv.star((c[0] - 10, c[1] - 30), 22, 10, .8, dark=False)
    if k >= 0:
        cv.foe["shove"] = 9 * ease_out(clamp(k / 3)) if k < 9 else 0
        if v == "moment" and k <= 1: cv.override = impact_frame(c, 0, 5); return 30
        if k <= 1: cv.flash(c, 46)
        sets = {"dash": [(0, 3, 0)], "swoop": [(0, 3, 1.25)], "flurry": [(0, 2, 0), (3, 2, .7), (6, 3, -.5)], "scan": [(0, 1, .35)], "moment": [(0, 2, .8), (0, 2, -.8)]}[v]
        for k0, nclaw, rot in sets:
            kk = k - k0
            if kk < 0: continue
            if kk <= 1 and k0: cv.flash(c, 30)
            for j in range(nclaw):
                off = (j - (nclaw - 1) / 2) * 17
                if v == "scan":
                    cv.bolt((c[0] - 70, c[1] + 6), (c[0] + 70, c[1] - 6), lerp(9, 2, clamp(kk / 8)), 1 if kk < 6 else .5); continue
                cv.arc_layers((c[0] - 10 + off * .3, c[1] + off), 58 + j * 4, -2.3 + j * .08, -.2 + j * .1, kk, life=(8, 6, 3), thick=(13, 9, 4), rot=.15 + rot)
            if kk <= 4: cv.star(c, 64, 34, .35 + rot)
        cv.shards(c, k, 9, 60, 5, spread=(-1.2, .45)); cv.embers(c, k, 16, 8, 50, 50)
    return hitf + 18

def gem_pts(c, r, rot=0.0):
    rad = [1, .8, 1.05, .7, .95, .85]
    return [(c[0] + math.cos(rot + i * math.pi / 3 + .1 * i) * r * rad[i], c[1] + math.sin(rot + i * math.pi / 3 + .1 * i) * r * rad[i] * 1.25) for i in range(6)]

def gem(cv, c, r, a=1.0, rot=0.0):
    cv.poly("dark", gem_pts(c, r + 3, rot), A(DARK, .9 * a)); cv.circ("glow", c, r * 1.6, A(ORANGE, .7 * a))
    cv.poly("bright", gem_pts(c, r, rot), A(GOLD, a)); cv.poly("bright", gem_pts((c[0] - r * .15, c[1] - r * .2), r * .55, rot + .4), A(WHITE, a))
    pts = gem_pts(c, r, rot)
    for q in pts[::2]: cv.line("bright", [c, q], 1.2, A(ORANGE, a))           # facets

def f_gem(f, cv, p):
    v = p["v"]
    if v == "sunpo":                                                            # gem over his head feeds energy into his chest
        c = (HERO[0] + 6, HERO[1] - 78)
        if f <= 1: cv.flash(c, 30)
        gem(cv, c, 13, 1 if f < 20 else .5, rot=f * .05)
        for j in range(8):
            ph = ((f + j * 3) % 9) / 9
            if f > 22: break
            pos = (lerp(c[0] + math.sin(j) * 12, HERO[0] + 4, ease_in(ph)), lerp(c[1] + 10, HERO[1] - 10, ease_in(ph))); cv.ember(pos, lerp(2.6, 1, ph), col=(255, 230, 150))
        if 10 <= f <= 12: cv.flash((HERO[0] + 4, HERO[1] - 10), 18)
        return 26
    if v == "smash":                                                            # gem forms in the palm, thrown, shatters
        if f < CH: gem(cv, PALM, lerp(4, 9, f / CH), rot=f * .3)
        T = 5; k = f - CH
        if 0 <= k < T:
            pos = path(ease_in(k / T), PALM, HITP); gem(cv, pos, 10, rot=k * .5); cv.flame((pos[0] - 4, pos[1]), 6, 50, -.05, seed=1)
        kh = k - T
    elif v == "crack":                                                          # gem appears on the foe, cracks spread, it bursts
        kh = f - 12
        if f < 12:
            gem(cv, HITP, 20, rot=.2)
            rnd = random.Random(4); n = int(6 * clamp((f - 3) / 7))
            for j in range(n):
                a = j * 1.1 + .4; pts = [HITP]; x, y = HITP
                for _ in range(3): a += rnd.uniform(-.5, .5); x += math.cos(a) * 9; y += math.sin(a) * 9; pts.append((x, y))
                cv.line("top", pts, 2, A(DARK, 1))
    else:                                                                       # final: big gem drops from above
        kh = f - 10
        if f < 10:
            t = ease_in(f / 10); c = (HITP[0], lerp(-20, HITP[1], t)); gem(cv, c, 24, rot=.15); cv.flame((c[0], c[1] - 10), 14, 110, math.pi / 2, seed=2)
        if 0 <= kh <= 1: cv.override = impact_frame(HITP, 0, 7); return 30
    if kh >= 0:
        cv.foe["shove"] = 10 * ease_out(clamp(kh / 3)) if kh < 10 else 0
        big = {"smash": .9, "crack": 1.0, "final": 1.4}[v]
        if kh <= 1: cv.flash(HITP, 40 * big)
        for j in range(8 + int(6 * big)):                                       # faceted gem shards fly out (gold/white, not red)
            lf = 8 + j % 6
            if kh > lf: continue
            a = j * .8 + .3; dd = lerp(6, 50 + (j % 4) * 18, ease_out(kh / lf)) * big
            gem(cv, (HITP[0] + math.cos(a) * dd, HITP[1] + math.sin(a) * dd * .9 + 10 * (kh / lf) ** 2), lerp(5, 2, kh / lf) * big, rot=a + kh * .4)
        cv.hit(HITP, kh, big * .8, seed=4)
    return {"smash": CH + 5 + 18, "crack": 12 + 18, "final": 10 + 22}[v]

def f_detonate(f, cv, p):
    v = p["v"]; c = HITP
    HITF = {"conflag": 8, "melt": 14}[v]
    k = f - HITF
    if f < HITF:
        cv.licks((c[0], c[1] + 40), f, 7, 9 + f * .5, 70, 46, a=1)
        if v == "melt":                                                          # the foe sags: drips run off it
            for j in range(6):
                ph = ((f + j * 3) % 8) / 8; x = c[0] - 20 + j * 8; y = c[1] + 10 + ph * 40
                cv.flame((x, y), 3.5, 14, -math.pi / 2, seed=j); cv.ember((x, y + 6), 2, col=(255, 200, 90))
            cv.circ("glow", (c[0], c[1] + 50), 34, A(RED, .8)); cv.d["bright"].ellipse([(c[0] - 34) * S, (c[1] + 44) * S, (c[0] + 34) * S, (c[1] + 54) * S], fill=A(ORANGE, .9))
    else:
        cv.foe["shove"] = 12 * ease_out(clamp(k / 3)) if k < 10 else 0
        if v == "conflag":                                                      # several pillars surge, staggered, no wind-up
            for j, (dx, k0) in enumerate(((-26, 0), (6, 2), (30, 4))):
                kk = k - k0
                if kk < 0 or kk > 10: continue
                pp = ease_out(clamp(kk / 3)) * (1 - clamp((kk - 4) / 6) * .6); ln = (100 + j * 20) * pp
                if kk <= 1: cv.flash((c[0] + dx, c[1] + 30), 26)
                cv.flame((c[0] + dx, c[1] + 46 - ln * .3), 10, ln, -math.pi / 2, seed=j)
            cv.embers(c, k, 24, 12, 90, 90)
        else:
            if k <= 1: cv.override = impact_frame(c, 0, 9); return HITF + 22
            cv.hit(c, k - 2, 1.3, seed=5)
            for j in range(6):
                lf = 10 + j
                if k > lf: continue
                cv.flame((c[0] - 25 + j * 10, c[1] + 46 - 60 * ease_out(clamp((k - 2) / 4))), 9, 80 * (1 - k / lf * .5), -math.pi / 2, seed=j)
    return HITF + 22

def f_skyfall(f, cv, p):
    HITF = 11; k = f - HITF; c = HITP
    if f < 4:
        cv.gather((HERO[0], HERO[1] - 10), f, 1, 12, 46, 8, 5)
    else: cv.hero["alpha"] = 60
    if 4 <= f < HITF:
        t = (f - 4) / (HITF - 4)
        for j, (x0, dx) in enumerate(((120, 0), (90, -18))):                    # two streaks: hero + his wing trail
            x = lerp(x0, c[0] + dx, ease_in(t)); y = lerp(-40, c[1], ease_in(t)); ang = math.atan2(c[1] + 40, c[0] + dx - x0)
            cv.flame((x, y), 22 - j * 8, 220 - j * 60, ang, seed=j)
    if k >= 0:
        if k <= 1: cv.override = impact_frame(c, 0, 11); return HITF + 24
        kk = k - 2; cv.foe["shove"] = 14 * ease_out(clamp(kk / 3)) if kk < 10 else 0
        cv.hit(c, kk, 1.6, seed=6)
        if kk <= 10:
            rnd = random.Random(3)
            for i in range(8):
                a = math.pi * (.05 + i * .12); x, y = c[0], c[1] + 44; pts = [(x, y)]
                for _ in range(5): a += rnd.uniform(-.35, .35); x += math.cos(a) * 20 * ease_out(clamp(kk / 3)); y += abs(math.sin(a)) * 5; pts.append((x, y))
                cv.line("dark", pts, 5, A(DARK, .9)); cv.line("bright", pts, 2, A((255, 238, 205), 1))
    return HITF + 24

# ------------------------------------------------------------------ body effects
def f_shield(f, cv, p):
    v = p["v"]; c = (HERO[0] + 20, HERO[1] - 4); CHs = 6; k = f - CHs
    if f < CHs: cv.gather(c, f, (f + 1) / CHs, 12, 50, 26, 6)
    if k < 0: return 30
    if k <= 1: cv.flash(c, 44)
    if v == "wing":                                                            # wings fold forward into a guard
        for side, dy in ((1, -14), (-1, 12)):
            for j in range(5):
                lf = 18 - j
                if k > lf: continue
                a = -.9 + j * .45 * side * .5 + (0 if side > 0 else .5); root = (HERO[0] - 4, HERO[1] - 16)
                tip = (HERO[0] + 40 + j * 3, HERO[1] - 40 + j * 18 + dy * .3)
                ang = math.atan2(tip[1] - root[1], tip[0] - root[0])
                cv.flame(tip, 7 - j * .6, 50, ang, seed=j + (9 if side < 0 else 0), a=1 if k < lf - 2 else .5)
    elif v == "breath":                                                        # calm breath puffs from his face, low arc
        cv.arc_layers((c[0] - 6, c[1] + 10), 50, -.8, 1.3, k, life=(20, 15, 9), thick=(8, 6, 2.5))
        for j in range(3):
            kk = k - j * 5
            if 0 <= kk <= 8: cv.crescent((HERO[0] + 24 + kk * 4, HERO[1] - 36), 8 + kk, 3, -1, 1, A((255, 235, 190), 1 - kk / 9), k="bright", sq=1)
    elif v == "still":                                                         # wide low arc, a still flame on the crown
        cv.arc_layers((c[0] - 16, c[1] + 22), 64, -.5, 1.0, k, life=(22, 17, 11), thick=(9, 6, 3), sq=.5)
        cv.flame((HERO[0], HERO[1] - 50), 6, 22, -math.pi / 2 + .05 * math.sin(f * .4), seed=1, a=1 if k < 18 else .5)
    elif v == "pyre":                                                          # arc with a pyre of licks burning at its base
        cv.arc_layers((c[0] - 6, c[1]), 58, -1.25, 1.55, k, life=(22, 17, 11))
        cv.licks((c[0] + 40, c[1] + 50), f, 5, 9, 50, 30, a=1 if k < 18 else .5)
    elif v == "updraft":                                                       # arc + a spiral of wind and embers lifting him
        cv.arc_layers((c[0] - 6, c[1]), 56, -1.1, 1.3, k, life=(18, 14, 8))
        for j in range(3):
            pts = [(HERO[0] - 30 + q * 6 + j * 10, HERO[1] + 50 - q * 12 - j * 6 + math.sin(q + k * .6 + j) * 6) for q in range(9)]
            if k < 16: cv.line("bright", pts, 2, A((255, 235, 200), .9))
        cv.embers((HERO[0], HERO[1] + 40), k, 20, 10, 100, 60)
    elif v == "scald":                                                         # arc + hot droplets splash onto the attacker
        cv.arc_layers((c[0] - 6, c[1]), 56, -1.25, 1.4, k, life=(20, 15, 9))
        for j in range(6):
            kk = k - 2 - j
            if 0 <= kk <= 7:
                t = kk / 7; pos = path(t, (c[0] + 40, c[1] - 10 + j * 5), (HITP[0] - 8 + j * 3, HITP[1] - 10 + j * 6), .4)
                cv.circ("dark", pos, 5, A(DARK, .8)); cv.circ("bright", pos, 4, A(GOLD, 1)); cv.circ("bright", pos, 1.6, A(WHITE, 1))
            if kk == 8: cv.flash((HITP[0] - 8 + j * 3, HITP[1] - 10 + j * 6), 10)
    cv.embers(c, k, 22, 8, 60, 60)
    return 30

def f_wall(f, cv, p):
    v = p["v"]; X = HERO[0] + 62; base_y = HERO[1] + 50; k = f - 4
    if f < 4: cv.gather((X, HERO[1]), f, (f + 1) / 4, 10, 40, 10, 5, ysq=1.6)
    if k < 0: return 28
    fade = 1 if k < 18 else .5
    if k <= 1: cv.flash((X, HERO[1]), 40)
    if v == "screen":                                                          # thin curtain of narrow licks
        for j in range(8):
            y = HERO[1] - 50 + j * 13; cv.flame((X + math.sin(j * 1.7 + f * .5) * 4, y), 3.5, 18, -math.pi / 2 + .3 * math.sin(f * .4 + j), seed=j, a=fade)
    elif v == "wall":                                                          # tall thick columns
        for j in range(4):
            ln = (110 + (j % 2) * 30) * (1 + .08 * math.sin(f + j)); cv.flame((X - 12 + j * 9, base_y - ln * .9), 10, ln, -math.pi / 2 + .05 * (j - 1.5), seed=j, a=fade)
    elif v == "cinder":                                                        # low wall of glowing cinder chunks
        for j in range(7):
            c = (X - 22 + j * 8, base_y - 6 - (j % 3) * 7); cv.poly("dark", gem_pts(c, 7, j), A(DARK, .9)); cv.poly("bright", gem_pts(c, 5.5, j), A((120, 30, 20), fade))
            cv.circ("bright", c, 2.5 + (f + j) % 3 * .5, A(GOLD, fade))
        cv.licks((X, base_y - 10), f, 5, 6, 40, 56, a=fade); cv.circ("glow", (X, base_y - 10), 40, A(RED, .7 * fade))
    elif v == "net":                                                           # criss-cross burning strands
        for j in range(5):
            y0 = HERO[1] - 60 + j * 26
            cv.bolt((X - 26, y0), (X + 26, y0 + 46), 2.5, fade); cv.bolt((X + 26, y0), (X - 26, y0 + 46), 2.5, fade)
        for j in range(6): cv.flame((X + (j % 2) * 26 - 13, HERO[1] - 40 + j * 20), 4, 12, -math.pi / 2, seed=j, a=fade)
    elif v == "sear":                                                          # horizontal heat streak cut through the air
        for j in range(3):
            y = HERO[1] - 30 + j * 22; kk = k - j
            if 0 <= kk <= 16: cv.bolt((X - 30, y + math.sin(j) * 4), (X + 60 + kk * 2, y - 6), lerp(6, 2, kk / 16), 1 if kk < 13 else .5)
        for j in range(5):
            pts = [(X - 30 + q * 10, HERO[1] - 50 + j * 22 + math.sin(q * 1.4 + f * .8 + j) * 3) for q in range(10)]
            cv.line("bright", pts, 1, A((255, 230, 190), .45))
    elif v == "mirror":                                                        # arc in front + its mirror ghost behind
        cv.arc_layers((HERO[0] + 18, HERO[1] - 4), 56, -1.25, 1.5, k, life=(20, 15, 9))
        for col, th in ((A(DARK, .6), 10), (A((255, 220, 170), .45 * fade), 6)):
            cv.crescent((HERO[0] - 18, HERO[1] - 4), 52, th, math.pi - 1.4, math.pi + 1.25, col, k="bright" if th == 6 else "dark")
        if k in (3, 4): cv.flash((HERO[0], HERO[1] - 40), 12)
    elif v == "fivehours":                                                     # five ticks light up around a wall arc
        cv.arc_layers((HERO[0] + 18, HERO[1] - 4), 56, -1.3, 1.5, k, life=(22, 17, 10))
        for j in range(5):
            if k >= j * 2:
                a = -1.2 + j * .6; pt = (HERO[0] + 18 + math.cos(a) * 72, HERO[1] - 4 + math.sin(a) * 66)
                cv.ball(pt, 4, a=fade)
                if k == j * 2: cv.flash(pt, 10)
    elif v == "cover":                                                         # team wall spans both players
        cv.ally = dict(c=ALLY)
        for j in range(6):
            ln = 90 + (j % 3) * 20; xx = X - 6 + j * 3; cv.flame((xx, base_y - ln * .9), 7, ln, -math.pi / 2 + .04 * j, seed=j, a=fade)
        cv.arc_layers((ALLY[0] + 30, ALLY[1] - 6), 42, -1.2, 1.4, k, life=(20, 15, 9), thick=(7, 5, 2))
    cv.embers((X, HERO[1] - 20), k, 22, 8, 50, 50)
    return 28

def f_ring(f, cv, p):
    v = p["v"]; k = f - 3
    if v == "ring":                                                            # ellipse ring of licks around his feet
        c = (HERO[0], HERO[1] + 50)
        if k <= 1 and k >= 0: cv.flash((HERO[0], HERO[1] + 30), 40)
        fade = 1 if f < 24 else .5
        for j in range(10):
            a = j * 2 * math.pi / 10 + .2; pos = (c[0] + math.cos(a) * 52, c[1] + math.sin(a) * 14)
            sz = 7 + 2 * math.sin(f * .8 + j * 1.9); cv.flame(pos, sz, sz * 3.4, -math.pi / 2 + .1 * math.sin(j), seed=j, a=fade)
        cv.ring(c, 52, 3, A(GOLD, fade), squash=.27)
    elif v == "aura":                                                          # licks hugging his outline
        fade = 1 if f < 24 else .5
        for j in range(12):
            t = j / 11; x = HERO[0] + (-26 if j % 2 else 26) * (1 - .2 * math.sin(t * 3)); y = HERO[1] + 48 - t * 96
            sz = 4 + 2 * math.sin(f * .7 + j); cv.flame((x, y), sz, sz * 3, -math.pi / 2 + (.4 if x > HERO[0] else -.4), seed=j, a=fade)
        cv.circ("glow", HERO, 46, A(RED, .5))
        if 0 <= k <= 1: cv.flash(HERO, 30)
    elif v == "haze":                                                          # heat shimmer over the foe (Weak), a low lick
        c = HITP
        if k <= 1 and k >= 0: cv.flash(c, 24)
        for j in range(6):
            pts = [(c[0] - 34 + q * 8, c[1] - 50 + j * 18 + math.sin(q * 1.2 + f * .9 + j) * 4) for q in range(10)]
            cv.line("bright", pts, 2, A((255, 225, 180), .6 if f < 24 else .3))
        cv.licks((c[0], c[1] + 46), f, 4, 7, 40, 30)
        cv.foe["shove"] = -3 if 3 <= f <= 6 else 0
    return 30

def f_focus(f, cv, p):
    v = p["v"]; head = (HERO[0] + 2, HERO[1] - 56); chest = (HERO[0] + 4, HERO[1] - 10)
    if v == "meditate":                                                        # flame above his head, slow rings open out
        cv.flame(head, 6 + math.sin(f * .3), 22, -math.pi / 2 + .05 * math.sin(f * .4), seed=1)
        for j in range(3):
            kk = (f - j * 7) % 21
            if f >= j * 7: cv.ring(head, 8 + kk * 3.2, 2, A(GOLD, 1 - kk / 21), squash=.4)
    elif v == "deep":                                                          # rings contract into the chest, eye glint
        for j in range(3):
            kk = (f + j * 6) % 18; cv.ring(chest, 70 - kk * 3.6, 2.5, A(GOLD, kk / 18), squash=.9)
        if f in (14, 15): cv.flash(chest, 14); cv.star(chest, 26, 12, .4, dark=False)
        if 18 <= f <= 22: cv.star((HERO[0] + 10, HERO[1] - 34), 16, 7, .2, dark=False)
    elif v == "hold":                                                          # flame cupped in the palm grows in steps
        r = 4 + min(f, 20) * .35
        cv.flame(PALM, r, r * 3, -math.pi / 2 + .08 * math.sin(f * .5), seed=2)
        for st in (6, 12, 18):
            if 0 <= f - st <= 1: cv.flash(PALM, r * 2)
            if 0 <= f - st <= 5: cv.ring(PALM, 10 + (f - st) * 5, 2, A(GOLD, 1 - (f - st) / 6), squash=.5)
    elif v == "patient":                                                       # a candle-steady flame, drips fall slowly
        cv.flame((PALM[0], PALM[1] - 6), 5, 26, -math.pi / 2 + .02 * math.sin(f * .3), seed=4)
        for j in range(3):
            kk = (f - j * 8) % 24
            if f >= j * 8: cv.ember((PALM[0] + j * 3 - 3, PALM[1] + 4 + kk * 2), 2.2, 1 - kk / 24, col=(255, 210, 120))
    elif v == "pilot":                                                         # tiny pilot flame, white core, flicks up at the end
        h = 14 if f < 18 else 34
        if f == 18: cv.flash(PALM, 14)
        cv.poly("dark", cv.tear_pts(PALM, 6, h * 1.1, -math.pi / 2, 1, 2), A(DARK, .8)); cv.poly("glow", cv.tear_pts(PALM, 7, h, -math.pi / 2, 1, 2), A((90, 140, 255), .6))
        cv.poly("bright", cv.tear_pts(PALM, 4.5, h, -math.pi / 2, 1, 2), A((120, 170, 255), 1)); cv.poly("bright", cv.tear_pts(PALM, 2.8, h * .6, -math.pi / 2, .5, 5), A(GOLD, 1))
        cv.poly("bright", cv.tear_pts(PALM, 1.4, h * .3, -math.pi / 2, .3, 6), A(WHITE, 1))
    elif v in ("lesson", "tip"):                                               # Kouji: a flame brush stroke written in the air
        n = 14 if v == "lesson" else 6; kk = f - 2
        c0 = (HERO[0] - 40, HERO[1] - 90)
        pts_o, pts_i = [], []
        upto = clamp(kk / 6)
        for i in range(n + 1):
            t = i / n * upto; x = c0[0] + t * (90 if v == "lesson" else 40); y = c0[1] + math.sin(t * 3.2) * 12 - (t * 14 if v == "tip" else 0)
            w = (7 if v == "lesson" else 5) * math.sin(math.pi * min(1, t + .05)) ** .5 * (1 - .4 * t)
            pts_o.append((x, y - w)); pts_i.append((x, y + w * .6))
        if kk >= 0 and upto > 0:
            fade = 1 if kk < 16 else .5
            cv.poly("dark", [(x, y - 2) for x, y in pts_o] + [(x, y + 2) for x, y in pts_i[::-1]], A(DARK, .9))
            cv.poly("glow", pts_o + pts_i[::-1], A(RED, .7 * fade)); cv.poly("bright", pts_o + pts_i[::-1], A(GOLD, fade))
            cv.line("bright", [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(pts_o, pts_i)], 1.5, A(WHITE, fade))
            cv.embers((c0[0] + 60 * upto, c0[1]), kk, 18, 6, 30, 50)
        if v == "tip" and 8 <= f <= 20:                                         # one card-shaped spark drops to his hand
            t = (f - 8) / 12; pos = path(t, (c0[0] + 40, c0[1] - 12), PALM, -.2)
            cv.poly("dark", [(pos[0] - 6, pos[1] - 9), (pos[0] + 6, pos[1] - 9), (pos[0] + 6, pos[1] + 9), (pos[0] - 6, pos[1] + 9)], A(DARK, .9))
            cv.poly("bright", [(pos[0] - 4.5, pos[1] - 7.5), (pos[0] + 4.5, pos[1] - 7.5), (pos[0] + 4.5, pos[1] + 7.5), (pos[0] - 4.5, pos[1] + 7.5)], A(GOLD, 1))
    elif v == "aviators":                                                      # Order of the Aviators: winged chevron badge
        c = (HERO[0] + 4, HERO[1] - 84); k = f - 2
        if 0 <= k <= 1: cv.flash(c, 26)
        if k >= 0:
            fade = 1 if k < 18 else .5
            for side in (1, -1):
                for j in range(4):
                    a = -math.pi / 2 + side * (.9 + j * .28); tip = (c[0] + math.cos(a) * (34 - j * 5) * (1 if side > 0 else .92), c[1] + math.sin(a) * (34 - j * 5) * .5)
                    cv.flame(tip, 4.5 - j * .6, 26 - j * 3, math.atan2(tip[1] - c[1], tip[0] - c[0]), seed=j + (6 if side < 0 else 0), a=fade)
            chev = [(c[0] - 12, c[1] - 4), (c[0], c[1] + 10), (c[0] + 12, c[1] - 4), (c[0] + 12, c[1] + 3), (c[0], c[1] + 17), (c[0] - 12, c[1] + 3)]
            cv.poly("dark", [(x, y + 2) for x, y in chev], A(DARK, .9)); cv.poly("bright", chev, A(GOLD, fade))
            cv.embers(c, k, 20, 6, 30, 40)
    return 28

def f_pillar(f, cv, p):
    v = p["v"]; base_y = HERO[1] + 50; k = f - 4
    if f < 4: cv.gather((HERO[0], base_y - 10), f, (f + 1) / 4, 12, 50, 8, 5, ysq=.4)
    if k < 0: return 30
    fade = 1 if k < 20 else .5
    if k <= 1: cv.flash((HERO[0], HERO[1]), 50 if v != "white" else 70)
    if v == "white":                                                           # white heat: near-white column, thin red edge
        for j in range(4):
            ln = 150 + j * 10 * math.sin(f + j); hy = base_y - ln * .95; cv.poly("dark", cv.tear_pts((HERO[0] - 10 + j * 7, hy), 12, ln * 1.05, -math.pi / 2, 1, j), A(DARK, .7))
            cv.poly("glow", cv.tear_pts((HERO[0] - 10 + j * 7, hy), 16, ln, -math.pi / 2, 1, j), A(RED, .8 * fade))
            cv.poly("bright", cv.tear_pts((HERO[0] - 10 + j * 7, hy), 10, ln, -math.pi / 2, 1, j), A((255, 230, 200), fade))
            cv.poly("bright", cv.tear_pts((HERO[0] - 10 + j * 7, hy), 7, ln * .9, -math.pi / 2, .5, j + 3), A(WHITE, fade))
    elif v == "everburn":                                                      # a looping infinity of flame over his head
        c = (HERO[0] + 4, HERO[1] - 80)
        for j in range(10):
            t = (j / 10 + f * .03) * 2 * math.pi; pos = (c[0] + math.sin(t) * 30, c[1] + math.sin(2 * t) * 9)
            nxt = (c[0] + math.sin(t + .2) * 30, c[1] + math.sin(2 * t + .4) * 9)
            cv.flame(pos, 4 + (j % 3), 16, math.atan2(nxt[1] - pos[1], nxt[0] - pos[0]), seed=j, a=fade)
        cv.licks((HERO[0], base_y), f, 5, 8, 80, 40, a=fade)
    elif v == "linger":                                                        # flames that hang still in the air around him
        for j in range(7):
            pos = (HERO[0] - 46 + j * 15, HERO[1] - 40 + (j * 23) % 50); lf = 22 + j
            if k < lf: cv.flame(pos, 5, 18, -math.pi / 2 + .1 * (j - 3), seed=j, a=1 if k < lf - 3 else .5)
    elif v == "roast":                                                         # an ember turns slowly around him, then leaves for the foe
        for j in range(3):
            a = f * .35 + j * 2.1; pos = (HERO[0] + math.cos(a) * 46, HERO[1] - 10 + math.sin(a) * 18)
            if f < 20 or j: cv.ball(pos, 5, a=fade)
        if 20 <= f <= 26:
            t = (f - 20) / 6; pos = path(t, (HERO[0] + 46, HERO[1] - 10), HITP, .3); cv.flame(pos, 6, 40, -.2, seed=8)
        if f == 27: cv.flash(HITP, 20)
    elif v == "flashpoint":                                                    # crackling spark points jump around the palm
        rnd = random.Random(f // 2)
        for j in range(4):
            c = (PALM[0] + rnd.uniform(-30, 40), PALM[1] + rnd.uniform(-50, 20)); cv.star(c, 18, 8, rnd.uniform(0, 3))
            if (f + j) % 4 == 0: cv.flash(c, 8)
        cv.licks((HERO[0], base_y), f, 4, 7, 50, 30, a=fade)
    elif v == "masters":                                                       # column + wing flare + a gift of flame to the foe
        cv.licks((HERO[0], base_y), f, 6, 12, 110, 34, a=fade)
        if 2 <= k <= 12:
            for side in (1, -1):
                for j in range(5):
                    a = -math.pi / 2 + side * (.3 + j * .25); ln = 60 - j * 6; tip = (HERO[0] + math.cos(a) * ln, HERO[1] - 14 + math.sin(a) * ln)
                    cv.flame(tip, 6, ln * .9, a + math.pi, seed=j + (5 if side < 0 else 0), a=1 if k < 10 else .5)
        if 8 <= k <= 14:
            t = (k - 8) / 6; pos = path(t, (HERO[0], HERO[1] - 60), HITP, .5); cv.flame(pos, 7, 40, .3, seed=3)
        if k == 15: cv.flash(HITP, 22)
    elif v == "apex":                                                          # three talon claws glow over him, eye opens
        for j in range(3):
            x = HERO[0] - 20 + j * 16; cv.arc_layers((x + 20, HERO[1] - 50), 30, 2.0, 3.4, k, life=(22, 17, 11), thick=(6, 4, 2), rot=j * .1)
        if 4 <= k <= 20:
            c = (HERO[0] + 10, HERO[1] - 34); cv.poly("bright", [(c[0] - 9, c[1]), (c[0], c[1] - 4), (c[0] + 9, c[1]), (c[0], c[1] + 4)], A(GOLD, fade)); cv.circ("bright", c, 2, A(WHITE, 1))
    cv.embers((HERO[0], HERO[1] + 20), k, 24, 10, 100, 50)
    return 30

def wing(cv, root, side, length, a=1.0, rot=0.0, n=7, k_show=99, seed=0):
    sh = (root[0] + side * 8, root[1])
    for i in range(min(n, k_show)):
        ang = -math.pi / 2 + side * (.25 + 1.15 * (i / 6)) + rot; ln = length * (1 - .09 * i) * (1 + .1 * math.sin(i * 2.3 + (0 if side > 0 else 1.7)))
        tip = (sh[0] + math.cos(ang) * ln, sh[1] + math.sin(ang) * ln)
        cv.flame(tip, 6 + (6 - i) * .8, ln * .95, ang + math.pi, seed=i + seed + (0 if side > 0 else 11), a=a, hot=i < 3)

def f_wings(f, cv, p):
    v = p["v"]; root = (HERO[0], HERO[1] - 12); k = f - 4
    if f < 4: cv.gather(root, f, (f + 1) / 4, 12, 56, 10, 5)
    if k < 0: return 28
    fade = 1 if k < 16 else .5
    L = 64 * p.get("len", 1.0)
    if k <= 1: cv.flash(root, 40)
    if v == "form":                                                            # feathers snap in one by one (each full size on its frame)
        wing(cv, root, 1, L, fade, .02, k_show=k + 1); wing(cv, root, -1, L * .93, fade, -.04, k_show=k + 1)
    elif v == "liftoff":                                                       # body lifts, blast ring under his feet
        lift = 16 * ease_out(clamp(k / 4)); cv.hero["c"] = (HERO[0], HERO[1] - lift); r2 = (root[0], root[1] - lift)
        wing(cv, r2, 1, L, fade, .3 * math.sin(k * .8)); wing(cv, r2, -1, L * .93, fade, -.3 * math.sin(k * .8))
        if k <= 9: cv.ring((HERO[0], HERO[1] + 52), lerp(16, 90, ease_out(k / 9)), lerp(6, 2, k / 9), A((255, 240, 210), 1), squash=.25)
        cv.shards((HERO[0], HERO[1] + 50), k, 8, 50, 4, spread=(-.4, .45))
    elif v == "slip":                                                          # swept wings + streamlines trailing back
        wing(cv, root, 1, L, fade, .5); wing(cv, root, -1, L * .9, fade, .35)
        for j in range(4):
            y = HERO[1] - 50 + j * 24; off = (k * 12 + j * 30) % 120
            cv.line("bright", [(HERO[0] - 20 - off, y), (HERO[0] - 70 - off, y + 4)], 2, A((255, 235, 200), .8))
    elif v == "tail":                                                          # horizontal gusts pass behind, small wings
        wing(cv, root, 1, L * .7, fade, .1); wing(cv, root, -1, L * .65, fade, -.05)
        for j in range(5):
            x = lerp(-40, 260, ((k * 1.0 + j * 4) % 16) / 16); y = HERO[1] - 60 + j * 26
            cv.line("bright", [(x, y), (x + 60, y - 2), (x + 80, y + 4)], 2, A((255, 235, 200), .75))
    elif v == "thermal":                                                       # a rising spiral of heat under him opens the wings
        for j in range(12):
            t = ((j / 12) + k * .05) % 1; a = t * 6 * math.pi; pos = (HERO[0] + math.cos(a) * (20 + t * 14), HERO[1] + 60 - t * 120)
            cv.ember(pos, 2.4 * (1 - t) + .8)
        wing(cv, root, 1, L * (.6 + .4 * ease_out(clamp(k / 8))), fade, .02); wing(cv, root, -1, L * .93 * (.6 + .4 * ease_out(clamp(k / 8))), fade, -.04)
    elif v == "storm":                                                         # wings flap forward and throw an ember front at the foes
        flap = .5 * math.sin(clamp(k / 5) * math.pi); wing(cv, root, 1, L, fade, flap); wing(cv, root, -1, L * .93, fade, -flap * .6)
        if 3 <= k <= 12:
            t = (k - 3) / 9; x = lerp(HERO[0] + 40, HITP[0], t)
            for j in range(7): cv.flame((x - (j % 2) * 10, HERO[1] - 60 + j * 20), 5, 30, 0, seed=j)
        if k == 12: cv.flash(HITP, 30)
        if 12 <= k <= 18: cv.licks((HITP[0], HITP[1] + 46), k, 4, 7, 40, 30)
    elif v == "span":                                                          # wings at double length + an echo outline
        for side in (1, -1): wing(cv, root, side, L * 1.9 * (1 if side > 0 else .94), .35, .08 * side, seed=20)
        wing(cv, root, 1, L * 1.4, fade, .02); wing(cv, root, -1, L * 1.32, fade, -.04)
    elif v == "eye":                                                           # hawk's eye glint, feathers fly into his hand
        c = (HERO[0] + 10, HERO[1] - 34)
        if k <= 6: cv.star(c, 26, 10, .2, dark=False)
        for j in range(4):
            kk = k - j * 3
            if 0 <= kk <= 6:
                t = kk / 6; pos = path(t, (HERO[0] - 40 + j * 20, HERO[1] - 90), PALM, -.1); cv.flame(pos, 4, 22, math.atan2(PALM[1] - pos[1], PALM[0] - pos[0] + 1e-3), seed=j)
        wing(cv, root, 1, L * .6, .55, .1); wing(cv, root, -1, L * .55, .55, -.1)
    elif v == "ascend":                                                        # wings + a rising halo ring
        wing(cv, root, 1, L * 1.1, fade, -.1); wing(cv, root, -1, L, fade, .05)
        for j in range(2):
            kk = k - j * 5
            if 0 <= kk <= 14: cv.ring((HERO[0], HERO[1] - 20 - kk * 5), 30 + kk * 2, 3, A(GOLD, 1 - kk / 15), squash=.25)
    elif v == "apex":
        wing(cv, root, 1, L, fade, -.2); wing(cv, root, -1, L * .9, fade, .2)
    if v not in ("tail",): cv.embers((root[0], root[1] - 20), k, 22, 10, 80, 80, fall=True)
    return 28

def f_scan(f, cv, p):
    v = p["v"]; c = HITP; k = f - 2
    if v == "check":                                                           # scan bar sweeps down the foe, tier pips light
        if k >= 0 and k <= 12:
            y = lerp(c[1] - 55, c[1] + 50, k / 12); cv.line("glow", [(c[0] - 40, y), (c[0] + 40, y)], 6, A(GOLD, .7)); cv.line("bright", [(c[0] - 40, y), (c[0] + 40, y)], 2, A(WHITE, 1))
        for j in range(3):
            if k >= 6 + j * 3: cv.ball((c[0] - 16 + j * 16, c[1] - 72), 4, a=1 if k < 22 else .5)
        if k >= 12: cv.arc_layers((HERO[0] + 18, HERO[1] - 4), 50, -1.1, 1.3, k - 12, life=(12, 9, 5), thick=(7, 5, 2))
    elif v == "assess":                                                        # reticle on the foe, pips, then the block arc
        r = lerp(56, 30, ease_out(clamp(k / 6)))
        if k >= 0:
            cv.ring(c, r, 2, A(GOLD, 1 if k < 20 else .5), squash=1)
            for q in range(4):
                a = q * math.pi / 2 + .25; cv.line("bright", [(c[0] + math.cos(a) * (r - 6), c[1] + math.sin(a) * (r - 6)), (c[0] + math.cos(a) * (r + 10), c[1] + math.sin(a) * (r + 10))], 2.5, A(WHITE, 1))
        for j in range(4):
            if k >= 6 + j * 2: cv.ember((c[0] + 40, c[1] - 30 + j * 10), 3, col=(255, 225, 140))
        if k >= 14: cv.arc_layers((HERO[0] + 18, HERO[1] - 4), 56, -1.25, 1.5, k - 14, life=(14, 10, 6))
    elif v == "scanner":                                                       # radar sweep wedge spreads from him
        if k >= 0:
            a = -1.0 + k * .12; o = (HERO[0] + 20, HERO[1] - 10)
            cv.poly("glow", [o, (o[0] + math.cos(a - .2) * 260, o[1] + math.sin(a - .2) * 260), (o[0] + math.cos(a) * 260, o[1] + math.sin(a) * 260)], A(GOLD, .4))
            cv.line("bright", [o, (o[0] + math.cos(a) * 260, o[1] + math.sin(a) * 260)], 2, A(WHITE, .9))
            if 6 <= k <= 9: cv.flash(c, 16)
            if k >= 8: cv.licks((c[0], c[1] + 46), f, 4, 6, 30, 30)
    elif v == "mark":                                                          # an X burns onto the weak spot
        if k >= 0:
            fade = 1 if k < 20 else .5; s_ = 18
            cv.bolt((c[0] - s_, c[1] - s_ - 6), (c[0] + s_, c[1] + s_ - 6), lerp(8, 4, clamp(k / 6)), fade)
            if k >= 2: cv.bolt((c[0] + s_ + 2, c[1] - s_ - 4), (c[0] - s_ + 3, c[1] + s_ - 8), lerp(8, 4, clamp((k - 2) / 6)), fade)
            if k in (0, 2): cv.flash((c[0], c[1] - 6), 22)
            cv.ring((c[0], c[1] - 6), 30, 1.5, A(GOLD, .8 * fade), squash=1)
    elif v == "stare":                                                         # glare from his eyes: two heat lines to the strongest foe
        e = (HERO[0] + 12, HERO[1] - 34)
        if 0 <= k <= 10:
            for j in (-3, 3): cv.bolt((e[0], e[1] + j), (c[0], c[1] - 20 + j * 2), lerp(4, 1.5, k / 10), 1 if k < 8 else .5)
            if k <= 1: cv.flash(e, 12)
        if k >= 10:
            cv.foe["shove"] = 4 if k < 14 else 0; cv.licks((c[0], c[1] + 46), f, 4, 6, 40, 30)
            for j in range(4):
                pts = [(c[0] - 28 + q * 7, c[1] - 40 + j * 16 + math.sin(q + f) * 3) for q in range(9)]; cv.line("bright", pts, 1.5, A((255, 225, 180), .6))
    elif v == "full":                                                          # grid sweeps the battlefield, every foe ringed
        if k >= 0:
            x = lerp(HERO[0] + 30, W + 20, clamp(k / 12))
            cv.line("glow", [(x, 40), (x, 240)], 8, A(GOLD, .6)); cv.line("bright", [(x, 40), (x, 240)], 2, A(WHITE, 1))
            for j in range(6):
                if x > HERO[0] + 40 + j * 40: cv.line("bright", [(HERO[0] + 40 + j * 40, 60), (HERO[0] + 40 + j * 40, 230)], 1, A(GOLD, .3))
            if k >= 8: cv.ring(c, 34, 2, A(GOLD, 1 if k < 20 else .5), squash=1)
    elif v == "eye":                                                           # a flame eye opens above him
        e = (HERO[0] + 4, HERO[1] - 86); op = ease_out(clamp(k / 5))
        if k >= 0:
            fade = 1 if k < 20 else .5
            top = [(e[0] - 26 + q * 52 / 12, e[1] - math.sin(q / 12 * math.pi) * 14 * op) for q in range(13)]
            bot = [(e[0] + 26 - q * 52 / 12, e[1] + math.sin(q / 12 * math.pi) * 10 * op) for q in range(13)]
            cv.poly("dark", [(x, y - 2) for x, y in top] + [(x, y + 2) for x, y in bot], A(DARK, .9)); cv.poly("glow", top + bot, A(RED, .8 * fade))
            cv.line("bright", top, 3, A(ORANGE, fade)); cv.line("bright", bot, 2.5, A(GOLD, fade))
            if op > .5: cv.ball((e[0] + 3, e[1]), 6 * op, a=fade)
            if k == 5: cv.flash(e, 16)
    return 30

def f_ignite(f, cv, p):
    v = p["v"]; c = HITP
    if v in ("ignite", "kindle"):                                              # spark(s) thrown from the palm catch on the foe
        n = 1 if v == "ignite" else 3; charge(cv, f, .45)
        for j in range(n):
            k = f - CH - j * 2; T = 5
            if 0 <= k < T: pos = path(k / T, PALM, (c[0] + j * 8 - 8, c[1] + j * 10), .5); cv.ball(pos, 3.5); cv.ember((pos[0] - 6, pos[1] + 2), 1.8)
            kh = k - T
            if kh >= 0:
                if kh <= 1: cv.flash((c[0] + j * 8 - 8, c[1] + j * 10), 18)
                sz = (6 + kh * .8 if v == "kindle" else 4 + kh * 1.4); sz = min(sz, 16)
                cv.licks((c[0] + j * 8 - 8, c[1] + 46), f, 3 if v == "kindle" else 5, sz, 30 + kh * 3, 20 + 10 * (v == "ignite"), seed=j)
        if v == "ignite" and 12 <= f <= 22:                                     # draw: a gold card-spark returns to his hand
            t = (f - 12) / 10; pos = path(t, c, PALM, -.2); cv.poly("bright", [(pos[0] - 4, pos[1] - 6), (pos[0] + 4, pos[1] - 6), (pos[0] + 4, pos[1] + 6), (pos[0] - 4, pos[1] + 6)], A(GOLD, 1))
        return CH + 22
    k = f - 2
    if v == "smolder":                                                         # dark smoke rolls off, low hidden glow
        cv.circ("glow", (c[0], c[1] + 30), 40, A(RED, .7))
        for j in range(7):
            ph = ((f + j * 4) % 16) / 16; pos = (c[0] - 26 + j * 9 + math.sin(ph * 4 + j) * 8, c[1] + 30 - ph * 100)
            cv.circ("bright", pos, 6 + ph * 12, A((58, 46, 50), .85 * (1 - ph)))
        for j in range(5): cv.ember((c[0] - 16 + j * 8, c[1] + 46 - (f + j * 2) % 6), 2.5, col=(255, 120, 40))
        if 0 <= k <= 1: cv.flash((c[0], c[1] + 30), 16)
    elif v == "fan":                                                           # gusts from his palm, foe flames double in size
        charge(cv, f, .4)
        for j in range(3):
            kk = f - CH - j
            if 0 <= kk <= 6:
                x = lerp(PALM[0] + 20, c[0] - 20, kk / 6); cv.crescent((x, HERO[1] - 30 + j * 26), 16, 3, -1, 1, A((255, 235, 200), .9), k="bright", sq=1.2)
        big = 2.0 if f >= CH + 7 else 1.0
        if f == CH + 7: cv.flash(c, 40)
        cv.licks((c[0], c[1] + 46), f, 6, 6 * big, 40 * big, 34)
    elif v == "backdraft":                                                     # foe flames suck inward, then blow out hard
        if f < 9: cv.gather(c, f, 1, 14, 60, 4, 7); cv.ball(c, 4 + f * .8)
        else:
            kk = f - 9; cv.foe["shove"] = 8 * ease_out(clamp(kk / 3)) if kk < 8 else 0
            if kk <= 1: cv.flash(c, 50)
            for j in range(7):
                a = -2.6 + j * .85; ln = 70 * ease_out(clamp(kk / 3)) * (1 - clamp((kk - 5) / 7))
                if ln > 2: cv.flame((c[0] + math.cos(a) * ln * .6, c[1] + math.sin(a) * ln * .6), 8, ln, a, seed=j)
            cv.embers(c, kk, 16, 10, 60, 80)
    elif v == "flashover":                                                     # the whole enemy side flashes over at once
        if 3 <= f <= 4: cv.override = Image.new("RGBA", (W * S, H * S), (255, 248, 230, 255)); return 30
        if f > 4:
            kk = f - 5
            for j in range(3):
                cc = (c[0] - 60 + j * 60, c[1] + 46 + (j % 2) * 6); cv.licks(cc, f, 5, 12 - min(kk, 8) * .5, 70, 34, seed=j * 3)
            if kk <= 6: cv.ring((c[0], c[1] + 46), lerp(30, 180, ease_out(kk / 6)), 4, A((255, 240, 210), 1), squash=.25)
        else:
            for j in range(3): cv.licks((c[0] - 60 + j * 60, c[1] + 46), f, 3, 5, 30, 20, seed=j)
    elif v == "stormburn":                                                     # Ember Storm: a burst of sparks rains over all foes
        charge(cv, f, .5)
        for j in range(10):
            kk = f - CH - (j % 4)
            if 0 <= kk <= 7:
                tgt = (c[0] - 70 + j * 18, c[1] + 30); pos = path(kk / 7, PALM, tgt, .9 + (j % 3) * .2); cv.ball(pos, 3); cv.ember((pos[0] - 4, pos[1] + 3), 1.5)
            if kk == 8: cv.flash((c[0] - 70 + j * 18, c[1] + 30), 10)
        if f >= CH + 10:
            for j in range(3): cv.licks((c[0] - 60 + j * 60, c[1] + 46), f, 3, 7, 34, 26, seed=j)
    return 30

def f_team(f, cv, p):
    v = p["v"]; cv.ally = dict(c=ALLY); k = f - 3
    if v == "skies":                                                           # feather motes stream to the ally; wings bloom on both
        for j in range(6):
            kk = k - j
            if 0 <= kk <= 7: pos = path(kk / 7, (HERO[0], HERO[1] - 30), (ALLY[0], ALLY[1] - 30), .5); cv.flame(pos, 3.5, 18, math.pi + .3, seed=j)
        if k >= 6:
            fade = 1 if k < 18 else .5
            for who in (HERO, ALLY):
                r = (who[0], who[1] - 12); wing(cv, r, 1, 44, fade, .05, n=5); wing(cv, r, -1, 40, fade, -.05, n=5)
            if k in (6, 7): cv.flash((ALLY[0], ALLY[1] - 12), 26)
    elif v == "rally":                                                         # a flare climbs from his palm, bursts, sparks rain on the team
        if 0 <= k <= 6: t = k / 6; pos = (PALM[0] - 10 * t, lerp(PALM[1], 40, ease_out(t))); cv.flame(pos, 6, 40, -math.pi / 2 - .1, seed=1)
        if k == 7: cv.flash((PALM[0] - 10, 40), 34)
        if 7 <= k <= 11: cv.star((PALM[0] - 10, 40), 50, 26, .3)
        for j in range(10):
            kk = k - 8 - (j % 3)
            if 0 <= kk <= 10: cv.ember((lerp(PALM[0] - 10, ALLY[0] - 10 + j * 14, kk / 10), lerp(40, HERO[1] - 30, ease_in(kk / 10))), 2.4, col=(255, 210, 120))
    elif v == "embers":                                                        # warm healing embers drift down on both
        for who in (HERO, ALLY):
            for j in range(8):
                ph = ((f + j * 3) % 14) / 14
                if f > 26: break
                cv.ember((who[0] - 24 + j * 7, lerp(who[1] - 90, who[1] + 30, ph)), 2.6 * (1 - ph) + .8, col=(255, 215, 140))
            if f in (8, 9): cv.flash((who[0], who[1] - 10), 20)
            cv.circ("glow", (who[0], who[1] - 10), 30, A(GOLD, .4 if f < 26 else .2))
    elif v == "rebirth":                                                       # a phoenix rises out of him and spreads
        cv.ally = None; c = (HERO[0], HERO[1] - 30 - min(max(k, 0), 10) * 4)
        if 0 <= k <= 1: cv.flash(HERO, 60)
        if k >= 0:
            fade = 1 if k < 20 else .5
            wing(cv, c, 1, 80, fade, .15 * math.sin(k * .5)); wing(cv, c, -1, 76, fade, -.15 * math.sin(k * .5))
            cv.flame((c[0] + 2, c[1] - 24), 9, 30, math.pi / 2, seed=3, a=fade)                          # head
            for j in range(3): cv.flame((c[0] - 6 + j * 6, c[1] + 50 + j * 4), 5, 46, -math.pi / 2 - .3 + j * .3, seed=j + 6, a=fade)   # tail
            cv.embers((HERO[0], HERO[1] + 20), k, 26, 12, 110, 90)
    return 30

# =================================================================== CARD TABLE
CARDS = {
    # -- shots from the palm
    "Fireball":          ("Fireball", f_fireball, {}),
    "SlowFireball":      ("Fireball", f_fireball, {"r": 1.25, "travel": 9, "simmer": 1, "smoke": 1}),
    "WrathOfTheFireball":("Fireball", f_fireball, {"r": 1.9, "travel": 8, "impact": 1, "big": 1.6}),
    "GatheringBlast":    ("Fireball", f_fireball, {"r": 1.4, "travel": 6, "split": 1, "simmer": 1}),
    "CinderToss":        ("Fireball", f_fireball, {"r": .65, "travel": 7, "arc": .6, "big": .7}),
    "AnkokusShadow":     ("Fireball", f_fireball, {"r": 1.1, "travel": 6, "shadow": 1}),
    "SparkVolley":       ("Volley", f_volley, {"n": 4, "size": .45, "gap": 2}),
    "FlameOrbs":         ("Volley", f_volley, {"n": 3, "size": .75, "gap": 3, "orbit": 1, "arc": .25}),
    "Wildfire":          ("Volley", f_volley, {"n": 1, "size": 1.0, "wild": 1, "scatter": 0}),
    "EmberStorm":        ("Target", f_ignite, {"v": "stormburn"}),
    "ScorchingRay":      ("Beam", f_beam, {"w": 9, "life": 10}),
    "BulletBurn":        ("Beam", f_beam, {"tracer": 1}),
    "Shockwave":         ("Wave", f_wave, {}),
    "ShockwaveRising":   ("Wave", f_wave, {"rise": 1, "R": 44, "travel": 7}),
    "PressureWave":      ("Wave", f_wave, {"rings": 1, "R": 34}),
    "Retaliate":         ("Counter", f_counter, {"v": "retaliate"}),
    "SearingCounter":    ("Counter", f_counter, {"v": "searing"}),
    "ReturnedToSender":  ("Counter", f_counter, {"v": "returned"}),
    "BankedStrike":      ("Counter", f_counter, {"v": "banked"}),
    "FeatherDart":       ("Feathers", f_feather, {"n": 1}),
    "PinionBarrage":     ("Feathers", f_feather, {"n": 7}),
    # -- melee / impact
    "TalonDash":         ("Talon", f_talon, {"v": "dash"}),
    "Swoop":             ("Talon", f_talon, {"v": "swoop"}),
    "TalonFlurry":       ("Talon", f_talon, {"v": "flurry"}),
    "ScanStrike":        ("Talon", f_talon, {"v": "scan"}),
    "PickYourMoment":    ("Talon", f_talon, {"v": "moment"}),
    "GemSmash":          ("Gem", f_gem, {"v": "smash"}),
    "CrackTheGem":       ("Gem", f_gem, {"v": "crack"}),
    "FinalGem":          ("Gem", f_gem, {"v": "final"}),
    "SunpoGem":          ("Gem", f_gem, {"v": "sunpo"}),
    "Conflagration":     ("Detonate", f_detonate, {"v": "conflag"}),
    "Meltdown":          ("Detonate", f_detonate, {"v": "melt"}),
    "Skyfall":           ("Dive", f_skyfall, {}),
    # -- body: block arcs
    "WingGuard":         ("Shield", f_shield, {"v": "wing"}),
    "SteadyBreath":      ("Shield", f_shield, {"v": "breath"}),
    "SitStill":          ("Shield", f_shield, {"v": "still"}),
    "PyreGuard":         ("Shield", f_shield, {"v": "pyre"}),
    "Updraft":           ("Shield", f_shield, {"v": "updraft"}),
    "Scald":             ("Shield", f_shield, {"v": "scald"}),
    # -- body: intercept walls
    "FlameScreen":       ("Wall", f_wall, {"v": "screen"}),
    "WallOfFlame":       ("Wall", f_wall, {"v": "wall"}),
    "CinderWall":        ("Wall", f_wall, {"v": "cinder"}),
    "BlazeNet":          ("Wall", f_wall, {"v": "net"}),
    "SearTheAir":        ("Wall", f_wall, {"v": "sear"}),
    "MirrorFlame":       ("Wall", f_wall, {"v": "mirror"}),
    "FiveHours":         ("Wall", f_wall, {"v": "fivehours"}),
    "CoverFire":         ("Team", f_wall, {"v": "cover"}),
    # -- rings / auras
    "RingOfFire":        ("Ring", f_ring, {"v": "ring"}),
    "CinderAura":        ("Ring", f_ring, {"v": "aura"}),
    "HeatHaze":          ("Ring", f_ring, {"v": "haze"}),
    # -- focus / Simmer / Kouji
    "Meditation":        ("Focus", f_focus, {"v": "meditate"}),
    "DeepFocus":         ("Focus", f_focus, {"v": "deep"}),
    "HoldTheFlame":      ("Focus", f_focus, {"v": "hold"}),
    "PatientFlame":      ("Focus", f_focus, {"v": "patient"}),
    "PilotLight":        ("Focus", f_focus, {"v": "pilot"}),
    "KoujisLesson":      ("Focus", f_focus, {"v": "lesson"}),
    "KoujisTip":         ("Focus", f_focus, {"v": "tip"}),
    "OrderOfTheAviators":("Focus", f_focus, {"v": "aviators"}),
    # -- power pillars
    "WhiteHeat":         ("Power", f_pillar, {"v": "white"}),
    "Everburn":          ("Power", f_pillar, {"v": "everburn"}),
    "LingeringFlame":    ("Power", f_pillar, {"v": "linger"}),
    "SlowRoast":         ("Power", f_pillar, {"v": "roast"}),
    "Flashpoint":        ("Power", f_pillar, {"v": "flashpoint"}),
    "MastersFlame":      ("Power", f_pillar, {"v": "masters"}),
    "ApexPredator":      ("Power", f_pillar, {"v": "apex"}),
    # -- wings
    "WingsForm":         ("Wings", f_wings, {"v": "form"}),
    "LiftOff":           ("Wings", f_wings, {"v": "liftoff"}),
    "Slipstream":        ("Wings", f_wings, {"v": "slip"}),
    "Tailwind":          ("Wings", f_wings, {"v": "tail"}),
    "Thermal":           ("Wings", f_wings, {"v": "thermal"}),
    "Stormfront":        ("Wings", f_wings, {"v": "storm"}),
    "Wingspan":          ("Wings", f_wings, {"v": "span"}),
    "HawksEye":          ("Wings", f_wings, {"v": "eye"}),
    "Ascendant":         ("Wings", f_wings, {"v": "ascend"}),
    # -- scan / threat
    "ThreatCheck":       ("Scan", f_scan, {"v": "check"}),
    "ThreatAssessment":  ("Scan", f_scan, {"v": "assess"}),
    "ThreatScanner":     ("Scan", f_scan, {"v": "scanner"}),
    "MarkTheWeakSpot":   ("Scan", f_scan, {"v": "mark"}),
    "StareDown":         ("Scan", f_scan, {"v": "stare"}),
    "FullScan":          ("Scan", f_scan, {"v": "full"}),
    "MastersEye":        ("Scan", f_scan, {"v": "eye"}),
    # -- on the target
    "Ignite":            ("Target", f_ignite, {"v": "ignite"}),
    "Kindle":            ("Target", f_ignite, {"v": "kindle"}),
    "Smolder":           ("Target", f_ignite, {"v": "smolder"}),
    "FanTheFlames":      ("Target", f_ignite, {"v": "fan"}),
    "Backdraft":         ("Target", f_ignite, {"v": "backdraft"}),
    "Flashover":         ("Target", f_ignite, {"v": "flashover"}),
    # -- team
    "SharedSkies":       ("Team", f_team, {"v": "skies"}),
    "RallyingFlame":     ("Team", f_team, {"v": "rally"}),
    "PhoenixEmbers":     ("Team", f_team, {"v": "embers"}),
    "PhoenixRebirth":    ("Team", f_team, {"v": "rebirth"}),
}
# cards that keep an existing effect (already in game) -> their existing preview GIF
KEEP = {"Fireball": "fireball", "FlameShield": "flame_shield", "FireWings": "flight_gain", "TalonDash": "talon_dash", "Detonate": "detonate", "Dive": "dive"}

def render(name):
    fam, fn, p = CARDS[name]
    n = fn(0, Cv(), p)
    frames = []
    for f in range(n):
        cv = Cv(); fn(f, cv, p); frames.append(cv.compose())
    os.makedirs("out/cards", exist_ok=True)
    frames[0].save(f"out/cards/{name}.gif", save_all=True, append_images=frames[1:], duration=1000 // FPS, loop=0)
    return n

def gallery():
    loc = json.load(open("../RedHawkMod/RedHawkMod/localization/eng/cards.json", encoding="utf-8"))
    def desc(card):
        key = "REDHAWKMOD-" + re.sub(r"(?<!^)(?=[A-Z])", "_", card).upper() + ".description"
        return re.sub(r"\[/?\w+\]|\{[^}]*\}", "#", loc.get(key, "")).replace("\n", " ")
    groups = {}
    for c, (fam, _, _) in CARDS.items():
        if c in KEEP: continue
        groups.setdefault(fam, []).append((c, f"{c}.gif"))
    groups.setdefault("Kept (already in game)", [(c, f"../{g}.gif") for c, g in KEEP.items()])
    html = ["<!doctype html><meta charset=utf-8><title>RedHawk card VFX</title><style>body{background:#141012;color:#eee;font:14px system-ui;margin:16px}"
            "h2{border-bottom:1px solid #444;margin-top:28px}.g{display:flex;flex-wrap:wrap;gap:12px}.c{width:290px}.c img{width:290px;border-radius:6px;display:block}"
            ".n{font-weight:700;margin-top:4px}.d{color:#aaa;font-size:12px}</style><h1>RedHawk card VFX previews</h1>"
            "<p>Shots leave the palm at 0.25 s (frame 5). Grey boxes are stand-ins: left = RedHawk, right = enemy, far left = co-op ally.</p>"]
    for fam, cards in groups.items():
        html.append(f"<h2>{fam} ({len(cards)})</h2><div class=g>")
        for c, src in cards: html.append(f"<div class=c><img src='{src}'><div class=n>{c}</div><div class=d>{desc(c)}</div></div>")
        html.append("</div>")
    open("out/cards/index.html", "w", encoding="utf-8").write("\n".join(html))

if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    names = sys.argv[1:] or [c for c in CARDS if c not in KEEP]
    for nm in names: print(nm, render(nm), flush=True)
    gallery()
