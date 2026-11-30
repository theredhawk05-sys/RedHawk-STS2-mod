using Godot;
using MegaCrit.Sts2.Core.Entities.Creatures;
using MegaCrit.Sts2.Core.Helpers;
using MegaCrit.Sts2.Core.Logging;
using MegaCrit.Sts2.Core.Nodes.Rooms;
using MegaCrit.Sts2.Core.Nodes.Vfx;
using MegaCrit.Sts2.addons.mega_text;
using RedHawkMod.RedHawkModCode.Logic;

namespace RedHawkMod.RedHawkModCode.Vfx;

/// <summary>Floating "SIMMER +N" in gold (the game's "BLOCKED" text, like FlightPopup) when a Simmer card grows.</summary>
public static class SimmerPopup
{
    private static readonly Color Gold = new("FFC85A");
    private static readonly PopupStagger Stagger = new(0.25);

    /// <summary>Shows the growth from <paramref name="before"/> to <paramref name="after"/>; nothing if it did not grow.</summary>
    public static void Show(Creature? owner, int before, int after)
    {
        var text = KeywordVfxRules.SimmerLabel(before, after);
        var room = NCombatRoom.Instance;
        if (text == null || owner == null || room == null) return;
        double wait = Stagger.Take(Time.GetTicksMsec() / 1000.0);
        if (wait <= 0) Spawn(owner, text);
        else room.GetTree().CreateTimer(wait).Timeout += () => Spawn(owner, text);
    }

    private static void Spawn(Creature owner, string text)
    {
        var room = NCombatRoom.Instance;
        if (room?.GetCreatureNode(owner) == null) return;
        var vfx = NDamageBlockedVfx.Create(owner);
        if (vfx == null) return;
        vfx.Ready += () =>
        {
            var label = vfx.GetNodeOrNull<MegaLabel>("Label");
            if (label == null) return;
            label.SetTextAutoSize(text);
            label.SelfModulate = Gold;
            // the game tints this text blue at first, which turns gold muddy: a newer tween on the same property wins
            label.CreateTween().TweenProperty(label, "modulate", Colors.White, 2.0).From(Colors.White);
        };
        room.CombatVfxContainer.AddChildSafely(vfx);
        Log.Info($"[RedHawk] Popup: {text}");
    }
}
