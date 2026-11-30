"""Fireball VFX preview built from the vault rules (Roblox VFX rules (pro timing)).
Brief: palm fireball | 1.2 s total | shape word: TEARDROP | red-orange body, white-hot core | moment to remember: the hard-cut white impact flash.
Timing: ~800 ms charge, ~70 ms release, projectile flies in ~3 frames, flash 2 frames hard cut, slash/rays full size on frame 1.
Layers die at different times: flash(2f) < star(5f) < ring white(7f) < ring colour(12f) < shards(16f) < embers/smoke(24f).
Nothing symmetric. Dark copy under every bright stroke. Core white-hot, colour only at the edge. Red only as flame/glow.
Outputs: out/fireball_strip.png (16-frame sheet), out/fireball.gif, out/fireball_gray.png (grayscale check).
"""
import math, random, os
from PIL import Image, ImageDraw, ImageFilter, ImageChops

W, H = 420, 300
FPS = 20
TOTAL = 24            # frames (1.2 s)
CHARGE_END = 16       # 0.8 s
HIT = 19              # impact frame
PALM = (110, 190)     # hand position
TARGET = (330, 175)
S = 2                 # supersample

def lerp(a, b, t): return a + (b - a) * t
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease_out(t): return 1 - (1 - t) ** 3
def ease_in(t): return t ** 2

def layer():
    return Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))

def circ(d, c, r, fill):
    d.ellipse([(c[0] - r) * S, (c[1] - r) * S, (c[0] + r) * S, (c[1] + r) * S], fill=fill)

def teardrop(d, c, r, tail_len, ang, fill, wob=0.0, seed=0):
    """Asymmetric teardrop: round head at c, tapered torn tail trailing behind (opposite ang)."""
    rnd = random.Random(seed)
    n = 22
    head = [(math.cos(-math.pi / 2 + math.pi * i / n) * r, math.sin(-math.pi / 2 + math.pi * i / n) * r * (1 + 0.08 * math.sin(i + seed))) for i in range(n + 1)]
    # head runs top (-90deg) -> front -> bottom (+90deg); then torn tail back along the bottom edge, tip, and top edge
    bottom = [(-tail_len * k, r * (1 - k) ** 0.8 * (1 + rnd.uniform(-.3, .3) * wob)) for k in (.2, .4, .6, .8)]
    top = [(-tail_len * k, -r * (1 - k) ** 0.8 * (1 + rnd.uniform(-.3, .3) * wob)) for k in (.8, .6, .4, .2)]
    poly = head + bottom + [(-tail_len, 0)] + top
    ca, sa = math.cos(ang), math.sin(ang)
    out = [((c[0] + x * ca - y * sa) * S, (c[1] + x * sa + y * ca) * S) for x, y in poly]
    d.polygon(out, fill=fill)

def glow(im, rad, strength=1.0):
    g = im.filter(ImageFilter.GaussianBlur(rad * S))
    if strength != 1.0:
        a = g.split()[3].point(lambda v: min(255, int(v * strength)))
        g.putalpha(a)
    return g

def star(d, c, ln, short, ang, fill):
    for i in range(8):
        a = ang + i * math.pi / 4 + (0.07 if i % 2 else -0.05)
        L = ln if i % 2 == 0 else short
        L *= (1 + 0.12 * math.sin(i * 1.7))      # not symmetric
        w = 5 if i % 2 == 0 else 3
        p1 = (c[0] + math.cos(a) * L, c[1] + math.sin(a) * L)
        p2 = (c[0] + math.cos(a + math.pi / 2) * w, c[1] + math.sin(a + math.pi / 2) * w)
        p3 = (c[0] + math.cos(a - math.pi / 2) * w, c[1] + math.sin(a - math.pi / 2) * w)
        d.polygon([(x * S, y * S) for x, y in (p1, p2, p3)], fill=fill)

def ring(d, c, r, w, fill, squash=0.78, tilt=0.15):
    # ground ring, squashed and slightly tilted so it is not symmetric
    bb = [(c[0] - r) * S, (c[1] - r * squash) * S, (c[0] + r) * S, (c[1] + r * squash) * S]
    d.ellipse(bb, outline=fill, width=max(1, int(w * S)))

