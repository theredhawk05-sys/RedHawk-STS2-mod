using RedHawkMod.RedHawkModCode.Logic;
using Xunit;

public class ThreatRulesTests
{
    [Theory]
    [InlineData(0, 0)]    // F: no attack
    [InlineData(1, 1)]    // E
    [InlineData(5, 1)]
    [InlineData(6, 2)]    // D
    [InlineData(10, 2)]
    [InlineData(11, 3)]   // C
    [InlineData(15, 3)]
    [InlineData(16, 4)]   // B
    [InlineData(25, 4)]
    [InlineData(26, 5)]   // A
    [InlineData(99, 5)]
    public void TierBands(int damage, int tier) => Assert.Equal(tier, ThreatRules.Tier(damage));

    [Theory]
    [InlineData(0, 'F')]
    [InlineData(3, 'E')]
    [InlineData(8, 'D')]
    [InlineData(12, 'C')]
    [InlineData(20, 'B')]
    [InlineData(40, 'A')]
    public void TierLetters(int damage, char letter) => Assert.Equal(letter, ThreatRules.Letter(ThreatRules.Tier(damage)));

    [Theory]
    [InlineData(30, 100, 0, true)]    // exactly 30% HP
    [InlineData(31, 100, 0, false)]
    [InlineData(100, 100, 5, true)]   // Burn 5+
    [InlineData(100, 100, 4, false)]
    [InlineData(0, 100, 0, true)]
    public void WeakSpot(int hp, int max, int burn, bool expected) => Assert.Equal(expected, ThreatRules.IsWeakSpot(hp, max, burn));
}

public class SimmerRulesTests
{
    [Fact]
    public void GrowsByAmountEachTurnHeld() => Assert.Equal(6, SimmerRules.Grow(3, 3));

    [Fact]
    public void ValueIsBasePlusBonus() => Assert.Equal(9, SimmerRules.Value(6, 3));

    [Fact]
    public void PlayingResetsBonus() => Assert.Equal(0, SimmerRules.Reset());

    [Fact]
    public void NegativeGrowthIgnored() => Assert.Equal(2, SimmerRules.Grow(2, -1));
}

public class InterceptRulesTests
{
    [Theory]
    [InlineData(12, 3)]   // a quarter
    [InlineData(8, 2)]
    [InlineData(5, 1)]
    [InlineData(1, 1)]    // any real hit gives at least 1
    [InlineData(0, 0)]
    public void AttackerBurnIsQuarterOfHit(int hit, int burn) => Assert.Equal(burn, InterceptRules.BurnForHit(hit));

    [Theory]
    [InlineData(10, 5)]   // intercepted hit is halved (balance pass 2026-11-29)
    [InlineData(7, 3)]    // rounded down
    [InlineData(1, 0)]
    [InlineData(0, 0)]
    public void InterceptedHitDamage(int hit, int dmg) => Assert.Equal(dmg, InterceptRules.DamageAfter(hit));
}

public class BurnThresholdTests
{
    [Theory]
    [InlineData(4, false)]
    [InlineData(5, true)]
    public void Scorched(int burn, bool on) => Assert.Equal(on, BurnRules.IsScorched(burn));

    [Theory]
    [InlineData(9, false)]
    [InlineData(10, true)]
    public void Blazing(int burn, bool on) => Assert.Equal(on, BurnRules.IsBlazing(burn));

    [Theory]
    [InlineData(4, 1.0)]
    [InlineData(5, 1.25)]
    [InlineData(12, 1.25)]
    public void ScorchedMultiplier(int burn, double mult) => Assert.Equal((decimal)mult, BurnRules.DamageMultiplier(burn));

    [Fact]
    public void BlazingSpreadsTwo() => Assert.Equal(2, BurnRules.BlazingSpread);
}
