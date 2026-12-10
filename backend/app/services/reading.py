import re
from typing import Any, Dict, List, Optional, Tuple


def _bbox_sort_key(block: Dict[str, Any]) -> Tuple[int, int]:
    """Sorts OCR blocks top-to-bottom, then left-to-right."""
    bbox = block.get("bbox") or []
    if isinstance(bbox, list) and bbox:
        if isinstance(bbox[0], (list, tuple)) and len(bbox[0]) >= 2:
            xs = [pt[0] for pt in bbox if len(pt) >= 2]
            ys = [pt[1] for pt in bbox if len(pt) >= 2]
            if xs and ys:
                return (int(min(ys) // 20), int(min(xs)))
        elif len(bbox) >= 4 and all(isinstance(v, (int, float)) for v in bbox[:4]):
            return (int(bbox[1] // 20), int(bbox[0]))
    return (0, 0)


def format_ocr_by_mode(
    text: str,
    blocks: List[Dict[str, Any]],
    mode: str = "general",
    lang: str = "en",
) -> Tuple[str, Optional[str]]:
    """
    Formats extracted OCR text according to focused reading mode:
    - 'general': standard clean text
    - 'document': top-to-bottom, left-to-right ordered text
    - 'medicine': highlights dosage, expiry/mfg dates, and key label lines
    - 'currency': detects banknote denominations and currency names
    Returns (formatted_text, summary_for_speech).
    """
    mode = (mode or "general").lower()
    ordered_blocks = sorted(blocks, key=_bbox_sort_key) if mode in {"document", "medicine"} else blocks
    clean_text = " ".join(b.get("text", "").strip() for b in ordered_blocks if b.get("text")).strip()
    if not clean_text:
        clean_text = (text or "").strip()

    if not clean_text:
        no_text = "दृश्य में कोई स्पष्ट पाठ नहीं मिला।" if lang == "hi" else "No readable text found in view."
        return "", no_text

    if mode == "document":
        summary = f"दस्तावेज़ पाठ: {clean_text}" if lang == "hi" else f"Document reads: {clean_text}"
        return clean_text, summary

    if mode == "medicine":
        exp_match = re.search(r"\b(?:EXP|EXPIRY|USE BY)[:.\s-]*([A-Z0-9/\-]{3,12})", clean_text, re.IGNORECASE)
        mfg_match = re.search(r"\b(?:MFG|MFD)[:.\s-]*([A-Z0-9/\-]{3,12})", clean_text, re.IGNORECASE)
        dose_matches = re.findall(r"\b\d+(?:\.\d+)?\s*(?:mg|mcg|ml|g|iu|tablets?|capsules?)\b", clean_text, re.IGNORECASE)

        highlights: List[str] = []
        if dose_matches:
            highlights.append(f"Dosage: {', '.join(dict.fromkeys(dose_matches[:3]))}")
        if exp_match:
            highlights.append(f"Expiry: {exp_match.group(1)}")
        if mfg_match:
            highlights.append(f"Manufactured: {mfg_match.group(1)}")

        if highlights:
            highlight_str = ". ".join(highlights)
            if lang == "hi":
                summary = f"दवा लेबल जानकारी: {highlight_str}. पूरा पाठ: {clean_text}"
            else:
                summary = f"Medicine label details: {highlight_str}. Full text: {clean_text}"
        else:
            summary = f"दवा लेबल पाठ: {clean_text}" if lang == "hi" else f"Medicine label reads: {clean_text}"
        return clean_text, summary

    if mode == "currency":
        upper = clean_text.upper()
        is_inr = any(tok in upper for tok in ("₹", "RS", "INR", "RUPEE", "RUPEES", "RESERVE BANK", "BHARATIYA"))
        is_usd = any(tok in upper for tok in ("$", "USD", "DOLLAR", "DOLLARS", "FEDERAL RESERVE"))
        is_eur = any(tok in upper for tok in ("€", "EUR", "EURO"))

        denom_match = re.findall(r"\b(2000|500|200|100|50|20|10|5|2|1)\b", upper)
        denom = denom_match[0] if denom_match else None

        if denom and (is_inr or not (is_usd or is_eur)):
            if lang == "hi":
                summary = f"पहचाना गया नोट: {denom} रुपये का नोट हो सकता है। पढ़ा गया पाठ: {clean_text}"
            else:
                summary = f"Detected currency: {denom} Rupees note. Text read: {clean_text}"
        elif denom and is_usd:
            summary = f"Detected currency: {denom} US Dollars. Text read: {clean_text}"
        elif denom and is_eur:
            summary = f"Detected currency: {denom} Euros. Text read: {clean_text}"
        else:
            summary = f"मुद्रा पाठ: {clean_text}" if lang == "hi" else f"Currency text reads: {clean_text}"
        return clean_text, summary

    # general mode
    summary = f"पाठ: {clean_text}" if lang == "hi" else f"Text reads: {clean_text}"
    return clean_text, summary
