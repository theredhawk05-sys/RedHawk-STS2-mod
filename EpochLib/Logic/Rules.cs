namespace EpochLib;

/// <summary>Unlock rules with no game references (unit tested).</summary>
public static class Rules
{
    private static int Value(Requirement r, Progress p) => r.Kind switch
    {
        RequirementKind.Runs => p.Runs,
        RequirementKind.Wins => p.Wins,
        RequirementKind.AscensionWin => p.BestAscension,
        RequirementKind.EliteKills => p.EliteKills,
        RequirementKind.BossKills => p.BossKills,
        _ => p.Counters.GetValueOrDefault(r.Key),
    };

    public static bool IsMet(Requirement r, Progress p) => Value(r, p) >= r.Target;

    public static bool IsUnlocked(ModEpoch e, Progress p) => p.Unlocked.Contains(e.Id) || e.Requirements.All(r => IsMet(r, p));

    /// <summary>Marks every newly earned epoch as unlocked and returns them (each only once).</summary>
    public static List<ModEpoch> Claim(IEnumerable<ModEpoch> epochs, Progress p)
    {
        var fresh = epochs.Where(e => !p.Unlocked.Contains(e.Id) && IsUnlocked(e, p)).ToList();
        foreach (var e in fresh) p.Unlocked.Add(e.Id);
        return fresh;
    }

    /// <summary>Unlocks every epoch regardless of requirements (the game's "unlock all"); returns the newly unlocked ones.</summary>
    public static List<ModEpoch> UnlockAll(IEnumerable<ModEpoch> epochs, Progress p)
    {
        var fresh = epochs.Where(e => !p.Unlocked.Contains(e.Id)).ToList();
        foreach (var e in fresh) p.Unlocked.Add(e.Id);
        return fresh;
    }

    public static void RecordRun(Progress p, bool won, int ascension)
    {
        p.Runs++;
        if (!won) return;
        p.Wins++;
        p.BestAscension = Math.Max(p.BestAscension, ascension);
    }

    public static void RecordKill(Progress p, bool boss)
    {
        if (boss) p.BossKills++;
        else p.EliteKills++;
    }

    public static void Add(Progress p, string key, int amount)
    {
        if (amount <= 0) return;
        p.Counters[key] = (int)Math.Min(int.MaxValue, (long)p.Counters.GetValueOrDefault(key) + amount);
    }

    private static string Plural(int n, string one, string many) => n == 1 ? one : many;

    /// <summary>Player-facing line such as "Play 3 runs (1/3)".</summary>
    public static string Text(Requirement r, Progress p)
    {
        int n = r.Target;
        if (r.Kind == RequirementKind.AscensionWin)
            return $"Win a run on Ascension {n} or higher (best: {(p.BestAscension < 0 ? "none" : p.BestAscension.ToString())})";
        string what = r.Kind switch
        {
            RequirementKind.Runs => $"Play {n} {Plural(n, "run", "runs")}",
            RequirementKind.Wins => $"Win {n} {Plural(n, "run", "runs")}",
            RequirementKind.EliteKills => $"Defeat {n} {Plural(n, "elite", "elites")}",
            RequirementKind.BossKills => $"Defeat {n} {Plural(n, "boss", "bosses")}",
            _ => r.Label,
        };
        return $"{what} ({Math.Min(Value(r, p), n)}/{n})";
    }

    /// <summary>0..1: average progress over the epoch's requirements.</summary>
    public static double Fraction(ModEpoch e, Progress p)
    {
        if (e.Requirements.Length == 0 || IsUnlocked(e, p)) return 1.0;
        return e.Requirements.Average(r => IsMet(r, p) ? 1.0 : Math.Clamp((double)Value(r, p) / Math.Max(1, r.Target), 0.0, 1.0));
    }

    /// <summary>"HawksFeather" becomes "Hawks Feather".</summary>
    public static string Humanize(string typeName)
    {
        var sb = new System.Text.StringBuilder();
        for (int i = 0; i < typeName.Length; i++)
        {
            if (i > 0 && char.IsUpper(typeName[i]) && !char.IsUpper(typeName[i - 1])) sb.Append(' ');
            sb.Append(typeName[i]);
        }
        return sb.ToString();
    }
}
