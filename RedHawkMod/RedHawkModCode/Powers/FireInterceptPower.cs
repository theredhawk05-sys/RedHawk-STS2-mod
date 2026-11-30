using MegaCrit.Sts2.Core.Combat;
using MegaCrit.Sts2.Core.Commands;
using MegaCrit.Sts2.Core.Entities.Cards;
using MegaCrit.Sts2.Core.Entities.Creatures;
using MegaCrit.Sts2.Core.Entities.Powers;
using MegaCrit.Sts2.Core.GameActions.Multiplayer;
using MegaCrit.Sts2.Core.Models;
using MegaCrit.Sts2.Core.ValueProps;
using RedHawkMod.RedHawkModCode.Logic;
using RedHawkMod.RedHawkModCode.Relics;
using RedHawkMod.RedHawkModCode.Vfx;

namespace RedHawkMod.RedHawkModCode.Powers;

/// <summary>Player buff (max 3). The next N enemy attack hits against you are halved (a quarter with Flight); each gives the
/// attacker Burn = a quarter of the hit. After the enemy turn ends, all stacks fade. Melted Bullet stops the first caught hit each turn.</summary>
public sealed class FireInterceptPower : RedHawkModPower
{
    public override PowerType Type => PowerType.Buff;
    public override PowerStackType StackType => PowerStackType.Counter;

    private int _lastHit;

    public override Task AfterApplied(Creature? applier, CardModel? cardSource)
    {
        InterceptRing.Ensure(Owner);
        ClampToCap();
        return Task.CompletedTask;
    }

    public override Task AfterPowerAmountChanged(PlayerChoiceContext choiceContext, PowerModel power, decimal amount, Creature? applier, CardModel? cardSource)
    {
        if (power == this) ClampToCap();
        return Task.CompletedTask;
    }

    private void ClampToCap()
    {
        int capped = InterceptRules.Capped(Amount);
        if (capped < Amount) SetAmount(capped);
    }

    private bool IsIncomingAttack(Creature? target, ValueProp props, Creature? dealer) =>
        target == Owner && dealer != null && dealer != Owner && props.IsPoweredAttack();

    public override decimal ModifyDamageMultiplicative(Creature? target, decimal amount, ValueProp props, Creature? dealer, CardModel? cardSource, CardPlay? cardPlay)
    {
        if (!IsIncomingAttack(target, props, dealer) || amount <= 0m) return 1m;
        _lastHit = (int)amount;
        // Melted Bullet: the first caught hit each turn is stopped completely.
        if (RedHawkModRelic.Held<InstinctFlame>(Owner)?.StopsNextHit == true) return 0m;
        return InterceptRules.Multiplier((int)amount);
    }

    public override async Task AfterDamageReceived(PlayerChoiceContext choiceContext, Creature target, DamageResult result, ValueProp props, Creature? dealer, CardModel? cardSource)
    {
        if (!IsIncomingAttack(target, props, dealer)) return;
        Flash();
        RedHawkVfx.Spawn(VfxKind.FlightAbsorb, Owner, Owner);
        int burn = InterceptRules.BurnForHit(_lastHit);
        InterceptTracker.For(Owner).Record(_lastHit);
        _lastHit = 0;
        int draw = Owner.GetPowerAmount<CinderAuraPower>();
        if (draw > 0 && Owner.Player != null) await CardPileCmd.Draw(choiceContext, draw, Owner.Player);
        int block = Owner.GetPowerAmount<PyreGuardPower>();
        if (block > 0) await CreatureCmd.GainBlock(Owner, block, ValueProp.Unpowered, null);
        if (burn > 0 && dealer!.IsAlive) await PowerCmd.Apply<BurnPower>(choiceContext, dealer, burn, Owner, null);
        var barrier = RedHawkModRelic.Held<HeatPlate>(Owner);
        if (barrier != null) await barrier.OnCatch();
        var bullet = RedHawkModRelic.Held<InstinctFlame>(Owner);
        if (bullet != null) await bullet.OnCatch(choiceContext, dealer!, bullet.StopsNextHit);
        await PowerCmd.Decrement(this);
    }

    /// <summary>End of the enemy turn (so before your turn-start powers): all stacks fade.</summary>
    public override async Task AfterSideTurnEnd(PlayerChoiceContext choiceContext, CombatSide side, IEnumerable<Creature> participants)
    {
        if (Owner.Side == side || Amount <= 0) return;
        int next = ItemRules.InterceptAfterEnemyTurn(Amount);
        for (int drop = Amount - next; drop > 0; drop--) await PowerCmd.Decrement(this);
    }
}
