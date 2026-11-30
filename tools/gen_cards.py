"""Generates the card .cs files for RedHawkMod (Burn + Flight design). Run from repo root."""
import os
OUT = os.path.join("RedHawkMod", "RedHawkModCode", "Cards")
hdr = """using MegaCrit.Sts2.Core.CardSelection;
using MegaCrit.Sts2.Core.Commands;
using MegaCrit.Sts2.Core.Entities.Cards;
using MegaCrit.Sts2.Core.GameActions.Multiplayer;
using MegaCrit.Sts2.Core.Localization.DynamicVars;
using MegaCrit.Sts2.Core.Models.Powers;
using MegaCrit.Sts2.Core.ValueProps;
using RedHawkMod.RedHawkModCode.Logic;
using RedHawkMod.RedHawkModCode.Powers;
using RedHawkMod.RedHawkModCode.Threat;
using RedHawkMod.RedHawkModCode.Vfx;

namespace RedHawkMod.RedHawkModCode.Cards;

"""

def card(name, cost, typ, rar, tgt, vars_, body, up, extra="", base="RedHawkModCard"):
    with open(os.path.join(OUT, name + ".cs"), "w", encoding="utf-8") as f:
        f.write(hdr + f"""public sealed class {name}() : {base}({cost}, CardType.{typ}, CardRarity.{rar}, TargetType.{tgt})
{{
{extra}    protected override IEnumerable<DynamicVar> CanonicalVars => [
{vars_}
    ];

    protected override async Task OnPlay(PlayerChoiceContext choiceContext, CardPlay cardPlay)
    {{
{body}
    }}

    protected override void OnUpgrade()
    {{
{up}
    }}
}}
""")

D = '        new DamageVar({0}m, ValueProp.Move)'
BU = '        new DynamicVar("Burn", {0}m)'
FL = '        new DynamicVar("Flight", {0}m)'
B = '        new BlockVar({0}m, ValueProp.Move)'
burn = '        await PowerCmd.Apply<BurnPower>(choiceContext, cardPlay.Target, DynamicVars["Burn"].BaseValue, Owner.Creature, this);'
burnall = '        await PowerCmd.Apply<BurnPower>(choiceContext, CombatState?.HittableEnemies, DynamicVars["Burn"].BaseValue, Owner.Creature, this);'
flight = '        await PowerCmd.Apply<FlightPower>(choiceContext, Owner.Creature, DynamicVars["Flight"].BaseValue, Owner.Creature, this);'
nt = '        ArgumentNullException.ThrowIfNull(cardPlay.Target, "cardPlay.Target");\n'
single = nt + '''        await DamageCmd.Attack(DynamicVars.Damage.BaseValue).FromCard(this, cardPlay).Targeting(cardPlay.Target)
            .WithHitFx("vfx/vfx_attack_slash")
            .Execute(choiceContext);'''
up = lambda k, v: f'        DynamicVars{k}.UpgradeValueBy({v}m);'

card("Fireball", 1, "Attack", "Basic", "AnyEnemy", D.format(6) + ",\n" + BU.format(2),
     single + "\n" + burn, up(".Damage", 3) + "\n" + up('["Burn"]', 1))
card("TalonDash", 1, "Attack", "Basic", "AnyEnemy", D.format(5) + ",\n" + FL.format(1),
     single + "\n" + flight, up(".Damage", 3) + "\n" + up('["Flight"]', 1))
card("FlameShield", 1, "Skill", "Basic", "Self", B.format(5) + ',\n        new DynamicVar("DamageBack", 2m)',
     '''        await CreatureCmd.GainBlock(Owner.Creature, DynamicVars.Block, cardPlay);
        await PowerCmd.Apply<FlameBarrierPower>(choiceContext, Owner.Creature, DynamicVars["DamageBack"].BaseValue, Owner.Creature, this);''',
     up(".Block", 3) + "\n" + up('["DamageBack"]', 1), "    public override bool GainsBlock => true;\n\n")
card("Ignite", 1, "Skill", "Basic", "AnyEnemy", BU.format(3) + ",\n        new CardsVar(1)",
     nt + burn + "\n        await CardPileCmd.Draw(choiceContext, DynamicVars.Cards.BaseValue, Owner);", up('["Burn"]', 2))
card("FlameOrbs", 1, "Attack", "Common", "AnyEnemy", D.format(3) + ",\n" + BU.format(1) + ',\n        new DynamicVar("Hits", 3m)',
     nt + '''        await DamageCmd.Attack(DynamicVars.Damage.BaseValue).WithHitCount((int)DynamicVars["Hits"].BaseValue).FromCard(this, cardPlay).Targeting(cardPlay.Target)
            .WithHitFx("vfx/vfx_attack_slash")
            .Execute(choiceContext);
''' + burn, up(".Damage", 1) + "\n" + up('["Hits"]', 1))
card("Shockwave", 2, "Attack", "Common", "AllEnemies", D.format(8) + ",\n" + BU.format(1),
     '''        await DamageCmd.Attack(DynamicVars.Damage.BaseValue).FromCard(this, cardPlay).TargetingAllOpponents(CombatState)
            .WithHitFx("vfx/vfx_attack_slash")
            .Execute(choiceContext);
''' + burnall, up(".Damage", 3) + "\n" + up('["Burn"]', 1))
card("FireWings", 1, "Skill", "Common", "Self", FL.format(2), flight, up('["Flight"]', 1))
card("Detonate", 2, "Attack", "Uncommon", "AnyEnemy", '        new DynamicVar("Mult", 2m)',
     nt + '''        int burn = cardPlay.Target.GetPowerAmount<BurnPower>();
        if (burn <= 0) return;
        int damage = burn * (int)DynamicVars["Mult"].BaseValue;
        await PowerCmd.Remove<BurnPower>(cardPlay.Target);
        await CreatureCmd.Damage(choiceContext, cardPlay.Target, damage, ValueProp.Unpowered, Owner.Creature, this, cardPlay);''',
     up('["Mult"]', 1))
