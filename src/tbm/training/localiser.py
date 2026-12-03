"""Stage A training: fine-tune RF-DETR (Apache-2.0 Nano/Small/Medium) on the COCO
splice dataset and copy the best checkpoint to ``localiser.rfdetr.weights``."""

from __future__ import annotations

import shutil
import time
from dataclasses import dataclass
from pathlib import Path

from tbm.core.config import Settings
from tbm.core.device import resolve_device
from tbm.core.errors import InvalidInputError, ModelNotAvailableError
from tbm.core.logging import get_logger

log = get_logger(__name__)

_VARIANTS = {"nano": "RFDETRNano", "small": "RFDETRSmall", "medium": "RFDETRMedium"}
_BEST_NAMES = ("checkpoint_best_total.pth", "checkpoint_best_ema.pth", "checkpoint_best_regular.pth")


@dataclass(frozen=True)
class LocaliserTrainReport:
    variant: str
    weights: str
    epochs: int
    train_seconds: float
    run_dir: str


def train_localiser(settings: Settings, dataset_dir: Path, epochs: int | None = None) -> LocaliserTrainReport:
    rc = settings.localiser.rfdetr
    tc = settings.training.localiser
    if not (dataset_dir / "train" / "_annotations.coco.json").exists():
        raise InvalidInputError(f"{dataset_dir} is not a COCO dataset (train/_annotations.coco.json missing)")
    try:
        import rfdetr
    except ImportError as exc:
        raise ModelNotAvailableError("rfdetr is not installed") from exc

    device = resolve_device(settings.device.prefer)
    run_dir = settings.paths.runs_dir / f"localiser_{rc.variant}_{time.strftime('%Y%m%d_%H%M%S')}"
    run_dir.mkdir(parents=True, exist_ok=True)
    model = getattr(rfdetr, _VARIANTS[rc.variant])(resolution=rc.resolution, device=device)
    n_epochs = epochs or tc.epochs
    t0 = time.perf_counter()
    model.train(
        dataset_dir=str(dataset_dir),
        epochs=n_epochs,
        batch_size=tc.batch_size,
        grad_accum_steps=tc.grad_accum_steps,
        lr=tc.lr,
        output_dir=str(run_dir),
        num_workers=0,  # Windows-safe
        tensorboard=False,
        early_stopping=True,
        early_stopping_patience=tc.early_stopping_patience,
        class_names=["splice"],
    )
    secs = time.perf_counter() - t0

    best = next((run_dir / n for n in _BEST_NAMES if (run_dir / n).exists()), None)
    if best is None:
        cands = sorted(run_dir.rglob("*.pth"), key=lambda p: p.stat().st_mtime)
        if not cands:
            raise ModelNotAvailableError(f"RF-DETR training produced no checkpoint in {run_dir}")
        best = cands[-1]
    rc.weights.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(best, rc.weights)
    report = LocaliserTrainReport(rc.variant, str(rc.weights), n_epochs, round(secs, 1), str(run_dir))
    log.info("Localiser trained", extra=report.__dict__)
    return report
