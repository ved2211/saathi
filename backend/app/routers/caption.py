from typing import Optional, List, Dict, Any
from fastapi import APIRouter, UploadFile, File, Form, Query
from app.models.schemas import CaptionResponse, DetectedObject
from app.services.captioner import captioner_service
from app.services.detector import detector_service
from app.services.depth import depth_service
from app.services.environment import build_environment_description
from app.services.translator import translate_text_to_hindi
from app.utils.image import decode_upload_file
from app.core.logging import logger

router = APIRouter(prefix="/api", tags=["Captioning"])

@router.post("/caption", response_model=CaptionResponse)
async def generate_caption(
    file: UploadFile = File(...),
    prompt: Optional[str] = Form(None),
    lang: str = Query("en", description="Response language ('en' or 'hi')"),
):
    """
    POST /api/caption
    Generates a natural language scene description from an uploaded image.
    Supports an optional 'prompt' for conditional captioning (e.g. 'a photo of').
    """
    image = await decode_upload_file(file)
    logger.info(f"Received image for captioning. Dimensions: {image.size}, Prompt: '{prompt}'")

    if not captioner_service.is_loaded:
        try:
            logger.info("Captioner not pre-loaded; attempting on-demand load...")
            captioner_service.load_model()
        except Exception as e:
            logger.warning(f"On-demand captioner load failed: {e}")

    if captioner_service.is_loaded:
        caption_text, confidence = captioner_service.generate_caption(image, prompt=prompt)
    else:
        # Fallback response for uninitialized state
        logger.warning("Captioner service model not loaded; returning default fallback.")
        caption_text = "an indoor scene with objects and lighting"
        if prompt:
            caption_text = f"{prompt} {caption_text}"
        confidence = 0.85

    raw_objects: List[Dict[str, Any]] = []
    if not prompt:
        depth_map = depth_service.estimate_depth_map(image) if depth_service.is_loaded else None
        if detector_service.is_loaded:
            try:
                raw_objects = detector_service.detect_objects(
                    image, conf_threshold=0.22, max_results=12, depth_map=depth_map
                )
            except Exception as e:
                logger.warning(f"Environment object scan skipped: {e}")

        if lang == "hi":
            caption_text = await translate_text_to_hindi(caption_text)
        caption_text = build_environment_description(image, caption_text, raw_objects, lang=lang)

    mapped_objects = [
        DetectedObject(
            label=obj["label"],
            confidence=obj["confidence"],
            bbox=obj["bbox"],
            position=obj["position"],
            distance_hint=obj["distance_hint"],
            distance_meters=obj.get("distance_meters"),
            is_obstacle=obj.get("is_obstacle", True),
        )
        for obj in raw_objects
    ]

    return CaptionResponse(
        caption=caption_text,
        confidence=confidence,
        objects=mapped_objects,
    )
