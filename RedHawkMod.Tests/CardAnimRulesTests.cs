using RedHawkMod.RedHawkModCode.Logic;
using Xunit;

public class CardAnimRulesTests
{
    // 12 frames at 10 fps = a 1.2 s loop; frame 0 is the static art
    [Theory]
    [InlineData(0.0, 0)]
    [InlineData(0.05, 0)]
    [InlineData(0.1, 1)]
    [InlineData(0.55, 5)]
    [InlineData(1.19, 11)]
    [InlineData(1.2, 0)]      // loops
    [InlineData(2.45, 0)]
    [InlineData(2.5, 1)]
    public void FrameAt_loops(double seconds, int expected) => Assert.Equal(expected, CardAnimRules.FrameAt(seconds, 12, 10));

    [Fact]
    public void FrameAt_negative_or_bad_input_is_frame_zero()
    {
        Assert.Equal(0, CardAnimRules.FrameAt(-1, 12, 10));
        Assert.Equal(0, CardAnimRules.FrameAt(1, 0, 10));
        Assert.Equal(0, CardAnimRules.FrameAt(1, 12, 0));
    }

    [Theory]
    [InlineData(2280, 190, 12)]
    [InlineData(190, 190, 1)]
    [InlineData(1000, 190, 5)]  // partial trailing frame is ignored
    public void FrameCount_from_sheet(int sheetHeight, int frameHeight, int expected) =>
        Assert.Equal(expected, CardAnimRules.FrameCount(sheetHeight, frameHeight));

    [Fact]
    public void FrameCount_guards() => Assert.Equal(0, CardAnimRules.FrameCount(100, 0));

    [Theory]
    [InlineData(0, 0)]
    [InlineData(3, 570)]
    public void FrameTop_is_row_offset(int frame, int expected) => Assert.Equal(expected, CardAnimRules.FrameTop(frame, 190));
}
