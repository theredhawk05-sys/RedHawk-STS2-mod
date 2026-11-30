"""RedHawk uses EpochLib: same six epochs and requirements as before, old save imported. Run: python tools/test_epochs.py"""
import json, os, re, unittest

MOD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "RedHawkMod")


def read(*parts):
    with open(os.path.join(MOD, *parts), encoding="utf-8-sig") as f:
        return f.read()


class RedHawkOnEpochLib(unittest.TestCase):
    def test_same_six_epochs_with_the_same_requirements(self):
        cs = read("RedHawkModCode", "Epochs", "RedHawkEpochs.cs")
        got = re.findall(r'new\("(REDHAWK\d)",[^\n]*?Requirement\.(\w+)\((\d+)\)', cs)
        self.assertEqual(got, [("REDHAWK1", "Runs", "2"), ("REDHAWK2", "Runs", "3"), ("REDHAWK3", "Wins", "1"),
                               ("REDHAWK4", "Wins", "2"), ("REDHAWK5", "Wins", "3"), ("REDHAWK6", "Wins", "5")])
        self.assertEqual(len(re.findall(r"typeof\((?!RedHawk\))\w+\)", cs)), 18)  # three items each
        self.assertIn('"user://redhawk_epochs.txt"', cs)  # players keep their progress

    def test_registers_at_startup_and_leaves_locking_to_the_library(self):
        self.assertIn("RedHawkEpochs.Register()", read("RedHawkModCode", "MainFile.cs"))
        for pool in ("Card", "Relic", "Potion"):
            self.assertNotIn("IsLocked", read("RedHawkModCode", "Character", f"RedHawkMod{pool}Pool.cs"))
        for gone in ("Epochs/EpochStore.cs", "Epochs/EpochScreen.cs", "Logic/EpochRules.cs"):
            self.assertFalse(os.path.exists(os.path.join(MOD, "RedHawkModCode", gone)), gone)

    def test_manifest_requires_the_library(self):
        deps = {d["id"]: d["min_version"] for d in json.loads(read("RedHawkMod.json"))["dependencies"]}
        self.assertEqual(deps["EpochLib"], "0.1.0")
        self.assertIn("BaseLib", deps)
        self.assertRegex(read("RedHawkMod.csproj"), r'ProjectReference Include="\.\.\\EpochLib\\EpochLib\.csproj" Private="false"')


if __name__ == "__main__":
    unittest.main()