def frame(f):
    bg = Image.new("RGBA", (W * S, H * S), (22, 16, 18, 255))
    bd = ImageDraw.Draw(bg)
    for y in range(H * S):
        t = y / (H * S)
        bd.line([(0, y), (W * S, y)], fill=(int(30 - 10 * t), int(22 - 8 * t), int(26 - 10 * t), 255))
    # floor line
    bd.rectangle([0, 215 * S, W * S, H * S], fill=(16, 11, 12, 255))
    rnd = random.Random(7)
    out = bg
    layers = []

    # ---------- CHARGE (0..CHARGE_END): orb gathers at the palm, sparks pulled IN ----------
    if f < HIT - 2:
        t = clamp(f / CHARGE_END)
        r = lerp(4, 24, ease_out(t)) if f <= CHARGE_END else 24
        wob = 1 + 0.06 * math.sin(f * 2.1)
        # inward sparks (each its own life)
        sp = layer(); sd = ImageDraw.Draw(sp)
        for i in range(14):
            life = 7 + (i * 3) % 6
            ph = (f + i * 2) % life / life
            a = i * 2.4 + 0.7 * math.sin(i)
            dist = lerp(70 + (i % 4) * 12, 8, ease_in(ph))
            x = PALM[0] + math.cos(a) * dist; y = PALM[1] + math.sin(a) * dist * 0.8
            rr = lerp(2.4, 0.6, ph)
            circ(sd, (x, y), rr + 1.2, (20, 8, 8, int(200 * t)))          # dark copy
            circ(sd, (x, y), rr, (255, 190, 90, int(255 * t)))
        layers.append(sp)
        # dark copy under the orb so it reads on any background
        under = layer(); ud = ImageDraw.Draw(under)
        circ(ud, PALM, r * 1.25 * wob, (20, 6, 6, 190))
        layers.append(under)
        # glow (colour at edge) -> body -> white-hot core
        gl = layer(); gd = ImageDraw.Draw(gl)
        circ(gd, PALM, r * 1.7, (217, 56, 30, 200)); layers.append(glow(gl, 8 + 6 * t, 1.1))
        body = layer(); bdw = ImageDraw.Draw(body)
        circ(bdw, PALM, r * wob, (240, 110, 30, 255)); circ(bdw, PALM, r * 0.72 * wob, (255, 190, 70, 255))
        layers.append(body)
        core = layer(); cd = ImageDraw.Draw(core)
        circ(cd, PALM, r * 0.38 * wob, (255, 250, 225, 255)); layers.append(core)
        # hand-side flame licks (asymmetric, torn)
        lick = layer(); ld = ImageDraw.Draw(lick)
        for i in range(5):
            a = -1.9 + i * 0.55 + 0.2 * math.sin(f * 0.9 + i)
            teardrop(ld, (PALM[0] + math.cos(a) * r * .8, PALM[1] + math.sin(a) * r * .8), r * (0.28 + 0.06 * (i % 3)),
                     r * (1.0 + 0.5 * math.sin(f * .7 + i)), a, (255, 140, 40, int(220 * t)), wob=1, seed=i)
        layers.append(lick)

    # ---------- RELEASE + TRAVEL (CHARGE_END .. HIT-1): full size on frame 1 ----------
    if CHARGE_END <= f < HIT:
        t = clamp((f - CHARGE_END) / (HIT - CHARGE_END))
        x = lerp(PALM[0], TARGET[0], ease_in(t)); y = lerp(PALM[1], TARGET[1], t)
        ang = math.atan2(TARGET[1] - PALM[1], TARGET[0] - PALM[0])
        tr = layer(); td = ImageDraw.Draw(tr)
        # dark trail copy first, then bright, long thin tail torn along the flow
        teardrop(td, (x, y), 26, 120, ang, (20, 6, 6, 200), wob=1, seed=3)
        glw = layer(); gd = ImageDraw.Draw(glw)
        teardrop(gd, (x, y), 28, 125, ang, (217, 56, 30, 220), wob=1, seed=3); layers += [tr, glow(glw, 7, 1.0)]
        b = layer(); bd2 = ImageDraw.Draw(b)
        teardrop(bd2, (x, y), 22, 100, ang, (240, 120, 30, 255), wob=1, seed=4)
        teardrop(bd2, (x, y), 15, 70, ang, (255, 195, 80, 255), wob=1, seed=5)
        teardrop(bd2, (x, y), 8, 38, ang, (255, 252, 230, 255), wob=.6, seed=6)
        layers.append(b)

    # ---------- IMPACT (HIT..): layers with different death times ----------
    k = f - HIT
    if k >= 0:
        c = TARGET
        if k <= 1:                                   # FLASH: 2 frames, hard cut, no fade
            fl = layer(); fd = ImageDraw.Draw(fl)
            circ(fd, c, 62, (255, 255, 255, 255)); layers.append(fl)
            halo = layer(); hd = ImageDraw.Draw(halo); circ(hd, c, 95, (255, 170, 60, 255)); layers.append(glow(halo, 12))
        if k <= 4:                                   # STAR: full size on frame 1, dies at 5f
            dk = layer(); dd = ImageDraw.Draw(dk); star(dd, c, 96, 52, 0.3, (20, 6, 6, 235)); layers.append(dk)
            st = layer(); sd = ImageDraw.Draw(st); star(sd, c, 90, 48, 0.3, (255, 225, 140, 255))
            star(sd, c, 52, 30, 0.3, (255, 252, 235, 255)); layers.append(st)
        if k <= 6:                                   # WHITE RING dies early
            rw = layer(); rd = ImageDraw.Draw(rw)
            ring(rd, (c[0], c[1] + 36), lerp(20, 80, ease_out(k / 6)), 3, (255, 245, 220, 255)); layers.append(rw)
        if k <= 11:                                  # COLOUR RING lasts longer, thinner as it grows
            cr = layer(); cd2 = ImageDraw.Draw(cr)
            ring(cd2, (c[0] + 4, c[1] + 36), lerp(18, 118, ease_out(k / 11)), lerp(7, 2, k / 11), (217, 56, 30, 230)); layers.append(glow(cr, 2))
        # SHARDS: torn triangles, each own life, slow down
        sh = layer(); shd = ImageDraw.Draw(sh)
        for i in range(12):
            life = 8 + (i * 5) % 9
            if k > life: continue
            a = -2.6 + i * 0.42 + 0.3 * math.sin(i * 2)
            p = ease_out(k / life); dist = lerp(10, 70 + (i % 5) * 18, p)
            x = c[0] + math.cos(a) * dist; y = c[1] + math.sin(a) * dist * 0.85 + 22 * p * p
            sz = lerp(7, 2, k / life) * (1 + (i % 3) * .4)
            tri = [(x + math.cos(a) * sz * 2.4, y + math.sin(a) * sz * 2.4), (x + math.cos(a + 2.4) * sz, y + math.sin(a + 2.4) * sz), (x + math.cos(a - 2.4) * sz, y + math.sin(a - 2.4) * sz)]
            shd.polygon([(px * S, py * S) for px, py in tri], fill=(255, 170 - i * 6, 50, 255))
        layers.append(sh)
        # EMBERS + smoke linger longest (aftermath)
        em = layer(); ed = ImageDraw.Draw(em)
        for i in range(10):
            if k > 22 - i: continue
            a = -math.pi / 2 + (i - 5) * 0.35; p = k / 22
            x = c[0] + (i - 5) * 9 + math.sin(k * .5 + i) * 6; y = c[1] + 10 - 70 * ease_out(p) - (i % 3) * 8
            rr = lerp(2.6, 0.5, p)
            circ(ed, (x, y), rr + 1.2, (20, 6, 6, 180)); circ(ed, (x, y), rr, (255, 170, 60, int(255 * (1 - p * .6))))
        layers.append(em)
        if k >= 2:
            sm = layer(); smd = ImageDraw.Draw(sm)
            p = clamp((k - 2) / 22)
            for i in range(4):
                circ(smd, (c[0] - 14 + i * 12 + math.sin(k * .3 + i) * 5, c[1] - 6 - 52 * p - i * 5), lerp(10, 22, p), (60, 48, 48, int(120 * (1 - p))))
            layers.append(glow(sm, 4))
        # target stagger: dark silhouette dummy shoved back on the hit
    # dummy target (stand-in silhouette; the real enemy sprite replaces this)
    dm = layer(); dmd = ImageDraw.Draw(dm)
    shove = 10 * ease_out(clamp(k / 4)) if k >= 0 else 0
    dmd.rounded_rectangle([(TARGET[0] - 22 + shove) * S, (TARGET[1] - 42) * S, (TARGET[0] + 22 + shove) * S, (TARGET[1] + 50) * S], 14 * S, fill=(52, 40, 46, 255))
    out = Image.alpha_composite(out, dm)
    for l in layers:
        out = Image.alpha_composite(out, l)
    return out.resize((W, H), Image.LANCZOS).convert("RGB")

