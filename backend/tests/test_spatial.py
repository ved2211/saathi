from app.utils.spatial import (
    calculate_position,
    calculate_distance_hint,
    estimate_distance_meters,
    is_obstacle_class,
    format_spoken_warnings,
    compute_safe_path_guidance,
    detect_approaching_objects,
)

def test_calculate_position():
    image_width = 1000
    # Left box (center = 150 -> ratio 0.15)
    assert calculate_position([100, 100, 200, 200], image_width) == "left"
    # Center box (center = 500 -> ratio 0.50)
    assert calculate_position([400, 100, 600, 200], image_width) == "center"
    # Right box (center = 850 -> ratio 0.85)
    assert calculate_position([800, 100, 900, 200], image_width) == "right"

def test_calculate_distance_hint():
    image_w, image_h = 1000, 1000  # Total area = 1,000,000
    # Very close box (area 500*500 = 250,000 -> 25%)
    assert calculate_distance_hint([0, 0, 500, 500], image_w, image_h) == "very close"
    # Near box (area 300*300 = 90,000 -> 9%)
    assert calculate_distance_hint([0, 0, 300, 300], image_w, image_h) == "near"
    # Far box (area 100*100 = 10,000 -> 1%)
    assert calculate_distance_hint([0, 0, 100, 100], image_w, image_h) == "far"

def test_is_obstacle_class():
    assert is_obstacle_class("chair") is True
    assert is_obstacle_class("person") is True
    assert is_obstacle_class("car") is True
    assert is_obstacle_class("apple") is False

def test_format_spoken_warnings():
    detections = [
        {"label": "chair", "confidence": 0.9, "position": "left", "distance_hint": "very close", "is_obstacle": True},
        {"label": "person", "confidence": 0.8, "position": "center", "distance_hint": "near", "is_obstacle": True},
    ]
    warning = format_spoken_warnings(detections)
    assert "Chair very close on your left" in warning
    assert "Person near in center" in warning

def test_estimate_distance_meters():
    image_w, image_h = 1000, 1000
    # Taller person bounding box should be closer than shorter person bounding box
    close_person = estimate_distance_meters([300, 100, 600, 900], image_w, image_h, "person")
    far_person = estimate_distance_meters([450, 400, 520, 600], image_w, image_h, "person")
    assert 0.3 <= close_person < far_person <= 25.0

    # Unmapped class uses area fallback cleanly
    unknown_dist = estimate_distance_meters([100, 100, 350, 350], image_w, image_h, "unknown_object")
    assert 0.3 <= unknown_dist <= 25.0

def test_format_spoken_warnings_with_meters():
    detections = [
        {
            "label": "chair",
            "confidence": 0.9,
            "position": "left",
            "distance_hint": "very close",
            "distance_meters": 0.9,
            "is_obstacle": True,
        },
        {
            "label": "person",
            "confidence": 0.8,
            "position": "center",
            "distance_hint": "near",
            "distance_meters": 1.0,
            "is_obstacle": True,
        },
    ]
    warning = format_spoken_warnings(detections)
    assert "Chair very close on your left, about 0.9 meters away" in warning
    assert "Person near in center, about 1.0 meter away" in warning


def test_compute_safe_path_guidance():
    objects = [
        {"label": "chair", "position": "center", "distance_meters": 0.7, "is_obstacle": True},
        {"label": "table", "position": "left", "distance_meters": 1.0, "is_obstacle": True},
    ]
    guidance = compute_safe_path_guidance(objects)
    assert "0.7 meters straight ahead" in guidance
    assert "right" in guidance

    hi_guidance = compute_safe_path_guidance([], lang="hi")
    assert "रास्ता साफ" in hi_guidance


def test_detect_approaching_objects():
    prev = {"person:center": 2.4}
    curr = [
        {"label": "person", "position": "center", "distance_meters": 1.6, "is_obstacle": True},
        {"label": "chair", "position": "left", "distance_meters": 2.0, "is_obstacle": True},
    ]
    updated, next_map = detect_approaching_objects(curr, prev)
    assert updated[0]["approaching"] is True
    assert updated[1]["approaching"] is False
    assert next_map["person:center"] == 1.6
