# RedHawk: Slay the Spire 2 character mod (handoff)

You are picking up a playable-character mod for **Slay the Spire 2** (Godot 4 + C#/.NET, NOT the StS1 Java/ModTheSpire route).
Character: **RedHawk (Koya Hidaki)**, a fire-powered hero with wings, from the owner's own story *RedHawk: Origins*.
Current version: **v0.3.0** (Workshop, friends-only). Mod id `RedHawkMod`, character id `REDHAWKMOD-RED_HAWK`, colour `#d9381e`, HP 75.

## 1. Where things are
- Repo: `Documents\redhawk-sts-mod` (git, branch **workshop-release**, no remote; also `main`, `redhawk-idle-anims`).
- Game: `C:\Program Files (x86)\Steam\steamapps\common\Slay the Spire 2` (main branch v0.111.x; character mods may need the beta branch).
- Toolchain: .NET 9 SDK, `Alchyr.Sts2.Templates`, **BaseLib** v3.4.8 (+ BaseLibCompatibilityHelper), MegaDot 4.5.1 mono at `C:\megadot\MegaDot_v4.5.1-stable_mono_win64.exe` (GodotPath in `Directory.Build.props`), `ilspycmd` for decompiling `sts2.dll` / BaseLib, Python + Pillow for art tools.
- Game log: `%APPDATA%\SlayTheSpire2\logs\godot.log` (replaced on relaunch, read it before the user restarts).

Key docs in the repo (read these first):
- `DOSSIER.md`: canon powers from the story. Every mechanic must come from canon; don't invent lore.
- `CARD_ROADMAP.md`: full card list, design yardstick, and per-batch status/decisions (sections 6-6q).
- `PLAYTEST.md`: in-game checklist, A-K. Most items are still unticked.
- `SOUNDS.md`: sound effect sources. `workshop/`: upload folder, `workshop.json`, description, showcase art.

## 2. Project layout
```
RedHawkMod/                 Godot project + csproj (dotnet build / publish)
  RedHawkModCode/
    MainFile.cs             mod entry, Harmony patches registered
    Character/              RedHawk.cs (character def), card/relic/potion pools, merchant spine patch,
                            energy counter patch, Ancient dialogue patch
    Cards/                  one file per card; bases RedHawkModCard, RedHawkSimmerCard, RedHawkTeamCard
    Powers/                 Burn, Flight, FireIntercept (named to avoid base InterceptPower), + ~25 build powers
    Relics/ Potions/        13 relics, 6 potions
    Threat/                 ThreatReader (tier + Weak Spot), InterceptTracker (per-combat stats)
    Logic/                  PURE rules (no Godot), all unit-tested: BurnFlightRules, ItemRules, VfxTiming,
                            BodyAnimRules, CardAnimRules, KeywordRules, SfxRules, AncientDialogueRules...
    Vfx/                    HandShot (shoot anim on every card), RedHawkCardVfx (per-card effects),
                            FlightHover, BurnAura, InterceptRing, Simmer/Flight popups, CardArtHover
    Audio/ Keywords/ Epochs/
  RedHawkMod/localization/eng/*.json, images/, scenes/ (generated, see tools)
RedHawkMod.Tests/           xUnit tests for Logic/ (250+ pass)
EpochLib/ (+ .Tests)        separate library mod: unlock timeline ("Mod Unlocks" menu); RedHawk depends on it
tools/                      Python generators: gen_cards.py, gen_loc.py, gen_art.py, make_idle.py,
                            redhawk_anims.py, redhawk_death.py, vfx_cards.py, make_workshop_art.py, test_*.py
art/                        source art (turnaround, outfit), preview GIFs
```

Build & deploy:
- `dotnet build` (in RedHawkMod), `dotnet test` (tests).
- `dotnet publish` exports `RedHawkMod.pck` and copies dll/json/pck to the game's `mods\RedHawkMod`. A headless exit code -1 warning is normal.
- Regenerate content: `python tools/gen_cards.py`, `python tools/gen_loc.py`, `python tools/gen_art.py`.
- Body rigs: `python tools/make_idle.py <idle.ora> <fly idle.ora> <attack.ora> <fly attack.ora>` (source .ora files are in Downloads).
- VFX gallery preview: launch config `vfx-gallery` -> `/cards/index.html`.

Release model: ship only RedHawkMod; depend on Workshop BaseLib (3737335127) and EpochLib (3847704961). The manual `mods\BaseLib` copy is local dev only. Uploading to Workshop is the owner's action.

## 3. What's in it
**Mechanics (5, all canon-driven):**
1. **Burn** (enemy DoT): ticks at end of enemy turn, then loses a quarter (rounded down). Burn 5+ = *Scorched* (+25% from your attacks), 10+ = *Blazing* (tick spreads 2 Burn). Flight no longer stops decay (2026-11-29).
2. **Flight** (player): each enemy hit is halved and spends 1 stack; also spent as ammo (Dive, Skyfall). Fly idle + 90px lift while active.
3. **Intercept N**: next N hits do 0 damage; attacker gets Burn = quarter of the hit (min 1). Loses half its stacks after each enemy turn.
4. **Simmer**: Retain cards that grow each turn held, reset on play.
5. **Threat tier** F-A from enemy intent damage (0 / 1-5 / 6-10 / 11-15 / 16-25 / 26+). **Weak Spot** = HP <= 30% or Burn 5+.

**Content:** 95 cards (4 Basic, 20 Common, 38 Uncommon, 27 Rare, 2 Ancient + 4 co-op team cards), each with generated animated art and its own VFX.
Starter: 4x Fireball, 4x Flame Shield, Ignite, Talon Dash. Starter relic Ashes of the Master (2 Flight at combat start) -> Embers of the Master after Act 1 boss.
13 relics (2 starter, 6 build relics incl. Kouji's Watch, 5 "boss" relics as Rare: Shockwave Core, Wings of Living Fire, Instinct Flame, Five-Hour Candle, Anomaly Tracker). 6 potions.

**Presentation:** layered Godot rig (`scenes/creature_visuals/redhawk.tscn`): ground idle, fly idle, shoot / fly_shoot on every card (palm `Hand` marker; the animation draws NO fire, card VFX are the fire), death (burns to ash) + revive, shop and rest-site poses, own energy counter, burning-city character select, map marker, keyword tooltips + visuals, sound effects, unique Ancient dialogue, 6-epoch unlock timeline via EpochLib.

**Confirmed in game:** character loads; shoot animation on every card works. **Almost everything else is unverified in game** (see PLAYTEST.md).

## 4. Current state / uncommitted work
Last commit: `e52505f Flight no longer stops Burn decay`. There are **uncommitted changes in ~18 files** (boss relic art incl. Anomaly Tracker/Five-Hour Candle/Instinct Flame/Shockwave Core/Wings of Living Fire, relic + ancient localization, Simmer/Burn/Flight/Intercept/ThreatReader tweaks, gen_art/gen_loc, new `KeywordVfxRulesTests.cs` and `SfxRulesTests.cs`). Run `git status` / `git diff`, run tests, then commit before new work.

## 5. What still needs doing (priority order)
1. **Commit the pending work** after `dotnet test` passes and a publish succeeds.
2. **In-game playtest pass** using PLAYTEST.md. Biggest open questions:
   - Does Intercept trigger at all on 0-damage hits (relies on `AfterDamageReceived` firing)? Cinder Aura, Pyre Guard, Instinct Flame depend on it.
   - Do Ancient-rarity cards (White Heat, Master's Flame) ever appear?
   - Simmer growth text updates, Five Hours cost drop/reset, Kouji's Lesson/Meditation keep the hand.
   - Relics/potions actually show in RedHawk rewards/shops; potion outlines; epoch locks hide items.
   - Card VFX timing/anchors (section K), no polygon/triangulation error spam in the log.
   - Co-op team cards and revive (needs a second player).
3. **Balance pass 2** from real fights (pass 1 was on paper; target slightly above base StS2).
4. **Canon questions for the owner (ask, don't guess):** what the Master's power is called; whether Ankoku is an Act boss later.
5. Possible later: custom enemies/boss from the cast (Ankoku, shadow zombies, gem monsters); refine the Mod Unlocks screen against the real timeline; publish v0.4.0 changelog + Workshop update.

## 6. Rules for working with this owner
- Ask questions first, then propose a model; show a short plan for big tasks.
- **Tests first** for logic: pure rules go in `Logic/` with xUnit tests written from the requirement.
- Verify before saying done (build, tests, and in-game where possible; read godot.log yourself).
- Art: animate the owner's art faithfully (turnaround/outfit sheets and .ora layers). No redraws, no extra fire on the body animation.
- Every new card/mechanic must trace to a canon beat in DOSSIER.md. Story mysteries (e.g. guards saying "Koya", Kouji's lie) are intentional: don't flag them.
- Update CARD_ROADMAP.md (new 6x section) and PLAYTEST.md with every feature.
