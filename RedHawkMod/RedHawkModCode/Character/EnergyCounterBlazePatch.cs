using Godot;
using HarmonyLib;
using MegaCrit.Sts2.Core.Entities.Players;
using MegaCrit.Sts2.Core.Nodes.Combat;
using RedHawkMod.RedHawkModCode.Logic;

namespace RedHawkMod.RedHawkModCode.Character;

/// <summary>
/// RedHawk's energy counter burns brighter with more energy: drives the "Blaze" node (flames and wings) of
/// scenes/combat/redhawk_energy_counter.tscn. Other characters' counters have no such node.
/// </summary>
[HarmonyPatch(typeof(NEnergyCounter), nameof(NEnergyCounter._Process))]
internal static class EnergyCounterBlazePatch
{
    private static readonly StringName HeatMeta = "redhawk_heat";

    private static void Postfix(NEnergyCounter __instance, Player ____player, double delta)
    {
        var blaze = __instance.GetNodeOrNull<Control>("Blaze");
        var state = ____player?.PlayerCombatState;
        if (blaze == null || state == null) return;

        var target = EnergyGlow.Heat(state.Energy, state.MaxEnergy);
        var heat = blaze.HasMeta(HeatMeta) ? blaze.GetMeta(HeatMeta).AsSingle() : 0f;
        heat = Mathf.Lerp(heat, target, Mathf.Min(1f, (float)delta * 8f));
        blaze.SetMeta(HeatMeta, heat);

        var t = Time.GetTicksMsec() / 1000f;
        var flicker = 0.03f * Mathf.Sin(t * 9f) + 0.018f * Mathf.Sin(t * 23f);
        var lit = Mathf.Min(1f, heat);

        var flames = blaze.GetNode<Control>("Flames");
        var size = 0.62f + 0.38f * heat;
        flames.Scale = new Vector2(size - flicker * 0.5f * lit, size + flicker * lit);
        flames.Modulate = new Color(1f, 1f, 1f, lit);

        var wings = blaze.GetNode<Control>("Wings");
        var bright = 0.4f + 0.6f * lit + 0.6f * Mathf.Max(0f, heat - 1f);
        wings.Modulate = new Color(bright, bright, bright);
        wings.Scale = Vector2.One * (0.9f + 0.1f * heat + flicker * 0.3f * lit);
    }
}
