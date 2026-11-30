"""Previews for the persistent keyword visuals: Burn aura (Scorched / Blazing), Intercept fire ring, SIMMER +N popup.
Same vault rules as vfx_cards.py. Each effect has a BACK layer (behind the creature) and a FRONT layer, as in game
(Vfx/BurnAura.cs, Vfx/InterceptRing.cs are ports of aura() and ring()). Looping: 40 frames at 20 fps.
Outputs tools/out/keywords/keywords.gif and keywords_strip.png.   Usage: python vfx_keywords.py"""
import math, os
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from vfx_fireball import W, H, S, lerp
from vfx_more import base, body
from vfx_cards import Cv, A, DARK, RED, ORANGE, GOLD, WHITE

FPS, LOOP = 20, 40
UP = math.pi / 2                       # head down, tail up: a standing flame


def lick(cv, x, y, r, f, life, off, rise, a=1.0, lean=0.0, seed=0):
    """One looping flame tongue born at (x, y): swells fast, thins as it climbs, dies on its own clock."""
    ph = ((f + off) % life) / life
    grow = min(1.0, ph / .2) * (1 - ph) ** .6
    sz = r * grow
    if sz < 1.2: return
    px = x + math.sin(ph * 5 + seed) * r * .35 + lean * rise * ph
    py = y - rise * ph
    cv.flame((px, py), sz, sz * 3.1, UP - lean * .6 + .12 * math.sin(f * .5 + seed), seed=seed, a=a, hot=ph < .6)


def aura(back, front, f, cx, feet, w, h, tier):
    """tier 0 = nothing, 1 = Scorched (low flames at the feet), 2 = Blazing (climbs the sides, more embers)."""
    if tier <= 0: return
    big = tier >= 2
    back.circ("glow", (cx - w * .1, feet - 2), w * (.62 if big else .42), A(RED, .75 if big else .62))
    # back row: (x as a fraction of width, size factor, life, offset)
    row = [(-.62, 1.0, 10, 0), (-.38, .7, 8, 5), (.50, 1.15, 10, 6), (.68, .75, 8, 2), (-.05, .8, 10, 3)]
    if big: row += [(-.74, .85, 8, 3), (.34, 1.0, 8, 7), (-.22, 1.1, 10, 8)]
    for i, (fx, k, life, off) in enumerate(row):
        lick(back, cx + fx * w, feet, w * (.25 if big else .19) * k, f, life, off, h * (.6 if big else .38) * (.7 + .3 * k), seed=i)
    if big:  # side tongues climbing: uneven heights, more on the right
        sides = [(-.60, .30, 10, 1), (-.52, .56, 8, 6), (.58, .20, 8, 4), (.62, .45, 10, 9), (.48, .68, 8, 0)]
        for i, (fx, fy, life, off) in enumerate(sides):
            lick(back, cx + fx * w, feet - fy * h, w * .16, f, life, off, h * .26, lean=.12 if fx > 0 else -.12, seed=i + 20)
    feet_row = [(-.46, 1.0, 8, 4), (.10, .7, 10, 7), (.40, .95, 8, 1)]
    if big: feet_row += [(-.18, .8, 10, 2), (.60, .7, 8, 5)]
    for i, (fx, k, life, off) in enumerate(feet_row):
        lick(front, cx + fx * w, feet + 3, w * (.13 if big else .11) * k, f, life, off, h * (.16 if big else .12), seed=i + 40)
    for i in range(10 if big else 4):
        life = (20, 40, 20, 40)[i % 4]; ph = ((f + i * 7) % life) / life
        x = cx + ((i * 37) % 100 / 100 - .5) * w * 1.5 + math.sin(ph * 6 + i) * 4
        y = feet - h * (1.15 if big else .6) * ph
        front.ember((x, y), lerp(2.3, .5, ph))


