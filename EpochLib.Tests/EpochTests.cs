using EpochLib;
using Xunit;

// stand-ins for a creator's card / relic classes
class CardA; class CardB; class RelicC; class Free; class Hero;

static class Make
{
    public static ModEpoch Epoch(string id, Type item, params Requirement[] needs) => new(id, id.ToUpper(), "text", needs, [item]);
    public static EpochTrack Track(string id, params ModEpoch[] epochs) => new(id, "Hero", typeof(Hero), epochs);
}

public class RequirementTests
{
    [Fact]
    public void BuiltInsReadTheirOwnCounter()
    {
        var p = new Progress { Runs = 3, Wins = 2, EliteKills = 5, BossKills = 1, BestAscension = 4 };
        p.Counters["burn"] = 40;
        Assert.True(Rules.IsMet(Requirement.Runs(3), p));
        Assert.False(Rules.IsMet(Requirement.Runs(4), p));
        Assert.True(Rules.IsMet(Requirement.Wins(2), p));
        Assert.True(Rules.IsMet(Requirement.EliteKills(5), p));
        Assert.False(Rules.IsMet(Requirement.BossKills(2), p));
        Assert.True(Rules.IsMet(Requirement.AscensionWin(4), p));
        Assert.False(Rules.IsMet(Requirement.AscensionWin(5), p));
        Assert.True(Rules.IsMet(Requirement.Counter("burn", 40, "Apply Burn"), p));
        Assert.False(Rules.IsMet(Requirement.Counter("other", 1, "Do it"), p));
    }

    [Fact]
    public void AscensionZeroNeedsAWin()
    {
        Assert.False(Rules.IsMet(Requirement.AscensionWin(0), new Progress()));
        var p = new Progress();
        Rules.RecordRun(p, won: true, ascension: 0);
        Assert.True(Rules.IsMet(Requirement.AscensionWin(0), p));
    }

    [Theory]
    [InlineData(0)]
    [InlineData(-3)]
    public void TargetsMustBePositive(int n)
    {
        Assert.Throws<ArgumentOutOfRangeException>(() => Requirement.Runs(n));
        Assert.Throws<ArgumentOutOfRangeException>(() => Requirement.Counter("k", n, "t"));
    }

    [Theory]
    [InlineData("")]
    [InlineData("a;b")]
    [InlineData("a=b")]
    [InlineData("a,b")]
    [InlineData("a:b")]
    public void CounterKeysCannotBreakTheSaveFile(string key) =>
        Assert.Throws<ArgumentException>(() => Requirement.Counter(key, 1, "t"));

    [Fact]
    public void Text()
    {
        var p = new Progress { Runs = 1, Wins = 7, BestAscension = 2 };
        Assert.Equal("Play 3 runs (1/3)", Rules.Text(Requirement.Runs(3), p));
        Assert.Equal("Win 1 run (1/1)", Rules.Text(Requirement.Wins(1), p));
        Assert.Equal("Defeat 2 elites (0/2)", Rules.Text(Requirement.EliteKills(2), p));
        Assert.Equal("Defeat 1 boss (0/1)", Rules.Text(Requirement.BossKills(1), p));
        Assert.Equal("Win a run on Ascension 5 or higher (best: 2)", Rules.Text(Requirement.AscensionWin(5), p));
        Assert.Equal("Win a run on Ascension 5 or higher (best: none)", Rules.Text(Requirement.AscensionWin(5), new Progress()));
        Assert.Equal("Apply 100 Burn (0/100)", Rules.Text(Requirement.Counter("burn", 100, "Apply 100 Burn"), p));
    }

    [Fact]
    public void FractionAveragesRequirements()
    {
        var e = Make.Epoch("e", typeof(CardA), Requirement.Runs(4), Requirement.Wins(2));
        Assert.Equal(0.75, Rules.Fraction(e, new Progress { Runs = 2, Wins = 9 }), 3);
        Assert.Equal(1.0, Rules.Fraction(Make.Epoch("f", typeof(CardA)), new Progress()), 3);
        var latched = new Progress();
        latched.Unlocked.Add("e");
        Assert.Equal(1.0, Rules.Fraction(e, latched), 3);
    }
}

public class ProgressTests
{
    static readonly ModEpoch[] Epochs =
    [
        Make.Epoch("a", typeof(CardA), Requirement.Runs(2)),
        Make.Epoch("b", typeof(CardB), Requirement.Wins(1), Requirement.EliteKills(1)),
    ];

