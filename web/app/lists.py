from . import db
from .categories import CATEGORIES, Category
from .i18n import t
from .images import image_url


def home_counts() -> list[dict]:
    return [{"slug": c.slug, "label_key": c.title_key,
             "count": db.query(f"SELECT COUNT(*) AS n FROM {c.table}")[0]["n"]} for c in CATEGORIES]


def _all_label(c: Category, lang: str) -> str:
    return t("All" + c.title_key.removeprefix("Category"), lang)   # CategoryWeapons -> AllWeapons


def kinds_of(c: Category, lang: str) -> list[dict]:
    if c.slug == "talismans":
        return []
    if c.slug == "weapons":
        rows = db.query("""SELECT wt.id AS key, wt.name AS label, COUNT(w.id) AS count
                           FROM weapon_types wt JOIN weapons w ON w.weapon_type_id = wt.id
                           GROUP BY wt.id, wt.name ORDER BY wt.name""")
    else:
        rows = db.query(f"SELECT category AS key, COUNT(*) AS count FROM {c.table} "
                        "GROUP BY category ORDER BY MIN(sort_id)")
        for r in rows:
            r["label"] = t(c.kind_prefix + r["key"], lang)
    total = sum(r["count"] for r in rows)
    kinds = [{"key": "all", "label": _all_label(c, lang), "count": total}] + rows
    for k in kinds:
        k["key"] = str(k["key"])
        k["url"] = f"/{c.slug}?kind={k['key']}"
    return kinds


def items_of(c: Category, kind: str | None) -> list[dict] | None:
    """Items of one kind, or every item for None / "all". None when the kind doesn't exist."""
    kind = None if kind in (None, "all") else kind
    if c.slug == "weapons":
        if kind is not None and not kind.isdigit():
            return None
        rows = db.query("SELECT id, name FROM weapons WHERE ? IS NULL OR weapon_type_id = ? ORDER BY name",
                        (kind, kind))
    elif c.slug == "talismans":
        if kind is not None:
            return None
        rows = db.query("SELECT id, name FROM talismans ORDER BY name")
    else:
        # sort_id keeps the game's order, e.g. Smithing Stone [1] to [8]
        rows = db.query(f"SELECT id, name FROM {c.table} WHERE ? IS NULL OR category = ? ORDER BY sort_id, name",
                        (kind, kind))
    if kind is not None and not rows:
        return None
    return [{"id": r["id"], "name": r["name"], "url": f"/{c.slug}/{r['id']}",
             "image": image_url(c.image_kind, r["id"])} for r in rows]
