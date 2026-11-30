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

/// <summary>Threat: gain 1 Energy at turn start when an enemy is Threat B or higher.</summary>
public sealed class KoujisWatch : RedHawkModRelic
{
    public override RelicRarity Rarity => RelicRarity.Uncommon;

    protected override IEnumerable<DynamicVar> CanonicalVars => [new DynamicVar("Tier", 5m)];

    public override async Task AfterPlayerTurnStart(PlayerChoiceContext choiceContext, Player player)
    {
        if (player != Owner) return;
        int e = ItemRules.WatchEnergy(ThreatReader.HighestTier(Owner.Creature), (int)DynamicVars["Tier"].BaseValue);
        if (e <= 0) return;
        Flash();
        await PlayerCmd.GainEnergy(e, Owner);
    }
}
