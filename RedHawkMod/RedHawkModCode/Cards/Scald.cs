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

public sealed class Scald() : RedHawkModCard(1, CardType.Skill, CardRarity.Uncommon, TargetType.AllEnemies)
{
    public override bool GainsBlock => true;

    protected override IEnumerable<DynamicVar> CanonicalVars => [
        new BlockVar(6m, ValueProp.Move),
        new DynamicVar("Burn", 3m)
    ];

    protected override async Task OnPlay(PlayerChoiceContext choiceContext, CardPlay cardPlay)
    {
        foreach (var e in CombatState!.HittableEnemies) RedHawkVfx.Spawn(VfxKind.Scald, Owner.Creature, e);
        await Cmd.Wait(RedHawkVfx.SecondsToImpact(VfxKind.Scald));
        await CreatureCmd.GainBlock(Owner.Creature, DynamicVars.Block, cardPlay);
        foreach (var e in CombatState!.HittableEnemies.ToList())
            if (InterceptRules.IsAttacking(ThreatReader.IntentDamage(e)))
                await PowerCmd.Apply<BurnPower>(choiceContext, e, DynamicVars["Burn"].BaseValue, Owner.Creature, this);
    }

    protected override void OnUpgrade()
    {
        DynamicVars["Burn"].UpgradeValueBy(2m);
    }
}
