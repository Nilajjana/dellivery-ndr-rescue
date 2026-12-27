"""Pending outcome data access."""
from app.queriesall import queries as q


def get_pending_outcome(db, cid):
    return db.execute(q.SELECT_PENDING_OUTCOME, {"cid": cid}).mappings().fetchone()


def create_pending_outcome(db, cid, slot_date, slot):
    db.execute(q.INSERT_PENDING_OUTCOME, {
        "cid": cid,
        "slot_date": slot_date,
        "slot": slot,
    })


def confirm_outcome(db, cid):
    db.execute(q.CONFIRM_OUTCOME, {"cid": cid})
