import time
from typing import List, Dict, Any
from PIL import Image
from app.core.config import settings
from app.core.logging import logger
from app.core.errors import ProcessingException, ModelNotLoadedException
from app.utils.spatial import (
    calculate_position,
    calculate_distance_hint,
    estimate_distance_meters,
    is_obstacle_class,
    format_spoken_warnings,
)

class DetectorService:
    """
    YOLOv8 object & obstacle detection service.
    Derives spatial position ('left', 'center', 'right'), distance hints ('very close', 'near', 'far'),
    and obstacle classification for visually impaired user navigation.
    """

    def __init__(self):
        self.model = None
        self.model_name = settings.YOLO_MODEL_NAME
        self.device = settings.DEVICE
        self.is_loaded = False

    def load_model(self):
        """Loads Ultralytics YOLOv8 weights onto target compute device."""
        logger.info(f"Loading YOLOv8 detection model '{self.model_name}' on device '{self.device}'...")
        start_time = time.time()
        try:
            from ultralytics import YOLO

            self.model = YOLO(self.model_name)
            self.model.to(self.device)
            self.is_loaded = True
            elapsed = time.time() - start_time
            logger.info(f"YOLOv8 model '{self.model_name}' loaded successfully in {elapsed:.2f}s.")

            # Perform warm-up pass
            self._warmup()

        except ImportError as ie:
            logger.warning(f"Ultralytics library not installed yet: {str(ie)}")
            self.is_loaded = False
        except Exception as e:
            logger.error(f"Failed to load YOLOv8 model '{self.model_name}': {str(e)}")
            self.is_loaded = False
            raise ModelNotLoadedException(f"Could not load YOLOv8 model: {str(e)}")

    def _warmup(self):
        """Runs a dummy inference pass to warm up YOLO PyTorch tensors."""
        try:
            dummy_img = Image.new("RGB", (320, 320), color="white")
            self.detect_objects(dummy_img, conf_threshold=0.5, max_results=1)
            logger.info("YOLOv8 warm-up pass complete.")
        except Exception as e:
            logger.warning(f"YOLOv8 warm-up pass warning: {str(e)}")

    def detect_objects(
        self,
        image: Image.Image,
        conf_threshold: float = 0.25,
        max_results: int = 10,
        depth_map=None,
    ) -> List[Dict[str, Any]]:
        """
        Runs object detection on a PIL RGB image.
        Returns list of dictionary objects with label, confidence, bbox, position, distance_hint, and is_obstacle.
        """
        if not self.is_loaded or self.model is None:
            raise ModelNotLoadedException("YOLOv8 object detector model is not loaded.")

        start_time = time.time()
        img_w, img_h = image.size

        try:
            # Run inference
            results = self.model.predict(
                source=image,
                conf=conf_threshold,
                device=self.device,
                verbose=False
            )

            detected_objects: List[Dict[str, Any]] = []

            if results and len(results) > 0:
                boxes = results[0].boxes
                names = results[0].names

                for box in boxes:
                    # Bounding box coordinates [xmin, ymin, xmax, ymax]
                    xyxy = box.xyxy[0].cpu().numpy()
                    xmin, ymin, xmax, ymax = int(xyxy[0]), int(xyxy[1]), int(xyxy[2]), int(xyxy[3])
                    bbox = [xmin, ymin, xmax, ymax]

                    confidence = float(box.conf[0].cpu().numpy())
                    cls_id = int(box.cls[0].cpu().numpy())
                    label = names.get(cls_id, "object")

                    pos = calculate_position(bbox, img_w)
                    dist = calculate_distance_hint(bbox, img_w, img_h)
                    dist_m = estimate_distance_meters(bbox, img_w, img_h, label)
                    if depth_map is not None:
                        from app.services.depth import depth_service
                        depth_m = depth_service.estimate_box_distance_meters(depth_map, bbox)
                        if depth_m is not None:
                            dist_m = round(0.6 * dist_m + 0.4 * depth_m, 1)
                    is_obs = is_obstacle_class(label)

                    detected_objects.append({
                        "label": label,
                        "confidence": round(confidence, 3),
                        "bbox": bbox,
                        "position": pos,
                        "distance_hint": dist,
                        "distance_meters": dist_m,
                        "is_obstacle": is_obs
                    })

            # Sort by confidence and slice max_results
            detected_objects.sort(key=lambda x: x["confidence"], reverse=True)
            detected_objects = detected_objects[:max_results]

            inference_ms = (time.time() - start_time) * 1000
            logger.info(f"YOLOv8 detected {len(detected_objects)} objects in {inference_ms:.1f}ms.")

            return detected_objects

        except ModelNotLoadedException:
            raise
        except Exception as e:
            logger.error(f"Error during YOLOv8 detection: {str(e)}")
            raise ProcessingException(f"Object detection failed: {str(e)}")

    def get_spoken_warning(self, detections: List[Dict[str, Any]]) -> str:
        """Converts detection objects into natural spoken warning sentences."""
        return format_spoken_warnings(detections)

detector_service = DetectorService()
