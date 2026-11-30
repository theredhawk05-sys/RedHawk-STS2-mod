using HarmonyLib;
using MegaCrit.Sts2.Core.Entities.Ancients;
using MegaCrit.Sts2.Core.Models;
using RedHawkMod.RedHawkModCode.Logic;

namespace RedHawkMod.RedHawkModCode.Character;

/// <summary>
/// The game only plays a character's ancient conversations on visits 1, 2 and 5 and otherwise mixes in generic lines.
/// RedHawk always gets his own (also on an ancient's very first visit). Ancients with none for him are left alone.
/// </summary>
[HarmonyPatch(typeof(AncientDialogueSet), nameof(AncientDialogueSet.GetValidDialogues))]
internal static class AncientDialoguePatch
{
    private static void Postfix(AncientDialogueSet __instance, ModelId characterId, int charVisits,
        ref IEnumerable<AncientDialogue> __result)
    {
        if (characterId != ModelDb.GetId<RedHawk>()) return;
        if (!__instance.CharacterDialogues.TryGetValue(characterId.Entry, out var own) || own.Count == 0) return;

        var picks = AncientDialogueRules.Pick(own.Select(d => d.VisitIndex).ToList(), charVisits);
        __result = picks.Select(i => own[i]).ToList();
    }
}
