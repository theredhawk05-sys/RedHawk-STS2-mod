"""Checks the "shoot" and "fly_shoot" animations (played on every card) in the creature scene. Run: python tools/test_attack.py"""
import math, os, re, unittest
import numpy as np
import redhawk_anims as A
from test_idle import SCENE, anim, nodes, nums, at

HERE = os.path.dirname(os.path.abspath(__file__))
# animation -> (group, motion, layer count)
SHOTS = {"shoot": ("Attack", A.attack_cfg, 18), "fly_shoot": ("FlyAttack", A.fly_attack_cfg, 19)}
GROUPS = ["Ground", "Fly", "Attack", "FlyAttack"]
FRAMES = round(A.ATK * A.FPS)


def hand_x(name, t):
    return (A.SHOT_CFG[name](t)[0][A.STRIKE_ARM[name]] @ [*A.HAND[name], 1])[0]


class ShootTests(unittest.TestCase):
    def test_release_matches_the_mod(self):
        """C# times the fire bolt and the card damage from ShotRules.Release: both sides must agree."""
        cs = open(os.path.join(HERE, "..", "RedHawkMod", "RedHawkModCode", "Logic", "BodyAnimRules.cs"), encoding="utf-8").read()
        self.assertAlmostEqual(float(re.search(r"Release = ([\d.]+)f", cs)[1]), A.RELEASE)

    def test_one_shot_under_a_second(self):
        self.assertLessEqual(A.ATK, 1.0)
        for name in SHOTS:
            head, _ = anim(name)
            self.assertIn(f"length = {A.ATK}\n", head)
            self.assertIn("loop_mode = 0", head)

    def test_no_animation_named_attack(self):
        """BaseLib plays "attack" on the game's Attack trigger; the mod plays "shoot" itself, so that must find nothing."""
        self.assertNotIn('id="Animation_attack"', SCENE)
        self.assertNotIn('id="Animation_cast"', SCENE)

    def test_hands_back_to_idle_or_fly(self):
        self.assertIn('next/shoot = &"idle"', SCENE)
        self.assertIn('next/fly_shoot = &"fly"', SCENE)

    def test_every_animation_shows_one_group(self):
        own = {"idle": "Ground", "fly": "Fly", "shoot": "Attack", "fly_shoot": "FlyAttack", "die": "Ground", "revive": "Ground"}
        for name, group in own.items():
            _, tracks = anim(name)
            for g in GROUPS:
                self.assertEqual(tracks[f"Visuals/{g}:visible"][1], ["true" if g == group else "false"], f"{name} {g}")

    def test_every_frame_matches_motion(self):
        N = nodes()
        for name, (group, cfg, count) in SHOTS.items():
            _, tracks = anim(name)
            layers = {L["id"]: L for L in A.LAYERS[name]}
            paths = [k for k in N if k.startswith(f"Visuals/{group}/") and k.count("/") == 2]
            self.assertEqual(len(paths), count)
            for f in range(FRAMES + 1):
                mats, _ = cfg(f / A.FPS)
                for path in paths:
                    L = layers[path.split("/")[-1]]
                    get = lambda prop, d: nums(at(tracks, f"{path}:{prop}", f, N[path].get(prop, d)))
                    p, r, s, k = get("position", "0, 0"), get("rotation", "0")[0], get("scale", "1, 1"), get("skew", "0")[0]
                    M = mats.get(L["name"], np.eye(3))
                    lin = [[math.cos(r) * s[0], -math.sin(r + k) * s[1]], [math.sin(r) * s[0], math.cos(r + k) * s[1]]]
                    np.testing.assert_allclose(lin, M[:2, :2], atol=1e-4, err_msg=f"{path} f{f}")
                    np.testing.assert_allclose(p, (M @ [L["x"], L["y"], 1])[:2] * 0.5, atol=2e-2, err_msg=f"{path} f{f}")

    def test_palm_pulls_back_then_pushes_out_on_release(self):
        for name in SHOTS:
            x0 = hand_x(name, 0)
            xs = [hand_x(name, f / A.FPS) for f in range(FRAMES + 1)]
            peak = xs.index(max(xs)) / A.FPS
            self.assertAlmostEqual(peak, A.RELEASE, delta=0.034, msg=name)          # furthest out on the release frame
            self.assertLess(min(xs[: round(A.RELEASE * A.FPS)]), x0 - 8, name)    # wind-up: palm drawn back
            self.assertGreater(max(xs) - min(xs), 25, name)

    def test_recoil_pushes_the_body_back_after_release(self):
        for name, torso in (("shoot", "Neck"), ("fly_shoot", "Neck")):
            after = [A.SHOT_CFG[name](A.RELEASE + i / A.FPS)[0][torso][0, 2] for i in range(2, 8)]
            self.assertLess(min(after), -3, name)

    def test_starts_and_ends_on_the_drawn_pose(self):
        for name, (_, cfg, _) in SHOTS.items():
            for t in (0.0, A.ATK):
                mats, hidden = cfg(t)
                self.assertFalse(hidden)
                for k, M in mats.items():
                    np.testing.assert_allclose(M, np.eye(3), atol=1e-6, err_msg=f"{name} {k} t={t}")

    def test_feet_stay_planted_on_the_ground(self):
        for f in range(FRAMES + 1):
            M = A.attack_cfg(f / A.FPS)[0].get("Legs", np.eye(3))
            for foot in ((345, 1000), (1250, 1000)):
                p = M @ [*foot, 1]
                self.assertLess(abs(p[1] - foot[1]), 2.5, f"f{f}")
                self.assertLess(abs(p[0] - foot[0]), 30, f"f{f}")

    def test_hand_marker_rides_on_the_shooting_arm(self):
        """C# reads Marker2D "Hand" to place the fire: it must sit on the palm, inside the arm sprite."""
        N = nodes()
        for name, (group, _, _) in SHOTS.items():
            arm = next(L for L in A.LAYERS[name] if L["name"] == A.STRIKE_ARM[name])
            hand = N[f"Visuals/{group}/{arm['id']}/Hand"]
            hx, hy = A.HAND[name]
            self.assertEqual(nums(hand["position"]), (round((hx - arm["x"]) * 0.5, 3), round((hy - arm["y"]) * 0.5, 3)))

    def test_registration(self):
        N = nodes()

        def screen(group, x, y):
            gp = nums(N[f"Visuals/{group}"].get("position", "0, 0"))
            gs = nums(N[f"Visuals/{group}"].get("scale", "1, 1"))[0]
            return (-159.6 + 0.48 * (gp[0] + gs * x * 0.5), -282.0 + 0.48 * (gp[1] + gs * y * 0.5))

        self.assertAlmostEqual(screen("Attack", 0, 1003)[1], 0, delta=0.5)
        self.assertAlmostEqual(screen("Attack", 780, 0)[0], screen("Ground", 758, 0)[0], delta=0.5)
        self.assertEqual(N["Visuals/FlyAttack"].get("position"), N["Visuals/Fly"].get("position"))
        self.assertEqual(N["Visuals/FlyAttack"].get("scale"), N["Visuals/Fly"].get("scale"))

    def test_duplicate_layer_names_get_unique_ids(self):
        ids = [L["id"] for L in A.LAYERS["fly_shoot"]]
        self.assertEqual(len(ids), len(set(ids)))


if __name__ == "__main__":
    unittest.main()
