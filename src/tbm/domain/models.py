"""Domain value objects shared by all pipeline stages."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import StrEnum


class SpliceClass(StrEnum):
    GOOD = "GOOD"
    OPEN_SPLICE = "OPEN_SPLICE"
    EXCESS_OVERLAP = "EXCESS_OVERLAP"
    UNDER_OVERLAP = "UNDER_OVERLAP"
    ANGLED_SPLICE = "ANGLED_SPLICE"
    FOLD_WRINKLE = "FOLD_WRINKLE"
    NO_SPLICE = "NO_SPLICE"

    @property
    def is_defect(self) -> bool:
        return self not in (SpliceClass.GOOD, SpliceClass.NO_SPLICE)


# Decision priority: the first matching defect wins (most severe first).
DEFECT_PRIORITY: tuple[SpliceClass, ...] = (
    SpliceClass.OPEN_SPLICE,
    SpliceClass.EXCESS_OVERLAP,
    SpliceClass.FOLD_WRINKLE,
    SpliceClass.ANGLED_SPLICE,
    SpliceClass.UNDER_OVERLAP,
)


@dataclass(frozen=True)
class BBox:
    """Axis-aligned box in pixel coordinates (x1, y1 inclusive; x2, y2 exclusive)."""

    x1: int
    y1: int
    x2: int
    y2: int

    def __post_init__(self) -> None:
        if self.x2 <= self.x1 or self.y2 <= self.y1:
            raise ValueError(f"Degenerate bbox {self}")

    @property
    def width(self) -> int:
        return self.x2 - self.x1

    @property
    def height(self) -> int:
        return self.y2 - self.y1

    def clip(self, width: int, height: int) -> BBox:
        return BBox(
            max(0, self.x1), max(0, self.y1), min(width, self.x2), min(height, self.y2)
        )


@dataclass(frozen=True)
class Localisation:
    """Stage A output: where the strip and its splice are."""

    splice_box: BBox | None
    strip_x1: int
    strip_x2: int
    confidence: float
    backend: str


@dataclass(frozen=True)
class SegmentMeasurement:
    """Measurement in one column band across the strip width."""

    x_center: float
    kind: str  # "overlap" | "gap" | "none"
    value_mm: float
    edge_top_px: float
    edge_bottom_px: float


@dataclass(frozen=True)
class Measurement:
    """Stage B output. Positive overlap_mm = overlap; positive gap_mm = open splice."""

    kind: str  # "overlap" | "gap" | "none"
    overlap_mm: float
    gap_mm: float
    overlap_min_mm: float
    overlap_max_mm: float
    angle_deg: float
    px_per_mm: float
    valid_segments: int
    segments: tuple[SegmentMeasurement, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class AnomalyResult:
    score: float
    is_anomalous: bool
    backend: str
    heatmap: object | None = None  # np.ndarray (H, W) float32 in [0, 1] when available


@dataclass(frozen=True)
class InspectionResult:
    splice_class: SpliceClass
    passed: bool
    reasons: tuple[str, ...]
    localisation: Localisation
    measurement: Measurement | None
    anomaly: AnomalyResult | None
    latency_ms: float

    def to_dict(self) -> dict:
        d = {
            "splice_class": self.splice_class.value,
            "passed": self.passed,
            "reasons": list(self.reasons),
            "latency_ms": round(self.latency_ms, 2),
            "localisation": {
                "backend": self.localisation.backend,
                "confidence": round(self.localisation.confidence, 4),
                "strip_x1": self.localisation.strip_x1,
                "strip_x2": self.localisation.strip_x2,
                "splice_box": asdict(self.localisation.splice_box)
                if self.localisation.splice_box
                else None,
            },
            "measurement": None,
            "anomaly": None,
        }
        if self.measurement:
            m = self.measurement
            d["measurement"] = {
                "kind": m.kind,
                "overlap_mm": round(m.overlap_mm, 2),
                "gap_mm": round(m.gap_mm, 2),
                "overlap_min_mm": round(m.overlap_min_mm, 2),
                "overlap_max_mm": round(m.overlap_max_mm, 2),
                "angle_deg": round(m.angle_deg, 2),
                "px_per_mm": round(m.px_per_mm, 4),
                "valid_segments": m.valid_segments,
            }
        if self.anomaly:
            d["anomaly"] = {
                "score": round(self.anomaly.score, 4),
                "is_anomalous": self.anomaly.is_anomalous,
                "backend": self.anomaly.backend,
            }
        return d
