using Godot;
using HarmonyLib;
using MegaCrit.Sts2.Core.Helpers;
using MegaCrit.Sts2.Core.Models;
using MegaCrit.Sts2.Core.Nodes.CommonUi;
using MegaCrit.Sts2.Core.Nodes.GodotExtensions;
using MegaCrit.Sts2.Core.Nodes.Screens.MainMenu;

namespace EpochLib;

/// <summary>Adds a "Mod Unlocks" button to the main menu (a copy of the Compendium button).</summary>
[HarmonyPatch(typeof(NMainMenu), nameof(NMainMenu._Ready))]
internal static class MenuButtonPatch
{
    private const string ButtonName = "EpochLibButton";

    private static void Postfix(NMainMenu __instance)
    {
        try
        {
            if (Epochs.Catalog.Tracks.Count == 0) return;
            var box = __instance.GetNode<Control>("%MainMenuTextButtons");
            if (box.GetNodeOrNull(ButtonName) != null) return;
            var source = box.GetNode<NMainMenuTextButton>("CompendiumButton");
            var flags = (int)(Node.DuplicateFlags.Groups | Node.DuplicateFlags.Scripts | Node.DuplicateFlags.UseInstantiation); // no signals: do not inherit Compendium's click
            var button = (NMainMenuTextButton)source.Duplicate(flags);
            button.Name = ButtonName;
            box.AddChild(button);
            box.MoveChild(button, source.GetIndex() + 1);
            if (button.label != null) button.label.Text = "Mod Unlocks";
            button.Connect(NClickableControl.SignalName.Released, Callable.From<NButton>(_ => UnlockScreen.Open(__instance, 0)));
        }
        catch (Exception e) { MainFile.Logger.Info("Menu button failed: " + e.Message); }
    }
}

/// <summary>One tab per track; a row of epoch slots joined by a line, gold when unlocked.</summary>
internal static class UnlockScreen
{
    private const string PanelName = "EpochLibScreen";
    private static readonly Color Dark = new(0.07f, 0.06f, 0.09f);
    private static readonly Color LockedLine = new(0.35f, 0.33f, 0.38f);

    public static void Announce(EpochTrack track, IReadOnlyList<ModEpoch> fresh)
    {
        var dialog = new AcceptDialog
        {
            Title = "Epoch Unlocked",
            DialogText = track.Title + "\n" + string.Join("\n", fresh.Select(e => $"{e.Title}: {e.Description}")),
        };
        dialog.Confirmed += dialog.QueueFree;
        dialog.Canceled += dialog.QueueFree;
        ((SceneTree)Engine.GetMainLoop()).Root.AddChild(dialog);
        dialog.PopupCentered();
    }

    /// <summary>Display name and picture of a card, relic or potion class.</summary>
    private static (string name, Texture2D? art, bool wide) Describe(Type type)
    {
        try
        {
            switch (ModelDb.GetById<AbstractModel>(ModelDb.GetId(type)))
            {
                case CardModel card: return (card.Title, card.Portrait, true);
                case RelicModel relic: return (relic.Title.GetFormattedText(), relic.BigIcon, false);
                case PotionModel potion: return (potion.Title.GetFormattedText(), potion.Image, false);
            }
        }
        catch (Exception e) { MainFile.Logger.Info($"No art for {type.Name}: {e.Message}"); }
        return (Rules.Humanize(type.Name), null, false);
    }

    private static StyleBoxFlat Box(Color bg, Color border, int width) => new()
    {
        BgColor = bg, BorderColor = border,
        BorderWidthLeft = width, BorderWidthRight = width, BorderWidthTop = width, BorderWidthBottom = width,
        CornerRadiusTopLeft = 14, CornerRadiusTopRight = 14, CornerRadiusBottomLeft = 14, CornerRadiusBottomRight = 14,
        ContentMarginLeft = 14, ContentMarginRight = 14, ContentMarginTop = 12, ContentMarginBottom = 12,
    };

    private static Label Text(string text, int size, Color color, bool center = true, bool wrap = false)
    {
        var l = new Label { Text = text, HorizontalAlignment = center ? HorizontalAlignment.Center : HorizontalAlignment.Left };
        l.AddThemeFontSizeOverride("font_size", size);
        l.AddThemeColorOverride("font_color", color);
        l.AddThemeColorOverride("font_outline_color", new Color(0, 0, 0, 0.9f));
        l.AddThemeConstantOverride("outline_size", 6);
        if (wrap) { l.AutowrapMode = TextServer.AutowrapMode.WordSmart; l.CustomMinimumSize = new Vector2(250, 0); }
        return l;
    }

    private static Button PlainButton(string text, Vector2 size, Action pressed)
    {
        var b = new Button { Text = text, CustomMinimumSize = size };
        b.AddThemeFontSizeOverride("font_size", 26);
        b.Pressed += pressed;
        return b;
    }

