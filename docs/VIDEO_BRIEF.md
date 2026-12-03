# Video brief — footage for the splice-inspection demo

Two kinds of video serve two different jobs. Do not mix them up.

| Job | What it is | Will the AI inspect it? |
|---|---|---|
| **A. Context reel** (stock) | Wide shots of tire factories / TBMs for the intro slide | **No** — camera too far, splice is a few px; the system will mostly say "NO SPLICE IN VIEW" |
| **B. Inspection footage** (self-shot) | Close, top-down shots of a ply splice on a drum | **Yes** — this is what the pipeline is built for |

Stock libraries almost never have job-B footage (close, fixed-camera splice shots are proprietary factory data). Buy stock only for job A; shoot job B yourselves on the mock-up drum (PLAN.md §4–5).

---

## A. Stock footage — what to search for

**Search terms (try each):**
`tire building machine` · `tyre building drum` · `green tire` · `tire manufacturing` · `tire factory` · `rubber calendering` · `tire production line` · `tire curing press` · `rubber ply cutting` · `tire assembly automation`

**Pick clips that show:**
1. A building drum rotating with plies being wrapped (best single shot).
2. A rubber/fabric ply strip being fed and cut, ideally showing the cut end meeting the start (the splice).
3. Green (uncured) tire being removed from the drum.
4. Overview of a tire plant line (establishing shot).
5. An operator inspecting a tire by hand (shows the "manual inspection" problem we automate).

**Specs to buy:** 1080p or 4K, 10–30 s, no watermark, H.264 MP4, **commercial/standard licence** (we show it to a client — free "editorial only" licences are not enough).

**Where (paid):**
- Shutterstock — https://www.shutterstock.com/video/search/tire-building-machine
- Pond5 — https://www.pond5.com/search?kw=tire-manufacturing&media=footage
- Adobe Stock — https://stock.adobe.com/search/video?k=tire%20factory
- Storyblocks (subscription, unlimited downloads) — https://www.storyblocks.com/video/search/tire-factory
- Getty Images — https://www.gettyimages.com/videos/tire-manufacturing

**Free alternatives (check each clip's licence):**
- Pexels — https://www.pexels.com/search/videos/tire%20factory/
- Pixabay — https://pixabay.com/videos/search/tire%20factory/

Machine makers (VMI, Mesnac, HF/Harburg-Freudenberger) publish product videos on YouTube. Fine to *watch* for learning; **do not download/re-use** them in the demo without written permission.

---

## B. Inspection footage — shot list to film yourselves

Use the mock-up drum (PVC pipe / cardboard tube 110–200 mm Ø, matte grey or black) and a strip of black rubber sheet / EPDM / black craft foam (1–3 mm thick, 60–150 mm wide).

**Camera setup (must match the model's assumptions):**
- Phone or USB webcam **fixed** on a stand, lens **perpendicular** to the drum surface, **15–25 cm** away.
- Splice line runs **horizontally** across the frame; the strip runs **vertically** and fills ~50–70 % of the width with grey drum visible on both sides.
- **Raking light**: one LED bar/torch at a low angle (15–30°) from the top of the frame, so the upper layer's edge shows a bright highlight and a shadow.
- Lock focus and exposure (tap-and-hold on phone), 1080p, 30 fps, no zoom, no auto-HDR.
- Put a 10 mm checkerboard or a ruler in the first 3 s of every clip (scale calibration).

**Clips (10–20 s each, slowly rotate the drum so the splice passes through the frame):**

| # | Clip | How to make it | Expected result |
|---|---|---|---|
| 1 | GOOD ×5 | overlap 4–7 mm, straight | PASS · GOOD |
| 2 | OPEN_SPLICE ×3 | leave a 2–6 mm gap | FAIL · OPEN |
| 3 | EXCESS_OVERLAP ×3 | overlap 10–20 mm | FAIL · EXCESS |
| 4 | UNDER_OVERLAP ×3 | overlap 1–2.5 mm | FAIL · UNDER |
| 5 | ANGLED_SPLICE ×3 | cut end at 8–15° | FAIL · ANGLED |
| 6 | FOLD_WRINKLE ×3 | pinch a fold / trapped bubble at the joint | FAIL · FOLD |
| 7 | NO SPLICE ×2 | plain strip, no joint | NO SPLICE IN VIEW |
| 8 | Lighting stress ×2 | GOOD splice with room lights on/off | still PASS |

Write the true mm values on paper in each clip's first frame (or a sidecar CSV) — they become ground truth for the evaluation report.

**Run them:** copy MP4s into `data/videos/`, then in the dashboard Live tab type `data/videos/clip1.mp4` and press Start (or use `scripts/capture.py` with the webcam directly).