card("FanTheFlames", 1, "Skill", "Uncommon", "AnyEnemy", '        new DynamicVar("Mult", 2m)',
     nt + '''        int burn = cardPlay.Target.GetPowerAmount<BurnPower>();
        int add = BurnRules.FanAdded(burn);
        if (add > 0) await PowerCmd.Apply<BurnPower>(choiceContext, cardPlay.Target, add, Owner.Creature, this);''',
     "        EnergyCost.UpgradeBy(-1);",
     "    public override IEnumerable<CardKeyword> CanonicalKeywords => [CardKeyword.Exhaust];\n\n")
card("Dive", 1, "Attack", "Uncommon", "AnyEnemy", '        new DynamicVar("PerFlight", 4m)',
     nt + '''        int flight = Owner.Creature.GetPowerAmount<FlightPower>();
        if (flight <= 0) return;
        int damage = flight * (int)DynamicVars["PerFlight"].BaseValue;
        await PowerCmd.Remove<FlightPower>(Owner.Creature);
        await CreatureCmd.Damage(choiceContext, cardPlay.Target, damage, ValueProp.Move, Owner.Creature, this, cardPlay);''',
     up('["PerFlight"]', 2))
card("WingsForm", 2, "Power", "Rare", "Self", FL.format(1),
     '        await PowerCmd.Apply<WingsFormPower>(choiceContext, Owner.Creature, DynamicVars["Flight"].BaseValue, Owner.Creature, this);',
     "        EnergyCost.UpgradeBy(-1);")

# ---------------------------------------------------------------- batch 1: 17 new Commons
INT = '        new DynamicVar("Intercept", {0}m)'
SIM = '        new DynamicVar("Simmer", {0}m)'
RETAIN = "    public override IEnumerable<CardKeyword> CanonicalKeywords => [CardKeyword.Retain];\n\n"
GB = "    public override bool GainsBlock => true;\n\n"
intercept = '        await PowerCmd.Apply<FireInterceptPower>(choiceContext, Owner.Creature, DynamicVars["Intercept"].BaseValue, Owner.Creature, this);'
block = '        await CreatureCmd.GainBlock(Owner.Creature, DynamicVars.Block, cardPlay);'
hasflight = 'Owner.Creature.GetPowerAmount<FlightPower>() > 0'
GROWN_D = "    protected override DynamicVar Grown => DynamicVars.Damage;\n\n"

# Burn
card("CinderToss", 1, "Attack", "Common", "AnyEnemy", D.format(5) + ",\n" + BU.format(3), single + "\n" + burn,
     up(".Damage", 2) + "\n" + up('["Burn"]', 1))
card("SparkVolley", 1, "Attack", "Common", "AnyEnemy", D.format(3) + ",\n" + BU.format(1) + ',\n        new DynamicVar("Hits", 2m)',
     nt + '''        await DamageCmd.Attack(DynamicVars.Damage.BaseValue).WithHitCount((int)DynamicVars["Hits"].BaseValue).FromCard(this, cardPlay).Targeting(cardPlay.Target)
            .WithHitFx("vfx/vfx_attack_slash")
            .Execute(choiceContext);
        await PowerCmd.Apply<BurnPower>(choiceContext, cardPlay.Target, DynamicVars["Burn"].BaseValue * DynamicVars["Hits"].BaseValue, Owner.Creature, this);''',
     up('["Hits"]', 1))
card("Smolder", 0, "Skill", "Common", "AnyEnemy", BU.format(2), nt + burn, up('["Burn"]', 1), RETAIN)
card("Kindle", 1, "Skill", "Common", "AnyEnemy", BU.format(5), nt + burn, up('["Burn"]', 2))
# Flight
card("Swoop", 1, "Attack", "Common", "AnyEnemy", D.format(7) + ",\n" + B.format(3),
     single + f"\n        if ({hasflight}) await CreatureCmd.GainBlock(Owner.Creature, DynamicVars.Block, cardPlay);",
     up(".Damage", 2) + "\n" + up(".Block", 1), GB)
card("FeatherDart", 0, "Attack", "Common", "AnyEnemy", D.format(4), single, up(".Damage", 2), RETAIN)
card("Updraft", 1, "Skill", "Common", "Self", B.format(4) + ",\n" + FL.format(1), block + "\n" + flight, up(".Block", 2), GB)
card("WingGuard", 1, "Skill", "Common", "Self", B.format(6) + ',\n        new DynamicVar("Bonus", 3m)',
     f'''        decimal amount = DynamicVars.Block.BaseValue;
        if ({hasflight}) amount += DynamicVars["Bonus"].BaseValue;
        await CreatureCmd.GainBlock(Owner.Creature, amount, ValueProp.Move, cardPlay);''',
     up(".Block", 2) + "\n" + up('["Bonus"]', 1), GB)
