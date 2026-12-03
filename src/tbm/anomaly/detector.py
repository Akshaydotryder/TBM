"""Anomaly detector port + adapters.

* :class:`NullAnomalyDetector` — disabled (backend ``none``).
* :class:`AnomalibDetector`    — Anomalib model exported to TorchScript-free
  ``.pt`` via ``Engine.export(export_type="torch")`` and served with
  ``anomalib.deploy.TorchInferencer`` on the configured device (GPU first).
"""

from __future__ import annotations

import json
import os
from pathlib import Path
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

    def __init__(self, cfg: AnomalySettings, device: str, models_dir: Path) -> None:
        self.cfg = cfg
        weights = Path(cfg.weights).resolve()
        if not weights.exists():
            raise ModelNotAvailableError(
                f"Anomaly weights not found at {weights}. Train with scripts/train_anomaly.py "
                "or set anomaly.backend=none."
            )
        # Anomalib .pt exports are pickles. Only load files we produced ourselves (inside
        # models_dir) and only when explicitly allowed in the config.
        if not cfg.trust_local_weights or models_dir.resolve() not in weights.parents:
            raise ModelNotAvailableError(
                "Refusing to load anomaly weights: they must live under paths.models_dir and "
                "anomaly.trust_local_weights must be true."
            )
        os.environ["TRUST_REMOTE_CODE"] = "1"
        try:
            from anomalib.deploy import TorchInferencer
        except ImportError as exc:  # pragma: no cover - env dependent
            raise ModelNotAvailableError("anomalib is not installed") from exc
        self._inferencer = TorchInferencer(path=weights, device=device)
        self.threshold = self._resolve_threshold(cfg, weights)
        self.name = f"anomalib:{cfg.model}"

    @staticmethod
    def _resolve_threshold(cfg: AnomalySettings, weights: Path) -> float:
        if cfg.threshold is not None:
            return float(cfg.threshold)
        sidecar = weights.with_suffix(".json")
        if sidecar.exists():
            return float(json.loads(sidecar.read_text(encoding="utf-8"))["threshold"])
        raise ModelNotAvailableError(
            f"No anomaly threshold: set anomaly.threshold or provide {sidecar} (written by training)"
        )

    def score(self, crop_bgr: np.ndarray) -> AnomalyResult:
        rgb = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2RGB)
        rgb = cv2.resize(rgb, (self.cfg.image_size, self.cfg.image_size), interpolation=cv2.INTER_AREA)
        pred = self._inferencer.predict(rgb)
        score = _to_float(pred.pred_score)
        heat = _to_map(getattr(pred, "anomaly_map", None))
        if heat is not None:
            # Keep the model's calibrated scale (Anomalib post-processing maps the image
            # threshold to 0.5); never min-max per crop, or GOOD crops would look "hot".
            heat = np.clip(heat, 0.0, 1.0).astype(np.float32)
        return AnomalyResult(
            score=score, is_anomalous=score >= self.threshold, backend=self.name, heatmap=heat
        )


def build_anomaly_detector(cfg: AnomalySettings, device: str, models_dir: Path) -> AnomalyDetector:
    if cfg.backend == "anomalib":
        return AnomalibDetector(cfg, device, models_dir)
    if cfg.backend == "auto" and Path(cfg.weights).exists():
        try:
            return AnomalibDetector(cfg, device, models_dir)
        except ModelNotAvailableError as exc:
            log.warning("auto: anomaly model unavailable, anomaly stage disabled", extra={"reason": str(exc)})
    return NullAnomalyDetector()
