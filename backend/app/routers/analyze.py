from fastapi import APIRouter, UploadFile, File, Query
from app.models.schemas import AnalyzeResponse, DetectedObject, TextBlock
from app.services.analysis import run_full_analysis
from app.utils.image import decode_upload_file
from app.core.logging import logger

router = APIRouter(prefix="/api", tags=["Full Scene Analysis"])

@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze_scene(
    file: UploadFile = File(...),
    lang: str = Query("en", description="Response language ('en' or 'hi')"),
):
    """
    POST /api/analyze
    Performs multi-modal scene understanding by combining BLIP captioning,
    YOLOv8 obstacle detection, Depth estimation, and EasyOCR text reading.
    """
    image = await decode_upload_file(file)
    logger.info(f"Executing combined scene analysis endpoint. Image size: {image.size}, lang={lang}")

    analysis = await run_full_analysis(image, lang=lang)

    # Map raw objects to Pydantic DetectedObject schemas
    mapped_objects = [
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
        for obj in analysis["objects"]
    ]

    # Map raw blocks to Pydantic TextBlock schemas
    mapped_blocks = [
        TextBlock(
            text=blk["text"],
            confidence=blk["confidence"],
            bbox=blk["bbox"]
        )
        for blk in analysis["blocks"]
    ]

    return AnalyzeResponse(
        caption=analysis["caption"],
        confidence=analysis["confidence"],
        objects=mapped_objects,
        blocks=mapped_blocks,
        spoken_summary=analysis["spoken_summary"],
        safe_path=analysis.get("safe_path"),
    )
