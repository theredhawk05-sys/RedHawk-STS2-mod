using MegaCrit.Sts2.Core.Commands;
using MegaCrit.Sts2.Core.Commands.Builders;
using MegaCrit.Sts2.Core.Entities.Cards;
using MegaCrit.Sts2.Core.Entities.Creatures;
using MegaCrit.Sts2.Core.Entities.Powers;
using MegaCrit.Sts2.Core.GameActions.Multiplayer;
using MegaCrit.Sts2.Core.Logging;
using MegaCrit.Sts2.Core.Models;
using MegaCrit.Sts2.Core.ValueProps;
using RedHawkMod.RedHawkModCode.Logic;
using RedHawkMod.RedHawkModCode.Vfx;

namespace RedHawkMod.RedHawkModCode.Powers;

/// <summary>Player buff. Each enemy attack hit that reaches you is halved and uses 1 stack.</summary>
public sealed class FlightPower : RedHawkModPower
{
    public override PowerType Type => PowerType.Buff;
    public override PowerStackType StackType => PowerStackType.Counter;

    public override Task AfterApplied(Creature? applier, CardModel? cardSource)
    {
        FlightHover.Ensure(Owner);
        // Only runs when Flight is first gained (not on extra stacks): his take-off.
        if (Owner.Player?.Character is Character.RedHawk) Audio.RedHawkSfx.Play(RedSfx.TakeOff);
        return Task.CompletedTask;
    }

    private bool IsIncomingAttack(Creature? target, ValueProp props, Creature? dealer) =>
        target == Owner && dealer != null && dealer != Owner && props.IsPoweredAttack();

    // True only while an enemy AttackCommand is resolving, so intent previews keep the full number.
    private bool _realAttack;
    private int _hit, _after;

    /// <summary>The hit now resolving will spend a Flight stack (read by Vfx/HurtAnim before AfterDamageReceived).</summary>
    internal bool SpendsOnThisHit => _hit > 0;

    public override Task BeforeAttack(AttackCommand command)
    {
        if (command.Attacker != null && command.Attacker.Side != Owner.Side) _realAttack = true;
        return Task.CompletedTask;
    }

    public override Task AfterAttack(PlayerChoiceContext choiceContext, AttackCommand command)
    {
        _realAttack = false;
        return Task.CompletedTask;
    }

    public override decimal ModifyDamageMultiplicative(Creature? target, decimal amount, ValueProp props, Creature? dealer, CardModel? cardSource, CardPlay? cardPlay)
    {
        if (!IsIncomingAttack(target, props, dealer) || amount <= 0m || !_realAttack) return 1m;
        int hit = (int)amount;
        int after = FlightRules.HitAfterFlight(hit, Amount, true, Owner.GetPowerAmount<AscendantPower>() > 0);
        _hit = hit; _after = after;
        return after / amount;
    }

    public override async Task AfterDamageReceived(PlayerChoiceContext choiceContext, Creature target, DamageResult result, ValueProp props, Creature? dealer, CardModel? cardSource)
    {
        if (!IsIncomingAttack(target, props, dealer) || _hit <= 0) return;
        int saved = FlightRules.Saved(_hit, _after);
        Log.Info($"[RedHawk] Flight: {dealer!.Name} hit for {_hit}, Flight cut it to {_after} ({result.BlockedDamage} blocked), Flight {Amount} -> {Amount - 1}");
        _hit = 0; _after = 0;
        Flash();
        RedHawkVfx.Spawn(VfxKind.FlightAbsorb, Owner, Owner);
        FlightPopup.Show(Owner, saved);
        var feather = Relics.RedHawkModRelic.Held<Relics.HawksFeather>(Owner);
        bool catchFall = feather?.WillCatch(Amount) == true;
        await PowerCmd.Decrement(this);
        if (catchFall) await feather!.Catch(choiceContext);
    }
}
