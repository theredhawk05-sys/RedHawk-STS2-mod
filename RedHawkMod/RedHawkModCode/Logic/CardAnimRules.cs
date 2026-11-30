namespace RedHawkMod.RedHawkModCode.Logic;

/// <summary>Pure frame maths for the hover card-art sheets (vertical strips of equal frames; frame 0 is the static art).</summary>
public static class CardAnimRules
{
    public const int Fps = 10;

    /// <summary>Frame to show after <paramref name="seconds"/> of hovering; loops, and is frame 0 for bad input.</summary>
    public static int FrameAt(double seconds, int frames, double fps)
    {
        if (frames <= 0 || fps <= 0 || seconds < 0) return 0;
        return (int)(Math.Floor(seconds * fps + 1e-9) % frames);
    }

    /// <summary>How many whole frames a vertical sheet holds.</summary>
    public static int FrameCount(int sheetHeight, int frameHeight) => frameHeight <= 0 ? 0 : sheetHeight / frameHeight;

    /// <summary>Top pixel row of a frame in the sheet.</summary>
    public static int FrameTop(int frame, int frameHeight) => frame * frameHeight;
}
