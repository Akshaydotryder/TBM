# PLAN — Use Case 1: Ply Splice / Overlap Inspection on a Tire Building Drum

**Owner:** Akshay (+ Prithwin) · **Created:** 3 Dec 2026 · **Demo:** 14 Dec 2026 (client site visit, CEO Suman Das)
**One-liner:** A camera watches the building drum, finds every ply splice, **measures the overlap / gap in mm**, flags **open splice / excess overlap / folded or abnormal splice**, and shows PASS/FAIL live.

---

## 0. Table of contents
1. Background & research recap
2. Problem definition, defect classes, acceptance criteria (KPIs)
3. System architecture (the solution)
4. Hardware: the mock-up drum rig
5. Data strategy & full data-collection protocol
6. Labelling
7. Model selection (with benchmark plan)
8. Training
9. Testing & evaluation
10. App / integration / deployment
11. Demo preparation
12. Day-by-day schedule (3 → 14 Dec)
13. Risks & mitigations
14. Repo structure & conventions
15. Definition of Done
16. Phase-2 roadmap (for the client pitch)

---

## 1. Background & research recap

**What a splice is.** Every component wrapped around the drum (inner liner, body ply, sidewall, belt, tread) has a start and end. Where they meet is the **splice**.
- **Good:** small controlled overlap (a few mm — exact spec is plant/compound specific; ask client).
- **Open splice:** gap → weak spot, air leak path, possible tire failure.
- **Excess overlap:** too thick at one point → lump, imbalance, uniformity (RFV) problems.
- **Folded / wrinkled / lifted splice:** ends not lying flat → trapped air, blister.

**How industry does it (research, see `reports/TBM industry AI landscape.md`):**

| Who | Method | Takeaway for us |
|---|---|---|
| **Mesnac PRO-VIS** (on MERTC P-PRO2 TBM) | **LED light + CCD cameras, no laser**: splice control, centring, width, run-out | **A 2D camera is industrially enough** → our approach is a faithful miniature |
| Fraunhofer SpliceChecker | Light-section (laser line) height profile, 120 m/min | Stretch goal: add a cheap line laser |
| Erhardt+Leimer EL.SPLICE / EDS2 | Laser overlap ±0.1 mm; laser triangulation on drum | Precision benchmark to quote |
| VMI MAXX | Contactless length measurement + "AI real-time splice adjustment" | AI + measurement hybrid |
| Bridgestone patent US12090718 | Neural net predicts splice tolerance from TBM sensor data → auto-adjust | Phase-2 pitch (needs PLC) |
| DataVision GT-SCAN | Green-tire splice verification station | Post-build check option |

**Design principle (from research):** *AI finds WHERE the splice is and WHETHER it looks abnormal; classical geometry measures HOW MUCH in mm.* Pure AI classification is not trusted on the shop floor; numbers in mm are.

**Data reality:** No public green-tire / drum splice dataset exists (checked OpenAlex, Roboflow, Kaggle, LinkedIn, vendors). → **We create our own** on a mock-up rig. Public data (VisA, MVTec) only for learning/validating the pipeline.

---

## 2. Problem definition

### 2.1 Defect classes (output labels)

| Class | Definition on our rig | Ground truth measured how |
|---|---|---|
| `GOOD` | Overlap within tolerance band, flat, straight | Ruler/caliper overlap value |
| `OPEN_SPLICE` | Gap > 0 mm (drum surface visible between ends) | Caliper gap value |
| `EXCESS_OVERLAP` | Overlap > upper tolerance | Caliper |
| `UNDER_OVERLAP` | 0 < overlap < lower tolerance (optional class) | Caliper |
| `ANGLED_SPLICE` | Splice line skewed > X° from drum axis | Protractor |
| `FOLD_WRINKLE` | End folded back / wrinkled / lifted | Visual (binary) |
| `FOREIGN_OBJECT` *(bonus)* | Debris on/near splice | Visual (binary) |

**Demo tolerance (assumed, configurable in `config/spec.yaml`):** good overlap = **3–8 mm**; open = gap > 0; excess = > 8 mm; angle limit = 5°. Replace with client spec when known.

### 2.2 Acceptance criteria (KPIs)

