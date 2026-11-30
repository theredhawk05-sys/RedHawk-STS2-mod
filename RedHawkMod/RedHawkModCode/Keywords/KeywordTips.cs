using MegaCrit.Sts2.Core.Entities.Cards;
using MegaCrit.Sts2.Core.HoverTips;
using MegaCrit.Sts2.Core.Localization;
using MegaCrit.Sts2.Core.Models.Powers;
using RedHawkMod.RedHawkModCode.Logic;

namespace RedHawkMod.RedHawkModCode.Keywords;

/// <summary>
/// Hover tooltips for every keyword a card, relic, potion or power mentions. The mod's own keywords are described in
/// localization/eng/static_hover_tips.json; Weak, Vulnerable and Retain use the game's tooltips.
/// </summary>
public static class KeywordTips
{
    /// <param name="table">Localization table of the thing being hovered ("cards", "powers", ...).</param>
    /// <param name="id">Its model id entry.</param>
    /// <param name="self">A term to leave out (a power's own).</param>
    /// <param name="hasRetain">The game already shows the Retain tooltip for cards with that keyword.</param>
    public static IEnumerable<IHoverTip> For(string table, string id, string? self = null, bool hasRetain = false)
    {
        var tips = new List<IHoverTip>();
        try
        {
            foreach (var term in KeywordRules.Terms(new LocString(table, id + ".description").GetRawText(), self))
            {
                if (term == "RETAIN" && hasRetain) continue;
                tips.Add(term switch
                {
                    "WEAK" => HoverTipFactory.FromPower<WeakPower>(),
                    "VULNERABLE" => HoverTipFactory.FromPower<VulnerablePower>(),
                    "RETAIN" => HoverTipFactory.FromKeyword(CardKeyword.Retain),
                    _ => new HoverTip(
                        new LocString("static_hover_tips", $"REDHAWKMOD-{term}.title"),
                        new LocString("static_hover_tips", $"REDHAWKMOD-{term}.description")),
                });
            }
        }
        catch (Exception e) { MainFile.Logger.Info($"Keyword tooltips failed for {id}: {e.Message}"); }
        return tips;
    }
}
