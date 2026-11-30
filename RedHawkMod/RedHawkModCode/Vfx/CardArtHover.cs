using BaseLib.Extensions;
using Godot;
using HarmonyLib;
using MegaCrit.Sts2.Core.Nodes.Cards;
using MegaCrit.Sts2.Core.Nodes.Cards.Holders;
using RedHawkMod.RedHawkModCode.Cards;
using RedHawkMod.RedHawkModCode.Logic;

namespace RedHawkMod.RedHawkModCode.Vfx;

/// <summary>
/// Plays a RedHawk card's animated art while the card is hovered: steps the card's portrait TextureRect through the frames
/// of images/card_anim/&lt;card&gt;.png (a vertical strip, frame 0 = the static art) and puts the normal portrait back on unhover.
/// Child of the NCard, so it goes away with it.
/// </summary>
public partial class CardArtHover : Node
{
    private const string NodeName = "RedHawkArtHover";
    private const int FrameW = 250, FrameH = 190; // the strip's frame ratio (small portrait)

    private static readonly Dictionary<string, AtlasTexture[]?> Cache = new();

    private NCard _card = null!;
    private TextureRect _portrait = null!;
    private AtlasTexture[] _frames = [];
    private double _t;
    private int _shown = -1;

    public static void Start(NCard card)
    {
        if (card.GetNodeOrNull(NodeName) != null) return;
        var portrait = card.GetNodeOrNull<TextureRect>("%Portrait");
        var frames = FramesFor(card);
        if (portrait == null || frames == null) return;
        var p = new CardArtHover { Name = NodeName, _card = card, _portrait = portrait, _frames = frames };
        card.AddChild(p);
    }

    public static void Stop(NCard card)
    {
        if (card.GetNodeOrNull(NodeName) is not CardArtHover p) return;
        p.Restore();
        p.QueueFree();
        card.RemoveChild(p); // so a Start in the same frame is not blocked by the pending free
    }

    private static AtlasTexture[]? FramesFor(NCard card)
    {
        if (card.Model is not RedHawkModCard model) return null;
        var id = model.Id.Entry.RemovePrefix().ToLowerInvariant();
        if (Cache.TryGetValue(id, out var cached)) return cached;
        var path = $"{MainFile.ResPath}/images/card_anim/{id}.png";
        AtlasTexture[]? frames = null;
        if (ResourceLoader.Exists(path))
        {
            var sheet = ResourceLoader.Load<Texture2D>(path, null, ResourceLoader.CacheMode.Reuse);
            if (sheet != null)
            {
                int fh = sheet.GetWidth() * FrameH / FrameW;
                int n = CardAnimRules.FrameCount(sheet.GetHeight(), fh);
                if (n > 1)
                {
                    frames = new AtlasTexture[n];
                    for (int i = 0; i < n; i++)
                        frames[i] = new AtlasTexture { Atlas = sheet, Region = new Rect2(0, CardAnimRules.FrameTop(i, fh), sheet.GetWidth(), fh) };
                }
            }
        }
        Cache[id] = frames;
        return frames;
    }

    public override void _Process(double delta)
    {
        if (!GodotObject.IsInstanceValid(_portrait)) { QueueFree(); return; }
        _t += delta;
        int f = CardAnimRules.FrameAt(_t, _frames.Length, CardAnimRules.Fps);
        if (f == _shown) return;
        _shown = f;
        _portrait.Texture = _frames[f];
    }

    private void Restore()
    {
        if (GodotObject.IsInstanceValid(_portrait) && GodotObject.IsInstanceValid(_card) && _card.Model != null)
            _portrait.Texture = _card.Model.Portrait;
    }
}

/// <summary>Hover state lives in NCardHolder.RefreshFocusState (hand, grids, rewards, previews all go through it).</summary>
[HarmonyPatch(typeof(NCardHolder), "RefreshFocusState")]
public static class CardHolderHoverPatch
{
    public static void Postfix(NCardHolder __instance)
    {
        var card = __instance.CardNode;
        if (card == null || card.Model is not RedHawkModCard) return;
        if (Traverse.Create(__instance).Field("_isFocused").GetValue<bool>()) CardArtHover.Start(card);
        else CardArtHover.Stop(card);
    }
}
