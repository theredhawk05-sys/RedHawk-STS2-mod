"""Builds RedHawk's combat, shop and rest-site rigs from the layered .ora (OpenRaster) files.
Usage: python tools/make_idle.py "<idle .ora>" "<fly idle .ora>" "<attack .ora>" "<fly attack .ora>"
                                 "<light damage .ora>" "<hurt .ora>" "<fly light hit .ora>" "<charge attack .ora>"
Writes half-resolution layer PNGs, tools/redhawk_layers.json and the creature scene: one AnimationPlayer with
"idle" (ground, autoplay) and "fly" (played by FlightHover while RedHawk has Flight). Both loop over 3 s at 30 fps.
Plus one-shot "shoot" (ground) and "fly_shoot" (played by the mod on every card; FlightHover swaps them in the air), A.ATK seconds, then back to idle / fly.
Plus one-shot hurts (played by Vfx/HurtAnim, C# HurtRules picks which): "hurt_light", "hurt_heavy" (ground) and
"fly_hurt_1".."fly_hurt_4" (one fly-hit rig at 4 recoil strengths), then back to idle / fly.
Plus one-shot "charge" (melee and dive cards; Vfx/ChargeDash moves him to the target and back, then plays idle / fly).
The combat scene also gets "die" and "revive" (redhawk_death.py).
Also writes the shop and rest-site scenes, which show the fly idle on its own.
The motion itself lives in redhawk_anims.py. Check the result with: python tools/test_idle.py
"""
import io, json, math, os, shutil, sys, zipfile
import xml.etree.ElementTree as ET
from PIL import Image
import redhawk_anims as A
import redhawk_death as D

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.join(HERE, "..", "RedHawkMod", "RedHawkMod")
SCENE = os.path.join(MOD, "scenes", "creature_visuals", "redhawk.tscn")
MERCHANT = os.path.join(MOD, "scenes", "merchant", "redhawk_merchant.tscn")
REST_SITE = os.path.join(MOD, "scenes", "rest_site", "redhawk_rest_site.tscn")

HALF = 0.5             # layer pixel scale stored in the mod
GAME_SCALE = 0.48      # Visuals node scale (overall 0.24 of the idle .ora pixels)
FEET = (665, 1175)     # ground idle: ground point in .ora pixels (maps to the scene origin)

# The fly art is drawn smaller than the idle art: this scale gives the same on-screen head size.
FLY_SCALE = 1.21
IDLE_NECK_X, FLY_NECK_X = 758, 602   # neck centres, lined up horizontally
FLY_FEET_Y = 1306                    # lowest toe; on the ground until FlightHover lifts the body
FLY_FEET_X = FLY_NECK_X - (IDLE_NECK_X - FEET[0]) / FLY_SCALE

# shop / rest site: size relative to combat, and how high above the ground the toes hover
MERCHANT_SIZE, MERCHANT_GROUND, MERCHANT_HOVER = 1.35, 0, 40     # shop origin = ground
REST_SIZE, REST_GROUND, REST_HOVER = 1.8, 250, 50               # rest-site origin = mid-body, in a half-size container

# animation name -> (node group, image folder, motion). Animations sharing a group share its sprites.
RIGS = {"idle": ("Ground", "idle", A.idle_cfg), "fly": ("Fly", "fly", A.fly_cfg),
        "shoot": ("Attack", "attack", A.attack_cfg), "fly_shoot": ("FlyAttack", "fly_attack", A.fly_attack_cfg),
        "hurt_light": ("Hurt", "hurt_light", A.hurt_light_cfg), "hurt_heavy": ("HurtHeavy", "hurt_heavy", A.hurt_heavy_cfg),
        **{f"fly_hurt_{k}": ("FlyHurt", "fly_hurt", A.fly_hurt_cfg(v)) for k, v in A.FLY_HURT_STRENGTH.items()},
        "charge": ("Charge", "charge", A.charge_cfg)}
