from pydantic_settings import BaseSettings, SettingsConfigDict
import torch
from typing import Literal

class Settings(BaseSettings):
    """Application and ML configuration settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    APP_NAME: str = "Saathi-Backend"
    APP_ENV: str = "development"
    DEBUG: bool = True
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Model configuration
    USE_BLIP2: bool = False
    BLIP_MODEL_NAME: str = "Salesforce/blip-image-captioning-base"
    BLIP2_MODEL_NAME: str = "Salesforce/blip2-opt-2.7b"
    VQA_MODEL_NAME: str = "Salesforce/blip-vqa-base"
    YOLO_MODEL_NAME: str = "yolov8n.pt"
    ENABLE_DEPTH_MODEL: bool = False
    DEPTH_MODEL_NAME: str = "depth-anything/Depth-Anything-V2-Small-hf"

    # Inference settings
    DEVICE: str = "cuda" if torch.cuda.is_available() else "cpu"
    MAX_IMAGE_SIZE: int = 1024

    # Optional automated WhatsApp SOS delivery (falls back to wa.me link if unset)
    TWILIO_ACCOUNT_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    TWILIO_WHATSAPP_FROM: str = ""
    CALLMEBOT_API_KEY: str = ""

    @property
    def active_caption_model(self) -> str:
        """Returns the active model path/name depending on USE_BLIP2 flag."""
        return self.BLIP2_MODEL_NAME if self.USE_BLIP2 else self.BLIP_MODEL_NAME

settings = Settings()
