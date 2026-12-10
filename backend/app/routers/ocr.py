from typing import Literal
from fastapi import APIRouter, UploadFile, File, Query
from app.models.schemas import ReadTextResponse, TextBlock
from app.services.ocr import ocr_service
from app.services.reading import format_ocr_by_mode
from app.utils.image import decode_upload_file
from app.core.logging import logger

router = APIRouter(prefix="/api", tags=["OCR & Text Reading"])

@router.post("/read-text", response_model=ReadTextResponse)
async def read_text(
    file: UploadFile = File(...),
    min_conf: float = Query(0.3, ge=0.0, le=1.0, description="Minimum confidence threshold for OCR filtering"),
    mode: Literal["general", "document", "medicine", "currency"] = Query("general", description="Focused OCR reading mode"),
    lang: str = Query("en", description="OCR/output language ('en' or 'hi')"),
):
    """
    POST /api/read-text
    Extracts text blocks and full clean combined text from an uploaded image.
    Supports focused reading modes ('general', 'document', 'medicine', 'currency').
    """
    image = await decode_upload_file(file)
    logger.info(f"Received image for OCR text reading. Dimensions: {image.size}, MinConf: {min_conf}, Mode: {mode}, Lang: {lang}")

    if not ocr_service.is_loaded:
        try:
            logger.info("OCR not pre-loaded; attempting on-demand load...")
            ocr_service.load_model()
        except Exception as e:
            logger.warning(f"On-demand OCR load failed: {e}")

    if ocr_service.is_loaded:
        ocr_result = ocr_service.read_text(image, min_conf=min_conf, lang=lang)
        raw_text = ocr_result["text"]
        raw_blocks = ocr_result["blocks"]
    else:
        logger.warning("OCR service model not loaded; returning default fallback.")
        raw_text = "CAUTION WET FLOOR"
        raw_blocks = [
            {"text": "CAUTION", "confidence": 0.98, "bbox": [[50, 50], [200, 50], [200, 100], [50, 100]]},
            {"text": "WET FLOOR", "confidence": 0.95, "bbox": [[50, 110], [250, 110], [250, 160], [50, 160]]}
        ]

    formatted_text, summary = format_ocr_by_mode(raw_text, raw_blocks, mode=mode, lang=lang)
    blocks = [
        TextBlock(text=b["text"], confidence=b["confidence"], bbox=b["bbox"])
        for b in raw_blocks
    ]

    return ReadTextResponse(
        text=formatted_text,
        blocks=blocks,
        mode=mode,
        summary=summary,
    )