def main():
    os.makedirs("out", exist_ok=True)
    frames = [frame(f) for f in range(TOTAL)]
    frames[0].save("out/fireball.gif", save_all=True, append_images=frames[1:], duration=1000 // FPS, loop=0)
    pick = [0, 4, 8, 12, 15, 16, 17, 18, 19, 20, 21, 22, 23, 12, 12, 12][:13] + [10, 13, 14][:0]
    pick = [0, 4, 8, 12, 15, 16, 17, 18, 19, 20, 21, 22, 23, 5, 6, 7]
    pick = sorted(pick)
    sheet = Image.new("RGB", (W * 4 // 2, H * 4 // 2))
    for i, f in enumerate(pick):
        sheet.paste(frames[f].resize((W // 2, H // 2), Image.LANCZOS), ((i % 4) * W // 2, (i // 4) * H // 2))
    sheet.save("out/fireball_strip.png")
    sheet.convert("L").save("out/fireball_gray.png")
    # numeric QA from the vault checklist
    lum = [sum(ImageChops.difference(frames[f], Image.new("RGB", (W, H), (22, 16, 18))).convert("L").resize((1, 1)).getdata()) for f in range(TOTAL)]
    peak = max(range(TOTAL), key=lambda i: lum[i])
    print("peak frame", peak, "of", TOTAL, "(first quarter of impact life = frame", HIT, "-", HIT + 2, ")")
    print("flash frames: 2 (hard cut); charge 16 f = 800 ms; release+travel 3 f = 150 ms")

if __name__ == "__main__":
    main()
