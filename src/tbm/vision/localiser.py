"""Stage A — splice localisation.

Port: :class:`Localiser`. Adapters:
  * :class:`ClassicalLocaliser` — no training; strip = dark column run,
    splice = rows with highest edge activity inside the strip.
  * :class:`RFDETRLocaliser`   — fine-tuned RF-DETR (Apache-2.0) detector.
"""

from __future__ import annotations

from typing import Protocol

import cv2
import numpy as np

from tbm.core.config import LocaliserSettings
from tbm.core.errors import ModelNotAvailableError
from tbm.core.logging import get_logger
from tbm.domain.models import BBox, Localisation

log = get_logger(__name__)


class Localiser(Protocol):
    name: str

    def locate(self, image: np.ndarray, px_per_mm: float) -> Localisation: ...


def _gray(image: np.ndarray) -> np.ndarray:
    return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if image.ndim == 3 else image


def find_strip_columns(gray: np.ndarray, min_width_frac: float) -> tuple[int, int] | None:
    """Longest run of dark columns = the ply strip."""
    col = gray.astype(np.float32).mean(axis=0)
    col = cv2.GaussianBlur(col.reshape(1, -1), (31, 1), 0).ravel()
    lo, hi = np.percentile(col, 5), np.percentile(col, 95)
    if hi - lo < 15:
        # no contrast: assume the strip fills the frame
        return 0, gray.shape[1]
    dark = col < (lo + hi) / 2
    best, i, n = None, 0, len(col)
    while i < n:
        if dark[i]:
            j = i
            while j < n and dark[j]:
                j += 1
            if best is None or j - i > best[1] - best[0]:
                best = (i, j)
            i = j
        else:
            i += 1
    if best is None or (best[1] - best[0]) < min_width_frac * n:
        return None
    return best


def _grow_band(activity: np.ndarray, peak: int, thr: float, max_extent: int) -> tuple[int, int]:
    """Rows above ``thr`` around ``peak``, then merge neighbouring active runs as long as
    the total band stays within ``max_extent`` rows (a wide overlap has two edge
    clusters separated by a quiet double-thickness region)."""
    h = len(activity)
    above = activity > thr
    runs: list[tuple[int, int]] = []
    i = 0
    while i < h:
        if above[i]:
            j = i
            while j < h and above[j]:
                j += 1
            runs.append((i, j - 1))
            i = j
        else:
            i += 1
    home = next((r for r in runs if r[0] <= peak <= r[1]), (peak, peak))
    y1, y2 = home
    others = sorted((r for r in runs if r != home), key=lambda r: -float(activity[r[0]:r[1] + 1].max()))
    for a, b in others:
        n1, n2 = min(y1, a), max(y2, b)
        if n2 - n1 <= max_extent:
            y1, y2 = n1, n2
    return y1, y2


class ClassicalLocaliser:
    name = "classical"

    def __init__(self, cfg: LocaliserSettings) -> None:
        self.cfg = cfg

    def locate(self, image: np.ndarray, px_per_mm: float) -> Localisation:
        gray = _gray(image)
        h, w = gray.shape
        strip = find_strip_columns(gray, self.cfg.min_strip_width_frac)
        if strip is None:
            return Localisation(None, 0, w, 0.0, self.name)
        sx1, sx2 = strip
        inner = gray[:, sx1 + (sx2 - sx1) // 10: sx2 - (sx2 - sx1) // 10].astype(np.float32)
        gy = np.abs(cv2.Sobel(inner, cv2.CV_32F, 0, 1, ksize=3))
        # high percentile per row is robust to angled splices (only part of row is on the edge)
        activity = np.percentile(gy, 90, axis=1)
        k = max(3, int(3 * px_per_mm) | 1)
        activity = cv2.GaussianBlur(activity.reshape(-1, 1), (1, k), 0).ravel()
        base = float(np.median(activity))
        mad = float(np.median(np.abs(activity - base))) + 1e-6
        peak = int(np.argmax(activity))
        score = (activity[peak] - base) / mad
        if score < self.cfg.min_activity_score:
            return Localisation(None, sx1, sx2, float(min(1.0, score / (2 * self.cfg.min_activity_score))), self.name)
        thr = base + 0.25 * (activity[peak] - base)
        y1, y2 = _grow_band(activity, peak, thr, int(self.cfg.max_splice_extent_mm * px_per_mm))
        m = int(self.cfg.roi_margin_mm * px_per_mm)
        box = BBox(sx1, y1 - m, sx2, y2 + 1 + m).clip(w, h)
        conf = float(min(1.0, score / (2 * self.cfg.min_activity_score)))
        return Localisation(box, sx1, sx2, conf, self.name)


class RFDETRLocaliser:
    """Fine-tuned RF-DETR detector. Strip columns still come from the image."""

    name = "rfdetr"

    def __init__(self, cfg: LocaliserSettings, device: str) -> None:
        self.cfg = cfg
        rc = cfg.rfdetr
        if not rc.weights.exists():
            raise ModelNotAvailableError(
                f"RF-DETR weights not found at {rc.weights}. Train with scripts/train_localiser.py "
                "or set localiser.backend=classical."
            )
        try:
            import rfdetr
        except ImportError as exc:  # pragma: no cover - env dependent
            raise ModelNotAvailableError("rfdetr package not installed") from exc
        cls = {"nano": "RFDETRNano", "small": "RFDETRSmall", "medium": "RFDETRMedium"}[rc.variant]
        # Checkpoints are produced by our own training run (scripts/train_localiser.py).
        self.model = getattr(rfdetr, cls).from_checkpoint(str(rc.weights), device=device)
        try:
            self.model.optimize_for_inference()
        except Exception:  # optimisation is best-effort
            log.info("RF-DETR optimize_for_inference unavailable; using eager model")
        self._fallback = ClassicalLocaliser(cfg)

    def locate(self, image: np.ndarray, px_per_mm: float) -> Localisation:
        gray = _gray(image)
        h, w = gray.shape
        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB) if image.ndim == 3 else cv2.cvtColor(image, cv2.COLOR_GRAY2RGB)
        det = self.model.predict(rgb, threshold=self.cfg.rfdetr.confidence)
        strip = find_strip_columns(gray, self.cfg.min_strip_width_frac) or (0, w)
        if det is None or len(det) == 0:
            return Localisation(None, strip[0], strip[1], 0.0, self.name)
        i = int(np.argmax(det.confidence))
        x1, y1, x2, y2 = (int(round(v)) for v in det.xyxy[i])
        m = int(self.cfg.roi_margin_mm * px_per_mm * 0.5)
        box = BBox(x1, y1 - m, x2, y2 + m).clip(w, h)
        sx1, sx2 = max(strip[0], x1), min(strip[1], x2)
        if sx2 - sx1 < 10:
            sx1, sx2 = x1, x2
        return Localisation(box, sx1, sx2, float(det.confidence[i]), self.name)


def build_localiser(cfg: LocaliserSettings, device: str) -> Localiser:
    if cfg.backend == "rfdetr":
        return RFDETRLocaliser(cfg, device)
    if cfg.backend == "auto" and cfg.rfdetr.weights.exists():
        try:
            return RFDETRLocaliser(cfg, device)
        except ModelNotAvailableError as exc:
            log.warning("auto: RF-DETR unavailable, using classical localiser", extra={"reason": str(exc)})
    return ClassicalLocaliser(cfg)
