using System.Reflection;
using HarmonyLib;
using MegaCrit.Sts2.Core.Modding;

namespace EpochLib;

[ModInitializer(nameof(Initialize))]
public static class MainFile
{
    internal static MegaCrit.Sts2.Core.Logging.Logger Logger { get; } = new("EpochLib", MegaCrit.Sts2.Core.Logging.LogType.Generic);

    public static void Initialize() => new Harmony("EpochLib").PatchAll(Assembly.GetExecutingAssembly());
}
