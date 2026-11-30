using MegaCrit.Sts2.Core.Combat;
using MegaCrit.Sts2.Core.Commands;
using MegaCrit.Sts2.Core.Entities.Creatures;
using MegaCrit.Sts2.Core.Entities.Relics;
using MegaCrit.Sts2.Core.GameActions.Multiplayer;
using MegaCrit.Sts2.Core.Localization.DynamicVars;
using MegaCrit.Sts2.Core.Rooms;
using RedHawkMod.RedHawkModCode.Logic;
using RedHawkMod.RedHawkModCode.Powers;

namespace RedHawkMod.RedHawkModCode.Relics;

/// <summary>Wings of Living Fire (Flight boss relic): 2 Flight at combat start; at end of turn the flames streaming off his wings
/// give ALL enemies Burn equal to his Flight (max 5). The wings are red feathers; the fire only trails behind them.</summary>
public sealed class WingsOfLivingFire : RedHawkModRelic
{
    public override RelicRarity Rarity => RelicRarity.Rare;

    protected override IEnumerable<DynamicVar> CanonicalVars => [new DynamicVar("Flight", 2m), new DynamicVar("Max", 5m)];

    public override async Task AfterRoomEntered(AbstractRoom room)
    {
        if (room is not CombatRoom) return;
        Flash();
        await PowerCmd.Apply<FlightPower>(new ThrowingPlayerChoiceContext(), Owner.Creature, DynamicVars["Flight"].BaseValue, Owner.Creature, null);
    }

    public override async Task BeforeSideTurnEnd(PlayerChoiceContext choiceContext, CombatSide side, IEnumerable<Creature> participants)
    {
        if (!participants.Contains(Owner.Creature) || Owner.Creature.CombatState == null) return;
        int burn = ItemRules.WingsTrailBurn(Owner.Creature.GetPowerAmount<FlightPower>(), (int)DynamicVars["Max"].BaseValue);
        if (burn <= 0) return;
        Flash();
        foreach (var enemy in Owner.Creature.CombatState.HittableEnemies.ToList())
            await PowerCmd.Apply<BurnPower>(choiceContext, enemy, burn, Owner.Creature, null);
    }
}
