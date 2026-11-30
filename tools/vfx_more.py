"""More RedHawk VFX previews, same vault rules as vfx_fireball.py (hard-cut flash, full-size-on-frame-1 strokes,
white-hot core / colour at edge, dark copy under bright strokes, layers die at different times, nothing symmetric,
red only as flame/glow). Effects: flame_shield, burn_tick, flight_gain, flight_absorb, talon_dash, detonate, dive.
Outputs tools/out/<name>.gif and <name>_strip.png. The dummy enemy/hero silhouettes are stand-ins for real sprites."""
import math, random, os
from PIL import Image, ImageDraw, ImageFilter
from vfx_fireball import W, H, S, layer, circ, glow, star, ring, teardrop, lerp, clamp, ease_out, ease_in

HERO = (110, 175)
FOE = (330, 175)
FPS = 20

def base():
    bg = Image.new("RGBA", (W * S, H * S), (22, 16, 18, 255))
    bd = ImageDraw.Draw(bg)
    for y in range(H * S):
        t = y / (H * S)
        bd.line([(0, y), (W * S, y)], fill=(int(30 - 10 * t), int(22 - 8 * t), int(26 - 10 * t), 255))
    bd.rectangle([0, 215 * S, W * S, H * S], fill=(16, 11, 12, 255))
    return bg

def body(c, shove=0, alpha=255, col=(52, 40, 46)):
    l = layer(); d = ImageDraw.Draw(l)
    d.rounded_rectangle([(c[0] - 22 + shove) * S, (c[1] - 42) * S, (c[0] + 22 + shove) * S, (c[1] + 50) * S], 14 * S, fill=col + (alpha,))
    return l

def compose(f, build, n):
    res = build(f)
    if isinstance(res, Image.Image):
        return res.resize((W, H), Image.LANCZOS).convert("RGB")
    out = base()
    for l in res:
        out = Image.alpha_composite(out, l)
    return out.resize((W, H), Image.LANCZOS).convert("RGB")

