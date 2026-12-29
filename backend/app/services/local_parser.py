"""Offline rule-based expense parser (English + Telugu).

Used when SARVAM_API_KEY is not set, or when the user explicitly asks for the
offline parser. It understands sentences like:

    "I spent ₹50 on breakfast, ₹30 on bus fare and ₹60 on snacks."
    "నేను టిఫిన్ కి ₹50, బస్ కి ₹30, స్నాక్స్ కి ₹60 ఖర్చు పెట్టాను."

It never guesses: a part of the sentence without a usable amount or a
description is returned under ``unclear`` so the app can ask the user.
"""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation

MAX_ITEM_AMOUNT = Decimal("10000000")  # ₹1 crore, same ceiling as the API

# Order matters: the first category with a matching keyword wins.
# English keywords match whole words; Telugu keywords match inside a word so
# that suffixes (టిఫిన్‌కి, బస్సుకి, సినిమాకి) still count.
CATEGORY_KEYWORDS: list[tuple[str, tuple[str, ...]]] = [
    (
        "Food",
        (
            # English
            "breakfast", "lunch", "dinner", "snack", "snacks", "tea", "coffee", "chai",
            "canteen", "mess", "restaurant", "swiggy", "zomato", "biryani", "meal",
            "tiffin", "juice", "fruit", "fruits", "milk", "dosa", "idli", "samosa",
            "pizza", "burger", "food", "curd", "egg", "eggs", "paneer", "chicken",
            "rice", "roti", "sandwich", "maggi", "noodles", "chocolate", "ice cream",
            "cool drink", "soft drink", "water bottle",
            # Telugu
            "టిఫిన్", "అల్పాహారం", "భోజనం", "భోజనాలు", "లంచ్", "డిన్నర్", "స్నాక్స్",
            "స్నాక్", "టీ", "కాఫీ", "చాయ్", "క్యాంటీన్", "హోటల్", "రెస్టారెంట్",
            "బిర్యానీ", "ఇడ్లీ", "దోస", "మెస్", "పాలు", "పండ్లు", "ఆహారం", "అన్నం",
            "కూర", "చాక్లెట్", "ఐస్ క్రీమ్", "నీళ్ల బాటిల్",
        ),
    ),
    (
        "Transport",
        (
            # English
            "bus", "auto", "cab", "taxi", "metro", "train", "petrol", "fuel", "uber",
            "ola", "rickshaw", "fare", "ticket", "tickets", "parking", "toll", "diesel",
            "bike", "scooter", "travel", "flight", "train ticket", "bus pass",
            # Telugu
            "బస్", "బస్సు", "ఆటో", "క్యాబ్", "టాక్సీ", "మెట్రో", "రైలు", "పెట్రోల్",
            "డీజిల్", "టికెట్", "ప్రయాణం", "బైక్", "స్కూటర్", "ఫ్లైట్", "పార్కింగ్",
        ),
    ),
    (
        "Healthcare",
        (
            # English
            "medicine", "medicines", "doctor", "hospital", "tablet", "tablets",
            "pharmacy", "medical", "clinic", "lab test", "dentist", "fever", "cold",
            "checkup", "check-up", "insurance",
            # Telugu
            "మందు", "మందులు", "డాక్టర్", "ఆసుపత్రి", "ఫార్మసీ", "టాబ్లెట్", "టాబ్లెట్లు",
            "వైద్యం", "చెకప్", "జ్వరం", "జలుబు",
        ),
    ),
    (
        "Education",
        (
            # English
            "book", "books", "fee", "fees", "exam", "stationery", "pen", "notebook",
            "tuition", "course", "xerox", "print", "prints", "printing", "college",
            "semester", "assignment", "photocopy", "notes", "classes", "library",
            # Telugu
            "పుస్తకం", "పుస్తకాలు", "ఫీజు", "ఫీజులు", "పరీక్ష", "నోట్‌బుక్", "పెన్",
            "స్టేషనరీ", "కోర్సు", "కాలేజీ", "జెరాక్స్", "ప్రింటింగ్", "ట్యూషన్", "నోట్స్",
            "అసైన్‌మెంట్",
        ),
    ),
    (
        "Shopping",
        (
            # English
            "clothes", "shirt", "tshirt", "jeans", "shoes", "amazon", "flipkart",
            "myntra", "shopping", "bag", "watch", "gift", "dress", "sandal", "slippers",
            "earphones", "charger", "accessories",
            # Telugu
            "బట్టలు", "చొక్కా", "షూస్", "షాపింగ్", "బ్యాగ్", "గిఫ్ట్", "అమెజాన్",
            "ఫ్లిప్‌కార్ట్", "గడియారం", "దుస్తులు",
        ),
    ),
    (
        "Entertainment",
        (
            # English
            "movie", "movies", "cinema", "game", "games", "netflix", "spotify",
            "concert", "party", "outing", "bowling", "arcade", "prime", "youtube",
            "subscription", "picnic",
            # Telugu
            "సినిమా", "మూవీ", "గేమ్", "నెట్‌ఫ్లిక్స్", "స్పాటిఫై", "పార్టీ", "ఔటింగ్",
            "సబ్‌స్క్రిప్షన్", "పిక్నిక్",
        ),
    ),
    (
        "Bills",
        (
            # English
            "recharge", "electricity", "internet", "wifi", "bill", "bills", "rent",
            "gas", "cylinder", "postpaid", "dth", "broadband", "water bill",
            "mobile bill", "hostel rent",
            # Telugu
            "రీచార్జ్", "కరెంట్", "విద్యుత్", "నీటి బిల్", "ఇంటర్నెట్", "వైఫై", "బిల్",
            "అద్దె", "గ్యాస్", "సిలిండర్", "బ్రాడ్‌బ్యాండ్",
        ),
    ),
]

