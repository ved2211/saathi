from collections import Counter
from typing import Any, Dict, List
from PIL import Image, ImageStat
from app.services.translator import translate_object_label


def describe_lighting(image: Image.Image, lang: str = "en") -> str:
    """Estimates ambient scene lighting level from mean image luminance."""
    try:
        grayscale = image.convert("L")
        mean_luminance = ImageStat.Stat(grayscale).mean[0]
    except Exception:
        return "सामान्य रोशनी वाला" if lang == "hi" else "moderately lit"

    if lang == "hi":
        if mean_luminance < 55:
            return "कम रोशनी वाला"
        if mean_luminance < 115:
            return "सामान्य रोशनी वाला"
        if mean_luminance < 185:
            return "अच्छी रोशनी वाला"
        return "तेज़ रोशनी वाला"

    if mean_luminance < 55:
        return "dimly lit"
    if mean_luminance < 115:
        return "moderately lit"
    if mean_luminance < 185:
        return "well-lit"
    return "brightly lit"


def _format_zone_items(items: List[Dict[str, Any]], lang: str = "en") -> str:
    """Formats objects in a single directional zone with counts and closest distance."""
    if not items:
        return ""

    counts = Counter(obj.get("label", "object").lower() for obj in items)
    closest_by_label: Dict[str, float] = {}
    for obj in items:
        lbl = obj.get("label", "object").lower()
        dist_m = obj.get("distance_meters")
        if isinstance(dist_m, (int, float)):
            if lbl not in closest_by_label or dist_m < closest_by_label[lbl]:
                closest_by_label[lbl] = float(dist_m)

    phrases: List[str] = []
    for lbl, count in counts.items():
        if lang == "hi":
            hi_lbl = translate_object_label(lbl, "hi")
            phrase = f"{hi_lbl}" if count == 1 else f"{count} {hi_lbl}"
            if lbl in closest_by_label:
                d = closest_by_label[lbl]
                phrase += f" लगभग {d:.1f} मीटर दूर"
            phrases.append(phrase)
            continue

        if count == 1:
            article = "an" if lbl[0] in "aeiou" else "a"
            phrase = f"{article} {lbl}"
        else:
            plural = f"{lbl}s" if not lbl.endswith("s") else lbl
            phrase = f"{count} {plural}"

        if lbl in closest_by_label:
            d = closest_by_label[lbl]
            unit = "meter" if round(d, 1) == 1.0 else "meters"
            phrase += f" about {d:.1f} {unit} away"
        phrases.append(phrase)

    if len(phrases) == 1:
        return phrases[0]
    if len(phrases) == 2:
        joiner = " और " if lang == "hi" else " and "
        return f"{phrases[0]}{joiner}{phrases[1]}"
    last_join = ", और " if lang == "hi" else ", and "
    return ", ".join(phrases[:-1]) + f"{last_join}{phrases[-1]}"


def describe_spatial_surroundings(objects: List[Dict[str, Any]], lang: str = "en") -> str:
    """Summarizes detected objects across left, straight ahead, and right zones."""
    if not objects:
        if lang == "hi":
            return "आपके आस-पास का रास्ता फिलहाल साफ दिखाई दे रहा है।"
        return "Around you, the immediate path appears clear with no distinct obstacles detected."

    zones: Dict[str, List[Dict[str, Any]]] = {"left": [], "center": [], "right": []}
    for obj in objects:
        pos = obj.get("position", "center")
        if pos not in zones:
            pos = "center"
        zones[pos].append(obj)

    zone_labels = (
        [
            ("left", "बाईं ओर"),
            ("center", "सीधे सामने"),
            ("right", "दाईं ओर"),
        ]
        if lang == "hi"
        else [
            ("left", "on your left"),
            ("center", "straight ahead"),
            ("right", "on your right"),
        ]
    )

    clauses: List[str] = []
    for key, spoken_zone in zone_labels:
        if zones[key]:
            items_str = _format_zone_items(zones[key], lang=lang)
            if lang == "hi":
                clauses.append(f"{spoken_zone} {items_str} है")
            else:
                clauses.append(f"{spoken_zone}, there is {items_str}")

    if not clauses:
        return "आस-पास का रास्ता साफ है।" if lang == "hi" else "Around you, the immediate path appears clear."

    return ("आपके चारों ओर: " + "; ".join(clauses) + "।") if lang == "hi" else ("Around you: " + "; ".join(clauses) + ".")


def build_environment_description(
    image: Image.Image,
    caption_text: str,
    objects: List[Dict[str, Any]],
    ocr_text: str = "",
    lang: str = "en",
) -> str:
    """
    Combines ambient lighting, BLIP scene caption, full spatial surroundings,
    and optional visible text into a whole-environment description.
    """
    lighting = describe_lighting(image, lang=lang)
    clean_cap = (caption_text or "").strip().rstrip(".")
    if clean_cap:
        first_word = clean_cap.split(" ", 1)[0].lower()
        if first_word in {"a", "an", "the", "two", "three", "several", "some"}:
            clean_cap = clean_cap[0].lower() + clean_cap[1:]
        if lang == "hi":
            overview = f"आप एक {lighting} वातावरण में हैं। सामने का दृश्य: {clean_cap}।"
        else:
            overview = f"You are in a {lighting} environment showing {clean_cap}."
    else:
        overview = f"आप एक {lighting} वातावरण में हैं।" if lang == "hi" else f"You are in a {lighting} environment."

    surroundings = describe_spatial_surroundings(objects, lang=lang)
    parts = [overview, surroundings]

    if ocr_text and ocr_text.strip():
        if lang == "hi":
            parts.append(f"दिखाई देने वाला पाठ: {ocr_text.strip()}।")
        else:
            parts.append(f"Visible text or signage reads: {ocr_text.strip()}.")

    return " ".join(parts)
