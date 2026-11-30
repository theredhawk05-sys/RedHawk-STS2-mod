using MegaCrit.Sts2.Core.Commands;
using MegaCrit.Sts2.Core.Entities.Players;
using MegaCrit.Sts2.Core.Entities.Relics;
using MegaCrit.Sts2.Core.GameActions.Multiplayer;
using MegaCrit.Sts2.Core.Localization.DynamicVars;
using RedHawkMod.RedHawkModCode.Logic;
using RedHawkMod.RedHawkModCode.Powers;
using RedHawkMod.RedHawkModCode.Threat;

namespace RedHawkMod.RedHawkModCode.Relics;

/// <summary>Kouji's Watch (Threat): turn 1 marks the highest-Threat enemy as a Weak Spot; turn start with a Threat A enemy = 1 Energy.</summary>
public sealed class KoujisWatch : RedHawkModRelic
{
    public override RelicRarity Rarity => RelicRarity.Uncommon;

    protected override IEnumerable<DynamicVar> CanonicalVars => [new DynamicVar("Tier", 5m)];

    public override async Task AfterPlayerTurnStart(PlayerChoiceContext choiceContext, Player player)
    {
        if (player != Owner || Owner.Creature.CombatState == null) return;
        if (ItemRules.IsFirstRound(Owner.Creature.CombatState.RoundNumber))
        {
            var enemies = Owner.Creature.CombatState.HittableEnemies.ToList();
            int i = ItemRules.WatchTarget(enemies.Select(ThreatReader.Tier).ToList());
            if (i >= 0)
            {
                Flash();
                await PowerCmd.Apply<WeakSpotMarkPower>(choiceContext, enemies[i], 1m, Owner.Creature, null);
            }
        }
        int e = ItemRules.WatchEnergy(ThreatReader.HighestTier(Owner.Creature), (int)DynamicVars["Tier"].BaseValue);
        if (e <= 0) return;
        Flash();
        await PlayerCmd.GainEnergy(e, Owner);
    }
}
