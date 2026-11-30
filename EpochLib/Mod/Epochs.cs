using Godot;
using MegaCrit.Sts2.Core.Context;
using MegaCrit.Sts2.Core.Entities.Players;
using MegaCrit.Sts2.Core.Multiplayer.Game;
using MegaCrit.Sts2.Core.Runs;

namespace EpochLib;

/// <summary>The public entry point for mods.</summary>
public static class Epochs
{
    internal static readonly EpochCatalog Catalog = new();
    private static RunKind _runKind = RunKind.None;
    private static HashSet<Type> _runStartLocks = new();

    /// <summary>
    /// Adds your character's epochs. Call once from your mod initializer. Items listed in locked epochs are removed from
    /// card rewards, shops, relic and potion drops automatically; you do not need to override anything in your pools.
    /// </summary>
    /// <exception cref="ArgumentException">Duplicate or invalid ids.</exception>
    public static void Register(EpochTrack track)
    {
        Catalog.Register(track);
        MainFile.Logger.Info($"Registered epoch track '{track.Id}' ({track.Epochs.Length} epochs)");
    }

    /// <summary>
    /// Adds to a custom <see cref="Requirement.Counter"/> of the player's character. Safe to call from game hooks:
    /// it ignores other players in co-op and characters without a track. The unlock is announced when the run ends.
    /// </summary>
    public static void AddProgress(Player player, string key, int amount = 1)
    {
        try
        {
            if (amount <= 0 || !LocalContext.IsMe(player)) return;
            var track = Catalog.ForCharacter(player.Character.GetType());
            if (track == null) return;
            Rules.Add(Store.Get(track.Id), key, amount);
            Store.Save(track.Id);
        }
        catch (Exception e) { MainFile.Logger.Info($"AddProgress({key}) failed: {e.Message}"); }
    }

    /// <summary>True when the local player has unlocked that epoch.</summary>
    public static bool IsUnlocked(string trackId, string epochId) =>
        Catalog.Tracks.FirstOrDefault(t => t.Id == trackId)?.Epochs.FirstOrDefault(e => e.Id == epochId) is { } epoch
        && Rules.IsUnlocked(epoch, Store.Get(trackId));

    /// <summary>
    /// True when this card, relic or potion class is currently held back by an epoch. Always false in co-op.
    /// Only needed if your mod hands out items without going through the card, relic or potion pools.
    /// </summary>
    public static bool IsLocked(Type item) => LockRules.IsLocked(item, CurrentRun(), _runStartLocks, CurrentLocks);

    private static HashSet<Type> CurrentLocks() => Catalog.LockedItems(Store.Get);

    private static RunKind CurrentRun() => RunManager.Instance?.IsInProgress == true ? _runKind : RunKind.None;

    internal static void RunStarting(INetGameService net)
    {
        _runKind = net.Type.IsMultiplayer() ? RunKind.Coop : RunKind.Solo;
        _runStartLocks = CurrentLocks();
    }
}

/// <summary>One save file per track in user://epochlib/. Never touches the game's saves.</summary>
internal static class Store
{
    private static readonly Dictionary<string, Progress> Cache = new();

    private static string PathFor(string trackId) => $"user://epochlib/{trackId}.txt";

    public static Progress Get(string trackId)
    {
        if (Cache.TryGetValue(trackId, out var cached)) return cached;
        var legacy = Epochs.Catalog.Tracks.FirstOrDefault(t => t.Id == trackId)?.LegacySavePath;
        string path = PathFor(trackId);
        bool import = !Godot.FileAccess.FileExists(path) && legacy != null && Godot.FileAccess.FileExists(legacy);
        var progress = Progress.Parse(Read(import ? legacy! : path));
        Cache[trackId] = progress;
        if (import) Save(trackId);
        return progress;
    }

    private static string? Read(string path)
    {
        try
        {
            if (!Godot.FileAccess.FileExists(path)) return null;
            using var f = Godot.FileAccess.Open(path, Godot.FileAccess.ModeFlags.Read);
            return f.GetAsText();
        }
        catch (Exception e) { MainFile.Logger.Info($"Could not read {path}: {e.Message}"); return null; }
    }

    public static void Save(string trackId)
    {
        try
        {
            DirAccess.MakeDirRecursiveAbsolute("user://epochlib");
            using var f = Godot.FileAccess.Open(PathFor(trackId), Godot.FileAccess.ModeFlags.Write);
            f.StoreString(Cache[trackId].Serialize());
        }
        catch (Exception e) { MainFile.Logger.Info($"Could not save {trackId}: {e.Message}"); }
    }
}
