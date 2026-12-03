"""Draw inspection results onto frames for the dashboard."""

from __future__ import annotations

import math

import cv2
import numpy as np

from tbm.domain.models import InspectionResult, SpliceClass

GREEN = (60, 200, 60)
RED = (40, 40, 230)
AMBER = (0, 170, 255)
WHITE = (255, 255, 255)
CYAN = (230, 200, 0)


def _label(img: np.ndarray, text: str, org: tuple[int, int], color: tuple[int, int, int], scale: float = 0.7) -> None:
    (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, scale, 2)
    x, y = org
    cv2.rectangle(img, (x, y - th - 8), (x + tw + 8, y + 4), color, -1)
    cv2.putText(img, text, (x + 4, y - 2), cv2.FONT_HERSHEY_SIMPLEX, scale, WHITE, 2, cv2.LINE_AA)


def draw_result(image: np.ndarray, result: InspectionResult, show_heatmap: bool = True) -> np.ndarray:
    out = image.copy() if image.ndim == 3 else cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    h, w = out.shape[:2]
    loc = result.localisation
    cls = result.splice_class
    color = GREEN if result.passed else RED
    if cls is SpliceClass.NO_SPLICE:
        color = AMBER

    cv2.line(out, (loc.strip_x1, 0), (loc.strip_x1, h - 1), CYAN, 1)
    cv2.line(out, (loc.strip_x2 - 1, 0), (loc.strip_x2 - 1, h - 1), CYAN, 1)

    if loc.splice_box is not None:
        b = loc.splice_box
        if show_heatmap and result.anomaly is not None and result.anomaly.heatmap is not None:
            heat = np.asarray(result.anomaly.heatmap, dtype=np.float32)
            heat = cv2.resize(heat, (b.width, b.height))
            cmap = cv2.applyColorMap((heat * 255).astype(np.uint8), cv2.COLORMAP_JET).astype(np.float32)
            # only colour regions at/above the anomaly threshold (0.5 on the calibrated scale)
            alpha = (np.clip((heat - 0.45) / 0.3, 0.0, 1.0) * 0.6)[..., None]
            roi = out[b.y1:b.y2, b.x1:b.x2].astype(np.float32)
            out[b.y1:b.y2, b.x1:b.x2] = (roi * (1 - alpha) + cmap * alpha).astype(np.uint8)
        cv2.rectangle(out, (b.x1, b.y1), (b.x2 - 1, b.y2 - 1), color, 2)

    m = result.measurement
    if m is not None:
        for seg in m.segments:
            if seg.kind == "none" or math.isnan(seg.edge_top_px):
                continue
            x = int(seg.x_center)
            c = RED if seg.kind == "gap" else GREEN
            cv2.line(out, (x - 6, int(seg.edge_top_px)), (x + 6, int(seg.edge_top_px)), c, 2)
            cv2.line(out, (x - 6, int(seg.edge_bottom_px)), (x + 6, int(seg.edge_bottom_px)), c, 2)
            cv2.line(out, (x, int(seg.edge_top_px)), (x, int(seg.edge_bottom_px)), c, 1)

    if cls is SpliceClass.NO_SPLICE:
        title = "NO SPLICE IN VIEW"
    else:
        title = f"{'PASS' if result.passed else 'FAIL'}  {cls.value}"
    _label(out, title, (10, 34), color, 0.9)
    y = 70
    if m is not None and m.kind != "none":
        val = f"overlap {m.overlap_mm:.1f} mm" if m.kind == "overlap" else f"GAP {m.gap_mm:.1f} mm"
        _label(out, f"{val}   angle {m.angle_deg:+.1f} deg", (10, y), (60, 60, 60), 0.6)
        y += 32
    if result.anomaly is not None:
        _label(out, f"anomaly {result.anomaly.score:.2f}", (10, y), (60, 60, 60), 0.6)
        y += 32
    _label(out, f"{result.latency_ms:.0f} ms", (w - 110, 34), (60, 60, 60), 0.6)
    return out


def encode_jpeg(image: np.ndarray, quality: int = 85) -> bytes:
    ok, buf = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, quality])
    if not ok:
        raise ValueError("JPEG encoding failed")
    return buf.tobytes()
