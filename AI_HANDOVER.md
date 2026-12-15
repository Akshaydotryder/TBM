# AI HANDOVER: TBM AI Vision Project (full context, top to bottom)

> **Read this file first.** It is written for a new AI assistant taking over this project with no prior memory. It covers who, what, why, every decision, everything built, every file, every rule, known problems and what's next.
> Last updated: 16 Dec 2026. Repo: https://github.com/Akshaydotryder/TBM (branch `main`). Local path: `C:\Users\ASUS\Desktop\Tbm_PROJ`.

---

## 0. Rules you MUST follow (non-negotiable, set by the user)

1. **Git identity:** commit and push only as **Akshaydotryder**, using the GitHub noreply email `318634868+Akshaydotryder@users.noreply.github.com`, set in the **repo-local** git config. Never use the machine's global identity (`akvoid1`).
2. **No AI attribution, ever.** No `Co-Authored-By: Claude…` lines, no `Claude-Session:` lines, no "Generated with…" lines in commits or PRs. Some tools inject these automatically; strip them.
3. **Push every change** to https://github.com/Akshaydotryder/TBM.git on `main` right after making it. The user gave standing permission for this.
4. **No subagents / no parallel agents.** Do all work yourself, inline, step by step. The user said: "slow is fine but no subagent".
5. **No large files in git:** no videos (`*.mp4`), datasets (`data/`), model weights (`models/`), `runs/`, `logs/`, `.venv`, or `demo_static/media/`. See `.gitignore`.
6. **Open-access sources only** for research. Sci-Hub was requested once and declined (copyright). Do not bypass CAPTCHAs or bot checks.
7. **Privacy:** don't put the user's personal email or name into external requests.
8. **Keep in sync:** `scripts/setup.ps1`, `scripts/start.ps1`, `requirements.lock.txt` and `README.md` whenever dependencies or scripts change.
9. **Config-driven:** every tunable value goes in YAML (`config/settings.yaml`, `config/static_demo.yaml`). No hard-coded constants.
10. **User preference:** the user has said that a "live video" built from stock/synthetic images is **not good enough** as the final demo. Build next steps only from the user's own instructions.
11. **Windows zips:** never use `tar -a -cf x.zip` on Windows. It produces a TAR file with a .zip name, which other people can't open. Use Python `zipfile` (or `Compress-Archive`) and verify with `testzip()` and `Expand-Archive`.

---

## 1. People and situation

| Who | Role |
|---|---|
| **User (Akshay)** | Builds the demo. New to the tire industry. Writes quickly and informally (typos are normal; read for intent). Windows laptop. |
| **Prithwin** | User's colleague/friend. Gets handovers and zips (`CONTEXT.md` was written for him). Found the "zip is actually tar" bug and supplied the Envato search-term list. |
| **Suman Das (CEO)** | Sent the requirements email. Has a **client site visit** for a Tire Building Machine (TBM) client (originally planned around 14 Dec 2026) and wants **one working AI vision model running on the laptop** as a demo. |

**Hardware:** ASUS laptop, Ryzen 7 7735HS, 16 GB RAM (memory is tight; a server was once killed by low memory), **RTX 4050 Laptop 6 GB**, Windows 11, Python 3.11.
**Shells:** PowerShell (primary) and Git Bash. ffmpeg is installed (its `drawtext` filter segfaults on fontconfig, so text is drawn with OpenCV instead).
**Browser:** the Claude-in-Chrome extension is connected to the user's Chrome (browser id `e696d6c3-92a6-4fd7-b3b3-b4edea8651c0`, used for the Envato research). The user has an Envato Elements account logged in. Outlook was logged in earlier (where the CEO email was read).

---

## 2. The CEO's email (scope)

The CEO described a full multi-model vision platform for TBMs: operator detection/tracking, SOP (standard operating procedure) monitoring, cycle time / idle time, material verification, OCR of labels, PLC integration, and so on. He also proposed a model stack: RT-DETR/YOLOX, ByteTrack/BoT-SORT, VideoMAE/V-JEPA 2, SAM 2, PatchCore/EfficientAD/PaDiM/DRAEM via Anomalib, DINOv2 + segmentation head, PaddleOCR, and OpenCV reference comparison.

