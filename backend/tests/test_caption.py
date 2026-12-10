from unittest.mock import MagicMock
from app.services.captioner import captioner_service

def test_caption_success_without_prompt(client, sample_image_bytes):
    files = {"file": ("test.jpg", sample_image_bytes, "image/jpeg")}
    response = client.post("/api/caption", files=files)
    assert response.status_code == 200
    data = response.json()
    assert "caption" in data
    assert isinstance(data["caption"], str)
    assert len(data["caption"]) > 0

def test_caption_with_optional_prompt(client, sample_image_bytes):
    files = {"file": ("test.jpg", sample_image_bytes, "image/jpeg")}
    data = {"prompt": "a photo of"}
    response = client.post("/api/caption", files=files, data=data)
    assert response.status_code == 200
    res = response.json()
    assert "caption" in res
    assert isinstance(res["caption"], str)

def test_caption_service_mocked_inference(monkeypatch, client, sample_image_bytes):
    # Mock captioner service generate_caption
    mock_generate = MagicMock(return_value=("a cat sitting on a chair", 0.95))
    monkeypatch.setattr(captioner_service, "generate_caption", mock_generate)
    monkeypatch.setattr(captioner_service, "is_loaded", True)

    files = {"file": ("test.jpg", sample_image_bytes, "image/jpeg")}
    data = {"prompt": "a photo of"}
    response = client.post("/api/caption", files=files, data=data)
    assert response.status_code == 200
    res = response.json()
    assert res["caption"] == "a cat sitting on a chair"
    assert res["confidence"] == 0.95
    mock_generate.assert_called_once()

def test_caption_invalid_image_error(client, invalid_file_bytes):
    files = {"file": ("corrupt.txt", invalid_file_bytes, "text/plain")}
    response = client.post("/api/caption", files=files)
    assert response.status_code == 400
    data = response.json()
    assert "error" in data
    assert data["code"] == "INVALID_IMAGE"


def test_environment_description_helpers():
    from PIL import Image
    from app.services.environment import describe_lighting, build_environment_description

    bright_img = Image.new("RGB", (200, 200), color=(240, 240, 240))
    dark_img = Image.new("RGB", (200, 200), color=(20, 20, 20))
    assert describe_lighting(bright_img) == "brightly lit"
    assert describe_lighting(dark_img) == "dimly lit"

    desc = build_environment_description(
        bright_img,
        "A living room with a sofa",
        [
            {"label": "chair", "position": "left", "distance_meters": 1.4},
            {"label": "table", "position": "center", "distance_meters": 2.0},
        ],
    )
    assert "brightly lit environment" in desc
    assert "on your left, there is a chair about 1.4 meters away" in desc
    assert "straight ahead, there is a table about 2.0 meters away" in desc
