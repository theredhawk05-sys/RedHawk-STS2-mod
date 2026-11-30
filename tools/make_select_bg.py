"""Character-select background for RedHawk: a burning city at night, him flying in front charging a flame attack.
Usage: python tools/make_select_bg.py ["<RedHawk STS2 fly attack.ora>"]
Writes 1920x1080 layers to RedHawkMod/RedHawkMod/images/char_select/ (sky, city_far, city_near, redhawk, charge)
plus tools/out/select_bg_preview.png. His figure is the .ora layers composited and scaled, never redrawn.
"""
import os, random, re, sys, zipfile
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "RedHawkMod", "RedHawkMod", "images", "char_select")
ORA = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/Downloads/RedHawk STS2 fly attack.ora")
W, H = 1920, 1080
FIG_H = 1500                     # his on-screen height (bbox)
FIG_X, FIG_BOTTOM = 560, 1490   # centre x / bottom y of his bbox
HAND = (985, 505)                # open palm in .ora canvas coords (fly attack)


def character():
    z = zipfile.ZipFile(ORA); st = z.read("stack.xml").decode()
    w, h = int(re.search(r' w="(\d+)"', st).group(1)), int(re.search(r' h="(\d+)"', st).group(1))
    can = Image.new("RGBA", (w, h), (0, 0, 0, 0)); parts = []; seen = set()
    for t in re.findall(r"<layer[^>]*/>", st):            # top-first, so ids match redhawk_layers.json
        if 'visibility="visible"' not in t: continue
        g = lambda k: re.search(r' %s="([^"]*)"' % k, t).group(1)
        name = g("name"); lid = re.sub(r"\W", "_", name)
        if lid in seen: lid += "__2"; name += " (2)"
        seen.add(lid)
        parts.append({"name": name, "id": lid, "x": int(g("x")), "y": int(g("y")), "im": Image.open(z.open(g("src"))).convert("RGBA")})
    parts.reverse()                                          # bottom-first draw order
    for q in parts: can.alpha_composite(q["im"], (q["x"], q["y"]))
    box = can.getbbox()
    return can.crop(box), (HAND[0] - box[0], HAND[1] - box[1]), parts, box