**Requirement 7: defect detection** lists four defects:
- **A. Ply overlap** (splice) ← **the one we chose and built**
- B. Misalignment
- C. Missing component
- D. Improper assembly

The email also asks whether to inspect *during or after* assembly. We chose **during assembly, on the drum, with a fixed camera over the splice**. The email mentions "CLITA", meaning unknown (open question for the client).

---

## 3. Domain primer (tire building, for a newcomer)

- A **TBM (tire building machine)** assembles the uncured "**green tire**" on a rotating **building drum**.
- **Layer order:**
  - First stage (carcass): inner liner → body ply (rubber-coated cord fabric) → beads (steel wire rings with apex) → sidewalls.
  - Second stage: belts (steel) → cap ply → tread.
  - Then **stitching** (rollers press the layers together), then **curing** in a press (a separate machine).
- Each layer is a strip wrapped once around the drum. Where its end meets its start is the **splice**.
- **Splice defects:**
  - **Open splice** = gap between the ends.
  - **Excess overlap** = too much overlap.
  - **Under overlap** = too little overlap.
  - **Angled splice** = the cut is not at the specified angle.
  - **Fold / wrinkle / trapped air**.
- **Misalignment** = a strip is off the drum centre-line. **Missing component** = e.g. a bead or a strip is absent.
- **Industry proof that camera-only inspection works:** Mesnac PRO-VIS (splice and centring, no laser), Erhardt+Leimer, Fraunhofer SpliceChecker, VMI MAXX AI foreign-object detection, Bridgestone EXAMATION.
- **No public dataset of green-tire/drum splices exists.** The plan is to build a mock-up drum rig and film our own (train on good builds only; test on a separate session with induced defects).

---

## 4. Timeline of everything done (in order)

