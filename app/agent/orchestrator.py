# app/agent/orchestrator.py
# Thin orchestration entry point. All flow logic lives in the service layer;
# all data access lives in the repository layer; all business rules live in
# the domain layer. This file only delegates to the right service.
from typing import Optional, Tuple

from sqlalchemy.orm import Session

from app.agent.service.booking_service import BookingService
from app.agent.service.ndr_service import NDRService
from app.agent.service.reply_service import ReplyService
from app.tms.client import TMSClient


def start(awb: str, tms: TMSClient, db: Optional[Session] = None) -> Tuple[str, list[str]]:
    return NDRService(db).start(awb, tms)


def reply(conv_id: str, message: str, tms: TMSClient, db: Optional[Session] = None) -> list[str]:
    return ReplyService(db).reply(conv_id, message, tms)
