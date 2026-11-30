namespace RedHawkMod.RedHawkModCode.Logic;

public enum BlueLayer { None, Jacket, Eye, Wing }

/// <summary>
/// Blue Inferno (PhoenixRebirth): Ethereal, lose HP to play; on the revive he turns blue for the rest of the combat,
/// recolouring the same layers as the card art (tools/scene_art.py phoenix_rebirth: blue_jacket, icy_eye, blue_wing).
/// </summary>
public static class BlueInfernoRules
{
    public const int HpLoss = 5;

    public static BlueLayer Layer(string name)
    {
        var n = name.ToLowerInvariant();
        if (n.StartsWith("jacket") || n.StartsWith("arm")) return BlueLayer.Jacket;
        if (n == "eye") return BlueLayer.Eye;
        if (n.StartsWith("wing")) return BlueLayer.Wing;
        return BlueLayer.None;
    }
}