    public static void Open(Node parent, int tab)
    {
        if (parent.GetNodeOrNull(PanelName) is { } old)
        {
            parent.RemoveChild(old); // free the name now, so the replacement keeps it
            old.QueueFree();
        }
        var tracks = Epochs.Catalog.Tracks;
        var track = tracks[Math.Clamp(tab, 0, tracks.Count - 1)];
        var progress = Store.Get(track.Id);

        var root = new Control { Name = PanelName, MouseFilter = Control.MouseFilterEnum.Stop, ZIndex = 100 };
        root.SetAnchorsPreset(Control.LayoutPreset.FullRect);
        var dim = new ColorRect { Color = new Color(0.02f, 0.015f, 0.03f, 0.96f), MouseFilter = Control.MouseFilterEnum.Ignore };
        dim.SetAnchorsPreset(Control.LayoutPreset.FullRect);
        root.AddChild(dim);

        var col = new VBoxContainer();
        col.SetAnchorsPreset(Control.LayoutPreset.FullRect);
        col.OffsetLeft = 60; col.OffsetRight = -60; col.OffsetTop = 40; col.OffsetBottom = -40;
        col.AddThemeConstantOverride("separation", 16);
        root.AddChild(col);

        col.AddChild(Text("Mod Unlocks", 56, StsColors.gold));
        Button? selected = null;
        if (tracks.Count > 1)
        {
            var tabs = new HFlowContainer { Alignment = FlowContainer.AlignmentMode.Center };
            for (int i = 0; i < tracks.Count; i++)
            {
                int index = i;
                var b = PlainButton(tracks[i].Title, new Vector2(200, 48), () => Open(parent, index));
                if (tracks[i] == track) { b.AddThemeColorOverride("font_color", StsColors.gold); selected = b; }
                tabs.AddChild(b);
            }
            col.AddChild(tabs);
        }
        string best = progress.BestAscension < 0 ? "none" : progress.BestAscension.ToString();
        col.AddChild(Text($"{track.Title}   -   Runs: {progress.Runs}   Wins: {progress.Wins}   Elites: {progress.EliteKills}   Bosses: {progress.BossKills}   Best ascension won: {best}", 24, StsColors.cream));

        var scroll = new ScrollContainer { SizeFlagsVertical = Control.SizeFlags.ExpandFill, VerticalScrollMode = ScrollContainer.ScrollMode.Disabled };
        col.AddChild(scroll);
        var row = new HBoxContainer { SizeFlagsVertical = Control.SizeFlags.ShrinkCenter };
        row.AddThemeConstantOverride("separation", 0);
        scroll.AddChild(row);

        for (int n = 0; n < track.Epochs.Length; n++)
        {
            var e = track.Epochs[n];
            bool open = Rules.IsUnlocked(e, progress);
            if (n > 0)
            {
                var link = new Control { CustomMinimumSize = new Vector2(46, 0), SizeFlagsVertical = Control.SizeFlags.ExpandFill };
                var line = new ColorRect { Color = open ? StsColors.gold : LockedLine, CustomMinimumSize = new Vector2(46, 5) };
                line.SetAnchorsPreset(Control.LayoutPreset.CenterLeft);
                line.OffsetTop = -2; line.OffsetBottom = 3;
                link.AddChild(line);
                row.AddChild(link);
            }
            row.AddChild(Slot(n, e, progress, open));
        }

        var close = PlainButton("Close", new Vector2(240, 56), root.QueueFree);
        close.SizeFlagsHorizontal = Control.SizeFlags.ShrinkCenter;
        col.AddChild(close);

        parent.AddChild(root);
        (selected ?? close).GrabFocus();
    }

    private static Control Slot(int index, ModEpoch e, Progress progress, bool open)
    {
        var slot = new PanelContainer { CustomMinimumSize = new Vector2(300, 0) };
        slot.AddThemeStyleboxOverride("panel", Box(open ? new Color(0.16f, 0.12f, 0.08f) : Dark, open ? StsColors.gold : new Color(0.32f, 0.30f, 0.35f), open ? 4 : 2));
        var v = new VBoxContainer();
        v.AddThemeConstantOverride("separation", 8);
        slot.AddChild(v);

        v.AddChild(Text($"Epoch {index + 1}", 20, open ? StsColors.cream : StsColors.gray));
        v.AddChild(Text(e.Title, 30, open ? StsColors.gold : new Color(0.75f, 0.73f, 0.78f), wrap: true));

        foreach (var item in e.Items)
        {
            var (name, art, wide) = Describe(item);
            var itemRow = new HBoxContainer();
            itemRow.AddThemeConstantOverride("separation", 10);
            var pic = new TextureRect { Texture = art, ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize, StretchMode = TextureRect.StretchModeEnum.KeepAspectCentered, CustomMinimumSize = new Vector2(wide ? 96 : 64, 64) };
            pic.Modulate = open ? Colors.White : new Color(0.12f, 0.12f, 0.16f, 0.95f);
            itemRow.AddChild(pic);
            var label = Text(name, 22, open ? StsColors.cream : StsColors.gray, center: false);
            label.SizeFlagsVertical = Control.SizeFlags.ShrinkCenter;
            itemRow.AddChild(label);
            v.AddChild(itemRow);
        }

        v.AddChild(new Control { SizeFlagsVertical = Control.SizeFlags.ExpandFill });
        v.AddChild(Text(open ? "Unlocked" : "Locked", 24, open ? StsColors.gold : StsColors.red));
        foreach (var r in e.Requirements)
            v.AddChild(Text(Rules.Text(r, progress), 20, open || Rules.IsMet(r, progress) ? StsColors.gold : StsColors.cream, wrap: true));
        var bar = new ProgressBar { MinValue = 0, MaxValue = 1, Value = Rules.Fraction(e, progress), ShowPercentage = false, CustomMinimumSize = new Vector2(0, 16) };
        bar.AddThemeStyleboxOverride("background", Box(new Color(0.04f, 0.04f, 0.06f), new Color(0.3f, 0.28f, 0.33f), 1));
        bar.AddThemeStyleboxOverride("fill", Box(open ? StsColors.gold : new Color(0.75f, 0.35f, 0.15f), Colors.Transparent, 0));
        v.AddChild(bar);
        return slot;
    }
}
