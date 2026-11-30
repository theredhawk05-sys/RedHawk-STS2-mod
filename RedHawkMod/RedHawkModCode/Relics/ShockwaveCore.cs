using MegaCrit.Sts2.Core.Commands;
using MegaCrit.Sts2.Core.Entities.Creatures;
using MegaCrit.Sts2.Core.Entities.Relics;
using MegaCrit.Sts2.Core.GameActions.Multiplayer;
using MegaCrit.Sts2.Core.Localization.DynamicVars;
using RedHawkMod.RedHawkModCode.Logic;
using RedHawkMod.RedHawkModCode.Powers;

namespace RedHawkMod.RedHawkModCode.Relics;

/// <summary>Burn boss relic: Burn ticks deal 50% more (BurnPower reads it); an enemy that dies with Burn passes it to all other enemies.</summary>
public sealed class ShockwaveCore : RedHawkModRelic
{
    public override RelicRarity Rarity => RelicRarity.Rare;

    protected override IEnumerable<DynamicVar> CanonicalVars => [new DynamicVar("Bonus", 50m)];

    public override async Task BeforeDeath(Creature creature)
    {
        if (creature.Side == Owner.Creature.Side || creature.CombatState == null) return;
        int burn = ItemRules.ShockwaveSpread(creature.GetPowerAmount<BurnPower>());
        if (burn <= 0) return;
        var others = creature.CombatState.HittableEnemies.Where(c => c != creature && c.IsAlive).ToList();
        if (others.Count == 0) return;
        Flash();
        foreach (var other in others)
            await PowerCmd.Apply<BurnPower>(new ThrowingPlayerChoiceContext(), other, burn, Owner.Creature, null);
    }
}
