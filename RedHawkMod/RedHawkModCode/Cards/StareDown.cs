using MegaCrit.Sts2.Core.CardSelection;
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

public sealed class StareDown() : RedHawkModCard(1, CardType.Skill, CardRarity.Uncommon, TargetType.AllEnemies)
{
    protected override IEnumerable<DynamicVar> CanonicalVars => [
        new DynamicVar("Weak", 2m),
        new DynamicVar("Burn", 2m)
    ];

    protected override async Task OnPlay(PlayerChoiceContext choiceContext, CardPlay cardPlay)
    {
        foreach (var e in CombatState!.HittableEnemies) RedHawkVfx.Spawn(VfxKind.StareDown, Owner.Creature, e);
        await Cmd.Wait(RedHawkVfx.SecondsToImpact(VfxKind.StareDown));
        var enemies = CombatState!.HittableEnemies.ToList();
        int i = ThreatRules.HighestThreatIndex(enemies.Select(ThreatReader.Tier).ToList());
        if (i < 0) return;
        await PowerCmd.Apply<WeakPower>(choiceContext, enemies[i], DynamicVars["Weak"].BaseValue, Owner.Creature, this);
        await PowerCmd.Apply<BurnPower>(choiceContext, enemies[i], DynamicVars["Burn"].BaseValue, Owner.Creature, this);
    }

    protected override void OnUpgrade()
    {
        DynamicVars["Weak"].UpgradeValueBy(1m);
        DynamicVars["Burn"].UpgradeValueBy(1m);
    }
}
