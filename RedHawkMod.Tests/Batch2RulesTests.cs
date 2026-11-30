using RedHawkMod.RedHawkModCode.Logic;
using Xunit;

public class Batch2BurnRulesTests
{
    [Theory]
    [InlineData(4, 7)]
    [InlineData(5, 14)]    // Scorched: double
    [InlineData(20, 14)]
    public void ScorchingRay(int burn, int dmg) => Assert.Equal(dmg, BurnRules.ScorchingRayDamage(burn, 7));

    [Theory]
    [InlineData(0, 0)]
    [InlineData(1, 1)]     // half, rounded up
    [InlineData(4, 2)]
    [InlineData(7, 4)]
    public void WildfireCopiesHalf(int burn, int copy) => Assert.Equal(copy, BurnRules.WildfireCopy(burn));

    [Theory]
    [InlineData(0, 0)]
    [InlineData(5, 15)]
    public void MeltdownTriple(int burn, int dmg) => Assert.Equal(dmg, BurnRules.MeltdownDamage(burn, 3));

    [Theory]
    [InlineData(0, 0)]
    [InlineData(6, 6)]
    public void ConflagrationEqualsBurn(int burn, int dmg) => Assert.Equal(dmg, BurnRules.ConflagrationDamage(burn));

    [Theory]
    [InlineData(0, 0)]
    [InlineData(5, 5)]
    public void FlashoverDoubles(int burn, int added) => Assert.Equal(added, BurnRules.FanAdded(burn));

    [Theory]
    [InlineData(0, 0)]
    [InlineData(5, 5)]
    public void BackdraftTicksOnceNoDecay(int burn, int dmg) => Assert.Equal(dmg, BurnRules.BackdraftDamage(burn));

    // decay: only Everburn and Lingering Flame (6+) stop it; Flight does not
    [Theory]
    [InlineData(5, false, false, 4)]
    [InlineData(5, true, false, 5)]     // Everburn
    [InlineData(5, false, true, 4)]     // Lingering Flame needs 6+
    [InlineData(6, false, true, 6)]
    [InlineData(1, false, false, 1)]
    public void TickDecay(int burn, bool everburn, bool lingering, int next)
    {
        var (dmg, n) = BurnRules.Tick(burn, everburn, lingering);
        Assert.Equal(burn, dmg);
        Assert.Equal(next, n);
    }
}

public class Batch2FlightRulesTests
{
    [Theory]
    [InlineData(0, 1)]     // min 1
    [InlineData(1, 3)]
    [InlineData(4, 12)]
    public void PinionBarrage(int flight, int dmg) => Assert.Equal(dmg, FlightRules.PinionDamage(flight, 3));

    [Theory]
    [InlineData(0, 0)]
    [InlineData(2, 2)]
    [InlineData(5, 3)]     // max 3
    public void HawksEyeDraws(int flight, int cards) => Assert.Equal(cards, FlightRules.HawksEyeDraw(flight, 3));

    [Theory]
    [InlineData(0, 10)]
    [InlineData(3, 22)]
    public void SkyfallScales(int flight, int dmg) => Assert.Equal(dmg, FlightRules.SkyfallDamage(flight, 10, 4));

    [Theory]
    [InlineData(0, 0)]
    [InlineData(4, 4)]
    public void WingspanDoubles(int flight, int added) => Assert.Equal(added, FlightRules.WingspanAdded(flight));

    [Theory]
    [InlineData(0, 0)]
    [InlineData(4, 0)]
    [InlineData(5, 1)]
    [InlineData(10, 2)]
    [InlineData(23, 4)]
    public void ThermalPerFiveBurn(int totalBurn, int gain) => Assert.Equal(gain, FlightRules.ThermalGain(totalBurn, 1));

    [Fact]
    public void ThermalStacks() => Assert.Equal(4, FlightRules.ThermalGain(10, 2));

    [Theory]
    [InlineData(9, 3)]     // Ascendant: a third
    [InlineData(10, 3)]
    [InlineData(2, 0)]
    [InlineData(0, 0)]
    public void AscendantThird(int hit, int taken) => Assert.Equal(taken, FlightRules.ReduceHit(hit, true));

    [Fact]
    public void WithoutAscendantStillHalf() => Assert.Equal(5, FlightRules.ReduceHit(10, false));

    [Theory]
    [InlineData(0, 3, 0)]
    [InlineData(2, 3, 3)]
    [InlineData(2, 4, 4)]
    public void ApexPredatorBonus(int flight, int stacks, int bonus) => Assert.Equal(bonus, FlightRules.ApexBonus(flight, stacks));

    [Theory]
    [InlineData(0, 1)]
    [InlineData(1, 0)]
    public void TailwindOnlyWithNoFlight(int flight, int gain) => Assert.Equal(gain, FlightRules.TailwindGain(flight, 1));
}
