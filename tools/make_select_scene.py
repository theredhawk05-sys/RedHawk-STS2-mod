"""Writes scenes/char_select/char_select_bg_redhawk.tscn: burning-city layers, embers, the charging fireball,
and RedHawk as a rig of his own .ora layers (wings flap, hair sways, body breathes, he blinks).
Called by make_select_bg.py; pivots are the fly-attack ones from redhawk_anims.fly_attack_cfg (.ora px)."""
import math, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCENE = os.path.join(ROOT, "RedHawkMod", "RedHawkMod", "scenes", "char_select", "char_select_bg_redhawk.tscn")
IMG = "res://RedHawkMod/images/char_select/"
W, H, LEN, STEP = 1920, 1080, 6.0, 0.125
TAU = 2 * math.pi
HEAD = ["Hair", "Hair 2", "Face", "EYE", "EYEbrow", "hair 3", "hair 4", "hair 5", "cowlick"]
PIVOT = {"wing 2": (548, 478), "Wing 1": (680, 470), "Paint Layer 6 (2)": (665, 490), "Pants": (612, 695),
         "Paint Layer 6": (674, 523), "Arm 1": (505, 495),
         "Hair": (590, 340), "Hair 2": (640, 300), "hair 3": (620, 360), "hair 4": (600, 330), "hair 5": (620, 320), "cowlick": (650, 300)}
BODY_PIVOT, HEAD_PIVOT = (610, 700), (625, 445)
HAIR_AMP = {"Hair": 2.0, "Hair 2": 3.5, "hair 3": 4.0, "hair 4": 5.0, "hair 5": 4.0, "cowlick": 8.0}


def flap(t, lag=0.0):
    p = TAU * (t - lag) / 1.5
    return math.sin(p + 0.35 * math.sin(p))


def breath(t, ph=0.0): return math.sin(TAU * t / 3.0 + ph)


def deg(d): return math.radians(d)


# node path -> (property, f(t) -> value string)
def motion():
    m = {
        "Hero:position": lambda t: f"Vector2(0, {-9 * flap(t, 0.12):.2f})",
        "Hero/Figure/Body:rotation": lambda t: f"{deg(0.6 * breath(t)):.5f}",
        "Hero/Figure/Body:scale": lambda t: f"Vector2(1, {1 + 0.008 * breath(t, 0.6):.5f})",
        "Hero/Figure/Body/wing_2:rotation": lambda t: f"{deg(-7 * flap(t)):.5f}",
        "Hero/Figure/Body/Wing_1:rotation": lambda t: f"{deg(7 * flap(t, 0.04)):.5f}",
        "Hero/Figure/Body/Pants:rotation": lambda t: f"{deg(1.8 * flap(t, 0.3)):.5f}",
        "Hero/Figure/Body/Arm_1:rotation": lambda t: f"{deg(2.5 * flap(t, 0.25)):.5f}",
        "Hero/Figure/Body/Paint_Layer_6:rotation": lambda t: f"{deg(9 * flap(t, 0.3)):.5f}",
        "Hero/Figure/Body/Paint_Layer_6__2:rotation": lambda t: f"{deg(1.2 * breath(t, 1.0)):.5f}",
        "Hero/Figure/Body/Head:rotation": lambda t: f"{deg(1.2 * breath(t, -0.6) + 0.5 * flap(t, 0.2)):.5f}",
    }
    for n, a in HAIR_AMP.items():
        m[f"Hero/Figure/Body/Head/{n.replace(' ', '_')}:rotation"] = (lambda a: lambda t: f"{deg(-a * flap(t, 0.3)):.5f}")(a)
    return m


def track(i, path, times, vals, interp=2, update=0):
    return (f'tracks/{i}/type = "value"\ntracks/{i}/imported = false\ntracks/{i}/enabled = true\ntracks/{i}/path = NodePath("{path}")\n'
            f'tracks/{i}/interp = {interp}\ntracks/{i}/loop_wrap = true\ntracks/{i}/keys = {{\n"times": PackedFloat32Array({", ".join(f"{x:g}" for x in times)}),\n'
            f'"transitions": PackedFloat32Array({", ".join(["1"] * len(times))}),\n"update": {update},\n"values": [{", ".join(vals)}]\n}}\n')


