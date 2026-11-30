using Godot;
using V = Godot.Vector2;

namespace RedHawkMod.RedHawkModCode.Vfx;

/// <summary>
/// One effect per card: a 1:1 port of tools/vfx_cards.py (see tools/out/cards/index.html for the approved previews).
/// Each frame is drawn in four passes like the preview's layers: DARK copies, GLOW, BRIGHT strokes, TOP flashes.
/// Preview space: HERO=(110,175), FOE=(330,175), PALM=(110,190), ALLY=(40,182). Points are mapped with a blend:
/// the hero side follows the hero (and the live palm for shots), the foe side follows the target.
/// </summary>
public partial class RedHawkVfx
{
    private const int PD = 0, PG = 1, PB = 2, PT = 3;
    private static readonly V Ally = new(40, 182), HitP = new(330 - 14, 175 - 5);
    private static readonly Color Dk = C(20, 6, 6), Rd = C(217, 56, 30), Or = C(240, 115, 30), Gd = C(255, 200, 90), Wh = C(255, 250, 232), Steel = C(215, 220, 235);
    private const int CR = VfxTiming.CardRelease;
    private int _pass, _impactSeed = -1;
    private bool _whiteout;
    private string _variant = "";

    private static Color A(Color c, float a) { c.A = Mathf.Clamp(a, 0f, 1f); return c; }
    private static int Mod(int a, int m) => ((a % m) + m) % m;

    // hero side -> _a, foe side -> _b, smooth blend between (x 150..290)
    private V MX(V p)
    {
        float w = Clamp((p.X - 150f) / 140f);
        return MA(p) * (1 - w) + MB(p) * w;
    }

    // ally side -> _b (the ally creature), hero side -> _a
    private V MT(V p)
    {
        if (_solo) return MA(p);
        float w = Clamp((p.X - 55f) / 40f);
        return (_b + (p - Ally) * U) * (1 - w) + MA(p) * w;
    }

    private void DrawCard(int f)
    {
        _variant = VfxTiming.Of(_kind).Variant;
        var fam = VfxTiming.Of(_kind).Family;
        _m = fam == VfxFamily.Team || _kind == VfxKind.CoverFire ? MT : MX;
        _impactSeed = -1; _whiteout = false;
        for (_pass = PD; _pass <= PT; _pass++)
        {
            switch (fam)
            {
                case VfxFamily.Fireball: FFireball(f); break;
                case VfxFamily.Volley: FVolley(f); break;
                case VfxFamily.Beam: FBeam(f); break;
                case VfxFamily.Wave: FWave(f); break;
                case VfxFamily.Counter: FCounter(f); break;
                case VfxFamily.Feathers: FFeather(f); break;
                case VfxFamily.Talon: FTalon(f); break;
                case VfxFamily.Gem: FGem(f); break;
                case VfxFamily.Burst: if (_variant == "sky") FSkyfall(f); else FBurst(f); break;
                case VfxFamily.Shield: FShield(f); break;
                case VfxFamily.Wall: FWall(f); break;
                case VfxFamily.Ring: FRing(f); break;
                case VfxFamily.Focus: FFocus(f); break;
                case VfxFamily.Power: FPower(f); break;
                case VfxFamily.Wings: FWings(f); break;
                case VfxFamily.Scan: FScan(f); break;
                case VfxFamily.Target: FTarget(f); break;
                case VfxFamily.Team: FTeam(f); break;
            }
            if (_impactSeed >= 0 || _whiteout) break;
        }
        if (_impactSeed >= 0) ImpactFrame(_m(HitP), _impactSeed);
        else if (_whiteout) { var vp = GetViewportRect().Size; DrawRect(new Rect2(-200, -200, vp.X + 400, vp.Y + 400), C(255, 248, 230)); }
    }

    // ------------------------------------------------------------------ layered primitives (preview space)
    private Color LayerCol(int layer, Color col) => layer == PG ? A(col, col.A * .45f) : col;

    private void LCirc(int layer, V c, float r, Color col)
    {
        if (_pass != layer || r <= 0) return;
        if (layer == PG) { DrawCircle(_m(c), r * 1.35f * U, A(col, col.A * .18f)); }
        DrawCircle(_m(c), r * U, LayerCol(layer, col));
    }

    private void LPoly(int layer, IList<V> pts, Color col)
    {
        if (_pass != layer || pts.Count < 3) return;
        var arr = new V[pts.Count];
        for (int i = 0; i < arr.Length; i++) arr[i] = _m(pts[i]);
        DrawColoredPolygon(arr, LayerCol(layer, col));
    }

    private void LLine(int layer, IList<V> pts, float w, Color col)
    {
        if (_pass != layer || pts.Count < 2) return;
        var arr = new V[pts.Count];
        for (int i = 0; i < arr.Length; i++) arr[i] = _m(pts[i]);
        DrawPolyline(arr, LayerCol(layer, col), Mathf.Max(1f, w * U), true);
    }

    private static List<V> TearPts(V c, float r, float tail, float ang, float wob, int seed)
    {
        var rnd = new Random(seed * 7919 + 13);
        float Rj() => (float)(rnd.NextDouble() * .6 - .3) * wob;
        var loc = new List<V>(); const int n = 18;
        for (int i = 0; i <= n; i++)
        {
            float a = -Mathf.Pi / 2 + Mathf.Pi * i / n;
            loc.Add(new V(Mathf.Cos(a) * r, Mathf.Sin(a) * r * (1 + .08f * Mathf.Sin(i + seed))));
        }
        foreach (var q in new[] { .2f, .4f, .6f, .8f }) loc.Add(new V(-tail * q, r * Mathf.Pow(1 - q, .8f) * (1 + Rj())));
        loc.Add(new V(-tail, 0));
        foreach (var q in new[] { .8f, .6f, .4f, .2f }) loc.Add(new V(-tail * q, -r * Mathf.Pow(1 - q, .8f) * (1 + Rj())));
        float ca = Mathf.Cos(ang), sa = Mathf.Sin(ang);
        return loc.ConvertAll(p => new V(c.X + p.X * ca - p.Y * sa, c.Y + p.X * sa + p.Y * ca));
    }

    /// <summary>Flame lick / comet: dark copy, glow, orange edge, gold mid, white core.</summary>
    private void Flame(V c, float r, float tail, float ang, int seed = 0, float a = 1f, bool hot = true)
    {
        if (r <= 0 || tail <= 0) return;
        LPoly(PD, TearPts(c, r * 1.3f, tail * 1.05f, ang, 1, seed), A(Dk, .8f * a));
        LPoly(PG, TearPts(c, r * 1.5f, tail, ang, 1, seed), A(Rd, .8f * a));
        LPoly(PB, TearPts(c, r, tail, ang, 1, seed), A(Or, a));
        LPoly(PB, TearPts(c, r * .6f, tail * .6f, ang, 1, seed + 9), A(Gd, a));
        if (hot) LPoly(PB, TearPts(c, r * .28f, tail * .28f, ang, .5f, seed + 3), A(Wh, a));
    }

    private void Ball(V c, float r, float a = 1f, bool shadow = false)
    {
        LCirc(PD, c, r + 2.5f, A(Dk, .85f * a)); LCirc(PG, c, r * 1.9f, A(Rd, .8f * a));
        if (shadow) { LCirc(PB, c, r, A(Or, a)); LCirc(PB, c, r * .78f, A(C(60, 14, 20), a)); LCirc(PB, c, r * .45f, A(C(8, 2, 6), a)); }
        else { LCirc(PB, c, r, A(Or, a)); LCirc(PB, c, r * .7f, A(Gd, a)); LCirc(PB, c, r * .38f, A(Wh, a)); }
    }

    private void Emb(V p, float rr, float a = 1f, Color? col = null)
    {
        LCirc(PD, p, rr + 1.1f, A(Dk, .66f * a)); LCirc(PB, p, rr, A(col ?? C(255, 175, 70), a));
    }

    private void FlashP(V c, float r) => LCirc(PT, c, r, C(255, 252, 238));

    private void StarP(V c, float ln, float sh, float ang, Color? col = null, bool dark = true, int layer = PB)
    {
        void Pts(float scale, int lay, Color cc)
        {
            for (int i = 0; i < 8; i++)
            {
                float a = ang + i * Mathf.Pi / 4 + (i % 2 == 1 ? .07f : -.05f);
                float L = (i % 2 == 0 ? ln : sh) * (1 + .12f * Mathf.Sin(i * 1.7f)) * scale, w = (i % 2 == 0 ? 5 : 3) * scale;
                LPoly(lay, new[] { new V(c.X + Mathf.Cos(a) * L, c.Y + Mathf.Sin(a) * L), new V(c.X + Mathf.Cos(a + 1.57f) * w, c.Y + Mathf.Sin(a + 1.57f) * w), new V(c.X + Mathf.Cos(a - 1.57f) * w, c.Y + Mathf.Sin(a - 1.57f) * w) }, cc);
            }
        }
        if (dark) Pts(1.08f, PD, A(Dk, .9f));
        Pts(1f, layer, col ?? C(255, 225, 140));
        Pts(.55f, layer, Wh);
    }

    private void RingP(V c, float r, float w, Color col, float squash = .78f, int layer = PB)
    {
        if (_pass != layer) return;
        const int n = 40; var pts = new V[n + 1];
        for (int i = 0; i <= n; i++) { float a = Mathf.Tau * i / n; pts[i] = _m(new V(c.X + Mathf.Cos(a) * r, c.Y + Mathf.Sin(a) * r * squash)); }
        DrawPolyline(pts, LayerCol(layer, col), Mathf.Max(1f, w * U), true);
    }

    private void CrescentP(V c, float r, float thick, float a0, float a1, Color col, float rot = 0f, int layer = PB, float sq = .9f)
    {
        if (_pass != layer) return;
        const int n = 26; var o = new V[n + 1]; var i_ = new V[n + 1];
        for (int i = 0; i <= n; i++)
        {
            float t = i / (float)n, a = Lerp(a0, a1, t) + rot, w = thick * Mathf.Pow(Mathf.Sin(Mathf.Pi * t), .7f) * (1 - .55f * t), rr = r * (1 + .012f * Mathf.Sin(i * 1.3f));
            o[i] = _m(new V(c.X + Mathf.Cos(a) * (rr + w), c.Y + Mathf.Sin(a) * (rr + w) * sq));
            i_[i] = _m(new V(c.X + Mathf.Cos(a) * (rr - w * .3f), c.Y + Mathf.Sin(a) * (rr - w * .3f) * sq));
        }
        var cc = LayerCol(layer, col);
        for (int i = 0; i < n; i++)
        {
            var q = new[] { o[i], o[i + 1], i_[i + 1], i_[i] };
            if (Mathf.Abs((q[2] - q[0]).Cross(q[3] - q[1])) * .5f > .05f) DrawColoredPolygon(q, cc);
        }
    }

