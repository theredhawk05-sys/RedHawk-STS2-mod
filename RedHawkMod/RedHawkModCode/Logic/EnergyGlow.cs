namespace RedHawkMod.RedHawkModCode.Logic;

/// <summary>How hard RedHawk's energy counter burns: 0 = out, 1 = full energy, above 1 = overcharged.</summary>
public static class EnergyGlow
{
    public const float MaxHeat = 1.4f;

    // One point of a big pool still has to read as lit.
    private const float Lit = 0.3f;

    public static float Heat(int energy, int maxEnergy)
    {
        if (energy <= 0) return 0f;
        var ratio = (float)energy / Math.Max(1, maxEnergy);
        if (ratio <= 1f) return Lit + (1f - Lit) * ratio;
        // Each point over the maximum adds a bit more fire, up to the cap.
        var extra = energy - Math.Max(1, maxEnergy);
        return Math.Min(MaxHeat, 1f + 0.15f * extra);
    }
}
