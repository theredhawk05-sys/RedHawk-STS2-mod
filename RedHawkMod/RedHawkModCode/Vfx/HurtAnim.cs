using Godot;
using HarmonyLib;
using MegaCrit.Sts2.Core.Entities.Creatures;
using MegaCrit.Sts2.Core.Hooks;
using MegaCrit.Sts2.Core.Nodes.Rooms;
using MegaCrit.Sts2.Core.ValueProps;
using RedHawkMod.RedHawkModCode.Character;
using RedHawkMod.RedHawkModCode.Logic;
using RedHawkMod.RedHawkModCode.Powers;

namespace RedHawkMod.RedHawkModCode.Vfx;

/// <summary>
/// Plays RedHawk's hurt one-shots when a hit lands (rig from tools/make_idle.py, choice from Logic/HurtRules):
/// hurt_light / hurt_heavy on the ground, fly_hurt_1..4 in the air (recoil by damage), and always hurt_heavy when a hit
/// spends his last Flight (knocked out of the air; FlightHover then lowers the body).
/// The game's own "Hit" trigger finds no animation of that name on this rig, so nothing else plays.
/// </summary>
public static class HurtAnim
{
    public static void OnDamage(Creature target, DamageResult result, ValueProp props, Creature? dealer)
    {
        if (target.Player?.Character is not RedHawk) return;
        var flight = target.GetPower<FlightPower>();
        int flightBefore = flight?.Amount ?? 0;
        bool spends = flight?.SpendsOnThisHit ?? false;   // read before FlightPower's own AfterDamageReceived spends it
        bool knockedDown = flightBefore > 0 && spends && flightBefore <= 1;
        if (!knockedDown && (dealer == target || props.HasFlag(ValueProp.SkipHurtAnim))) return;   // same as the game's Hit rule

        var name = HurtRules.Choose(flightBefore, spends, result.UnblockedDamage, target.MaxHp, target.IsAlive);
        if (name == null) return;
        var node = NCombatRoom.Instance?.GetCreatureNode(target);
        if (node?.Visuals?.FindChild("AnimationPlayer", true, false) is not AnimationPlayer anim || !anim.HasAnimation(name)) return;
        anim.Stop();
        anim.Play(name);
    }
}

/// <summary>Runs at the start of Hook.AfterDamageReceived, before any model (FlightPower) reacts to the hit.</summary>
[HarmonyPatch(typeof(Hook), nameof(Hook.AfterDamageReceived))]
internal static class HurtAnimOnDamagePatch
{
    private static void Prefix(Creature target, DamageResult result, ValueProp props, Creature? dealer)
    {
        try { HurtAnim.OnDamage(target, result, props, dealer); }
        catch (Exception e) { GD.PrintErr($"[RedHawk] hurt animation failed: {e}"); }
    }
}