    private void ArcLayers(V c, float r, float a0, float a1, int k, int[]? life = null, float[]? thick = null, float rot = 0f, float sq = .9f)
    {
        life ??= new[] { 16, 12, 7 }; thick ??= new[] { 10f, 7f, 3f };
        Color[] cols = { Rd, C(255, 150, 45), C(255, 240, 205) }; float[] off = { 0, 2.5f, 4.5f };
        for (int j = 0; j < 3; j++)
        {
            if (k > life[j] || k < 0) continue;
            float a = k < life[j] - 2 ? 1f : .55f;
            CrescentP(c, r + off[j], thick[j] + 3, a0, a1, A(Dk, .85f), rot, PD, sq);
            CrescentP(c, r + off[j], thick[j], a0, a1, A(cols[j], a), rot, PB, sq);
        }
        if (k >= 0 && k <= life[0]) CrescentP(c, r, thick[0] + 4, a0, a1, A(Rd, .75f), rot, PG, sq);
    }

    private void Bolt(V p0, V p1, float w, float a = 1f)
    {
        var l = new[] { p0, p1 };
        LLine(PD, l, w + 5, A(Dk, .85f * a)); LLine(PG, l, w * 2.2f, A(Rd, .8f * a));
        LLine(PB, l, w, A(Or, a)); LLine(PB, l, w * .55f, A(Gd, a)); LLine(PB, l, Mathf.Max(1, w * .22f), A(Wh, a));
    }

    private void GatherP(V c, int f, float t, int count = 14, float far = 55, float near = 8, int period = 8, float ysq = 1f)
    {
        for (int i = 0; i < count; i++)
        {
            float ph = Mod(f + i * 2, period) / (float)period, a = i * 2.3f, dd = Lerp(far + (i % 3) * 9, near, EaseIn(ph));
            Emb(new V(c.X + Mathf.Cos(a) * dd, c.Y + Mathf.Sin(a) * dd * ysq), Lerp(2.4f, .6f, ph), t);
        }
    }

    private void EmbersP(V c, int k, int life, int count, float rise, float spread, bool fall = false)
    {
        for (int i = 0; i < count; i++)
        {
            if (k > life - i || k < 0) continue;
            float p = k / (float)life, x = c.X + (i - count / 2f) * spread / count * 2 + Mathf.Sin(k * .45f + i) * 5;
            float y = c.Y + (fall ? rise * EaseIn(p) : -rise * EaseOut(p)) - (i % 3) * 7;
            Emb(new V(x, y), Lerp(2.6f, .5f, p));
        }
    }

    private void ShardsP(V c, int k, int n, float reach, float size, int life0 = 7, float s0 = -3f, float ds = .36f)
    {
        for (int i = 0; i < n; i++)
        {
            int life = life0 + (i * 5) % 9;
            if (k > life || k < 0) continue;
            float a = s0 + i * ds + .3f * Mathf.Sin(i * 2), p = EaseOut(k / (float)life), dd = Lerp(8, reach + (i % 5) * 14, p);
            float x = c.X + Mathf.Cos(a) * dd, y = c.Y + Mathf.Sin(a) * dd * .85f + 20 * p * p, sz = Lerp(size, 1.5f, k / (float)life) * (1 + (i % 3) * .35f);
            LPoly(PB, new[] { new V(x + Mathf.Cos(a) * sz * 2.4f, y + Mathf.Sin(a) * sz * 2.4f), new V(x + Mathf.Cos(a + 2.4f) * sz, y + Mathf.Sin(a + 2.4f) * sz), new V(x + Mathf.Cos(a - 2.4f) * sz, y + Mathf.Sin(a - 2.4f) * sz) }, C(255, Mathf.Max(90, 175 - i * 4), 50));
        }
    }

    private void Hit(V c, int k, float big = 1f, int seed = 1)
    {
        if (k < 0) return;
        if (k <= 1) FlashP(c, 46 * big);
        if (k <= 4) StarP(c, 62 * big, 34 * big, .35f + seed * .2f);
        if (k <= 7) RingP(new V(c.X, c.Y + 40), Lerp(20, 90 * big, EaseOut(k / 7f)), 3, C(255, 245, 220));
        if (k <= 11) RingP(new V(c.X + 4, c.Y + 40), Lerp(18, 120 * big, EaseOut(k / 11f)), Lerp(7, 2, k / 11f), A(Rd, .9f), layer: PG);
        ShardsP(c, k, (int)(10 * big), 60 * big, 6 * big);
        EmbersP(new V(c.X, c.Y + 10), k, 16, 9, 60, 50);
    }

    private void Licks(V c, int f, int n = 6, float size = 10, float height = 60, float width = 40, float a = 1f, int seed = 0)
    {
        for (int i = 0; i < n; i++)
        {
            int life = 8 + (i * 5 + seed) % 7; float ph = Mod(f + i * 3 + seed, life) / (float)life;
            float x = c.X - width / 2 + i * width / Mathf.Max(1, n - 1) + Mathf.Sin(f * .6f + i) * 3, y = c.Y - height * ph * (.7f + .1f * (i % 3));
            float sz = Lerp(size, 2, ph);
            Flame(new V(x, y), sz, sz * 3, -Mathf.Pi / 2 + .15f * Mathf.Sin(i + f * .3f), i + seed, a);
        }
    }

    private void Charge(int f, float size = 1f) => ChargeAt(f, size, Palm);
    private void ChargeAt(int f, float size, V c)
    {
        if (f >= CR) return;
        float t = (f + 1) / (float)CR;
        GatherP(c, f, t, 10, 40 * size, 6, 6);
        Ball(c, Lerp(2, 6 * size, t));
    }

    private static V PathP(float t, V p0, V p1, float arc = 0f) =>
        new(Lerp(p0.X, p1.X, t), Lerp(p0.Y, p1.Y, t) - arc * Mathf.Sin(Mathf.Pi * t) * 90);

    private static float Ang(V from, V to) => Mathf.Atan2(to.Y - from.Y, to.X - from.X + 1e-3f);

    private static V[] GemPts(V c, float r, float rot = 0f)
    {
        float[] rad = { 1, .8f, 1.05f, .7f, .95f, .85f }; var o = new V[6];
        for (int i = 0; i < 6; i++) o[i] = new V(c.X + Mathf.Cos(rot + i * Mathf.Pi / 3 + .1f * i) * r * rad[i], c.Y + Mathf.Sin(rot + i * Mathf.Pi / 3 + .1f * i) * r * rad[i] * 1.25f);
        return o;
    }

    private void GemP(V c, float r, float a = 1f, float rot = 0f)
    {
        LPoly(PD, GemPts(c, r + 3, rot), A(Dk, .9f * a)); LCirc(PG, c, r * 1.6f, A(Or, .7f * a));
        LPoly(PB, GemPts(c, r, rot), A(Gd, a)); LPoly(PB, GemPts(new V(c.X - r * .15f, c.Y - r * .2f), r * .55f, rot + .4f), A(Wh, a));
        var pts = GemPts(c, r, rot);
        for (int i = 0; i < 6; i += 2) LLine(PB, new[] { c, pts[i] }, 1.2f, A(Or, a));
    }

    private void WingP(V root, int side, float length, float a = 1f, float rot = 0f, int n = 7, int kShow = 99, int seed = 0)
    {
        var sh = new V(root.X + side * 8, root.Y);
        for (int i = 0; i < Math.Min(n, kShow); i++)
        {
            float ang = -Mathf.Pi / 2 + side * (.25f + 1.15f * (i / 6f)) + rot;
            float ln = length * (1 - .09f * i) * (1 + .1f * Mathf.Sin(i * 2.3f + (side > 0 ? 0 : 1.7f)));
            var tip = new V(sh.X + Mathf.Cos(ang) * ln, sh.Y + Mathf.Sin(ang) * ln);
            Flame(tip, 6 + (6 - i) * .8f, ln * .95f, ang + Mathf.Pi, i + seed + (side > 0 ? 0 : 11), a, i < 3);
        }
    }

    private void Rect(V c, float hw, float hh, Color col, int layer = PB) =>
        LPoly(layer, new[] { new V(c.X - hw, c.Y - hh), new V(c.X + hw, c.Y - hh), new V(c.X + hw, c.Y + hh), new V(c.X - hw, c.Y + hh) }, col);

    // ================================================================== FAMILIES
    private void FFireball(int f)
    {
        float r = 1f; int T = 6; float arc = 0f, big = 1f; bool sh = false, simmer = false, smoke = false, impact = false, split = false;
        switch (_variant)
        {
            case "slow": r = 1.25f; T = 9; simmer = smoke = true; big = r; break;
            case "wrath": r = 1.9f; T = 8; impact = true; big = 1.6f; break;
            case "gather": r = 1.4f; split = simmer = true; big = r; break;
            case "toss": r = .65f; T = 7; arc = .6f; big = .7f; break;
            case "shadow": r = 1.1f; sh = true; big = r; break;
        }
        int hf = CR + T;
        Charge(f, r);
        if (f >= CR && f < hf)
        {
            float t = (f - CR) / (float)T;
            var pos = PathP(arc == 0 ? EaseIn(t) : t, Palm, HitP, arc); var prev = PathP(Mathf.Max(0, t - .1f), Palm, HitP, arc);
            float ang = t > 0 ? Ang(prev, pos) : -.08f;
            if (f == CR) FlashP(Palm, 16 * r);
            Flame(pos, 9 * r, 70 * r, ang, 2);
            if (sh) Ball(pos, 9 * r, 1, true);
            if (simmer) for (int j = 0; j < 2; j++) RingP(pos, Lerp(34, 14, t) + j * 8, 2, A(Gd, .9f));
            if (smoke) for (int j = 0; j < 4; j++) Emb(new V(pos.X - 18 - j * 14, pos.Y + Mathf.Sin(f + j) * 4), 3 - j * .5f, .6f, C(120, 90, 80));
        }
        int k = f - hf; if (k < 0) return;
        if (impact && k <= 1) { _impactSeed = 3; return; }
        Hit(HitP, k, big, 2);
        if (sh && k <= 10)
            for (int j = 0; j < 5; j++)
            {
                float a = -2.6f + j * 1.1f, ln = 50 * EaseOut(Clamp(k / 3f)) * (1 - k / 12f);
                LLine(PD, new[] { HitP, new V(HitP.X + Mathf.Cos(a) * ln, HitP.Y + Mathf.Sin(a) * ln) }, 7, C(10, 2, 8, 242));
            }
        if (split && k >= 2 && k <= 10)
        {
            float t2 = (k - 2) / 8f; int j = 0;
            foreach (var dy in new[] { -60f, 55f }) Flame(new V(HitP.X + 70 * t2, HitP.Y + dy * t2), 6, 40, Mathf.Atan2(dy, 70), j++);
        }
    }

