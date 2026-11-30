using RedHawkMod.RedHawkModCode.Logic;
using Xunit;

namespace RedHawkMod.Tests;

// Requirement: when RedHawk meets an ancient, the ancient always uses a RedHawk conversation, on any visit.
public class AncientDialogueRulesTests
{
    private static readonly int?[] Three = { 0, 1, 4 };   // his conversations belong to visits 1, 2 and 5

    [Theory]
    [InlineData(0, 0)]
    [InlineData(1, 1)]
    [InlineData(4, 2)]
    public void A_conversation_plays_on_its_own_visit(int visits, int expected) =>
        Assert.Equal(new[] { expected }, AncientDialogueRules.Pick(Three, visits));

    [Theory]
    [InlineData(2)]
    [InlineData(3)]
    public void Between_visits_only_conversations_already_reached_are_picked(int visits) =>
        Assert.Equal(new[] { 0, 1 }, AncientDialogueRules.Pick(Three, visits));

    [Theory]
    [InlineData(5)]
    [InlineData(17)]
    public void Later_visits_pick_from_all_of_his(int visits) =>
        Assert.Equal(new[] { 0, 1, 2 }, AncientDialogueRules.Pick(Three, visits));

    [Fact]
    public void A_conversation_with_no_visit_number_is_always_available() =>
        Assert.Equal(new[] { 0 }, AncientDialogueRules.Pick(new int?[] { null }, 9));

    [Fact]
    public void If_none_reached_yet_he_still_gets_one_of_his() =>
        Assert.Equal(new[] { 0, 1 }, AncientDialogueRules.Pick(new int?[] { 3, 6 }, 1));

    [Fact]
    public void No_conversations_means_nothing_to_override() =>
        Assert.Empty(AncientDialogueRules.Pick(Array.Empty<int?>(), 3));
}
