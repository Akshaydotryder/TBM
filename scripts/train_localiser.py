"""Fine-tune the RF-DETR splice localiser (Stage A) on a COCO dataset.

Usage:
    python scripts/train_localiser.py                         # synthetic COCO, epochs from config
    python scripts/train_localiser.py --data data/rig_coco --epochs 50
Then enable it:  localiser.backend: rfdetr
"""

from __future__ import annotations

import argparse
from pathlib import Path

from tbm.core.config import PROJECT_ROOT, get_settings
from tbm.core.logging import configure_logging
from tbm.training.localiser import train_localiser


def main() -> int:
    s = get_settings()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", type=Path, default=s.paths.synthetic_dir / "coco")
    ap.add_argument("--epochs", type=int, default=None)
    args = ap.parse_args()
    configure_logging(s.logging)
    data = args.data if args.data.is_absolute() else PROJECT_ROOT / args.data
    r = train_localiser(s, data, args.epochs)
    print(f"Trained RF-DETR {r.variant} for {r.epochs} epochs in {r.train_seconds:.0f}s -> {r.weights}")
    print("Enable with:  localiser.backend: rfdetr   (config/settings.yaml)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
