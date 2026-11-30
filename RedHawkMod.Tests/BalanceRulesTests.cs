using RedHawkMod.RedHawkModCode.Logic;
using Xunit;

// Balance pass 2026-11-28: Burn loses 25% per tick (rounded down), Intercept halves each turn, Ring of Fire only refills.
public class BalanceRulesTests
{
    [Theory]
    [InlineData(20, 15)]
    [InlineData(8, 6)]
    [InlineData(5, 4)]
    [InlineData(4, 3)]
    [InlineData(3, 3)]   // 25% of 3 rounds down to 0: small Burn does not decay
    [InlineData(1, 1)]
    [InlineData(0, 0)]
    public void BurnLosesQuarterRoundedDown(int burn, int next)
    {
        var (dmg, n) = BurnRules.Tick(burn);
        Assert.Equal(burn, dmg);
        Assert.Equal(next, n);
        Assert.Equal(next, BurnRules.Tick(burn, false, false).next);
    }

    [Fact]
    public void EverburnAndLingeringStillStopDecay()
    {
        Assert.Equal(20, BurnRules.Tick(20, true, false).next);
        Assert.Equal(20, BurnRules.Tick(20, false, true).next);
    }

    [Theory]
    [InlineData(0, 1, 1)]
    [InlineData(0, 2, 2)]
    [InlineData(1, 1, 0)]
    [InlineData(3, 2, 0)]
    public void RingOfFireOnlyWhenNoIntercept(int intercept, int stacks, int gain) => Assert.Equal(gain, InterceptRules.RingOfFireGain(intercept, stacks));

    [Theory]
    [InlineData(10, 2, 20)]
    [InlineData(7, 1, 7)]
    [InlineData(0, 2, 0)]
    public void ConflagrationScalesWithMult(int burn, int mult, int dmg) => Assert.Equal(dmg, BurnRules.ConflagrationDamage(burn, mult));

    // Simmer grows at end of turn only when the card was actually kept in hand (in the retained list).
    [Theory]
    [InlineData(0, 3, true, 3)]
    [InlineData(3, 3, true, 6)]
    [InlineData(3, 3, false, 3)]
    public void SimmerGrowsOnlyWhenRetained(int bonus, int per, bool retained, int next) => Assert.Equal(next, SimmerRules.GrowIfRetained(bonus, per, retained));

    // Flight: enemy intents show the full hit; only a real attack in progress gets halved (or cut to a third with Ascendant).
    [Theory]
    [InlineData(12, 2, false, false, 12)]  // intent preview: full number
    [InlineData(12, 2, true, false, 6)]    // real attack: halved
    [InlineData(12, 0, true, false, 12)]   // no Flight left
    [InlineData(12, 1, true, true, 4)]     // Ascendant
    [InlineData(7, 1, true, false, 3)]
    public void FlightHalvesOnlyRealHits(int hit, int flight, bool realAttack, bool ascendant, int expected) =>
        Assert.Equal(expected, FlightRules.HitAfterFlight(hit, flight, realAttack, ascendant));

    [Theory]
    [InlineData(12, 6, 6)]
    [InlineData(7, 3, 4)]
    public void FlightPopupShowsDamageSaved(int hit, int after, int saved) => Assert.Equal(saved, FlightRules.Saved(hit, after));
}
