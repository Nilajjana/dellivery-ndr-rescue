"""NDR event data access."""
from app.queriesall import queries as q


def create_ndr_event(db, ndr_id, awb, reason_code, courier_remark,
                     attempt_no, attempted_at):
    db.execute(q.INSERT_NDR_EVENT, {
        "ndr_id": ndr_id,
        "awb": awb,
        "reason_code": reason_code,
        "courier_remark": courier_remark,
        "attempt_no": attempt_no,
        "attempted_at": attempted_at,
    })
