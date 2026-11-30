using RedHawkMod.RedHawkModCode.Logic;

namespace RedHawkMod.RedHawkModCode.Vfx;

/// <summary>Every code-drawn effect. The first 8 are the original shared kinds; the rest are one per card (tools/vfx_cards.py).</summary>
public enum VfxKind
{
    Fireball, FlameShield, BurnTick, FlightGain, FlightAbsorb, TalonDash, Detonate, Dive,
    // shots from the palm
    SlowFireball, WrathOfTheFireball, GatheringBlast, CinderToss, AnkokusShadow,
    SparkVolley, FlameOrbs, Wildfire, ScorchingRay, BulletBurn, Shockwave, ShockwaveRising, PressureWave,
    Retaliate, SearingCounter, ReturnedToSender, BankedStrike, FeatherDart, PinionBarrage,
    // melee / impact
    Swoop, TalonFlurry, ScanStrike, PickYourMoment, GemSmash, CrackTheGem, FinalGem, SunpoGem, Conflagration, Meltdown, Skyfall,
    // body
    WingGuard, SteadyBreath, SitStill, PyreGuard, Updraft, Scald,
    FlameScreen, WallOfFlame, CinderWall, BlazeNet, SearTheAir, MirrorFlame, FiveHours, CoverFire,
    RingOfFire, CinderAura, HeatHaze,
    Meditation, DeepFocus, HoldTheFlame, PatientFlame, PilotLight, KoujisLesson, KoujisTip, OrderOfTheAviators,
    WhiteHeat, Everburn, LingeringFlame, SlowRoast, Flashpoint, MastersFlame, ApexPredator,
    WingsForm, LiftOff, Slipstream, Tailwind, Thermal, Stormfront, Wingspan, HawksEye, Ascendant,
    ThreatCheck, ThreatAssessment, ThreatScanner, MarkTheWeakSpot, StareDown, FullScan, MastersEye,
    // on the target
    Ignite, Kindle, Smolder, FanTheFlames, Backdraft, Flashover, EmberStorm,
    // team
    SharedSkies, RallyingFlame, PhoenixEmbers, PhoenixRebirth
}

public enum VfxFamily { Original, Fireball, Volley, Beam, Wave, Counter, Feathers, Talon, Gem, Burst, Shield, Wall, Ring, Focus, Power, Wings, Scan, Target, Team }

/// <summary>Frames, hit frame and playback rate of an effect. Shots leave the palm at ReleaseFrame.</summary>
public readonly record struct VfxTime(VfxFamily Family, string Variant, int Total, int Hit, float Fps, bool Shot, int ReleaseFrame);

public static class VfxTiming
{
    /// <summary>Frame where a card shot leaves the palm (preview frame 5 at 20 fps = ShotRules.Release).</summary>
    public const int CardRelease = 5;
    public const int FireballCharge = 16;
    private static readonly float ShotFps = ShotRules.FpsForRelease(CardRelease);
    private const float BodyFps = 24f;

    private static VfxTime Shot(VfxFamily f, string v, int total, int hit) => new(f, v, total, hit, ShotFps, true, CardRelease);
    private static VfxTime Body(VfxFamily f, string v, int total, int hit) => new(f, v, total, hit, BodyFps, false, 0);
    private static VfxTime Orig(string v, int total, int hit, float fps) => new(VfxFamily.Original, v, total, hit, fps, false, 0);

