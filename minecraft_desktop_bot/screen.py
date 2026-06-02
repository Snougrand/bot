from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .config import RegionConfig


@dataclass
class ScreenCapture:
    dry_run: bool = False

    def __post_init__(self) -> None:
        self._mss = None
        if not self.dry_run:
            import mss

            self._mss = mss.mss()

    def grab(self, region: RegionConfig | None = None) -> np.ndarray | None:
        if self.dry_run:
            return None
        assert self._mss is not None
        monitor = self._mss.monitors[1]
        if region is not None:
            monitor = {
                "left": region.left,
                "top": region.top,
                "width": region.width,
                "height": region.height,
            }
        raw = self._mss.grab(monitor)
        frame = np.array(raw)
        return frame[:, :, :3]
