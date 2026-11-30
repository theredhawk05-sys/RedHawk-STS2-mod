"""Checks the generated creature scene against the handover motion. Run: python tools/test_idle.py"""
import math, os, re, unittest
import numpy as np
import redhawk_anims as A

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.join(HERE, "..", "RedHawkMod", "RedHawkMod")
SCENE = open(os.path.join(MOD, "scenes", "creature_visuals", "redhawk.tscn"), encoding="utf-8").read()
GROUPS = {"idle": ("Ground", A.idle_cfg, 17), "fly": ("Fly", A.fly_cfg, 19)}


def nums(v):
    return tuple(float(x) for x in re.findall(r"-?\d+(?:\.\d+)?(?:e-?\d+)?", v.replace("Vector2", "")))


def read_scene(rel):
    return open(os.path.join(MOD, "scenes", rel), encoding="utf-8").read()


def anim(name, SCENE=SCENE):
    block = SCENE.split(f'[sub_resource type="Animation" id="Animation_{name}"]')[1].split("[sub_resource")[0]
    tracks = {}
    for t in re.split(r"(?=tracks/\d+/type)", block)[1:]:
        path = re.search(r'path = NodePath\("(.+?)"\)', t)[1]
        times = [float(v) for v in re.search(r'"times": PackedFloat32Array\((.*?)\)', t)[1].split(",")]
        raw = re.search(r'"values": \[(.*)\]', t)[1]
        vals = re.findall(r"Vector2\(.*?\)", raw) or raw.split(", ")
        tracks[path] = (times, vals)
    return block.split("tracks/0/")[0], tracks


def nodes(SCENE=SCENE):
    out = {}
    for b in re.split(r"(?=\[node )", SCENE)[1:]:
        m = re.match(r'\[node name="(.+?)" type="(\w+)"(?: parent="(.+?)")?', b)
        key = (m[3] + "/" if m[3] and m[3] != "." else "") + m[1]
        out[key] = dict(re.findall(r"^(\w+) = (.+)$", b, re.M))
    return out


def at(tracks, path, frame, default):
    if path not in tracks:
        return default
    times, vals = tracks[path]
    return vals[max(i for i, t in enumerate(times) if t <= frame / 30 + 1e-3)]


class SceneTests(unittest.TestCase):
    def test_loops_are_3s_at_30fps(self):
        for name, (group, _, _) in GROUPS.items():
            head, tracks = anim(name)
            self.assertIn("length = 3.0\n", head)
            self.assertIn("loop_mode = 1", head)
            self.assertEqual(len(tracks[f"Visuals/{group}/Face:position"][0]), 90)

    def test_every_frame_matches_motion(self):
        """Godot's transform (position, rotation, scale, skew) must equal the source matrices."""
        N = nodes()
        for name, (group, cfg, count) in GROUPS.items():
            _, tracks = anim(name)
            layers = {L["id"]: L for L in A.LAYERS[name]}
            paths = [k for k in N if k.startswith(f"Visuals/{group}/")]
            self.assertEqual(len(paths), count)
            for f in range(90):
                mats, hidden = cfg(f / 30)
                for path in paths:
                    L = layers[path.split("/")[-1]]
                    get = lambda prop, d: nums(at(tracks, f"{path}:{prop}", f, N[path].get(prop, d)))
                    p, r, s, k = get("position", "0, 0"), get("rotation", "0")[0], get("scale", "1, 1"), get("skew", "0")[0]
                    M = mats.get(L["name"], np.eye(3))
                    lin = [[math.cos(r) * s[0], -math.sin(r + k) * s[1]], [math.sin(r) * s[0], math.cos(r + k) * s[1]]]
                    np.testing.assert_allclose(lin, M[:2, :2], atol=1e-4, err_msg=f"{path} f{f}")
                    np.testing.assert_allclose(p, (M @ [L["x"], L["y"], 1])[:2] * 0.5, atol=2e-2, err_msg=f"{path} f{f}")
                    visible = at(tracks, f"{path}:visible", f, "true")
                    self.assertEqual(visible == "false", L["name"] in hidden, f"{path} f{f}")

    def test_blinks(self):
        want = {"idle": [27, 28, 29, 30, 71, 72, 73, 74], "fly": [17, 18, 19, 20, 63, 64, 65, 66]}
        for name, (group, _, _) in GROUPS.items():
            _, tracks = anim(name)
            got = [f for f in range(90) if at(tracks, f"Visuals/{group}/EYE:visible", f, "true") == "false"]
            self.assertEqual(got, want[name])

    def test_each_animation_shows_only_its_group(self):
        for name, (group, _, _) in GROUPS.items():
            _, tracks = anim(name)
            self.assertEqual(tracks["Visuals/Ground:visible"][1], ["true" if group == "Ground" else "false"])
            self.assertEqual(tracks["Visuals/Fly:visible"][1], ["true" if group == "Fly" else "false"])
        self.assertEqual(nodes()["Visuals/Fly"]["visible"], "false")
        self.assertIn('autoplay = "idle"', SCENE)

    def test_registration(self):
        N = nodes()
        self.assertEqual(nums(N["Visuals"]["position"]), (-159.6, -282.0))  # ground idle stays where it was
        self.assertEqual(nums(N["Visuals"]["scale"]), (0.48, 0.48))

        def screen(group, x, y):
            gp = nums(N[f"Visuals/{group}"].get("position", "0, 0"))
            gs = nums(N[f"Visuals/{group}"].get("scale", "1, 1"))[0]
            return (-159.6 + 0.48 * (gp[0] + gs * x * 0.5), -282.0 + 0.48 * (gp[1] + gs * y * 0.5))

        self.assertAlmostEqual(screen("Fly", 0, 1306)[1], 0, delta=0.5)  # fly feet on the ground before the lift
        self.assertAlmostEqual(screen("Fly", 602, 0)[0], screen("Ground", 758, 0)[0], delta=0.5)  # necks line up
        face = {n: next(L for L in A.LAYERS[n] if L["name"] == "Face") for n in GROUPS}
        scale = nums(N["Visuals/Fly"]["scale"])[0]
        self.assertAlmostEqual(face["fly"]["h"] * scale / face["idle"]["h"], 1, delta=0.03)  # same head size

    def test_textures_exist(self):
        for rel in re.findall(r'path="res://RedHawkMod/(.+?)"', SCENE):
            self.assertTrue(os.path.exists(os.path.join(MOD, rel)), rel)


