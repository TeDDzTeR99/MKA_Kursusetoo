from dataclasses import dataclass


@dataclass(frozen=True)
class Category:
    slug: str                # URL part
    image_kind: str          # Images/<image_kind>/
    table: str
    kind_prefix: str | None  # resx prefix of the groups; None = weapons (by type) or talismans (no groups)
    title_key: str           # resx key


# In the order the game's inventory lists them, like Main.cs
CATEGORIES = [
    Category("weapons", "weapon", "weapons", None, "CategoryWeapons"),
    Category("shields", "shield", "shields", "ShieldKind_", "CategoryShields"),
    Category("arrows-and-bolts", "ammo", "ammunition", "AmmoKind_", "CategoryArrowsAndBolts"),
    Category("armor", "armor", "armor", "ArmorKind_", "CategoryArmor"),
    Category("talismans", "talisman", "talismans", None, "CategoryTalismans"),
    Category("sorceries", "sorcery", "sorceries", "SpellSchool_", "CategorySorceries"),
    Category("incantations", "incantation", "incantations", "SpellSchool_", "CategoryIncantations"),
    Category("ashes-of-war", "ash_of_war", "ashes_of_war", "AshOfWarKind_", "CategoryAshesOfWar"),
    Category("spirit-ashes", "spirit_ash", "spirit_ashes", "SpiritAshKind_", "CategorySpiritAshes"),
    Category("consumables", "consumable", "consumables", "ConsumableKind_", "CategoryConsumables"),
    Category("crafting-materials", "crafting_material", "crafting_materials", "CraftingMaterialKind_",
             "CategoryCraftingMaterials"),
    Category("upgrade-materials", "upgrade_material", "upgrade_materials", "UpgradeCategory_",
             "CategoryUpgradeMaterials"),
    Category("key-items", "key_item", "key_items", "KeyItemCategory_", "CategoryKeyItems"),
]

_BY_SLUG = {c.slug: c for c in CATEGORIES}


def by_slug(slug: str) -> Category | None:
    return _BY_SLUG.get(slug)
