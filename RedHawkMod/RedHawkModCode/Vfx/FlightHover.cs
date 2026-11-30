using Godot;
using MegaCrit.Sts2.Core.Entities.Creatures;
using MegaCrit.Sts2.Core.Helpers;
using MegaCrit.Sts2.Core.Nodes.Combat;
using MegaCrit.Sts2.Core.Nodes.Rooms;
using RedHawkMod.RedHawkModCode.Logic;
using RedHawkMod.RedHawkModCode.Powers;

namespace RedHawkMod.RedHawkModCode.Vfx;

/// <summary>
/// While the owner has FlightPower, lifts the creature's body sprite into the air (eased lift), switches RedHawk's rig to
/// the "fly" animation (which carries its own wing beat and bob), and draws heat flicker under the feet and a ground shadow with dust. Polls every frame, so it survives
/// the creature node being rebuilt; frees itself once the creature is back on the ground without Flight.
/// Style follows RedHawkVfx (dark copy under bright layers, white-hot core, nothing symmetric, red only as flame).
/// </summary>
public partial class FlightHover : Node2D
{
    public const float LiftPixels = 90f;
    private const float RiseSpeed = 2.6f, FallSpeed = 3.4f;

    private static readonly Dictionary<Creature, FlightHover> Active = new();

    private Creature _owner = null!;
    private float _lift, _time;
    private NCreatureVisuals? _tracked;
    private Node2D? _body;
    private float _baseY, _markerY;
    private Marker2D? _marker;   // CenterPos: where the game and the mod spawn VFX on him (hits, card effects)
    private AnimationPlayer? _anim;
    private const string FlyAnim = BodyAnimRules.Fly;

    /// <summary>Starts (or keeps) the hover controller for this creature. Safe outside combat.</summary>
    public static void Ensure(Creature? owner)
    {
        var room = NCombatRoom.Instance;
        if (room == null || owner == null) return;
        if (Active.TryGetValue(owner, out var h) && GodotObject.IsInstanceValid(h)) return;
        h = new FlightHover { _owner = owner, TopLevel = true, ZIndex = 5 };
        Active[owner] = h;
        room.CombatVfxContainer.AddChildSafely(h);
    }

    /// <summary>How far off the ground this creature currently floats (pixels), so other visuals can follow it.</summary>
    public static float LiftOf(Creature owner) =>
        Active.TryGetValue(owner, out var h) && GodotObject.IsInstanceValid(h) ? LiftPixels * EaseInOut(h._lift) : 0f;

    public override void _ExitTree()
    {
        Release();
        if (_owner != null && Active.TryGetValue(_owner, out var h) && h == this) Active.Remove(_owner);
    }

    private void Release()
    {
        if (_body != null && GodotObject.IsInstanceValid(_body)) _body.Position = new Vector2(_body.Position.X, _baseY);
        if (_marker != null && GodotObject.IsInstanceValid(_marker)) _marker.Position = new Vector2(_marker.Position.X, _markerY);
        if (_owner != null && _anim != null && GodotObject.IsInstanceValid(_anim))
        {
            var name = BodyAnimRules.OnLanding(_anim.CurrentAnimation.ToString(), _owner.IsAlive);
            if (name != null && _anim.HasAnimation(name)) _anim.Play(name);
        }
        _anim = null; _body = null; _tracked = null; _marker = null;
    }

    public override void _Process(double delta)
    {
        float dt = (float)delta; _time += dt;
        var node = NCombatRoom.Instance?.GetCreatureNode(_owner);
        bool flying = node != null && _owner.HasPower<FlightPower>() && _owner.IsAlive;
        _lift = flying ? Mathf.MoveToward(_lift, 1f, RiseSpeed * dt) : Mathf.MoveToward(_lift, 0f, FallSpeed * dt);
        if (node == null || (!flying && _lift <= 0f)) { Release(); QueueFree(); return; }

        // (re)bind if the creature node or its visuals were replaced
        if (!ReferenceEquals(node.Visuals, _tracked))
        {
            Release();
            _tracked = node.Visuals; _body = _tracked?.Body;
            _baseY = _body?.Position.Y ?? 0f;
            _marker = _tracked?.VfxSpawnPosition;
            _markerY = _marker?.Position.Y ?? 0f;
            _anim = _tracked?.FindChild("AnimationPlayer", true, false) as AnimationPlayer;
        }
        Play(flying);
        float e = EaseInOut(_lift);
        // rigs without a fly animation get a code-driven bob; the fly animation has its own
        bool hasFly = _anim != null && GodotObject.IsInstanceValid(_anim) && _anim.HasAnimation(FlyAnim);
        float bob = hasFly ? 0f : Mathf.Sin(_time * 3.1f) * 5f * e + Mathf.Sin(_time * 1.7f + 1f) * 2f * e;
        if (_body != null && GodotObject.IsInstanceValid(_body))
            _body.Position = new Vector2(_body.Position.X, _baseY - LiftPixels * e - bob);
        // VFX spawn point rides with the body, so effects on him (and thrown from him) sit at his flying height
        if (_marker != null && GodotObject.IsInstanceValid(_marker))
            _marker.Position = new Vector2(_marker.Position.X, _markerY - LiftPixels * e);
        GlobalPosition = node.GlobalPosition; // feet / ground point
        QueueRedraw();
    }

