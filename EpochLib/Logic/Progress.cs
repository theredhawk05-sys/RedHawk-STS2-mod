namespace EpochLib;

/// <summary>A player's lifetime totals for one track.</summary>
public sealed class Progress
{
    public int Runs { get; set; }
    public int Wins { get; set; }
    public int EliteKills { get; set; }
    public int BossKills { get; set; }
    /// <summary>Highest ascension level won; -1 before the first win.</summary>
    public int BestAscension { get; set; } = -1;
    /// <summary>Custom counters by key.</summary>
    public Dictionary<string, int> Counters { get; } = new();
    /// <summary>Ids of epochs already unlocked (they stay unlocked).</summary>
    public HashSet<string> Unlocked { get; } = new();

    public string Serialize() =>
        $"runs={Runs};wins={Wins};elites={EliteKills};bosses={BossKills};asc={BestAscension};" +
        $"seen={string.Join(",", Unlocked)};counters={string.Join(",", Counters.Select(c => $"{c.Key}:{c.Value}"))}";

    /// <summary>Reads <see cref="Serialize"/> output; anything unreadable becomes zero.</summary>
    public static Progress Parse(string? text)
    {
        var p = new Progress();
        foreach (var part in (text ?? "").Split(';', StringSplitOptions.RemoveEmptyEntries))
        {
            var kv = part.Split('=', 2);
            if (kv.Length != 2) continue;
            var value = kv[1].Trim();
            switch (kv[0].Trim())
            {
                case "runs": p.Runs = Count(value); break;
                case "wins": p.Wins = Count(value); break;
                case "elites": p.EliteKills = Count(value); break;
                case "bosses": p.BossKills = Count(value); break;
                case "asc": p.BestAscension = int.TryParse(value, out var a) ? Math.Max(-1, a) : -1; break;
                case "seen":
                    foreach (var id in value.Split(',', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries)) p.Unlocked.Add(id);
                    break;
                case "counters":
                    foreach (var entry in value.Split(',', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries))
                    {
                        var c = entry.Split(':', 2);
                        if (c.Length == 2 && c[0].Length > 0 && int.TryParse(c[1], out var n) && n > 0) p.Counters[c[0]] = n;
                    }
                    break;
            }
        }
        return p;
    }

    private static int Count(string value) => int.TryParse(value, out var n) ? Math.Max(0, n) : 0;
}
