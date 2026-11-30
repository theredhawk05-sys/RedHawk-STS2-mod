using RedHawkMod.RedHawkModCode.Logic;
using Xunit;

// Melee and dive cards play one "charge" body animation: he dashes to the target, hits on contact, and dashes home.
public class ChargeRulesTests
{
    [Theory]
    [InlineData("TalonDash")] [InlineData("Swoop")] [InlineData("TalonFlurry")] [InlineData("ScanStrike")]
    [InlineData("PickYourMoment")] [InlineData("GemSmash")] [InlineData("CrackTheGem")] [InlineData("FinalGem")]
    public void Melee_cards_charge(string card) => Assert.Equal(ChargeKind.Melee, ChargeRules.KindOf(card));

    [Theory]
    [InlineData("Dive")] [InlineData("Skyfall")]
    public void Dive_cards_charge_from_above(string card) => Assert.Equal(ChargeKind.Dive, ChargeRules.KindOf(card));

    [Theory]
    [InlineData("Fireball")] [InlineData("Detonate")] [InlineData("Meltdown")] [InlineData("Conflagration")]
    [InlineData("FeatherDart")] [InlineData("FlameShield")] [InlineData("Shockwave")] [InlineData("")]
    public void Everything_else_still_shoots(string card) => Assert.Equal(ChargeKind.None, ChargeRules.KindOf(card));

    [Theory]
    [InlineData("Dive", 0, ChargeKind.None)]       // Dive with no Flight does nothing: no dash into a whiff
    [InlineData("Dive", 2, ChargeKind.Dive)]
    [InlineData("Skyfall", 0, ChargeKind.Dive)]    // Skyfall still hits for its base damage
    [InlineData("Swoop", 0, ChargeKind.Melee)]
    public void Dive_without_Flight_does_not_charge(string card, int flight, ChargeKind expected) =>
        Assert.Equal(expected, ChargeRules.KindFor(card, flight));

    [Fact]
    public void Ten_cards_charge() => Assert.Equal(10, ChargeRules.Cards.Count);

    [Fact]
    public void Timing_hits_inside_the_animation()
    {
        Assert.InRange(ChargeRules.Contact, 0.1f, ChargeRules.Length);
        Assert.True(ChargeRules.End > ChargeRules.Contact);
    }

    // ---- the dash path: (x, y) offset of his visuals from home; y < 0 is up ----
    [Theory]
    [InlineData(ChargeKind.Melee, false, 0f)]
    [InlineData(ChargeKind.Melee, true, 90f)]
    [InlineData(ChargeKind.Dive, true, 90f)]
    [InlineData(ChargeKind.Dive, false, 0f)]
    public void Starts_and_ends_at_home(ChargeKind kind, bool flying, float lift)
    {
        Assert.Equal((0f, 0f), ChargeRules.Offset(0f, 500f, kind, flying, lift));
        Assert.Equal((0f, 0f), ChargeRules.Offset(ChargeRules.End, 500f, kind, flying, lift));
        Assert.Equal((0f, 0f), ChargeRules.Offset(ChargeRules.End + 1f, 500f, kind, flying, lift));
    }

    [Theory]
    [InlineData(ChargeKind.Melee, false, 0f)]
    [InlineData(ChargeKind.Melee, true, 90f)]
    [InlineData(ChargeKind.Dive, true, 90f)]
    public void Reaches_the_target_on_contact_and_holds(ChargeKind kind, bool flying, float lift)
    {
        Assert.Equal(500f, ChargeRules.Offset(ChargeRules.Contact, 500f, kind, flying, lift).X, 2);
        Assert.Equal(500f, ChargeRules.Offset(ChargeRules.Contact + 0.1f, 500f, kind, flying, lift).X, 2);
    }

    [Fact]
    public void Moves_out_then_back_without_overshooting()
    {
        float prev = 0f;
        for (float t = 0f; t <= ChargeRules.Contact; t += 0.01f)
        {
            float x = ChargeRules.Offset(t, 500f, ChargeKind.Melee, false, 0f).X;
            Assert.InRange(x, prev - 0.001f, 500.001f);
            prev = x;
        }
        float mid = ChargeRules.Offset((ChargeRules.Contact + ChargeRules.End) / 2 + 0.1f, 500f, ChargeKind.Melee, false, 0f).X;
        Assert.InRange(mid, 0f, 499f);
    }

