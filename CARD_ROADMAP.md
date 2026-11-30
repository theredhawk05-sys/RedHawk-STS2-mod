# RedHawk card roadmap v2 (91 cards, original mechanics)

v1 copied ideas (Orbs = Defect, self-damage = Ironclad). v2 uses the base game only as a **yardstick for quantity, type split, cost curve and numbers**.
Every mechanic below comes from a canon beat in DOSSIER.md.

## 1. Yardstick: how the base game is built (counted from the decompiled card pools)
Same skeleton for all five characters: **4 Basic + 20 Common + 38 Uncommon + 27 Rare + 2 Ancient = 90-91**.

| Rarity | Count | Type split (per character, average) | Cost curve | Power level (median) |
|---|---|---|---|---|
| Basic | 4 | Strike, Defend + 2 class cards | all 0-1 | Strike 6, Defend 5 |
| Common | 20 | 11 Attack / 9 Skill, **no Powers** | 70% cost 1, 17% cost 0, 12% cost 2 | 7 damage per energy, 6 block per energy |
| Uncommon | 38 | ~11 Attack / 18 Skill / 9 Power | 55% cost 1, 20% cost 0, 18% cost 2, 6% cost 3 | 6.9 damage per energy, 5.8 block per energy |
| Rare | 27 | ~7 Attack / 10 Skill / 10 Power | 0: 19%, 1: 40%, 2: 30%, 3: 16% | rares are cheap-or-huge: 5 damage per energy but build-defining |
| Ancient | 2 | Powers that define a run | 3 | run-defining |

Design rules taken from that: Commons teach the mechanic and are never Powers; Uncommons convert and enable (most Skills, first Powers);
Rares are build-around Powers/finishers; each mechanic gets ~16 cards across all rarities so one run can commit to it;
two or more bridge cards let two builds merge.

## 2. RedHawk mechanics (all original, all canon-driven)
1. **Burn** (existing, enemy DoT, ticks at end of enemy turn, -2 per tick, no decay while owner has Flight). New identity: **thresholds**.
   Burn 5+ = *Scorched*: your attacks deal +25% to it. Burn 10+ = *Blazing*: each tick also gives 2 Burn to another enemy.
2. **Flight** (existing): each enemy hit that reaches you is halved and spends 1 stack. Stacks are also spent as ammo (Dive, Skyfall).
3. **Intercept N** (canon: fire shield burns a bullet out of the air): the next N enemy attack hits against you are burned away (0 damage);
   each intercepted hit gives the attacker Burn equal to a quarter of its damage. Cleaner than Block, cannot be gained from Dexterity.
4. **Simmer** (canon: fireball grows into a shockwave; 5-hour Sit Still): a Simmer card with **Retain** gains +X (damage/block/hits) for every turn
   it stays in your hand, and resets when played. Patience is the build: you choose which cards to hold.
