"""Renders the hurt one-shots (motion in redhawk_anims.py) to GIF + MP4 and a key-frame sheet.
Usage: python tools/preview_hurt.py light "<light damage .ora>"
       python tools/preview_hurt.py heavy "<hurt .ora>"
       python tools/preview_hurt.py fly "<fly light hit .ora>"     (all 4 strengths side by side, weakest left)
-> art/gifs/body_<name>.gif/.mp4, tools/out/<name>_keys.png"""
import os, shutil, subprocess, sys
from PIL import Image, ImageDraw
import redhawk_anims as A
from preview_attack import layers, frame

HERE = os.path.dirname(os.path.abspath(__file__))
GIFS = os.path.join(HERE, "..", "art", "gifs")
OUT = os.path.join(HERE, "out")
HOLD = 12   # rest on the pose before replaying so the loop reads as one hit

ANIMS = {"light": ([A.hurt_light_cfg], A.HURT_LIGHT, "light_damage"),
         "heavy": ([A.hurt_heavy_cfg], A.HURT_HEAVY, "heavy_damage"),
         "fly": ([A.fly_hurt_cfg(s) for s in A.FLY_HURT_STRENGTH.values()], A.HURT_FLY, "fly_damage")}


def side_by_side(ims):
    out = Image.new("RGB", (sum(i.width for i in ims), ims[0].height), "white")
    x = 0
    for i in ims: out.paste(i, (x, 0)); x += i.width
    return out


def main(kind, ora):
    cfgs, dur, tag = ANIMS[kind]
    os.makedirs(GIFS, exist_ok=True); os.makedirs(OUT, exist_ok=True)
    size, ls = layers(ora)
    names = {l[0] for l in ls}
    n = round(dur * A.FPS) + 1
    frames = [side_by_side([frame(size, ls, c, f / A.FPS).convert("RGB") for c in cfgs]) for f in range(n)]
    shrink = 3 if len(cfgs) == 1 else 5
    small = [f.resize((f.width // shrink, f.height // shrink), Image.LANCZOS) for f in frames]
    small = [small[0]] * HOLD + small
    gif = os.path.join(GIFS, f"body_{tag}.gif")
    small[0].save(gif, save_all=True, append_images=small[1:], duration=1000 // A.FPS, loop=0)
    row = []
    for k in sorted({0, 1, 2, 4, 7, 10, 13, n // 2, n - 1}):
        im = frames[k].resize((frames[k].width // (4 * len(cfgs)), frames[k].height // (4 * len(cfgs))), Image.LANCZOS)
        ImageDraw.Draw(im).text((6, 6), f"f{k} {k / A.FPS:.2f}s", fill="black")
        row.append(im)
    side_by_side(row).save(os.path.join(OUT, f"{tag}_keys.png"))
    if shutil.which("ffmpeg"):
        tmp = os.path.join(OUT, "hurt_frames"); os.makedirs(tmp, exist_ok=True)
        for i, f in enumerate(([frames[0]] * HOLD + frames) * 3):
            f.save(os.path.join(tmp, f"{i:04d}.png"))
        vf = "pad=ceil(iw/2)*2:ceil(ih/2)*2" if len(cfgs) == 1 else "scale=trunc(iw/4)*2:trunc(ih/4)*2"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(A.FPS), "-i", os.path.join(tmp, "%04d.png"),
                        "-vf", vf, "-c:v", "libx264", "-pix_fmt", "yuv420p", os.path.join(GIFS, f"body_{tag}.mp4")], check=True)
        shutil.rmtree(tmp)
    print("layers without a match (ignored):", [k for k in cfgs[0](0)[0] if k not in names])
    print("wrote", gif)


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ANIMS:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
