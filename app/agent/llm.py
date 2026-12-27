import json
import os
import re
from dotenv import load_dotenv

import httpx


load_dotenv(override=True)

HINGLISH = {"main", "haan", "nahi", "kal", "parso", "aaj", "subah", "dopahar",
            "shaam", "hai", "theek", "sahi", "mat"}

_DEVANAGARI = re.compile(r"[\u0900-\u097F]")
_TAMIL = re.compile(r"[\u0B80-\u0BFF]")

PROMPT = ('Reply in JSON only. Customer message about a delivery, in English, '
          'Hindi, Hinglish or Tamil. Keys: stop(bool), '
          'day_offset(0=today,1,2,3 or null), '
          'slot(morning|afternoon|evening|null), yes(bool), no(bool).')


def understand_rules(text: str) -> dict:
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
        "language": (
            "hinglish"
            if words & HINGLISH
            else ("hi" if _DEVANAGARI.search(text) else ("ta" if _TAMIL.search(text) else "en"))
        ),
    }


def mask_pii(text: str) -> str:
    return re.sub(r"\+?\d[\d\s-]{4,}\d", "[number]", text)


def understand(text: str) -> dict:
    result = understand_rules(text)
    if result["stop"] or not os.getenv("NVIDIA_API_KEY"):
        return result
    try:
        resp = httpx.post(
            f"{os.environ['LLM_BASE_URL']}",
            headers={"Authorization": f"Bearer {os.environ['NVIDIA_API_KEY']}"},
            json={
                "model": os.environ["LLM_MODEL"],
                "messages": [
                    {"role": "system", "content": PROMPT},
                    {"role": "user", "content": mask_pii(text)},
                ],
                "stream": False,
                "reasoning_effort": "low",
                "temperature": 1,
                "max_tokens": 1000,
                "response_format": {"type": "json_object"},
            },
            timeout=60,
        )
        resp.raise_for_status()
        choice = resp.json()["choices"][0]
        content = choice["message"].get("content")
        if not content:
            print("Empty answer. finish_reason:", choice.get("finish_reason"))
            return result
        data = json.loads(content[content.find("{"):content.rfind("}") + 1])

        day, slot = data.get("day_offset"), data.get("slot")
        result["day_offset"] = day if day in (0, 1, 2, 3,) else None
        result["slot"] = slot if slot in ("morning", "afternoon", "evening") else None
        for key in ("stop","yes", "no"):
            result[key] = data.get(key) is True
    except Exception as exc:
        print("LLM call failed:", type(exc).__name__)
    return result