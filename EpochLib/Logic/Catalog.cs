namespace EpochLib;

/// <summary>Every registered track.</summary>
public sealed class EpochCatalog
{
    private readonly List<EpochTrack> _tracks = new();

    public IReadOnlyList<EpochTrack> Tracks => _tracks;

    /// <summary>Adds a track, rejecting mistakes up front.</summary>
    public void Register(EpochTrack track)
    {
        Ids.CheckFileName(track.Id);
        if (_tracks.Any(t => string.Equals(t.Id, track.Id, StringComparison.OrdinalIgnoreCase)))
            throw new ArgumentException($"A track with id '{track.Id}' is already registered.");
        if (_tracks.Any(t => t.Character == track.Character))
            throw new ArgumentException($"{track.Character.Name} already has an epoch track.");
        var seen = new HashSet<string>();
        foreach (var e in track.Epochs)
        {
            Ids.Check(e.Id, "Epoch id");
            if (!seen.Add(e.Id)) throw new ArgumentException($"Epoch id '{e.Id}' is used twice in track '{track.Id}'.");
        }
        _tracks.Add(track);
    }

    public EpochTrack? ForCharacter(Type character) => _tracks.FirstOrDefault(t => t.Character == character);

    /// <summary>Item types that belong to some epoch and to no unlocked one.</summary>
    public HashSet<Type> LockedItems(Func<string, Progress> progressOf)
    {
        var locked = new HashSet<Type>();
        var open = new HashSet<Type>();
        foreach (var track in _tracks)
        {
            var progress = progressOf(track.Id);
            foreach (var e in track.Epochs)
                (Rules.IsUnlocked(e, progress) ? open : locked).UnionWith(e.Items);
        }
        locked.ExceptWith(open);
        return locked;
    }
}

public enum RunKind { None, Solo, Coop }

public static class LockRules
{
    /// <summary>
    /// Outside a run: current progress. Solo run: what was locked when it started (stable pools; unlocks apply next run).
    /// Co-op: nothing is locked, because every player's game must build identical pools and progress differs per player.
    /// </summary>
    public static bool IsLocked(Type item, RunKind run, IReadOnlySet<Type> runStartLocks, Func<IReadOnlySet<Type>> currentLocks) => run switch
    {
        RunKind.Coop => false,
        RunKind.Solo => runStartLocks.Contains(item),
        _ => currentLocks().Contains(item),
    };
}