5. **Threat Tier** (canon: Kouji's Watch scans threats F to A): each enemy shows a tier from its next-turn damage:
   F = no attack (0), E = 1-5 (1), D = 6-10 (2), C = 11-15 (3), B = 16-25 (4), A = 26+ (5). Read cards scale with it, and **Weak Spot**
   (canon gem-smash) is any enemy at 30% HP or less, or with Burn 5+.

Build map: **Burn** (damage over time, spread, detonate) / **Flight** (evasion + spend for damage) / **Intercept** (counter-defence, Burn from attackers) /
**Simmer** (hold-and-release, big retained hits) / **Threat** (read the enemy, finishers). Bridges: Intercept feeds Burn; (Flight no longer stops Burn decay, 2026-11-29);
Simmer cards carry Burn; Threat scales Intercept and Weak Spot reads Burn 5+.

## 3. Existing 11 (keep)
Basic: Fireball (A), Talon Dash (A), Flame Shield (S), Ignite (S). Common: Flame Orbs (A, plain 3-hit attack, no Orb system), Shockwave (A), Fire Wings (S).
Uncommon: Detonate (A), Fan the Flames (S), Dive (A). Rare: Wings Form (P).

## 4. New cards: 80. Targets from the table: Common 17 (9A 8S), Uncommon 35 (9A 17S 9P), Rare 26 (8A 9S 9P), Ancient 2 (P).
Format: **Name** (cost, type): effect. C/U/R/A = rarity. Numbers are first-pass; scale with the benchmarks above.

### Burn (16)
- C **Cinder Toss** (1,A): 5 dmg, 3 Burn. C **Spark Volley** (1,A): 2 dmg x2, 1 Burn per hit. C **Smolder** (0,S): 2 Burn, Retain. C **Kindle** (1,S): 4 Burn.
- U **Wildfire** (2,A): 6 dmg, copy half the target's Burn to all other enemies. U **Scorching Ray** (1,A): 7 dmg; 14 if target has Burn 5+. U **Backdraft** (1,S): trigger the target's Burn now, no decay. U **Ember Storm** (2,S): 2 Burn to all, draw 1. U **Heat Haze** (1,S): 2 Burn and Weak. U **Slow Roast** (1,P): end of turn, 1 Burn to a random enemy. U **Lingering Flame** (1,P): Burn on enemies with 6+ no longer decays.
- R **Conflagration** (2,A): every enemy takes damage equal to its Burn, Exhaust. R **Meltdown** (3,A): 3x the target's Burn as damage, remove it. R **Flashover** (1,S): double Burn on all enemies, Exhaust. R **Everburn** (2,P): Burn never decays. R **Flashpoint** (1,P): whenever you apply Burn, deal 2 damage.

### Flight (16)
- C **Swoop** (1,A): 7 dmg, 3 block if you have Flight. C **Feather Dart** (0,A): 4 dmg, Retain. C **Updraft** (1,S): 4 block, 1 Flight. C **Wing Guard** (1,S): 6 block, +3 with Flight.
- U **Pinion Barrage** (1,A): one hit of 3 dmg per Flight (min 1), keeps the Flight. U **Talon Flurry** (1,A): 3 dmg x4. U **Hawk's Eye** (1,S): draw cards equal to Flight (max 3). U **Slipstream** (0,S): 1 Flight, next card costs 1 less. U **Lift Off** (1,S): 3 Flight, Exhaust. U **Tailwind** (1,P): start of turn, gain 1 Flight if you have none. U **Thermal** (1,P): start of turn, +1 Flight per 5 total enemy Burn.
- R **Skyfall** (2,A): 10 dmg +4 per Flight, spend all. R **Stormfront** (3,S): 5 Flight, 3 Burn to all. R **Wingspan** (1,S): double your Flight, Exhaust. R **Ascendant** (2,P): Flight reduces hits to a third. R **Apex Predator** (1,P): attacks +3 dmg while you have Flight.

### Intercept (16)
- C **Searing Counter** (1,A): 5 dmg, Intercept 1. C **Flame Screen** (1,S): Intercept 1. C **Cinder Wall** (1,S): 6 block; attackers get 2 Burn this turn.
- U **Retaliate** (1,A): damage = damage you intercepted this combat/2 (min 6). U **Sear the Air** (1,S): Intercept 2, Exhaust. U **Bullet Burn** (0,S): Intercept 1, Retain. U **Mirror Flame** (2,S): Intercept 2, 8 block. U **Scald** (1,S): 6 block; 3 Burn to every enemy that intends to attack. U **Cinder Aura** (1,P): whenever you Intercept, draw 1. U **Ring of Fire** (2,P): start of turn, gain Intercept 1.
- R **Returned to Sender** (2,A): 3 dmg per hit you have intercepted this combat. R **Wall of Flame** (2,S): Intercept 3, Exhaust. R **Blaze Net** (3,S): Intercept 5, Exhaust. R **Pyre Guard** (2,P): each Intercept also gives 4 block. R **Phoenix Rebirth** (3,P): once per combat, when you would die, heal to 50% and gain Intercept 3.

### Simmer (16)
- C **Slow Fireball** (1,A): 6 dmg, Retain, Simmer +3. C **Banked Strike** (1,A): 5 dmg, Retain, Simmer +2. C **Sit Still** (1,S): 5 block, Retain, Simmer +3 (canon joke).
- U **Gathering Blast** (2,A): 10 dmg to all, Retain, Simmer +4. U **Pressure Wave** (1,A): 8 dmg, Retain, Simmer +2. U **Steady Breath** (1,S): 6 block, Retain, Simmer +2. U **Meditation** (1,S): Retain your hand this turn. U **Hold the Flame** (0,S): a card in hand gains Simmer +3 now. U **Patient Flame** (1,P): Retained cards give 2 Burn when played. U **Pilot Light** (1,P): at end of turn Retained cards gain Simmer +1 extra.
- R **Wrath of the Fireball** (2,A): 12 dmg, Retain, Simmer +6. R **Shockwave Rising** (3,A): 20 dmg to all, Retain, Simmer +8, Exhaust. R **Five Hours** (1,S): Retain, costs 1 less per turn retained (min 0). R **Deep Focus** (0,S): next turn +2 energy, Retain your hand, Exhaust. R **Kouji's Lesson** (2,P): Retain your whole hand.

### Threat (15)
- C **Scan Strike** (1,A): 4 dmg +2 per Threat tier of the target. C **Gem Smash** (1,A): 7 dmg, double vs Weak Spot. C **Threat Check** (0,S): draw 1, 1 block per tier of your most dangerous enemy.
- U **Crack the Gem** (2,A): 14 dmg, Exhaust, kills a Weak Spot enemy under 15 HP. U **Pick Your Moment** (1,A): 7 dmg, double if target is tier C or higher. U **Mark the Weak Spot** (1,S): target counts as Weak Spot this turn. U **Threat Assessment** (1,S): block = 2x total Threat of all enemies. U **Stare Down** (1,S): the highest-Threat enemy gets Weak 2 and Burn 2. U **Kouji's Tip** (0,S): draw 2, discard 1. U **Threat Scanner** (1,P): start of turn, enemies at tier C or higher get 2 Burn.
- R **Final Gem** (3,A): 30 dmg vs Weak Spot, else 15. R **Ankoku's Shadow** (3,A): 18 dmg, Weak and Vulnerable, 5 Burn. R **Sunpo Gem** (0,S): +2 energy, draw 2, Exhaust. R **Full Scan** (1,S): for the rest of combat, your attacks deal +1 per Threat tier of their target, Exhaust. R **Order of the Aviators** (2,P): first Skill each turn costs 0. R **Master's Eye** (2,P): attacks +1 dmg per Threat tier of the target.

### Ancient (2)
- A **White Heat** (3,P): Fireball, Flame Orbs, Shockwave cost 0 and apply double Burn. A **Master's Flame** (3,P): every turn gain 1 Flight, Intercept 1 and give a random enemy 2 Burn.

## 5. Work needed
New code once: Intercept power (hit-negation + Burn on attacker), Simmer (Retain growth hook), Threat Tier helper (reads enemy intent damage),
Weak Spot helper, Burn threshold effects (Scorched/Blazing). About 14 new Powers, each with an icon. Tests first for the pure rules in RedHawkMod.Tests
(tier bands, Weak Spot threshold, Simmer growth/reset, Intercept Burn, Burn thresholds). Art for each card from tools/gen_art.py.
Order: (1) mechanics + 17 Commons, (2) Burn and Flight Uncommons/Rares, (3) Intercept, (4) Simmer, (5) Threat + Ancients, tuning in real fights after each batch.

## 6. Batch 1 status (implemented)
17 Commons done (card counts unchanged). Code: `FireInterceptPower` (named to avoid the base game's InterceptPower), `CinderWallPower`, `RedHawkSimmerCard`, `ThreatReader`, Burn Scorched/Blazing in `BurnPower`. Rules + tests in `Logic/BurnFlightRules.cs`, `RedHawkMod.Tests/Batch1RulesTests.cs`.
Tuning notes: Intercept Burn = quarter of the hit, minimum 1; Blazing spreads to the other enemy with the least Burn; Flame Screen upgrade = cost 0. Intercept relies on AfterDamageReceived firing for 0-damage hits: confirm in game.
Regenerate: `python tools/gen_cards.py`, `python tools/gen_loc.py`, `python tools/gen_art.py --sheet out.png`.

## 6b. Batch 2 status (implemented, needs in-game verification)
All 24 Burn/Flight Uncommons+Rares from section 4. New powers (all derive RedHawkModPower): `SlowRoastPower`, `LingeringFlamePower`, `EverburnPower` (both only checked by `BurnPower`), `FlashpointPower`, `TailwindPower`, `ThermalPower`, `AscendantPower` (checked by `FlightPower`), `ApexPredatorPower`, `SlipstreamPower`. Rules + tests: `Logic/BurnFlightRules.cs`, `RedHawkMod.Tests/Batch2RulesTests.cs`.
Tuning notes / decisions: Wildfire copies half the target's Burn rounded up; Scorching Ray's doubling stacks with Scorched's +25% (7 -> ~17); Backdraft, Conflagration deal Unblockable|Unpowered damage like a tick; Meltdown/Skyfall use Unpowered/Move; Pinion Barrage with 0 Flight is a 3-damage hit (min 1 Flight's worth); Hawk's Eye max draw 3; Slipstream ignores the card that applied it and wears off after the next card; Flashpoint triggers on Burn applied by you (not ticks or Blazing spread); Lingering Flame threshold is 6+ before the tick. Upgrades: Powers marked with a number gain +1, marker powers (Lingering Flame, Everburn, Ascendant), Tailwind, Thermal, Backdraft, Conflagration, Flashover, Wingspan cost -1.
Needs in-game checks: Slipstream cost reduction display/removal, Flashpoint (AfterPowerAmountChanged `amount` is the delta), Slow Roast random target, Ascendant third-hit math, Apex Predator additive damage, Everburn/Lingering vs Flight on Burn tick, Thermal/Tailwind turn start, new VFX anchors.

## 6c. Batch 3 status (Intercept Uncommons/Rares, implemented, needs in-game verification)
12 cards: Retaliate, Sear the Air, Bullet Burn, Mirror Flame, Scald, Cinder Aura, Ring of Fire (U); Returned to Sender, Wall of Flame, Blaze Net, Pyre Guard, Phoenix Rebirth (R). New: `InterceptTracker` (per-combat intercepted hits/damage, `Threat/InterceptTracker.cs`, pure `InterceptStats` in `Logic/BurnFlightRules.cs`), powers `CinderAuraPower`, `PyreGuardPower` (both checked by `FireInterceptPower`), `RingOfFirePower`, `PhoenixRebirthPower`. Tests: `RedHawkMod.Tests/Batch3RulesTests.cs`.
Decisions: Retaliate = max(Min 6, intercepted damage / 2); Returned to Sender = 3 x intercepted hits; Scald burns enemies whose next-turn intent damage > 0; Phoenix Rebirth prevents death once (ShouldDie), heals 50% max HP, gives Intercept 3, then removes itself; Pyre Guard block is Unpowered.
Needs in-game checks: tracker resets between combats; Phoenix Rebirth ShouldDie/AfterPreventingDeath on the player creature; Cinder Aura draw and Pyre Guard block firing on intercepted 0-damage hits (depends on AfterDamageReceived firing, same open question as batch 1); Scald intent read.

## 6d. Batch 4 status (Simmer Uncommons/Rares, implemented, needs in-game verification)
12 cards: Gathering Blast, Pressure Wave, Steady Breath, Meditation, Hold the Flame, Patient Flame, Pilot Light (U); Wrath of the Fireball, Shockwave Rising, Five Hours, Deep Focus, Kouji's Lesson (R). New powers: `PatientFlamePower`, `PilotLightPower` (AfterFlush on retained cards), `KoujisLessonPower` (ShouldFlush false). `RedHawkSimmerCard.SimmerBoost(n)` added. Rules + tests: `SimmerRules.Boost`, `RetainRules` in `Logic/BurnFlightRules.cs`, `RedHawkMod.Tests/Batch4RulesTests.cs` (132 tests pass).
Decisions: Meditation and Deep Focus reuse the base game's `RetainHandPower` (1 turn); Deep Focus uses `EnergyNextTurnPower`. Hold the Flame boosts ALL Simmer cards in hand (+2, upgrade +3), not a chosen card (avoids a selection prompt). Five Hours had no effect in the roadmap: now cost 3, 12 Block + Intercept 2, Retain, costs 1 less per turn retained (min 0, via AddUntilPlayed, so it resets on play); upgrade +4 Block. Patient Flame triggers on any played card that has Retain (not only ones actually held over); burns the target, or all enemies if untargeted. Pilot Light adds its stacks of extra Simmer to retained Simmer cards at end of turn. Upgrades: Simmer attacks/blocks +2..+5 base, Meditation/Pilot Light/Kouji's Lesson cost -1, Patient Flame +1, Deep Focus +1 Energy.
Needs in-game checks: Five Hours cost display, drop and reset after play; Kouji's Lesson and Meditation actually keep the whole hand (ShouldFlush); Pilot Light AfterFlush fires and Simmer values update on the card text; Hold the Flame text refresh; Deep Focus energy next turn; Patient Flame on AoE/untargeted cards; new VFX anchors.

## 6e. Batch 5 status (Threat Uncommons/Rares + 2 Ancients, implemented, needs in-game verification)
15 cards: Crack the Gem, Pick Your Moment, Mark the Weak Spot, Threat Assessment, Stare Down, Kouji's Tip, Threat Scanner (U); Final Gem, Ankoku's Shadow, Sunpo Gem, Full Scan, Order of the Aviators, Master's Eye (R); White Heat, Master's Flame (Ancient). All 91 cards now exist. New powers: `WeakSpotMarkPower` (enemy marker, removed at end of player turn, read by `ThreatReader.IsWeakSpot`), `ThreatScannerPower`, `FullScanPower`, `MastersEyePower`, `OrderOfTheAviatorsPower`, `WhiteHeatPower`, `MastersFlamePower`. Rules + tests: `ThreatRules` additions and `AncientRules` in `Logic/BurnFlightRules.cs`, `RedHawkMod.Tests/Batch5RulesTests.cs` (169 tests pass).
Decisions: Crack the Gem kills (Unblockable|Unpowered damage = max(14, HP)) a Weak Spot enemy strictly under 15 HP, else normal 14 damage; upgrade +4 damage, limit +5. Pick Your Moment doubles at tier C+. Threat Assessment = 2 x sum of tiers (upgrade 3x). Stare Down picks the first highest-tier enemy (Weak 2, Burn 2). Kouji's Tip draws 2 then asks for 1 discard (uses base Discard prompt). Final Gem 15 / 30 vs Weak Spot (upgrade +5/+10). Ankoku's Shadow 18, Weak 2, Vulnerable 2, Burn 5. Sunpo Gem +2 Energy, draw 2, Exhaust. Full Scan and Master's Eye both add +1 damage per tier of the target (Full Scan: 1 cost Exhaust skill; Master's Eye: 2 cost power, upgrade +1). Order of the Aviators: first Skill per turn is free (counter resets at turn start). White Heat: Fireball/Flame Orbs/Shockwave cost 0 and Burn x2 (multiplicative power-amount hook). Master's Flame: each turn +1 Flight, +1 Intercept, random enemy gets 2 Burn.
Needs in-game checks: Ancient cards appear in rewards/pool at all (CardRarity.Ancient with a character pool); Kouji's Tip discard prompt text; Crack the Gem kill on Weak Spot; Mark the Weak Spot expiry; Order of the Aviators cost display; White Heat cost 0 and Burn doubling (ModifyPowerAmountGivenMultiplicative); Master's Flame / Threat Scanner turn-start timing vs intents already shown; tier reads on enemies with multi-hit intents.

