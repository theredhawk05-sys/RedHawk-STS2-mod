using MegaCrit.Sts2.Core.Entities.Creatures;
using MegaCrit.Sts2.Core.MonsterMoves.Intents;
using RedHawkMod.RedHawkModCode.Logic;
using RedHawkMod.RedHawkModCode.Powers;
using RedHawkMod.RedHawkModCode.Relics;

namespace RedHawkMod.RedHawkModCode.Threat;

/// <summary>Game-side Threat Tier and Weak Spot reads (the bands live in ThreatRules).</summary>
public static class ThreatReader
{
    /// <summary>Total damage of the enemy's next-turn attack intents against the players.</summary>
    public static int IntentDamage(Creature enemy)
    {
        if (!enemy.IsAlive || enemy.Monster == null || enemy.CombatState == null) return 0;
        var targets = enemy.CombatState.GetOpponentsOf(enemy);
        int total = 0;
        foreach (var intent in enemy.Monster.NextMove.Intents)
            if (intent is AttackIntent a) total += a.GetTotalDamage(targets, enemy);
        return total;
    }

    public static int Tier(Creature enemy) => ThreatRules.Tier(IntentDamage(enemy));

    public static bool IsWeakSpot(Creature enemy) =>
        enemy.IsAlive && ThreatRules.IsWeakSpot(enemy.CurrentHp, enemy.MaxHp, enemy.GetPowerAmount<BurnPower>(), enemy.GetPowerAmount<WeakSpotMarkPower>() > 0,
            ItemRules.WeakSpotPercent(enemy.CombatState?.GetOpponentsOf(enemy).Any(c => RedHawkModRelic.Held<AnomalyTracker>(c) != null) == true));

    public static int HighestTier(Creature self) =>
        self.CombatState?.HittableEnemies.Select(Tier).DefaultIfEmpty(0).Max() ?? 0;
}