    private void FVolley(int f)
    {
        int n = 1, gap = 2, T = 5; float sz = .5f, arc = 0, scatter = 1; bool orbit = false, wild = false;
        switch (_variant)
        {
            case "spark": n = 4; sz = .45f; break;
            case "orbs": n = 3; sz = .75f; gap = 3; orbit = true; arc = .25f; break;
            case "wild": n = 1; sz = 1f; wild = true; scatter = 0; break;
        }
        if (orbit && f < CR)
            for (int j = 0; j < n; j++) { float a = f * .9f + j * Mathf.Tau / n; Ball(new V(Palm.X + Mathf.Cos(a) * 16, Palm.Y + Mathf.Sin(a) * 10), 4.5f * sz / .7f); }
        else Charge(f, sz + .3f);
        int last = 0;
        for (int j = 0; j < n; j++)
        {
            int f0 = CR + j * gap; float t = (f - f0) / (float)T;
            var tgt = new V(HitP.X + ((j * 37) % 30 - 15) * scatter, HitP.Y + ((j * 23) % 40 - 20) * scatter);
            float aj = arc * (1 + (j % 3) * .3f);
            if (t >= 0 && t < 1)
            {
                var pos = PathP(t, Palm, tgt, aj); var prev = PathP(Mathf.Max(0, t - .12f), Palm, tgt, aj);
                if (f == f0) FlashP(Palm, 9);
                Flame(pos, 8 * sz, 55 * sz, Ang(prev, pos), j);
            }
            int k = f - f0 - T;
            if (k >= 0 && k <= 6)
            {
                if (k <= 1) FlashP(tgt, 22 * sz + 8);
                StarP(tgt, 36 * sz + 16, 20 * sz + 9, j * .7f);
                ShardsP(tgt, k, 4, 30, 4);
            }
            last = f0 + T;
        }
        if (wild)
        {
            int k = f - last;
            if (k >= 1 && k <= 10)
            {
                float t2 = (k - 1) / 9f; int j = 0;
                foreach (var dy in new[] { -70f, 60f }) Flame(new V(HitP.X + 50 * t2 + 10, HitP.Y + dy * t2), 7, 46, Mathf.Atan2(dy, 50), 4 + j++);
            }
        }
        EmbersP(new V(HitP.X, HitP.Y + 20), f - last, 16, 8, 55, 60);
    }

    private void FBeam(int f)
    {
        Charge(f, .8f);
        int k = f - CR;
        if (_variant == "tracer")
        {
            var stop = new V(Palm.X + 80, Palm.Y - 12);
            for (int j = 0; j < 4; j++)
            {
                int kk = k - j * 2;
                if (kk >= 0 && kk <= 2)
                {
                    float t = kk / 2f; Bolt(PathP(Mathf.Max(0, t - .4f), Palm, stop), PathP(t, Palm, new V(stop.X, stop.Y + (j - 1.5f) * 9)), 4);
                }
            }
            if (k >= 2)
                for (int j = 0; j < 4; j++)
                {
                    int lf = 14 + j * 3;
                    if (k - 2 - j * 2 < 0 || k > lf) continue;
                    Flame(new V(stop.X + Mathf.Sin(j * 2) * 4, stop.Y + (j - 1.5f) * 9), 5, 14, -Mathf.Pi / 2 + .2f * j, j, k < lf - 2 ? 1 : .5f);
                }
            return;
        }
        const int Lf = 10;
        if (k >= 0 && k <= Lf)
        {
            float w = 9 * (1 + .18f * Mathf.Sin(k * 2.1f)) * (k < Lf - 2 ? 1 : .5f);
            var mid = new V[5];
            for (int q = 0; q < 5; q++) { float qq = q / 4f; mid[q] = new V(Lerp(Palm.X, HitP.X, qq), Lerp(Palm.Y, HitP.Y, qq) + Mathf.Sin(qq * 9 + k) * 2); }
            LLine(PD, mid, w + 6, A(Dk, .85f)); LLine(PG, mid, w * 2.6f, A(Rd, .85f));
            LLine(PB, mid, w, Or); LLine(PB, mid, w * .55f, Gd);
            if (k < Lf - 3) LLine(PB, mid, w * .22f, Wh);
            if (k <= 1) { FlashP(Palm, 18); FlashP(HitP, 30); }
            StarP(HitP, 44 + 6 * Mathf.Sin(k * 3), 24, k * .4f);
            ShardsP(HitP, k % 6, 4, 34, 4);
        }
        EmbersP(HitP, k - Lf, 14, 8, 50, 50);
    }

    private void FWave(int f)
    {
        Charge(f, .7f);
        int k = f - CR, T = _variant == "rise" ? 7 : 6; float rise = _variant == "rise" ? 1 : 0, R0 = _variant switch { "rise" => 44, "press" => 34, _ => 38 };
        if (k >= 0 && k < T)
        {
            float t = EaseOut(k / (float)T);
            var c = new V(Lerp(Palm.X - 30, HitP.X - 40, t), Lerp(Palm.Y - 10, HitP.Y - rise * 40, t) - rise * Mathf.Sin(Mathf.Pi * t) * 30);
            float R = R0 * (1 + rise * .6f * t);
            if (_variant == "press")
                for (int j = 0; j < 3; j++) ArcLayers(new V(c.X + j * 9 * (1 - t), c.Y), R - j * 6, -1f, 1f, 0, new[] { 9, 9, 9 }, new[] { 4f, 3f, 1.5f });
            else ArcLayers(c, R, -1.15f, 1.25f, 0, rot: -.2f * rise);
            EmbersP(new V(c.X - 20, c.Y + 10), k, T + 3, 6, 30, 40);
        }
        int kh = k - T; if (kh < 0) return;
        if (kh <= 1) FlashP(HitP, 50);
        if (kh <= 6) ArcLayers(new V(HitP.X - 10, HitP.Y), 44 + kh * 7, -1.3f, 1.3f, kh, new[] { 6, 4, 2 }, rot: -.2f * rise);
        ShardsP(HitP, kh, 12, 70, 5, s0: -1.6f, ds: .27f); EmbersP(HitP, kh, 16, 10, 60, 70);
    }

    private void FCounter(int f)
    {
        string v = _variant;
        if (v == "returned")
        {
            if (f < CR) { var c = PathP(f / (float)CR, new V(330 - 30, 175 - 10), Palm); LCirc(PD, c, 9, A(Dk, .8f)); LCirc(PB, c, 7, Steel); LCirc(PB, c, 3, Wh); }
            else if (f == CR) { FlashP(Palm, 26); StarP(Palm, 36, 20, .3f); }
        }
        else if (v == "banked")
        {
            if (f < CR)
            {
                GatherP(Palm, f, 1, 8, 30, 8, 5);
                float w = Mathf.Abs(Mathf.Cos(f * 1.3f)) * 9 + 2;
                var pts = new V[16]; for (int i = 0; i < 16; i++) { float a = Mathf.Tau * i / 16; pts[i] = new V(Palm.X + Mathf.Cos(a) * w, Palm.Y + Mathf.Sin(a) * 9); }
                LPoly(PB, pts, Gd); RingP(Palm, 9, 1.5f, Or, w / 9f);
            }
        }
        else
        {
            if (f < CR)
            {
                float t = f / (float)CR, x0 = 330 - 30, x1 = Lerp(x0, Palm.X + 30, EaseIn(t));
                var l = new[] { new V(x0, Palm.Y - 8), new V(x1, Palm.Y - 10) };
                LLine(PD, l, 9, A(Dk, .9f)); LLine(PB, l, 4, Steel);
            }
            else if (f <= CR + 1) { var p = new V(Palm.X + 26, Palm.Y - 8); FlashP(p, 30); StarP(p, 48, 26, .2f); }
        }
        if (v == "searing" && f >= CR) ArcLayers(new V(110 + 18, 175 - 4), 54, -1.2f, 1.4f, f - CR, new[] { 18, 14, 8 });
        const int T = 5; int k = f - CR;
        if (k >= 0 && k < T)
        {
            float t = EaseIn(k / (float)T); var pos = PathP(t, Palm, HitP, v == "banked" ? .15f : 0);
            if (v == "banked") { Ball(pos, 8); RingP(pos, 13, 2.5f, Gd); }
            else { Flame(pos, v == "retaliate" ? 12 : 10, 90, Ang(Palm, HitP), 5); if (v == "retaliate") Bolt(Palm, pos, 4, .8f); }
        }
        Hit(HitP, k - T, v == "retaliate" ? 1.1f : .9f, 3);
    }

    private void FFeather(int f)
    {
        int n = _variant == "seven" ? 7 : 1; Charge(f, .6f);
        int k = f - CR; const int T = 5;
        for (int j = 0; j < n; j++)
        {
            float spread = (j - (n - 1) / 2f) * .22f;
            if (k < 0 || k >= T) continue;
            float t = k / (float)T; var mid = new V(Lerp(Palm.X, HitP.X, .5f), Lerp(Palm.Y, HitP.Y, .5f) + spread * 160);
            float x = (1 - t) * (1 - t) * Palm.X + 2 * (1 - t) * t * mid.X + t * t * HitP.X, y = (1 - t) * (1 - t) * Palm.Y + 2 * (1 - t) * t * mid.Y + t * t * HitP.Y;
            float dx = 2 * (1 - t) * (mid.X - Palm.X) + 2 * t * (HitP.X - mid.X), dy = 2 * (1 - t) * (mid.Y - Palm.Y) + 2 * t * (HitP.Y - mid.Y), a = Mathf.Atan2(dy, dx);
            var p = new V(x, y);
            LPoly(PD, TearPts(p, 5, 44, a, 1, j), A(Dk, .85f)); LPoly(PG, TearPts(p, 6, 40, a, 1, j), A(Rd, .8f));
            LPoly(PB, TearPts(p, 3.6f, 40, a, 1.4f, j), Or); LPoly(PB, TearPts(p, 2.2f, 26, a, .5f, j), Gd);
            LLine(PB, new[] { p, new V(x - Mathf.Cos(a) * 30, y - Mathf.Sin(a) * 30) }, 1, Wh);
        }
        int kh = k - T; if (kh < 0) return;
        if (kh <= 1) FlashP(HitP, 22 + n * 4);
        if (kh <= 5) for (int j = 0; j < Math.Min(n, 5); j++) StarP(new V(HitP.X + (j * 13) % 20 - 10, HitP.Y + (j * 17) % 30 - 15), 30 + n * 3, 15, j * .5f);
        for (int j = 0; j < n; j++)
        {
            int lf = 8 + j % 4; if (kh > lf) continue;
            Flame(new V(HitP.X + 6 + (j * 11) % 18, HitP.Y - 14 + (j * 7) % 30), 3, 18, Mathf.Pi + .3f * (j - n / 2f) / n, j, kh < lf - 2 ? 1 : .5f);
        }
    }

