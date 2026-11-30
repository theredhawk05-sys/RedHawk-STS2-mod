using Godot;
using MegaCrit.Sts2.Core.Commands;
using MegaCrit.Sts2.Core.Entities.Creatures;
using MegaCrit.Sts2.Core.Helpers;
using MegaCrit.Sts2.Core.Nodes.Rooms;
using RedHawkMod.RedHawkModCode.Logic;
using RedHawkMod.RedHawkModCode.Threat;

namespace RedHawkMod.RedHawkModCode.Vfx;

/// <summary>
/// Code-drawn VFX, a direct port of the tools/vfx_*.py previews (vault rules: hard-cut flash, full size on frame 1,
/// white-hot core with colour at the edge, dark copy under bright strokes, every layer dies at its own time,
/// nothing symmetric, red only as flame/glow). Anchored to creature positions, so it does not depend on the sprite art.
/// Scene space of the previews is 420x300 with HERO=(110,175) and FOE=(330,175); U scales it to game pixels.
/// </summary>
public partial class RedHawkVfx : Node2D
{
    private static readonly Vector2 Hero = new(110, 175), Foe = new(330, 175), Palm = new(110, 190);
    private const float U = 2.4f;

    /// <summary>Seconds from spawn until the hit lands (use with Cmd.Wait before dealing damage).</summary>
    public static float SecondsToImpact(VfxKind k) => VfxTiming.SecondsToImpact(k);

    /// <summary>Spawns the effect in the combat VFX layer. Safe to call outside combat (does nothing).</summary>
    public static void Spawn(VfxKind kind, Creature? from, Creature? to)
    {
        var room = NCombatRoom.Instance;
        if (room == null) return;
        var t = VfxTiming.Of(kind);
        bool team = t.Family == VfxFamily.Team || kind == VfxKind.CoverFire;
        // self-target cards whose effect reaches for an enemy (scans, roasts, splashes) aim at the most threatening one
        if (!team && t.Family != VfxFamily.Original && (to == null || to == from))
            to = from?.CombatState?.HittableEnemies.OrderByDescending(ThreatReader.Tier).FirstOrDefault() ?? to;
        var a = room.GetCreatureNode(from)?.VfxSpawnPosition;
        var b = room.GetCreatureNode(to ?? from)?.VfxSpawnPosition;
        if (a == null || b == null) return;
        var v = new RedHawkVfx { _kind = kind, _from = from, _a = a.Value, _b = b.Value, TopLevel = true, ZIndex = 100 };
        (v._total, v._hit, v._fps, v._shot, v._release) = (t.Total, t.Hit, t.Fps, t.Shot, t.ReleaseFrame);
        v._solo = to == null || to == from;
        if (v._shot) v.FollowHand();
        room.CombatVfxContainer.AddChildSafely(v);
    }

    /// <summary>Spawn and wait until the hit frame.</summary>
    public static async Task SpawnAndWaitForImpact(VfxKind kind, Creature? from, Creature? to)
    {
        // during a charge, hold the effect back so its hit lands when the fist reaches the target
        float wait = ChargeRules.SpawnDelay(ChargeDash.SinceCharge(from), SecondsToImpact(kind));
        if (wait > 0) await Cmd.Wait(wait);
        Spawn(kind, from, to);
        await Cmd.Wait(SecondsToImpact(kind));
    }

    private VfxKind _kind;
    private Vector2 _a, _b;
    private int _total, _hit, _release;
    private bool _shot, _solo;
    private float _fps, _time;
    private int _frame = -1;

    // Fireball charges in the real palm (rig "Hand" marker) until it is thrown, then flies from where the hand was.
    private const int FireballCharge = VfxTiming.FireballCharge;
    private Creature? _from;

    private void FollowHand()
    {
        if (HandShot.HandPosition(_from) is { } h) _a = h - (Palm - Hero) * U;
    }

    public override void _Process(double delta)
    {
        _time += (float)delta;
        int f = (int)(_time * _fps);
        if (_shot && f < _release) FollowHand();
        if (f >= _total) { QueueFree(); return; }
        if (f != _frame) { _frame = f; QueueRedraw(); }
    }

