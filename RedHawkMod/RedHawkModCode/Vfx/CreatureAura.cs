using Godot;
using MegaCrit.Sts2.Core.Entities.Creatures;
using MegaCrit.Sts2.Core.Helpers;
using MegaCrit.Sts2.Core.Logging;
using MegaCrit.Sts2.Core.Nodes.Combat;
using MegaCrit.Sts2.Core.Nodes.Rooms;

namespace RedHawkMod.RedHawkModCode.Vfx;

/// <summary>
/// A looping visual that stays on a creature while it has a power (same idea as FlightHover): polls every frame, so it
/// follows stack changes and survives the creature node being rebuilt; frees itself once the power is gone.
/// Draws on two layers inside the creature node, one behind the body and one in front (under the health bar).
/// </summary>
public abstract partial class CreatureAura : Node2D
{
    private const float Fps = 20f; // the previews' frame rate (tools/vfx_keywords.py)

    private static readonly Dictionary<(Type, Creature), CreatureAura> Active = new();

    private Creature _owner = null!;
    private NCreature? _node;
    private AuraLayer? _back, _front;
    private float _time;
    private int _level;

    protected static void Ensure<T>(Creature? owner) where T : CreatureAura, new()
    {
        var room = NCombatRoom.Instance;
        if (room == null || owner == null) return;
        var key = (typeof(T), owner);
        if (Active.TryGetValue(key, out var a) && IsInstanceValid(a)) return;
        a = new T { _owner = owner };
        Active[key] = a;
        room.CombatVfxContainer.AddChildSafely(a);
    }

    protected abstract bool HasPower(Creature owner);

    /// <summary>What to draw right now; 0 = nothing.</summary>
    protected abstract int Level(Creature owner);

    /// <summary><paramref name="box"/> is the creature's hitbox in layer coordinates; <paramref name="f"/> counts preview frames.</summary>
    protected abstract void Paint(AuraLayer back, AuraLayer front, Creature owner, Rect2 box, float f, int level);

    public override void _Process(double delta)
    {
        if (!HasPower(_owner)) { Forget(); QueueFree(); return; }
        _time += (float)delta;
        var node = NCombatRoom.Instance?.GetCreatureNode(_owner);
        if (node != null && !node.IsNodeReady()) node = null; // layers must be added at once to keep their order
        if (!ReferenceEquals(node, _node)) Bind(node);
        int level = node != null && _owner.IsAlive ? Level(_owner) : 0;
        if (level != _level)
        {
            Log.Info($"[RedHawk] {GetType().Name} on {_owner.Name}: level {_level} -> {level}");
            _level = level;
        }
        if (_back == null || _front == null || !IsInstanceValid(_back) || !IsInstanceValid(_front)) return;
        _back.Begin(); _front.Begin();
        if (level > 0 && node!.Hitbox.Size.X > 0f)
            Paint(_back, _front, _owner, new Rect2(_back.ToLocal(node.Hitbox.GlobalPosition), node.Hitbox.Size), _time * Fps, level);
        _back.QueueRedraw(); _front.QueueRedraw();
    }

    private void Bind(NCreature? node)
    {
        FreeLayers();
        _node = node;
        if (node == null) return;
        _back = new AuraLayer(); _front = new AuraLayer();
        node.AddChildSafely(_back);
        node.MoveChildSafely(_back, 0);
        node.AddChildSafely(_front);
        node.MoveChildSafely(_front, node.Visuals.GetIndex() + 1);
    }

    private void FreeLayers()
    {
        if (_back != null && IsInstanceValid(_back)) _back.QueueFree();
        if (_front != null && IsInstanceValid(_front)) _front.QueueFree();
        _back = null; _front = null; _node = null;
    }

    private void Forget()
    {
        if (_owner != null && Active.TryGetValue((GetType(), _owner), out var a) && a == this) Active.Remove((GetType(), _owner));
    }

    public override void _ExitTree()
    {
        FreeLayers();
        Forget();
    }

    /// <summary>Flame size unit: the creature's width, limited so wide or huge creatures keep sensible flames.</summary>
    protected static float Girth(Rect2 box) => Mathf.Clamp(Mathf.Min(box.Size.X, box.Size.Y * .5f), 70f, 200f);
}
