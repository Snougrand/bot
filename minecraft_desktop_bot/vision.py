from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

from .config import CombatConfig, SpongeConfig


@dataclass(frozen=True)
class Detection:
    found: bool
    area: int = 0
    center_x: int | None = None
    center_y: int | None = None


class Vision:
    @staticmethod
    def mean_abs_difference(before: np.ndarray | None, after: np.ndarray | None) -> float:
        if before is None or after is None:
            return 0.0
        if before.shape != after.shape:
            return 0.0
        return float(np.mean(np.abs(after.astype(np.int16) - before.astype(np.int16))))

    @staticmethod
    def detect_sponge(frame: np.ndarray | None, cfg: SpongeConfig) -> Detection:
        if frame is None:
            return Detection(found=False)
        hsv = cv2.cvtColor(frame, cv2.COLOR_RGB2HSV)
        lower = np.array(cfg.color_hsv_min, dtype=np.uint8)
        upper = np.array(cfg.color_hsv_max, dtype=np.uint8)
        mask = cv2.inRange(hsv, lower, upper)
        return Vision._largest_contour(mask, cfg.min_area_px)

    @staticmethod
    def detect_silverfish_like_gray(frame: np.ndarray | None, cfg: CombatConfig) -> Detection:
        if frame is None:
            return Detection(found=False)
        hsv = cv2.cvtColor(frame, cv2.COLOR_RGB2HSV)
        saturation = hsv[:, :, 1]
        value = hsv[:, :, 2]
        mask = cv2.inRange(saturation, 0, cfg.gray_saturation_max)
        mask = cv2.bitwise_and(mask, cv2.inRange(value, cfg.gray_value_min, 220))
        return Vision._largest_contour(mask, cfg.min_area_px)

    @staticmethod
    def _largest_contour(mask: np.ndarray, min_area: int) -> Detection:
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            return Detection(found=False)
        contour = max(contours, key=cv2.contourArea)
        area = int(cv2.contourArea(contour))
        if area < min_area:
            return Detection(found=False, area=area)
        moments = cv2.moments(contour)
        if moments["m00"] == 0:
            return Detection(found=True, area=area)
        return Detection(
            found=True,
            area=area,
            center_x=int(moments["m10"] / moments["m00"]),
            center_y=int(moments["m01"] / moments["m00"]),
        )
