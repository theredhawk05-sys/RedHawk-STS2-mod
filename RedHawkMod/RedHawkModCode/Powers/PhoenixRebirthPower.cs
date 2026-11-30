using MegaCrit.Sts2.Core.Commands;
using MegaCrit.Sts2.Core.Entities.Creatures;
using MegaCrit.Sts2.Core.Entities.Players;
using MegaCrit.Sts2.Core.Entities.Powers;
using MegaCrit.Sts2.Core.GameActions.Multiplayer;
using RedHawkMod.RedHawkModCode.Logic;

namespace RedHawkMod.RedHawkModCode.Powers;

/// <summary>Once per combat, when you would die, heal to 50% and gain Intercept 3.</summary>
public sealed class PhoenixRebirthPower : RedHawkModPower
{
    public override PowerType Type => PowerType.Buff;
    public override PowerStackType StackType => PowerStackType.Single;

    public override bool ShouldDie(Creature creature) => creature != Owner;

    public override async Task AfterPreventingDeath(Creature creature)
    {
        if (creature != Owner) return;
        Flash();
        await CreatureCmd.Heal(Owner, InterceptRules.PhoenixHeal(Owner.MaxHp));
        await PowerCmd.Apply<FireInterceptPower>(new ThrowingPlayerChoiceContext(), Owner, 3, Owner, null);
        await PowerCmd.Remove(this);
    }
}
