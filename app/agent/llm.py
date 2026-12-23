"""Turns one customer message into structured data.

Keyword rules for now, so the flow works without an LLM key.
Later, replace the body of understand() with an LLM call returning the same dict.
"""
import re

HINGLISH = {"main", "haan", "nahi", "kal", "parso", "aaj", "subah", "dopahar", "shaam", "hai", "theek", "sahi", "mat"}


def understand(text: str) -> dict:
    t = " ".join(re.findall(r"[a-z]+", text.lower()))
    words = set(t.split())

    day = None
    if "day after tomorrow" in t or "parso" in words:
        day = 2
    elif words & {"tomorrow", "kal"}:
        day = 1
    elif words & {"today", "aaj"}:
        day = 0

    slot = None
    for name, keys in (("morning", {"morning", "subah"}),
                       ("afternoon", {"afternoon", "dopahar"}),
                       ("evening", {"evening", "shaam"})):
        if words & keys:
            slot = name

    no = bool(words & {"no", "nahi", "wrong", "galat"})
    return {
        "stop": t in {"stop", "unsubscribe", "stop messaging me"},
        "day_offset": day,
        "slot": slot,
        "no": no,
        "yes": not no and bool(words & {"yes", "haan", "ok", "okay", "correct", "sahi"}),
        "language": "hinglish" if words & HINGLISH else "en",
    }
