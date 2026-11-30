using Godot;
using MegaCrit.Sts2.Core.Entities.Creatures;
using MegaCrit.Sts2.Core.Nodes.Rooms;
using RedHawkMod.RedHawkModCode.Logic;

namespace RedHawkMod.RedHawkModCode.Vfx;

/// <summary>
/// Blue Inferno revive: RedHawk turns blue for the rest of the combat. A canvas shader does the same hue shift as the card
/// art (tools/rh_sprite.py hue_shift with scene_art's blue_jacket / icy_eye / blue_wing settings): only the red-ish
/// pixels of the jacket, sleeves, eye and wing layers move to blue, keeping their shading and line art. Fades in.
/// The combat scene is rebuilt every fight, so he is back to red next combat.
/// </summary>
public static class BlueInfernoTint
{
    private const string Code = @"
shader_type canvas_item;
uniform float to_hue; uniform float min_sat; uniform float hue_lo; uniform float hue_hi;
uniform float sat_mul = 1.0; uniform float val_mul = 1.0; uniform float amount = 0.0;
vec3 rgb2hsv(vec3 c) {
    float mx = max(c.r, max(c.g, c.b)); float mn = min(c.r, min(c.g, c.b)); float d = max(mx - mn, 1e-6);
    float h = mx == c.r ? mod((c.g - c.b) / d, 6.0) : (mx == c.g ? (c.b - c.r) / d + 2.0 : (c.r - c.g) / d + 4.0);
    return vec3(h / 6.0, mx > 0.0 ? (mx - mn) / max(mx, 1e-6) : 0.0, mx);
}
vec3 hsv2rgb(vec3 c) {
    vec3 p = abs(fract(c.xxx + vec3(1.0, 2.0 / 3.0, 1.0 / 3.0)) * 6.0 - 3.0);
    return c.z * mix(vec3(1.0), clamp(p - 1.0, 0.0, 1.0), c.y);
}
void fragment() {
    vec4 c = COLOR;
    vec3 hsv = rgb2hsv(c.rgb);
    bool sel = (hsv.x >= hue_lo || hsv.x <= hue_hi) && hsv.y >= min_sat;
    vec3 blue = hsv2rgb(vec3(to_hue, clamp(hsv.y * sat_mul, 0.0, 1.0), clamp(hsv.z * val_mul, 0.0, 1.0)));
    COLOR = vec4(sel ? mix(c.rgb, blue, amount) : c.rgb, c.a);
}";

    private static Shader? _shader;

    // (to_hue, min_sat, hue_lo, hue_hi, sat_mul, val_mul): same numbers as scene_art.py
    private static readonly Dictionary<BlueLayer, float[]> Settings = new()
    {
        [BlueLayer.Jacket] = [0.60f, 0.30f, 0.93f, 0.06f, 1.0f, 1.05f],
        [BlueLayer.Eye] = [0.55f, 0.15f, 0.00f, 1.00f, 0.7f, 1.10f],
        [BlueLayer.Wing] = [0.58f, 0.20f, 0.00f, 0.20f, 1.0f, 1.15f],
    };

    public static void Apply(Creature creature, float fadeSeconds = 0.6f)
    {
        var node = NCombatRoom.Instance?.GetCreatureNode(creature);
        if (node?.Visuals is not Node visuals) return;
        if (visuals.HasMeta("blue_inferno")) return;
        visuals.SetMeta("blue_inferno", true);

        _shader ??= new Shader { Code = Code };
        var mats = new Dictionary<BlueLayer, ShaderMaterial>();
        foreach (var (layer, v) in Settings)
        {
            var m = new ShaderMaterial { Shader = _shader };
            string[] names = ["to_hue", "min_sat", "hue_lo", "hue_hi", "sat_mul", "val_mul"];
            for (int i = 0; i < names.Length; i++) m.SetShaderParameter(names[i], v[i]);
            m.SetShaderParameter("amount", 0f);
            mats[layer] = m;
        }

        foreach (var sprite in visuals.FindChildren("*", "Sprite2D", true, false).OfType<Sprite2D>())
        {
            var layer = BlueInfernoRules.Layer(sprite.Name);
            if (layer != BlueLayer.None) sprite.Material = mats[layer];
        }

        var tween = visuals.CreateTween();
        tween.TweenMethod(Callable.From<float>(a => { foreach (var m in mats.Values) m.SetShaderParameter("amount", a); }), 0f, 1f, fadeSeconds);
    }
}