| KPI | Target for demo |
|---|---|
| Splice localisation recall (splice found when present) | ≥ 98 % |
| Overlap/gap measurement error (MAE vs caliper) | ≤ 1.0 mm (stretch ≤ 0.5 mm) |
| Defect detection recall (any defect class flagged) | ≥ 95 % |
| False alarm rate on GOOD splices | ≤ 5 % |
| Class accuracy (OPEN / EXCESS / GOOD) | ≥ 90 % |
| End-to-end latency per frame (RTX 4050) | ≤ 150 ms (≥ 6 FPS live) |
| Robustness | KPIs hold under 2 lighting levels + slow/fast rotation |

---

## 3. System architecture

```
 Webcam (fixed, above drum)  ──►  Frame grabber (OpenCV)
                                     │
                                     ▼
                     ┌─────────────────────────────────┐
  STAGE A            │  Splice LOCALISER               │  RF-DETR-Nano (fine-tuned)
  "where?"           │  → bbox of splice zone          │  fallback: classical intensity-profile finder
                     └──────────────┬──────────────────┘
                                    ▼  crop ROI (rectified to flat strip)
                     ┌─────────────────────────────────┐
  STAGE B            │  Splice MEASUREMENT (geometry)  │  OpenCV: raking-light step-edge / colour
  "how much?"        │  → overlap mm, gap mm, angle °  │  edges, Hough/RANSAC line fit, px→mm calib
                     └──────────────┬──────────────────┘
                                    ▼
                     ┌─────────────────────────────────┐
  STAGE C            │  Splice ANOMALY score + heatmap │  Anomalib: PatchCore / Dinomaly
  "anything odd?"    │  (trained on GOOD only)         │  catches folds, wrinkles, debris
                     └──────────────┬──────────────────┘
                                    ▼
                     ┌─────────────────────────────────┐
  STAGE D            │  DECISION ENGINE (rules+spec)   │  spec.yaml tolerances, multi-frame vote
                     │  → GOOD / OPEN / EXCESS / ...   │
                     └──────────────┬──────────────────┘
                                    ▼
             Streamlit dashboard: live video + boxes + mm + heatmap + PASS/FAIL + event log (CSV/SQLite)
```

**Why 3 stages, not 1 classifier:** explainable (mm numbers), works with little data, each part testable separately, mirrors industry (Mesnac/E+L measure; VMI adds AI).

---

## 4. Hardware: the mock-up drum rig

### 4.1 Bill of materials (≈ ₹1,500–3,000)

| Item | Spec | Purpose |
|---|---|---|
| Drum | PVC pipe Ø 110–160 mm, ~30 cm long (or paint roller / tin) — **light grey or white** | Contrast so gaps are obvious |
| Axle + stand | Steel rod/dowel through pipe end caps, two wooden/3D-printed supports | Rotation |
| Rotation | By hand (start); optional: 12 V geared DC motor 5–10 RPM + speed controller | Realistic motion |
| "Plies" | **Black EVA foam sheet 2 mm** (main) + **1 mm black rubber sheet** (realism) + a dark-grey sheet | Rubber look-alike |
| Optional cord texture | Fine parallel lines scored / drawn on strips | Mimic cord ply |
| Camera | Laptop/USB webcam ≥ 1080p, or phone (DroidCam / IP Webcam app) | Capture |
| Camera mount | Fixed tripod/arm, **directly above drum axis**, 25–40 cm away, lens ⟂ drum | Stable geometry |
| Lighting 1 | **Raking light**: LED bar/desk lamp at low angle (15–30°) along circumference | Casts shadow at overlap step edges — key for black-on-black |
| Lighting 2 | Diffuse front light (second lamp + white paper diffuser) | General illumination |
| Calibration | Printed checkerboard (e.g. 9×6, 10 mm squares) + mm ruler/scale taped to drum end | px→mm, distortion |
| Measuring tools | Steel ruler, vernier caliper (₹300–600), protractor | Ground truth |
| Optional stretch | **Line laser module 650 nm (₹300)** | Light-section height profile, like Fraunhofer |
| Blackout | Cardboard hood / curtain | Block changing daylight |

### 4.2 Rig geometry rules
- Camera optical axis passes through drum axis; splice measured when it is at **top-dead-centre (TDC)** where surface ≈ flat to camera.
- Only use the **central band** (±15° of drum arc around TDC) for measurement → curvature error < 1 %.
- Fix camera exposure, white balance, focus (disable auto) — store in `config/camera.yaml`.
- Tape a **scale bar on the drum** surface near the ROI → per-frame px/mm sanity check.