# Intercept
card("SearingCounter", 1, "Attack", "Common", "AnyEnemy", D.format(5) + ",\n" + INT.format(1), single + "\n" + intercept, up(".Damage", 3))
card("FlameScreen", 1, "Skill", "Common", "Self", INT.format(1), intercept, "        EnergyCost.UpgradeBy(-1);")
card("CinderWall", 1, "Skill", "Common", "Self", B.format(6) + ',\n' + BU.format(2),
     block + '\n        await PowerCmd.Apply<CinderWallPower>(choiceContext, Owner.Creature, DynamicVars["Burn"].BaseValue, Owner.Creature, this);',
     up(".Block", 2) + "\n" + up('["Burn"]', 1), GB)
# Simmer
card("SlowFireball", 1, "Attack", "Common", "AnyEnemy", D.format(6) + ",\n" + SIM.format(3), single + "\n        SimmerReset();", up(".Damage", 2),
     GROWN_D, base="RedHawkSimmerCard")
card("BankedStrike", 1, "Attack", "Common", "AnyEnemy", D.format(7) + ",\n" + SIM.format(2), single + "\n        SimmerReset();", up(".Damage", 2),
     GROWN_D, base="RedHawkSimmerCard")
card("SitStill", 1, "Skill", "Common", "Self", B.format(5) + ",\n" + SIM.format(3), block + "\n        SimmerReset();", up(".Block", 2),
     GB + "    protected override DynamicVar Grown => DynamicVars.Block;\n\n", base="RedHawkSimmerCard")
# Threat
card("ScanStrike", 1, "Attack", "Common", "AnyEnemy", D.format(4) + ',\n        new DynamicVar("PerTier", 2m)',
     nt + '''        decimal damage = DynamicVars.Damage.BaseValue + DynamicVars["PerTier"].BaseValue * ThreatReader.Tier(cardPlay.Target);
        await DamageCmd.Attack(damage).FromCard(this, cardPlay).Targeting(cardPlay.Target)
            .WithHitFx("vfx/vfx_attack_slash")
            .Execute(choiceContext);''', up('["PerTier"]', 1))
card("GemSmash", 1, "Attack", "Common", "AnyEnemy", D.format(6) + ',\n        new DynamicVar("Mult", 2m)',
     nt + '''        decimal damage = DynamicVars.Damage.BaseValue;
        if (ThreatReader.IsWeakSpot(cardPlay.Target)) damage *= DynamicVars["Mult"].BaseValue;
        await DamageCmd.Attack(damage).FromCard(this, cardPlay).Targeting(cardPlay.Target)
            .WithHitFx("vfx/vfx_attack_slash")
            .Execute(choiceContext);''', up(".Damage", 3))
card("ThreatCheck", 0, "Skill", "Common", "Self", '        new CardsVar(1),\n        new DynamicVar("PerTier", 1m)',
     '''        await CardPileCmd.Draw(choiceContext, DynamicVars.Cards.BaseValue, Owner);
        decimal amount = DynamicVars["PerTier"].BaseValue * ThreatReader.HighestTier(Owner.Creature);
        if (amount > 0) await CreatureCmd.GainBlock(Owner.Creature, amount, ValueProp.Move, cardPlay);''', up(".Cards", 1), GB)

# ---- VFX hooks (inserted into OnPlay). anchor: text after which the call goes; wait=True blocks until the hit frame.
def vfx(name, kind, after, wait=True, to="cardPlay.Target", allenemies=False):
    p = os.path.join(OUT, name + ".cs")
    s = open(p, encoding="utf-8").read()
    if allenemies:
        call = ("        foreach (var e in CombatState!.HittableEnemies) RedHawkVfx.Spawn(VfxKind.%s, Owner.Creature, e);\n"
                "        await Cmd.Wait(RedHawkVfx.SecondsToImpact(VfxKind.%s));\n" % (kind, kind))
    elif wait:
        call = "        await RedHawkVfx.SpawnAndWaitForImpact(VfxKind.%s, Owner.Creature, %s);\n" % (kind, to)
    else:
        call = "        RedHawkVfx.Spawn(VfxKind.%s, Owner.Creature, %s);\n" % (kind, to)
    assert after in s, (name, after)
    s = s.replace(after, after + call, 1)
    open(p, "w", encoding="utf-8").write(s)

TGT = '        ArgumentNullException.ThrowIfNull(cardPlay.Target, "cardPlay.Target");\n'
START = "    protected override async Task OnPlay(PlayerChoiceContext choiceContext, CardPlay cardPlay)\n    {\n"
vfx("Fireball", "Fireball", TGT)
vfx("TalonDash", "TalonDash", TGT)
vfx("FlameOrbs", "Fireball", TGT)
vfx("Shockwave", "Fireball", START, allenemies=True)
vfx("FlameShield", "FlameShield", START, to="Owner.Creature")
vfx("Ignite", "BurnTick", TGT, wait=False)
vfx("FireWings", "FlightGain", START, wait=False, to="Owner.Creature")
vfx("WingsForm", "FlightGain", START, wait=False, to="Owner.Creature")
vfx("FanTheFlames", "BurnTick", "        int add = BurnRules.FanAdded(burn);\n", wait=False)
vfx("Detonate", "Detonate", "        if (burn <= 0) return;\n")
vfx("Dive", "Dive", "        if (flight <= 0) return;\n")
vfx("CinderToss", "Fireball", TGT); vfx("SparkVolley", "Fireball", TGT); vfx("Smolder", "BurnTick", TGT, wait=False); vfx("Kindle", "BurnTick", TGT, wait=False)
vfx("Swoop", "TalonDash", TGT); vfx("FeatherDart", "TalonDash", TGT); vfx("Updraft", "FlightGain", START, wait=False, to="Owner.Creature")
vfx("WingGuard", "FlameShield", START, wait=False, to="Owner.Creature"); vfx("SearingCounter", "Fireball", TGT)
vfx("FlameScreen", "FlameShield", START, wait=False, to="Owner.Creature"); vfx("CinderWall", "FlameShield", START, wait=False, to="Owner.Creature")
vfx("SlowFireball", "Fireball", TGT); vfx("BankedStrike", "Fireball", TGT); vfx("SitStill", "FlameShield", START, wait=False, to="Owner.Creature")
vfx("ScanStrike", "TalonDash", TGT); vfx("GemSmash", "Fireball", TGT)

