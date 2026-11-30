"""Kouji companion art: card portrait + hover sheet (scene_art.kouji_shield), event picture, relic icon, pet sprite.
Kouji himself is never drawn: it's the user's art/kouji cut-outs, only scaled/flipped.

    python tools/kouji_art.py
"""
import os, sys
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import scene_art as S
import gen_art as G

IMG = S.ROOT
KOUJI = S.KOUJI


def fit(im, box):
    im = im.crop(im.getbbox()); k = min(box[0] / im.width, box[1] / im.height)
    return im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)


def centered(im, size):
    out = Image.new("RGBA", size, (0, 0, 0, 0)); out.alpha_composite(im, ((size[0] - im.width) // 2, (size[1] - im.height) // 2)); return out


def main():
    sys.argv = [sys.argv[0], "kouji_shield"]; S.main()                       # card portrait, big portrait, hover sheet
    ev = S.Sc(1000, 760, ss=1, seed=5); S.koujis_perch(ev)
    ev.finish().save(os.path.join(IMG, "events", "koujis_perch.png"))
    front = Image.open(os.path.join(KOUJI, "front.png")).convert("RGBA")
    big = centered(fit(front, (220, 236)), (256, 256)); big.save(os.path.join(IMG, "relics", "big", "kouji_companion.png"))
    small = centered(fit(front, (80, 86)), (94, 94)); small.save(os.path.join(IMG, "relics", "kouji_companion.png"))
    G._outline(small).save(os.path.join(IMG, "relics", "kouji_companion_outline.png"))
    os.makedirs(os.path.join(IMG, "pets"), exist_ok=True)
    side = Image.open(os.path.join(KOUJI, "side.png")).convert("RGBA").transpose(Image.FLIP_LEFT_RIGHT)  # face the enemies
    fit(side, (400, 400)).save(os.path.join(IMG, "pets", "kouji_side.png"))
    print("kouji art done")


if __name__ == "__main__":
    main()
