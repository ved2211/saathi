import time
from typing import Optional, Tuple
from PIL import Image
from app.core.config import settings
from app.core.logging import logger
from app.core.errors import ProcessingException, ModelNotLoadedException

class CaptionerService:
    """
    BLIP-2 / BLIP-base image captioning service.
    Loads model once at startup and performs conditional/unconditional captioning.
    Uses lazy loading for heavy dependencies (transformers / torch).
    """

    def __init__(self):
        self.processor = None
        self.model = None
        self.device = settings.DEVICE
        self.use_blip2 = settings.USE_BLIP2 and (self.device == "cuda")
        self.model_name = (
            settings.BLIP2_MODEL_NAME if self.use_blip2 else settings.BLIP_MODEL_NAME
        )
        self.is_loaded = False

    def load_model(self):
        """Loads processor and weights ONCE onto configured compute device."""
        logger.info(
            f"Loading captioning model '{self.model_name}' on device '{self.device}' (USE_BLIP2={self.use_blip2})..."
        )
        start_time = time.time()
        try:
            import torch
            from transformers import (
                BlipProcessor,
                BlipForConditionalGeneration,
                Blip2Processor,
                Blip2ForConditionalGeneration,
            )

            if self.use_blip2:
                self.processor = Blip2Processor.from_pretrained(self.model_name)
                torch_dtype = torch.float16 if self.device == "cuda" else torch.float32
                self.model = Blip2ForConditionalGeneration.from_pretrained(
                    self.model_name, torch_dtype=torch_dtype
                ).to(self.device)
            else:
                self.processor = BlipProcessor.from_pretrained(self.model_name)
                self.model = BlipForConditionalGeneration.from_pretrained(
                    self.model_name
                ).to(self.device)

            self.model.eval()
            self.is_loaded = True
            elapsed = time.time() - start_time
            logger.info(
                f"Captioning model '{self.model_name}' loaded successfully in {elapsed:.2f}s."
            )

            # Perform warm-up pass
            self._warmup()

        except ImportError as ie:
            logger.warning(f"Transformers or PyTorch not installed yet: {str(ie)}")
            self.is_loaded = False
        except Exception as e:
            logger.error(f"Failed to load captioning model '{self.model_name}': {str(e)}")
            self.is_loaded = False
            raise ModelNotLoadedException(
                f"Could not load captioning model '{self.model_name}': {str(e)}"
            )

    def _warmup(self):
        """Executes dummy forward pass to warm up PyTorch CUDA/CPU caches."""
        try:
            dummy_img = Image.new("RGB", (224, 224), color="gray")
            self.generate_caption(dummy_img, prompt="a photo of")
            logger.info("Captioner warm-up pass complete.")
        except Exception as e:
            logger.warning(f"Captioner warm-up pass emitted warning: {str(e)}")

    def generate_caption(
        self, image: Image.Image, prompt: Optional[str] = None
    ) -> Tuple[str, Optional[float]]:
        """
        Generates a natural language description for the provided PIL image.
        Supports optional prompt conditioning (e.g. 'a photo of').
        Returns tuple of (caption_text, confidence_score).
        """
        if not self.is_loaded or self.model is None or self.processor is None:
            raise ModelNotLoadedException("Captioner model is not loaded.")

        start_time = time.time()
        try:
            import torch

            if prompt:
                inputs = self.processor(images=image, text=prompt, return_tensors="pt").to(
                    self.device
                )
            else:
                inputs = self.processor(images=image, return_tensors="pt").to(self.device)

            with torch.no_grad():
                output_ids = self.model.generate(
                    **inputs,
                    num_beams=3,
                    no_repeat_ngram_size=3,
                    repetition_penalty=1.35,
                    min_new_tokens=8,
                    max_new_tokens=60,
                )

            caption_text = self.processor.decode(
                output_ids[0], skip_special_tokens=True
            ).strip()

            inference_ms = (time.time() - start_time) * 1000
            logger.info(
                f"Caption generated in {inference_ms:.1f}ms: '{caption_text}'"
            )

            return caption_text, None

        except ModelNotLoadedException:
            raise
        except Exception as e:
            logger.error(f"Inference error during caption generation: {str(e)}")
            raise ProcessingException(f"Failed to generate caption: {str(e)}")

captioner_service = CaptionerService()