1. **Read the CEO email** and learned the domain → `reports/TBM AI vision demo research.md` (TBM basics, use cases ranked by ease, data plan, review of the CEO's stack, 10-day plan).
2. **Deep industry research** (inline, open-access sources only):
   - Tire makers: MRF, CEAT, Apollo, JK, Bridgestone, Michelin, Continental, Goodyear.
   - Machine and inspection vendors: VMI, Mesnac, HF, Erhardt+Leimer, Fraunhofer, DataVision.
   - Output: `reports/TBM industry AI landscape.md`. Ten additional use cases were parked in `BACKUP_USE_CASES.md`.
3. **Picked use case #1: ply splice / overlap inspection.** Wrote `PLAN.md` (16 sections, phases P0–P8): a 3-stage pipeline, rig design, data plan and KPIs.
4. **Built P0–P6 as one continuous build:**
   - Central config, FastAPI + uvicorn server, dashboard, synthetic data generator.
   - Classical splice localiser, mm measurement, PatchCore anomaly detection on the GPU, rule-based decision engine.
   - SQLite event store, evaluation, calibration and capture tools.
   - PowerShell setup/start scripts, tests, GitHub Actions CI.
5. **Ran it on the GPU** and fixed dashboard bugs:
   - The live feed didn't attach when a stream was already running.
   - Browser caching (fixed with a no-cache index).
   - Long values overflowing their boxes.
   - Added a **"Demo images"** source button and a **black-camera warning**: the laptop webcam returned black frames because of the privacy shutter/camera key.
6. **Video brief** (`docs/VIDEO_BRIEF.md`):
   - §A: stock-footage sources and search terms.
   - §B: self-shot shot list.
   - §C: Kling AI prompts for a *flawless* video and a *defect* video.
7. **AI video service research.** The user settled on **30 s videos**, not 1 min.
   - Kling 3.0 costs about 6–8 credits/s without audio (about 12/s with audio). A 30 s 1080p video without sound is about 240 credits, about 700 with retries. Three videos need about 2,000–2,200 credits → **Kling Pro (3,000 credits, ~$26–37/month)**.
   - Alternatives covered: Google AI Pro (Veo 3.1), Runway, Seedance, Hailuo, Luma. The Sora consumer app was reportedly discontinued.
   - **Nothing has been bought or generated yet.**
8. **Reviewed 4 downloaded factory videos** (in the repo root, not in git): BTU drum (two copies), Indian plant, VMI MAXX and motorcycle TBM.
   - Cut a 99 s captioned reference reel: `data/videos/tbm_reference_reel.mp4`; index in `docs/REFERENCE_CLIPS.md`.
   - **Finding:** the real model can't use this footage (side-on, hand-held, operators in the way). It returns NO_SPLICE or false OPEN_SPLICE.
9. **Static "concept demo"** (scripted, no model running). The user explicitly asked to "fake the demo": OpenCV-drawn boxes and labels on 6 real clips, plus a time-synced alerts panel on a separate web page. See §7.
10. **Zipped the concept demo** to the Desktop.
11. **`CONTEXT.md`**: handover for Prithwin.
12. **Envato Elements research** in the user's Chrome:
    - 17 searches, about 760 results; 30 previews studied frame by frame; nothing downloaded.
    - Output: `docs/ENVATO_CLIPS.md` (detailed) and `ENVATO_LINKS.md` (link list). See §8.
13. **Zip problems** (see §10):
    - The first demo zip was really a TAR file; converted it to a real zip.
    - Later rebuilt both zips cleanly as `TBM_Concept_Demo_FIXED.zip` and `Tbm_PROJ_FIXED.zip` on the Desktop.

**Git history (oldest → newest):**
`798f0dd` plan + reports → `978e330` core → `144a4f4` scripts/training/eval → `97524de` anomaly auto backend, calibration, CI → `a3ef3a9` setup fixes → `431d513` dashboard live-feed fix → `6691e04` demo images + black warning → `c87521d` video brief → `ca15a94` Kling prompts → `5d154e5` reference clips → `8b2176f` static concept demo → `260e555` CONTEXT.md → `15b6194` Envato shortlist → `9586496` ENVATO_LINKS.md → (this file).

---

## 5. Use-case status (CEO's Requirement 7)

| Defect | Status |
|---|---|
| **A. Ply overlap / splice** | ✅ Software built and tested on **synthetic** data. ❌ **Never tested on a real splice** (needs the physical rig or real footage). Shown in the concept demo (scripted). |
| B. Misalignment | Not built as a real model; scripted in the concept demo (c3, c4). It's the natural next step: reuse the strip-edge measurement against the drum centre-line. |
| C. Missing component | Not built; scripted in the concept demo (c6, missing bead). |
| D. Improper assembly | Not built. |
| Rest of the CEO's platform (operator tracking, SOP, OCR, cycle time, PLC) | Not started. |

**Deviations from the CEO's stack (and why):**
- **Detectors:** RT-DETR/YOLOX → **RF-DETR** or D-FINE (Apache-2.0). **Avoid Ultralytics YOLO (AGPL)**.
- **DINOv2 + segmentation head** → a classical localiser now; RF-DETR is ready to train once labelled real images exist.
- **Anomaly detection:** only **PatchCore** is trained so far (the script supports `--benchmark` for the others; EfficientAD, PaDiM, DRAEM and Dinomaly are not compared yet).
- **Dataset licences:** MVTec = non-commercial, internal learning only; VisA = CC BY 4.0, OK to use.

---

## 6. The real system: splice inspection software

### 6.1 Pipeline
1. **Stage A, localiser:** finds the splice band on the strip. Classical edge-activity method by default; RF-DETR when trained weights exist (`backend: auto`).
2. **Stage B, measurement:** OpenCV with raking-light cues. It measures overlap/gap in **mm** using px/mm calibration (default 6 px/mm), the splice angle across 8 bands, and spread (fold detection).
3. **Stage C, anomaly:** an Anomalib **PatchCore** heatmap and score (GPU). The threshold is calibrated to a 2 % false-positive rate on GOOD crops.
4. **Decision engine:** rules from `spec` tolerances → PASS/FAIL plus a class. Live mode uses a median vote over at least 3 frames.

### 6.2 Classes
`GOOD` (overlap 3–8 mm, |angle| ≤ 5°) · `OPEN_SPLICE` (any gap) · `EXCESS_OVERLAP` (> 8 mm) · `UNDER_OVERLAP` (0–3 mm) · `ANGLED_SPLICE` (> 5°) · `FOLD_WRINKLE` · `NO_SPLICE` (overlay shows "NO SPLICE IN VIEW"). The tolerances are placeholders until the client's spec is known.

### 6.3 Results (300 synthetic test images, RTX 4050)
| Metric | Result |
|---|---|
| Splice found | 100 % |
| Defects caught | 99.4 % |
| Correct class | 94.3 % |
| Overlap error (MAE) | 0.18 mm |
| Gap error (MAE) | 0.35 mm |
| False alarms | 6.0 % (target ≤ 5 %) |
| Speed | ~25 ms/frame (single image); ~70 ms/frame, 12–14 FPS live |

**Known limits:**
- Overlaps under ~1.5 mm are under-measured at 6 px/mm.
- Folds are often labelled OPEN_SPLICE (still a FAIL).
- **Zero real-world validation.**

### 6.4 Stack
- Python 3.11 venv (`.venv`), torch 2.14.1+cu126, anomalib 2.8, rfdetr 1.12.
- FastAPI + uvicorn, pydantic-settings, OpenCV, SQLite, vanilla-JS dashboard with MJPEG streaming.
- Pinned dependencies in `requirements.lock.txt`; package metadata in `pyproject.toml`.

### 6.5 Code layout (`src/tbm/`)
| Package / file | Purpose |
|---|---|
| `core/config.py` | Loads `config/settings.yaml`; env override `TBM__SECTION__KEY=value`; `TBM_CONFIG` picks a different file |
| `core/device.py`, `core/errors.py`, `core/logging.py` | CUDA/CPU selection, typed errors, structured JSON logging |
| `domain/models.py` | Data models (splice result, classes, etc.) |
| `vision/localiser.py`, `vision/measure.py`, `vision/calibration.py`, `vision/overlay.py` | Stage A, Stage B, px/mm calibration, drawing results |
| `anomaly/detector.py` | Stage C (Anomalib PatchCore loading and inference) |
| `pipeline/inspector.py`, `pipeline/decision.py` | Orchestrates stages; rule engine |
| `services/live.py` | Live stream loop, temporal voting, black-frame warning (`LiveStatus.warning`) |
| `capture/sources.py` | Webcam index / video file / image folder; `"demo"` keyword → `camera.demo_source` |
| `storage/events.py` | SQLite event log + snapshots |
| `api/app.py`, `api/schemas.py` | FastAPI routes; the index is served with `Cache-Control: no-cache` |
| `web/index.html` | Dashboard: **Live / Synthetic test / Upload image / Events** tabs; "Demo images" button |
| `synthetic/generator.py`, `datasets/synthetic_export.py` | Synthetic splice image generator; COCO export |
| `training/anomaly.py`, `training/localiser.py` | PatchCore and RF-DETR training |
| `evaluation/evaluate.py` | Evaluation report → `reports/evaluation_report.md/.json` |
| `serve.py` | `python -m tbm.serve` entrypoint |

**Scripts:** `setup.ps1`, `start.ps1`, `generate_synthetic.py`, `train_anomaly.py`, `train_localiser.py`, `evaluate.py`, `calibrate.py` (checkerboard → `config/camera_calib.yaml`), `capture.py`, `check_env.py`.
**Tests:** `tests/` holds 40 tests (all passing at last run), plus `ruff`. CI: `.github/workflows/ci.yml`.
**Trained weights present locally:** `models/anomaly/patchcore.pt` plus `patchcore.json` (not in git). Synthetic data is in `data/synthetic/` (COCO test set used as the "demo" source).

### 6.6 Key config (`config/settings.yaml`)
- **server:** `127.0.0.1:8000`, 1 worker.
- **camera:**
  - `source "0"`, `demo_source "data/synthetic/coco/test"`.
  - Black-frame warning when frames have mean < 8 for 5 frames in a row.
  - 1280×720 at 15 fps; `process_every_n: 2`.
- **calibration:** default 6 px/mm; checkerboard 9×6, 10 mm squares.
- **spec:** overlap 3–8 mm, gap_max 0, angle_max 5°, min 3 frames for a decision.
- **localiser:** `auto`; rfdetr nano, `models/localiser/rfdetr_best.pth`.
- **anomaly:** `auto`, patchcore (wide_resnet50_2, coreset 0.02), image 256, target_fpr 0.02, max 200 training crops.
- **synthetic:** 960×720, 6 px/mm. Class mix: GOOD .45, OPEN .15, EXCESS .15, UNDER .10, ANGLED .10, FOLD .05.

### 6.7 How to run
```powershell
cd C:\Users\ASUS\Desktop\Tbm_PROJ
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1 -InstallPython   # first time (~10 min); trains PatchCore
powershell -ExecutionPolicy Bypass -File scripts\start.ps1                  # http://127.0.0.1:8000   (-Lan = reachable from phones)
.venv\Scripts\python.exe -m pytest -q                                        # tests
.venv\Scripts\ruff.exe check src tests scripts                               # lint
```

---

## 7. Static concept demo (scripted, for the client meeting)

**What it is:**
- A separate web page (`demo_static/index.html`) showing 6 real factory clips. Boxes, labels, a HUD and red flashes are **burned into the videos with OpenCV**.
- **No AI model runs.** All detections are scripted in `config/static_demo.yaml`.
- The footer says: "Concept demo - detections are scripted for illustration."

**Page features:**
- Header with a live dot and clock; clip list on the left; video in the centre with a toast, Play/Pause, Restart, Next, auto-play next and a sound toggle.
- **Alerts panel** on the right: counts (Defects / Warnings / Detections), filters (All / Defects & warnings / Defects only) and Clear.
- **Alert timing:** alerts fire only while the video is playing, and only when the detection is on screen (t within [start, end+0.25]). Seeking re-arms later alerts; clicking an alert seeks to it; a WebAudio beep sounds.

**Colours:** green = component found, cyan = reference, amber = warning, red = defect (pulsing outline plus a red frame flash).

**The 6 clips (`config/static_demo.yaml`):**

| id | Source video (time range) | Scripted detection | Alert times |
|---|---|---|---|
| c1 | BTU 52–60 s | EXCESS OVERLAP 11.6 mm (critical) | info 0.3, warn 2.8, crit 6.2 |
| c2 | BTU 79–87 s | OPEN SPLICE gap 3.4 mm (critical) | info 0.3, warn 2.5, crit 4.5 |
| c3 | Indian plant 120–133 s | MISALIGNMENT 4.6 mm (critical) | info 0.3, ref 1.0, crit 5.0 |
| c4 | BTU 124–136 s | CENTRE-LINE OFFSET 2.7 mm (warning) | info 0.3, ref 2.0, warn 6.0 |
| c5 | VMI MAXX 89.8–93.5 s | FOLD / WRINKLE (critical) | info 0.1, ref 0.5, crit 1.2 |
| c6 | Motorcycle TBM 21–31 s | MISSING: BEAD (LEFT) (critical) | info 0.3 ×2, crit 5.5 |

**YAML event fields:** `label`, `severity` (info|ref|warn|critical), `start`, `end`, `conf`, `follow` (camera|none), `at`, `box` or `keyframes`, `detail`. Global settings: fps 25, 1280×720, station "TBM-01", server 127.0.0.1:8090.

**How the boxes follow the scene (`scripts/build_static_demo.py`):**
- Camera motion: `goodFeaturesToTrack`, then LK optical flow, then `estimateAffinePartial2D` (RANSAC), accumulated as 3×3 transforms.
- Moving objects use keyframe interpolation.
- Boxes are clamped inside the frame; a label goes inside the box when the box is near the top.

**Build outputs:**
- MJPG AVI, then ffmpeg libx264 → `demo_static/media/{id}.mp4`.
- Thumbnails `{id}_e{k}.jpg` and a poster.
- `demo_static/media/demo_data.js` (`window.DEMO = {...}`).
- `--only c1,c3` rebuilds just those clips.

**Run:**
```powershell
powershell -ExecutionPolicy Bypass -File scripts\start_static_demo.ps1            # http://127.0.0.1:8090
#   -Rebuild (after editing YAML)  -Port 8091  -Lan  -NoBrowser
```
It serves with `python -m http.server --directory demo_static` and builds the media automatically if missing.

**⚠️ Cautions to always repeat to the user:**
1. Present it as "what the system will show", **not live AI**.
2. The clips are **third-party** (one has a Douyin watermark; one is a VMI marketing film). Get permission, or replace them with licensed Envato clips (§8), before showing externally.

---

## 8. Footage: what exists and where

### 8.1 Downloaded videos (repo root, NOT in git)
- `BTU TYRE BUILDING MACHINE.mp4` and `vidssave.com BTU TYRE BUILDING MACHINE 360P.mp4` (same video).
- `vidssave.com Tyre  Tyre building Machine 720P.mp4` (Indian plant; has red centre-line marks, a good misalignment reference).
- `VMI MAXX tire building.mp4`
- `vidssave.com motorcycle tyre building machine 720P.mp4`

**Real-model test on them:**
- BTU 52–72 s: NO_SPLICE 20/20.
- BTU 124–168 s: 38 NO_SPLICE, 6 false OPEN.
- Indian 99–140 s: 32 false OPEN.
- VMI 72–100 s: 22 false OPEN.

**Conclusion:** unusable for the real model; fine for the scripted demo.

### 8.2 Envato Elements (licensed stock; the user has a subscription)
Full notes: `docs/ENVATO_CLIPS.md`; link list: `ENVATO_LINKS.md`.

**Key finding:** Envato has **no genuine tire-splice defect footage**, only clips that look like defects.

**Defect look-alikes:**
| Use as | Clip | Rating |
|---|---|---|
| Open splice | UBSFUF9: bare-metal band across rubber on a roller, 34 s | ★★★ |
| Overlap | 5DY4U5F and 9ECX92D: worker laying strips on a drum, 20 s each | ★★ |
| Angled cut | FJWWME7: ply cut at an angle, 5.5 s | ★★ |
| Overlap (packaging) | HSPXWJR | ★ |
| Fold/wrinkle, missing component | none found | — |

**No-defect (PASS footage):**
- ★★★ ZF79ZMZ, J6ZJKLP, E3MWHCL (clean ply strip; best Kling seed).
- ★★ 3AXKEXE, GKA6V9Z, 8K6887R, BGHTDJV.
- ★ DYXGG6U, L44Y4B4.

**Context only:** S298BMP, KNMQX9T, EU9FWZS, GNLDDS2, M78C578, L886NFB, V7BJR8D.
**Rejected:** 3VL53CN, WUCK24M, 6B2SYXX, 2RATE5W, 7FRZVKT.

URLs look like `https://elements.envato.com/<slug>-<ID>`; the full URLs are in `ENVATO_LINKS.md`.

### 8.3 AI-generated video (not done yet)
- Prompts are ready in `docs/VIDEO_BRIEF.md` §C.
- Prithwin noted an **UNDER_OVERLAP** prompt is still missing.
- AI video won't hold mm-accurate geometry, so it's for visuals, not for training the measurement model.

---

## 9. Full file map

| Path | What |
|---|---|
| `AI_HANDOVER.md` | **This file**: complete context for a new AI |
| `CONTEXT.md` | Shorter human handover for Prithwin |
| `CLAUDE.md` | Project memory, decisions log, git rules (auto-loaded by Claude Code) |
| `PLAN.md` | Full splice plan: 3-stage pipeline, rig, data capture sessions S1–S5, KPIs, phases P0–P8 |
| `BACKUP_USE_CASES.md` | 10 parked extra use cases |
| `README.md` | Setup/run instructions, including the static demo section |
| `ENVATO_LINKS.md` | Envato video links, with and without defects |
| `reports/TBM AI vision demo research.md` | Domain research, ease ranking, data plan, CEO stack review |
| `reports/TBM industry AI landscape.md` | Company-by-company AI survey, new use cases, datasets |
| `reports/evaluation_report.md/.json` | Synthetic evaluation results |
| `docs/VIDEO_BRIEF.md` | Stock sources, self-shot shot list, Kling prompts |
| `docs/REFERENCE_CLIPS.md` | Review of the downloaded footage + reel index |
| `docs/ENVATO_CLIPS.md` | Detailed Envato shortlist |
| `docs/samples/demo_grid.jpg` | Sample image grid |
| `config/settings.yaml` | All settings for the real system |
| `config/static_demo.yaml` | All scripted detections for the concept demo |
| `src/tbm/` | Application code (§6.5) |
| `scripts/` | Setup/start, static demo build/start, training/eval/calibration tools |
| `demo_static/index.html` | Concept demo page (`media/` generated, not in git) |
| `tests/` | 40 pytest tests |
| `.github/workflows/ci.yml` | CI |

**Not in git:** `.venv/`, `data/` (synthetic, meta, videos/reel), `models/` (patchcore.pt), `runs/`, `logs/`, `*.mp4`, `demo_static/media/`.

**On the Desktop (`C:\Users\ASUS\Desktop`):**
| File | What |
|---|---|
| `TBM_Concept_Demo_FIXED.zip` | 23 MB, 34 files. Concept demo; unzip and double-click `Open Demo.bat`. SHA-256 `e3b1221d…7462881` |
| `Tbm_PROJ_FIXED.zip` | 107 MB, 70 files. Light project (no venv or videos); run `setup.ps1` then `start.ps1`. SHA-256 `ff07d89d…c4879` |
| `TBM_AI_Vision_Concept_Demo.zip`, `Tbm_PROJ.zip` | Older copies (both valid zips now) |
| `TBM_CONTEXT_for_Prithwin.md` | Copy of `CONTEXT.md` |

---

## 10. Known problems and lessons (gotchas)

- **Zip vs tar:** `tar -a` on Windows produced a TAR file named `.zip`; Prithwin couldn't open it. Always build zips with Python `zipfile` and verify.
- **Friend still couldn't open the zip later.** Both zips tested fine locally, so the likely causes are an old copy, damage in transfer (Gmail's 25 MB limit, WhatsApp media compression) or a partial download. We rebuilt `_FIXED` zips and gave SHA-256 hashes. **Root cause unconfirmed**: ask for the error message, his OS, and his file's hash.
- **Webcam gives black frames:** privacy shutter / camera key (F10 on ASUS). The dashboard shows a warning; use the "Demo images" source.
- **Low RAM (16 GB):** the server was killed once. Don't run heavy jobs in parallel; don't restart services without asking.
- **ffmpeg drawtext segfaults:** draw text with OpenCV.
- **OpenCV trackers available:** MIL, Nano, Vit only (no CSRT/KCF), which is why optical flow is used for box following.
- **Dashboard caching:** index served no-cache; add `?v=` when testing.
- **Envato defect searches** ("wrinkle", "overlap", "gap") return unrelated clips (skin, paper, abstract).

