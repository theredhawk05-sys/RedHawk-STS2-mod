using MegaCrit.Sts2.Core.Combat;
using MegaCrit.Sts2.Core.Commands;
using MegaCrit.Sts2.Core.Entities.Creatures;
using MegaCrit.Sts2.Core.Entities.Cards;
using MegaCrit.Sts2.Core.Entities.Players;
using MegaCrit.Sts2.Core.Entities.Relics;
using MegaCrit.Sts2.Core.GameActions.Multiplayer;
using MegaCrit.Sts2.Core.Localization.DynamicVars;
using MegaCrit.Sts2.Core.ValueProps;
using RedHawkMod.RedHawkModCode.Logic;
using RedHawkMod.RedHawkModCode.Powers;
using RedHawkMod.RedHawkModCode.Threat;

namespace RedHawkMod.RedHawkModCode.Relics;

/// <summary>Weak Spot: heal when an enemy dies with Burn 5 or more.</summary>
public sealed class GemFragment : RedHawkModRelic
{
    public override RelicRarity Rarity => RelicRarity.Rare;

    protected override IEnumerable<DynamicVar> CanonicalVars => [new DynamicVar("Heal", 3m)];

    public override async Task BeforeDeath(Creature creature)
    {
        if (creature.Side == Owner.Creature.Side) return;
        int heal = ItemRules.GemFragmentHeal(creature.GetPowerAmount<BurnPower>(), (int)DynamicVars["Heal"].BaseValue);
        if (heal <= 0) return;
        Flash();
        await CreatureCmd.Heal(Owner.Creature, heal);
    }
}
