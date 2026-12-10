import math
from typing import List, Dict, Any, Set, Optional, Tuple

# COCO classes representing physical obstacles to visually impaired navigators
DEFAULT_OBSTACLE_CLASSES: Set[str] = {
    "person", "bicycle", "car", "motorcycle", "bus", "train", "truck",
    "traffic light", "fire hydrant", "stop sign", "bench", "cat", "dog",
    "horse", "door", "chair", "couch", "potted plant", "bed", "dining table",
    "toilet", "tv", "laptop", "suitcase", "trash can"
}

# Typical real-world heights (in meters) for monocular pinhole distance estimation
TYPICAL_OBJECT_HEIGHTS_M: Dict[str, float] = {
    "person": 1.70,
    "bicycle": 1.05,
    "car": 1.50,
    "motorcycle": 1.15,
    "bus": 3.00,
    "train": 3.60,
    "truck": 2.80,
    "traffic light": 0.80,
    "fire hydrant": 0.75,
    "stop sign": 0.75,
    "bench": 0.80,
    "cat": 0.30,
    "dog": 0.55,
    "horse": 1.60,
    "door": 2.05,
    "chair": 0.85,
    "couch": 0.85,
    "potted plant": 0.60,
    "bed": 0.65,
    "dining table": 0.75,
    "table": 0.75,
    "toilet": 0.75,
    "tv": 0.65,
    "laptop": 0.25,
    "suitcase": 0.65,
    "backpack": 0.48,
    "bottle": 0.25,
    "cup": 0.12,
    "book": 0.24,
    "cell phone": 0.15,
    "refrigerator": 1.75,
    "trash can": 0.75,
}

# Assumed vertical field of view (~55 degrees) for standard webcams
DEFAULT_VERTICAL_FOV_DEG = 55.0

def calculate_position(bbox: List[int], image_width: int) -> str:
    """
    Determines spatial position ('left', 'center', 'right') based on
    the bounding box center X coordinate relative to image width.
    """
    if image_width <= 0:
        return "center"

    xmin, _, xmax, _ = bbox
    center_x = (xmin + xmax) / 2.0
    ratio = center_x / float(image_width)

    if ratio < 0.35:
        return "left"
    elif ratio > 0.65:
        return "right"
    else:
        return "center"

def calculate_distance_hint(bbox: List[int], image_width: int, image_height: int) -> str:
    """
    Estimates distance category ('very close', 'near', 'far') based on
    bounding box area relative to total image area.
    """
    total_area = image_width * image_height
    if total_area <= 0:
        return "near"

    xmin, ymin, xmax, ymax = bbox
    box_width = max(0, xmax - xmin)
    box_height = max(0, ymax - ymin)
    box_area = box_width * box_height
    area_ratio = box_area / float(total_area)

    if area_ratio >= 0.18:
        return "very close"
    elif area_ratio >= 0.04:
        return "near"
    else:
        return "far"

def estimate_distance_meters(
    bbox: List[int],
    image_width: int,
    image_height: int,
    label: Optional[str] = None
) -> float:
    """
    Estimates approximate distance from the camera in meters using monocular
    triangle similarity (pinhole camera model) with typical object heights,
    falling back to bounding-box area scaling for unmapped classes.
    """
    if image_width <= 0 or image_height <= 0:
        return 1.5

    xmin, ymin, xmax, ymax = bbox
    box_width = max(0, xmax - xmin)
    box_height = max(0, ymax - ymin)
    if box_width <= 0 or box_height <= 0:
        return 5.0

    total_area = float(image_width * image_height)
    area_ratio = (box_width * box_height) / total_area
    area_estimate = 0.85 / math.sqrt(max(area_ratio, 1e-4))

    label_key = label.lower().strip() if label else ""
    known_height = TYPICAL_OBJECT_HEIGHTS_M.get(label_key)

    if known_height is not None:
        focal_length_px = (image_height / 2.0) / math.tan(math.radians(DEFAULT_VERTICAL_FOV_DEG) / 2.0)
        dist_m = (known_height * focal_length_px) / float(box_height)

        # If a large object is clipped by the top/bottom frame edges, blend down toward area estimate
        is_clipped = ymin <= 2 or ymax >= (image_height - 2)
        if is_clipped and area_ratio >= 0.25:
            dist_m = min(dist_m, area_estimate)
    else:
        dist_m = area_estimate

    dist_m = max(0.3, min(25.0, dist_m))
    return round(dist_m, 1)

def is_obstacle_class(label: str, custom_obstacle_classes: Set[str] = DEFAULT_OBSTACLE_CLASSES) -> bool:
    """Returns True if the detected object label is considered an obstacle."""
    return label.lower() in custom_obstacle_classes

