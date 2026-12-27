# eval_understand.py
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.agent.llm import understand


def main(jsonl_path: str):
    total = 0
    day_matches = 0
    slot_matches = 0
    day_total = 0
    slot_total = 0

    with open(jsonl_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            conv = json.loads(line)
            cid = conv.get("conversation_id", "?")
            gold = conv.get("gold", {})
            turns = conv.get("customer_turns", [])

            print(f"\n=== {cid} ===")
            for i, text in enumerate(turns, 1):
                result = understand(text)
                total += 1

                g_day = gold.get("day_offset")
                g_slot = gold.get("slot")

                match_day = None
                match_slot = None

                if g_day is not None:
                    day_total += 1
                    match_day = (result["day_offset"] == g_day)
                    day_matches += int(match_day)

                if g_slot:
                    slot_total += 1
                    match_slot = (result["slot"] == g_slot)
                    slot_matches += int(match_slot)

                print(
                    f"  Turn {i}: {text[:70]!r}"
                    f"\n    pred: stop={result['stop']} day={result['day_offset']} "
                    f"slot={result['slot']} yes={result['yes']} no={result['no']} "
                    f"lang={result['language']}"
                )
                if g_day is not None or g_slot:
                    print(
                        f"    gold: day={g_day} slot={g_slot} action={gold.get('action')} "
                        f"| match_day={match_day} match_slot={match_slot}"
                    )

    print("\n=== Summary ===")
    print(f"Total turns evaluated: {total}")
    if day_total:
        print(f"Day offset accuracy: {day_matches}/{day_total} = {day_matches/day_total:.2%}")
    if slot_total:
        print(f"Slot accuracy: {slot_matches}/{slot_total} = {slot_matches/slot_total:.2%}")


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "sample_conversations.jsonl"
    main(path)