import numpy as np
from unittest.mock import MagicMock
from app.services.reading import format_ocr_by_mode
from app.services.depth import depth_service
from app.services.vqa import vqa_service


def test_format_ocr_medicine_mode():
    blocks = [
        {"text": "PARACETAMOL 500 mg", "confidence": 0.95, "bbox": [[10, 10], [200, 10], [200, 30], [10, 30]]},
        {"text": "EXP 12/2027", "confidence": 0.93, "bbox": [[10, 40], [150, 40], [150, 60], [10, 60]]},
    ]
    text, summary = format_ocr_by_mode("", blocks, mode="medicine")
    assert "PARACETAMOL 500 mg" in text
    assert "500 mg" in summary
    assert "12/2027" in summary


def test_format_ocr_currency_mode():
    blocks = [
        {"text": "RESERVE BANK OF INDIA 500 RUPEES", "confidence": 0.96, "bbox": [[10, 10], [250, 10], [250, 40], [10, 40]]},
    ]
    _, summary = format_ocr_by_mode("", blocks, mode="currency")
    assert "500 Rupees" in summary


def test_read_text_modes_endpoint(client, sample_image_bytes):
    files = {"file": ("doc.jpg", sample_image_bytes, "image/jpeg")}
    response = client.post("/api/read-text?mode=document&lang=en", files=files)
    assert response.status_code == 200
    data = response.json()
    assert data["mode"] == "document"
    assert "summary" in data


def test_ask_endpoint_mocked_vqa(monkeypatch, client, sample_image_bytes):
    mock_answer = MagicMock(return_value="Yes, the door appears open.")
    monkeypatch.setattr(vqa_service, "answer_question", mock_answer)

    files = {"file": ("scene.jpg", sample_image_bytes, "image/jpeg")}
    data = {"question": "Is the door open?"}
    response = client.post("/api/ask?lang=en", files=files, data=data)
    assert response.status_code == 200
    res = response.json()
    assert res["question"] == "Is the door open?"
    assert res["answer"] == "Yes, the door appears open."
    mock_answer.assert_called_once()


def test_depth_zone_and_box_estimation():
    # Synthetic 100x100 normalized inverse-depth map: left is close (0.9), right is far (0.2)
    depth_map = np.full((100, 100), 0.2, dtype=np.float32)
    depth_map[30:80, 0:35] = 0.9

    zones = depth_service.analyze_depth_zones(depth_map)
    assert zones is not None
    assert zones["left"] < zones["right"]

    left_dist = depth_service.estimate_box_distance_meters(depth_map, [5, 35, 30, 75])
    right_dist = depth_service.estimate_box_distance_meters(depth_map, [70, 35, 95, 75])
    assert left_dist is not None and right_dist is not None
    assert left_dist < right_dist
