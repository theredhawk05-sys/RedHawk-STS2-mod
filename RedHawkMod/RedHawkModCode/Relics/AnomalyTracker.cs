using MegaCrit.Sts2.Core.Commands;
using MegaCrit.Sts2.Core.Entities.Creatures;
using MegaCrit.Sts2.Core.Entities.Players;
using MegaCrit.Sts2.Core.Entities.Relics;
using MegaCrit.Sts2.Core.GameActions.Multiplayer;
using MegaCrit.Sts2.Core.Localization.DynamicVars;
using MegaCrit.Sts2.Core.Models;
using MegaCrit.Sts2.Core.Rooms;
using MegaCrit.Sts2.Core.ValueProps;
using RedHawkMod.RedHawkModCode.Logic;
using RedHawkMod.RedHawkModCode.Powers;
using RedHawkMod.RedHawkModCode.Threat;

namespace RedHawkMod.RedHawkModCode.Relics;

/// <summary>Shattered Watch (key anomaly_tracker, Threat boss relic): Weak Spot at 50% HP (ThreatReader reads it);
/// the first time each enemy is a Weak Spot, he vanishes and reappears behind it: gain Flight.</summary>
public sealed class AnomalyTracker : RedHawkModRelic
{
    public override RelicRarity Rarity => RelicRarity.Rare;

    protected override IEnumerable<DynamicVar> CanonicalVars => [new DynamicVar("Percent", 50m), new DynamicVar("Flight", 2m)];

    private readonly HashSet<Creature> _counted = [];
    private bool _checking;

    public override Task AfterRoomEntered(AbstractRoom room)
    {
        if (room is CombatRoom) _counted.Clear();
        return Task.CompletedTask;
    }

    private async Task Check(PlayerChoiceContext choiceContext)
    {
        if (_checking || Owner.Creature.CombatState == null) return;
        _checking = true;
        try
        {
            foreach (var enemy in Owner.Creature.CombatState.HittableEnemies.ToList())
            {
                int flight = ItemRules.ShatteredWatchFlight(ThreatReader.IsWeakSpot(enemy), _counted.Contains(enemy), (int)DynamicVars["Flight"].BaseValue);
                if (flight <= 0) continue;
                _counted.Add(enemy);
                Flash();
                await PowerCmd.Apply<FlightPower>(choiceContext, Owner.Creature, flight, Owner.Creature, null);
            }
        }
        finally { _checking = false; }
    }

    public override Task AfterPlayerTurnStart(PlayerChoiceContext choiceContext, Player player) =>
        player == Owner ? Check(choiceContext) : Task.CompletedTask;

    public override Task AfterDamageReceived(PlayerChoiceContext choiceContext, Creature target, DamageResult result, ValueProp props, Creature? dealer, CardModel? cardSource) =>
        target.Side != Owner.Creature.Side ? Check(choiceContext) : Task.CompletedTask;

    public override Task AfterPowerAmountChanged(PlayerChoiceContext choiceContext, PowerModel power, decimal amount, Creature? applier, CardModel? cardSource) =>
        (power is BurnPower || power is WeakSpotMarkPower) && power.Owner != null && power.Owner.Side != Owner.Creature.Side
            ? Check(choiceContext) : Task.CompletedTask;
}