def format_spoken_warnings(detections: List[Dict[str, Any]], lang: str = "en") -> str:
    """
    Converts list of detection dicts into natural, spoken warnings sorted by danger.
    Priority: approaching hazards > 'very close' obstacles > 'near' obstacles > 'far' / non-obstacles.
    Example output: 'Chair very close on your left. Person near in center.'
    """
    if not detections:
        return "कोई बाधा नहीं मिली।" if lang == "hi" else "No obstacles detected."

    # Priority sorting key
    distance_order = {"very close": 0, "near": 1, "far": 2}

    def sort_key(d):
        is_app = 0 if d.get("approaching") else 1
        is_obs = 0 if d.get("is_obstacle", True) else 1
        dist = d.get("distance_hint", "far")
        return (is_app, is_obs, distance_order.get(dist, 2), -d.get("confidence", 0))

    sorted_dets = sorted(detections, key=sort_key)
    sentences = []

    hi_positions = {"left": "बाईं ओर", "center": "सीधे सामने", "right": "दाईं ओर"}
    hi_hints = {"very close": "बहुत पास", "near": "पास", "far": "दूर"}

    for d in sorted_dets[:5]:  # Limit spoken summary to top 5 key hazards
        label = d["label"].capitalize()
        pos = d["position"]
        dist = d["distance_hint"]
        dist_m = d.get("distance_meters")
        approaching = bool(d.get("approaching", False))

        if lang == "hi":
            from app.services.translator import translate_object_label
            label_hi = translate_object_label(d["label"], "hi")
            pos_hi = hi_positions.get(pos, "सीधे सामने")
            hint_hi = hi_hints.get(dist, "पास")
            app_prefix = "पास आ रहा है: " if approaching else ""
            if dist_m is not None:
                sentences.append(f"{app_prefix}{pos_hi} {label_hi} {hint_hi} है, लगभग {float(dist_m):.1f} मीटर दूर")
            else:
                sentences.append(f"{app_prefix}{pos_hi} {label_hi} {hint_hi} है")
        else:
            pos_str = "in center" if pos == "center" else f"on your {pos}"
            prefix = "Approaching " if approaching else ""
            base_label = f"{prefix}{label.lower()}" if approaching else label
            if dist_m is not None:
                unit = "meter" if round(float(dist_m), 1) == 1.0 else "meters"
                sentences.append(f"{base_label} {dist} {pos_str}, about {float(dist_m):.1f} {unit} away")
            else:
                sentences.append(f"{base_label} {dist} {pos_str}")

    return ("। ".join(sentences) + "।") if lang == "hi" else (". ".join(sentences) + ".")


def compute_safe_path_guidance(
    objects: List[Dict[str, Any]],
    depth_zones: Optional[Dict[str, float]] = None,
    lang: str = "en",
) -> str:
    """
    Computes left / center / right path clearance using detected obstacles and
    optional monocular depth zone distances, returning actionable walking guidance.
    """
    clearance: Dict[str, float] = {"left": 10.0, "center": 10.0, "right": 10.0}

    for obj in objects or []:
        if not obj.get("is_obstacle", True):
            continue
        pos = obj.get("position", "center")
        if pos not in clearance:
            pos = "center"
        dist_m = obj.get("distance_meters")
        if not isinstance(dist_m, (int, float)):
            hint = obj.get("distance_hint", "near")
            dist_m = 0.7 if hint == "very close" else (1.8 if hint == "near" else 4.0)
        clearance[pos] = min(clearance[pos], float(dist_m))

    if depth_zones:
        for zone in ("left", "center", "right"):
            if zone in depth_zones and isinstance(depth_zones[zone], (int, float)):
                clearance[zone] = min(clearance[zone], float(depth_zones[zone]))

    center_d = clearance["center"]
    left_d = clearance["left"]
    right_d = clearance["right"]

    if center_d >= 2.2:
        return "सामने का रास्ता साफ है।" if lang == "hi" else "Path is clear ahead."

    best_side = "left" if left_d >= right_d else "right"
    best_dist = max(left_d, right_d)

    if best_dist >= 1.6:
        if lang == "hi":
            side_hi = "बाईं ओर" if best_side == "left" else "दाईं ओर"
            return f"सामने लगभग {center_d:.1f} मीटर पर बाधा है — {side_hi} रास्ता साफ है।"
        return f"Obstacle {center_d:.1f} meters straight ahead — path is clearer on your {best_side}."

    if lang == "hi":
        return "चारों ओर पास में बाधाएँ हैं — धीरे और सावधानी से चलें।"
    return "Obstacles close across all directions — proceed slowly with caution."


def detect_approaching_objects(
    objects: List[Dict[str, Any]],
    prev_distances: Dict[str, float],
) -> Tuple[List[Dict[str, Any]], Dict[str, float]]:
    """
    Compares current object distances with previous frame distances and marks
    objects moving closer ('approaching': True). Returns (updated_objects, new_distances).
    """
    new_distances: Dict[str, float] = {}
    updated: List[Dict[str, Any]] = []

    for obj in objects or []:
        item = dict(obj)
        label = str(item.get("label", "object")).lower()
        pos = str(item.get("position", "center"))
        key = f"{label}:{pos}"
        curr_dist = item.get("distance_meters")
        approaching = False

        if isinstance(curr_dist, (int, float)):
            curr_val = float(curr_dist)
            prev_val = prev_distances.get(key)
            if prev_val is not None:
                if (prev_val - curr_val) >= 0.25 or (curr_val < 1.1 and prev_val >= 1.3):
                    approaching = True
            if key not in new_distances or curr_val < new_distances[key]:
                new_distances[key] = curr_val

        item["approaching"] = approaching
        updated.append(item)

    return updated, new_distances
