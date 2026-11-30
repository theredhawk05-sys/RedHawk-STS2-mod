"""Merges batch-1 card + power localization into RedHawkMod/localization/eng (idempotent). Run from repo root."""
import json, os, re
L = os.path.join("RedHawkMod", "RedHawkMod", "localization", "eng")
def key(n): return "REDHAWKMOD-" + re.sub(r"(?<!^)(?=[A-Z])", "_", n).upper()
CARDS = {
 "SharedSkies": ("Shared Skies", "ALL players gain {Flight:diff()} Flight."),
 "CoverFire": ("Cover Fire", "ALL players gain {Block:diff()} Block and Intercept {Intercept:diff()}."),
 "RallyingFlame": ("Rallying Flame", "ALL players gain {Energy:energyIcons()} and draw {Cards:diff()} {Cards:plural:card|cards}."),
 "PhoenixEmbers": ("Phoenix Embers", "ALL players heal {Heal:diff()} HP."),
 "CinderToss": ("Cinder Toss", "Deal {Damage:diff()} damage.\nApply {Burn:diff()} Burn."),
 "SparkVolley": ("Spark Volley", "Deal {Damage:diff()} damage {Hits:diff()} times.\nApply {Burn:diff()} Burn per hit."),
 "Smolder": ("Smolder", "Apply {Burn:diff()} Burn."),
 "Kindle": ("Kindle", "Apply {Burn:diff()} Burn."),
 "Swoop": ("Swoop", "Deal {Damage:diff()} damage.\nIf you have Flight, gain {Block:diff()} Block."),
 "FeatherDart": ("Feather Dart", "Deal {Damage:diff()} damage."),
 "Updraft": ("Updraft", "Gain {Block:diff()} Block.\nGain {Flight:diff()} Flight."),
 "WingGuard": ("Wing Guard", "Gain {Block:diff()} Block.\nIf you have Flight, gain {Bonus:diff()} more."),
 "SearingCounter": ("Searing Counter", "Deal {Damage:diff()} damage.\nIntercept {Intercept:diff()}."),
 "FlameScreen": ("Flame Screen", "Intercept {Intercept:diff()}."),
 "CinderWall": ("Cinder Wall", "Gain {Block:diff()} Block.\nThis turn, attackers that hit you gain {Burn:diff()} Burn."),
 "SlowFireball": ("Slow Fireball", "Deal {Damage:diff()} damage.\nSimmer {Simmer:diff()}."),
 "BankedStrike": ("Banked Strike", "Deal {Damage:diff()} damage.\nSimmer {Simmer:diff()}."),
 "SitStill": ("Sit Still", "Gain {Block:diff()} Block.\nSimmer {Simmer:diff()}."),
 "ScanStrike": ("Scan Strike", "Deal {Damage:diff()} damage.\nDeals {PerTier:diff()} more per Threat tier of the target."),
 "GemSmash": ("Gem Smash", "Deal {Damage:diff()} damage.\nDeals {Mult:diff()}x damage to a Weak Spot."),
 "ThreatCheck": ("Threat Check", "Draw {Cards:diff()} {Cards:plural:card|cards}.\nGain {PerTier:diff()} Block per Threat tier of the most dangerous enemy."),
 "Wildfire": ("Wildfire", "Deal {Damage:diff()} damage.\nGive every other enemy half of the target's Burn."),
 "ScorchingRay": ("Scorching Ray", "Deal {Damage:diff()} damage.\nDouble damage if the target has 5 or more Burn."),
 "Backdraft": ("Backdraft", "Trigger the target's Burn now, without it decaying."),
 "EmberStorm": ("Ember Storm", "Apply {Burn:diff()} Burn to ALL enemies.\nDraw {Cards:diff()} {Cards:plural:card|cards}."),
 "HeatHaze": ("Heat Haze", "Apply {Burn:diff()} Burn.\nApply {Weak:diff()} Weak."),
 "SlowRoast": ("Slow Roast", "At the end of your turn, apply {Amount:diff()} Burn to a random enemy."),
 "LingeringFlame": ("Lingering Flame", "Burn on enemies with 6 or more no longer decays."),
 "Conflagration": ("Conflagration", "Every enemy takes {Mult:diff()} times its Burn as damage."),
 "Meltdown": ("Meltdown", "Deal {Mult:diff()} times the target's Burn as damage.\nRemove its Burn."),
 "Flashover": ("Flashover", "Double the Burn on ALL enemies."),
 "Everburn": ("Everburn", "Burn never decays."),
 "Flashpoint": ("Flashpoint", "Whenever you apply Burn, deal {Amount:diff()} damage to that enemy."),
 "PinionBarrage": ("Pinion Barrage", "Deal {PerFlight:diff()} damage per Flight, as one hit (minimum 1 Flight's worth).\nKeeps your Flight."),
 "TalonFlurry": ("Talon Flurry", "Deal {Damage:diff()} damage {Hits:diff()} times."),
 "HawksEye": ("Hawk's Eye", "Draw cards equal to your Flight (max {Max:diff()})."),
 "Slipstream": ("Slipstream", "Gain {Flight:diff()} Flight.\nYour next card costs 1 less."),
 "LiftOff": ("Lift Off", "Gain {Flight:diff()} Flight."),
 "Tailwind": ("Tailwind", "At the start of your turn, gain {Amount:diff()} Flight if you have none."),
 "Thermal": ("Thermal", "At the start of your turn, gain {Amount:diff()} Flight per 5 total enemy Burn."),
 "Skyfall": ("Skyfall", "Deal {Base:diff()} damage, plus {PerFlight:diff()} per Flight.\nLose all Flight."),
 "Stormfront": ("Stormfront", "Gain {Flight:diff()} Flight.\nApply {Burn:diff()} Burn to ALL enemies."),
 "Wingspan": ("Wingspan", "Double your Flight."),
 "Ascendant": ("Ascendant", "Flight cuts enemy hits to a third instead of a half."),
 "ApexPredator": ("Apex Predator", "While you have Flight, your attacks deal {Amount:diff()} more damage."),
 "Retaliate": ("Retaliate", "Deal damage equal to half the damage you have intercepted this combat (minimum {Min:diff()})."),
 "SearTheAir": ("Sear the Air", "Intercept {Intercept:diff()}."),
 "BulletBurn": ("Bullet Burn", "Intercept {Intercept:diff()}."),
 "MirrorFlame": ("Mirror Flame", "Gain {Block:diff()} Block.\nIntercept {Intercept:diff()}."),
 "Scald": ("Scald", "Gain {Block:diff()} Block.\nApply {Burn:diff()} Burn to every enemy that intends to attack."),
 "CinderAura": ("Cinder Aura", "Whenever you Intercept a hit, draw {Amount:diff()} {Amount:plural:card|cards}."),
 "RingOfFire": ("Ring of Fire", "At the start of your turn, if you have no Intercept, gain Intercept {Amount:diff()}."),
 "ReturnedToSender": ("Returned to Sender", "Deal {PerHit:diff()} damage per hit you have intercepted this combat."),
 "WallOfFlame": ("Wall of Flame", "Intercept {Intercept:diff()}."),
 "BlazeNet": ("Blaze Net", "Intercept {Intercept:diff()}."),
 "PyreGuard": ("Pyre Guard", "Whenever you Intercept a hit, gain {Amount:diff()} Block."),
 "PhoenixRebirth": ("Phoenix Rebirth", "Once per combat, when you would die, heal to 50% HP and gain Intercept 3."),
 "GatheringBlast": ("Gathering Blast", "Deal {Damage:diff()} damage to ALL enemies.\nSimmer {Simmer:diff()}."),
 "PressureWave": ("Pressure Wave", "Deal {Damage:diff()} damage.\nSimmer {Simmer:diff()}."),
 "SteadyBreath": ("Steady Breath", "Gain {Block:diff()} Block.\nSimmer {Simmer:diff()}."),
 "Meditation": ("Meditation", "Retain your hand this turn."),
 "HoldTheFlame": ("Hold the Flame", "All Simmer cards in your hand gain Simmer {Simmer:diff()} now."),
 "PatientFlame": ("Patient Flame", "Retained cards apply {Amount:diff()} Burn when played."),
 "PilotLight": ("Pilot Light", "At the end of your turn, Retained Simmer cards gain {Amount:diff()} extra Simmer."),
 "WrathOfTheFireball": ("Wrath of the Fireball", "Deal {Damage:diff()} damage.\nSimmer {Simmer:diff()}."),
 "ShockwaveRising": ("Shockwave Rising", "Deal {Damage:diff()} damage to ALL enemies.\nSimmer {Simmer:diff()}."),
 "FiveHours": ("Five Hours", "Gain {Block:diff()} Block.\nIntercept {Intercept:diff()}.\nCosts 1 less for each turn Retained."),
 "DeepFocus": ("Deep Focus", "Next turn, gain {Energy:diff()} Energy.\nRetain your hand this turn."),
 "KoujisLesson": ("Kouji's Lesson", "Your hand is no longer discarded at the end of your turn."),
 "CrackTheGem": ("Crack the Gem", "Deal {Damage:diff()} damage.\nKills a Weak Spot enemy under {Limit:diff()} HP."),
 "PickYourMoment": ("Pick Your Moment", "Deal {Damage:diff()} damage.\nDouble damage if the target is Threat C or higher."),
 "MarkTheWeakSpot": ("Mark the Weak Spot", "The target counts as a Weak Spot this turn."),
 "ThreatAssessment": ("Threat Assessment", "Gain Block equal to {Mult:diff()} times the total Threat of all enemies."),
 "StareDown": ("Stare Down", "The highest-Threat enemy gets {Weak:diff()} Weak and {Burn:diff()} Burn."),
 "KoujisTip": ("Kouji's Tip", "Draw {Cards:diff()} {Cards:plural:card|cards}.\nDiscard 1 card."),
 "ThreatScanner": ("Threat Scanner", "At the start of your turn, enemies at Threat C or higher get {Amount:diff()} Burn."),
 "FinalGem": ("Final Gem", "Deal {Damage:diff()} damage.\nDeal {WeakDmg:diff()} instead to a Weak Spot."),
 "AnkokusShadow": ("Ankoku's Shadow", "Deal {Damage:diff()} damage.\nApply {Weak:diff()} Weak, {Vulnerable:diff()} Vulnerable and {Burn:diff()} Burn."),
 "SunpoGem": ("Sunpo Gem", "Gain {Energy:diff()} Energy.\nDraw {Cards:diff()} cards."),
 "FullScan": ("Full Scan", "For the rest of combat, your attacks deal {Amount:diff()} more damage per Threat tier of their target."),
 "OrderOfTheAviators": ("Order of the Aviators", "The first Skill you play each turn costs 0."),
 "MastersEye": ("Master's Eye", "Your attacks deal {Amount:diff()} more damage per Threat tier of their target."),
 "WhiteHeat": ("White Heat", "Fireball, Flame Orbs and Shockwave cost 0 and apply double Burn."),
 "MastersFlame": ("Master's Flame", "At the start of your turn, gain {Amount:diff()} Flight and {Amount:diff()} Intercept, and a random enemy gets twice that much Burn."),
}
POWERS = {
 "FireInterceptPower": ("Intercept", "The next {Amount} enemy attack hits against you do 0 damage. Each gives the attacker Burn equal to a quarter of the hit. After each enemy turn, half your Intercept (rounded up) fades."),
 "CinderWallPower": ("Cinder Wall", "Until the enemy turn ends, attackers that hit you gain Burn."),
 "SlowRoastPower": ("Slow Roast", "At the end of your turn, apply {Amount} Burn to a random enemy."),
 "LingeringFlamePower": ("Lingering Flame", "Burn on enemies with 6 or more no longer decays."),
 "EverburnPower": ("Everburn", "Burn never decays."),
 "FlashpointPower": ("Flashpoint", "Whenever you apply Burn, deal {Amount} damage to that enemy."),
 "TailwindPower": ("Tailwind", "At the start of your turn, gain {Amount} Flight if you have none."),
 "ThermalPower": ("Thermal", "At the start of your turn, gain {Amount} Flight per 5 total enemy Burn."),
 "AscendantPower": ("Ascendant", "Flight cuts enemy hits to a third instead of a half."),
 "ApexPredatorPower": ("Apex Predator", "While you have Flight, your attacks deal {Amount} more damage."),
 "SlipstreamPower": ("Slipstream", "Your next card costs {Amount} less."),
 "CinderAuraPower": ("Cinder Aura", "Whenever you Intercept a hit, draw {Amount} {Amount:plural:card|cards}."),
 "RingOfFirePower": ("Ring of Fire", "At the start of your turn, if you have no Intercept, gain Intercept {Amount}."),
 "PyreGuardPower": ("Pyre Guard", "Whenever you Intercept a hit, gain {Amount} Block."),
 "PhoenixRebirthPower": ("Phoenix Rebirth", "Once per combat, when you would die, heal to 50% HP and gain Intercept 3."),
 "PatientFlamePower": ("Patient Flame", "Retained cards apply {Amount} Burn when played."),
 "PilotLightPower": ("Pilot Light", "At the end of your turn, Retained Simmer cards gain {Amount} extra Simmer."),
 "KoujisLessonPower": ("Kouji's Lesson", "Your hand is no longer discarded at the end of your turn."),
 "WeakSpotMarkPower": ("Weak Spot", "Counts as a Weak Spot until the end of your turn."),
 "ThreatScannerPower": ("Threat Scanner", "At the start of your turn, enemies at Threat C or higher get {Amount} Burn."),
 "FullScanPower": ("Full Scan", "Your attacks deal {Amount} more damage per Threat tier of their target."),
 "MastersEyePower": ("Master's Eye", "Your attacks deal {Amount} more damage per Threat tier of their target."),
 "OrderOfTheAviatorsPower": ("Order of the Aviators", "The first Skill you play each turn costs 0."),
 "WhiteHeatPower": ("White Heat", "Fireball, Flame Orbs and Shockwave cost 0 and apply double Burn."),
 "MastersFlamePower": ("Master's Flame", "At the start of your turn, gain {Amount} Flight and {Amount} Intercept, and a random enemy gets twice that Burn."),
}
def merge(fn, d):
    p = os.path.join(L, fn); j = json.load(open(p, encoding="utf-8")); j.update(d)
    json.dump(j, open(p, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
c = {}
for n, (t, d) in CARDS.items(): c[key(n) + ".title"] = t; c[key(n) + ".description"] = d
merge("cards.json", c)
p = {}
for n, (t, d) in POWERS.items():
    k = key(n); p[k + ".title"] = t; p[k + ".description"] = d; p[k + ".smartDescription"] = d
merge("powers.json", p)

# ITEMS_V1: relics and potions (batch 6)
RELICS = {
 "KoujisWatch": ("Kouji's Watch", "At the start of your turn, if an enemy is Threat {Tier} (A) or higher, gain 1 Energy.", "It ticks faster when something dangerous is near."),
 "CinderCharm": ("Cinder Charm", "On the first turn of each combat, apply {Burn} Burn to ALL enemies.", "A bead of ash that never quite goes cold."),
 "HawksFeather": ("Hawk's Feather", "At the start of your turn, if you have no Flight, gain {Flight} Flight.", "Light enough to carry a whole bird."),
 "HeatPlate": ("Heat Plate", "On the first turn of each combat, gain {Intercept} Intercept.", "Scorched on one side, from the day a bullet found it."),
 "SittingStone": ("Sitting Stone", "At the end of your turn, gain {PerCard} Block for each card in your hand (max {Max}).", "Five hours is not so long."),
 "GemFragment": ("Gem Fragment", "Whenever an enemy dies with 5 or more Burn, heal {Heal} HP.", "A chip off something that was cracked once, on purpose."),
 # boss relics (Rare, one per build)
 "ShockwaveCore": ("Shockwave Core", "Burn deals {Bonus}% more damage. Whenever an enemy dies with Burn, ALL other enemies gain that much Burn.", "What is left when a fireball learns to be a shockwave."),
 "WingsOfLivingFire": ("Wings of Living Fire", "Whenever you gain Flight, gain {Bonus} more. At the start of your turn, if you have {Flight} or more Flight, gain 1 Energy.", "They burn brighter when he means it."),
 "InstinctFlame": ("Instinct Flame", "After each enemy turn, Intercept loses only 1 stack instead of half. Whenever Intercept stops a hit, deal {Damage} damage to the attacker.", "He never decided to stop the bullet. The fire did."),
 "FiveHourCandle": ("Five-Hour Candle", "Simmer cards grow twice as much each turn. The first Simmer card you play each turn draws {Cards} {Cards:plural:card|cards}.", "Lit at the start of the lesson. Still burning. He is still fidgeting."),
 "AnomalyTracker": ("Anomaly Tracker", "Enemies are a Weak Spot at {Percent}% HP or less. At the start of your turn, gain {PerTier} Block per Threat tier of the most dangerous enemy (max {Max}).", "Kouji's Watch, with every setting finally switched on."),
}
POTIONS = {
 "FlameTonic": ("Flame Tonic", "Apply {Burn} Burn to ALL enemies."),
 "FeatherDraught": ("Feather Draught", "Gain {Flight} Flight."),
 "WardFlask": ("Ward Flask", "Gain {Intercept} Intercept."),
 "ScoutsDrop": ("Scout's Drop", "Mark an enemy as a Weak Spot this turn and apply {Burn} Burn."),
 "PilotLightVial": ("Pilot Light Vial", "Gain Pilot Light {Simmer}: Retained Simmer cards gain extra Simmer each turn."),
 "PhoenixAsh": ("Phoenix Ash", "Gain {Flight} Flight and {Intercept} Intercept."),
}
r = {}
for n, (t, d, f) in RELICS.items(): r[key(n) + ".title"] = t; r[key(n) + ".description"] = d; r[key(n) + ".flavor"] = f
merge("relics.json", r)
po = {}
for n, (t, d) in POTIONS.items(): po[key(n) + ".title"] = t; po[key(n) + ".description"] = d
if not os.path.exists(os.path.join(L, "potions.json")): open(os.path.join(L, "potions.json"), "w", encoding="utf-8").write("{}")
merge("potions.json", po)
