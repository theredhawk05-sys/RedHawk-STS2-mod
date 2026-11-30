using MegaCrit.Sts2.Core.Entities.Cards;
using MegaCrit.Sts2.Core.Entities.Players;
using MegaCrit.Sts2.Core.Logging;
using MegaCrit.Sts2.Core.Models;
using MegaCrit.Sts2.Core.GameActions.Multiplayer;
using MegaCrit.Sts2.Core.Localization.DynamicVars;
using RedHawkMod.RedHawkModCode.Logic;
using RedHawkMod.RedHawkModCode.Vfx;
using RedHawkMod.RedHawkModCode.Relics;

namespace RedHawkMod.RedHawkModCode.Cards;

/// <summary>
/// Retain card that gains its "Simmer" amount (to Damage or Block) for every turn it stays in hand; call SimmerReset() when played.
/// </summary>
public abstract class RedHawkSimmerCard(int cost, CardType type, CardRarity rarity, TargetType target) :
    RedHawkModCard(cost, type, rarity, target)
{
    private int _bonus;

    protected abstract DynamicVar Grown { get; }

    public override IEnumerable<CardKeyword> CanonicalKeywords => [CardKeyword.Retain];

    // Grow in AfterFlush, not OnTurnEndInHand: HasTurnEndInHandEffect makes the game play the card out and
    // discard it at end of turn (like Burn status cards), which silently broke Retain.
    public override Task AfterFlush(PlayerChoiceContext choiceContext, Player player, IReadOnlyCollection<CardModel> flushedCards, IReadOnlyCollection<CardModel> retainedCards)
    {
        if (player != Owner || !retainedCards.Contains(this)) return Task.CompletedTask;
        int per = ItemRules.CandleGrowth((int)DynamicVars["Simmer"].BaseValue, RedHawkModRelic.Held<FiveHourCandle>(Owner.Creature) != null);
        int next = SimmerRules.GrowIfRetained(_bonus, per, true);
        Grown.BaseValue += next - _bonus;
        SimmerPopup.Show(Owner.Creature, _bonus, next);
        _bonus = next;
        Log.Info($"[RedHawk] Simmer {Id.Entry}: retained, bonus now {_bonus}");
        return Task.CompletedTask;
    }

    /// <summary>Gain extra Simmer now (Hold the Flame, Pilot Light).</summary>
    public void SimmerBoost(int extra)
    {
        int next = SimmerRules.Boost(_bonus, extra);
        Grown.BaseValue += next - _bonus;
        SimmerPopup.Show(Owner.Creature, _bonus, next);
        _bonus = next;
    }

    protected void SimmerReset()
    {
        Grown.BaseValue -= _bonus;
        _bonus = SimmerRules.Reset();
    }
}
