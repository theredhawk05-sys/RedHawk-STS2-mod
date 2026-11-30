using EpochLib;
using RedHawkMod.RedHawkModCode.Cards;
using RedHawkMod.RedHawkModCode.Character;
using RedHawkMod.RedHawkModCode.Potions;
using RedHawkMod.RedHawkModCode.Relics;

namespace RedHawkMod.RedHawkModCode.Epochs;

/// <summary>RedHawk's six epochs (3 cards, 2 relics, 1 potion, same shape as the base-game characters), run by EpochLib.</summary>
public static class RedHawkEpochs
{
    public static void Register() => EpochLib.Epochs.Register(new EpochTrack(MainFile.ModId, "RedHawk", typeof(Character.RedHawk),
    [
        new("REDHAWK1", "The Fire Remembers", "Three new cards.", [Requirement.Runs(2)], [typeof(Wildfire), typeof(Slipstream), typeof(Retaliate)]),
        new("REDHAWK2", "Things From Home", "Three new relics.", [Requirement.Runs(3)], [typeof(CinderCharm), typeof(HawksFeather), typeof(HeatPlate)]),
        new("REDHAWK3", "The Dojo Desk", "Three new potions.", [Requirement.Wins(1)], [typeof(ScoutsDrop), typeof(PilotLightVial), typeof(PhoenixAsh)]),
        new("REDHAWK4", "Storm Front", "Three new cards.", [Requirement.Wins(2)], [typeof(Meltdown), typeof(Skyfall), typeof(Stormfront)]),
        new("REDHAWK5", "Five Hours", "Three new relics.", [Requirement.Wins(3)], [typeof(KoujisWatch), typeof(SittingStone), typeof(GemFragment)]),
        new("REDHAWK6", "Wrath of the Fireball", "Three new cards.", [Requirement.Wins(5)], [typeof(WrathOfTheFireball), typeof(ReturnedToSender), typeof(WingsForm)]),
    ], LegacySavePath: "user://redhawk_epochs.txt"));
}
