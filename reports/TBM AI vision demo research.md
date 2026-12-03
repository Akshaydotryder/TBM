# TBM AI vision demo research

*Prepared 3 Dec 2026 for the client site visit on 14 Dec 2026.*
*Your machine: Ryzen 7 7735HS, 16 GB RAM, RTX 4050 Laptop GPU (6 GB), Python 3.11. That is enough to train every model recommended here.*

---

## 1. What is a TBM?

A **Tire Building Machine (TBM)** is where a tire is first put together. It does not make rubber and it does not cure the tire. It takes ready-made rubber components and wraps them, layer by layer, around a rotating cylinder called the **building drum**. The result is a soft, uncured "**green tire**." The green tire then goes to a curing press, where heat and pressure vulcanise it and form the tread pattern.

### Components that arrive at the TBM (all made in earlier steps)

| Component | What it is | Why it matters |
|---|---|---|
| **Inner liner** | Thin, airtight rubber sheet; the innermost layer | Keeps the air in (a tubeless tire has no tube) |
| **Body ply / carcass ply** | Rubber sheet with textile cords (polyester or rayon) running through it | The "skeleton" of the tire |
| **Bead (+ apex/filler)** | Steel-wire hoops with a rubber wedge | Anchors the tire to the wheel rim |
| **Sidewall** | Rubber strips for the sides | Protects the sides; carries the printed markings |
| **Steel belts** | Rubber sheets with steel cords, laid at an angle | Strength and stability under the tread |
| **Cap ply** | Nylon overlay on top of the belts | Holds the belts in place at high speed |
| **Tread** | Thick profiled rubber strip | The part that touches the road |

### The building sequence (two-stage radial TBM, which is typical)

1. **Stage 1: carcass drum.** Inner liner goes on, then body ply (or plies), then sidewalls. The bead rings are set and the ply is **turned up** around them. This makes the **carcass**.
2. **Belt-tread drum (built alongside).** The belts, cap ply and tread are wound on a separate drum to make a "belt-tread package."
3. **Stage 2: shaping drum.** The carcass is inflated into a toroid (doughnut) shape. A **transfer ring** brings the belt-tread package over it and the two are pressed together.
4. **Stitching.** Rollers press every layer together to squeeze out air and bond the layers.
5. The green tire is unloaded and sent to curing.

