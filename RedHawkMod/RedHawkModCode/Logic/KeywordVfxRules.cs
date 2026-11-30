namespace RedHawkMod.RedHawkModCode.Logic;

/// <summary>When the persistent keyword visuals show, and how strong (pure).</summary>
public static class KeywordVfxRules
{
    public const int MaxInterceptFlames = 8;

    /// <summary>0 = no aura, 1 = Scorched, 2 = Blazing.</summary>
    public static int BurnAuraTier(int burn) => BurnRules.IsBlazing(burn) ? 2 : BurnRules.IsScorched(burn) ? 1 : 0;

    /// <summary>One flame on the Intercept ring per stack, capped so the ring stays readable.</summary>
    public static int InterceptFlames(int stacks) => Math.Clamp(stacks, 0, MaxInterceptFlames);

    /// <summary>Popup text for a Simmer bonus going from <paramref name="before"/> to <paramref name="after"/>; null when it did not grow.</summary>
    public static string? SimmerLabel(int before, int after) => after > before ? $"SIMMER +{after - before}" : null;
}

/// <summary>Spaces out popups asked for at the same moment (several Simmer cards grow together).</summary>
public sealed class PopupStagger(double gap)
{
    private double _nextFree = double.MinValue;

    /// <summary>Seconds to wait before showing a popup asked for at time <paramref name="now"/>.</summary>
    public double Take(double now)
    {
        double at = Math.Max(now, _nextFree);
        _nextFree = at + gap;
        return at - now;
    }
}