    // ------------------------------------------------------------------ mapping + primitives
    private Vector2 MA(Vector2 p) => _a + (p - Hero) * U;
    private Vector2 MB(Vector2 p) => _b + (p - Foe) * U;
    private Func<Vector2, Vector2> _m = p => p;

    private static Color C(int r, int g, int b, int a = 255) => new(r / 255f, g / 255f, b / 255f, a / 255f);
    private static float Lerp(float a, float b, float t) => a + (b - a) * t;
    private static float Clamp(float x) => Mathf.Clamp(x, 0f, 1f);
    private static float EaseOut(float t) => 1 - Mathf.Pow(1 - t, 3);
    private static float EaseIn(float t) => t * t;

    private void Circ(Vector2 c, float r, Color col) => DrawCircle(_m(c), r * U, col);

    private void Glow(Vector2 c, float r, Color col)
    {
        for (int i = 5; i >= 1; i--)
        {
            var cc = col; cc.A = col.A * (1f - i / 6f) * 0.45f;
            DrawCircle(_m(c), r * U * (0.6f + i * 0.2f), cc);
        }
    }

    private void Poly(IList<Vector2> pts, Color col)
    {
        var arr = new Vector2[pts.Count];
        for (int i = 0; i < arr.Length; i++) arr[i] = _m(pts[i]);
        DrawColoredPolygon(arr, col);
    }

    private void Teardrop(Vector2 c, float r, float tail, float ang, Color col, float wob = 0f, int seed = 0)
    {
        var rnd = new Random(seed * 7919 + 13);
        float Rj() => (float)(rnd.NextDouble() * 0.6 - 0.3) * wob;
        var local = new List<Vector2>();
        const int n = 22;
        for (int i = 0; i <= n; i++)
        {
            float a = -Mathf.Pi / 2 + Mathf.Pi * i / n;
            local.Add(new Vector2(Mathf.Cos(a) * r, Mathf.Sin(a) * r * (1 + 0.08f * Mathf.Sin(i + seed))));
        }
        foreach (var k in new[] { .2f, .4f, .6f, .8f }) local.Add(new Vector2(-tail * k, r * Mathf.Pow(1 - k, .8f) * (1 + Rj())));
        local.Add(new Vector2(-tail, 0));
        foreach (var k in new[] { .8f, .6f, .4f, .2f }) local.Add(new Vector2(-tail * k, -r * Mathf.Pow(1 - k, .8f) * (1 + Rj())));
        float ca = Mathf.Cos(ang), sa = Mathf.Sin(ang);
        Poly(local.ConvertAll(p => new Vector2(c.X + p.X * ca - p.Y * sa, c.Y + p.X * sa + p.Y * ca)), col);
    }

    private void Crescent(Vector2 c, float r, float thick, float a0, float a1, Color col, float rot = 0f)
    {
        const int n = 30;
        var outer = new List<Vector2>(); var inner = new List<Vector2>();
        for (int i = 0; i <= n; i++)
        {
            float t = i / (float)n, a = Lerp(a0, a1, t) + rot;
            float w = thick * Mathf.Pow(Mathf.Sin(Mathf.Pi * t), .7f) * (1f - .55f * t);
            float rr = r * (1 + .012f * Mathf.Sin(i * 1.3f));
            outer.Add(new Vector2(c.X + Mathf.Cos(a) * (rr + w), c.Y + Mathf.Sin(a) * (rr + w) * .9f));
            inner.Add(new Vector2(c.X + Mathf.Cos(a) * (rr - w * .3f), c.Y + Mathf.Sin(a) * (rr - w * .3f) * .9f));
        }
        // Draw as a strip of small quads: one long thin polygon can fail Godot's triangulation ("indices.is_empty()").
        for (int i = 0; i < n; i++)
        {
            var q = new[] { outer[i], outer[i + 1], inner[i + 1], inner[i] };
            float area = Mathf.Abs((q[2] - q[0]).Cross(q[3] - q[1])) * .5f;
            if (area > .05f) Poly(q, col);
        }
    }

