using MegaCrit.Sts2.Core.Entities.Creatures;

namespace RedHawkMod.RedHawkModCode.Logic;

/// <summary>Game-side holder of the per-combat <see cref="InterceptStats"/>; resets itself when a new combat starts.</summary>
public static class InterceptTracker
{
    private static object? _combat;
    private static readonly InterceptStats Stats = new();

    public static InterceptStats For(Creature owner)
    {
        object? c = owner.CombatState;
        if (!ReferenceEquals(c, _combat)) { _combat = c; Stats.Reset(); }
        return Stats;
    }
}
