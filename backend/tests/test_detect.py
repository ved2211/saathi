from unittest.mock import MagicMock
from app.services.detector import detector_service

def test_detect_objects_success(client, sample_image_bytes):
    files = {"file": ("test.jpg", sample_image_bytes, "image/jpeg")}
    response = client.post("/api/detect-objects", files=files)
    assert response.status_code == 200
    data = response.json()
    assert "objects" in data
    assert "spoken_warning" in data
    assert isinstance(data["objects"], list)
    if data["objects"]:
        obj = data["objects"][0]
        assert "label" in obj
        assert "confidence" in obj
        assert "bbox" in obj
        assert obj["position"] in ["left", "center", "right"]
        assert obj["distance_hint"] in ["very close", "near", "far"]
        assert isinstance(obj["distance_meters"], float)
        assert 0.3 <= obj["distance_meters"] <= 25.0
        assert "is_obstacle" in obj

def test_detect_objects_mocked_service(monkeypatch, client, sample_image_bytes):
    mock_detect = MagicMock(return_value=[
        {
            "label": "chair",
            "confidence": 0.95,
            "bbox": [10, 20, 200, 300],
            "position": "left",
            "distance_hint": "very close",
            "is_obstacle": True
        }
    ])
    monkeypatch.setattr(detector_service, "detect_objects", mock_detect)
    monkeypatch.setattr(detector_service, "is_loaded", True)

    files = {"file": ("test.jpg", sample_image_bytes, "image/jpeg")}
    response = client.post("/api/detect-objects?conf_threshold=0.5&max_results=5", files=files)
    assert response.status_code == 200
    res = response.json()
    assert len(res["objects"]) == 1
    assert res["objects"][0]["label"] == "chair"
    assert res["objects"][0]["position"] == "left"
    assert res["objects"][0]["distance_hint"] == "very close"
    assert "Chair very close on your left" in res["spoken_warning"]
    mock_detect.assert_called_once()

def test_detect_objects_invalid_file(client, invalid_file_bytes):
    files = {"file": ("corrupt.jpg", invalid_file_bytes, "image/jpeg")}
    response = client.post("/api/detect-objects", files=files)
    assert response.status_code == 400
    data = response.json()
    assert data["code"] == "INVALID_IMAGE"
