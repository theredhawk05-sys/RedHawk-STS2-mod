using MegaCrit.Sts2.Core.Commands;
using MegaCrit.Sts2.Core.Entities.Creatures;
using MegaCrit.Sts2.Core.Entities.Relics;
using MegaCrit.Sts2.Core.GameActions.Multiplayer;
using MegaCrit.Sts2.Core.Localization.DynamicVars;
using MegaCrit.Sts2.Core.ValueProps;

namespace RedHawkMod.RedHawkModCode.Relics;

/// <summary>Intercept boss relic: Intercept loses only 1 after each enemy turn (FireInterceptPower reads it);
/// each intercepted hit also deals damage back to the attacker.</summary>
public sealed class InstinctFlame : RedHawkModRelic
{
    public override RelicRarity Rarity => RelicRarity.Rare;

    protected override IEnumerable<DynamicVar> CanonicalVars => [new DynamicVar("Damage", 4m)];

    /// <summary>Called by FireInterceptPower after it burns a hit away.</summary>
    public async Task BlastBack(PlayerChoiceContext choiceContext, Creature attacker)
    {
        if (!attacker.IsAlive) return;
        Flash();
        await CreatureCmd.Damage(choiceContext, attacker, DynamicVars["Damage"].BaseValue, ValueProp.Unpowered, Owner.Creature, null, null);
    }
}
