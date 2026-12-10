from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from app.core.logging import logger

class AppException(Exception):
    """Base exception for application errors."""
    def __init__(self, message: str, code: str = "INTERNAL_ERROR", status_code: int = 500):
        self.message = message
        self.code = code
        self.status_code = status_code
        super().__init__(message)

class InvalidImageException(AppException):
    """Raised when an uploaded file cannot be decoded as a valid image."""
    def __init__(self, message: str = "Invalid or unreadable image file."):
        super().__init__(message=message, code="INVALID_IMAGE", status_code=400)

class ModelNotLoadedException(AppException):
    """Raised when a requested model service is unavailable."""
    def __init__(self, message: str = "Requested model is not loaded."):
        super().__init__(message=message, code="MODEL_NOT_LOADED", status_code=530)

class ProcessingException(AppException):
    """Raised when inference processing fails."""
    def __init__(self, message: str = "Error during image processing."):
        super().__init__(message=message, code="PROCESSING_ERROR", status_code=500)

async def app_exception_handler(request: Request, exc: AppException):
    """Handler for custom AppException types."""
    logger.error(f"AppException on {request.url.path}: [{exc.code}] {exc.message}")
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.message, "code": exc.code},
    )

async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    """Handler for FastAPI standard HTTPExceptions."""
    logger.warning(f"HTTPException on {request.url.path}: [{exc.status_code}] {exc.detail}")
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": str(exc.detail), "code": f"HTTP_{exc.status_code}"},
    )

async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handler for request validation errors."""
    logger.warning(f"ValidationError on {request.url.path}: {exc.errors()}")
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"error": "Invalid request payload.", "code": "VALIDATION_ERROR"},
    )

async def unhandled_exception_handler(request: Request, exc: Exception):
    """Fallback handler for unhandled server exceptions."""
    logger.error(f"Unhandled Exception on {request.url.path}: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"error": "An unexpected server error occurred.", "code": "INTERNAL_SERVER_ERROR"},
    )