    private void Star(Vector2 c, float ln, float sh, float ang, Color col)
    {
        for (int i = 0; i < 8; i++)
        {
            float a = ang + i * Mathf.Pi / 4 + (i % 2 == 1 ? .07f : -.05f);
            float L = (i % 2 == 0 ? ln : sh) * (1 + .12f * Mathf.Sin(i * 1.7f));
            float w = i % 2 == 0 ? 5 : 3;
            Poly(new[]
            {
                new Vector2(c.X + Mathf.Cos(a) * L, c.Y + Mathf.Sin(a) * L),
                new Vector2(c.X + Mathf.Cos(a + Mathf.Pi / 2) * w, c.Y + Mathf.Sin(a + Mathf.Pi / 2) * w),
                new Vector2(c.X + Mathf.Cos(a - Mathf.Pi / 2) * w, c.Y + Mathf.Sin(a - Mathf.Pi / 2) * w)
            }, col);
        }
    }

    private void Ring(Vector2 c, float r, float w, Color col, float squash = .78f)
    {
        const int n = 48; var pts = new Vector2[n + 1];
        for (int i = 0; i <= n; i++)
        {
            float a = Mathf.Tau * i / n;
            pts[i] = _m(new Vector2(c.X + Mathf.Cos(a) * r, c.Y + Mathf.Sin(a) * r * squash));
        }
        DrawPolyline(pts, col, Mathf.Max(1f, w * U));
    }

    private void Shard(Vector2 p, float ang, float sz, Color col) =>
        Poly(new[]
        {
            new Vector2(p.X + Mathf.Cos(ang) * sz * 2.4f, p.Y + Mathf.Sin(ang) * sz * 2.4f),
            new Vector2(p.X + Mathf.Cos(ang + 2.4f) * sz, p.Y + Mathf.Sin(ang + 2.4f) * sz),
            new Vector2(p.X + Mathf.Cos(ang - 2.4f) * sz, p.Y + Mathf.Sin(ang - 2.4f) * sz)
        }, col);

    private void Ember(Vector2 p, float rr, Color col)
    {
        Circ(p, rr + 1.1f, C(20, 6, 6, 180));
        Circ(p, rr, col);
    }

    private void Flash(Vector2 c, float r, bool halo = true)
    {
        if (halo) Glow(c, r * 1.5f, C(255, 170, 60, 255));
        Circ(c, r, C(255, 255, 255));
    }

    /// <summary>One fire wing: 7 broad torn feathers fanned up and out from the shoulder, asymmetric.</summary>
    private void Wing(Vector2 root, int side, float length, Color col, float rot)
    {
        var shoulder = new Vector2(root.X + side * 8, root.Y);
        for (int i = 0; i < 7; i++)
        {
            float ang = -Mathf.Pi / 2 + side * (.25f + 1.15f * (i / 6f)) + rot;
            float ln = length * (1f - .09f * i) * (1 + .1f * Mathf.Sin(i * 2.3f + (side > 0 ? 0 : 1.7f)));
            var tip = new Vector2(shoulder.X + Mathf.Cos(ang) * ln, shoulder.Y + Mathf.Sin(ang) * ln);
            Teardrop(tip, 8 + (6 - i) * .9f, ln * .98f, ang + Mathf.Pi, col, 1f, i + (side > 0 ? 0 : 11));
        }
    }

    // ------------------------------------------------------------------ dispatch
    public override void _Draw()
    {
        int f = Mathf.Max(_frame, 0);
        if (DrawSheet(f)) return;   // a pre-rendered sheet (images/vfx) wins for any kind, the originals included
        switch (_kind)
        {
            case VfxKind.Fireball: _m = p => p; DrawFireball(f); break;
            case VfxKind.FlameShield: _m = MA; DrawFlameShield(f); break;
            case VfxKind.BurnTick: _m = MB; DrawBurnTick(f); break;
            case VfxKind.FlightGain: _m = MA; DrawFlightGain(f); break;
            case VfxKind.FlightAbsorb: _m = MA; DrawFlightAbsorb(f); break;
            case VfxKind.TalonDash: _m = MB; DrawTalonDash(f); break;
            case VfxKind.Detonate: _m = MB; DrawDetonate(f); break;
            case VfxKind.Dive: _m = MB; DrawDive(f); break;
            default: DrawCard(f); break;
        }
    }

