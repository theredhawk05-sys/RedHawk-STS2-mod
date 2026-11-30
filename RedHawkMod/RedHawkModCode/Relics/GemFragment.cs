using MegaCrit.Sts2.Core.Commands;
using MegaCrit.Sts2.Core.Entities.Creatures;
using MegaCrit.Sts2.Core.Entities.Players;
using MegaCrit.Sts2.Core.Entities.Relics;
using MegaCrit.Sts2.Core.GameActions.Multiplayer;
using MegaCrit.Sts2.Core.Localization.DynamicVars;
using MegaCrit.Sts2.Core.Models;
using MegaCrit.Sts2.Core.Rooms;
using MegaCrit.Sts2.Core.ValueProps;
using RedHawkMod.RedHawkModCode.Logic;
using RedHawkMod.RedHawkModCode.Threat;

namespace RedHawkMod.RedHawkModCode.Relics;

/// <summary>Mini-Sunpo Shard (key gem_fragment): when an enemy that was a Weak Spot before the killing hit dies (gem smashed),
/// heal and gain Energy next turn.</summary>
public sealed class GemFragment : RedHawkModRelic
{
    public override RelicRarity Rarity => RelicRarity.Rare;

    protected override IEnumerable<DynamicVar> CanonicalVars => [new HealVar(3m), new EnergyVar(1)];

    private readonly HashSet<Creature> _weakBeforeHit = [];
    private int _pendingEnergy;

    public override Task AfterRoomEntered(AbstractRoom room)
    {
        if (room is CombatRoom) { _weakBeforeHit.Clear(); _pendingEnergy = 0; }
        return Task.CompletedTask;
    }

    public override Task BeforeDamageReceived(PlayerChoiceContext choiceContext, Creature target, decimal amount, ValueProp props, Creature? dealer, CardModel? cardSource)
    {
        if (target.Side == Owner.Creature.Side) return Task.CompletedTask;
        if (ThreatReader.IsWeakSpot(target)) _weakBeforeHit.Add(target); else _weakBeforeHit.Remove(target);
        return Task.CompletedTask;
    }

    public override async Task AfterDamageReceived(PlayerChoiceContext choiceContext, Creature target, DamageResult result, ValueProp props, Creature? dealer, CardModel? cardSource)
    {
        if (target.Side == Owner.Creature.Side) return;
        bool weak = _weakBeforeHit.Remove(target);
        if (!ItemRules.ShardTriggers(weak, result.WasTargetKilled)) return;
        Flash();
        _pendingEnergy += (int)DynamicVars.Energy.BaseValue;
        await CreatureCmd.Heal(Owner.Creature, DynamicVars.Heal.BaseValue);
    }

    public override async Task AfterPlayerTurnStart(PlayerChoiceContext choiceContext, Player player)
    {
        if (player != Owner || _pendingEnergy <= 0) return;
        int e = _pendingEnergy;
        _pendingEnergy = 0;
        Flash();
        await PlayerCmd.GainEnergy(e, Owner);
    }
}