    [Fact]
    public void Ground_melee_leaps_in_an_arc()
    {
        float midway = (ChargeRules.DashStart + ChargeRules.Contact) / 2;
        Assert.True(ChargeRules.Offset(midway, 500f, ChargeKind.Melee, false, 0f).Y < -20f);
        Assert.Equal(0f, ChargeRules.Offset(ChargeRules.Contact, 500f, ChargeKind.Melee, false, 0f).Y, 2);
    }

    [Fact]
    public void Flying_melee_dashes_at_flight_height() =>
        Assert.Equal(0f, ChargeRules.Offset(0.2f, 500f, ChargeKind.Melee, true, 90f).Y, 2);

    [Fact]
    public void Dive_rises_then_drops_onto_the_target()
    {
        Assert.True(ChargeRules.Offset(ChargeRules.DashStart + 0.03f, 500f, ChargeKind.Dive, true, 90f).Y < 0f);
        // at contact he has dropped by his whole lift: body down at the target's height
        Assert.Equal(90f, ChargeRules.Offset(ChargeRules.Contact, 500f, ChargeKind.Dive, true, 90f).Y, 2);
    }

    [Fact]
    public void Dive_follows_the_live_lift_so_landing_never_sinks_below_the_ground()
    {
        // Dive spends all Flight on contact: FlightHover's lift then falls to 0, and the drop must fall with it
        float t = ChargeRules.Contact + 0.25f;
        Assert.Equal(0f, ChargeRules.Offset(t, 500f, ChargeKind.Dive, false, 0f).Y, 2);
        Assert.True(ChargeRules.Offset(t, 500f, ChargeKind.Dive, true, 40f).Y <= 40f);
    }

    [Fact]
    public void Dive_on_the_ground_leaps_high()
    {
        float midway = (ChargeRules.DashStart + ChargeRules.Contact) / 2;
        Assert.True(ChargeRules.Offset(midway, 500f, ChargeKind.Dive, false, 0f).Y
                    < ChargeRules.Offset(midway, 500f, ChargeKind.Melee, false, 0f).Y);
    }

    [Theory]
    [InlineData(100f, 800f, 700f - ChargeRules.Gap)]
    [InlineData(100f, 150f, 0f)]      // target right in front: no backwards dash
    public void Distance_stops_short_of_the_target(float hero, float target, float expected) =>
        Assert.Equal(expected, ChargeRules.Distance(hero, target), 2);

    // ---- syncing card VFX and damage to the fist landing ----
    [Theory]
    [InlineData(0f, 0.1f, 0.2f)]                 // VFX hits 0.1 s after spawn: spawn 0.2 s into the charge
    [InlineData(0.05f, 0.1f, 0.15f)]
    [InlineData(0f, 0.5f, 0f)]                   // slow VFX: spawn now
    [InlineData(-1f, 0.1f, 0f)]                  // no charge running
    public void Vfx_spawn_waits_so_its_hit_lands_on_contact(float since, float hit, float expected) =>
        Assert.Equal(expected, ChargeRules.SpawnDelay(since, hit), 3);

    [Theory]
    [InlineData(0f, 0.3f)]
    [InlineData(0.29f, ShotRules.MinDelay)]
    [InlineData(0.5f, ShotRules.MinDelay)]
    public void Damage_lands_on_contact(float since, float expected) =>
        Assert.Equal(expected, ChargeRules.AttackDelay(since), 3);

    // ---- which animation runs around a charge ----
    [Theory]
    [InlineData(true)] [InlineData(false)]
    public void Charge_is_not_interrupted(bool flying) =>
        Assert.Null(BodyAnimRules.Choose(BodyAnimRules.Charge, flying, alive: true));

    [Fact]
    public void Landing_mid_charge_leaves_it_alone() =>
        Assert.Null(BodyAnimRules.OnLanding(BodyAnimRules.Charge, alive: true));

    [Theory]
    [InlineData(true, "fly")]
    [InlineData(false, "idle")]
    public void After_the_charge_he_goes_back_to_idle_or_fly(bool flying, string expected) =>
        Assert.Equal(expected, BodyAnimRules.AfterCharge(flying, alive: true));

    [Fact]
    public void Dead_after_the_charge_plays_nothing() => Assert.Null(BodyAnimRules.AfterCharge(false, alive: false));
}
