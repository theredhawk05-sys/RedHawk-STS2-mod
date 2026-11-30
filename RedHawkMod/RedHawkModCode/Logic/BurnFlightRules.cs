namespace RedHawkMod.RedHawkModCode.Logic;

/// <summary>Pure Flight numbers (no game references, unit tested).</summary>
public static class FlightRules
{
    public const int DivePerStack = 4;

    /// <summary>A hit that reaches a player with Flight is halved, rounded down.</summary>
    public static int ReduceHit(int hit) => hit <= 0 ? 0 : hit / 2;

    /// <summary>Ascendant: hits are cut to a third, rounded down.</summary>
    public static int ReduceHit(int hit, bool ascendant) => ascendant ? (hit <= 0 ? 0 : hit / 3) : ReduceHit(hit);

    /// <summary>Intent previews show the full hit; only a real attack in progress is reduced, while Flight is left.</summary>
    public static int HitAfterFlight(int hit, int flight, bool realAttack, bool ascendant) =>
        realAttack && flight > 0 ? ReduceHit(hit, ascendant) : hit;

    /// <summary>Damage Flight took off a hit (shown in the popup).</summary>
    public static int Saved(int hit, int after) => Math.Max(0, hit - after);

    /// <summary>Pinion Barrage: one hit of perStack per Flight, at least 1.</summary>
    public static int PinionDamage(int flight, int perStack) => Math.Max(1, flight * perStack);

    public static int HawksEyeDraw(int flight, int max) => Math.Clamp(flight, 0, max);

    public static int SkyfallDamage(int flight, int baseDamage, int perStack) => baseDamage + Math.Max(0, flight) * perStack;

    /// <summary>Wingspan doubles Flight: adds as many stacks as you have.</summary>
    public static int WingspanAdded(int flight) => Math.Max(0, flight);

    /// <summary>Thermal: +stacks Flight per 5 total enemy Burn.</summary>
    public static int ThermalGain(int totalEnemyBurn, int stacks) => totalEnemyBurn <= 0 ? 0 : totalEnemyBurn / 5 * stacks;

    /// <summary>Apex Predator: attacks deal +stacks damage while you have Flight.</summary>
    public static int ApexBonus(int flight, int stacks) => flight > 0 ? stacks : 0;

    /// <summary>Tailwind: gain stacks Flight only if you have none.</summary>
    public static int TailwindGain(int flight, int stacks) => flight > 0 ? 0 : stacks;

    public static int DiveDamage(int flight) => flight <= 0 ? 0 : flight * DivePerStack;
}

/// <summary>Pure Burn numbers (no game references, unit tested).</summary>
public static class BurnRules
{
    public const int DetonateMultiplier = 2;

    /// <summary>Stacks lost after each tick: a quarter of the stack, rounded down (Burn 1-3 does not decay).</summary>
    public static int Decay(int burn) => burn / 4;

    /// <summary>One tick: damage equals stacks; stacks drop by <see cref="Decay"/>.</summary>
    public static (int damage, int next) Tick(int burn) => Tick(burn, false, false);

    /// <summary>Tick with Everburn (never decays) and Lingering Flame (no decay at 6+).</summary>
    public static (int damage, int next) Tick(int burn, bool everburn, bool lingering)
    {
        if (burn <= 0) return (0, 0);
        bool noDecay = everburn || (lingering && burn >= LingeringAt);
        return (burn, noDecay ? burn : Math.Max(0, burn - Decay(burn)));
    }

    public const int LingeringAt = 6;

    public static int ScorchingRayDamage(int burn, int baseDamage) => IsScorched(burn) ? baseDamage * 2 : baseDamage;

    /// <summary>Wildfire: other enemies get half the target's Burn, rounded up.</summary>
    public static int WildfireCopy(int burn) => burn <= 0 ? 0 : (burn + 1) / 2;

    public static int MeltdownDamage(int burn, int mult) => burn <= 0 ? 0 : burn * mult;
    public static int ConflagrationDamage(int burn, int mult = 1) => Math.Max(0, burn) * mult;
    public static int BackdraftDamage(int burn) => Math.Max(0, burn);

    public static int DetonateDamage(int burn) => burn <= 0 ? 0 : burn * DetonateMultiplier;

    /// <summary>Fan the Flames doubles Burn, i.e. adds as many stacks as there are.</summary>
    public static int FanAdded(int burn) => burn <= 0 ? 0 : burn;

    public const int ScorchedAt = 5;
    public const int BlazingAt = 10;
    public const int BlazingSpread = 2;

    /// <summary>Scorched (Burn 5+): your attacks deal +25% to it.</summary>
    public static bool IsScorched(int burn) => burn >= ScorchedAt;

    /// <summary>Blazing (Burn 10+): each tick also gives <see cref="BlazingSpread"/> Burn to another enemy.</summary>
    public static bool IsBlazing(int burn) => burn >= BlazingAt;

    public static decimal DamageMultiplier(int burn) => IsScorched(burn) ? 1.25m : 1m;
}

/// <summary>Threat Tier and Weak Spot (pure).</summary>
public static class ThreatRules
{
    /// <summary>F=0 (no attack), E=1 (1-5), D=2 (6-10), C=3 (11-15), B=4 (16-25), A=5 (26+).</summary>
    public static int Tier(int damage) =>
        damage <= 0 ? 0 : damage <= 5 ? 1 : damage <= 10 ? 2 : damage <= 15 ? 3 : damage <= 25 ? 4 : 5;

    public static char Letter(int tier) => tier switch { <= 0 => 'F', 1 => 'E', 2 => 'D', 3 => 'C', 4 => 'B', _ => 'A' };

