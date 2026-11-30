namespace RedHawkMod.RedHawkModCode.Logic;

/// <summary>
/// Kouji companion, a colorless event chain modelled on the base game's Byrdonis Nest: the event "Kouji's Perch" gives
/// the Kouji relic (he perches beside you as a pet every combat) and the colorless card "Kouji, Shield!".
/// </summary>
public static class KoujiRules
{
    public const int CardCost = 1;
    public const int CardBlock = 30;
    public const int CardBlockUpgrade = 10;
    public const int LeaveMaxHp = 7;

    /// <summary>Same one-pet rule as Byrdonis Nest, and never twice.</summary>
    public static bool EventAllowed(bool anyPlayerHasPet, bool anyPlayerHasKouji) => !anyPlayerHasPet && !anyPlayerHasKouji;
}
