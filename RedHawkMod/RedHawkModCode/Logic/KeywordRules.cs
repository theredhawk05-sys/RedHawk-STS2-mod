using System.Text.RegularExpressions;

namespace RedHawkMod.RedHawkModCode.Logic;

/// <summary>Which keywords a description mentions, so the matching tooltips can be shown (pure).</summary>
public static class KeywordRules
{
    private static readonly (string Term, Regex Pattern)[] All =
    [
        ("BURN", new(@"\bBurn\b")),
        ("FLIGHT", new(@"\bFlight\b")),
        ("INTERCEPT", new(@"\b[Ii]ntercept(ed)?\b")),
        ("SIMMER", new(@"\bSimmer\b")),
        ("THREAT", new(@"\bThreat\b")),
        ("WEAK_SPOT", new(@"\bWeak Spot\b")),
        ("PILOT_LIGHT", new(@"\bPilot Light\b")),
        ("WEAK", new(@"\bWeak\b(?! Spot)")),           // the game's debuff
        ("VULNERABLE", new(@"\bVulnerable\b")),
        ("RETAIN", new(@"\bRetain(ed)?\b")),
    ];

    // {Burn:diff()} and nested {Cards:plural:card|cards} are variables, not words the player reads as keywords
    private static readonly Regex Variable = new(@"\{(?>[^{}]+|\{(?<d>)|\}(?<-d>))*(?(d)(?!))\}");

    /// <summary>Keyword ids in reading order, each once; <paramref name="self"/> is left out.</summary>
    public static IReadOnlyList<string> Terms(string rawText, string? self = null)
    {
        var text = Variable.Replace(rawText ?? "", " ");
        return All.Select(k => (k.Term, Match: k.Pattern.Match(text)))
            .Where(k => k.Match.Success && k.Term != self)
            .OrderBy(k => k.Match.Index)
            .Select(k => k.Term)
            .ToList();
    }

    /// <summary>"REDHAWKMOD-FIRE_INTERCEPT_POWER" -> "INTERCEPT": the term a power's own tooltip already explains.</summary>
    public static string SelfTerm(string powerId)
    {
        var name = powerId[(powerId.IndexOf('-') + 1)..];
        if (name.EndsWith("_POWER")) name = name[..^"_POWER".Length];
        return name == "FIRE_INTERCEPT" ? "INTERCEPT" : name;
    }
}
