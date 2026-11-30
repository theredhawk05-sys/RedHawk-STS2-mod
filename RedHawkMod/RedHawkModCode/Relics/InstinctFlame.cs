using MegaCrit.Sts2.Core.Combat;
using MegaCrit.Sts2.Core.Commands;
using MegaCrit.Sts2.Core.Entities.Creatures;
using MegaCrit.Sts2.Core.Entities.Relics;
using MegaCrit.Sts2.Core.GameActions.Multiplayer;
using MegaCrit.Sts2.Core.Localization.DynamicVars;
using RedHawkMod.RedHawkModCode.Logic;
using RedHawkMod.RedHawkModCode.Powers;

namespace RedHawkMod.RedHawkModCode.Relics;

/// <summary>Melted Bullet (key instinct_flame, Intercept boss relic): the first hit Intercept catches each turn deals 0 instead of half,
/// and every attacker Intercept catches gains Burn. FireInterceptPower reads it.</summary>
public sealed class InstinctFlame : RedHawkModRelic
{
    public override RelicRarity Rarity => RelicRarity.Rare;

    protected override IEnumerable<DynamicVar> CanonicalVars => [new DynamicVar("Burn", 3m)];

    private bool _usedThisTurn;

    /// <summary>Should the hit now being caught be stopped completely?</summary>
    public bool StopsNextHit => ItemRules.BulletStops(true, _usedThisTurn);

    public override Task AfterSideTurnEnd(PlayerChoiceContext choiceContext, CombatSide side, IEnumerable<Creature> participants)
    {
        if (side != Owner.Creature.Side) _usedThisTurn = false;
        return Task.CompletedTask;
    }

    /// <summary>Called by FireInterceptPower after it catches a hit.</summary>
    public async Task OnCatch(PlayerChoiceContext choiceContext, Creature attacker, bool stopped)
    {
        if (stopped) _usedThisTurn = true;
        if (!attacker.IsAlive) return;
        Flash();
        await PowerCmd.Apply<BurnPower>(choiceContext, attacker, DynamicVars["Burn"].BaseValue, Owner.Creature, null);
    }
}
