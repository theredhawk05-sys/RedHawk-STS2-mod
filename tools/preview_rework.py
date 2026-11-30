"""Contact sheets for the visual rework: card art PNG, hover-loop GIF grid, battle VFX GIF grid (labelled with card names).

    python tools/preview_rework.py [out_dir]            # default tools/out/rework
    python tools/preview_rework.py --batch1 [out_dir]   # only scene_art.BATCH1
    python tools/preview_rework.py --batch2 [out_dir]   # only scene_art.BATCH2
    python tools/preview_rework.py --batch3 [out_dir]   # only scene_art.BATCH3
    python tools/preview_rework.py --batch4 [out_dir]   # only scene_art.BATCH4
"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import scene_art, vfx_sheets

MOD = os.path.join(HERE, "..", "RedHawkMod", "RedHawkMod")
LOC = json.loads(open(os.path.join(MOD, "localization", "eng", "cards.json"), encoding="utf-8").read(), strict=False)
FONT = ImageFont.truetype("C:/Windows/Fonts/impact.ttf", 22)


def title(name):
    return LOC.get(f"REDHAWKMOD-{name.upper()}.title", name)


def label(im, txt):
    d = ImageDraw.Draw(im)
    d.rectangle([0, im.height - 30, im.width, im.height], fill=(10, 8, 10))
    d.text((8, im.height - 28), txt, font=FONT, fill=(255, 236, 210))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    batch = next((b for b in ("batch1", "batch2", "batch3", "batch4") if "--" + b in sys.argv), None)
    out = args[0] if args else os.path.join(HERE, "out", "rework_" + batch if batch else "rework")
    os.makedirs(out, exist_ok=True)
    names = list(getattr(scene_art, batch.upper())) if batch else list(scene_art.CARDS)
    fx_names = [n for n in vfx_sheets.EFFECTS if n in names]
    cols, W, H = 4, 500, 380
    rows = (len(names) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * W, rows * (H + 30)), (16, 14, 16))
    for i, n in enumerate(names):
        t = Image.open(os.path.join(MOD, "images", "card_portraits", "big", n + ".png")).convert("RGB").resize((W, H), Image.LANCZOS)
        tile = Image.new("RGB", (W, H + 30)); tile.paste(t); label(tile, title(n))
        sheet.paste(tile, ((i % cols) * W, (i // cols) * (H + 30)))
    sheet.save(os.path.join(out, "card_art.png"))

    # hover loops (12 frames each)
    w, h = 250, 190
    frames = []
    for f in range(scene_art.FRAMES):
        g = Image.new("RGB", (cols * w, rows * (h + 30)), (16, 14, 16))
        for i, n in enumerate(names):
            sh = Image.open(os.path.join(MOD, "images", "card_anim", n + ".png")).convert("RGB")
            tile = Image.new("RGB", (w, h + 30)); tile.paste(sh.crop((0, f * h, w, (f + 1) * h))); label(tile, title(n))
            g.paste(tile, ((i % cols) * w, (i // cols) * (h + 30)))
        frames.append(g)
    frames[0].save(os.path.join(out, "card_hover.gif"), save_all=True, append_images=frames[1:], duration=100, loop=0)

    # battle VFX: every effect looped side by side (shorter ones hold their last frame)
    gifs = {}
    for n in fx_names:
        g = Image.open(os.path.join(HERE, "out", "vfx", n + ".gif"))
        fr = []
        for k in range(g.n_frames):
            g.seek(k); fr.append(g.convert("RGB").resize((420, 300), Image.LANCZOS))
        gifs[n] = fr
    n_max = max(len(v) for v in gifs.values())
    W2, H2 = 420, 330
    out_frames = []
    for k in range(n_max):
        g = Image.new("RGB", (cols * W2, rows * H2), (16, 14, 16))
        for i, n in enumerate(fx_names):
            fr = gifs[n][min(k, len(gifs[n]) - 1)]
            tile = Image.new("RGB", (W2, H2)); tile.paste(fr); label(tile, title(n))
            g.paste(tile, ((i % cols) * W2, (i // cols) * H2))
        out_frames.append(g.resize((g.width * 3 // 4, g.height * 3 // 4), Image.LANCZOS))
    out_frames[0].save(os.path.join(out, "battle_vfx.gif"), save_all=True, append_images=out_frames[1:], duration=42, loop=0)
    print(out)


if __name__ == "__main__":
    main()
