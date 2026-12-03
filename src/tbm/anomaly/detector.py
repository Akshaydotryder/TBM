"""Anomaly detector port + adapters.

* :class:`NullAnomalyDetector` — disabled (backend ``none``).
* :class:`AnomalibDetector`    — Anomalib model exported to TorchScript-free
  ``.pt`` via ``Engine.export(export_type="torch")`` and served with
  ``anomalib.deploy.TorchInferencer`` on the configured device (GPU first).
"""

from __future__ import annotations

from typing import Protocol

import cv2
import numpy as np

from tbm.core.config import AnomalySettings
from tbm.core.errors import ModelNotAvailableError
from tbm.core.logging import get_logger
from tbm.domain.models import AnomalyResult

log = get_logger(__name__)


class AnomalyDetector(Protocol):
    name: str
    enabled: bool

    def score(self, crop_bgr: np.ndarray) -> AnomalyResult: ...


class NullAnomalyDetector:
    name = "none"
    enabled = False

    def score(self, crop_bgr: np.ndarray) -> AnomalyResult:
        return AnomalyResult(score=0.0, is_anomalous=False, backend=self.name)


def _to_float(value: object) -> float:
    try:
        import torch

        if isinstance(value, torch.Tensor):
            return float(value.detach().float().cpu().reshape(-1)[0])
    except ImportError:  # pragma: no cover
        pass
    return float(np.asarray(value).reshape(-1)[0])


def _to_map(value: object) -> np.ndarray | None:
    if value is None:
        return None
    try:
        import torch

        if isinstance(value, torch.Tensor):
            value = value.detach().float().cpu().numpy()
    except ImportError:  # pragma: no cover
        pass
    arr = np.asarray(value, dtype=np.float32)
    arr = np.squeeze(arr)
    return arr if arr.ndim == 2 else None


class AnomalibDetector:
    name = "anomalib"
    enabled = True

    def __init__(self, cfg: AnomalySettings, device: str) -> None:
        self.cfg = cfg
        if not cfg.weights.exists():
            raise ModelNotAvailableError(
                f"Anomaly weights not found at {cfg.weights}. Train with scripts/train_anomaly.py "
                "or set anomaly.backend=none."
            )
        try:
            from anomalib.deploy import TorchInferencer
        except ImportError as exc:  # pragma: no cover - env dependent
            raise ModelNotAvailableError("anomalib is not installed") from exc
        self._inferencer = TorchInferencer(path=cfg.weights, device="gpu" if device == "cuda" else "cpu")
        self.name = f"anomalib:{cfg.model}"

    def score(self, crop_bgr: np.ndarray) -> AnomalyResult:
        rgb = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2RGB)
        rgb = cv2.resize(rgb, (self.cfg.image_size, self.cfg.image_size), interpolation=cv2.INTER_AREA)
        tensor = rgb.astype(np.float32) / 255.0
        tensor = np.transpose(tensor, (2, 0, 1))[None]  # 1x3xHxW
        import torch

        pred = self._inferencer.predict(torch.from_numpy(tensor))
        score = _to_float(pred.pred_score)
        heat = _to_map(getattr(pred, "anomaly_map", None))
        if heat is not None:
            lo, hi = float(heat.min()), float(heat.max())
            heat = (heat - lo) / (hi - lo + 1e-8)
        return AnomalyResult(
            score=score, is_anomalous=score >= self.cfg.threshold, backend=self.name, heatmap=heat
        )


def build_anomaly_detector(cfg: AnomalySettings, device: str) -> AnomalyDetector:
    if cfg.backend == "anomalib":
        return AnomalibDetector(cfg, device)
    return NullAnomalyDetector()
