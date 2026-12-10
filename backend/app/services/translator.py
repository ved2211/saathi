from typing import Dict
import httpx
from app.core.logging import logger

# Common COCO & scene object names mapped to natural Hindi
OBJECT_NAME_HI: Dict[str, str] = {
    "person": "व्यक्ति",
    "bicycle": "साइकिल",
    "car": "कार",
    "motorcycle": "मोटरसाइकिल",
    "bus": "बस",
    "train": "ट्रेन",
    "truck": "ट्रक",
    "traffic light": "ट्रैफिक लाइट",
    "fire hydrant": "फायर हाइड्रेंट",
    "stop sign": "स्टॉप साइन",
    "bench": "बेंच",
    "cat": "बिल्ली",
    "dog": "कुत्ता",
    "horse": "घोड़ा",
    "door": "दरवाज़ा",
    "chair": "कुर्सी",
    "couch": "सोफा",
    "potted plant": "गमला",
    "bed": "बिस्तर",
    "dining table": "खाने की मेज़",
    "table": "मेज़",
    "toilet": "शौचालय",
    "tv": "टीवी",
    "laptop": "लैपटॉप",
    "mouse": "माउस",
    "keyboard": "कीबोर्ड",
    "cell phone": "मोबाइल फोन",
    "book": "किताब",
    "bottle": "बोतल",
    "cup": "कप",
    "bowl": "कटोरी",
    "backpack": "बैग",
    "handbag": "हैंडबैग",
    "suitcase": "सूटकेस",
    "umbrella": "छाता",
    "refrigerator": "फ्रिज",
    "microwave": "माइक्रोवेव",
    "oven": "ओवन",
    "sink": "सिंक",
    "clock": "घड़ी",
    "vase": "फूलदान",
    "scissors": "कैंची",
    "trash can": "कूड़ेदान",
}


def translate_object_label(label: str, lang: str = "en") -> str:
    """Translates a detected object label to Hindi when lang == 'hi'."""
    if lang != "hi" or not label:
        return label
    key = label.strip().lower()
    return OBJECT_NAME_HI.get(key, label)


async def translate_text_to_hindi(text: str) -> str:
    """
    Translates short English descriptions/answers into natural Hindi using
    Google Translate public endpoint with a short timeout, falling back to
    basic word replacement if offline.
    """
    clean = (text or "").strip()
    if not clean:
        return clean

    # Skip if already contains Devanagari characters
    if any("\u0900" <= ch <= "\u097f" for ch in clean):
        return clean

    try:
        async with httpx.AsyncClient(timeout=2.5) as client:
            resp = await client.get(
                "https://translate.googleapis.com/translate_a/single",
                params={"client": "gtx", "sl": "en", "tl": "hi", "dt": "t", "q": clean},
            )
            if resp.status_code == 200:
                data = resp.json()
                if isinstance(data, list) and data and isinstance(data[0], list):
                    translated = "".join(
                        seg[0] for seg in data[0] if isinstance(seg, list) and seg and seg[0]
                    ).strip()
                    if translated:
                        return translated
    except Exception as e:
        logger.debug(f"Online Hindi translation fallback triggered: {e}")

    # Offline fallback: replace known object nouns while keeping structure readable
    fallback = clean
    for en_word, hi_word in OBJECT_NAME_HI.items():
        fallback = fallback.replace(f" {en_word} ", f" {hi_word} ")
    return fallback
