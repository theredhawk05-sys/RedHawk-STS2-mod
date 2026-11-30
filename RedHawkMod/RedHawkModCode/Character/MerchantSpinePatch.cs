using Godot;
using HarmonyLib;
using MegaCrit.Sts2.Core.Nodes.Screens.Shops;

namespace RedHawkMod.RedHawkModCode.Character;

/// <summary>
/// The beta's NMerchantCharacter treats its first child as a Spine sprite ("relaxed_loop"). RedHawk's merchant scene is
/// Sprite2D layers driven by its own AnimationPlayer (autoplay "idle"), so skip the Spine calls when the child isn't Spine.
/// </summary>
internal static class MerchantSpine
{
    internal static bool IsSpine(Node2D merchant) =>
        merchant.GetChildCount() > 0 && merchant.GetChild(0).GetClass() == "SpineSprite";
}

[HarmonyPatch(typeof(NMerchantCharacter), nameof(NMerchantCharacter._Ready))]
internal static class MerchantReadyPatch
{
    private static bool Prefix(NMerchantCharacter __instance) => MerchantSpine.IsSpine(__instance);
}

[HarmonyPatch(typeof(NMerchantCharacter), nameof(NMerchantCharacter.PlayAnimation))]
internal static class MerchantPlayAnimationPatch
{
    private static bool Prefix(NMerchantCharacter __instance) => MerchantSpine.IsSpine(__instance);
}
