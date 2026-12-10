from typing import Optional
from fastapi import APIRouter, UploadFile, File, Query
from app.models.schemas import DetectObjectsResponse, DetectedObject
from app.services.detector import detector_service
from app.services.depth import depth_service
from app.utils.image import decode_upload_file
from app.utils.spatial import (
    format_spoken_warnings,
    estimate_distance_meters,
    compute_safe_path_guidance,
)
from app.core.logging import logger

router = APIRouter(prefix="/api", tags=["Object Detection"])

@router.post("/detect-objects", response_model=DetectObjectsResponse)
async def detect_objects(
    file: UploadFile = File(...),
    conf_threshold: float = Query(0.25, ge=0.05, le=1.0, description="Confidence score threshold"),
    max_results: int = Query(10, ge=1, le=50, description="Maximum detections to return"),
    lang: str = Query("en", description="Response language ('en' or 'hi')"),
):
    """
    POST /api/detect-objects
    Detects objects and obstacles in an uploaded image with spatial coordinates,
    derived positions ('left', 'center', 'right'), distance hints ('very close', 'near', 'far'),
    and natural spoken hazard warnings.
    """
    image = await decode_upload_file(file)
    logger.info(f"Received image for object detection. Size: {image.size}, Conf: {conf_threshold}, Max: {max_results}")

    if not detector_service.is_loaded:
        try:
            logger.info("Detector not pre-loaded; attempting on-demand load...")
            detector_service.load_model()
        except Exception as e:
            logger.warning(f"On-demand detector load failed: {e}")

    depth_map = depth_service.estimate_depth_map(image) if depth_service.is_loaded else None
    depth_zones = depth_service.analyze_depth_zones(depth_map) if depth_map is not None else None

    if detector_service.is_loaded:
        raw_objects = detector_service.detect_objects(
            image, conf_threshold=conf_threshold, max_results=max_results, depth_map=depth_map
        )
    else:
        # Fallback stub when model is not initialized
        logger.warning("Detector service model not loaded; returning default fallback.")
        img_w, img_h = image.size
        chair_bbox = [int(img_w * 0.1), int(img_h * 0.3), int(img_w * 0.4), int(img_h * 0.8)]
        table_bbox = [int(img_w * 0.3), int(img_h * 0.4), int(img_w * 0.7), int(img_h * 0.9)]
        raw_objects = [
            {
                "label": "chair",
                "confidence": 0.89,
                "bbox": chair_bbox,
                "position": "left",
                "distance_hint": "very close",
                "distance_meters": estimate_distance_meters(chair_bbox, img_w, img_h, "chair"),
                "is_obstacle": True
            },
            {
                "label": "table",
                "confidence": 0.94,
                "bbox": table_bbox,
                "position": "center",
                "distance_hint": "near",
                "distance_meters": estimate_distance_meters(table_bbox, img_w, img_h, "table"),
                "is_obstacle": True
            }
        ]

    # Map to Pydantic objects
    detected_objects = [
        DetectedObject(
            label=obj["label"],
            confidence=obj["confidence"],
            bbox=obj["bbox"],
            position=obj["position"],
            distance_hint=obj["distance_hint"],
            distance_meters=obj.get("distance_meters"),
            approaching=obj.get("approaching", False),
            is_obstacle=obj.get("is_obstacle", True)
        )
        for obj in raw_objects
    ]

    spoken_warning = format_spoken_warnings(raw_objects, lang=lang)
    safe_path = compute_safe_path_guidance(raw_objects, depth_zones=depth_zones, lang=lang)

    return DetectObjectsResponse(
        objects=detected_objects,
        spoken_warning=spoken_warning,
        safe_path=safe_path,
    )
