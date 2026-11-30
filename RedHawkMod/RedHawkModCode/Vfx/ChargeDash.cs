using Godot;
using MegaCrit.Sts2.Core.Entities.Cards;
using MegaCrit.Sts2.Core.Entities.Creatures;
using MegaCrit.Sts2.Core.Helpers;
using MegaCrit.Sts2.Core.Nodes.Combat;
using MegaCrit.Sts2.Core.Nodes.Rooms;
using RedHawkMod.RedHawkModCode.Character;
using RedHawkMod.RedHawkModCode.Logic;
using RedHawkMod.RedHawkModCode.Powers;

namespace RedHawkMod.RedHawkModCode.Vfx;

/// <summary>
/// Melee and dive cards (Logic/ChargeRules) play the "charge" body animation and move RedHawk's whole visuals node
/// (sprites and the CenterPos VFX marker) across to the target and back along ChargeRules.Offset; the rig only animates
/// the pose in place. Card VFX wait for the fist (ChargeRules.SpawnDelay) and the damage lands on contact (AttackDelay).
/// FlightHover keeps lifting the body inside the visuals node, so a flying charge happens at flight height.
/// </summary>
public partial class ChargeDash : Node2D
{
    private static readonly Dictionary<Creature, ChargeDash> Active = new();
    private static double Now => Time.GetTicksMsec() / 1000.0;

    private Creature _owner = null!, _target = null!;
    private ChargeKind _kind;
    private bool _flying, _handedBack;
    private double _start;
    private NCreatureVisuals? _visuals;
    private Vector2 _home;

    /// <summary>Seconds since this creature's charge started, or -1 if none is running.</summary>
    public static float SinceCharge(Creature? owner) =>
        owner != null && Active.TryGetValue(owner, out var d) && GodotObject.IsInstanceValid(d) ? (float)(Now - d._start) : -1f;

    /// <summary>Seconds since the latest running charge of any RedHawk started, or -1 (the character model has no creature).</summary>
    public static float SinceAnyCharge()
    {
        var live = Active.Values.Where(GodotObject.IsInstanceValid).ToList();
        return live.Count == 0 ? -1f : (float)(Now - live.Max(d => d._start));
    }

    /// <summary>Starts the charge for a melee / dive card. False = not a charge card (the caller plays the shot).</summary>
    public static bool Start(CardPlay play)
    {
        var owner = play.Player?.Creature;
        var target = play.Target;
        if (owner == null || target == null || target == owner || !owner.IsAlive || play.Player!.Character is not RedHawk) return false;
        var kind = ChargeRules.KindFor(play.Card.GetType().Name, owner.GetPowerAmount<FlightPower>());
        if (kind == ChargeKind.None) return false;
        var room = NCombatRoom.Instance;
        var node = room?.GetCreatureNode(owner);
        var targetNode = room?.GetCreatureNode(target);
        if (room == null || node?.Visuals == null || targetNode == null) return false;
        if (node.Visuals.FindChild("AnimationPlayer", true, false) is not AnimationPlayer anim || !anim.HasAnimation(BodyAnimRules.Charge)) return false;

        if (Active.TryGetValue(owner, out var old) && GodotObject.IsInstanceValid(old)) old.Finish();
        var d = new ChargeDash
        {
            _owner = owner, _target = target, _kind = kind, _flying = owner.HasPower<FlightPower>(), _start = Now,
            _visuals = node.Visuals, _home = node.Visuals.Position,
        };
        Active[owner] = d;
        room.CombatVfxContainer.AddChildSafely(d);
        anim.Stop();
        anim.Play(BodyAnimRules.Charge);
        return true;
    }

    public override void _Process(double delta)
    {
        float t = (float)(Now - _start);
        if (_visuals == null || !GodotObject.IsInstanceValid(_visuals) || t >= ChargeRules.End) { Finish(); return; }
        // hand the rig back a frame early, so "next" never flashes the ground idle in the air
        if (!_handedBack && t >= ChargeRules.Length - 1f / 30f) HandBack();
        var room = NCombatRoom.Instance;
        var me = room?.GetCreatureNode(_owner);
        var them = room?.GetCreatureNode(_target);
        float distance = me != null && them != null ? ChargeRules.Distance(me.GlobalPosition.X, them.GlobalPosition.X) : 0f;
        var (x, y) = ChargeRules.Offset(t, distance, _kind, _flying, FlightHover.LiftOf(_owner));
        // the visuals node may be scaled / mirrored by its parent; offsets are screen pixels
        var parent = _visuals.GetParent() as Node2D;
        var s = parent?.GlobalScale ?? Vector2.One;
        _visuals.Position = _home + new Vector2(x / s.X, y / s.Y);
    }

    private void HandBack()
    {
        _handedBack = true;
        if (_visuals?.FindChild("AnimationPlayer", true, false) is not AnimationPlayer anim || !GodotObject.IsInstanceValid(anim)) return;
        if (anim.CurrentAnimation.ToString() != BodyAnimRules.Charge) return;
        var name = BodyAnimRules.AfterCharge(_owner.HasPower<FlightPower>(), _owner.IsAlive);
        if (name != null && anim.HasAnimation(name)) anim.Play(name);
    }

    private void Finish()
    {
        if (!_handedBack) HandBack();
        if (_visuals != null && GodotObject.IsInstanceValid(_visuals)) _visuals.Position = _home;
        _visuals = null;
        if (Active.TryGetValue(_owner, out var d) && d == this) Active.Remove(_owner);
        QueueFree();
    }

    public override void _ExitTree()
    {
        if (_visuals != null && GodotObject.IsInstanceValid(_visuals)) _visuals.Position = _home;
        if (_owner != null && Active.TryGetValue(_owner, out var d) && d == this) Active.Remove(_owner);
    }
}
