"""Checks the "charge" one-shot (melee and dive cards) in the creature scene. Run: python tools/test_charge.py"""
import os, re, unittest
import redhawk_anims as A
from test_idle import SCENE, anim

HERE = os.path.dirname(os.path.abspath(__file__))
CS = open(os.path.join(HERE, "..", "RedHawkMod", "RedHawkModCode", "Logic", "BodyAnimRules.cs"), encoding="utf-8").read()


class ChargeTests(unittest.TestCase):
    def test_timing_matches_the_mod(self):
        """C# ChargeDash times the dash and the hit from ChargeRules: both sides must agree."""
        self.assertAlmostEqual(float(re.search(r"Length = ([\d.]+)f", CS)[1]), A.CHARGE)
        self.assertAlmostEqual(float(re.search(r"Contact = ([\d.]+)f", CS)[1]), A.CONTACT)

    def test_one_shot_back_to_idle(self):
        head, _ = anim("charge")
        self.assertIn(f"length = {A.CHARGE}\n", head)
        self.assertIn("loop_mode = 0", head)
        self.assertIn('next/charge = &"idle"', SCENE)

    def test_shows_only_the_charge_group(self):
        _, tracks = anim("charge")
        groups = {p.split("/")[1].split(":")[0]: v for p, (_, v) in tracks.items() if re.fullmatch(r"Visuals/\w+:visible", p)}
        self.assertEqual([g for g, v in groups.items() if v == ["true"]], ["Charge"])

    def test_every_layer_moves_and_exists(self):
        names = {L["name"] for L in A.LAYERS["charge"]}
        moved = set(A.charge_cfg(0.3)[0])
        self.assertEqual(moved - names, set(), "motion names a layer the art does not have")
        self.assertEqual(names - moved, set(), "a layer would be left behind")

    def test_starts_and_ends_on_the_drawn_pose(self):
        import numpy as np
        for t in (0.0, A.CHARGE):
            for n, M in A.charge_cfg(t)[0].items():
                self.assertTrue(np.allclose(M, np.eye(3), atol=1e-6), f"{n} at {t}")

    def test_charge_group_is_hidden_and_scaled(self):
        m = re.search(r'\[node name="Charge" type="Node2D" parent="Visuals"\]\nvisible = false\nposition = [^\n]+\nscale = Vector2\(([\d.]+)', SCENE)
        self.assertIsNotNone(m)


if __name__ == "__main__":
    unittest.main()
