# TBM AI Vision — project context (handover for Prithwin)

Everything done so far, from the CEO's email to today, in one place. Repo: https://github.com/Akshaydotryder/TBM (branch `main`).

---

## 1. The project in one paragraph
The CEO (Suman Das) has a client site visit for a **Tire Building Machine (TBM)** project and asked for **one working AI vision model running on a laptop** as a demo. His email lists a full multi-model vision platform (operator detection, SOP monitoring, OCR, cycle time, PLC, etc.) and, under **Requirement 7 – defect detection**, four defects: **A. ply overlap, B. misalignment, C. missing component, D. improper assembly**. We picked **A. ply overlap (splice inspection)** and built it end-to-end. Because no real splice footage exists yet, we also built a **static concept demo** (scripted detections on real factory clips) for the client meeting.

---

## 2. Timeline (what happened, in order)
1. **Read the CEO's email** (scope + his proposed model matrix).
2. **Domain learning** — what a TBM is, where AI fits, which use cases are easiest → `reports/TBM AI vision demo research.md`.
3. **Deep industry research** (no subagents, open-access sources only): MRF, CEAT, Apollo, JK, Bridgestone, Michelin, Continental, Goodyear, machine makers (VMI, Mesnac, HF, Erhardt+Leimer, Fraunhofer, DataVision). Vetted the CEO's stack, found 10 extra use cases → `reports/TBM industry AI landscape.md`, `BACKUP_USE_CASES.md`.
4. **Chose use case #1 – ply splice / overlap**, wrote the full plan → `PLAN.md` (16 sections, phases P0–P8).
5. **Built P0–P6** (software): central config, FastAPI + uvicorn server, dashboard, synthetic data generator, splice localiser, mm measurement, PatchCore anomaly model on GPU, decision engine, event store, evaluation, calibration/capture tools, PowerShell setup/start scripts, tests, CI.
6. **Ran it on the laptop GPU**, fixed dashboard bugs (live feed not attaching, caching, overflow), added "Demo images" button + black-camera warning (laptop webcam gave black frames = privacy shutter / camera key).
7. **Footage hunt**: wrote a stock-video brief + shot list (`docs/VIDEO_BRIEF.md`); researched AI video generators (Kling, Veo, Runway, Seedance, Hailuo, Luma; Sora consumer app reportedly discontinued) and Kling credit costs; wrote Kling prompts for a flawless video and a defect video.
8. **Reviewed 4 downloaded factory videos** (BTU drum, Indian plant, VMI MAXX, motorcycle TBM). Finding: **none is usable for the real splice model** (side-on, hand-held, operators in the way) → built a captioned reference reel → `docs/REFERENCE_CLIPS.md`.
9. **Static concept demo** (CEO meeting): 6 real clips with OpenCV-drawn boxes/labels + an alerts panel that fires in sync with the video. Packaged as `TBM_AI_Vision_Concept_Demo.zip` (runs by double-click, no install).

---

## 3. Domain primer (TBM in 60 seconds)
- A **TBM** builds the uncured "**green tire**" on a rotating **building drum**: inner liner → body ply → beads → sidewalls → (2nd stage) belts → cap ply → tread, then stitching.
- Each layer is a strip wrapped around the drum; where its end meets its start is the **splice**. Defects: **open splice (gap)**, **excess overlap**, **under overlap**, **angled splice**, **fold / wrinkle / trapped air**.
- Industry proof that camera-only works: **Mesnac PRO-VIS** (splice + centring), Erhardt+Leimer, Fraunhofer SpliceChecker, VMI MAXX AI foreign-object detection, Bridgestone EXAMATION.
- CEO's critical question "inspect during or after assembly?" → we chose **during assembly, on the drum**, fixed camera over the splice.

---

