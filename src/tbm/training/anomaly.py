"""Stage C training: fit an Anomalib model on GOOD splice crops, export it, then
calibrate the decision threshold on the validation split (target false-alarm rate)
and report test metrics. The exported artifact carries its own threshold in a
sidecar JSON so inference never relies on a hand-typed number."""

from __future__ import annotations

import json
import shutil
import time
from dataclasses import asdict, dataclass
from pathlib import Path

import cv2
import numpy as np

from tbm.core.config import Settings
from tbm.core.device import resolve_device
from tbm.core.errors import InvalidInputError, ModelNotAvailableError
from tbm.core.logging import get_logger

log = get_logger(__name__)

_MODEL_CLASSES = {
    "patchcore": "Patchcore",
    "dinomaly": "Dinomaly",
    "efficient_ad": "EfficientAd",
    "anomaly_dino": "AnomalyDINO",
}


@dataclass(frozen=True)
class AnomalyTrainReport:
    model: str
    weights: str
    threshold: float
    val_fpr: float
    val_recall: float
    test_auroc: float
    test_recall: float
    test_fpr: float
    train_seconds: float
    mean_latency_ms: float


def _auroc(scores_good: np.ndarray, scores_bad: np.ndarray) -> float:
    """Rank-based AUROC (Mann-Whitney U); no sklearn dependency."""
    if len(scores_good) == 0 or len(scores_bad) == 0:
        return float("nan")
    allv = np.concatenate([scores_good, scores_bad])
    ranks = allv.argsort().argsort().astype(float) + 1
    r_bad = ranks[len(scores_good):].sum()
    n_g, n_b = len(scores_good), len(scores_bad)
    return float((r_bad - n_b * (n_b + 1) / 2) / (n_g * n_b))


def _images(folder: Path) -> list[Path]:
    return sorted(p for p in folder.glob("*.png"))


def _subset(src: Path, dst: Path, max_images: int, seed: int) -> Path:
    """Deterministic random subset of at most ``max_images`` training images."""
    files = _images(src)
    if len(files) <= max_images:
        return src
    rng = np.random.default_rng(seed)
    dst.mkdir(parents=True, exist_ok=True)
    for i in sorted(rng.choice(len(files), max_images, replace=False)):
        shutil.copy2(files[i], dst / files[i].name)
    return dst


def train_anomaly(settings: Settings, data_root: Path, model_name: str | None = None) -> AnomalyTrainReport:
    cfg = settings.anomaly
    name = model_name or cfg.model
    if name not in _MODEL_CLASSES:
        raise InvalidInputError(f"Unknown anomaly model '{name}'. Options: {sorted(_MODEL_CLASSES)}")
    for sub in ("train/good", "valid/good", "valid/defect", "test/good", "test/defect"):
        if not _images(data_root / sub):
            raise InvalidInputError(f"No images in {data_root / sub}. Run scripts/generate_synthetic.py first.")
    try:
        import anomalib.models as am
        from anomalib.data import Folder
        from anomalib.engine import Engine
    except ImportError as exc:
        raise ModelNotAvailableError("anomalib is not installed") from exc

    device = resolve_device(settings.device.prefer)
    tc = cfg.train
    run_dir = settings.paths.runs_dir / f"anomaly_{name}_{time.strftime('%Y%m%d_%H%M%S')}"
    train_dir = _subset(data_root / "train/good", run_dir / "train_good", tc.max_images, settings.synthetic.seed)
    datamodule = Folder(
        name="tbm_splice",
        root=data_root,
        normal_dir=train_dir,
        normal_test_dir=data_root / "valid/good",
        abnormal_dir=data_root / "valid/defect",
        train_batch_size=tc.batch_size,
        eval_batch_size=tc.batch_size,
        num_workers=tc.num_workers,
        val_split_mode="same_as_test",
        seed=settings.synthetic.seed,
    )
    model = getattr(am, _MODEL_CLASSES[name])(**cfg.model_params.get(name, {}))
    engine = Engine(
        max_epochs=tc.max_epochs,
        accelerator="gpu" if device == "cuda" else "cpu",
        devices=1,
        default_root_dir=str(run_dir),
        logger=False,
    )
    t0 = time.perf_counter()
    engine.fit(model=model, datamodule=datamodule)
    train_s = time.perf_counter() - t0

    export_dir = run_dir / "export"
    exported = engine.export(model=model, export_type="torch", export_root=export_dir)
    if exported is None or not Path(exported).exists():
        candidates = list(export_dir.rglob("*.pt"))
        if not candidates:
            raise ModelNotAvailableError("Anomalib export produced no .pt file")
        exported = candidates[0]

    out_dir = settings.paths.models_dir / "anomaly"
    out_dir.mkdir(parents=True, exist_ok=True)
    weights = out_dir / f"{name}.pt"
    shutil.copy2(exported, weights)

    # ---- threshold calibration on validation, metrics on test (held out) -----
    import os

    os.environ["TRUST_REMOTE_CODE"] = "1"  # our own freshly-exported file
    from anomalib.deploy import TorchInferencer

    inf = TorchInferencer(path=weights, device=device)

    def scores(folder: Path) -> tuple[np.ndarray, list[float]]:
        out, lat = [], []
        for p in _images(folder):
            rgb = cv2.cvtColor(cv2.imread(str(p)), cv2.COLOR_BGR2RGB)
            t = time.perf_counter()
            pred = inf.predict(rgb)
            lat.append((time.perf_counter() - t) * 1000)
            out.append(float(np.asarray(pred.pred_score.detach().cpu()).reshape(-1)[0]))
        return np.asarray(out), lat

    vg, _ = scores(data_root / "valid/good")
    vb, _ = scores(data_root / "valid/defect")
    # smallest threshold whose false-alarm rate on GOOD validation crops <= target
    thr = float(np.quantile(vg, 1.0 - cfg.target_fpr)) if len(vg) else 0.5
    tg, lat_g = scores(data_root / "test/good")
    tb, lat_b = scores(data_root / "test/defect")

    report = AnomalyTrainReport(
        model=name,
        weights=str(weights),
        threshold=thr,
        val_fpr=float(np.mean(vg >= thr)),
        val_recall=float(np.mean(vb >= thr)),
        test_auroc=_auroc(tg, tb),
        test_recall=float(np.mean(tb >= thr)),
        test_fpr=float(np.mean(tg >= thr)),
        train_seconds=round(train_s, 1),
        mean_latency_ms=float(np.mean(lat_g + lat_b)) if (lat_g or lat_b) else float("nan"),
    )
    sidecar = weights.with_suffix(".json")
    sidecar.write_text(json.dumps({**asdict(report), "image_size": cfg.image_size}, indent=2), encoding="utf-8")
    log.info("Anomaly model trained", extra=asdict(report))
    return report
