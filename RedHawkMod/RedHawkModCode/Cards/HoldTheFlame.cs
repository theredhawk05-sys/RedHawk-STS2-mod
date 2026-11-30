using MegaCrit.Sts2.Core.CardSelection;
using MegaCrit.Sts2.Core.Commands;
using MegaCrit.Sts2.Core.Entities.Cards;
using MegaCrit.Sts2.Core.GameActions.Multiplayer;
using MegaCrit.Sts2.Core.Localization.DynamicVars;
using MegaCrit.Sts2.Core.Models.Powers;
using MegaCrit.Sts2.Core.ValueProps;
using RedHawkMod.RedHawkModCode.Logic;
using RedHawkMod.RedHawkModCode.Powers;
using RedHawkMod.RedHawkModCode.Threat;
using RedHawkMod.RedHawkModCode.Vfx;

namespace RedHawkMod.RedHawkModCode.Cards;

public sealed class HoldTheFlame() : RedHawkModCard(0, CardType.Skill, CardRarity.Uncommon, TargetType.Self)
{
    protected override IEnumerable<DynamicVar> CanonicalVars => [
        new DynamicVar("Simmer", 2m)
    ];

    protected override async Task OnPlay(PlayerChoiceContext choiceContext, CardPlay cardPlay)
    {
        RedHawkVfx.Spawn(VfxKind.HoldTheFlame, Owner.Creature, Owner.Creature);
        foreach (var c in PileType.Hand.GetPile(Owner).Cards.OfType<RedHawkSimmerCard>().ToList())
            c.SimmerBoost((int)DynamicVars["Simmer"].BaseValue);
    }

    protected override void OnUpgrade()
    {
        DynamicVars["Simmer"].UpgradeValueBy(1m);
    }
}
