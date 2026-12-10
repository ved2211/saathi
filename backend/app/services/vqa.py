import time
from typing import Dict, Any, List, Optional
from PIL import Image
from app.core.config import settings
from app.core.logging import logger


class VQAService:
    """
    Visual Question Answering service using BLIP-VQA (Salesforce/blip-vqa-base).
    Lazy-loads on first /api/ask request to keep startup fast, and falls back
    gracefully to spatial + OCR context if weights are unavailable offline.
    """

    def __init__(self):
        self.processor = None
        self.model = None
        self.model_name = settings.VQA_MODEL_NAME
        self.device = settings.DEVICE
        self.is_loaded = False
        self._load_attempted = False

    def load_model(self):
        """Loads BLIP-VQA model weights once."""
        if self.is_loaded:
            return
        self._load_attempted = True
        logger.info(f"Loading VQA model '{self.model_name}' on device '{self.device}'...")
        start_time = time.time()
        try:
            from transformers import BlipProcessor, BlipForQuestionAnswering

            self.processor = BlipProcessor.from_pretrained(self.model_name)
            self.model = BlipForQuestionAnswering.from_pretrained(self.model_name).to(self.device)
            self.model.eval()
            self.is_loaded = True
            elapsed = time.time() - start_time
            logger.info(f"VQA model '{self.model_name}' loaded successfully in {elapsed:.2f}s.")
        except Exception as e:
            logger.warning(f"VQA model unavailable ({str(e)}). Will use scene/object context fallback.")
            self.is_loaded = False

    def answer_question(
        self,
        image: Image.Image,
        question: str,
        objects: Optional[List[Dict[str, Any]]] = None,
        ocr_text: str = "",
        caption: str = "",
    ) -> str:
        """
        Answers a visual question about the image, enriching with spatial distance
        or OCR text when relevant.
        """
        clean_q = (question or "").strip()
        if not clean_q:
            return "Please ask a question about what is in front of you."

        q_lower = clean_q.lower()
        objects = objects or []

        # Lazy-load VQA model on first ask if not yet attempted
        if not self.is_loaded and not self._load_attempted:
            self.load_model()

        vqa_answer = ""
        if self.is_loaded and self.model is not None and self.processor is not None:
            try:
                import torch

                inputs = self.processor(images=image, text=clean_q, return_tensors="pt").to(self.device)
                with torch.no_grad():
                    out_ids = self.model.generate(**inputs, max_new_tokens=30)
                vqa_answer = self.processor.decode(out_ids[0], skip_special_tokens=True).strip()
            except Exception as e:
                logger.warning(f"BLIP-VQA inference error: {e}")

        # Enrich with grounded OCR when asking about text/signs/labels
        if any(kw in q_lower for kw in ("read", "say", "text", "sign", "written", "label", "expiry", "price")):
            if ocr_text and ocr_text.strip():
                return f"The visible text says: {ocr_text.strip()}."
            if vqa_answer:
                return f"It looks like {vqa_answer}, though no clear text could be read."
            return "I could not detect any readable text in the current view."

        # Enrich with spatial distance when asking where/how far/obstacle/clear
        if any(kw in q_lower for kw in ("how far", "distance", "where", "obstacle", "path", "clear", "left", "right")):
            if objects:
                closest = min(
                    objects,
                    key=lambda o: o.get("distance_meters") if isinstance(o.get("distance_meters"), (int, float)) else 99.0,
                )
                lbl = closest.get("label", "object")
                pos = closest.get("position", "center")
                pos_str = "straight ahead" if pos == "center" else f"on your {pos}"
                dist_m = closest.get("distance_meters")
                dist_str = f", about {dist_m:.1f} meters away" if isinstance(dist_m, (int, float)) else ""
                base = f"{vqa_answer}. " if vqa_answer else ""
                return f"{base}The closest object is a {lbl} {pos_str}{dist_str}.".strip()

        if vqa_answer:
            # Make short VQA tokens sound natural
            if vqa_answer.lower() in {"yes", "no"}:
                return f"{vqa_answer.capitalize()}."
            if len(vqa_answer.split()) <= 3:
                return f"It appears to be {vqa_answer}."
            return vqa_answer[0].upper() + vqa_answer[1:] + ("." if not vqa_answer.endswith(".") else "")

        # Grounded fallback when VQA weights are offline/unavailable
        if caption:
            return caption
        if objects:
            labels = ", ".join(sorted({o.get("label", "object") for o in objects}))
            return f"I can see {labels} in front of you."
        return "I am unable to answer that right now; try Describe Scene or Detect Obstacles."


vqa_service = VQAService()
