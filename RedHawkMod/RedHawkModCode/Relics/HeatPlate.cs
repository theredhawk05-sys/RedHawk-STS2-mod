using MegaCrit.Sts2.Core.Commands;
using MegaCrit.Sts2.Core.Entities.Players;
using MegaCrit.Sts2.Core.Entities.Relics;
using MegaCrit.Sts2.Core.GameActions.Multiplayer;
using MegaCrit.Sts2.Core.Localization.DynamicVars;
using MegaCrit.Sts2.Core.ValueProps;
using RedHawkMod.RedHawkModCode.Logic;
using RedHawkMod.RedHawkModCode.Powers;

namespace RedHawkMod.RedHawkModCode.Relics;

/// <summary>Kouji's Barrier (key heat_plate, Intercept): turn 1 Intercept; whenever Intercept catches a hit, gain Block (FireInterceptPower calls it).</summary>
public sealed class HeatPlate : RedHawkModRelic
{
    public override RelicRarity Rarity => RelicRarity.Uncommon;

    protected override IEnumerable<DynamicVar> CanonicalVars => [new DynamicVar("Intercept", 1m), new BlockVar(2m, ValueProp.Unpowered)];

    public override async Task AfterPlayerTurnStart(PlayerChoiceContext choiceContext, Player player)
    {
        if (player != Owner || Owner.Creature.CombatState == null) return;
        if (!ItemRules.IsFirstRound(Owner.Creature.CombatState.RoundNumber)) return;
        Flash();
        await PowerCmd.Apply<FireInterceptPower>(choiceContext, Owner.Creature, DynamicVars["Intercept"].BaseValue, Owner.Creature, null);
    }

    public async Task OnCatch()
    {
        Flash();
        await CreatureCmd.GainBlock(Owner.Creature, DynamicVars.Block.BaseValue, ValueProp.Unpowered, null);
    }
}
