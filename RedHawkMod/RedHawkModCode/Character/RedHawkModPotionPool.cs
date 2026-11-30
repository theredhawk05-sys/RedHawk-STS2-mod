using BaseLib.Abstracts;
using RedHawkMod.RedHawkModCode.Extensions;
using Godot;

namespace RedHawkMod.RedHawkModCode.Character;

public class RedHawkModPotionPool : CustomPotionPoolModel
{
    public override Color LabOutlineColor => RedHawk.Color;
    

    public override string BigEnergyIconPath => "charui/big_energy.png".ImagePath();
    public override string TextEnergyIconPath => "charui/text_energy.png".ImagePath();

}