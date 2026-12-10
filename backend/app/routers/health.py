from fastapi import APIRouter
from app.models.schemas import HealthResponse
from app.services.model_loader import model_container
from app.core.config import settings

router = APIRouter(tags=["Health"])

@router.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint returning server health and model load state."""
    return HealthResponse(
        status="ok",
        models_loaded=model_container.get_loaded_status(),
        device=settings.DEVICE,
        use_blip2=settings.USE_BLIP2
    )
