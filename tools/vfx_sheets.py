"""Pre-rendered in-combat VFX for the book-moment cards (v2). Replaces their RedHawkCardVfx drawing.

Each effect is drawn in the battle preview space (420x300, HERO=(110,175), FOE=(330,175), game px = 2.4 x unit)
with the painted-light toolkit from scene_art (soft additive glow, bloom, particles), frame by frame, for exactly
VfxTiming's Total frames, so the hit frame (when the card deals damage) is unchanged. Layers are pinned to the hero,
the target, or stretched between them (see Logic/SheetVfxRules.cs). Output: images/vfx/<card>_<layer>.png sheets +
images/vfx/manifest.json. RedHawk is never drawn here (he is on screen); Kouji comes from the user's cut-outs.

    python tools/vfx_sheets.py                 # all
    python tools/vfx_sheets.py final_gem       # one, plus tools/out/vfx/<name>.gif battle preview
"""
import json, math, os, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import scene_art as A
from scene_art import Sc, osc, TAU, RED, ORANGE, GOLD, HOT, FIRE, BLUE_FIRE, PURPLE

OUT = os.path.join(HERE, "..", "RedHawkMod", "RedHawkMod", "images", "vfx")
HERO, FOE, PALM = (110, 175), (330, 175), (110, 190)
COLS = 6
SILVER = (210, 216, 230)


def ramp(f, a, b):
    return max(0.0, min(1.0, (f - a) / float(b - a))) if b != a else float(f >= a)


def env(f, a, b, c, d):
    """0 before a, rises to 1 at b, holds, falls to 0 at d."""
    return ramp(f, a, b) * (1 - ramp(f, c, d))


def ease_out(t):
    return 1 - (1 - t) ** 3


def impact(s, c, r, k, seed=0, col=GOLD):
    """Hit burst k in [0,1] after contact: white core, spikes, shock ring, sparks."""
    if k <= 0 or k >= 1:
        return
    rnd = random.Random(seed)
    s.glow(c, r * (1.4 + k), col, 1.3 * (1 - k))
    s.circle(c, r * .45 * (1 - k) ** .5, HOT, (1 - k) ** .6, add=True, blur=r * .08)
    s.ring(c, r * (.4 + 1.3 * ease_out(k)), r * .09 * (1 - k) + .3, HOT, .9 * (1 - k), add=True, blur=.4)
    for i in range(12):
        a = rnd.uniform(0, TAU); L = r * rnd.uniform(.8, 1.8) * ease_out(min(1, k * 2.5)); w = r * .06 * (1 - k)
        p0 = (c[0] + math.cos(a) * r * .2, c[1] + math.sin(a) * r * .2)
        p1 = (c[0] + math.cos(a) * L, c[1] + math.sin(a) * L)
        nx, ny = -math.sin(a) * w, math.cos(a) * w
        s.poly([(p0[0] + nx, p0[1] + ny), p1, (p0[0] - nx, p0[1] - ny)], HOT, (1 - k) ** .7, add=True)
    for i in range(16):
        a = rnd.uniform(0, TAU); d = r * (.3 + 1.6 * ease_out(k)) * rnd.uniform(.6, 1.2)
        p = (c[0] + math.cos(a) * d, c[1] + math.sin(a) * d + 10 * k * k)
        s.line([p, (p[0] - math.cos(a) * 3, p[1] - math.sin(a) * 3)], .7, col, 1 - k, add=True)


def kouji(view, flip=False):
    im = A.kouji(view)
    return im.transpose(Image.FLIP_LEFT_RIGHT) if flip else im


def text_slam(s, txt, c, size, f, f0, f1, col=(255, 244, 220), stroke=(120, 20, 10), rot=0):
    """Manga shout: slams in big (overshoot), holds, fades."""
    k = ramp(f, f0, f0 + 3)
    if f < f0 or f > f1:
        return
    sc = 1.6 - .6 * ease_out(k)
    a = min(1, k * 2) * (1 - ramp(f, f1 - 4, f1))
    s.text(txt, c, size * sc, col, a, rot=rot, stroke=stroke, sw=size * .09)


# ==================================================================== effects: draw(s, f, layer)
def koujis_tip(s, f, L):
    """Empty the Trash: Kouji pops in, crumpled thoughts burst out of Koya's head, Kouji torches them to ash."""
    T = 28
    kp = (58, 96)
    pop = env(f, 0, 3, 22, 27)
    if pop > 0:
        s.glow(kp, 26, (255, 230, 190), .7 * pop)
        if f <= 3:
            s.ring(kp, 6 + f * 6, 1.2, HOT, 1 - f / 4, add=True)
        s.sprite(kouji("front"), (kp[0], kp[1] + 30), 62 * (.6 + .4 * ease_out(ramp(f, 0, 3))), anchor=(.5, 1), a=pop,
                 rim=(255, 220, 170), shadow=False)
    head = (114, 118)
    for i in range(9):  # thoughts: crumpled paper balls
        r = random.Random(40 + i)
        t0 = 2 + i * .7
        t = ramp(f, t0, t0 + 10)
        if t <= 0:
            continue
        x = head[0] + r.uniform(-34, 40) * ease_out(t)
        y = head[1] - 6 - 56 * ease_out(t) + r.uniform(-6, 6) * t
        burn = ramp(f, 9 + i * .3, 15 + i * .3)
        gone = ramp(f, 15 + i * .4, 18 + i * .4)
        if gone < 1:
            sz = r.uniform(5, 7) * (1 - .5 * burn)
            pts = [(x + math.cos(j / 9 * TAU + r.random() * .6 + f * .3) * sz * r.uniform(.75, 1.1),
                    y + math.sin(j / 9 * TAU + r.random() * .6 + f * .3) * sz * r.uniform(.75, 1.1)) for j in range(9)]
            paper = tuple(int(c * (1 - .8 * burn)) for c in (242, 234, 214))
            s.poly(pts, paper, 1 - gone, outline=(30, 24, 22), ow=.35)
            if burn > 0:
                s.flame((x, y + sz * .5), sz * (2 + 2 * burn), sz * .9, -90, f / 8, i, a=min(1, burn * 3) * (1 - gone))
        if burn > .5:  # ash flakes drifting down
            for j in range(4):
                q = ramp(f, 15 + i * .4, T)
                rr = random.Random(i * 10 + j)
                s.poly([(x + rr.uniform(-5, 5) + 2 * math.sin(f * .4 + j), y + 30 * q + rr.uniform(-3, 3) + d)
                        for d in (0, .8, 1.4)][:2] + [(x + rr.uniform(-5, 5), y + 30 * q + 1.2)], (40, 34, 34), (1 - ramp(f, 22, T)) * .9)
    fire = env(f, 8, 10, 15, 18)   # Kouji's fire stream into the thoughts
    if fire > 0:
        beak = (kp[0] + 2, kp[1] - 2)
        tgt = (head[0] + 4, head[1] - 46)
        for j in range(5):
            u = j / 5
            p = (beak[0] + (tgt[0] - beak[0]) * u, beak[1] + (tgt[1] - beak[1]) * u + math.sin(f + j) * 1.5)
            s.flame(p, 22, 7, math.degrees(math.atan2(tgt[1] - beak[1], tgt[0] - beak[0])), f / 6, j, a=fire)
        s.glow(tgt, 22, ORANGE, fire)


def deep_focus(s, f, L):
    """Empty Mind: a hush falls round him: darkness closes in, calm ripples, one perfectly still flame."""
    T = 28
    a = env(f, 0, 4, 22, T)
    d = np.sqrt((s.xx - HERO[0]) ** 2 + ((s.yy - HERO[1]) * 1.2) ** 2)
    m = np.clip((d - 46) / 40, 0, 1) * np.clip((118 - d) / 30, 0, 1) * .72 * a   # darkness closing in, soft outer edge
    s._apply(m, (6, 4, 10), False)
    for i in range(3):
        t = ramp(f, 2 + i * 6, 2 + i * 6 + 16)
        if 0 < t < 1:
            s.ring((HERO[0], 232), 10 + 70 * ease_out(t), 1.4 * (1 - t) + .3, (220, 230, 255), .8 * (1 - t), add=True, blur=.4, squash=.22)
    c = (HERO[0] + 2, HERO[1] + 6)
    if a > 0:
        s.flame(c, 16 * a, 4.2, -90, 0, 0, sway=.02, a=a)   # perfectly still
    for i in range(10):  # stray thoughts drift off and vanish
        r = random.Random(i); t = ramp(f, i * .8, i * .8 + 12)
        if 0 < t < 1:
            p = (HERO[0] + r.uniform(-20, 20) + r.choice((-1, 1)) * 30 * t, HERO[1] - 50 - 26 * t)
            s.line([(p[0] + q * 1.5, p[1] + math.sin(q * 2 + f * .5) * 1.2) for q in range(-2, 3)], .7, (200, 200, 220), .8 * (1 - t))
    text_slam(s, "EMPTY MIND!!", (HERO[0], 40), 20, f, 1, 20, col=(255, 250, 245), stroke=(40, 30, 60))


def steady_breath(s, f, L):
    """Waterfall Training: a waterfall crashes onto him; steam pours off his skin as his heat fights the cold."""
    T = 30
    head = (HERO[0] + 4, HERO[1] - 52)
    wa = env(f, 0, 2, 16, 22)
    if wa > 0:
        s.poly([(head[0] - 20, -10), (head[0] + 22, -10), (head[0] + 26, head[1] + 4), (head[0] - 24, head[1] + 4)], (130, 180, 215), .45 * wa, blur=2)
        for i in range(60):
            r = random.Random(i); x = r.uniform(head[0] - 20, head[0] + 22); ln = r.uniform(14, 30)
            y0 = ((r.random() + f * .09 * r.choice((1, 1.4))) % 1) * (head[1] + 20) - 20
            s.line([(x, y0), (x + .3, min(y0 + ln, head[1] + 6))], r.uniform(.5, 1.6), r.choice(((170, 215, 240), (230, 245, 255))), .8 * wa)
        for i in range(26):  # splash crown and water sheeting down his body
            r = random.Random(100 + i); t = ((f * .11 + r.random()) % 1)
            a = math.radians(r.uniform(190, 350)); dd = 4 + 26 * t
            p = (head[0] + math.cos(a) * dd, head[1] + 4 + math.sin(a) * dd * .5 + 46 * t * t)
            s.circle(p, r.uniform(.6, 1.4), (230, 245, 255), .9 * (1 - t) * wa)
        for i in range(12):
            r = random.Random(200 + i); x = HERO[0] + r.uniform(-24, 28); y = head[1] + ((r.random() + f * .1) % 1) * 100
            s.line([(x, y), (x, y + 10)], 1.2, (210, 235, 250), .5 * wa)
        s.ellipse((HERO[0], 232), 44, 7, (220, 240, 252), .5 * wa, blur=2)
    heat = env(f, 4, 8, 24, T)
    s.glow((HERO[0], HERO[1]), 50, (255, 120, 50), .55 * heat)
    for i in range(22):  # steam rising off his skin
        r = random.Random(300 + i); t0 = 4 + r.uniform(0, 14); t = ramp(f, t0, t0 + 12)
        if 0 < t < 1:
            p = (HERO[0] + r.uniform(-26, 26) + 6 * math.sin(t * 5 + i), HERO[1] + r.uniform(-50, 30) - 40 * t)
            s.circle(p, 4 + 12 * t, (244, 240, 236), .62 * math.sin(math.pi * t), blur=2 + 3 * t)
    if f == 6:
        s.ring(HERO, 40, 2, (200, 230, 255), .8, add=True, blur=.6)


def final_gem(s, f, L):
    """Tear, Fire, Impact. span: the tear, then the fire comet arcing onto the target. foe: the gem shatters."""
    H = 10
    if L == "span":
        if f < 5:  # the tear, glinting by his eye
            t = ramp(f, 0, 4)
            p = (HERO[0] + 6 - 6 * t, HERO[1] - 54 + 8 * t)
            s.glow(p, 7, (150, 200, 255), 1 - t * .5)
            s.poly([(p[0] - 1.3, p[1] - 2.2), (p[0] + 1.3, p[1] + .4), (p[0], p[1] + 2), (p[0] - 1.3, p[1] + .4)], (210, 235, 255), outline=(30, 40, 70), ow=.3)
        k = ramp(f, 2, H)   # the dive: up, then straight down onto the target's head
        if 0 < k < 1 or f == H:
            def path(t):
                x = HERO[0] + (FOE[0] - HERO[0]) * t
                y = HERO[1] - 40 - 90 * math.sin(math.pi * min(t, .75) / 1.5) + 70 * max(0, t - .5) ** 2 * 4 * 0
                return (x, HERO[1] - 40 - 110 * math.sin(math.pi * t * .9) + (FOE[1] - 40 - HERO[1] + 40) * t * t)
            for j in range(14):
                tj = k - j * .035
                if tj <= 0:
                    continue
                p = path(tj); p2 = path(max(0, tj - .02))
                ang = math.degrees(math.atan2(p2[1] - p[1], p2[0] - p[0]))
                s.flame(p, 30 - j * 1.6, 9 - j * .45, ang, f / 7, j, a=(1 - j / 14) * (1 - ramp(f, H, H + 2)))
            head = path(k)
            s.glow(head, 22, HOT, .9)
            s.circle(head, 4.5, HOT, add=True, blur=.8)
        if H <= f < H + 6:   # fading streak afterglow
            a = 1 - ramp(f, H, H + 6)
            s.line([(FOE[0] - 40, FOE[1] - 160), (FOE[0], FOE[1] - 40)], 6 * a, ORANGE, .6 * a, add=True, blur=2)
        return
    g = (FOE[0], FOE[1] - 40)   # the gem, on the forehead
    pre = ramp(f, 3, H)
    if f < H:
        s.glow(g, 14 + 10 * pre, PURPLE, .5 + .6 * pre)
        s.poly([(g[0], g[1] - 6), (g[0] + 5, g[1]), (g[0], g[1] + 6), (g[0] - 5, g[1])], (170, 120, 240), outline=(30, 10, 40))
        return
    k = ramp(f, H, H + 16)
    if f == H:   # hard white frame on contact
        s.circle(g, 70, HOT, .95, add=True, blur=10)
    impact(s, g, 50, ramp(f, H, H + 12), seed=3, col=(255, 200, 120))
    rnd = random.Random(5)
    for i in range(12):   # crack web glowing on the body
        a = rnd.uniform(0, math.pi); Ln = rnd.uniform(30, 60) * ease_out(min(1, k * 3)); pts = [g]
        for j in range(1, 4):
            pts.append((g[0] + math.cos(a + rnd.uniform(-.3, .3)) * Ln * j / 3, g[1] + math.sin(a + rnd.uniform(-.3, .3)) * Ln * j / 3))
        s.line(pts, 1.8 * (1 - k) + .4, ORANGE, 1 - k, add=True, blur=.3)
    for i in range(18):   # gem shards
        a = rnd.uniform(0, TAU); v = rnd.uniform(40, 90); t = ramp(f, H, H + 18)
        p = (g[0] + math.cos(a) * v * ease_out(t), g[1] + math.sin(a) * v * ease_out(t) * .8 + 50 * t * t)
        sz = rnd.uniform(1.4, 3.2); rot = rnd.uniform(0, 6) + t * 8
        s.poly([(p[0] + math.cos(rot + q * 2.1) * sz * (1.6 if q == 0 else 1), p[1] + math.sin(rot + q * 2.1) * sz) for q in range(3)],
               (200, 160, 255), 1 - ramp(f, H + 12, H + 20), outline=(40, 10, 70), ow=.2)
    for i in range(14):   # flames bursting out of the cracks, then a thousand tons of ash
        a = rnd.uniform(-math.pi, 0); d = rnd.uniform(10, 40)
        b = (g[0] + math.cos(a) * d * .8, g[1] + 10 + math.sin(a) * d * .3 + 30)
        fl = env(f, H + 1, H + 4, H + 12, H + 20)
        s.flame(b, (20 + 10 * rnd.random()) * fl, 5 * fl + .1, -90 + rnd.uniform(-20, 20), f / 6, i, a=fl)
    ash = ramp(f, H + 6, 32)
    for i in range(40):
        r = random.Random(500 + i)
        p = (FOE[0] + r.uniform(-50, 50) + 10 * math.sin(i + ash * 4), FOE[1] + r.uniform(-60, 50) - 70 * ash * r.uniform(.5, 1.2))
        s.circle(p, r.uniform(.6, 1.5), (40, 34, 38), .9 * env(f, H + 6, H + 9, 26, 32))
    text_slam(s, "KRAKOOOM", (FOE[0] - 6, FOE[1] - 100), 22, f, H, H + 16, rot=-8)