## 4. Use-case status (CEO's Requirement 7)
| Defect | Status |
|---|---|
| **A. Ply overlap (splice)** | ✅ Software built & tested on synthetic data · ❌ not yet on real splices (needs rig) |
| B. Misalignment | Not built (closest next step — same strip-edge measurement vs drum centre-line) |
| C. Missing component | Not built |
| D. Improper assembly | Not built |
| Rest of the CEO's matrix (operator tracking, SOP, OCR, cycle time, PLC) | Not started |
| 10 extra use cases | Parked in `BACKUP_USE_CASES.md` |

**Deviations from the CEO's proposed stack (and why):**
- DINOv2 + segmentation head → classical localiser now, **RF-DETR** (Apache-2.0) ready to train once real labelled images exist (no labelled data yet).
- RT-DETR/YOLOX → RF-DETR / D-FINE (Apache); **avoid Ultralytics YOLO (AGPL)**.
- Anomalib benchmark (PatchCore/EfficientAD/PaDiM/DRAEM) → **PatchCore trained & running**; others not benchmarked yet (script supports `--benchmark`).
- Licences: MVTec datasets = non-commercial (internal learning only); VisA = CC BY 4.0.

---

## 5. The splice inspection system (real model)
**Pipeline:** find splice (localiser) → measure overlap/gap in mm + angle (OpenCV, raking-light cues) → PatchCore anomaly check (GPU) → rule-based PASS/FAIL → temporal voting in live mode.

**Classes:** `GOOD` (overlap 3–8 mm, angle ≤ ±5°) · `OPEN_SPLICE` · `EXCESS_OVERLAP` · `UNDER_OVERLAP` · `ANGLED_SPLICE` · `FOLD_WRINKLE` · `NO_SPLICE`. Tolerances live in `config/settings.yaml` → `spec`.

**Results (300 synthetic test images, RTX 4050):** splice found 100 % · defects caught 99.4 % · correct class 94.3 % · overlap error 0.18 mm · gap error 0.35 mm · false alarms 6.0 % (target ≤ 5 %) · ~25–70 ms/frame.
**Known limits:** overlaps < ~1.5 mm under-measured; folds often labelled OPEN_SPLICE (still FAIL); **never tested on a real splice**.

**Stack:** Python 3.11 venv · torch 2.14.1+cu126 · anomalib 2.8 · rfdetr 1.12 · FastAPI + uvicorn · pydantic settings · OpenCV · SQLite events · vanilla-JS dashboard.

**Design rules:** one config file (`config/settings.yaml`, override any key with env `TBM__SECTION__KEY`), modular packages under `src/tbm/` (core, domain, vision, anomaly, pipeline, services, api, storage, capture, training, evaluation, synthetic), typed errors, structured logs, 40 tests + ruff, GitHub Actions CI.

**Run it**
```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1 -InstallPython   # one-time (~10 min first time)
powershell -ExecutionPolicy Bypass -File scripts\start.ps1                  # http://127.0.0.1:8000  (-Lan for phones)
```
Dashboard tabs: **Live** (webcam index, video path, image folder, or "Demo images") · **Synthetic test** · **Upload image** · **Events**.
Tools: `scripts/generate_synthetic.py`, `train_anomaly.py`, `train_localiser.py`, `evaluate.py`, `calibrate.py`, `capture.py`, `check_env.py`.

---

## 6. Footage & video work
- **Webcam**: laptop camera returned black frames → open privacy shutter / camera key (F10 on ASUS).
- **Stock footage**: only useful as background (wide shots); real splice close-ups aren't sold. Sites + search terms + shot list in `docs/VIDEO_BRIEF.md`.
- **AI video generation** (decision pending): recommended **Kling AI Pro** (~$26–37/mo, 3,000 credits) or Google AI Pro (Veo 3.1). A 30 s Kling 3.0 video ≈ 240 credits at 1080p without sound (≈ 700 with retries); 3 videos ≈ 2,000–2,200 credits → Pro plan. Ready-to-paste prompts (flawless video + defect video) in `docs/VIDEO_BRIEF.md` §C. Caveat: AI video won't hold mm-accurate geometry.
- **Downloaded clips** (in repo root, not in git): BTU drum (two identical copies), Indian plant, VMI MAXX, motorcycle TBM. Review + reel: `docs/REFERENCE_CLIPS.md`, `data/videos/tbm_reference_reel.mp4`. The real model gives NO_SPLICE / false OPEN_SPLICE on them.

