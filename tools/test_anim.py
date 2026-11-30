"""Requirements for the hover card-art animation (run: python tools/test_anim.py).
1. Frame 0 is the static art (no redraw: the animation only moves the original layers).
2. The motion is real but subtle (not a still, not a wobble of the whole picture).
3. The loop closes: the step from the last frame back to frame 0 is no bigger than a normal step.
4. Output is the game's small portrait size, with the same alpha as the static art.
"""
import os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import anim_art
import gen_art

SAMPLES = ["fireball", "flame_shield", "ignite", "phoenix_rebirth", "hawks_eye", "cinder_aura", "wingspan", "five_hours"]
F = 12


def diff(a, b):
    return float(np.abs(np.asarray(a.convert("RGBA"), np.float32) - np.asarray(b.convert("RGBA"), np.float32)).mean())


def main():
    bad = []
    for name in SAMPLES:
        static = gen_art.make_card(name, 250, 190)
        frames = anim_art.render_frames(name, F)
        assert len(frames) == F, (name, len(frames))
        assert all(f.size == (250, 190) for f in frames), name
        d0 = diff(frames[0], static)
        if d0 > 1.0: bad.append(f"{name}: frame 0 differs from static art by {d0:.2f}")
        moves = [diff(frames[i], frames[0]) for i in range(F)]
        if max(moves) < 0.4: bad.append(f"{name}: barely moves (max {max(moves):.2f})")
        if max(moves) > 14: bad.append(f"{name}: moves too much (max {max(moves):.2f})")
        steps = [diff(frames[i], frames[(i + 1) % F]) for i in range(F)]
        if steps[-1] > max(steps[:-1]) * 1.5 + 0.2: bad.append(f"{name}: loop seam {steps[-1]:.2f} vs steps max {max(steps[:-1]):.2f}")
        print(f"{name:16s} f0diff={d0:.2f} maxmove={max(moves):.2f} seam={steps[-1]:.2f} maxstep={max(steps[:-1]):.2f}")
    if bad:
        print("\nFAIL"); [print(" -", b) for b in bad]; sys.exit(1)
    print("\nOK")


if __name__ == "__main__":
    main()