def save(name, build, n, pick):
    os.makedirs("out", exist_ok=True)
    frames = [compose(f, build, n) for f in range(n)]
    frames[0].save(f"out/{name}.gif", save_all=True, append_images=frames[1:], duration=1000 // FPS, loop=0)
    sheet = Image.new("RGB", (W * 4 // 2, H * 4 // 2))
    for i, f in enumerate(pick[:16]):
        sheet.paste(frames[f].resize((W // 2, H // 2), Image.LANCZOS), ((i % 4) * W // 2, (i // 4) * H // 2))
    sheet.save(f"out/{name}_strip.png")

def impact_frame(c, foe_shove=0, seed=1):
    """Black-and-white manga impact frame (vault: ultimates only): white page, black jagged speed wedges
    pointing at the hit, black silhouettes, hard white burst at the centre. Held for 2 frames, then hard cut."""
    im = Image.new("RGBA", (W * S, H * S), (255, 255, 255, 255)); d = ImageDraw.Draw(im)
    rnd = random.Random(seed)
    n = 46
    for i in range(n):
        a = i * (2 * math.pi / n) + rnd.uniform(-.05, .05)
        w = rnd.uniform(.02, .07)
        r0 = rnd.uniform(34, 70); r1 = rnd.uniform(260, 420)
        p0 = (c[0] + math.cos(a - w) * r1, c[1] + math.sin(a - w) * r1)
        p1 = (c[0] + math.cos(a + w) * r1, c[1] + math.sin(a + w) * r1)
        tip = (c[0] + math.cos(a) * r0, c[1] + math.sin(a) * r0)
        d.polygon([(x * S, y * S) for x, y in (p0, tip, p1)], fill=(0, 0, 0, 255))
    # hatching bands top and bottom
    for y in range(0, H, 6):
        if y < 40 or y > H - 40:
            d.line([(0, y * S), (W * S, (y + 14) * S)], fill=(0, 0, 0, 255), width=2 * S)
    d.ellipse([(c[0] - 46) * S, (c[1] - 46) * S, (c[0] + 46) * S, (c[1] + 46) * S], fill=(255, 255, 255, 255))
    # silhouettes: hero and foe pure black with a white rim so they read
    for pos, sh in ((HERO, 0), (FOE, foe_shove)):
        d.rounded_rectangle([(pos[0] - 25 + sh) * S, (pos[1] - 45) * S, (pos[0] + 25 + sh) * S, (pos[1] + 53) * S], 16 * S, fill=(255, 255, 255, 255))
        d.rounded_rectangle([(pos[0] - 22 + sh) * S, (pos[1] - 42) * S, (pos[0] + 22 + sh) * S, (pos[1] + 50) * S], 14 * S, fill=(0, 0, 0, 255))
    d.ellipse([(c[0] - 16) * S, (c[1] - 16) * S, (c[0] + 16) * S, (c[1] + 16) * S], fill=(255, 255, 255, 255))
    return im

def crescent(d, c, r, thick, a0, a1, fill, rot=0.0):
    """Torn crescent stroke: thick head, long thin tail, ends taper to a point."""
    n = 30
    outer, inner = [], []
    for i in range(n + 1):
        t = i / n
        a = lerp(a0, a1, t) + rot
        w = thick * math.sin(math.pi * t) ** 0.7 * (1.0 - 0.55 * t)         # thick head, thin tail
        rr = r * (1 + 0.012 * math.sin(i * 1.3))
        outer.append((c[0] + math.cos(a) * (rr + w), c[1] + math.sin(a) * (rr + w) * 0.9))
        inner.append((c[0] + math.cos(a) * (rr - w * .3), c[1] + math.sin(a) * (rr - w * .3) * 0.9))
    d.polygon([(x * S, y * S) for x, y in outer + inner[::-1]], fill=fill)

# ------------------------------------------------------------------ FLAME SHIELD (24 f)
def flame_shield(f):
    L = [body(HERO), body(FOE)]
    CH = 12                                           # 600 ms gather, then cast
    if f < CH:
        t = f / CH
        sp = layer(); sd = ImageDraw.Draw(sp)
        for i in range(16):
            ph = ((f + i * 2) % 8) / 8; a = i * 2.2
            dist = lerp(60 + (i % 3) * 10, 28, ease_in(ph))
            x = HERO[0] + 18 + math.cos(a) * dist * .7; y = HERO[1] - 4 + math.sin(a) * dist
            rr = lerp(2.4, .6, ph)
            circ(sd, (x, y), rr + 1.2, (20, 8, 8, int(200 * t))); circ(sd, (x, y), rr, (255, 190, 90, int(255 * t)))
        L.append(sp)
    else:
        k = f - CH
        c = (HERO[0] + 20, HERO[1] - 4)
        if k <= 1:                                    # flash, hard cut
            fl = layer(); circ(ImageDraw.Draw(fl), c, 52, (255, 250, 235, 255)); L.append(fl)
        # shield arc: FULL SIZE on frame 1, dark copy under thick bright strokes
        R = 58
        for lifetime, col, thick, off in [(22, (217, 56, 30, 255), 11, 0), (17, (255, 150, 45, 255), 8, 3), (11, (255, 235, 190, 255), 4, 5)]:
            if k > lifetime: continue
            fade = 1.0 if k < lifetime - 3 else 0.6
            dk = layer(); crescent(ImageDraw.Draw(dk), (c[0] - 6, c[1]), R + off, thick + 3, -1.25, 1.55, (20, 6, 6, 220)); L.append(dk)
            bl = layer(); crescent(ImageDraw.Draw(bl), (c[0] - 6, c[1]), R + off, thick, -1.25, 1.55, (col[0], col[1], col[2], int(255 * fade))); L.append(bl)
        gl = layer(); crescent(ImageDraw.Draw(gl), (c[0] - 6, c[1]), R, 14, -1.25, 1.55, (217, 56, 30, 200)); L.append(glow(gl, 7))
        # embers rise (aftermath, longest)
        em = layer(); ed = ImageDraw.Draw(em)
        for i in range(10):
            if k > 22 - i: continue
            p = k / 22
            x = c[0] + 20 + math.cos(i * 1.7) * 30; y = c[1] - 60 * ease_out(p) + math.sin(i) * 14 + 20
            rr = lerp(2.4, .5, p); circ(ed, (x, y), rr + 1.1, (20, 6, 6, 170)); circ(ed, (x, y), rr, (255, 175, 70, 255))
        L.append(em)
        # retaliation spark burst on foe at frame 14..18
        r2 = f - 15
        if 0 <= r2 <= 4:
            st = layer(); sd = ImageDraw.Draw(st); star(sd, (FOE[0] - 22, FOE[1] - 5), 44, 24, .5, (255, 225, 140, 255)); L.append(st)
    return L

# ------------------------------------------------------------------ BURN TICK (20 f)
def burn_tick(f):
    shove = 4 if 2 <= f <= 5 else 0
    L = [body(HERO), body(FOE, shove)]
    c = (FOE[0], FOE[1] + 40)
    # constant burn licks on the body, each own life (looping look), brighter at tick
    ls = layer(); ld = ImageDraw.Draw(ls)
    for i in range(7):
        life = 9 + (i * 4) % 7; ph = ((f + i * 3) % life) / life
        x = c[0] - 20 + i * 7 + math.sin(f * .6 + i) * 3; y = c[1] - 8 - 70 * ph * (0.7 + 0.1 * i % 3)
        sz = lerp(11, 2, ph)
        teardrop(ld, (x, y), sz * 1.3, sz * 3.2, -math.pi / 2 + .15 * math.sin(i + f * .3), (20, 6, 6, 190), wob=1, seed=i)
    L.append(ls)
    ls2 = layer(); ld2 = ImageDraw.Draw(ls2)
    for i in range(7):
        life = 9 + (i * 4) % 7; ph = ((f + i * 3) % life) / life
        x = c[0] - 20 + i * 7 + math.sin(f * .6 + i) * 3; y = c[1] - 8 - 70 * ph * (0.7 + 0.1 * i % 3)
        sz = lerp(11, 2, ph)
        a = -math.pi / 2 + .15 * math.sin(i + f * .3)
        teardrop(ld2, (x, y), sz, sz * 3.0, a, (240, 110, 30, 255), wob=1, seed=i)
        teardrop(ld2, (x, y), sz * .6, sz * 1.8, a, (255, 205, 100, 255), wob=1, seed=i + 9)
        teardrop(ld2, (x, y), sz * .28, sz * .8, a, (255, 252, 232, 255), wob=.5, seed=i + 3)
    gl = layer(); circ(ImageDraw.Draw(gl), (c[0], c[1] - 30), 46, (217, 56, 30, 170)); L += [glow(gl, 12), ls2]
    # the tick: 1-frame white flash on the body, then a damage spark and bright burst; dies fast
    k = f - 2
    if 0 <= k <= 1:
        fl = layer(); circ(ImageDraw.Draw(fl), (FOE[0], FOE[1] - 5), 34, (255, 252, 240, 255)); L.append(fl)
    if 0 <= k <= 5:
        st = layer(); star(ImageDraw.Draw(st), (FOE[0] + 4, FOE[1] - 8), 52, 28, .2, (255, 214, 120, 255)); L.append(st)
    return L

# ------------------------------------------------------------------ FLIGHT GAIN (24 f)
def wing(d, root, side, spread, length, fill, rot):
    """One fire wing: 7 broad torn feathers fanned up and out from the shoulder, longest on top, asymmetric."""
    shoulder = (root[0] + side * 8, root[1])
    for i in range(7):
        ang = -math.pi / 2 + side * (0.25 + 1.15 * (i / 6)) + rot            # top feather nearly vertical -> low feather near horizontal
        ln = length * (1.0 - 0.09 * i) * (1 + .1 * math.sin(i * 2.3 + (0 if side > 0 else 1.7)))
        tip = (shoulder[0] + math.cos(ang) * ln, shoulder[1] + math.sin(ang) * ln)
        teardrop(d, tip, 8 + (6 - i) * .9, ln * .98, ang + math.pi, fill, wob=1, seed=i + (0 if side > 0 else 11))

def flight_gain(f):
    L = [body(HERO), body(FOE)]
    root = (HERO[0], HERO[1] - 12)
    CH = 10
    if f < CH:                                         # charge: embers gather at the back
        t = f / CH
        sp = layer(); sd = ImageDraw.Draw(sp)
        for i in range(16):
            ph = ((f + i * 2) % 8) / 8; a = i * 2.3
            dist = lerp(70 + (i % 3) * 10, 10, ease_in(ph))
            x = root[0] + math.cos(a) * dist; y = root[1] + math.sin(a) * dist * .8
            rr = lerp(2.4, .6, ph); circ(sd, (x, y), rr + 1.1, (20, 8, 8, int(200 * t))); circ(sd, (x, y), rr, (255, 190, 90, int(255 * t)))
        L.append(sp)
    else:
        k = f - CH
        if k <= 1:
            fl = layer(); circ(ImageDraw.Draw(fl), root, 40, (255, 252, 235, 255)); L.append(fl)
        # wings FULL SIZE on frame 1 (no growth), layers with different death times
        spec = [(15 + 6, (217, 56, 30, 255), 1.0, 74), (15, (240, 120, 30, 255), .9, 64), (9, (255, 205, 100, 255), .8, 50), (5, (255, 250, 232, 255), .6, 34)]
        for life, col, spr, ln in spec:
            if k > life: continue
            for sd_ in (1, -1):
                dk = layer(); wing(ImageDraw.Draw(dk), root, sd_, spr * 1.3, ln + 5, (20, 6, 6, 210), .05 * sd_); L.append(dk)
            fade = 1.0 if k < life - 2 else .55
            bl = layer(); bd = ImageDraw.Draw(bl)
            wing(bd, root, 1, spr * 1.3, ln, (col[0], col[1], col[2], int(255 * fade)), .02)
            wing(bd, root, -1, spr * 1.3, ln * .93, (col[0], col[1], col[2], int(255 * fade)), -.04)    # not mirror-perfect
            L.append(bl)
        gl = layer(); wing(ImageDraw.Draw(gl), root, 1, 1.5, 76, (217, 56, 30, 190), .02); wing(ImageDraw.Draw(gl), root, -1, 1.5, 70, (217, 56, 30, 190), -.04)
        if k < 18: L.append(glow(gl, 8))
        # feather embers shed downward (aftermath)
        em = layer(); ed = ImageDraw.Draw(em)
        for i in range(12):
            if k > 22 - i: continue
            p = k / 22; x = root[0] + (i - 6) * 14 + math.sin(k * .4 + i) * 4; y = root[1] - 30 + 80 * ease_in(p) + (i % 3) * 7
            rr = lerp(2.6, .5, p); circ(ed, (x, y), rr + 1.1, (20, 6, 6, 170)); circ(ed, (x, y), rr, (255, 175, 70, 255))
        L.append(em)
    return L

# ------------------------------------------------------------------ FLIGHT ABSORB (16 f): an enemy hit is halved
def flight_absorb(f):
    k = f - 4
    shove = 6 * ease_out(clamp(k / 4)) if k >= 0 else 0
    L = [body(HERO, shove=-shove * .5), body(FOE, shove=-14 * ease_out(clamp(f / 3)) if f < 6 else -14 * (1 - clamp((f - 6) / 6)))]
    root = (HERO[0], HERO[1] - 12)
    # wings wrap in front on the hit: full size frame 1, ring of flame, dies at different times
    if k >= 0:
        if k <= 1:
            fl = layer(); circ(ImageDraw.Draw(fl), (HERO[0] + 22, HERO[1]), 40, (255, 252, 235, 255)); L.append(fl)
        for life, col, thick in [(11, (217, 56, 30, 255), 10), (8, (255, 150, 45, 255), 7), (5, (255, 240, 200, 255), 3)]:
            if k > life: continue
            dk = layer(); crescent(ImageDraw.Draw(dk), (HERO[0] + 4, HERO[1] - 6), 46, thick + 3, -1.1, 1.3, (20, 6, 6, 220)); L.append(dk)
            bl = layer(); crescent(ImageDraw.Draw(bl), (HERO[0] + 4, HERO[1] - 6), 46, thick, -1.1, 1.3, col); L.append(bl)
        if k <= 5:
            st = layer(); star(ImageDraw.Draw(st), (HERO[0] + 30, HERO[1] - 6), 40, 22, .4, (255, 225, 140, 255)); L.append(st)
        # a single feather peels off and burns out (shows the stack being used)
        p = clamp(k / 12)
        if k <= 12:
            fe = layer(); fd = ImageDraw.Draw(fe)
            x = root[0] - 6 - 26 * p; y = root[1] - 10 - 30 * ease_out(p)
            teardrop(fd, (x, y), 5, 24 * (1 - p), -2.2 + p, (20, 6, 6, 200), wob=1, seed=2)
            teardrop(fd, (x, y), 4, 20 * (1 - p), -2.2 + p, (255, 190, 80, int(255 * (1 - p * .5))), wob=1, seed=3)
            L.append(fe)
    # incoming enemy strike line before the hit
    if f < 4:
        t = f / 4
        ln = layer(); ld = ImageDraw.Draw(ln)
        x0 = FOE[0] - 30; x1 = lerp(x0, HERO[0] + 30, ease_in(t))
        ld.line([(x0 * S, FOE[1] * S), (x1 * S, (FOE[1] - 3) * S)], fill=(20, 6, 6, 230), width=9 * S)
        ld.line([(x0 * S, FOE[1] * S), (x1 * S, (FOE[1] - 3) * S)], fill=(230, 230, 240, 255), width=4 * S); L.append(ln)
    return L

# ------------------------------------------------------------------ TALON DASH (16 f)
def talon_dash(f):
    CH = 5
    # hero vanishes (afterimage fade, each ghost its own life) then reappears behind the foe
    L = [body(FOE, shove=8 * ease_out(clamp((f - 7) / 3)) if f >= 7 else 0)]
    if f < 5:
        L.append(body(HERO, alpha=255))
    for g in range(4):
        if f < 4 or f > 4 + 4 + g * 2: continue
        x = lerp(HERO[0], FOE[0] - 40, (g + 1) / 5) ; a = int(110 - 20 * g)
        L.append(body((x, HERO[1]), alpha=a, col=(120, 60, 40)))
    if f >= 9:
        L.append(body((FOE[0] + 50, HERO[1]), alpha=int(255 * clamp((f - 9) / 2))))
    # three claw slashes FULL SIZE on frame 1 of the hit (f=7), tapered, torn along the flow
    k = f - 7
    c = (FOE[0], FOE[1] - 5)
    if 0 <= k <= 1:
        fl = layer(); circ(ImageDraw.Draw(fl), c, 50, (255, 252, 238, 255)); L.append(fl)
    if 0 <= k <= 8:
        for i, (life, col, th) in enumerate([(8, (217, 56, 30, 255), 15), (6, (255, 150, 45, 255), 11), (3, (255, 245, 215, 255), 5)]):
            if k > life: continue
            for j in range(3):
                off = (j - 1) * 17
                dk = layer(); crescent(ImageDraw.Draw(dk), (c[0] - 10 + off * .3, c[1] + off), 60 + j * 4, th + 3, -2.3 + j * .08, -.2 + j * .1, (20, 6, 6, 220), rot=.15); L.append(dk)
                bl = layer(); crescent(ImageDraw.Draw(bl), (c[0] - 10 + off * .3, c[1] + off), 60 + j * 4, th, -2.3 + j * .08, -.2 + j * .1, col, rot=.15); L.append(bl)
        if k <= 4:
            st = layer(); star(ImageDraw.Draw(st), c, 70, 38, .35, (255, 225, 140, 255)); L.append(st)
        sh = layer(); shd = ImageDraw.Draw(sh)
        for i in range(8):
            life = 5 + (i * 3) % 5
            if k > life: continue
            a = -1.2 + i * .45; p = ease_out(k / life); dist = lerp(10, 60 + i * 6, p)
            x = c[0] + math.cos(a) * dist; y = c[1] + math.sin(a) * dist; sz = lerp(5, 1.5, k / life)
            tri = [(x + math.cos(a) * sz * 2.4, y + math.sin(a) * sz * 2.4), (x + math.cos(a + 2.4) * sz, y + math.sin(a + 2.4) * sz), (x + math.cos(a - 2.4) * sz, y + math.sin(a - 2.4) * sz)]
            shd.polygon([(px * S, py * S) for px, py in tri], fill=(255, 170, 50, 255))
        L.append(sh)
    return L

# ------------------------------------------------------------------ DETONATE (26 f)
def detonate(f):
    HITF = 18
    k = f - HITF
    shove = 12 * ease_out(clamp(k / 4)) if k >= 0 else 0
    L = [body(HERO), body(FOE, shove)]
    c = (FOE[0], FOE[1] - 5)
    if f < HITF:                                        # 900 ms: Burn flames on the foe are sucked into its core
        t = f / HITF
        sp = layer(); sd = ImageDraw.Draw(sp)
        for i in range(18):
            ph = ((f + i * 2) % 9) / 9; a = i * 2.4 + .6 * math.sin(i)
            dist = lerp(80 + (i % 4) * 10, 6, ease_in(ph))
            x = c[0] + math.cos(a) * dist; y = c[1] + math.sin(a) * dist * .8; rr = lerp(2.8, .7, ph)
            circ(sd, (x, y), rr + 1.2, (20, 8, 8, int(220 * t))); circ(sd, (x, y), rr, (255, 190, 90, int(255 * t)))
        L.append(sp)
        r = lerp(6, 26, ease_out(t)) * (1 + .08 * math.sin(f * 1.7))
        gl = layer(); circ(ImageDraw.Draw(gl), c, r * 1.9, (217, 56, 30, 210)); L.append(glow(gl, 10))
        bd = layer(); bdd = ImageDraw.Draw(bd); circ(bdd, c, r, (240, 110, 30, 255)); circ(bdd, c, r * .7, (255, 195, 80, 255)); L.append(bd)
        cr = layer(); circ(ImageDraw.Draw(cr), c, r * .38, (255, 250, 228, 255)); L.append(cr)
    else:
        if k <= 1:
            return impact_frame(c, 0, 1)          # B&W impact frame, held 2 frames, hard cut
        if k == 2:
            fl = layer(); circ(ImageDraw.Draw(fl), c, 92, (255, 255, 255, 255)); L.append(fl)
            ha = layer(); circ(ImageDraw.Draw(ha), c, 130, (255, 170, 60, 255)); L.append(glow(ha, 14))
        if k <= 5:
            dk = layer(); star(ImageDraw.Draw(dk), c, 132, 70, .25, (20, 6, 6, 235)); L.append(dk)
            st = layer(); sd = ImageDraw.Draw(st); star(sd, c, 124, 66, .25, (255, 225, 140, 255)); star(sd, c, 74, 42, .25, (255, 252, 235, 255)); L.append(st)
        if k <= 8:
            rw = layer(); ring(ImageDraw.Draw(rw), (c[0], c[1] + 42), lerp(26, 120, ease_out(k / 8)), 4, (255, 245, 220, 255)); L.append(rw)
        if k <= 14:
            cr = layer(); ring(ImageDraw.Draw(cr), (c[0] + 5, c[1] + 42), lerp(22, 168, ease_out(k / 14)), lerp(9, 2, k / 14), (217, 56, 30, 235)); L.append(glow(cr, 2))
        # flame column (vertical, asymmetric teardrops) dies mid-way
        if k <= 10:
            co = layer(); cd = ImageDraw.Draw(co); p = ease_out(clamp(k / 4))
            for i in range(5):
                x = c[0] + (i - 2) * 11 + math.sin(i * 2) * 4; ln = (90 + (i % 3) * 25) * p * (1 - clamp((k - 4) / 6) * .6)
                teardrop(cd, (x, c[1] + 46 - ln * .3), 10, ln, -math.pi / 2, (20, 6, 6, 210), wob=1, seed=i)
            L.append(co)
            co2 = layer(); cd2 = ImageDraw.Draw(co2)
            for i in range(5):
                x = c[0] + (i - 2) * 11 + math.sin(i * 2) * 4; ln = (90 + (i % 3) * 25) * p * (1 - clamp((k - 4) / 6) * .6)
                teardrop(cd2, (x, c[1] + 46 - ln * .3), 8, ln * .95, -math.pi / 2, (240, 110, 30, 255), wob=1, seed=i)
                teardrop(cd2, (x, c[1] + 46 - ln * .3), 4.5, ln * .6, -math.pi / 2, (255, 210, 110, 255), wob=1, seed=i + 5)
                teardrop(cd2, (x, c[1] + 46 - ln * .3), 2, ln * .3, -math.pi / 2, (255, 252, 232, 255), wob=.5, seed=i + 9)
            L.append(co2)
        sh = layer(); shd = ImageDraw.Draw(sh)
        for i in range(18):
            life = 9 + (i * 5) % 12
            if k > life: continue
            a = -3.0 + i * .36 + .3 * math.sin(i * 2); p = ease_out(k / life); dist = lerp(10, 90 + (i % 5) * 24, p)
            x = c[0] + math.cos(a) * dist; y = c[1] + math.sin(a) * dist * .85 + 30 * p * p
            sz = lerp(9, 2, k / life) * (1 + (i % 3) * .4)
            tri = [(x + math.cos(a) * sz * 2.4, y + math.sin(a) * sz * 2.4), (x + math.cos(a + 2.4) * sz, y + math.sin(a + 2.4) * sz), (x + math.cos(a - 2.4) * sz, y + math.sin(a - 2.4) * sz)]
            shd.polygon([(px * S, py * S) for px, py in tri], fill=(255, 170 - i * 5, 50, 255))
        L.append(sh)
        em = layer(); ed = ImageDraw.Draw(em)
        for i in range(14):
            if k > 25 - i: continue
            p = k / 25; x = c[0] + (i - 7) * 10 + math.sin(k * .45 + i) * 6; y = c[1] + 10 - 90 * ease_out(p) - (i % 3) * 9
            rr = lerp(2.8, .5, p); circ(ed, (x, y), rr + 1.2, (20, 6, 6, 180)); circ(ed, (x, y), rr, (255, 170, 60, 255))
        L.append(em)
    return L

# ------------------------------------------------------------------ DIVE (18 f)
def dive(f):
    HITF = 9
    k = f - HITF
    L = [body(HERO) if f < 3 else body(HERO, alpha=70), body(FOE, shove=10 * ease_out(clamp(k / 4)) if k >= 0 else 0)]
    c = (FOE[0], FOE[1] - 5)
    if f < HITF:                                        # coil, then drop: streak full length from frame 1 of the fall
        if f >= 3:
            t = (f - 3) / (HITF - 3)
            x0, y0 = 150, 10
            x = lerp(x0, c[0], ease_in(t)); y = lerp(y0, c[1], ease_in(t))
            ang = math.atan2(c[1] - y0, c[0] - x0)
            dk = layer(); teardrop(ImageDraw.Draw(dk), (x, y), 22, 170, ang, (20, 6, 6, 210), wob=1, seed=1)
            gl = layer(); teardrop(ImageDraw.Draw(gl), (x, y), 26, 175, ang, (217, 56, 30, 215), wob=1, seed=1)
            bl = layer(); bd = ImageDraw.Draw(bl)
            teardrop(bd, (x, y), 20, 150, ang, (240, 120, 30, 255), wob=1, seed=2)
            teardrop(bd, (x, y), 13, 100, ang, (255, 200, 90, 255), wob=1, seed=3)
            teardrop(bd, (x, y), 6, 50, ang, (255, 252, 232, 255), wob=.5, seed=4)
            L += [dk, glow(gl, 7), bl]
        else:
            sp = layer(); sd = ImageDraw.Draw(sp)
            for i in range(10):
                ph = ((f + i) % 5) / 5; a = i * 2.3
                circ(sd, (HERO[0] + math.cos(a) * lerp(46, 8, ph), HERO[1] - 10 + math.sin(a) * lerp(46, 8, ph)), 2.2, (255, 190, 90, 255))
            L.append(sp)
    else:
        if k <= 1:
            return impact_frame(c, 0, 2)          # B&W impact frame, held 2 frames, hard cut
        if k == 2:
            fl = layer(); circ(ImageDraw.Draw(fl), c, 70, (255, 255, 255, 255)); L.append(fl)
            ha = layer(); circ(ImageDraw.Draw(ha), c, 100, (255, 170, 60, 255)); L.append(glow(ha, 12))
        if k <= 5:
            dk = layer(); star(ImageDraw.Draw(dk), c, 100, 54, .6, (20, 6, 6, 235)); L.append(dk)
            st = layer(); sd = ImageDraw.Draw(st); star(sd, c, 94, 50, .6, (255, 225, 140, 255)); star(sd, c, 54, 30, .6, (255, 252, 235, 255)); L.append(st)
        # ground crack lines (white, jagged) then dust ring
        if k <= 9:
            ck = layer(); cd = ImageDraw.Draw(ck); rnd = random.Random(3)
            for i in range(6):
                a = math.pi * (.1 + i * .16); x, y = c[0], c[1] + 44
                pts = [(x * S, y * S)]
                for s_ in range(5):
                    a += rnd.uniform(-.35, .35); x += math.cos(a) * 17 * ease_out(clamp(k / 3)) * (1 if i % 2 else 1.2); y += abs(math.sin(a)) * 5
                    pts.append((x * S, y * S))
                cd.line(pts, fill=(20, 6, 6, 235), width=5 * S); cd.line(pts, fill=(255, 238, 205, 255), width=2 * S)
            L.append(ck)
        if k <= 7:
            rw = layer(); ring(ImageDraw.Draw(rw), (c[0], c[1] + 42), lerp(20, 90, ease_out(k / 7)), 3, (255, 245, 220, 255)); L.append(rw)
        if k <= 12:
            cr = layer(); ring(ImageDraw.Draw(cr), (c[0] + 4, c[1] + 42), lerp(18, 130, ease_out(k / 12)), lerp(7, 2, k / 12), (217, 56, 30, 230)); L.append(glow(cr, 2))
        em = layer(); ed = ImageDraw.Draw(em)
        for i in range(10):
            if k > 17 - i: continue
            p = k / 17; x = c[0] + (i - 5) * 11 + math.sin(k * .5 + i) * 5; y = c[1] + 12 - 60 * ease_out(p) - (i % 3) * 8
            rr = lerp(2.6, .5, p); circ(ed, (x, y), rr + 1.1, (20, 6, 6, 170)); circ(ed, (x, y), rr, (255, 175, 70, 255))
        L.append(em)
    return L

if __name__ == "__main__":
    save("flame_shield", flame_shield, 24, [0, 6, 11, 12, 13, 14, 16, 18, 20, 22, 23, 8, 9, 10, 15, 17])
    save("burn_tick", burn_tick, 20, [0, 2, 3, 4, 5, 6, 8, 10, 12, 14, 16, 18, 1, 7, 9, 19])
    save("flight_gain", flight_gain, 24, [0, 4, 8, 9, 10, 11, 12, 13, 15, 17, 19, 21, 22, 23, 14, 16])
    save("flight_absorb", flight_absorb, 16, list(range(16)))
    save("talon_dash", talon_dash, 16, list(range(16)))
    save("detonate", detonate, 26, [0, 5, 9, 13, 16, 17, 18, 19, 20, 21, 23, 25, 22, 24, 15, 14])
    save("dive", dive, 18, [0, 2, 3, 5, 7, 8, 9, 10, 11, 12, 13, 15, 17, 14, 16, 4])
    print("done")