class FlyOnlySceneTests(unittest.TestCase):
    """Shop and rest site: the fly idle on its own, as an autoplaying animation called "idle"."""
    SCENES = {"merchant/redhawk_merchant.tscn": "Visuals", "rest_site/redhawk_rest_site.tscn": "ControlRoot/Visuals"}

    def test_plays_the_same_motion_as_the_combat_fly_idle(self):
        _, combat = anim("fly")
        want = {k.replace("Visuals/Fly/", ""): v for k, v in combat.items() if k.startswith("Visuals/Fly/")}
        for rel, rig in self.SCENES.items():
            text = read_scene(rel)
            head, tracks = anim("idle", text)
            self.assertIn("length = 3.0" + chr(10), head)
            self.assertIn("loop_mode = 1", head)
            self.assertEqual(tracks, want, rel)
            self.assertIn('autoplay = "idle"', text)
            N = nodes(text)
            self.assertIn(f"{rig}/AnimationPlayer", N)  # inside the rig, so its track paths survive re-parenting
            self.assertEqual(len([k for k, v in N.items() if k.startswith(rig + "/") and "texture" in v]), 19)
            for tex in re.findall(r'path="res://RedHawkMod/(.+?)"', text):
                self.assertTrue(os.path.exists(os.path.join(MOD, tex)), tex)

    def test_hovers_centred_above_the_ground(self):
        for rel, rig in self.SCENES.items():
            v = nodes(read_scene(rel))[rig]
            (x, y), s = nums(v["position"]), nums(v["scale"])[0]
            feet = y + s * 1306 * 0.5
            self.assertLess(x + s * 2 * 0.5, 0)  # wings reach both sides of the origin
            self.assertGreater(x + s * 1066 * 0.5, 0)
            ground = 0 if "merchant" in rel else 250  # rest-site origin is mid-body, the ground sits lower
            self.assertTrue(10 <= ground - feet <= 80, f"{rel} feet {feet}")

    def test_rest_site_has_the_nodes_the_game_needs(self):
        N = nodes(read_scene("rest_site/redhawk_rest_site.tscn"))
        for path in ("ControlRoot", "ControlRoot/Hitbox", "ControlRoot/ThoughtBubbleLeft", "ControlRoot/ThoughtBubbleRight"):
            self.assertIn(path, N)
        self.assertEqual(N["ControlRoot/Hitbox"]["unique_name_in_owner"], "true")


if __name__ == "__main__":
    unittest.main()
