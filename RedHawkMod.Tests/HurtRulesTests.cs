using RedHawkMod.RedHawkModCode.Logic;
using Xunit;

// Which hurt animation RedHawk plays when a hit lands (user, 2026-11-29):
// - a hit that spends his last Flight knocks him out of the air: always the heavy hit, even if it was blocked;
// - while he stays airborne: only the fly hit, its recoil in 4 steps by the damage taken as % of max HP
//   (under 5% / 5-10% / 10-20% / 20%+ -> fly_hurt_1..4);
// - on the ground: heavy at 15%+ of max HP in one hit, light below that;
// - no damage taken (blocked) and no Flight lost: nothing.
public class HurtRulesTests
{
    const int Hp = 75;

    [Theory]
    [InlineData(0, false, 1, "hurt_light")]
    [InlineData(0, false, 11, "hurt_light")]    // 11/75 = 14.7%
    [InlineData(0, false, 12, "hurt_heavy")]    // 16%
    [InlineData(0, false, 40, "hurt_heavy")]
    public void Ground_hits_are_light_or_heavy_at_15_percent(int flight, bool spends, int dmg, string expected) =>
        Assert.Equal(expected, HurtRules.Choose(flight, spends, dmg, Hp, alive: true));

    [Fact]
    public void Heavy_threshold_follows_max_hp()
    {
        Assert.Equal("hurt_light", HurtRules.Choose(0, false, 14, 100, true));
        Assert.Equal("hurt_heavy", HurtRules.Choose(0, false, 15, 100, true));
    }

    [Theory]
    [InlineData(1, 0)]
    [InlineData(1, 1)]
    [InlineData(1, 30)]
    public void Losing_the_last_flight_to_a_hit_is_always_heavy(int flight, int dmg) =>
        Assert.Equal("hurt_heavy", HurtRules.Choose(flight, spendsFlight: true, dmg, Hp, alive: true));

    [Theory]
    [InlineData(1, 3, "fly_hurt_1")]    // 4%
    [InlineData(2, 3, "fly_hurt_1")]
    [InlineData(2, 4, "fly_hurt_2")]    // 5.3%
    [InlineData(2, 7, "fly_hurt_2")]    // 9.3%
    [InlineData(3, 8, "fly_hurt_3")]    // 10.7%
    [InlineData(3, 14, "fly_hurt_3")]   // 18.7%
    [InlineData(5, 15, "fly_hurt_4")]   // 20%
    [InlineData(5, 50, "fly_hurt_4")]
    public void Airborne_hits_scale_the_fly_recoil(int flight, int dmg, string expected)
    {
        bool spends = flight > 1;   // a spending hit that leaves Flight behind, or (flight 1) damage that spends none
        Assert.Equal(expected, HurtRules.Choose(flight, spends, dmg, Hp, alive: true));
    }

    [Theory]
    [InlineData(0, false)]
    [InlineData(3, true)]   // Flight left after the hit and it was all blocked
    [InlineData(1, false)]
    public void Blocked_hits_play_nothing(int flight, bool spends) =>
        Assert.Null(HurtRules.Choose(flight, spends, 0, Hp, alive: true));

    [Fact]
    public void Dead_plays_nothing() => Assert.Null(HurtRules.Choose(1, true, 20, Hp, alive: false));

    // Hurt animations are one-shots: FlightHover must let them finish (they hand back to idle / fly themselves).
    [Theory]
    [InlineData("hurt_light", false)]
    [InlineData("hurt_heavy", false)]
    [InlineData("hurt_heavy", true)]   // the frame before the last Flight is removed
    [InlineData("fly_hurt_1", true)]
    [InlineData("fly_hurt_4", true)]
    public void Hurts_are_not_interrupted(string current, bool flying) =>
        Assert.Null(BodyAnimRules.Choose(current, flying, alive: true));

    [Fact]
    public void Fly_hurt_after_flight_is_gone_lands() =>
        Assert.Equal("idle", BodyAnimRules.Choose("fly_hurt_2", flying: false, alive: true));

    [Theory]
    [InlineData("fly_hurt_3", "idle")]
    [InlineData("hurt_heavy", null)]
    public void Landing_hands_fly_hurts_to_idle(string current, string? expected) =>
        Assert.Equal(expected, BodyAnimRules.OnLanding(current, alive: true));
}
