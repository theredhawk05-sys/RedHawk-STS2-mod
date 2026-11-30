namespace RedHawkMod.RedHawkModCode.Logic;

/// <summary>Pure numbers for relics and potions (no game references, unit tested).</summary>
public static class ItemRules
{
    /// <summary>Kouji's Watch: 1 energy when the highest enemy Threat tier reaches minTier.</summary>
    public static int WatchEnergy(int highestTier, int minTier) => highestTier >= minTier ? 1 : 0;

    /// <summary>Sitting Stone: Block per card still in hand at end of turn, capped.</summary>
    public static int HoldBlock(int cardsInHand, int per, int max) => Math.Clamp(cardsInHand * per, 0, max);

    /// <summary>Gem Fragment: heal when an enemy dies Scorched (Burn 5+).</summary>
    public static int GemFragmentHeal(int burn, int heal) => BurnRules.IsScorched(burn) ? heal : 0;

    public static bool IsFirstRound(int round) => round == 1;

    // ---- Boss relics (Rare) ----

    /// <summary>Shockwave Core: Burn tick damage +50%, rounded down.</summary>
    public static int ShockwaveTick(int damage, bool core) => damage <= 0 ? 0 : core ? damage + damage / 2 : damage;

    /// <summary>Shockwave Core: Burn an enemy dies with spreads to every other enemy.</summary>
    public static int ShockwaveSpread(int burn) => Math.Max(0, burn);

    /// <summary>Wings of Living Fire: 1 energy at turn start with at least min Flight.</summary>
    public static int WingsEnergy(int flight, int min) => flight >= min ? 1 : 0;

    /// <summary>Wings of Living Fire: extra Flight on every Flight gain.</summary>
    public static int WingsBonusFlight(int gained, int bonus) => gained > 0 ? bonus : 0;

    /// <summary>Intercept left after an enemy turn: half (rounded down), or minus 1 with Instinct Flame.</summary>
    public static int InterceptAfterEnemyTurn(int intercept, bool instinct) =>
        intercept <= 0 ? 0 : instinct ? intercept - 1 : 0;

    /// <summary>Five-Hour Candle: Simmer growth per turn is doubled.</summary>
    public static int CandleGrowth(int per, bool candle) => candle ? per * 2 : per;

    /// <summary>Five-Hour Candle: draw on the first Simmer card played each turn.</summary>
    public static int CandleDraw(int simmerPlayedBefore, int draw) => simmerPlayedBefore <= 0 ? draw : 0;

    /// <summary>Weak Spot HP threshold: 30%, or 50% with Anomaly Tracker.</summary>
    public static int WeakSpotPercent(bool tracker) => tracker ? 50 : 30;

    /// <summary>Anomaly Tracker: Block = highest enemy Threat tier x per, capped.</summary>
    public static int TrackerBlock(int highestTier, int per, int max) => Math.Clamp(highestTier * per, 0, max);
}
