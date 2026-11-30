using MegaCrit.Sts2.Core.Commands;
using MegaCrit.Sts2.Core.Entities.Creatures;
using MegaCrit.Sts2.Core.Entities.Relics;
using MegaCrit.Sts2.Core.GameActions.Multiplayer;
using MegaCrit.Sts2.Core.Localization.DynamicVars;
using MegaCrit.Sts2.Core.Models;
using RedHawkMod.RedHawkModCode.Logic;
using RedHawkMod.RedHawkModCode.Powers;

namespace RedHawkMod.RedHawkModCode.Relics;

/// <summary>Alpha's Cracked Gem (key shockwave_core, Burn boss relic): whenever you apply Burn to an enemy, every other enemy gets half of it.</summary>
public sealed class ShockwaveCore : RedHawkModRelic
{
    public override RelicRarity Rarity => RelicRarity.Rare;

    protected override IEnumerable<DynamicVar> CanonicalVars => [];

    private bool _spreading;

    public override async Task AfterPowerAmountChanged(PlayerChoiceContext choiceContext, PowerModel power, decimal amount, Creature? applier, CardModel? cardSource)
    {
        if (_spreading || power is not BurnPower || applier != Owner.Creature) return;
        var target = power.Owner;
        if (target == null || target.Side == Owner.Creature.Side || target.CombatState == null) return;
        int spread = ItemRules.CrackedGemSpread((int)amount);
        if (spread <= 0) return;
        var others = target.CombatState.HittableEnemies.Where(c => c != target && c.IsAlive).ToList();
        if (others.Count == 0) return;
        Flash();
        _spreading = true;
        try
        {
            foreach (var other in others)
                await PowerCmd.Apply<BurnPower>(choiceContext, other, spread, Owner.Creature, null);
        }
        finally { _spreading = false; }
    }
}
