namespace RedHawkMod.RedHawkModCode.Logic;

/// <summary>Pure numbers for relics and potions (no game references, unit tested). Relics reworked 2026-11-30 (CARD_ROADMAP 6x).</summary>
public static class ItemRules
{
    /// <summary>Kouji's Watch: 1 energy when the highest enemy Threat tier reaches minTier (A).</summary>
    public static int WatchEnergy(int highestTier, int minTier) => highestTier >= minTier ? 1 : 0;

    /// <summary>Kouji's Watch: index of the enemy with the highest Threat tier (first on ties), -1 with no enemies.</summary>
    public static int WatchTarget(IReadOnlyList<int> tiers)
    {
        int best = -1;
        for (int i = 0; i < tiers.Count; i++)
            if (best < 0 || tiers[i] > tiers[best]) best = i;
        return best;
    }

    public static bool IsRound(int round, int n) => round == n;

    public static bool IsFirstRound(int round) => IsRound(round, 1);

    /// <summary>Hawk's Feather: a hit is about to spend the last Flight stack, once per combat.</summary>
    public static bool FeatherCatches(int flightBeforeHit, bool usedThisCombat) => !usedThisCombat && flightBeforeHit == 1;

    /// <summary>Front Yard Grass: Block at end of turn if you played at most maxPlayed cards.</summary>
    public static int GrassBlock(int cardsPlayed, int maxPlayed, int block) => cardsPlayed <= maxPlayed ? block : 0;

    /// <summary>Mini-Sunpo Shard: the enemy was a Weak Spot before the hit that killed it.</summary>
    public static bool ShardTriggers(bool wasWeakSpotBeforeHit, bool killed) => wasWeakSpotBeforeHit && killed;

    // ---- Boss relics (Rare) ----

    /// <summary>Alpha's Cracked Gem: half of the Burn you apply (rounded down) goes to every other enemy.</summary>
    public static int CrackedGemSpread(int applied) => applied > 0 ? applied / 2 : 0;

    /// <summary>Wings of Living Fire: end-of-turn Burn on all enemies = Flight, capped.</summary>
    public static int WingsTrailBurn(int flight, int max) => Math.Clamp(flight, 0, max);

    /// <summary>Melted Bullet: the first hit Intercept catches each turn is stopped completely.</summary>
    public static bool BulletStops(bool held, bool usedThisTurn) => held && !usedThisTurn;

    /// <summary>Intercept left after an enemy turn: all unused stacks fade.</summary>
    public static int InterceptAfterEnemyTurn(int intercept) => 0;

    /// <summary>7 AM Sharp: Simmer growth per turn is doubled.</summary>
    public static int CandleGrowth(int per, bool candle) => candle ? per * 2 : per;

    /// <summary>Weak Spot HP threshold: 30%, or 50% with the Shattered Watch.</summary>
    public static int WeakSpotPercent(bool tracker) => tracker ? 50 : 30;

    /// <summary>Shattered Watch: Flight the first time each enemy is a Weak Spot.</summary>
    public static int ShatteredWatchFlight(bool isWeakSpot, bool alreadyCounted, int flight) => isWeakSpot && !alreadyCounted ? flight : 0;
}
