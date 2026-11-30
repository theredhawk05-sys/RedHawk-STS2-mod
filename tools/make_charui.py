"""RedHawk's character UI art and combat energy counter art.

Usage: python tools/make_charui.py ["<path to RedHawk STS2 idle.ora>"]

His art comes straight from the layers of the .ora: only cropped, scaled, mirrored (counter wings)
and outlined, never redrawn. The orb, flames and backgrounds are drawn here in flat cel colours.
Writes images/charui/*.png and images/charui/energy/*.png.
"""
import io, os, sys, zipfile
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image, ImageChops, ImageDraw
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "RedHawkMod", "RedHawkMod", "images", "charui")
ENERGY = os.path.join(OUT, "energy")
ORA = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/Downloads/RedHawk STS2 idle.ora")

# Palette taken from his art.
INK = (28, 10, 8, 255)
MAROON = (92, 22, 18, 255)
RED = (168, 44, 26, 255)
ORANGE = (222, 100, 28, 255)
GOLD = (245, 166, 42, 255)
PALE = (255, 220, 120, 255)

HEAD = ("Neck", "Hair", "Hair 2", "Face", "EYE", "EYEbrow", "hair 3", "hair 4", "hair 5", "cowlick")
TORSO = ("Jacket", "Zipper")
WING = ("wing 2",)
SS = 4  # supersampling for drawn shapes


def load_layers():
    z = zipfile.ZipFile(ORA)
    root = ET.fromstring(z.read("stack.xml"))
    size = (int(root.get("w")), int(root.get("h")))
    layers = []  # bottom first
    for el in reversed(list(root.iter("layer"))):
        img = Image.open(io.BytesIO(z.read(el.get("src")))).convert("RGBA")
        full = Image.new("RGBA", size)
        full.paste(img, (int(el.get("x")), int(el.get("y"))))
        layers.append((el.get("name"), full))
    return size, layers


SIZE, LAYERS = load_layers()


def compose(names=None):
    out = Image.new("RGBA", SIZE)
    for name, img in LAYERS:
        if names is None or name in names:
            out.alpha_composite(img)
    return out


def resize(img, size):
    """Resize with premultiplied alpha (no dark or light halos)."""
    return img.convert("RGBa").resize(size, Image.LANCZOS).convert("RGBA")


def fit(img, w, h):
    k = min(w / img.width, h / img.height)
    return resize(img, (max(1, round(img.width * k)), max(1, round(img.height * k))))


def dilate(alpha, r):
    """Grow an alpha mask by r px (round corners, smooth edge)."""
    big = np.array(alpha.resize((alpha.width * SS, alpha.height * SS), Image.BILINEAR))
    near = ndimage.distance_transform_edt(big <= 90) <= r * SS
    return Image.fromarray((near * 255).astype(np.uint8)).resize(alpha.size, Image.LANCZOS)


def flat(color, mask):
    im = Image.new("RGBA", mask.size, color[:3] + (255,))
    im.putalpha(mask)
    return im


def outlined(img, r, color=INK):
    out = flat(color, dilate(img.getchannel("A"), r))
    out.alpha_composite(img)
    return out


def canvas(w, h):
    im = Image.new("RGBA", (w * SS, h * SS))
    return im, ImageDraw.Draw(im)


