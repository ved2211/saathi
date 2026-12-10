import os
from typing import Dict, Any
from app.core.logging import logger
from app.core.config import settings
from app.services.captioner import captioner_service
from app.services.detector import detector_service
from app.services.ocr import ocr_service
from app.services.depth import depth_service
from app.services.vqa import vqa_service

class ModelContainer:
    """
    Singleton container managing application lifespan model instances.
    Ensures BLIP, YOLOv8, EasyOCR, and Depth models load ONCE at startup.
    """
    def __init__(self):
        self.captioner = captioner_service
        self.detector = detector_service
        self.ocr = ocr_service
        self.depth = depth_service
        self.vqa = vqa_service

    async def load_all(self):
        """Startup hook: loads models once into memory unless testing bypass is active."""
        if os.getenv("SKIP_MODEL_LOAD", "false").lower() == "true":
            logger.info("SKIP_MODEL_LOAD is active. Skipping heavy model load for unit testing.")
            return

        logger.info(f"Initializing model container on device: {settings.DEVICE}")
        
        # 1. Load Captioner (BLIP / BLIP-2)
        try:
            self.captioner.load_model()
        except Exception as e:
            logger.warning(f"Captioner model load deferred or failed: {str(e)}")

        # 2. Load Detector (YOLOv8)
        try:
            self.detector.load_model()
        except Exception as e:
            logger.warning(f"Detector model load deferred or failed: {str(e)}")

        # 3. Load OCR (EasyOCR / Pytesseract)
        try:
            self.ocr.load_model()
        except Exception as e:
            logger.warning(f"OCR service load deferred or failed: {str(e)}")

        # 4. Load Depth Estimation (Depth Anything V2 Small)
        try:
            self.depth.load_model()
        except Exception as e:
            logger.warning(f"Depth model load deferred or failed: {str(e)}")

    async def unload_all(self):
        """Shutdown hook: releases model memory."""
        logger.info("Unloading models from memory.")
        self.captioner.model = None
        self.captioner.processor = None
        self.captioner.is_loaded = False

        self.detector.model = None
        self.detector.is_loaded = False

        self.ocr.reader = None
        self.ocr.is_loaded = False

        self.depth.model = None
        self.depth.processor = None
        self.depth.is_loaded = False

        self.vqa.model = None
        self.vqa.processor = None
        self.vqa.is_loaded = False

    def get_loaded_status(self) -> Dict[str, bool]:
        """Returns loaded status dictionary for /health endpoint."""
        return {
            "caption": self.captioner.is_loaded,
            "detection": self.detector.is_loaded,
            "ocr": self.ocr.is_loaded,
            "depth": self.depth.is_loaded,
            "vqa": self.vqa.is_loaded,
        }

model_container = ModelContainer()
