import io
import pytest
from PIL import Image
from app.utils.image import decode_image_bytes, InvalidImageException

def test_decode_image_bytes_valid():
    # Create 2000x1500 image
    img = Image.new("RGB", (2000, 1500), color="blue")
    buf = io.BytesIO()
    img.save(buf, format="JPEG")

    decoded = decode_image_bytes(buf.getvalue(), max_size=1024)
    assert decoded.mode == "RGB"
    # Max dimension should be capped at 1024 while preserving aspect ratio
    assert max(decoded.size) == 1024
    assert decoded.size == (1024, 768)

def test_decode_image_bytes_invalid():
    with pytest.raises(InvalidImageException):
        decode_image_bytes(b"invalid corrupt data")
