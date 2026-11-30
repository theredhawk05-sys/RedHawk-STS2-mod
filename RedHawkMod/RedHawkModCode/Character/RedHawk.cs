using BaseLib.Abstracts;
using BaseLib.Utils.NodeFactories;
using RedHawkMod.RedHawkModCode.Extensions;
using Godot;
using MegaCrit.Sts2.Core.Entities.Characters;
using MegaCrit.Sts2.Core.Models;
using RedHawkMod.RedHawkModCode.Cards;
using RedHawkMod.RedHawkModCode.Logic;
using RedHawkMod.RedHawkModCode.Relics;
using RedHawkMod.RedHawkModCode.Vfx;

namespace RedHawkMod.RedHawkModCode.Character;

public class RedHawk : PlaceholderCharacterModel
{
    public const string CharacterId = "RedHawk";
    
    public static readonly Color Color = new("d9381e");

    public override Color NameColor => Color;

    // Map-drawing pen: orange (change to e.g. "f2c230" for yellow).
    public override Color MapDrawingColor => new("ff8c1a");
    public override CharacterGender Gender => CharacterGender.Neutral;
    public override int StartingHp => 75;
    
    public override IEnumerable<CardModel> StartingDeck => [
        ModelDb.Card<Fireball>(),
        ModelDb.Card<Fireball>(),
        ModelDb.Card<Fireball>(),
        ModelDb.Card<Fireball>(),
        ModelDb.Card<FlameShield>(),
        ModelDb.Card<FlameShield>(),
        ModelDb.Card<FlameShield>(),
        ModelDb.Card<FlameShield>(),
        ModelDb.Card<Ignite>(),
        ModelDb.Card<TalonDash>()
    ];

    public override IReadOnlyList<RelicModel> StartingRelics =>
    [
        ModelDb.Relic<AshesOfTheMaster>()
    ];
    
    // Combat model: static Koya sprite. Swap art: replace images/character/redhawk_combat.png
    // (scale/position/bounds live in scenes/creature_visuals/redhawk.tscn).
    public override string CustomVisualPath => Path.Join(MainFile.ResPath, "scenes", "creature_visuals", "redhawk.tscn");

    // Shop and rest site: the fly idle (scenes written by tools/make_idle.py).
    public override string CustomMerchantAnimPath => Path.Join(MainFile.ResPath, "scenes", "merchant", "redhawk_merchant.tscn");
    public override string CustomRestSiteAnimPath => Path.Join(MainFile.ResPath, "scenes", "rest_site", "redhawk_rest_site.tscn");

    // "die" / "revive" in the combat scene (burst into flames, turn to ash); how long the game waits for "die".
    public override float DeathAnimTime => 3.8f;

    // Card damage lands on the palm push of the shoot animation (Vfx/HandShot, Logic/ShotRules).
    public override float AttackAnimDelay =>
        ChargeDash.SinceAnyCharge() is var c and >= 0 ? ChargeRules.AttackDelay(c) : ShotRules.AttackDelay(HandShot.SinceLastShot());

    // Own clips (Audio/RedHawkSfx, SOUNDS.md). Cast and screen-wipe sounds stay the placeholder's.
    public override string CustomAttackSfx => SfxRules.Event(RedSfx.Attack);
    public override string CustomDeathSfx => SfxRules.Event(RedSfx.Death);
    public override string CharacterSelectSfx => SfxRules.Event(RedSfx.Select);

    // Character-select background: looping video (RedHawk vs Ankoku). Replace video/redhawk_select_bg.ogv to change it.
    public override string CustomCharacterSelectBg => Path.Join(MainFile.ResPath, "scenes", "char_select", "char_select_bg_redhawk.tscn");

    public override CardPoolModel CardPool => ModelDb.CardPool<RedHawkModCardPool>();
    public override RelicPoolModel RelicPool => ModelDb.RelicPool<RedHawkModRelicPool>();
    public override PotionPoolModel PotionPool => ModelDb.PotionPool<RedHawkModPotionPool>();
    
    // Combat energy counter: flame orb between his wings (art: tools/make_charui.py; the fire grows with energy in
    // EnergyCounterBlazePatch).
    public override string CustomEnergyCounterPath => Path.Join(MainFile.ResPath, "scenes", "combat", "redhawk_energy_counter.tscn");
    public override Color EnergyLabelOutlineColor => new("4d1208");

    // Character UI art (tools/make_charui.py).
    public override Control CustomIcon
    {
        get
        {
            var icon = NodeFactory<Control>.CreateFromResource(CustomIconTexturePath);
            icon.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect);
            return icon;
        }
    }
    public override string CustomIconTexturePath => "character_icon_redhawk.png".CharacterUiPath();
    public override string CustomIconOutlineTexturePath => "character_icon_redhawk_outline.png".CharacterUiPath();
    public override string CustomCharacterSelectIconPath => "char_select_redhawk.png".CharacterUiPath();
    public override string CustomCharacterSelectLockedIconPath => "char_select_redhawk_locked.png".CharacterUiPath();
    public override string CustomMapMarkerPath => "map_marker_redhawk.png".CharacterUiPath();
}