---

## 11. Open items / next steps (wait for the user's instruction before starting)

1. **Demo footage decision:**
   - Swap the licensed Envato clips into `config/static_demo.yaml` (UBSFUF9 → open splice, 5DY4U5F → overlap, FJWWME7 → angled cut, ZF79ZMZ / J6ZJKLP → PASS), re-script the boxes/timings, then `start_static_demo.ps1 -Rebuild`; and/or
   - buy Kling Pro and generate 3 × 30 s videos (add an UNDER_OVERLAP prompt); and/or
   - build the physical mock-up drum rig and film real splices (`PLAN.md`, `docs/VIDEO_BRIEF.md` §B).
2. **Real-data loop (P7):** calibrate → capture sessions S1–S5 → label → retrain PatchCore + RF-DETR → evaluate on the locked S5 → P8 hardening.
3. **Next defect:** B. Misalignment (strip edge vs drum centre-line; reuses Stage B).
4. Benchmark EfficientAD / PaDiM / DRAEM / Dinomaly against PatchCore; get false alarms under 5 %.
5. Get permission for, or replace, the third-party clips in the concept demo.
6. Confirm the zip issue with Prithwin.
7. Ask the client what "CLITA" means, and get their real splice tolerances to replace the placeholders.

---

## 12. How to work with this user (style notes)

- The user types fast with typos ("selwetc" = select, "tyr" = try). Infer the intent and don't nitpick.
- Wants direct action plus a short plain-language summary. Fine with slow work, but no subagents.
- Often asks for things to be **saved as files** (`.md` in the repo, zips on the Desktop) to pass to Prithwin.
- Be honest about limits (e.g. "scripted, not live AI", "no real splice footage exists"). Don't overclaim.
- After any change: commit and push as Akshaydotryder with **no AI attribution lines**.
