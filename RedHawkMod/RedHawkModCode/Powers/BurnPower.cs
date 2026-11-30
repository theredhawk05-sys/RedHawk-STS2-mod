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

/// <summary>Enemy debuff. Start of its turn: takes damage equal to stacks, then loses a quarter of them, rounded down.</summary>
public sealed class BurnPower : RedHawkModPower
{
    public override PowerType Type => PowerType.Debuff;
    public override PowerStackType StackType => PowerStackType.Counter;

    public override Task AfterApplied(Creature? applier, CardModel? cardSource)
    {
        BurnAura.Ensure(Owner);
        return Task.CompletedTask;
    }

    /// <summary>Scorched (Burn 5+): attacks from the player's side deal +25% to this creature.</summary>
    public override decimal ModifyDamageMultiplicative(Creature? target, decimal amount, ValueProp props, Creature? dealer, CardModel? cardSource, CardPlay? cardPlay)
    {
        if (target != Owner || dealer == null || dealer.Side == Owner.Side || !props.IsPoweredAttack()) return 1m;
        return BurnRules.DamageMultiplier(Amount);
    }

    public override async Task AfterSideTurnStart(CombatSide side, IReadOnlyList<Creature> participants, ICombatState combatState)
    {
        if (!participants.Contains(Owner)) return;
        bool ever = combatState.GetOpponentsOf(Owner).Any(c => c.IsAlive && c.GetPowerAmount<EverburnPower>() > 0);
        bool lingering = combatState.GetOpponentsOf(Owner).Any(c => c.IsAlive && c.GetPowerAmount<LingeringFlamePower>() > 0);
        var (damage, next) = BurnRules.Tick(Amount, ever, lingering);
        if (damage <= 0) return;
        Flash();
        RedHawkVfx.Spawn(VfxKind.BurnTick, Owner, Owner);
        Audio.RedHawkSfx.Play(RedSfx.Burn);
        bool core = combatState.GetOpponentsOf(Owner).Any(c => RedHawkModRelic.Held<ShockwaveCore>(c) != null);
        await CreatureCmd.Damage(new ThrowingPlayerChoiceContext(), Owner, ItemRules.ShockwaveTick(damage, core), ValueProp.Unblockable | ValueProp.Unpowered, null, null);
        bool blazing = BurnRules.IsBlazing(Amount);
        // damage is the stack count at tick time, so this is how many stacks fade (the power goes away at 0)
        for (int drop = damage - next; drop > 0 && Owner.IsAlive; drop--) await PowerCmd.Decrement(this);
        if (blazing && Owner.IsAlive)
        {
            // Blazing: spread to the other enemy with the least Burn.
            var other = combatState.HittableEnemies.Where(c => c != Owner && c.IsAlive).OrderBy(c => c.GetPowerAmount<BurnPower>()).FirstOrDefault();
            if (other != null) await PowerCmd.Apply<BurnPower>(new ThrowingPlayerChoiceContext(), other, BurnRules.BlazingSpread, null, null);
        }
    }
}
