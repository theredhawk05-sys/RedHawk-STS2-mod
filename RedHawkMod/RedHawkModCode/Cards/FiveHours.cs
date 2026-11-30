using MegaCrit.Sts2.Core.CardSelection;
using MegaCrit.Sts2.Core.Commands;
using MegaCrit.Sts2.Core.Entities.Cards;
using MegaCrit.Sts2.Core.Entities.Players;
using MegaCrit.Sts2.Core.Models;
using MegaCrit.Sts2.Core.GameActions.Multiplayer;
using MegaCrit.Sts2.Core.Localization.DynamicVars;
using MegaCrit.Sts2.Core.Models.Powers;
using MegaCrit.Sts2.Core.ValueProps;
using RedHawkMod.RedHawkModCode.Logic;
using RedHawkMod.RedHawkModCode.Powers;
using RedHawkMod.RedHawkModCode.Threat;
using RedHawkMod.RedHawkModCode.Vfx;

namespace RedHawkMod.RedHawkModCode.Cards;

public sealed class FiveHours() : RedHawkModCard(3, CardType.Skill, CardRarity.Rare, TargetType.AnyPlayer)
{
    public override bool GainsBlock => true;

    public override IEnumerable<CardKeyword> CanonicalKeywords => [CardKeyword.Retain];

    private int _turns;

    // AfterFlush, not OnTurnEndInHand: HasTurnEndInHandEffect makes the game discard the card at end of turn.
    public override Task AfterFlush(PlayerChoiceContext choiceContext, Player player, IReadOnlyCollection<CardModel> flushedCards, IReadOnlyCollection<CardModel> retainedCards)
    {
        if (player != Owner || !retainedCards.Contains(this)) return Task.CompletedTask;
        _turns++;
        int want = RetainRules.FiveHoursCost(EnergyCost.Canonical, _turns);
        int now = EnergyCost.GetAmountToSpend();
        if (now > want) EnergyCost.AddUntilPlayed(want - now);
        return Task.CompletedTask;
    }

    protected override IEnumerable<DynamicVar> CanonicalVars => [
        new BlockVar(12m, ValueProp.Move),
        new DynamicVar("Intercept", 2m)
    ];

    protected override async Task OnPlay(PlayerChoiceContext choiceContext, CardPlay cardPlay)
    {
        var target = cardPlay.Target ?? Owner.Creature;
        RedHawkVfx.Spawn(VfxKind.FiveHours, Owner.Creature, target);
        await CreatureCmd.GainBlock(target, DynamicVars.Block, cardPlay);
        await PowerCmd.Apply<FireInterceptPower>(choiceContext, target, DynamicVars["Intercept"].BaseValue, Owner.Creature, this);
        _turns = 0;
    }

    protected override void OnUpgrade()
    {
        DynamicVars.Block.UpgradeValueBy(4m);
    }
}
