"""RedHawk's death, after the VTuber one: catches fire, chars, burns away from the top to a smouldering ash pile.
"revive" plays it backwards in a burst of flame and hands over to "idle". Pure Godot data (shader, particles,
AnimationPlayer tracks) used by make_idle.py; no game code involved."""

FPS = 30
DIE, REVIVE = 3.6, 2.0
HALF = 0.5
ASH_TEXTURE = "res://RedHawkMod/images/character/ash_pile.png"  # the user's VTuber ash pile (276x94)
ASH_W, ASH_H, ASH_SCALE, ASH_X = 276, 94, 0.8, 10.0
# burn line in rig pixels (half .ora space): fully above the art at burn=0, fully below it at burn=1
LINE_TOP, LINE_BOTTOM = -40.0, 620.0

SHADER = """shader_type canvas_item;
uniform vec2 offset;            // this sprite's top-left inside the rig
uniform float burn = 0.0;       // 0 whole .. 1 burnt away (top to bottom)
uniform float charred = 0.0;    // 0 normal .. 1 blackened
varying vec2 rig_pos;
float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p) {
	vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
void vertex() { rig_pos = VERTEX + offset; }
void fragment() {
	float grey = dot(COLOR.rgb, vec3(0.3, 0.59, 0.11));
	COLOR.rgb = mix(COLOR.rgb, vec3(grey) * vec3(0.30, 0.22, 0.18), charred);
	if (burn > 0.001) {
		float line = mix(LINE_TOP, LINE_BOTTOM, burn);
		float d = rig_pos.y - line + (noise(rig_pos / 14.0) - 0.5) * 30.0 + (noise(rig_pos / 4.0) - 0.5) * 8.0;
		if (d < 0.0) COLOR.a = 0.0;
		else if (d < 16.0) COLOR.rgb = mix(vec3(1.0, 0.85, 0.35), vec3(0.85, 0.2, 0.03), d / 16.0);
	}
}
""".replace("LINE_TOP", str(LINE_TOP)).replace("LINE_BOTTOM", str(LINE_BOTTOM))


def ease(a, b, t):
    k = min(1.0, max(0.0, (t - a) / (b - a)))
    return k * k * (3 - 2 * k)


def die_state(t):
    return {"charred": ease(0.1, 1.4, t), "burn": ease(1.3, 3.1, t), "ash": ease(1.4, 3.1, t),
            "shake": 3.0 * ease(0.0, 1.0, t) * (1 - ease(2.6, 3.1, t)),
            "Fire": t < 2.4, "BurnLine": 1.1 <= t < 3.0, "Smoke": t >= 1.2, "Embers": True}


def revive_state(t):
    return {"charred": 1 - ease(0.5, 1.8, t), "burn": 1 - ease(0.2, 1.5, t), "ash": 1 - ease(0.2, 1.5, t), "shake": 0.0,
            "Fire": t < 1.3, "BurnLine": t < 1.5, "Smoke": t < 0.4, "Embers": t < 1.5}


# name: (amount, lifetime, half extents, position, velocity, size, upward pull, additive, colour stops)
EMITTERS = {
    "Fire": (130, 0.7, (95, 110), (15, -130), (40, 110), (0.4, 1.0), -260, True,
             [(0, (1, .82, .35, .8)), (.35, (1, .45, .08, .65)), (.75, (.8, .16, .04, .35)), (1, (.4, .05, .02, 0))]),
    "BurnLine": (120, 0.55, (120, 8), (10, -280), (30, 100), (0.3, 0.85), -240, True,
                 [(0, (1, .9, .5, .9)), (.4, (1, .5, .08, .7)), (1, (.6, .08, .02, 0))]),
    "Smoke": (22, 1.8, (80, 8), (10, -30), (15, 40), (0.6, 1.5), -45, False,
              [(0, (.25, .22, .2, 0)), (.2, (.3, .27, .25, .55)), (1, (.45, .43, .42, 0))]),
    "Embers": (28, 1.4, (85, 14), (10, -35), (15, 60), (0.07, 0.16), -35, True,
               [(0, (1, .8, .3, 1)), (.6, (1, .4, .05, .9)), (1, (.7, .1, .02, 0))]),
}


def _floats(values): return ", ".join(f"{v:g}" for v in values)


def subresources(ground_layers):
    """Shader, per-sprite materials, particle texture, blend mode and gradients."""
    code = SHADER.replace('"', '\\"')
    out = [f'[sub_resource type="Shader" id="Shader_burn"]\ncode = "{code}"']
    for L in ground_layers:
        out.append(f'[sub_resource type="ShaderMaterial" id="Mat_{L["id"]}"]\nresource_local_to_scene = true\n'
                   f'shader = SubResource("Shader_burn")\nshader_parameter/offset = Vector2({L["x"] * HALF:g}, {L["y"] * HALF:g})\n'
                   'shader_parameter/burn = 0.0\nshader_parameter/charred = 0.0')
    out.append('[sub_resource type="Gradient" id="Gradient_dot"]\noffsets = PackedFloat32Array(0, 0.5, 1)\n'
               'colors = PackedColorArray(1, 1, 1, 1, 1, 1, 1, 0.55, 1, 1, 1, 0)')
    out.append('[sub_resource type="GradientTexture2D" id="Texture_dot"]\ngradient = SubResource("Gradient_dot")\n'
               'width = 48\nheight = 48\nfill = 1\nfill_from = Vector2(0.5, 0.5)\nfill_to = Vector2(1, 0.5)')
    # tall narrow glow and a shrinking size curve: flames read as tongues, not balls
    out.append('[sub_resource type="GradientTexture2D" id="Texture_flame"]\ngradient = SubResource("Gradient_dot")\n'
               'width = 34\nheight = 70\nfill = 1\nfill_from = Vector2(0.5, 0.5)\nfill_to = Vector2(1, 0.5)')
    out.append('[sub_resource type="Curve" id="Curve_shrink"]\n'
               '_data = [Vector2(0, 1), 0.0, 0.0, 0, 0, Vector2(1, 0.15), 0.0, 0.0, 0, 0]\npoint_count = 2')
    out.append('[sub_resource type="CanvasItemMaterial" id="Additive"]\nblend_mode = 1')
    for name, spec in EMITTERS.items():
        stops = spec[-1]
        out.append(f'[sub_resource type="Gradient" id="Gradient_{name}"]\noffsets = PackedFloat32Array({_floats(s[0] for s in stops)})\n'
                   f'colors = PackedColorArray({_floats(c for s in stops for c in s[1])})')
    return out


