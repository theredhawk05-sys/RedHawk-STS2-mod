using RedHawkMod.RedHawkModCode.Logic;
using Xunit;

/// <summary>Kouji companion (colorless event, like Byrdonis Nest). Written from the approved design before the code (2026-11-30).</summary>
public class KoujiRulesTests
{
    // ---- Card "Kouji, Shield!": 1 Energy, gain 30 Block, Exhaust; upgrade +10 ----

    [Fact] public void CardCostsOne() => Assert.Equal(1, KoujiRules.CardCost);
    [Fact] public void CardBlock() => Assert.Equal(30, KoujiRules.CardBlock);
    [Fact] public void UpgradeAddsTen() => Assert.Equal(10, KoujiRules.CardBlockUpgrade);

    // ---- Event: any character, never when someone already has a pet or Kouji ----

    [Theory]
    [InlineData(false, false, true)]
    [InlineData(true, false, false)]   // Byrdpip / Osty owner: one pet only, same rule as Byrdonis Nest
    [InlineData(false, true, false)]   // already travelling with Kouji
    [InlineData(true, true, false)]
    public void EventAllowed(bool anyPlayerHasPet, bool anyPlayerHasKouji, bool expected) =>
        Assert.Equal(expected, KoujiRules.EventAllowed(anyPlayerHasPet, anyPlayerHasKouji));

    // ---- "Leave him be" pays out like Byrdonis Nest's Eat ----

    [Fact] public void LeaveGivesSevenMaxHp() => Assert.Equal(7, KoujiRules.LeaveMaxHp);
}
