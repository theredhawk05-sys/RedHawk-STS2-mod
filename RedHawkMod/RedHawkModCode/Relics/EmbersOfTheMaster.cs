using MegaCrit.Sts2.Core.Commands;
using MegaCrit.Sts2.Core.Entities.Players;
using MegaCrit.Sts2.Core.Entities.Relics;
using MegaCrit.Sts2.Core.GameActions.Multiplayer;
using MegaCrit.Sts2.Core.Localization.DynamicVars;
using MegaCrit.Sts2.Core.Rooms;
using RedHawkMod.RedHawkModCode.Powers;

namespace RedHawkMod.RedHawkModCode.Relics;

/// <summary>Upgrade relic: ash with glowing coals. 4 Flight at combat start, +1 Flight each turn.</summary>
public sealed class EmbersOfTheMaster : RedHawkModRelic
{
    public override RelicRarity Rarity => RelicRarity.Rare;

    protected override IEnumerable<DynamicVar> CanonicalVars => [new DynamicVar("Flight", 4m), new DynamicVar("PerTurn", 1m)];

    public override async Task AfterRoomEntered(AbstractRoom room)
    {
        if (room is CombatRoom)
        {
            Flash();
            await PowerCmd.Apply<FlightPower>(new ThrowingPlayerChoiceContext(), Owner.Creature, DynamicVars["Flight"].BaseValue, Owner.Creature, null);
        }
    }

    public override async Task AfterPlayerTurnStart(PlayerChoiceContext choiceContext, Player player)
    {
        if (player != Owner) return;
        Flash();
        await PowerCmd.Apply<FlightPower>(choiceContext, Owner.Creature, DynamicVars["PerTurn"].BaseValue, Owner.Creature, null);
    }
}
