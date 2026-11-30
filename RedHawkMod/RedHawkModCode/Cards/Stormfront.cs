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

public sealed class Stormfront() : RedHawkModCard(2, CardType.Skill, CardRarity.Rare, TargetType.AllEnemies)
{
    protected override IEnumerable<DynamicVar> CanonicalVars => [
        new DynamicVar("Flight", 3m),
        new DynamicVar("Burn", 3m)
    ];

    protected override async Task OnPlay(PlayerChoiceContext choiceContext, CardPlay cardPlay)
    {
        RedHawkVfx.Spawn(VfxKind.Stormfront, Owner.Creature, Owner.Creature);
        await PowerCmd.Apply<FlightPower>(choiceContext, Owner.Creature, DynamicVars["Flight"].BaseValue, Owner.Creature, this);
        await PowerCmd.Apply<BurnPower>(choiceContext, CombatState?.HittableEnemies, DynamicVars["Burn"].BaseValue, Owner.Creature, this);
    }

    protected override void OnUpgrade()
    {
        DynamicVars["Flight"].UpgradeValueBy(1m);
        DynamicVars["Burn"].UpgradeValueBy(1m);
    }
}
