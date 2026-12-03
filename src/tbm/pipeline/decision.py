"""Stage D — rule-based decision engine (pure, fully unit-testable)."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

import numpy as np

from tbm.core.config import MeasurementSettings, SpecSettings
from tbm.domain.models import (
    DEFECT_PRIORITY,
    AnomalyResult,
    Localisation,
    Measurement,
    SpliceClass,
)


@dataclass(frozen=True)
class Decision:
    splice_class: SpliceClass
    passed: bool
    reasons: tuple[str, ...]


class DecisionEngine:
    def __init__(self, spec: SpecSettings, meas_cfg: MeasurementSettings) -> None:
        self.spec = spec
        self.meas_cfg = meas_cfg

    def decide(
        self,
        loc: Localisation,
        meas: Measurement | None,
        anomaly: AnomalyResult | None,
    ) -> Decision:
        s = self.spec
        if loc.splice_box is None or meas is None or meas.kind == "none":
            return Decision(SpliceClass.NO_SPLICE, True, ("no splice in view",))

        hits: dict[SpliceClass, str] = {}
        if meas.kind == "gap" and meas.gap_mm > s.gap_max_mm:
            hits[SpliceClass.OPEN_SPLICE] = f"gap {meas.gap_mm:.1f} mm > {s.gap_max_mm:.1f} mm"
        if meas.kind == "overlap":
            if meas.overlap_mm > s.overlap_max_mm:
                hits[SpliceClass.EXCESS_OVERLAP] = (
                    f"overlap {meas.overlap_mm:.1f} mm > {s.overlap_max_mm:.1f} mm"
                )
            elif meas.overlap_mm < s.overlap_min_mm:
                hits[SpliceClass.UNDER_OVERLAP] = (
                    f"overlap {meas.overlap_mm:.1f} mm < {s.overlap_min_mm:.1f} mm"
                )
            spread = meas.overlap_max_mm - meas.overlap_min_mm
            if spread > self.meas_cfg.fold_spread_mm:
                hits[SpliceClass.FOLD_WRINKLE] = f"irregular splice: overlap spread {spread:.1f} mm"
        if abs(meas.angle_deg) > s.angle_max_deg:
            hits[SpliceClass.ANGLED_SPLICE] = f"angle {meas.angle_deg:+.1f}° > ±{s.angle_max_deg:.1f}°"
        anomalous = s.anomaly_enabled and anomaly is not None and anomaly.is_anomalous
        anomaly_reason = f"anomaly score {anomaly.score:.2f}" if anomalous and anomaly else None

        # Measured (geometric) defects define the class; the anomaly model is a catch-all
        # that only labels a splice FOLD_WRINKLE when every measurement is in spec.
        for cls in DEFECT_PRIORITY:
            if cls in hits:
                reasons = [hits[c] for c in DEFECT_PRIORITY if c in hits]
                if anomaly_reason:
                    reasons.append(anomaly_reason)
                return Decision(cls, False, tuple(reasons))
        if anomaly_reason:
            return Decision(SpliceClass.FOLD_WRINKLE, False, (f"abnormal appearance: {anomaly_reason}",))
        if meas.kind == "overlap":
            return Decision(SpliceClass.GOOD, True, (f"overlap {meas.overlap_mm:.1f} mm within spec",))
        return Decision(SpliceClass.GOOD, True, ("within spec",))


class TemporalVoter:
    """Live mode: a splice must be seen in N consecutive frames; vote by majority,
    report the median measurement. Prevents one bad frame from raising an alarm."""

    def __init__(self, min_frames: int) -> None:
        self.min_frames = min_frames
        self._buf: deque[tuple[SpliceClass, float]] = deque(maxlen=max(1, min_frames * 2 - 1))

    def update(self, cls: SpliceClass, value_mm: float) -> tuple[SpliceClass, float] | None:
        if cls is SpliceClass.NO_SPLICE:
            self._buf.clear()
            return None
        self._buf.append((cls, value_mm))
        if len(self._buf) < self.min_frames:
            return None
        classes = [c for c, _ in self._buf]
        winner = max(set(classes), key=classes.count)
        vals = [v for c, v in self._buf if c is winner]
        return winner, float(np.median(vals))

    def reset(self) -> None:
        self._buf.clear()
