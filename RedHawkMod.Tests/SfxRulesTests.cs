using RedHawkMod.RedHawkModCode.Logic;
using Xunit;

namespace RedHawkMod.Tests;

public class SfxRulesTests
{
    [Fact]
    public void Own_events_round_trip()
    {
        foreach (var s in Enum.GetValues<RedSfx>())
        {
            Assert.True(SfxRules.TryParse(SfxRules.Event(s), out var back));
            Assert.Equal(s, back);
        }
    }

    [Theory]
    [InlineData("event:/sfx/characters/ironclad/ironclad_attack")]
    [InlineData("redhawk:nothing")]
    [InlineData("redhawk:0")]
    [InlineData("")]
    [InlineData(null)]
    public void Game_events_are_left_alone(string? path) => Assert.False(SfxRules.TryParse(path, out _));

    [Fact]
    public void Every_sound_has_a_file()
    {
        var dir = new DirectoryInfo(AppContext.BaseDirectory);
        while (dir != null && !Directory.Exists(Path.Combine(dir.FullName, "RedHawkMod.Tests"))) dir = dir.Parent;
        Assert.NotNull(dir);
        foreach (var s in Enum.GetValues<RedSfx>())
            Assert.True(File.Exists(Path.Combine(dir!.FullName, "RedHawkMod", "RedHawkMod", SfxRules.File(s))), SfxRules.File(s));
    }

    [Theory]
    [InlineData(-1f, 0f)]       // no shot animation running: play at once
    [InlineData(0f, 0.25f)]     // wait for the palm push
    [InlineData(0.1f, 0.15f)]
    [InlineData(0.6f, 0f)]      // later hits of a multi-hit card
    public void Attack_sound_lands_on_the_palm_push(float sinceShot, float delay) =>
        Assert.Equal(delay, SfxRules.Delay(RedSfx.Attack, sinceShot), 3);

    [Fact]
    public void Other_sounds_never_wait()
    {
        foreach (var s in Enum.GetValues<RedSfx>().Where(s => s != RedSfx.Attack))
            Assert.Equal(0f, SfxRules.Delay(s, 0f));
    }

    [Theory]
    [InlineData("Hit", false, true)]
    [InlineData("Hit", true, false)]      // a killing hit: only the death sound
    [InlineData("Attack", false, false)]
    [InlineData("Cast", false, false)]
    public void Hurt_plays_on_a_survived_hit(string trigger, bool dead, bool plays) =>
        Assert.Equal(plays, SfxRules.IsHurt(trigger, dead));

    [Theory]
    [InlineData(RedSfx.Hurt, 0.0, false)]     // two hits in the same frame: one sound
    [InlineData(RedSfx.Hurt, 0.2, true)]      // multi-hit attacks are heard hit by hit
    [InlineData(RedSfx.Burn, 0.0, false)]     // several enemies burning at once: one crackle
    [InlineData(RedSfx.Burn, 0.6, true)]
    [InlineData(RedSfx.Death, 1.0, false)]    // the game can start the death animation twice
    [InlineData(RedSfx.Death, 10.0, true)]
    [InlineData(RedSfx.Attack, 0.0, true)]
    [InlineData(RedSfx.Select, 0.0, true)]
    public void Repeats_are_limited(RedSfx s, double sinceLast, bool plays) =>
        Assert.Equal(plays, SfxRules.CanPlay(s, sinceLast));
}
