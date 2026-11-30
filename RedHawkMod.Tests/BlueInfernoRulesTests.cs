using RedHawkMod.RedHawkModCode.Logic;
using Xunit;

/// <summary>Blue Inferno rework (2026-11-30, user's design): Ethereal, lose 5 HP to play, revive at 25%, and he turns blue.</summary>
public class BlueInfernoRulesTests
{
    [Fact] public void PlayingCostsFiveHp() => Assert.Equal(5, BlueInfernoRules.HpLoss);

    // Same layers the card art recolours (scene_art.phoenix_rebirth): jacket + sleeves, eye, wings. Skin, hair, shirt stay.
    [Theory]
    [InlineData("Jacket", BlueLayer.Jacket)]
    [InlineData("Jacket_1", BlueLayer.Jacket)]
    [InlineData("jacket2", BlueLayer.Jacket)]
    [InlineData("Arm_1", BlueLayer.Jacket)]
    [InlineData("arm2", BlueLayer.Jacket)]
    [InlineData("EYE", BlueLayer.Eye)]
    [InlineData("Wing_1", BlueLayer.Wing)]
    [InlineData("wing_2", BlueLayer.Wing)]
    [InlineData("wing2", BlueLayer.Wing)]
    [InlineData("Face", BlueLayer.None)]
    [InlineData("Hair", BlueLayer.None)]
    [InlineData("EYEbrow", BlueLayer.None)]
    [InlineData("Eye_closed", BlueLayer.None)]
    [InlineData("shirt", BlueLayer.None)]
    [InlineData("AshPile", BlueLayer.None)]
    public void LayersThatTurnBlue(string layer, BlueLayer expected) => Assert.Equal(expected, BlueInfernoRules.Layer(layer));
}