FOLDERS = list(dict.fromkeys(f for _, f, _ in RIGS.values()))   # one .ora per folder, in this order
GROUPS = list(dict.fromkeys(g for g, _, _ in RIGS.values()))
# one-shot animation -> (what plays after it, length in seconds)
ONE_SHOT = {"shoot": ("idle", A.ATK), "fly_shoot": ("fly", A.ATK),
            "hurt_light": ("idle", A.HURT_LIGHT), "hurt_heavy": ("idle", A.HURT_HEAVY),
            **{f"fly_hurt_{k}": ("fly", A.HURT_FLY) for k in A.FLY_HURT_STRENGTH},
            "charge": ("idle", A.CHARGE)}
AIRBORNE = ("Fly", "FlyAttack", "FlyHurt")   # groups drawn on the fly canvas
# The attack art matches the idle art's scale: line up the necks and put the planted feet on the ground.
ATTACK_NECK_X, ATTACK_FEET_Y = 780, 1003
# The light-damage art is on the idle canvas (no offset); the fly hit is on the fly-idle canvas.
# The heavy-hurt art: put its planted front toe (.ora px) on the idle's front toe.
IDLE_TOE, HEAVY_TOE = (1021, 1174), (1017, 1116)
# The charge art (one airborne lunge) is drawn a little bigger than the idle (face 146 px tall vs 136): scale it to the
# idle head size and put its belt buckle on the idle's hips, so the lunge is centred on his spot, toes off the ground.
CHARGE_SCALE = 0.93
IDLE_HIP, CHARGE_HIP = (700, 640), (860, 650)
# The new eye (from the idle .ora) was fitted into these poses by hand; the .ora files still hold the old eye.
# tools/eye_fit/<folder>.png is the fitted half-res sprite, the rect is its place in .ora pixels.
EYE_FIT = {"fly": {"x": 624, "y": 362, "w": 29, "h": 23}, "attack": {"x": 826, "y": 220, "w": 36, "h": 28},
           "fly_attack": {"x": 624, "y": 362, "w": 29, "h": 23}}
# Layers each art must have. The hurt poses have their eyes shut (no "EYE"); the heavy one names its own layers.
HEAD_NEEDED = {"hurt_light": set(A.HEAD) - {"EYE"}, "fly_hurt": set(A.HEAD) - {"EYE"}, "hurt_heavy": set()}


def load_layers(ora, folder):
    """Visible layers back to front, clipped to the canvas (anything outside it is not part of the artwork)."""
    z = zipfile.ZipFile(ora)
    root = ET.fromstring(z.read("stack.xml"))
    cw, ch = int(root.get("w")), int(root.get("h"))
    out, seen = [], {}
    for l in root.iter("layer"):  # top first in the file
        if l.get("visibility") == "hidden":
            continue
        name = l.get("name")
        seen[name] = seen.get(name, 0) + 1
        if seen[name] > 1:  # two layers with one name would overwrite each other's PNG
            name = f"{name} ({seen[name]})"
        im = Image.open(io.BytesIO(z.read(l.get("src")))).convert("RGBA")
        x, y = int(l.get("x")), int(l.get("y"))
        x0, y0 = max(0, -x), max(0, -y)
        im = im.crop((x0, y0, min(im.width, cw - x), min(im.height, ch - y)))
        nm = "".join(c if c.isalnum() else "_" for c in name).strip("_")
        out.append({"id": nm, "name": name, "x": x + x0, "y": y + y0, "w": im.width, "h": im.height, "im": im})
    out.reverse()
    missing = HEAD_NEEDED.get(folder, set(A.HEAD)) - {L["name"] for L in out}
    if missing:
        sys.exit(f"{ora}: layers renamed or missing: {sorted(missing)}")
    os.makedirs(os.path.join(MOD, "images", "character", folder), exist_ok=True)
    for L in out:
        dest = os.path.join(MOD, "images", "character", folder, L["id"] + ".png")
        if L["name"] == "EYE" and folder in EYE_FIT:  # keep the new eye fitted into this pose (not in the .ora)
            L.update(EYE_FIT[folder])
            shutil.copyfile(os.path.join(HERE, "eye_fit", folder + ".png"), dest)
            continue
        size = (max(1, round(L["w"] * HALF)), max(1, round(L["h"] * HALF)))
        L["im"].resize(size, Image.LANCZOS).save(dest)
    return out


