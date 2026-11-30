using MegaCrit.Sts2.Core.Commands;
using MegaCrit.Sts2.Core.Entities.Relics;
using MegaCrit.Sts2.Core.GameActions.Multiplayer;
using MegaCrit.Sts2.Core.Localization.DynamicVars;
using MegaCrit.Sts2.Core.Rooms;
using RedHawkMod.RedHawkModCode.Logic;
using RedHawkMod.RedHawkModCode.Powers;

namespace RedHawkMod.RedHawkModCode.Relics;

/// <summary>Hawk's Feather (Flight): the first time each combat a hit spends your last Flight, gain Flight back (FlightPower calls it).</summary>
public sealed class HawksFeather : RedHawkModRelic
{
    public override RelicRarity Rarity => RelicRarity.Common;

    protected override IEnumerable<DynamicVar> CanonicalVars => [new DynamicVar("Flight", 2m)];

    private bool _used;

    public override Task AfterRoomEntered(AbstractRoom room)
    {
        if (room is CombatRoom) _used = false;
        return Task.CompletedTask;
    }

    /// <summary>True when the hit about to spend Flight takes the last stack and the feather is still unused.</summary>
    public bool WillCatch(int flightBeforeHit) => ItemRules.FeatherCatches(flightBeforeHit, _used);

    public async Task Catch(PlayerChoiceContext choiceContext)
    {
        if (_used) return;
        _used = true;
        Flash();
        await PowerCmd.Apply<FlightPower>(choiceContext, Owner.Creature, DynamicVars["Flight"].BaseValue, Owner.Creature, null);
    }
}
