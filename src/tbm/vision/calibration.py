"""Camera calibration: lens undistortion + pixel-to-millimetre scale."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
import yaml

from tbm.core.config import CalibrationSettings
from tbm.core.errors import InvalidInputError
from tbm.core.logging import get_logger

log = get_logger(__name__)


@dataclass(frozen=True)
class Calibration:
    px_per_mm: float
    camera_matrix: np.ndarray | None = None
    dist_coeffs: np.ndarray | None = None
    source: str = "default"

    def undistort(self, image: np.ndarray) -> np.ndarray:
        if self.camera_matrix is None or self.dist_coeffs is None:
            return image
        return cv2.undistort(image, self.camera_matrix, self.dist_coeffs)

    def to_yaml(self, path: Path) -> None:
        data = {
            "px_per_mm": float(self.px_per_mm),
            "camera_matrix": None if self.camera_matrix is None else self.camera_matrix.tolist(),
            "dist_coeffs": None if self.dist_coeffs is None else self.dist_coeffs.tolist(),
        }
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")


def load_calibration(cfg: CalibrationSettings, px_per_mm_override: float | None = None) -> Calibration:
    """Load calibration file if present, otherwise the configured default scale."""
    if px_per_mm_override is not None:
        return Calibration(px_per_mm=px_per_mm_override, source="override")
    path = Path(cfg.file)
    if not path.exists():
        log.info("No calibration file, using default scale", extra={"px_per_mm": cfg.default_px_per_mm})
        return Calibration(px_per_mm=cfg.default_px_per_mm, source="default")
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    ppm = float(data.get("px_per_mm") or cfg.default_px_per_mm)
    cm = data.get("camera_matrix")
    dc = data.get("dist_coeffs")
    return Calibration(
        px_per_mm=ppm,
        camera_matrix=np.asarray(cm, dtype=np.float64) if cm else None,
        dist_coeffs=np.asarray(dc, dtype=np.float64) if dc else None,
        source=str(path),
    )


def find_checkerboard(gray: np.ndarray, cols: int, rows: int) -> np.ndarray | None:
    flags = cv2.CALIB_CB_ADAPTIVE_THRESH | cv2.CALIB_CB_NORMALIZE_IMAGE
    ok, corners = cv2.findChessboardCorners(gray, (cols, rows), flags)
    if not ok:
        return None
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 1e-3)
    return cv2.cornerSubPix(gray, corners, (11, 11), (-1, -1), criteria)


def calibrate_intrinsics(
    images: list[np.ndarray], cols: int, rows: int, square_mm: float
) -> tuple[np.ndarray, np.ndarray, float]:
    """Return (camera_matrix, dist_coeffs, rms_error) from checkerboard images."""
    objp = np.zeros((rows * cols, 3), np.float32)
    objp[:, :2] = np.mgrid[0:cols, 0:rows].T.reshape(-1, 2) * square_mm
    obj_pts, img_pts, size = [], [], None
    for img in images:
        gray = img if img.ndim == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        size = gray.shape[::-1]
        corners = find_checkerboard(gray, cols, rows)
        if corners is not None:
            obj_pts.append(objp)
            img_pts.append(corners)
    if len(obj_pts) < 5:
        raise InvalidInputError(f"Checkerboard found in only {len(obj_pts)} images; need >= 5")
    rms, mtx, dist, _, _ = cv2.calibrateCamera(obj_pts, img_pts, size, None, None)
    return mtx, dist, float(rms)


def scale_from_checkerboard(gray: np.ndarray, cols: int, rows: int, square_mm: float) -> float:
    """Pixels per mm from a checkerboard lying on the measurement plane."""
    corners = find_checkerboard(gray, cols, rows)
    if corners is None:
        raise InvalidInputError("Checkerboard not found in scale image")
    pts = corners.reshape(rows, cols, 2)
    dx = np.linalg.norm(np.diff(pts, axis=1), axis=2).mean()
    dy = np.linalg.norm(np.diff(pts, axis=0), axis=2).mean()
    return float((dx + dy) / 2.0 / square_mm)
