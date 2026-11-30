"""Multiplayer team cards: rare, co-op only, help every player, and have text and art. Run: python tools/test_team.py"""
import json, os, re, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.join(HERE, "..", "RedHawkMod")
# class name -> (image/anim name, localisation key, commands the card must use on each teammate)
TEAM = {
    "SharedSkies": ("shared_skies", "SHARED_SKIES", ["Apply<FlightPower>"]),
    "CoverFire": ("cover_fire", "COVER_FIRE", ["GainBlock", "Apply<FireInterceptPower>"]),
    "RallyingFlame": ("rallying_flame", "RALLYING_FLAME", ["DrawWithoutBlockingOnOtherPlayers", "GainEnergy"]),
    "PhoenixEmbers": ("phoenix_embers", "PHOENIX_EMBERS", ["CreatureCmd.Heal"]),
}


def read(*parts):
    with open(os.path.join(MOD, *parts), encoding="utf-8-sig") as f:
        return f.read()


class TeamCardTests(unittest.TestCase):
    def test_each_is_a_rare_multiplayer_only_card_for_all_allies(self):
        for cls in TEAM:
            cs = read("RedHawkModCode", "Cards", cls + ".cs")
            self.assertIn("CardRarity.Rare", cs, cls)
            self.assertIn("TargetType.AllAllies", cs, cls)
            self.assertIn("RedHawkTeamCard(", cs, cls)
            self.assertIn("CardMultiplayerConstraint.MultiplayerOnly", read("RedHawkModCode", "Cards", "RedHawkTeamCard.cs"))
            self.assertIn("OnUpgrade", cs, cls)

    def test_each_affects_every_living_player(self):
        for cls, (_, _, commands) in TEAM.items():
            cs = read("RedHawkModCode", "Cards", cls + ".cs")
            self.assertIn("foreach (var ally in Team())", cs, cls)
            for command in commands:
                self.assertIn(command, cs, cls)
        base = read("RedHawkModCode", "Cards", "RedHawkTeamCard.cs")
        self.assertIn("GetTeammatesOf", base)
        self.assertIn("IsAlive", base)
        self.assertIn("IsPlayer", base)  # not pets

    def test_strong_effects_exhaust(self):
        for cls in ("SharedSkies", "RallyingFlame", "PhoenixEmbers"):
            self.assertIn("CardKeyword.Exhaust", read("RedHawkModCode", "Cards", cls + ".cs"), cls)

    def test_text_and_art(self):
        loc = json.loads(read("RedHawkMod", "localization", "eng", "cards.json"))
        for cls, (img, key, _) in TEAM.items():
            self.assertTrue(loc[f"REDHAWKMOD-{key}.title"], cls)
            text = loc[f"REDHAWKMOD-{key}.description"]
            self.assertRegex(text, r"(?i)all players")
            cs = read("RedHawkModCode", "Cards", cls + ".cs")
            for var in re.findall(r"\{(\w+):", text):
                self.assertRegex(cs, rf'"{var}"|new {var}(Var)?\(', f"{cls} has no variable {var}")
            for rel in (f"card_portraits/{img}.png", f"card_portraits/big/{img}.png"):
                self.assertTrue(os.path.exists(os.path.join(MOD, "RedHawkMod", "images", rel)), rel)


if __name__ == "__main__":
    unittest.main()
