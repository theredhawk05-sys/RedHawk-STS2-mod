using RedHawkMod.RedHawkModCode.Logic;
using Xunit;

public class BurnFlightRulesTests
{
    [Theory]
    [InlineData(10, 5)]
    [InlineData(9, 4)]
    [InlineData(1, 0)]
    [InlineData(0, 0)]
    public void FlightHalvesHitRoundingDown(int hit, int expected) => Assert.Equal(expected, FlightRules.ReduceHit(hit));

    [Theory]
    [InlineData(4, 4, 3)]   // damage = stacks, then -25% rounded down
    [InlineData(1, 1, 1)]
    [InlineData(0, 0, 0)]
    public void BurnTick(int burn, int dmg, int next)
    {
        var (d, n) = BurnRules.Tick(burn);
        Assert.Equal(dmg, d);
        Assert.Equal(next, n);
    }

    [Theory]
    [InlineData(5, 10)]
    [InlineData(0, 0)]
    public void DetonateDamage(int burn, int dmg) => Assert.Equal(dmg, BurnRules.DetonateDamage(burn));

    [Theory]
    [InlineData(3, 3)]
    [InlineData(0, 0)]
    public void FanDoubles(int burn, int added) => Assert.Equal(added, BurnRules.FanAdded(burn));

    [Theory]
    [InlineData(3, 12)]
    [InlineData(0, 0)]
    public void DiveDamage(int flight, int dmg) => Assert.Equal(dmg, FlightRules.DiveDamage(flight));
}
