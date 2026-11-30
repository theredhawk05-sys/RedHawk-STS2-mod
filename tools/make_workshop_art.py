"""Workshop preview + showcase images for RedHawk.
Usage: python tools/make_workshop_art.py ["<RedHawk STS2 idle.ora>"]
Writes workshop/image.png (preview, 1024x1024, kept under 1 MB) and workshop/showcase/*.png (1920x1080).
His art comes straight from the .ora layers (composited, scaled, never redrawn); cards/relics/potions use the mod's images.
"""
import io, json, os, random, re, sys, zipfile
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(ROOT, "RedHawkMod", "RedHawkMod", "images")
LOC = os.path.join(ROOT, "RedHawkMod", "RedHawkMod", "localization", "eng")
OUT = os.path.join(ROOT, "workshop")
ORA = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.path.expanduser("~/Downloads/RedHawk STS2 idle.ora")
F = "C:/Windows/Fonts/"
TITLE, BOLD, BODY = F + "impact.ttf", F + "seguibl.ttf", F + "segoeuib.ttf"
GOLD, ORANGE, CREAM = (255, 196, 70), (255, 128, 40), (255, 238, 214)


def font(path, size): return ImageFont.truetype(path, size)


def character():
    z = zipfile.ZipFile(ORA); st = z.read("stack.xml").decode()
    w, h = int(re.search(r' w="(\d+)"', st).group(1)), int(re.search(r' h="(\d+)"', st).group(1))
    can = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for t in reversed(re.findall(r"<layer[^>]*/>", st)):
        if 'visibility="visible"' not in t: continue
        g = lambda k: re.search(r' %s="([^"]*)"' % k, t).group(1)
        can.alpha_composite(Image.open(z.open(g("src"))).convert("RGBA"), (int(g("x")), int(g("y"))))
    return can.crop(can.getbbox())


