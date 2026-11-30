using RedHawkMod.RedHawkModCode.Logic;
using Xunit;

// Which body animation FlightHover should switch to each frame (null = leave the current one alone).
// Every RedHawk card play starts "shoot" (or "fly_shoot" while flying); the game's own Attack trigger finds no animation.
public class BodyAnimRulesTests
{
    [Theory]
    [InlineData("idle", true, "fly")]
    [InlineData("fly", false, "idle")]
    [InlineData("idle", false, null)]
    [InlineData("fly", true, null)]
    [InlineData("", false, "idle")]
    public void Idle_and_fly_follow_flight(string current, bool flying, string? expected) =>
        Assert.Equal(expected, BodyAnimRules.Choose(current, flying, alive: true));

    [Fact]
    public void Shoot_while_flying_becomes_fly_shoot() =>
        Assert.Equal("fly_shoot", BodyAnimRules.Choose("shoot", flying: true, alive: true));

    [Theory]
    [InlineData("shoot", false)]
    [InlineData("fly_shoot", true)]
    [InlineData("fly_shoot", false)]   // landed mid-shot: finish it, "fly" then hands over to idle
    public void Shots_are_not_interrupted(string current, bool flying) =>
        Assert.Null(BodyAnimRules.Choose(current, flying, alive: true));

    [Theory]
    [InlineData("die", true)]
    [InlineData("idle", true)]
    public void Dead_creatures_are_left_alone(string current, bool flying) =>
        Assert.Null(BodyAnimRules.Choose(current, flying, alive: false));

    [Fact]
    public void Revive_is_not_interrupted() => Assert.Null(BodyAnimRules.Choose("revive", true, alive: true));

    // FlightHover stops once fully landed; nothing would switch fly (or fly_shoot's hand-off to fly) back to idle later.
    [Theory]
    [InlineData("fly", true, "idle")]
    [InlineData("fly_shoot", true, "idle")]
    [InlineData("shoot", true, null)]   // ground shot finishes and returns to idle by itself
    [InlineData("idle", true, null)]
    [InlineData("revive", true, null)]
    [InlineData("fly", false, null)]     // dead: "die" owns the body
    public void Landing(string current, bool alive, string? expected) =>
        Assert.Equal(expected, BodyAnimRules.OnLanding(current, alive));

    [Theory]
    [InlineData(false, "shoot")]
    [InlineData(true, "fly_shoot")]
    public void Card_play_animation(bool flying, string expected) => Assert.Equal(expected, BodyAnimRules.ShootFor(flying));
}

public class ShotRulesTests
{
    [Fact]
    public void Release_is_quick() => Assert.InRange(ShotRules.Release, 0.15f, 0.35f);

    // The game waits AttackAnimDelay before dealing card damage: land it on the palm push (cards without their own VFX).
    [Theory]
    [InlineData(0.0f, 0.25f)]        // plain attack card: hit as the palm pushes out
    [InlineData(0.1f, 0.15f)]
    [InlineData(0.3f, 0.02f)]        // card already waited for its own projectile (Fireball): hit right away
    [InlineData(2.0f, 0.02f)]
    [InlineData(-1f, 0.15f)]         // no shot running: the game's usual delay
    public void Attack_delay(float sinceShot, float expected) =>
        Assert.Equal(expected, ShotRules.AttackDelay(sinceShot), 3);

    // Fireball VFX: its charge (in the palm) must end on the body's release frame.
    [Fact]
    public void Fireball_charge_matches_release() =>
        Assert.Equal(ShotRules.Release, 16 / ShotRules.FpsForRelease(16), 3);
}
