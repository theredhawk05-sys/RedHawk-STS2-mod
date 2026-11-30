namespace RedHawkMod.RedHawkModCode.Logic;

/// <summary>Which body animation to switch to each frame (pure). Null = leave the current one playing.</summary>
public static class BodyAnimRules
{
    public const string Idle = "idle", Fly = "fly", Shoot = "shoot", FlyShoot = "fly_shoot", Revive = "revive", Charge = "charge";

    /// <summary>Played on every RedHawk card play.</summary>
    public static string ShootFor(bool flying) => flying ? FlyShoot : Shoot;

    public static string? Choose(string current, bool flying, bool alive)
    {
        if (!alive || current == Revive || current == Charge) return null;   // charge: ChargeDash hands it back (AfterCharge)
        if (current == Shoot) return flying ? FlyShoot : null;
        if (current == FlyShoot) return null;                      // one-shot; hands back to "fly" by itself
        if (HurtRules.IsGroundHurt(current)) return null;          // one-shot; hands back to "idle" by itself
        if (HurtRules.IsFlyHurt(current)) return flying ? null : Idle;
        string want = flying ? Fly : Idle;
        return current == want ? null : want;
    }

    /// <summary>What ChargeDash plays when the charge is over (one rig for ground and air, so it picks the idle itself).</summary>
    public static string? AfterCharge(bool flying, bool alive) => !alive ? null : flying ? Fly : Idle;

    /// <summary>Last switch when FlightHover lets go of the body: anything airborne goes back to idle.</summary>
    public static string? OnLanding(string current, bool alive) =>
        alive && (current == Fly || current == FlyShoot || HurtRules.IsFlyHurt(current)) ? Idle : null;
}

/// <summary>Which hurt animation a landed hit plays (pure). Null = none.</summary>
public static class HurtRules
{
    public const string Light = "hurt_light", Heavy = "hurt_heavy", FlyPrefix = "fly_hurt_";
    public const int HeavyPercent = 15;                 // ground: one hit of 15%+ max HP is heavy
    public static readonly int[] FlySteps = { 5, 10, 20 };   // % of max HP where the fly recoil steps up (4 strengths)
    public const float LightTime = 0.6f, HeavyTime = 0.8f, FlyTime = 0.6f;   // = tools/redhawk_anims.py

    /// <param name="flightBefore">Flight stacks when the hit landed (before it spent one).</param>
    /// <param name="spendsFlight">This hit spends a Flight stack (an enemy attack Flight halved).</param>
    /// <param name="unblocked">HP damage actually taken.</param>
    public static string? Choose(int flightBefore, bool spendsFlight, int unblocked, int maxHp, bool alive)
    {
        if (!alive) return null;
        if (flightBefore > 0 && spendsFlight && flightBefore <= 1) return Heavy;   // knocked out of the air
        if (unblocked <= 0) return null;
        long pct100 = (long)unblocked * 100;
        if (flightBefore > 0)
        {
            int step = 1;
            foreach (var s in FlySteps) if (pct100 >= (long)s * maxHp) step++;
            return FlyPrefix + step;
        }
        return pct100 >= (long)HeavyPercent * maxHp ? Heavy : Light;
    }

    public static bool IsGroundHurt(string anim) => anim == Light || anim == Heavy;
    public static bool IsFlyHurt(string anim) => anim.StartsWith(FlyPrefix, StringComparison.Ordinal);
}

/// <summary>Timing of the "shoot" body animation played on every card (pure). Seconds from its start.</summary>
public static class ShotRules
{
    public const float Release = 0.25f;     // palm pushes out (matches tools/redhawk_anims.py RELEASE)
    public const float GameDefaultDelay = 0.15f, MinDelay = 0.02f;

    /// <summary>AttackAnimDelay so card damage lands on the palm push. sinceShot &lt; 0 = no shot running.</summary>
    public static float AttackDelay(float sinceShot) =>
        sinceShot < 0 ? GameDefaultDelay : Math.Max(MinDelay, Release - sinceShot);

    /// <summary>Playback rate for a VFX whose charge lasts chargeFrames, so it is thrown together with the palm push.</summary>
    public static float FpsForRelease(int chargeFrames) => chargeFrames / Release;
}