def done(im):
    return resize(im, (im.width // SS, im.height // SS))


def polar(cx, cy, r, a):
    return (cx + r * np.cos(a), cy + r * np.sin(a))


def disc(d, cx, cy, r, fill):
    d.ellipse([(cx - r) * SS, (cy - r) * SS, (cx + r) * SS, (cy + r) * SS], fill=fill)


# ---------------------------------------------------------------- energy counter (256 px layers)
def swirl(size, base, tip, tongues, color, phase=0.0, curl=0.55):
    """A pinwheel of flame tongues around the centre (the game spins it)."""
    im, d = canvas(size, size)
    c = size / 2
    pts = []
    step = 2 * np.pi / tongues
    for i in range(tongues):
        a0 = i * step + phase
        reach = tip if i % 2 == 0 else base + (tip - base) * 0.65
        for t in np.linspace(0, 1, 14):  # rising edge sweeps forward into the tip
            pts.append(polar(c, c, base + (reach - base) * t ** 1.7, a0 + step * (t * (0.7 + curl))))
        for t in np.linspace(1, 0, 14)[1:]:  # falls back sharply
            pts.append(polar(c, c, base + (reach - base) * t ** 3.0, a0 + step * (1.0 + t * (curl - 0.3))))
    d.polygon([(x * SS, y * SS) for x, y in pts], fill=color)
    return done(im)


def layer_base():
    im, d = canvas(256, 256)
    disc(d, 128, 128, 116, INK)
    disc(d, 128, 128, 108, MAROON)
    disc(d, 128, 128, 90, (122, 28, 20, 255))
    return done(im)


def layer_rim():
    """Dark ring with eight orange feather notches, like the edge of his wings."""
    im, d = canvas(256, 256)
    disc(d, 128, 128, 119, INK)
    disc(d, 128, 128, 112, RED)
    for i in range(8):
        a = i * np.pi / 4 - np.pi / 2
        p = [polar(128, 128, 112, a - 0.26), polar(128, 128, 112, a + 0.26), polar(128, 128, 99, a + 0.05)]
        d.polygon([(x * SS, y * SS) for x, y in p], fill=ORANGE)
    disc(d, 128, 128, 99, INK)
    disc(d, 128, 128, 93, (0, 0, 0, 0))
    return done(im)


def layer_core():
    """Soft hot centre; kept dim enough for the cream number to read on top."""
    y, x = np.mgrid[0:256, 0:256]
    r = np.hypot(x - 128, y - 134) / 66
    a = np.clip(1 - r, 0, 1) ** 0.8 * 175
    rgb = np.dstack([np.full_like(r, 150), np.full_like(r, 40), np.full_like(r, 14)])
    return Image.fromarray(np.dstack([rgb, a]).astype(np.uint8))


def flame_crown():
    """Flames rising off the top of the orb (384 px square, orb centre in the middle)."""
    im, d = canvas(384, 384)

    def tongue(x, base_y, w, h, lean, color):
        left, right = [], []
        for t in np.linspace(0, 1, 24):
            half = w / 2 * (1 - t) ** 0.9 * (1 + 0.35 * np.sin(t * np.pi))
            cx = x + lean * t ** 2 + 7 * np.sin(t * 5.2) * t * (1 - t) * 2
            left.append((cx - half, base_y - h * t))
            right.append((cx + half, base_y - h * t))
        d.polygon([(px * SS, py * SS) for px, py in left + right[::-1]], fill=color)
        disc(d, x, base_y, w / 2, color)  # rounded foot

    # (x, base y, width, height, lean)
    spec = [(128, 160, 44, 88, -34), (150, 136, 58, 112, -20), (192, 122, 72, 118, 6),
            (234, 136, 58, 106, 22), (256, 160, 44, 84, 36)]
    for x, by, w, h, lean in spec:
        tongue(x, by, w, h, lean, RED)
    for x, by, w, h, lean in spec:
        tongue(x, by + 4, w * 0.66, h * 0.76, lean * 0.7, ORANGE)
    for x, by, w, h, lean in spec:
        tongue(x, by + 8, w * 0.36, h * 0.5, lean * 0.45, GOLD)
    disc(d, 192, 192, 76, RED)  # joins the tongues behind the orb
    glow = np.zeros((384, 384, 4), np.uint8)
    y, x = np.mgrid[0:384, 0:384]
    r = np.hypot(x - 192, y - 186) / 186
    glow[..., :3] = ORANGE[:3]
    glow[..., 3] = (np.clip(1 - r, 0, 1) ** 1.3 * 255).astype(np.uint8)
    out = Image.fromarray(glow)
    out.alpha_composite(done(im))
    return out


def wing_pair():
    """His big wing, mirrored into a pair around the orb (512x384, orb centre at (256, 240))."""
    wing = compose(WING)
    wing = wing.crop(wing.getbbox())
    wing = fit(wing, 232, 270)
    wing = outlined(wing_pad(wing, 4), 2)
    # The inner (right) side of the left wing tucks behind the orb.
    out = Image.new("RGBA", (512, 384))
    x = 256 + 6 - wing.width
    y = 240 - round(wing.height * 0.62)
    out.alpha_composite(wing, (x, max(0, y)))
    out.alpha_composite(wing.transpose(Image.FLIP_LEFT_RIGHT), (512 - x - wing.width, max(0, y)))
    return out


def wing_pad(img, p):
    out = Image.new("RGBA", (img.width + 2 * p, img.height + 2 * p))
    out.alpha_composite(img, (p, p))
    return out


def ember(size=32):
    y, x = np.mgrid[0:size, 0:size]
    c = (size - 1) / 2
    r = np.hypot((x - c) * 1.35, y - c) / c
    a = np.clip((1 - r) * 2.2, 0, 1) * 255
    g = 150 + 100 * np.clip(1 - r * 1.8, 0, 1)
    rgb = np.dstack([np.full_like(r, 255), g, 60 * np.ones_like(r)])
    return Image.fromarray(np.dstack([rgb, a]).astype(np.uint8))


def make_energy():
    os.makedirs(ENERGY, exist_ok=True)
    layers = {
        "orb_layer_1": layer_base(),
        "orb_layer_2": swirl(256, 66, 96, 9, RED),
        "orb_layer_3": swirl(256, 46, 74, 7, (210, 84, 22, 255), phase=0.4),
        "orb_layer_4": layer_core(),
        "orb_layer_5": layer_rim(),
        "flames": flame_crown(),
        "wings": wing_pair(),
        "ember": ember(),
    }
    for name, im in layers.items():
        im.save(os.path.join(ENERGY, name + ".png"))

    orb = Image.new("RGBA", (256, 256))
    for i in range(1, 6):
        orb.alpha_composite(layers[f"orb_layer_{i}"])
    orb = orb.crop((8, 8, 248, 248))

    # Card-cost orb (74) and in-text orb (24): the counter's orb, with a flame in the middle so it reads small.
    big = orb.copy()
    big.alpha_composite(swirl(240, 30, 60, 5, ORANGE, phase=-0.3))
    resize(big, (74, 74)).save(os.path.join(OUT, "big_energy.png"))
    im, d = canvas(24, 24)
    disc(d, 12, 12, 11.6, INK)
    disc(d, 12, 12, 10.2, RED)
    d.polygon([(x * SS, y * SS) for x, y in
               [(13, 3.5), (15.5, 8), (17.5, 9), (18.3, 14), (15.5, 18.6), (12, 19.8), (8, 18.4), (5.8, 14.5),
                (6.8, 10), (9, 12), (9.8, 7.5)]], fill=ORANGE)
    d.polygon([(x * SS, y * SS) for x, y in
               [(12.6, 9), (15.3, 14), (14.5, 17), (12, 18.3), (9.5, 17), (9, 14.5), (11, 12.8)]], fill=PALE)
    done(im).save(os.path.join(OUT, "text_energy.png"))


# ---------------------------------------------------------------- character UI
def head_crop():
    """Head and collar, square, cut from the neck, face, hair and jacket layers."""
    art = compose(HEAD + TORSO)
    x0, y0, x1, _ = compose(HEAD).getbbox()
    side = round((x1 - x0) * 1.12)
    cx = (x0 + x1) // 2
    top = y0 - round(side * 0.02)
    return art.crop((cx - side // 2, top, cx - side // 2 + side, top + side))


def fade_bottom(img, start):
    """Round off the lower edge so the jacket does not end in a straight cut."""
    w, h = img.size
    m = Image.new("L", (w * SS, h * SS), 0)
    d = ImageDraw.Draw(m)
    d.rectangle([0, 0, w * SS, h * start * SS], fill=255)
    d.ellipse([0, (2 * start - 1) * h * SS, w * SS, h * SS], fill=255)
    out = img.copy()
    out.putalpha(ImageChops.multiply(img.getchannel("A"), m.resize((w, h), Image.LANCZOS)))
    return out


def make_icon():
    head = fade_bottom(resize(head_crop(), (116, 116)), 0.72)
    art = Image.new("RGBA", (128, 128))
    art.alpha_composite(head, (6, 6))
    art = art.transpose(Image.FLIP_LEFT_RIGHT)   # the icon faces left in game
    outlined(art, 3).save(os.path.join(OUT, "character_icon_redhawk.png"))
    mask = dilate(art.getchannel("A"), 6)
    flat((255, 255, 255, 255), mask).save(os.path.join(OUT, "character_icon_redhawk_outline.png"))


def make_map_marker():
    """A downward pin in the top-middle of the 128 canvas (where the game's 49x64 markers sit), his wings behind."""
    im, d = canvas(128, 128)
    for grow, color in ((0, INK), (-3, ORANGE), (-5.5, MAROON)):
        r = 24 + grow
        disc(d, 64, 28, r, color)
        tip = 63 + grow * 1.6
        d.polygon([(x * SS, y * SS) for x, y in
                   [(64 - r * 0.84, 28 + r * 0.54), (64 + r * 0.84, 28 + r * 0.54), (64, tip)]], fill=color)
    pin = done(im)
    wings = wing_pair()
    wings = fit(wings.crop(wings.getbbox()), 100, 60)
    out = Image.new("RGBA", (128, 128))
    out.alpha_composite(wings, (64 - wings.width // 2, 2))
    out.alpha_composite(pin)
    head = compose(HEAD)
    head = outlined(wing_pad(fit(head.crop(head.getbbox()), 38, 42), 2), 1)
    out.alpha_composite(head, (64 - head.width // 2, 28 - head.height // 2))
    out.save(os.path.join(OUT, "map_marker_redhawk.png"))


# Character-select card crop in .ora px (132:195): head, raised fist, wing behind.
CARD = (648, 52, 998, 569)


def card_background(w, h):
    y, x = np.mgrid[0:h, 0:w]
    r = np.clip(np.hypot(x - w * 0.42, y - h * 0.34) / (h * 0.75), 0, 1)[..., None]
    rgb = np.array(ORANGE[:3]) * (1 - r) + np.array((74, 14, 12)) * r
    bg = Image.fromarray(rgb.astype(np.uint8)).convert("RGBA")
    im, d = canvas(w, h)
    for i in range(14):  # flat sun rays
        a = i * 2 * np.pi / 14
        p = [(w * 0.42, h * 0.34), polar(w * 0.42, h * 0.34, h, a), polar(w * 0.42, h * 0.34, h, a + 0.16)]
        d.polygon([(px * SS, py * SS) for px, py in p], fill=(255, 190, 70, 38))
    bg.alpha_composite(done(im))
    return bg


def make_select_cards():
    w, h = CARD[2] - CARD[0], CARD[3] - CARD[1]
    art = compose().crop(CARD)
    card = card_background(w, h)
    card.alpha_composite(flat(INK, dilate(resize(art, (w // 2, h // 2)).getchannel("A"), 3).resize((w, h), Image.LANCZOS)))
    card.alpha_composite(art)
    resize(card, (132, 195)).save(os.path.join(OUT, "char_select_redhawk.png"))
    card.save(os.path.join(HERE, "..", "art", "profile_card_preview.png"))
    # Locked: black silhouette on grey, as the game's own locked characters.
    locked = Image.new("RGBA", (w, h), (66, 66, 66, 255))
    locked.alpha_composite(flat((0, 0, 0, 255), art.getchannel("A")))
    resize(locked, (132, 195)).save(os.path.join(OUT, "char_select_redhawk_locked.png"))


if __name__ == "__main__":
    make_energy()
    make_icon()
    make_map_marker()
    make_select_cards()
    print("wrote", os.path.normpath(OUT))
