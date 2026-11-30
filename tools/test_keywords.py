"""Keyword tooltips and effect descriptions. Run: python tools/test_keywords.py"""
import glob, json, os, re, unittest

MOD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "RedHawkMod")
CODE = os.path.join(MOD, "RedHawkModCode")
# terms the mod invented (Weak, Vulnerable and Retain reuse the game's own tooltips)
OURS = ["BURN", "FLIGHT", "INTERCEPT", "SIMMER", "THREAT", "WEAK_SPOT", "PILOT_LIGHT"]


def read(path):
    with open(path, encoding="utf-8-sig") as f:
        return f.read()


def loc(table):
    return json.loads(read(os.path.join(MOD, "RedHawkMod", "localization", "eng", table + ".json")))


def key(name):
    return "REDHAWKMOD-" + re.sub(r"(?<!^)(?=[A-Z])", "_", name).upper()


def classes(folder):
    for p in glob.glob(os.path.join(CODE, folder, "*.cs")):
        name, text = os.path.basename(p)[:-3], read(p)
        if re.search(rf"sealed class {name}\b", text):
            yield name, text


class KeywordTests(unittest.TestCase):
    def test_every_mod_keyword_has_a_title_and_description(self):
        tips = loc("static_hover_tips")
        for term in OURS:
            self.assertTrue(tips.get(f"REDHAWKMOD-{term}.title"), term)
            self.assertGreater(len(tips.get(f"REDHAWKMOD-{term}.description", "")), 30, term)

    def test_descriptions_state_the_real_numbers(self):
        tips = loc("static_hover_tips")
        rules = read(os.path.join(CODE, "Logic", "BurnFlightRules.cs"))
        value = lambda n: re.search(rf"const int {n} = (\d+)", rules)[1]
        burn = tips["REDHAWKMOD-BURN.description"]
        for n in ("Decay", "ScorchedAt", "BlazingAt", "BlazingSpread"):
            self.assertRegex(burn, rf"\b{value(n)}\b", n)
        for band in ("1-5", "6-10", "11-15", "16-25", "26"):
            self.assertIn(band, tips["REDHAWKMOD-THREAT.description"])
        self.assertIn("30%", tips["REDHAWKMOD-WEAK_SPOT.description"])
        powers = loc("powers")
        self.assertIn("Scorched", powers["REDHAWKMOD-BURN_POWER.description"])

    def test_every_power_has_a_name_and_description(self):
        powers = loc("powers")
        for name, _ in classes("Powers"):
            for part in (".title", ".description", ".smartDescription"):
                self.assertTrue(powers.get(key(name) + part), name + part)

    def test_cards_relics_potions_and_powers_show_the_tooltips(self):
        for path in ("Cards/RedHawkModCard.cs", "Relics/RedHawkModRelic.cs", "Potions/RedHawkModPotion.cs", "Powers/RedHawkModPower.cs"):
            text = read(os.path.join(CODE, path))
            self.assertRegex(text, r"override IEnumerable<IHoverTip> ExtraHoverTips\s*=>\s*KeywordTips\.For", path)

    def test_retain_and_exhaust_are_not_written_twice(self):
        # the game prints these lines itself for cards that have the keyword
        cards = loc("cards")
        simmer = "RedHawkSimmerCard("
        for name, text in classes("Cards"):
            declared = re.search(r"CanonicalKeywords\s*=>\s*\[(.*?)\]", text, re.S)
            keywords = set(re.findall(r"CardKeyword\.(\w+)", declared[1])) if declared else ({"Retain"} if simmer in text else set())
            for word in keywords:
                self.assertNotRegex(cards[key(name) + ".description"], rf"(?m)^{word}\.", name)
            for word in ("Retain", "Exhaust"):  # nothing may lose the keyword along with its text
                if simmer in text and word == "Retain":
                    self.assertIn("Retain", keywords, name + " is a Simmer card and must keep Retain")

    def test_cards_that_exhaust_or_retain_still_have_the_keyword(self):
        want = {"Wingspan": "Exhaust", "SharedSkies": "Exhaust", "FeatherDart": "Retain", "Smolder": "Retain", "ShockwaveRising": "Exhaust"}
        for name, word in want.items():
            self.assertIn(f"CardKeyword.{word}", read(os.path.join(CODE, "Cards", name + ".cs")), name)
        self.assertIn("CardKeyword.Retain", read(os.path.join(CODE, "Cards", "ShockwaveRising.cs")))


if __name__ == "__main__":
    unittest.main()
