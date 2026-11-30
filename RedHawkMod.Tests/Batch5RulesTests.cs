using RedHawkMod.RedHawkModCode.Logic;
using Xunit;

public class Batch5ThreatRulesTests
{
    [Theory]
    [InlineData(100, 20, 0, false, false)]
    [InlineData(100, 20, 0, true, true)]    // marked counts as Weak Spot
    [InlineData(30, 100, 0, false, true)]   // 30% HP
    [InlineData(100, 100, 5, false, true)]  // Burn 5+
    public void MarkedWeakSpot(int hp, int max, int burn, bool marked, bool expected) => Assert.Equal(expected, ThreatRules.IsWeakSpot(hp, max, burn, marked));

    [Theory]
    [InlineData(true, 10, 14, 15, 14)]   // 10 HP weak: kill needs max(14,10) = 14 (already enough)
    [InlineData(true, 14, 10, 15, 14)]   // under 15 HP: damage = HP
    [InlineData(true, 15, 10, 15, 10)]   // exactly 15 is not under 15
    [InlineData(false, 5, 14, 15, 14)]   // not weak: plain damage
    public void CrackTheGem(bool weak, int hp, int expectedUnused, int limit, int dummy)
    {
        int dmg = ThreatRules.CrackDamage(weak, hp, 14, limit);
        if (weak && hp < limit) Assert.Equal(Math.Max(14, hp), dmg); else Assert.Equal(14, dmg);
    }

    [Theory]
    [InlineData(0, 7)]
    [InlineData(2, 7)]
    [InlineData(3, 14)]   // tier C or higher doubles
    [InlineData(5, 14)]
    public void PickYourMoment(int tier, int dmg) => Assert.Equal(dmg, ThreatRules.PickDamage(tier, 7));

    [Fact]
    public void ThreatAssessmentIsMultipleOfTotalTiers()
    {
        Assert.Equal(0, ThreatRules.AssessmentBlock(new int[0], 2));
        Assert.Equal(2 * (3 + 5 + 0), ThreatRules.AssessmentBlock(new[] { 3, 5, 0 }, 2));
        Assert.Equal(3 * 4, ThreatRules.AssessmentBlock(new[] { 4 }, 3));
    }

    [Theory]
    [InlineData(new int[0], -1)]
    [InlineData(new[] { 2 }, 0)]
    [InlineData(new[] { 1, 4, 3 }, 1)]
    [InlineData(new[] { 3, 3 }, 0)]    // ties: first
    public void HighestThreatIndex(int[] tiers, int expected) => Assert.Equal(expected, ThreatRules.HighestThreatIndex(tiers));

    [Theory]
    [InlineData(true, 30, 30)]
    [InlineData(false, 30, 15)]
    public void FinalGem(bool weak, int expectedWeakVal, int expected)
        => Assert.Equal(weak ? 30 : 15, ThreatRules.FinalGemDamage(weak, 15, 30));

    [Theory]
    [InlineData(0, 1, 0)]
    [InlineData(3, 1, 3)]
    [InlineData(5, 2, 10)]
    public void TierBonus(int tier, int per, int expected) => Assert.Equal(expected, ThreatRules.TierBonus(tier, per));

    [Theory]
    [InlineData(2, 2, 0)]
    [InlineData(3, 2, 2)]    // tier C or higher
    [InlineData(5, 3, 3)]
    public void ThreatScannerBurn(int tier, int amount, int expected) => Assert.Equal(expected, ThreatRules.ScannerBurn(tier, amount));

    [Theory]
    [InlineData(0, true)]
    [InlineData(1, false)]
    [InlineData(3, false)]
    public void FirstSkillFree(int skillsPlayed, bool free) => Assert.Equal(free, ThreatRules.FirstSkillFree(skillsPlayed));
}

public class Batch5AncientRulesTests
{
    [Theory]
    [InlineData(2, 4)]
    [InlineData(0, 0)]
    public void WhiteHeatDoublesBurn(int amount, int expected) => Assert.Equal(expected, AncientRules.WhiteHeatBurn(amount));

    [Theory]
    [InlineData("Fireball", true)]
    [InlineData("FlameOrbs", true)]
    [InlineData("Shockwave", true)]
    [InlineData("ShockwaveRising", false)]
    [InlineData("CinderToss", false)]
    public void WhiteHeatCards(string name, bool yes) => Assert.Equal(yes, AncientRules.IsWhiteHeatCard(name));

    [Theory]
    [InlineData(1, 2)]
    [InlineData(2, 4)]
    public void MastersFlameBurn(int stacks, int expected) => Assert.Equal(expected, AncientRules.MastersFlameBurn(stacks));
}