def backdrop(w, h, seed=1):
    bg = Image.new("RGB", (w, h), (24, 8, 6)); px = bg.load()
    cx, cy, r = w * .5, h * .55, max(w, h) * .75
    for y in range(h):
        for x in range(0, w, 2):
            d = min(1, (((x - cx) ** 2 + (y - cy) ** 2) ** .5) / r)
            c = (int(170 * (1 - d) ** 1.6 + 24), int(70 * (1 - d) ** 2 + 8), int(20 * (1 - d) ** 2 + 6))
            px[x, y] = c
            if x + 1 < w: px[x + 1, y] = c
    bg = bg.convert("RGBA"); embers = Image.new("RGBA", (w, h)); d = ImageDraw.Draw(embers); rnd = random.Random(seed)
    for _ in range(w * h // 9000):
        x, y, s = rnd.uniform(0, w), rnd.uniform(0, h), rnd.uniform(1.5, 5)
        d.ellipse((x - s, y - s, x + s, y + s), fill=(255, rnd.randint(120, 200), 60, rnd.randint(90, 220)))
    bg.alpha_composite(embers.filter(ImageFilter.GaussianBlur(1.2))); bg.alpha_composite(embers)
    return bg


def text(im, xy, s, f, fill=CREAM, anchor="la", stroke=4, glow=True):
    if glow:
        g = Image.new("RGBA", im.size); ImageDraw.Draw(g).text(xy, s, font=f, fill=(255, 110, 30, 200), anchor=anchor, stroke_width=stroke + 6, stroke_fill=(255, 110, 30, 200))
        im.alpha_composite(g.filter(ImageFilter.GaussianBlur(10)))
    ImageDraw.Draw(im).text(xy, s, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=(30, 8, 4))


def paste_fit(im, art, box):
    x0, y0, x1, y1 = box; s = min((x1 - x0) / art.width, (y1 - y0) / art.height)
    a = art.resize((int(art.width * s), int(art.height * s)), Image.LANCZOS)
    im.alpha_composite(a, (x0 + (x1 - x0 - a.width) // 2, y1 - a.height))


def framed(im, art, xy, size, border=(255, 160, 60)):
    x, y = xy; a = art.convert("RGBA").resize(size, Image.LANCZOS)
    d = ImageDraw.Draw(im); d.rounded_rectangle((x - 5, y - 5, x + size[0] + 5, y + size[1] + 5), 10, fill=(20, 8, 6), outline=border, width=4)
    im.alpha_composite(a, (x, y))


def loc(file):
    return json.loads(open(os.path.join(LOC, file), encoding="utf-8").read(), strict=False)


def title_of(d, key): return d.get(f"REDHAWKMOD-{key.upper()}.title", key.replace("_", " ").title())


def save_under(im, path, limit=1_000_000):
    rgb = im.convert("RGB"); rgb.save(path, optimize=True)
    if os.path.getsize(path) > limit: rgb.quantize(256, dither=Image.FLOYDSTEINBERG).save(path, optimize=True)
    print("wrote", path, os.path.getsize(path), "bytes")


def preview(char):
    im = backdrop(1024, 1024, 3); paste_fit(im, char, (40, 120, 984, 1000))
    text(im, (512, 26), "REDHAWK", font(TITLE, 150), GOLD, "ma", 6)
    text(im, (512, 960), "BURN  •  FLIGHT  •  INTERCEPT  •  SIMMER  •  THREAT", font(BOLD, 34), CREAM, "ma", 3, glow=False)
    save_under(im, os.path.join(OUT, "image.png"))


def hero(char):
    im = backdrop(1920, 1080, 5); paste_fit(im, char, (980, 60, 1880, 1060))
    text(im, (110, 170), "REDHAWK", font(TITLE, 230), GOLD)
    text(im, (118, 430), "Koya Hidaki, the hero of wings and fire.", font(BOLD, 52))
    for i, s in enumerate(["A new playable character for Slay the Spire 2", "95 cards  •  13 relics  •  6 potions", "Five builds, original mechanics", "Co-op team cards, his own Ancient dialogue"]):
        text(im, (122, 540 + i * 78), "•  " + s, font(BODY, 44), CREAM, stroke=3, glow=False)
    save_under(im, os.path.join(OUT, "showcase", "01_redhawk.png"), 8_000_000)


BUILDS = [
    ("BURN", "burn_power", "Stack Burn: 5 makes them Scorched, 10 makes it spread.", ["kindle", "flashover", "conflagration"]),
    ("FLIGHT", "flight_power", "Hits are halved while you fly. Spend Flight as ammo.", ["fire_wings", "skyfall", "wings_form"]),
    ("INTERCEPT", "fire_intercept_power", "Halve enemy attacks and set the attacker alight.", ["flame_screen", "wall_of_flame", "phoenix_rebirth"]),
    ("SIMMER", "pilot_light_power", "Hold cards in hand: they grow every turn you keep them.", ["slow_fireball", "wrath_of_the_fireball", "five_hours"]),
    ("THREAT", "threat_scanner_power", "Read enemy intent tiers, find the Weak Spot, finish them.", ["gem_smash", "pick_your_moment", "final_gem"]),
]


def builds():
    im = backdrop(1920, 1080, 7); cards = loc("cards.json")
    text(im, (960, 30), "FIVE WAYS TO FIGHT", font(TITLE, 110), GOLD, "ma", 5)
    for i, (name, icon, desc, keys) in enumerate(BUILDS):
        y = 190 + i * 176
        ic = Image.open(os.path.join(IMG, "powers", "big", icon + ".png")).convert("RGBA").resize((120, 120), Image.LANCZOS)
        im.alpha_composite(ic, (60, y + 10))
        text(im, (200, y + 4), name, font(TITLE, 64), ORANGE, stroke=4, glow=False)
        lines = [desc[:desc.rfind(" ", 0, 48)], desc[desc.rfind(" ", 0, 48) + 1:]] if len(desc) > 48 else [desc]
        for j, ln in enumerate(lines):
            text(im, (202, y + 82 + j * 38), ln, font(BODY, 30), CREAM, stroke=2, glow=False)
        for k, key in enumerate(keys):
            x = 1010 + k * 300
            framed(im, Image.open(os.path.join(IMG, "card_portraits", key + ".png")), (x + 20, y + 4), (160, 122))
            text(im, (x + 100, y + 136), title_of(cards, key), font(BOLD, 24), CREAM, "ma", 2, glow=False)
    save_under(im, os.path.join(OUT, "showcase", "02_builds.png"), 8_000_000)


def gallery():
    im = backdrop(1920, 1080, 9)
    names = sorted(f[:-4] for f in os.listdir(os.path.join(IMG, "card_portraits")) if f.endswith(".png") and f != "card.png")
    text(im, (960, 18), f"{len(names)} CARDS", font(TITLE, 90), GOLD, "ma", 5)
    cols, w, h, gx, gy = 13, 128, 97, 16, 16
    rows = (len(names) + cols - 1) // cols; x0 = (1920 - (cols * w + (cols - 1) * gx)) // 2
    for i, n in enumerate(names):
        r, c = divmod(i, cols)
        left = len(names) - r * cols; shift = 0 if left >= cols else (cols - left) * (w + gx) // 2
        framed(im, Image.open(os.path.join(IMG, "card_portraits", n + ".png")), (x0 + shift + c * (w + gx), 140 + r * (h + gy)), (w, h), (200, 110, 50))
    save_under(im, os.path.join(OUT, "showcase", "03_cards.png"), 8_000_000)


def items():
    im = backdrop(1920, 1080, 11); rel = loc("relics.json"); pot = loc("potions.json")
    text(im, (960, 24), "RELICS & POTIONS", font(TITLE, 100), GOLD, "ma", 5)
    relics = sorted(f[:-4] for f in os.listdir(os.path.join(IMG, "relics", "big")) if f.endswith(".png") and f != "relic.png")
    for i, n in enumerate(relics):
        r, c = divmod(i, 7); x, y = 110 + c * 250, 170 + r * 300
        im.alpha_composite(Image.open(os.path.join(IMG, "relics", "big", n + ".png")).convert("RGBA").resize((170, 170), Image.LANCZOS), (x, y))
        text(im, (x + 85, y + 178), title_of(rel, n), font(BOLD, 24), CREAM, "ma", 2, glow=False)
    potions = sorted(f[:-4] for f in os.listdir(os.path.join(IMG, "potions")) if f.endswith(".png") and f != "potion.png")
    for i, n in enumerate(potions):
        x, y = 160 + i * 280, 800
        im.alpha_composite(Image.open(os.path.join(IMG, "potions", n + ".png")).convert("RGBA").resize((150, 150), Image.LANCZOS), (x, y))
        text(im, (x + 75, y + 160), title_of(pot, n), font(BOLD, 24), CREAM, "ma", 2, glow=False)
    save_under(im, os.path.join(OUT, "showcase", "04_relics_potions.png"), 8_000_000)


GUIDE = [("BURN", "burn_power"), ("FLIGHT", "flight_power"), ("INTERCEPT", "fire_intercept_power"),
         ("SIMMER", "pilot_light_power"), ("THREAT", "threat_scanner_power")]


def wrap(s, f, width):
    out = []
    for para in s.splitlines():
        line = ""
        for w in para.split():
            t = (line + " " + w).strip()
            if f.getlength(t) > width and line: out.append(line); line = w
            else: line = t
        out.append(line)
    return out


def how_to_play():
    """Keyword glossary for the Workshop page. Text comes from the in-game tooltips (static_hover_tips.json), so they match."""
    im = backdrop(1920, 1080, 11); tips = loc("static_hover_tips.json"); body = font(BODY, 25)
    text(im, (960, 24), "HOW TO PLAY REDHAWK", font(TITLE, 104), GOLD, "ma", 5)
    d = ImageDraw.Draw(im)
    for i, (name, icon) in enumerate(GUIDE):
        col, row = i % 2, i // 2
        x, y = (70 + col * 920, 168 + row * 300) if i < 4 else (530, 768)
        d.rounded_rectangle((x, y, x + 860, y + 276), 18, fill=(20, 8, 6, 200), outline=(255, 150, 60), width=3)
        ic = Image.open(os.path.join(IMG, "powers", "big", icon + ".png")).convert("RGBA").resize((96, 96), Image.LANCZOS)
        im.alpha_composite(ic, (x + 20, y + 18))
        text(im, (x + 132, y + 30), name, font(TITLE, 58), ORANGE, stroke=4, glow=False)
        for j, ln in enumerate(wrap(tips[f"REDHAWKMOD-{name}.description"], body, 810)[:6]):
            text(im, (x + 26, y + 124 + j * 33), ln, body, CREAM, stroke=2, glow=False)
    save_under(im, os.path.join(OUT, "showcase", "12_how_to_play.png"), 8_000_000)


if __name__ == "__main__":
    os.makedirs(os.path.join(OUT, "showcase"), exist_ok=True)
    if "--guide" in sys.argv: how_to_play(); sys.exit()
    c = character(); preview(c); hero(c); builds(); gallery(); items(); how_to_play()
