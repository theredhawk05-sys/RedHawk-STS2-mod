using MegaCrit.Sts2.Core.Entities.Cards;
using MegaCrit.Sts2.Core.Entities.Creatures;

namespace RedHawkMod.RedHawkModCode.Cards;

/// <summary>Co-op only cards that help every living player on your side, including you.</summary>
public abstract class RedHawkTeamCard(int cost, CardType type, CardRarity rarity, TargetType target) :
    RedHawkModCard(cost, type, rarity, target)
{
    public override CardMultiplayerConstraint MultiplayerConstraint => CardMultiplayerConstraint.MultiplayerOnly;

    /// <summary>Every living player's creature (pets excluded).</summary>
    protected List<Creature> Team() =>
        CombatState!.GetTeammatesOf(Owner.Creature).Where(c => c.IsAlive && c.IsPlayer).ToList();
}