# Words that are never part of the expense description (English + Telugu).
_LEADING_FILLERS = {
    # English
    "i", "we", "my", "me", "our", "spent", "spend", "paid", "pay", "bought", "buy",
    "on", "for", "of", "to", "at", "just", "also", "and", "then", "today", "yesterday",
    "had", "have", "has", "took", "gave", "it", "was", "were", "is", "a", "an", "the",
    "total", "around", "about", "approx", "approximately",
    # Telugu
    "నేను", "మేము", "మనం", "నా", "నాకు", "మా", "ఒక", "ఈరోజు", "నిన్న", "ఖర్చు",
    "పెట్టాను", "పెట్టా", "చేశాను", "కొన్నాను", "కొన్నా", "తీసుకున్నాను",
    "చెల్లించాను", "కి", "కు", "మరియు", "ఇంకా",
}

_TRAILING_FILLERS = {
    # English
    "for", "on", "at", "of", "to", "today", "yesterday", "only", "each",
    # Telugu
    "కి", "కు", "లో", "కోసం", "ఖర్చు", "పెట్టాను", "పెట్టా", "చేశాను", "కొన్నాను",
    "తీసుకున్నాను", "చెల్లించాను", "ఈరోజు", "నిన్న", "మాత్రమే", "మరియు",
}

# Telugu case suffixes that stick to the noun ("బస్సుకి" -> "బస్సు").
_TELUGU_SUFFIXES = ("కోసం", "నుంచి", "కి", "కు", "లో")

_AMOUNT_PREFIXED = re.compile(r"(?:₹|rs\.?|inr)\s*(\d{1,9}(?:\.\d{1,2})?)", re.I)
_AMOUNT_SUFFIXED = re.compile(
    r"(\d{1,9}(?:\.\d{1,2})?)\s*(?:rupees?|rs\.?|₹|/-|రూపాయలు|రూపాయి|రూ\.?)", re.I
)
_BARE_NUMBER = re.compile(r"(?<![\w.])(\d{1,9}(?:\.\d{1,2})?)(?![\w.%])")
_UNIT_AFTER = re.compile(
    r"^\s*(?:am|pm|%|percent|km|kms|kg|g|hrs?|hours?|mins?|minutes?|days?|weeks?|"
    r"months?|years?|st|nd|rd|th|:\d)",
    re.I,
)
_SPLIT = re.compile(
    r"[,;\n]|\band\b|\bthen\b|\balso\b|\.\s+|।|(?<!\w)మరియు(?!\w)|(?<!\w)తర్వాత(?!\w)",
    re.I,
)


def _has_telugu(text: str) -> bool:
    return any("\u0c00" <= ch <= "\u0c7f" for ch in text)