    [Fact]
    public void AllRequirementsMustBeMet()
    {
        var p = new Progress { Wins = 1 };
        Assert.False(Rules.IsUnlocked(Epochs[1], p));
        p.EliteKills = 1;
        Assert.True(Rules.IsUnlocked(Epochs[1], p));
    }

    [Fact]
    public void ClaimReportsEachUnlockOnce()
    {
        var p = new Progress();
        Rules.RecordRun(p, won: false, ascension: 0);
        Assert.Empty(Rules.Claim(Epochs, p));
        Rules.RecordRun(p, won: false, ascension: 0);
        Assert.Equal(["a"], Rules.Claim(Epochs, p).Select(e => e.Id));
        Assert.Empty(Rules.Claim(Epochs, p));
    }

    [Fact]
    public void UnlockedStaysUnlockedWhenTheCreatorRaisesTheBar()
    {
        var p = new Progress { Runs = 2 };
        Rules.Claim(Epochs, p);
        Assert.True(Rules.IsUnlocked(Make.Epoch("a", typeof(CardA), Requirement.Runs(99)), p));
    }

    [Fact]
    public void RunsWinsAscensionAndKills()
    {
        var p = new Progress();
        Rules.RecordRun(p, won: true, ascension: 3);
        Rules.RecordRun(p, won: true, ascension: 1);
        Rules.RecordRun(p, won: false, ascension: 9);   // losses never raise the best ascension
        Assert.Equal((3, 2, 3), (p.Runs, p.Wins, p.BestAscension));
        Rules.RecordKill(p, boss: false);
        Rules.RecordKill(p, boss: true);
        Rules.RecordKill(p, boss: true);
        Assert.Equal((1, 2), (p.EliteKills, p.BossKills));
    }

    [Fact]
    public void CountersAddUpAndIgnoreNonPositive()
    {
        var p = new Progress();
        Rules.Add(p, "burn", 5);
        Rules.Add(p, "burn", 7);
        Rules.Add(p, "burn", -100);
        Assert.Equal(12, p.Counters["burn"]);
        Rules.Add(p, "burn", int.MaxValue);
        Assert.Equal(int.MaxValue, p.Counters["burn"]);   // no overflow
    }

    [Fact]
    public void SaveRoundTrip()
    {
        var p = new Progress { Runs = 5, Wins = 2, EliteKills = 3, BossKills = 1, BestAscension = 4 };
        p.Counters["burn"] = 40;
        p.Counters["dives"] = 2;
        p.Unlocked.Add("a");
        var q = Progress.Parse(p.Serialize());
        Assert.Equal((5, 2, 3, 1, 4), (q.Runs, q.Wins, q.EliteKills, q.BossKills, q.BestAscension));
        Assert.Equal(40, q.Counters["burn"]);
        Assert.Equal(2, q.Counters["dives"]);
        Assert.Equal(["a"], q.Unlocked);
    }

    [Fact]
    public void ReadsTheOldRedHawkSave()
    {
        var q = Progress.Parse("runs=5;wins=2;seen=REDHAWK1,REDHAWK3");
        Assert.Equal((5, 2, -1), (q.Runs, q.Wins, q.BestAscension));
        Assert.Equal(["REDHAWK1", "REDHAWK3"], q.Unlocked.Order());
    }

    [Theory]
    [InlineData(null)]
    [InlineData("garbage")]
    [InlineData("runs=x;wins=-4;asc=;counters=a,b:,:3;seen=")]
    public void BadSavesAreEmpty(string? text)
    {
        var q = Progress.Parse(text);
        Assert.Equal((0, 0, -1), (q.Runs, q.Wins, q.BestAscension));
        Assert.Empty(q.Counters);
        Assert.Empty(q.Unlocked);
    }
}

public class CatalogTests
{
    static EpochTrack Track() => Make.Track("hero",
        Make.Epoch("a", typeof(CardA), Requirement.Runs(1)),
        Make.Epoch("b", typeof(RelicC), Requirement.Wins(1)));

    [Fact]
    public void ItemsAreLockedUntilTheirEpochUnlocks()
    {
        var c = new EpochCatalog();
        c.Register(Track());
        var p = new Progress();
        Assert.Equal([typeof(CardA), typeof(RelicC)], c.LockedItems(_ => p).OrderBy(t => t.Name));
        p.Runs = 1;
        Assert.Equal([typeof(RelicC)], c.LockedItems(_ => p));
    }