    private void Gather(Vector2 c, int f, float t, int count, float far, float near, int period = 8)
    {
        for (int i = 0; i < count; i++)
        {
            float ph = ((f + i * 2) % period) / (float)period, a = i * 2.3f + .5f * Mathf.Sin(i);
            float dist = Lerp(far + (i % 3) * 10, near, EaseIn(ph));
            var p = new Vector2(c.X + Mathf.Cos(a) * dist * .85f, c.Y + Mathf.Sin(a) * dist * .8f);
            float rr = Lerp(2.4f, .6f, ph);
            Circ(p, rr + 1.2f, C(20, 8, 8, (int)(200 * t)));
            Circ(p, rr, C(255, 190, 90, (int)(255 * t)));
        }
    }

    private void Embers(Vector2 c, int k, int life, int count, float rise, float spread)
    {
        for (int i = 0; i < count; i++)
        {
            if (k > life - i) continue;
            float p = k / (float)life;
            var pt = new Vector2(c.X + (i - count / 2f) * spread + Mathf.Sin(k * .45f + i) * 6, c.Y + 10 - rise * EaseOut(p) - (i % 3) * 8);
            Ember(pt, Lerp(2.6f, .5f, p), C(255, 170, 60));
        }
    }

    private void Shards(Vector2 c, int k, int n, float reach, float size)
    {
        for (int i = 0; i < n; i++)
        {
            int life = 8 + (i * 5) % 9;
            if (k > life) continue;
            float a = -2.7f + i * (5.4f / n) + .3f * Mathf.Sin(i * 2), p = EaseOut(k / (float)life);
            float dist = Lerp(10, reach + (i % 5) * 18, p);
            var pt = new Vector2(c.X + Mathf.Cos(a) * dist, c.Y + Mathf.Sin(a) * dist * .85f + 24 * p * p);
            Shard(pt, a, Lerp(size, 2, k / (float)life) * (1 + (i % 3) * .4f), C(255, Mathf.Max(80, 170 - i * 6), 50));
        }
    }

    // ------------------------------------------------------------------ FIREBALL (hit frame 19)
    private void DrawFireball(int f)
    {
        const int chargeEnd = FireballCharge, hit = 19;
        var palm = MA(Palm); var tgt = MB(Foe);
        // charge, drawn in PIL space around the palm
        if (f < hit - 2)
        {
            float t = Clamp(f / (float)chargeEnd);
            float r = f <= chargeEnd ? Lerp(4, 24, EaseOut(t)) : 24, wob = 1 + .06f * Mathf.Sin(f * 2.1f);
            _m = MA;
            Gather(Palm, f, t, 14, 70, 8);
            Circ(Palm, r * 1.25f * wob, C(20, 6, 6, 190));
            Glow(Palm, r * 1.7f, C(217, 56, 30, 200));
            Circ(Palm, r * wob, C(240, 110, 30));
            Circ(Palm, r * .72f * wob, C(255, 190, 70));
            Circ(Palm, r * .38f * wob, C(255, 250, 225));
            for (int i = 0; i < 5; i++)
            {
                float a = -1.9f + i * .55f + .2f * Mathf.Sin(f * .9f + i);
                Teardrop(new Vector2(Palm.X + Mathf.Cos(a) * r * .8f, Palm.Y + Mathf.Sin(a) * r * .8f), r * (.28f + .06f * (i % 3)), r * (1f + .5f * Mathf.Sin(f * .7f + i)), a, C(255, 140, 40, (int)(220 * t)), 1, i);
            }
        }
        // release + travel in global space (full size on its first frame)
        if (f >= chargeEnd && f < hit)
        {
            float t = Clamp((f - chargeEnd) / (float)(hit - chargeEnd));
            var pos = new Vector2(Lerp(palm.X, tgt.X, EaseIn(t)), Lerp(palm.Y, tgt.Y, t));
            float ang = (tgt - palm).Angle();
            _m = p => p; float u = U;
            Teardrop(pos, 26 * u, 120 * u, ang, C(20, 6, 6, 200), 1, 3);
            Glow(pos, 46 * u / 2, C(217, 56, 30, 220));
            Teardrop(pos, 28 * u, 125 * u, ang, C(217, 56, 30, 120), 1, 3);
            Teardrop(pos, 22 * u, 100 * u, ang, C(240, 120, 30), 1, 4);
            Teardrop(pos, 15 * u, 70 * u, ang, C(255, 195, 80), 1, 5);
            Teardrop(pos, 8 * u, 38 * u, ang, C(255, 252, 230), .6f, 6);
        }
        // impact
        int k = f - hit; if (k < 0) return;
        _m = MB; var c = Foe;
        if (k <= 1) Flash(c, 62);
        if (k <= 4) { Star(c, 96, 52, .3f, C(20, 6, 6, 235)); Star(c, 90, 48, .3f, C(255, 225, 140)); Star(c, 52, 30, .3f, C(255, 252, 235)); }
        if (k <= 6) Ring(new Vector2(c.X, c.Y + 36), Lerp(20, 80, EaseOut(k / 6f)), 3, C(255, 245, 220));
        if (k <= 11) Ring(new Vector2(c.X + 4, c.Y + 36), Lerp(18, 118, EaseOut(k / 11f)), Lerp(7, 2, k / 11f), C(217, 56, 30, 230));
        Shards(c, k, 12, 70, 7);
        Embers(c, k, 22, 10, 70, 9);
    }