## 6f. Batch 6 status: relics + potions (implemented, needs in-game verification)
Rules in `Logic/ItemRules.cs` (tested, 185 tests pass). Loc in `gen_loc.py` (relics.json, new potions.json), art in `gen_art.py` (`--items <sheet>` makes only these).
**Relics (6):** Kouji's Watch (Unc, Threat: +1 Energy at turn start if an enemy is Threat B+), Cinder Charm (Com, 3 Burn to all enemies on turn 1),
Hawk's Feather (Com, +1 Flight at turn start if none), Heat Plate (Unc, 2 Intercept on turn 1), Sitting Stone (Unc, end of turn 2 Block per card in hand, max 8),
Gem Fragment (Rare, heal 3 when an enemy dies with Burn 5+).
**Potions (6):** Flame Tonic (6 Burn all), Feather Draught (4 Flight), Ward Flask (2 Intercept), Scout's Drop (Unc, Weak Spot mark + 4 Burn),
Pilot Light Vial (Unc, Pilot Light 2), Phoenix Ash (Rare, 3 Flight + 3 Intercept).
**Epochs: not feasible.** `EpochModel` keeps its epoch list hard-coded in a static constructor (plus source-generated subtypes), eras/stories are fixed,
saves validate epoch ids against that list, and BaseLib has no custom-epoch support. Adding one would need Harmony patches into the save/timeline code: skipped.
**Verify in game:** items appear in the RedHawk reward/shop pools; potion art shows (outline path uses `potions/outline/<name>.png`, base class points at the root file, so outlines may fall back to the default);
Cinder Charm/Heat Plate fire on round 1; Kouji's Watch reads intents at turn start; Gem Fragment sees Burn in BeforeDeath; Scout's Drop and Phoenix Ash text/vars render.

