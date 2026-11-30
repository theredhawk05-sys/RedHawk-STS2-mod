using RedHawkMod.RedHawkModCode.Logic;
using Xunit;

public class KeywordRulesTests
{
    [Theory]
    [InlineData("Deal {Damage:diff()} damage.\nApply {Burn:diff()} Burn.", "BURN")]
    [InlineData("Gain {Flight:diff()} Flight.", "FLIGHT")]
    [InlineData("Intercept {Intercept:diff()}.", "INTERCEPT")]
    [InlineData("Deal damage equal to half the damage you have intercepted this combat.", "INTERCEPT")]
    [InlineData("Gain {Block:diff()} Block.\nSimmer {Simmer:diff()}.", "SIMMER")]
    [InlineData("Draw cards. Gain Block per Threat tier of the enemy.", "THREAT")]
    [InlineData("Deals {Mult:diff()}x damage to a Weak Spot.", "WEAK_SPOT")]
    [InlineData("The target gets {Weak:diff()} Weak.", "WEAK")]
    [InlineData("Apply {Vulnerable:diff()} Vulnerable.", "VULNERABLE")]
    [InlineData("Gain Pilot Light {Simmer}.", "PILOT_LIGHT")]
    [InlineData("Retain your hand this turn.", "RETAIN")]
    [InlineData("Retained cards cost less.", "RETAIN")]
    [InlineData("Deal {Damage:diff()} damage.", "")]
    [InlineData("Deal {Burn:diff()} damage. Draw {Cards:plural:card|cards}.", "")] // variable names are not keywords
    public void FindsTheTerms(string text, string expected) =>
        Assert.Equal(expected, string.Join(",", KeywordRules.Terms(text)));

    [Fact]
    public void ListsEachOnceInReadingOrder() =>
        Assert.Equal(["FLIGHT", "BURN", "WEAK_SPOT", "WEAK"],
            KeywordRules.Terms("Gain Flight. Apply Burn to a Weak Spot, then Burn and Weak. Lose Flight."));

    [Fact]
    public void APowerDoesNotRepeatItsOwnTooltip() =>
        Assert.Equal(["FLIGHT"], KeywordRules.Terms("Burn does not fade while you have Flight.", self: "BURN"));

    [Theory]
    [InlineData("REDHAWKMOD-BURN_POWER", "BURN")]
    [InlineData("REDHAWKMOD-FLIGHT_POWER", "FLIGHT")]
    [InlineData("REDHAWKMOD-FIRE_INTERCEPT_POWER", "INTERCEPT")]
    [InlineData("REDHAWKMOD-PILOT_LIGHT_POWER", "PILOT_LIGHT")]
    public void PowerIdsMapToTheirTerm(string id, string term) => Assert.Equal(term, KeywordRules.SelfTerm(id));
}
