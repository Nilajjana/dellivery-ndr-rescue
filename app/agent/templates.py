TEMPLATES = {
    "en": {
        "start": "Hi, this is Dellivery for your {brand} order. We could not reach you for delivery. When should we try again? (today to 3 days ahead; morning, afternoon or evening)",
        "ask": "Which day and time suit you? For example: tomorrow evening.",
        "sunday": "We do not deliver on Sundays. Which other day suits you?",
        "confirm": "Re-attempt on {date}, {slot}. Is that correct?",
        "done": "Done. Your re-attempt is booked for {date}, {slot}.",
        "failed": "I could not save that just now. Our team will follow up with you.",
        "stopped": "You will not receive any more messages from us.",
    },
    "hinglish": {
        "ask": "Kis din aur kis time delivery chahiye? Jaise: kal shaam.",
        "sunday": "Sunday ko delivery nahi hoti. Koi aur din bataiye?",
        "confirm": "Delivery dobara {date} ko, {slot} mein. Sahi hai?",
        "done": "Ho gaya. Delivery {date} ko, {slot} mein book ho gayi hai.",
        "failed": "Abhi save nahi ho paya. Hamari team aapse contact karegi.",
        "stopped": "Ab aapko hamari taraf se koi message nahi aayega.",
    },
}

SLOTS_HINGLISH = {"morning": "subah", "afternoon": "dopahar", "evening": "shaam"}


def render(lang: str, key: str, **values) -> str:
    if lang == "hinglish" and "slot" in values:
        values["slot"] = SLOTS_HINGLISH[values["slot"]]
    return TEMPLATES[lang].get(key, TEMPLATES["en"][key]).format(**values)
