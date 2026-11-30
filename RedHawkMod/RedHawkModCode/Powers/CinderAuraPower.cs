using MegaCrit.Sts2.Core.Commands;
using MegaCrit.Sts2.Core.Entities.Creatures;
using MegaCrit.Sts2.Core.Entities.Players;
using MegaCrit.Sts2.Core.Entities.Powers;
using MegaCrit.Sts2.Core.GameActions.Multiplayer;
using RedHawkMod.RedHawkModCode.Logic;

namespace RedHawkMod.RedHawkModCode.Powers;

/// <summary>Whenever you Intercept a hit, draw cards equal to stacks. Checked by FireInterceptPower.</summary>
public sealed class CinderAuraPower : RedHawkModPower
{
    public override PowerType Type => PowerType.Buff;
    public override PowerStackType StackType => PowerStackType.Counter;
}
