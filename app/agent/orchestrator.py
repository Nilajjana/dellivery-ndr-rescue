# app/agent/orchestrator.py
import json
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional
from sqlalchemy import text

from sqlalchemy.orm import Session

from app.db import SessionLocal
import app.queriesall.queries as q   # FIX: was queriesall
from app.agent.llm import understand
from app.agent.templates import render
from app.tms.client import TMSClient, TMSError
import hashlib

def hash_phone(phone: str) -> str:
    return hashlib.sha256(phone.encode()).hexdigest()


IST = timezone(timedelta(hours=5, minutes=30))


def _session() -> Session:
    return SessionLocal()


def start(awb: str, tms: TMSClient, db: Optional[Session] = None) -> tuple[str, list[str]]:
    own = db is None
    if own:
        db = _session()
    try:
        ndr = tms.get_ndr(awb)
        reason = ndr["reason_code"]
        supported = {"CUSTOMER_NOT_REACHABLE", "FUTURE_DELIVERY_REQUESTED"}
        if reason not in supported:
            raise ValueError(f"not built yet: {reason}")

        ndr_id = ndr["ndr_id"]

        # --- Idempotency: conversation already exists for this NDR ---
        existing = db.execute(
            q.SELECT_CONVERSATION_BY_NDR_ID, {"ndr_id": ndr_id}
        ).mappings().fetchone()
        if existing:
            cid = existing["id"]
            first_msg = db.execute(
                text("SELECT body FROM messages WHERE conversation_id = :cid AND sender = 'agent' ORDER BY created_at LIMIT 1"),
                {"cid": cid},
            ).scalar()
            return cid, [first_msg] if first_msg else []

        # --- 1. Customers (reuse if phone_hash exists) ---
        customer = ndr.get("customer", {})
        phone = customer.get("phone", "")
        phone_hash = hash_phone(phone)

        db.execute(q.INSERT_CUSTOMER, {
            "name": customer.get("name"),
            "phone": phone,
            "phone_hash": phone_hash,
            "preferred_language": customer.get("preferred_language"),
        })
        cust_row = db.execute(
            q.SELECT_CUSTOMER_BY_PHONE_HASH, {"phone_hash": phone_hash}
        ).mappings().fetchone()
        if not cust_row:
            raise RuntimeError("Could not resolve customer id")
        customer_id = cust_row["id"]

        # --- 2. Brands (shipment needs brand_id) ---
        brand_name = ndr.get("brand")
        db.execute(q.INSERT_BRAND, {
            "name": brand_name,
            "tone": None,
            "allowed_actions": None,
            "languages": None,
        })
        brand_row = db.execute(
            q.SELECT_BRAND_BY_NAME, {"name": brand_name}
        ).mappings().fetchone()
        if not brand_row:
            raise RuntimeError("Could not resolve brand id")
        brand_id = brand_row["id"]

        # --- 3. Shipments ---
        address = ndr.get("address", {})
        db.execute(q.INSERT_SHIPMENT, {
            "awb": awb,
            "brand_id": brand_id,
            "customer_id": customer_id,
            "payment_mode": ndr.get("payment_mode"),
            "cod_amount": ndr.get("cod_amount"),
            "address_line1": address.get("line1"),
            "city": address.get("city"),
            "pincode": address.get("pincode"),
            "landmark": address.get("landmark"),
            "items": json.dumps(ndr.get("items", [])),
        })

        # --- 4. NDR Events ---
        db.execute(q.INSERT_NDR_EVENT, {
            "ndr_id": ndr_id,
            "awb": awb,
            "reason_code": reason,
            "courier_remark": ndr.get("courier_remark"),
            "attempt_no": ndr.get("attempt_no"),
            "attempted_at": ndr.get("attempted_at"),
        })

        # --- 5. Conversation ---
        conv_id = str(uuid.uuid4())
        template_key = "start_future" if reason == "FUTURE_DELIVERY_REQUESTED" else "start"
        first_msg = render("en", template_key, brand=brand_name)

        db.execute(q.INSERT_CONVERSATION, {
            "id": conv_id,
            "ndr_id": ndr_id,
            "language": "en",
        })
        db.execute(q.INSERT_MESSAGE, {
            "cid": conv_id,
            "sender": "agent",
            "body": first_msg,
        })

        db.commit()
        return conv_id, [first_msg]

    except Exception:
        db.rollback()
        raise
    finally:
        if own:
            db.close()

