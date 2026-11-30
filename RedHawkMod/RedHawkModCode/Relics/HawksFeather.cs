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

/// <summary>Flight: at turn start, gain Flight if you have none.</summary>
public sealed class HawksFeather : RedHawkModRelic
{
    public override RelicRarity Rarity => RelicRarity.Common;

    protected override IEnumerable<DynamicVar> CanonicalVars => [new DynamicVar("Flight", 1m)];

    public override async Task AfterPlayerTurnStart(PlayerChoiceContext choiceContext, Player player)
    {
        if (player != Owner) return;
        int gain = FlightRules.TailwindGain(Owner.Creature.GetPowerAmount<FlightPower>(), (int)DynamicVars["Flight"].BaseValue);
        if (gain <= 0) return;
        Flash();
        await PowerCmd.Apply<FlightPower>(choiceContext, Owner.Creature, gain, Owner.Creature, null);
    }
}
