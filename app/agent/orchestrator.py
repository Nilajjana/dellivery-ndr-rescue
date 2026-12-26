import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from app.agent.llm import understand
from app.agent.templates import render
from app.tms.client import TMSClient, TMSError

IST = timezone(timedelta(hours=5, minutes=30))


@dataclass
class Conversation:
    awb: str
    tms: TMSClient
    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    state: str = "collecting"  # collecting -> confirming -> closed
    language: str = "en"
    day_offset: int | None = None
    slot: str | None = None
    date: str | None = None
    decision: int = 0


# In memory for now: a restart loses conversations. Move to db.py next.
CONVERSATIONS: dict[str, Conversation] = {}


def start(awb: str, tms: TMSClient) -> tuple[str, list[str]]:
    ndr = tms.get_ndr(awb)
    conv = Conversation(awb=awb, tms=tms)
    CONVERSATIONS[conv.id] = conv
    if tms.get_shipment(awb).get("opted_out"):
        conv.state = "closed"
        return conv.id, []
    reason = ndr["reason_code"]
    supported_reasons = {"CUSTOMER_NOT_REACHABLE", "FUTURE_DELIVERY_REQUESTED"}
    if reason not in supported_reasons:
        raise ValueError(f"not built yet: {reason}")
    template_key = "start_future" if reason == "FUTURE_DELIVERY_REQUESTED" else "start"
    return conv.id, [render(conv.language, template_key, brand=ndr["brand"])]


def reply(conv: Conversation, text: str) -> list[str]:
    if conv.state == "closed":
        return []
    u = understand(text)
    if u["language"] == "hinglish":
        conv.language = "hinglish"

    if u["stop"]:
        conv.state = "closed"
        try:
            conv.tms.opt_out(conv.awb, idem_key=f"{conv.id}:optout")
        except TMSError:
            pass  # TODO: queue for retry and show in the ops console
        return [render(conv.language, "stopped")]

    changed = u["day_offset"] is not None or u["slot"] is not None
    if conv.state == "confirming" and u["yes"] and not changed:
        return [_book(conv)]

    if u["no"] and not changed:  # rejected: forget the old proposal
        conv.day_offset = conv.slot = None
    if u["day_offset"] is not None:
        conv.day_offset = u["day_offset"]
    if u["slot"]:
        conv.slot = u["slot"]
    conv.state = "collecting"
    if conv.day_offset is None or conv.slot is None:
        return [render(conv.language, "ask")]

    day = datetime.now(IST).date() + timedelta(days=conv.day_offset)
    if day.weekday() == 6:
        conv.day_offset = None
        return [render(conv.language, "sunday")]

    conv.date, conv.state = day.isoformat(), "confirming"
    return [render(conv.language, "confirm", date=conv.date, slot=conv.slot)]


def _book(conv: Conversation) -> str:
    conv.decision += 1
    conv.state = "closed"
    try:
        conv.tms.reattempt(conv.awb, conv.date, conv.slot, "Confirmed by customer on chat",
                           idem_key=f"{conv.id}:{conv.decision}:reattempt")
    except TMSError:
        return render(conv.language, "failed")
    return render(conv.language, "done", date=conv.date, slot=conv.slot)
