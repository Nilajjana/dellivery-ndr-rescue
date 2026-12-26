TEMPLATES = {
    "en": {
        "start": "Hi, this is Dellivery for your {brand} order. We could not reach you for delivery. When should we try again? (today to 3 days ahead; morning, afternoon or evening)",
        "ask": "Which day and time suit you? For example: tomorrow evening.",
        "sunday": "We do not deliver on Sundays. Which other day suits you?",
        "confirm": "Re-attempt on {date}, {slot}. Is that correct?",
        "done": "Done. Your re-attempt is booked for {date}, {slot}.",
        "failed": "I could not save that just now. Our team will follow up with you.",
        "stopped": "You will not receive any more messages from us.",
        "start_future": (
        "Hi, this is Dellivery for your {brand} order. We received your request "
        "for a later delivery. Which day and time suit you? "
        "(today to 3 days ahead; morning, afternoon or evening)"),
    },
    "hinglish": {
        "ask": "Kis din aur kis time delivery chahiye? Jaise: kal shaam.",
        "sunday": "Sunday ko delivery nahi hoti. Koi aur din bataiye?",
        "confirm": "Delivery dobara {date} ko, {slot} mein. Sahi hai?",
        "done": "Ho gaya. Delivery {date} ko, {slot} mein book ho gayi hai.",
        "failed": "Abhi save nahi ho paya. Hamari team aapse contact karegi.",
        "stopped": "Ab aapko hamari taraf se koi message nahi aayega.",
        "start_future": ("Baad mein delivery dene ka darkhwast mila hai "
                         "apko baad mein kab delivery lena hai??(ajj se lwkw agle 3 din tak ; sbha, dopeher ya sham  )"
                ),
    },TEMPLATES: dict[str, dict[str, str]] = {
    "en": {
        "start": (
            "Hi! We tried delivering your {brand} order today and couldn't reach you. "
            "Which day and time slot works best for a re-attempt?"
        ),
        "start_future": (
            "Hi! We saw your request to deliver your {brand} order on a future date. "
            "Which date and time slot should we schedule it for?"
        ),
        "ask_slot": "Sure—what day and time slot works best for you (Mon–Sat, morning/afternoon/evening)?",
        "no_sunday": "We can't deliver on Sundays. Please pick a day from Monday to Saturday.",
        "confirm": (
            "Confirming re-attempt for your {brand} order on {date} ({slot}). "
            "Reply YES to book or NO to change."
        ),
        "booked": "Done! Your {brand} delivery is scheduled for {date} ({slot}).",
        "stopped": "Got it, we won't message you again about this {brand} order.",
        "handoff": "I'm connecting you with a {brand} support specialist to help further.",
        # Future NDR reason flows
        "refused_confirm": (
            "We noticed you didn't want the {brand} order today. "
            "Should we return it to the seller (RTO), or would you like to reschedule?"
        ),
        "rto_done": "Understood. We've initiated a return-to-origin (RTO) for your {brand} order.",
        "cod_options": (
            "Your {brand} order is COD for ₹{cod_amount}. "
            "Would you like to pay via UPI/link or reschedule for a day when cash is ready?"
        ),
        "address_ask": (
            "We had trouble with the delivery address for your {brand} order. "
            "Please share your updated street address, city, and 6-digit pincode."
        ),
        "pincode_invalid": "That pincode doesn't look valid or serviceable. Please share a 6-digit pincode.",
    },
    "hinglish": {
        "start": (
            "Namaste! Aaj aapka {brand} order deliver nahi ho paaya kyunki contact nahi ho saka. "
            "Kaunsa din aur time slot sahi rahega?"
        ),
        "start_future": (
            "Namaste! Aapne {brand} order future date ke liye bola tha. "
            "Kis date aur time slot pe delivery book karein?"
        ),
        "ask_slot": "Bilkul—Mon–Sat mein kaunsa din aur slot (morning/afternoon/evening) chalega?",
        "no_sunday": "Sunday ko delivery nahi hoti. Kripya Monday se Saturday ke beech koi din batayein.",
        "confirm": (
            "{brand} order ki re-attempt {date} ({slot}) ke liye confirm karein? "
            "YES ya NO likhein."
        ),
        "booked": "Ho gaya! Aapka {brand} order {date} ({slot}) ke liye schedule ho gaya hai.",
        "stopped": "Theek hai, is {brand} order ke liye ab aur message nahi aayega.",
        "handoff": "Main aapki baat {brand} support executive se kara raha hoon.",
        # Future NDR reason flows
        "refused_confirm": (
            "Lagta hai aapko aaj {brand} order nahi chahiye. "
            "Kya ise return (RTO) kar dein ya kisi aur din reschedule karein?"
        ),
        "rto_done": "Samajh gaya, aapke {brand} order ka Return process start kar diya hai.",
        "cod_options": (
            "Aapka {brand} order ₹{cod_amount} cash on delivery  hai. "
            "Kya aap online payment link chahenge ya cash ready hone wale din reschedule karein?"
        ),
        "address_ask": (
            "{brand} order ke address mein dikkat aa rahi hai. "
            "Kripya naya address, city aur 6-digit pincode bhej dein."
        ),
        "pincode_invalid": "Yeh pincode valid ya serviceable nahi lag raha. Kripya 6-digit pincode dein.",
    },
}
}

SLOTS_HINGLISH = {"morning": "subah", "afternoon": "dopahar", "evening": "shaam"}


def render(lang: str, key: str, **values) -> str:
    if lang == "hinglish" and "slot" in values:
        values["slot"] = SLOTS_HINGLISH[values["slot"]]
    return TEMPLATES[lang].get(key, TEMPLATES["en"][key]).format(**values)
