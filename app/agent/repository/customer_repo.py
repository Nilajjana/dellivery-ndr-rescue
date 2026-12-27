"""Customer data access."""
from app.queriesall import queries as q


def create_customer(db, name, phone, phone_hash, preferred_language):
    db.execute(q.INSERT_CUSTOMER, {
        "name": name,
        "phone": phone,
        "phone_hash": phone_hash,
        "preferred_language": preferred_language,
    })
    row = db.execute(
        q.SELECT_CUSTOMER_BY_PHONE_HASH, {"phone_hash": phone_hash}
    ).mappings().fetchone()
    if not row:
        raise RuntimeError("Could not resolve customer id")
    return row["id"]


def get_customer_by_phone_hash(db, phone_hash):
    return db.execute(
        q.SELECT_CUSTOMER_BY_PHONE_HASH, {"phone_hash": phone_hash}
    ).mappings().fetchone()