## 6g. Epochs (custom, implemented in-mod, needs in-game verification)
Own system, not the game's: `RedHawkModCode/Epochs/` (registry `RedHawkEpochs`, save `user://redhawk_epochs.txt` via `EpochStore`, popup `EpochPopup`), rules in `Logic/EpochRules.cs` (14 tests, 199 total pass).
Gating uses the pools' own overridable epoch filters (`FilterThroughEpochs`, `GetUnlockedRelics`, `GetUnlockedPotions`), no patching. Only hook into the game: one Harmony postfix on `RunManager.OnEnded` (counts runs/wins when the local player is RedHawk).
Epochs (runs/wins needed): 1 cards Wildfire, Slipstream, Retaliate (2 runs); 2 relics Cinder Charm, Hawk's Feather, Heat Plate (3 runs); 3 potions Scout's Drop, Pilot Light Vial, Phoenix Ash (1 win);
4 cards Meltdown, Skyfall, Stormfront (2 wins); 5 relics Kouji's Watch, Sitting Stone, Gem Fragment (3 wins); 6 cards Wrath of the Fireball, Returned to Sender, Wings Form (5 wins).
Verify: locked items absent from rewards/shops/card library until unlocked; popup appears at run end (plain Godot AcceptDialog, may sit under the game-over screen); counters persist across restarts; run-end hook fires once per run (State read via reflection, private in RunManager).
Later: move to a standalone lib mod with a registration API and a timeline screen. Delete `user://redhawk_epochs.txt` to reset progress.