### 4.3 Calibration procedure (`scripts/calibrate.py`)
1. 20 checkerboard images at different poses → OpenCV `calibrateCamera` → intrinsics + distortion → `config/camera_calib.yaml`.
2. Checkerboard placed **on the drum at TDC** → px/mm at the measurement plane; verify with scale bar (error < 0.2 mm/10 mm).
3. Re-verify calibration at start of every capture session (log result).

---

## 5. Data strategy & collection protocol

### 5.1 Data sources

| Source | Use | Licence |
|---|---|---|
| **Own rig — images** | Main train/val/test for all stages | Ours |
| **Own rig — videos** | Test live pipeline, demo backup | Ours |
| Synthetic splices (`scripts/synth_splice.py`, OpenCV) | Extra test cases, stress tests, pre-dev before rig ready | Ours |
| VisA | Learn/validate Anomalib pipeline (client-safe) | CC BY 4.0 |
| MVTec AD | Internal learning only | Non-commercial |

### 5.2 Variation matrix (what to vary while capturing)

| Factor | Levels |
|---|---|
| Material | EVA 2 mm black, rubber 1 mm black, dark grey sheet |
| Ply layer | Single layer on drum; second layer over first (splice on top of a ply) |
| Lighting | L1 normal, L2 dimmer (−40 %), L3 raking-only |
| Drum position | Splice at TDC, ±10°, ±20° |
| Motion | Static, slow rotation, faster rotation (blur) |
| Splice angle | 0° (straight), 3°, 8°, 15° |
| Overlap / gap value | Gap 1–10 mm; overlap 1, 3, 5, 8, 10, 15, 20 mm |

### 5.3 Target dataset sizes

| Set | GOOD | OPEN | EXCESS | UNDER | ANGLED | FOLD | FOREIGN | Total |
|---|---|---|---|---|---|---|---|---|
| **Train** (sessions S1–S3) | 300 | 60 | 60 | 30 | 30 | 30 | 20 | ~530 |
| **Val** (session S4) | 60 | 15 | 15 | 10 | 10 | 10 | 5 | ~125 |
| **Test** (session S5 — different day, re-mounted camera, new strips) | 80 | 25 | 25 | 15 | 15 | 15 | 10 | ~185 |
| **Videos** | 10 good builds + 10 defect builds (30–60 s each) | | | | | | | 20 clips |

- **Anomaly model (Stage C)** trains on **GOOD only** from train set.
- **Detector (Stage A)** trains on ALL classes (it only needs "where is the splice").
- **Split by SESSION, never by random image** → avoids leakage (near-duplicate frames).
- Test session S5 is **locked**: nobody looks at it until final evaluation.

### 5.4 Capture protocol (per sample)
1. Wrap strip on drum; create splice with target overlap/gap; **measure with caliper at 3 points (left, middle, right of splice width)** → record mean, min, max.
2. Rotate splice to TDC (or the planned angle).
3. Run `scripts/capture.py --session S1 --cls OPEN --gap_mm 4.2 --angle 0 --light L1 --material EVA2` → saves image(s) + appends row to `data/meta/S1.csv`.
4. For each physical splice: capture **3–5 frames** (slight rotation/position change) — all share one `splice_id`.
5. Every 25 samples: re-photograph scale bar (calibration drift check).

### 5.5 File naming & metadata
`data/raw/{session}/{class}/{session}_{splice_id}_{frame}.png`

`data/meta/{session}.csv` columns:
`file, session, splice_id, class, overlap_mm, gap_mm, overlap_min, overlap_max, angle_deg, material, layer, light, position_deg, motion, operator, timestamp, notes`

### 5.6 Synthetic data generator (build on Day 1 so dev starts before rig is ready)
`scripts/synth_splice.py`: renders a light drum band + dark textured strip(s); places splice with chosen overlap/gap/angle; adds shading (simulated raking light shadow at step edges), noise, blur, random brightness; writes image + exact ground truth. Used for: unit-testing Stage B measurement, stress tests, extra detector pre-training. **Never** used in final test metrics.

### 5.7 Data versioning
- Raw data NOT in git (too big). Store in `data/` (git-ignored) + zip backups per session to Google Drive.
- Commit only `data/meta/*.csv`, a `data/README.md` with counts, and a few sample images in `docs/samples/`.

