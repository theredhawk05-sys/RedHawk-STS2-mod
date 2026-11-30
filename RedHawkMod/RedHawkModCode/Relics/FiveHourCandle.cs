using MegaCrit.Sts2.Core.Commands;
using MegaCrit.Sts2.Core.Entities.Cards;
using MegaCrit.Sts2.Core.Entities.Players;
using MegaCrit.Sts2.Core.Entities.Relics;
using MegaCrit.Sts2.Core.GameActions.Multiplayer;
using MegaCrit.Sts2.Core.Localization.DynamicVars;
using RedHawkMod.RedHawkModCode.Cards;
using RedHawkMod.RedHawkModCode.Logic;

namespace RedHawkMod.RedHawkModCode.Relics;

/// <summary>Simmer boss relic: Simmer cards grow twice as much (RedHawkSimmerCard reads it); the first Simmer card played each turn draws 1.</summary>
public sealed class FiveHourCandle : RedHawkModRelic
{
    public override RelicRarity Rarity => RelicRarity.Rare;

    protected override IEnumerable<DynamicVar> CanonicalVars => [new DynamicVar("Mult", 2m), new CardsVar(1)];

    private int _simmerPlayed;

    public override Task AfterPlayerTurnStart(PlayerChoiceContext choiceContext, Player player)
    {
        if (player == Owner) _simmerPlayed = 0;
        return Task.CompletedTask;
    }

    public override async Task AfterCardPlayed(PlayerChoiceContext choiceContext, CardPlay cardPlay)
    {
        if (cardPlay.Card.Owner != Owner || cardPlay.Card is not RedHawkSimmerCard) return;
        int draw = ItemRules.CandleDraw(_simmerPlayed, (int)DynamicVars.Cards.BaseValue);
        _simmerPlayed++;
        if (draw <= 0) return;
        Flash();
        await CardPileCmd.Draw(choiceContext, draw, Owner);
    }
}
