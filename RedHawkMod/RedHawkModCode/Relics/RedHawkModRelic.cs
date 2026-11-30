using MegaCrit.Sts2.Core.HoverTips;
using RedHawkMod.RedHawkModCode.Keywords;
using BaseLib.Abstracts;
using BaseLib.Extensions;
using BaseLib.Utils;
using RedHawkMod.RedHawkModCode.Character;
using RedHawkMod.RedHawkModCode.Extensions;

namespace RedHawkMod.RedHawkModCode.Relics;

/// <summary>
/// This is the base class for your mod's relics, which is set up to load the relic's images from your mod's resources.
/// When creating a relic, right click the Relics folder and create a new file with the Custom Relic template.
/// This will generate a class that extends this one.
/// You can also just create the class manually; just make sure to inherit from this class.
///
/// The [Pool] annotation marks this relic as being tied to your specific character. Inheriting from this class means
/// that your relics don't need to invidually say which pool they should be in.
/// </summary>
[Pool(typeof(RedHawkModRelicPool))]
public abstract class RedHawkModRelic : CustomRelicModel
{
    public override string PackedIconPath => $"{Id.Entry.RemovePrefix().ToLowerInvariant()}.png".RelicImagePath();
    protected override string PackedIconOutlinePath => $"{Id.Entry.RemovePrefix().ToLowerInvariant()}_outline.png".RelicImagePath();
    protected override string BigIconPath => $"{Id.Entry.RemovePrefix().ToLowerInvariant()}.png".BigRelicImagePath();

    /// <summary>The relic of type T held by this creature's player, if any.</summary>
    public static T? Held<T>(MegaCrit.Sts2.Core.Entities.Creatures.Creature? creature) where T : MegaCrit.Sts2.Core.Models.RelicModel =>
        creature?.Player?.Relics.OfType<T>().FirstOrDefault();

    /// <summary>Tooltips for the keywords in the description.</summary>
    protected override IEnumerable<IHoverTip> ExtraHoverTips => KeywordTips.For("relics", Id.Entry);
}