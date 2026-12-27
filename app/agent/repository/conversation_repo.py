"""Conversation / message / outcome data access."""
from sqlalchemy import text

from app.queriesall import queries as q


def get_conversation_by_ndr_id(db, ndr_id):
    return db.execute(
        q.SELECT_CONVERSATION_BY_NDR_ID, {"ndr_id": ndr_id}
    ).mappings().fetchone()


def get_first_agent_message(db, conversation_id):
    return db.execute(
        text("SELECT body FROM messages WHERE conversation_id = :cid "
             "AND sender = 'agent' ORDER BY created_at LIMIT 1"),
        {"cid": conversation_id},
    ).scalar()


def create_conversation(db, conv_id, ndr_id, language):
    db.execute(q.INSERT_CONVERSATION, {
        "id": conv_id,
        "ndr_id": ndr_id,
        "language": language,
    })


def create_message(db, cid, sender, body):
    db.execute(q.INSERT_MESSAGE, {
        "cid": cid,
        "sender": sender,
        "body": body,
    })


def get_conversation_by_id(db, cid):
    return db.execute(q.SELECT_CONVERSATION_BY_ID, {"cid": cid}).mappings().fetchone()


def update_conversation(db, cid, status, language):
    db.execute(q.UPDATE_CONVERSATION, {
        "cid": cid,
        "status": status,
        "language": language,
    })


def get_awb_by_conversation(db, cid):
    row = db.execute(q.SELECT_AWB_BY_CONVERSATION, {"cid": cid}).mappings().fetchone()
    return row["awb"] if row else None


def get_brand_name_by_conversation(db, cid):
    row = db.execute(
        text("SELECT b.name FROM conversations c "
             "JOIN ndr_events n ON c.ndr_id = n.ndr_id "
             "JOIN shipments s ON s.awb = n.awb "
             "JOIN brands b ON b.id = s.brand_id "
             "WHERE c.id = :cid"),
        {"cid": cid},
    ).mappings().fetchone()
    return row["name"] if row else ""