    /// <summary>Weak Spot: at 30% HP or less, or Burn 5+.</summary>
    public static bool IsWeakSpot(int hp, int maxHp, int burn) => hp * 100 <= maxHp * 30 || BurnRules.IsScorched(burn);

    /// <summary>Weak Spot including Mark the Weak Spot.</summary>
    public static bool IsWeakSpot(int hp, int maxHp, int burn, bool marked) => marked || IsWeakSpot(hp, maxHp, burn);

    /// <summary>Weak Spot with a custom HP threshold (Anomaly Tracker raises it to 50%).</summary>
    public static bool IsWeakSpot(int hp, int maxHp, int burn, bool marked, int percent) =>
        marked || hp * 100 <= maxHp * percent || BurnRules.IsScorched(burn);

    /// <summary>Crack the Gem: a Weak Spot enemy under <paramref name="limit"/> HP takes at least its HP (dies), else the base damage.</summary>
    public static int CrackDamage(bool weak, int hp, int baseDamage, int limit) => weak && hp < limit ? Math.Max(baseDamage, hp) : baseDamage;

    /// <summary>Pick Your Moment: double against tier C (3) or higher.</summary>
    public static int PickDamage(int tier, int baseDamage) => tier >= 3 ? baseDamage * 2 : baseDamage;

    /// <summary>Threat Assessment: block = mult x the sum of every enemy's tier.</summary>
    public static int AssessmentBlock(IEnumerable<int> tiers, int mult) => tiers.Sum() * mult;

    /// <summary>Stare Down: index of the first highest-tier enemy, -1 when there are none.</summary>
    public static int HighestThreatIndex(IReadOnlyList<int> tiers)
    {
        int best = -1;
        for (int i = 0; i < tiers.Count; i++) if (best < 0 || tiers[i] > tiers[best]) best = i;
        return best;
    }

    public static int FinalGemDamage(bool weak, int normal, int weakDamage) => weak ? weakDamage : normal;
    public static int TierBonus(int tier, int perTier) => Math.Max(0, tier) * perTier;

    /// <summary>Threat Scanner: Burn for enemies at tier C (3) or higher.</summary>
    public static int ScannerBurn(int tier, int amount) => tier >= 3 ? amount : 0;

    /// <summary>Order of the Aviators: the first Skill each turn costs 0.</summary>
    public static bool FirstSkillFree(int skillsPlayedThisTurn) => skillsPlayedThisTurn <= 0;
}

/// <summary>Simmer: a Retained card gains its bonus every turn it is held and resets when played (pure).</summary>
public static class SimmerRules
{
    public static int Grow(int bonus, int perTurn) => perTurn <= 0 ? bonus : bonus + perTurn;
    public static int Value(int baseValue, int bonus) => baseValue + bonus;
    public static int Reset() => 0;
    public static int Boost(int bonus, int extra) => extra <= 0 ? bonus : bonus + extra;
    public static int GrowIfRetained(int bonus, int perTurn, bool retained) => retained ? Grow(bonus, perTurn) : bonus;
}

/// <summary>Intercept: the next N hits are halved (after Flight, so both = a quarter); each gives the attacker
/// Burn = a quarter of the full hit (min 1). Max 3 stacks; unused stacks fade after the enemy turn (pure).</summary>
public static class InterceptRules
{
    public const int MaxStacks = 3;
    public static int Capped(int stacks) => Math.Clamp(stacks, 0, MaxStacks);

    public static int BurnForHit(int hit) => hit <= 0 ? 0 : Math.Max(1, hit / 4);
    public static int DamageAfter(int hit) => hit <= 0 ? 0 : hit / 2;

    /// <summary>Damage multiplier for an intercepted hit (stacks with Flight's multiplier).</summary>
    public static decimal Multiplier(int hit) => hit <= 0 ? 1m : (decimal)DamageAfter(hit) / hit;

    /// <summary>Ring of Fire: gain its stacks only if you have no Intercept left.</summary>
    public static int RingOfFireGain(int intercept, int stacks) => intercept > 0 ? 0 : stacks;

    /// <summary>Retaliate: half of all damage intercepted this combat, at least <paramref name="min"/>.</summary>
    public static int RetaliateDamage(int intercepted, int min) => Math.Max(min, intercepted / 2);

    public static int ReturnedDamage(int hits, int perHit) => Math.Max(0, hits) * perHit;

    public static int PhoenixHeal(int maxHp) => Math.Max(1, maxHp / 4);   // Blue Inferno: 25% Max HP

    public static bool IsAttacking(int intentDamage) => intentDamage > 0;
}

/// <summary>Per-combat Intercept totals: how many hits and how much damage were burned away (pure).</summary>
public sealed class InterceptStats
{
    public int Hits { get; private set; }
    public int Damage { get; private set; }
    public void Record(int hit) { if (hit <= 0) return; Hits++; Damage += hit; }
    public void Reset() { Hits = 0; Damage = 0; }
}

/// <summary>Retain support cards (pure): Five Hours, Patient Flame, Pilot Light, Kouji's Lesson.</summary>
public static class RetainRules
{
    public static int FiveHoursCost(int baseCost, int turnsRetained) => Math.Max(0, baseCost - Math.Max(0, turnsRetained));
    public static int PatientFlameBurn(bool retained, int amount) => retained && amount > 0 ? amount : 0;
    public static int PilotLightExtra(int stacks) => Math.Max(0, stacks);
    public static bool ShouldFlush(bool keepsHand) => !keepsHand;
}

/// <summary>Ancient powers (pure): White Heat and Master's Flame.</summary>
public static class AncientRules
{
    public static int WhiteHeatBurn(int amount) => amount * 2;
    public static bool IsWhiteHeatCard(string cardTypeName) => cardTypeName is "Fireball" or "FlameOrbs" or "Shockwave";
    public static int MastersFlameBurn(int stacks) => stacks * 2;
}
