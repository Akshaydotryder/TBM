"""Camera calibration for the rig -> writes calibration.file (config/camera_calib.yaml).

Modes:
  1. Grab checkerboard images live from the camera (SPACE = grab, ENTER = done, Q = quit):
       python scripts/calibrate.py grab --out data/calib
  2. Lens intrinsics from >= 5 checkerboard images (various poses):
       python scripts/calibrate.py intrinsics --images data/calib
  3. Scale (px/mm) from one image with the checkerboard lying ON the drum at top-dead-centre:
       python scripts/calibrate.py scale --image data/calib/on_drum.png
  4. Quick scale from a known distance (e.g. two ruler marks 100 mm apart measured in pixels):
       python scripts/calibrate.py manual --pixels 612 --mm 100

Checkerboard size comes from config (calibration.checkerboard_*).
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path

import cv2

from tbm.capture.sources import IMAGE_EXTS, open_source
from tbm.core.config import PROJECT_ROOT, get_settings
from tbm.core.logging import configure_logging
from tbm.vision.calibration import (
    Calibration,
    calibrate_intrinsics,
    find_checkerboard,
    load_calibration,
    scale_from_checkerboard,
)


def _abs(p: Path) -> Path:
    return p if p.is_absolute() else PROJECT_ROOT / p


def cmd_grab(args, s) -> int:
    out = _abs(args.out)
    out.mkdir(parents=True, exist_ok=True)
    cfg = s.calibration
    src = open_source(s.camera, args.source)
    n = 0
    print("SPACE = grab   ENTER = done   Q = quit")
    try:
        while True:
            frame = src.read()
            if frame is None:
                break
            view = frame.copy()
            corners = find_checkerboard(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY),
                                        cfg.checkerboard_cols, cfg.checkerboard_rows)
            if corners is not None:
                cv2.drawChessboardCorners(view, (cfg.checkerboard_cols, cfg.checkerboard_rows), corners, True)
            cv2.putText(view, f"grabbed {n}  board {'FOUND' if corners is not None else 'not found'}",
                        (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0) if corners is not None else (0, 0, 255), 2)
            cv2.imshow("calibrate - grab", view)
            k = cv2.waitKey(1) & 0xFF
            if k == ord(" ") and corners is not None:
                cv2.imwrite(str(out / f"calib_{time.strftime('%Y%m%d_%H%M%S')}_{n:02d}.png"), frame)
                n += 1
            elif k in (13, 10):
                break
            elif k in (ord("q"), 27):
                return 1
    finally:
        src.close()
        cv2.destroyAllWindows()
    print(f"Saved {n} images to {out}")
    return 0


def cmd_intrinsics(args, s) -> int:
    cfg = s.calibration
    files = sorted(p for p in _abs(args.images).iterdir() if p.suffix.lower() in IMAGE_EXTS)
    imgs = [cv2.imread(str(p)) for p in files]
    mtx, dist, rms = calibrate_intrinsics(imgs, cfg.checkerboard_cols, cfg.checkerboard_rows,
                                          cfg.checkerboard_square_mm)
    current = load_calibration(cfg)
    Calibration(px_per_mm=current.px_per_mm, camera_matrix=mtx, dist_coeffs=dist).to_yaml(cfg.file)
    print(f"Intrinsics from {len(imgs)} images, RMS reprojection error {rms:.3f} px -> {cfg.file}")
    if rms > 1.0:
        print("!! RMS > 1 px: retake images (sharper, more poses, flatter board)")
    return 0


def cmd_scale(args, s) -> int:
    cfg = s.calibration
    current = load_calibration(cfg)
    img = cv2.imread(str(_abs(args.image)))
    if img is None:
        raise SystemExit(f"Cannot read {args.image}")
    img = current.undistort(img)
    ppm = scale_from_checkerboard(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), cfg.checkerboard_cols,
                                  cfg.checkerboard_rows, cfg.checkerboard_square_mm)
    Calibration(ppm, current.camera_matrix, current.dist_coeffs).to_yaml(cfg.file)
    print(f"Scale {ppm:.4f} px/mm -> {cfg.file}")
    return 0


def cmd_manual(args, s) -> int:
    cfg = s.calibration
    if args.pixels <= 0 or args.mm <= 0:
        raise SystemExit("--pixels and --mm must be positive")
    current = load_calibration(cfg)
    ppm = args.pixels / args.mm
    Calibration(ppm, current.camera_matrix, current.dist_coeffs).to_yaml(cfg.file)
    print(f"Scale {ppm:.4f} px/mm -> {cfg.file}")
    return 0


def main() -> int:
    s = get_settings()
    configure_logging(s.logging)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("grab")
    g.add_argument("--out", type=Path, default=Path("data/calib"))
    g.add_argument("--source", default=None)
    i = sub.add_parser("intrinsics")
    i.add_argument("--images", type=Path, default=Path("data/calib"))
    sc = sub.add_parser("scale")
    sc.add_argument("--image", type=Path, required=True)
    m = sub.add_parser("manual")
    m.add_argument("--pixels", type=float, required=True)
    m.add_argument("--mm", type=float, required=True)
    args = ap.parse_args()
    return {"grab": cmd_grab, "intrinsics": cmd_intrinsics, "scale": cmd_scale, "manual": cmd_manual}[args.cmd](args, s)


if __name__ == "__main__":
    raise SystemExit(main())
