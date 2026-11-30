using Godot;

namespace RedHawkMod.RedHawkModCode.Vfx;

/// <summary>
/// One draw layer of a persistent keyword visual (behind or in front of a creature). Shapes are recorded each frame and
/// drawn in three passes: dark copies, glow, bright. Port of the primitives in tools/vfx_cards.py (Cv), in pixels.
/// </summary>
public partial class AuraLayer : Node2D
{
    /// <summary>Game pixels per preview unit, for the sizes that do not scale with the creature.</summary>
    public const float U = 2.4f;

    private readonly List<Action> _dark = new(), _glow = new(), _bright = new();

    public static Color Dark(float a) => new(20 / 255f, 6 / 255f, 6 / 255f, a);
    public static Color Red(float a) => new(217 / 255f, 56 / 255f, 30 / 255f, a);
    public static Color Orange(float a) => new(240 / 255f, 115 / 255f, 30 / 255f, a);
    public static Color Gold(float a) => new(1f, 200 / 255f, 90 / 255f, a);
    private static Color White(float a) => new(1f, 250 / 255f, 232 / 255f, a);

    public void Begin() { _dark.Clear(); _glow.Clear(); _bright.Clear(); }

    /// <summary>A flame tongue with its head at c, pointing along ang: dark copy, glow, orange, gold, white core.</summary>
    public void Flame(Vector2 c, float r, float tail, float ang, int seed, float a = 1f, bool hot = true)
    {
        Tear(_dark, c, r * 1.3f, tail * 1.05f, ang, 1f, seed, Dark(.8f * a));
        Glow(c, r * 1.4f, Red(.55f * a));
        Tear(_bright, c, r, tail, ang, 1f, seed, Orange(a));
        Tear(_bright, c, r * .6f, tail * .6f, ang, 1f, seed + 9, Gold(a));
        if (hot) Tear(_bright, c, r * .28f, tail * .28f, ang, .5f, seed + 3, White(a));
    }

    public void Ember(Vector2 p, float r)
    {
        _dark.Add(() => DrawCircle(p, r + 1.1f * U, Dark(.66f)));
        _bright.Add(() => DrawCircle(p, r, new Color(1f, 175 / 255f, 70 / 255f)));
    }

    /// <summary>Soft round glow (stands in for the preview's blurred glow layer).</summary>
    public void Glow(Vector2 c, float r, Color col) => _glow.Add(() =>
    {
        for (int i = 5; i >= 1; i--)
        {
            var step = col; step.A = col.A * (1f - i / 6f) * .45f;
            DrawCircle(c, r * (.6f + i * .2f), step);
        }
    });

    /// <summary>A glowing fire stroke from a to b, width in pixels.</summary>
    public void Stroke(Vector2 a, Vector2 b, float width, float alpha)
    {
        _dark.Add(() => DrawLine(a, b, Dark(.8f * alpha), width + 3 * U));
        _glow.Add(() =>
        {
            DrawLine(a, b, Red(.28f * alpha), width * 3.2f);
            DrawLine(a, b, Red(.18f * alpha), width * 5f);
        });
        _bright.Add(() => DrawLine(a, b, Orange(alpha), width));
        _bright.Add(() => DrawLine(a, b, Gold(alpha), Mathf.Max(1f, width * .35f)));
    }

    private void Tear(List<Action> pass, Vector2 c, float r, float tail, float ang, float wob, int seed, Color col)
    {
        var rnd = new Random(seed * 7919 + 13);
        float Jitter() => (float)(rnd.NextDouble() * .6 - .3) * wob;
        var local = new List<Vector2>();
        const int n = 18;
        for (int i = 0; i <= n; i++)
        {
            float t = -Mathf.Pi / 2 + Mathf.Pi * i / n;
            local.Add(new Vector2(Mathf.Cos(t) * r, Mathf.Sin(t) * r * (1 + .08f * Mathf.Sin(i + seed))));
        }
        foreach (var k in new[] { .2f, .4f, .6f, .8f }) local.Add(new Vector2(-tail * k, r * Mathf.Pow(1 - k, .8f) * (1 + Jitter())));
        local.Add(new Vector2(-tail, 0));
        foreach (var k in new[] { .8f, .6f, .4f, .2f }) local.Add(new Vector2(-tail * k, -r * Mathf.Pow(1 - k, .8f) * (1 + Jitter())));
        float ca = Mathf.Cos(ang), sa = Mathf.Sin(ang);
        var pts = local.Select(p => new Vector2(c.X + p.X * ca - p.Y * sa, c.Y + p.X * sa + p.Y * ca)).ToArray();
        pass.Add(() => DrawColoredPolygon(pts, col));
    }

    public override void _Draw()
    {
        foreach (var pass in new[] { _dark, _glow, _bright })
            foreach (var draw in pass) draw();
    }
}
