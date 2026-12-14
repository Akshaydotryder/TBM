# TBM — AI Splice Inspection for Tire Building Machines

A camera watches the tire building drum, **finds every ply splice, measures overlap / gap in mm**, and flags
`OPEN_SPLICE`, `EXCESS_OVERLAP`, `UNDER_OVERLAP`, `ANGLED_SPLICE` and `FOLD_WRINKLE` — live, on a laptop GPU.

- Plan: [PLAN.md](PLAN.md) · Research: [reports/](reports/) · Parked use cases: [BACKUP_USE_CASES.md](BACKUP_USE_CASES.md)

---

## Quick start (Windows, any laptop)

```powershell
# 1. one-time setup (Python 3.11 venv, GPU PyTorch if an NVIDIA GPU exists, deps, demo data, tests)
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
#    no Python 3.11 yet?   ... setup.ps1 -InstallPython
#    no NVIDIA GPU?        ... works automatically on CPU (or force with -Cpu)

# 2. start the server + dashboard (opens the browser)
powershell -ExecutionPolicy Bypass -File scripts\start.ps1
#    open on phones/tablets on the same Wi-Fi:   ... start.ps1 -Lan
#    other port / camera:                         ... start.ps1 -Port 8080 -Camera 1
```

Dashboard: `http://127.0.0.1:8000/` · API docs (OpenAPI): `http://127.0.0.1:8000/docs`

Dashboard tabs: **Live** (webcam / video / image folder with overlay), **Synthetic test** (generate a splice of
any defect class and compare prediction vs ground truth), **Upload image**, **Events** (inspection log).

---

## How it works

```
frame ─► A. Localiser ─► B. Measurement (mm) ─► C. Anomaly (optional) ─► D. Decision ─► PASS / FAIL + reasons
         classical |      raking-light edges,     Anomalib (PatchCore /     tolerances from
         RF-DETR          per-band, angle fit      Dinomaly ...) on GOOD     config, temporal vote
```

| Stage | Module | Notes |
|---|---|---|
| A Localise | `src/tbm/vision/localiser.py` | `classical` (no training) or `rfdetr` (Apache-2.0, fine-tuned) |
| B Measure | `src/tbm/vision/measure.py` | overlap/gap in mm per column band, robust median, angle by line fit |
| C Anomaly | `src/tbm/anomaly/detector.py` | Anomalib model trained on GOOD crops; threshold calibrated at training |
| D Decide | `src/tbm/pipeline/decision.py` | spec tolerances, defect priority, multi-frame voting for live video |
| API | `src/tbm/api/app.py` | FastAPI on uvicorn (`python -m tbm.serve`), one error schema, request ids |
| Store | `src/tbm/storage/events.py` | SQLite event log, keyset pagination |

## Configuration — one file

Everything lives in **`config/settings.yaml`** (server, camera, calibration, tolerances, model backends, training,
synthetic data). Override any key per run with env vars: `TBM__SECTION__KEY=value`
(e.g. `TBM__SPEC__OVERLAP_MAX_MM=10`), or point to another file with `TBM_CONFIG=config/site.yaml`.
Invalid values are rejected at startup.

## Scripts

| Script | Purpose |
|---|---|
| `scripts/setup.ps1` | one-command setup (idempotent; `-Force`, `-Cpu`, `-InstallPython`, `-SkipTests`, `-SkipData`) |
| `scripts/start.ps1` | start server + open dashboard (`-Lan`, `-Port`, `-Camera`, `-Config`, `-Localiser`, `-Anomaly`, `-Cpu`) |
| `scripts/check_env.py` | Python / GPU / packages / config diagnostics |
| `scripts/generate_synthetic.py` | synthetic dataset: COCO (RF-DETR), anomaly crops, `meta.csv` ground truth |
| `scripts/train_anomaly.py` | train + calibrate Anomalib model on GPU (`--model`, `--benchmark`) |
| `scripts/train_localiser.py` | fine-tune RF-DETR splice localiser on GPU |
| `scripts/evaluate.py` | KPIs vs ground truth → `reports/evaluation_report.md` |
| `scripts/calibrate.py` | rig calibration: `grab`, `intrinsics`, `scale`, `manual` |
| `scripts/capture.py` | rig data capture with metadata (PLAN §5.4) |

## Development

```powershell
.venv\Scripts\python.exe -m pytest -q        # tests
.venv\Scripts\python.exe -m ruff check src tests scripts
```

Results so far: see [reports/evaluation_report.md](reports/evaluation_report.md) (synthetic data — validates the
pipeline; real-rig numbers come after data collection).

## Static concept demo (scripted detections)
A separate page that plays pre-annotated TBM clips (boxes + labels drawn with OpenCV) with an alerts panel that fires
only while the video plays and only when each detection is on screen. No model runs; detections are scripted in
`config/static_demo.yaml` (clips, boxes, timing, severity, text).

```powershell
powershell -ExecutionPolicy Bypass -File scripts\start_static_demo.ps1            # http://127.0.0.1:8090
powershell -ExecutionPolicy Bypass -File scripts\start_static_demo.ps1 -Rebuild   # after editing the YAML
```
Source videos are third-party downloads (not in git); rendered media goes to `demo_static/media/` (not in git).
