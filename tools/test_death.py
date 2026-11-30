"""Death ("burst into flames, turn to ash") and revive animations in the combat scene. Run: python tools/test_death.py"""
import os, re, unittest
from test_idle import SCENE, HERE, anim, nodes

GROUND = [k for k in nodes() if k.startswith("Visuals/Ground/")]
EMITTERS = [k for k in nodes() if k.startswith("Death/") and "emission_shape" in nodes()[k]]


def keys(tracks, path):
    times, vals = tracks[path]
    return times, vals


class DeathTests(unittest.TestCase):
    def test_die_and_revive_play_once(self):
        for name, length in (("die", 3.6), ("revive", 2.0)):
            head, _ = anim(name)
            self.assertIn(f"length = {length}" + chr(10), head)
            self.assertIn("loop_mode = 0", head)
        self.assertIn('next/revive = &"idle"', SCENE)

    def test_die_burns_the_whole_body_away(self):
        _, tracks = anim("die")
        self.assertEqual(len(GROUND), 17)
        self.assertEqual(tracks["Visuals/Ground:visible"][1], ["true"])
        self.assertEqual(tracks["Visuals/Fly:visible"][1], ["false"])
        for node in GROUND:
            for param in ("burn", "charred"):
                times, vals = keys(tracks, f"{node}:material:shader_parameter/{param}")
                v = [float(x) for x in vals]
                self.assertEqual((v[0], v[-1]), (0.0, 1.0), node)
                self.assertEqual(v, sorted(v), node)
        # it chars first, then crumbles
        burn = tracks[f"{GROUND[0]}:material:shader_parameter/burn"]
        char = tracks[f"{GROUND[0]}:material:shader_parameter/charred"]
        started = lambda tr: next(t for t, x in zip(*tr) if float(x) > 0.01)
        self.assertLess(started(char), started(burn))

    def test_die_leaves_a_smouldering_ash_pile(self):
        _, tracks = anim("die")
        self.assertEqual(tracks["Death/AshPile:visible"][1][-1], "true")
        self.assertTrue(EMITTERS)
        fire = tracks["Death/Fire:emitting"][1]
        self.assertIn("true", fire)
        self.assertEqual(fire[-1], "false")  # flames go out...
        self.assertEqual(tracks["Death/Smoke:emitting"][1][-1], "true")  # ...the ash keeps smoking

    def test_revive_restores_the_body(self):
        _, tracks = anim("revive")
        for node in GROUND:
            for param in ("burn", "charred"):
                v = [float(x) for x in tracks[f"{node}:material:shader_parameter/{param}"][1]]
                self.assertEqual((v[0], v[-1]), (1.0, 0.0), node)
        self.assertEqual(tracks["Death/AshPile:visible"][1][-1], "false")

    def test_idle_and_fly_clear_every_death_effect(self):
        for name in ("idle", "fly"):
            _, tracks = anim(name)
            for node in GROUND:
                for param in ("burn", "charred"):
                    self.assertEqual(float(tracks[f"{node}:material:shader_parameter/{param}"][1][-1]), 0.0)
            self.assertEqual(tracks["Death/AshPile:visible"][1], ["false"])
            for e in EMITTERS:
                self.assertEqual(tracks[f"{e}:emitting"][1], ["false"])

    def test_effects_start_off_and_materials_are_per_creature(self):
        N = nodes()
        self.assertEqual(N["Death/AshPile"]["visible"], "false")
        for e in EMITTERS:
            self.assertEqual(N[e]["emitting"], "false")
        blocks = [b for b in SCENE.split("[sub_resource ") if b.startswith('type="ShaderMaterial"')]
        self.assertEqual(len(blocks), 17)
        for b in blocks:
            self.assertIn("resource_local_to_scene = true", b)

    def test_game_waits_for_the_whole_animation(self):
        cs = open(os.path.join(HERE, "..", "RedHawkMod", "RedHawkModCode", "Character", "RedHawk.cs"), encoding="utf-8-sig").read()
        wait = float(re.search(r"DeathAnimTime => ([\d.]+)f", cs)[1])
        self.assertTrue(3.6 <= wait <= 5.0)  # BaseLib caps the wait at 5s


if __name__ == "__main__":
    unittest.main()
