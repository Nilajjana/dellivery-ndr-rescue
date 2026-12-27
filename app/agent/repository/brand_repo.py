"""Brand data access."""
from app.queriesall import queries as q


def create_brand(db, name):
    db.execute(q.INSERT_BRAND, {
        "name": name,
        "tone": None,
        "allowed_actions": None,
        "languages": None,
    })
    row = db.execute(
        q.SELECT_BRAND_BY_NAME, {"name": name}
    ).mappings().fetchone()
    if not row:
        raise RuntimeError("Could not resolve brand id")
    return row["id"]


def get_brand_by_name(db, name):
    return db.execute(
        q.SELECT_BRAND_BY_NAME, {"name": name}
    ).mappings().fetchone()