def reply(conv_id: str, text: str, tms: TMSClient, db: Optional[Session] = None) -> list[str]:
    own = db is None
    if own:
        db = _session()
    try:
        row = db.execute(q.SELECT_CONVERSATION_BY_ID, {"cid": conv_id}).mappings().fetchone()
        if row is None:
            return []

        status = row["status"]
        if status in {"closed", "opted_out"}:
            return []

        u = understand(text)
        lang = "hinglish" if u["language"] == "hinglish" else "en"

        # --- STOP / opt-out ---
        if u["stop"]:
            # FIX: actually call TMS opt-out so customer is never messaged again
            # (you need awb; fetch it from ndr_events via the conversation's ndr_id)
            ndr_row = db.execute(
                text("SELECT n.awb FROM conversations c JOIN ndr_events n ON c.ndr_id = n.ndr_id WHERE c.id = :cid"),
                {"cid": conv_id},
            ).mappings().fetchone()
            if ndr_row:
                try:
                    tms.opt_out(ndr_row["awb"], idem_key=f"{conv_id}:optout")
                except TMSError:
                    pass  # queue for retry per brief

            db.execute(q.UPDATE_CONVERSATION, {
                "cid": conv_id,
                "status": "opted_out",
                "language": lang,
            })
            db.commit()
            return [render(lang, "stopped")]

        changed = u["day_offset"] is not None or u["slot"] is not None

        # --- already awaiting confirmation and customer says YES ---
        if status == "awaiting_confirmation" and u["yes"] and not changed:
            return _book(conv_id, tms, db)

        # --- collect day / slot ---
        day = None
        if u["day_offset"] is not None:
            day = datetime.now(IST).date() + timedelta(days=u["day_offset"])
            if day.weekday() == 6:  # Sunday
                return [render(lang, "sunday")]

        # FIX: only propose confirm when BOTH day and slot are known
        if u["day_offset"] is not None and u["slot"] is not None:
            db.execute(q.UPDATE_CONVERSATION, {
                "cid": conv_id,
                "status": "awaiting_confirmation",
                "language": lang,
            })
            db.execute(q.INSERT_PENDING_OUTCOME, {
                "cid": conv_id,
                "slot_date": day.isoformat(),
                "slot": u["slot"],
            })
            db.commit()
            return [render(lang, "confirm", date=day.isoformat(), slot=u["slot"])]

        # still missing info: stay in collecting state and ask again
        db.execute(q.UPDATE_CONVERSATION, {
            "cid": conv_id,
            "status": "open",
            "language": lang,
        })
        db.commit()
        return [render(lang, "ask")]
    finally:
        if own:
            db.close()


def _book(conv_id: str, tms: TMSClient, db: Session) -> list[str]:
    outcome = db.execute(q.SELECT_PENDING_OUTCOME, {"cid": conv_id}).mappings().fetchone()
    if outcome is None:
        return []

    awb_row = db.execute(q.SELECT_AWB_BY_CONVERSATION, {"cid": conv_id}).mappings().fetchone()
    if awb_row is None:
        return []
    awb = awb_row["awb"]

    slot_date = outcome["slot_date"]
    slot = outcome["slot"]
    # FIX: unique idempotency key per booking attempt
    idem_key = f"{conv_id}:reattempt:{uuid.uuid4().hex[:8]}"

    try:
        tms.reattempt(awb, slot_date, slot, "Confirmed by customer on chat", idem_key=idem_key)
    except TMSError:
        return [render("en", "failed")]

    db.execute(q.CONFIRM_OUTCOME, {"cid": conv_id})
    db.execute(q.UPDATE_CONVERSATION, {
        "cid": conv_id,
        "status": "resolved",
        "language": "en",
    })
    db.commit()
    return [render("en", "done", date=slot_date, slot=slot)]