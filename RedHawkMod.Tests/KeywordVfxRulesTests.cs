using RedHawkMod.RedHawkModCode.Logic;
using Xunit;

public class KeywordVfxRulesTests
{
    [Theory]
    [InlineData(0, 0)]
    [InlineData(1, 0)]
    [InlineData(4, 0)]
    [InlineData(5, 1)]   // Scorched
    [InlineData(9, 1)]
    [InlineData(10, 2)]  // Blazing
    [InlineData(40, 2)]
    public void BurnAuraStartsAtScorchedAndGrowsAtBlazing(int burn, int tier) =>
        Assert.Equal(tier, KeywordVfxRules.BurnAuraTier(burn));

    [Theory]
    [InlineData(-1, 0)]
    [InlineData(0, 0)]
    [InlineData(1, 1)]
    [InlineData(5, 5)]
    [InlineData(8, 8)]
    [InlineData(30, 8)]
    public void InterceptRingHasOneFlamePerStackUpToEight(int stacks, int flames) =>
        Assert.Equal(flames, KeywordVfxRules.InterceptFlames(stacks));

    [Theory]
    [InlineData(0, 3, "SIMMER +3")]
    [InlineData(6, 8, "SIMMER +2")]
    [InlineData(4, 4, null)]   // Pilot Light with nothing to add
    [InlineData(4, 0, null)]   // reset on play is not growth
    public void SimmerPopupShowsOnlyGrowth(int before, int after, string? label) =>
        Assert.Equal(label, KeywordVfxRules.SimmerLabel(before, after));

    [Fact]
    public void PopupsAtTheSameMomentAreStaggered()
    {
        var s = new PopupStagger(0.25);
        Assert.Equal(0.0, s.Take(10.0), 6);
        Assert.Equal(0.25, s.Take(10.0), 6);
        Assert.Equal(0.5, s.Take(10.0), 6);
        Assert.Equal(0.25, s.Take(10.5), 6); // the queue runs until 10.75
    }

    [Fact]
    public void ALaterPopupDoesNotWait()
    {
        var s = new PopupStagger(0.25);
        s.Take(10.0);
        Assert.Equal(0.0, s.Take(30.0), 6);
    }
}
