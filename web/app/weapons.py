"""Weapon details with the affinity and upgrade level picked in the URL, ported from DetailedView.cs."""
from . import db
from .db import parse_id
from .i18n import t
from .images import image_url

# Same columns and order as DetailedView.cs; *_scaling_value and *_buildup are folded into other rows
_QUERY = """
SELECT w.name, wt.name AS weapon_type,
       wd.physical_damage, wd.magic_damage, wd.fire_damage, wd.lightning_damage, wd.holy_damage,
       wd.poison_buildup, wd.scarlet_rot_buildup, wd.bleed_buildup, wd.frost_buildup,
       wd.sleep_buildup, wd.madness_buildup, wd.death_blight_buildup,
       w.critical, w.guard_boost, w.weight, w.upgrade_path, w.max_upgrade_level,
       w.special_effect AS passive_effect, w.location,
       wr.strength AS required_strength, wr.dexterity AS required_dexterity,
       wr.intelligence AS required_intelligence, wr.faith AS required_faith, wr.arcane AS required_arcane,
       g_str.grade AS strength_scaling, g_dex.grade AS dexterity_scaling, g_int.grade AS intelligence_scaling,
       g_fai.grade AS faith_scaling, g_arc.grade AS arcane_scaling,
       ws.strength_value AS strength_scaling_value, ws.dexterity_value AS dexterity_scaling_value,
       ws.intelligence_value AS intelligence_scaling_value, ws.faith_value AS faith_scaling_value,
       ws.arcane_value AS arcane_scaling_value,
       w.description
FROM weapons w
LEFT JOIN weapon_types wt ON wt.id = w.weapon_type_id
LEFT JOIN weapon_requirements wr ON w.id = wr.weapon_id
LEFT JOIN weapon_damage wd ON w.id = wd.weapon_id AND wd.affinity_id = :affinity AND wd.upgrade_level = :level
LEFT JOIN weapon_scaling ws ON w.id = ws.weapon_id AND ws.affinity_id = :affinity AND ws.upgrade_level = :level
LEFT JOIN scaling_grades g_str ON g_str.id = ws.strength_grade_id
LEFT JOIN scaling_grades g_dex ON g_dex.id = ws.dexterity_grade_id
LEFT JOIN scaling_grades g_int ON g_int.id = ws.intelligence_grade_id
LEFT JOIN scaling_grades g_fai ON g_fai.id = ws.faith_grade_id
LEFT JOIN scaling_grades g_arc ON g_arc.id = ws.arcane_grade_id
WHERE w.id = :id
"""

STATUS_EFFECTS = ["bleed", "frost", "poison", "scarlet_rot", "sleep", "madness", "death_blight"]


def _label(column: str, lang: str) -> str:
    label = t("Field_" + column, lang)
    return column.replace("_", " ").title() if label == "Field_" + column else label


def _grade_ranges() -> dict[str, str]:
    ranges = {}
    for g in db.query("SELECT grade, min_value, max_value FROM scaling_grades"):
        if g["min_value"] is not None:   # "-" has no range
            ranges[g["grade"]] = f"{g['min_value']}+" if g["max_value"] is None else f"{g['min_value']}–{g['max_value']}"
    return ranges


def _passive(row: dict, lang: str) -> str:
    parts = [f"{t('Status_' + e, lang)} ({row[e + '_buildup']})"
             for e in STATUS_EFFECTS if (row[e + "_buildup"] or 0) > 0]
    if row["passive_effect"]:
        parts.append(row["passive_effect"])
    return ", ".join(parts)


def weapon_detail(item_id: int, affinity: str | None, level: str | None, lang: str) -> dict | None:
    affinities = db.query("""SELECT DISTINCT a.id, a.name FROM weapon_scaling ws JOIN affinities a ON a.id = ws.affinity_id
                             WHERE ws.weapon_id = ? ORDER BY a.id""", (item_id,))
    # Unknown affinity or level in the URL falls back to Standard (or the first one) and +0
    chosen = next((a for a in affinities if a["name"] == affinity), None) \
        or next((a for a in affinities if a["name"] == "Standard"), None) \
        or (affinities[0] if affinities else None)
    levels = [r["upgrade_level"] for r in db.query(
        "SELECT upgrade_level FROM weapon_scaling WHERE weapon_id = ? AND affinity_id = ? ORDER BY upgrade_level",
        (item_id, chosen["id"]))] if chosen else []
    lvl = parse_id(level)
    lvl = lvl if lvl in levels else (levels[0] if levels else 0)

    found = db.query(_QUERY, {"id": item_id, "affinity": chosen["id"] if chosen else None, "level": lvl})
    if not found:
        return None
    row = found[0]
    ranges = _grade_ranges()
    rows, tips = [], {}
    for column, value in row.items():
        if column == "name" or column.endswith("_scaling_value") or column.endswith("_buildup"):
            continue
        if column == "passive_effect":
            value = _passive(row, lang)
        label = _label(column, lang)
        if column.endswith("_scaling") and value:
            grade = value
            if row[column + "_value"] is not None:
                value = f"{row[column + '_value']} ({grade})"
            if grade in ranges:
                tips[label] = f"{grade}: {ranges[grade]}"
        if value is not None and str(value).strip():
            rows.append((label, str(value)))
    return {"name": row["name"], "category": "weapons", "image": image_url("weapon", item_id), "rows": rows,
            "tips": tips, "affinities": [a["name"] for a in affinities], "levels": levels,
            "affinity": chosen["name"] if chosen else None, "level": lvl}
