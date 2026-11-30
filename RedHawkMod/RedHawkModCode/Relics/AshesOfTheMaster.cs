using MegaCrit.Sts2.Core.Commands;
using MegaCrit.Sts2.Core.Entities.Relics;
using MegaCrit.Sts2.Core.GameActions.Multiplayer;
using MegaCrit.Sts2.Core.Localization.DynamicVars;
using MegaCrit.Sts2.Core.Rooms;
using RedHawkMod.RedHawkModCode.Powers;

namespace RedHawkMod.RedHawkModCode.Relics;

/// <summary>Starter relic: a pile of ash. 2 Flight at the start of each combat.</summary>
public sealed class AshesOfTheMaster : RedHawkModRelic
{
    public override RelicRarity Rarity => RelicRarity.Starter;

    protected override IEnumerable<DynamicVar> CanonicalVars => [new DynamicVar("Flight", 2m)];

    public override async Task AfterRoomEntered(AbstractRoom room)
    {
        if (room is CombatRoom)
        {
            Flash();
            await PowerCmd.Apply<FlightPower>(new ThrowingPlayerChoiceContext(), Owner.Creature, DynamicVars["Flight"].BaseValue, Owner.Creature, null);
        }
    }
}