    private void FTalon(int f)
    {
        string v = _variant; int hitf = v switch { "swoop" => 8, "flurry" => 6, "scan" => 8, "moment" => 10, _ => 7 };
        var c = HitP; int k = f - hitf; var hero = new V(110, 175);
        if (f >= 4 && f <= hitf + 4)
            for (int g = 0; g < 4; g++)
            {
                if (f > 4 + 4 + g * 2) continue;
                float t = (g + 1) / 5f, x = Lerp(hero.X, 330 - 40, t), y = hero.Y - (v == "swoop" ? Mathf.Sin(Mathf.Pi * t) * 70 : 0);
                Rect(new V(x, y + 4), 20, 44, C(200, 90, 40, (int)(255 * (.35f - g * .06f))), PG);
            }
        if (v == "scan" && f < hitf)
        {
            float r = Lerp(60, 26, EaseOut(f / (float)hitf)); RingP(c, r, 2, Gd, 1);
            for (int q = 0; q < 4; q++) { float a = q * Mathf.Pi / 2 + .3f; LLine(PB, new[] { new V(c.X + Mathf.Cos(a) * (r - 8), c.Y + Mathf.Sin(a) * (r - 8)), new V(c.X + Mathf.Cos(a) * (r + 10), c.Y + Mathf.Sin(a) * (r + 10)) }, 2, Wh); }
        }
        if (v == "moment" && f >= 4 && f < hitf)
        {
            EmbersP(c, 2, 30, 6, 4, 60);
            if (f == hitf - 2) StarP(new V(c.X - 10, c.Y - 30), 22, 10, .8f, dark: false);
        }
        if (k < 0) return;
        if (v == "moment" && k <= 1) { _impactSeed = 5; return; }
        if (k <= 1) FlashP(c, 46);
        (int k0, int nclaw, float rot)[] sets = v switch
        {
            "swoop" => new[] { (0, 3, 1.25f) },
            "flurry" => new[] { (0, 2, 0f), (3, 2, .7f), (6, 3, -.5f) },
            "scan" => new[] { (0, 1, .35f) },
            "moment" => new[] { (0, 2, .8f), (0, 2, -.8f) },
            _ => new[] { (0, 3, 0f) }
        };
        foreach (var (k0, nclaw, rot) in sets)
        {
            int kk = k - k0; if (kk < 0) continue;
            if (kk <= 1 && k0 > 0) FlashP(c, 30);
            for (int j = 0; j < nclaw; j++)
            {
                float off = (j - (nclaw - 1) / 2f) * 17;
                if (v == "scan") { Bolt(new V(c.X - 70, c.Y + 6), new V(c.X + 70, c.Y - 6), Lerp(9, 2, Clamp(kk / 8f)), kk < 6 ? 1 : .5f); continue; }
                ArcLayers(new V(c.X - 10 + off * .3f, c.Y + off), 58 + j * 4, -2.3f + j * .08f, -.2f + j * .1f, kk, new[] { 8, 6, 3 }, new[] { 13f, 9f, 4f }, .15f + rot);
            }
            if (kk <= 4) StarP(c, 64, 34, .35f + rot);
        }
        ShardsP(c, k, 9, 60, 5, s0: -1.2f, ds: .45f); EmbersP(c, k, 16, 8, 50, 50);
    }

    private void FGem(int f)
    {
        string v = _variant; int kh;
        if (v == "sunpo")
        {
            var c = new V(116, 175 - 78);
            if (f <= 1) FlashP(c, 30);
            GemP(c, 13, f < 20 ? 1 : .5f, f * .05f);
            if (f <= 22)
                for (int j = 0; j < 8; j++)
                {
                    float ph = Mod(f + j * 3, 9) / 9f;
                    Emb(new V(Lerp(c.X + Mathf.Sin(j) * 12, 114, EaseIn(ph)), Lerp(c.Y + 10, 165, EaseIn(ph))), Lerp(2.6f, 1, ph), 1, C(255, 230, 150));
                }
            if (f >= 10 && f <= 12) FlashP(new V(114, 165), 18);
            return;
        }
        if (v == "smash")
        {
            if (f < CR) GemP(Palm, Lerp(4, 9, f / (float)CR), 1, f * .3f);
            const int T = 5; int k = f - CR;
            if (k >= 0 && k < T) { var pos = PathP(EaseIn(k / (float)T), Palm, HitP); GemP(pos, 10, 1, k * .5f); Flame(new V(pos.X - 4, pos.Y), 6, 50, -.05f, 1); }
            kh = k - T;
        }
        else if (v == "crack")
        {
            kh = f - 12;
            if (f < 12)
            {
                GemP(HitP, 20, 1, .2f);
                var rnd = new Random(4); int n = (int)(6 * Clamp((f - 3) / 7f));
                for (int j = 0; j < n; j++)
                {
                    float a = j * 1.1f + .4f, x = HitP.X, y = HitP.Y; var pts = new List<V> { HitP };
                    for (int s = 0; s < 3; s++) { a += (float)(rnd.NextDouble() - .5); x += Mathf.Cos(a) * 9; y += Mathf.Sin(a) * 9; pts.Add(new V(x, y)); }
                    LLine(PT, pts, 2, Dk);
                }
            }
        }
        else
        {
            kh = f - 10;
            if (f < 10) { float t = EaseIn(f / 10f); var c = new V(HitP.X, Lerp(-20, HitP.Y, t)); GemP(c, 24, 1, .15f); Flame(new V(c.X, c.Y - 10), 14, 110, Mathf.Pi / 2, 2); }
            if (kh >= 0 && kh <= 1) { _impactSeed = 7; return; }
        }
        if (kh < 0) return;
        float big = v switch { "smash" => .9f, "crack" => 1f, _ => 1.4f };
        if (kh <= 1) FlashP(HitP, 40 * big);
        for (int j = 0; j < 8 + (int)(6 * big); j++)
        {
            int lf = 8 + j % 6; if (kh > lf) continue;
            float a = j * .8f + .3f, dd = Lerp(6, 50 + (j % 4) * 18, EaseOut(kh / (float)lf)) * big;
            GemP(new V(HitP.X + Mathf.Cos(a) * dd, HitP.Y + Mathf.Sin(a) * dd * .9f + 10 * Mathf.Pow(kh / (float)lf, 2)), Lerp(5, 2, kh / (float)lf) * big, 1, a + kh * .4f);
        }
        Hit(HitP, kh, big * .8f, 4);
    }

    private void FBurst(int f)
    {
        var c = HitP; bool melt = _variant == "melt"; int hitf = melt ? 14 : 8, k = f - hitf;
        if (f < hitf)
        {
            Licks(new V(c.X, c.Y + 40), f, 7, 9 + f * .5f, 70, 46);
            if (melt)
            {
                for (int j = 0; j < 6; j++)
                {
                    float ph = Mod(f + j * 3, 8) / 8f, x = c.X - 20 + j * 8, y = c.Y + 10 + ph * 40;
                    Flame(new V(x, y), 3.5f, 14, -Mathf.Pi / 2, j); Emb(new V(x, y + 6), 2, 1, C(255, 200, 90));
                }
                LCirc(PG, new V(c.X, c.Y + 50), 34, A(Rd, .8f));
                var pool = new V[16]; for (int i = 0; i < 16; i++) { float a = Mathf.Tau * i / 16; pool[i] = new V(c.X + Mathf.Cos(a) * 34, c.Y + 49 + Mathf.Sin(a) * 5); }
                LPoly(PB, pool, A(Or, .9f));
            }
            return;
        }
        if (!melt)
        {
            (float dx, int k0)[] pil = { (-26, 0), (6, 2), (30, 4) };
            for (int j = 0; j < 3; j++)
            {
                int kk = k - pil[j].k0; if (kk < 0 || kk > 10) continue;
                float pp = EaseOut(Clamp(kk / 3f)) * (1 - Clamp((kk - 4) / 6f) * .6f), ln = (100 + j * 20) * pp;
                if (kk <= 1) FlashP(new V(c.X + pil[j].dx, c.Y + 30), 26);
                Flame(new V(c.X + pil[j].dx, c.Y + 46 - ln * .3f), 10, ln, -Mathf.Pi / 2, j);
            }
            EmbersP(c, k, 24, 12, 90, 90);
            return;
        }
        if (k <= 1) { _impactSeed = 9; return; }
        Hit(c, k - 2, 1.3f, 5);
        for (int j = 0; j < 6; j++)
        {
            int lf = 10 + j; if (k > lf) continue;
            Flame(new V(c.X - 25 + j * 10, c.Y + 46 - 60 * EaseOut(Clamp((k - 2) / 4f))), 9, 80 * (1 - k / (float)lf * .5f), -Mathf.Pi / 2, j);
        }
    }

    private void FSkyfall(int f)
    {
        const int hitf = 11; int k = f - hitf; var c = HitP;
        if (f < 4) GatherP(new V(110, 165), f, 1, 12, 46, 8, 5);
        if (f >= 4 && f < hitf)
        {
            float t = (f - 4) / (float)(hitf - 4);
            (float x0, float dx)[] st = { (120, 0), (90, -18) };
            for (int j = 0; j < 2; j++)
            {
                float x = Lerp(st[j].x0, c.X + st[j].dx, EaseIn(t)), y = Lerp(-40, c.Y, EaseIn(t)), ang = Mathf.Atan2(c.Y + 40, c.X + st[j].dx - st[j].x0);
                Flame(new V(x, y), 22 - j * 8, 220 - j * 60, ang, j);
            }
        }
        if (k < 0) return;
        if (k <= 1) { _impactSeed = 11; return; }
        int kk = k - 2; Hit(c, kk, 1.6f, 6);
        if (kk <= 10)
        {
            var rnd = new Random(3);
            for (int i = 0; i < 8; i++)
            {
                float a = Mathf.Pi * (.05f + i * .12f), x = c.X, y = c.Y + 44; var pts = new List<V> { new(x, y) };
                for (int s = 0; s < 5; s++) { a += (float)(rnd.NextDouble() * .7 - .35); x += Mathf.Cos(a) * 20 * EaseOut(Clamp(kk / 3f)); y += Mathf.Abs(Mathf.Sin(a)) * 5; pts.Add(new V(x, y)); }
                LLine(PD, pts, 5, A(Dk, .9f)); LLine(PB, pts, 2, C(255, 238, 205));
            }
        }
    }

