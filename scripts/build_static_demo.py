"""Build the static (scripted) TBM demo: cut clips, draw detections with OpenCV,
export H.264 MP4s + alert thumbnails + demo_static/media/demo_data.js.

Everything is driven by config/static_demo.yaml (clips, events, boxes, timing).

Usage:  python scripts/build_static_demo.py [--config config/static_demo.yaml] [--only c1,c3]
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]

COLORS = {  # BGR
    "info": (90, 200, 60),
    "ref": (230, 200, 0),
    "warn": (0, 170, 255),
    "critical": (50, 50, 235),
}
FONT = cv2.FONT_HERSHEY_SIMPLEX


# ----------------------------------------------------------------- geometry
def fit_frame(frame: np.ndarray, w: int, h: int) -> np.ndarray:
    fh, fw = frame.shape[:2]
    s = min(w / fw, h / fh)
    img = cv2.resize(frame, (round(fw * s), round(fh * s)), interpolation=cv2.INTER_CUBIC if s > 1 else cv2.INTER_AREA)
    out = np.zeros((h, w, 3), np.uint8)
    y, x = (h - img.shape[0]) // 2, (w - img.shape[1]) // 2
    out[y:y + img.shape[0], x:x + img.shape[1]] = img
    return out


def camera_motion(frames: list[np.ndarray]) -> list[np.ndarray]:
    """Cumulative 3x3 transforms C[i] mapping frame-0 coords -> frame-i coords (similarity, RANSAC)."""
    cum = [np.eye(3)]
    prev = cv2.cvtColor(cv2.resize(frames[0], None, fx=0.5, fy=0.5), cv2.COLOR_BGR2GRAY)
    for f in frames[1:]:
        cur = cv2.cvtColor(cv2.resize(f, None, fx=0.5, fy=0.5), cv2.COLOR_BGR2GRAY)
        a = np.eye(3)
        pts = cv2.goodFeaturesToTrack(prev, maxCorners=400, qualityLevel=0.01, minDistance=8)
        if pts is not None and len(pts) >= 12:
            nxt, st, _ = cv2.calcOpticalFlowPyrLK(prev, cur, pts, None, winSize=(21, 21), maxLevel=3)
            good = st.ravel() == 1
            if good.sum() >= 12:
                m, inl = cv2.estimateAffinePartial2D(pts[good], nxt[good], method=cv2.RANSAC, ransacReprojThreshold=2.0)
                if m is not None and inl is not None and inl.sum() >= 10:
                    m = m.copy()
                    m[:, 2] *= 2.0  # half-res -> full-res translation
                    a[:2] = m
        cum.append(a @ cum[-1])
        prev = cur
    return cum


def transform_box(box: list[float], m: np.ndarray, w: int, h: int) -> tuple[int, int, int, int]:
    x1, y1, x2, y2 = box
    pts = np.array([[x1, y1, 1], [x2, y1, 1], [x1, y2, 1], [x2, y2, 1]], float) @ m.T
    xs, ys = pts[:, 0] / pts[:, 2], pts[:, 1] / pts[:, 2]
    # keep boxes fully visible: inside the frame and below the 34 px HUD bar
    return (int(np.clip(xs.min(), 3, w - 12)), int(np.clip(ys.min(), 40, h - 12)),
            int(np.clip(xs.max(), 12, w - 4)), int(np.clip(ys.max(), 50, h - 4)))


def interp_keyframes(kfs: list, t: float) -> list[float]:
    if t <= kfs[0][0]:
        return kfs[0][1]
    for (ta, ba), (tb, bb) in zip(kfs, kfs[1:], strict=False):
        if ta <= t <= tb:
            u = (t - ta) / max(tb - ta, 1e-6)
            return [a + (b - a) * u for a, b in zip(ba, bb, strict=True)]
    return kfs[-1][1]


# ----------------------------------------------------------------- drawing
def corner_box(img, b, color, thick=2, frac=0.18):
    x1, y1, x2, y2 = b
    lx, ly = max(8, int((x2 - x1) * frac)), max(8, int((y2 - y1) * frac))
    overlay = img.copy()
    cv2.rectangle(overlay, (x1, y1), (x2, y2), color, 1)
    cv2.addWeighted(overlay, 0.45, img, 0.55, 0, img)
    for (cx, cy, dx, dy) in ((x1, y1, 1, 1), (x2, y1, -1, 1), (x1, y2, 1, -1), (x2, y2, -1, -1)):
        cv2.line(img, (cx, cy), (cx + dx * lx, cy), color, thick + 1, cv2.LINE_AA)
        cv2.line(img, (cx, cy), (cx, cy + dy * ly), color, thick + 1, cv2.LINE_AA)


def tag(img, text, x, y, color, scale=0.55):
    (tw, th), _ = cv2.getTextSize(text, FONT, scale, 1)
    y = max(th + 8, y)
    x = int(np.clip(x, 0, img.shape[1] - tw - 10))
    cv2.rectangle(img, (x, y - th - 8), (x + tw + 10, y + 2), color, -1)
    cv2.putText(img, text, (x + 5, y - 4), FONT, scale, (255, 255, 255), 1, cv2.LINE_AA)


def draw_hud(img, cfg, clip, t_rel, n_crit, n_warn):
    h, w = img.shape[:2]
    band = img.copy()
    cv2.rectangle(band, (0, 0), (w, 34), (15, 15, 15), -1)
    cv2.addWeighted(band, 0.65, img, 0.35, 0, img)
    cv2.circle(img, (16, 17), 6, (40, 40, 230), -1)
    cv2.putText(img, f"{cfg['station']}  |  {clip['camera']}  |  AI VISION  |  {clip['usecase'].upper()}",
                (30, 23), FONT, 0.52, (235, 235, 235), 1, cv2.LINE_AA)
    stamp = f"T+{t_rel:05.2f}s   DEFECTS {n_crit}   WARN {n_warn}"
    (tw, _), _ = cv2.getTextSize(stamp, FONT, 0.52, 1)
    cv2.putText(img, stamp, (w - tw - 12, 23), FONT, 0.52, (235, 235, 235), 1, cv2.LINE_AA)


# ----------------------------------------------------------------- build
def read_clip(path: Path, start: float, end: float, fps: int, w: int, h: int) -> list[np.ndarray]:
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise SystemExit(f"cannot open {path}")
    src_fps = cap.get(cv2.CAP_PROP_FPS) or 25
    cap.set(cv2.CAP_PROP_POS_MSEC, start * 1000)
    frames, n = [], int(round((end - start) * fps))
    for i in range(n):
        target = start + i / fps
        while cap.get(cv2.CAP_PROP_POS_MSEC) / 1000 < target - 0.5 / src_fps:
            if not cap.grab():
                break
        ok, f = cap.read()
        if not ok:
            break
        frames.append(fit_frame(f, w, h))
    cap.release()
    return frames


def event_box(ev, t_abs, cum, idx_of, w, h):
    if ev.get("follow", "camera") == "camera" and "box" in ev:
        i_at, i_now = idx_of(ev["at"]), idx_of(t_abs)
        m = cum[i_now] @ np.linalg.inv(cum[i_at])
        return transform_box(ev["box"], m, w, h)
    kfs = ev.get("keyframes") or [[ev.get("at", ev["start"]), ev["box"]]]
    return transform_box(interp_keyframes(kfs, t_abs), np.eye(3), w, h)


def build_clip(cfg, clip, out_dir: Path, ffmpeg: str) -> dict:
    fps, w, h = cfg["fps"], cfg["width"], cfg["height"]
    frames = read_clip(ROOT / clip["source"], clip["start"], clip["end"], fps, w, h)
    if not frames:
        raise SystemExit(f"{clip['id']}: no frames read")
    print(f"[{clip['id']}] {len(frames)} frames - estimating camera motion ...")
    cum = camera_motion(frames)

    def idx_of(t_abs):
        return int(np.clip(round((t_abs - clip["start"]) * fps), 0, len(frames) - 1))

    events = clip["events"]
    alerts, thumbs_done = [], set()
    tmp = Path(tempfile.mkdtemp())
    raw = tmp / f"{clip['id']}.avi"
    vw = cv2.VideoWriter(str(raw), cv2.VideoWriter_fourcc(*"MJPG"), fps, (w, h))
    for i, frame in enumerate(frames):
        t_abs = clip["start"] + i / fps
        img = frame.copy()
        active = [e for e in events if e["start"] <= t_abs <= e["end"]]
        n_crit = sum(1 for e in events if e["severity"] == "critical" and e["start"] <= t_abs)
        n_warn = sum(1 for e in events if e["severity"] == "warn" and e["start"] <= t_abs)
        for ev in active:
            b = event_box(ev, t_abs, cum, idx_of, w, h)
            color = COLORS[ev["severity"]]
            pulse = ev["severity"] == "critical" and int(t_abs * 4) % 2 == 0
            corner_box(img, b, color, 3 if pulse else 2)
            text = f"{ev['label']}  {ev.get('conf', 0.9):.2f}"
            tag(img, text, b[0], b[1] - 4 if b[1] > 66 else b[1] + 24, color)  # inside the box when at the top
            key = (clip["id"], events.index(ev))
            if key not in thumbs_done and t_abs >= ev["start"] + 0.25:  # thumbnail just after it appears
                thumbs_done.add(key)
                pad = 30
                crop = frame[max(0, b[1] - pad):min(h, b[3] + pad), max(0, b[0] - pad):min(w, b[2] + pad)].copy()
                if crop.size:
                    tb = (b[0] - max(0, b[0] - pad), b[1] - max(0, b[1] - pad),
                          b[2] - max(0, b[0] - pad), b[3] - max(0, b[1] - pad))
                    corner_box(crop, tb, color, 2)
                    s = 220 / max(crop.shape[:2])
                    crop = cv2.resize(crop, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
                    name = f"{clip['id']}_e{events.index(ev)}.jpg"
                    cv2.imwrite(str(out_dir / name), crop, [cv2.IMWRITE_JPEG_QUALITY, 85])
                    ev["_thumb"] = name
        if any(e["severity"] == "critical" for e in active) and int(t_abs * 4) % 2 == 0:
            cv2.rectangle(img, (0, 0), (w - 1, h - 1), COLORS["critical"], 6)
        draw_hud(img, cfg, clip, t_abs - clip["start"], n_crit, n_warn)
        vw.write(img)
    vw.release()

    mp4 = out_dir / f"{clip['id']}.mp4"
    subprocess.run([ffmpeg, "-v", "error", "-y", "-i", str(raw), "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-crf", "21", "-preset", "medium", "-movflags", "+faststart", str(mp4)], check=True)
    cv2.imwrite(str(out_dir / f"{clip['id']}_poster.jpg"), cv2.resize(frames[len(frames) // 3], (640, 360)))
    shutil.rmtree(tmp, ignore_errors=True)

    for k, ev in enumerate(events):
        alerts.append({
            "id": f"{clip['id']}-{k}", "label": ev["label"], "severity": ev["severity"],
            "t": round(ev["start"] - clip["start"], 2), "t_end": round(ev["end"] - clip["start"], 2),
            "conf": ev.get("conf"), "detail": ev.get("detail", ""), "thumb": ev.get("_thumb"),
        })
    return {"id": clip["id"], "title": clip["title"], "usecase": clip["usecase"], "camera": clip["camera"],
            "video": f"media/{mp4.name}", "poster": f"media/{clip['id']}_poster.jpg",
            "duration": round(len(frames) / fps, 2), "alerts": sorted(alerts, key=lambda a: a["t"])}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(ROOT / "config" / "static_demo.yaml"))
    ap.add_argument("--only", default="", help="comma-separated clip ids to rebuild")
    args = ap.parse_args()
    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        print("ffmpeg not found on PATH (install: winget install Gyan.FFmpeg)", file=sys.stderr)
        return 1
    out_dir = ROOT / cfg["output_dir"]
    out_dir.mkdir(parents=True, exist_ok=True)
    data_path = out_dir / "demo_data.js"
    only = {s for s in args.only.split(",") if s}

    previous = {}
    if only and data_path.exists():
        prev = json.loads(data_path.read_text(encoding="utf-8").split("=", 1)[1].rstrip().rstrip(";"))
        previous = {c["id"]: c for c in prev["clips"]}

    clips = []
    for clip in cfg["clips"]:
        src = ROOT / clip["source"]
        if not src.exists():
            print(f"[{clip['id']}] SKIP - source video missing: {clip['source']}")
            continue
        if only and clip["id"] not in only and clip["id"] in previous:
            clips.append(previous[clip["id"]])
            continue
        clips.append(build_clip(cfg, clip, out_dir, ffmpeg))

    data = {"station": cfg["station"], "show_disclaimer": cfg.get("show_disclaimer", True),
            "disclaimer_text": cfg.get("disclaimer_text", ""), "clips": clips}
    data_path.write_text("window.DEMO = " + json.dumps(data, indent=1) + ";\n", encoding="utf-8")
    print(f"wrote {len(clips)} clips -> {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
