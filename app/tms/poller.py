# app/poller.py
import time
from sqlalchemy.orm import Session

from app.db import SessionLocal
import app.queriesall as q
from app.agent import orchestrator
from app.tms.client import TMSClient


def poll_once(tms: TMSClient, awbs: list[str], db: Session) -> None:
    for awb in awbs:
        existing = db.execute(q.SELECT_CONVERSATION_BY_AWB, {"awb": awb}).mappings().fetchone()
        if existing:
            continue

        try:
            cid, _ = orchestrator.start(awb, tms, db)
            db.execute(q.INSERT_TIMELINE_EVENT, {
                "awb": awb,
                "event_type": "polled_started",
                "actor": "system",
                "detail": f'{{"conversation_id": "{cid}"}}',
            })
            db.commit()
        except Exception as exc:
            db.execute(q.INSERT_TIMELINE_EVENT, {
                "awb": awb,
                "event_type": "poll_error",
                "actor": "system",
                "detail": f'{{"error": "{type(exc).__name__}: {exc}"}}',
            })
            db.commit()


def run_poller(tms: TMSClient, get_awbs, interval_s: float = 30.0) -> None:
    while True:
        db = SessionLocal()
        try:
            poll_once(tms, get_awbs(), db)
        finally:
            db.close()
        time.sleep(interval_s)