# ---------------------------------------------------------------- batch 2: Burn + Flight Uncommons/Rares
EXH = "    public override IEnumerable<CardKeyword> CanonicalKeywords => [CardKeyword.Exhaust];\n\n"
V = lambda k, n: f'        new DynamicVar("{k}", {n}m)'
cost_down = "        EnergyCost.UpgradeBy(-1);"
def power(name, cost, rar, pw, n, upgrade_amount=False):
    card(name, cost, "Power", rar, "Self", V("Amount", n),
         f'        await PowerCmd.Apply<{pw}>(choiceContext, Owner.Creature, DynamicVars["Amount"].BaseValue, Owner.Creature, this);',
         up('["Amount"]', 1) if upgrade_amount else cost_down)
def power1(name, cost, rar, pw):   # single-stack marker power, upgrade = cost down
    card(name, cost, "Power", rar, "Self", V("Amount", 1),
         f'        await PowerCmd.Apply<{pw}>(choiceContext, Owner.Creature, 1, Owner.Creature, this);', cost_down)
tburn = "        int burn = cardPlay.Target.GetPowerAmount<BurnPower>();\n"
# Burn
card("Wildfire", 2, "Attack", "Uncommon", "AnyEnemy", D.format(6), single + "\n" + tburn + """        int copy = BurnRules.WildfireCopy(burn);
        if (copy > 0)
            foreach (var other in CombatState!.HittableEnemies.Where(e => e != cardPlay.Target).ToList())
                await PowerCmd.Apply<BurnPower>(choiceContext, other, copy, Owner.Creature, this);""", up(".Damage", 3))
card("ScorchingRay", 1, "Attack", "Uncommon", "AnyEnemy", D.format(7), nt + tburn + """        decimal damage = BurnRules.ScorchingRayDamage(burn, (int)DynamicVars.Damage.BaseValue);
        await DamageCmd.Attack(damage).FromCard(this, cardPlay).Targeting(cardPlay.Target)
            .WithHitFx("vfx/vfx_attack_slash")
            .Execute(choiceContext);""", up(".Damage", 3))
card("Backdraft", 1, "Skill", "Uncommon", "AnyEnemy", V("Mult", 1), nt + tburn + """        int damage = BurnRules.BackdraftDamage(burn);
        if (damage <= 0) return;
        await CreatureCmd.Damage(choiceContext, cardPlay.Target, damage, ValueProp.Unblockable | ValueProp.Unpowered, Owner.Creature, this, cardPlay);""", cost_down)
card("EmberStorm", 2, "Skill", "Uncommon", "AllEnemies", BU.format(2) + ",\n        new CardsVar(1)",
     burnall + "\n        await CardPileCmd.Draw(choiceContext, DynamicVars.Cards.BaseValue, Owner);", up('["Burn"]', 1))
card("HeatHaze", 1, "Skill", "Uncommon", "AnyEnemy", BU.format(2) + ",\n" + V("Weak", 1),
     nt + burn + '\n        await PowerCmd.Apply<WeakPower>(choiceContext, cardPlay.Target, DynamicVars["Weak"].BaseValue, Owner.Creature, this);',
     up('["Burn"]', 1) + "\n" + up('["Weak"]', 1))
power("SlowRoast", 1, "Uncommon", "SlowRoastPower", 1, True)
power1("LingeringFlame", 1, "Uncommon", "LingeringFlamePower")
card("Conflagration", 2, "Attack", "Rare", "AllEnemies", V("Mult", 1), """        foreach (var e in CombatState!.HittableEnemies.ToList())
        {
            int damage = BurnRules.ConflagrationDamage(e.GetPowerAmount<BurnPower>());
            if (damage > 0) await CreatureCmd.Damage(choiceContext, e, damage, ValueProp.Unblockable | ValueProp.Unpowered, Owner.Creature, this, cardPlay);
        }""", cost_down, EXH)
card("Meltdown", 3, "Attack", "Rare", "AnyEnemy", V("Mult", 3), nt + tburn + """        int damage = BurnRules.MeltdownDamage(burn, (int)DynamicVars["Mult"].BaseValue);
        if (damage <= 0) return;
        await PowerCmd.Remove<BurnPower>(cardPlay.Target);
        await CreatureCmd.Damage(choiceContext, cardPlay.Target, damage, ValueProp.Unpowered, Owner.Creature, this, cardPlay);""", up('["Mult"]', 1))