    [Fact]
    public void AnItemInTwoEpochsNeedsOnlyOne()
    {
        var c = new EpochCatalog();
        c.Register(Make.Track("hero", Make.Epoch("a", typeof(CardA), Requirement.Runs(1)), Make.Epoch("b", typeof(CardA), Requirement.Wins(1))));
        Assert.Empty(c.LockedItems(_ => new Progress { Runs = 1 }));
    }

    [Fact]
    public void EachTrackHasItsOwnProgress()
    {
        var c = new EpochCatalog();
        c.Register(Track());
        c.Register(new EpochTrack("other", "Other", typeof(Free), [Make.Epoch("a", typeof(CardB), Requirement.Runs(1))]));
        var locked = c.LockedItems(id => new Progress { Runs = id == "hero" ? 1 : 0 });
        Assert.Contains(typeof(CardB), locked);
        Assert.DoesNotContain(typeof(CardA), locked);
        Assert.Equal("other", c.ForCharacter(typeof(Free))!.Id);
        Assert.Null(c.ForCharacter(typeof(CardA)));
    }

    [Fact]
    public void RejectsMistakesWithAClearError()
    {
        var c = new EpochCatalog();
        c.Register(Track());
        Assert.Throws<ArgumentException>(() => c.Register(Track()));                                   // same id
        Assert.Throws<ArgumentException>(() => c.Register(new EpochTrack("x", "X", typeof(Hero), [])));   // same character
        Assert.Throws<ArgumentException>(() => c.Register(new EpochTrack("../bad", "X", typeof(Free), [])));
        Assert.Throws<ArgumentException>(() => c.Register(new EpochTrack("x", "X", typeof(Free),
            [Make.Epoch("a", typeof(CardA)), Make.Epoch("a", typeof(CardB))])));                       // duplicate epoch id
        Assert.Throws<ArgumentException>(() => c.Register(new EpochTrack("x", "X", typeof(Free), [Make.Epoch("a;b", typeof(CardA))])));
        Assert.Single(c.Tracks);
    }
}

public class LockModeTests
{
    static readonly HashSet<Type> Live = [typeof(CardA)];
    static readonly HashSet<Type> Snapshot = [typeof(CardA), typeof(CardB)];

    [Fact]
    public void OutsideARunTheLatestProgressCounts() =>
        Assert.False(LockRules.IsLocked(typeof(CardB), RunKind.None, Snapshot, () => Live));

    [Fact]
    public void DuringASoloRunUnlocksWaitForTheNextRun() =>
        Assert.True(LockRules.IsLocked(typeof(CardB), RunKind.Solo, Snapshot, () => Live));

    [Fact]
    public void CoopUnlocksEverythingSoAllPlayersSeeTheSamePools() =>
        Assert.False(LockRules.IsLocked(typeof(CardA), RunKind.Coop, Snapshot, () => Live));
}

public class NameTests
{
    [Theory]
    [InlineData("Wildfire", "Wildfire")]
    [InlineData("HawksFeather", "Hawks Feather")]
    [InlineData("WrathOfTheFireball", "Wrath Of The Fireball")]
    public void Humanize(string type, string expected) => Assert.Equal(expected, Rules.Humanize(type));
}

public class UnlockAllTests
{
    [Fact]
    public void UnlockAllOpensEveryEpochAndReturnsOnlyNewOnes()
    {
        var a = Make.Epoch("a", typeof(CardA), Requirement.Runs(1));
        var b = Make.Epoch("b", typeof(CardB), Requirement.Wins(5));
        var c = Make.Epoch("c", typeof(RelicC), Requirement.Counter("burn", 100, "Apply Burn"));
        var p = new Progress { Runs = 2 };
        p.Unlocked.Add("a");

        var fresh = Rules.UnlockAll([a, b, c], p);

        Assert.Equal(["b", "c"], fresh.Select(e => e.Id));
        Assert.True(Rules.IsUnlocked(b, p));
        Assert.True(Rules.IsUnlocked(c, p));
        Assert.Equal(2, p.Runs); // real stats untouched
        Assert.Empty(Rules.UnlockAll([a, b, c], p));
        Assert.Contains("c", Progress.Parse(p.Serialize()).Unlocked); // survives a save
    }
}
