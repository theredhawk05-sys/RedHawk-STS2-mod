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
using RedHawkMod.RedHawkModCode.Threat;
using RedHawkMod.RedHawkModCode.Vfx;

namespace RedHawkMod.RedHawkModCode.Powers;

/// <summary>Start of your turn: gain Flight and Intercept (stacks) and give a random enemy Burn (twice stacks).</summary>
public sealed class MastersFlamePower : RedHawkModPower
{
    public override PowerType Type => PowerType.Buff;
    public override PowerStackType StackType => PowerStackType.Counter;

    public override async Task AfterPlayerTurnStart(PlayerChoiceContext choiceContext, Player player)
    {
        if (player.Creature != Owner || Owner.CombatState == null) return;
        Flash();
        await PowerCmd.Apply<FlightPower>(choiceContext, Owner, Amount, Owner, null);
        await PowerCmd.Apply<FireInterceptPower>(choiceContext, Owner, Amount, Owner, null);
        var enemies = Owner.CombatState.HittableEnemies;
        if (enemies.Count == 0 || Owner.Player == null) return;
        var target = Owner.Player.RunState.Rng.CombatTargets.NextItem(enemies);
        if (target == null) return;
        RedHawkVfx.Spawn(VfxKind.BurnTick, Owner, target);
        await PowerCmd.Apply<BurnPower>(choiceContext, target, AncientRules.MastersFlameBurn(Amount), Owner, null);
    }
}