card("Flashover", 1, "Skill", "Rare", "AllEnemies", V("Mult", 2), """        foreach (var e in CombatState!.HittableEnemies.ToList())
        {
            int add = BurnRules.FanAdded(e.GetPowerAmount<BurnPower>());
            if (add > 0) await PowerCmd.Apply<BurnPower>(choiceContext, e, add, Owner.Creature, this);
        }""", cost_down, EXH)
power1("Everburn", 2, "Rare", "EverburnPower")
power("Flashpoint", 1, "Rare", "FlashpointPower", 2, True)
# Flight
card("PinionBarrage", 1, "Attack", "Uncommon", "AnyEnemy", V("PerFlight", 3), nt + """        int damage = FlightRules.PinionDamage(Owner.Creature.GetPowerAmount<FlightPower>(), (int)DynamicVars["PerFlight"].BaseValue);
        await DamageCmd.Attack(damage).FromCard(this, cardPlay).Targeting(cardPlay.Target)
            .WithHitFx("vfx/vfx_attack_slash")
            .Execute(choiceContext);""", up('["PerFlight"]', 1))
card("TalonFlurry", 1, "Attack", "Uncommon", "AnyEnemy", D.format(3) + ',\n' + V("Hits", 4), nt + """        await DamageCmd.Attack(DynamicVars.Damage.BaseValue).WithHitCount((int)DynamicVars["Hits"].BaseValue).FromCard(this, cardPlay).Targeting(cardPlay.Target)
            .WithHitFx("vfx/vfx_attack_slash")
            .Execute(choiceContext);""", up('["Hits"]', 1))
card("HawksEye", 1, "Skill", "Uncommon", "Self", V("Max", 3), """        int n = FlightRules.HawksEyeDraw(Owner.Creature.GetPowerAmount<FlightPower>(), (int)DynamicVars["Max"].BaseValue);
        if (n > 0) await CardPileCmd.Draw(choiceContext, n, Owner);""", up('["Max"]', 1))
card("Slipstream", 0, "Skill", "Uncommon", "Self", FL.format(1),
     flight + "\n        await PowerCmd.Apply<SlipstreamPower>(choiceContext, Owner.Creature, 1, Owner.Creature, this);", up('["Flight"]', 1))
card("LiftOff", 1, "Skill", "Uncommon", "Self", FL.format(3), flight, up('["Flight"]', 2), EXH)
power("Tailwind", 1, "Uncommon", "TailwindPower", 1)
power("Thermal", 1, "Uncommon", "ThermalPower", 1)
card("Skyfall", 2, "Attack", "Rare", "AnyEnemy", V("Base", 10) + ',\n' + V("PerFlight", 4), nt + """        int flight = Owner.Creature.GetPowerAmount<FlightPower>();
        int damage = FlightRules.SkyfallDamage(flight, (int)DynamicVars["Base"].BaseValue, (int)DynamicVars["PerFlight"].BaseValue);
        if (flight > 0) await PowerCmd.Remove<FlightPower>(Owner.Creature);
        await CreatureCmd.Damage(choiceContext, cardPlay.Target, damage, ValueProp.Move, Owner.Creature, this, cardPlay);""", up('["PerFlight"]', 2))
card("Stormfront", 3, "Skill", "Rare", "AllEnemies", FL.format(5) + ",\n" + BU.format(3), flight + "\n" + burnall,
     up('["Flight"]', 1) + "\n" + up('["Burn"]', 1))
card("Wingspan", 1, "Skill", "Rare", "Self", V("Mult", 2), """        int add = FlightRules.WingspanAdded(Owner.Creature.GetPowerAmount<FlightPower>());
        if (add > 0) await PowerCmd.Apply<FlightPower>(choiceContext, Owner.Creature, add, Owner.Creature, this);""", cost_down, EXH)
power1("Ascendant", 2, "Rare", "AscendantPower")
power("ApexPredator", 1, "Rare", "ApexPredatorPower", 3, True)

vfx("Wildfire", "Fireball", TGT); vfx("ScorchingRay", "Fireball", TGT); vfx("Backdraft", "BurnTick", TGT, wait=False)
vfx("EmberStorm", "BurnTick", START, allenemies=True); vfx("HeatHaze", "BurnTick", TGT, wait=False)
for n_ in ["SlowRoast", "LingeringFlame", "Everburn", "Flashpoint"]: vfx(n_, "FlameShield", START, wait=False, to="Owner.Creature")
vfx("Conflagration", "Detonate", START, allenemies=True); vfx("Meltdown", "Detonate", "        if (damage <= 0) return;\n")
vfx("Flashover", "BurnTick", START, allenemies=True)
vfx("PinionBarrage", "TalonDash", TGT); vfx("TalonFlurry", "TalonDash", TGT)
for n_ in ["HawksEye", "Slipstream", "LiftOff", "Tailwind", "Thermal", "Stormfront", "Wingspan", "Ascendant", "ApexPredator"]:
    vfx(n_, "FlightGain", START, wait=False, to="Owner.Creature")
vfx("Skyfall", "Dive", "        int flight = Owner.Creature.GetPowerAmount<FlightPower>();\n")
B2 = ["Wildfire","ScorchingRay","Backdraft","EmberStorm","HeatHaze","SlowRoast","LingeringFlame","Conflagration","Meltdown","Flashover","Everburn","Flashpoint",
      "PinionBarrage","TalonFlurry","HawksEye","Slipstream","LiftOff","Tailwind","Thermal","Skyfall","Stormfront","Wingspan","Ascendant","ApexPredator"]

