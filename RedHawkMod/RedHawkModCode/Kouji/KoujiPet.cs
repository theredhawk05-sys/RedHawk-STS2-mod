using BaseLib.Abstracts;

namespace RedHawkMod.RedHawkModCode.Kouji;

/// <summary>Kouji standing beside the player in combat. Can't be targeted or hurt, does nothing on his own (like Byrdpip).</summary>
public sealed class KoujiPet() : CustomPetModel(false)
{
    public override int MinInitialHp => 9999;
    public override int MaxInitialHp => 9999;

    public override string CustomVisualPath => Path.Join(MainFile.ResPath, "scenes", "creature_visuals", "kouji_pet.tscn");
}
