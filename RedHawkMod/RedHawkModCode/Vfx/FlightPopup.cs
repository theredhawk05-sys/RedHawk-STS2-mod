using Godot;
using MegaCrit.Sts2.Core.Entities.Creatures;
using MegaCrit.Sts2.Core.Helpers;
using MegaCrit.Sts2.Core.Nodes.Rooms;
using MegaCrit.Sts2.Core.Nodes.Vfx;
using MegaCrit.Sts2.addons.mega_text;

namespace RedHawkMod.RedHawkModCode.Vfx;

/// <summary>Reuses the base game's floating "BLOCKED" text, retitled "FLIGHT -N" in orange, when Flight halves a hit.</summary>
public static class FlightPopup
{
    private static readonly Color Orange = new("FF9A2E");

    public static void Show(Creature target, int saved)
    {
        if (saved <= 0) return;
        var room = NCombatRoom.Instance;
        if (room == null) return;
        var vfx = NDamageBlockedVfx.Create(target);
        if (vfx == null) return;
        vfx.Ready += () =>
        {
            var label = vfx.GetNodeOrNull<MegaLabel>("Label");
            if (label == null) return;
            label.SetTextAutoSize($"FLIGHT -{saved}");
            label.SelfModulate = Orange;
        };
        room.CombatVfxContainer.AddChildSafely(vfx);
    }
}
