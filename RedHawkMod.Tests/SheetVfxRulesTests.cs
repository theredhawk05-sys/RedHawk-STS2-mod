using System.Numerics;
using System.Text.Json;
using RedHawkMod.RedHawkModCode.Logic;
using RedHawkMod.RedHawkModCode.Vfx;
using Xunit;

// Pre-rendered VFX sheets (tools/vfx_sheets.py): frame lookup, where a sheet lands on screen, and that every sheet
// matches its card's timing so the hit frame (and the damage) still line up.
public class SheetVfxRulesTests
{
    private static readonly Vector2 Hero = SheetVfxRules.Hero, Foe = SheetVfxRules.Foe;
    private const float U = 2.4f;

    [Fact]
    public void Frames_play_once_then_hide()
    {
        Assert.Equal(0, SheetVfxRules.FrameToShow(0, 30));
        Assert.Equal(29, SheetVfxRules.FrameToShow(29, 30));
        Assert.Equal(-1, SheetVfxRules.FrameToShow(30, 30));
        Assert.Equal(-1, SheetVfxRules.FrameToShow(-1, 30));
    }

    [Fact]
    public void Frames_are_laid_out_row_by_row()
    {
        Assert.Equal((0, 0), SheetVfxRules.Cell(0, 6));
        Assert.Equal((5, 0), SheetVfxRules.Cell(5, 6));
        Assert.Equal((0, 1), SheetVfxRules.Cell(6, 6));
        Assert.Equal((3, 4), SheetVfxRules.Cell(27, 6));
    }

    [Fact]
    public void Hero_anchored_sheets_follow_the_hero_at_scale_U()
    {
        var a = new Vector2(500, 600); var b = new Vector2(1400, 620);
        var x = SheetVfxRules.Place(SheetAnchor.Hero, a, b, U, false);
        Assert.Equal(a, x.Map(Hero));
        Assert.Equal(a + new Vector2(10, -20) * U, x.Map(Hero + new Vector2(10, -20)));
    }

    [Fact]
    public void Foe_anchored_sheets_follow_the_target()
    {
        var a = new Vector2(500, 600); var b = new Vector2(1400, 620);
        var x = SheetVfxRules.Place(SheetAnchor.Foe, a, b, U, false);
        Assert.Equal(b, x.Map(Foe));
    }

    [Fact]
    public void Span_sheets_stretch_from_hero_to_target()
    {
        var a = new Vector2(500, 600); var b = new Vector2(1500, 500);
        var x = SheetVfxRules.Place(SheetAnchor.Span, a, b, U, false);
        AssertNear(a, x.Map(Hero));
        AssertNear(b, x.Map(Foe));
    }

    [Fact]
    public void Span_on_yourself_falls_back_to_the_hero()
    {
        var a = new Vector2(500, 600);
        var x = SheetVfxRules.Place(SheetAnchor.Span, a, a, U, true);
        AssertNear(a, x.Map(Hero));
        AssertNear(a + new Vector2(5, 0) * U, x.Map(Hero + new Vector2(5, 0)));
    }

    [Fact]
    public void Foe_layer_on_yourself_lands_on_you()
    {
        // A card that targets RedHawk himself: the layer drawn round the preview target sits on him, not 220 units right.
        var a = new Vector2(500, 600);
        var x = SheetVfxRules.Place(SheetAnchor.Foe, a, a, U, true);
        AssertNear(a, x.Map(Foe));
        AssertNear(a + new Vector2(40, -30) * U, x.Map(Foe + new Vector2(40, -30)));
    }

    [Fact]
    public void Foe_layer_on_an_ally_lands_on_the_ally()
    {
        var a = new Vector2(500, 600); var ally = new Vector2(300, 610);
        var x = SheetVfxRules.Place(SheetAnchor.Foe, a, ally, U, false);
        AssertNear(ally, x.Map(Foe));
        AssertNear(ally + new Vector2(40, -30) * U, x.Map(Foe + new Vector2(40, -30)));
    }

    [Fact]
    public void Manifest_parses_layers()
    {
        const string json = """
        {"final_gem": {"kind": "FinalGem", "layers": [
          {"file": "final_gem_foe.png", "anchor": "Foe", "frames": 32, "cols": 6, "w": 300, "h": 280, "ox": 250, "oy": 40, "ppu": 1.2}]}}
        """;
        var m = SheetVfxRules.ParseManifest(json);
        var l = Assert.Single(m[VfxKind.FinalGem]);
        Assert.Equal(SheetAnchor.Foe, l.Anchor);
        Assert.Equal(32, l.Frames);
        Assert.Equal(new Vector2(250, 40), l.Origin);
        Assert.Equal(1.2f, l.PxPerUnit);
    }

    public static IEnumerable<object[]> ManifestKinds()
    {
        foreach (var (k, _) in SheetVfxRules.ParseManifest(File.ReadAllText(ManifestPath())))
            yield return new object[] { k };
    }

    [Theory, MemberData(nameof(ManifestKinds))]
    public void Every_sheet_lasts_exactly_as_long_as_its_card_timing(VfxKind k)
    {
        var layers = SheetVfxRules.ParseManifest(File.ReadAllText(ManifestPath()))[k];
        Assert.NotEmpty(layers);
        foreach (var l in layers)
        {
            Assert.Equal(VfxTiming.Of(k).Total, l.Frames);
            Assert.True(File.Exists(Path.Combine(Path.GetDirectoryName(ManifestPath())!, l.File)), $"{l.File} missing");
        }
    }

    [Fact]
    public void The_fourteen_renamed_cards_all_have_sheets()
    {
        var m = SheetVfxRules.ParseManifest(File.ReadAllText(ManifestPath()));
        VfxKind[] renamed = [VfxKind.KoujisTip, VfxKind.DeepFocus, VfxKind.SteadyBreath, VfxKind.FinalGem, VfxKind.StareDown,
            VfxKind.FullScan, VfxKind.PhoenixRebirth, VfxKind.TalonFlurry, VfxKind.BlazeNet, VfxKind.RallyingFlame,
            VfxKind.GatheringBlast, VfxKind.Everburn, VfxKind.PickYourMoment, VfxKind.LiftOff];
        foreach (var k in renamed) Assert.True(m.ContainsKey(k), $"{k} has no sheet");
    }

    private static string ManifestPath()
    {
        var d = new DirectoryInfo(AppContext.BaseDirectory);
        while (d != null && !File.Exists(Path.Combine(d.FullName, "RedHawkMod", "RedHawkMod", "images", "vfx", "manifest.json"))) d = d.Parent;
        Assert.NotNull(d);
        return Path.Combine(d!.FullName, "RedHawkMod", "RedHawkMod", "images", "vfx", "manifest.json");
    }

    private static void AssertNear(Vector2 want, Vector2 got)
    {
        Assert.InRange(got.X, want.X - .01f, want.X + .01f);
        Assert.InRange(got.Y, want.Y - .01f, want.Y + .01f);
    }
}
