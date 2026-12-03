"""Train + calibrate the Stage C anomaly model (Anomalib) on GOOD splice crops.

Usage:
    python scripts/train_anomaly.py                       # model from config (anomaly.model)
    python scripts/train_anomaly.py --model dinomaly --epochs 10
    python scripts/train_anomaly.py --benchmark           # train + compare all supported models
Then enable it:  anomaly.backend: anomalib  and  anomaly.weights: models/anomaly/<model>.pt
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from tbm.core.config import PROJECT_ROOT, get_settings, load_settings
from tbm.core.logging import configure_logging
from tbm.training.anomaly import _MODEL_CLASSES, train_anomaly

DEFAULT_EPOCHS = {"patchcore": 1, "anomaly_dino": 1, "dinomaly": 15, "efficient_ad": 15}


def main() -> int:
    s = get_settings()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", choices=sorted(_MODEL_CLASSES), default=s.anomaly.model)
    ap.add_argument("--data", type=Path, default=s.paths.synthetic_dir / "anomaly")
    ap.add_argument("--epochs", type=int, default=None, help="override anomaly.train.max_epochs")
    ap.add_argument("--benchmark", action="store_true", help="train every supported model and compare")
    args = ap.parse_args()
    configure_logging(s.logging)
    data = args.data if args.data.is_absolute() else PROJECT_ROOT / args.data

    models = sorted(_MODEL_CLASSES) if args.benchmark else [args.model]
    results = []
    for m in models:
        epochs = args.epochs or (DEFAULT_EPOCHS[m] if args.benchmark else s.anomaly.train.max_epochs)
        run_settings = load_settings(environ={**_env(), "TBM__ANOMALY__TRAIN__MAX_EPOCHS": str(epochs)})
        print(f"\n=== Training {m} ({epochs} epoch(s)) ===")
        try:
            r = train_anomaly(run_settings, data, m)
            results.append(asdict(r))
            print(json.dumps(asdict(r), indent=2))
        except Exception as exc:  # keep benchmarking other models
            print(f"!! {m} failed: {type(exc).__name__}: {exc}")
            if not args.benchmark:
                raise
    if len(results) > 1:
        out = s.paths.reports_dir / "anomaly_benchmark.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(results, indent=2), encoding="utf-8")
        print(f"\n{'model':<14}{'AUROC':>8}{'recall':>8}{'FPR':>7}{'ms':>8}{'train s':>9}")
        for r in sorted(results, key=lambda r: -r["test_auroc"]):
            print(f"{r['model']:<14}{r['test_auroc']:>8.3f}{r['test_recall']:>8.2f}{r['test_fpr']:>7.2f}"
                  f"{r['mean_latency_ms']:>8.1f}{r['train_seconds']:>9.0f}")
        print(f"Saved {out}")
    return 0


def _env() -> dict[str, str]:
    import os

    return dict(os.environ)


if __name__ == "__main__":
    raise SystemExit(main())