    // ------------------------------------------------------------------ body
    private void FShield(int f)
    {
        string v = _variant; var hero = new V(110, 175); var c = new V(130, 171); const int chs = 6; int k = f - chs;
        if (f < chs) GatherP(c, f, (f + 1) / (float)chs, 12, 50, 26, 6);
        if (k < 0) return;
        if (k <= 1) FlashP(c, 44);
        switch (v)
        {
            case "wing":
                foreach (var (side, dy) in new[] { (1, -14f), (-1, 12f) })
                    for (int j = 0; j < 5; j++)
                    {
                        int lf = 18 - j; if (k > lf) continue;
                        var root = new V(hero.X - 4, hero.Y - 16); var tip = new V(hero.X + 40 + j * 3, hero.Y - 40 + j * 18 + dy * .3f);
                        Flame(tip, 7 - j * .6f, 50, Ang(root, tip), j + (side < 0 ? 9 : 0), k < lf - 2 ? 1 : .5f);
                    }
                break;
            case "breath":
                ArcLayers(new V(c.X - 6, c.Y + 10), 50, -.8f, 1.3f, k, new[] { 20, 15, 9 }, new[] { 8f, 6f, 2.5f });
                for (int j = 0; j < 3; j++) { int kk = k - j * 5; if (kk >= 0 && kk <= 8) CrescentP(new V(hero.X + 24 + kk * 4, hero.Y - 36), 8 + kk, 3, -1, 1, A(C(255, 235, 190), 1 - kk / 9f), sq: 1); }
                break;
            case "still":
                ArcLayers(new V(c.X - 16, c.Y + 22), 64, -.5f, 1f, k, new[] { 22, 17, 11 }, new[] { 9f, 6f, 3f }, sq: .5f);
                Flame(new V(hero.X, hero.Y - 50), 6, 22, -Mathf.Pi / 2 + .05f * Mathf.Sin(f * .4f), 1, k < 18 ? 1 : .5f);
                break;
            case "pyre":
                ArcLayers(new V(c.X - 6, c.Y), 58, -1.25f, 1.55f, k, new[] { 22, 17, 11 });
                Licks(new V(c.X + 40, c.Y + 50), f, 5, 9, 50, 30, k < 18 ? 1 : .5f);
                break;
            case "updraft":
                ArcLayers(new V(c.X - 6, c.Y), 56, -1.1f, 1.3f, k, new[] { 18, 14, 8 });
                if (k < 16)
                    for (int j = 0; j < 3; j++)
                    {
                        var pts = new V[9]; for (int q = 0; q < 9; q++) pts[q] = new V(hero.X - 30 + q * 6 + j * 10, hero.Y + 50 - q * 12 - j * 6 + Mathf.Sin(q + k * .6f + j) * 6);
                        LLine(PB, pts, 2, A(C(255, 235, 200), .9f));
                    }
                EmbersP(new V(hero.X, hero.Y + 40), k, 20, 10, 100, 60);
                break;
            case "scald":
                ArcLayers(new V(c.X - 6, c.Y), 56, -1.25f, 1.4f, k, new[] { 20, 15, 9 });
                for (int j = 0; j < 6; j++)
                {
                    int kk = k - 2 - j; var dst = new V(HitP.X - 8 + j * 3, HitP.Y - 10 + j * 6);
                    if (kk >= 0 && kk <= 7) { var pos = PathP(kk / 7f, new V(c.X + 40, c.Y - 10 + j * 5), dst, .4f); LCirc(PD, pos, 5, A(Dk, .8f)); LCirc(PB, pos, 4, Gd); LCirc(PB, pos, 1.6f, Wh); }
                    if (kk == 8) FlashP(dst, 10);
                }
                break;
        }
        EmbersP(c, k, 22, 8, 60, 60);
    }

    private void FWall(int f)
    {
        string v = _variant; var hero = new V(110, 175); float X = hero.X + 62, by = hero.Y + 50; int k = f - 4;
        if (f < 4) GatherP(new V(X, hero.Y), f, (f + 1) / 4f, 10, 40, 10, 5, 1.6f);
        if (k < 0) return;
        float fade = k < 18 ? 1 : .5f;
        if (k <= 1) FlashP(new V(X, hero.Y), 40);
        switch (v)
        {
            case "screen":
                for (int j = 0; j < 8; j++) Flame(new V(X + Mathf.Sin(j * 1.7f + f * .5f) * 4, hero.Y - 50 + j * 13), 3.5f, 18, -Mathf.Pi / 2 + .3f * Mathf.Sin(f * .4f + j), j, fade);
                break;
            case "wall":
                for (int j = 0; j < 4; j++) { float ln = (110 + (j % 2) * 30) * (1 + .08f * Mathf.Sin(f + j)); Flame(new V(X - 12 + j * 9, by - ln * .9f), 10, ln, -Mathf.Pi / 2 + .05f * (j - 1.5f), j, fade); }
                break;
            case "cinder":
                for (int j = 0; j < 7; j++)
                {
                    var c = new V(X - 22 + j * 8, by - 6 - (j % 3) * 7);
                    LPoly(PD, GemPts(c, 7, j), A(Dk, .9f)); LPoly(PB, GemPts(c, 5.5f, j), A(C(120, 30, 20), fade)); LCirc(PB, c, 2.5f + Mod(f + j, 3) * .5f, A(Gd, fade));
                }
                Licks(new V(X, by - 10), f, 5, 6, 40, 56, fade); LCirc(PG, new V(X, by - 10), 40, A(Rd, .7f * fade));
                break;
            case "net":
                for (int j = 0; j < 5; j++) { float y0 = hero.Y - 60 + j * 26; Bolt(new V(X - 26, y0), new V(X + 26, y0 + 46), 2.5f, fade); Bolt(new V(X + 26, y0), new V(X - 26, y0 + 46), 2.5f, fade); }
                for (int j = 0; j < 6; j++) Flame(new V(X + (j % 2) * 26 - 13, hero.Y - 40 + j * 20), 4, 12, -Mathf.Pi / 2, j, fade);
                break;
            case "sear":
                for (int j = 0; j < 3; j++) { float y = hero.Y - 30 + j * 22; int kk = k - j; if (kk >= 0 && kk <= 16) Bolt(new V(X - 30, y + Mathf.Sin(j) * 4), new V(X + 60 + kk * 2, y - 6), Lerp(6, 2, kk / 16f), kk < 13 ? 1 : .5f); }
                for (int j = 0; j < 5; j++)
                {
                    var pts = new V[10]; for (int q = 0; q < 10; q++) pts[q] = new V(X - 30 + q * 10, hero.Y - 50 + j * 22 + Mathf.Sin(q * 1.4f + f * .8f + j) * 3);
                    LLine(PB, pts, 1, A(C(255, 230, 190), .45f));
                }
                break;
            case "mirror":
                ArcLayers(new V(hero.X + 18, hero.Y - 4), 56, -1.25f, 1.5f, k, new[] { 20, 15, 9 });
                CrescentP(new V(hero.X - 18, hero.Y - 4), 52, 10, Mathf.Pi - 1.4f, Mathf.Pi + 1.25f, A(Dk, .6f), layer: PD);
                CrescentP(new V(hero.X - 18, hero.Y - 4), 52, 6, Mathf.Pi - 1.4f, Mathf.Pi + 1.25f, A(C(255, 220, 170), .45f * fade));
                if (k == 3 || k == 4) FlashP(new V(hero.X, hero.Y - 40), 12);
                break;
            case "fivehours":
                ArcLayers(new V(hero.X + 18, hero.Y - 4), 56, -1.3f, 1.5f, k, new[] { 22, 17, 10 });
                for (int j = 0; j < 5; j++)
                {
                    if (k < j * 2) continue;
                    float a = -1.2f + j * .6f; var pt = new V(hero.X + 18 + Mathf.Cos(a) * 72, hero.Y - 4 + Mathf.Sin(a) * 66);
                    Ball(pt, 4, fade); if (k == j * 2) FlashP(pt, 10);
                }
                break;
            case "cover":
                for (int j = 0; j < 6; j++) { float ln = 90 + (j % 3) * 20; Flame(new V(X - 6 + j * 3, by - ln * .9f), 7, ln, -Mathf.Pi / 2 + .04f * j, j, fade); }
                if (!_solo) ArcLayers(new V(Ally.X + 30, Ally.Y - 6), 42, -1.2f, 1.4f, k, new[] { 20, 15, 9 }, new[] { 7f, 5f, 2f });
                break;
        }
        EmbersP(new V(X, hero.Y - 20), k, 22, 8, 50, 50);
    }

    private void FRing(int f)
    {
        var hero = new V(110, 175); int k = f - 3; float fade = f < 24 ? 1 : .5f;
        switch (_variant)
        {
            case "ring":
                var c = new V(hero.X, hero.Y + 50);
                if (k >= 0 && k <= 1) FlashP(new V(hero.X, hero.Y + 30), 40);
                for (int j = 0; j < 10; j++)
                {
                    float a = j * Mathf.Tau / 10 + .2f, sz = 7 + 2 * Mathf.Sin(f * .8f + j * 1.9f);
                    Flame(new V(c.X + Mathf.Cos(a) * 52, c.Y + Mathf.Sin(a) * 14), sz, sz * 3.4f, -Mathf.Pi / 2 + .1f * Mathf.Sin(j), j, fade);
                }
                RingP(c, 52, 3, A(Gd, fade), .27f);
                break;
            case "aura":
                for (int j = 0; j < 12; j++)
                {
                    float t = j / 11f, x = hero.X + (j % 2 == 1 ? -26 : 26) * (1 - .2f * Mathf.Sin(t * 3)), y = hero.Y + 48 - t * 96, sz = 4 + 2 * Mathf.Sin(f * .7f + j);
                    Flame(new V(x, y), sz, sz * 3, -Mathf.Pi / 2 + (x > hero.X ? .4f : -.4f), j, fade);
                }
                LCirc(PG, hero, 46, A(Rd, .5f));
                if (k >= 0 && k <= 1) FlashP(hero, 30);
                break;
            case "haze":
                var h = HitP;
                if (k >= 0 && k <= 1) FlashP(h, 24);
                for (int j = 0; j < 6; j++)
                {
                    var pts = new V[10]; for (int q = 0; q < 10; q++) pts[q] = new V(h.X - 34 + q * 8, h.Y - 50 + j * 18 + Mathf.Sin(q * 1.2f + f * .9f + j) * 4);
                    LLine(PB, pts, 2, A(C(255, 225, 180), f < 24 ? .6f : .3f));
                }
                Licks(new V(h.X, h.Y + 46), f, 4, 7, 40, 30);
                break;
        }
    }