## 6h. Epoch menu button + timeline panel (implemented, needs in-game verification)
`Epochs/EpochScreen.cs`: Harmony postfix on `NMainMenu._Ready` duplicates the Compendium button (without signals) as "RedHawk Epochs" (loc key `REDHAWK_EPOCHS` in `localization/eng/main_menu_ui.json`), placed right after Compendium.
It opens a plain Godot overlay: runs/wins totals, then each epoch with Unlocked/Locked, requirement text with counts, a progress bar and its items. Close button. Display text comes from tested `EpochRules` (213 tests pass).
Verify: button appears and is clickable (and does not open the Compendium); label text shows (falls back to "RedHawk Epochs"); overlay layout fits and closes; hover/focus carets on the new button may not animate (focus logic is wired only to original buttons).

## 6i. Mod Unlocks restyle (implemented, needs in-game verification)
Button and screen renamed "Mod Unlocks" (loc key `REDHAWK_EPOCHS` in `main_menu_ui.json`). Panel restyled after the base timeline: dark backdrop, gold title, horizontal row of six slots joined by a line, each slot with item art
(card portraits / relic big icons / potion art; dark silhouettes while locked), gold border when unlocked, Locked/Unlocked label, requirement text and progress bar. Uses game colours (`StsColors`) and default theme font; it does NOT reuse the game's timeline scenes (they are tied to EpochModel).
Verify: slots fit 1080p without clipping, horizontal scroll works with wheel/drag, icons load (missing ones just show blank), text readable. Could still be refined by comparing against a screenshot of the real timeline.

## 6j. New idle animation (implemented, needs in-game verification)
`tools/make_idle.py "<.ora>" [--gif out]` rigs the 17 layers of `RedHawk STS2 idle.ora` (breathing, wing flap, arm/hair sway, blink; 3.2s loop) and writes half-res layers to `images/character/idle/`, the scene `scenes/creature_visuals/redhawk.tscn`
(Node2D `Visuals` with one Sprite2D per layer + AnimationPlayer autoplay "idle", baked keyframes) and a preview GIF (`art/gifs/idle_new.gif`). Used for all combat states for now.
`FlightHover` no longer adds its own wings (the art has them). Old scene saved nowhere in repo; old sprite `redhawk_combat.png` still exists. Character select / other UI art unchanged.
Verify: model size/position (feet on ground, ~285px tall, wings ~300px wide), animation plays, `Visuals` being a Node2D (was Sprite2D) is accepted by the game (hurt/attack tweens, hit flash), hitbox/intent position fine, flight lift still moves the whole rig.

