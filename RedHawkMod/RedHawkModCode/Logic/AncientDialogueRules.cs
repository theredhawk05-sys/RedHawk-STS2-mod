namespace RedHawkMod.RedHawkModCode.Logic;

/// <summary>Which of RedHawk's own conversations an ancient may use (pure).</summary>
public static class AncientDialogueRules
{
    /// <summary>
    /// Indices to pick from, given each conversation's visit number and how often RedHawk has met this ancient.
    /// The one written for this visit wins; otherwise any already reached (or any at all if none is).
    /// </summary>
    public static IReadOnlyList<int> Pick(IReadOnlyList<int?> visitIndices, int charVisits)
    {
        var all = Enumerable.Range(0, visitIndices.Count).ToList();
        var exact = all.Where(i => visitIndices[i] == charVisits).ToList();
        if (exact.Count > 0) return exact;
        var reached = all.Where(i => visitIndices[i] is not { } v || v <= charVisits).ToList();
        return reached.Count > 0 ? reached : all;
    }
}
