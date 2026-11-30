using MegaCrit.Sts2.Core.Commands;
using MegaCrit.Sts2.Core.Entities.Cards;
using MegaCrit.Sts2.Core.Entities.Creatures;
using MegaCrit.Sts2.Core.Entities.Potions;
using MegaCrit.Sts2.Core.GameActions.Multiplayer;
using MegaCrit.Sts2.Core.Localization.DynamicVars;
using RedHawkMod.RedHawkModCode.Powers;

namespace RedHawkMod.RedHawkModCode.Potions;

public sealed class PhoenixAsh : RedHawkModPotion
{
    public override PotionRarity Rarity => PotionRarity.Rare;

    public override PotionUsage Usage => PotionUsage.CombatOnly;

    public override TargetType TargetType => TargetType.AnyPlayer;

    protected override IEnumerable<DynamicVar> CanonicalVars => [new DynamicVar("Flight", 3m), new DynamicVar("Intercept", 3m)];

    protected override async Task OnUse(PlayerChoiceContext choiceContext, Creature? target)
    {
        await PowerCmd.Apply<FlightPower>(choiceContext, target ?? Owner.Creature, DynamicVars["Flight"].BaseValue, Owner.Creature, null);
        await PowerCmd.Apply<FireInterceptPower>(choiceContext, target ?? Owner.Creature, DynamicVars["Intercept"].BaseValue, Owner.Creature, null);
    }
}