## 6k. Ground idle + fly idle rigs (implemented, needs in-game verification)
Replaces the 6j motion. `python tools/make_idle.py "<idle .ora>" "<fly idle .ora>"` writes half-res layers to `images/character/idle/` and `fly/`, `tools/redhawk_layers.json` and `redhawk.tscn` (animations `idle` and `fly`, 3s, 30fps).
Motion lives in `tools/redhawk_anims.py`; `python tools/test_idle.py` checks every keyframe against it. `FlightHover` plays `fly` while RedHawk has Flight and lifts the rig 90px.
Verify: ground idle size unchanged, fly pose size/position, switch on gaining and losing Flight, blinks.

## 6l. Shop / rest-site fly idle (implemented, needs in-game verification)
`make_idle.py` also writes `scenes/merchant/redhawk_merchant.tscn` and `scenes/rest_site/redhawk_rest_site.tscn` (sizes/hover set by the `MERCHANT_*` and `REST_*` constants).

## 6m. Death and revive (implemented, needs in-game verification)
tools/redhawk_death.py adds die (3.6s: catch fire, char, burn away top-down to the VTuber ash pile) and revive (2s, then idle) to redhawk.tscn; DeathAnimTime 3.8s. No sound. Verify: die plays before the game-over screen, also when dying mid-flight; co-op revive restores the body.

## 6n. Multiplayer team cards (implemented, needs in-game co-op verification)
Rare, co-op only, affect all living players (base class RedHawkTeamCard): Shared Skies (1, 2/3 Flight, Exhaust), Cover Fire (2, 9/12 Block + Intercept 1), Rallying Flame (1, 1 Energy + draw 1/2, Exhaust), Phoenix Embers (2, heal 4/6, Exhaust). Numbers untested in play.

