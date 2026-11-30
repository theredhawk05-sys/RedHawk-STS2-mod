<!-- Discord caps messages at 2000 characters: post MESSAGE 1, then MESSAGE 2. Replace <PAGE LINK> with the GitHub Pages URL. -->

===== MESSAGE 1 =====

**How the RedHawk VFX work (the basics) 1/2** 🔥

People asked, so here's the short version. Full write-up with code + GIFs: <PAGE LINK>

**1. Effects are pre-rendered, not drawn live**
My first version drew everything in Godot's `_Draw()` with polygons. It can't do soft glow or bloom, so v2 paints every frame offline in Python (Pillow + NumPy), saves it as a sprite sheet, and the game just plays the sheet.

**2. One fixed "stage" for every effect**
All effects are made on the same 420x300 stage: RedHawk always at (110,175), enemy always at (330,175). In game that stage gets mapped onto the real positions, so one effect works in any fight.

**3. Painting with light**
Fire is drawn *additively* (colours add up like real light) on a float canvas, then bloom is blurred on top. To make that transparent, alpha = the brightest colour channel: bright core = solid, faint halo edge = fades out. Rendered at 2x and downscaled for free anti-aliasing.

**4. Each effect is a function of the frame number**
`draw(canvas, frame, layer)` with helpers like `ramp` / `env` (fade in, hold, fade out) and `ease_out`. No particle sim, so every frame is reproducible and I can re-render one card in seconds. Shared pieces: impact burst, comet trail, feather burst, claw slash, big slam text.

===== MESSAGE 2 =====

**RedHawk VFX basics 2/2**

**5. Three layers per effect**
- **Hero** sheet: pinned to RedHawk (charge-up, wings, auras). Shots follow a `Hand` marker on his palm so the fireball charges in his hand.
- **Span** sheet: stretched + rotated between RedHawk and the target (projectile flight, beams, dives).
- **Foe** sheet: pinned to the target (impacts, burning).
Frames go into a 6-column PNG per layer + a `manifest.json` (frame size, count, where it sits on the stage, px per unit).

**6. Hit frame = damage frame**
Every effect has one timing entry: total frames, hit frame, fps. The renderer uses the same frame count, and the card code does `await SpawnAndWaitForImpact(...)` then deals damage, so the number pops on the exact frame the hit lands. Melee cards delay the effect so it lands when the fist arrives.

**7. Playing it in Godot**
One `Node2D` per effect: counts frames in `_Process`, and in `_Draw` picks the grid cell and uses `DrawTextureRectRegion` with a transform from the anchor. Frees itself when done. If a sheet is missing it falls back to the old drawn effect, so nothing ever breaks a fight.

**Style rules I stick to**
- impacts are full size on frame 1 (hard-cut flash, no fade-in)
- white-hot core, colour only at the edge
- darker copy under bright shapes so it reads on any background
- every piece fades out at a different time
- nothing symmetric (seeded random angles)
- one "moment to remember" per effect
- never redraw the character, only use the real art

Art, animation and visual design are mine; Claude (AI) helped with the coding.
