"""NDR intake flow: start() extracted from orchestrator."""
import json
import uuid
from typing import Optional, Tuple

from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.agent.domain.rules import hash_phone, SUPPORTED_REASONS
from app.agent.repository import (
    brand_repo,
    conversation_repo,
    customer_repo,
    ndr_event_repo,
    shipment_repo,
)
from app.agent.templates import render
from app.tms.client import TMSClient, TMSError


class NDRService:
    def __init__(self, db: Optional[Session] = None):
        self._own = db is None
        self.db: Session = db or SessionLocal()

    def start(self, awb: str, tms: TMSClient) -> Tuple[str, list[str]]:
        try:
            ndr = tms.get_ndr(awb)
            reason = ndr["reason_code"]
            if reason not in SUPPORTED_REASONS:
                raise ValueError(f"not built yet: {reason}")

            ndr_id = ndr["ndr_id"]

            # --- Idempotency: conversation already exists for this NDR ---
            existing = conversation_repo.get_conversation_by_ndr_id(self.db, ndr_id)
            if existing:
                cid = existing["id"]
                first_msg = conversation_repo.get_first_agent_message(self.db, cid)
                return cid, [first_msg] if first_msg else []

            # --- 1. Customers (reuse if phone_hash exists) ---
            customer = ndr.get("customer", {})
            phone = customer.get("phone", "")
            phone_hash = hash_phone(phone)

            customer_id = customer_repo.create_customer(
                self.db,
                name=customer.get("name"),
                phone=phone,
                phone_hash=phone_hash,
                preferred_language=customer.get("preferred_language"),
            )

            # --- 2. Brands (shipment needs brand_id) ---
            brand_name = ndr.get("brand")
            brand_id = brand_repo.create_brand(self.db, name=brand_name)

            # --- 3. Shipments ---
            address = ndr.get("address", {})
            shipment_repo.create_shipment(
                self.db,
                awb=awb,
                brand_id=brand_id,
                customer_id=customer_id,
                payment_mode=ndr.get("payment_mode"),
                cod_amount=ndr.get("cod_amount"),
                address_line1=address.get("line1"),
                city=address.get("city"),
                pincode=address.get("pincode"),
                landmark=address.get("landmark"),
                items=json.dumps(ndr.get("items", [])),
            )

            # --- 4. NDR Events ---
            ndr_event_repo.create_ndr_event(
                self.db,
                ndr_id=ndr_id,
                awb=awb,
                reason_code=reason,
                courier_remark=ndr.get("courier_remark"),
                attempt_no=ndr.get("attempt_no"),
                attempted_at=ndr.get("attempted_at"),
            )

            # --- 5. Conversation ---
            conv_id = str(uuid.uuid4())
            template_key = "start_future" if reason == "FUTURE_DELIVERY_REQUESTED" else "start"
            first_msg = render("en", template_key, brand=brand_name)

            conversation_repo.create_conversation(
                self.db, conv_id=conv_id, ndr_id=ndr_id, language="en"
            )
            conversation_repo.create_message(
                self.db, cid=conv_id, sender="agent", body=first_msg
            )

            self.db.commit()
            return conv_id, [first_msg]

        except Exception:
            self.db.rollback()
            raise
        finally:
            if self._own:
                self.db.close()