    // ------------------------------------------------------------------ FLAME SHIELD
    private void DrawFlameShield(int f)
    {
        const int ch = 12;
        if (f < ch) { Gather(Hero + new Vector2(18, -4), f, f / (float)ch, 16, 60, 28); return; }
        int k = f - ch; var c = Hero + new Vector2(20, -4);
        if (k <= 1) Flash(c, 52, false);
        (int life, Color col, float th, float off)[] layers =
        {
            (22, C(217, 56, 30), 11, 0), (17, C(255, 150, 45), 8, 3), (11, C(255, 235, 190), 4, 5)
        };
        const float R = 58;
        foreach (var l in layers)
        {
            if (k > l.life) continue;
            var col = l.col; if (k >= l.life - 3) col.A = .6f;
            Crescent(new Vector2(c.X - 6, c.Y), R + l.off, l.th + 3, -1.25f, 1.55f, C(20, 6, 6, 220));
            Crescent(new Vector2(c.X - 6, c.Y), R + l.off, l.th, -1.25f, 1.55f, col);
        }
        Glow(new Vector2(c.X + 6, c.Y), 40, C(217, 56, 30, 150));
        Embers(new Vector2(c.X + 20, c.Y + 20), k, 22, 10, 60, 6);
    }

    // ------------------------------------------------------------------ BURN TICK (on target)
    private void DrawBurnTick(int f)
    {
        var c = new Vector2(Foe.X, Foe.Y + 40);
        Glow(new Vector2(c.X, c.Y - 30), 46, C(217, 56, 30, 150));
        for (int pass = 0; pass < 2; pass++)
            for (int i = 0; i < 7; i++)
            {
                int life = 9 + (i * 4) % 7; float ph = ((f + i * 3) % life) / (float)life;
                float x = c.X - 20 + i * 7 + Mathf.Sin(f * .6f + i) * 3, y = c.Y - 8 - 70 * ph * (.7f + .1f * (i % 3));
                float sz = Lerp(11, 2, ph), a = -Mathf.Pi / 2 + .15f * Mathf.Sin(i + f * .3f);
                var p = new Vector2(x, y);
                if (pass == 0) Teardrop(p, sz * 1.3f, sz * 3.2f, a, C(20, 6, 6, 190), 1, i);
                else
                {
                    Teardrop(p, sz, sz * 3f, a, C(240, 110, 30), 1, i);
                    Teardrop(p, sz * .6f, sz * 1.8f, a, C(255, 205, 100), 1, i + 9);
                    Teardrop(p, sz * .28f, sz * .8f, a, C(255, 252, 232), .5f, i + 3);
                }
            }
        int k = f - 2;
        if (k >= 0 && k <= 1) Flash(new Vector2(Foe.X, Foe.Y - 5), 34, false);
        if (k >= 0 && k <= 5) Star(new Vector2(Foe.X + 4, Foe.Y - 8), 52, 28, .2f, C(255, 214, 120));
    }

