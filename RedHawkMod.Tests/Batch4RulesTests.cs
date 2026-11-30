using RedHawkMod.RedHawkModCode.Logic;
using Xunit;

public class Batch4RetainRulesTests
{
    [Theory]
    [InlineData(0, 3, 3)]
    [InlineData(3, 3, 6)]
    [InlineData(5, 0, 5)]
    [InlineData(5, -2, 5)]   // never shrinks
    public void BoostAddsToBonus(int bonus, int extra, int expected) => Assert.Equal(expected, SimmerRules.Boost(bonus, extra));

    [Theory]
    [InlineData(3, 0, 3)]
    [InlineData(3, 1, 2)]
    [InlineData(3, 3, 0)]
    [InlineData(3, 7, 0)]   // min 0
    [InlineData(0, 2, 0)]
    public void FiveHoursCostDropsPerTurnMinZero(int cost, int turns, int expected) => Assert.Equal(expected, RetainRules.FiveHoursCost(cost, turns));

    [Theory]
    [InlineData(true, 2, 2)]
    [InlineData(false, 2, 0)]
    [InlineData(true, 0, 0)]
    public void PatientFlameBurnOnlyForRetained(bool retained, int amount, int expected) => Assert.Equal(expected, RetainRules.PatientFlameBurn(retained, amount));

    [Theory]
    [InlineData(0, 0)]
    [InlineData(1, 1)]
    [InlineData(3, 3)]
    public void PilotLightExtraEqualsStacks(int stacks, int expected) => Assert.Equal(expected, RetainRules.PilotLightExtra(stacks));

    [Theory]
    [InlineData(true, false)]    // Kouji's Lesson: hand is never flushed
    [InlineData(false, true)]
    public void FlushOnlyWithoutKeepHand(bool keepsHand, bool flush) => Assert.Equal(flush, RetainRules.ShouldFlush(keepsHand));
}