    private void FFocus(int f)
    {
        string v = _variant; var hero = new V(110, 175); var head = new V(112, 119); var chest = new V(114, 165);
        switch (v)
        {
            case "meditate":
                Flame(head, 6 + Mathf.Sin(f * .3f), 22, -Mathf.Pi / 2 + .05f * Mathf.Sin(f * .4f), 1);
                for (int j = 0; j < 3; j++) { if (f < j * 7) continue; int kk = Mod(f - j * 7, 21); RingP(head, 8 + kk * 3.2f, 2, A(Gd, 1 - kk / 21f), .4f); }
                break;
            case "deep":
                for (int j = 0; j < 3; j++) { int kk = Mod(f + j * 6, 18); RingP(chest, 70 - kk * 3.6f, 2.5f, A(Gd, kk / 18f), .9f); }
                if (f == 14 || f == 15) { FlashP(chest, 14); StarP(chest, 26, 12, .4f, dark: false); }
                if (f >= 18 && f <= 22) StarP(new V(hero.X + 10, hero.Y - 34), 16, 7, .2f, dark: false);
                break;
            case "hold":
                float r = 4 + Math.Min(f, 20) * .35f;
                Flame(Palm, r, r * 3, -Mathf.Pi / 2 + .08f * Mathf.Sin(f * .5f), 2);
                foreach (var st in new[] { 6, 12, 18 })
                {
                    if (f - st >= 0 && f - st <= 1) FlashP(Palm, r * 2);
                    if (f - st >= 0 && f - st <= 5) RingP(Palm, 10 + (f - st) * 5, 2, A(Gd, 1 - (f - st) / 6f), .5f);
                }
                break;
            case "patient":
                Flame(new V(Palm.X, Palm.Y - 6), 5, 26, -Mathf.Pi / 2 + .02f * Mathf.Sin(f * .3f), 4);
                for (int j = 0; j < 3; j++) { if (f < j * 8) continue; int kk = Mod(f - j * 8, 24); Emb(new V(Palm.X + j * 3 - 3, Palm.Y + 4 + kk * 2), 2.2f, 1 - kk / 24f, C(255, 210, 120)); }
                break;
            case "pilot":
                float hh = f < 18 ? 14 : 34; float up = -Mathf.Pi / 2;
                if (f == 18) FlashP(Palm, 14);
                LPoly(PD, TearPts(Palm, 6, hh * 1.1f, up, 1, 2), A(Dk, .8f)); LPoly(PG, TearPts(Palm, 7, hh, up, 1, 2), C(90, 140, 255, 153));
                LPoly(PB, TearPts(Palm, 4.5f, hh, up, 1, 2), C(120, 170, 255)); LPoly(PB, TearPts(Palm, 2.8f, hh * .6f, up, .5f, 5), Gd);
                LPoly(PB, TearPts(Palm, 1.4f, hh * .3f, up, .3f, 6), Wh);
                break;
            case "lesson":
            case "tip":
                Brush(f, v == "lesson");
                break;
            case "aviators":
                var c = new V(114, 91); int k = f - 2;
                if (k >= 0 && k <= 1) FlashP(c, 26);
                if (k < 0) return;
                float fade = k < 18 ? 1 : .5f;
                foreach (var side in new[] { 1, -1 })
                    for (int j = 0; j < 4; j++)
                    {
                        float a = -Mathf.Pi / 2 + side * (.9f + j * .28f), len = (34 - j * 5) * (side > 0 ? 1 : .92f);
                        var tip = new V(c.X + Mathf.Cos(a) * len, c.Y + Mathf.Sin(a) * len * .5f);
                        Flame(tip, 4.5f - j * .6f, 26 - j * 3, Ang(c, tip), j + (side < 0 ? 6 : 0), fade);
                    }
                var chev = new[] { new V(c.X - 12, c.Y - 4), new V(c.X, c.Y + 10), new V(c.X + 12, c.Y - 4), new V(c.X + 12, c.Y + 3), new V(c.X, c.Y + 17), new V(c.X - 12, c.Y + 3) };
                // two quads (the chevron is concave, keep the triangulation simple)
                LPoly(PD, new[] { chev[0], chev[1], chev[4], chev[5] }.Select(p => p + new V(0, 2)).ToArray(), A(Dk, .9f));
                LPoly(PD, new[] { chev[1], chev[2], chev[3], chev[4] }.Select(p => p + new V(0, 2)).ToArray(), A(Dk, .9f));
                LPoly(PB, new[] { chev[0], chev[1], chev[4], chev[5] }, A(Gd, fade)); LPoly(PB, new[] { chev[1], chev[2], chev[3], chev[4] }, A(Gd, fade));
                EmbersP(c, k, 20, 6, 30, 40);
                break;
        }
    }

    /// <summary>Kouji: a flame brush stroke written in the air above RedHawk (drawn as a quad strip).</summary>
    private void Brush(int f, bool lesson)
    {
        int n = lesson ? 14 : 6, kk = f - 2; var c0 = new V(70, 85); float upto = Clamp(kk / 6f);
        if (kk >= 0 && upto > 0)
        {
            var o = new V[n + 1]; var i_ = new V[n + 1];
            for (int i = 0; i <= n; i++)
            {
                float t = i / (float)n * upto, x = c0.X + t * (lesson ? 90 : 40), y = c0.Y + Mathf.Sin(t * 3.2f) * 12 - (lesson ? 0 : t * 14);
                float w = (lesson ? 7 : 5) * Mathf.Pow(Mathf.Sin(Mathf.Pi * Mathf.Min(1, t + .05f)), .5f) * (1 - .4f * t);
                o[i] = new V(x, y - w); i_[i] = new V(x, y + w * .6f);
            }
            float fade = kk < 16 ? 1 : .5f;
            for (int i = 0; i < n; i++)
            {
                var q = new[] { o[i], o[i + 1], i_[i + 1], i_[i] };
                LPoly(PD, q.Select(p => p + new V(0, 2)).ToArray(), A(Dk, .9f)); LPoly(PG, q, A(Rd, .7f * fade)); LPoly(PB, q, A(Gd, fade));
            }
            var mid = new V[n + 1]; for (int i = 0; i <= n; i++) mid[i] = (o[i] + i_[i]) / 2;
            LLine(PB, mid, 1.5f, A(Wh, fade));
            EmbersP(new V(c0.X + 60 * upto, c0.Y), kk, 18, 6, 30, 50);
        }
        if (!lesson && f >= 8 && f <= 20)
        {
            var pos = PathP((f - 8) / 12f, new V(c0.X + 40, c0.Y - 12), Palm, -.2f);
            Rect(pos, 6, 9, A(Dk, .9f), PD); Rect(pos, 4.5f, 7.5f, Gd);
        }
    }

    private void FPower(int f)
    {
        string v = _variant; var hero = new V(110, 175); float by = hero.Y + 50; int k = f - 4;
        if (f < 4) GatherP(new V(hero.X, by - 10), f, (f + 1) / 4f, 12, 50, 8, 5, .4f);
        if (k < 0) return;
        float fade = k < 20 ? 1 : .5f;
        if (k <= 1) FlashP(hero, v == "white" ? 70 : 50);
        switch (v)
        {
            case "white":
                for (int j = 0; j < 4; j++)
                {
                    float ln = 150 + j * 10 * Mathf.Sin(f + j); var hc = new V(hero.X - 10 + j * 7, by - ln * .95f); float up = -Mathf.Pi / 2;
                    LPoly(PD, TearPts(hc, 12, ln * 1.05f, up, 1, j), A(Dk, .7f)); LPoly(PG, TearPts(hc, 16, ln, up, 1, j), A(Rd, .8f * fade));
                    LPoly(PB, TearPts(hc, 10, ln, up, 1, j), A(C(255, 230, 200), fade)); LPoly(PB, TearPts(hc, 7, ln * .9f, up, .5f, j + 3), A(Wh, fade));
                }
                break;
            case "everburn":
                var c = new V(114, 95);
                for (int j = 0; j < 10; j++)
                {
                    float t = (j / 10f + f * .03f) * Mathf.Tau; var pos = new V(c.X + Mathf.Sin(t) * 30, c.Y + Mathf.Sin(2 * t) * 9); var nx = new V(c.X + Mathf.Sin(t + .2f) * 30, c.Y + Mathf.Sin(2 * t + .4f) * 9);
                    Flame(pos, 4 + j % 3, 16, Ang(pos, nx), j, fade);
                }
                Licks(new V(hero.X, by), f, 5, 8, 80, 40, fade);
                break;
            case "linger":
                for (int j = 0; j < 7; j++) { int lf = 22 + j; if (k < lf) Flame(new V(hero.X - 46 + j * 15, hero.Y - 40 + (j * 23) % 50), 5, 18, -Mathf.Pi / 2 + .1f * (j - 3), j, k < lf - 3 ? 1 : .5f); }
                break;
            case "roast":
                for (int j = 0; j < 3; j++) { float a = f * .35f + j * 2.1f; if (f < 20 || j > 0) Ball(new V(hero.X + Mathf.Cos(a) * 46, hero.Y - 10 + Mathf.Sin(a) * 18), 5, fade); }
                if (f >= 20 && f <= 26) Flame(PathP((f - 20) / 6f, new V(hero.X + 46, hero.Y - 10), HitP, .3f), 6, 40, -.2f, 8);
                if (f == 27) FlashP(HitP, 20);
                break;
            case "flashpoint":
                var rnd = new Random(f / 2);
                for (int j = 0; j < 4; j++)
                {
                    var sc = new V(Palm.X + (float)(rnd.NextDouble() * 70 - 30), Palm.Y + (float)(rnd.NextDouble() * 70 - 50));
                    StarP(sc, 18, 8, (float)rnd.NextDouble() * 3); if ((f + j) % 4 == 0) FlashP(sc, 8);
                }
                Licks(new V(hero.X, by), f, 4, 7, 50, 30, fade);
                break;
            case "masters":
                Licks(new V(hero.X, by), f, 6, 12, 110, 34, fade);
                if (k >= 2 && k <= 12)
                    foreach (var side in new[] { 1, -1 })
                        for (int j = 0; j < 5; j++)
                        {
                            float a = -Mathf.Pi / 2 + side * (.3f + j * .25f), ln = 60 - j * 6;
                            Flame(new V(hero.X + Mathf.Cos(a) * ln, hero.Y - 14 + Mathf.Sin(a) * ln), 6, ln * .9f, a + Mathf.Pi, j + (side < 0 ? 5 : 0), k < 10 ? 1 : .5f);
                        }
                if (k >= 8 && k <= 14) Flame(PathP((k - 8) / 6f, new V(hero.X, hero.Y - 60), HitP, .5f), 7, 40, .3f, 3);
                if (k == 15) FlashP(HitP, 22);
                break;
            case "apex":
                for (int j = 0; j < 3; j++) ArcLayers(new V(hero.X + j * 16, hero.Y - 50), 30, 2f, 3.4f, k, new[] { 22, 17, 11 }, new[] { 6f, 4f, 2f }, j * .1f);
                if (k >= 4 && k <= 20)
                {
                    var e = new V(hero.X + 10, hero.Y - 34);
                    LPoly(PB, new[] { new V(e.X - 9, e.Y), new V(e.X, e.Y - 4), new V(e.X + 9, e.Y), new V(e.X, e.Y + 4) }, A(Gd, fade)); LCirc(PB, e, 2, Wh);
                }
                break;
        }
        EmbersP(new V(hero.X, hero.Y + 20), k, 24, 10, 100, 50);
    }

