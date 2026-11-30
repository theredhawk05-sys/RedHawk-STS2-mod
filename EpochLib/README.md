# EpochLib

Unlock challenges for modded Slay the Spire 2 characters. You list your epochs; EpochLib locks their cards, relics and
potions, tracks the challenges, announces unlocks and shows everything on a **Mod Unlocks** main-menu screen (one tab per
character).

It keeps its own save files (`user://epochlib/<track id>.txt`) and never touches the game's saves or timeline.

## Setup

1. Subscribe to [EpochLib on the Steam Workshop](https://steamcommunity.com/sharedfiles/filedetails/?id=3847704961).
2. Reference the dll in your `.csproj`. Do not ship a copy with your mod.

```xml
<ItemGroup>
  <Reference Include="EpochLib">
    <HintPath>PATH\TO\steamapps\workshop\content\2868840\3847704961\EpochLib.dll</HintPath>
    <Private>false</Private>
  </Reference>
</ItemGroup>
```

3. Add it to the `dependencies` in your mod manifest, so it loads first:

```json
{"id": "EpochLib", "min_version": "0.1.0"}
```

4. Add EpochLib as a required item on your own Workshop page.

## Register your epochs

Call this once from your `[ModInitializer]` method:

```csharp
using EpochLib;

Epochs.Register(new EpochTrack(
    Id: "MyMod",                       // unique; use your mod id
    Title: "My Character",             // tab name
    Character: typeof(MyCharacter),
    Epochs:
    [
        new("MYMOD1", "First Steps", "Three new cards.",
            [Requirement.Runs(1)],
            [typeof(CardA), typeof(CardB), typeof(CardC)]),

        new("MYMOD2", "Giant Slayer", "Two new relics.",
            [Requirement.EliteKills(5), Requirement.BossKills(2)],   // all must be met
            [typeof(RelicA), typeof(RelicB)]),

        new("MYMOD3", "Pyromaniac", "A new potion.",
            [Requirement.Counter("burn", 100, "Apply 100 Burn")],
            [typeof(PotionA)]),
    ]));
```

You do **not** need to change your card, relic or potion pools.

## Requirements

| Requirement | Met when |
|---|---|
| `Requirement.Runs(n)` | n runs finished with your character (abandoned runs do not count) |
| `Requirement.Wins(n)` | n runs won |
| `Requirement.AscensionWin(level)` | a run won at that ascension or higher |
| `Requirement.EliteKills(n)` | n elite fights won, across all runs |
| `Requirement.BossKills(n)` | n boss fights won, across all runs |
| `Requirement.Counter(key, n, label)` | your own counter reaches n |

## Custom challenges

Add to a counter from any of your cards, powers or relics:

```csharp
// inside a card's OnPlay
EpochLib.Epochs.AddProgress(Owner, "burn", 3);
```

Pass the player who did the thing. Calls for other co-op players are ignored, so you can call it from shared hooks.

## Other calls

- `Epochs.IsUnlocked("MyMod", "MYMOD1")`: has the local player unlocked it?
- `Epochs.IsLocked(typeof(CardA))`: only needed if you hand out items without using the pools.

## Rules to know

- **Unlocks apply from the next run.** Pools stay the same during a run.
- **Co-op unlocks everything.** Each player has different progress, and all games must build identical pools. Progress
  still counts in co-op.
- **Keep enough unlocked.** Leave some cards of every rarity (and some relics and potions) outside your epochs, or
  rewards can run out.
- **Never rename ids** after release (track, epoch or counter key); players would lose that progress.
- Unlocked epochs stay unlocked, even if you raise their requirements later.
- Moving from your own system? `LegacySavePath` imports a `runs=3;wins=1;seen=ID1,ID2` file once.

The dev console's `unlock all` (or `unlock epochs`) also unlocks every mod epoch.

To reset your progress while testing, delete `user://epochlib/<track id>.txt`
(Windows: `%APPDATA%\SlayTheSpire2\epochlib\`).