## 6o. Shoot animation on every card (implemented, user confirmed working in game 2026-11-28)
`make_idle.py` takes 4 .ora files (idle, fly idle, attack, fly attack) and adds one-shot `shoot` (group `Attack`) and `fly_shoot` (group `FlyAttack`), 0.8 s, `next` to idle / fly, plus a Marker2D `Hand` on the shooting arm's palm.
Motion (`redhawk_anims.py`): palm drawn back, punched out at RELEASE 0.25 s, recoil through body/wings/hair, settled by 0.72 s. The animation draws NO fire of its own (user: the cards' VFX are the fire).
`Vfx/HandShot.cs`: Harmony prefix on `Hook.BeforeCardPlayed` plays shoot/fly_shoot on every RedHawk card; `HandPosition` reads the Hand marker. The Fireball VFX charges in that palm and is thrown on the release (fps from `ShotRules.FpsForRelease`).
Other VFX stay where they were: Flame Shield / Flight / Dive are body effects, Talon Dash / Detonate / Burn tick are at the target. `RedHawk.AttackAnimDelay` = `ShotRules.AttackDelay`: damage of cards without VFX lands on the palm push.
No animation is named "attack"/"cast", so BaseLib's trigger does nothing. Tests: `python tools/test_attack.py`, `BodyAnimRulesTests`/`ShotRulesTests`. Preview: `python tools/preview_attack.py "<attack .ora>" "<fly attack .ora>"` -> art/gifs/body_attack.gif, body_fly_attack.gif.
Verify in game: plays on every card on the ground and flying; Fireball starts in the palm and leaves on the push; Dive/Skyfall land back on idle.

## 6p. Balance pass 1 (paper pass, 2026-11-28, needs in-game verification)
Target: slightly above base StS2. Rules: Burn decays by a quarter per tick, rounded down (Burn 1-3 no longer decays); Intercept loses half its stacks (rounded up) after each enemy turn (`FireInterceptPower.AfterSideTurnEnd`); Ring of Fire only grants Intercept when you have none; Conflagration uses its Mult var. Tests: `RedHawkMod.Tests/BalanceRulesTests.cs`.
Numbers: Sear the Air Intercept 3 (up 4), Wall of Flame 4 (up 5), Blaze Net 6 (up 8), Mirror Flame Intercept 1 + 10 Block, Pyre Guard 6, Backdraft upgrade = Retain (not cost 0), Conflagration 2x Burn, Meltdown 4x (up 5x), Ember Storm cost 1, Kindle 5 (up 7), Spark Volley 3 dmg x2, Lift Off 4 Flight (up 6), Stormfront cost 2, Skyfall base 14, Banked Strike 7 dmg, Steady Breath 8 Block, Gem Smash 6 (up 9), Scorching Ray 8 (up 11), Master's Eye cost 1, Sunpo Gem upgrade = +1 draw, Phoenix Embers cost 1, Kouji's Watch needs Threat A (tier 5).
Verify in game: Intercept halving fires after the enemy turn and before Ring of Fire; Backdraft+ shows Retain.

## 6q. Boss relics (Rare, one per build, implemented, needs in-game verification)
StS2 has no Boss rarity (Ancient relics are hard-coded per Ancient), so these are Rare in the RedHawk pool (user, 2026-11-28).
Rules in `Logic/ItemRules.cs` (+ `ThreatRules.IsWeakSpot(..., percent)`), tests in `ItemRulesTests.cs`. Art: `gen_art.py --boss-relics <sheet>`.
- **Shockwave Core** (Burn): Burn ticks deal +50% (rounded down, in `BurnPower`); an enemy dying with Burn gives that Burn to ALL other enemies.
- **Wings of Living Fire** (Flight): every Flight gain +1 (`ModifyPowerAmountGivenAdditive`); turn start with 4+ Flight = +1 Energy.
- **Instinct Flame** (Intercept): Intercept loses 1 (not half) after each enemy turn; each intercepted hit deals 4 back (`FireInterceptPower`).
- **Five-Hour Candle** (Simmer): Simmer growth x2 (`RedHawkSimmerCard.AfterFlush`); first Simmer card played each turn draws 1.
- **Anomaly Tracker** (Threat): Weak Spot at 50% HP (`ThreatReader`); turn start Block = 2 x highest Threat tier (max 10).
Verify in game: Shockwave spread on Burn-tick kills; Wings +1 shows on card/relic Flight gains; Candle growth on retained Simmer cards.

## 6r. Hurt animations (implemented, needs in-game verification)
Art: `RedHawk STS2 Light damage.ora` (idle canvas), `RedHawk hurt STS2.ora` (heavy, front toe put on the idle's), `RedHawk STS2 fly light hit.ora` (fly-idle canvas).
Motion in `tools/redhawk_anims.py` (`hurt_light_cfg` 0.6 s, `hurt_heavy_cfg` 0.8 s with a second stagger beat, `fly_hurt_cfg(strength)` 0.6 s); previews `python tools/preview_hurt.py light|heavy|fly <ora>` -> art/gifs/body_*_damage.gif/.mp4.
`make_idle.py` now takes 7 .ora files (idle, fly idle, attack, fly attack, light damage, hurt, fly light hit) and bakes one-shots `hurt_light`, `hurt_heavy` (-> idle) and `fly_hurt_1..4` (one FlyHurt rig, recoil 35/60/80/100%, -> fly).
It also keeps the hand-fitted new eye of the fly / attack / fly attack poses (`tools/eye_fit/`, `EYE_FIT`): those .ora files still hold the old eye.
Rules (user, 2026-11-29; `Logic/HurtRules`, tests `HurtRulesTests`): a hit that spends his last Flight = always `hurt_heavy` (knocked out of the air, even if blocked); still airborne = `fly_hurt_N` by HP lost as % of max HP (<5 / 5-10 / 10-20 / 20+); on the ground = `hurt_heavy` at 15%+ of max HP in one hit, else `hurt_light`; no HP lost = nothing.
Hook: `Vfx/HurtAnim.cs`, Harmony prefix on `Hook.AfterDamageReceived` (reads Flight before FlightPower spends it, `FlightPower.SpendsOnThisHit`). FlightHover lets hurts finish (`BodyAnimRules`).
Verify in game: each plays on the right hit and hands back to idle / fly; heavy on Flight loss while the body drops; multi-hit attacks restart it cleanly; heavy pose's feet sit on the ground; no hurt on the killing blow (die plays).

## 6s. Charge attack on melee and dive cards (implemented, needs in-game verification)
Art: user's `RedHawk charge attack STS2.ora` (one airborne lunge), the 8th input of `tools/make_idle.py`, group `Charge`, one-shot "charge" (0.8 s, next idle).
It is scaled to the idle head size (CHARGE_SCALE 0.93), with the belt on the idle hips. The art already has the new eye, so EYE_FIT is unchanged.
Motion (`redhawk_anims.charge_cfg`): coil 0-0.12 s, snap into the lunge, punch + jolt at CONTACT 0.3 s, two wing beats; it ends on the drawn pose. Preview: `tools/preview_charge.py` -> `art/gifs/body_charge_attack.mp4/.gif` (user approved 2026-11-29). Rig test: `tools/test_charge.py`.
Cards (`Logic/ChargeRules.Cards`, user-approved list): Melee = Talon Dash, Swoop, Talon Flurry, Scan Strike, Pick Your Moment, Gem Smash, Crack the Gem, Final Gem. Dive = Dive, Skyfall. Dive with 0 Flight just shoots.
`Vfx/ChargeDash.cs`: started from HandShot's `BeforeCardPlayed` prefix in place of the shot. It moves the whole NCreatureVisuals node (sprites + CenterPos marker) along `ChargeRules.Offset`.
That path is: out 0.1-0.3 s (ground leap / flat in the air / dive rises then drops by the live Flight lift), hold 0.2 s at the target, home in 0.45 s, stopping `Gap` 170 px short of the target's centre. It hands the rig back to idle/fly one frame early (`BodyAnimRules.AfterCharge`).
Sync: `RedHawkVfx.SpawnAndWaitForImpact` waits `ChargeRules.SpawnDelay`, so the card VFX hit lands on contact; `RedHawk.AttackAnimDelay` uses `ChargeRules.AttackDelay` during a charge.
VFX height: `FlightHover` now also lifts the creature's CenterPos marker (`Visuals.VfxSpawnPosition`). Every effect spawned on him (mod card VFX, the game's hit sparks and power VFX) sits at his flying body.
Open questions: multi-hit Talon Flurry may still be hitting as he leaves (hold is fixed at 0.2 s); the flight shadow and dust stay at his home spot during the dash.

## 6t. Relic rework (2026-11-30, implemented, needs in-game verification)
All 11 non-starter relics redone as book objects (names, effects, icons), approved by the user. Starters (Ashes / Embers of the Master) untouched. Class names and keys did NOT change, so saves and Mod Unlocks keep working.
Rules in `Logic/ItemRules.cs`, tests first in `ItemRulesTests.cs` (871 pass). Loc in `gen_loc.py` RELICS + `relics.json` (applied to relics.json only, not a full gen_loc run). Icons: `python tools/gen_art.py --relics <sheet>` (only the 11 relic icons; `--preview` = sheet only, no save).
- **Kouji's Watch** (`koujis_watch`, Unc, Threat): turn 1 marks the highest-Threat enemy; turn start with a Threat A enemy = +1 Energy (was B+).
- **Dad's Coffee Mug** (`cinder_charm`, Com): turn 3 = +1 Energy, draw 1 ("working late"). Icon: half-drunk mug, yellow sticky note.
- **Hawk's Feather** (`hawks_feather`, Com, Flight): first hit each combat that spends your last Flight gives 2 Flight back (`FlightPower` calls `HawksFeather.Catch`).
- **Kouji's Barrier** (`heat_plate`, Unc, Intercept): turn 1 = 1 Intercept; each caught hit = 2 Block (`FireInterceptPower` calls `OnCatch`). Icon: hex dome over the house.
- **Front Yard Grass** (`sitting_stone`, Unc): end of turn with 2 or fewer cards played = 7 Block ("sit still").
- **Mini-Sunpo Shard** (`gem_fragment`, Rare): an enemy that was a Weak Spot BEFORE the killing hit dies = heal 3 + 1 Energy next turn (snapshot in `BeforeDamageReceived`, since a dead enemy is always under the HP line). Purple shard, now cracked.
- Boss **Alpha's Cracked Gem** (`shockwave_core`, Burn): Burn you apply gives every other enemy half (rounded down); re-entry guarded. The +50% Burn tick and the death spread are gone (`BurnPower` no longer reads it).
- Boss **Wings of Living Fire** (`wings_of_living_fire`, Flight): 2 Flight at combat start; end of turn ALL enemies get Burn = Flight (max 5). Canon: his wings are real red feathers with gold tips, NOT fire; "wings of living fire" is the flames streaming off him. Icon: feathered wings, flame trails below.
- Boss **Melted Bullet** (`instinct_flame`, Intercept): first caught hit each turn deals 0 (multiplier 0 in `FireInterceptPower`); each caught attacker gets 3 Burn. Intercept now always fades after the enemy turn (old "lose only 1" removed).
- Boss **7 AM Sharp** (`five_hour_candle`, Simmer): draw 2 more on turn 1; Simmer growth x2. Icon: dented alarm clock at seven.
- Boss **Shattered Watch** (`anomaly_tracker`, Threat): Weak Spot at 50%; +2 Flight the first time each enemy is a Weak Spot (checked on turn start, enemy damage, Burn/Mark changes). Turn-start Block removed.
Risks to check: a 0-damage hit may skip `AfterDamageReceived` (Melted Bullet would then not use the stack or apply Burn); intent previews can show 0 while the bullet is ready; Hawk's Feather re-takeoff after the heavy hurt.

## 6u. Kouji companion + keyword guide (2026-11-30, v0.5.0, implemented, needs in-game verification)
- **Kouji's Perch** (`Kouji/KoujisPerch.cs`, shared event, every character, like Byrdonis Nest): not offered if anyone has a pet or Kouji. *Take him along* = **Kouji** relic + **Kouji, Shield!**; *Leave him be* = +7 Max HP.
- **Kouji** (`KoujiCompanion`, Event relic pool): he perches beside you as a pet every combat (`KoujiPet`, scene `scenes/creature_visuals/kouji_pet.tscn`, user's side view flipped to face enemies, idle bob).
- **Kouji, Shield!** (`KoujiShield`, Event card pool = colorless): 1 Energy Skill, gain 30 Block (+10 upgraded), Exhaust. Art: hex barrier dome (`scene_art.kouji_shield`); event picture `images/events/koujis_perch.png`; all made by `python tools/kouji_art.py`.
- Numbers live in `Logic/KoujiRules.cs` (tests `KoujiRulesTests`).
- Keyword tooltips rewritten shorter (static_hover_tips.json); same rules. Workshop guide image `workshop/showcase/12_how_to_play.png` (+ previews jpg) from those tooltips: `python tools/make_workshop_art.py --guide`.

## 6v. Blue Inferno rework (2026-11-30, implemented, needs in-game verification)
- User's call, it was too strong: now **Ethereal**, **lose 5 HP** to play (unblockable, like Bloodletting), revive heals **25%** Max HP (was 50%). Still Intercept 3, cost 3 (2 upgraded).
- On the revive he **turns blue** for the rest of that combat: `Vfx/BlueInfernoTint.cs` puts a hue-shift shader (same math and numbers as `rh_sprite.hue_shift` with scene_art's blue_jacket / icy_eye / blue_wing) on the jacket + sleeve, eye and wing layers, fading in over 0.6 s; the Blue Inferno effect also replays at that moment. Layer pick in `Logic/BlueInfernoRules.cs` (tests `BlueInfernoRulesTests`). Preview: tools/out/blue_inferno_preview.png.
