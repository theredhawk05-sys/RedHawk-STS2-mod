using Godot;
using RedHawkMod.RedHawkModCode.Logic;
using N = System.Numerics.Vector2;

namespace RedHawkMod.RedHawkModCode.Vfx;

/// <summary>
/// Pre-rendered effects (tools/vfx_sheets.py -> images/vfx/*.png + manifest.json). A card whose kind has a sheet plays it
/// instead of its code-drawn effect, with the same frame count, fps and hit frame (VfxTiming), so damage timing is unchanged.
/// Each layer is pinned to the hero (the live palm for shots), the target, or stretched between them (SheetVfxRules).
/// </summary>
public partial class RedHawkVfx
{
    private static Dictionary<VfxKind, List<SheetLayer>>? _sheets;
    private static readonly Dictionary<string, Texture2D?> SheetTex = new();

    private static Dictionary<VfxKind, List<SheetLayer>> Sheets()
    {
        if (_sheets != null) return _sheets;
        _sheets = new();
        try
        {
            var path = $"{MainFile.ResPath}/images/vfx/manifest.json";
            if (Godot.FileAccess.FileExists(path)) _sheets = SheetVfxRules.ParseManifest(Godot.FileAccess.GetFileAsString(path));
        }
        catch (Exception e) { GD.PushWarning($"RedHawk: vfx manifest unreadable, using drawn effects ({e.Message})"); }
        return _sheets;
    }

    private static Texture2D? Tex(string file)
    {
        if (SheetTex.TryGetValue(file, out var t)) return t;
        var path = $"{MainFile.ResPath}/images/vfx/{file}";
        t = ResourceLoader.Exists(path) ? ResourceLoader.Load<Texture2D>(path, null, ResourceLoader.CacheMode.Reuse) : null;
        SheetTex[file] = t;
        return t;
    }

    /// <summary>Draws this frame from sheets; false when the kind has none (or a texture is missing) so the drawn effect runs.</summary>
    private bool DrawSheet(int f)
    {
        if (!Sheets().TryGetValue(_kind, out var layers)) return false;
        foreach (var l in layers)
            if (Tex(l.File) == null) return false;
        foreach (var l in layers)
        {
            int fr = SheetVfxRules.FrameToShow(f, l.Frames);
            if (fr < 0) continue;
            var (col, row) = SheetVfxRules.Cell(fr, l.Cols);
            var x = SheetVfxRules.Place(l.Anchor, new N(_a.X, _a.Y), new N(_b.X, _b.Y), U, _solo);
            DrawSetTransform(new Vector2(x.GamePivot.X, x.GamePivot.Y), x.Rotation, new Vector2(x.ScaleX, x.ScaleY));
            var dst = new Rect2(l.Origin.X - x.PreviewPivot.X, l.Origin.Y - x.PreviewPivot.Y, l.FrameW / l.PxPerUnit, l.FrameH / l.PxPerUnit);
            DrawTextureRectRegion(Tex(l.File)!, dst, new Rect2(col * l.FrameW, row * l.FrameH, l.FrameW, l.FrameH));
        }
        DrawSetTransformMatrix(Transform2D.Identity);
        return true;
    }
}