def noise(w, h, scale, seed, octaves=4):
    rnd = np.random.default_rng(seed); acc = np.zeros((h, w)); amp = 1; tot = 0
    for o in range(octaves):
        s = max(2, int(scale / 2 ** o))
        small = rnd.random((h // s + 2, w // s + 2))
        img = Image.fromarray((small * 255).astype(np.uint8)).resize((w + 2 * s, h + 2 * s), Image.BICUBIC)
        acc += amp * np.asarray(img, float)[s:s + h, s:s + w] / 255; tot += amp; amp *= .5
    return acc / tot


def lerp(a, b, t): return a + (b - a) * t[..., None]


def sky():
    y = np.linspace(0, 1, H)[:, None] * np.ones((1, W)); x = np.ones((H, 1)) * np.linspace(0, 1, W)[None, :]
    top, mid, low = np.array([14, 8, 22.]), np.array([70, 18, 26.]), np.array([230, 92, 30.])
    t = np.clip(y * 1.15, 0, 1)
    col = np.where(t[..., None] < .55, lerp(top, mid, t / .55), lerp(mid, low, (t - .55) / .45))
    # fire glow on the horizon, strongest behind him
    glow = np.exp(-(((x - .7) / .45) ** 2 + ((y - .9) / .32) ** 2))
    col += glow[..., None] * np.array([120, 50, 10.])
    # smoke: dark rolling clouds lit orange from below
    n = noise(W, H, 260, 7); m = np.clip((n - .45) * 3, 0, 1) * np.clip(1.1 - y, 0, 1)
    lit = np.clip(y * 1.4, 0, 1)
    smoke = lerp(np.array([22, 12, 16.]) * np.ones((H, W, 3)), np.array([150, 62, 28.]) * np.ones((H, W, 3)), lit * .8)
    col = lerp(col, smoke, m * .85)
    im = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(im); moon = (330, 170, 80)
    halo = Image.new("RGBA", (W, H)); ImageDraw.Draw(halo).ellipse((moon[0] - 170, moon[1] - 170, moon[0] + 170, moon[1] + 170), fill=(255, 120, 70, 70))
    im.alpha_composite(halo.filter(ImageFilter.GaussianBlur(60)))
    d.ellipse((moon[0] - moon[2], moon[1] - moon[2], moon[0] + moon[2], moon[1] + moon[2]), fill=(240, 150, 110))
    veil = Image.fromarray((np.clip((noise(W, H, 120, 11) - .5) * 4, 0, 1) * 150 * (y < .4)).astype(np.uint8))
    im.alpha_composite(Image.merge("RGBA", [Image.new("L", (W, H), 30), Image.new("L", (W, H), 14), Image.new("L", (W, H), 20), veil]))
    return im


def skyline(seed, base, hmin, hmax, wmin, wmax, color, window, win_p, fires):
    rnd = random.Random(seed); im = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(im); x = -20; tops = []
    while x < W + 20:
        bw = rnd.randint(wmin, wmax); bh = rnd.randint(hmin, hmax); top = base - bh
        d.rectangle((x, top, x + bw, H), fill=color)
        kind = rnd.random()
        if kind < .2: d.rectangle((x + bw * .35, top - bh * .25, x + bw * .65, top), fill=color)          # stepped tower
        elif kind < .3: d.polygon([(x, top), (x + bw / 2, top - bw * .5), (x + bw, top)], fill=color)    # pitched roof
        elif kind < .4: d.rectangle((x + bw * .48, top - 60, x + bw * .52, top), fill=color)            # antenna
        if bh > 60:
            for wy in range(top + 12, H, 22):
                for wx in range(x + 8, x + bw - 10, 18):
                    if rnd.random() < win_p:
                        a = rnd.randint(120, 255); d.rectangle((wx, wy, wx + 7, wy + 10), fill=window + (a,))
        tops.append((x, bw, top)); x += bw + rnd.randint(-6, 10)
    # rim light: building tops catch the firelight
    arr = np.asarray(im).copy(); a = arr[..., 3] > 0
    edge = a & ~np.vstack([np.zeros((6, W), bool), a[:-6]])
    rimc = np.zeros_like(arr); rimc[edge] = (255, 120, 50, 150)
    im.alpha_composite(Image.fromarray(rimc).filter(ImageFilter.GaussianBlur(1.5)))
    back = Image.new("RGBA", (W, H))
    for x, bw, top in rnd.sample(tops, min(fires, len(tops))):
        fw = int(bw * rnd.uniform(.7, 1.1)); fh = int(fw * rnd.uniform(1.3, 2.2))
        cx = int(x + bw / 2)
        back.alpha_composite(plume(fw * 3, int(fh * 3.5), rnd.randint(0, 999)), (cx - fw * 3 // 2, top - int(fh * 3.5)))
        im.alpha_composite(flame(fw, fh, rnd.randint(0, 999)), (cx - fw // 2, top - fh + 8))
    back.alpha_composite(im)
    return back


def heat_rgba(heat):
    h = np.clip(heat, 0, 1)
    r = 255 * np.clip(h * 2.2, 0, 1); g = 255 * np.clip(h * 1.6 - .35, 0, 1); b = 255 * np.clip(h * 2 - 1.3, 0, 1)
    a = 255 * np.clip(h * 2.5, 0, 1)
    return Image.fromarray(np.dstack([r, g, b, a]).astype(np.uint8))


def flame(w, h, seed):
    """Licking fire: a noise field squeezed into a tapering column (bottom = base)."""
    y = np.linspace(1, 0, h)[:, None]; x = np.linspace(-1, 1, w)[None, :]
    n = noise(w, h, max(4, w // 3), seed, 3)
    prof = .9 * (1 - y) ** .6 + .05
    heat = np.clip(1 - np.abs(x + (n - .5) * .7) / (prof * (.5 + n)), 0, 1) * (1 - y ** 1.5) * 1.3
    return heat_rgba(heat).filter(ImageFilter.GaussianBlur(1.2))


def plume(w, h, seed):
    """Smoke rising from a fire, widening as it climbs, lit orange at the base."""
    y = np.linspace(0, 1, h)[:, None]; x = np.linspace(-1, 1, w)[None, :]
    n = noise(w, h, max(6, w // 4), seed, 4)
    width = .25 + .7 * (1 - y)
    m = np.clip(1 - np.abs(x + (n - .5) * .9) / width, 0, 1) * np.clip(n * 1.6 - .3, 0, 1) * (y ** .7)
    lit = y ** 3 * np.ones_like(m)
    col = np.dstack([40 + 170 * lit, 22 + 70 * lit, 24 + 15 * lit, 255 * np.clip(m * 2.2, 0, 1)])
    return Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3))


def charge(r=205):
    """Swirling fireball for his open palm (drawn VFX, not his art)."""
    S = r * 4; im = Image.new("RGBA", (S, S)); c = S / 2; rnd = random.Random(3)
    g = Image.new("RGBA", (S, S)); gd = ImageDraw.Draw(g)
    for i in range(30, 0, -1):
        rr = r * 1.8 * i / 30; a = int(160 * (1 - i / 30) ** 1.5)
        gd.ellipse((c - rr, c - rr, c + rr, c + rr), fill=(255, 110 + int(120 * (1 - i / 30)), 40, a))
    im.alpha_composite(g.filter(ImageFilter.GaussianBlur(14)))
    # streaks of fire being pulled in toward the palm
    t = Image.new("RGBA", (S, S)); td = ImageDraw.Draw(t)
    for k in range(26):
        a0 = rnd.uniform(0, 6.283); r0 = rnd.uniform(1.1, 1.7) * r; sweep = rnd.uniform(.6, 1.1)
        pts = [(c + np.cos(a0 + sweep * j / 12) * r0 * (1 - .6 * j / 12), c + np.sin(a0 + sweep * j / 12) * r0 * (1 - .6 * j / 12)) for j in range(13)]
        td.line(pts, fill=(255, rnd.randint(150, 220), 70, 220), width=rnd.randint(3, 7), joint="curve")
    im.alpha_composite(t.filter(ImageFilter.GaussianBlur(1.5)))
    # swirling fire body, cel-shaded in hard bands to match his art
    yy, xx = np.mgrid[0:S, 0:S]; d = np.hypot(xx - c, yy - c) / r
    ang = np.arctan2(yy - c, xx - c); n = noise(S, S, r // 3, 5, 3)
    swirl = .5 + .5 * np.sin(ang * 4 + d * 7 + n * 5)
    heat = np.clip(1.25 - d * (.75 + .55 * swirl) - (n - .5) * .6, 0, 1)
    bands = np.digitize(heat, [.08, .3, .55, .8]) / 4.0
    body = heat_rgba(bands * 1.0); body.putalpha(Image.fromarray((np.clip(bands * 4, 0, 1) * 255).astype(np.uint8)))
    im.alpha_composite(body.filter(ImageFilter.GaussianBlur(1)))
    core = Image.new("RGBA", (S, S)); cd = ImageDraw.Draw(core)
    for i in range(10, 0, -1):
        rr = r * .32 * i / 10; cd.ellipse((c - rr, c - rr, c + rr, c + rr), fill=(255, 245, 200 + 5 * (10 - i), 120 + 13 * (10 - i)))
    im.alpha_composite(core.filter(ImageFilter.GaussianBlur(6)))
    return im


def main():
    os.makedirs(OUT, exist_ok=True)
    fig, hand, parts, box = character(); s = FIG_H / fig.height
    fig = fig.resize((int(fig.width * s), FIG_H), Image.LANCZOS)
    fx, fy = FIG_X - fig.width // 2, FIG_BOTTOM - FIG_H
    hx, hy = fx + hand[0] * s, fy + hand[1] * s
    # a warm rim from the city fire behind him, as a separate glow layer under the figure
    rim = Image.new("RGBA", (W, H)); a = fig.split()[3]
    rim.paste(Image.new("RGBA", fig.size, (255, 120, 40, 255)), (fx, fy), a)  # clipped to canvas
    rim = rim.filter(ImageFilter.GaussianBlur(18)); rim.putalpha(rim.split()[3].point(lambda v: int(v * .55)))
    full = Image.new("RGBA", (W, H)); full.alpha_composite(fig, (fx, fy))

    layers = {
        "sky": sky(),
        "city_far": skyline(21, 860, 90, 330, 50, 120, (40, 16, 22, 255), (255, 170, 90), .18, 6),
        "city_near": skyline(42, 1000, 60, 280, 90, 200, (14, 6, 10, 255), (255, 140, 60), .08, 4),
        "rim": rim, "redhawk": full,   # rim/redhawk are preview-only now; the scene uses the layer rig
    }
    haze = Image.new("RGBA", (W, H)); hd = ImageDraw.Draw(haze)
    for i in range(40): hd.rectangle((0, 760 + i * 8, W, 1080), fill=(255, 100, 30, 3))
    layers["city_far"].alpha_composite(haze)
    for k, im in layers.items():
        if k in ("rim", "redhawk"): continue
        im.save(os.path.join(OUT, k + ".png"), optimize=True); print("wrote", k, im.size)
    ch = charge(); ox, oy = hx + 330, hy - 20          # orb sits in front of his palm
    orb = Image.new("RGBA", (W, H)); orb.alpha_composite(ch, (int(ox - ch.width / 2), int(oy - ch.height / 2)))
    G = 1000; gl = Image.new("RGBA", (G, G)); gd = ImageDraw.Draw(gl)
    for i in range(20, 0, -1):
        rr = 400 * i / 20; gd.ellipse((G / 2 - rr, G / 2 - rr, G / 2 + rr, G / 2 + rr), fill=(255, 150, 60, int(10 + 4 * (20 - i))))
    gl = gl.filter(ImageFilter.GaussianBlur(40))
    glow = Image.new("RGBA", (W, H)); glow.alpha_composite(gl, (int(ox - G / 2), int(oy - G / 2)))
    # the scene animates these two around their centre, so they are saved cropped (centre = charge_center)
    ch.save(os.path.join(OUT, "charge.png"), optimize=True); gl.save(os.path.join(OUT, "charge_glow.png"), optimize=True)
    print(f"charge_center {ox:.0f} {oy:.0f} size {ch.width} glow {G}")
    prev = layers["sky"].copy()
    for k in ("city_far", "city_near", "rim"): prev.alpha_composite(layers[k])
    prev.alpha_composite(layers["redhawk"]); prev.alpha_composite(orb); prev.alpha_composite(glow)
    p = os.path.join(ROOT, "tools", "out", "select_bg_preview.png"); prev.convert("RGB").save(p); print("preview", p, "orb", ox, oy)
    # his layers, scaled only, for the animated rig in the scene (figure space = .ora px * s)
    hero = os.path.join(OUT, "hero"); os.makedirs(hero, exist_ok=True)
    for q in parts:
        im = q["im"]; im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS).save(os.path.join(hero, q["id"] + ".png"), optimize=True)
    import make_select_scene
    make_select_scene.write(parts, s, (fx - box[0] * s, fy - box[1] * s), (ox, oy))


if __name__ == "__main__": main()
