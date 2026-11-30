using MegaCrit.Sts2.Core.Commands;
using MegaCrit.Sts2.Core.Entities.Players;
using MegaCrit.Sts2.Core.Entities.Relics;
using MegaCrit.Sts2.Core.GameActions.Multiplayer;
using MegaCrit.Sts2.Core.Localization.DynamicVars;
using RedHawkMod.RedHawkModCode.Logic;

namespace RedHawkMod.RedHawkModCode.Relics;

/// <summary>Dad's Coffee Mug (key cinder_charm): on turn 3 of each combat ("working late"), gain Energy and draw.</summary>
public sealed class CinderCharm : RedHawkModRelic
{
    public override RelicRarity Rarity => RelicRarity.Common;

    protected override IEnumerable<DynamicVar> CanonicalVars => [new DynamicVar("Turn", 3m), new EnergyVar(1), new CardsVar(1)];

    public override async Task AfterPlayerTurnStart(PlayerChoiceContext choiceContext, Player player)
    {
        if (player != Owner || Owner.Creature.CombatState == null) return;
        if (!ItemRules.IsRound(Owner.Creature.CombatState.RoundNumber, (int)DynamicVars["Turn"].BaseValue)) return;
        Flash();
        await PlayerCmd.GainEnergy(DynamicVars.Energy.BaseValue, Owner);
        await CardPileCmd.Draw(choiceContext, DynamicVars.Cards.BaseValue, Owner);
    }
}