def node_xform(layer, M):
    """Godot position / rotation / scale / skew of a sprite whose pixels move by matrix M (.ora space)."""
    a, b, c, d = M[0, 0], M[0, 1], M[1, 0], M[1, 1]
    pos = M @ [layer["x"], layer["y"], 1]
    rot = math.atan2(c, a)
    skew = math.atan2(-b, d) - rot
    return (pos[0] * HALF, pos[1] * HALF), rot, (math.hypot(a, c), math.hypot(b, d)), skew


def vec(x, y): return f"Vector2({x:.3f}, {y:.3f})"


def fmt(prop, value):
    if prop == "position": return vec(*value)
    if prop == "scale": return f"Vector2({value[0]:.5f}, {value[1]:.5f})"
    return f"{value:.5f}"


def track(i, path, times, values, discrete=False):
    return "\n".join([
        f'tracks/{i}/type = "value"', f'tracks/{i}/imported = false', f'tracks/{i}/enabled = true',
        f'tracks/{i}/path = NodePath("{path}")', f'tracks/{i}/interp = {0 if discrete else 1}',
        f'tracks/{i}/loop_wrap = true', f'tracks/{i}/keys = {{',
        f'"times": PackedFloat32Array({", ".join(f"{t:.5f}" for t in times)}),',
        f'"transitions": PackedFloat32Array({", ".join("1" for _ in times)}),',
        f'"update": {1 if discrete else 0},', f'"values": [{", ".join(values)}]', '}'])


def rig_parts(layers, folder, cfg, parent, track_prefix, first_track=0, burnable=False, n=A.N, hand=None):
    """Textures, sprite nodes and animation tracks for one layered rig placed under node path `parent`."""
    ext, nodes, tracks = [], [], []
    frames = [cfg(f / A.FPS) for f in range(n)]
    times = [f / A.FPS for f in range(n)]

    def add(path, keys, values, discrete=False):
        tracks.append(track(first_track + len(tracks), path, keys, values, discrete))

    for L in layers:
        path = track_prefix + L["id"]
        tid = f"{folder}_{L['id']}"
        ext.append(f'[ext_resource type="Texture2D" path="res://RedHawkMod/images/character/{folder}/{L["id"]}.png" id="{tid}"]')
        poses = [node_xform(L, m.get(L["name"], A.np.eye(3))) for m, _ in frames]
        node = [f'[node name="{L["id"]}" type="Sprite2D" parent="{parent}"]']
        for k, prop in enumerate(("position", "rotation", "scale", "skew")):
            values = [fmt(prop, p[k]) for p in poses]
            node.append(f"{prop} = {values[0]}")
            if len(set(values)) > 1:
                add(f"{path}:{prop}", times, values)
        if burnable:
            node.insert(1, f'material = SubResource("Mat_{L["id"]}")')
        node += [f'texture = ExtResource("{tid}")', "centered = false"]
        nodes.append("\n".join(node))
        if hand and L["name"] == hand[0]:  # Marker2D on the palm: C# reads it to spawn the fire where the hand really is
            nodes.append(f'[node name="Hand" type="Marker2D" parent="{parent}/{L["id"]}"]\n'
                         f'position = {vec((hand[1][0] - L["x"]) * HALF, (hand[1][1] - L["y"]) * HALF)}')
        visible = ["false" if L["name"] in hidden else "true" for _, hidden in frames]
        if "false" in visible:
            keys = [f for f in range(n) if f == 0 or visible[f] != visible[f - 1]]
            add(f"{path}:visible", [times[f] for f in keys], [visible[f] for f in keys], True)
    return ext, nodes, tracks


def adder(tracks):
    def add(path, times, values, discrete=False):
        tracks.append(track(len(tracks), path, times, values, discrete))
    return add


def animation(name, tracks, length=A.T, loop=1):
    return (f'[sub_resource type="Animation" id="Animation_{name}"]\nresource_name = "{name}"\n'
            f'length = {length}\nloop_mode = {loop}\nstep = {1 / A.FPS:.7f}\n' + "\n".join(tracks))