    private void FWings(int f)
    {
        string v = _variant; var hero = new V(110, 175); var root = new V(110, 163); int k = f - 4;
        if (f < 4) GatherP(root, f, (f + 1) / 4f, 12, 56, 10, 5);
        if (k < 0) return;
        float fade = k < 16 ? 1 : .5f, L = 64;
        if (k <= 1) FlashP(root, 40);
        switch (v)
        {
            case "form": WingP(root, 1, L, fade, .02f, kShow: k + 1); WingP(root, -1, L * .93f, fade, -.04f, kShow: k + 1); break;
            case "liftoff":
                float lift = 16 * EaseOut(Clamp(k / 4f)); var r2 = new V(root.X, root.Y - lift);
                WingP(r2, 1, L, fade, .3f * Mathf.Sin(k * .8f)); WingP(r2, -1, L * .93f, fade, -.3f * Mathf.Sin(k * .8f));
                if (k <= 9) RingP(new V(hero.X, hero.Y + 52), Lerp(16, 90, EaseOut(k / 9f)), Lerp(6, 2, k / 9f), C(255, 240, 210), .25f);
                ShardsP(new V(hero.X, hero.Y + 50), k, 8, 50, 4, s0: -.4f, ds: .45f);
                break;
            case "slip":
                WingP(root, 1, L, fade, .5f); WingP(root, -1, L * .9f, fade, .35f);
                for (int j = 0; j < 4; j++) { float y = hero.Y - 50 + j * 24, off = Mod(k * 12 + j * 30, 120); LLine(PB, new[] { new V(hero.X - 20 - off, y), new V(hero.X - 70 - off, y + 4) }, 2, A(C(255, 235, 200), .8f)); }
                break;
            case "tail":
                WingP(root, 1, L * .7f, fade, .1f); WingP(root, -1, L * .65f, fade, -.05f);
                for (int j = 0; j < 5; j++) { float x = Lerp(-40, 260, Mod(k + j * 4, 16) / 16f), y = hero.Y - 60 + j * 26; LLine(PB, new[] { new V(x, y), new V(x + 60, y - 2), new V(x + 80, y + 4) }, 2, A(C(255, 235, 200), .75f)); }
                break;
            case "thermal":
                for (int j = 0; j < 12; j++) { float t = (j / 12f + k * .05f) % 1f, a = t * 6 * Mathf.Pi; Emb(new V(hero.X + Mathf.Cos(a) * (20 + t * 14), hero.Y + 60 - t * 120), 2.4f * (1 - t) + .8f); }
                float open = .6f + .4f * EaseOut(Clamp(k / 8f)); WingP(root, 1, L * open, fade, .02f); WingP(root, -1, L * .93f * open, fade, -.04f);
                break;
            case "storm":
                float flap = .5f * Mathf.Sin(Clamp(k / 5f) * Mathf.Pi); WingP(root, 1, L, fade, flap); WingP(root, -1, L * .93f, fade, -flap * .6f);
                if (k >= 3 && k <= 12) { float t = (k - 3) / 9f, x = Lerp(hero.X + 40, HitP.X, t); for (int j = 0; j < 7; j++) Flame(new V(x - (j % 2) * 10, hero.Y - 60 + j * 20), 5, 30, 0, j); }
                if (k == 12) FlashP(HitP, 30);
                if (k >= 12 && k <= 18) Licks(new V(HitP.X, HitP.Y + 46), k, 4, 7, 40, 30);
                break;
            case "span":
                WingP(root, 1, L * 1.9f, .35f, .08f, seed: 20); WingP(root, -1, L * 1.9f * .94f, .35f, -.08f, seed: 20);
                WingP(root, 1, L * 1.4f, fade, .02f); WingP(root, -1, L * 1.32f, fade, -.04f);
                break;
            case "eye":
                var e = new V(hero.X + 10, hero.Y - 34);
                if (k <= 6) StarP(e, 26, 10, .2f, dark: false);
                for (int j = 0; j < 4; j++) { int kk = k - j * 3; if (kk >= 0 && kk <= 6) { var pos = PathP(kk / 6f, new V(hero.X - 40 + j * 20, hero.Y - 90), Palm, -.1f); Flame(pos, 4, 22, Ang(pos, Palm), j); } }
                WingP(root, 1, L * .6f, .55f, .1f); WingP(root, -1, L * .55f, .55f, -.1f);
                break;
            case "ascend":
                WingP(root, 1, L * 1.1f, fade, -.1f); WingP(root, -1, L, fade, .05f);
                for (int j = 0; j < 2; j++) { int kk = k - j * 5; if (kk >= 0 && kk <= 14) RingP(new V(hero.X, hero.Y - 20 - kk * 5), 30 + kk * 2, 3, A(Gd, 1 - kk / 15f), .25f); }
                break;
        }
        if (v != "tail") EmbersP(new V(root.X, root.Y - 20), k, 22, 10, 80, 80, true);
    }

    private void FScan(int f)
    {
        string v = _variant; var c = HitP; var hero = new V(110, 175); int k = f - 2;
        switch (v)
        {
            case "check":
                if (k >= 0 && k <= 12) { float y = Lerp(c.Y - 55, c.Y + 50, k / 12f); var l = new[] { new V(c.X - 40, y), new V(c.X + 40, y) }; LLine(PG, l, 6, A(Gd, .7f)); LLine(PB, l, 2, Wh); }
                for (int j = 0; j < 3; j++) if (k >= 6 + j * 3) Ball(new V(c.X - 16 + j * 16, c.Y - 72), 4, k < 22 ? 1 : .5f);
                if (k >= 12) ArcLayers(new V(hero.X + 18, hero.Y - 4), 50, -1.1f, 1.3f, k - 12, new[] { 12, 9, 5 }, new[] { 7f, 5f, 2f });
                break;
            case "assess":
                if (k >= 0)
                {
                    float r = Lerp(56, 30, EaseOut(Clamp(k / 6f))); RingP(c, r, 2, A(Gd, k < 20 ? 1 : .5f), 1);
                    for (int q = 0; q < 4; q++) { float a = q * Mathf.Pi / 2 + .25f; LLine(PB, new[] { new V(c.X + Mathf.Cos(a) * (r - 6), c.Y + Mathf.Sin(a) * (r - 6)), new V(c.X + Mathf.Cos(a) * (r + 10), c.Y + Mathf.Sin(a) * (r + 10)) }, 2.5f, Wh); }
                }
                for (int j = 0; j < 4; j++) if (k >= 6 + j * 2) Emb(new V(c.X + 40, c.Y - 30 + j * 10), 3, 1, C(255, 225, 140));
                if (k >= 14) ArcLayers(new V(hero.X + 18, hero.Y - 4), 56, -1.25f, 1.5f, k - 14, new[] { 14, 10, 6 });
                break;
            case "scanner":
                if (k >= 0)
                {
                    float a = -1f + k * .12f; var o = new V(hero.X + 20, hero.Y - 10);
                    LPoly(PG, new[] { o, new V(o.X + Mathf.Cos(a - .2f) * 260, o.Y + Mathf.Sin(a - .2f) * 260), new V(o.X + Mathf.Cos(a) * 260, o.Y + Mathf.Sin(a) * 260) }, A(Gd, .4f));
                    LLine(PB, new[] { o, new V(o.X + Mathf.Cos(a) * 260, o.Y + Mathf.Sin(a) * 260) }, 2, A(Wh, .9f));
                    if (k >= 6 && k <= 9) FlashP(c, 16);
                    if (k >= 8) Licks(new V(c.X, c.Y + 46), f, 4, 6, 30, 30);
                }
                break;
            case "mark":
                if (k >= 0)
                {
                    float fade = k < 20 ? 1 : .5f, s = 18;
                    Bolt(new V(c.X - s, c.Y - s - 6), new V(c.X + s, c.Y + s - 6), Lerp(8, 4, Clamp(k / 6f)), fade);
                    if (k >= 2) Bolt(new V(c.X + s + 2, c.Y - s - 4), new V(c.X - s + 3, c.Y + s - 8), Lerp(8, 4, Clamp((k - 2) / 6f)), fade);
                    if (k == 0 || k == 2) FlashP(new V(c.X, c.Y - 6), 22);
                    RingP(new V(c.X, c.Y - 6), 30, 1.5f, A(Gd, .8f * fade), 1);
                }
                break;
            case "stare":
                var e = new V(hero.X + 12, hero.Y - 34);
                if (k >= 0 && k <= 10)
                {
                    foreach (var j in new[] { -3, 3 }) Bolt(new V(e.X, e.Y + j), new V(c.X, c.Y - 20 + j * 2), Lerp(4, 1.5f, k / 10f), k < 8 ? 1 : .5f);
                    if (k <= 1) FlashP(e, 12);
                }
                if (k >= 10)
                {
                    Licks(new V(c.X, c.Y + 46), f, 4, 6, 40, 30);
                    for (int j = 0; j < 4; j++) { var pts = new V[9]; for (int q = 0; q < 9; q++) pts[q] = new V(c.X - 28 + q * 7, c.Y - 40 + j * 16 + Mathf.Sin(q + f) * 3); LLine(PB, pts, 1.5f, A(C(255, 225, 180), .6f)); }
                }
                break;
            case "full":
                if (k >= 0)
                {
                    float x = Lerp(hero.X + 30, 440, Clamp(k / 12f)); var l = new[] { new V(x, 40), new V(x, 240) };
                    LLine(PG, l, 8, A(Gd, .6f)); LLine(PB, l, 2, Wh);
                    for (int j = 0; j < 6; j++) if (x > hero.X + 40 + j * 40) LLine(PB, new[] { new V(hero.X + 40 + j * 40, 60), new V(hero.X + 40 + j * 40, 230) }, 1, A(Gd, .3f));
                    if (k >= 8) RingP(c, 34, 2, A(Gd, k < 20 ? 1 : .5f), 1);
                }
                break;
            case "eye":
                var ey = new V(114, 89); float op = EaseOut(Clamp(k / 5f));
                if (k < 0) return;
                float fd = k < 20 ? 1 : .5f;
                var top = new V[13]; var bot = new V[13];
                for (int q = 0; q < 13; q++) { top[q] = new V(ey.X - 26 + q * 52 / 12f, ey.Y - Mathf.Sin(q / 12f * Mathf.Pi) * 14 * op); bot[q] = new V(ey.X + 26 - q * 52 / 12f, ey.Y + Mathf.Sin(q / 12f * Mathf.Pi) * 10 * op); }
                LCirc(PG, ey, 30, A(Rd, .6f * fd));
                LLine(PD, top, 7, A(Dk, .9f)); LLine(PD, bot, 6, A(Dk, .9f));
                LLine(PB, top, 3, A(Or, fd)); LLine(PB, bot, 2.5f, A(Gd, fd));
                if (op > .5f) Ball(new V(ey.X + 3, ey.Y), 6 * op, fd);
                if (k == 5) FlashP(ey, 16);
                break;
        }
    }

