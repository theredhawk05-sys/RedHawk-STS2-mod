using MegaCrit.Sts2.Core.Commands;
using MegaCrit.Sts2.Core.Entities.Creatures;
using MegaCrit.Sts2.Core.Entities.Players;
using MegaCrit.Sts2.Core.Entities.Powers;
using MegaCrit.Sts2.Core.GameActions.Multiplayer;
using RedHawkMod.RedHawkModCode.Logic;

namespace RedHawkMod.RedHawkModCode.Powers;

/// <summary>Start of your turn: if you have no Intercept, gain Intercept equal to stacks.</summary>
public sealed class RingOfFirePower : RedHawkModPower
{
    public override PowerType Type => PowerType.Buff;
    public override PowerStackType StackType => PowerStackType.Counter;

    public override async Task AfterPlayerTurnStart(PlayerChoiceContext choiceContext, Player player)
    {
        if (player.Creature != Owner) return;
        int gain = InterceptRules.RingOfFireGain(Owner.GetPowerAmount<FireInterceptPower>(), Amount);
        if (gain <= 0) return;
        Flash();
        await PowerCmd.Apply<FireInterceptPower>(choiceContext, Owner, gain, Owner, null);
    }
}
