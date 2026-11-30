"""RedHawk built only from the user's own sprite layers (images/character/<folder>/*.png, half of .ora pixels).
Nothing is redrawn: poses are the original layers composited at their original offsets, optionally with
individual layers swapped in from another pose, moved, rotated about a pivot, recoloured (hue shift) or hidden.

    pose("charge")                     -> full composite (RGBA, half-res, cropped to content)
    pose("fly_attack", hide={"EYE"})   -> without a layer
    pose("idle", tint={"Jacket": blue}) -> recolour a layer (keeps its shading)
"""
import colorsys, json, os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
CHAR = os.path.join(HERE, "..", "RedHawkMod", "RedHawkMod", "images", "character")
LAYOUT = json.load(open(os.path.join(HERE, "redhawk_layers.json")))
HALF = 0.5
# json key -> image folder
FOLDER = {"idle": "idle", "fly": "fly", "shoot": "attack", "fly_shoot": "fly_attack", "hurt_light": "hurt_light",
          "hurt_heavy": "hurt_heavy", "fly_hurt_1": "fly_hurt", "charge": "charge"}
# eye fitted by hand into these poses (see make_idle.EYE_FIT): the json still holds the old eye's rect
EYE_FIT = {"fly": (624, 362), "attack": (826, 220), "fly_attack": (624, 362)}


def layers(key):
    """[(id, image, (x, y) in half-res px)] back to front."""
    folder = FOLDER[key]
    out = []
    for L in LAYOUT[key]:
        p = os.path.join(CHAR, folder, L["id"] + ".png")
        if not os.path.exists(p):
            continue
        x, y = L["x"], L["y"]
        if L["name"] == "EYE" and folder in EYE_FIT:
            x, y = EYE_FIT[folder]
        out.append((L["id"], Image.open(p).convert("RGBA"), (round(x * HALF), round(y * HALF))))
    return out


def hue_shift(im, to_hue, min_sat=0.25, hue_range=(0.94, 0.08), sat_mul=1.0, val_mul=1.0):
    """Recolour only the red-ish pixels of a layer to another hue, keeping their shading (value) and line art."""
    a = np.asarray(im).astype(np.float32) / 255.0
    rgb, al = a[..., :3], a[..., 3:]
    mx, mn = rgb.max(-1), rgb.min(-1)
    v = mx; s = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    d = np.maximum(mx - mn, 1e-6)
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) / 6.0
    lo, hi = hue_range
    sel = ((h >= lo) | (h <= hi)) & (s >= min_sat)
    nh = np.full_like(h, to_hue); ns = np.clip(s * sat_mul, 0, 1); nv = np.clip(v * val_mul, 0, 1)
    i = np.floor(nh * 6).astype(int) % 6; f = nh * 6 - np.floor(nh * 6)
    p, q, t = nv * (1 - ns), nv * (1 - f * ns), nv * (1 - (1 - f) * ns)
    choose = [np.stack(c, -1) for c in ((nv, t, p), (q, nv, p), (p, nv, t), (p, q, nv), (t, p, nv), (nv, p, q))]
    new = np.zeros_like(rgb)
    for k in range(6):
        new = np.where((i == k)[..., None], choose[k], new)
    out = np.where(sel[..., None], new, rgb)
    return Image.fromarray((np.concatenate([out, al], -1) * 255 + .5).astype(np.uint8), "RGBA")


def pose(key, hide=(), only=None, tint=None, move=None, rot=None, swap=None, pad=40):
    """Composite one pose. move={id:(dx,dy)}, rot={id:(deg, (px,py) pivot in half-res canvas px)},
    tint={id or '*': fn(img)->img}, swap={id: (other_key, other_id, (dx,dy))} takes a layer from another pose."""
    ls = layers(key)
    if swap:
        other = {}
        for lid, (k2, id2, off) in swap.items():
            if k2 not in other:
                other[k2] = {i: (im, xy) for i, im, xy in layers(k2)}
            im2, xy2 = other[k2][id2]
            ls = [(i, im2, (xy2[0] + off[0], xy2[1] + off[1])) if i == lid else (i, im, xy) for i, im, xy in ls]
    W = max(xy[0] + im.width for _, im, xy in ls) + pad * 2
    H = max(xy[1] + im.height for _, im, xy in ls) + pad * 2
    can = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    boxes = {}
    for lid, im, (x, y) in ls:
        if lid in hide or (only is not None and lid not in only):
            continue
        if tint:
            fn = tint.get(lid) or tint.get("*")
            if fn:
                im = fn(im)
        x, y = x + pad, y + pad
        if move and lid in move:
            x += move[lid][0]; y += move[lid][1]
        boxes[lid] = (x, y, x + im.width, y + im.height)
        if rot and lid in rot:
            deg, (px, py) = rot[lid]
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); lay.paste(im, (x, y))
            lay = lay.rotate(deg, resample=Image.BICUBIC, center=(px + pad, py + pad))
            can.alpha_composite(lay)
            continue
        can.alpha_composite(im, (x, y))
    box = can.getchannel("A").getbbox()
    out = can.crop(box)
    # where each layer ended up, as fractions of the returned image (for anchoring effects to fists, eyes ...)
    out.info["boxes"] = {k: ((b[0] - box[0]) / out.width, (b[1] - box[1]) / out.height,
                             (b[2] - box[0]) / out.width, (b[3] - box[1]) / out.height) for k, b in boxes.items()}
    return out


if __name__ == "__main__":
    import sys
    keys = ["idle", "fly", "shoot", "fly_shoot", "charge", "hurt_light", "hurt_heavy", "fly_hurt_1"]
    ims = [pose(k) for k in keys]
    h = 420
    ims = [im.resize((int(im.width * h / im.height), h), Image.LANCZOS) for im in ims]
    sheet = Image.new("RGBA", (sum(i.width for i in ims) + 10 * len(ims), h + 20), (40, 40, 48, 255))
    x = 5
    for im in ims:
        sheet.alpha_composite(im, (x, 10)); x += im.width + 10
    sheet.save(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out", "poses.png"))
