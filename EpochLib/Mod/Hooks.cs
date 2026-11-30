using HarmonyLib;
using MegaCrit.Sts2.Core.Context;
using MegaCrit.Sts2.Core.Entities.Cards;
using MegaCrit.Sts2.Core.Hooks;
using MegaCrit.Sts2.Core.Models;
using MegaCrit.Sts2.Core.Multiplayer.Game;
using MegaCrit.Sts2.Core.Rooms;
using MegaCrit.Sts2.Core.Runs;

namespace EpochLib;

// Locked items are filtered out of every pool query.
[HarmonyPatch(typeof(CardPoolModel), nameof(CardPoolModel.GetUnlockedCards))]
internal static class CardLockPatch
{
    private static void Postfix(ref IEnumerable<CardModel> __result) =>
        __result = __result.Where(c => !Epochs.IsLocked(c.GetType())).ToList();
}

[HarmonyPatch(typeof(RelicPoolModel), nameof(RelicPoolModel.GetUnlockedRelics))]
internal static class RelicLockPatch
{
    private static void Postfix(ref IEnumerable<RelicModel> __result) =>
        __result = __result.Where(r => !Epochs.IsLocked(r.GetType())).ToList();
}

[HarmonyPatch(typeof(PotionPoolModel), nameof(PotionPoolModel.GetUnlockedPotions))]
internal static class PotionLockPatch
{
    private static void Postfix(ref IEnumerable<PotionModel> __result) =>
        __result = __result.Where(p => !Epochs.IsLocked(p.GetType())).ToList();
}

/// <summary>
/// The dev console's "unlock all" / "unlock epochs" only unlocks the game's own epochs; this also unlocks every
/// registered mod epoch. "unlock epochs ID" (specific ids) is left alone.
/// </summary>
[HarmonyPatch(typeof(MegaCrit.Sts2.Core.DevConsole.ConsoleCommands.UnlockConsoleCmd), "UnlockEpochs")]
internal static class UnlockAllPatch
{
    private static void Postfix(List<string>? epochs)
    {
        if (epochs != null) return;
        try
        {
            foreach (var track in Epochs.Catalog.Tracks)
            {
                var fresh = Rules.UnlockAll(track.Epochs, Store.Get(track.Id));
                Store.Save(track.Id);
                MainFile.Logger.Info($"Unlock all: opened {fresh.Count} epoch(s) in '{track.Id}'");
            }
        }
        catch (Exception e) { MainFile.Logger.Info("Unlock-all hook failed: " + e.Message); }
    }
}

/// <summary>Runs before a run builds its pools: remembers solo/co-op and what is locked.</summary>
[HarmonyPatch(typeof(RunManager), "InitializeShared")]
internal static class RunStartPatch
{
    private static void Prefix(INetGameService netService)
    {
        try { Epochs.RunStarting(netService); }
        catch (Exception e) { MainFile.Logger.Info("Run-start hook failed: " + e.Message); }
    }
}

/// <summary>Elite and boss victories.</summary>
[HarmonyPatch(typeof(Hook), nameof(Hook.AfterCombatVictory))]
internal static class CombatVictoryPatch
{
    private static void Postfix(IRunState runState, CombatRoom room)
    {
        try
        {
            if (room.RoomType is not (RoomType.Elite or RoomType.Boss)) return;
            var me = LocalContext.GetMe(runState);
            var track = me == null ? null : Epochs.Catalog.ForCharacter(me.Character.GetType());
            if (track == null) return;
            Rules.RecordKill(Store.Get(track.Id), room.RoomType == RoomType.Boss);
            Store.Save(track.Id);
        }
        catch (Exception e) { MainFile.Logger.Info("Combat-victory hook failed: " + e.Message); }
    }
}

/// <summary>Counts the finished run and announces new unlocks.</summary>
[HarmonyPatch(typeof(RunManager), nameof(RunManager.OnEnded))]
internal static class RunEndPatch
{
    private static WeakReference<RunState>? _last;

    private static void Postfix(RunManager __instance, bool isVictory)
    {
        try
        {
            var state = AccessTools.Property(typeof(RunManager), "State")?.GetValue(__instance) as RunState;
            if (state == null || (_last != null && _last.TryGetTarget(out var done) && ReferenceEquals(done, state))) return; // OnEnded can be called twice
            var me = LocalContext.GetMe(state);
            var track = me == null ? null : Epochs.Catalog.ForCharacter(me.Character.GetType());
            if (track == null) return;
            _last = new WeakReference<RunState>(state);
            var progress = Store.Get(track.Id);
            if (!__instance.IsAbandoned) Rules.RecordRun(progress, isVictory, state.AscensionLevel);
            var fresh = Rules.Claim(track.Epochs, progress);
            Store.Save(track.Id);
            if (fresh.Count > 0) UnlockScreen.Announce(track, fresh);
        }
        catch (Exception e) { MainFile.Logger.Info("Run-end hook failed: " + e.Message); }
    }
}
