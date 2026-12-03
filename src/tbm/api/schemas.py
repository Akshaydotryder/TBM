"""API contract (request/response schemas). Source of truth for OpenAPI."""

from __future__ import annotations

from pydantic import BaseModel, Field

from tbm.domain.models import SpliceClass


class ErrorBody(BaseModel):
    code: str
    message: str
    details: dict = {}
    request_id: str


class ErrorResponse(BaseModel):
    error: ErrorBody


class BBoxOut(BaseModel):
    x1: int
    y1: int
    x2: int
    y2: int


class LocalisationOut(BaseModel):
    backend: str
    confidence: float
    strip_x1: int
    strip_x2: int
    splice_box: BBoxOut | None


class MeasurementOut(BaseModel):
    kind: str
    overlap_mm: float
    gap_mm: float
    overlap_min_mm: float
    overlap_max_mm: float
    angle_deg: float
    px_per_mm: float
    valid_segments: int


class AnomalyOut(BaseModel):
    score: float
    is_anomalous: bool
    backend: str


class InspectionOut(BaseModel):
    splice_class: SpliceClass
    passed: bool
    reasons: list[str]
    latency_ms: float
    localisation: LocalisationOut
    measurement: MeasurementOut | None
    anomaly: AnomalyOut | None


class InspectResponse(BaseModel):
    event_id: str | None
    result: InspectionOut
    annotated_jpeg_b64: str | None = None


class SyntheticRequest(BaseModel):
    splice_class: SpliceClass | None = Field(None, description="Class to synthesise; random if omitted")
    seed: int | None = None


class SyntheticResponse(InspectResponse):
    ground_truth: dict


class EventOut(BaseModel):
    id: str
    created_at: str
    source: str
    splice_class: str
    passed: bool
    overlap_mm: float | None
    gap_mm: float | None
    angle_deg: float | None
    anomaly_score: float | None
    latency_ms: float
    payload: dict
    snapshot_path: str | None


class EventsPage(BaseModel):
    items: list[EventOut]
    next_before: str | None


class StreamStartRequest(BaseModel):
    source: str | None = Field(
        None, description="Webcam index, video path, image folder or 'demo'; default from config")


class StreamStatusOut(BaseModel):
    running: bool
    source: str | None
    frames_read: int
    frames_inspected: int
    fps: float
    last_result: dict | None
    last_confirmed: dict | None
    error: str | None
    warning: str | None = None
    counts: dict


class HealthOut(BaseModel):
    status: str
    version: str


class ReadyOut(BaseModel):
    ready: bool
    device: dict
    localiser: str
    anomaly: str
    px_per_mm: float
    calibration: str


class SpecOut(BaseModel):
    overlap_min_mm: float
    overlap_max_mm: float
    gap_max_mm: float
    angle_max_deg: float
    anomaly_enabled: bool
    min_frames_for_decision: int