# ---------------------------------------------------------------- batch 3: Intercept Uncommons/Rares
def icard(name, cost, typ, rar, extra_vars, body, upg, tgt="Self", extra=""):
    card(name, cost, typ, rar, tgt, extra_vars, body, upg, extra)
icept = lambda n: INT.format(n)
card("Retaliate", 1, "Attack", "Uncommon", "AnyEnemy", V("Min", 6), nt + """        int damage = InterceptRules.RetaliateDamage(InterceptTracker.For(Owner.Creature).Damage, (int)DynamicVars["Min"].BaseValue);
        await DamageCmd.Attack(damage).FromCard(this, cardPlay).Targeting(cardPlay.Target)
            .WithHitFx("vfx/vfx_attack_slash")
            .Execute(choiceContext);""", up('["Min"]', 3))
card("SearTheAir", 1, "Skill", "Uncommon", "Self", icept(2), intercept, up('["Intercept"]', 1), EXH)
card("BulletBurn", 0, "Skill", "Uncommon", "Self", icept(1), intercept, up('["Intercept"]', 1), RETAIN)
card("MirrorFlame", 2, "Skill", "Uncommon", "Self", icept(2) + ",\n" + B.format(8), block + "\n" + intercept, up(".Block", 3), GB)
card("Scald", 1, "Skill", "Uncommon", "AllEnemies", B.format(6) + ",\n" + BU.format(3), block + """
        foreach (var e in CombatState!.HittableEnemies.ToList())
            if (InterceptRules.IsAttacking(ThreatReader.IntentDamage(e)))
                await PowerCmd.Apply<BurnPower>(choiceContext, e, DynamicVars["Burn"].BaseValue, Owner.Creature, this);""", up('["Burn"]', 2), GB)
power("CinderAura", 1, "Uncommon", "CinderAuraPower", 1)
power("RingOfFire", 2, "Uncommon", "RingOfFirePower", 1)
card("ReturnedToSender", 2, "Attack", "Rare", "AnyEnemy", V("PerHit", 3), nt + """        int damage = InterceptRules.ReturnedDamage(InterceptTracker.For(Owner.Creature).Hits, (int)DynamicVars["PerHit"].BaseValue);
        await DamageCmd.Attack(damage).FromCard(this, cardPlay).Targeting(cardPlay.Target)
            .WithHitFx("vfx/vfx_attack_slash")
            .Execute(choiceContext);""", up('["PerHit"]', 1))
card("WallOfFlame", 2, "Skill", "Rare", "Self", icept(3), intercept, up('["Intercept"]', 1), EXH)
card("BlazeNet", 3, "Skill", "Rare", "Self", icept(5), intercept, up('["Intercept"]', 2), EXH)
power("PyreGuard", 2, "Rare", "PyreGuardPower", 4, True)
power1("PhoenixRebirth", 3, "Rare", "PhoenixRebirthPower")

vfx("Retaliate", "Fireball", TGT); vfx("ReturnedToSender", "Fireball", TGT)
for n_ in ["SearTheAir", "BulletBurn", "MirrorFlame", "WallOfFlame", "BlazeNet", "CinderAura", "RingOfFire", "PyreGuard", "PhoenixRebirth"]:
    vfx(n_, "FlameShield", START, wait=False, to="Owner.Creature")
vfx("Scald", "BurnTick", START, allenemies=True)
B3 = ["Retaliate","SearTheAir","BulletBurn","MirrorFlame","Scald","CinderAura","RingOfFire","ReturnedToSender","WallOfFlame","BlazeNet","PyreGuard","PhoenixRebirth"]
# ---------------------------------------------------------------- batch 4: Simmer Uncommons/Rares
alld = """        await DamageCmd.Attack(DynamicVars.Damage.BaseValue).FromCard(this, cardPlay).TargetingAllOpponents(CombatState)
            .WithHitFx("vfx/vfx_attack_slash")
            .Execute(choiceContext);
        SimmerReset();"""
card("GatheringBlast", 2, "Attack", "Uncommon", "AllEnemies", D.format(10) + ",\n" + SIM.format(4), alld, up(".Damage", 3), GROWN_D, base="RedHawkSimmerCard")
card("PressureWave", 1, "Attack", "Uncommon", "AnyEnemy", D.format(8) + ",\n" + SIM.format(2), single + "\n        SimmerReset();", up(".Damage", 2), GROWN_D, base="RedHawkSimmerCard")
card("SteadyBreath", 1, "Skill", "Uncommon", "Self", B.format(6) + ",\n" + SIM.format(2), block + "\n        SimmerReset();", up(".Block", 2),
     GB + "    protected override DynamicVar Grown => DynamicVars.Block;\n\n", base="RedHawkSimmerCard")
card("Meditation", 1, "Skill", "Uncommon", "Self", V("Turns", 1), '        await PowerCmd.Apply<RetainHandPower>(choiceContext, Owner.Creature, DynamicVars["Turns"].BaseValue, Owner.Creature, this);', cost_down)
card("HoldTheFlame", 0, "Skill", "Uncommon", "Self", SIM.format(2), """        foreach (var c in PileType.Hand.GetPile(Owner).Cards.OfType<RedHawkSimmerCard>().ToList())
            c.SimmerBoost((int)DynamicVars["Simmer"].BaseValue);""", up('["Simmer"]', 1))
