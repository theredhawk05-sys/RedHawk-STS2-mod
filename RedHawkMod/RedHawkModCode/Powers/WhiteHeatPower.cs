using MegaCrit.Sts2.Core.Combat;
using MegaCrit.Sts2.Core.Commands;
using MegaCrit.Sts2.Core.Entities.Cards;
using MegaCrit.Sts2.Core.Entities.Creatures;
using MegaCrit.Sts2.Core.Entities.Players;
using MegaCrit.Sts2.Core.Entities.Powers;
using MegaCrit.Sts2.Core.GameActions.Multiplayer;
using MegaCrit.Sts2.Core.Models;
using MegaCrit.Sts2.Core.ValueProps;
using RedHawkMod.RedHawkModCode.Logic;
using RedHawkMod.RedHawkModCode.Threat;
using RedHawkMod.RedHawkModCode.Vfx;

namespace RedHawkMod.RedHawkModCode.Powers;

/// <summary>Fireball, Flame Orbs and Shockwave cost 0 and apply double Burn.</summary>
public sealed class WhiteHeatPower : RedHawkModPower
{
    public override PowerType Type => PowerType.Buff;
    public override PowerStackType StackType => PowerStackType.Single;

    public override bool TryModifyEnergyCostInCombat(CardModel card, decimal originalCost, out decimal modifiedCost)
    {
        modifiedCost = originalCost;
        if (card.Owner.Creature != Owner || originalCost <= 0m || !AncientRules.IsWhiteHeatCard(card.GetType().Name)) return false;
        if (card.Pile?.Type != PileType.Hand) return false;
        modifiedCost = 0m;
        return true;
    }

    public override decimal ModifyPowerAmountGivenMultiplicative(PowerModel power, Creature giver, decimal amount, Creature? target, CardModel? cardSource)
    {
        if (giver != Owner || power is not BurnPower || cardSource == null || !AncientRules.IsWhiteHeatCard(cardSource.GetType().Name)) return 1m;
        return AncientRules.WhiteHeatBurn(1);
    }
}