public enum ChargeKind { None, Melee, Dive }

/// <summary>
/// The "charge" body animation on melee and dive cards (pure): which cards, and the dash path Vfx/ChargeDash moves his
/// visuals along. Seconds from the card play; offsets in game pixels, y &lt; 0 is up. Times = tools/redhawk_anims.py.
/// </summary>
public static class ChargeRules
{
    public const float Length = 0.8f;        // rig animation (= CHARGE)
    public const float Contact = 0.3f;       // fist lands on the target (= CONTACT)
    public const float DashStart = 0.1f;     // leaves home after the coil
    public const float Hold = 0.2f;          // stays at the target through the hit
    public const float BackTime = 0.45f;     // trip home
    public const float End = Contact + Hold + BackTime;
    public const float Gap = 170f;           // stop this short of the target's centre: the fist reaches the front
    public const float Hop = 50f, DiveRise = 40f, DiveLeap = 110f;

    public static readonly IReadOnlyDictionary<string, ChargeKind> Cards = new Dictionary<string, ChargeKind>
    {
        ["TalonDash"] = ChargeKind.Melee, ["Swoop"] = ChargeKind.Melee, ["TalonFlurry"] = ChargeKind.Melee,
        ["ScanStrike"] = ChargeKind.Melee, ["PickYourMoment"] = ChargeKind.Melee, ["GemSmash"] = ChargeKind.Melee,
        ["CrackTheGem"] = ChargeKind.Melee, ["FinalGem"] = ChargeKind.Melee,
        ["Dive"] = ChargeKind.Dive, ["Skyfall"] = ChargeKind.Dive,
    };

    /// <summary>By card class name (card.GetType().Name).</summary>
    public static ChargeKind KindOf(string cardClass) => Cards.TryGetValue(cardClass, out var k) ? k : ChargeKind.None;

    /// <summary>KindOf, except Dive with no Flight (it does nothing, so he shoots instead of dashing into a whiff).</summary>
    public static ChargeKind KindFor(string cardClass, int flight) =>
        cardClass == "Dive" && flight <= 0 ? ChargeKind.None : KindOf(cardClass);

    /// <summary>How far to dash: up to the target, never backwards.</summary>
    public static float Distance(float heroX, float targetX) => Math.Max(0f, targetX - heroX - Gap);

    /// <param name="lift">FlightHover's lift right now (it falls to 0 when a dive spends his Flight).</param>
    public static (float X, float Y) Offset(float t, float distance, ChargeKind kind, bool flying, float lift)
    {
        if (t <= DashStart || t >= End || kind == ChargeKind.None) return (0f, 0f);
        bool dive = kind == ChargeKind.Dive;
        if (t < Contact)
        {
            float u = (t - DashStart) / (Contact - DashStart), arc = MathF.Sin(MathF.PI * u);
            float x = distance * (1 - (1 - u) * (1 - u) * (1 - u));
            float y = dive ? -(flying ? DiveRise : DiveLeap) * arc + lift * u * u   // up, then down onto the target
                    : flying ? 0f : -Hop * arc;                                    // leap on the ground, straight in the air
            return (x, y);
        }
        if (t < Contact + Hold) return (distance, dive ? lift : 0f);
        float v = (t - Contact - Hold) / BackTime, s = v * v * (3 - 2 * v);
        float back = distance * (1 - s);
        if (dive) return (back, lift * (1 - s));
        return (back, flying ? 0f : -Hop * 0.6f * MathF.Sin(MathF.PI * v));
    }

    /// <summary>Wait before spawning a card VFX so its hit frame lands on contact. sinceCharge &lt; 0 = no charge.</summary>
    public static float SpawnDelay(float sinceCharge, float hitSeconds) =>
        sinceCharge < 0 ? 0f : Math.Max(0f, Contact - sinceCharge - hitSeconds);

    /// <summary>AttackAnimDelay while charging: the damage lands when the fist does.</summary>
    public static float AttackDelay(float sinceCharge) => Math.Max(ShotRules.MinDelay, Contact - sinceCharge);
}