power("PatientFlame", 1, "Uncommon", "PatientFlamePower", 2, True)
power("PilotLight", 1, "Uncommon", "PilotLightPower", 1)
card("WrathOfTheFireball", 2, "Attack", "Rare", "AnyEnemy", D.format(12) + ",\n" + SIM.format(6), single + "\n        SimmerReset();", up(".Damage", 4), GROWN_D, base="RedHawkSimmerCard")
card("ShockwaveRising", 3, "Attack", "Rare", "AllEnemies", D.format(20) + ",\n" + SIM.format(8), alld, up(".Damage", 5), GROWN_D + EXH, base="RedHawkSimmerCard")
card("FiveHours", 3, "Skill", "Rare", "Self", B.format(12) + ",\n" + INT.format(2), block + "\n" + intercept + "\n        _turns = 0;", up(".Block", 4),
     GB + RETAIN + """    private int _turns;

    public override bool HasTurnEndInHandEffect => true;

    protected override Task OnTurnEndInHand(PlayerChoiceContext choiceContext)
    {
        if (!ShouldRetainThisTurn) return Task.CompletedTask;
        _turns++;
        int want = RetainRules.FiveHoursCost(EnergyCost.Canonical, _turns);
        int now = EnergyCost.GetAmountToSpend();
        if (now > want) EnergyCost.AddUntilPlayed(want - now);
        return Task.CompletedTask;
    }

""")
card("DeepFocus", 0, "Skill", "Rare", "Self", V("Energy", 2), """        await PowerCmd.Apply<EnergyNextTurnPower>(choiceContext, Owner.Creature, DynamicVars["Energy"].BaseValue, Owner.Creature, this);
        await PowerCmd.Apply<RetainHandPower>(choiceContext, Owner.Creature, 1, Owner.Creature, this);""", up('["Energy"]', 1), EXH)
power1("KoujisLesson", 2, "Rare", "KoujisLessonPower")

SIMV = "alld"
vfx("GatheringBlast", "Fireball", START, allenemies=True); vfx("ShockwaveRising", "Fireball", START, allenemies=True)
vfx("PressureWave", "Fireball", TGT); vfx("WrathOfTheFireball", "Fireball", TGT)
for n_ in ["SteadyBreath", "Meditation", "HoldTheFlame", "PatientFlame", "PilotLight", "FiveHours", "DeepFocus", "KoujisLesson"]:
    vfx(n_, "FlameShield", START, wait=False, to="Owner.Creature")
B4 = ["GatheringBlast","PressureWave","SteadyBreath","Meditation","HoldTheFlame","PatientFlame","PilotLight","WrathOfTheFireball","ShockwaveRising","FiveHours","DeepFocus","KoujisLesson"]
# ---------------------------------------------------------------- batch 5: Threat Uncommons/Rares + Ancients
card("CrackTheGem", 2, "Attack", "Uncommon", "AnyEnemy", D.format(14) + ",\n" + V("Limit", 15), nt + """        int hp = cardPlay.Target.CurrentHp;
        bool weak = ThreatReader.IsWeakSpot(cardPlay.Target);
        int limit = (int)DynamicVars["Limit"].BaseValue;
        int damage = ThreatRules.CrackDamage(weak, hp, (int)DynamicVars.Damage.BaseValue, limit);
        if (weak && hp < limit)
            await CreatureCmd.Damage(choiceContext, cardPlay.Target, damage, ValueProp.Unblockable | ValueProp.Unpowered, Owner.Creature, this, cardPlay);
        else
            await DamageCmd.Attack(damage).FromCard(this, cardPlay).Targeting(cardPlay.Target)
                .WithHitFx("vfx/vfx_attack_slash")
                .Execute(choiceContext);""", up(".Damage", 4) + "\n" + up('["Limit"]', 5), EXH)
card("PickYourMoment", 1, "Attack", "Uncommon", "AnyEnemy", D.format(7), nt + """        decimal damage = ThreatRules.PickDamage(ThreatReader.Tier(cardPlay.Target), (int)DynamicVars.Damage.BaseValue);
        await DamageCmd.Attack(damage).FromCard(this, cardPlay).Targeting(cardPlay.Target)
            .WithHitFx("vfx/vfx_attack_slash")
            .Execute(choiceContext);""", up(".Damage", 3))
card("MarkTheWeakSpot", 1, "Skill", "Uncommon", "AnyEnemy", V("Amount", 1), nt + '        await PowerCmd.Apply<WeakSpotMarkPower>(choiceContext, cardPlay.Target, 1, Owner.Creature, this);', cost_down)
card("ThreatAssessment", 1, "Skill", "Uncommon", "Self", V("Mult", 2), """        var tiers = CombatState!.HittableEnemies.Select(ThreatReader.Tier).ToList();
        int amount = ThreatRules.AssessmentBlock(tiers, (int)DynamicVars["Mult"].BaseValue);
        if (amount > 0) await CreatureCmd.GainBlock(Owner.Creature, amount, ValueProp.Move, cardPlay);""", up('["Mult"]', 1), GB)
