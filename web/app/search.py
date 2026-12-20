from . import db
from .categories import CATEGORIES
from .images import image_url

MAX_QUERY = 100
MAX_PER_CATEGORY = 50


def _escape_like(text: str) -> str:
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def search(q: str) -> list[dict]:
    q = (q or "").strip()[:MAX_QUERY]
    if not q:
        return []
    pattern = f"%{_escape_like(q)}%"
    groups = []
    for c in CATEGORIES:
        rows = db.query(f"SELECT id, name FROM {c.table} WHERE name LIKE ? ESCAPE '\\' ORDER BY name LIMIT ?",
                        (pattern, MAX_PER_CATEGORY))
        if rows:
            groups.append({"category": c.slug, "label_key": c.title_key, "items": [
                {"id": r["id"], "name": r["name"], "url": f"/{c.slug}/{r['id']}",
                 "image": image_url(c.image_kind, r["id"])} for r in rows]})
    return groups
