using MegaCrit.Sts2.Core.Commands;
using MegaCrit.Sts2.Core.Entities.Players;
using MegaCrit.Sts2.Core.Entities.Powers;
using MegaCrit.Sts2.Core.GameActions.Multiplayer;

namespace RedHawkMod.RedHawkModCode.Powers;

/// <summary>Start of each of your turns, gain Flight equal to stacks.</summary>
public sealed class WingsFormPower : RedHawkModPower
{
    public override PowerType Type => PowerType.Buff;
    public override PowerStackType StackType => PowerStackType.Counter;

    public override async Task AfterPlayerTurnStart(PlayerChoiceContext choiceContext, Player player)
    {
        if (player.Creature != Owner) return;
        Flash();
        await PowerCmd.Apply<FlightPower>(choiceContext, Owner, Amount, Owner, null);
    }
}