def nodes():
    """Effect nodes under a "Death" node in scene coordinates (feet at the origin)."""
    out = ['[node name="Death" type="Node2D" parent="."]',
           '[node name="AshPile" type="Sprite2D" parent="Death"]\nvisible = false\n'
           f'position = Vector2({ASH_X:g}, 0)\nscale = Vector2({ASH_SCALE}, 0)\ntexture = ExtResource("ash")']
    for name, (amount, life, ext, pos, vel, size, pull, additive, _) in EMITTERS.items():
        node = [f'[node name="{name}" type="CPUParticles2D" parent="Death"]']
        if additive:
            node.append('material = SubResource("Additive")')
        node += [f'position = Vector2({pos[0]}, {pos[1]})', 'emitting = false', f'amount = {amount}', f'lifetime = {life}',
                 'local_coords = true', f'texture = SubResource("Texture_{"flame" if name in ("Fire", "BurnLine") else "dot"}")', 'emission_shape = 3',
                 f'emission_rect_extents = Vector2({ext[0]}, {ext[1]})', 'direction = Vector2(0, -1)', 'spread = 25.0',
                 f'gravity = Vector2(0, {pull})', f'initial_velocity_min = {vel[0]}.0', f'initial_velocity_max = {vel[1]}.0',
                 f'scale_amount_min = {size[0]}', f'scale_amount_max = {size[1]}', f'color_ramp = SubResource("Gradient_{name}")']
        if name in ("Fire", "BurnLine"):
            node.append('scale_amount_curve = SubResource("Curve_shrink")')
        out.append("\n".join(node))
    return out


def _bool(v): return "true" if v else "false"


def reset_tracks(ground_layers, add):
    """Single keys that undo every death effect; part of "idle" and "fly"."""
    for L in ground_layers:
        for param in ("burn", "charred"):
            add(f"Visuals/Ground/{L['id']}:material:shader_parameter/{param}", [0.0], ["0.0"], True)
    add("Death/AshPile:visible", [0.0], ["false"], True)
    for name in EMITTERS:
        add(f"Death/{name}:emitting", [0.0], ["false"], True)


def tracks(ground_layers, state, length, add, visuals_y, game_scale):
    """Keyframes for "die" or "revive". The rig holds the original art pose (eyes closed) while it burns."""
    n = round(length * FPS)
    times = [i / FPS for i in range(n + 1)]
    frames = [state(t) for t in times]
    add("Visuals/Ground:visible", [0.0], ["true"], True)
    add("Visuals/Fly:visible", [0.0], ["false"], True)
    for L in ground_layers:
        path = f"Visuals/Ground/{L['id']}"
        add(f"{path}:position", [0.0], [f"Vector2({L['x'] * HALF:.3f}, {L['y'] * HALF:.3f})"])
        add(f"{path}:rotation", [0.0], ["0.0"])
        add(f"{path}:scale", [0.0], ["Vector2(1, 1)"])
        add(f"{path}:skew", [0.0], ["0.0"])
        if L["name"] == "EYE":
            add(f"{path}:visible", [0.0], ["false"], True)
        for param in ("burn", "charred"):
            add(f"{path}:material:shader_parameter/{param}", times, [f"{f[param]:.4f}" for f in frames])
    add("Visuals/Ground:position", times,
        [f"Vector2({f['shake'] * (1 if i % 2 else -1):.3f}, 0)" for i, f in enumerate(frames)])
    add("Death/AshPile:visible", times, [_bool(f["ash"] > 0.01) for f in frames], True)
    add("Death/AshPile:scale", times, [f"Vector2({ASH_SCALE * (0.55 + 0.45 * f['ash']):.4f}, {ASH_SCALE * f['ash']:.4f})" for f in frames])
    # centred sprite: keep its bottom on the ground while it grows
    add("Death/AshPile:position", times, [f"Vector2({ASH_X:g}, {6 - ASH_H * ASH_SCALE * f['ash'] / 2:.3f})" for f in frames])
    add("Death/BurnLine:position", times,
        [f"Vector2(10, {min(-20.0, visuals_y + game_scale * (LINE_TOP + (LINE_BOTTOM - LINE_TOP) * f['burn'])):.3f})" for f in frames])
    for name in EMITTERS:
        values = [_bool(f[name]) for f in frames]
        keys = [i for i in range(len(values)) if i == 0 or values[i] != values[i - 1]]
        add(f"Death/{name}:emitting", [times[i] for i in keys], [values[i] for i in keys], True)
