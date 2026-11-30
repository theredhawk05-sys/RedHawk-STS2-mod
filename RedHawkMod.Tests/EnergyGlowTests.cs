using RedHawkMod.RedHawkModCode.Logic;
using Xunit;

namespace RedHawkMod.Tests;

// RedHawk's energy counter burns brighter the more energy he has.
public class EnergyGlowTests
{
    [Theory]
    [InlineData(0, 3)]
    [InlineData(0, 0)]
    [InlineData(-1, 3)]
    public void NoEnergy_NoFire(int energy, int max) => Assert.Equal(0f, EnergyGlow.Heat(energy, max));

    [Theory]
    [InlineData(3, 3)]
    [InlineData(4, 4)]
    [InlineData(1, 1)]
    public void FullEnergy_IsFullBlaze(int energy, int max) => Assert.Equal(1f, EnergyGlow.Heat(energy, max));

    [Fact]
    public void EveryPointOfEnergy_BurnsBrighter()
    {
        for (var e = 1; e <= 5; e++)
            Assert.True(EnergyGlow.Heat(e, 3) > EnergyGlow.Heat(e - 1, 3), $"energy {e}");
    }

    [Fact]
    public void AnyEnergy_IsClearlyLit() => Assert.True(EnergyGlow.Heat(1, 10) >= 0.25f);

    [Fact]
    public void Overcharge_GoesPastFull_ButIsCapped()
    {
        Assert.True(EnergyGlow.Heat(4, 3) > 1f);
        Assert.Equal(EnergyGlow.MaxHeat, EnergyGlow.Heat(99, 3));
    }

    [Fact]
    public void ZeroMaxWithEnergy_StaysInRange() =>
        Assert.InRange(EnergyGlow.Heat(2, 0), 1f, EnergyGlow.MaxHeat);
}
