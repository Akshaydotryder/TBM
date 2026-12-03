"""Centralised, typed configuration.

Single source of truth: ``config/settings.yaml``. Every value can be overridden
by environment variables of the form ``TBM__SECTION__KEY`` (nested with ``__``)
and the file itself can be swapped with ``TBM_CONFIG=<path>``.

All modules receive their settings from :func:`get_settings` — nothing reads
YAML or environment variables directly.
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config" / "settings.yaml"
ENV_PREFIX = "TBM__"


class _Section(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class AppSettings(_Section):
    name: str = "TBM Splice Inspection"
    environment: Literal["dev", "demo", "prod"] = "dev"
    version: str = "0.1.0"


class ServerSettings(_Section):
    host: str = "127.0.0.1"
    port: int = Field(8000, ge=1, le=65535)
    workers: int = Field(1, ge=1)
    reload: bool = False
    cors_origins: list[str] = ["*"]
    max_upload_mb: int = Field(20, ge=1)
    request_timeout_s: int = Field(30, ge=1)


class LoggingSettings(_Section):
    level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    json_logs: bool = Field(True, alias="json")
    file: str = "logs/tbm.log"

    model_config = ConfigDict(extra="forbid", frozen=True, populate_by_name=True)


class PathSettings(_Section):
    data_dir: Path = Path("data")
    synthetic_dir: Path = Path("data/synthetic")
    raw_dir: Path = Path("data/raw")
    meta_dir: Path = Path("data/meta")
    models_dir: Path = Path("models")
    runs_dir: Path = Path("runs")
    reports_dir: Path = Path("reports")
    db_path: Path = Path("logs/events.sqlite")
    snapshots_dir: Path = Path("logs/snapshots")

    @field_validator("*", mode="after")
    @classmethod
    def _absolute(cls, v: Path) -> Path:
        return v if v.is_absolute() else (PROJECT_ROOT / v).resolve()


class DeviceSettings(_Section):
    prefer: Literal["cuda", "cpu"] = "cuda"


class CameraSettings(_Section):
    source: str = "0"
    demo_source: str = "data/synthetic/coco/test"
    black_frame_level: float = Field(8.0, ge=0, le=255)
    black_frame_count: int = Field(5, ge=1)
    width: int = 1280
    height: int = 720
    fps: int = Field(15, ge=1, le=120)
    loop_video: bool = True
    process_every_n: int = Field(2, ge=1)
    auto_exposure: bool = True
    exposure: float = -6


class CalibrationSettings(_Section):
    file: Path = Path("config/camera_calib.yaml")
    default_px_per_mm: float = Field(6.0, gt=0)
    checkerboard_cols: int = Field(9, ge=3)
    checkerboard_rows: int = Field(6, ge=3)
    checkerboard_square_mm: float = Field(10.0, gt=0)

    @field_validator("file", mode="after")
    @classmethod
    def _absolute(cls, v: Path) -> Path:
        return v if v.is_absolute() else (PROJECT_ROOT / v).resolve()


class SpecSettings(_Section):
    overlap_min_mm: float = Field(3.0, ge=0)
    overlap_max_mm: float = Field(8.0, gt=0)
    gap_max_mm: float = Field(0.0, ge=0)
    angle_max_deg: float = Field(5.0, gt=0)
    anomaly_enabled: bool = True
    min_frames_for_decision: int = Field(3, ge=1)

    @field_validator("overlap_max_mm")
    @classmethod
    def _max_gt_min(cls, v: float, info: Any) -> float:
        lo = info.data.get("overlap_min_mm", 0.0)
        if v <= lo:
            raise ValueError("overlap_max_mm must be greater than overlap_min_mm")
        return v


class RFDETRSettings(_Section):
    variant: Literal["nano", "small", "medium"] = "nano"
    weights: Path = Path("models/localiser/rfdetr_best.pth")
    confidence: float = Field(0.5, ge=0, le=1)
    resolution: int = Field(384, ge=128)

    @field_validator("weights", mode="after")
    @classmethod
    def _absolute(cls, v: Path) -> Path:
        return v if v.is_absolute() else (PROJECT_ROOT / v).resolve()


class LocaliserSettings(_Section):
    backend: Literal["auto", "classical", "rfdetr"] = "auto"
    roi_margin_mm: float = Field(6.0, ge=0)
    min_strip_width_frac: float = Field(0.15, gt=0, lt=1)
    min_activity_score: float = Field(6.0, gt=0)
    max_splice_extent_mm: float = Field(30.0, gt=0)
    rfdetr: RFDETRSettings = RFDETRSettings()


class MeasurementSettings(_Section):
    n_segments: int = Field(8, ge=1, le=64)
    smooth_sigma_px: float = Field(1.5, ge=0)
    band_px: int = Field(7, ge=1)
    gap_level: float = Field(0.5, gt=0, lt=1)
    gap_plateau: float = Field(0.75, gt=0, le=1.5)
    min_gap_mm: float = Field(1.0, gt=0)
    fold_spread_mm: float = Field(2.5, gt=0)
    edge_min_strength: float = Field(0.08, gt=0)
    min_edge_separation_px: int = Field(3, ge=1)
    shadow_search_mm: float = Field(1.5, gt=0)
    max_overlap_mm: float = Field(40.0, gt=0)
    segment_inlier_mm: float = Field(2.0, gt=0)


class AnomalyTrainSettings(_Section):
    max_epochs: int = Field(1, ge=1)
    batch_size: int = Field(8, ge=1)
    num_workers: int = Field(0, ge=0)
    max_images: int = Field(200, ge=10)


class AnomalySettings(_Section):
    backend: Literal["auto", "none", "anomalib"] = "auto"
    model: Literal["patchcore", "dinomaly", "efficient_ad", "anomaly_dino"] = "patchcore"
    weights: Path = Path("models/anomaly/patchcore.pt")
    image_size: int = Field(256, ge=64)
    threshold: float | None = Field(None, ge=0)
    target_fpr: float = Field(0.02, gt=0, lt=1)
    trust_local_weights: bool = True
    train: AnomalyTrainSettings = AnomalyTrainSettings()
    model_params: dict[str, dict] = {}

    @field_validator("weights", mode="after")
    @classmethod
    def _absolute(cls, v: Path) -> Path:
        return v if v.is_absolute() else (PROJECT_ROOT / v).resolve()


class SyntheticSettings(_Section):
    seed: int = 42
    default_count: int = Field(2000, ge=10)
    splits: dict[str, float] = {"train": 0.7, "valid": 0.15, "test": 0.15}
    image_width: int = Field(960, ge=128)
    image_height: int = Field(720, ge=128)
    px_per_mm: float = Field(6.0, gt=0)
    strip_width_frac: tuple[float, float] = (0.55, 0.8)
    drum_gray: tuple[int, int] = (175, 215)
    strip_gray: tuple[int, int] = (28, 55)
    noise_sigma: tuple[float, float] = (2.0, 6.0)
    blur_prob: float = Field(0.3, ge=0, le=1)
    brightness_jitter: float = Field(0.15, ge=0, le=1)
    raking_light: bool = True
    class_mix: dict[str, float] = {"GOOD": 1.0}


class LocaliserTrainSettings(_Section):
    epochs: int = Field(30, ge=1)
    batch_size: int = Field(4, ge=1)
    grad_accum_steps: int = Field(4, ge=1)
    lr: float = Field(1e-4, gt=0)
    early_stopping_patience: int = Field(8, ge=1)
    output_dir: Path = Path("models/localiser")

    @field_validator("output_dir", mode="after")
    @classmethod
    def _absolute(cls, v: Path) -> Path:
        return v if v.is_absolute() else (PROJECT_ROOT / v).resolve()


class TrainingSettings(_Section):
    localiser: LocaliserTrainSettings = LocaliserTrainSettings()


class EvaluationSettings(_Section):
    output_report: Path = Path("reports/evaluation_report.md")

    @field_validator("output_report", mode="after")
    @classmethod
    def _absolute(cls, v: Path) -> Path:
        return v if v.is_absolute() else (PROJECT_ROOT / v).resolve()


class Settings(_Section):
    app: AppSettings = AppSettings()
    server: ServerSettings = ServerSettings()
    logging: LoggingSettings = LoggingSettings()
    paths: PathSettings = PathSettings()
    device: DeviceSettings = DeviceSettings()
    camera: CameraSettings = CameraSettings()
    calibration: CalibrationSettings = CalibrationSettings()
    spec: SpecSettings = SpecSettings()
    localiser: LocaliserSettings = LocaliserSettings()
    measurement: MeasurementSettings = MeasurementSettings()
    anomaly: AnomalySettings = AnomalySettings()
    synthetic: SyntheticSettings = SyntheticSettings()
    training: TrainingSettings = TrainingSettings()
    evaluation: EvaluationSettings = EvaluationSettings()


def _coerce(value: str) -> Any:
    """Parse an env-var string with YAML rules (numbers, bools, lists).
    Empty string stays an empty string (YAML would turn it into null)."""
    if value.strip() == "":
        return ""
    try:
        return yaml.safe_load(value)
    except yaml.YAMLError:
        return value


def _apply_env_overrides(data: dict[str, Any], environ: dict[str, str]) -> dict[str, Any]:
    for key, raw in environ.items():
        if not key.startswith(ENV_PREFIX):
            continue
        parts = [p.lower() for p in key[len(ENV_PREFIX):].split("__") if p]
        if not parts:
            continue
        node = data
        for part in parts[:-1]:
            node = node.setdefault(part, {})
            if not isinstance(node, dict):
                raise ValueError(f"Env override {key} targets a non-section value")
        node[parts[-1]] = _coerce(raw)
    return data


def load_settings(path: Path | None = None, environ: dict[str, str] | None = None) -> Settings:
    """Load settings from YAML + environment overrides and validate them."""
    environ = dict(os.environ if environ is None else environ)
    cfg_path = Path(path or environ.get("TBM_CONFIG") or DEFAULT_CONFIG_PATH)
    if not cfg_path.is_absolute():
        cfg_path = PROJECT_ROOT / cfg_path
    data: dict[str, Any] = {}
    if cfg_path.exists():
        with cfg_path.open(encoding="utf-8") as fh:
            data = yaml.safe_load(fh) or {}
    data = _apply_env_overrides(data, environ)
    return Settings.model_validate(data)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Process-wide settings singleton."""
    return load_settings()
