from fastapi import APIRouter, UploadFile, File, Form, Query
from app.models.schemas import AskResponse
from app.services.vqa import vqa_service
from app.services.detector import detector_service
from app.services.ocr import ocr_service
from app.services.depth import depth_service
from app.services.translator import translate_text_to_hindi
from app.utils.image import decode_upload_file
from app.core.logging import logger

router = APIRouter(prefix="/api", tags=["Visual Question Answering"])


@router.post("/ask", response_model=AskResponse)
async def ask_about_scene(
    file: UploadFile = File(...),
    question: str = Form(..., min_length=1, max_length=300, description="User question about the scene"),
    lang: str = Query("en", description="Response language ('en' or 'hi')"),
):
    """
    POST /api/ask
    Answers a natural-language question about the uploaded webcam scene
    using BLIP-VQA enriched with spatial object distances and OCR text.
    """
    image = await decode_upload_file(file)
    logger.info(f"Visual Q&A request: '{question}' (lang={lang}, size={image.size})")

    objects = []
    if detector_service.is_loaded:
        try:
            depth_map = depth_service.estimate_depth_map(image) if depth_service.is_loaded else None
            objects = detector_service.detect_objects(image, conf_threshold=0.25, max_results=10, depth_map=depth_map)
        except Exception as e:
            logger.warning(f"VQA object context skipped: {e}")

    ocr_text = ""
    if ocr_service.is_loaded and any(
        kw in question.lower() for kw in ("read", "say", "text", "sign", "written", "label", "expiry", "price")
    ):
        try:
            ocr_res = ocr_service.read_text(image, lang=lang)
            ocr_text = ocr_res.get("text", "")
        except Exception as e:
            logger.warning(f"VQA OCR context skipped: {e}")

    answer = vqa_service.answer_question(
        image=image,
        question=question,
        objects=objects,
        ocr_text=ocr_text,
    )
    if lang == "hi":
        answer = await translate_text_to_hindi(answer)

    return AskResponse(question=question.strip(), answer=answer, lang=lang)
