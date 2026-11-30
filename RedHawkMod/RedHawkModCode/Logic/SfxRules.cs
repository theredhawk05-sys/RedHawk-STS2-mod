namespace RedHawkMod.RedHawkModCode.Logic;

/// <summary>RedHawk's own sound clips (SOUNDS.md lists the sources).</summary>
public enum RedSfx { Attack, Hurt, Death, Select, TakeOff, Burn }

/// <summary>Which clip a sound name means, and when it may play (pure).</summary>
public static class SfxRules
{
    /// <summary>The game plays FMOD "event:/..." names; names with this prefix are the mod's files instead (Audio/RedHawkSfx).</summary>
    public const string Prefix = "redhawk:";

    private static string Name(RedSfx s) => s.ToString().ToLowerInvariant();

    public static string Event(RedSfx s) => Prefix + Name(s);

    public static bool TryParse(string? path, out RedSfx sfx)
    {
        foreach (var s in Enum.GetValues<RedSfx>())
            if (path == Event(s)) { sfx = s; return true; }
        sfx = default;
        return false;
    }

    /// <summary>Path inside the mod's resource folder.</summary>
    public static string File(RedSfx s) => $"sfx/{Name(s)}.wav";

    /// <summary>Seconds to wait before playing; sinceShot &lt; 0 = no shot animation running.</summary>
    public static float Delay(RedSfx s, float sinceShot) =>
        s == RedSfx.Attack && sinceShot >= 0 ? Math.Max(0f, ShotRules.Release - sinceShot) : 0f;

    /// <summary>The creature's "Hit" animation is the hurt moment; a killing hit only gets the death sound.</summary>
    public static bool IsHurt(string trigger, bool dead) => trigger == "Hit" && !dead;

    /// <summary>False while the same sound started too recently to play again.</summary>
    public static bool CanPlay(RedSfx s, double sinceLast) => sinceLast >= s switch
    {
        RedSfx.Burn => 0.5,
        RedSfx.Death => 5.0,
        RedSfx.Hurt => 0.1,
        _ => 0.0,
    };
}
