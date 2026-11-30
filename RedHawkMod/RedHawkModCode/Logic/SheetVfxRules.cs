using System.Numerics;
using System.Text.Json;
using RedHawkMod.RedHawkModCode.Vfx;

namespace RedHawkMod.RedHawkModCode.Logic;

/// <summary>Which creature a pre-rendered sheet is pinned to. Span stretches the sheet so its Hero point sits on the hero
/// and its Foe point on the target (chains, beams, a dive across the field).</summary>
public enum SheetAnchor { Hero, Foe, Span }

/// <summary>One sheet of an effect (tools/vfx_sheets.py writes them plus images/vfx/manifest.json).
/// Origin = preview-space point of the frame's top-left corner; PxPerUnit = sheet pixels per preview unit.</summary>
public sealed record SheetLayer(string File, SheetAnchor Anchor, int Frames, int Cols, int FrameW, int FrameH, Vector2 Origin, float PxPerUnit);

/// <summary>Maps preview space (420x300, HERO=(110,175), FOE=(330,175)) to game space.</summary>
public readonly record struct SheetXf(Vector2 PreviewPivot, Vector2 GamePivot, float ScaleX, float ScaleY, float Rotation)
{
    public Vector2 Map(Vector2 p)
    {
        var d = p - PreviewPivot;
        var s = new Vector2(d.X * ScaleX, d.Y * ScaleY);
        float c = MathF.Cos(Rotation), n = MathF.Sin(Rotation);
        return GamePivot + new Vector2(s.X * c - s.Y * n, s.X * n + s.Y * c);
    }
}

public static class SheetVfxRules
{
    public static readonly Vector2 Hero = new(110, 175), Foe = new(330, 175);

    /// <summary>Sheet frame for an effect frame: plays once, -1 (hidden) before the start and after the last frame.</summary>
    public static int FrameToShow(int effectFrame, int frames) => effectFrame < 0 || effectFrame >= frames ? -1 : effectFrame;

    /// <summary>Column and row of a frame in a sheet laid out row by row.</summary>
    public static (int Col, int Row) Cell(int frame, int cols) => cols <= 0 ? (0, 0) : (frame % cols, frame / cols);

    /// <summary>Placement of a sheet. solo = the card targets yourself, so foe/span effects stay on the hero.</summary>
    public static SheetXf Place(SheetAnchor anchor, Vector2 a, Vector2 b, float u, bool solo)
    {
        if (solo && anchor == SheetAnchor.Foe) return new SheetXf(Foe, a, u, u, 0f);   // targeting yourself: the target is you
        if (solo || (anchor == SheetAnchor.Span && Vector2.Distance(a, b) < 1f)) anchor = SheetAnchor.Hero;
        switch (anchor)
        {
            case SheetAnchor.Foe: return new SheetXf(Foe, b, u, u, 0f);
            case SheetAnchor.Span:
                var d = b - a;
                float len = d.Length(), rot = MathF.Atan2(d.Y, d.X);
                return new SheetXf(Hero, a, len / (Foe.X - Hero.X), u, rot);
            default: return new SheetXf(Hero, a, u, u, 0f);
        }
    }

    public static Dictionary<VfxKind, List<SheetLayer>> ParseManifest(string json)
    {
        var res = new Dictionary<VfxKind, List<SheetLayer>>();
        using var doc = JsonDocument.Parse(json);
        foreach (var card in doc.RootElement.EnumerateObject())
        {
            if (!Enum.TryParse<VfxKind>(card.Value.GetProperty("kind").GetString(), out var kind)) continue;
            var list = new List<SheetLayer>();
            foreach (var l in card.Value.GetProperty("layers").EnumerateArray())
                list.Add(new SheetLayer(
                    l.GetProperty("file").GetString()!,
                    Enum.Parse<SheetAnchor>(l.GetProperty("anchor").GetString()!),
                    l.GetProperty("frames").GetInt32(), l.GetProperty("cols").GetInt32(),
                    l.GetProperty("w").GetInt32(), l.GetProperty("h").GetInt32(),
                    new Vector2(l.GetProperty("ox").GetSingle(), l.GetProperty("oy").GetSingle()),
                    l.GetProperty("ppu").GetSingle()));
            res[kind] = list;
        }
        return res;
    }
}
