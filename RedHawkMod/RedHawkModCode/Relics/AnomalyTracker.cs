using MegaCrit.Sts2.Core.Commands;
using MegaCrit.Sts2.Core.Entities.Players;
using MegaCrit.Sts2.Core.Entities.Relics;
using MegaCrit.Sts2.Core.GameActions.Multiplayer;
using MegaCrit.Sts2.Core.Localization.DynamicVars;
using MegaCrit.Sts2.Core.ValueProps;
using RedHawkMod.RedHawkModCode.Logic;
using RedHawkMod.RedHawkModCode.Threat;

namespace RedHawkMod.RedHawkModCode.Relics;

/// <summary>Threat boss relic: Weak Spot at 50% HP (ThreatReader reads it); turn start Block = 2 x highest enemy Threat tier (max 10).</summary>
public sealed class AnomalyTracker : RedHawkModRelic
{
    public override RelicRarity Rarity => RelicRarity.Rare;

    protected override IEnumerable<DynamicVar> CanonicalVars => [new DynamicVar("Percent", 50m), new DynamicVar("PerTier", 2m), new DynamicVar("Max", 10m)];

    public override async Task AfterPlayerTurnStart(PlayerChoiceContext choiceContext, Player player)
    {
        if (player != Owner) return;
        int block = ItemRules.TrackerBlock(ThreatReader.HighestTier(Owner.Creature), (int)DynamicVars["PerTier"].BaseValue, (int)DynamicVars["Max"].BaseValue);
        if (block <= 0) return;
        Flash();
        await CreatureCmd.GainBlock(Owner.Creature, block, ValueProp.Unpowered, null);
    }
}
