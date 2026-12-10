import io
import pytest
from PIL import Image
from fastapi.testclient import TestClient
from app.main import app

@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c

@pytest.fixture
def sample_image_bytes():
    """Generates a simple 100x100 RGB JPEG image in memory for testing upload endpoints."""
    img = Image.new("RGB", (100, 100), color="red")
    buffer = io.BytesIO()
    img.save(buffer, format="JPEG")
    return buffer.getvalue()

@pytest.fixture
def invalid_file_bytes():
    """Generates non-image invalid bytes for testing error handling."""
    return b"This is not a valid image file content."
