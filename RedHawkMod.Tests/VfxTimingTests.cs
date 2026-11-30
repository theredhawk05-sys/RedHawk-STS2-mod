using RedHawkMod.RedHawkModCode.Logic;
using RedHawkMod.RedHawkModCode.Vfx;
using Xunit;

// Per-card VFX timing (ported from tools/vfx_cards.py). Cards wait SecondsToImpact before dealing damage,
// and every shot must leave the palm with the body's push (ShotRules.Release).
public class VfxTimingTests
{
    public static IEnumerable<object[]> AllKinds => Enum.GetValues<VfxKind>().Select(k => new object[] { k });

    [Theory, MemberData(nameof(AllKinds))]
    public void Every_kind_has_sane_timing(VfxKind k)
    {
        var t = VfxTiming.Of(k);
        Assert.True(t.Fps > 0);
        Assert.InRange(t.Hit, 0, t.Total - 1);
    }

    [Theory, MemberData(nameof(AllKinds))]
    public void Shots_leave_the_palm_at_the_release(VfxKind k)
    {
        var t = VfxTiming.Of(k);
        if (!t.Shot) return;
        Assert.Equal(ShotRules.Release, t.ReleaseFrame / t.Fps, 3);
        Assert.True(t.Hit >= t.ReleaseFrame, $"{k} lands before it is thrown");
    }

    [Theory, MemberData(nameof(AllKinds))]
    public void Seconds_to_impact_is_the_hit_frame(VfxKind k)
    {
        var t = VfxTiming.Of(k);
        Assert.Equal(t.Hit / t.Fps, VfxTiming.SecondsToImpact(k), 4);
    }

    [Fact]
    public void No_two_kinds_share_a_look()
    {
        var looks = Enum.GetValues<VfxKind>().Select(k => (VfxTiming.Of(k).Family, VfxTiming.Of(k).Variant)).ToList();
        Assert.Equal(looks.Count, looks.Distinct().Count());
    }

    [Fact]
    public void Card_effects_cover_every_card() =>
        Assert.Equal(95 - 6 + 8, Enum.GetValues<VfxKind>().Length);   // 89 new + the 8 original kinds

    [Theory]
    [InlineData(VfxKind.SlowFireball, 14, 34, true)]
    [InlineData(VfxKind.WrathOfTheFireball, 13, 33, true)]
    [InlineData(VfxKind.ScorchingRay, 5, 29, true)]
    [InlineData(VfxKind.PickYourMoment, 10, 28, false)]
    [InlineData(VfxKind.Meltdown, 14, 36, false)]
    [InlineData(VfxKind.Skyfall, 11, 35, false)]
    [InlineData(VfxKind.WingGuard, 6, 30, false)]
    public void Matches_the_preview(VfxKind k, int hit, int total, bool shot)
    {
        var t = VfxTiming.Of(k);
        Assert.Equal((hit, total, shot), (t.Hit, t.Total, t.Shot));
    }

    [Fact]
    public void Original_fireball_timing_is_unchanged()
    {
        var t = VfxTiming.Of(VfxKind.Fireball);
        Assert.Equal((24, 19), (t.Total, t.Hit));
        Assert.Equal(ShotRules.FpsForRelease(16), t.Fps);
    }
}
