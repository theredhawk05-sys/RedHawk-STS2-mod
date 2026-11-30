using RedHawkMod.RedHawkModCode.Logic;
using Xunit;

/// <summary>Relic rules, reworked 2026-11-30 (CARD_ROADMAP 6x). Written from the approved designs before the code.</summary>
public class ItemRulesTests
{
    // ---- Kouji's Watch: turn 1 marks the most dangerous enemy; Threat A at turn start = 1 Energy ----

    [Theory]
    [InlineData(0, 5, 0)]
    [InlineData(4, 5, 0)]   // B is not enough any more
    [InlineData(5, 5, 1)]   // A
    [InlineData(6, 5, 1)]   // never more than 1
    public void WatchEnergy(int highestTier, int minTier, int expected) => Assert.Equal(expected, ItemRules.WatchEnergy(highestTier, minTier));

    [Fact] public void WatchTargetPicksHighestTier() => Assert.Equal(2, ItemRules.WatchTarget([1, 3, 5, 2]));
    [Fact] public void WatchTargetTieGoesToFirst() => Assert.Equal(1, ItemRules.WatchTarget([0, 4, 4]));
    [Fact] public void WatchTargetAllZeroStillPicksOne() => Assert.Equal(0, ItemRules.WatchTarget([0, 0]));
    [Fact] public void WatchTargetNoEnemies() => Assert.Equal(-1, ItemRules.WatchTarget([]));

    // ---- Rounds (Kouji's Barrier on 1, Dad's Coffee Mug on 3, 7 AM Sharp on 1) ----

    [Theory]
    [InlineData(1, 1, true)]
    [InlineData(2, 1, false)]
    [InlineData(3, 3, true)]   // Dad's Coffee Mug: "working late"
    [InlineData(2, 3, false)]
    [InlineData(4, 3, false)]  // only once
    public void IsRound(int round, int n, bool expected) => Assert.Equal(expected, ItemRules.IsRound(round, n));

    // ---- Hawk's Feather: first time each combat a hit spends your LAST Flight, gain it back ----

    [Theory]
    [InlineData(1, false, true)]    // last stack, not used yet
    [InlineData(1, true, false)]    // once per combat
    [InlineData(2, false, false)]   // still airborne after this hit
    [InlineData(0, false, false)]   // had no Flight to lose
    public void FeatherCatches(int flightBeforeHit, bool usedThisCombat, bool expected) =>
        Assert.Equal(expected, ItemRules.FeatherCatches(flightBeforeHit, usedThisCombat));

    // ---- Front Yard Grass: sit still (play 2 or fewer cards) = Block at end of turn ----

    [Theory]
    [InlineData(0, 7)]
    [InlineData(2, 7)]
    [InlineData(3, 0)]
    [InlineData(9, 0)]
    public void GrassBlock(int cardsPlayed, int expected) => Assert.Equal(expected, ItemRules.GrassBlock(cardsPlayed, 2, 7));

    // ---- Mini-Sunpo Shard: a Weak Spot enemy (checked BEFORE the killing hit) dies ----

    [Theory]
    [InlineData(true, true, true)]
    [InlineData(false, true, false)]   // healthy enemy one-shot: the gem was never exposed
    [InlineData(true, false, false)]   // hit but survived
    public void ShardTriggers(bool wasWeakSpotBeforeHit, bool killed, bool expected) =>
        Assert.Equal(expected, ItemRules.ShardTriggers(wasWeakSpotBeforeHit, killed));

    // ---- Boss: Alpha's Cracked Gem: Burn you apply also hits ALL other enemies at half ----

    [Theory]
    [InlineData(6, 3)]
    [InlineData(5, 2)]   // rounded down
    [InlineData(1, 0)]
    [InlineData(0, 0)]
    [InlineData(-2, 0)]  // Burn fading is not an application
    public void CrackedGemSpread(int applied, int expected) => Assert.Equal(expected, ItemRules.CrackedGemSpread(applied));

    // ---- Boss: Wings of Living Fire: end of turn, the flame trail = Burn equal to Flight (max 5) on ALL enemies ----

    [Theory]
    [InlineData(0, 0)]
    [InlineData(3, 3)]
    [InlineData(5, 5)]
    [InlineData(9, 5)]   // capped
    [InlineData(-1, 0)]
    public void WingsTrailBurn(int flight, int expected) => Assert.Equal(expected, ItemRules.WingsTrailBurn(flight, 5));

    // ---- Boss: Melted Bullet: the first hit Intercept catches each turn deals 0 ----

    [Theory]
    [InlineData(true, false, true)]
    [InlineData(true, true, false)]    // second caught hit this turn is only halved
    [InlineData(false, false, false)]  // no relic
    public void BulletStops(bool held, bool usedThisTurn, bool expected) => Assert.Equal(expected, ItemRules.BulletStops(held, usedThisTurn));

    [Fact] public void InterceptAlwaysFadesAfterEnemyTurn() => Assert.Equal(0, ItemRules.InterceptAfterEnemyTurn(3));

    // ---- Boss: 7 AM Sharp: Simmer growth x2 ----

    [Theory]
    [InlineData(2, false, 2)]
    [InlineData(2, true, 4)]
    [InlineData(0, true, 0)]
    public void CandleGrowth(int per, bool candle, int expected) => Assert.Equal(expected, ItemRules.CandleGrowth(per, candle));

    // ---- Boss: Shattered Watch: Weak Spot at 50%; the first time each enemy becomes one = Flight ----

    [Theory]
    [InlineData(false, 30)]
    [InlineData(true, 50)]
    public void WeakSpotPercent(bool tracker, int expected) => Assert.Equal(expected, ItemRules.WeakSpotPercent(tracker));

    [Theory]
    [InlineData(40, 100, 0, false, 30, false)]
    [InlineData(40, 100, 0, false, 50, true)]    // Shattered Watch widens the window
    [InlineData(50, 100, 0, false, 50, true)]
    [InlineData(51, 100, 0, false, 50, false)]
    [InlineData(90, 100, 5, false, 50, true)]    // Burn 5+ still counts
    [InlineData(90, 100, 0, true, 30, true)]     // marked still counts
    public void WeakSpotWithPercent(int hp, int maxHp, int burn, bool marked, int percent, bool expected) =>
        Assert.Equal(expected, ThreatRules.IsWeakSpot(hp, maxHp, burn, marked, percent));

    [Theory]
    [InlineData(true, false, 2)]
    [InlineData(true, true, 0)]    // that enemy already paid out this combat
    [InlineData(false, false, 0)]
    public void ShatteredWatchFlight(bool isWeakSpot, bool alreadyCounted, int expected) =>
        Assert.Equal(expected, ItemRules.ShatteredWatchFlight(isWeakSpot, alreadyCounted, 2));
}
