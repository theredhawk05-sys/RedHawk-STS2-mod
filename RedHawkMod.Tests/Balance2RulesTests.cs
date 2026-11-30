using RedHawkMod.RedHawkModCode.Logic;
using Xunit;

// Balance pass 2026-11-29: Intercept halves a hit (Flight + Intercept = a quarter), caps at 3 stacks,
// and all unused stacks fade after the enemy turn.
public class Balance2InterceptTests
{
    [Fact]
    public void InterceptCapsAtThree() => Assert.Equal(3, InterceptRules.MaxStacks);

    [Theory]
    [InlineData(6, 3)]
    [InlineData(3, 3)]
    [InlineData(2, 2)]
    [InlineData(0, 0)]
    [InlineData(-1, 0)]
    public void StacksAreCapped(int stacks, int capped) => Assert.Equal(capped, InterceptRules.Capped(stacks));

    [Theory]
    [InlineData(20, 5)]   // Flight halves to 10, Intercept halves to 5: a quarter of the hit
    [InlineData(12, 3)]
    [InlineData(7, 1)]    // 7 -> 3 -> 1
    [InlineData(1, 0)]
    public void FlightAndInterceptLeaveAQuarter(int hit, int after) =>
        Assert.Equal(after, InterceptRules.DamageAfter(FlightRules.ReduceHit(hit)));

    [Theory]
    [InlineData(10, 0.5)]
    [InlineData(7, 3.0 / 7)]
    [InlineData(0, 1)]
    public void MultiplierMatchesHalvedHit(int hit, double mult) =>
        Assert.Equal((decimal)mult, InterceptRules.Multiplier(hit), 6);

    [Theory]
    [InlineData(10, 2)]   // attacker Burn still a quarter of the full hit
    public void AttackerBurnUsesFullHit(int hit, int burn) => Assert.Equal(burn, InterceptRules.BurnForHit(hit));
}