def guess_category(description: str) -> str:
    """Pick a category from keywords in the description; 'Other' if none match."""
    lowered = description.lower()
    ascii_words = re.sub(r"[^a-z]+", " ", lowered).split()
    padded = " " + " ".join(ascii_words) + " "
    for category, keywords in CATEGORY_KEYWORDS:
        for keyword in keywords:
            if _has_telugu(keyword):
                if keyword in lowered:
                    return category
            elif " " in keyword:
                if keyword in padded:
                    return category
            elif f" {keyword} " in padded or f" {keyword}s " in padded:
                return category
    return "Other"


def _strip_telugu_suffix(word: str) -> str:
    if not _has_telugu(word):
        return word
    for suffix in _TELUGU_SUFFIXES:
        if word.endswith(suffix) and len(word) - len(suffix) >= 2:
            return word[: -len(suffix)]
    return word


def _clean_description(segment: str, amount_match: re.Match | None) -> str:
    text = segment
    if amount_match is not None:
        text = text[: amount_match.start()] + " " + text[amount_match.end():]
    text = re.sub(r"[₹]|(?<![a-z])(?:rs\.?|inr|rupees?)(?![a-z])", " ", text, flags=re.I)
    text = re.sub(r"రూపాయలు|రూపాయి|రూ\.?", " ", text)
    # "at 8 pm", "2 kg", "50%" are not part of the expense description either
    text = re.sub(
        r"\b\d+(?:\.\d+)?\s*(?:am|pm|%|percent|km|kms|kg|g|hrs?|hours?|mins?|minutes?|"
        r"days?|weeks?|months?|years?)\b",
        " ",
        text,
        flags=re.I,
    )
    # Keep Telugu script characters (vowel signs are combining marks, which \w
    # does not match) as well as ASCII letters, digits and apostrophes.
    words = re.sub(r"[^A-Za-z0-9\u0c00-\u0c7f\s'’-]+", " ", text).split()
    while words and words[0].lower() in _LEADING_FILLERS:
        words.pop(0)
    while words and words[-1].lower() in _TRAILING_FILLERS:
        words.pop()
    words = [_strip_telugu_suffix(word) for word in words]
    while words and words[-1].lower() in _TRAILING_FILLERS:
        words.pop()
    cleaned = " ".join(words).strip(" -'’")
    if not cleaned:
        return ""
    return (cleaned[0].upper() + cleaned[1:])[:120]


def _find_amount(segment: str) -> re.Match | None:
    for pattern in (_AMOUNT_PREFIXED, _AMOUNT_SUFFIXED):
        match = pattern.search(segment)
        if match:
            return match
    for match in _BARE_NUMBER.finditer(segment):
        if _UNIT_AFTER.match(segment[match.end():]):
            continue  # "at 8 pm", "2 kg", "50%" are not prices
        return match
    return None


def parse_expenses(text: str) -> tuple[list[dict], list[dict]]:
    """Return (items, unclear) from a free-text expense description (English or Telugu)."""
    items: list[dict] = []
    unclear: list[dict] = []

    for raw_segment in _SPLIT.split(text):
        segment = raw_segment.strip()
        if not segment:
            continue
        amount_match = _find_amount(segment)
        if amount_match is None:
            if sum(ch.isalpha() for ch in segment) >= 2:
                unclear.append(
                    {
                        "text": segment,
                        "reason": "No amount found. Tell me how much it cost.",
                    }
                )
            continue

        try:
            amount = Decimal(amount_match.group(1))
        except (InvalidOperation, AttributeError):
            amount = None

        description = _clean_description(segment, amount_match)

        if amount is None or amount <= 0:
            unclear.append({"text": segment, "reason": "That amount does not look right. Please check it."})
            continue
        if amount > MAX_ITEM_AMOUNT:
            unclear.append({"text": segment, "reason": "That amount is larger than the limit (₹1 crore). Please check it."})
            continue
        if not description:
            unclear.append({"text": segment, "reason": "Tell me what this amount was for."})
            continue

        items.append(
            {
                "description": description,
                "amount": float(amount),
                "category": guess_category(description),
            }
        )

    if not items and not unclear:
        unclear.append(
            {"text": text.strip(), "reason": "I could not find an expense in that. Try: “I spent ₹50 on lunch”."}
        )
    return items, unclear
