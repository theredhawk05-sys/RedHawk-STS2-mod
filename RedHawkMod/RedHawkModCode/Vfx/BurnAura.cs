using Godot;
using MegaCrit.Sts2.Core.Entities.Creatures;
using RedHawkMod.RedHawkModCode.Logic;
using RedHawkMod.RedHawkModCode.Powers;

namespace RedHawkMod.RedHawkModCode.Vfx;

/// <summary>
/// Flames on a burning enemy: low ones at the feet when Scorched, climbing the sides when Blazing.
/// Port of aura() in tools/vfx_keywords.py.
/// </summary>
public partial class BurnAura : CreatureAura
{
    // x as a fraction of the width, size factor, life (frames), offset
    private static readonly (float X, float K, float Life, float Off)[]
        Row = [(-.62f, 1f, 10, 0), (-.38f, .7f, 8, 5), (.50f, 1.15f, 10, 6), (.68f, .75f, 8, 2), (-.05f, .8f, 10, 3)],
        BigRow = [(-.74f, .85f, 8, 3), (.34f, 1f, 8, 7), (-.22f, 1.1f, 10, 8)],
        Feet = [(-.46f, 1f, 8, 4), (.10f, .7f, 10, 7), (.40f, .95f, 8, 1)],
        BigFeet = [(-.18f, .8f, 10, 2), (.60f, .7f, 8, 5)];

    // x fraction, height fraction, life, offset: more tongues on the right
    private static readonly (float X, float Y, float Life, float Off)[] Sides =
        [(-.60f, .30f, 10, 1), (-.52f, .56f, 8, 6), (.58f, .20f, 8, 4), (.62f, .45f, 10, 9), (.48f, .68f, 8, 0)];

    public static void Ensure(Creature? owner) => Ensure<BurnAura>(owner);

    protected override bool HasPower(Creature owner) => owner.HasPower<BurnPower>();

    protected override int Level(Creature owner) => KeywordVfxRules.BurnAuraTier(owner.GetPowerAmount<BurnPower>());

    protected override void Paint(AuraLayer back, AuraLayer front, Creature owner, Rect2 box, float f, int level)
    {
        bool big = level >= 2;
        float w = box.Size.X, girth = Girth(box), h = Mathf.Min(box.Size.Y, girth * 3f), u = AuraLayer.U;
        float cx = box.Position.X + w * .5f, feet = box.End.Y;

        back.Glow(new Vector2(cx - w * .1f, feet - 2 * u), girth * (big ? .62f : .42f), AuraLayer.Red(big ? .75f : .62f));

        var row = big ? Row.Concat(BigRow).ToArray() : Row;
        for (int i = 0; i < row.Length; i++)
        {
            var (x, k, life, off) = row[i];
            Lick(back, new Vector2(cx + x * w, feet), girth * (big ? .25f : .19f) * k, f, life, off,
                h * (big ? .6f : .38f) * (.7f + .3f * k), 0f, i);
        }
        if (big)
            for (int i = 0; i < Sides.Length; i++)
            {
                var (x, y, life, off) = Sides[i];
                Lick(back, new Vector2(cx + x * w, feet - y * h), girth * .16f, f, life, off, h * .26f, x > 0 ? .12f : -.12f, i + 20);
            }
        var low = big ? Feet.Concat(BigFeet).ToArray() : Feet;
        for (int i = 0; i < low.Length; i++)
        {
            var (x, k, life, off) = low[i];
            Lick(front, new Vector2(cx + x * w, feet + 3 * u), girth * (big ? .13f : .11f) * k, f, life, off,
                h * (big ? .16f : .12f), 0f, i + 40);
        }
        for (int i = 0; i < (big ? 10 : 4); i++)
        {
            float life = i % 2 == 0 ? 20 : 40, ph = (f + i * 7) % life / life;
            float x = cx + ((i * 37 % 100) / 100f - .5f) * w * 1.5f + Mathf.Sin(ph * 6 + i) * 4 * u;
            front.Ember(new Vector2(x, feet - h * (big ? 1.15f : .6f) * ph), Mathf.Lerp(2.3f, .5f, ph) * u);
        }
    }

    /// <summary>One looping flame tongue born at <paramref name="at"/>: swells fast, thins as it climbs, dies on its own clock.</summary>
    private static void Lick(AuraLayer layer, Vector2 at, float r, float f, float life, float off, float rise, float lean, int seed)
    {
        float ph = (f + off) % life / life;
        float size = r * Mathf.Min(1f, ph / .2f) * Mathf.Pow(1 - ph, .6f);
        if (size < 1.2f * AuraLayer.U) return;
        var p = new Vector2(at.X + Mathf.Sin(ph * 5 + seed) * r * .35f + lean * rise * ph, at.Y - rise * ph);
        // head down, tail up: a standing flame
        float ang = Mathf.Pi / 2 - lean * .6f + .12f * Mathf.Sin(f * .5f + seed);
        layer.Flame(p, size, size * 3.1f, ang, seed, hot: ph < .6f);
    }
}