    private void FTarget(int f)
    {
        string v = _variant; var c = HitP;
        if (v == "ignite" || v == "kindle")
        {
            int n = v == "ignite" ? 1 : 3; Charge(f, .45f);
            for (int j = 0; j < n; j++)
            {
                int k = f - CR - j * 2; const int T = 5; var dst = new V(c.X + j * 8 - 8, c.Y + j * 10);
                if (k >= 0 && k < T) { var pos = PathP(k / (float)T, Palm, dst, .5f); Ball(pos, 3.5f); Emb(new V(pos.X - 6, pos.Y + 2), 1.8f); }
                int kh = k - T; if (kh < 0) continue;
                if (kh <= 1) FlashP(dst, 18);
                float sz = Mathf.Min(v == "kindle" ? 6 + kh * .8f : 4 + kh * 1.4f, 16);
                Licks(new V(dst.X, c.Y + 46), f, v == "kindle" ? 3 : 5, sz, 30 + kh * 3, v == "ignite" ? 30 : 20, 1, j);
            }
            if (v == "ignite" && f >= 12 && f <= 22) Rect(PathP((f - 12) / 10f, c, Palm, -.2f), 4, 6, Gd);
            return;
        }
        int kk0 = f - 2;
        switch (v)
        {
            case "smolder":
                LCirc(PG, new V(c.X, c.Y + 30), 40, A(Rd, .7f));
                for (int j = 0; j < 7; j++) { float ph = Mod(f + j * 4, 16) / 16f; LCirc(PB, new V(c.X - 26 + j * 9 + Mathf.Sin(ph * 4 + j) * 8, c.Y + 30 - ph * 100), 6 + ph * 12, C(58, 46, 50, (int)(217 * (1 - ph)))); }
                for (int j = 0; j < 5; j++) Emb(new V(c.X - 16 + j * 8, c.Y + 46 - Mod(f + j * 2, 6)), 2.5f, 1, C(255, 120, 40));
                if (kk0 >= 0 && kk0 <= 1) FlashP(new V(c.X, c.Y + 30), 16);
                break;
            case "fan":
                Charge(f, .4f);
                for (int j = 0; j < 3; j++) { int kk = f - CR - j; if (kk >= 0 && kk <= 6) CrescentP(new V(Lerp(Palm.X + 20, c.X - 20, kk / 6f), 145 + j * 26), 16, 3, -1, 1, A(C(255, 235, 200), .9f), sq: 1.2f); }
                float big = f >= CR + 7 ? 2 : 1;
                if (f == CR + 7) FlashP(c, 40);
                Licks(new V(c.X, c.Y + 46), f, 6, 6 * big, 40 * big, 34);
                break;
            case "backdraft":
                if (f < 9) { GatherP(c, f, 1, 14, 60, 4, 7); Ball(c, 4 + f * .8f); break; }
                int kb = f - 9;
                if (kb <= 1) FlashP(c, 50);
                for (int j = 0; j < 7; j++) { float a = -2.6f + j * .85f, ln = 70 * EaseOut(Clamp(kb / 3f)) * (1 - Clamp((kb - 5) / 7f)); if (ln > 2) Flame(new V(c.X + Mathf.Cos(a) * ln * .6f, c.Y + Mathf.Sin(a) * ln * .6f), 8, ln, a, j); }
                EmbersP(c, kb, 16, 10, 60, 80);
                break;
            case "flashover":
                if (f >= 3 && f <= 4) { _whiteout = true; return; }
                if (f > 4)
                {
                    int kf = f - 5;
                    for (int j = 0; j < 3; j++) Licks(new V(c.X - 60 + j * 60, c.Y + 46 + (j % 2) * 6), f, 5, 12 - Math.Min(kf, 8) * .5f, 70, 34, 1, j * 3);
                    if (kf <= 6) RingP(new V(c.X, c.Y + 46), Lerp(30, 180, EaseOut(kf / 6f)), 4, C(255, 240, 210), .25f);
                }
                else for (int j = 0; j < 3; j++) Licks(new V(c.X - 60 + j * 60, c.Y + 46), f, 3, 5, 30, 20, 1, j);
                break;
            case "stormburn":
                Charge(f, .5f);
                for (int j = 0; j < 10; j++)
                {
                    int kk = f - CR - j % 4; var dst = new V(c.X - 70 + j * 18, c.Y + 30);
                    if (kk >= 0 && kk <= 7) { var pos = PathP(kk / 7f, Palm, dst, .9f + (j % 3) * .2f); Ball(pos, 3); Emb(new V(pos.X - 4, pos.Y + 3), 1.5f); }
                    if (kk == 8) FlashP(dst, 10);
                }
                if (f >= CR + 10) for (int j = 0; j < 3; j++) Licks(new V(c.X - 60 + j * 60, c.Y + 46), f, 3, 7, 34, 26, 1, j);
                break;
        }
    }

    private void FTeam(int f)
    {
        string v = _variant; var hero = new V(110, 175); int k = f - 3;
        switch (v)
        {
            case "skies":
                if (!_solo) for (int j = 0; j < 6; j++) { int kk = k - j; if (kk >= 0 && kk <= 7) Flame(PathP(kk / 7f, new V(hero.X, hero.Y - 30), new V(Ally.X, Ally.Y - 30), .5f), 3.5f, 18, Mathf.Pi + .3f, j); }
                if (k >= 6)
                {
                    float fade = k < 18 ? 1 : .5f;
                    foreach (var who in _solo ? new[] { hero } : new[] { hero, Ally }) { var r = new V(who.X, who.Y - 12); WingP(r, 1, 44, fade, .05f, 5); WingP(r, -1, 40, fade, -.05f, 5); }
                    if (!_solo && (k == 6 || k == 7)) FlashP(new V(Ally.X, Ally.Y - 12), 26);
                }
                break;
            case "rally":
                if (k >= 0 && k <= 6) { float t = k / 6f; Flame(new V(Palm.X - 10 * t, Lerp(Palm.Y, 40, EaseOut(t))), 6, 40, -Mathf.Pi / 2 - .1f, 1); }
                var top = new V(Palm.X - 10, 40);
                if (k == 7) FlashP(top, 34);
                if (k >= 7 && k <= 11) StarP(top, 50, 26, .3f);
                for (int j = 0; j < 10; j++) { int kk = k - 8 - j % 3; if (kk >= 0 && kk <= 10) Emb(new V(Lerp(top.X, (_solo ? hero.X - 50 : Ally.X - 10) + j * 14, kk / 10f), Lerp(40, hero.Y - 30, EaseIn(kk / 10f))), 2.4f, 1, C(255, 210, 120)); }
                break;
            case "embers":
                foreach (var who in _solo ? new[] { hero } : new[] { hero, Ally })
                {
                    if (f <= 26) for (int j = 0; j < 8; j++) { float ph = Mod(f + j * 3, 14) / 14f; Emb(new V(who.X - 24 + j * 7, Lerp(who.Y - 90, who.Y + 30, ph)), 2.6f * (1 - ph) + .8f, 1, C(255, 215, 140)); }
                    if (f == 8 || f == 9) FlashP(new V(who.X, who.Y - 10), 20);
                    LCirc(PG, new V(who.X, who.Y - 10), 30, A(Gd, f < 26 ? .4f : .2f));
                }
                break;
            case "rebirth":
                var c = new V(hero.X, hero.Y - 30 - Math.Min(Math.Max(k, 0), 10) * 4);
                if (k >= 0 && k <= 1) FlashP(hero, 60);
                if (k < 0) return;
                float fd = k < 20 ? 1 : .5f;
                WingP(c, 1, 80, fd, .15f * Mathf.Sin(k * .5f)); WingP(c, -1, 76, fd, -.15f * Mathf.Sin(k * .5f));
                Flame(new V(c.X + 2, c.Y - 24), 9, 30, Mathf.Pi / 2, 3, fd);
                for (int j = 0; j < 3; j++) Flame(new V(c.X - 6 + j * 6, c.Y + 50 + j * 4), 5, 46, -Mathf.Pi / 2 - .3f + j * .3f, j + 6, fd);
                EmbersP(new V(hero.X, hero.Y + 20), k, 26, 12, 110, 90);
                break;
        }
    }
}