---

## 7. Static concept demo (for the client meeting)
- **What**: separate page with 6 feeds; boxes/labels drawn into the videos with OpenCV (green = part, cyan = reference, amber = warning, red = defect, pulsing + red frame flash); **alerts panel fires only while playing and only when the detection appears**; thumbnails, counters, filters, beep, click-to-seek, auto-play all feeds.
- **Feeds**: excess overlap 11.6 mm · open splice 3.4 mm · misalignment 4.6 mm · centre-line offset 2.7 mm (warning) · fold/wrinkle · missing bead (left).
- **No model runs** — detections are scripted in `config/static_demo.yaml` (boxes, timings, labels, severity, confidence). Boxes follow camera motion via optical flow.
- **Run**: `scripts\start_static_demo.ps1` → http://127.0.0.1:8090 (`-Rebuild` after editing YAML, `-Lan` for phones). Build script: `scripts/build_static_demo.py`.
- **Portable copy**: `Desktop\TBM_AI_Vision_Concept_Demo.zip` (24.5 MB) → unzip → `Open Demo.bat`.
- ⚠️ **Two cautions**: (1) footer says "detections are scripted" — present it as "what the system will show", not live AI; (2) clips are third-party (Douyin watermark, VMI marketing film) — need permission or replacement before showing externally.

---

## 8. File map
| Path | What |
|---|---|
| `CLAUDE.md` | Project memory + decisions log + git rules |
| `PLAN.md` | Full splice plan (P0–P8, KPIs, rig, data plan) |
| `BACKUP_USE_CASES.md` | 10 parked use cases |
| `reports/` | Research reports, evaluation report |
| `config/settings.yaml` | All settings for the real system |
| `config/static_demo.yaml` | All scripted detections for the concept demo |
| `src/tbm/` | Application code |
| `scripts/` | setup/start (real system), start_static_demo, build_static_demo, training/eval/calibration tools |
| `demo_static/index.html` | Concept demo page (media rendered into `demo_static/media/`, not in git) |
| `docs/VIDEO_BRIEF.md` | Stock sources, shot list, Kling prompts |
| `docs/REFERENCE_CLIPS.md` | Review of downloaded footage |
| `tests/` | 40 tests |

Not in git (regenerated or third-party): `.venv`, `data/`, `models/`, `runs/`, `logs/`, `*.mp4`, `demo_static/media/`.

---

## 9. Working rules
- Commit + push every change to `main` as **Akshaydotryder** only; **no AI co-author lines** in commits.
- No large data/model/video files in git.
- Keep `setup.ps1`, `start.ps1`, `requirements.lock.txt`, README in sync with any change.
- Everything configurable lives in the YAML configs — no hard-coded constants.

---

## 10. Open items / next steps
1. **Decide demo footage**: buy Kling Pro and generate the 3 × 30 s videos, *or* build the physical mock-up rig and film real splices (`PLAN.md` §4–5, shot list in `docs/VIDEO_BRIEF.md` §B).
2. **Real-data loop (P7)**: calibrate camera → capture sessions S1–S5 → label → retrain (PatchCore, RF-DETR) → evaluate on locked S5.
3. **Next use case**: B. Misalignment (reuses the strip-edge measurement; the Indian-plant clip with red centre-line marks is a good reference).
4. Benchmark EfficientAD / PaDiM / DRAEM / Dinomaly vs PatchCore; bring false alarms below 5 %.
5. Get permission for (or replace) the third-party clips used in the concept demo.
6. Open question for the client: what does "CLITA" mean?
