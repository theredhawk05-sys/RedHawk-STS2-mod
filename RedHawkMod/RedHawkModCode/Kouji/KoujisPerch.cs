using BaseLib.Abstracts;
using MegaCrit.Sts2.Core.Commands;
using MegaCrit.Sts2.Core.Entities.Cards;
using MegaCrit.Sts2.Core.Events;
using MegaCrit.Sts2.Core.HoverTips;
using MegaCrit.Sts2.Core.Localization.DynamicVars;
using MegaCrit.Sts2.Core.Models;
using MegaCrit.Sts2.Core.Runs;
using RedHawkMod.RedHawkModCode.Logic;

namespace RedHawkMod.RedHawkModCode.Kouji;

/// <summary>
/// Kouji's Perch: shared event for every character, built like Byrdonis Nest. Take Kouji along (relic + "Kouji, Shield!")
/// or leave him be (+7 Max HP).
/// </summary>
public sealed class KoujisPerch : CustomEventModel
{
    private const string Key = "REDHAWKMOD-KOUJIS_PERCH";

    public override string CustomInitialPortraitPath => Path.Join(MainFile.ResPath, "images", "events", "koujis_perch.png");

    protected override IEnumerable<DynamicVar> CanonicalVars => [new MaxHpVar(KoujiRules.LeaveMaxHp)];

    protected override IReadOnlyList<EventOption> GenerateInitialOptions() =>
    [
        new EventOption(this, Take, $"{Key}.pages.INITIAL.options.TAKE",
            HoverTipFactory.FromRelic<KoujiCompanion>().Concat(HoverTipFactory.FromCardWithCardHoverTips<KoujiShield>())),
        new EventOption(this, Leave, $"{Key}.pages.INITIAL.options.LEAVE"),
    ];

    public override bool IsAllowed(IRunState runState) => KoujiRules.EventAllowed(
        runState.Players.Any(p => p.HasEventPet()),
        runState.Players.Any(p => p.Relics.OfType<KoujiCompanion>().Any()));

    private async Task Take()
    {
        await RelicCmd.Obtain<KoujiCompanion>(Owner!);
        var card = Owner!.RunState.CreateCard<KoujiShield>(Owner);
        CardCmd.PreviewCardPileAdd(await CardPileCmd.Add(card, PileType.Deck), 2f);
        SetEventFinished(L10NLookup($"{Key}.pages.TAKE.description"));
    }

    private async Task Leave()
    {
        await CreatureCmd.GainMaxHp(Owner.Creature, DynamicVars.MaxHp.BaseValue);
        SetEventFinished(L10NLookup($"{Key}.pages.LEAVE.description"));
    }
}
