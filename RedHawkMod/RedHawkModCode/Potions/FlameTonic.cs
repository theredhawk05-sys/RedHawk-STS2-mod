using MegaCrit.Sts2.Core.Commands;
using MegaCrit.Sts2.Core.Entities.Cards;
using MegaCrit.Sts2.Core.Entities.Creatures;
using MegaCrit.Sts2.Core.Entities.Potions;
using MegaCrit.Sts2.Core.GameActions.Multiplayer;
using MegaCrit.Sts2.Core.Localization.DynamicVars;
using RedHawkMod.RedHawkModCode.Powers;

namespace RedHawkMod.RedHawkModCode.Potions;

public sealed class FlameTonic : RedHawkModPotion
{
    public override PotionRarity Rarity => PotionRarity.Common;

    public override PotionUsage Usage => PotionUsage.CombatOnly;

    public override TargetType TargetType => TargetType.AllEnemies;

    protected override IEnumerable<DynamicVar> CanonicalVars => [new DynamicVar("Burn", 6m)];

    protected override async Task OnUse(PlayerChoiceContext choiceContext, Creature? target)
    {
        foreach (var enemy in Owner.Creature.CombatState!.HittableEnemies.ToList())
            await PowerCmd.Apply<BurnPower>(choiceContext, enemy, DynamicVars["Burn"].BaseValue, Owner.Creature, null);
    }
}
