from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

# --- Error Schemas ---
class ErrorResponse(BaseModel):
    error: str = Field(..., description="Human-readable error description")
    code: str = Field(..., description="Machine-readable error code")


# --- Health Schemas ---
class HealthResponse(BaseModel):
    status: str = Field("ok", json_schema_extra={"example": "ok"})
    models_loaded: Dict[str, bool] = Field(
        ...,
        json_schema_extra={"example": {"caption": False, "detection": False, "ocr": False}}
    )
    device: str = Field("cpu", json_schema_extra={"example": "cpu"})
    use_blip2: bool = Field(False, json_schema_extra={"example": False})


# --- Captioning Schemas ---
class CaptionResponse(BaseModel):
    caption: str = Field(..., json_schema_extra={"example": "You are in a well-lit environment showing a room with a chair and a table."})
    confidence: Optional[float] = Field(None, json_schema_extra={"example": 0.92})
    objects: List["DetectedObject"] = Field(default_factory=list)


# --- Object Detection Schemas ---
class DetectedObject(BaseModel):
    label: str = Field(..., json_schema_extra={"example": "chair"})
    confidence: float = Field(..., json_schema_extra={"example": 0.88})
    bbox: List[int] = Field(..., json_schema_extra={"example": [100, 150, 300, 450]}, description="[xmin, ymin, xmax, ymax]")
    position: str = Field(..., json_schema_extra={"example": "left"}, description="Spatial position: left, center, right")
    distance_hint: str = Field(..., json_schema_extra={"example": "near"}, description="Estimated distance category: very close, near, far")
    distance_meters: Optional[float] = Field(None, json_schema_extra={"example": 1.4}, description="Approximate distance from the camera in meters")
    approaching: bool = Field(False, json_schema_extra={"example": False}, description="True when obstacle distance is shrinking across live stream frames")
    is_obstacle: bool = Field(True, json_schema_extra={"example": True}, description="Flag indicating if object is a potential obstacle")

class DetectObjectsResponse(BaseModel):
    objects: List[DetectedObject] = Field(default_factory=list)
    spoken_warning: Optional[str] = Field(None, json_schema_extra={"example": "Chair very close on your left."})
    safe_path: Optional[str] = Field(None, json_schema_extra={"example": "Path is clearer on your right."})


# --- OCR Schemas ---
class TextBlock(BaseModel):
    text: str = Field(..., json_schema_extra={"example": "EXIT"})
    confidence: float = Field(..., json_schema_extra={"example": 0.95})
    bbox: Any = Field(..., description="Bounding box polygon coordinates or [xmin, ymin, xmax, ymax]")

class ReadTextResponse(BaseModel):
    text: str = Field(..., json_schema_extra={"example": "EXIT DOOR"})
    blocks: List[TextBlock] = Field(default_factory=list)
    mode: str = Field("general", json_schema_extra={"example": "general"})
    summary: Optional[str] = Field(None, json_schema_extra={"example": "Detected currency: ₹500"})


# --- Combined Analysis Schemas ---
class AnalyzeResponse(BaseModel):
    caption: str = Field(..., json_schema_extra={"example": "A brightly lit hallway with an exit sign ahead."})
    confidence: Optional[float] = Field(None, json_schema_extra={"example": 0.90})
    objects: List[DetectedObject] = Field(default_factory=list)
    blocks: List[TextBlock] = Field(default_factory=list)
    spoken_summary: str = Field(
        ...,
        json_schema_extra={
            "example": "In front of you is a brightly lit hallway with an exit sign ahead. Detected chair on your center-left, nearby. Text reads: EXIT DOOR."
        }
    )
    safe_path: Optional[str] = Field(None, json_schema_extra={"example": "Path is clearer on your right."})


# --- Visual Q&A Schemas ---
class AskResponse(BaseModel):
    question: str = Field(..., json_schema_extra={"example": "Is the door open?"})
    answer: str = Field(..., json_schema_extra={"example": "Yes, the door straight ahead appears open."})
    lang: str = Field("en", json_schema_extra={"example": "en"})


# --- WhatsApp Family SOS Schemas ---
class SOSResponse(BaseModel):
    status: str = Field(..., json_schema_extra={"example": "ready"})
    channel: str = Field(..., json_schema_extra={"example": "whatsapp_link"})
    message: str = Field(..., description="Formatted alert message")
    whatsapp_url: str = Field(..., description="Direct wa.me WhatsApp URL")
    location_url: Optional[str] = Field(None, description="Google Maps location URL if GPS provided")
