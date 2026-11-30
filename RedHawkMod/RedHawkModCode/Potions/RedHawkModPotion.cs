using MegaCrit.Sts2.Core.HoverTips;
using RedHawkMod.RedHawkModCode.Keywords;
using BaseLib.Abstracts;
using BaseLib.Extensions;
using BaseLib.Utils;
using RedHawkMod.RedHawkModCode.Character;
using RedHawkMod.RedHawkModCode.Extensions;

namespace RedHawkMod.RedHawkModCode.Potions;

[Pool(typeof(RedHawkModPotionPool))]
public abstract class RedHawkModPotion : CustomPotionModel
{
	public override string? CustomPackedImagePath =>
		$"{Id.Entry.RemovePrefix().ToLowerInvariant()}.png".PotionImagePath();
	public override string? CustomPackedOutlinePath =>
		$"{Id.Entry.RemovePrefix().ToLowerInvariant()}.png".PotionOutlineImagePath();

    /// <summary>Tooltips for the keywords in the description.</summary>
    public override IEnumerable<IHoverTip> ExtraHoverTips => KeywordTips.For("potions", Id.Entry);
}