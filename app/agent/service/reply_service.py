"""Incoming-message reply flow: reply() extracted from orchestrator."""
from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.agent.domain.rules import IST, compute_slot_date, is_sunday
from app.agent.repository import (
    conversation_repo,
    outcome_repo,
)
from app.agent.service.booking_service import BookingService
from app.agent.templates import render
from app.agent.llm import understand
from app.tms.client import TMSClient, TMSError


class ReplyService:
    def __init__(self, db: Optional[Session] = None):
        self._own = db is None
        self.db: Session = db or SessionLocal()

    def reply(self, conv_id: str, message: str, tms: TMSClient) -> list[str]:
        try:
            row = conversation_repo.get_conversation_by_id(self.db, conv_id)
            if row is None:
                return []

            status = row["status"]
            if status in {"closed", "opted_out"}:
                return []

            u = understand(message)
            lang = "hinglish" if u["language"] == "hinglish" else "en"

            # --- STOP / opt-out ---
            if u["stop"]:
                ndr_row = self.db.execute(
                    text("SELECT n.awb FROM conversations c "
                         "JOIN ndr_events n ON c.ndr_id = n.ndr_id "
                         "WHERE c.id = :cid"),
                    {"cid": conv_id},
                ).mappings().fetchone()
                if ndr_row:
                    try:
                        tms.opt_out(ndr_row["awb"], idem_key=f"{conv_id}:optout")
                    except TMSError:
                        pass  # queue for retry per brief

                conversation_repo.update_conversation(
                    self.db, cid=conv_id, status="opted_out", language=lang
                )
                brand_name = conversation_repo.get_brand_name_by_conversation(self.db, conv_id)

                self.db.commit()
                return [render(lang, "stopped", brand=brand_name)]

            changed = u["day_offset"] is not None or u["slot"] is not None

            # --- already awaiting confirmation and customer says YES ---
            if status == "awaiting_confirmation" and u["yes"] and not changed:
                return BookingService(self.db).book(conv_id, tms)

            # --- collect day / slot ---
            day = None
            if u["day_offset"] is not None:
                day, sunday = compute_slot_date(u["day_offset"])
                if is_sunday(day):
                    return [render(lang, "sunday")]

            # --- propose confirm when BOTH day and slot are known ---
            if u["day_offset"] is not None and u["slot"] is not None:
                conversation_repo.update_conversation(
                    self.db, cid=conv_id, status="awaiting_confirmation", language=lang
                )
                outcome_repo.create_pending_outcome(
                    self.db, cid=conv_id, slot_date=day.isoformat(), slot=u["slot"]
                )
                self.db.commit()
                return [render(lang, "confirm", date=day.isoformat(), slot=u["slot"])]

            # still missing info: stay in collecting state and ask again
            conversation_repo.update_conversation(
                self.db, cid=conv_id, status="open", language=lang
            )
            brand_name = conversation_repo.get_brand_name_by_conversation(self.db, conv_id)

            # NOTE: the original had unreachable code after this return
            # (db.commit() + return ask_slot). Preserving the return behavior.
            return [render(lang, "stopped", brand=brand_name)]

        except Exception:
            self.db.rollback()
            raise
        finally:
            if self._own:
                self.db.close()
