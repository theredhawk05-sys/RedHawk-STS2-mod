using BaseLib.Audio;
using Godot;
using HarmonyLib;
using MegaCrit.Sts2.Core.Commands;
using MegaCrit.Sts2.Core.Entities.Creatures;
using MegaCrit.Sts2.Core.Nodes.Audio;
using MegaCrit.Sts2.Core.Nodes.Combat;
using RedHawkMod.RedHawkModCode.Character;
using RedHawkMod.RedHawkModCode.Logic;
using RedHawkMod.RedHawkModCode.Vfx;

namespace RedHawkMod.RedHawkModCode.Audio;

/// <summary>
/// Plays the mod's clips through BaseLib on Godot's "SFX" bus, so the game's volume sliders apply.
/// </summary>
public static class RedHawkSfx
{
    private static readonly Dictionary<RedSfx, double> LastStart = new();

    public static void Play(RedSfx sfx, float volume = 1f)
    {
        try
        {
            double now = Time.GetTicksMsec() / 1000.0;
            if (LastStart.TryGetValue(sfx, out var last) && !SfxRules.CanPlay(sfx, now - last)) return;
            LastStart[sfx] = now;

            float delay = SfxRules.Delay(sfx, HandShot.SinceLastShot());
            if (delay > 0f && Engine.GetMainLoop() is SceneTree tree)
                tree.CreateTimer(delay).Timeout += () => Start(sfx, volume);
            else
                Start(sfx, volume);
        }
        catch (Exception e) { MainFile.Logger.Error($"[RedHawk] sound {sfx} failed: {e}"); }
    }

    private static void Start(RedSfx sfx, float volume)
    {
        var path = $"{MainFile.ResPath}/{SfxRules.File(sfx)}";
        var player = ModAudio.PlaySoundGlobal(new ModSound(path), volumeMult: volume);
        MainFile.Logger.Info($"[RedHawk] sound {sfx}: {(player == null ? "NOT played" : "played")} ({path})");
    }
}

/// <summary>"redhawk:..." names handed to the game's SfxCmd are ours, not FMOD events.</summary>
[HarmonyPatch(typeof(NAudioManager), nameof(NAudioManager.PlayOneShot), typeof(string), typeof(Dictionary<string, float>), typeof(float))]
internal static class RedHawkSfxRoutePatch
{
    private static bool Prefix(string path, float volume)
    {
        if (!SfxRules.TryParse(path, out var sfx)) return true;
        RedHawkSfx.Play(sfx, volume);
        return false;
    }
}

/// <summary>The game only plays a death sound for Spine characters; RedHawk is not one.</summary>
[HarmonyPatch(typeof(NCreature), nameof(NCreature.StartDeathAnim))]
internal static class RedHawkDeathSfxPatch
{
    private static void Postfix(NCreature __instance)
    {
        var player = __instance.Entity?.Player;
        if (player?.Character is RedHawk && !__instance.HasSpineAnimation) SfxCmd.PlayDeath(player);
    }
}

/// <summary>The game has no hurt sound for players: play one with the "Hit" animation (unblocked damage).</summary>
[HarmonyPatch(typeof(CreatureCmd), nameof(CreatureCmd.TriggerAnim))]
internal static class RedHawkHurtSfxPatch
{
    private static void Prefix(Creature creature, string triggerName)
    {
        if (creature.Player?.Character is RedHawk && SfxRules.IsHurt(triggerName, creature.IsDead))
            RedHawkSfx.Play(RedSfx.Hurt);
    }
}