card("StareDown", 1, "Skill", "Uncommon", "AllEnemies", V("Weak", 2) + ",\n" + BU.format(2), """        var enemies = CombatState!.HittableEnemies.ToList();
        int i = ThreatRules.HighestThreatIndex(enemies.Select(ThreatReader.Tier).ToList());
        if (i < 0) return;
        await PowerCmd.Apply<WeakPower>(choiceContext, enemies[i], DynamicVars["Weak"].BaseValue, Owner.Creature, this);
        await PowerCmd.Apply<BurnPower>(choiceContext, enemies[i], DynamicVars["Burn"].BaseValue, Owner.Creature, this);""",
     up('["Weak"]', 1) + "\n" + up('["Burn"]', 1))
card("KoujisTip", 0, "Skill", "Uncommon", "Self", "        new CardsVar(2)", """        await CardPileCmd.Draw(choiceContext, DynamicVars.Cards.BaseValue, Owner);
        var pick = (await CardSelectCmd.FromHand(choiceContext, Owner, new CardSelectorPrefs(CardSelectorPrefs.DiscardSelectionPrompt, 1), null, this)).ToList();
        if (pick.Count > 0) await CardCmd.Discard(choiceContext, pick);""", up(".Cards", 1))
power("ThreatScanner", 1, "Uncommon", "ThreatScannerPower", 2, True)
card("FinalGem", 3, "Attack", "Rare", "AnyEnemy", D.format(15) + ",\n" + V("WeakDmg", 30), nt + """        decimal damage = ThreatRules.FinalGemDamage(ThreatReader.IsWeakSpot(cardPlay.Target), (int)DynamicVars.Damage.BaseValue, (int)DynamicVars["WeakDmg"].BaseValue);
        await DamageCmd.Attack(damage).FromCard(this, cardPlay).Targeting(cardPlay.Target)
            .WithHitFx("vfx/vfx_attack_slash")
            .Execute(choiceContext);""", up(".Damage", 5) + "\n" + up('["WeakDmg"]', 10))
card("AnkokusShadow", 3, "Attack", "Rare", "AnyEnemy", D.format(18) + ",\n" + V("Weak", 2) + ",\n" + V("Vulnerable", 2) + ",\n" + BU.format(5), single + """
        await PowerCmd.Apply<WeakPower>(choiceContext, cardPlay.Target, DynamicVars["Weak"].BaseValue, Owner.Creature, this);
        await PowerCmd.Apply<VulnerablePower>(choiceContext, cardPlay.Target, DynamicVars["Vulnerable"].BaseValue, Owner.Creature, this);
""" + burn, up(".Damage", 4) + "\n" + up('["Burn"]', 2))
card("SunpoGem", 0, "Skill", "Rare", "Self", V("Energy", 2) + ",\n        new CardsVar(2)", """        await PlayerCmd.GainEnergy(DynamicVars["Energy"].BaseValue, Owner);
        await CardPileCmd.Draw(choiceContext, DynamicVars.Cards.BaseValue, Owner);""", up('["Energy"]', 1), EXH)
card("FullScan", 1, "Skill", "Rare", "Self", V("Amount", 1), '        await PowerCmd.Apply<FullScanPower>(choiceContext, Owner.Creature, DynamicVars["Amount"].BaseValue, Owner.Creature, this);', cost_down, EXH)
power1("OrderOfTheAviators", 2, "Rare", "OrderOfTheAviatorsPower")
power("MastersEye", 2, "Rare", "MastersEyePower", 1, True)
power1("WhiteHeat", 3, "Ancient", "WhiteHeatPower")
power("MastersFlame", 3, "Ancient", "MastersFlamePower", 1)

vfx("CrackTheGem", "Detonate", TGT); vfx("PickYourMoment", "TalonDash", TGT); vfx("FinalGem", "Dive", TGT); vfx("AnkokusShadow", "Fireball", TGT)
vfx("MarkTheWeakSpot", "BurnTick", TGT, wait=False); vfx("StareDown", "BurnTick", START, allenemies=True)
for n_ in ["ThreatAssessment", "KoujisTip", "ThreatScanner", "SunpoGem", "FullScan", "OrderOfTheAviators", "MastersEye", "WhiteHeat", "MastersFlame"]:
    vfx(n_, "FlameShield", START, wait=False, to="Owner.Creature")
B5 = ["CrackTheGem","PickYourMoment","MarkTheWeakSpot","ThreatAssessment","StareDown","KoujisTip","ThreatScanner","FinalGem","AnkokusShadow","SunpoGem","FullScan","OrderOfTheAviators","MastersEye","WhiteHeat","MastersFlame"]
NEW = ["CinderToss","SparkVolley","Smolder","Kindle","Swoop","FeatherDart","Updraft","WingGuard","SearingCounter","FlameScreen","CinderWall","SlowFireball","BankedStrike","SitStill","ScanStrike","GemSmash","ThreatCheck"] + B2 + B3 + B4 + B5
for n in ["Fireball","TalonDash","FlameOrbs","Shockwave","FlameShield","Ignite","FireWings","WingsForm","FanTheFlames","Detonate","Dive"] + NEW:
    p = os.path.join(OUT, n + ".cs"); s = open(p, encoding="utf-8").read()
    s = s.replace("using RedHawkMod.RedHawkModCode.Powers;\n", "using RedHawkMod.RedHawkModCode.Powers;\nusing RedHawkMod.RedHawkModCode.Vfx;\n", 1) if "Vfx;" not in s else s
    if "Cmd.Wait" in s and "using MegaCrit.Sts2.Core.Commands;" not in s: s = "using MegaCrit.Sts2.Core.Commands;\n" + s
    open(p, "w", encoding="utf-8").write(s)