    // ------------------------------------------------------------------ FLIGHT GAIN (hit frame 10)
    private void DrawFlightGain(int f)
    {
        var root = new Vector2(Hero.X, Hero.Y - 12); const int ch = 10;
        if (f < ch) { Gather(root, f, f / (float)ch, 16, 70, 10); return; }
        int k = f - ch;
        if (k <= 1) Flash(root, 40, false);
        (int life, Color col, float spr, float ln)[] spec =
        {
            (21, C(217, 56, 30), 1f, 74), (15, C(240, 120, 30), .9f, 64), (9, C(255, 205, 100), .8f, 50), (5, C(255, 250, 232), .6f, 34)
        };
        foreach (var s in spec)
        {
            if (k > s.life) continue;
            Wing(root, 1, s.ln + 5, C(20, 6, 6, 210), .05f); Wing(root, -1, s.ln + 5, C(20, 6, 6, 210), -.05f);
            var col = s.col; if (k >= s.life - 2) col.A = .55f;
            Wing(root, 1, s.ln, col, .02f); Wing(root, -1, s.ln * .93f, col, -.04f);
        }
        if (k < 18) Glow(new Vector2(root.X, root.Y - 30), 60, C(217, 56, 30, 140));
        for (int i = 0; i < 12; i++)
        {
            if (k > 22 - i) continue;
            float p = k / 22f;
            Ember(new Vector2(root.X + (i - 6) * 14 + Mathf.Sin(k * .4f + i) * 4, root.Y - 30 + 80 * EaseIn(p) + (i % 3) * 7), Lerp(2.6f, .5f, p), C(255, 175, 70));
        }
    }

    // ------------------------------------------------------------------ FLIGHT ABSORB (hit frame 4)
    private void DrawFlightAbsorb(int f)
    {
        int k = f - 4; var root = new Vector2(Hero.X, Hero.Y - 12);
        if (k < 0) return;
        if (k <= 1) Flash(new Vector2(Hero.X + 22, Hero.Y), 40, false);
        (int life, Color col, float th)[] ls = { (11, C(217, 56, 30), 10), (8, C(255, 150, 45), 7), (5, C(255, 240, 200), 3) };
        foreach (var l in ls)
        {
            if (k > l.life) continue;
            Crescent(new Vector2(Hero.X + 4, Hero.Y - 6), 46, l.th + 3, -1.1f, 1.3f, C(20, 6, 6, 220));
            Crescent(new Vector2(Hero.X + 4, Hero.Y - 6), 46, l.th, -1.1f, 1.3f, l.col);
        }
        if (k <= 5) Star(new Vector2(Hero.X + 30, Hero.Y - 6), 40, 22, .4f, C(255, 225, 140));
        if (k <= 12)
        {
            float p = Clamp(k / 12f);
            var x = new Vector2(root.X - 6 - 26 * p, root.Y - 10 - 30 * EaseOut(p));
            Teardrop(x, 5, 24 * (1 - p), -2.2f + p, C(20, 6, 6, 200), 1, 2);
            Teardrop(x, 4, 20 * (1 - p), -2.2f + p, C(255, 190, 80, (int)(255 * (1 - p * .5f))), 1, 3);
        }
    }

    // ------------------------------------------------------------------ TALON DASH (hit frame 7)
    private void DrawTalonDash(int f)
    {
        int k = f - 7; var c = new Vector2(Foe.X, Foe.Y - 5);
        // afterimages of the dash, each with its own life
        for (int g = 0; g < 4; g++)
        {
            if (f < 3 || f > 4 + 4 + g * 2) continue;
            float x = Lerp(Hero.X, Foe.X - 40, (g + 1) / 5f);
            Poly(new[] { new Vector2(x - 20, Hero.Y - 42), new Vector2(x + 20, Hero.Y - 42), new Vector2(x + 20, Hero.Y + 50), new Vector2(x - 20, Hero.Y + 50) }, C(160, 70, 40, 90 - g * 15));
        }
        if (k < 0 || k > 8) return;
        if (k <= 1) Flash(c, 50, false);
        (int life, Color col, float th)[] ls = { (8, C(217, 56, 30), 15), (6, C(255, 150, 45), 11), (3, C(255, 245, 215), 5) };
        foreach (var l in ls)
        {
            if (k > l.life) continue;
            for (int j = 0; j < 3; j++)
            {
                float off = (j - 1) * 17;
                var cc = new Vector2(c.X - 10 + off * .3f, c.Y + off);
                Crescent(cc, 60 + j * 4, l.th + 3, -2.3f + j * .08f, -.2f + j * .1f, C(20, 6, 6, 220), .15f);
                Crescent(cc, 60 + j * 4, l.th, -2.3f + j * .08f, -.2f + j * .1f, l.col, .15f);
            }
        }
        if (k <= 4) Star(c, 70, 38, .35f, C(255, 225, 140));
        for (int i = 0; i < 8; i++)
        {
            int life = 5 + (i * 3) % 5; if (k > life) continue;
            float a = -1.2f + i * .45f, p = EaseOut(k / (float)life), dist = Lerp(10, 60 + i * 6, p);
            Shard(new Vector2(c.X + Mathf.Cos(a) * dist, c.Y + Mathf.Sin(a) * dist), a, Lerp(5, 1.5f, k / (float)life), C(255, 170, 50));
        }
    }

