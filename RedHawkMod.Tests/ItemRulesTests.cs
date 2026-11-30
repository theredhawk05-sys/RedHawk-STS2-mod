using RedHawkMod.RedHawkModCode.Logic;
using Xunit;

public class ItemRulesTests
{
    [Theory]
    [InlineData(0, 4, 0)]
    [InlineData(3, 4, 0)]   // below the tier gate
    [InlineData(4, 4, 1)]   // exactly B
    [InlineData(5, 4, 1)]   // A, still just 1 energy
    public void WatchEnergy(int highestTier, int minTier, int expected) => Assert.Equal(expected, ItemRules.WatchEnergy(highestTier, minTier));

    [Theory]
    [InlineData(0, 2, 6, 0)]
    [InlineData(1, 2, 6, 2)]
    [InlineData(3, 2, 6, 6)]
    [InlineData(5, 2, 6, 6)]    // capped
    [InlineData(-2, 2, 6, 0)]
    public void HoldBlock(int cardsInHand, int per, int max, int expected) => Assert.Equal(expected, ItemRules.HoldBlock(cardsInHand, per, max));

    [Theory]
    [InlineData(4, 0)]
    [InlineData(5, 3)]   // Scorched
    [InlineData(12, 3)]
    [InlineData(0, 0)]
    public void GemFragmentHeal(int burn, int expected) => Assert.Equal(expected, ItemRules.GemFragmentHeal(burn, 3));

    [Theory]
    [InlineData(1, true)]
    [InlineData(2, false)]
    [InlineData(5, false)]
    public void FirstTurnOnly(int round, bool expected) => Assert.Equal(expected, ItemRules.IsFirstRound(round));

    // ---- Boss relics (Rare) ----

    [Theory]
    [InlineData(10, false, 10)]
    [InlineData(10, true, 15)]   // Shockwave Core: +50%
    [InlineData(5, true, 7)]     // rounded down
    [InlineData(1, true, 1)]
    [InlineData(0, true, 0)]
    public void ShockwaveTick(int damage, bool core, int expected) => Assert.Equal(expected, ItemRules.ShockwaveTick(damage, core));

    [Theory]
    [InlineData(8, 8)]
    [InlineData(0, 0)]
    [InlineData(-3, 0)]
    public void ShockwaveSpread(int burn, int expected) => Assert.Equal(expected, ItemRules.ShockwaveSpread(burn));

    [Theory]
    [InlineData(0, 4, 0)]
    [InlineData(3, 4, 0)]
    [InlineData(4, 4, 1)]
    [InlineData(9, 4, 1)]   // never more than 1
    public void WingsEnergy(int flight, int min, int expected) => Assert.Equal(expected, ItemRules.WingsEnergy(flight, min));

    [Theory]
    [InlineData(1, 1)]
    [InlineData(4, 1)]
    [InlineData(0, 0)]    // no gain, no bonus
    [InlineData(-2, 0)]   // spending Flight is not a gain
    public void WingsBonusFlight(int gained, int expected) => Assert.Equal(expected, ItemRules.WingsBonusFlight(gained, 1));

    [Theory]
    [InlineData(3, false, 0)]   // normal: all unused Intercept fades
    [InlineData(1, false, 0)]
    [InlineData(3, true, 2)]    // Instinct Flame: lose only 1
    [InlineData(1, true, 0)]
    [InlineData(0, true, 0)]
    public void InterceptAfterEnemyTurn(int intercept, bool instinct, int expected) => Assert.Equal(expected, ItemRules.InterceptAfterEnemyTurn(intercept, instinct));

    [Theory]
    [InlineData(2, false, 2)]
    [InlineData(2, true, 4)]   // Five-Hour Candle doubles growth
    [InlineData(0, true, 0)]
    public void CandleGrowth(int per, bool candle, int expected) => Assert.Equal(expected, ItemRules.CandleGrowth(per, candle));

    [Theory]
    [InlineData(0, 1)]   // first Simmer card this turn
    [InlineData(1, 0)]
    [InlineData(3, 0)]
    public void CandleDraw(int simmerPlayedBefore, int expected) => Assert.Equal(expected, ItemRules.CandleDraw(simmerPlayedBefore, 1));

    [Theory]
    [InlineData(false, 30)]
    [InlineData(true, 50)]
    public void WeakSpotPercent(bool tracker, int expected) => Assert.Equal(expected, ItemRules.WeakSpotPercent(tracker));

    [Theory]
    [InlineData(40, 100, 0, false, 30, false)]
    [InlineData(40, 100, 0, false, 50, true)]    // Anomaly Tracker widens the window
    [InlineData(50, 100, 0, false, 50, true)]
    [InlineData(51, 100, 0, false, 50, false)]
    [InlineData(90, 100, 5, false, 50, true)]    // Burn 5+ still counts
    [InlineData(90, 100, 0, true, 30, true)]     // marked still counts
    public void WeakSpotWithPercent(int hp, int maxHp, int burn, bool marked, int percent, bool expected) =>
        Assert.Equal(expected, ThreatRules.IsWeakSpot(hp, maxHp, burn, marked, percent));

    [Theory]
    [InlineData(0, 0)]
    [InlineData(3, 6)]
    [InlineData(5, 10)]
    [InlineData(7, 10)]   // capped
    public void TrackerBlock(int highestTier, int expected) => Assert.Equal(expected, ItemRules.TrackerBlock(highestTier, 2, 10));
}