def ring(back, front, f, cx, cy, w, h, flames):
    """Broken fire ring tilted around the body; one tongue per Intercept stack riding it (max 8)."""
    if flames <= 0: return
    rx, ry, tilt = w * 1.02, h * .15, -.17
    spin = f / LOOP * math.tau

    def pt(t, k=1.0):
        x, y = rx * k * math.cos(t), ry * k * math.sin(t)
        return (cx + x * math.cos(tilt) - y * math.sin(tilt), cy + x * math.sin(tilt) + y * math.cos(tilt))

    for a0, ln, wd in ((0.2, 1.9, 3.4), (2.55, 1.35, 2.6), (4.35, 1.5, 3.0)):   # three uneven arcs, never closed
        n = 18
        for i in range(n):
            t0 = spin + a0 + ln * i / n; t1 = spin + a0 + ln * (i + 1) / n
            near = math.sin((t0 + t1) / 2) > 0; cv = front if near else back; a = 1.0 if near else .65
            th = wd * math.sin(math.pi * (i + .5) / n) ** .5
            seg = [pt(t0), pt(t1)]
            cv.line("dark", seg, th + 3, A(DARK, .8 * a)); cv.line("glow", seg, th * 3, A(RED, .7 * a))
            cv.line("bright", seg, th, A(ORANGE, a)); cv.line("bright", seg, max(1, th * .35), A(GOLD, a))
    for j in range(flames):
        t = spin + j * math.tau / flames + .18 * math.sin(j * 2.7)
        near = math.sin(t) > 0; cv = front if near else back
        p, q = pt(t), pt(t - .08)
        ang = math.atan2(p[1] - q[1], p[0] - q[0])
        flick = 1 + .18 * math.sin(f * math.tau / 8 + j * 1.9)
        r = w * (.14 if near else .105) * flick * (1 + .12 * math.sin(j * 1.3))
        cv.flame((p[0], p[1] - r * .35), r, r * 3.0, ang, seed=j + 60, a=1.0 if near else .75)


def popup(img, f, x, y, text, start):
    """Stand-in for the game's floating text (NDamageBlockedVfx): rises, shrinks a little, fades."""
    k = (f - start) / 30
    if not 0 <= k <= 1: return
    font = ImageFont.load_default(size=int((22 - 6 * k) * S))
    l = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(l)
    a = int(255 * (1 if k < .35 else 1 - (k - .35) / .65))
    d.text((x * S, (y - 70 * (1 - (1 - k) ** 2)) * S), text, font=font, anchor="mm",
           fill=(255, 200, 90, a), stroke_width=2 * S, stroke_fill=(30, 10, 8, a))
    img.alpha_composite(l)


def scene(f, things, labels, popups=()):
    back, front = Cv(), Cv()
    for kind, cx, w, h, n in things:
        cy = 175 + 4; feet = 175 + 50
        (aura(back, front, f, cx, feet, w, h, n) if kind == "aura" else ring(back, front, f, cx, cy, w, h, n))
    out = base()
    def put(cv):
        nonlocal out
        out = Image.alpha_composite(out, cv.L["dark"])
        out = Image.alpha_composite(out, cv.L["glow"].filter(ImageFilter.GaussianBlur(cv.blur * S)))
        out = Image.alpha_composite(out, cv.L["bright"])
    put(back)
    for _, cx, w, h, _n in things: out = Image.alpha_composite(out, body((cx, 175)))
    put(front)
    d = ImageDraw.Draw(out); font = ImageFont.load_default(size=13 * S)
    for x, t in labels: d.text((x * S, 250 * S), t, font=font, anchor="mm", fill=(220, 210, 205, 255))
    for x, y, t, start in popups: popup(out, f, x, y, t, start)
    return out.resize((W, H), Image.LANCZOS).convert("RGB")


def frame(f):
    xs = (75, 210, 345)
    top = scene(f, [("aura", x, 46, 94, t) for x, t in zip(xs, (0, 1, 2))],
                list(zip(xs, ("Burn 4: nothing", "Burn 5: Scorched", "Burn 10: Blazing"))))
    mid = scene(f, [("ring", x, 46, 94, n) for x, n in zip(xs, (1, 3, 8))],
                list(zip(xs, ("Intercept 1", "Intercept 3", "Intercept 8+"))))
    low = scene(f, [("ring", 210, 46, 94, 0)], [(210, "Retain + Pilot Light: two popups, 0.25 s apart")],
                [(210, 128, "SIMMER +3", 2), (225, 138, "SIMMER +2", 7)])
    out = Image.new("RGB", (W, H * 3))
    for i, p in enumerate((top, mid, low)): out.paste(p, (0, H * i))
    return out


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    os.makedirs("out/keywords", exist_ok=True)
    frames = [frame(f) for f in range(LOOP)]
    frames[0].save("out/keywords/keywords.gif", save_all=True, append_images=frames[1:], duration=1000 // FPS, loop=0)
    strip = Image.new("RGB", (W * 3, H * 3))
    for i, f in enumerate((4, 12, 23)): strip.paste(frames[f], (W * i, 0))
    strip.save("out/keywords/keywords_strip.png")
    print("out/keywords/keywords.gif", len(frames))
