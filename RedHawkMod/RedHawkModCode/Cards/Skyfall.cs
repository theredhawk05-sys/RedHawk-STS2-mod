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

public sealed class Skyfall() : RedHawkModCard(2, CardType.Attack, CardRarity.Rare, TargetType.AnyEnemy)
{
    protected override IEnumerable<DynamicVar> CanonicalVars => [
        new DynamicVar("Base", 14m),
        new DynamicVar("PerFlight", 4m)
    ];

    protected override async Task OnPlay(PlayerChoiceContext choiceContext, CardPlay cardPlay)
    {
        ArgumentNullException.ThrowIfNull(cardPlay.Target, "cardPlay.Target");
        int flight = Owner.Creature.GetPowerAmount<FlightPower>();
        await RedHawkVfx.SpawnAndWaitForImpact(VfxKind.Skyfall, Owner.Creature, cardPlay.Target);
        int damage = FlightRules.SkyfallDamage(flight, (int)DynamicVars["Base"].BaseValue, (int)DynamicVars["PerFlight"].BaseValue);
        if (flight > 0) await PowerCmd.Remove<FlightPower>(Owner.Creature);
        await CreatureCmd.Damage(choiceContext, cardPlay.Target, damage, ValueProp.Move, Owner.Creature, this, cardPlay);
    }

    protected override void OnUpgrade()
    {
        DynamicVars["PerFlight"].UpgradeValueBy(2m);
    }
}
