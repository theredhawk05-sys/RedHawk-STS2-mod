using MegaCrit.Sts2.Core.Commands;
using MegaCrit.Sts2.Core.Entities.Cards;
using MegaCrit.Sts2.Core.Entities.Creatures;
using MegaCrit.Sts2.Core.Entities.Players;
using MegaCrit.Sts2.Core.Entities.Powers;
using MegaCrit.Sts2.Core.GameActions.Multiplayer;
using MegaCrit.Sts2.Core.Models;
using RedHawkMod.RedHawkModCode.Cards;
using RedHawkMod.RedHawkModCode.Logic;

namespace RedHawkMod.RedHawkModCode.Powers;

/// <summary>Retained cards give Burn (stacks) when played.</summary>
public sealed class PatientFlamePower : RedHawkModPower
{
    public override PowerType Type => PowerType.Buff;
    public override PowerStackType StackType => PowerStackType.Counter;

    public override async Task AfterCardPlayed(PlayerChoiceContext choiceContext, CardPlay cardPlay)
    {
        if (cardPlay.Card.Owner.Creature != Owner) return;
        int burn = RetainRules.PatientFlameBurn(cardPlay.Card.ShouldRetainThisTurn, Amount);
        if (burn <= 0) return;
        Flash();
        if (cardPlay.Target != null)
            await PowerCmd.Apply<BurnPower>(choiceContext, cardPlay.Target, burn, Owner, cardPlay.Card);
        else
            foreach (var e in Owner.CombatState!.HittableEnemies.ToList())
                await PowerCmd.Apply<BurnPower>(choiceContext, e, burn, Owner, cardPlay.Card);
    }
}