---

## 6. Labelling

| What | Tool | Format | Time est. |
|---|---|---|---|
| Splice bounding box (one class `splice`, optionally per material) | **CVAT** (local Docker) or **Label Studio** (pip, local) — keeps data on our machine | COCO JSON | ~2–3 h for ~650 images |
| Speed-up | Pre-label with SAM 2 / first detector, then correct | — | saves ~50 % |
| Measurements (mm) | Already in metadata CSV from caliper | CSV | 0 |
| Pixel masks for defects (optional, for anomaly pixel metrics) | SAM 2 click-to-segment on test-set defects only | PNG masks | ~1 h |

Label guide (`docs/labeling_guide.md`): box covers both ends of the splice ± 5 mm margin, full strip width; one box per visible splice; skip splices outside central band.

---

## 7. Model selection

### 7.1 Stage A — Splice localiser (candidates)

| Candidate | Licence | Why consider | Decision rule |
|---|---|---|---|
| **RF-DETR Nano / Small** (Roboflow) | Apache-2.0 (Nano–Large) | Best small-data transfer (RF100-VL), DINOv2 backbone, 53 AP (S) COCO | **Default pick** |
| D-FINE-N / S | Apache-2.0 | Strong, light, real-time | Backup if RF-DETR install issues |
| Classical: column intensity / edge profile + peak finding | — | Zero training; works on controlled rig | Baseline + fallback |
| ~~Ultralytics YOLO11~~ | AGPL-3.0 | — | **Excluded** (licence) |

### 7.2 Stage B — Measurement (no training)

| Method | When |
|---|---|
| **Colour/intensity edges**: drum (light) vs strip (dark) → gap width directly | OPEN splice — very robust |
| **Raking-light step-edge**: shadow line at each strip end → distance between upper-end edge & lower-end edge = overlap | OVERLAP on black-on-black |
| Edge fit: Canny → Hough / RANSAC lines → angle & distance between lines; sample at N columns across width → mean/min/max | Angle + width-wise profile |
| *(Stretch)* Line laser light-section: laser stripe deformation → height step at both ends → overlap & thickness | If raking light not robust |

### 7.3 Stage C — Anomaly (benchmark in Anomalib, pick best)

| Model | Why | Notes |
|---|---|---|
| **PatchCore** | Strong, no real training, few-shot friendly | Start here |
| **Dinomaly** | SOTA-level (99.6 % I-AUROC MVTec), DINOv2 | Main challenger |
| **EfficientAD** | ~2 ms/img GPU, real-time | If latency matters |
| **AnomalyDINO** | Training-free, 1-shot 96.6 % MVTec | "Show one good splice" demo moment |
| ~~DRAEM / PaDiM~~ | Older/slower | Skip |

**Selection criteria (weighted):** image-AUROC on val (40 %), pixel-AUROC/PRO on val defect masks (20 %), recall @ ≤5 % FPR (20 %), latency (10 %), stability across lighting (10 %).

### 7.4 Stage D — Decision engine
Rules in `config/spec.yaml`; multi-frame vote (splice must be seen in ≥ 3 frames; take median mm). Priority: OPEN > EXCESS > FOLD/anomaly > ANGLED > UNDER > GOOD.

---

## 8. Training

### 8.1 Environment
```
python 3.11 venv  (.venv/)
torch + torchvision (CUDA 12.x build for RTX 4050)
anomalib (2.x), rfdetr, supervision, opencv-python, numpy, pandas, scikit-learn,
streamlit, pyyaml, matplotlib, onnxruntime-gpu / openvino
```
`requirements.txt` pinned; `scripts/check_env.py` prints GPU, CUDA, versions.

### 8.2 Stage A — RF-DETR training
- Data: COCO export, train S1–S3, val S4. Input 560–640 px.
- Augment: brightness/contrast ±30 %, blur, small rotation ±5°, horizontal flip, scale 0.8–1.2. (No vertical flip if it breaks overlap direction semantics — fine for box-only.)
- Hyper-params: start defaults (epochs 50–100, batch 4–8 for 6 GB VRAM, lr default, early stop on val mAP50).
- Output: `models/stageA_rfdetr_nano.pth` + ONNX export.

### 8.3 Stage B — Measurement tuning (no learning, but calibrated)
- Tune edge thresholds / ROI rules on **synthetic + S1** using ground-truth mm.
- Fit a linear correction (measured vs caliper) on S1–S3 only → check residual on S4.

