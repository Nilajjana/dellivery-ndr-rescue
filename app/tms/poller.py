import time
from app import db
from app.agent import orchestrator
from app.tms.client import TMSClient, TMSError


def poll_once(tms: TMSClient, awbs: list[str]) -> None:
    for awb in awbs:
        if db.load_conversation(awb) is not None:  # adapt if your key is conv_id, not awb
            continue
        try:
            cid, _ = orchestrator.start(awb, tms)
            db.add_event(awb, "polled_started", cid)
        except (TMSError, ValueError) as exc:
            db.add_event(awb, "poll_error", f"{type(exc).__name__}: {exc}")


def run_poller(tms: TMSClient, get_awbs, interval_s: float = 30.0) -> None:
    db.init_db()
    while True:
        poll_once(tms, get_awbs())
        time.sleep(interval_s)