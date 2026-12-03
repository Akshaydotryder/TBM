"""Generate the synthetic splice dataset (COCO for RF-DETR, crops for Anomalib, meta.csv).

Usage:
    python scripts/generate_synthetic.py --n 2000
    python scripts/generate_synthetic.py --n 300 --out data/synthetic_small --seed 7
"""

from __future__ import annotations

import argparse
from pathlib import Path

from tbm.core.config import PROJECT_ROOT, get_settings
from tbm.core.logging import configure_logging
from tbm.datasets.synthetic_export import export_synthetic


def main() -> int:
    s = get_settings()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--n", type=int, default=s.synthetic.default_count, help="number of images")
    ap.add_argument("--out", type=Path, default=s.paths.synthetic_dir, help="output folder")
    ap.add_argument("--seed", type=int, default=None, help="override synthetic.seed")
    args = ap.parse_args()
    if args.n < 10:
        ap.error("--n must be >= 10")
    configure_logging(s.logging)
    out = args.out if args.out.is_absolute() else PROJECT_ROOT / args.out
    summary = export_synthetic(s, args.n, out, seed=args.seed)
    print(f"Wrote {args.n} images to {summary.out_dir}")
    for split, c in summary.counts.items():
        print(f"  {split:<5}: {sum(c.values()):>5}  {dict(sorted(c.items()))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
