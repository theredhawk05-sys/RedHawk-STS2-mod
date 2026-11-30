namespace EpochLib;

/// <summary>What a <see cref="Requirement"/> counts.</summary>
public enum RequirementKind { Runs, Wins, AscensionWin, EliteKills, BossKills, Counter }

/// <summary>One condition of an epoch. Create with the static methods, e.g. <c>Requirement.Wins(2)</c>.</summary>
public sealed record Requirement
{
    public RequirementKind Kind { get; }
    /// <summary>How many are needed (for <see cref="RequirementKind.AscensionWin"/>: the ascension level).</summary>
    public int Target { get; }
    /// <summary>Counter name, only for custom counters.</summary>
    public string Key { get; }
    /// <summary>Player-facing text, only for custom counters.</summary>
    public string Label { get; }

    private Requirement(RequirementKind kind, int target, string key = "", string label = "")
    {
        if (target < (kind == RequirementKind.AscensionWin ? 0 : 1)) throw new ArgumentOutOfRangeException(nameof(target), "Requirement target is too small.");
        Kind = kind; Target = target; Key = key; Label = label;
    }

    /// <summary>Finish this many runs with the character (abandoned runs do not count).</summary>
    public static Requirement Runs(int count) => new(RequirementKind.Runs, count);
    /// <summary>Win this many runs.</summary>
    public static Requirement Wins(int count) => new(RequirementKind.Wins, count);
    /// <summary>Win a run at this ascension level or higher (0 = any win).</summary>
    public static Requirement AscensionWin(int level) => new(RequirementKind.AscensionWin, level);
    /// <summary>Win this many elite combats, across all runs.</summary>
    public static Requirement EliteKills(int count) => new(RequirementKind.EliteKills, count);
    /// <summary>Win this many boss combats, across all runs.</summary>
    public static Requirement BossKills(int count) => new(RequirementKind.BossKills, count);

    /// <summary>A custom challenge: your code adds to it with <c>Epochs.AddProgress(player, key, amount)</c>.</summary>
    /// <param name="key">Counter name, unique within your track. No <c>; , = :</c> characters.</param>
    /// <param name="target">Total needed, across all runs.</param>
    /// <param name="label">Shown to the player, e.g. "Apply 100 Burn".</param>
    public static Requirement Counter(string key, int target, string label)
    {
        Ids.Check(key, "Counter key");
        return new(RequirementKind.Counter, target, key, label);
    }
}

/// <summary>An unlockable step: its items stay out of the game until every requirement is met.</summary>
/// <param name="Id">Unique within the track; saved to disk, so do not rename it after release.</param>
/// <param name="Title">Shown on the Mod Unlocks screen.</param>
/// <param name="Description">Shown in the unlock popup, e.g. "Three new cards."</param>
/// <param name="Requirements">All must be met.</param>
/// <param name="Items">Your card, relic and potion classes, e.g. <c>typeof(MyCard)</c>.</param>
public sealed record ModEpoch(string Id, string Title, string Description, Requirement[] Requirements, Type[] Items);

/// <summary>One character's list of epochs.</summary>
/// <param name="Id">Unique across all mods (use your mod id); names the save file.</param>
/// <param name="Title">Tab name on the Mod Unlocks screen.</param>
/// <param name="Character">Your character class, e.g. <c>typeof(MyCharacter)</c>.</param>
/// <param name="Epochs">Shown left to right.</param>
/// <param name="LegacySavePath">Optional old save file to import once ("runs=..;wins=..;seen=.." format).</param>
public sealed record EpochTrack(string Id, string Title, Type Character, ModEpoch[] Epochs, string? LegacySavePath = null);

internal static class Ids
{
    private static readonly char[] Reserved = [';', ',', '=', ':', '\r', '\n'];

    public static void Check(string id, string what)
    {
        if (string.IsNullOrWhiteSpace(id) || id.IndexOfAny(Reserved) >= 0 || id != id.Trim())
            throw new ArgumentException($"{what} '{id}' must be non-empty and must not contain ; , = : or surrounding spaces.");
    }

    public static void CheckFileName(string id)
    {
        Check(id, "Track id");
        if (id.StartsWith('.') || !id.All(c => char.IsAsciiLetterOrDigit(c) || c is '_' or '-' or '.'))
            throw new ArgumentException($"Track id '{id}' may only use letters, digits, _ - and . (and cannot start with a dot).");
    }
}
