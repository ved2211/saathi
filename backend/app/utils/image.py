import io
from PIL import Image, ImageOps
from fastapi import UploadFile
from app.core.errors import InvalidImageException
from app.core.logging import logger
from app.core.config import settings

def decode_image_bytes(image_bytes: bytes, max_size: int = settings.MAX_IMAGE_SIZE) -> Image.Image:
    """
    Decodes raw image bytes into an RGB PIL Image, preserving EXIF orientation
    and resizing down to max_size while retaining aspect ratio.
    """
    if not image_bytes:
        raise InvalidImageException("Empty image payload received.")

    try:
        img = Image.open(io.BytesIO(image_bytes))
        img.verify()  # Verify integrity
        # Re-open after verify() because verify() mutates file pointer state
        img = Image.open(io.BytesIO(image_bytes))
        img = ImageOps.exif_transpose(img)
    except Exception as e:
        logger.error(f"Failed to decode image bytes: {str(e)}")
        raise InvalidImageException("Failed to decode image file. Format may be unsupported or file is corrupted.")

    # Convert to RGB mode (handles RGBA, Palette, Grayscale)
    if img.mode != "RGB":
        img = img.convert("RGB")

    # Resize down preserving aspect ratio if larger than max_size
    width, height = img.size
    if width > max_size or height > max_size:
        img.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
        logger.debug(f"Resized image from ({width}, {height}) to {img.size}")

    return img

async def decode_upload_file(file: UploadFile, max_size: int = settings.MAX_IMAGE_SIZE) -> Image.Image:
    """
    Reads an uploaded FastAPI file and decodes it as an RGB PIL Image.
    """
    try:
        contents = await file.read()
        return decode_image_bytes(contents, max_size=max_size)
    except InvalidImageException:
        raise
    except Exception as e:
        logger.error(f"Error reading upload file {file.filename}: {str(e)}")
        raise InvalidImageException(f"Could not read upload file {file.filename}.")
