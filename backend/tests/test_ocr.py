from unittest.mock import MagicMock
from app.services.ocr import ocr_service

def test_ocr_clean_text_blocks():
    raw_blocks = [
        {"text": "  CAUTION  ", "confidence": 0.95, "bbox": [[0,0],[10,0],[10,10],[0,10]]},
        {"text": ".", "confidence": 0.99, "bbox": [[0,0],[1,0],[1,1],[0,1]]}, # Non-alphanumeric single character noise
        {"text": "GARBAGE", "confidence": 0.15, "bbox": [[0,0],[5,0],[5,5],[0,5]]}, # Low confidence < 0.3
        {"text": "WET FLOOR", "confidence": 0.88, "bbox": [[0,0],[20,0],[20,10],[0,10]]}
    ]
    cleaned = ocr_service.clean_text_blocks(raw_blocks, min_conf=0.3)
    assert len(cleaned) == 2
    assert cleaned[0]["text"] == "CAUTION"
    assert cleaned[1]["text"] == "WET FLOOR"

def test_read_text_success(client, sample_image_bytes):
    files = {"file": ("test.jpg", sample_image_bytes, "image/jpeg")}
    response = client.post("/api/read-text", files=files)
    assert response.status_code == 200
    data = response.json()
    assert "text" in data
    assert "blocks" in data
    assert isinstance(data["blocks"], list)

def test_read_text_mocked_service(monkeypatch, client, sample_image_bytes):
    mock_read = MagicMock(return_value={
        "text": "SPEED LIMIT 50",
        "blocks": [
            {"text": "SPEED LIMIT 50", "confidence": 0.96, "bbox": [[0,0],[50,0],[50,20],[0,20]]}
        ]
    })
    monkeypatch.setattr(ocr_service, "read_text", mock_read)
    monkeypatch.setattr(ocr_service, "is_loaded", True)

    files = {"file": ("test.jpg", sample_image_bytes, "image/jpeg")}
    response = client.post("/api/read-text?min_conf=0.4", files=files)
    assert response.status_code == 200
    res = response.json()
    assert res["text"] == "SPEED LIMIT 50"
    assert len(res["blocks"]) == 1
    mock_read.assert_called_once()

def test_read_text_invalid_file(client, invalid_file_bytes):
    files = {"file": ("bad.png", invalid_file_bytes, "image/png")}
    response = client.post("/api/read-text", files=files)
    assert response.status_code == 400
    data = response.json()
    assert data["code"] == "INVALID_IMAGE"