    public static VfxTime Of(VfxKind k) => k switch
    {
        VfxKind.Fireball => new(VfxFamily.Original, "fireball", 24, 19, ShotRules.FpsForRelease(FireballCharge), true, FireballCharge),
        VfxKind.FlameShield => Orig("shield", 24, 12, 30f),
        VfxKind.BurnTick => Orig("burn", 20, 2, 30f),
        VfxKind.FlightGain => Orig("flight", 24, 10, 30f),
        VfxKind.FlightAbsorb => Orig("absorb", 16, 4, 30f),
        VfxKind.TalonDash => Orig("talon", 16, 7, 30f),
        VfxKind.Detonate => Orig("detonate", 26, 18, 24f),
        VfxKind.Dive => Orig("dive", 18, 9, 24f),

        VfxKind.SlowFireball => Shot(VfxFamily.Fireball, "slow", 34, 14),
        VfxKind.WrathOfTheFireball => Shot(VfxFamily.Fireball, "wrath", 33, 13),
        VfxKind.GatheringBlast => Shot(VfxFamily.Fireball, "gather", 31, 11),
        VfxKind.CinderToss => Shot(VfxFamily.Fireball, "toss", 32, 12),
        VfxKind.AnkokusShadow => Shot(VfxFamily.Fireball, "shadow", 31, 11),
        VfxKind.SparkVolley => Shot(VfxFamily.Volley, "spark", 34, 10),
        VfxKind.FlameOrbs => Shot(VfxFamily.Volley, "orbs", 34, 10),
        VfxKind.Wildfire => Shot(VfxFamily.Volley, "wild", 28, 10),
        VfxKind.ScorchingRay => Shot(VfxFamily.Beam, "ray", 29, 5),
        VfxKind.BulletBurn => Shot(VfxFamily.Beam, "tracer", 27, 7),
        VfxKind.Shockwave => Shot(VfxFamily.Wave, "wave", 29, 11),
        VfxKind.ShockwaveRising => Shot(VfxFamily.Wave, "rise", 30, 12),
        VfxKind.PressureWave => Shot(VfxFamily.Wave, "press", 29, 11),
        VfxKind.Retaliate => Shot(VfxFamily.Counter, "retaliate", 26, 10),
        VfxKind.SearingCounter => Shot(VfxFamily.Counter, "searing", 26, 10),
        VfxKind.ReturnedToSender => Shot(VfxFamily.Counter, "returned", 26, 10),
        VfxKind.BankedStrike => Shot(VfxFamily.Counter, "banked", 26, 10),
        VfxKind.FeatherDart => Shot(VfxFamily.Feathers, "one", 24, 10),
        VfxKind.PinionBarrage => Shot(VfxFamily.Feathers, "seven", 24, 10),

        VfxKind.Swoop => Body(VfxFamily.Talon, "swoop", 26, 8),
        VfxKind.TalonFlurry => Body(VfxFamily.Talon, "flurry", 24, 6),
        VfxKind.ScanStrike => Body(VfxFamily.Talon, "scan", 26, 8),
        VfxKind.PickYourMoment => Body(VfxFamily.Talon, "moment", 28, 10),
        VfxKind.GemSmash => Shot(VfxFamily.Gem, "smash", 28, 10),
        VfxKind.CrackTheGem => Body(VfxFamily.Gem, "crack", 30, 12),
        VfxKind.FinalGem => Body(VfxFamily.Gem, "final", 32, 10),
        VfxKind.SunpoGem => Body(VfxFamily.Gem, "sunpo", 26, 10),
        VfxKind.Conflagration => Body(VfxFamily.Burst, "conflag", 30, 8),
        VfxKind.Meltdown => Body(VfxFamily.Burst, "melt", 36, 14),
        VfxKind.Skyfall => Body(VfxFamily.Burst, "sky", 35, 11),

        VfxKind.WingGuard => Body(VfxFamily.Shield, "wing", 30, 6),
        VfxKind.SteadyBreath => Body(VfxFamily.Shield, "breath", 30, 6),
        VfxKind.SitStill => Body(VfxFamily.Shield, "still", 30, 6),
        VfxKind.PyreGuard => Body(VfxFamily.Shield, "pyre", 30, 6),
        VfxKind.Updraft => Body(VfxFamily.Shield, "updraft", 30, 6),
        VfxKind.Scald => Body(VfxFamily.Shield, "scald", 30, 6),

        VfxKind.FlameScreen => Body(VfxFamily.Wall, "screen", 28, 4),
        VfxKind.WallOfFlame => Body(VfxFamily.Wall, "wall", 28, 4),
        VfxKind.CinderWall => Body(VfxFamily.Wall, "cinder", 28, 4),
        VfxKind.BlazeNet => Body(VfxFamily.Wall, "net", 28, 4),
        VfxKind.SearTheAir => Body(VfxFamily.Wall, "sear", 28, 4),
        VfxKind.MirrorFlame => Body(VfxFamily.Wall, "mirror", 28, 4),
        VfxKind.FiveHours => Body(VfxFamily.Wall, "fivehours", 28, 4),
        VfxKind.CoverFire => Body(VfxFamily.Wall, "cover", 28, 4),

        VfxKind.RingOfFire => Body(VfxFamily.Ring, "ring", 30, 3),
        VfxKind.CinderAura => Body(VfxFamily.Ring, "aura", 30, 3),
        VfxKind.HeatHaze => Body(VfxFamily.Ring, "haze", 30, 3),

        VfxKind.Meditation => Body(VfxFamily.Focus, "meditate", 28, 2),
        VfxKind.DeepFocus => Body(VfxFamily.Focus, "deep", 28, 2),
        VfxKind.HoldTheFlame => Body(VfxFamily.Focus, "hold", 28, 2),
        VfxKind.PatientFlame => Body(VfxFamily.Focus, "patient", 28, 2),
        VfxKind.PilotLight => Body(VfxFamily.Focus, "pilot", 28, 2),
        VfxKind.KoujisLesson => Body(VfxFamily.Focus, "lesson", 28, 2),
        VfxKind.KoujisTip => Body(VfxFamily.Focus, "tip", 28, 2),
        VfxKind.OrderOfTheAviators => Body(VfxFamily.Focus, "aviators", 28, 2),

        VfxKind.WhiteHeat => Body(VfxFamily.Power, "white", 30, 4),
        VfxKind.Everburn => Body(VfxFamily.Power, "everburn", 30, 4),
        VfxKind.LingeringFlame => Body(VfxFamily.Power, "linger", 30, 4),
        VfxKind.SlowRoast => Body(VfxFamily.Power, "roast", 30, 4),
        VfxKind.Flashpoint => Body(VfxFamily.Power, "flashpoint", 30, 4),
        VfxKind.MastersFlame => Body(VfxFamily.Power, "masters", 30, 4),
        VfxKind.ApexPredator => Body(VfxFamily.Power, "apex", 30, 4),

        VfxKind.WingsForm => Body(VfxFamily.Wings, "form", 28, 4),
        VfxKind.LiftOff => Body(VfxFamily.Wings, "liftoff", 28, 4),
        VfxKind.Slipstream => Body(VfxFamily.Wings, "slip", 28, 4),
        VfxKind.Tailwind => Body(VfxFamily.Wings, "tail", 28, 4),
        VfxKind.Thermal => Body(VfxFamily.Wings, "thermal", 28, 4),
        VfxKind.Stormfront => Body(VfxFamily.Wings, "storm", 28, 4),
        VfxKind.Wingspan => Body(VfxFamily.Wings, "span", 28, 4),
        VfxKind.HawksEye => Body(VfxFamily.Wings, "eye", 28, 4),
        VfxKind.Ascendant => Body(VfxFamily.Wings, "ascend", 28, 4),

        VfxKind.ThreatCheck => Body(VfxFamily.Scan, "check", 30, 2),
        VfxKind.ThreatAssessment => Body(VfxFamily.Scan, "assess", 30, 2),
        VfxKind.ThreatScanner => Body(VfxFamily.Scan, "scanner", 30, 2),
        VfxKind.MarkTheWeakSpot => Body(VfxFamily.Scan, "mark", 30, 2),
        VfxKind.StareDown => Body(VfxFamily.Scan, "stare", 30, 2),
        VfxKind.FullScan => Body(VfxFamily.Scan, "full", 30, 2),
        VfxKind.MastersEye => Body(VfxFamily.Scan, "eye", 30, 2),

        VfxKind.Ignite => Shot(VfxFamily.Target, "ignite", 27, 10),
        VfxKind.Kindle => Shot(VfxFamily.Target, "kindle", 27, 10),
        VfxKind.Smolder => Body(VfxFamily.Target, "smolder", 30, 2),
        VfxKind.FanTheFlames => Shot(VfxFamily.Target, "fan", 30, 12),
        VfxKind.Backdraft => Body(VfxFamily.Target, "backdraft", 30, 9),
        VfxKind.Flashover => Body(VfxFamily.Target, "flashover", 30, 3),
        VfxKind.EmberStorm => Shot(VfxFamily.Target, "stormburn", 30, 13),

        VfxKind.SharedSkies => Body(VfxFamily.Team, "skies", 30, 3),
        VfxKind.RallyingFlame => Body(VfxFamily.Team, "rally", 30, 3),
        VfxKind.PhoenixEmbers => Body(VfxFamily.Team, "embers", 30, 3),
        VfxKind.PhoenixRebirth => Body(VfxFamily.Team, "rebirth", 30, 3),
        _ => throw new ArgumentOutOfRangeException(nameof(k), k, "no timing for this VFX kind")
    };

    public static float SecondsToImpact(VfxKind k) { var t = Of(k); return t.Hit / t.Fps; }
}
