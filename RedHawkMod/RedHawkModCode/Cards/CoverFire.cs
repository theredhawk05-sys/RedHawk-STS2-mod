using MegaCrit.Sts2.Core.Commands;
using MegaCrit.Sts2.Core.Entities.Cards;
using MegaCrit.Sts2.Core.GameActions.Multiplayer;
using MegaCrit.Sts2.Core.Localization.DynamicVars;
using MegaCrit.Sts2.Core.ValueProps;
using RedHawkMod.RedHawkModCode.Powers;
using RedHawkMod.RedHawkModCode.Vfx;

namespace RedHawkMod.RedHawkModCode.Cards;

/// <summary>All players gain Block and Intercept.</summary>
public sealed class CoverFire() : RedHawkTeamCard(2, CardType.Skill, CardRarity.Rare, TargetType.AllAllies)
{
    public override bool GainsBlock => true;

    protected override IEnumerable<DynamicVar> CanonicalVars => [
        new BlockVar(9m, ValueProp.Move),
        new DynamicVar("Intercept", 1m)
    ];

    protected override async Task OnPlay(PlayerChoiceContext choiceContext, CardPlay cardPlay)
    {
        foreach (var ally in Team())
        {
            RedHawkVfx.Spawn(VfxKind.CoverFire, Owner.Creature, ally);
            await CreatureCmd.GainBlock(ally, DynamicVars.Block, cardPlay);
            await PowerCmd.Apply<FireInterceptPower>(choiceContext, ally, DynamicVars["Intercept"].BaseValue, Owner.Creature, this);
        }
    }

    protected override void OnUpgrade()
    {
        DynamicVars.Block.UpgradeValueBy(3m);
    }
}
