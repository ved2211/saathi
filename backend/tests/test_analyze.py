from app.services.analysis import build_spoken_summary

def test_build_spoken_summary():
    caption = "A brightly lit hallway with a sign."
    objects = [
        {"label": "chair", "confidence": 0.9, "position": "left", "distance_hint": "very close", "is_obstacle": True}
    ]
    ocr_text = "EXIT DOOR"

    summary = build_spoken_summary(caption, objects, ocr_text)
    assert "In front of you: A brightly lit hallway with a sign." in summary
    assert "Warning: Chair very close on your left." in summary
    assert "Text visible: EXIT DOOR." in summary

def test_analyze_scene_endpoint_success(client, sample_image_bytes):
    files = {"file": ("scene.jpg", sample_image_bytes, "image/jpeg")}
    response = client.post("/api/analyze", files=files)
    assert response.status_code == 200
    data = response.json()
    assert "caption" in data
    assert "objects" in data
    assert "blocks" in data
    assert "spoken_summary" in data
    assert isinstance(data["spoken_summary"], str)
    assert len(data["spoken_summary"]) > 0

def test_analyze_scene_invalid_file(client, invalid_file_bytes):
    files = {"file": ("corrupt.png", invalid_file_bytes, "image/png")}
    response = client.post("/api/analyze", files=files)
    assert response.status_code == 400
    data = response.json()
    assert data["code"] == "INVALID_IMAGE"
