using BaseLib.Abstracts;
using BaseLib.Extensions;
using BaseLib.Utils;
using MegaCrit.Sts2.Core.Commands;
using MegaCrit.Sts2.Core.Entities.Cards;
using MegaCrit.Sts2.Core.GameActions.Multiplayer;
using MegaCrit.Sts2.Core.Localization.DynamicVars;
using MegaCrit.Sts2.Core.Models.CardPools;
using MegaCrit.Sts2.Core.ValueProps;
using RedHawkMod.RedHawkModCode.Extensions;
using RedHawkMod.RedHawkModCode.Logic;

namespace RedHawkMod.RedHawkModCode.Kouji;

/// <summary>"Kouji, Shield!": colorless event card from Kouji's Perch. Kouji throws up his barrier: big Block, once per combat.</summary>
[Pool(typeof(EventCardPool))]
public sealed class KoujiShield() : CustomCardModel(KoujiRules.CardCost, CardType.Skill, CardRarity.Event, TargetType.Self)
{
    public override string CustomPortraitPath => "kouji_shield.png".BigCardImagePath();
    public override string PortraitPath => "kouji_shield.png".CardImagePath();
    public override string BetaPortraitPath => "beta/kouji_shield.png".CardImagePath();

    public override IEnumerable<CardKeyword> CanonicalKeywords => [CardKeyword.Exhaust];

    protected override IEnumerable<DynamicVar> CanonicalVars => [new BlockVar(KoujiRules.CardBlock, ValueProp.Move)];

    protected override async Task OnPlay(PlayerChoiceContext choiceContext, CardPlay cardPlay)
    {
        await CreatureCmd.GainBlock(Owner.Creature, DynamicVars.Block.BaseValue, ValueProp.Move, cardPlay);
    }

    protected override void OnUpgrade()
    {
        DynamicVars.Block.UpgradeValueBy(KoujiRules.CardBlockUpgrade);
    }
}
