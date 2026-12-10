import time
from typing import Dict, Any, List
import numpy as np
from PIL import Image
from app.core.config import settings
from app.core.logging import logger
from app.core.errors import ProcessingException, ModelNotLoadedException

class OCRService:
    """
    Optical Character Recognition (OCR) Service.
    Uses EasyOCR as primary reader with pytesseract fallback.
    Performs noise filtering on low-confidence or garbage text fragments.
    """

    def __init__(self):
        self.reader = None
        self.hi_reader = None
        self.use_easyocr = True
        self.device = settings.DEVICE
        self.is_loaded = False

    def load_model(self):
        """Loads EasyOCR reader ONCE into memory, falling back to pytesseract if unavailable."""
        logger.info("Initializing OCR service...")
        start_time = time.time()
        try:
            import easyocr

            use_gpu = self.device == "cuda"
            self.reader = easyocr.Reader(["en"], gpu=use_gpu)
            self.use_easyocr = True
            self.is_loaded = True
            elapsed = time.time() - start_time
            logger.info(
                f"EasyOCR reader loaded successfully in {elapsed:.2f}s (gpu={use_gpu})."
            )
            self._warmup()

        except ImportError as ie:
            logger.warning(
                f"EasyOCR library not installed ({str(ie)}). Falling back to pytesseract."
            )
            self.use_easyocr = False
            self.is_loaded = True
        except Exception as e:
            logger.warning(
                f"EasyOCR initialization failed ({str(e)}). Falling back to pytesseract."
            )
            self.use_easyocr = False
            self.is_loaded = True

    def _warmup(self):
        """Runs dummy OCR call on blank image."""
        try:
            dummy_img = Image.new("RGB", (128, 64), color="white")
            self.read_text(dummy_img)
            logger.info("OCR service warm-up pass complete.")
        except Exception as e:
            logger.warning(f"OCR warm-up pass emitted warning: {str(e)}")

    def clean_text_blocks(
        self, raw_blocks: List[Dict[str, Any]], min_conf: float = 0.3
    ) -> List[Dict[str, Any]]:
        """
        Cleans OCR noise by filtering low-confidence tokens (< min_conf),
        empty strings, and non-alphanumeric single-character noise.
        """
        cleaned = []
        for b in raw_blocks:
            text = b.get("text", "").strip()
            conf = float(b.get("confidence", 0.0))

            if conf < min_conf:
                continue
            if not text or len(text) == 0:
                continue
            if len(text) == 1 and not text.isalnum():
                continue

            cleaned.append(
                {
                    "text": text,
                    "confidence": round(conf, 3),
                    "bbox": b.get("bbox", []),
                }
            )
        return cleaned

    def read_text(
        self, image: Image.Image, min_conf: float = 0.3, lang: str = "en"
    ) -> Dict[str, Any]:
        """
        Extracts text from PIL image, returns combined full text string and structured blocks.
        Supports English ('en') and Hindi+English ('hi') EasyOCR readers.
        """
        if not self.is_loaded:
            raise ModelNotLoadedException("OCR service is not loaded.")

        start_time = time.time()
        raw_blocks: List[Dict[str, Any]] = []
        active_reader = self.reader

        if lang == "hi" and self.use_easyocr:
            if self.hi_reader is None:
                try:
                    import easyocr
                    self.hi_reader = easyocr.Reader(["en", "hi"], gpu=(self.device == "cuda"))
                except Exception as e:
                    logger.warning(f"Hindi EasyOCR reader load failed ({e}); using English reader.")
            if self.hi_reader is not None:
                active_reader = self.hi_reader

        if self.use_easyocr and active_reader is not None:
            try:
                img_np = np.array(image)
                results = active_reader.readtext(img_np)
                for bbox, text, conf in results:
                    native_bbox = [[int(pt[0]), int(pt[1])] for pt in bbox]
                    raw_blocks.append(
                        {
                            "text": str(text),
                            "confidence": float(conf),
                            "bbox": native_bbox,
                        }
                    )
            except Exception as e:
                logger.warning(
                    f"EasyOCR detection error ({str(e)}). Falling back to pytesseract."
                )
                raw_blocks = self._read_with_pytesseract(image)
        else:
            raw_blocks = self._read_with_pytesseract(image)

        cleaned_blocks = self.clean_text_blocks(raw_blocks, min_conf=min_conf)
        combined_text = " ".join([b["text"] for b in cleaned_blocks]).strip()

        inference_ms = (time.time() - start_time) * 1000
        logger.info(
            f"OCR extracted {len(cleaned_blocks)} clean text blocks in {inference_ms:.1f}ms."
        )

        return {"text": combined_text, "blocks": cleaned_blocks}

    def _read_with_pytesseract(self, image: Image.Image) -> List[Dict[str, Any]]:
        """Fallback engine using pytesseract."""
        try:
            import pytesseract

            data = pytesseract.image_to_data(
                image, output_type=pytesseract.Output.DICT
            )
            blocks = []
            n_boxes = len(data.get("text", []))
            for i in range(n_boxes):
                text = str(data["text"][i]).strip()
                conf_val = data["conf"][i]
                try:
                    conf = float(conf_val) / 100.0
                except (ValueError, TypeError):
                    conf = 0.0

                if conf > 0 and text:
                    x, y, w, h = (
                        data["left"][i],
                        data["top"][i],
                        data["width"][i],
                        data["height"][i],
                    )
                    bbox = [[x, y], [x + w, y], [x + w, y + h], [x, y + h]]
                    blocks.append({"text": text, "confidence": conf, "bbox": bbox})
            return blocks
        except Exception as e:
            logger.error(f"Pytesseract OCR fallback failed: {str(e)}")
            return []

ocr_service = OCRService()