    /// <summary>Switches between idle and fly, and turns "attack" into "fly_attack" in the air (BodyAnimRules).
    /// Leaves the animation alone while attacking, dead ("die") or reviving.</summary>
    private void Play(bool flying)
    {
        if (_owner == null || _anim == null || !GodotObject.IsInstanceValid(_anim)) return;
        var name = BodyAnimRules.Choose(_anim.CurrentAnimation.ToString(), flying, _owner.IsAlive);
        if (name != null && _anim.HasAnimation(name))
            _anim.Play(name);
    }

    private static float EaseInOut(float t) => t * t * (3f - 2f * t);
    private static Color C(int r, int g, int b, int a = 255) => new(r / 255f, g / 255f, b / 255f, a / 255f);

    private void Teardrop(Vector2 c, float r, float tail, float ang, Color col, int seed)
    {
        var pts = new List<Vector2>();
        const int n = 14;
        for (int i = 0; i <= n; i++)
        {
            float a = -Mathf.Pi / 2 + Mathf.Pi * i / n;
            pts.Add(new Vector2(Mathf.Cos(a) * r, Mathf.Sin(a) * r));
        }
        float j = 1f + .18f * Mathf.Sin(seed * 2.3f);
        pts.Add(new Vector2(-tail * .5f, r * .45f / j));
        pts.Add(new Vector2(-tail, 0));
        pts.Add(new Vector2(-tail * .5f, -r * .45f * j));
        float ca = Mathf.Cos(ang), sa = Mathf.Sin(ang);
        var arr = pts.Select(p => new Vector2(c.X + p.X * ca - p.Y * sa, c.Y + p.X * sa + p.Y * ca)).ToArray();
        DrawColoredPolygon(arr, col);
    }

    public override void _Draw()
    {
        float e = EaseInOut(_lift);
        if (e <= 0.01f) return;
        float lift = LiftPixels * e;
        var body = new Vector2(0, -135 - lift);

        // ground shadow: shrinks and fades as the creature rises; uneven, never a perfect ellipse
        var sh = new List<Vector2>();
        for (int i = 0; i < 28; i++)
        {
            float a = Mathf.Tau * i / 28f, rr = 1f + .07f * Mathf.Sin(i * 2.1f + _time * 2f);
            sh.Add(new Vector2(Mathf.Cos(a) * 78 * (1 - .35f * e) * rr + 6, Mathf.Sin(a) * 15 * (1 - .3f * e) * rr + 6));
        }
        DrawColoredPolygon(sh.ToArray(), C(10, 4, 4, (int)(120 - 45 * e)));
        // dust kicked up by the downdraft: short streaks hugging the ground, each on its own phase
        for (int i = 0; i < 9; i++)
        {
            float ph = (_time * 1.6f + i * .21f) % 1f, side = i % 2 == 0 ? 1 : -1;
            float x = side * (24 + 120 * ph + (i % 3) * 8), y = 8 - 6 * ph + (i % 4) * 2;
            float a = (1f - ph) * .7f * e;
            var p0 = new Vector2(x, y); var p1 = new Vector2(x + side * (14 + 10 * ph), y - 1);
            DrawLine(p0, p1, C(20, 8, 8, (int)(a * 200)), 6 - 3 * ph);
            DrawLine(p0, p1, C(190, 120, 80, (int)(a * 180)), 3 - 1.5f * ph);
        }

        // heat flicker below the feet: dark copy first, then colour, white-hot core last
        for (int pass = 0; pass < 2; pass++)
            for (int i = 0; i < 7; i++)
            {
                float life = .5f + (i % 3) * .12f, ph = ((_time + i * .17f) % life) / life;
                float x = (i - 3) * 9 + Mathf.Sin(_time * 7f + i) * 3, y = -lift + 6 + 38 * ph * (.8f + .1f * (i % 3));
                float sz = (1f - ph) * (9 - Mathf.Abs(i - 3) * 1.1f) * e;
                if (sz < 1f) continue;
                var p = new Vector2(x, y);
                float ang = Mathf.Pi / 2 + .12f * Mathf.Sin(_time * 5f + i); // head points down, tail trails up to the feet
                if (pass == 0) Teardrop(p, sz * 1.3f, sz * 3.4f, ang, C(20, 6, 6, 190), i);
                else
                {
                    Teardrop(p, sz, sz * 3f, ang, C(240, 110, 30), i);
                    Teardrop(p, sz * .55f, sz * 1.7f, ang, C(255, 205, 100), i + 5);
                    Teardrop(p, sz * .25f, sz * .8f, ang, C(255, 252, 232), i + 9);
                }
            }

        // embers drifting down off the wings
        for (int i = 0; i < 10; i++)
        {
            float life = 1.1f + (i % 4) * .2f, ph = ((_time + i * .31f) % life) / life;
            float x = (i % 2 == 0 ? 1 : -1) * (30 + i * 9) + Mathf.Sin(_time * 3f + i) * 6, y = body.Y - 40 + 150 * ph * ph;
            float r = (1f - ph) * 3.2f * e;
            if (r < .4f) continue;
            DrawCircle(new Vector2(x, y), r + 1.3f, C(20, 6, 6, 180));
            DrawCircle(new Vector2(x, y), r, C(255, 175, 70, 255));
        }
    }
}
