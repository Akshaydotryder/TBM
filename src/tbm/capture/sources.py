"""Frame source adapters behind one interface."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Protocol

import cv2
import numpy as np

from tbm.core.config import PROJECT_ROOT, CameraSettings
from tbm.core.errors import CameraError

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"}


class FrameSource(Protocol):
    description: str

    def read(self) -> np.ndarray | None: ...

    def close(self) -> None: ...


class OpenCVSource:
    """Webcam index or video file."""

    def __init__(self, cfg: CameraSettings, source: str) -> None:
        self.cfg = cfg
        self._is_cam = source.isdigit()
        target: int | str = int(source) if self._is_cam else source
        backend = cv2.CAP_DSHOW if self._is_cam and hasattr(cv2, "CAP_DSHOW") else cv2.CAP_ANY
        self._cap = cv2.VideoCapture(target, backend)
        if not self._cap.isOpened():
            raise CameraError(f"Cannot open camera/video source '{source}'")
        if self._is_cam:
            self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, cfg.width)
            self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, cfg.height)
            self._cap.set(cv2.CAP_PROP_FPS, cfg.fps)
            if not cfg.auto_exposure:
                self._cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0.25)
                self._cap.set(cv2.CAP_PROP_EXPOSURE, cfg.exposure)
        self.description = f"{'camera' if self._is_cam else 'video'}:{source}"

    def read(self) -> np.ndarray | None:
        ok, frame = self._cap.read()
        if not ok and not self._is_cam and self.cfg.loop_video:
            self._cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ok, frame = self._cap.read()
        return frame if ok else None

    def close(self) -> None:
        self._cap.release()


class FolderSource:
    """Cycles through images in a folder at the configured FPS."""

    def __init__(self, cfg: CameraSettings, folder: Path) -> None:
        self.cfg = cfg
        self._files = sorted(p for p in folder.rglob("*") if p.suffix.lower() in IMAGE_EXTS)
        if not self._files:
            raise CameraError(f"No images found in folder '{folder}'")
        self._i = 0
        self._last = 0.0
        self.description = f"folder:{folder}"

    def read(self) -> np.ndarray | None:
        if self._i >= len(self._files):
            if not self.cfg.loop_video:
                return None
            self._i = 0
        wait = 1.0 / self.cfg.fps - (time.monotonic() - self._last)
        if wait > 0:
            time.sleep(wait)
        self._last = time.monotonic()
        img = cv2.imread(str(self._files[self._i]))
        self._i += 1
        return img

    def close(self) -> None:
        return None


def open_source(cfg: CameraSettings, source: str | None = None) -> FrameSource:
    src = (source or cfg.source).strip()
    if src.lower() == "demo":
        src = cfg.demo_source.strip()
    if src.isdigit():
        return OpenCVSource(cfg, src)
    path = Path(src)
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    if path.is_dir():
        return FolderSource(cfg, path)
    if path.is_file():
        return OpenCVSource(cfg, str(path))
    raise CameraError(f"Source '{src}' is not a camera index, video file or image folder")
