using Godot;
using HarmonyLib;
using MegaCrit.Sts2.Core.Entities.Cards;
using MegaCrit.Sts2.Core.Entities.Creatures;
using MegaCrit.Sts2.Core.Hooks;
using MegaCrit.Sts2.Core.Nodes.Rooms;
using RedHawkMod.RedHawkModCode.Character;
using RedHawkMod.RedHawkModCode.Logic;
using RedHawkMod.RedHawkModCode.Powers;

namespace RedHawkMod.RedHawkModCode.Vfx;

/// <summary>
/// Every RedHawk card play starts the "shoot" (melee and dive cards: the "charge", Vfx/ChargeDash) / "fly_shoot" body animation (no effect of its own: the cards' VFX are the fire).
/// HandPosition gives the palm (rig "Hand" marker from tools/make_idle.py) so projectile VFX can be thrown from it.
/// </summary>
public static class HandShot
{
    private static double _lastStart = -10;
    private static double Now => Time.GetTicksMsec() / 1000.0;

    /// <summary>Seconds since the latest RedHawk shot started, or -1 if none is running (for AttackAnimDelay).</summary>
    public static float SinceLastShot()
    {
        var s = (float)(Now - _lastStart);
        return s > 1.5f ? -1f : s;
    }

    public static void Start(CardPlay play)
    {
        var owner = play.Player?.Creature;
        if (owner == null || !owner.IsAlive || play.Player!.Character is not RedHawk) return;
        if (ChargeDash.Start(play)) return;   // melee / dive cards dash in with the charge instead of shooting
        var node = NCombatRoom.Instance?.GetCreatureNode(owner);
        if (node?.Visuals?.FindChild("AnimationPlayer", true, false) is not AnimationPlayer anim) return;
        var name = BodyAnimRules.ShootFor(owner.HasPower<FlightPower>());
        if (!anim.HasAnimation(name)) return;
        anim.Stop();
        anim.Play(name);
        _lastStart = Now;
    }

    /// <summary>Global position of the palm on whichever shoot rig is showing; null when no shot pose is visible.</summary>
    public static Vector2? HandPosition(Creature? owner)
    {
        var visuals = owner == null ? null : NCombatRoom.Instance?.GetCreatureNode(owner)?.Visuals;
        if (visuals == null) return null;
        foreach (var n in visuals.FindChildren("Hand", "Marker2D", true, false))
            if (n is Marker2D m && m.IsVisibleInTree()) return m.GlobalPosition;
        return null;
    }
}

/// <summary>Start the shoot animation right before every card's OnPlay (Hook.BeforeCardPlayed runs just before it).</summary>
[HarmonyPatch(typeof(Hook), nameof(Hook.BeforeCardPlayed))]
internal static class HandShotOnCardPlayPatch
{
    private static void Prefix(CardPlay cardPlay)
    {
        try { HandShot.Start(cardPlay); }
        catch (Exception e) { GD.PrintErr($"[RedHawk] shoot animation failed: {e}"); }
    }
}
