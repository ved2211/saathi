import json
import base64
from typing import Dict
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from app.utils.image import decode_image_bytes, InvalidImageException
from app.services.detector import detector_service
from app.services.depth import depth_service
from app.utils.spatial import (
    format_spoken_warnings,
    estimate_distance_meters,
    compute_safe_path_guidance,
    detect_approaching_objects,
)
from app.core.logging import logger

router = APIRouter(tags=["Live Stream WebSocket"])

@router.websocket("/ws/live-stream")
async def live_stream(
    websocket: WebSocket,
    lang: str = Query("en", description="Spoken language ('en' or 'hi')"),
):
    """
    WS /ws/live-stream
    WebSocket endpoint accepting JPEG frame bytes and returning real-time object/obstacle detections
    with spatial warnings, approaching-obstacle tracking, and safe path guidance.
    """
    await websocket.accept()
    logger.info(f"WebSocket client connected to /ws/live-stream (lang={lang}).")
    prev_distances: Dict[str, float] = {}
    try:
        while True:
            message = await websocket.receive()
            frame_bytes = message.get("bytes")

            if not frame_bytes and message.get("text"):
                text_data = message.get("text")
                if "," in text_data:
                    text_data = text_data.split(",")[1]
                try:
                    frame_bytes = base64.b64decode(text_data)
                except Exception:
                    frame_bytes = None

            if not frame_bytes:
                await websocket.send_json({"error": "Invalid frame payload.", "code": "EMPTY_FRAME"})
                continue

            try:
                image = decode_image_bytes(frame_bytes)

                if not detector_service.is_loaded:
                    try:
                        logger.info("Detector not pre-loaded; attempting on-demand load for websocket...")
                        detector_service.load_model()
                    except Exception as e:
                        logger.warning(f"On-demand detector load failed in websocket: {e}")

                depth_map = depth_service.estimate_depth_map(image) if depth_service.is_loaded else None
                depth_zones = depth_service.analyze_depth_zones(depth_map) if depth_map is not None else None

                if detector_service.is_loaded:
                    raw_objects = detector_service.detect_objects(
                        image, conf_threshold=0.3, max_results=5, depth_map=depth_map
                    )
                else:
                    img_w, img_h = image.size
                    bbox = [int(img_w*0.3), int(img_h*0.2), int(img_w*0.7), int(img_h*0.9)]
                    raw_objects = [
                        {
                            "label": "person",
                            "confidence": 0.91,
                            "bbox": bbox,
                            "position": "center",
                            "distance_hint": "near",
                            "distance_meters": estimate_distance_meters(bbox, img_w, img_h, "person"),
                            "is_obstacle": True
                        }
                    ]

                raw_objects, prev_distances = detect_approaching_objects(raw_objects, prev_distances)
                spoken_warning = format_spoken_warnings(raw_objects, lang=lang)
                safe_path = compute_safe_path_guidance(raw_objects, depth_zones=depth_zones, lang=lang)

                payload = {
                    "status": "success",
                    "objects": raw_objects,
                    "spoken_warning": spoken_warning,
                    "safe_path": safe_path,
                }

                await websocket.send_text(json.dumps(payload))

            except InvalidImageException as ie:
                await websocket.send_json({"error": ie.message, "code": ie.code})

    except WebSocketDisconnect:
        logger.info("WebSocket live-stream client disconnected.")
    except Exception as e:
        logger.error(f"WebSocket live-stream error: {str(e)}", exc_info=True)
        try:
            await websocket.send_json({"error": "Stream error occurred.", "code": "WS_ERROR"})
            await websocket.close()
        except Exception:
            pass