### 8.4 Stage C — Anomalib training
- Train on GOOD crops (rectified ROI, 256×256 or 392×392) from S1–S3.
- Run PatchCore, Dinomaly, EfficientAD, AnomalyDINO with same split → `results/anomaly_benchmark.csv`.
- Threshold: choose on val S4 at target FPR ≤ 5 % (not the "adaptive/F1" default) → store in `config/spec.yaml`.
- Export best to OpenVINO/ONNX.

### 8.5 Experiment tracking
Simple & offline: every run writes `runs/{date}_{stage}_{model}/` with config, metrics.json, plots. Summary table in `results/README.md`.

---

## 9. Testing & evaluation

### 9.1 Unit / component tests (`tests/`)
- Stage B on synthetic images with known mm → MAE < 0.3 mm.
- Calibration round-trip test.
- Decision-engine rule tests (edge cases at tolerance boundaries).

### 9.2 Stage-wise metrics (on locked test session S5)

| Stage | Metric |
|---|---|
| A | mAP50, recall @ IoU 0.5, mis-localisation rate |
| B | **MAE / max error (mm)** vs caliper; Bland-Altman plot; error vs angle / lighting |
| C | Image AUROC, pixel AUROC / PRO (masked subset), recall @ 5 % FPR |
| D (end-to-end) | Per-class precision/recall/F1, **confusion matrix**, defect recall, GOOD false-alarm rate |

### 9.3 Robustness tests
Lighting L1/L2/L3, motion blur (rotation speed), drum position ±20°, new material unseen in train (dark grey), camera nudged 1 cm (re-calibration check).

### 9.4 Video / live test
Run full pipeline on 20 held-out videos → per-splice decision vs ground truth; measure FPS & latency.

### 9.5 Report
`reports/evaluation_report.md` auto-generated by `scripts/evaluate.py` (tables + plots) — goes into the client deck.

---

## 10. App / integration

- **Streamlit app** `app/app.py`: source selector (webcam / video file / image folder), live overlay (box, measured lines, mm text, heatmap toggle), PASS/FAIL banner, per-splice event log table, CSV export, settings panel (tolerances from spec.yaml).
- Event log → `logs/events.sqlite` (timestamp, splice_id, class, overlap_mm, gap_mm, angle, anomaly_score, frame path).
- Performance: ONNX/OpenVINO models, process every Nth frame, ROI-only for Stage C.
- Phase-2 hooks (stub): MQTT/OPC-UA output of PASS/FAIL (for PLC), REST endpoint.

---

## 11. Demo preparation
- **Live script (5 min):** good splice → PASS (shows 5.1 mm) → open the splice → OPEN SPLICE alarm (gap 3.8 mm) → make big overlap → EXCESS → fold one end → anomaly heatmap → show event log + KPI table.
- **Backup:** recorded screen video of the full demo (if laptop/camera fails on site) + offline test-image mode.
- **Slides (≈8):** problem & cost of bad splices · industry benchmark (Mesnac/E+L/Fraunhofer/VMI/Bridgestone) · our architecture · data & rig · results (KPIs, confusion matrix, mm accuracy) · live demo · roadmap (real TBM camera, PLC, splice prediction, backup use cases) · questions for client.
- **Questions for client:** TBM make (VMI/Mesnac/other)? Existing splice inspection? Splice tolerance spec per component? What does "CLITA" mean? Inspect during or after build? Camera mounting & PLC/OPC-UA access? Sample video allowed?
- Pack list: laptop + charger, rig, 2 lamps, webcam + spare, extension board, calibration sheet, spare strips, caliper.

---

## 12. Day-by-day schedule

