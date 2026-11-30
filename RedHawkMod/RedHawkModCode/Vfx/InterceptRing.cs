using Godot;
using MegaCrit.Sts2.Core.Entities.Creatures;
using RedHawkMod.RedHawkModCode.Logic;
using RedHawkMod.RedHawkModCode.Powers;

namespace RedHawkMod.RedHawkModCode.Vfx;

/// <summary>
/// Fire shield while the creature has Intercept: a broken, tilted ring passing behind and in front of the body, with one
/// flame tongue per stack riding it. Port of ring() in tools/vfx_keywords.py.
/// </summary>
public partial class InterceptRing : CreatureAura
{
    private const float Tilt = -.17f, FramesPerTurn = 40f;

    // start angle, length, width: three uneven arcs that never close
    private static readonly (float Start, float Length, float Width)[] Arcs = [(.2f, 1.9f, 3.4f), (2.55f, 1.35f, 2.6f), (4.35f, 1.5f, 3f)];

    public static void Ensure(Creature? owner) => Ensure<InterceptRing>(owner);

    protected override bool HasPower(Creature owner) => owner.HasPower<FireInterceptPower>();

    protected override int Level(Creature owner) => KeywordVfxRules.InterceptFlames(owner.GetPowerAmount<FireInterceptPower>());

    protected override void Paint(AuraLayer back, AuraLayer front, Creature owner, Rect2 box, float f, int level)
    {
        float girth = Girth(box), u = AuraLayer.U;
        var center = box.GetCenter() - new Vector2(0, FlightHover.LiftOf(owner)); // rises with him while flying
        float rx = girth * 1.02f, ry = box.Size.Y * .15f;
        float spin = f / FramesPerTurn * Mathf.Tau;
        Vector2 On(float t) => center + new Vector2(rx * Mathf.Cos(t), ry * Mathf.Sin(t)).Rotated(Tilt);

        foreach (var (start, length, width) in Arcs)
        {
            const int n = 18;
            for (int i = 0; i < n; i++)
            {
                float t0 = spin + start + length * i / n, t1 = spin + start + length * (i + 1) / n;
                bool near = Mathf.Sin((t0 + t1) / 2) > 0;
                float thick = width * Mathf.Sqrt(Mathf.Sin(Mathf.Pi * (i + .5f) / n)) * u;
                (near ? front : back).Stroke(On(t0), On(t1), thick, near ? 1f : .65f);
            }
        }
        for (int j = 0; j < level; j++)
        {
            float t = spin + j * Mathf.Tau / level + .18f * Mathf.Sin(j * 2.7f);
            bool near = Mathf.Sin(t) > 0;
            var p = On(t);
            float ang = (p - On(t - .08f)).Angle();
            float flicker = 1f + .18f * Mathf.Sin(f * Mathf.Tau / 8f + j * 1.9f);
            float r = girth * (near ? .14f : .105f) * flicker * (1f + .12f * Mathf.Sin(j * 1.3f));
            (near ? front : back).Flame(p - new Vector2(0, r * .35f), r, r * 3f, ang, j + 60, near ? 1f : .75f);
        }
    }
}
