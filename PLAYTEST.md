# RedHawk playtest checklist (pass 1)

Build deployed 2026-11-28 19:25 (includes the keyword tooltip work). 251 tests pass.
Mark each line: `[x]` works, `[!]` broken (add a note), `[-]` didn't come up.
When something breaks, note the card/relic, what you did and what happened. I read the log myself:
`%APPDATA%\SlayTheSpire2\logs\godot.log` (don't relaunch before telling me, the log gets replaced).

Tip: a few runs cover most of this. Pick the build the cards push you into and note which ones felt strong/weak.

## A. Load and menus
- [ ] RedHawk on character select: portrait, name, HP 75, colour
- [ ] "Mod Unlocks" button on the main menu: opens our panel (not the Compendium), 6 slots fit the screen, scrolls, closes
- [ ] Locked items show as silhouettes; requirement text and progress bars read right
- [ ] Card library: RedHawk cards have art, text and keyword tooltips (Burn, Flight, Intercept, Simmer, Threat, Weak Spot, Pilot Light, Retain)
- [ ] Locked cards (Wildfire, Slipstream, Retaliate, Meltdown, Skyfall, Stormfront, Wrath of the Fireball, Returned to Sender, Wings Form) are missing until unlocked

## B. Body and animation
- [ ] Ground idle: feet on the floor, right size, blinks
- [ ] Gain Flight: switches to fly pose and lifts; lose all Flight: lands back on idle
- [ ] Hit flash and hurt shake work on the rig
- [ ] Intent/health bar and hitbox line up with the body
- [ ] Shop and rest site: fly idle shows, right size/position
- [ ] Death: catches fire, burns to ash before the game-over screen (also when dying mid-flight)
- [x] Ground hit: small hits play the light flinch, a hit of 15%+ max HP (11+ at 75 HP) the heavy stagger; feet stay on the floor
- [x] Flying hit: fly recoil, bigger for bigger hits (4 steps), back to the fly idle after
- [x] Hit that takes his last Flight: heavy stagger while he drops to the ground (also when the hit was blocked)
- [x] Multi-hit attacks restart the hurt each hit without glitches; fully blocked hits (with Flight left) play nothing

## C. Core mechanics (starter deck)
- [ ] Burn ticks at end of enemy turn for its stacks, then -2
- [ ] Burn loses a quarter each tick, with or without Flight
- [ ] Scorched (Burn 5+): your attacks hit it ~25% harder. Blazing (10+): each tick spreads 2 Burn to another enemy
- [ ] Flight: each enemy hit is halved and spends 1 stack; multi-hit spends 1 per hit
- [ ] Ashes of the Master: 2 Flight at combat start. After Act 1 boss swaps to Embers of the Master (4 Flight, +1 each turn)
- [ ] Flame Shield damage-back works

## D. Intercept
- [ ] Intercept N: next N hits do 0 damage, attacker gets Burn (quarter of the hit, min 1). **Big open question: does it fire on 0-damage hits at all?**
- [ ] Cinder Aura draws on intercept, Pyre Guard gives block on intercept
- [ ] Retaliate / Returned to Sender damage grows with intercepted hits; resets next combat
- [ ] Scald only burns enemies that intend to attack
- [ ] Phoenix Rebirth: once, at lethal, heal to 50% + Intercept 3

## E. Simmer / Retain
- [ ] Simmer card held in hand grows each turn (text updates), resets after play
- [ ] Five Hours cost drops each turn held, resets after play
- [ ] Meditation / Kouji's Lesson keep the whole hand; Deep Focus gives energy next turn
- [ ] Pilot Light adds extra Simmer; Hold the Flame updates card text
- [ ] Patient Flame burns on playing Retain cards (also AoE ones)

## F. Threat / Weak Spot
- [ ] Threat tiers make sense vs enemy intents (incl. multi-hit): F 0, E 1-5, D 6-10, C 11-15, B 16-25, A 26+
- [ ] Scan Strike, Pick Your Moment, Master's Eye, Full Scan scale with tier
- [ ] Weak Spot = 30% HP or less OR Burn 5+; Gem Smash doubles; Crack the Gem kills under 15 HP
- [ ] Mark the Weak Spot wears off at end of your turn
- [ ] Kouji's Tip: draw 2, discard prompt text reads right
- [ ] Order of the Aviators: first Skill each turn is free (cost shows 0)

## G. Burn / Flight payoffs
- [ ] Slipstream: next card costs 1 less, then wears off
- [ ] Flashpoint: 2 damage whenever YOU apply Burn
- [ ] Slow Roast random target, Everburn / Lingering Flame stop decay
- [ ] Ascendant: Flight cuts hits to a third; Apex Predator +3 damage with Flight
- [ ] Thermal / Tailwind trigger at turn start
- [ ] Ancients (White Heat, Master's Flame) show up at all; White Heat makes Fireball/Flame Orbs/Shockwave cost 0 and doubles their Burn

## H. Relics and potions
- [ ] Relics/potions appear in RedHawk rewards and shops
Relics reworked 2026-11-30 (CARD_ROADMAP 6t): check the new names, text, icons and effects.
- [ ] Kouji's Watch: turn 1 marks the highest-Threat enemy (Weak Spot Mark); +1 Energy at turn start only while an enemy is Threat A
- [ ] Dad's Coffee Mug: on turn 3 only, +1 Energy and draw 1
- [ ] Hawk's Feather: the first hit each combat that takes your LAST Flight gives 2 Flight back (heavy hurt, then he takes off again cleanly); never twice in one fight
- [ ] Kouji's Barrier: 1 Intercept on turn 1; +2 Block every time Intercept catches a hit
- [ ] Front Yard Grass: 7 Block at end of turn after playing 0-2 cards; nothing after 3+
- [ ] Mini-Sunpo Shard: killing an enemy that was a Weak Spot (low HP / Burn 5+ / marked) heals 3 and gives +1 Energy next turn; a one-shot on a healthy enemy does nothing
- [ ] Boss: Alpha's Cracked Gem: Burn you apply also gives every other enemy half (no endless loop; Burn ticks and Blazing spread don't trigger it)
- [ ] Boss: Wings of Living Fire: 2 Flight at combat start; end of turn, ALL enemies get Burn = your Flight (max 5). Icon shows feathered wings with flames trailing
- [ ] Boss: Melted Bullet: the first hit Intercept catches each turn deals 0 (check the hit still counts as caught, gives Burn and uses a stack); the second is only halved; every caught attacker gets 3 Burn. Enemy intent numbers may show 0 while it's ready (note it)
- [ ] Boss: 7 AM Sharp: draw 2 more on turn 1; Simmer cards grow double
- [ ] Boss: Shattered Watch: Weak Spot at 50% HP; +2 Flight the first time each enemy becomes a Weak Spot (damage, Burn 5+, or mark), once per enemy per fight
- [ ] Mod Unlocks screen shows the new icons for these relics
- [ ] Potion art + outlines show; Scout's Drop / Phoenix Ash text renders

## I. Run end and unlocks
- [ ] Unlock popup shows at run end (may hide under game-over screen: note it)
- [ ] Run/win counters go up once per run and survive a restart

## J. Co-op (only if you can get a second player)
- [ ] Shared Skies, Cover Fire, Rallying Flame, Phoenix Embers affect all living players
- [ ] Revive brings the body back after the death animation

## K. Card VFX (every card has its own effect)
Approved previews: run the `vfx-gallery` preview (or `python -m http.server 8765 --directory tools/out`) and open `/cards/index.html`. Re-render one with `python tools/vfx_cards.py <Card>`.
Note any card whose effect looks wrong, lands late or errors.
- [ ] Shots leave his palm on the push (0.25 s) and the damage lands on the hit, not before: Slow Fireball, Wrath of the Fireball, Gathering Blast, Cinder Toss (lob), Ankoku's Shadow (black heart), Spark Volley (4), Flame Orbs (orbit then 3), Wildfire (jumps to the sides), Scorching Ray (beam), Bullet Burn (tracers hang), Shockwave / Shockwave Rising / Pressure Wave, Retaliate / Searing Counter / Returned to Sender / Banked Strike, Feather Dart (1) / Pinion Barrage (7), Gem Smash, Ignite / Kindle / Fan the Flames / Ember Storm
- [ ] Shots still start at the palm while flying (fly_shoot) and on the second card of a quick chain
- [ ] Melee / impact: Swoop (arc from above), Talon Flurry (3 rakes), Scan Strike (reticle, one cut), Pick Your Moment (pause, B&W impact), Crack the Gem, Final Gem (B&W impact), Conflagration, Meltdown (B&W impact), Skyfall (B&W impact)
- [ ] Body effects sit on RedHawk, not on the enemy: Wing Guard, Steady Breath, Sit Still, Pyre Guard, Updraft, Flame Screen, Wall of Flame, Cinder Wall, Blaze Net, Sear the Air, Mirror Flame, Five Hours, Ring of Fire, Cinder Aura, Meditation, Deep Focus, Hold the Flame, Patient Flame, Pilot Light (blue), Kouji's Lesson / Kouji's Tip (brush stroke), Order of the Aviators, White Heat, Everburn, Lingering Flame, Flashpoint, Apex Predator, Wings Form, Lift Off, Slipstream, Tailwind, Thermal, Wingspan, Hawk's Eye, Ascendant, Sunpo Gem
- [ ] Self-target cards that reach for an enemy aim at the most threatening one: Threat Check (new: had no effect before), Threat Assessment, Threat Scanner, Full Scan, Master's Eye, Slow Roast, Master's Flame, Scald, Stormfront
- [ ] On the target: Heat Haze, Smolder (smoke), Backdraft (sucks in, blows out), Flashover (one white frame), Mark the Weak Spot (X), Stare Down (glare)
- [ ] Co-op: Shared Skies / Rallying Flame / Phoenix Embers / Cover Fire reach the ally; Phoenix Rebirth rises from RedHawk
- [ ] No red error spam in the Godot log while effects play (polygon / triangulation errors)
- [ ] Effects never add fire to the body animation itself (the shoot pose stays clean)

## L. Charge attack (melee and dive cards)
Cards: Talon Dash, Swoop, Talon Flurry, Scan Strike, Pick Your Moment, Gem Smash, Crack the Gem, Final Gem (melee); Dive, Skyfall (dive).
- [ ] Each one plays the charge pose (no palm shot), dashes to the target, punches, and returns to his spot
- [ ] On the ground he leaps in a low arc; while flying he dashes straight at flight height
- [ ] Dive / Skyfall while flying: rises a little, drops onto the target; after Dive spends his Flight he lands back home on the ground (no sinking below the floor, no stuck fly pose)
- [ ] The card's effect and the damage land when the fist arrives, not before he gets there
- [ ] Talon Flurry: all hits land while he's at the target (note if he leaves early)
- [ ] Dive with 0 Flight: no dash (plain shot, card does nothing)
- [ ] Back home he plays idle on the ground / fly in the air, with no one-frame flash of the other pose
- [ ] Other cards still play the palm shot
- [ ] While flying, every effect on or from him sits at his body (card effects, enemy hit sparks, power-applied popups), not at the ground

## Balance notes (free text)
Too strong:
Too weak / never picked:
Fights that felt bad:

## Kouji companion (v0.5.0)
- [ ] Kouji's Perch shows up in a run (any character), picture fits the event screen
- [ ] Take him along: Kouji relic + Kouji, Shield! added; Leave him be: +7 Max HP
- [ ] Kouji stands beside you in combat, faces the enemies, bobs, can't be targeted
- [ ] Kouji, Shield! costs 1, gives 30 Block (40 upgraded), exhausts; card art shows
- [ ] Event never appears with Byrdpip/Osty or a second time
- [ ] Co-op: Kouji spawns for the right player
- [ ] New keyword tooltips read well and fit their boxes

## Blue Inferno rework
- [ ] Card shows Ethereal and "Lose 5 HP"; playing it costs 5 HP even through Block
- [ ] Unplayed at end of turn, it exhausts (Ethereal)
- [ ] Dying with the power: heal to 25% Max HP, Intercept 3, Blue Inferno effect replays
- [ ] He turns blue (jacket, sleeves, eye, wings) and stays blue in every pose until the fight ends; red again next fight
