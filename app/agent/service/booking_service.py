"""Re-attempt booking flow: _book() extracted from orchestrator."""
import uuid
from typing import Optional

from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.agent.repository import conversation_repo, outcome_repo
from app.agent.templates import render
from app.tms.client import TMSClient, TMSError


class BookingService:
    def __init__(self, db: Optional[Session] = None):
        self._own = db is None
        self.db: Session = db or SessionLocal()

    def book(self, conv_id: str, tms: TMSClient) -> list[str]:
        try:
            outcome = outcome_repo.get_pending_outcome(self.db, conv_id)
            if outcome is None:
                return []

            awb = conversation_repo.get_awb_by_conversation(self.db, conv_id)
            if awb is None:
                return []

            slot_date = outcome["slot_date"]
            slot = outcome["slot"]
            idem_key = f"{conv_id}:reattempt:{uuid.uuid4().hex[:8]}"

            try:
                tms.reattempt(
                    awb, slot_date, slot, "Confirmed by customer on chat",
                    idem_key=idem_key,
                )
            except TMSError:
                return [render("en", "failed")]

            outcome_repo.confirm_outcome(self.db, conv_id)
            conversation_repo.update_conversation(
                self.db, cid=conv_id, status="resolved", language="en"
            )
            self.db.commit()
            return [render("en", "done", date=slot_date, slot=slot)]

        except Exception:
            self.db.rollback()
            raise
        finally:
            if self._own:
                self.db.close()
