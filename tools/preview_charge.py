"""Renders the charge one-shot (motion in redhawk_anims.charge_cfg) to GIF + MP4 and a key-frame sheet.
The rig animates the pose in place; this preview also slides it across (like the C# ChargeDash) so the dash reads.
Usage: python tools/preview_charge.py "<charge attack .ora>"
-> art/gifs/body_charge_attack.gif/.mp4, tools/out/charge_attack_keys.png"""
import math, os, shutil, subprocess, sys
from PIL import Image, ImageDraw
import redhawk_anims as A
from preview_attack import layers, frame

HERE = os.path.dirname(os.path.abspath(__file__))
GIFS = os.path.join(HERE, "..", "art", "gifs")
OUT = os.path.join(HERE, "out")
HOLD = 10
DASH = 700          # .ora px travelled to the target in the preview
TAIL = 0.35         # seconds after the anim for the trip home (the game tween runs about this long)


def dash_x(t):
    """Same shape as C# ChargeRules.Offset: out on an ease, hold at the target, back on an ease."""
    out0, hit, back0, end = 0.1, A.CONTACT, A.CONTACT + 0.2, A.CHARGE + TAIL - 0.1
    if t < out0: return 0
    if t < hit: u = (t - out0) / (hit - out0); return DASH * (1 - (1 - u) ** 3)
    if t < back0: return DASH
    if t < end: u = (t - back0) / (end - back0); return DASH * (1 - u * u * (3 - 2 * u))
    return 0


def main(ora):
    os.makedirs(GIFS, exist_ok=True); os.makedirs(OUT, exist_ok=True)
    size, ls = layers(ora)
    names = {l[0] for l in ls}
    n = round((A.CHARGE + TAIL) * A.FPS) + 1
    W = size[0] + DASH + 240
    frames = []
    for f in range(n):
        t = f / A.FPS
        im = frame(size, ls, A.charge_cfg, min(t, A.CHARGE)).convert("RGB")
        bg = Image.new("RGB", (W, im.height), "white")
        d = ImageDraw.Draw(bg)
        tx = size[0] + DASH - 80          # where the fist lands: a target marker
        d.rectangle((tx, 380, tx + 30, 700), outline=(180, 180, 180), width=4)
        bg.paste(im, (int(dash_x(t)), 0))
        frames.append(bg)
    small = [f.resize((f.width // 3, f.height // 3), Image.LANCZOS) for f in frames]
    small = [small[0]] * HOLD + small
    gif = os.path.join(GIFS, "body_charge_attack.gif")
    small[0].save(gif, save_all=True, append_images=small[1:], duration=1000 // A.FPS, loop=0)
    row = []
    for k in sorted({0, 3, 6, 8, 9, 11, 14, 18, 24, n - 1}):
        im = frames[k].resize((frames[k].width // 6, frames[k].height // 6), Image.LANCZOS)
        ImageDraw.Draw(im).text((6, 6), f"f{k} {k / A.FPS:.2f}s", fill="black")
        row.append(im)
    sheet = Image.new("RGB", (row[0].width * 2, row[0].height * math.ceil(len(row) / 2)), "white")
    for i, im in enumerate(row): sheet.paste(im, ((i % 2) * im.width, (i // 2) * im.height))
    sheet.save(os.path.join(OUT, "charge_attack_keys.png"))
    if shutil.which("ffmpeg"):
        tmp = os.path.join(OUT, "charge_frames"); os.makedirs(tmp, exist_ok=True)
        for i, f in enumerate(([frames[0]] * HOLD + frames) * 3):
            f.save(os.path.join(tmp, f"{i:04d}.png"))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(A.FPS), "-i", os.path.join(tmp, "%04d.png"),
                        "-vf", "scale=trunc(iw/4)*2:trunc(ih/4)*2", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                        os.path.join(GIFS, "body_charge_attack.mp4")], check=True)
        shutil.rmtree(tmp)
    print("layers without a match (ignored):", [k for k in A.charge_cfg(0)[0] if k not in names])
    print("layers not moved:", sorted(names - set(A.charge_cfg(0)[0])))
    print("wrote", gif)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