def stare_down(s, f, L):
    """Bombastic Side-Eye: Kouji appears at his shoulder and gives the target the side-eye; it flinches."""
    if L == "hero":
        a = env(f, 0, 3, 24, 30)
        kp = (HERO[0] + 72, HERO[1] - 58)
        if a > 0:
            s.speedlines(kp, 40, 22, (255, 240, 250), .35 * a, seed=f // 3, w=.6, length=40)
            s.glow(kp, 30, (190, 140, 230), .6 * a)
            s.sprite(kouji("side", flip=True), (kp[0], kp[1] + 30), 62 * (.7 + .3 * ease_out(ramp(f, 0, 3))), anchor=(.5, 1), a=a,
                     rim=(255, 210, 150), shadow=False)
            gl = env(f, 5, 7, 9, 12)   # the glint in the side-eye
            ep = (kp[0] + 9, kp[1] - 9)
            if gl > 0:
                s.glow(ep, 7, GOLD, gl)
                for ang in (0, 90, 45, 135):
                    r = (5 if ang % 90 == 0 else 2.5) * gl
                    s.line([(ep[0] - math.cos(math.radians(ang)) * r, ep[1] - math.sin(math.radians(ang)) * r),
                            (ep[0] + math.cos(math.radians(ang)) * r, ep[1] + math.sin(math.radians(ang)) * r)], .6, HOT, gl, add=True)
            text_slam(s, "...", (kp[0] - 22, kp[1] - 26), 16, f, 4, 26, col=(255, 255, 255), stroke=(30, 20, 40))
        return
    k = env(f, 8, 11, 22, 30)   # the target shrinks under the stare
    if k > 0:
        s.radial((FOE[0], FOE[1] - 10), 70, (60, 20, 90), .55 * k, add=False)
        for i in range(3):
            t = ramp(f, 8 + i * 3, 8 + i * 3 + 10)
            if 0 < t < 1:
                s.ring((FOE[0], FOE[1] - 10), 70 - 50 * t, 1.6, (200, 140, 255), .7 * (1 - t) * k, add=True, blur=.4)
        sw = (FOE[0] + 30, FOE[1] - 66 + 6 * ramp(f, 10, 20))   # sweat drop
        s.poly([(sw[0], sw[1] - 5), (sw[0] + 3, sw[1] + 1), (sw[0], sw[1] + 3.5), (sw[0] - 3, sw[1] + 1)], (180, 220, 255), k, outline=(20, 30, 60), ow=.4)


def full_scan(s, f, L):
    """Flame Signatures: the world goes black; outlines with flames inside (his gold, the target's purple)."""
    T = 30
    a = env(f, 0, 4, 24, T)
    if L == "dark":
        s.rgb[:] = 0; s.al[:] = .82 * a
        return
    if L == "hero":
        s.flame((HERO[0], HERO[1] + 4), 26 * a, 6.5, -90, f / 10, 1, pal=((200, 120, 20), (250, 190, 40), (255, 235, 120), HOT), a=a)
        t = ramp(f, 2, 20)  # scan pulse from his eyes
        if 0 < t < 1:
            s.ring((HERO[0] + 6, HERO[1] - 52), 10 + 140 * ease_out(t), 1.6, (255, 200, 80), .8 * (1 - t), add=True, blur=.6)
        return
    if a <= 0:
        return
    im, d = s.mask(); P = s.P; k = s.k   # the target as a white outline with a purple flame
    x, y, h = FOE[0], FOE[1] + 58, 120
    hr = h * .12; hc = (x, y - h + hr)
    d.ellipse([P(hc)[0] - hr * k, P(hc)[1] - hr * k * 1.1, P(hc)[0] + hr * k, P(hc)[1] + hr * k * 1.1], fill=255)
    sh = y - h * .72
    d.polygon([P(q) for q in ((x - h * .06, sh - h * .05), (x + h * .06, sh - h * .05), (x + h * .24, sh), (x + h * .26, sh + h * .1),
                               (x + h * .17, y - h * .32), (x + h * .15, y), (x + h * .03, y), (x, y - h * .3), (x - h * .03, y),
                               (x - h * .15, y), (x - h * .17, y - h * .32), (x - h * .26, sh + h * .1), (x - h * .24, sh))], fill=255)
    lit = ramp(f, 6, 10)   # revealed when the pulse reaches it
    A.outline(s, im, 1.2, (235, 240, 255), .95 * a * lit)
    s.flame((x, y - h * .45), 34 * lit, 8, -90, f / 10, 2, pal=((90, 30, 150), (140, 60, 220), (200, 140, 255), (240, 220, 255)), a=a * lit)
    s.radial((x, y - h * .5), 60, (120, 40, 200), .45 * a * lit)


def phoenix_rebirth(s, f, L):
    """Blue Inferno: he erupts out of the goblin pile in blue fire; goblins fly; icy blue light."""
    T = 30
    c = (HERO[0], HERO[1] + 10)
    k = ramp(f, 2, 18)
    if f <= 3:
        s.circle(c, 30 + f * 20, (200, 230, 255), .8, add=True, blur=8)
    s.glow(c, 60 + 40 * k, (60, 130, 255), 1.2 * (1 - ramp(f, 14, T)))
    s.rays(c, 22, 8, 150 * ease_out(k) + 1, (140, 200, 255), .6 * (1 - k), rot=f * 2, seed=4, width=3)
    s.ring(c, 20 + 120 * ease_out(k), 3 * (1 - k) + .3, (200, 235, 255), 1 - k, add=True, blur=.6, squash=.5)
    for i in range(14):   # blue flame tongues erupting outward
        rj = random.Random(i)
        a = -90 + (i - 6.5) * 24 + rj.uniform(-12, 12)
        fl = env(f, 1 + rj.uniform(0, 2), 4 + rj.uniform(0, 2), 12, 22 + rj.uniform(0, 6))
        b = (c[0] + math.cos(math.radians(a)) * 18, c[1] + math.sin(math.radians(a)) * 12)
        s.flame(b, (60 + 50 * rj.random()) * fl, (4 + 3 * rj.random()) * fl + .1, a, f / 5, i, pal=BLUE_FIRE, a=fl, sway=.22)
    for i in range(8):   # goblins flung out of the pile
        r = random.Random(60 + i)
        a = math.radians(r.uniform(-170, -10)); v = r.uniform(90, 160); t = ramp(f, 2, 22)
        p = (c[0] + math.cos(a) * v * ease_out(t), c[1] + 30 + math.sin(a) * v * ease_out(t) * .7 + 140 * t * t)
        rr = r.uniform(11, 15); rot = r.uniform(0, 6) + t * 6
        al = 1 - ramp(f, 18, 26)
        body = [(p[0] + math.cos(rot + j / 10 * TAU) * rr * (1.3 if j % 5 == 0 else .9), p[1] + math.sin(rot + j / 10 * TAU) * rr) for j in range(10)]
        s.poly(body, (36, 52, 36), al, outline=(4, 6, 4))
        for sg in (-1, 1):
            ea = rot + sg * 1.0
            s.poly([(p[0] + math.cos(ea) * rr * .8, p[1] + math.sin(ea) * rr * .8), (p[0] + math.cos(ea + sg * .25) * rr * 1.9, p[1] + math.sin(ea + sg * .25) * rr * 1.9),
                    (p[0] + math.cos(ea + sg * .5) * rr * .8, p[1] + math.sin(ea + sg * .5) * rr * .8)], (36, 52, 36), al, outline=(4, 6, 4))
        s.flame((p[0], p[1] - rr * .5), 12 * al, 3, -90, f / 6, i, pal=BLUE_FIRE, a=al * .9)
    for i in range(10):   # blue fire left burning round his feet
        b = (c[0] - 40 + i * 9, 232)
        fl = env(f, 6, 10, 24, T)
        s.flame(b, (12 + 6 * osc(f / 12, 1, i)) * fl, 3.5 * fl + .1, -90, f / 8, i, pal=BLUE_FIRE, a=fl)
    eye = env(f, 3, 5, 10, 16)   # icy blue eyes flaring
    if eye > 0:
        e = (HERO[0] + 10, HERO[1] - 55)
        s.glow(e, 10, (150, 220, 255), eye)
        s.line([(e[0] - 10 * eye, e[1]), (e[0] + 10 * eye, e[1])], .6, HOT, eye, add=True)
    for i in range(30):
        r = random.Random(800 + i); t = ramp(f, r.uniform(2, 12), 30)
        if 0 < t < 1:
            p = (c[0] + r.uniform(-70, 70), c[1] + r.uniform(-20, 40) - 100 * t)
            s.circle(p, r.uniform(.6, 1.3), (180, 225, 255), 1 - t, add=True)


def talon_flurry(s, f, L):
    """Nanobot Gauntlets. hero: silver nanobots swarm onto his fists. foe: a flurry of armoured punches lands."""
    H = 6
    if L == "hero":
        for gc in ((HERO[0] + 34, HERO[1] - 22), (HERO[0] - 26, HERO[1] + 6)):
            for i in range(60):
                r = random.Random(i + int(gc[0])); t = ramp(f, r.uniform(0, 2), r.uniform(4, 6))
                a = r.uniform(0, TAU) + t * 3; d = 40 * (1 - ease_out(t)) + r.uniform(0, 6)
                p = (gc[0] + math.cos(a) * d, gc[1] + math.sin(a) * d * .8)
                sz = r.uniform(.6, 1.1); al = 1 - ramp(f, 14, 22)
                s.poly([(p[0] - sz, p[1] - sz), (p[0] + sz, p[1] - sz), (p[0] + sz, p[1] + sz), (p[0] - sz, p[1] + sz)], r.choice((SILVER, (160, 166, 182))), al)
            g = env(f, 4, 6, 16, 22)
            if g > 0:
                s.glow(gc, 18, ORANGE, g)
                for kk in range(3):
                    s.line([(gc[0] - 6, gc[1] - 4 + kk * 4), (gc[0] + 6, gc[1] - 4 + kk * 4)], .8, ORANGE, g, add=True)
        return
    for j in range(5):   # five rapid punches, alternating heights
        hf = H + j * 2.6
        k = ramp(f, hf, hf + 7)
        if f < hf - 2 or k >= 1:
            continue
        p = (FOE[0] - 14 + (j % 2) * 10, FOE[1] - 40 + (j % 3) * 22)
        if f < hf:   # the silver fist streaking in
            t = ramp(f, hf - 2, hf)
            q = (p[0] - 50 * (1 - t), p[1])
            s.line([(q[0] - 40, q[1]), q], 7, SILVER, .5 * t, blur=1.5)
            s.circle(q, 6, SILVER, t, outline=(20, 20, 26), ow=.6)
            for kk in range(3):
                s.line([(q[0] - 5, q[1] - 3 + kk * 3), (q[0] + 4, q[1] - 3 + kk * 3)], .5, ORANGE, t, add=True)
            continue
        impact(s, p, 26, k, seed=j, col=(255, 200, 140))
        if k < .3:
            s.circle(p, 7, SILVER, 1 - k * 3, outline=(20, 20, 26), ow=.6)


def blaze_net(s, f, L):
    """Blazing Chain. span: the burning nanobot chain shoots out to the target. foe: it wraps the neck and pulls tight."""
    H = 4
    def link(p, ang, front=True, a=1.0):
        ar = math.radians(ang); w, h = 4.2, 2.4
        pts = [(p[0] + math.cos(q) * w * math.cos(ar) - math.sin(q) * h * math.sin(ar), p[1] + math.cos(q) * w * math.sin(ar) + math.sin(q) * h * math.cos(ar)) for q in np.linspace(0, TAU, 20)]
        s.line(pts, 2.2, (24, 14, 16), a)
        s.line(pts, 1.4, SILVER if front else (110, 110, 122), a)
        if front:
            s.line(pts[3:8], .5, (255, 255, 255), .8 * a, add=True)
    out = ramp(f, 0, H)
    fade = 1 - ramp(f, 22, 28)
    if L == "span":
        n = 22
        start = (HERO[0] + 30, HERO[1] - 20); end = (FOE[0] - 24, FOE[1] - 30)
        for i in range(n):
            t = i / (n - 1)
            if t > out:
                break
            sag = 10 * math.sin(math.pi * t) * (1 - ramp(f, H, H + 6))
            p = (start[0] + (end[0] - start[0]) * t, start[1] + (end[1] - start[1]) * t + sag + 1.5 * math.sin(f + i))
            ang = math.degrees(math.atan2(end[1] - start[1], end[0] - start[0])) + (90 if i % 2 else 0)
            s.glow(p, 6, ORANGE, .4 * fade)
            link(p, ang, a=fade)
            if i % 2 == 0:
                s.flame((p[0], p[1] - 1), (9 + 3 * osc(f / 10, 1, i)) * fade, 2.6, -90, f / 6, i, a=fade)
        return
    if f < H:
        return
    tight = ease_out(ramp(f, H, H + 6))
    neck, rx, ry = (FOE[0], FOE[1] - 30), 30 - 8 * tight, 8 - 2 * tight
    for front in (False, True):
        for i in range(18):
            a = i / 18 * TAU + f * .05
            isf = math.sin(a) > -.1
            if isf != front:
                continue
            p = (neck[0] + math.cos(a) * rx, neck[1] + math.sin(a) * ry)
            link(p, (90 if i % 2 else 0) - math.degrees(math.cos(a)) * .3, front, fade)
            if front and i % 2 == 0:
                s.flame((p[0], p[1] - 1), (10 + 3 * osc(f / 10, 1, i)) * fade, 2.8, -90, f / 6, i, a=fade)
    if f in (H, H + 1):
        impact(s, neck, 30, (f - H + .5) / 3, seed=2)
    s.glow(neck, 40, ORANGE, .6 * fade)


def rallying_flame(s, f, L):
    """Lead With Your Heart: a warm heart of flame rises from his chest and settles on the ally (quiet, gentle)."""
    T = 30
    def heart(c, sc, a, col=(255, 150, 90)):
        pts = []
        for i in range(40):
            t = i / 40 * TAU
            pts.append((c[0] + 16 * math.sin(t) ** 3 * sc, c[1] - (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) * sc))
        s.glow(c, 34 * sc, (255, 170, 110), .9 * a)
        s.poly(pts, col, .75 * a, blur=.6)
        s.poly([(c[0] + (p[0] - c[0]) * .55, c[1] + (p[1] - c[1]) * .55 - .5 * sc) for p in pts], (255, 230, 170), .9 * a, add=True, blur=.5)
    if L == "hero":
        a = env(f, 0, 6, 12, 18)
        heart((HERO[0] + 2, HERO[1] - 10 - 30 * ramp(f, 0, 18)), .9 + .1 * math.sin(f * .6), a)
        for i in range(3):   # warm steam curls, like off a morning mug
            pts = [(HERO[0] - 8 + i * 8 + 3 * math.sin(f * .3 + y * .2 + i), HERO[1] - 20 - y) for y in range(0, 40, 3)]
            s.line(pts, 1.6, (255, 236, 220), .25 * env(f, 0, 6, 14, 22), blur=1)
        return
    a = env(f, 3, 8, 20, T)
    c = (FOE[0], FOE[1] - 20 + 6 * (1 - ramp(f, 3, 12)))
    heart(c, .8, a)
    for i in range(18):   # it blooms into warm sparks around them
        r = random.Random(i); t = ramp(f, 10 + r.uniform(0, 6), 28)
        if 0 < t < 1:
            ang = r.uniform(0, TAU)
            p = (c[0] + math.cos(ang) * 30 * ease_out(t), c[1] + math.sin(ang) * 22 * ease_out(t) - 20 * t)
            s.circle(p, r.uniform(.7, 1.4), GOLD, 1 - t, add=True)


def gathering_blast(s, f, L):
    """Second Sunrise. hero: the nova spins up in his palm. span: it flies. foe: the block lights up like dawn."""
    R0, H, T = 5, 11, 31
    if L == "hero":
        if f > R0:
            return
        k = ramp(f, 0, R0)
        for i in range(16):   # embers sucked into the palm
            r = random.Random(i); a = r.uniform(0, TAU); d = 50 * (1 - k) + 6
            p = (PALM[0] + math.cos(a + k * 2) * d, PALM[1] + math.sin(a + k * 2) * d * .8)
            s.circle(p, 1.2, GOLD, .9, add=True)
        s.fireball(PALM, 5 + 7 * k, f / 6, spin=f * 40)
        s.ring(PALM, 14 + 4 * k, 1, (255, 230, 180), .8, add=True, a0=f * 50, a1=f * 50 + 240)
        return
    if L == "span":
        if not (R0 <= f < H):
            return
        t = ramp(f, R0, H)
        p = (PALM[0] + (FOE[0] - PALM[0]) * t, PALM[1] + (FOE[1] - 20 - PALM[1]) * t - 20 * math.sin(math.pi * t))
        for j in range(6):
            q = (p[0] - j * 9, p[1] + j * .8)
            s.flame(q, 22 - j * 2, 7 - j * .8, 180, f / 6, j, a=1 - j / 6)
        s.fireball(p, 12, f / 6, spin=f * 40)
        s.ring(p, 18, 1.2, (255, 230, 180), .8, add=True, a0=f * 50, a1=f * 50 + 240)
        return
    if f < H:
        return
    k = ramp(f, H, T)
    c = (FOE[0], FOE[1] - 20)
    if f <= H + 1:
        s.circle(c, 160, (255, 240, 210), .95 - .3 * (f - H), add=True, blur=20)
    s.glow(c, 80 + 80 * k, (255, 160, 90), 1.4 * (1 - k))   # dawn light
    s.rays(c, 28, 10, 40 + 160 * ease_out(k), (255, 200, 150), .7 * (1 - k), rot=f * 3, seed=6, width=3)
    s.ring((c[0], 232), 20 + 160 * ease_out(k), 4 * (1 - k) + .4, (255, 230, 190), 1 - k, add=True, blur=.8, squash=.25)
    nova = 14 + 46 * ease_out(ramp(f, H, H + 5))
    s.fireball(c, nova, f / 6, spin=f * 30, a=1 - ramp(f, H + 5, H + 12))
    s.ring(c, nova * 1.25, 2, (255, 235, 200), .9 * (1 - ramp(f, H + 3, H + 10)), add=True, blur=.6, a0=f * 40, a1=f * 40 + 260)
    for i in range(50):   # ash falling like black snow
        r = random.Random(900 + i); t = ramp(f, H + 6 + r.uniform(0, 4), T)
        if 0 < t < 1:
            p = (c[0] + r.uniform(-90, 90) + 6 * math.sin(t * 6 + i), c[1] + r.uniform(-80, 20) + 60 * t)
            s.poly([(p[0], p[1]), (p[0] + 1.4, p[1] + .6), (p[0] + .4, p[1] + 1.3)], (24, 18, 22), min(1, t * 4) * (1 - ramp(f, 26, T)))


def everburn(s, f, L):
    """Never Goes Out: small flames kindle round his feet one by one, a quiet vigil; ash drifts down."""
    T = 30
    feet = (HERO[0], 232)
    s.glow((feet[0], feet[1] - 6), 50, ORANGE, .5 * env(f, 2, 8, 22, T))
    for i in range(9):
        a = math.radians(200 + i * (140 / 8))
        b = (feet[0] + math.cos(a) * 40, feet[1] + 4 + math.sin(a) * 6 * -1)
        on = env(f, 1 + i * 1.2, 4 + i * 1.2, 24, T)
        if on > 0:
            s.flame(b, (10 + 4 * (i % 3)) * on * (1 + .1 * math.sin(f * .7 + i)), 3.2 * on + .1, -90, f / 10, i * 1.7, sway=.25, a=on)
    for i in range(20):
        r = random.Random(i); t = ramp(f, r.uniform(0, 10), 30)
        if 0 < t < 1:
            p = (feet[0] + r.uniform(-70, 70) + 4 * math.sin(t * 6 + i), feet[1] - 140 + 120 * t)
            s.poly([(p[0], p[1]), (p[0] + 1.4, p[1] + .6), (p[0] + .4, p[1] + 1.3)], (70, 64, 70), .8 * min(1, t * 4) * (1 - t))
    if f == 4:
        s.ring((feet[0], feet[1]), 46, 1.4, GOLD, .7, add=True, squash=.18)


def pick_your_moment(s, f, L):
    """Checkmate: silver nanobots slip the hostages (white pawns) out from behind it, then the strike lands. 'Checkmate.'"""
    H, T = 10, 28
    for k in range(3):   # pawns carried off by nanobot swarms, away to the right edge
        t = ramp(f, k * 1.5, k * 1.5 + 12)
        if not (0 < t < 1):
            continue
        p = (FOE[0] - 10 + 90 * ease_out(t), FOE[1] + 40 - 10 * k - 20 * t)
        a = min(1, t * 5) * (1 - ramp(t, .8, 1))
        b = (p[0], p[1])
        hgt = 14
        s.poly([(b[0] - 4, b[1]), (b[0] + 4, b[1]), (b[0] + 2, b[1] - hgt * .5), (b[0] + 2.5, b[1] - hgt * .7), (b[0] - 2.5, b[1] - hgt * .7), (b[0] - 2, b[1] - hgt * .5)],
               (240, 236, 226), a, outline=(20, 12, 12), ow=.4)
        s.circle((b[0], b[1] - hgt * .85), 2.6, (240, 236, 226), a, outline=(20, 12, 12), ow=.4)
        for q in range(18):
            r = random.Random(k * 40 + q)
            qq = (b[0] + r.uniform(-6, 6), b[1] + r.uniform(-1, 3) + math.sin(f + q) * .6)
            s.poly([(qq[0] - .6, qq[1] - .6), (qq[0] + .6, qq[1] - .6), (qq[0] + .6, qq[1] + .6), (qq[0] - .6, qq[1] + .6)], SILVER, a)
    lock = env(f, 4, 7, H, H + 1)   # crosshair locks on
    c = (FOE[0], FOE[1] - 30)
    if lock > 0:
        r = 30 - 14 * ramp(f, 4, H)
        s.ring(c, r, 1.2, GOLD, lock, add=True)
        for a in (0, 90, 180, 270):
            ar = math.radians(a)
            s.line([(c[0] + math.cos(ar) * (r - 6), c[1] + math.sin(ar) * (r - 6)), (c[0] + math.cos(ar) * (r + 6), c[1] + math.sin(ar) * (r + 6))], 1, GOLD, lock, add=True)
    if f >= H:   # the strike: one fiery slash, then the word
        k = ramp(f, H, H + 10)
        sl = ease_out(ramp(f, H, H + 2))
        p0, p1 = (c[0] - 40, c[1] - 40), (c[0] + 40, c[1] + 40)
        pm = (p0[0] + (p1[0] - p0[0]) * sl, p0[1] + (p1[1] - p0[1]) * sl)
        s.line([p0, pm], 6 * (1 - k) + .5, ORANGE, 1 - k, add=True, blur=1)
        s.line([p0, pm], 2 * (1 - k) + .3, HOT, 1 - k, add=True)
        impact(s, c, 34, ramp(f, H, H + 10), seed=7)
    text_slam(s, "CHECKMATE.", (FOE[0] - 10, FOE[1] - 100), 20, f, H, T)


def lift_off(s, f, L):
    """LET'S DO THIS!: fire erupts at his feet, a pillar of flame launches upward, the shout."""
    T = 28
    feet = (HERO[0], 232)
    if f <= 2:
        s.circle(feet, 40 + f * 14, HOT, .7, add=True, blur=6)
    k = ramp(f, 0, 14)
    s.ring(feet, 10 + 90 * ease_out(k), 3 * (1 - k) + .4, (255, 230, 180), 1 - k, add=True, blur=.6, squash=.22)
    pil = env(f, 0, 3, 12, 22)
    for i in range(7):   # the launch pillar
        s.flame((feet[0] - 18 + i * 6, feet[1]), (70 + 20 * random.Random(i).random()) * pil, 7 * pil + .1, -90 + (i - 3) * 3, f / 6, i, a=pil)
    s.glow((feet[0], feet[1] - 60), 70, ORANGE, .8 * pil)
    for i in range(30):   # speed lines streaming up past him
        r = random.Random(i); t = ((f * .12 + r.random()) % 1)
        x = feet[0] + r.uniform(-60, 60); y = feet[1] - 220 * t
        s.line([(x, y), (x, y + 24)], .7, (255, 240, 220), .6 * env(f, 1, 4, 18, 26) * (1 - t))
    for i in range(12):   # debris kicked up
        r = random.Random(50 + i); t = ramp(f, 1, 20)
        a = math.radians(r.uniform(-160, -20)); v = r.uniform(60, 120)
        p = (feet[0] + math.cos(a) * v * t, feet[1] + math.sin(a) * v * t + 140 * t * t)
        sz = r.uniform(1.5, 3)
        s.poly([(p[0] - sz, p[1]), (p[0], p[1] - sz), (p[0] + sz, p[1] + sz * .3)], (70, 40, 34), 1 - ramp(f, 14, 22), outline=(20, 10, 8), ow=.3)
    text_slam(s, "LET'S DO THIS!", (HERO[0] + 20, 46), 24, f, 3, 24, rot=-6)


# ==================================================================== batch 1 (Flight / fire core)
GROUND = 232
SHOULDER = (HERO[0], HERO[1] - 30)
EYE = (HERO[0] + 8, HERO[1] - 55)


def comet(s, path, k, f, n=14, size=1.0, pal=FIRE, fade=1.0):
    """Fire comet at path(k) with a flame trail back along the path."""
    for j in range(n):
        tj = k - j * .035
        if tj <= 0:
            continue
        p = path(tj); p2 = path(max(0, tj - .02))
        ang = math.degrees(math.atan2(p2[1] - p[1], p2[0] - p[0]))
        s.flame(p, (30 - j * 1.6) * size, (9 - j * .45) * size, ang, f / 7, j, pal=pal, a=(1 - j / n) * fade)
    h = path(k)
    s.glow(h, 22 * size, HOT, .9 * fade)
    s.circle(h, 4.5 * size, HOT, fade, add=True, blur=.8)


def feathers_burst(s, c, f, f0, n=10, seed=0, v=(30, 70), life=14, size=8):
    """Fire feathers scattering from c from frame f0, tumbling down and burning out."""
    t = ramp(f, f0, f0 + life)
    if not (0 < t < 1):
        return
    for i in range(n):
        r = random.Random(seed * 100 + i)
        a = r.uniform(-math.pi, 0); sp = r.uniform(*v)
        p = (c[0] + math.cos(a) * sp * ease_out(t), c[1] + math.sin(a) * sp * ease_out(t) * .7 + 40 * t * t)
        A.feather(s, p, size * r.uniform(.8, 1.2), math.degrees(a) + 360 * t * r.uniform(-.5, .5), a=1 - t, glow=False)


def charge_ball(s, c, k, f, r0=4, r1=10, n=16):
    """Palm fireball spinning up as embers are sucked in (k 0->1)."""
    for i in range(n):
        r = random.Random(i); a = r.uniform(0, TAU); d = 50 * (1 - k) + 6
        s.circle((c[0] + math.cos(a + k * 2) * d, c[1] + math.sin(a + k * 2) * d * .8), 1.2, GOLD, .9 * (1 - k * .5), add=True)
    s.fireball(c, r0 + (r1 - r0) * k, f / 6, spin=f * 40)
    s.ring(c, (r0 + (r1 - r0) * k) * 1.5, 1, (255, 230, 180), .8, add=True, a0=f * 50, a1=f * 50 + 240)


def claw(s, c, ang, L, k, w=3.0):
    """One fire talon slash, drawn on over k (0..1 draw-in, fading after)."""
    if k <= 0:
        return
    draw = ease_out(min(1, k * 3)); fade = 1 - ramp(k, .35, 1)
    ar = math.radians(ang); d = (math.cos(ar), math.sin(ar)); n = (-d[1], d[0])
    pts = [(c[0] + d[0] * L * (t - .5) + n[0] * L * .12 * math.sin(math.pi * t), c[1] + d[1] * L * (t - .5) + n[1] * L * .12 * math.sin(math.pi * t))
           for t in np.linspace(0, draw, 12)]
    if len(pts) > 1:
        s.line(pts, w * 2.4 * fade + .3, ORANGE, fade, add=True, blur=1)
        s.line(pts, w * fade + .2, HOT, fade, add=True)


def dive_fx(s, f, L):
    """Dive. span: up over the field and straight down onto the target. foe: crater, ring, his Flight scattering as feathers."""
    H = 9
    if L == "span":
        k = ramp(f, 0, H)
        if f < H:
            def path(t):
                return (HERO[0] + (FOE[0] - HERO[0]) * t, HERO[1] - 30 - 130 * math.sin(math.pi * t * .85) + (FOE[1] - 30 - HERO[1] + 30) * t * t * 1.4)
            comet(s, path, k, f)
            if f <= 1:
                s.ring((HERO[0], HERO[1] - 30), 20 + f * 20, 2, HOT, .8, add=True)
        elif f < H + 5:
            a = 1 - ramp(f, H, H + 5)
            s.line([(FOE[0] - 50, FOE[1] - 170), (FOE[0], FOE[1] - 30)], 8 * a, ORANGE, .6 * a, add=True, blur=2)
        return
    if f < H:
        return
    c = (FOE[0], FOE[1] - 30)
    if f == H:
        s.circle(c, 70, HOT, .95, add=True, blur=10)
    impact(s, c, 48, ramp(f, H, H + 8), seed=11)
    k = ramp(f, H, 18)
    s.ring((FOE[0], GROUND), 20 + 110 * ease_out(k), 4 * (1 - k) + .4, (255, 220, 170), 1 - k, add=True, blur=.6, squash=.22)
    s.ellipse((FOE[0], GROUND + 2), 46 * ease_out(min(1, k * 3)), 7, (30, 14, 12), .6 * (1 - ramp(f, 14, 18)), blur=1.5)
    for i in range(12):   # rubble
        r = random.Random(30 + i); t = ramp(f, H, 18)
        a = math.radians(r.uniform(-165, -15)); v = r.uniform(50, 110)
        p = (FOE[0] + math.cos(a) * v * t, GROUND + math.sin(a) * v * t + 150 * t * t)
        sz = r.uniform(1.6, 3.2)
        s.poly([(p[0] - sz, p[1]), (p[0], p[1] - sz), (p[0] + sz, p[1] + sz * .3)], (70, 40, 34), 1 - ramp(f, 14, 18), outline=(20, 10, 8), ow=.3)
    feathers_burst(s, (FOE[0], FOE[1] - 50), f, H, n=8, seed=1, life=9)


def skyfall_fx(s, f, L):
    """Skyfall. hero: he blasts off upward. foe: a pillar of fire falls out of the sky and craters the target."""
    H, T = 11, 35
    if L == "hero":
        k = env(f, 0, 2, 4, 8)
        if k > 0:
            s.glow((HERO[0], GROUND - 10), 50, ORANGE, k)
            for i in range(5):
                s.flame((HERO[0] - 12 + i * 6, GROUND), 80 * k, 6 * k + .1, -90 + (i - 2) * 4, f / 6, i, a=k)
            s.ring((HERO[0], GROUND), 20 + f * 14, 2, HOT, .9 * (1 - f / 8), add=True, squash=.22)
        for i in range(20):
            r = random.Random(i); t = ((f * .15 + r.random()) % 1)
            x = HERO[0] + r.uniform(-40, 40); y = GROUND - 240 * t
            s.line([(x, y), (x, y + 20)], .7, (255, 240, 220), .6 * env(f, 0, 2, 6, 10) * (1 - t))
        return
    c = (FOE[0], FOE[1] - 30)
    if f < H:
        k = ramp(f, 4, H)
        if k > 0:
            def path(t):
                return (FOE[0] + 6 * (1 - t), -60 + (c[1] + 60) * t)
            comet(s, path, k, f, n=16, size=1.3)
            s.glow((FOE[0], GROUND), 40 + 40 * k, (255, 170, 90), .6 * k)
        return
    if f == H:
        s.circle(c, 90, HOT, .95, add=True, blur=12)
    impact(s, c, 60, ramp(f, H, H + 10), seed=12)
    col = env(f, H, H + 1, H + 6, H + 14)
    for i in range(7):   # the column of fire left standing where he hit
        s.flame((FOE[0] - 30 + i * 10, GROUND), (130 + 40 * random.Random(i).random()) * col, 9 * col + .1, -90 + (i - 3) * 2, f / 6, i, a=col)
    for q in range(3):
        k = ramp(f, H + q * 3, H + q * 3 + 14)
        if 0 < k < 1:
            s.ring((FOE[0], GROUND), 20 + 140 * ease_out(k), 4 * (1 - k) + .4, (255, 220, 170), 1 - k, add=True, blur=.6, squash=.2)
    for i in range(16):
        r = random.Random(60 + i); t = ramp(f, H, H + 16)
        a = math.radians(r.uniform(-170, -10)); v = r.uniform(60, 140)
        p = (FOE[0] + math.cos(a) * v * t, GROUND + math.sin(a) * v * t + 160 * t * t)
        sz = r.uniform(1.6, 3.6)
        s.poly([(p[0] - sz, p[1]), (p[0], p[1] - sz), (p[0] + sz, p[1] + sz * .3)], (70, 40, 34), 1 - ramp(f, H + 10, H + 16), outline=(20, 10, 8), ow=.3)
    feathers_burst(s, (FOE[0], FOE[1] - 60), f, H + 1, n=10, seed=2, life=16)
    for i in range(30):
        r = random.Random(800 + i); t = ramp(f, H + 4 + r.uniform(0, 6), T)
        if 0 < t < 1:
            p = (FOE[0] + r.uniform(-60, 60), GROUND - r.uniform(0, 40) - 90 * t)
            s.circle(p, r.uniform(.6, 1.3), GOLD, 1 - t, add=True)
    text_slam(s, "SKYFALL!!", (FOE[0] - 20, FOE[1] - 120), 22, f, H, H + 16, rot=-6)


def talon_dash_fx(s, f, L):
    """Talon Dash. span: a fire streak across the field. foe: three fire talon slashes. hero: a flare of Flight after."""
    H = 7
    if L == "span":
        k = ramp(f, 1, H)
        fade = 1 - ramp(f, H, H + 6)
        if k > 0 and fade > 0:
            x0, x1 = HERO[0] + 20, HERO[0] + 20 + (FOE[0] - 30 - HERO[0] - 20) * ease_out(k)
            y = HERO[1] - 20
            s.line([(x0, y), (x1, y)], 16 * fade, ORANGE, .45 * fade, add=True, blur=4)
            for q in (-1, 0, 1):
                s.line([(x0 + 20, y + q * 6), (x1, y + q * 4)], 2.4 * fade, ORANGE, .8 * fade, add=True, blur=.8)
                s.line([(x0 + 30, y + q * 6), (x1, y + q * 4)], .9 * fade, HOT, fade, add=True)
            for i in range(14):
                r = random.Random(i); x = r.uniform(x0, x1)
                s.line([(x, y + r.uniform(-24, 24)), (x - r.uniform(10, 30), y + r.uniform(-24, 24))], .6, (255, 240, 220), .6 * fade, add=True)
            s.glow((x1, y), 20, HOT, .8 * fade)
        return
    if L == "hero":
        k = env(f, 9, 11, 13, 16)
        if k > 0:
            s.glow(SHOULDER, 40, ORANGE, .7 * k)
            for i in range(9):
                a = -90 + (i - 4) * 18
                s.flame((SHOULDER[0] + math.cos(math.radians(a)) * 14, SHOULDER[1] + math.sin(math.radians(a)) * 10), 26 * k, 3.5 * k + .1, a, f / 5, i, a=k)
        return
    c = (FOE[0], FOE[1] - 30)
    for j, ang in enumerate((-60, -40, -20)):
        k = ramp(f, H + j * .7 - .5, H + j * .7 + 8)
        claw(s, (c[0] + (j - 1) * 9, c[1]), ang, 70, k, 3)
    impact(s, c, 34, ramp(f, H, 16), seed=13)


def swoop_fx(s, f, L):
    """Swoop. span: a low banking arc of fire into the target. foe: one wide talon crescent. hero: wing shimmer (Block)."""
    H, T = 8, 26
    if L == "span":
        k = ramp(f, 0, H)
        if f < H:
            def path(t):
                return (HERO[0] + (FOE[0] - HERO[0]) * t, HERO[1] - 40 + 70 * math.sin(math.pi * t) * (1 - t) + 10 * t)
            comet(s, path, k, f, size=.9)
        elif f < H + 6:
            a = 1 - ramp(f, H, H + 6)
            pts = [(HERO[0] + (FOE[0] - HERO[0]) * t, HERO[1] - 40 + 70 * math.sin(math.pi * t) * (1 - t) + 10 * t) for t in np.linspace(.3, 1, 20)]
            s.line(pts, 5 * a, ORANGE, .6 * a, add=True, blur=2)
        return
    if L == "hero":
        k = env(f, 12, 15, 20, T)
        if k > 0:
            for i in range(9):
                a = -150 + i * 15
                A.feather(s, (HERO[0] + math.cos(math.radians(a)) * 44, HERO[1] + math.sin(math.radians(a)) * 50 + 10), 16 * k, a + 90, a=k * .9, glow=i % 2 == 0)
            s.ring((HERO[0], HERO[1] + 10), 50, 1.6, GOLD, .6 * k, add=True, a0=-160, a1=-20, squash=1.1)
        return
    c = (FOE[0], FOE[1] - 30)
    k = ramp(f, H - .5, H + 10)
    if k > 0:
        pts = [(c[0] + math.cos(math.radians(a)) * 50, c[1] + math.sin(math.radians(a)) * 34) for a in np.linspace(200, 200 + 160 * ease_out(min(1, k * 3)), 24)]
        fade = 1 - ramp(k, .3, 1)
        s.line(pts, 10 * fade + .4, ORANGE, fade, add=True, blur=2)
        s.line(pts, 3 * fade + .3, HOT, fade, add=True)
    impact(s, c, 34, ramp(f, H, H + 10), seed=14)


def fireball_fx(s, f, L):
    """Fireball (charge 16 frames). hero: the ball spins up in his palm. span: it flies. foe: it bursts and the Burn catches."""
    R0, H, T = 16, 19, 24
    if L == "hero":
        if f > R0:
            return
        charge_ball(s, PALM, ramp(f, 0, R0), f, 3, 11)
        return
    if L == "span":
        if not (R0 <= f < H):
            return
        t = ramp(f, R0, H)
        p = (PALM[0] + (FOE[0] - PALM[0]) * t, PALM[1] + (FOE[1] - 25 - PALM[1]) * t)
        for j in range(7):
            s.flame((p[0] - j * 10, p[1]), 24 - j * 2.4, 7 - j * .8, 180, f / 6, j, a=1 - j / 7)
        s.fireball(p, 11, f / 6, spin=f * 40)
        return
    if f < H:
        return
    k = ramp(f, H, T)
    c = (FOE[0], FOE[1] - 25)
    if f == H:
        s.circle(c, 80, HOT, .9, add=True, blur=10)
    impact(s, c, 44, min(.99, k * 1.1), seed=15, col=(255, 170, 90))
    s.fireball(c, 22 * (1 - k) + 4, f / 6, spin=f * 30, a=1 - k)
    for i in range(10):   # Burn catching on the target
        r = random.Random(i)
        b = (FOE[0] + r.uniform(-28, 28), FOE[1] + r.uniform(-60, 40))
        fl = ramp(f, H + 1 + r.uniform(0, 2), T - 1)
        s.flame(b, 14 * min(1, fl * 2), 3.5, -90, f / 6, i, a=min(1, fl * 3))


def wrath_fx(s, f, L):
    """Wrath of the Fireball. hero: a fireball bigger than him. span: it rolls across. foe: a huge blast, then ash."""
    R0, H, T = 5, 13, 33
    if L == "hero":
        if f > R0:
            return
        k = ramp(f, 0, R0)
        s.glow((PALM[0] + 20, PALM[1] - 20), 80, (255, 120, 50), k)
        charge_ball(s, (PALM[0] + 20, PALM[1] - 20), k, f, 6, 30, n=30)
        return
    if L == "span":
        if not (R0 <= f < H):
            return
        t = ramp(f, R0, H)
        p = (PALM[0] + 20 + (FOE[0] - PALM[0] - 20) * t, PALM[1] - 20 + (FOE[1] - 40 - PALM[1] + 20) * t)
        for k_ in range(3):
            s.ring(p, 40 + 10 * k_, 1.4, (255, 220, 180), .4, add=True, blur=.6)
        for j in range(8):
            s.flame((p[0] - 10 - j * 12, p[1]), 50 - j * 5, 18 - j * 2, 180, f / 6, j, a=1 - j / 8)
        s.glow(p, 90, (255, 120, 50), 1.0)
        s.fireball(p, 30, f / 6, spin=f * 30)
        return
    if f < H:
        return
    k = ramp(f, H, T)
    c = (FOE[0], FOE[1] - 40)
    if f <= H + 1:
        s.circle(c, 110, (255, 240, 210), .95 - .3 * (f - H), add=True, blur=14)
    s.glow(c, 100 + 80 * k, (255, 130, 60), 1.5 * (1 - k))
    s.rays(c, 30, 12, 60 + 170 * ease_out(k), (255, 200, 150), .7 * (1 - k), rot=f * 3, seed=16, width=3)
    s.fireball(c, 30 + 40 * ease_out(ramp(f, H, H + 5)), f / 6, spin=f * 30, a=1 - ramp(f, H + 4, H + 12))
    s.ring((c[0], GROUND), 30 + 170 * ease_out(k), 5 * (1 - k) + .4, (255, 230, 190), 1 - k, add=True, blur=.8, squash=.22)
    for i in range(40):   # ash
        r = random.Random(900 + i); t = ramp(f, H + 6 + r.uniform(0, 4), T)
        if 0 < t < 1:
            p = (c[0] + r.uniform(-90, 90) + 6 * math.sin(t * 6 + i), c[1] + r.uniform(-90, 20) + 60 * t)
            s.poly([(p[0], p[1]), (p[0] + 1.4, p[1] + .6), (p[0] + .4, p[1] + 1.3)], (24, 18, 22), min(1, t * 4) * (1 - ramp(f, 28, T)))
    text_slam(s, "FWOOOOM", (FOE[0] - 10, FOE[1] - 130), 24, f, H, H + 16, rot=-6)


def detonate_fx(s, f, L):
    """Detonate. foe: every Burn on it flares, gets dragged into one point, and goes off. hero: his palm snaps shut on the cue."""
    H, T = 18, 26
    c = (FOE[0], FOE[1] - 25)
    if L == "hero":
        k = env(f, 12, 14, 16, 20)
        if k > 0:
            s.glow(PALM, 16, GOLD, k)
            s.ring(PALM, 10 + 10 * ramp(f, 12, 20), 1.2, HOT, k, add=True)
        return
    rnd = random.Random(3)
    brands = [(FOE[0] + rnd.uniform(-30, 30), FOE[1] + rnd.uniform(-60, 45)) for _ in range(14)]
    if f < H:
        flare = env(f, 0, 4, 9, 13)
        pull = ease_out(ramp(f, 9, H - 1))
        for i, b in enumerate(brands):
            p = (b[0] + (c[0] - b[0]) * pull, b[1] + (c[1] - b[1]) * pull)
            if flare > 0:
                s.flame(b, 14 * flare, 3.4 * flare + .1, -90, f / 6, i, a=flare)
            if pull > 0:
                s.line([b if pull < .3 else (b[0] + (c[0] - b[0]) * (pull - .3), b[1] + (c[1] - b[1]) * (pull - .3)), p], 1.2, ORANGE, .8, add=True, blur=.4)
                s.circle(p, 1.6, HOT, 1, add=True)
        g = ramp(f, 9, H)
        s.glow(c, 10 + 30 * g, (255, 150, 80), .5 + g)
        s.circle(c, 2 + 6 * g, HOT, g, add=True, blur=.8)
        if g > .5:
            s.ring(c, 40 * (1 - g) + 8, 1, HOT, g, add=True)
        return
    k = ramp(f, H, T)
    if f == H:
        s.circle(c, 110, HOT, .95, add=True, blur=14)
    impact(s, c, 64, min(.99, k * 1.05), seed=17, col=(255, 160, 80))
    s.fireball(c, 12 + 40 * ease_out(min(1, k * 3)), f / 6, spin=f * 30, a=1 - k)
    s.rays(c, 24, 10, 60 + 120 * ease_out(k), (255, 210, 150), .7 * (1 - k), rot=f * 4, seed=18, width=3)
    text_slam(s, "BOOOM!!", (FOE[0], FOE[1] - 110), 24, f, H, T + 2, rot=-8)


def fire_wings_fx(s, f, L):
    """Fire Wings: his wings catch; two fans of living fire roar up off his shoulders, then feathers of flame drift down."""
    H, T = 10, 24
    k = env(f, 0, H, 14, T)
    for side in (-1, 1):
        root = (SHOULDER[0] + side * 10, SHOULDER[1] - 6)
        for i in range(8):
            a = -90 + side * (20 + i * 11)
            L_ = (60 + 26 * math.sin(i * 1.3 + 1)) * (1 - .05 * i)
            b = (root[0] + math.cos(math.radians(a)) * 10, root[1] + math.sin(math.radians(a)) * 6)
            fk = min(1, k * (1.4 - i * .05))
            if fk > 0:
                s.flame(b, L_ * fk, 7 * fk + .1, a + side * 6 * math.sin(f * .5 + i), f / 5, i + (side > 0) * 9, a=fk, sway=.15, glow=i % 3 == 0)
    if f == H:
        s.ring(SHOULDER, 70, 3, HOT, .9, add=True, blur=.8)
    s.glow(SHOULDER, 80, ORANGE, .7 * k)
    feathers_burst(s, (SHOULDER[0], SHOULDER[1] - 40), f, H, n=12, seed=3, v=(40, 90), life=14, size=10)
    for i in range(24):
        r = random.Random(700 + i); t = ramp(f, r.uniform(2, 10), T)
        if 0 < t < 1:
            s.circle((HERO[0] + r.uniform(-80, 80), SHOULDER[1] + r.uniform(-20, 40) - 80 * t), r.uniform(.6, 1.3), GOLD, 1 - t, add=True)


def wings_form_fx(s, f, L):
    """Wings Form: a ring of fire climbs him feet to head, his wings flare, a crown of feathers settles into orbit."""
    T = 28
    k = ramp(f, 0, 10)
    y = GROUND - (GROUND - (HERO[1] - 60)) * ease_out(k)
    if k < 1:
        s.ring((HERO[0], y), 42, 2.4, ORANGE, 1, add=True, blur=.8, squash=.22)
        s.ring((HERO[0], y), 42, .9, HOT, 1, add=True, squash=.22)
        for i in range(10):
            a = i / 10 * TAU + f * .4
            s.flame((HERO[0] + math.cos(a) * 42, y + math.sin(a) * 9), 14, 3, -90, f / 5, i, a=.9, glow=False)
    fl = env(f, 2, 4, 10, 18)
    if fl > 0:
        for side in (-1, 1):
            for i in range(6):
                a = -90 + side * (30 + i * 14)
                s.flame((SHOULDER[0] + side * 10, SHOULDER[1] - 6), 70 * fl * (1 - .06 * i), 6 * fl + .1, a, f / 5, i, a=fl, glow=i == 0)
    orb = env(f, 6, 10, 22, T)
    for i in range(6):
        a = TAU * (i / 6 + f / 40)
        p = (HERO[0] + math.cos(a) * 54, HERO[1] - 40 + math.sin(a) * 14)
        if orb > 0:
            A.feather(s, p, 12, math.degrees(a) + 90, a=orb * (.6 + .4 * (math.sin(a) > 0)))
    s.ellipse((HERO[0], GROUND), 50 * orb, 8 * orb + .1, (255, 170, 80), .4 * orb, add=True, blur=2)
    s.glow((HERO[0], HERO[1] - 30), 70, ORANGE, .5 * env(f, 2, 6, 18, T))


def ascendant_fx(s, f, L):
    """Ascendant: a shaft of gold light falls on him, a halo forms over his head, and the air lifts him."""
    T = 28
    k = env(f, 0, 4, 18, T)
    s.poly([(HERO[0] - 30, -120), (HERO[0] + 30, -120), (HERO[0] + 50, GROUND), (HERO[0] - 50, GROUND)], (255, 230, 170), .3 * k, add=True, blur=6)
    s.poly([(HERO[0] - 10, -120), (HERO[0] + 10, -120), (HERO[0] + 20, GROUND), (HERO[0] - 20, GROUND)], (255, 250, 230), .35 * k, add=True, blur=3)
    h = env(f, 3, 7, 20, T)
    hc = (HERO[0] + 4, HERO[1] - 80)
    s.ring(hc, 18, 2.4, (255, 236, 170), h, add=True, blur=.6, squash=.3)
    s.glow(hc, 24, GOLD, .7 * h)
    if f == 4:
        s.circle((HERO[0], HERO[1] - 30), 90, (255, 250, 230), .6, add=True, blur=12)
    for i in range(26):   # updraft streaks
        r = random.Random(i); t = ((f * .1 + r.random()) % 1)
        x = HERO[0] + r.uniform(-50, 50); y = GROUND - 200 * t
        s.line([(x, y), (x, y - 18)], .7, (255, 245, 220), .7 * k * math.sin(math.pi * t), add=True)
    for i in range(8):
        r = random.Random(50 + i); t = ramp(f, 2 + i, 2 + i + 14)
        if 0 < t < 1:
            A.feather(s, (HERO[0] + r.uniform(-50, 50) + 8 * math.sin(t * 6), HERO[1] + 20 - 110 * t), 10, -90 + 30 * math.sin(t * 8 + i),
                      a=math.sin(math.pi * t), glow=False)


def apex_predator_fx(s, f, L):
    """Apex Predator: his eyes flash gold like a hawk's, red fire wraps him, and three talon marks burn in the air."""
    T = 30
    e = env(f, 1, 3, 8, 14)
    if e > 0:
        s.glow(EYE, 14, GOLD, e)
        for a in (0, 90, 30, 150):
            r = (16 if a % 90 == 0 else 7) * e
            s.line([(EYE[0] - math.cos(math.radians(a)) * r, EYE[1] - math.sin(math.radians(a)) * r),
                    (EYE[0] + math.cos(math.radians(a)) * r, EYE[1] + math.sin(math.radians(a)) * r)], .8, HOT, e, add=True)
    a = env(f, 2, 6, 20, T)
    for i in range(12):
        b = (HERO[0] - 40 + i * 7.3, GROUND - 4)
        s.flame(b, (40 + 26 * math.sin(i * 1.7)) * a, 5 * a + .1, -90, f / 6, i, pal=((150, 20, 20), RED, ORANGE, GOLD), a=a * .9, glow=i % 4 == 0)
    s.glow((HERO[0], HERO[1] - 10), 70, RED, .6 * a)
    for j in range(3):
        k = ramp(f, 4 + j * 1.5, 4 + j * 1.5 + 18)
        claw(s, (HERO[0] + 50 + j * 9, HERO[1] - 40), -65, 70, k, 2.4)
    if f == 4:
        s.ring((HERO[0], HERO[1] - 30), 80, 3, GOLD, .8, add=True, blur=.8)
    text_slam(s, "APEX", (HERO[0] + 20, HERO[1] - 120), 22, f, 4, 24, col=(255, 230, 160), stroke=(110, 14, 10), rot=-4)


def pinion_barrage_fx(s, f, L):
    """Pinion Barrage. hero: his wings shed seven fire feathers that fan up. span: they fly together. foe: one hit, all seven."""
    R0, H, T = 5, 10, 24
    fan = [(-90 + (i - 3) * 22) for i in range(7)]
    if L == "hero":
        if f > R0 + 1:
            return
        k = ease_out(ramp(f, 0, R0))
        for i, a in enumerate(fan):
            p = (SHOULDER[0] + math.cos(math.radians(a)) * 50 * k, SHOULDER[1] - 10 + math.sin(math.radians(a)) * 40 * k)
            A.feather(s, p, 18, a if f < R0 else 0, a=min(1, k * 2))
        s.glow(SHOULDER, 50, ORANGE, .5 * k)
        return
    if L == "span":
        if not (R0 <= f < H):
            return
        t = ramp(f, R0, H)
        for i, a in enumerate(fan):
            st = (SHOULDER[0] + math.cos(math.radians(a)) * 50, SHOULDER[1] - 10 + math.sin(math.radians(a)) * 40)
            tg = (FOE[0] - 10, FOE[1] - 30)
            mid = ((st[0] + tg[0]) / 2, st[1] - 30)
            q = lambda tt: ((1 - tt) ** 2 * st[0] + 2 * (1 - tt) * tt * mid[0] + tt * tt * tg[0], (1 - tt) ** 2 * st[1] + 2 * (1 - tt) * tt * mid[1] + tt * tt * tg[1])
            p, p0 = q(t), q(max(0, t - .1))
            s.line([p0, p], 3, ORANGE, .6, add=True, blur=1)
            A.feather(s, p, 18, math.degrees(math.atan2(p[1] - p0[1], p[0] - p0[0])) if t > 0 else 0)
        return
    if f < H:
        return
    c = (FOE[0] - 10, FOE[1] - 30)
    if f == H:
        s.circle(c, 70, HOT, .9, add=True, blur=10)
    impact(s, c, 50, ramp(f, H, H + 10), seed=19)
    burn = 1 - ramp(f, H + 6, T)
    for i in range(7):   # the seven feathers stuck in it, burning down
        r = random.Random(i)
        p = (c[0] - 6 + r.uniform(-12, 12), c[1] + r.uniform(-16, 16))
        A.feather(s, p, 14 * burn + .5, 180 + r.uniform(-30, 30), a=burn, glow=False)
        s.flame(p, 10 * burn, 2.4, -90, f / 6, i, a=burn, glow=False)


def shockwave_fx(s, f, L):
    """Shockwave. hero: palm fireball swells. span: it lets go as a rolling wall of fire. foe: the blast wipes the whole line."""
    R0, H, T = 5, 11, 29
    if L == "hero":
        if f > R0 + 1:
            return
        charge_ball(s, PALM, ramp(f, 0, R0), f, 4, 14)
        return
    if L == "span":
        if not (R0 <= f < H):
            return
        t = ramp(f, R0, H)
        x = PALM[0] + (FOE[0] - 40 - PALM[0]) * t
        s.ring((x - 40, PALM[1] - 10), 50 + 20 * t, 8, ORANGE, .8, add=True, blur=2, squash=1.4, a0=-60, a1=60)
        s.ring((x - 40, PALM[1] - 10), 50 + 20 * t, 2.5, HOT, 1, add=True, squash=1.4, a0=-60, a1=60)
        for i in range(8):
            a = -55 + i * 15.7
            b = (x - 40 + math.cos(math.radians(a)) * (50 + 20 * t), PALM[1] - 10 + math.sin(math.radians(a)) * (50 + 20 * t) * 1.4)
            s.flame(b, 22, 5, a, f / 5, i, a=.9, glow=False)
        for i in range(16):
            r = random.Random(i); xx = r.uniform(PALM[0], x)
            s.line([(xx, PALM[1] + r.uniform(-50, 40)), (xx - 20, PALM[1] + r.uniform(-50, 40))], .6, (255, 240, 220), .5, add=True)
        return
    if f < H:
        return
    k = ramp(f, H, T)
    c = (FOE[0], FOE[1] - 20)
    if f <= H + 1:
        s.circle(c, 80, (255, 240, 210), .9 - .3 * (f - H), add=True, blur=12)
    s.glow(c, 70 + 50 * k, (255, 150, 80), 1.3 * (1 - k))
    for q in range(3):
        kk = ramp(f, H + q * 2, H + q * 2 + 14)
        if 0 < kk < 1:
            s.ring((c[0], GROUND), 30 + 150 * ease_out(kk), 6 * (1 - kk) + .4, (255, 220, 170), 1 - kk, add=True, blur=.8, squash=.2)
            s.ring(c, 30 + 90 * ease_out(kk), 3 * (1 - kk) + .3, HOT, .8 * (1 - kk), add=True, blur=.6, squash=.8)
    for i in range(16):
        r = random.Random(40 + i); b = (c[0] - 150 + i * 20, GROUND - 2)
        fl = env(f, H + 1, H + 4, H + 10, T)
        s.flame(b, (30 + 20 * r.random()) * fl, 6 * fl + .1, -90, f / 6, i, a=fl, glow=False)
    for i in range(50):
        r = random.Random(900 + i); t = ramp(f, H + 4 + r.uniform(0, 4), T)
        if 0 < t < 1:
            p = (c[0] + r.uniform(-160, 160), c[1] + r.uniform(-70, 40) - 40 * t)
            s.poly([(p[0], p[1]), (p[0] + 1.4, p[1] + .6), (p[0] + .4, p[1] + 1.3)], (24, 18, 22), min(1, t * 4) * (1 - ramp(f, 24, T)))


def flame_orbs_fx(s, f, L):
    """Flame Orbs. hero: six perfect orbs pop into a ring round his palm. span: one by one they fly. foe: dead centre, every time."""
    R0, H, T = 5, 10, 34
    gap = 2
    def orb_pos(i, f_):
        a = TAU * (i / 6 + f_ / 30)
        return (PALM[0] + 10 + math.cos(a) * 18, PALM[1] - 6 + math.sin(a) * 18)
    tg = (FOE[0], FOE[1] - 30)
    def launch(i):
        return R0 + i * gap
    if L == "hero":
        for i in range(6):
            pop = ease_out(ramp(f, i * .6, i * .6 + 3))
            if pop > 0 and f < launch(i):
                p = orb_pos(i, f)
                s.fireball(p, 4.5 * pop, f / 6, spin=f * 40 + i * 60)
                if pop < 1:
                    s.ring(p, 4 + 8 * pop, .8, HOT, 1 - pop, add=True)
        return
    if L == "span":
        for i in range(6):
            t = ramp(f, launch(i), launch(i) + (H - R0))
            if 0 < t < 1:
                st = orb_pos(i, launch(i))
                p = (st[0] + (tg[0] - st[0]) * t, st[1] + (tg[1] - st[1]) * t - 14 * math.sin(math.pi * t))
                for q in range(5):
                    tq = max(0, t - q * .04)
                    pq = (st[0] + (tg[0] - st[0]) * tq, st[1] + (tg[1] - st[1]) * tq - 14 * math.sin(math.pi * tq))
                    s.circle(pq, 4 - q * .6, ORANGE, .5 * (1 - q / 5), add=True, blur=.6)
                s.fireball(p, 4.5, f / 6, spin=f * 40)
        return
    for i in range(6):
        hf = launch(i) + (H - R0)
        k = ramp(f, hf, hf + 7)
        if 0 < k < 1 or f == hf:
            impact(s, tg, 22, max(.05, k), seed=20 + i)
    fl = env(f, H, H + 4, 26, T)
    s.glow(tg, 20, ORANGE, .6 * fl)
    for i in range(6):
        r = random.Random(i)
        s.flame((FOE[0] + r.uniform(-24, 24), FOE[1] + r.uniform(-50, 40)), 12 * fl, 3, -90, f / 6, i, a=fl, glow=False)


def feather_dart_fx(s, f, L):
    """Feather Dart. hero: one fire feather plucked from the air at his palm. span: thrown, spinning fire. foe: it pins and burns."""
    R0, H, T = 5, 10, 24
    if L == "hero":
        if f > R0:
            return
        k = ease_out(ramp(f, 0, R0))
        p = (PALM[0] + 6, PALM[1] - 20 + 14 * k)
        s.glow(p, 14, ORANGE, .8)
        A.feather(s, p, 20, -90 + 90 * k)
        return
    if L == "span":
        if not (R0 <= f < H):
            return
        t = ramp(f, R0, H)
        p = (PALM[0] + 6 + (FOE[0] - 20 - PALM[0] - 6) * t, PALM[1] - 6 + (FOE[1] - 30 - PALM[1] + 6) * t)
        for j in range(5):
            s.flame((p[0] - 10 - j * 9, p[1]), 18 - j * 2.6, 4 - j * .6, 180, f / 5, j, a=.9 - j * .15, glow=False)
        pts = [(p[0] - 10 - q * 4, p[1] + 5 * math.sin(q * .9 - f * 2)) for q in range(16)]
        s.line(pts, .8, GOLD, .8, add=True)
        A.feather(s, p, 26, 0)
        return
    if f < H:
        return
    c = (FOE[0] - 20, FOE[1] - 30)
    impact(s, c, 28, ramp(f, H, H + 8), seed=21)
    burn = 1 - ramp(f, H + 6, T)
    A.feather(s, (c[0] - 8, c[1]), 26 * (.4 + .6 * burn), 4, a=burn)
    s.flame((c[0] - 8, c[1]), 22 * burn, 4, -90, f / 6, 1, a=burn)


def updraft_fx(s, f, L):
    """Updraft: a column of hot air rises under him; feathers and embers spiral up it; a warm shell of Block at the top."""
    H, T = 6, 30
    k = env(f, 0, 4, 20, T)
    for b in range(8):   # heat shimmer bands
        x = HERO[0] - 36 + b * 10
        pts = [(x + 4 * math.sin(y * .1 + f * .6 + b), y) for y in range(GROUND, 40, -6)]
        s.line(pts, 2, (255, 220, 180), .16 * k, add=True, blur=1)
    s.poly([(HERO[0] - 50, GROUND), (HERO[0] + 50, GROUND), (HERO[0] + 34, 30), (HERO[0] - 34, 30)], (255, 160, 90), .14 * k, add=True, blur=8)
    for i in range(20):
        r = random.Random(i); t = ((f * .045 + r.random()) % 1)
        a = r.uniform(0, TAU) + TAU * 1.2 * t
        p = (HERO[0] + math.cos(a) * r.uniform(28, 46), GROUND - 200 * t)
        if i % 3 == 0:
            A.feather(s, p, 11, -90 + 40 * math.sin(t * 9 + i), a=k * math.sin(math.pi * t), glow=False)
        else:
            s.circle(p, 1, HOT, k * math.sin(math.pi * t), add=True); s.circle(p, 2.6, GOLD, .3 * k * math.sin(math.pi * t), add=True, blur=.8)
    sh = env(f, H - 2, H, 14, 24)
    if sh > 0:
        s.ring((HERO[0], HERO[1] - 10), 66, 3 * sh, (255, 200, 140), .7 * sh, add=True, blur=1, squash=1.1)
        s.radial((HERO[0], HERO[1] - 10), 66, ORANGE, .2 * sh, squash=1.1)
    if f == H:
        s.ring((HERO[0], HERO[1] - 10), 70, 2, HOT, 1, add=True, squash=1.1)


def wing_guard_fx(s, f, L):
    """Wing Guard: a wall of fire feathers sweeps round in front of him and holds; the guard flashes as it sets."""
    H, T = 6, 30
    c = (HERO[0] + 14, HERO[1] - 10)
    close = ease_out(ramp(f, 0, H))
    hold = 1 - ramp(f, 22, T)
    for i in range(13):
        a = -70 + i * (140 / 12)
        a_now = a * close + (-180 if a < 0 else 180) * (1 - close) * .4 + a * (1 - close) * .6
        p = (c[0] + math.cos(math.radians(a_now)) * 46, c[1] + math.sin(math.radians(a_now)) * 66)
        A.feather(s, p, 28, a_now - 90 + 180 * (i < 6) * 0, a=hold * min(1, close * 2), glow=i % 2 == 0)
    s.ring(c, 50, 2.2, (255, 210, 150), .5 * hold * close, add=True, a0=-75, a1=75, squash=1.4, blur=.6)
    if H <= f <= H + 2:
        s.ring(c, 54 + (f - H) * 6, 3, HOT, 1 - (f - H) / 3, add=True, a0=-80, a1=80, squash=1.4)
        s.glow((c[0] + 40, c[1]), 40, GOLD, .8 - (f - H) * .25)
    for i in range(14):
        r = random.Random(i); t = ramp(f, 22 + r.uniform(0, 4), T + 4)
        if 0 < t < 1:
            s.circle((c[0] + 40 + r.uniform(-10, 10), c[1] + r.uniform(-60, 60) - 30 * t), .9, GOLD, 1 - t, add=True)


def slipstream_fx(s, f, L):
    """Slipstream: wind ribbons whip round him and a ribbon of fire coils up his body; the next card comes in quicker."""
    T = 28
    k = env(f, 0, 4, 18, T)
    for j in range(6):
        y0 = HERO[1] - 80 + j * 22
        pts = [(x, y0 + 6 * math.sin(x * .05 + f * .6 + j)) for x in range(HERO[0] - 90, HERO[0] + 90, 4)]
        s.line(pts, 1.4, (255, 250, 245), .35 * k, add=True, blur=.5)
    sp = ramp(f, 0, 20)
    pts = [(HERO[0] + math.cos(t * 3 * TAU) * 40, GROUND - 4 - t * 160) for t in np.linspace(0, ease_out(sp), 50)]
    for i in range(1, len(pts), 2):
        a = math.degrees(math.atan2(pts[i - 1][1] - pts[i][1], pts[i - 1][0] - pts[i][0]))
        s.flame(pts[i], 12, 3.6, a, f / 5, i, a=k * (.4 + .6 * (i / len(pts))), glow=i % 8 == 1, sway=.1)
    for i in range(18):
        r = random.Random(i); t = ((f * .12 + r.random()) % 1)
        x = HERO[0] - 100 + 200 * t; y = HERO[1] + r.uniform(-90, 50)
        s.line([(x, y), (x - 22, y)], .7, (255, 240, 220), .6 * k * math.sin(math.pi * t), add=True)
    sk = env(f, 4, 6, 8, 14)
    if sk > 0:
        s.glow((HERO[0] + 40, HERO[1] - 90), 12, GOLD, sk)
        for a in (0, 90):
            s.line([(HERO[0] + 40 - math.cos(math.radians(a)) * 10 * sk, HERO[1] - 90 - math.sin(math.radians(a)) * 10 * sk),
                    (HERO[0] + 40 + math.cos(math.radians(a)) * 10 * sk, HERO[1] - 90 + math.sin(math.radians(a)) * 10 * sk)], .7, HOT, sk, add=True)


def spark_volley_fx(s, f, L):
    """Spark Volley. hero: sparks crackle in his palm. span: three volleys of sparks. foe: each lands with a burn."""
    R0, H, T = 5, 10, 34
    volleys = (0, 5, 10)
    tg = (FOE[0], FOE[1] - 30)
    if L == "hero":
        k = env(f, 0, 3, 16, 20)
        if k > 0:
            s.glow(PALM, 16, GOLD, k)
            for i in range(8):
                a = random.Random(i + f).uniform(0, TAU); Ln = random.Random(i * 7 + f).uniform(6, 14)
                s.line([PALM, (PALM[0] + math.cos(a) * Ln, PALM[1] + math.sin(a) * Ln)], .6, HOT, k, add=True)
        return
    if L == "span":
        for v in volleys:
            for j in range(5):
                r = random.Random(v * 10 + j)
                t = ramp(f, R0 + v + j * .3, H + v + j * .3)
                if 0 < t < 1:
                    off = r.uniform(-20, 20)
                    p = (PALM[0] + (tg[0] - PALM[0]) * t, PALM[1] + (tg[1] - PALM[1]) * t + off * math.sin(math.pi * t))
                    p0 = (PALM[0] + (tg[0] - PALM[0]) * max(0, t - .12), PALM[1] + (tg[1] - PALM[1]) * max(0, t - .12) + off * math.sin(math.pi * max(0, t - .12)))
                    s.line([p0, p], 2, ORANGE, .8, add=True, blur=.6)
                    s.line([p0, p], .7, HOT, 1, add=True)
                    s.circle(p, 1.4, HOT, 1, add=True)
        return
    for i, v in enumerate(volleys):
        k = ramp(f, H + v, H + v + 8)
        if 0 < k < 1 or f == H + v:
            impact(s, (tg[0] + (i - 1) * 8, tg[1] + (i - 1) * 12), 22, max(.05, k), seed=30 + i)
    fl = env(f, H + 1, H + 4, 28, T)
    for i in range(8):
        r = random.Random(i)
        s.flame((FOE[0] + r.uniform(-26, 26), FOE[1] + r.uniform(-50, 40)), 11 * fl, 2.6, -90, f / 6, i, a=fl, glow=False)


def flame_shield_fx(s, f, L):
    """Flame Shield: flames burst out on instinct; a bullet flying in is burned out of the air; the burst holds as Block."""
    H, T = 12, 24
    c = (HERO[0] + 30, HERO[1] - 10)
    burst = ease_out(ramp(f, 0, 5))
    hold = 1 - ramp(f, 18, T)
    if f <= 1:
        s.glow(c, 50, GOLD, .9 - .4 * f)
    for i in range(16):
        a = (i - 7.5) * 11
        b = (c[0] + math.cos(math.radians(a)) * 14 * burst, c[1] + math.sin(math.radians(a)) * 30 * burst)
        s.flame(b, (34 + 8 * math.sin(i * 1.7 + f * .4)) * burst * hold + .1, 5 * hold + .1, a, f / 5, i, a=hold, glow=i % 4 == 0, sway=.15)
    s.ring(c, 40 * burst, 2, (255, 220, 160), .6 * hold, add=True, a0=-90, a1=90, squash=1.4, blur=.6)
    t = ramp(f, 2, 8)   # the bullet coming in, then melting in the flames
    if 0 < t < 1:
        p = (c[0] + 160 - 110 * t, c[1] - 10)
        s.line([(p[0] + 16, p[1]), p], 1.2, (220, 220, 230), .8)
        s.ellipse(p, 2.6, 1.4, (200, 200, 210))
    m = ramp(f, 8, 16)
    if 0 < m < 1:
        p = (c[0] + 50, c[1] - 10)
        s.glow(p, 10, GOLD, 1 - m)
        s.ellipse(p, 2.6 * (1 - m), 1.4 * (1 - m) + .2, (255, 160, 60), 1 - m)
        for d_ in range(3):
            s.circle((p[0] - 1 + d_, p[1] + 2 + 30 * m * m * (1 + d_ * .3)), .8, ORANGE, 1 - m, add=True)
    if f == H:
        s.ring(c, 60, 3, HOT, .9, add=True, a0=-90, a1=90, squash=1.4)
        s.glow(c, 60, GOLD, .7)


# ==================================================================== catalogue
# name -> (VfxKind, total frames (= VfxTiming.Total), [(layer, anchor, (ox, oy, w, h) preview units, px per unit)])
HEROBOX = (20, 20, 200, 230)
EFFECTS = {
    "koujis_tip": ("KoujisTip", 28, koujis_tip, [("hero", "Hero", (30, 30, 170, 210), 1.4)]),
    "deep_focus": ("DeepFocus", 28, deep_focus, [("hero", "Hero", (0, 10, 220, 250), 1.2)]),
    "steady_breath": ("SteadyBreath", 30, steady_breath, [("hero", "Hero", (40, -20, 150, 270), 1.3)]),
    "final_gem": ("FinalGem", 32, final_gem, [("span", "Span", (80, 10, 290, 200), 1.0), ("foe", "Foe", (240, 40, 180, 220), 1.3)]),
    "stare_down": ("StareDown", 30, stare_down, [("hero", "Hero", (120, 20, 150, 150), 1.4), ("foe", "Foe", (250, 80, 160, 160), 1.2)]),
    "full_scan": ("FullScan", 30, full_scan, [("dark", "Hero", (-300, -200, 1020, 700), .08), ("hero", "Hero", (-40, 0, 300, 260), 1.0),
                                               ("foe", "Foe", (250, 50, 160, 200), 1.3)]),
    "phoenix_rebirth": ("PhoenixRebirth", 30, phoenix_rebirth, [("hero", "Hero", (-60, 0, 340, 260), 1.1)]),
    "talon_flurry": ("TalonFlurry", 24, talon_flurry, [("hero", "Hero", (50, 100, 130, 120), 1.4), ("foe", "Foe", (230, 90, 170, 160), 1.3)]),
    "blaze_net": ("BlazeNet", 28, blaze_net, [("span", "Span", (120, 120, 200, 80), 1.3), ("foe", "Foe", (280, 100, 100, 100), 1.6)]),
    "rallying_flame": ("RallyingFlame", 30, rallying_flame, [("hero", "Hero", (60, 90, 100, 120), 1.4), ("foe", "Foe", (270, 100, 120, 120), 1.4)]),
    "gathering_blast": ("GatheringBlast", 31, gathering_blast, [("hero", "Hero", (50, 130, 120, 120), 1.4), ("span", "Span", (80, 120, 280, 100), 1.0),
                                                                ("foe", "Foe", (130, -40, 400, 330), .8)]),
    "everburn": ("Everburn", 30, everburn, [("hero", "Hero", (20, 60, 180, 190), 1.3)]),
    "pick_your_moment": ("PickYourMoment", 28, pick_your_moment, [("foe", "Foe", (240, 50, 200, 200), 1.3)]),
    "lift_off": ("LiftOff", 28, lift_off, [("hero", "Hero", (-10, -10, 240, 260), 1.1)]),
    # batch 1
    "dive": ("Dive", 18, dive_fx, [("span", "Span", (70, -10, 300, 230), 1.0), ("foe", "Foe", (220, 60, 220, 200), 1.2)]),
    "skyfall": ("Skyfall", 35, skyfall_fx, [("hero", "Hero", (40, -20, 140, 270), 1.0), ("foe", "Foe", (180, -80, 300, 340), .9)]),
    "talon_dash": ("TalonDash", 16, talon_dash_fx, [("span", "Span", (110, 110, 220, 90), 1.2), ("foe", "Foe", (260, 90, 140, 130), 1.3),
                                                     ("hero", "Hero", (50, 70, 120, 110), 1.3)]),
    "swoop": ("Swoop", 26, swoop_fx, [("span", "Span", (80, 90, 280, 150), 1.0), ("foe", "Foe", (250, 90, 160, 130), 1.3),
                                      ("hero", "Hero", (50, 100, 120, 130), 1.3)]),
    "fireball": ("Fireball", 24, fireball_fx, [("hero", "Hero", (80, 160, 60, 60), 1.6), ("span", "Span", (40, 140, 300, 80), 1.0),
                                               ("foe", "Foe", (250, 80, 160, 180), 1.2)]),
    "wrath_of_the_fireball": ("WrathOfTheFireball", 33, wrath_fx, [("hero", "Hero", (60, 100, 140, 140), 1.2), ("span", "Span", (0, 70, 340, 180), .9),
                                                                    ("foe", "Foe", (130, -60, 400, 330), .8)]),
    "detonate": ("Detonate", 26, detonate_fx, [("hero", "Hero", (85, 165, 50, 50), 1.6), ("foe", "Foe", (220, 30, 220, 230), 1.1)]),
    "fire_wings": ("FlightGain", 24, fire_wings_fx, [("hero", "Hero", (-10, -20, 240, 250), 1.1)]),
    "wings_form": ("WingsForm", 28, wings_form_fx, [("hero", "Hero", (20, 30, 180, 220), 1.2)]),
    "ascendant": ("Ascendant", 28, ascendant_fx, [("hero", "Hero", (40, -130, 140, 370), 1.0)]),
    "apex_predator": ("ApexPredator", 30, apex_predator_fx, [("hero", "Hero", (40, 20, 200, 220), 1.1)]),
    "pinion_barrage": ("PinionBarrage", 24, pinion_barrage_fx, [("hero", "Hero", (40, 70, 140, 120), 1.3), ("span", "Span", (80, 40, 270, 150), 1.0),
                                                                ("foe", "Foe", (260, 90, 130, 120), 1.4)]),
    "shockwave": ("Shockwave", 29, shockwave_fx, [("hero", "Hero", (70, 150, 80, 80), 1.5), ("span", "Span", (60, 60, 260, 230), .9),
                                                  ("foe", "Foe", (140, 20, 380, 240), .8)]),
    "flame_orbs": ("FlameOrbs", 34, flame_orbs_fx, [("hero", "Hero", (80, 150, 80, 80), 1.6), ("span", "Span", (80, 110, 280, 110), 1.0),
                                                    ("foe", "Foe", (260, 80, 140, 160), 1.3)]),
    "feather_dart": ("FeatherDart", 24, feather_dart_fx, [("hero", "Hero", (90, 150, 50, 60), 1.6), ("span", "Span", (60, 130, 280, 80), 1.0),
                                                          ("foe", "Foe", (270, 100, 90, 100), 1.5)]),
    "updraft": ("Updraft", 30, updraft_fx, [("hero", "Hero", (40, 20, 140, 220), 1.2)]),
    "wing_guard": ("WingGuard", 30, wing_guard_fx, [("hero", "Hero", (80, 60, 130, 170), 1.3)]),
    "slipstream": ("Slipstream", 28, slipstream_fx, [("hero", "Hero", (0, 40, 220, 200), 1.1)]),
    "spark_volley": ("SparkVolley", 34, spark_volley_fx, [("hero", "Hero", (85, 165, 50, 50), 1.6), ("span", "Span", (90, 120, 260, 110), 1.0),
                                                          ("foe", "Foe", (270, 90, 120, 150), 1.4)]),
    "flame_shield": ("FlameShield", 24, flame_shield_fx, [("hero", "Hero", (90, 80, 230, 150), 1.1)]),
}

# preview playback rate per kind (VfxTiming: shots 20 fps, body 24, the originals their own)
PREVIEW_FPS = {"Fireball": 64, "FlameShield": 30, "FlightGain": 30, "TalonDash": 30, "Detonate": 24, "Dive": 24, "GatheringBlast": 20,
               "WrathOfTheFireball": 20, "PinionBarrage": 20, "Shockwave": 20, "FlameOrbs": 20, "FeatherDart": 20, "SparkVolley": 20}


# ==================================================================== batch 2 (Burn / fire shots)
TG = (FOE[0], FOE[1] - 30)
R0 = 5   # VfxTiming.CardRelease: shots leave the palm here


def lerp_col(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def foe_flames(s, f, f0, f1, T, n=8, seed=0, size=1.0, pal=FIRE, spread=(26, 50, 40), grow=3):
    """Burn catching on the target: flames come up from f0, hold, die away from f1 to T."""
    fl = env(f, f0, f0 + grow, f1, T)
    if fl <= 0:
        return
    for i in range(n):
        r = random.Random(seed * 50 + i)
        b = (FOE[0] + r.uniform(-spread[0], spread[0]), FOE[1] + r.uniform(-spread[1], spread[2]))
        s.flame(b, 13 * size * min(1, fl * 1.5) * (.8 + .4 * r.random()), 3.2 * size, -90, f / 6, i + seed, pal=pal, a=fl, glow=i % 3 == 0)


def arc_pt(t, a=PALM, b=TG, h=0.0):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t - h * math.sin(math.pi * t))


def spark(s, path, k, n=10, size=1.0, col=GOLD):
    for q in range(n):
        tq = max(0, k - q * .03)
        s.circle(path(tq), (1.6 - q * .12) * size, HOT if q == 0 else col, 1 - q / n, add=True, blur=.2)
    s.glow(path(k), 9 * size, ORANGE, .8)


def ignite_fx(s, f, L):
    """Ignite. hero: a spark flicked off his fingertips. span: it arcs over. foe: it lands and catches; the first Burn."""
    H, T = 10, 27
    if L == "hero":
        k = env(f, 0, 3, 5, 8)
        if k > 0:
            s.glow(PALM, 16, GOLD, k)
            s.rays(PALM, 8, 1, 12 + 6 * k, HOT, .6 * k, rot=f * 20, seed=1, width=4, blur=.5)
        return
    if L == "span":
        if R0 <= f < H:
            spark(s, lambda t: arc_pt(t, h=34), ramp(f, R0, H), 10, 1.2)
        return
    if f < H:
        return
    impact(s, TG, 18, ramp(f, H, H + 6), seed=21, col=(255, 170, 90))
    foe_flames(s, f, H, T - 5, T, n=6, seed=1, size=1.1, spread=(18, 40, 20))


def kindle_fx(s, f, L):
    """Kindle. hero: Kouji pops up at his shoulder and blows. span: a little ember drifts across. foe: it's coaxed into a flame, puff by puff."""
    H, T = 10, 27
    if L == "hero":
        pop = env(f, 0, 3, 18, 23)
        if pop > 0:
            kp = (66, 140)
            s.glow((kp[0], kp[1] - 20), 22, (255, 220, 180), .5 * pop)
            s.sprite(kouji("side", flip=True), kp, 44 * (.7 + .3 * ease_out(ramp(f, 0, 3))), anchor=(.5, 1), a=pop, rim=(255, 210, 160), shadow=False)
            beak = (kp[0] + 16, kp[1] - 30)
            for j in range(3):
                t = ramp(f, 3 + j * 3, 9 + j * 3)
                if 0 < t < 1:
                    s.ring((beak[0] + 46 * t, beak[1] - 4 * t), 2 + 6 * t, .6, (230, 240, 255), .8 * math.sin(math.pi * t) * pop, add=True, a0=-60, a1=60)
        return
    if L == "span":
        if R0 <= f < H:
            k = ramp(f, R0, H)
            p = arc_pt(k, a=(150, 112), h=20)
            p = (p[0], p[1] + 5 * math.sin(k * 9))
            s.glow(p, 10, ORANGE, .8); s.circle(p, 1.8, HOT, 1, add=True)
        return
    if f < H:
        return
    for j in range(3):   # three breaths, three steps of flame
        k = ramp(f, H + j * 4, H + j * 4 + 4)
        if 0 < k < 1:
            s.glow(TG, 14 + 8 * j, GOLD, .9 * (1 - k))
    size = .5 + .25 * min(3, (f - H) // 4 + 1)
    fl = 1 - ramp(f, T - 5, T)
    s.glow(TG, 30 * size, ORANGE, .7 * fl)
    s.flame((TG[0], TG[1] + 14), 34 * size, 9 * size, -90, f / 6, 1, a=fl)
    foe_flames(s, f, H + 6, T - 5, T, n=4, seed=2, size=.8, spread=(20, 30, 30))


def smolder_fx(s, f, L):
    """Smolder: smoke rolls over it and the heat sinks into its cracks; low red flames that won't quit."""
    T = 30
    a = env(f, 0, 4, 22, T)
    rnd = random.Random(5)
    for i in range(10):   # glowing cracks spreading over it
        p = [(FOE[0] + rnd.uniform(-26, 26), FOE[1] + rnd.uniform(-54, 30))]
        for j in range(4):
            p.append((p[-1][0] + rnd.uniform(-6, 6), p[-1][1] + rnd.uniform(3, 8)))
        k = ramp(f, 1 + i * .5, 6 + i * .5) * a * (.75 + .25 * math.sin(f * .5 + i))
        n = max(2, int(len(p) * min(1, k * 1.5)))
        s.line(p[:n], 3, (255, 70, 20), .5 * k, add=True, blur=1)
        s.line(p[:n], 1, GOLD, k, add=True)
    for i in range(16):   # the smoke
        r = random.Random(30 + i); t = ramp(f, r.uniform(0, 10), r.uniform(18, 30))
        if 0 < t < 1:
            p = (FOE[0] + r.uniform(-30, 30) + 10 * t, FOE[1] + r.uniform(-20, 40) - 80 * t)
            s.circle(p, 6 + 12 * t, (40, 34, 38), .5 * math.sin(math.pi * t), blur=3)
    foe_flames(s, f, 2, 22, T, n=7, seed=3, size=.8, pal=(RED, (200, 60, 30), ORANGE, GOLD), spread=(30, -30, 56))


def fan_the_flames_fx(s, f, L):
    """Fan the Flames. hero: a gust swirls up off his palm. span: it rolls over. foe: the Burn on it doubles, x2."""
    H, T = 12, 30
    if L == "hero":
        k = env(f, 0, 3, 5, 8)
        for j in range(4):
            a0 = f * 40 + j * 90
            s.ring(PALM, 8 + j * 4, .7, (240, 245, 255), .7 * k, add=True, a0=a0, a1=a0 + 120)
        return
    if L == "span":
        if R0 <= f < H:
            k = ramp(f, R0, H)
            for j in range(6):
                t = max(0, min(1, k * 1.2 - j * .04))
                p = arc_pt(t, h=10 + j * 3)
                yo = (j - 2.5) * 6
                pts = [(p[0] - q * 6, p[1] + yo + 3 * math.sin(q + f)) for q in range(7)]
                s.line(pts, .9, (245, 248, 255), .75 * math.sin(math.pi * min(1, k * 1.1)), add=True)
        return
    if f < H - 3:
        return
    big = ease_out(ramp(f, H, H + 4))
    fade = 1 - ramp(f, T - 6, T)
    if f >= H:
        s.circle(TG, 50, HOT, .6 * (1 - ramp(f, H, H + 4)), add=True, blur=8)
    for i in range(9):   # flames already there, then twice as big
        r = random.Random(60 + i)
        b = (FOE[0] + r.uniform(-24, 24), FOE[1] + r.uniform(-40, 40))
        h = (12 + 14 * big) * (.8 + .4 * r.random())
        s.flame(b, h, 3 + 2 * big, -80, f / 5, i, a=fade * min(1, (f - H + 4) / 3), glow=i % 3 == 0)
    text_slam(s, "x2", (FOE[0] + 30, 80), 28, f, H, T - 2)


def backdraft_fx(s, f, L):
    """Backdraft: its Burn is pulled in tight, then blows straight out the back of it without burning down."""
    H, T = 9, 30
    if f < H:
        k = ramp(f, 0, H)
        for i in range(16):   # Burn sucked inward
            r = random.Random(i); a = r.uniform(0, TAU); d = 60 * (1 - k) + 6
            p = (TG[0] + math.cos(a + k) * d, TG[1] + math.sin(a + k) * d * .9)
            s.flame(p, 8, 2.4, math.degrees(a + k) + 180, f / 5, i, a=.4 + .6 * k, glow=False)
        s.glow(TG, 14 + 20 * k, ORANGE, .5 + .6 * k)
        return
    k = ramp(f, H, T)
    if f <= H + 1:
        s.circle(TG, 50, HOT, .8, add=True, blur=8)
    fl = env(f, H, H + 2, H + 10, T - 2)
    for i in range(10):   # the jet out the back
        a = (i - 4.5) * 7
        s.flame((TG[0] - 4, TG[1] + (i - 4.5) * 2), (46 + 6 * math.sin(f + i)) * fl, 8 * fl + .1, a, f / 5, i, a=fl, glow=i % 3 == 0, sway=.1)
    for q in range(2):   # smoke rings
        kk = ramp(f, H + 2 + q * 4, H + 16 + q * 4)
        if 0 < kk < 1:
            s.ring((TG[0] + 20 + 30 * kk, TG[1] - 6 * kk), 8 + 14 * kk, 3, (60, 50, 56), .7 * math.sin(math.pi * kk), blur=1.5, squash=1.5)
    impact(s, TG, 22, ramp(f, H, H + 6), seed=22, col=(255, 160, 80))


def flashover_fx(s, f, L):
    """Flashover: fire rolls over the top of it, then all of it lights at once."""
    H, T = 3, 30
    k = ramp(f, 0, H + 3)
    if f <= H + 4:   # the roll of fire over its head
        for j in range(9):
            t = max(0, min(1, k * 1.3 - j * .05))
            a = math.radians(200 + 140 * t)
            p = (FOE[0] + math.cos(a) * 46, FOE[1] - 40 + math.sin(a) * 40)
            s.flame(p, 18, 5, math.degrees(a) + 90, f / 4, j, a=1 - ramp(f, H + 2, H + 5), glow=j % 3 == 0)
    if f >= H:
        if f <= H + 1:
            s.circle(TG, 60, (255, 230, 190), .8, add=True, blur=10)
        foe_flames(s, f, H, T - 8, T, n=14, seed=4, size=1.4, spread=(34, 62, 50), grow=2)


def ember_storm_fx(s, f, L):
    """Ember Storm (one per enemy). span: a swirl of embers sweeps over. foe: it rains down on it and catches."""
    H, T = 13, 30
    if L == "span":
        if R0 <= f < H + 2:
            k = ramp(f, R0, H)
            c = arc_pt(k, a=(120, 150), h=70)
            for i in range(40):
                r = random.Random(i); a = r.uniform(0, TAU) + f * .6; d = r.uniform(4, 20)
                p = (c[0] + math.cos(a) * d - k * 0, c[1] + math.sin(a) * d * .5)
                s.circle(p, r.uniform(.5, 1.1), HOT if i % 3 else GOLD, 1 - ramp(f, H, H + 2), add=True)
            s.glow(c, 18, ORANGE, .5)
        return
    if f < H - 2:
        return
    for i in range(30):   # ember rain
        r = random.Random(100 + i); t = ramp(f, H - 2 + r.uniform(0, 8), H + 4 + r.uniform(0, 8))
        if 0 < t < 1:
            x = FOE[0] + r.uniform(-40, 40) + 8 * t; y = FOE[1] - 110 + 120 * t
            s.line([(x, y), (x - 2, y - 6)], .7, GOLD, math.sin(math.pi * t), add=True)
            s.circle((x, y), .8, HOT, 1, add=True)
    foe_flames(s, f, H, T - 6, T, n=8, seed=5, size=1.0)


def conflagration_fx(s, f, L):
    """Conflagration (one per enemy): the Burn on it flares, then goes up as a column of fire; ash after."""
    H, T = 8, 30
    foe_flames(s, f, 0, H, H + 2, n=8, seed=6, size=.6 + .6 * ramp(f, 0, H), grow=H)
    if f < H:
        s.glow(TG, 20 + 20 * ramp(f, 0, H), ORANGE, .6)
        return
    if f <= H + 1:
        s.circle(TG, 70, HOT, .8, add=True, blur=10)
    fl = env(f, H, H + 2, H + 12, T - 2)
    for i in range(9):   # the column
        x = FOE[0] + (i - 4) * 8
        s.flame((x, GROUND), (120 - abs(i - 4) * 14) * fl + 1, 10 * fl + .1, -90, f / 5, i, a=fl, glow=i % 3 == 0, sway=.08)
    kk = ramp(f, H, H + 12)
    if kk < 1:
        s.ring((FOE[0], GROUND), 20 + 70 * ease_out(kk), 3 * (1 - kk) + .3, (255, 220, 170), 1 - kk, add=True, squash=.22)
    for i in range(24):   # ash drifting after
        r = random.Random(900 + i); t = ramp(f, H + 8 + r.uniform(0, 4), T)
        if 0 < t < 1:
            p = (FOE[0] + r.uniform(-50, 50), FOE[1] - 80 + r.uniform(-30, 30) - 20 * t)
            s.poly([p, (p[0] + 1.4, p[1] + .6), (p[0] + .4, p[1] + 1.3)], (30, 24, 26), math.sin(math.pi * t))


def meltdown_fx(s, f, L):
    """Meltdown: every flame on it is dragged into one white-hot core; it melts, bursts, and the Burn is gone."""
    H, T = 14, 36
    if f < H:
        k = ramp(f, 0, H)
        foe_flames(s, f, 0, 4, H, n=10, seed=7, size=1.0, spread=(34, 50, 40), grow=1)
        for i in range(14):   # flames pulled into the core
            r = random.Random(i); a = r.uniform(0, TAU); d = 55 * (1 - ramp(f, r.uniform(0, 4), H))
            if d > 2:
                p = (TG[0] + math.cos(a) * d, TG[1] + math.sin(a) * d)
                s.flame(p, 7, 2, math.degrees(a) + 180, f / 5, i, a=.9, glow=False)
        c = lerp_col((255, 120, 40), (255, 255, 255), k)
        s.glow(TG, 12 + 22 * k, c, .6 + .6 * k)
        r_ = 3 + 6 * k
        s.poly([(TG[0], TG[1] - r_), (TG[0] + r_ * .8, TG[1]), (TG[0], TG[1] + r_ * .8), (TG[0] - r_ * .8, TG[1])], c, 1, add=True)
        return
    k = ramp(f, H, T)
    if f <= H + 1:
        s.circle(TG, 70, (255, 255, 255), .9, add=True, blur=10)
    impact(s, TG, 40, min(.99, k * 1.6), seed=23, col=(255, 210, 150))
    for i in range(8):   # molten drips running off it
        r = random.Random(40 + i); t = ramp(f, H + 1 + r.uniform(0, 3), H + 14 + r.uniform(0, 6))
        if 0 < t < 1:
            x = TG[0] + r.uniform(-24, 24)
            y0 = TG[1] + r.uniform(-6, 10); y1 = y0 + 70 * t * t
            s.line([(x, y0 + (y1 - y0) * .6), (x, y1)], 2, ORANGE, 1 - t, add=True, blur=.3)
            s.circle((x, y1), 1.6, GOLD, 1 - t, add=True)
    for i in range(16):   # steam where the Burn was
        r = random.Random(70 + i); t = ramp(f, H + 4 + r.uniform(0, 4), T)
        if 0 < t < 1:
            s.circle((FOE[0] + r.uniform(-30, 30), FOE[1] + r.uniform(-50, 30) - 40 * t), 4 + 8 * t, (200, 196, 200), .3 * math.sin(math.pi * t), blur=2)


def cinder_toss_fx(s, f, L):
    """Cinder Toss. hero: a glowing cinder in his palm. span: lobbed high, tumbling. foe: it bursts into burning shards."""
    H, T = 12, 32

    def rock(p, rot, a=1.0, sz=1.0):
        pts = [(p[0] + math.cos(math.radians(rot + q)) * r_ * sz, p[1] + math.sin(math.radians(rot + q)) * r_ * sz)
               for q, r_ in ((0, 5), (70, 4), (140, 5.5), (220, 4.4), (290, 5))]
        s.glow(p, 12 * sz, ORANGE, .8 * a)
        s.poly(pts, (70, 24, 16), a, outline=(255, 130, 50), ow=.7)
        s.circle(p, 1.6 * sz, GOLD, a, add=True)
    if L == "hero":
        if f <= R0:
            rock((PALM[0] + 6, PALM[1] - 6 - 2 * math.sin(f)), f * 30, a=ramp(f, 0, 2))
        return
    if L == "span":
        if R0 <= f < H:
            k = ramp(f, R0, H)
            path = lambda t: arc_pt(t, a=(PALM[0] + 6, PALM[1] - 6), h=95)
            for q in range(12):
                tq = max(0, k - q * .025)
                s.circle(path(tq), 2 - q * .12, ORANGE, .6 * (1 - q / 12), add=True, blur=.5)
            rock(path(k), 720 * k)
        return
    if f < H:
        return
    k = ramp(f, H, T)
    impact(s, TG, 26, ramp(f, H, H + 7), seed=24, col=(255, 150, 70))
    for i in range(9):   # burning shards
        r = random.Random(80 + i); t = ramp(f, H, H + 14)
        if t < 1:
            a = math.radians(r.uniform(-170, -10)); v = r.uniform(30, 60)
            p = (TG[0] + math.cos(a) * v * t, TG[1] + math.sin(a) * v * t + 70 * t * t)
            s.poly([(p[0] - 1.6, p[1]), (p[0], p[1] - 1.8), (p[0] + 1.8, p[1] + .6)], (255, 140, 60), 1 - t, add=True)
    foe_flames(s, f, H + 1, T - 6, T, n=7, seed=8, size=1.0)


def slow_fireball_fx(s, f, L):
    """Slow Fireball. hero: a big one swells up. span: it drifts across, lazy and huge. foe: it lands, then simmers."""
    H, T = 14, 34
    if L == "hero":
        if f <= R0 + 1:
            charge_ball(s, PALM, ramp(f, 0, R0), f, 5, 15)
        return
    if L == "span":
        if R0 <= f < H:
            k = ramp(f, R0, H)
            p = arc_pt(k * k * .4 + k * .6, h=12)
            for j in range(8):
                s.flame((p[0] - 8 - j * 9, p[1] + j * .6), 30 - j * 3, 11 - j, 180, f / 8, j, a=.85 - j * .08, glow=j % 3 == 0, sway=.08)
            s.fireball(p, 16, f / 8, spin=f * 20)
        return
    if f < H:
        return
    k = ramp(f, H, H + 8)
    impact(s, TG, 34, k if k < 1 else 0, seed=25, col=(255, 160, 80))
    sim = env(f, H + 3, H + 7, T - 5, T)   # the simmer: low, slow, still going
    for i in range(10):
        r = random.Random(90 + i)
        b = (FOE[0] + r.uniform(-30, 30), FOE[1] + r.uniform(-50, 50))
        s.flame(b, 9 + 2 * math.sin(f * .3 + i), 2.6, -90, f / 12, i, pal=(RED, (220, 80, 30), ORANGE, GOLD), a=sim, glow=i % 3 == 0, sway=.1)


def scorching_ray_fx(s, f, L):
    """Scorching Ray. hero: light gathers in his palm. span: a white-hot beam. foe: it scorches through; sparks fly."""
    H, T = 5, 29
    on = env(f, H, H + 1, 15, 20)
    if L == "hero":
        k = ramp(f, 0, H)
        if f < H:
            for i in range(10):
                r = random.Random(i); a = r.uniform(0, TAU); d = 30 * (1 - k) + 4
                s.line([(PALM[0] + math.cos(a) * d, PALM[1] + math.sin(a) * d), (PALM[0] + math.cos(a) * (d + 6), PALM[1] + math.sin(a) * (d + 6))], .6, HOT, k, add=True)
        g = max(k if f < H else 0, on)
        s.glow(PALM, 12 + 6 * g, GOLD, g)
        s.circle(PALM, 3 * g, HOT, g, add=True, blur=.5)
        return
    if L == "span":
        if on > 0:
            w = on * (1 + .2 * math.sin(f * 2.3))
            s.line([PALM, TG], 9 * w, ORANGE, .45, add=True, blur=3)
            s.line([PALM, TG], 3.4 * w, GOLD, .95, add=True, blur=.6)
            s.line([PALM, TG], 1.3 * w, HOT, 1, add=True)
        return
    if f < H:
        return
    s.glow(TG, 22 * on + 8, HOT, on + .3 * (1 - ramp(f, 15, T)))
    for i in range(24):
        r = random.Random(110 + i); t = ramp(f, H + r.uniform(0, 10), H + r.uniform(6, 14))
        if 0 < t < 1:
            a = math.radians(r.uniform(-160, 160)); v = r.uniform(20, 46)
            p = (TG[0] + math.cos(a) * v * t, TG[1] + math.sin(a) * v * t + 20 * t * t)
            s.line([p, (p[0] - math.cos(a) * 4, p[1] - math.sin(a) * 4)], .6, HOT, 1 - t, add=True)
    foe_flames(s, f, H + 3, T - 6, T, n=7, seed=9, size=1.0)


def wildfire_fx(s, f, L):
    """Wildfire. span: a fire shot. foe: it hits, then flames leap off it to every enemy round it."""
    H, T = 10, 28
    if L == "hero":
        k = env(f, 0, 2, 4, 7)
        s.flame(PALM, 16 * k + .1, 5 * k + .1, -60, f / 5, 0, a=k)
        return
    if L == "span":
        if R0 <= f < H:
            comet(s, lambda t: arc_pt(t, h=16), ramp(f, R0, H), f, n=8, size=.6)
        return
    if f < H:
        return
    impact(s, TG, 24, ramp(f, H, H + 6), seed=26, col=(255, 160, 80))
    foe_flames(s, f, H, T - 5, T, n=8, seed=10, size=1.1)
    for j, (dx, dy) in enumerate(((-80, 40), (80, 40), (-60, -20), (70, -30))):   # leaping to the others
        t = ramp(f, H + 2 + j, H + 10 + j)
        if 0 < t < 1:
            p = (TG[0] + dx * t, TG[1] + dy * t - 40 * math.sin(math.pi * t))
            s.flame(p, 12, 4, -90 + 40 * (1 if dx < 0 else -1) * (1 - 2 * t), f / 5, j, a=math.sin(math.pi * t) ** .5)
            s.glow(p, 10, ORANGE, .6)


def shockwave_rising_fx(s, f, L):
    """Shockwave Rising (one per enemy). span: a seam of fire races along the ground. foe: a ring of fire erupts upward under it."""
    H, T = 12, 30
    if L == "span":
        if R0 <= f < H + 2:
            k = ramp(f, R0, H)
            x1 = HERO[0] + 20 + (FOE[0] - HERO[0] - 20) * k
            for i in range(12):
                x = HERO[0] + 20 + (x1 - HERO[0] - 20) * i / 11
                a = (1 - ramp(f, H, H + 2)) * (.4 + .6 * i / 11)
                s.flame((x, GROUND), 14 + 6 * (i / 11), 3.4, -90, f / 4, i, a=a, glow=i % 4 == 0)
            s.line([(HERO[0] + 20, GROUND), (x1, GROUND)], 1.4, GOLD, .8 * (1 - ramp(f, H, H + 2)), add=True)
        return
    if f < H:
        return
    if f <= H + 1:
        s.circle((FOE[0], GROUND - 20), 60, HOT, .8, add=True, blur=10)
    k = ramp(f, H, T)
    fl = env(f, H, H + 2, H + 10, T - 2)
    rr = 30 + 18 * ease_out(min(1, k * 2))
    for i in range(16):   # the ring of pillars
        a = i / 16 * TAU
        b = (FOE[0] + math.cos(a) * rr, GROUND + math.sin(a) * rr * .2)
        s.flame(b, (60 + 20 * math.sin(i * 1.7)) * fl + .1, 6 * fl + .1, -90, f / 4, i, a=fl * (1 if math.sin(a) > 0 else .7), glow=i % 4 == 0)
    s.ring((FOE[0], GROUND), 20 + 80 * ease_out(k), 3 * (1 - k) + .3, (255, 220, 170), 1 - k, add=True, squash=.2)
    for i in range(12):   # rubble going up
        r = random.Random(130 + i); t = ramp(f, H, H + 14)
        if t < 1:
            p = (FOE[0] + r.uniform(-40, 40), GROUND - r.uniform(80, 140) * t + 100 * t * t)
            s.poly([(p[0] - 1.8, p[1]), (p[0], p[1] - 1.8), (p[0] + 1.8, p[1] + .6)], (70, 40, 34), 1 - t, outline=(20, 10, 8), ow=.3)


def pressure_wave_fx(s, f, L):
    """Pressure Wave. hero: palm fireball tightens. span: walls of hot air roll out. foe: it's crushed back; it'll simmer."""
    H, T = 11, 29
    if L == "hero":
        if f <= R0 + 1:
            charge_ball(s, PALM, ramp(f, 0, R0), f, 3, 9)
        return
    if L == "span":
        if R0 <= f < H + 1:
            for q in range(3):
                k = ramp(f, R0 + q * 1.5, H + q * 1.5 - 1)
                if 0 < k < 1:
                    x = PALM[0] + (FOE[0] - 60 - PALM[0]) * k
                    s.ring((x - 40, PALM[1] - 20), 46 + 10 * k, 6, (255, 210, 170), .3 * (1 - q * .25), add=True, blur=2.5, squash=1.6, a0=-55, a1=55)
                    s.ring((x - 40, PALM[1] - 20), 46 + 10 * k, .9, (255, 250, 240), .8 * (1 - q * .25), add=True, squash=1.6, a0=-55, a1=55)
        return
    if f < H:
        return
    k = ramp(f, H, T)
    for q in range(3):
        kk = ramp(f, H + q * 2, H + q * 2 + 12)
        if 0 < kk < 1:
            s.ring(TG, 16 + 60 * ease_out(kk), 3 * (1 - kk) + .4, (255, 236, 210), .9 * (1 - kk), add=True, blur=.6, squash=1.3)
    for i in range(20):   # grit blown off the back
        r = random.Random(150 + i); t = ramp(f, H + r.uniform(0, 4), H + 10 + r.uniform(0, 4))
        if 0 < t < 1:
            p = (FOE[0] + 10 + 60 * t, FOE[1] + r.uniform(-60, 50))
            s.line([p, (p[0] - 6, p[1])], .6, (240, 220, 200), math.sin(math.pi * t), add=True)
    foe_flames(s, f, H + 4, T - 5, T, n=6, seed=11, size=.8, pal=(RED, (220, 80, 30), ORANGE, GOLD))


def heat_haze_fx(s, f, L):
    """Heat Haze: the air round it shimmers and bends; it can't see straight (Weak), and the heat's catching (Burn)."""
    H, T = 3, 30
    a = env(f, 0, 4, 22, T)
    for i in range(9):   # shimmering columns of heat rising round it
        x0 = FOE[0] - 48 + i * 12
        pts = [(x0 + 3 * math.sin(y * .12 + f * .7 + i), y) for y in range(GROUND, FOE[1] - 110, -6)]
        s.line(pts, 2.2, (255, 190, 130), .18 * a, add=True, blur=1.2)
        s.line(pts, .5, (255, 235, 210), .35 * a, add=True)
    s.glow(TG, 70, (255, 150, 80), .35 * a)
    for i in range(3):   # dizzy stars over its head
        ang = f * .45 + i / 3 * TAU
        p = (FOE[0] + math.cos(ang) * 16, FOE[1] - 92 + math.sin(ang) * 4)
        s.rays(p, 4, .2, 4, (255, 250, 220), .9 * env(f, 3, 6, 22, T), rot=f * 20, seed=i, width=10, blur=.3)
    foe_flames(s, f, H, 22, T, n=5, seed=12, size=.8)


def flashpoint_fx(s, f, L):
    """Flashpoint: sparks flash round him one after another, then settle into his hands, ready to go off."""
    H, T = 4, 30
    pts = ((80, 120), (140, 105), (95, 70), (130, 160))
    for i, p in enumerate(pts):
        k = ramp(f, i * 4, i * 4 + 9)
        if 0 < k < 1:
            s.rays(p, 12, 1, 10 + 30 * (1 - k), (255, 240, 200), .8 * (1 - k), rot=i * 25, seed=40 + i, width=3, blur=.5)
            s.glow(p, 6 + 14 * (1 - k), HOT, 1 - k)
            s.ring(p, 2 + 16 * k, .8 * (1 - k) + .2, GOLD, 1 - k, add=True)
    for i in range(6):   # little sparks orbiting into his palm and staying lit
        k = ramp(f, 8, 20); r_ = 30 * (1 - k) + 6
        ang = f * .5 + i / 6 * TAU
        p = (PALM[0] + math.cos(ang) * r_, PALM[1] + math.sin(ang) * r_ * .6)
        e = env(f, 6, 9, 25, T)
        s.glow(p, 5, GOLD, .7 * e)
        s.circle(p, 1.6, HOT, e, add=True)
    s.glow(PALM, 18, GOLD, env(f, 14, 18, 25, T))


def slow_roast_fx(s, f, L):
    """Slow Roast: a ring of low, patient flames kindles round his feet; Kouji pops in with a marshmallow on a stick."""
    T = 30
    a = env(f, 0, 4, 22, T)
    for i in range(14):
        ang = i / 14 * TAU
        b = (HERO[0] + math.cos(ang) * 58, GROUND + math.sin(ang) * 10)
        on = ramp(f, i * .8, i * .8 + 3) * (1 - ramp(f, 22, T))
        if on > 0:
            s.flame(b, 13 * on, 3.4, -90, f / 10, i, pal=(RED, (220, 80, 30), ORANGE, GOLD), a=on * (1 if math.sin(ang) > 0 else .7), glow=i % 4 == 0, sway=.1)
    s.ellipse((HERO[0], GROUND), 60, 11, (255, 120, 40), .25 * a, add=True, blur=3)
    pop = env(f, 4, 7, 22, 26)
    if pop > 0:
        kp = (36, 232)
        s.sprite(kouji("side", flip=True), kp, 40 * (.8 + .2 * ease_out(ramp(f, 4, 7))), anchor=(.5, 1), a=pop, rim=(255, 200, 150), shadow=False)
        beak = (kp[0] + 14, kp[1] - 26); tip = (kp[0] + 40, kp[1] - 22)
        s.line([beak, tip], 1.2, (130, 80, 46), pop)
        s.circle((tip[0] + 2.2, tip[1]), 3, lerp_col((250, 236, 210), (190, 120, 60), ramp(f, 8, 22)), pop)


def lingering_flame_fx(s, f, L):
    """Lingering Flame: rain falls through the light round him and hisses away; the flame circling him doesn't even flicker."""
    T = 30
    a = env(f, 0, 4, 22, T)
    for i in range(40):   # rain
        r = random.Random(i); t = (f / 8 + r.random()) % 1
        x = r.uniform(30, 190); y = 30 + 200 * t
        s.line([(x, y), (x - 1.5, y - 8)], .4, (190, 210, 255), .5 * a, add=True)
    for j in range(2):   # the flame wisp circling, steady as anything
        ang = f / T * TAU * 1.5 + j * math.pi
        p = (HERO[0] + math.cos(ang) * 46, HERO[1] - 20 + math.sin(ang) * 14)
        front = math.sin(ang) > 0
        s.flame(p, 18, 5, -90, 0, j, a=a * (1 if front else .6), sway=.02)
        for q in range(3):   # steam where the rain meets it
            r = random.Random(f * 10 + q + j * 3)
            s.circle((p[0] + r.uniform(-8, 8), p[1] - 12 - r.uniform(0, 10)), r.uniform(2, 5), (220, 226, 240), .25 * a, blur=1.5)
    s.ring((HERO[0], HERO[1] - 20), 46, .8, GOLD, .5 * a, add=True, squash=.3)


def white_heat_fx(s, f, L):
    """White Heat: the flame in his palm burns red, then gold, then white; a white-hot ring snaps out."""
    T = 30
    k = ramp(f, 0, 12)
    a = 1 - ramp(f, 22, T)
    c0 = lerp_col(RED, (255, 230, 140), min(1, k * 2)); c1 = lerp_col(c0, (230, 245, 255), max(0, k * 2 - 1))
    pal = (lerp_col(RED, (120, 170, 255), k), lerp_col(ORANGE, (200, 230, 255), k), c1, (255, 255, 255))
    s.fireball(PALM, 6 + 5 * k, f / 6, pal=pal, a=a, spin=f * 30)
    if k >= 1:
        s.rays(PALM, 16, 4, 50, (230, 245, 255), .45 * a, rot=f * 4, seed=3, width=3)
    kk = ramp(f, 12, 22)
    if 0 < kk < 1:
        s.ring(PALM, 10 + 50 * ease_out(kk), 2.4 * (1 - kk) + .3, (230, 245, 255), 1 - kk, add=True)
    for i in range(14):
        r = random.Random(i); t = ramp(f, 12 + r.uniform(0, 6), 26 + r.uniform(0, 4))
        if 0 < t < 1:
            p = (PALM[0] + r.uniform(-30, 30), PALM[1] - 40 * t + r.uniform(-10, 10))
            s.circle(p, .9, (230, 245, 255), math.sin(math.pi * t), add=True)


EFFECTS2 = {
    "ignite": ("Ignite", 27, ignite_fx, [("hero", "Hero", (80, 160, 60, 60), 1.6), ("span", "Span", (90, 120, 260, 100), 1.0),
                                         ("foe", "Foe", (270, 80, 120, 150), 1.4)]),
    "kindle": ("Kindle", 27, kindle_fx, [("hero", "Hero", (20, 70, 150, 120), 1.3), ("span", "Span", (130, 80, 220, 100), 1.0),
                                         ("foe", "Foe", (270, 70, 120, 150), 1.4)]),
    "smolder": ("Smolder", 30, smolder_fx, [("foe", "Foe", (250, 20, 160, 230), 1.2)]),
    "fan_the_flames": ("FanTheFlames", 30, fan_the_flames_fx, [("hero", "Hero", (80, 160, 60, 60), 1.6), ("span", "Span", (60, 90, 290, 140), 1.0),
                                                               ("foe", "Foe", (260, 30, 160, 210), 1.2)]),
    "backdraft": ("Backdraft", 30, backdraft_fx, [("foe", "Foe", (240, 60, 180, 170), 1.2)]),
    "flashover": ("Flashover", 30, flashover_fx, [("foe", "Foe", (250, 30, 160, 220), 1.2)]),
    "ember_storm": ("EmberStorm", 30, ember_storm_fx, [("span", "Span", (90, 50, 270, 140), 1.0), ("foe", "Foe", (270, 50, 120, 190), 1.3)]),
    "conflagration": ("Conflagration", 30, conflagration_fx, [("foe", "Foe", (200, -40, 260, 310), 1.0)]),
    "meltdown": ("Meltdown", 36, meltdown_fx, [("foe", "Foe", (210, 10, 240, 250), 1.1)]),
    "cinder_toss": ("CinderToss", 32, cinder_toss_fx, [("hero", "Hero", (90, 160, 50, 50), 1.6), ("span", "Span", (90, 30, 270, 180), 1.0),
                                                       ("foe", "Foe", (260, 70, 140, 160), 1.3)]),
    "slow_fireball": ("SlowFireball", 34, slow_fireball_fx, [("hero", "Hero", (45, 125, 130, 130), 1.3), ("span", "Span", (-40, 80, 420, 170), .9),
                                                             ("foe", "Foe", (250, 60, 160, 190), 1.2)]),
    "scorching_ray": ("ScorchingRay", 29, scorching_ray_fx, [("hero", "Hero", (70, 150, 80, 80), 1.5), ("span", "Span", (95, 130, 250, 75), 1.0),
                                                             ("foe", "Foe", (260, 70, 140, 160), 1.3)]),
    "wildfire": ("Wildfire", 28, wildfire_fx, [("hero", "Hero", (85, 160, 50, 50), 1.6), ("span", "Span", (80, 110, 260, 110), 1.0),
                                               ("foe", "Foe", (220, 40, 220, 200), 1.1)]),
    "shockwave_rising": ("ShockwaveRising", 30, shockwave_rising_fx, [("span", "Span", (120, 190, 220, 60), 1.0),
                                                                      ("foe", "Foe", (180, 30, 300, 260), 1.0)]),
    "pressure_wave": ("PressureWave", 29, pressure_wave_fx, [("hero", "Hero", (45, 125, 130, 130), 1.3), ("span", "Span", (60, 60, 260, 230), .9),
                                                             ("foe", "Foe", (210, 20, 240, 260), 1.0)]),
    "heat_haze": ("HeatHaze", 30, heat_haze_fx, [("foe", "Foe", (250, 50, 160, 200), 1.2)]),
    "flashpoint": ("Flashpoint", 30, flashpoint_fx, [("hero", "Hero", (40, 30, 150, 190), 1.2)]),
    "slow_roast": ("SlowRoast", 30, slow_roast_fx, [("hero", "Hero", (0, 150, 220, 100), 1.2)]),
    "lingering_flame": ("LingeringFlame", 30, lingering_flame_fx, [("hero", "Hero", (20, 20, 180, 220), 1.1)]),
    "white_heat": ("WhiteHeat", 30, white_heat_fx, [("hero", "Hero", (40, 120, 140, 140), 1.3)]),
}
EFFECTS.update(EFFECTS2)
PREVIEW_FPS.update({k: 20 for k in ("Ignite", "Kindle", "FanTheFlames", "EmberStorm", "CinderToss", "SlowFireball", "ScorchingRay",
                                     "Wildfire", "ShockwaveRising", "PressureWave")})


# ==================================================================== batch 3 (defence / counter / powers)
# Cards that target a player (Intercept on yourself or an ally) draw round PC, the protected creature, on a Foe layer:
# SheetVfxRules.Place pins a Foe layer on the target, and on RedHawk himself when he targets himself (solo).
PC, PL = FOE, "foe"
SHADOW = A.SHADOW


def wall_env(f, T=28, H=4, out=18):
    return env(f, 0, H, out, T)


def bolts_in(s, f, c, n, f0, f1, seed=0, spread=40, frm=1, col=SHADOW, wall_x=None):
    """Shadow bolts flying in from the right at c and breaking up on a wall at wall_x."""
    wx = wall_x if wall_x is not None else c[0]
    for j in range(n):
        r = random.Random(seed * 40 + j)
        a0 = f0 + r.uniform(0, f1 - f0 - 6); y = c[1] + r.uniform(-spread, spread)
        k = ramp(f, a0, a0 + 5)
        if 0 < k < 1:
            A.shadow_bolt(s, (wx + 90 * (1 - k) * frm, y - 10 * (1 - k)), (-frm, .1), min(1, k * 4), L=18, col=col)
        kk = ramp(f, a0 + 5, a0 + 11)
        if 0 < kk < 1:
            A.splash(s, (wx + 3 * frm, y), kk, col=col, seed=j, ang=0 if frm > 0 else 180, r=12)


def flame_screen_fx(s, f, L):
    """Flame Screen: a thin see-through curtain of flame drops in front of who he's covering; two bolts splash on it."""
    a = wall_env(f)
    wx = PC[0] + 46
    s.glow((wx, PC[1] - 20), 50, (255, 130, 60), .6 * a)
    for i in range(12):
        s.flame((wx + (i - 6) * 1.4, GROUND), (118 + 10 * math.sin(f * .5 + i)) * a + 1, 3, -90 + (i - 6) * .5, f / 6, i, a=.5 * a, glow=False, sway=.06)
    s.line([(wx, GROUND - 120 * a), (wx, GROUND)], 3, (255, 230, 180), .3 * a, add=True, blur=2)
    bolts_in(s, f, (wx, PC[1] - 30), 2, 4, 20, seed=1, spread=26, wall_x=wx)


def wall_of_flame_fx(s, f, L):
    """Wall of Flame: a full-height wall roars up from the ground in front of them, sweeping out from the middle."""
    a = wall_env(f, out=20)
    wx = PC[0] + 50
    s.glow((wx, PC[1] - 10), 90, (255, 120, 40), .8 * a)
    for i in range(10):
        y = GROUND - i * 12
        hh = (40 + 14 * math.sin(f * .4 + i)) * a * min(1, ramp(f, i * .3, i * .3 + 3) + .0)
        s.flame((wx + 6 * math.sin(i * 1.7), y), hh + 1, 9, -90, f / 6, i, a=a, glow=i % 3 == 0, sway=.1)
        s.flame((wx - 8, y - 4), hh * .7 + 1, 6, -95, f / 6, i + 20, a=.8 * a, glow=False, sway=.1)
    k = ramp(f, 0, 6)
    if k < 1:
        s.ring((wx, GROUND), 10 + 40 * ease_out(k), 2 * (1 - k) + .3, HOT, 1 - k, add=True, squash=.25)
    for i in range(16):
        r = random.Random(300 + i); t = ramp(f, 4 + r.uniform(0, 10), 16 + r.uniform(0, 10))
        if 0 < t < 1:
            s.circle((wx + r.uniform(-14, 14), GROUND - 40 - 110 * t), .9, HOT, math.sin(math.pi * t), add=True)


def cinder_wall_fx(s, f, L):
    """Cinder Wall: glowing cinder bricks slam up out of the ground in front of him, smouldering; Burn waiting for whoever hits it."""
    a = wall_env(f, out=20)
    wx = HERO[0] + 44
    s.glow((wx, GROUND - 40), 60, (255, 110, 40), .7 * a)
    for row in range(8):
        for col in range(2):
            k = ramp(f, row * .4, row * .4 + 3)
            x = wx - 8 + col * 9 + (4 if row % 2 else 0) - 2; y = GROUND - row * 10 - 10 * (1 - k)
            if k <= 0:
                continue
            g = .6 + .4 * math.sin(f * .6 + row * 1.7 + col * 2)
            al = a * k
            s.poly([(x, y), (x + 8.6, y), (x + 8.6, y - 9.4), (x, y - 9.4)], (40, 22, 20), al, outline=(255, 120, 50), ow=.5)
            s.poly([(x + 1.4, y - 1.4), (x + 7.2, y - 1.4), (x + 7.2, y - 8), (x + 1.4, y - 8)], (255, 90 + int(70 * g), 30), (.3 + .4 * g) * al, add=True, blur=1)
    for i in range(5):
        s.flame((wx - 4 + i * 4, GROUND - 82), 12 * a + 1, 3, -90, f / 6, i, a=.8 * a, glow=False)
    for i in range(14):
        r = random.Random(320 + i); t = ramp(f, 6 + r.uniform(0, 14), 14 + r.uniform(0, 12))
        if 0 < t < 1:
            s.circle((wx + r.uniform(-10, 14), GROUND - 80 - 50 * t), 2 + 5 * t, (60, 50, 54), .4 * math.sin(math.pi * t), blur=2)


def sear_the_air_fx(s, f, L):
    """Sear the Air: a band of air in front of them glows red-hot; an incoming bullet slows, melts and drips away."""
    a = wall_env(f, out=20)
    wx = PC[0] + 54
    for i in range(7):   # heat band: wavering vertical ribbons
        x = wx + (i - 3) * 6
        pts = [(x + 3 * math.sin(f * .7 + y * .08 + i), y) for y in range(110, GROUND + 1, 8)]
        s.line(pts, 4, (255, 120, 50), .25 * a, add=True, blur=3)
        s.line(pts, 1, (255, 220, 170), .35 * a, add=True, blur=.6)
    s.glow((wx, PC[1] - 20), 60, (255, 110, 40), .6 * a)
    for j, (y, f0) in enumerate(((150, 3), (178, 8))):   # bullets melting in the band
        k = ramp(f, f0, f0 + 6)
        if k <= 0:
            continue
        x = wx + 70 * (1 - ease_out(k))
        heat = ramp(f, f0 + 3, f0 + 8); gone = ramp(f, f0 + 10, f0 + 16)
        col = A.lerp3((110, 110, 120), (255, 150, 60), (255, 240, 200), heat)
        s.glow((x, y), 6 + 10 * heat, ORANGE, heat * (1 - gone))
        s.ellipse((x, y + 4 * heat), 4 * (1 - .4 * heat), 2.2 * (1 + .6 * heat), col, 1 - gone, blur=.3)
        for d in range(4):
            t = ramp(f, f0 + 8 + d, f0 + 16 + d)
            if 0 < t < 1:
                s.circle((x - 2 + d * 1.5, y + 6 + 40 * t * t), 1.2 * (1 - t) + .4, ORANGE, 1 - t, add=True)


def mirror_flame_fx(s, f, L):
    """Mirror Flame: a glassy oval of flame forms in front of them; a shadow bolt hits it and goes straight back out."""
    a = wall_env(f, out=20)
    c = (PC[0] + 48, PC[1] - 20)
    s.glow(c, 50, (255, 140, 70), .7 * a)
    s.ellipse(c, 16 * a + .1, 46 * a + .1, (255, 200, 150), .3 * a, add=True, blur=2)
    for i in range(18):
        an = TAU * i / 18
        b = (c[0] + math.cos(an) * 14 * a, c[1] + math.sin(an) * 44 * a)
        s.flame(b, 10 * a + 1, 2.4, math.degrees(math.atan2(math.sin(an) * 44, math.cos(an) * 14)), f / 6, i, a=.85 * a, glow=False)
    g = ramp(f, 4, 14)   # glint sweep
    if 0 < g < 1:
        s.line([(c[0] - 8 + 14 * g, c[1] - 36), (c[0] - 2 + 14 * g, c[1] + 30)], 2, (255, 255, 255), .5 * math.sin(math.pi * g), add=True, blur=1)
    k = ramp(f, 2, 7)
    if 0 < k < 1:
        A.shadow_bolt(s, (c[0] + 90 * (1 - k), c[1]), (-1, 0), min(1, k * 4), L=18)
    kk = ramp(f, 7, 16)
    if 0 < kk < 1:
        A.shadow_bolt(s, (c[0] + 6 + 110 * ease_out(kk), c[1] - 8 * kk), (1, -.08), 1 - kk ** 2 * .5, L=20, col=(255, 160, 220))
        if kk < .4:
            A.splash(s, (c[0] + 4, c[1]), kk / .4, col=(255, 210, 235), seed=2, ang=0, r=12)


def five_hours_fx(s, f, L):
    """Five Hours: a ghost clock spins five times round over them, then the dome of calm fire it bought settles on."""
    a = env(f, 0, 3, 20, 28)
    cc = (PC[0], PC[1] - 96)
    s.circle(cc, 14, (20, 16, 20), .5 * a, outline=(255, 230, 200), ow=.8)
    for i in range(12):
        an = TAU * i / 12
        s.line([(cc[0] + math.cos(an) * 11, cc[1] + math.sin(an) * 11), (cc[0] + math.cos(an) * 13, cc[1] + math.sin(an) * 13)], .6, (255, 230, 200), a)
    k = ramp(f, 0, 14)
    for L_, rev, w in ((7, 5 / 12 * ease_out(k), 1.1), (11, 5 * ease_out(k), .7)):   # minute hand goes round five times
        an = TAU * rev - math.pi / 2
        s.line([cc, (cc[0] + math.cos(an) * L_, cc[1] + math.sin(an) * L_)], w, (255, 230, 200), a)
    for q in range(6):   # blur of the hand
        an = TAU * 5 * ease_out(max(0, k - q * .01)) - math.pi / 2
        s.line([cc, (cc[0] + math.cos(an) * 11, cc[1] + math.sin(an) * 11)], .6, GOLD, .3 * a * (1 - q / 6) * (1 - k), add=True)
    d = ramp(f, 4, 12) * (1 - ramp(f, 20, 28))
    c = (PC[0], PC[1] - 10)
    s.ring(c, 62, 3, (255, 150, 70), .7 * d, add=True, a0=180, a1=360, blur=1.2)
    s.ring((PC[0], GROUND), 62, 2, (255, 190, 110), .7 * d, add=True, squash=.22, blur=.6)
    s.glow(c, 70, (255, 140, 70), .3 * d)
    for i in range(10):
        an = math.pi + math.pi * (i + .5) / 10
        b = (c[0] + math.cos(an) * 62, c[1] + math.sin(an) * 62 * .98)
        if b[1] < GROUND:
            s.flame(b, 9 * d + .5, 2.4, math.degrees(an), f / 6, i, a=.7 * d, glow=False)


def cover_fire_fx(s, f, L):
    """Cover Fire (one per player): a canopy of flame spreads over them; shadow bolts rain onto it and break."""
    a = wall_env(f, out=20)
    c = (PC[0], PC[1] - 84)
    sp = ease_out(ramp(f, 0, 6))
    s.glow(c, 70, (255, 140, 60), .5 * a)
    for i in range(16):
        an = math.pi * (i + .5) / 16
        b = (c[0] - math.cos(an) * 66 * sp, c[1] - math.sin(an) * 16 * sp)
        s.flame(b, 12 * a + 1, 3, -90, f / 6, i, a=.85 * a, glow=i % 4 == 0, sway=.2)
    s.ring((c[0], c[1] + 2), 66 * sp + .1, 1.4, (255, 220, 160), .6 * a, add=True, a0=180, a1=360, squash=.25, blur=.6)
    for j in range(4):
        r = random.Random(400 + j); f0 = 3 + j * 3.5; x = c[0] + r.uniform(-50, 50)
        k = ramp(f, f0, f0 + 4)
        if 0 < k < 1:
            A.shadow_bolt(s, (x + 10 * (1 - k), c[1] - 80 * (1 - k) - 14), (-.12, 1), min(1, k * 4), L=16)
        kk = ramp(f, f0 + 4, f0 + 10)
        if 0 < kk < 1:
            A.splash(s, (x, c[1] - 14), kk, seed=j, ang=-90, n=7, r=10)


def ring_of_fire_fx(s, f, L):
    """Ring of Fire: a fuse of fire runs round him on the ground, then the whole ring stands up and keeps burning."""
    T, H = 30, 3
    a = env(f, 0, 1, 22, T)
    c = (HERO[0], GROUND - 2)
    run = ease_out(ramp(f, 0, H + 3))
    n = 26
    s.glow((c[0], c[1] - 20), 80, (255, 120, 40), .6 * a * run)
    for i in range(n):
        an = TAU * (i + .5) / n
        if (an / TAU) > run:
            continue
        b = (c[0] + math.cos(an) * 74, c[1] + math.sin(an) * 16)
        up = ramp(f, H + an / TAU * 4, H + 4 + an / TAU * 4)
        hh = (8 + 22 * up + 4 * math.sin(f * .5 + i)) * (.8 + .2 * math.sin(an))
        s.flame(b, hh * a + .5, 4, -90, f / 6, i, a=.9 * a, glow=i % 5 == 0, sway=.15)
    fu = (c[0] + math.cos(TAU * run) * 74, c[1] + math.sin(TAU * run) * 16)
    if run < 1:
        s.glow(fu, 16, HOT, 1); s.circle(fu, 3, HOT, 1, add=True)
    s.ellipse(c, 74, 16, (255, 120, 40), .3 * a * run, add=True, blur=3)


def cinder_aura_fx(s, f, L):
    """Cinder Aura: a swarm of cinders lifts off the ground and settles into a tilted orbit round him."""
    T = 30
    a = env(f, 0, 2, 22, T)
    for i in range(36):
        r = random.Random(500 + i)
        k = ease_out(ramp(f, r.uniform(0, 4), r.uniform(6, 10)))
        ph = r.random(); rr = 52 + 16 * r.random(); tilt = r.uniform(.25, .4)
        an = TAU * (ph + f / 40)
        p0 = (HERO[0] + r.uniform(-40, 40), GROUND)
        p1 = (HERO[0] + math.cos(an) * rr, HERO[1] - 20 + math.sin(an) * rr * tilt)
        p = (p0[0] + (p1[0] - p0[0]) * k, p0[1] + (p1[1] - p0[1]) * k)
        front = math.sin(an) > 0
        sz = r.uniform(.9, 1.8)
        s.circle(p, sz * 2.6, ORANGE, .3 * a, add=True, blur=sz)
        s.circle(p, sz, HOT if front else GOLD, (1 if front else .55) * a, add=True)
    s.ring((HERO[0], HERO[1] - 20), 60, .8, GOLD, .4 * a * ramp(f, 3, 10), add=True, squash=.32)


def pyre_guard_fx(s, f, L):
    """Pyre Guard: logs of fire stack up at his feet and a tall shield-shaped flame stands up out of them in front of him."""
    T, H = 30, 6
    a = env(f, 0, H, 22, T)
    pc = (HERO[0] + 50, GROUND)
    for i in range(4):
        k = ramp(f, i, i + 3)
        y = pc[1] - 2 - i * 5; w = 22 - i * 4
        if k > 0:
            s.line([(pc[0] - w, y), (pc[0] + w, y - 1)], 4.4, (70, 40, 24), a * k)
            s.line([(pc[0] - w + 2, y - 1.2), (pc[0] + w - 2, y - 2.2)], 1, (255, 140, 60), .7 * a * k, add=True)
    up = ease_out(ramp(f, 2, H + 2))
    sh = [(pc[0] - 20, pc[1] - 120), (pc[0] + 20, pc[1] - 120), (pc[0] + 18, pc[1] - 76), (pc[0], pc[1] - 44), (pc[0] - 18, pc[1] - 76)]
    sh = [(x, pc[1] - (pc[1] - y) * up) for x, y in sh]
    s.glow((pc[0], pc[1] - 70 * up), 60, (255, 140, 60), .7 * a)
    s.poly(sh, (255, 190, 110), .25 * a, add=True, blur=2)
    s.flame((pc[0], pc[1] - 18), 100 * up * a + 1, 18, -90, f / 6, 3, a=.85 * a, sway=.08)
    s.line(sh + [sh[0]], 1.2, (255, 230, 180), .8 * a, add=True, blur=.4)
    for i in range(6):
        s.flame((pc[0] - 16 + i * 6.4, pc[1] - 20), 18 * a + 1, 4, -90, f / 6, i + 9, a=.85 * a, glow=False)
    k = ramp(f, H, H + 8)
    if 0 < k < 1:
        s.ring((pc[0], pc[1] - 80), 10 + 40 * ease_out(k), 2 * (1 - k) + .3, HOT, 1 - k, add=True, squash=1.6)


def scald_fx(s, f, L):
    """Scald (one per enemy): its puddle boils and a geyser of steam blasts up into it; Burn catches if it meant to swing."""
    T, H = 30, 6
    b = ramp(f, 0, H)
    s.ellipse((FOE[0], GROUND), 40, 6, (255, 120, 60), .6 * env(f, 0, 3, 20, T), add=True, blur=1.5)
    for i in range(10):   # boiling bubbles first
        r = random.Random(600 + i); t = ramp(f, r.uniform(0, H), r.uniform(0, H) + 5)
        if 0 < t < 1:
            s.circle((FOE[0] + r.uniform(-34, 34), GROUND - 2 - 4 * t), 1 + 2 * t, (255, 210, 180), 1 - t, add=True)
    for i in range(26):   # the geyser
        r = random.Random(620 + i); t = ramp(f, H - 1 + r.uniform(0, 8), H + 6 + r.uniform(0, 12))
        if 0 < t < 1:
            p = (FOE[0] + r.uniform(-24, 24) * (1 + t * .5), GROUND - 150 * ease_out(t))
            s.circle(p, 5 + 14 * t, (225, 230, 245), .5 * math.sin(math.pi * t), blur=3)
    k = ramp(f, H, H + 6)
    if 0 < k < 1:
        s.glow((FOE[0], GROUND - 40), 50, (255, 230, 220), .8 * (1 - k))
    foe_flames(s, f, H + 2, 20, T, n=6, seed=9, size=.8)
    if b > 0:
        text_slam(s, "HSSS!", (FOE[0] + 10, FOE[1] - 110), 18, f, H, 22, col=(240, 245, 255), stroke=(40, 60, 90))


def sit_still_fx(s, f, L):
    """Sit Still: he tries; a hush falls round him, the heat on his head flickers up, and the guard settles anyway."""
    T, H = 30, 6
    a = env(f, 0, H, 22, T)
    head = (HERO[0], HERO[1] - 60)
    for i in range(5):   # the fire on his head he can't keep down
        s.flame((head[0] - 14 + i * 7, head[1] + 4), (14 + 8 * math.sin(f * .9 + i * 1.7)) * a + .5, 3, -90 + 10 * math.sin(f * .7 + i), f / 5, i, a=.8 * a, glow=i == 2, sway=.3)
    for i in range(3):   # calm ripples (the Block)
        t = ramp(f, i * 3, i * 3 + 14)
        if 0 < t < 1:
            s.ring((HERO[0], GROUND), 20 + 70 * t, 1.4 * (1 - t) + .3, (220, 230, 255), .7 * (1 - t), add=True, squash=.22)
    k = ramp(f, H - 1, H + 6)
    if 0 < k < 1:
        s.ring((HERO[0], HERO[1] - 10), 50 + 10 * k, 3 * (1 - k) + .5, (255, 190, 120), 1 - k, add=True, a0=180, a1=360)
    for j in range(3):   # irritation marks
        t = ramp(f, 4 + j * 3, 12 + j * 3)
        if 0 < t < 1:
            p = (head[0] + 30 + j * 7, head[1] - 4 - j * 8)
            for d in ((-3, 0, 3, 0), (0, -3, 0, 3)):
                s.line([(p[0] + d[0], p[1] + d[1]), (p[0] + d[2], p[1] + d[3])], 1, (255, 110, 90), math.sin(math.pi * t), add=True)


def counter_shot(s, f, L, H, pal=FIRE, ball=6, n_in=6, col_in=GOLD):
    """Shared counter shot. hero: the hits he took gather into his palm. span: it lets go at R0 and lands on H."""
    if L == "hero":
        k = ramp(f, 0, R0)
        for i in range(n_in):
            r = random.Random(700 + i); t = ramp(f, r.uniform(-1, 1), R0)
            if 0 < t < 1:
                an = r.uniform(0, TAU); d = 40 * (1 - t)
                s.circle((PALM[0] + math.cos(an) * d, PALM[1] + math.sin(an) * d), 1.4, col_in, math.sin(math.pi * t) + .3, add=True, blur=.3)
        g = k * (1 - ramp(f, R0, R0 + 3))
        s.glow(PALM, 10 + 10 * g, pal[1], g)
        if g > 0:
            s.fireball(PALM, ball * g + .1, f / 6, pal=pal, a=g)
        return False
    if L == "span":
        k = ramp(f, R0, H)
        if 0 < k < 1:
            comet(s, lambda t: arc_pt(t, h=10), ease_out(k), f, pal=pal)
        return False
    return f >= H


def retaliate_fx(s, f, L):
    """Retaliate. hero: every hit he took for someone gathers in his fist as gold. span: it flies. foe: all of it lands at once."""
    H, T = 10, 26
    if not counter_shot(s, f, L, H, n_in=10):
        return
    k = ramp(f, H, H + 10)
    impact(s, TG, 34, k, seed=11)
    for i in range(8):   # the hits, landing as a ring of gold strikes
        r = random.Random(720 + i); t = ramp(f, H + i * .6, H + 6 + i * .6)
        if 0 < t < 1:
            an = TAU * i / 8; d = 10 + 30 * ease_out(t)
            s.circle((TG[0] + math.cos(an) * d, TG[1] + math.sin(an) * d * .7), 3 * (1 - t) + .5, GOLD, 1 - t, add=True, blur=.4)
    foe_flames(s, f, H + 1, 18, T, n=5, seed=12, size=.7)


def searing_counter_fx(s, f, L):
    """Searing Counter. hero: a flame guard flicks up at his palm. span: it snaps out as a searing lance. foe: it scorches in."""
    H, T = 10, 26
    if L == "hero":
        g = env(f, 0, 3, R0 + 1, R0 + 6)
        s.ring((PALM[0] + 8, PALM[1]), 14, 2.4, (255, 200, 120), .9 * g, add=True, a0=-80, a1=80, blur=.6)
        for i in range(7):
            an = -60 + i * 20
            s.flame((PALM[0] + 8 + math.cos(math.radians(an)) * 13, PALM[1] + math.sin(math.radians(an)) * 13), 8 * g + .3, 2.4, an, f / 6, i, a=g, glow=False)
        s.glow(PALM, 18, ORANGE, .8 * g)
        return
    if L == "span":
        k = ramp(f, R0, H); on = env(f, R0, H, H + 1, H + 5)
        if on > 0:
            q = arc_pt(ease_out(k))
            s.line([arc_pt(max(0, ease_out(k) - .5)), q], 5 * on, ORANGE, .5 * on, add=True, blur=2)
            s.line([arc_pt(max(0, ease_out(k) - .5)), q], 1.8 * on, HOT, on, add=True)
            s.glow(q, 10, GOLD, on)
        return
    if f < H:
        return
    k = ramp(f, H, H + 9)
    impact(s, TG, 26, k, seed=13, col=ORANGE)
    s.glow(TG, 14, HOT, (1 - k) * .8)
    foe_flames(s, f, H + 1, 18, T, n=6, seed=14, size=.8)


def returned_to_sender_fx(s, f, L):
    """Returned to Sender. hero: the bullets he stopped tumble up into his palm. span: one by one they fly home. foe: they land."""
    H, T = 10, 26
    if L == "hero":
        for i in range(5):
            t = ramp(f, i * .6, R0 + i * .4)
            p = (PALM[0] - 20 + i * 8, PALM[1] + 20 - 24 * ease_out(t))
            a = env(f, 0, 2, R0 + i * .4, R0 + i * .4 + 1)
            s.ellipse(p, 3, 1.8, (255, 170, 60), a); s.glow(p, 6, ORANGE, .7 * a)
        return
    if L == "span":
        for i in range(5):
            k = ramp(f, R0 + i * .5, H + i * .5 - .5)
            if 0 < k < 1:
                path = lambda t, i=i: arc_pt(t, a=(PALM[0], PALM[1] - 8 + i * 4), h=14 + i * 4)
                spark(s, path, ease_out(k), n=8, size=1.2)
        return
    if f < H:
        return
    for i in range(5):
        k = ramp(f, H + i * .5, H + 8 + i * .5)
        impact(s, (TG[0] - 6 + i * 3, TG[1] - 10 + i * 5), 12, k, seed=15 + i)
    k = ramp(f, H + 2, T)
    if k < 1:
        A_ = math.sin(math.pi * min(1, k * 1.4))
        s.text("RETURN TO SENDER", (TG[0], TG[1] - 64), 13, (230, 60, 50), .95 * A_, rot=4, stroke=(40, 10, 10), sw=.6)


def banked_strike_fx(s, f, L):
    """Banked Strike. hero: coals glow at his palm, banked. span: they let go as one heavy blow. foe: it lands and keeps glowing."""
    H, T = 10, 26
    pal = ((150, 30, 20), (230, 80, 30), (255, 150, 60), (255, 230, 170))
    if L == "hero":
        k = ramp(f, 0, R0); g = k * (1 - ramp(f, R0, R0 + 2))
        for i in range(12):
            r = random.Random(740 + i)
            p = (PALM[0] + r.uniform(-8, 8), PALM[1] + r.uniform(-5, 5))
            s.circle(p, r.uniform(1, 2), (255, 90 + int(80 * (.5 + .5 * math.sin(f + i))), 30), g, add=True, blur=.3)
        s.glow(PALM, 18, (255, 90, 30), .9 * g)
        return
    if L == "span":
        k = ramp(f, R0, H)
        if 0 < k < 1:
            comet(s, lambda t: arc_pt(t, h=6), k ** 1.5, f, size=1.4, pal=pal)
        return
    if f < H:
        return
    k = ramp(f, H, H + 10)
    impact(s, TG, 40, k, seed=16, col=ORANGE)
    for i in range(14):   # coals scattered on it, still glowing
        r = random.Random(760 + i); g = env(f, H + 1, H + 3, 18, T)
        p = (FOE[0] + r.uniform(-24, 24), FOE[1] + r.uniform(-50, 30))
        s.circle(p, r.uniform(1, 2.2), (255, 100 + int(60 * (.5 + .5 * math.sin(f * .7 + i))), 30), g, add=True, blur=.3)
        s.glow(p, 4, (255, 90, 30), .4 * g)


def bullet_burn_fx(s, f, L):
    """Bullet Burn: a tracer of gunfire comes in at them; each bullet goes up like a little meteor and is ash before it lands."""
    H, T = 7, 27
    wx = PC[0] + 40
    for i in range(5):
        r = random.Random(780 + i)
        f0 = R0 - 4 + i * 1.6; y = PC[1] - 40 + r.uniform(-20, 20)
        k = ramp(f, f0, f0 + 6)
        if k <= 0:
            continue
        x = wx + 120 * (1 - k)
        burn = ramp(f, f0 + 2, f0 + 6); gone = ramp(f, f0 + 6, f0 + 9)
        if gone < 1:
            s.flame((x, y), (8 + 22 * burn) * (1 - gone) + .3, 2 + 2 * burn, 0, f / 4, i, a=burn * (1 - gone), sway=.04)
            s.ellipse((x, y), 3, 1.6, A.lerp3((130, 130, 140), (255, 160, 60), (255, 240, 200), burn), 1 - gone)
            s.line([(x + 3, y), (x + 18, y)], .6, (255, 240, 220), .6 * (1 - burn), add=True)
        if 0 < gone:
            for q in range(4):
                t = ramp(f, f0 + 6 + q * .5, f0 + 16 + q * .5)
                if 0 < t < 1:
                    s.circle((x - 4 - 6 * t + q * 2, y + 10 * t), 2 + 5 * t, (80, 74, 76), .5 * (1 - t), blur=1.5)
    s.glow((wx, PC[1] - 40), 40, (255, 140, 60), .5 * env(f, 1, H, 14, T))


def masters_flame_fx(s, f, L):
    """Master's Flame: ash swirls up round his feet, catches, and spreads into wings of the Master's fire; feathers drift down."""
    T, H = 30, 4
    a = env(f, 0, H, 20, T)
    for i in range(20):   # the ash rising and catching
        r = random.Random(800 + i); t = ramp(f, r.uniform(-2, 3), r.uniform(10, 16))
        if 0 < t < 1:
            an = r.uniform(0, TAU) + t * 3
            p = (HERO[0] + math.cos(an) * 50 * (1 - t), GROUND - 10 - 130 * t)
            lit = max(0, min(1, (t - .3) / .3))
            s.circle(p, 1.4, A.lerp3((70, 64, 66), (255, 140, 50), (255, 230, 170), lit), math.sin(math.pi * t), add=lit > .3, blur=.2)
    sp = ease_out(ramp(f, H - 2, H + 6))
    c = (HERO[0], HERO[1] - 40)
    s.glow(c, 90, (255, 170, 80), .5 * a)
    for side in (-1, 1):
        for j in range(8):
            an = math.radians(-90 + side * (30 + j * 12) * sp)
            s.flame(c, (60 - j * 4) * a * sp + .5, 6, math.degrees(an), f / 6, j + (10 if side > 0 else 0), a=.6 * a, glow=j % 3 == 0, sway=.08)
    for i in range(6):
        r = random.Random(820 + i); t = ramp(f, H + i, H + 14 + i)
        if 0 < t < 1:
            p = (HERO[0] + r.uniform(-70, 70) + 8 * math.sin(TAU * t), HERO[1] - 110 + 120 * t)
            A.feather(s, p, 14, 70 + 30 * math.sin(TAU * t + i), a=math.sin(math.pi * t))


def pilot_light_fx(s, f, L):
    """Pilot Light: a small blue-based flame lights at his chest and stays, steady; three warm motes drift off to his hand."""
    T = 28
    a = env(f, 0, 2, 20, T)
    c = (HERO[0] + 2, HERO[1] - 24)
    s.glow(c, 22, (80, 140, 255), .5 * a)
    s.glow(c, 30, (255, 150, 70), .4 * a)
    s.flame((c[0], c[1] + 4), 16 * a + .5, 3.6, -90, f / 8, 2, a=a, sway=.06)
    s.flame((c[0], c[1] + 6), 8 * a + .5, 2.4, -90, f / 8, 1, pal=BLUE_FIRE, a=.9 * a, glow=False, sway=.04)
    for i in range(3):
        t = ramp(f, 4 + i * 3, 16 + i * 3)
        if 0 < t < 1:
            p = (c[0] + (40 + i * 8) * t, c[1] - 30 * math.sin(math.pi * t) + 20 * t)
            s.circle(p, 1.6, GOLD, math.sin(math.pi * t), add=True, blur=.3); s.glow(p, 5, ORANGE, .5 * math.sin(math.pi * t))


def patient_flame_fx(s, f, L):
    """Patient Flame: time slows round him; an hourglass of light turns once over his head and a still flame sinks into his hands."""
    T = 28
    a = env(f, 0, 2, 20, T)
    c = (HERO[0], HERO[1] - 96)
    rot = math.pi * ease_out(ramp(f, 2, 14))
    ca, sa = math.cos(rot), math.sin(rot)
    P = lambda x, y: (c[0] + x * ca - y * sa, c[1] + x * sa + y * ca)
    for sgn in (-1, 1):
        s.poly([P(-10, sgn * 16), P(10, sgn * 16), P(1, 0), P(-1, 0)], (255, 220, 170), .2 * a, add=True, blur=.4)
        s.line([P(-10, sgn * 16), P(10, sgn * 16), P(1, 0), P(-1, 0), P(-10, sgn * 16)], .8, (255, 230, 190), .8 * a, add=True)
    for i in range(3):
        t = ramp(f, i * 4, i * 4 + 16)
        if 0 < t < 1:
            s.ring((HERO[0], HERO[1] - 20), 20 + 60 * t, 1 * (1 - t) + .2, (220, 230, 255), .6 * (1 - t), add=True, squash=.35)
    k = ramp(f, 10, 20)
    p = (c[0] + (PALM[0] + 6 - c[0]) * ease_out(k), c[1] + (PALM[1] - 8 - c[1]) * ease_out(k))
    s.flame((p[0], p[1] + 4), 12 * a + .5, 3, -90, f / 10, 1, a=a, sway=.03)


EFFECTS3 = {
    "flame_screen": ("FlameScreen", 28, flame_screen_fx, [(PL, PL.capitalize(), (PC[0] - 10, 90, 160, 160), 1.1)]),
    "wall_of_flame": ("WallOfFlame", 28, wall_of_flame_fx, [(PL, PL.capitalize(), (PC[0] - 20, 0, 150, 250), 1.0)]),
    "cinder_wall": ("CinderWall", 28, cinder_wall_fx, [("hero", "Hero", (110, 90, 90, 160), 1.2)]),
    "sear_the_air": ("SearTheAir", 28, sear_the_air_fx, [(PL, PL.capitalize(), (PC[0] + 10, 80, 150, 170), 1.1)]),
    "mirror_flame": ("MirrorFlame", 28, mirror_flame_fx, [(PL, PL.capitalize(), (PC[0] - 30, 50, 250, 180), 1.0)]),
    "five_hours": ("FiveHours", 28, five_hours_fx, [(PL, PL.capitalize(), (PC[0] - 90, 50, 180, 200), 1.1)]),
    "cover_fire": ("CoverFire", 28, cover_fire_fx, [(PL, PL.capitalize(), (PC[0] - 90, -20, 180, 140), 1.1)]),
    "ring_of_fire": ("RingOfFire", 30, ring_of_fire_fx, [("hero", "Hero", (10, 150, 200, 110), 1.1)]),
    "cinder_aura": ("CinderAura", 30, cinder_aura_fx, [("hero", "Hero", (20, 100, 180, 150), 1.1)]),
    "pyre_guard": ("PyreGuard", 30, pyre_guard_fx, [("hero", "Hero", (100, 40, 120, 210), 1.1)]),
    "scald": ("Scald", 30, scald_fx, [("foe", "Foe", (250, 40, 160, 210), 1.1)]),
    "sit_still": ("SitStill", 30, sit_still_fx, [("hero", "Hero", (20, 70, 200, 180), 1.1)]),
    "retaliate": ("Retaliate", 26, retaliate_fx, [("hero", "Hero", (60, 140, 100, 100), 1.4), ("span", "Span", (90, 100, 260, 120), 1.0),
                                                  ("foe", "Foe", (250, 60, 160, 170), 1.2)]),
    "searing_counter": ("SearingCounter", 26, searing_counter_fx, [("hero", "Hero", (80, 160, 70, 60), 1.5), ("span", "Span", (100, 120, 250, 90), 1.0),
                                                                   ("foe", "Foe", (260, 70, 140, 160), 1.3)]),
    "returned_to_sender": ("ReturnedToSender", 26, returned_to_sender_fx, [("hero", "Hero", (75, 160, 70, 70), 1.5), ("span", "Span", (90, 90, 260, 130), 1.0),
                                                                           ("foe", "Foe", (230, 50, 200, 180), 1.2)]),
    "banked_strike": ("BankedStrike", 26, banked_strike_fx, [("hero", "Hero", (80, 165, 60, 50), 1.6), ("span", "Span", (50, 80, 320, 180), 1.0),
                                                             ("foe", "Foe", (220, 20, 220, 240), 1.1)]),
    "bullet_burn": ("BulletBurn", 27, bullet_burn_fx, [(PL, PL.capitalize(), (PC[0] + 20, 80, 170, 130), 1.1)]),
    "masters_flame": ("MastersFlame", 30, masters_flame_fx, [("hero", "Hero", (-10, 0, 240, 250), 1.0)]),
    "pilot_light": ("PilotLight", 28, pilot_light_fx, [("hero", "Hero", (70, 100, 110, 100), 1.3)]),
    "patient_flame": ("PatientFlame", 28, patient_flame_fx, [("hero", "Hero", (10, 40, 200, 180), 1.1)]),
}
EFFECTS.update(EFFECTS3)
PREVIEW_FPS.update({k: 20 for k in ("Retaliate", "SearingCounter", "ReturnedToSender", "BankedStrike", "BulletBurn")})
# previewed as played on yourself (solo), where their Foe layer sits on RedHawk
SELF_PREVIEW = {"flame_screen", "wall_of_flame", "sear_the_air", "mirror_flame", "five_hours", "cover_fire", "bullet_burn"}


# ==================================================================== batch 4 (gems / threat scanner / Flight / team / lessons)
HUD = A.HUD
GEMP = (FOE[0], FOE[1] - 40)          # where the weak spot / gem shows on the target
SPAL = ((70, 20, 120), (140, 60, 220), (200, 140, 255), (240, 225, 255))   # shadow (purple) fire
HEAD = (HERO[0] + 6, HERO[1] - 50)


def lock_on(s, c, f, f0, f1, r=22, col=HUD, a=1.0):
    """Reticle drops in big and spinning, snaps tight at f1."""
    k = ramp(f, f0, f1)
    if k <= 0:
        return 0
    rr = r * (1 + 1.6 * (1 - ease_out(k)))
    A.reticle(s, c, rr, 200 * (1 - ease_out(k)), col=col, a=a * min(1, k * 3), w=1.1)
    return k


def rising_cards(s, f, f0, n, c, spread=50, rise=90, col=GOLD, dur=12, step=2):
    """n cards pulled up out of an effect towards the hand (draw)."""
    for i in range(n):
        t = ramp(f, f0 + i * step, f0 + i * step + dur)
        if 0 < t < 1:
            x = c[0] + (i - (n - 1) / 2) * spread / max(1, n - 1) * ease_out(t)
            A.card_rect(s, (x, c[1] - rise * ease_out(t)), 12, 17, (i - (n - 1) / 2) * 10 * t, edge=col, a=math.sin(math.pi * t) ** .5, ow=.6)


def ankokus_shadow_fx(s, f, L):
    """Ankoku's Shadow. hero: shadow pools in his palm. span: a black-purple fireball. foe: a shadow hand closes on it in purple fire."""
    H, T = 11, 31
    if L == "hero":
        k = env(f, 0, 3, R0, R0 + 3)
        if k > 0:
            s.glow(PALM, 20, SHADOW, k)
            for i in range(8):
                an = TAU * i / 8 + f * .4
                d = 18 * (1 - ramp(f, 0, R0))
                s.circle((PALM[0] + math.cos(an) * d, PALM[1] + math.sin(an) * d), 1.4, (200, 140, 255), k, add=True)
            s.circle(PALM, 4 * k, (20, 4, 30), k)
        return
    if L == "span":
        if R0 <= f < H:
            k = ramp(f, R0, H); p = arc_pt(k, h=20)
            for q in range(10):
                pq = arc_pt(max(0, k - q * .025), h=20)
                s.circle(pq, 7 - q * .5, (30, 6, 40), .9 * (1 - q / 10), blur=.6)
                s.circle(pq, 8 - q * .5, SHADOW, .35 * (1 - q / 10), add=True, blur=1.2)
            s.circle(p, 6, (14, 2, 20), 1)
            s.ring(p, 6.5, 1, (220, 170, 255), .9, add=True)
            s.glow(p, 16, SHADOW, .8)
        return
    if f < H:
        return
    k = ramp(f, H, H + 7)
    impact(s, TG, 22, k, seed=31, col=SHADOW)
    g = env(f, H, H + 3, T - 8, T)   # a shadow hand rises from the floor and closes on it
    if g > 0:
        cl = ease_out(ramp(f, H + 1, H + 8))
        for i in range(5):
            an = math.radians(-150 + i * 30)
            base = (FOE[0] + math.cos(an) * 10, GROUND - 4)
            tip = (FOE[0] + math.cos(an) * (44 - 30 * cl), GROUND - 50 - 60 * cl + abs(i - 2) * 8)
            mid = ((base[0] + tip[0]) / 2 + math.cos(an) * 14 * (1 - cl), (base[1] + tip[1]) / 2)
            s.line([base, mid, tip], 5 - abs(i - 2), (16, 4, 22), .9 * g, blur=.4)
            s.line([base, mid, tip], 1, (190, 120, 255), .6 * g, add=True)
    foe_flames(s, f, H + 2, T - 6, T, n=8, seed=31, size=1.1, pal=SPAL)
    for i, (txt, dy) in enumerate((("WEAK", -96), ("VULNERABLE", -82))):
        text_slam(s, txt, (FOE[0] + 4, FOE[1] + dy), 9, f, H + 3 + i * 2, T - 2, col=(230, 200, 255), stroke=(40, 10, 60))


def crack_the_gem_fx(s, f, L):
    """Crack the Gem. hero: his fist catches fire. foe: the gem shows, cracks spread through it, it bursts at the hit."""
    H, T = 12, 30
    if L == "hero":
        k = env(f, 0, 4, H - 2, H + 2)
        if k > 0:
            fp = (PALM[0] + 10, PALM[1] - 6)
            s.glow(fp, 20, ORANGE, k)
            s.flame(fp, 16 * k, 5, -60, f / 6, 1, a=k)
        return
    g = env(f, 0, 4, H + 2, H + 6)
    if g > 0:
        s.glow(GEMP, 26, PURPLE, g)
        r = 10
        s.poly([(GEMP[0], GEMP[1] - r), (GEMP[0] + r * .8, GEMP[1]), (GEMP[0], GEMP[1] + r * .8), (GEMP[0] - r * .8, GEMP[1])],
               (190, 140, 250), g, outline=(30, 10, 40), ow=.6)
        cr = ramp(f, 3, H)
        rnd = random.Random(41)
        for i in range(8):
            an = rnd.uniform(0, TAU); pts = [GEMP]
            for j in range(1, 4):
                pts.append((GEMP[0] + math.cos(an + rnd.uniform(-.4, .4)) * 4 * j * cr, GEMP[1] + math.sin(an + rnd.uniform(-.4, .4)) * 4 * j * cr))
            s.line(pts, .9, ORANGE, g * min(1, cr * 3), add=True)
        if f < H:
            A.reticle(s, GEMP, 16, f * 8, a=.5 * g, w=.6)
    if f >= H:
        k = ramp(f, H, H + 8)
        impact(s, GEMP, 30, k, seed=42, col=(200, 150, 255))
        for i in range(16):
            r = random.Random(420 + i); t = ramp(f, H, H + 12 + r.uniform(0, 6))
            if 0 < t < 1:
                an = r.uniform(0, TAU); d = 6 + 60 * ease_out(t)
                A.shard(s, (GEMP[0] + math.cos(an) * d, GEMP[1] + math.sin(an) * d + 30 * t * t), r.uniform(2, 4) * (1 - .5 * t), t * 8 + i, a=1 - t)
        text_slam(s, "CRACK!", (FOE[0] + 10, FOE[1] - 100), 14, f, H, T - 2)


def gem_smash_fx(s, f, L):
    """Gem Smash. hero: a fireball in his palm. span: it flies straight. foe: it hits the gem dead centre and the gem bursts."""
    H, T = 10, 28
    if L == "hero":
        k = env(f, 0, 3, R0, R0 + 2)
        if k > 0:
            s.glow(PALM, 18, ORANGE, k); s.fireball(PALM, 5 * k, f / 6)
        return
    if L == "span":
        if R0 <= f < H:
            k = ramp(f, R0, H); p = (PALM[0] + (GEMP[0] - PALM[0]) * k, PALM[1] + (GEMP[1] - PALM[1]) * k)
            for q in range(5):
                s.flame((p[0] - 8 - q * 9, p[1] + q * .6), 14 - q * 2, 5 - q * .6, 180, f / 6, q, a=.85 - q * .12, glow=False, sway=.08)
            s.fireball(p, 6.5, f / 6, spin=f * .5)
        return
    g = env(f, 0, 3, H, H + 1)
    if g > 0:
        s.glow(GEMP, 20, (120, 220, 160), g)
        r = 8
        s.poly([(GEMP[0], GEMP[1] - r), (GEMP[0] + r * .8, GEMP[1]), (GEMP[0], GEMP[1] + r * .8), (GEMP[0] - r * .8, GEMP[1])], (170, 255, 210), g, outline=(10, 40, 20), ow=.5)
    if f >= H:
        k = ramp(f, H, H + 8)
        impact(s, GEMP, 34, k, seed=43, col=(160, 255, 200))
        for i in range(22):
            r = random.Random(440 + i); t = ramp(f, H, H + 10 + r.uniform(0, 8))
            if 0 < t < 1:
                an = r.uniform(-1.6, 1.6); d = 8 + 70 * ease_out(t)
                A.shard(s, (GEMP[0] + math.cos(an) * d, GEMP[1] + math.sin(an) * d + 40 * t * t), r.uniform(2, 4.5) * (1 - .4 * t), t * 9 + i,
                        col=(170, 255, 210), a=1 - t)
        foe_flames(s, f, H + 1, 18, T, n=5, seed=44, size=.7)


def scan_strike_fx(s, f, L):
    """Scan Strike. hero: the watch flashes. foe: the scan locks on and reads the tier, then three talon slashes rip through it."""
    H, T = 8, 26
    if L == "hero":
        k = env(f, 0, 2, 5, 8)
        if k > 0:
            s.glow((PALM[0] - 6, PALM[1] - 4), 10, HUD, k)
            s.line([(PALM[0] - 6, PALM[1] - 4), (PALM[0] + 70, PALM[1] - 30)], 1.2, HUD, .5 * k, add=True, blur=.6)
        return
    a = env(f, 0, 1, T - 8, T)
    for i in range(2):   # scan bars sweep the target top to bottom
        t = ramp(f, i * 2, i * 2 + 7)
        if 0 < t < 1:
            y = FOE[1] - 80 + 130 * t
            s.line([(FOE[0] - 40, y), (FOE[0] + 40, y)], .8, HUD, .7 * math.sin(math.pi * t), add=True, blur=.4)
    lock_on(s, TG, f, 0, H - 2, r=18, a=a)
    if f >= 4:
        A.badge(s, (FOE[0] + 36, FOE[1] - 84), "B", 9 * (1.4 - .4 * ease_out(ramp(f, 4, 7))), a=a)
    for j in range(3):
        t = ramp(f, H + j, H + j + 6)
        if 0 < t < 1:
            y0 = TG[1] - 26 + j * 18
            p0, p1 = (FOE[0] - 40, y0 - 14), (FOE[0] + 40, y0 + 16)
            e = ease_out(min(1, t * 2))
            pe = (p0[0] + (p1[0] - p0[0]) * e, p0[1] + (p1[1] - p0[1]) * e)
            s.line([p0, pe], 3 * (1 - t) + .4, HOT, 1 - t, add=True, blur=.3)
            s.line([p0, pe], 8 * (1 - t) + .4, ORANGE, .5 * (1 - t), add=True, blur=1.5)
    impact(s, TG, 22, ramp(f, H, H + 6), seed=45)


def mark_the_weak_spot_fx(s, f, L):
    """Mark the Weak Spot: the reticle slams on, brackets close, and a burning weak point stays lit for a moment: HIT HERE."""
    T = 30
    a = env(f, 0, 1, T - 8, T)
    k = lock_on(s, GEMP, f, 0, 2, r=16, a=a)
    if k >= 1:
        p = ramp(f, 2, 6)
        s.glow(GEMP, 18 + 6 * math.sin(f * .7), (255, 150, 60), a)
        s.radial(GEMP, 7, HOT, a, power=1.5)
        if p < 1:
            s.ring(GEMP, 8 + 40 * ease_out(p), 2 * (1 - p) + .3, HOT, 1 - p, add=True)
        for sg in (-1, 1):
            for sv in (-1, 1):
                d = 30 + 20 * (1 - ease_out(p))
                q = (GEMP[0] + sg * d, GEMP[1] + sv * d * .8)
                s.line([(q[0], q[1] - sv * 8), q, (q[0] - sg * 8, q[1])], 1.1, HUD, a, add=True)
        text_slam(s, "WEAK SPOT", (FOE[0], FOE[1] - 108), 11, f, 3, T - 1, col=HUD, stroke=(60, 30, 0))


def hawks_eye_fx(s, f, L):
    """Hawk's Eye: his eyes flare gold; a wide sweep of sight goes out across the field and comes back as cards."""
    T = 28
    a = env(f, 0, 3, 18, T)
    s.glow(EYE, 10, (255, 220, 120), a)
    for sg in (-1, 1):
        s.line([(EYE[0] - 8, EYE[1]), (EYE[0] + 8, EYE[1])], .9, HOT, a, add=True)
    t = ramp(f, 2, 14)
    if 0 < t < 1:   # the sight cone sweeping out to the right
        r = 40 + 240 * ease_out(t)
        for q in range(4):
            an0, an1 = -20 + q * 8, 20 - q * 8
            s.ring(EYE, r - q * 6, 1.4, (255, 210, 110), .5 * (1 - t) * (1 - q / 4), add=True, a0=an0, a1=an1, blur=.5)
        s.poly([EYE, (EYE[0] + r * math.cos(math.radians(-20)), EYE[1] + r * math.sin(math.radians(-20))),
                (EYE[0] + r * math.cos(math.radians(20)), EYE[1] + r * math.sin(math.radians(20)))], (255, 210, 110), .12 * (1 - t), add=True, blur=3)
    rising_cards(s, f, 10, 3, (HERO[0] + 50, HERO[1] - 40), spread=40, rise=70)
    for i in range(10):   # gold motes coming back to him
        r = random.Random(450 + i); tt = ramp(f, 8 + r.uniform(0, 6), 16 + r.uniform(0, 6))
        if 0 < tt < 1:
            p0 = (EYE[0] + r.uniform(120, 200), EYE[1] + r.uniform(-40, 40))
            s.circle((p0[0] + (EYE[0] - p0[0]) * tt, p0[1] + (EYE[1] - p0[1]) * tt), 1.2, GOLD, math.sin(math.pi * tt), add=True)


def hold_the_flame_fx(s, f, L):
    """Hold the Flame: a flame in his hand pulled small and steady; heat rings go out to the simmering cards in hand."""
    T = 28
    a = env(f, 0, 3, 20, T)
    fp = (PALM[0] + 6, PALM[1] - 10)
    sz = 1 - .55 * ease_out(ramp(f, 2, 10))   # pulled in, tight
    s.glow(fp, 22 * sz + 6, (255, 190, 100), a)
    s.flame((fp[0], fp[1] + 5), 22 * sz * a + 1, 7 * sz + 1, -90, f / 10, 2, a=a, sway=.04 if f > 8 else .2)
    for i in range(3):
        t = ramp(f, 6 + i * 4, 18 + i * 4)
        if 0 < t < 1:
            s.ring(fp, 6 + 40 * t, 1 * (1 - t) + .3, (255, 220, 170), .7 * (1 - t), add=True, squash=.6)
    for i in range(3):   # cards below, gaining Simmer: blue-based flames rise on them
        t = ramp(f, 8 + i * 2, 14 + i * 2)
        if t <= 0:
            continue
        c = (HERO[0] - 30 + i * 30, HERO[1] + 54)
        A.card_rect(s, c, 12, 17, (i - 1) * 8, a=a * min(1, t * 2), ow=.6)
        s.flame((c[0], c[1] + 5), 10 * t, 3, -90, f / 6, i + 5, pal=((40, 80, 220), ORANGE, GOLD, HOT), a=a, glow=False)


def koujis_lesson_fx(s, f, L):
    """Kouji's Lesson: Kouji pops up with a fiery pointer, taps, 'KEEP IT'; a ring of fire locks round the hand so nothing's thrown away."""
    T = 28
    pop = env(f, 0, 3, 21, 26)
    kp = (HERO[0] - 50, HERO[1] - 40)
    if pop > 0:
        s.glow(kp, 24, (255, 230, 190), .6 * pop)
        if f <= 3:
            s.ring(kp, 6 + f * 6, 1.2, HOT, 1 - f / 4, add=True)
        s.sprite(kouji("front"), (kp[0], kp[1] + 22), 44 * (.6 + .4 * ease_out(ramp(f, 0, 3))), anchor=(.5, 1), a=pop, rim=(255, 220, 170), shadow=False)
        tap = math.sin(f * .9) * 3 if f < 14 else 0
        tip = (kp[0] + 40, kp[1] - 18 + tap)
        s.line([(kp[0] + 8, kp[1] + 2), tip], 1, (120, 80, 40), pop)
        s.flame(tip, 8, 2.4, -60, f / 6, 3, a=pop)
    text_slam(s, "LESSON 1: KEEP IT", (HERO[0] + 10, HERO[1] - 118), 9, f, 4, 24, col=(235, 240, 230), stroke=(20, 40, 30))
    k = ramp(f, 8, 16)   # the hand, locked in
    c = (HERO[0] + 10, HERO[1] + 40)
    for i in range(5):
        t = ramp(f, 6 + i, 12 + i)
        if t > 0:
            A.card_rect(s, (c[0] + (i - 2) * 16, c[1] - abs(i - 2) * 3), 12, 17, (i - 2) * 8, a=min(1, t * 2) * (1 - ramp(f, 22, T)), ow=.6)
    if k > 0:
        s.ring(c, 46, 1.6, ORANGE, (1 - ramp(f, 22, T)) * min(1, k * 2), add=True, a0=0, a1=360 * ease_out(k), squash=.4, blur=.4)


def masters_eye_fx(s, f, L):
    """Master's Eye: ash and coals at his feet; an eye of fire opens over him and reads the field, tier by tier."""
    T = 30
    a = env(f, 0, 4, 22, T)
    s.ellipse((HERO[0], GROUND + 2), 30, 5, (60, 54, 56), a)
    for i in range(10):
        r = random.Random(460 + i)
        s.circle((HERO[0] + r.uniform(-24, 24), GROUND + r.uniform(0, 4)), 1.2, (255, 140, 40), a * (.6 + .4 * math.sin(f * .6 + i)), add=True)
    e = (HERO[0], HERO[1] - 112)
    op = ease_out(ramp(f, 3, 10)) * (1 - ramp(f, 22, T))
    if op > 0:
        s.glow(e, 34, ORANGE, op)
        lid = [(e[0] + 26 * math.cos(t), e[1] + 10 * op * math.sin(t)) for t in np.linspace(0, TAU, 40)]
        s.poly(lid, (255, 140, 50), .6 * op, add=True, blur=.5)
        s.circle(e, 7 * op, GOLD, op, add=True); s.circle(e, 3 * op, (40, 10, 4), op)
        for i in range(10):
            an = math.pi + math.pi * (i + .5) / 10
            s.flame((e[0] + 26 * math.cos(an), e[1] + 10 * op * math.sin(an)), 6 * op, 2, math.degrees(an), f / 6, i, a=op, glow=False)
    for i, l in enumerate("FEDCBA"):   # tiers read off in turn, sent out to the right
        t = ramp(f, 8 + i * 1.5, 16 + i * 1.5)
        if 0 < t < 1:
            p = (e[0] + 30 + 150 * ease_out(t), e[1] + 10 + i * 8 * t)
            A.badge(s, p, l, 6, a=math.sin(math.pi * t))


def meditation_fx(s, f, L):
    """Meditation: everything goes quiet; the hand settles into a still ring of light round him and stays."""
    T = 28
    a = env(f, 0, 4, 20, T)
    d = np.sqrt((s.xx - HERO[0]) ** 2 + ((s.yy - HERO[1]) * 1.2) ** 2)
    s._apply(np.clip((d - 50) / 40, 0, 1) * np.clip((130 - d) / 30, 0, 1) * .5 * a, (6, 6, 16), False)
    for i in range(3):
        t = ramp(f, 2 + i * 5, 2 + i * 5 + 14)
        if 0 < t < 1:
            s.ring((HERO[0], GROUND), 10 + 70 * ease_out(t), 1.2 * (1 - t) + .3, (220, 230, 255), .7 * (1 - t), add=True, squash=.22)
    settle = ease_out(ramp(f, 2, 12))
    for i in range(5):   # five cards drift in and stop, held
        an = TAU * i / 5 + 1.2 * (1 - settle)
        p = (HERO[0] + math.cos(an) * 58, HERO[1] - 10 + math.sin(an) * 18)
        A.card_rect(s, p, 12, 17, 0, edge=(200, 210, 255), a=a * (.6 if math.sin(an) < 0 else 1), ow=.6)
    s.ring((HERO[0], HERO[1] - 10), 58, .8, (200, 210, 255), .5 * a * settle, add=True, squash=.31)


def order_of_the_aviators_fx(s, f, L):
    """Order of the Aviators: the Order's crest (a winged flame) burns into the air over him, Kouji at its heart; the next Skill's cost burns off."""
    T = 28
    a = env(f, 0, 4, 20, T)
    c = (HERO[0], HERO[1] - 110)
    s.glow(c, 50, (255, 200, 120), .7 * a)
    sp = ease_out(ramp(f, 0, 8))
    for side in (-1, 1):
        for j in range(6):
            A.feather(s, (c[0] + side * (12 + j * 7) * sp, c[1] - 2 - j * 3 * sp + j * j * .5), 14 - j, -90 + side * (30 + j * 12), a=a)
    s.flame((c[0], c[1] + 10), 26 * a + 1, 7, -90, f / 6, 2, a=a)
    s.sprite(kouji("front"), (c[0], c[1] + 6), 26 * sp + 1, anchor=(.5, 1), a=a, rim=(255, 220, 170), shadow=False)
    t = ramp(f, 10, 22)   # a skill card with its cost burning off to 0
    if 0 < t:
        cc = (HERO[0] + 50, HERO[1] - 20)
        al = min(1, t * 3) * (1 - ramp(f, 22, T))
        A.card_rect(s, cc, 22, 30, 6, edge=GOLD, a=al, ow=.8)
        s.circle((cc[0] - 8, cc[1] - 12), 5, (40, 20, 10), al, outline=GOLD, ow=.5)
        s.text("0" if t > .5 else "1", (cc[0] - 8, cc[1] - 12), 7, HOT, al, font="impact.ttf")
        if t < .6:
            s.flame((cc[0] - 8, cc[1] - 10), 10, 3, -90, f / 6, 9, a=al)


def phoenix_embers_fx(s, f, L):
    """Phoenix Embers: Kouji sweeps over the one being healed; his embers rain down on them and they glow green-gold."""
    T = 30
    k = ramp(f, 0, 14)
    kp = (PC[0] - 70 + 140 * ease_out(k), PC[1] - 110 - 14 * math.sin(math.pi * k))
    if k < 1:
        for j in range(10):
            kj = max(0, k - j * .03)
            s.circle((PC[0] - 70 + 140 * ease_out(kj), PC[1] - 110 - 14 * math.sin(math.pi * kj)), 3 - j * .25, (255, 210, 120), .5 * (1 - j / 10), add=True, blur=.6)
        s.glow(kp, 20, (255, 210, 140), 1 - ramp(f, 11, 14))
        s.sprite(kouji("side", flip=True), kp, 30, a=1 - ramp(f, 11, 14), rim=(255, 220, 150), shadow=False)
    for i in range(36):
        r = random.Random(470 + i); t0 = 2 + r.uniform(0, 14); t = ramp(f, t0, t0 + 12)
        if 0 < t < 1:
            x = PC[0] - 50 + 100 * ((t0 - 2) / 14) + r.uniform(-8, 8) + 3 * math.sin(f * .4 + i)
            y = PC[1] - 106 + 120 * t
            s.circle((x, y), 1.2, (255, 220, 120), math.sin(math.pi * t), add=True, blur=.2)
    h = env(f, 10, 16, 22, T)
    if h > 0:
        s.radial((PC[0], PC[1] - 10), 50, (180, 255, 150), .5 * h)
        for j in range(5):
            r = random.Random(480 + j); t = ramp(f, 12 + j * 1.5, 22 + j * 1.5)
            if 0 < t < 1:
                s.text("+", (PC[0] + r.uniform(-26, 26), PC[1] - 20 - 50 * t), 10, (180, 255, 150), math.sin(math.pi * t), font="impact.ttf")


def shared_skies_fx(s, f, L):
    """Shared Skies: a ribbon of his fire reaches them and opens into a pair of fire-feather wings on their back."""
    T = 30
    a = env(f, 4, 8, 22, T)
    k = ramp(f, 0, 8)
    if 0 < k < 1:   # the ribbon coming in from the left
        for q in range(12):
            kq = max(0, k - q * .03)
            p = (PC[0] - 120 + 120 * kq, PC[1] - 30 - 40 * math.sin(math.pi * kq))
            s.circle(p, 3 - q * .2, GOLD if q else HOT, 1 - q / 12, add=True, blur=.3)
    if a > 0:
        sp = ease_out(ramp(f, 6, 14))
        bk = (PC[0] - 6, PC[1] - 40)
        s.glow(bk, 40, ORANGE, .6 * a)
        for side in (-1, 1):
            for j in range(7):
                an = -90 + side * (25 + j * 13) * sp
                L_ = 22 - j * 1.6
                ar = math.radians(an)
                p = (bk[0] + math.cos(ar) * (8 + j * 2) * sp + side * j * 3 * sp, bk[1] + math.sin(ar) * L_ * .5)
                A.feather(s, p, L_, an, a=a, glow=j == 0)
        for i in range(10):
            r = random.Random(490 + i); t = ramp(f, 10 + r.uniform(0, 8), 18 + r.uniform(0, 8))
            if 0 < t < 1:
                s.circle((bk[0] + r.uniform(-40, 40), bk[1] + 20 - 50 * t), .9, GOLD, math.sin(math.pi * t) * a, add=True)
    for i in range(14):   # lift: streaks streaming down past them
        r = random.Random(500 + i); t = ramp(f, 6 + r.uniform(0, 12), 12 + r.uniform(0, 12))
        if 0 < t < 1:
            x = PC[0] + r.uniform(-40, 40); y = PC[1] - 80 + 120 * t
            s.line([(x, y), (x, y - 14)], .6, (255, 245, 230), .5 * math.sin(math.pi * t), add=True)


def stormfront_fx(s, f, L):
    """Stormfront: a dark storm front of fire rolls out over the field from him; burning rain falls on every enemy."""
    T = 28
    a = env(f, 0, 4, 20, T)
    k = ease_out(ramp(f, 0, 10))
    front = HERO[0] + 320 * k
    for i in range(22):
        r = random.Random(510 + i)
        x = HERO[0] - 30 + r.uniform(0, 300)
        if x > front:
            continue
        y = 50 + r.uniform(-14, 14)
        s.ellipse((x, y), r.uniform(20, 34), r.uniform(10, 16), (34, 20, 24), .9 * a, blur=2)
        s.radial((x, y + 6), 22, (255, 90, 40), (.15 + .1 * math.sin(f * .7 + i)) * a)
    fl = 1 if f in (9, 10, 15) else 0
    if fl:
        rnd = random.Random(f); pts = [(250 + rnd.uniform(-30, 60), 56)]
        for j in range(7):
            pts.append((pts[-1][0] + rnd.uniform(-10, 10), pts[-1][1] + 22))
        s.line(pts, 2, HOT, .9 * a, add=True, blur=.4); s.line(pts, 6, ORANGE, .4 * a, add=True, blur=2)
    for i in range(70):
        r = random.Random(530 + i); t0 = 6 + r.uniform(0, 12); t = ramp(f, t0, t0 + 6)
        if 0 < t < 1:
            x = HERO[0] + 60 + r.uniform(0, 240) - 10 * t; y = 60 + (GROUND - 60) * t
            if x < front:
                s.line([(x, y), (x + 3, y - 12)], .7, (255, 170, 80), .8 * a, add=True)
                if t > .9:
                    s.circle((x, GROUND), 2, ORANGE, .8 * a, add=True, blur=.5)
    for i in range(14):   # gusts off his wings: Flight
        r = random.Random(550 + i); t = ramp(f, r.uniform(0, 10), r.uniform(8, 18))
        if 0 < t < 1:
            y = HERO[1] - 60 + r.uniform(-20, 40)
            x = HERO[0] - 30 + 120 * t
            s.line([(x, y), (x - 20, y)], .6, (255, 240, 220), .5 * math.sin(math.pi * t), add=True)


def sunpo_gem_fx(s, f, L):
    """Sunpo Gem: the gem flares over his hand like a small sun; energy floods into him and two cards come out of the light."""
    T = 26
    a = env(f, 0, 3, 16, T)
    c = (HERO[0] + 10, HERO[1] - 80)
    s.glow(c, 70 * a, (255, 180, 80), a)
    s.rays(c, 20, 8, 80 * a + 1, (255, 220, 140), .45 * a, rot=f * 3, seed=540, width=3)
    r = 9 * a + .5
    pts = [(c[0], c[1] - r * 1.3), (c[0] + r, c[1] - r * .3), (c[0] + r * .7, c[1] + r), (c[0] - r * .7, c[1] + r), (c[0] - r, c[1] - r * .3)]
    s.poly(pts, (255, 190, 70), a, outline=(90, 40, 10), ow=.5)
    s.radial(c, 8 * a + .5, HOT, a, power=1.5)
    for i in range(14):   # energy pouring down into him
        rr = random.Random(560 + i); t = ramp(f, 3 + rr.uniform(0, 8), 9 + rr.uniform(0, 8))
        if 0 < t < 1:
            p = (c[0] + rr.uniform(-10, 10) * (1 - t), c[1] + (HERO[1] - c[1]) * t)
            s.circle(p, 1.5, GOLD, math.sin(math.pi * t), add=True, blur=.3)
    if 4 <= f <= 12:
        t = ramp(f, 4, 12); s.ring(HERO, 20 + 40 * t, 1.4 * (1 - t) + .3, GOLD, 1 - t, add=True, squash=.8)
    rising_cards(s, f, 8, 2, (c[0], c[1] + 10), spread=50, rise=40)


def tailwind_fx(s, f, L):
    """Tailwind: a wind comes up behind him; streams of air curl round his back and fire feathers blow past."""
    T = 28
    a = env(f, 0, 4, 20, T)
    for i in range(7):
        y0 = HERO[1] - 70 + i * 16
        k = ramp(f, i * .8, i * .8 + 12)
        if k <= 0:
            continue
        x1 = HERO[0] - 80 + 180 * ease_out(k)
        pts = [(x, y0 + 5 * math.sin(x * .05 + f * .5 + i)) for x in np.linspace(HERO[0] - 90, x1, 20)]
        s.line(pts, 1, (255, 255, 255), .45 * a, add=True, blur=.4)
        s.circle(pts[-1], 1.6, (255, 255, 255), .8 * a * (1 - k), add=True, blur=.4)
    for i in range(6):
        r = random.Random(570 + i); t = ramp(f, 4 + r.uniform(0, 10), 12 + r.uniform(0, 10))
        if 0 < t < 1:
            A.feather(s, (HERO[0] - 60 + 200 * t, HERO[1] - 60 + r.uniform(-20, 50)), 12, 10 + 40 * math.sin(f * .4 + i), a=math.sin(math.pi * t), glow=False)


def thermal_fx(s, f, L):
    """Thermal: heat rises off the burning field in a column under him and lifts him: rising rings and gold swirls."""
    T = 28
    a = env(f, 0, 4, 20, T)
    s.poly([(HERO[0] - 40, GROUND), (HERO[0] + 40, GROUND), (HERO[0] + 26, HERO[1] - 120), (HERO[0] - 26, HERO[1] - 120)], (255, 140, 60), .18 * a, add=True, blur=6)
    for i in range(4):
        t = ramp(f, i * 4, i * 4 + 14)
        if 0 < t < 1:
            s.ring((HERO[0], GROUND - 200 * t), 36 - 14 * t, 1.2, (255, 200, 140), .6 * math.sin(math.pi * t), add=True, squash=.3)
    for i in range(30):
        r = random.Random(580 + i); t = ramp(f, r.uniform(0, 14), r.uniform(10, 26))
        if 0 < t < 1:
            y = GROUND - 220 * t; x = HERO[0] + (30 - 14 * t) * math.sin(TAU * (t * 1.5 + r.random()))
            s.circle((x, y), 1.1, GOLD, math.sin(math.pi * t) * a, add=True, blur=.3)
    A.haze(s, 60, GROUND, 1.2, f / T)


def threat_tiers(s, f, f0, letters, y=-112, step=2.5):
    for i, l in enumerate(letters):
        t = ramp(f, f0 + i * step, f0 + i * step + 4)
        if t > 0:
            A.badge(s, (HERO[0] - (len(letters) - 1) * 9 + i * 18, HERO[1] + y), l, 6 * (1.3 - .3 * ease_out(t)), a=min(1, t * 2))


def threat_assessment_fx(s, f, L):
    """Threat Assessment: the watch projects every enemy's tier over his head, adds them up, and the total becomes a guard of fire."""
    T = 30
    a = env(f, 0, 3, 22, T)
    wc = (PALM[0] - 4, PALM[1] - 6)
    s.glow(wc, 10, HUD, a)
    s.poly([wc, (HERO[0] - 40, HERO[1] - 100), (HERO[0] + 40, HERO[1] - 100)], HUD, .1 * a, add=True, blur=2)
    s.ring((HERO[0], HERO[1] - 112), 34, 1, HUD, .5 * a, add=True, squash=.4)
    threat_tiers(s, f, 2, "CBD")
    if f >= 11:
        text_slam(s, "= 8", (HERO[0] + 44, HERO[1] - 112), 10, f, 11, 20, col=HUD, stroke=(60, 30, 0))
    k = ramp(f, 14, 20)   # the total folds down into Block
    if k > 0:
        g = env(f, 14, 20, 24, T)
        s.ring(HERO, 46, 2.2, (255, 150, 60), .7 * g, add=True, a0=-90, a1=-90 + 360 * ease_out(k), squash=1.15, blur=.6)
        for i in range(18):
            an = TAU * i / 18
            if an <= TAU * ease_out(k):
                s.flame((HERO[0] + math.sin(an) * 46, HERO[1] - math.cos(an) * 53), 8, 2.4, math.degrees(an) - 90, f / 6, i, a=.8 * g, glow=False)


def threat_check_fx(s, f, L):
    """Threat Check: a quick flick of the watch; the tier needle snaps to the biggest threat's letter; two cards come up."""
    T = 30
    a = env(f, 0, 2, 20, T)
    c = (HERO[0] + 4, HERO[1] - 112)
    s.circle(c, 16, (6, 10, 14), .85 * a)
    s.ring(c, 16, 1.2, GOLD, a, add=True)
    for i, l in enumerate(A.TIERS):
        an = math.radians(200 + i * 28)
        s.text(l, (c[0] + math.cos(an) * 11, c[1] + math.sin(an) * 11), 4.4, A.TIER_COL[l], a, font="impact.ttf")
    k = ease_out(ramp(f, 2, 9))
    nd = math.radians(200 + 3 * 28 * k + 6 * math.sin(f * 1.3) * (1 - k))
    s.line([c, (c[0] + math.cos(nd) * 8, c[1] + math.sin(nd) * 8)], .8, HUD, a, add=True)
    if f >= 9:
        A.badge(s, (c[0] + 30, c[1]), "C", 7 * (1.4 - .4 * ease_out(ramp(f, 9, 12))), a=a)
        if f < 16:
            t = ramp(f, 9, 16); s.ring(c, 16 + 20 * t, 1 - t + .2, HUD, 1 - t, add=True)
    rising_cards(s, f, 10, 2, (HERO[0] + 20, HERO[1] - 30), spread=30, rise=40)
    if f >= 14:
        g = env(f, 14, 18, 22, T)
        s.ring(HERO, 44, 1.6, (255, 160, 70), .6 * g, add=True, squash=1.15, blur=.6)


def threat_scanner_fx(s, f, L):
    """Threat Scanner: a radar ring flips open round him and sweeps once across the field; it sets the rule: C and up will burn."""
    T = 30
    a = env(f, 0, 3, 22, T)
    c = (HERO[0], HERO[1] - 10)
    R = 60 * ease_out(ramp(f, 0, 5))
    s.ring(c, R, 1.4, GOLD, .8 * a, add=True, squash=.45)
    s.ring(c, R * .6, .5, (60, 200, 150), .5 * a, add=True, squash=.45)
    sw = TAU * ramp(f, 4, 20) - math.pi / 2
    if 4 <= f <= 22:
        for q in range(10):
            an = sw - q * .08
            s.line([c, (c[0] + math.cos(an) * R, c[1] + math.sin(an) * R * .45)], 1.6, (90, 255, 180), .4 * (1 - q / 10) * a, add=True, blur=.5)
    t = ramp(f, 6, 18)   # a pulse rolling out over the field
    if 0 < t < 1:
        s.ring((c[0], HERO[1] + 34), 60 + 200 * t, 1.4, (90, 255, 180), .6 * (1 - t), add=True, squash=.12, a0=-60, a1=60)
    if f >= 12:
        text_slam(s, "C+ BURNS", (HERO[0], HERO[1] - 116), 9, f, 12, T - 2, col=(255, 170, 90), stroke=(80, 20, 10))


def wingspan_fx(s, f, L):
    """Wingspan: a second, bigger pair of fire wings unfolds behind his own, doubling his span; feathers fall off the tips."""
    T = 28
    a = env(f, 0, 4, 20, T)
    sp = ease_out(ramp(f, 0, 10))
    c = (HERO[0] - 4, HERO[1] - 40)
    s.glow(c, 80 * sp + 1, (255, 120, 50), .5 * a)
    for side in (-1, 1):
        for j in range(10):
            an = -90 + side * (20 + j * 10) * sp
            L_ = 34 - j * 1.6
            ar = math.radians(an)
            d = (20 + j * 7) * sp
            p = (c[0] + side * d, c[1] + math.sin(ar) * 10 + j * j * .25 * sp)
            A.feather(s, p, L_, an, a=a * .9, glow=j % 3 == 0)
    for side in (-1, 1):
        x = c[0] + side * 100 * sp
        s.line([(c[0] + side * 20, GROUND + 4), (x, GROUND + 4)], 1, GOLD, .7 * a, add=True)
    text_slam(s, "x2", (HERO[0], HERO[1] - 96), 14, f, 6, T - 2)
    for i in range(10):
        r = random.Random(590 + i); t = ramp(f, 8 + r.uniform(0, 8), 16 + r.uniform(0, 8))
        if 0 < t < 1:
            side = 1 if i % 2 else -1
            A.feather(s, (c[0] + side * (90 + 10 * t), c[1] + 60 * t), 9, 90 + 50 * t * side, a=math.sin(math.pi * t), glow=False)


EFFECTS4 = {
    "ankokus_shadow": ("AnkokusShadow", 31, ankokus_shadow_fx, [("hero", "Hero", (80, 160, 60, 60), 1.6), ("span", "Span", (90, 110, 260, 110), 1.0),
                                                                 ("foe", "Foe", (240, 30, 180, 220), 1.2)]),
    "crack_the_gem": ("CrackTheGem", 30, crack_the_gem_fx, [("hero", "Hero", (90, 160, 60, 50), 1.6), ("foe", "Foe", (240, 40, 180, 200), 1.2)]),
    "gem_smash": ("GemSmash", 28, gem_smash_fx, [("hero", "Hero", (85, 165, 50, 50), 1.6), ("span", "Span", (40, 100, 330, 120), 1.0),
                                                 ("foe", "Foe", (220, 20, 230, 240), 1.1)]),
    "scan_strike": ("ScanStrike", 26, scan_strike_fx, [("hero", "Hero", (90, 150, 100, 60), 1.4), ("foe", "Foe", (270, 60, 120, 180), 1.3)]),
    "mark_the_weak_spot": ("MarkTheWeakSpot", 30, mark_the_weak_spot_fx, [("foe", "Foe", (260, 50, 140, 150), 1.3)]),
    "hawks_eye": ("HawksEye", 28, hawks_eye_fx, [("hero", "Hero", (90, 20, 330, 200), 1.0)]),
    "hold_the_flame": ("HoldTheFlame", 28, hold_the_flame_fx, [("hero", "Hero", (50, 130, 130, 120), 1.3)]),
    "koujis_lesson": ("KoujisLesson", 28, koujis_lesson_fx, [("hero", "Hero", (20, 40, 200, 200), 1.1)]),
    "masters_eye": ("MastersEye", 30, masters_eye_fx, [("hero", "Hero", (60, 30, 250, 220), 1.0)]),
    "meditation": ("Meditation", 28, meditation_fx, [("hero", "Hero", (-60, 20, 340, 280), 1.0)]),
    "order_of_the_aviators": ("OrderOfTheAviators", 28, order_of_the_aviators_fx, [("hero", "Hero", (30, 20, 170, 180), 1.2)]),
    "phoenix_embers": ("PhoenixEmbers", 30, phoenix_embers_fx, [(PL, PL.capitalize(), (PC[0] - 120, 20, 240, 220), 1.0)]),
    "shared_skies": ("SharedSkies", 30, shared_skies_fx, [(PL, PL.capitalize(), (PC[0] - 130, 60, 220, 180), 1.1)]),
    "stormfront": ("Stormfront", 28, stormfront_fx, [("hero", "Hero", (20, 0, 410, 250), .8)]),
    "sunpo_gem": ("SunpoGem", 26, sunpo_gem_fx, [("hero", "Hero", (40, 20, 150, 200), 1.1)]),
    "tailwind": ("Tailwind", 28, tailwind_fx, [("hero", "Hero", (0, 60, 300, 190), 1.0)]),
    "thermal": ("Thermal", 28, thermal_fx, [("hero", "Hero", (50, 0, 120, 240), 1.1)]),
    "threat_assessment": ("ThreatAssessment", 30, threat_assessment_fx, [("hero", "Hero", (40, 40, 160, 200), 1.1)]),
    "threat_check": ("ThreatCheck", 30, threat_check_fx, [("hero", "Hero", (30, 20, 180, 230), 1.1)]),
    "threat_scanner": ("ThreatScanner", 30, threat_scanner_fx, [("hero", "Hero", (20, 30, 380, 230), .9)]),
    "wingspan": ("Wingspan", 28, wingspan_fx, [("hero", "Hero", (-20, 60, 260, 190), 1.0)]),
}
EFFECTS.update(EFFECTS4)
PREVIEW_FPS.update({k: 20 for k in ("AnkokusShadow", "GemSmash")})
SELF_PREVIEW |= {"phoenix_embers", "shared_skies"}


def render_layer(name, layer, box, ppu, total, fn):
    ox, oy, wu, hu = box
    w, h = max(1, int(round(wu * ppu))), max(1, int(round(hu * ppu)))
    frames = []
    for f in range(total):
        s = Sc(w, h, ss=2 if ppu >= .5 else 1, seed=f, units_h=hu, origin=(ox, oy), transparent=True)
        fn(s, f, layer)
        frames.append(s.finish_rgba(bloom=.5 if layer != "dark" else 0))
    return frames


def pack(frames):
    rows = (len(frames) + COLS - 1) // COLS
    w, h = frames[0].size
    sh = Image.new("RGBA", (w * COLS, h * rows), (0, 0, 0, 0))
    for i, fr in enumerate(frames):
        sh.paste(fr, ((i % COLS) * w, (i // COLS) * h))
    return sh


# ---------------------------------------------------------------- battle preview (what it looks like in game)
def battle_bg():
    s = Sc(420, 300, ss=1, units_h=300)
    s.vgrad([(0, (40, 34, 48)), (.75, (60, 48, 52)), (.76, (34, 28, 30)), (1, (20, 16, 18))])
    hero = A.rh("idle")
    s.sprite(hero, (HERO[0], 233), 117, anchor=(.5, 1), shadow=False)
    im, d = s.mask(); P = s.P   # stand-in enemy
    d.polygon([P(q) for q in ((FOE[0] - 34, 233), (FOE[0] - 30, FOE[1] - 30), (FOE[0] - 16, FOE[1] - 60), (FOE[0] + 16, FOE[1] - 60), (FOE[0] + 30, FOE[1] - 30), (FOE[0] + 34, 233))], fill=255)
    d.ellipse([P((FOE[0] - 16, FOE[1] - 78))[0], P((FOE[0] - 16, FOE[1] - 78))[1], P((FOE[0] + 16, FOE[1] - 48))[0], P((FOE[0] + 16, FOE[1] - 48))[1]], fill=255)
    s.fill(im, (70, 64, 80), 1.0)
    return s.finish(vignette=0, bloom=0, grain=0)


def preview(name, layers, total):
    bg = battle_bg()
    out = []
    for f in range(total):
        fr = bg.copy()
        for (lname, anchor, box, ppu), frames in layers:
            ox, oy, wu, hu = box
            if name in SELF_PREVIEW and anchor == "Foe":
                ox += HERO[0] - FOE[0]
            t = frames[f].resize((max(1, int(wu)), max(1, int(hu))), Image.LANCZOS)
            fr.alpha_composite(t, (int(ox), int(oy))) if ox >= 0 and oy >= 0 else _paste(fr, t, int(ox), int(oy))
        out.append(fr.convert("RGB").resize((630, 450), Image.LANCZOS))
    return out


def _paste(dst, src, x, y):
    x0, y0 = max(0, -x), max(0, -y)
    src = src.crop((x0, y0, min(src.width, dst.width - x), min(src.height, dst.height - y)))
    dst.alpha_composite(src, (max(0, x), max(0, y)))


def main():
    names = [a for a in sys.argv[1:] if a in EFFECTS] or list(EFFECTS)
    os.makedirs(OUT, exist_ok=True)
    pv = os.path.join(HERE, "out", "vfx"); os.makedirs(pv, exist_ok=True)
    mpath = os.path.join(OUT, "manifest.json")
    results = {}
    for n in names:
        kind, total, fn, layers = EFFECTS[n]
        done, entries = [], []
        for lname, anchor, box, ppu in layers:
            frames = render_layer(n, lname, box, ppu, total, fn)
            fname = f"{n}_{lname}.png"
            pack(frames).save(os.path.join(OUT, fname), optimize=True)
            w, h = frames[0].size
            entries.append(dict(file=fname, anchor=anchor, frames=total, cols=COLS, w=w, h=h, ox=box[0], oy=box[1], ppu=ppu))
            done.append(((lname, anchor, box, ppu), frames))
        results[n] = dict(kind=kind, layers=entries)
        fr = preview(n, done, total)
        fps = PREVIEW_FPS.get(kind, 24)
        fr[0].save(os.path.join(pv, n + ".gif"), save_all=True, append_images=fr[1:] + [fr[-1]] * 6, duration=int(1000 / fps), loop=0)
        print("done", n, flush=True)
    manifest = json.load(open(mpath)) if os.path.exists(mpath) else {}   # re-read at the end: parallel runs merge
    manifest.update(results)
    json.dump(dict(sorted(manifest.items())), open(mpath, "w"), indent=1)


if __name__ == "__main__":
    main()
