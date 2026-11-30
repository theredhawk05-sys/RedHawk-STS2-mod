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

/// <summary>End of your turn: a random enemy gains Burn equal to stacks.</summary>
public sealed class SlowRoastPower : RedHawkModPower
{
    public override PowerType Type => PowerType.Buff;
    public override PowerStackType StackType => PowerStackType.Counter;

    public override async Task AfterSideTurnEnd(PlayerChoiceContext choiceContext, CombatSide side, IEnumerable<Creature> participants)
    {
        if (!participants.Contains(Owner) || Owner.Player == null || Owner.CombatState == null) return;
        var enemies = Owner.CombatState.HittableEnemies;
        if (enemies.Count == 0) return;
        var target = Owner.Player.RunState.Rng.CombatTargets.NextItem(enemies);
        if (target == null) return;
        Flash();
        RedHawkVfx.Spawn(VfxKind.BurnTick, Owner, target);
        await PowerCmd.Apply<BurnPower>(choiceContext, target, Amount, Owner, null);
    }
}
