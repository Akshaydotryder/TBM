"""Evaluate the full pipeline on a labelled dataset and write reports/evaluation_report.md.

Usage:
    python scripts/evaluate.py                              # synthetic test split, backends from config
    python scripts/evaluate.py --split valid --anomaly anomalib --localiser rfdetr
"""

from __future__ import annotations

import argparse
import json
import os
from dataclasses import asdict
from pathlib import Path

from tbm.core.config import PROJECT_ROOT, get_settings, load_settings
from tbm.core.logging import configure_logging
from tbm.evaluation.evaluate import evaluate, render_markdown
from tbm.pipeline.inspector import Inspector


def main() -> int:
    base = get_settings()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", type=Path, default=base.paths.synthetic_dir)
    ap.add_argument("--split", default="test", choices=["train", "valid", "test"])
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--localiser", choices=["auto", "classical", "rfdetr"], default=None)
    ap.add_argument("--anomaly", choices=["auto", "none", "anomalib"], default=None)
    ap.add_argument("--out", type=Path, default=base.evaluation.output_report)
    args = ap.parse_args()

    env = dict(os.environ)
    if args.localiser:
        env["TBM__LOCALISER__BACKEND"] = args.localiser
    if args.anomaly:
        env["TBM__ANOMALY__BACKEND"] = args.anomaly
    s = load_settings(environ=env)
    configure_logging(s.logging)
    data = args.data if args.data.is_absolute() else PROJECT_ROOT / args.data

    res = evaluate(Inspector(s), data, args.split, args.limit)
    md = render_markdown(res, data)
    out = args.out if args.out.is_absolute() else PROJECT_ROOT / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(md, encoding="utf-8")
    out.with_suffix(".json").write_text(json.dumps(asdict(res), indent=2, default=str), encoding="utf-8")
    print(md)
    print(f"Saved {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
