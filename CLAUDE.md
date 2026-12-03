# Tbm_PROJ — project memory

## Goal
AI vision demo for a **Tire Building Machine (TBM)** client. CEO (Suman Das) site visit **14 Dec 2026**; wants one working model running on the user's laptop. User works with colleague Prithwin. User is new to the tire domain.

## Decisions log
- 2026-12-03 — Research done (see `reports/`). No subagents: do all work inline.
- 2026-12-03 — **Focus = CEO's defect-detection use cases** (ply overlap/splice, misalignment, missing component, improper assembly). User will pick ONE to build.
- 2026-12-03 — 10 extra use cases parked as backup → `BACKUP_USE_CASES.md`.
- 2026-12-03 — **Chosen use case: #1 Ply splice / overlap inspection.** Full plan in `PLAN.md` (3-stage: RF-DETR localiser → OpenCV mm measurement → Anomalib anomaly → rule engine). User will say where to start.

- 2026-12-03 — No fixed dates: one continuous build (phases P0–P8 in PLAN.md §12).
- 2026-12-03 — **Built P0–P6**: central config (`config/settings.yaml`, env overrides `TBM__SECTION__KEY`), FastAPI+uvicorn (`python -m tbm.serve`), dashboard, synthetic generator, classical localiser, mm measurement, PatchCore anomaly (GPU, trains in ~25 s), RF-DETR training script, evaluation, calibrate/capture tools, `scripts/setup.ps1` + `scripts/start.ps1`, CI. Synthetic test: 94% class acc, 99.4% defect recall, 6% false alarms, overlap MAE 0.18 mm, ~25 ms/frame GPU.
- Known limits: overlaps < ~1.5 mm under-measured at 6 px/mm; folds often labelled OPEN_SPLICE (still FAIL). RF-DETR not trained yet (classical localiser already 100% on synthetic).
- **Next:** P7 real rig (build rig → calibrate → capture S1–S5 → retrain → evaluate on S5).

## How to run
- Setup: `powershell -ExecutionPolicy Bypass -File scripts\setup.ps1` · Start: `scripts\start.ps1` (`-Lan` for phones)
- Tests: `.venv\Scripts\python.exe -m pytest -q` · Lint: `ruff check src tests scripts`
- Keep `scripts/setup.ps1`, `requirements.lock.txt` and README up to date whenever deps/scripts change.

## Git rules (strict)
- Repo: https://github.com/Akshaydotryder/TBM.git, branch `main`. **Commit + push after every change.**
- Author/committer: **Akshaydotryder** only (repo-local config, GitHub noreply email). Never the global `akvoid1` identity.
- **Never** add `Co-Authored-By: Claude` or any Claude attribution line to commits/PRs.
- No large data/model files in git (see `.gitignore`).

## Key constraints / facts
- Hardware: Ryzen 7 7735HS, 16 GB RAM, RTX 4050 Laptop 6 GB, Python 3.11, Windows 11.
- No public green-tire/drum splice dataset exists → build own **mock-up drum** dataset (train = good builds only; test = separate session with induced defects).
- Licences: MVTec = non-commercial (internal learning only); VisA = CC BY 4.0 (OK); avoid Ultralytics YOLO (AGPL) → use RF-DETR (Nano–Large, Apache) / D-FINE (Apache).
- Preferred models: Anomalib (PatchCore → Dinomaly; AnomalyDINO for few-shot), OpenCV geometry for mm measurements, RF-DETR for components.
- Industry proof: Mesnac PRO-VIS does splice + centring with cameras only (no laser).
- Open question for client: what does "CLITA" mean?

## Files
- `reports/TBM AI vision demo research.md` — TBM basics, ease ranking, data plan, CEO-stack review, 10-day plan
- `reports/TBM industry AI landscape.md` — company-by-company AI survey, viability cross-check, new use cases, datasets
- `BACKUP_USE_CASES.md` — 10 parked use cases