# The game's AnimatedBg container is the screen padded to 2560x1200 (offsets -388,-80,+252,+40) and zoomed 1.1x
# about pivot (1280, 600); base bgs are drawn for that canvas. Stage undoes it: a 1920x1080 box that lands 1:1 on screen (0.2% over so no seam).
ZOOM, PIV, PAD = 1.1, (1280, 600), (388, 80)
SX, SY = (PIV[0] - (PIV[0] - PAD[0]) / ZOOM), (PIV[1] - (PIV[1] - PAD[1]) / ZOOM)
STAGE = (f'[node name="Stage" type="Control" parent="."]\nlayout_mode = 0\noffset_left = {SX:.2f}\noffset_top = {SY:.2f}\n'
         f'offset_right = {SX + W:.2f}\noffset_bottom = {SY + H:.2f}\nscale = Vector2({1.002 / ZOOM:.6f}, {1.002 / ZOOM:.6f})\nmouse_filter = 2\n\n')
FULL = "layout_mode = 1\nanchors_preset = 15\nanchor_right = 1.0\nanchor_bottom = 1.0\ngrow_horizontal = 2\ngrow_vertical = 2\nmouse_filter = 2"


def bg_rect(name, tex, parent="Stage"):
    return f'[node name="{name}" type="TextureRect" parent="{parent}"]\n{FULL}\ntexture = ExtResource("{tex}")\nexpand_mode = 1\nstretch_mode = 6\n\n'


