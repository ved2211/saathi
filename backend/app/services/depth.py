import time
from typing import Dict, List, Optional
import numpy as np
from PIL import Image
from app.core.config import settings
from app.core.logging import logger


class DepthService:
    """
    Monocular relative depth estimation service (Depth Anything V2 Small).
    Provides zone clearance estimates for walls, stairs, and unlabelled obstacles
    and refines bounding-box distance estimates when loaded.
    """

    def __init__(self):
        self.processor = None
        self.model = None
        self.model_name = settings.DEPTH_MODEL_NAME
        self.device = settings.DEVICE
        self.enabled = settings.ENABLE_DEPTH_MODEL
        self.is_loaded = False

    def load_model(self):
        """Loads Depth Anything V2 processor and weights if enabled."""
        if not self.enabled:
            logger.info("Depth estimation model disabled via ENABLE_DEPTH_MODEL=False.")
            return

        logger.info(f"Loading depth model '{self.model_name}' on device '{self.device}'...")
        start_time = time.time()
        try:
            import torch
            from transformers import AutoImageProcessor, AutoModelForDepthEstimation

            self.processor = AutoImageProcessor.from_pretrained(self.model_name)
            self.model = AutoModelForDepthEstimation.from_pretrained(self.model_name).to(self.device)
            self.model.eval()
            self.is_loaded = True
            elapsed = time.time() - start_time
            logger.info(f"Depth model '{self.model_name}' loaded successfully in {elapsed:.2f}s.")
        except Exception as e:
            logger.warning(f"Depth model unavailable ({str(e)}). Falling back to geometric distance.")
            self.is_loaded = False

    def estimate_depth_map(self, image: Image.Image) -> Optional[np.ndarray]:
        """
        Computes a normalized inverse-depth map resized to (height, width).
        Values are normalized relative inverse depth in [0.0, 1.0] where higher = closer.
        """
        if not self.is_loaded or self.model is None or self.processor is None:
            return None

        try:
            import torch
            import torch.nn.functional as F

            inputs = self.processor(images=image, return_tensors="pt").to(self.device)
            with torch.no_grad():
                outputs = self.model(**inputs)
                predicted_depth = outputs.predicted_depth

            img_w, img_h = image.size
            prediction = F.interpolate(
                predicted_depth.unsqueeze(1),
                size=(img_h, img_w),
                mode="bicubic",
                align_corners=False,
            ).squeeze()

            depth_np = prediction.cpu().numpy().astype(np.float32)
            d_min = float(depth_np.min())
            d_max = float(depth_np.max())
            if d_max - d_min < 1e-6:
                return np.zeros((img_h, img_w), dtype=np.float32)

            # Depth Anything outputs disparity/inverse depth (higher = closer)
            norm_inv = (depth_np - d_min) / (d_max - d_min)
            return norm_inv
        except Exception as e:
            logger.warning(f"Depth map inference failed: {e}")
            return None

    @staticmethod
    def _inv_depth_to_meters(inv_depth: float) -> float:
        """
        Maps normalized inverse depth [0..1] (higher=closer) to approximate meters [0.4..12.0].
        """
        inv = max(0.05, min(0.98, float(inv_depth)))
        meters = 0.45 / (inv ** 1.15)
        return round(max(0.4, min(12.0, meters)), 1)

    def estimate_box_distance_meters(
        self, depth_map: Optional[np.ndarray], bbox: List[int]
    ) -> Optional[float]:
        """Samples median depth within the central 50% of a bounding box."""
        if depth_map is None:
            return None

        img_h, img_w = depth_map.shape[:2]
        xmin, ymin, xmax, ymax = bbox
        xmin = max(0, min(img_w - 1, xmin))
        xmax = max(xmin + 1, min(img_w, xmax))
        ymin = max(0, min(img_h - 1, ymin))
        ymax = max(ymin + 1, min(img_h, ymax))

        bw = xmax - xmin
        bh = ymax - ymin
        cx1 = xmin + int(bw * 0.25)
        cx2 = max(cx1 + 1, xmax - int(bw * 0.25))
        cy1 = ymin + int(bh * 0.25)
        cy2 = max(cy1 + 1, ymax - int(bh * 0.25))

        patch = depth_map[cy1:cy2, cx1:cx2]
        if patch.size == 0:
            return None

        median_inv = float(np.median(patch))
        return self._inv_depth_to_meters(median_inv)

    def analyze_depth_zones(self, depth_map: Optional[np.ndarray]) -> Optional[Dict[str, float]]:
        """
        Computes closest estimated surface distance (in meters) for left, center, and right
        navigation bands (30%..80% vertical band) to catch walls/stairs/unlabelled obstacles.
        """
        if depth_map is None:
            return None

        img_h, img_w = depth_map.shape[:2]
        y1 = int(img_h * 0.30)
        y2 = max(y1 + 1, int(img_h * 0.80))
        x_left = int(img_w * 0.35)
        x_right = int(img_w * 0.65)

        bands = {
            "left": depth_map[y1:y2, 0:max(1, x_left)],
            "center": depth_map[y1:y2, x_left:max(x_left + 1, x_right)],
            "right": depth_map[y1:y2, x_right:max(x_right + 1, img_w)],
        }

        zones: Dict[str, float] = {}
        for zone, patch in bands.items():
            if patch.size == 0:
                zones[zone] = 5.0
                continue
            # 90th percentile inverse depth catches close surfaces without single-pixel noise
            p90 = float(np.percentile(patch, 90))
            zones[zone] = self._inv_depth_to_meters(p90)
        return zones


depth_service = DepthService()
