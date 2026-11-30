using MegaCrit.Sts2.Core.Combat;
using MegaCrit.Sts2.Core.Commands;
using MegaCrit.Sts2.Core.Entities.Cards;
using MegaCrit.Sts2.Core.Entities.Creatures;
using MegaCrit.Sts2.Core.Entities.Players;
using MegaCrit.Sts2.Core.Entities.Powers;
using MegaCrit.Sts2.Core.GameActions.Multiplayer;
using MegaCrit.Sts2.Core.Models;
using MegaCrit.Sts2.Core.ValueProps;
using RedHawkMod.RedHawkModCode.Logic;
using RedHawkMod.RedHawkModCode.Vfx;

namespace RedHawkMod.RedHawkModCode.Powers;

/// <summary>Start of your turn: gain stacks Flight per 5 total enemy Burn.</summary>
public sealed class ThermalPower : RedHawkModPower
{
    public override PowerType Type => PowerType.Buff;
    public override PowerStackType StackType => PowerStackType.Counter;

    public override async Task AfterPlayerTurnStart(PlayerChoiceContext choiceContext, Player player)
    {
        if (player.Creature != Owner || Owner.CombatState == null) return;
        int total = Owner.CombatState.HittableEnemies.Sum(e => e.GetPowerAmount<BurnPower>());
        int gain = FlightRules.ThermalGain(total, Amount);
        if (gain <= 0) return;
        Flash();
        await PowerCmd.Apply<FlightPower>(choiceContext, Owner, gain, Owner, null);
    }
}
