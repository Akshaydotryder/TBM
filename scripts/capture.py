"""Rig data capture (PLAN.md §5.4). Live preview with the current inspection overlay;
SPACE saves the raw frame + one metadata row; Q quits.

Example (one physical splice, measured with the caliper first):
    python scripts/capture.py --session S1 --cls OPEN_SPLICE --gap 4.2 --angle 0 \
        --light L1 --material EVA2 --splice-id 17

Files:  data/raw/<session>/<class>/<session>_<splice_id>_<n>.png
Meta :  data/meta/<session>.csv   (ground truth for scripts/evaluate.py after conversion)
"""

from __future__ import annotations

import argparse
import csv
import time
from datetime import UTC, datetime

import cv2

from tbm.capture.sources import open_source
from tbm.core.config import get_settings
from tbm.core.logging import configure_logging
from tbm.domain.models import SpliceClass
from tbm.pipeline.inspector import Inspector
from tbm.vision.overlay import draw_result

FIELDS = ["file", "session", "splice_id", "splice_class", "overlap_mm", "gap_mm", "overlap_min_mm",
          "overlap_max_mm", "angle_deg", "material", "layer", "light", "position_deg", "motion",
          "operator", "timestamp", "notes"]


def main() -> int:
    s = get_settings()
    configure_logging(s.logging)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--session", required=True, help="S1..S5 (S5 = locked test session)")
    ap.add_argument("--cls", required=True, choices=[c.value for c in SpliceClass if c is not SpliceClass.NO_SPLICE])
    ap.add_argument("--splice-id", required=True, help="one id per physical splice")
    ap.add_argument("--overlap", type=float, default=0.0, help="caliper mean overlap mm")
    ap.add_argument("--overlap-min", type=float, default=None)
    ap.add_argument("--overlap-max", type=float, default=None)
    ap.add_argument("--gap", type=float, default=0.0, help="caliper mean gap mm")
    ap.add_argument("--angle", type=float, default=0.0)
    ap.add_argument("--material", default="EVA2")
    ap.add_argument("--layer", default="1")
    ap.add_argument("--light", default="L1")
    ap.add_argument("--position", type=float, default=0.0, help="degrees from top-dead-centre")
    ap.add_argument("--motion", default="static")
    ap.add_argument("--operator", default="")
    ap.add_argument("--notes", default="")
    ap.add_argument("--source", default=None, help="camera override")
    ap.add_argument("--no-overlay", action="store_true")
    args = ap.parse_args()
    if args.overlap and args.gap:
        ap.error("give either --overlap or --gap, not both")

    out_dir = s.paths.raw_dir / args.session / args.cls
    out_dir.mkdir(parents=True, exist_ok=True)
    meta = s.paths.meta_dir / f"{args.session}.csv"
    meta.parent.mkdir(parents=True, exist_ok=True)
    new_file = not meta.exists()
    inspector = None if args.no_overlay else Inspector(s)
    src = open_source(s.camera, args.source)
    n = len(list(out_dir.glob(f"{args.session}_{args.splice_id}_*.png")))
    print("SPACE = save frame   Q = quit")
    try:
        with meta.open("a", newline="", encoding="utf-8") as fh:
            wr = csv.DictWriter(fh, fieldnames=FIELDS)
            if new_file:
                wr.writeheader()
            while True:
                frame = src.read()
                if frame is None:
                    break
                view = draw_result(frame, inspector.inspect(frame)) if inspector else frame.copy()
                cv2.putText(view, f"{args.session} {args.cls} id={args.splice_id} saved={n}",
                            (10, view.shape[0] - 15), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
                cv2.imshow("capture", view)
                k = cv2.waitKey(1) & 0xFF
                if k == ord(" "):
                    name = f"{args.session}_{args.splice_id}_{n:02d}.png"
                    cv2.imwrite(str(out_dir / name), frame)
                    wr.writerow({
                        "file": str((out_dir / name).relative_to(s.paths.data_dir)).replace("\\", "/"),
                        "session": args.session, "splice_id": args.splice_id, "splice_class": args.cls,
                        "overlap_mm": args.overlap, "gap_mm": args.gap,
                        "overlap_min_mm": args.overlap_min if args.overlap_min is not None else args.overlap,
                        "overlap_max_mm": args.overlap_max if args.overlap_max is not None else args.overlap,
                        "angle_deg": args.angle, "material": args.material, "layer": args.layer,
                        "light": args.light, "position_deg": args.position, "motion": args.motion,
                        "operator": args.operator,
                        "timestamp": datetime.now(UTC).isoformat(timespec="seconds"), "notes": args.notes,
                    })
                    fh.flush()
                    n += 1
                    time.sleep(0.15)
                elif k in (ord("q"), 27):
                    break
    finally:
        src.close()
        cv2.destroyAllWindows()
    print(f"{n} frames for splice {args.splice_id} in {out_dir}; metadata -> {meta}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
