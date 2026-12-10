from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.config import settings
from app.core.logging import logger
from app.core.errors import (
    AppException,
    app_exception_handler,
    http_exception_handler,
    validation_exception_handler,
    unhandled_exception_handler,
)
from app.services.model_loader import model_container
from app.routers import health, caption, detect, ocr, analyze, websocket, tts, ask, sos

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager to handle startup model loading and shutdown cleanup.
    Models are loaded ONCE on application startup.
    """
    logger.info("Executing application startup lifespan...")
    await model_container.load_all()
    yield
    logger.info("Executing application shutdown lifespan...")
    await model_container.unload_all()

app = FastAPI(
    title=settings.APP_NAME,
    description="AI-powered scene description backend for visually impaired users.",
    version="0.1.0",
    debug=settings.DEBUG,
    lifespan=lifespan,
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Exception handlers for consistent error schema ({ "error": str, "code": str })
app.add_exception_handler(AppException, app_exception_handler)
app.add_exception_handler(StarletteHTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, unhandled_exception_handler)

# Include endpoint routers
app.include_router(health.router)
app.include_router(caption.router)
app.include_router(detect.router)
app.include_router(ocr.router)
app.include_router(analyze.router)
app.include_router(websocket.router)
app.include_router(tts.router)
app.include_router(ask.router)
app.include_router(sos.router)

@app.middleware("http")
async def disable_web_cache(request: Request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/app"):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate"
    return response

WEB_DIR = Path(__file__).resolve().parents[2] / "web"
if WEB_DIR.is_dir():
    app.mount("/app", StaticFiles(directory=str(WEB_DIR), html=True), name="web")

@app.get("/")
async def root():
    return {
        "message": f"Welcome to {settings.APP_NAME} API",
        "docs": "/docs",
        "health": "/health",
        "web_app": "/app/"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host=settings.HOST, port=settings.PORT, reload=True)
