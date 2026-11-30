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

/// <summary>At end of turn, retained Simmer cards gain Simmer (stacks) extra.</summary>
public sealed class PilotLightPower : RedHawkModPower
{
    public override PowerType Type => PowerType.Buff;
    public override PowerStackType StackType => PowerStackType.Counter;

    public override Task AfterFlush(PlayerChoiceContext choiceContext, Player player, IReadOnlyCollection<CardModel> flushedCards, IReadOnlyCollection<CardModel> retainedCards)
    {
        if (player.Creature != Owner) return Task.CompletedTask;
        int extra = RetainRules.PilotLightExtra(Amount);
        foreach (var c in retainedCards)
            if (c is RedHawkSimmerCard s) s.SimmerBoost(extra);
        Flash();
        return Task.CompletedTask;
    }
}