Some plants use **single-stage (unistage)** machines, which do everything on one drum ([patent example](https://patents.google.com/patent/US4105487)).

### The critical word: SPLICE

Every sheet wrapped around the drum has a start and an end. Where they meet is the **splice**.
- **Correct:** a small, controlled **overlap** (a few mm).
- **Open splice:** a gap, where the ends don't meet. This is serious: it is a weak spot and can cause air leaks.
- **Excess overlap:** too much material at one point. This causes lumps, imbalance and uniformity problems.
- **Misalignment / off-centre:** a component is shifted sideways from the drum centreline, so the tire is asymmetric.
- **Missing component:** an operator skipped a strip or chafer.
- **Other:** wrinkles, trapped air (blisters), wrong material (wrong SKU), foreign matter.

The client's terms "ply overlap" and "misalignment" are almost certainly about **splice quality and component centring on the drum**.

> **"CLITA":** I could not find this term in any public tire source. It is probably a plant-specific abbreviation, for example a component or a step. **Ask the client what it means at the visit.** Asking good questions there earns credibility.

### What the industry already uses (sets the bar for your demo)

- **Fraunhofer SpliceChecker:** records height profiles of each layer as it goes onto the drum and reports overlap or open splice across the full width, at speeds up to 120 m/min ([Fraunhofer](https://iis.fraunhofer.de/en/ff/zfp/products/splicechecker.html)).
- **Laser/vision splice checks:** Steelastic and others measure splice height and angle on belt material and flag open splices ([Vision Systems Design](https://www.vision-systems.com/factory/article/16736797/automotive-steel-belts-checked-by-3d-vision)).
- **Splice sensors in automatic ply stitchers** ([US11654646](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11654646)), and **drum-mounted optics that measure overlap** from leading and trailing edge angles ([US10792877](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/10792877)).
- **X-ray inspection** finds hidden splice and cord defects in finished or green tires ([US3614432](https://patentimages.storage.googleapis.com/e9/b6/f9/4986b4b026c052/US3614432.pdf)).

**Takeaway:** today, splice and alignment inspection is mostly done by **measuring geometry** (laser profiles, edge positions), not by "AI" alone. A strong pitch is a hybrid: **AI finds that something is wrong and where; classical geometry measures how much (in mm).** That is also exactly why the CEO's plan pairs models with "OpenCV geometry."

---

## 2. Where AI fits on a TBM (the client's scope, explained)

| Area | What AI does | Technology |
|---|---|---|
| Operator presence / idle time | Detect the person near the machine, time when they are present or absent | Person detection + zone logic |
| Cycle time | Split a build cycle into steps (load ply → stitch → unload) and time each step | Detection events (+ PLC signals) |
| Material / SKU verification | Read the label or barcode on a material roll and check it against the recipe | OCR / barcode |
| Missing component | Count and locate the expected strips/components and compare to the recipe | Object detection + rules |
| Misalignment | Measure each component edge's position against the drum centreline | Edge detection / segmentation + geometry |
| Ply overlap / open splice | Find the splice line and measure gap or overlap width | Anomaly detection + geometry (laser in production) |
| Surface anomaly | Flag anything that "looks unusual" (wrinkles, blisters, foreign matter) | Unsupervised anomaly detection |
| SOP sequence compliance | Check that the operator does steps in the right order | Action recognition (video) |
| PLC integration | Read actual machine states and correlate with vision | Industrial I/O (OPC-UA/Modbus); not AI |

---

## 3. Easiest to hardest: what YOU can build for 14 Dec

| Rank | Use case | Ease | Demo impact | Why |
|---|---|---|---|---|
| 1 | **Operator detection + idle-time zones** | ★★★★★ | Medium | Pre-trained person detectors work out of the box, so no training is needed. Draw a zone and time presence/absence. Works on stock video. |
| 2 | **Surface/assembly anomaly detection (heatmap)** | ★★★★☆ | **High** | Trained **only on "good" images**, so no defect labels are needed. Produces a red heatmap on the defect, which is very visual. |
| 3 | **Misalignment measurement (OpenCV)** | ★★★★☆ | **High** | Edge detection plus a reference line gives "offset = 4.2 mm, FAIL." Deterministic and explainable. Needs a controlled camera view. |
| 4 | **Missing component** | ★★★☆☆ | High | Train a detector on ~100–200 labelled images, then rule: "expected 5 strips, found 4." |
| 5 | **Label OCR / barcode verification** | ★★★★☆ | Medium | PaddleOCR / pyzbar work pre-trained. Easy, but less "wow" for a defect story. |
| 6 | **Ply overlap / open splice width** | ★★☆☆☆ | Very high | Real precision needs laser/height data. With a camera you can show detection plus an approximate width on a mock-up. |
| 7 | **Cycle-time decomposition** | ★★☆☆☆ | Medium | Needs real machine footage with a stable view. |
| 8 | **SOP sequence / action recognition** | ★☆☆☆☆ | High | Video models need lots of labelled client video. **Not realistic in 10 days.** |
| 9 | **PLC integration** | N/A | N/A | Requires the client's machine. Describe it in the architecture slide only. |

**Recommended demo scope:** #2 + #3 + #4 as one "**Green Tire Build Inspection**" pipeline on a mock-up drum. Add #1 on stock factory video as a second, quick "operator & idle-time" tab if time allows.

---

## 4. Data: the honest picture, and the plan

### Public data does NOT cover green-tire building defects
I found no public dataset of green tires, building drums or splice defects. What exists:

| Dataset | What | Size / licence | Use for us |
|---|---|---|---|
| [Kaggle: Tyre Quality Classification](https://www.kaggle.com/datasets/warcoder/tyre-quality-classification) | Finished tires, good vs defective (cracks) | 1,854 images | Weak match. Could pre-train an anomaly demo on rubber texture. |
| [Roboflow: Tyre defect detection](https://universe.roboflow.com/yolo-3tbbw/tyre-defect-detection-mmzzm) | Bulge, cracks, flat spots on used tires | ~1.7k images | Weak match (road wear, not manufacturing). |
| [Roboflow: tire defect detection 2](https://universe.roboflow.com/yolov8-kvopy/tire-defect-detection-2) | 309 images, CC BY 4.0 | Small | Weak match. |
| [**Zenodo tire X-ray defects (Shanghai Univ.)**](https://zenodo.org/records/11381120) | X-ray, classes **"open"**, cord_defects, impurity, belt edge | 1,905 images, 57 MB | **Best real-manufacturing match.** "Open" likely means open splice/cord opening. Good for a "we can also do X-ray" slide. Check the licence on the record. |
| [Sailun X-ray paper](https://arxiv.org/pdf/2402.18527) | 1,054 tire X-rays (blisters, wire defects) | Download availability unclear | Reference only. |
| [MVTec AD](https://www.mvtec.com/company/research/datasets/mvtec-ad) / [MVTec AD 2](https://www.mvtec.com/company/research/datasets/mvtec-ad-2) / MVTec LOCO | Standard anomaly benchmarks (LOCO = missing or wrong parts) | **CC BY-NC-SA: non-commercial only** | Use to **validate your pipeline and learn**. Do NOT ship a client product trained on it. Showing it in a sales demo is a grey area; MVTec asks you to contact them if unsure. |

### Stock footage
- Free sites (Pexels/Pixabay) did not show TBM footage in my searches; check them manually.
- **Paid, licensed clips of TBMs exist**: e.g. Motion Elements "[rolling drum forming tire machine](https://www.motionelements.com/stock-video-13450117-rolling-drum-forming-tire-machine-in-action)", "[tire production machine close-up](https://www.motionelements.com/stock-video-13275145-tire-production-machine-close-up)", [Storyblocks tire manufacturing](https://www.storyblocks.com/video/search/tire-manufacturing) (~300 clips), [Getty "making tires"](https://www.gettyimages.in/videos/making-tires). A few dollars each buys you **legal footage for the operator/idle-time demo.**
- YouTube factory tours (e.g. Pirelli or Michelin tours) are fine to **watch and learn from**, but don't put them in a client demo without permission.

### ✅ Recommended data plan: build your own mock-up (the strongest option)
Because no public data matches, **make a controlled mini "building drum"**:
- **Drum:** a PVC pipe / paint roller / large tin can (10–15 cm diameter) on a stand, which you can rotate by hand or with a cheap motor.
- **Plies:** strips of black EVA craft foam or rubber sheet (looks like green rubber), plus a contrasting strip for the "inner liner" and thin strips as "components."
- **Camera:** your laptop webcam or a phone on a fixed mount, with **fixed lighting** (a desk lamp; avoid daylight changes).
- **Capture:**
  - **Train set:** 150–300 photos of **correct** builds (proper small overlap, centred, all components). Vary rotation slightly.
  - **Test set (separate session):** 30–50 more good images, plus 15–30 of each defect: **excess overlap, open splice (gap), shifted strip (misalignment), missing strip, wrinkled/folded strip, foreign object.**
  - Record a **short video** of a build with defects introduced, which becomes the live demo.
- **Labels:** for the missing-component detector, box the strips in [Roboflow](https://roboflow.com) (free tier) or CVAT on ~150 images.

This gives you real train/test separation, controlled defects, and a demo you can **reproduce live** in front of the client: put a strip on wrong and the system flags it. That is far more convincing than a slideshow. It also sidesteps every licence problem.

*Optional:* top up with synthetic images (OpenCV: draw dark textured strips on a cylinder render, randomly shifted or with gaps) for extra test cases.

---

## 5. Review of the CEO's proposed stack

| CEO proposal | Verdict | Better / easier option | Why |
|---|---|---|---|
| **Anomalib** framework | ✅ **Keep** | Same | Industry standard, open source, supports export to OpenVINO for fast CPU inference. Its model list now includes newer models: Dinomaly, GLASS, SuperSimpleNet, UniNet, AnomalyDINO, VLM-AD ([docs](https://anomalib.readthedocs.io/en/latest/markdown/guides/reference/models/image/)). |
| **PatchCore** | ✅ **Keep (first model)** | Same | No real training (it stores features of good images), works with ~50–200 good images, strong accuracy. Best first try. |
| **EfficientAD** | ✅ Keep | Same | ~2 ms/image on a GPU and >600 images/s, accuracy close to PatchCore ([paper](https://arxiv.org/pdf/2303.14535)). Best for **real-time live video**. Training takes longer, but your RTX 4050 handles it. |
| **PaDiM** | ⚠️ Optional | Skip for the demo | Older baseline; lower accuracy than PatchCore. |
| **DRAEM** | ❌ Drop for the demo | — | Slow to train, needs synthetic-anomaly tuning, outperformed by newer models. |
| *(not in plan)* | ➕ **Add: Dinomaly** | — | DINOv2-based; image AUROC **99.6% on MVTec AD, 98.7% on VisA** ([paper](https://arxiv.org/html/2405.14325v2)); Dinomaly2 reports 99.9% ([paper](https://arxiv.org/html/2510.17611v2)). Already in Anomalib. **This is the "DINOv2" idea done properly, with no labels.** |
| *(not in plan)* | ➕ **Add: AnomalyDINO** | — | **Training-free, few-shot**: 96.6% image AUROC on MVTec AD with **one good image** ([WACV 2025](https://arxiv.org/pdf/2405.14529)). Great for a "**show it one good example and it works**" moment. Listed in Anomalib. |
| *(not in plan)* | ➕ Consider: GLASS / SuperSimpleNet | — | GLASS reports 99.9% detection AUROC on MVTec AD ([paper](https://arxiv.org/html/2407.09359)). SuperSimpleNet is ~98.4% and can **also use a few labelled defects** if you have them ([paper](https://arxiv.org/html/2408.03143v2)). Both in Anomalib. |
| **DINOv2 + segmentation head** (ply overlap) | ⚠️ **Overkill for now** | Anomaly heatmap (Dinomaly/PatchCore) **+ OpenCV edge measurement** | A segmentation head needs pixel-level labels you don't have. Overlap is a **geometry measurement**, which is how industry does it (height profiles/laser). |
| **Segmentation + OpenCV reference comparison** (misalignment) | ✅ Keep the OpenCV part | OpenCV only (Canny edges / line fit vs reference line) on a fixed camera | Precise, explainable, gives mm values, no training needed. Add segmentation only if the edges are hard to see. |
| **RT-DETR** (missing component) | ✅ Idea right, model upgrade | **RF-DETR (Nano/Small, Apache-2.0)** or **D-FINE (Apache-2.0)** | RF-DETR-S: 53.0 COCO AP vs D-FINE-S 50.6 vs YOLO11-S 44.4, and it is designed to fine-tune well on small datasets ([RF-DETR benchmarks](https://rfdetr.roboflow.com/learn/benchmarks/)). Check the licence per variant: XL/2XL are not Apache. **Avoid Ultralytics YOLO for a client product**: AGPL-3.0 means open-sourcing your code or buying a licence. |
| **MVTec LOCO research** (missing/wrong parts) | ⚠️ Research only | Detector counts + rule engine | State of the art (SALAD, ICCV 2025) reaches 96.1% AUROC on LOCO ([paper](https://openaccess.thecvf.com/content/ICCV2025/papers/Fucka_SALAD_--_Semantics-Aware_Logical_Anomaly_Detection_ICCV_2025_paper.pdf)), but that is research code. "Expected N components, found N-1" is simpler and fully explainable. |
| **DINOv2 + custom classifier + PatchCore + rules** (improper assembly) | ⚠️ Simplify | Detector positions + order rules + anomaly heatmap | A classifier needs many labelled "improper" examples. Rules over detections plus the anomaly score cover the demo. |
| **ByteTrack / BoT-SORT** | ✅ Keep (for the operator demo) | Same (via the `supervision` library) | Standard, easy. |
| **VideoMAE / V-JEPA 2** (SOP activities) | ❌ **Not for this demo** | Phase 2 after client video exists | Needs hours of labelled client video. Pitch it as the roadmap. |
| **SAM 2** | ⚠️ Optional helper | Use it to **speed up labelling** (click to segment) | Not needed in the runtime pipeline. |
| **PaddleOCR** | ✅ Keep | Same (+ `pyzbar` for barcodes) | Pre-trained, easy add-on. |

### Overall verdict
The CEO's plan is a **sound long-term architecture**, with the right model families and a sensible hybrid of AI and geometry. For a **10-day demo** it is too broad. Changes:
1. **Lead with unsupervised anomaly detection** (PatchCore → Dinomaly; AnomalyDINO for the few-shot wow). This replaces "DINOv2 + seg head" and "DINOv2 + classifier" with an approach that needs **zero defect labels**.
2. **Measure geometry with OpenCV** (misalignment offset, splice gap/overlap width) on top of the heatmap.
3. **Swap RT-DETR for RF-DETR / D-FINE** for missing components; avoid AGPL YOLO.
4. **Defer** VideoMAE/V-JEPA, DRAEM, PaDiM, LOCO research models and PLC to the roadmap slide.

---

## 6. Suggested 10-day plan

| Days | Task |
|---|---|
| 3–4 Dec | Install Anomalib + PyTorch (CUDA) on the RTX 4050. Run PatchCore on one MVTec category to learn the workflow (internal learning only). |
| 4–5 Dec | Build the mock-up drum and capture the train/test images and a demo video. |
| 6–7 Dec | Train PatchCore, Dinomaly and EfficientAD on the "good" images; compare on the test set (AUROC, F1, heatmaps). Pick the best. |
| 7–8 Dec | OpenCV misalignment and splice-gap measurement (mm via a calibration ruler in view). |
| 8–9 Dec | Label ~150 images, fine-tune RF-DETR Nano/Small for components, add the missing-component rule. |
| 10–11 Dec | One app (Streamlit or Gradio): live webcam → heatmap + PASS/FAIL + measurements + event log. Optional tab: operator/idle time on licensed stock video. |
| 12–13 Dec | Rehearse, fix lighting/thresholds, record a backup video in case the live demo fails, prepare slides (architecture, roadmap, questions for the client). |

### Questions to ask the client on 14 Dec
- Inspect **during** the build, **after** it, or both? (This decides camera placement, as the CEO noted.)
- What does "**CLITA**" mean?
- Which defects cost them the most scrap today? What are the splice overlap tolerances (mm)?
- Machine make (VMI, Mesnac, other), 1-stage or 2-stage, drum sizes, cycle time?
- Can we mount cameras and record sample video? Is PLC access possible (OPC-UA/Modbus)?
- Do they already use laser splice inspection?

---

### Sources
- Fraunhofer SpliceChecker: https://iis.fraunhofer.de/en/ff/zfp/products/splicechecker.html
- Vision Systems Design, steel belts 3D vision: https://www.vision-systems.com/factory/article/16736797/automotive-steel-belts-checked-by-3d-vision
- Patents: US4105487, US10792877, US11654646, US3614432, US5206720 (via Google Patents / USPTO)
- Tire manufacturing overview: https://wikipedia.com/wiki/Tire_manufacturing ; https://www.continental-tires.com/products/b2c/tire-knowledge/tire-production.html ; https://www.tiretechnologyinternational.com/features/feature-tire-building-machines.html
- Anomalib model list: https://anomalib.readthedocs.io/en/latest/markdown/guides/reference/models/image/
- Dinomaly: https://arxiv.org/html/2405.14325v2 ; Dinomaly2: https://arxiv.org/html/2510.17611v2
- EfficientAD: https://arxiv.org/pdf/2303.14535 ; PatchCore: https://arxiv.org/pdf/2106.08265
- AnomalyDINO: https://arxiv.org/pdf/2405.14529
- SuperSimpleNet: https://arxiv.org/html/2408.03143v2 ; GLASS: https://arxiv.org/html/2407.09359
- SALAD (LOCO): https://openaccess.thecvf.com/content/ICCV2025/papers/Fucka_SALAD_--_Semantics-Aware_Logical_Anomaly_Detection_ICCV_2025_paper.pdf ; LA-EAD: https://pmc.ncbi.nlm.nih.gov/articles/PMC12389957
- RF-DETR benchmarks & licences: https://rfdetr.roboflow.com/learn/benchmarks/ ; https://blog.roboflow.com/rf-detr/
- Datasets: https://www.kaggle.com/datasets/warcoder/tyre-quality-classification ; https://universe.roboflow.com/yolo-3tbbw/tyre-defect-detection-mmzzm ; https://universe.roboflow.com/yolov8-kvopy/tire-defect-detection-2 ; https://zenodo.org/records/11381120 ; https://arxiv.org/pdf/2402.18527
- MVTec licence: https://www.mvtec.com/company/research/datasets/mvtec-ad
- Stock footage: https://www.motionelements.com/stock-video-13450117-rolling-drum-forming-tire-machine-in-action ; https://www.storyblocks.com/video/search/tire-manufacturing ; https://www.gettyimages.in/videos/making-tires
