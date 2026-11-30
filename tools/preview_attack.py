"""Renders the attack animations from the .ora layers + redhawk_anims motion to GIFs and a key-frame sheet.
Usage: python tools/preview_attack.py "<attack .ora>" "<fly attack .ora>"   -> art/gifs/body_attack.gif, body_fly_attack.gif, tools/out/attack_keys.png"""
import io, os, sys, zipfile
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image, ImageDraw
import redhawk_anims as A

HERE = os.path.dirname(os.path.abspath(__file__))
GIFS = os.path.join(HERE, "..", "art", "gifs")
OUT = os.path.join(HERE, "out")


def layers(ora):
    """Back to front, with the same duplicate-name rule as make_idle.load_layers."""
    z = zipfile.ZipFile(ora)
    root = ET.fromstring(z.read("stack.xml"))
    out, seen = [], {}
    for l in root.iter("layer"):
        if l.get("visibility") == "hidden":
            continue
        name = l.get("name")
        seen[name] = seen.get(name, 0) + 1
        if seen[name] > 1:
            name = f"{name} ({seen[name]})"
        out.append((name, int(l.get("x")), int(l.get("y")), Image.open(io.BytesIO(z.read(l.get("src")))).convert("RGBA")))
    return (int(root.get("w")), int(root.get("h"))), out[::-1]


def frame(size, ls, cfg, t, pad=120, bg=(255, 255, 255, 255)):
    W, H = size[0] + 2 * pad, size[1] + 2 * pad
    canvas = Image.new("RGBA", (W, H), bg)
    mats, hidden = cfg(t)
    for name, x, y, im in ls:
        if name in hidden:
            continue
        M = A.M_tr(pad, pad) @ mats.get(name, np.eye(3)) @ A.M_tr(x, y)   # layer pixel -> canvas pixel
        inv = np.linalg.inv(M)
        layer = im.transform((W, H), Image.AFFINE, tuple(inv[:2].flatten()), resample=Image.BICUBIC)
        canvas.alpha_composite(layer)
    return canvas


def main(attack_ora, fly_ora):
    os.makedirs(GIFS, exist_ok=True); os.makedirs(OUT, exist_ok=True)
    n = round(A.ATK * A.FPS) + 1
    keys = [0, 2, 4, 5, 8, 12, 18, n - 1]
    sheet_rows = []
    for name, ora, cfg in (("shoot", attack_ora, A.attack_cfg), ("fly_shoot", fly_ora, A.fly_attack_cfg)):
        size, ls = layers(ora)
        frames = [frame(size, ls, cfg, f / A.FPS) for f in range(n)]
        # hold the drawn pose a moment before replaying so the loop reads as one attack
        small = [f.convert("RGB").resize((f.width // 3, f.height // 3), Image.LANCZOS) for f in frames]
        small = [small[0]] * 10 + small
        small[0].save(os.path.join(GIFS, "body_" + name.replace("shoot", "attack") + ".gif"), save_all=True, append_images=small[1:], duration=1000 // A.FPS, loop=0)
        row = []
        for k in keys:
            im = frames[k].convert("RGB").resize((frames[k].width // 4, frames[k].height // 4), Image.LANCZOS)
            ImageDraw.Draw(im).text((6, 6), f"{name} f{k} {k / A.FPS:.2f}s", fill="black")
            row.append(im)
        sheet_rows.append(row)
    w = max(sum(im.width for im in r) for r in sheet_rows)
    sheet = Image.new("RGB", (w, sum(r[0].height for r in sheet_rows)), "white")
    y = 0
    for r in sheet_rows:
        x = 0
        for im in r:
            sheet.paste(im, (x, y)); x += im.width
        y += r[0].height
    sheet.save(os.path.join(OUT, "attack_keys.png"))
    print("wrote art/gifs/body_attack.gif, art/gifs/body_fly_attack.gif, tools/out/attack_keys.png")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
