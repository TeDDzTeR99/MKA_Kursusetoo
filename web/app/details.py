"""Details pages: one function per category, ported row for row from the desktop app's *View.cs files."""
from itertools import groupby

from . import db
from .categories import by_slug
from .i18n import field, t
from .images import image_url

DAMAGE = ["physical_damage", "magic_damage", "fire_damage", "lightning_damage", "holy_damage"]
STATS = ["strength", "dexterity", "intelligence", "faith", "arcane"]


class Rows(list):
    def __init__(self, lang: str):
        super().__init__()
        self.lang = lang

    def add(self, name: str, value) -> None:
        """A row labelled Field_<name>; empty values are left out, like InfoboxView.AddRow."""
        self.add_labeled(field(name, self.lang), value)

    def add_labeled(self, label: str, value) -> None:
        if value is not None and str(value).strip():
            self.append((label, str(value)))

    def dlc_and_description(self, row: dict) -> None:
        if row["is_dlc"]:
            self.add("dlc", t("ShadowOfTheErdtree", self.lang))
        self.add("description", row["description"])


def number(value: float, lang: str, fmt: str = "{:.1f}") -> str:
    text = fmt.format(value)
    return text.replace(".", ",") if lang == "et" else text   # the desktop app uses the culture's comma


def short(value: float, lang: str) -> str:
    """Like C# "0.##": 6 -> "6", 1.5 -> "1.5"."""
    return number(value, lang, "{:.2f}").rstrip("0").rstrip(".,")


def _one(table: str, item_id: int) -> dict | None:
    found = db.query(f"SELECT * FROM {table} WHERE id = ?", (item_id,))
    return found[0] if found else None


def shield(row, r: Rows):
    r.add("weight", number(row["weight"], r.lang))
    for col in ["guard_physical", "guard_magic", "guard_fire", "guard_lightning", "guard_holy", "guard_boost"]:
        r.add(col, row[col])
    for col in DAMAGE:
        if row[col] > 0:
            r.add(col, row[col])
    for s in STATS:
        if row["required_" + s] > 0:
            r.add("required_" + s, row["required_" + s])
    for s in STATS:
        if row[s + "_scaling"] != "-":
            r.add(s + "_scaling", row[s + "_scaling"])
    r.add("max_upgrade_level", f"+{row['max_upgrade_level']}")


def ammo(row, r: Rows):
    for col in DAMAGE:
        if row[col] > 0:
            r.add(col, row[col])
    r.add("max_quantity", row["max_quantity"])
    r.add("sell_value", row["sell_value"])


def armor(row, r: Rows):
    r.add("effect", row["effect"])
    r.add("weight", number(row["weight"], r.lang))
    r.add("poise", row["poise"])
    for col in ["physical", "strike", "slash", "pierce", "magic", "fire", "lightning", "holy"]:
        r.add(col, number(row[col], r.lang))
    for col in ["immunity", "robustness", "focus", "vitality"]:
        r.add(col, row[col])
    r.add("sell_value", row["sell_value"])


def talisman(row, r: Rows):
    r.add("effect", row["effect"])
    stats = db.query("SELECT stat, amount, is_percent, interval_s FROM talisman_stats "
                     "WHERE talisman_id = ? ORDER BY position", (row["id"],))
    for stat, group in groupby(stats, key=lambda s: s["stat"]):   # rows of one stat are next to each other
        values = []
        for s in group:
            text = ("+" if s["amount"] >= 0 else "-") + short(abs(s["amount"]), r.lang) + ("%" if s["is_percent"] else "")
            if s["interval_s"] is not None:
                text += " " + t("Stat_every", r.lang).replace("{0}", short(s["interval_s"], r.lang))
            values.append(text)
        r.add_labeled(t("Stat_" + stat, r.lang), ", ".join(values))
    r.add("weight", number(row["weight"], r.lang))
    r.add("sell_value", row["sell_value"])
    if row["accessory_group"] is not None:
        others = db.query("SELECT name FROM talismans WHERE accessory_group = ? AND id <> ? ORDER BY name",
                          (row["accessory_group"], row["id"]))
        r.add("cannot_equip_with", ", ".join(o["name"] for o in others))


def spell(row, r: Rows):
    r.add("effect", row["effect"])
    r.add("fp", row["fp"])
    r.add("stamina", row["stamina"])
    r.add("slots", row["slots"])
    for s in ["required_intelligence", "required_faith", "required_arcane"]:
        if row[s] > 0:
            r.add(s, row[s])


def ash_of_war(row, r: Rows):
    r.add("fp", row["fp"])   # NULL = the skill costs no FP: no row
    r.add("default_affinity", row["affinity"])
    r.add("affinities", row["affinities"])
    r.add("weapon_types", row["weapon_types"])


def spirit_ash(row, r: Rows):
    r.add("effect", row["effect"])
    r.add("fp", row["fp"])
    r.add("hp", row["hp"])
    r.add("upgrade_path", t("SpiritAshKind_" + row["category"], r.lang))
    r.add("max_upgrade_level", f"+{row['max_level']}")


def consumable(row, r: Rows):
    r.add("effect", row["effect"])
    r.add("fp", row["fp"])
    r.add("max_quantity", row["max_quantity"])
    r.add("max_stored", row["max_stored"])
    r.add("sell_value", row["sell_value"])


def crafting_material(row, r: Rows):
    r.add("max_quantity", row["max_quantity"])
    r.add("max_stored", row["max_stored"])
    uses = db.query("SELECT item_name, amount FROM crafting_material_uses WHERE material_id = ? ORDER BY position",
                    (row["id"],))
    r.add("used_to_craft", ", ".join(f"{u['item_name']} (×{u['amount']})" for u in uses))
    r.add("sell_value", row["sell_value"])


def upgrade_material(row, r: Rows):
    r.add("effect", row["effect"])
    costs = db.query("SELECT item_kind, target_level, amount FROM upgrade_material_costs "
                     "WHERE material_id = ? ORDER BY item_kind, target_level", (row["id"],))
    for kind, group in groupby(costs, key=lambda c: c["item_kind"]):
        r.add("upgrades_" + kind, ", ".join(f"+{c['target_level']} (×{c['amount']})" for c in group))
    r.add("sell_value", row["sell_value"])


def key_item(row, r: Rows):
    r.add("effect", row["effect"])
    unlocks = db.query("SELECT name, price FROM key_item_unlocks WHERE key_item_id = ? ORDER BY position",
                       (row["id"],))
    r.add("unlocks_" + row["category"], ", ".join(
        u["name"] if u["price"] is None else f"{u['name']} ({t('PriceRunes', r.lang).replace('{0}', str(u['price']))})"
        for u in unlocks))
    r.add("sell_value", row["sell_value"])


_BUILDERS = {
    "shields": shield, "arrows-and-bolts": ammo, "armor": armor, "talismans": talisman,
    "sorceries": spell, "incantations": spell, "ashes-of-war": ash_of_war, "spirit-ashes": spirit_ash,
    "consumables": consumable, "crafting-materials": crafting_material,
    "upgrade-materials": upgrade_material, "key-items": key_item,
}


def detail(slug: str, item_id: int, lang: str) -> dict | None:
    c = by_slug(slug)
    build = _BUILDERS.get(slug)
    row = _one(c.table, item_id) if c and build else None
    if row is None:
        return None
    r = Rows(lang)
    build(row, r)
    r.dlc_and_description(row)
    return {"name": row["name"], "category": slug, "image": image_url(c.image_kind, item_id), "rows": list(r)}
