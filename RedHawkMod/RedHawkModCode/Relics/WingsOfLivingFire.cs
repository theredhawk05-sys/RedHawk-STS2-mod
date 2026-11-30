using MegaCrit.Sts2.Core.Commands;
using MegaCrit.Sts2.Core.Entities.Creatures;
using MegaCrit.Sts2.Core.Entities.Players;
using MegaCrit.Sts2.Core.Entities.Relics;
using MegaCrit.Sts2.Core.GameActions.Multiplayer;
using MegaCrit.Sts2.Core.Localization.DynamicVars;
using MegaCrit.Sts2.Core.Models;
using RedHawkMod.RedHawkModCode.Logic;
using RedHawkMod.RedHawkModCode.Powers;

namespace RedHawkMod.RedHawkModCode.Relics;

/// <summary>Flight boss relic: 1 Energy at turn start with 4+ Flight; every Flight gain gives 1 more.</summary>
public sealed class WingsOfLivingFire : RedHawkModRelic
{
    public override RelicRarity Rarity => RelicRarity.Rare;

    protected override IEnumerable<DynamicVar> CanonicalVars => [new DynamicVar("Flight", 4m), new DynamicVar("Bonus", 1m)];

    public override decimal ModifyPowerAmountGivenAdditive(PowerModel power, Creature giver, decimal amount, Creature? target, CardModel? cardSource)
    {
        if (power is not FlightPower || target != Owner.Creature) return 0m;
        return ItemRules.WingsBonusFlight((int)amount, (int)DynamicVars["Bonus"].BaseValue);
    }

    public override async Task AfterPlayerTurnStart(PlayerChoiceContext choiceContext, Player player)
    {
        if (player != Owner) return;
        int e = ItemRules.WingsEnergy(Owner.Creature.GetPowerAmount<FlightPower>(), (int)DynamicVars["Flight"].BaseValue);
        if (e <= 0) return;
        Flash();
        await PlayerCmd.GainEnergy(e, Owner);
    }
}
