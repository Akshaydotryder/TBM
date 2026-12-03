"""Pipeline orchestrator: wires the four stages behind one ``inspect`` call."""

from __future__ import annotations

import threading
import time

import numpy as np

from tbm.anomaly.detector import AnomalyDetector, build_anomaly_detector
from tbm.core.config import Settings
from tbm.core.device import resolve_device
from tbm.core.errors import InvalidInputError
from tbm.core.logging import get_logger
from tbm.domain.models import InspectionResult
from tbm.pipeline.decision import DecisionEngine
from tbm.vision.calibration import Calibration, load_calibration
from tbm.vision.localiser import Localiser, build_localiser
from tbm.vision.measure import SpliceMeasurer

log = get_logger(__name__)


class Inspector:
    """Thread-safe facade over the pipeline (GPU models are not re-entrant)."""

    def __init__(
        self,
        settings: Settings,
        *,
        localiser: Localiser | None = None,
        anomaly: AnomalyDetector | None = None,
        calibration: Calibration | None = None,
    ) -> None:
        self.settings = settings
        self.device = resolve_device(settings.device.prefer)
        self.calibration = calibration or load_calibration(settings.calibration)
        self.localiser = localiser or build_localiser(settings.localiser, self.device)
        self.measurer = SpliceMeasurer(settings.measurement)
        self.anomaly = anomaly or build_anomaly_detector(settings.anomaly, self.device, settings.paths.models_dir)
        self.decider = DecisionEngine(settings.spec, settings.measurement)
        self._lock = threading.Lock()
        log.info(
            "Inspector ready",
            extra={
                "device": self.device,
                "localiser": self.localiser.name,
                "anomaly": self.anomaly.name,
                "px_per_mm": self.calibration.px_per_mm,
                "calibration": self.calibration.source,
            },
        )

    def warmup(self, image: np.ndarray) -> float:
        """Run one inspection so GPU kernels/allocations happen before the first real request."""
        t0 = time.perf_counter()
        self.inspect(image, px_per_mm=self.calibration.px_per_mm)
        ms = (time.perf_counter() - t0) * 1000
        log.info("Pipeline warm-up done", extra={"ms": round(ms, 1)})
        return ms

    def inspect(self, image: np.ndarray, px_per_mm: float | None = None) -> InspectionResult:
        if image is None or image.ndim not in (2, 3) or image.size == 0:
            raise InvalidInputError("Image is empty or has an unsupported shape")
        t0 = time.perf_counter()
        ppm = px_per_mm or self.calibration.px_per_mm
        with self._lock:
            img = self.calibration.undistort(image) if px_per_mm is None else image
            loc = self.localiser.locate(img, ppm)
            meas = self.measurer.measure(img, loc, ppm) if loc.splice_box else None
            anom = None
            if loc.splice_box is not None and self.anomaly.enabled:
                b = loc.splice_box
                anom = self.anomaly.score(img[b.y1:b.y2, b.x1:b.x2])
        decision = self.decider.decide(loc, meas, anom)
        return InspectionResult(
            splice_class=decision.splice_class,
            passed=decision.passed,
            reasons=decision.reasons,
            localisation=loc,
            measurement=meas,
            anomaly=anom,
            latency_ms=(time.perf_counter() - t0) * 1000.0,
        )
