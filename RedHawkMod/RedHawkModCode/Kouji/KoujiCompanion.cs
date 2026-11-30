using BaseLib.Abstracts;
using BaseLib.Extensions;
using BaseLib.Utils;
using MegaCrit.Sts2.Core.Combat;
using MegaCrit.Sts2.Core.Commands;
using MegaCrit.Sts2.Core.Entities.Relics;
using MegaCrit.Sts2.Core.HoverTips;
using MegaCrit.Sts2.Core.Models.RelicPools;
using RedHawkMod.RedHawkModCode.Extensions;

namespace RedHawkMod.RedHawkModCode.Kouji;

/// <summary>Kouji (event relic, like Byrdpip): he perches beside you as a pet at the start of every combat.</summary>
[Pool(typeof(EventRelicPool))]
public sealed class KoujiCompanion : CustomRelicModel
{
    public override RelicRarity Rarity => RelicRarity.Event;
    public override bool AddsPet => true;
    public override bool SpawnsPets => true;

    public override string PackedIconPath => "kouji_companion.png".RelicImagePath();
    protected override string PackedIconOutlinePath => "kouji_companion_outline.png".RelicImagePath();
    protected override string BigIconPath => "kouji_companion.png".BigRelicImagePath();

    protected override IEnumerable<IHoverTip> ExtraHoverTips => HoverTipFactory.FromCardWithCardHoverTips<KoujiShield>();

    public override async Task AfterObtained()
    {
        if (CombatManager.Instance.IsInProgress) await SummonPet();
    }

    public override async Task BeforeCombatStart() => await SummonPet();

    private async Task SummonPet() => await PlayerCmd.AddPet<KoujiPet>(Owner);
}
