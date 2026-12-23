from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.agent import orchestrator
from app.tms.client import TMSClient, TMSError

router = APIRouter()


class Start(BaseModel):
    awb: str
    tms_api_key: str


class Message(BaseModel):
    text: str


def _wrap(texts: list[str]) -> list[dict]:
    return [{"text": t} for t in texts]


@router.post("/conversations")
def start_conversation(body: Start):
    try:
        cid, texts = orchestrator.start(body.awb, TMSClient(body.tms_api_key))
    except (TMSError, ValueError) as exc:
        raise HTTPException(400, str(exc))
    return {"conversation_id": cid, "messages": _wrap(texts)}


@router.post("/conversations/{cid}/messages")
def send_message(cid: str, body: Message):
    conv = orchestrator.CONVERSATIONS.get(cid)
    if conv is None:
        raise HTTPException(404, "unknown conversation")
    return {"messages": _wrap(orchestrator.reply(conv, body.text))}