def write(parts, s, origin, orb):
    ox, oy = orb
    by_name = {q["name"]: q for q in parts}
    ext = [("Texture2D", IMG + n + ".png", n) for n in ("sky", "city_far", "city_near", "charge", "charge_glow")]
    ext.append(("Texture2D", "res://RedHawkMod/images/charui/energy/ember.png", "ember"))
    ext += [("Texture2D", f"{IMG}hero/{q['id']}.png", "h_" + q["id"]) for q in parts]

    times = [i * STEP for i in range(int(LEN / STEP) + 1)]
    tr = []; i = 0
    for path, f in motion().items():
        tr.append(track(i, path, times, [f(t) for t in times])); i += 1
    half = [x * 0.5 for x in range(13)]
    tr.append(track(i, "Hero/Charge/Orb:rotation", [0, LEN], ["0.0", f"{-TAU:.5f}"], 1)); i += 1
    tr.append(track(i, "Hero/Charge/Orb:scale", half, [("Vector2(0.96, 0.96)" if k % 2 == 0 else "Vector2(1.05, 1.05)") for k in range(13)])); i += 1
    tr.append(track(i, "Hero/Charge/Glow:modulate", half, [("Color(1, 1, 1, 0.6)" if k % 2 == 0 else "Color(1, 1, 1, 1)") for k in range(13)])); i += 1
    blink = [0, 2.0, 2.13, 4.7, 4.83]
    tr.append(track(i, "Hero/Figure/Body/Head/EYE:visible", blink, ["true", "false", "true", "false", "true"], 0, 1)); i += 1
    anim = f'[sub_resource type="Animation" id="idle"]\nresource_name = "idle"\nlength = {LEN}\nloop_mode = 1\n' + "".join(tr)

    def part(q, parent, piv_default):
        x, y = q["x"] * s, q["y"] * s; w, h = round(q["im"].width * s), round(q["im"].height * s)
        px, py = PIVOT.get(q["name"], piv_default)
        return (f'[node name="{q["id"]}" type="TextureRect" parent="Stage/{parent}"]\nlayout_mode = 0\noffset_left = {x:.1f}\noffset_top = {y:.1f}\n'
                f'offset_right = {x + w:.1f}\noffset_bottom = {y + h:.1f}\npivot_offset = Vector2({px * s - x:.1f}, {py * s - y:.1f})\n'
                f'mouse_filter = 2\ntexture = ExtResource("h_{q["id"]}")\nexpand_mode = 1\n\n')

    def group(name, parent, piv):
        return (f'[node name="{name}" type="Control" parent="Stage/{parent}"]\nlayout_mode = 3\nanchors_preset = 0\n'
                f'pivot_offset = Vector2({piv[0] * s:.1f}, {piv[1] * s:.1f})\nmouse_filter = 2\n\n')

    rig = (f'[node name="Figure" type="Control" parent="Stage/Hero"]\nlayout_mode = 1\nanchors_preset = 0\n'
           f'offset_left = {origin[0]:.1f}\noffset_top = {origin[1]:.1f}\noffset_right = {origin[0]:.1f}\noffset_bottom = {origin[1]:.1f}\nmouse_filter = 2\n\n')
    rig += group("Body", "Hero/Figure", BODY_PIVOT)
    for q in parts:
        if q["name"] not in HEAD: rig += part(q, "Hero/Figure/Body", BODY_PIVOT)
    rig += group("Head", "Hero/Figure/Body", HEAD_PIVOT)
    for q in parts:
        if q["name"] in HEAD: rig += part(q, "Hero/Figure/Body/Head", HEAD_PIVOT)
    assert all(n in by_name for n in HEAD), "head layers missing from .ora"

    subs = 7
    out = f"[gd_scene load_steps={len(ext) + subs + 1} format=3]\n\n"
    out += "".join(f'[ext_resource type="{t}" path="{p}" id="{i_}"]\n' for t, p, i_ in ext) + "\n"
    out += '''[sub_resource type="Gradient" id="fade"]
offsets = PackedFloat32Array(0, 0.15, 0.7, 1)
colors = PackedColorArray(1, 0.9, 0.5, 0, 1, 0.75, 0.35, 1, 1, 0.4, 0.1, 0.8, 0.6, 0.1, 0.05, 0)

[sub_resource type="GradientTexture1D" id="fade_tex"]
gradient = SubResource("fade")

[sub_resource type="ParticleProcessMaterial" id="rise"]
particle_flag_disable_z = true
emission_shape = 3
emission_box_extents = Vector3(1000, 10, 1)
direction = Vector3(0.15, -1, 0)
spread = 20.0
initial_velocity_min = 60.0
initial_velocity_max = 170.0
gravity = Vector3(0, -12, 0)
scale_min = 0.15
scale_max = 0.55
color_ramp = SubResource("fade_tex")
turbulence_enabled = true
turbulence_noise_strength = 2.0
turbulence_influence_min = 0.05
turbulence_influence_max = 0.15

[sub_resource type="ParticleProcessMaterial" id="suck"]
particle_flag_disable_z = true
emission_shape = 6
emission_ring_axis = Vector3(0, 0, 1)
emission_ring_height = 0.0
emission_ring_radius = 320.0
emission_ring_inner_radius = 240.0
gravity = Vector3(0, 0, 0)
radial_accel_min = -650.0
radial_accel_max = -480.0
tangential_accel_min = 120.0
tangential_accel_max = 220.0
scale_min = 0.25
scale_max = 0.6
color_ramp = SubResource("fade_tex")

[sub_resource type="CanvasItemMaterial" id="add"]
blend_mode = 1

'''
    out += anim + '\n[sub_resource type="AnimationLibrary" id="lib"]\n_data = {\n&"idle": SubResource("idle")\n}\n\n'
    out += f'[node name="RedHawkSelectBg" type="Control"]\nlayout_mode = 3\nanchors_preset = 15\nanchor_right = 1.0\nanchor_bottom = 1.0\ngrow_horizontal = 2\ngrow_vertical = 2\nmouse_filter = 2\n\n'
    out += bg_rect("SkyBleed", "sky", ".") + STAGE + bg_rect("Sky", "sky") + bg_rect("CityFar", "city_far") + bg_rect("CityNear", "city_near")
    out += '''[node name="EmberBand" type="Control" parent="Stage"]
layout_mode = 1
anchors_preset = 12
anchor_top = 1.0
anchor_right = 1.0
anchor_bottom = 1.0
grow_horizontal = 2
grow_vertical = 0
mouse_filter = 2

[node name="Embers" type="GPUParticles2D" parent="Stage/EmberBand"]
position = Vector2(960, 30)
amount = 70
lifetime = 7.0
preprocess = 7.0
texture = ExtResource("ember")
process_material = SubResource("rise")

'''
    out += f'[node name="Hero" type="Control" parent="Stage"]\n{FULL}\n\n' + rig
    out += f'''[node name="Charge" type="Control" parent="Stage/Hero"]
layout_mode = 1
anchors_preset = 0
offset_left = {ox:.1f}
offset_top = {oy:.1f}
offset_right = {ox:.1f}
offset_bottom = {oy:.1f}
mouse_filter = 2

[node name="Orb" type="TextureRect" parent="Stage/Hero/Charge"]
layout_mode = 0
offset_left = -410.0
offset_top = -410.0
offset_right = 410.0
offset_bottom = 410.0
pivot_offset = Vector2(410, 410)
mouse_filter = 2
texture = ExtResource("charge")

[node name="Glow" type="TextureRect" parent="Stage/Hero/Charge"]
material = SubResource("add")
layout_mode = 0
offset_left = -500.0
offset_top = -500.0
offset_right = 500.0
offset_bottom = 500.0
mouse_filter = 2
texture = ExtResource("charge_glow")

[node name="Suck" type="GPUParticles2D" parent="Stage/Hero/Charge"]
amount = 45
lifetime = 0.8
preprocess = 1.0
texture = ExtResource("ember")
process_material = SubResource("suck")

[node name="Anim" type="AnimationPlayer" parent="Stage"]
libraries = {{
&"": SubResource("lib")
}}
autoplay = &"idle"
'''
    open(SCENE, "w", encoding="utf-8", newline="\n").write(out)
    print("scene", SCENE, len(parts), "layers")