    // ------------------------------------------------------------------ black-and-white impact frame (strong skills only)
    private void ImpactFrame(Vector2 foeGlobal, int seed)
    {
        // full-screen white page + black wedges aimed at the hit + hatching + black silhouettes with white rims
        var vp = GetViewportRect().Size; var c = foeGlobal; var rnd = new Random(seed);
        DrawRect(new Rect2(-200, -200, vp.X + 400, vp.Y + 400), C(255, 255, 255));
        int n = 46;
        for (int i = 0; i < n; i++)
        {
            float a = i * Mathf.Tau / n + (float)(rnd.NextDouble() - .5) * .1f, w = (float)(.02 + rnd.NextDouble() * .05);
            float r0 = (float)(34 + rnd.NextDouble() * 36) * U, r1 = Mathf.Max(vp.X, vp.Y) * 1.2f;
            DrawColoredPolygon(new[]
            {
                new Vector2(c.X + Mathf.Cos(a - w) * r1, c.Y + Mathf.Sin(a - w) * r1),
                new Vector2(c.X + Mathf.Cos(a) * r0, c.Y + Mathf.Sin(a) * r0),
                new Vector2(c.X + Mathf.Cos(a + w) * r1, c.Y + Mathf.Sin(a + w) * r1)
            }, C(0, 0, 0));
        }
        for (float y = 0; y < vp.Y * .12f; y += 14) { DrawLine(new Vector2(0, y), new Vector2(vp.X, y + 30), C(0, 0, 0), 4); DrawLine(new Vector2(0, vp.Y - y), new Vector2(vp.X, vp.Y - y - 30), C(0, 0, 0), 4); }
        DrawCircle(c, 46 * U, C(255, 255, 255));
        foreach (var p in new[] { _a, _b })
        {
            var rr = new Rect2(p.X - 70, p.Y - 150, 140, 300);
            DrawRect(rr.Grow(8), C(255, 255, 255)); DrawRect(rr, C(0, 0, 0));
        }
        DrawCircle(c, 16 * U, C(255, 255, 255));
    }

