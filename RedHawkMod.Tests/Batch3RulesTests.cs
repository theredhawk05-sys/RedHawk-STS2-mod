using RedHawkMod.RedHawkModCode.Logic;
using Xunit;

public class Batch3InterceptRulesTests
{
    [Theory]
    [InlineData(0, 6)]     // minimum
    [InlineData(10, 6)]
    [InlineData(20, 10)]   // half of what you intercepted
    [InlineData(31, 15)]
    public void RetaliateIsHalfInterceptedMin6(int intercepted, int dmg) => Assert.Equal(dmg, InterceptRules.RetaliateDamage(intercepted, 6));

    [Theory]
    [InlineData(0, 0)]
    [InlineData(1, 3)]
    [InlineData(4, 12)]
    public void ReturnedToSenderPerHit(int hits, int dmg) => Assert.Equal(dmg, InterceptRules.ReturnedDamage(hits, 3));

    [Theory]
    [InlineData(80, 20)]   // Blue Inferno nerf 2026-11-30: 25% Max HP, was 50%
    [InlineData(75, 18)]
    [InlineData(3, 1)]
    [InlineData(1, 1)]     // always heals at least 1
    public void PhoenixHealsQuarterMaxHp(int maxHp, int heal) => Assert.Equal(heal, InterceptRules.PhoenixHeal(maxHp));

    [Fact]
    public void StatsRecordHitsAndDamage()
    {
        var s = new InterceptStats();
        s.Record(12); s.Record(8); s.Record(0);   // a 0-damage hit is not an intercepted hit
        Assert.Equal(2, s.Hits);
        Assert.Equal(20, s.Damage);
        s.Reset();
        Assert.Equal(0, s.Hits);
        Assert.Equal(0, s.Damage);
    }

    [Theory]
    [InlineData(0, false)]
    [InlineData(1, true)]
    public void ScaldOnlyHitsAttackers(int intentDamage, bool burned) => Assert.Equal(burned, InterceptRules.IsAttacking(intentDamage));
}