| Date | Work | Deliverable |
|---|---|---|
| **Wed 3 Dec** | Plan, repo, env setup, synthetic generator v1 | `PLAN.md`, `requirements.txt`, `scripts/synth_splice.py` |
| **Thu 4 Dec** | Buy materials, build rig, camera + lighting, calibration; Anomalib smoke test on VisA | Rig working, `camera_calib.yaml` |
| **Fri 5 Dec** | Capture S1, S2 (train) + capture tool; Stage B v1 on synthetic | ~350 images + metadata |
| **Sat 6 Dec** | Capture S3 (train), S4 (val); labelling start | ~650 images, labels 50 % |
| **Sun 7 Dec** | Finish labels; train Stage A (RF-DETR); Stage B tuning on real data | Detector v1, mm MAE on val |
| **Mon 8 Dec** | Stage C benchmark (PatchCore, Dinomaly, EfficientAD, AnomalyDINO); pick best | `anomaly_benchmark.csv` |
| **Tue 9 Dec** | Decision engine + end-to-end pipeline; capture S5 (locked test) + 20 videos | `pipeline.py` working |
| **Wed 10 Dec** | Streamlit app; latency optimisation (ONNX/OpenVINO) | App v1 live on webcam |
| **Thu 11 Dec** | Final evaluation on S5, robustness tests, eval report | `evaluation_report.md` |
| **Fri 12 Dec** | Fix weak spots, thresholds, polish UI; record backup demo video | Demo-ready build |
| **Sat 13 Dec** | Slides, rehearsal ×3 (one on a different table/lighting), pack | Deck + checklist |
| **Sun 14 Dec** | 🎯 Client visit | — |

Buffer: Stage B line-laser stretch only if raking-light accuracy fails by 8 Dec.

---

## 13. Risks & mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Black-on-black overlap edges invisible | Stage B fails for overlap | Raking light; light-grey drum; line laser (stretch); two-tone strips as last resort |
| Reflections/glare on rubber | False edges | Diffuser, polariser film on lamp/lens, matte EVA |
| Not enough time to label | Stage A late | Classical localiser fallback; SAM-assisted labels; one class only |
| Anomaly false alarms from lighting changes | Bad demo | Fixed exposure, hood, train with L1/L2, threshold on val |
| Site lighting differs | Live demo unstable | Bring own hood + lamps; re-calibrate on site (5-min script) |
| GPU/driver issues | Training blocked | CPU fallback (PatchCore/OpenVINO), Colab backup |
| Overfitting to our rig | Client asks "does it work on real TBM?" | Be honest: proof-of-concept; Phase-1 on-site = their images, retrain in 1–2 weeks |
| Licence issues | Commercial risk | Apache models only; no MVTec in client deliverables |

---

## 14. Repo structure & conventions

```
TBM/
├── CLAUDE.md                 # project memory / decisions log
├── PLAN.md                   # this plan
├── BACKUP_USE_CASES.md       # parked use cases
├── README.md
├── requirements.txt
├── config/                   # camera.yaml, camera_calib.yaml, spec.yaml
├── scripts/                  # check_env, calibrate, capture, synth_splice, train_*, evaluate
├── src/tbm_splice/           # localiser.py, measure.py, anomaly.py, decision.py, pipeline.py
├── app/app.py                # Streamlit demo
├── tests/
├── data/                     # (git-ignored) raw/, crops/, coco/ ; meta/*.csv committed
├── models/                   # (git-ignored) weights
├── runs/                     # (git-ignored) experiment outputs
├── results/                  # summary tables (committed)
├── docs/                     # labeling_guide.md, samples/
└── reports/                  # research + evaluation reports
```
**Git rule:** every change → commit (author **Akshaydotryder**) → push to `github.com/Akshaydotryder/TBM` (`main`). No large binaries in git.

---

## 15. Definition of Done (for 14 Dec)
- [ ] Rig + calibration reproducible in < 10 min
- [ ] ≥ 650 labelled train/val images + locked test session S5 + 20 videos
- [ ] Stage A/B/C/D implemented, each with a test
- [ ] KPIs in §2.2 met (or honestly reported) on S5
- [ ] Streamlit app runs live from webcam at ≥ 6 FPS
- [ ] Evaluation report + 8-slide deck + backup video
- [ ] Everything pushed to GitHub

---

## 16. Phase-2 roadmap (pitch to client)
1. **Pilot on their TBM:** mount industrial camera + LED (+ optional line laser) at drum; collect 1–2 weeks of their splices; retrain.
2. **PLC integration (OPC-UA):** stop/alert machine on OPEN splice; log per green tire (barcode).
3. **Splice prediction:** ML on TBM sensor data (Bridgestone-style) → adjust before defects happen.
4. Extend to **misalignment / centring** (same camera, use case 2) and **missing component** (use case 3).
5. Backup use cases (foreign-object detection, green-tire post-build check, safety zones…) — see `BACKUP_USE_CASES.md`.