    // ------------------------------------------------------------------ DETONATE (hit frame 18, impact frame 18-19)
    private void DrawDetonate(int f)
    {
        const int hit = 18; int k = f - hit; var c = new Vector2(Foe.X, Foe.Y - 5);
        if (f < hit)
        {
            float t = f / (float)hit;
            Gather(c, f, t, 18, 80, 6, 9);
            float r = Lerp(6, 26, EaseOut(t)) * (1 + .08f * Mathf.Sin(f * 1.7f));
            Glow(c, r * 1.9f, C(217, 56, 30, 210));
            Circ(c, r, C(240, 110, 30)); Circ(c, r * .7f, C(255, 195, 80)); Circ(c, r * .38f, C(255, 250, 228));
            return;
        }
        if (k <= 1) { ImpactFrame(_b, 1); return; }
        if (k == 2) Flash(c, 92);
        if (k <= 5) { Star(c, 132, 70, .25f, C(20, 6, 6, 235)); Star(c, 124, 66, .25f, C(255, 225, 140)); Star(c, 74, 42, .25f, C(255, 252, 235)); }
        if (k <= 8) Ring(new Vector2(c.X, c.Y + 42), Lerp(26, 120, EaseOut(k / 8f)), 4, C(255, 245, 220));
        if (k <= 14) Ring(new Vector2(c.X + 5, c.Y + 42), Lerp(22, 168, EaseOut(k / 14f)), Lerp(9, 2, k / 14f), C(217, 56, 30, 235));
        if (k <= 10)
        {
            float p = EaseOut(Clamp(k / 4f));
            for (int pass = 0; pass < 2; pass++)
                for (int i = 0; i < 5; i++)
                {
                    float x = c.X + (i - 2) * 11 + Mathf.Sin(i * 2) * 4, ln = (90 + (i % 3) * 25) * p * (1 - Clamp((k - 4) / 6f) * .6f);
                    var b = new Vector2(x, c.Y + 46 - ln * .3f);
                    if (pass == 0) Teardrop(b, 10, ln, -Mathf.Pi / 2, C(20, 6, 6, 210), 1, i);
                    else
                    {
                        Teardrop(b, 8, ln * .95f, -Mathf.Pi / 2, C(240, 110, 30), 1, i);
                        Teardrop(b, 4.5f, ln * .6f, -Mathf.Pi / 2, C(255, 210, 110), 1, i + 5);
                        Teardrop(b, 2, ln * .3f, -Mathf.Pi / 2, C(255, 252, 232), .5f, i + 9);
                    }
                }
        }
        Shards(c, k, 18, 90, 9);
        Embers(c, k, 25, 14, 90, 10);
    }

    // ------------------------------------------------------------------ DIVE (hit frame 9, impact frame 9-10)
    private void DrawDive(int f)
    {
        const int hit = 9; int k = f - hit; var c = new Vector2(Foe.X, Foe.Y - 5);
        if (f < hit)
        {
            if (f >= 3)
            {
                float t = (f - 3) / (float)(hit - 3);
                var from = new Vector2(150, 10);
                var pos = new Vector2(Lerp(from.X, c.X, EaseIn(t)), Lerp(from.Y, c.Y, EaseIn(t)));
                float ang = (c - from).Angle();
                Teardrop(pos, 22, 170, ang, C(20, 6, 6, 210), 1, 1);
                Glow(pos, 26, C(217, 56, 30, 215));
                Teardrop(pos, 20, 150, ang, C(240, 120, 30), 1, 2);
                Teardrop(pos, 13, 100, ang, C(255, 200, 90), 1, 3);
                Teardrop(pos, 6, 50, ang, C(255, 252, 232), .5f, 4);
            }
            else Gather(Hero + new Vector2(0, -10), f, 1f, 10, 46, 8, 5);
            return;
        }
        if (k <= 1) { ImpactFrame(_b, 2); return; }
        if (k == 2) Flash(c, 70);
        if (k <= 5) { Star(c, 100, 54, .6f, C(20, 6, 6, 235)); Star(c, 94, 50, .6f, C(255, 225, 140)); Star(c, 54, 30, .6f, C(255, 252, 235)); }
        if (k <= 9)
        {
            var rnd = new Random(3);
            for (int i = 0; i < 6; i++)
            {
                float a = Mathf.Pi * (.1f + i * .16f), x = c.X, y = c.Y + 44;
                var pts = new List<Vector2> { _m(new Vector2(x, y)) };
                for (int s = 0; s < 5; s++)
                {
                    a += (float)(rnd.NextDouble() * .7 - .35);
                    x += Mathf.Cos(a) * 17 * EaseOut(Clamp(k / 3f)) * (i % 2 == 1 ? 1 : 1.2f); y += Mathf.Abs(Mathf.Sin(a)) * 5;
                    pts.Add(_m(new Vector2(x, y)));
                }
                DrawPolyline(pts.ToArray(), C(20, 6, 6, 235), 5 * U); DrawPolyline(pts.ToArray(), C(255, 238, 205), 2 * U);
            }
        }
        if (k <= 7) Ring(new Vector2(c.X, c.Y + 42), Lerp(20, 90, EaseOut(k / 7f)), 3, C(255, 245, 220));
        if (k <= 12) Ring(new Vector2(c.X + 4, c.Y + 42), Lerp(18, 130, EaseOut(k / 12f)), Lerp(7, 2, k / 12f), C(217, 56, 30, 230));
        Embers(c, k, 17, 10, 60, 11);
    }
}
