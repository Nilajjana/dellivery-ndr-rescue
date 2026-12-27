# app/api/chat.py
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.agent import orchestrator
from app.tms.client import TMSClient, TMSError
from app.db import SessionLocal, get_db

router = APIRouter()


class Start(BaseModel):
    awb: str
    tms_api_key: str


class Message(BaseModel):
    conversation_id: str
    text: str
    tms_api_key: str   # <-- required now


def _wrap(texts: list[str]) -> list[dict]:
    return [{"text": t} for t in texts]


@router.post("/conversations")
def start_conversation(body: Start, db: Session = Depends(get_db)):
    try:
        cid, texts = orchestrator.start(body.awb, TMSClient(body.tms_api_key), db)
    except (TMSError, ValueError) as exc:
        raise HTTPException(400, str(exc))
    return {"conversation_id": cid, "messages": _wrap(texts)}


@router.post("/conversations/{cid}/messages")
def send_message(cid: str, body: Message, db: Session = Depends(get_db)):
    try:
        texts = orchestrator.reply(cid, body.text, TMSClient(body.tms_api_key), db)
    except TMSError as exc:
        raise HTTPException(502, str(exc))
    return {"messages": _wrap(texts)}