def scene_text(ext, anims, names, body, resources=()):
    library = ",\n".join(f'"{a}": SubResource("Animation_{a}")' for a in names)
    return (f'[gd_scene load_steps={len(ext) + len(resources) + len(anims) + 2} format=3]\n\n' + "\n".join(ext) + "\n\n"
            + "\n\n".join(list(resources) + anims)
            + '\n\n[sub_resource type="AnimationLibrary" id="AnimationLibrary_1"]\n_data = {\n' + library + '\n}\n\n' + body)


def player(parent=".", extra=""):
    return (f'[node name="AnimationPlayer" type="AnimationPlayer" parent="{parent}"]\n'
            'libraries = {\n"": SubResource("AnimationLibrary_1")\n}\nautoplay = "idle"\n' + extra)


def save(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def control(name, left, top, right, bottom, extra):
    return (f'\n[node name="{name}" type="Control" parent="ControlRoot"]\nunique_name_in_owner = true\nlayout_mode = 0\n'
            f'offset_left = {left}.0\noffset_top = {top}.0\noffset_right = {right}.0\noffset_bottom = {bottom}.0\n{extra}')


def write_fly_scene(path, layers, size, ground, hover, root, rig_parent, extra=""):
    """The fly idle on its own: a "Visuals" rig (with its own AnimationPlayer) under `rig_parent`."""
    rig = "Visuals" if rig_parent == "." else rig_parent + "/Visuals"
    ext, nodes, tracks = rig_parts(layers, "fly", A.fly_cfg, rig, "")
    s = GAME_SCALE * FLY_SCALE * size
    pos = vec(-FLY_FEET_X * HALF * s, ground - hover - FLY_FEET_Y * HALF * s)
    body = (f'{root}\n\n[node name="Visuals" type="Node2D" parent="{rig_parent}"]\nposition = {pos}\n'
            f'scale = Vector2({s:.5f}, {s:.5f})\n\n' + "\n\n".join(nodes) + "\n\n" + player(rig) + extra)
    save(path, scene_text(ext, [animation("idle", tracks)], ["idle"], body))


def write_shop_and_rest_scenes(layers):
    write_fly_scene(MERCHANT, layers, MERCHANT_SIZE, MERCHANT_GROUND, MERCHANT_HOVER,
                    '[node name="RedHawkMerchant" type="Node2D"]', ".")
    # Rig under ControlRoot so the game's left/right flip for co-op seats mirrors it too.
    root = ('[node name="RedHawkRestSite" type="Node2D"]\n\n[node name="ControlRoot" type="Control" parent="."]\n'
            'layout_mode = 3\nanchors_preset = 0\nmouse_filter = 2')
    controls = (control("Hitbox", -250, -360, 250, 220, "")
                + control("ThoughtBubbleLeft", -110, -340, -110, -340, "mouse_filter = 2\n")
                + control("ThoughtBubbleRight", 130, -330, 130, -330, "mouse_filter = 2\n"))
    write_fly_scene(REST_SITE, layers, REST_SIZE, REST_GROUND, REST_HOVER, root, "ControlRoot", controls)


def write_scene(layers):
    ext, nodes, anims, built = [], [], [], set()
    for anim, (group, folder, cfg) in RIGS.items():
        new_group = group not in built
        built.add(group)
        if new_group:
            head = f'[node name="{group}" type="Node2D" parent="Visuals"]'
            if group == "Attack":
                head += f"\nvisible = false\nposition = {vec((IDLE_NECK_X - ATTACK_NECK_X) * HALF, (FEET[1] - ATTACK_FEET_Y) * HALF)}"
            if group == "Hurt":
                head += "\nvisible = false"
            if group == "HurtHeavy":
                head += f"\nvisible = false\nposition = {vec((IDLE_TOE[0] - HEAVY_TOE[0]) * HALF, (IDLE_TOE[1] - HEAVY_TOE[1]) * HALF)}"
            if group == "Charge":
                cx, cy = IDLE_HIP[0] - CHARGE_SCALE * CHARGE_HIP[0], IDLE_HIP[1] - CHARGE_SCALE * CHARGE_HIP[1]
                head += f"\nvisible = false\nposition = {vec(cx * HALF, cy * HALF)}\nscale = Vector2({CHARGE_SCALE}, {CHARGE_SCALE})"
            if group in AIRBORNE:
                gx = (FEET[0] - FLY_SCALE * FLY_FEET_X) * HALF
                gy = (FEET[1] - FLY_SCALE * FLY_FEET_Y) * HALF
                head += f"\nvisible = false\nposition = {vec(gx, gy)}\nscale = Vector2({FLY_SCALE}, {FLY_SCALE})"
            nodes.append(head)
        tracks = [track(i, f"Visuals/{g}:visible", [0.0], ["true" if g == group else "false"], True)
                  for i, g in enumerate(GROUPS)]
        one_shot = anim in ONE_SHOT
        length = ONE_SHOT[anim][1] if one_shot else A.T
        e, n, t = rig_parts(layers[anim], folder, cfg, f"Visuals/{group}", f"Visuals/{group}/", len(tracks), anim == "idle",
                            round(length * A.FPS) + 1 if one_shot else A.N,
                            (A.STRIKE_ARM[anim], A.HAND[anim]) if anim in A.STRIKE_ARM else None)
        if new_group:
            ext += e
            nodes += n
        tracks += t
        D.reset_tracks(layers["idle"], adder(tracks))
        if anim == "idle":
            tracks.append(track(len(tracks), "Visuals/Ground:position", [0.0], ["Vector2(0, 0)"]))
        anims.append(animation(anim, tracks, length, 0) if one_shot else animation(anim, tracks))

    vx, vy = -FEET[0] * HALF * GAME_SCALE, -FEET[1] * HALF * GAME_SCALE
    for name, state, length in (("die", D.die_state, D.DIE), ("revive", D.revive_state, D.REVIVE)):
        tracks = []
        D.tracks(layers["idle"], state, length, adder(tracks), vy, GAME_SCALE)
        for g in GROUPS[2:]:  # D.tracks shows Ground and hides Fly; hide the one-shot rigs too
            adder(tracks)(f"Visuals/{g}:visible", [0.0], ["false"], True)
        anims.append(animation(name, tracks, length, loop=0))
    ext.append(f'[ext_resource type="Texture2D" path="{D.ASH_TEXTURE}" id="ash"]')

    body = f'''[node name="RedHawkVisuals" type="Node2D"]

[node name="Visuals" type="Node2D" parent="."]
unique_name_in_owner = true
position = {vec(vx, vy)}
scale = Vector2({GAME_SCALE}, {GAME_SCALE})

''' + "\n\n".join(nodes) + '''

''' + "\n\n".join(D.nodes()) + "\n\n" + player(extra='next/revive = &"idle"\n' + "".join(f'next/{a} = &"{b}"\n' for a, (b, _) in ONE_SHOT.items())) + '''
[node name="Bounds" type="Control" parent="."]
unique_name_in_owner = true
layout_mode = 3
anchors_preset = 0
offset_left = -150.0
offset_top = -285.0
offset_right = 150.0
offset_bottom = 0.0
mouse_filter = 2

[node name="CenterPos" type="Marker2D" parent="."]
unique_name_in_owner = true
position = Vector2(0, -140)

[node name="IntentPos" type="Marker2D" parent="."]
unique_name_in_owner = true
position = Vector2(0, -320)
'''
    save(SCENE, scene_text(ext, anims, list(RIGS) + ["die", "revive"], body, D.subresources(layers["idle"])))


if __name__ == "__main__":
    if len(sys.argv) != 1 + len(FOLDERS):
        sys.exit(__doc__)
    by_folder = {f: load_layers(sys.argv[i], f) for i, f in enumerate(FOLDERS, start=1)}
    layers = {a: by_folder[RIGS[a][1]] for a in RIGS}
    meta = {a: [{k: v for k, v in L.items() if k != "im"} for L in ls] for a, ls in layers.items()}
    with open(os.path.join(HERE, "redhawk_layers.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(meta, f, indent=1)
    write_scene(layers)
    write_shop_and_rest_scenes(layers["fly"])
    for p in (SCENE, MERCHANT, REST_SITE):
        print("wrote", os.path.normpath(p))
