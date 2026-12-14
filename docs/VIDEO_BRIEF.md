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

---

## C. AI-generated footage (Kling 3.0) — prompts

Settings for every clip: **Kling 3.0 · 1080p · 16:9 · 10 s · native audio OFF · camera movement: none/static**.
Each 30 s video = 3 clips of 10 s. For clips 2 and 3 use **image-to-video** with the *last frame of the previous clip* as the start frame, so the scene stays identical. Join the clips (CapCut/Clipchamp), export MP4, copy to `data/videos/`, play it from the dashboard Live tab.

The framing below matches what the inspection pipeline expects: camera straight down, the rubber strip runs **top-to-bottom** in the middle of the frame with grey drum visible left and right, and the splice joint is a **horizontal line across the strip**, lit by low light from the top of the frame.

### Negative prompt (paste into every clip)
```
camera movement, zoom, pan, tilt, handheld shake, people, hands, gloves, tools, text, labels, logos, watermark, numbers, blur, depth of field, fog, sparks, smoke, colourful lighting, multiple strips, tread pattern, finished tyre, cartoon, illustration
```

### Video 1 — FLAWLESS (expected result: PASS · GOOD on every splice)

**Clip 1 (text-to-video)**
```
Industrial machine-vision inspection footage, locked-off static camera looking straight down at the top of a large horizontal steel tire-building drum in a factory. The drum surface is matte medium-grey brushed steel and fills the whole frame. A single flat strip of black uncured rubber ply, about 60 percent of the frame width, runs perfectly straight from the top edge to the bottom edge of the frame in the centre, with grey steel drum visible on both the left and right sides. The drum rotates slowly and steadily so the rubber strip moves smoothly downward through the frame. A hard, low-angle white LED light comes from the top of the frame, raking across the surface and revealing fine rubber texture. Halfway through the clip, a splice joint enters from the top: the start of the strip overlaps the end of the strip by a small, even amount, forming one thin, perfectly straight horizontal step line across the full width of the strip, with a bright highlight along the upper edge and a narrow shadow just below it. The joint is clean, flat, straight, with no gaps, folds or bubbles. Sharp focus, neutral colours, realistic, high detail, 1080p.
```
**Clip 2 (image-to-video, start = last frame of clip 1)**
```
Continue exactly the same shot: same static top-down camera, same grey steel drum, same black rubber strip centred top-to-bottom, same low raking light from the top. The drum keeps rotating slowly so the strip moves downward. The clean straight splice joint passes through the centre of the frame and exits at the bottom; then plain, uniform rubber strip with no joint passes for the rest of the clip. Nothing else changes. Realistic machine-vision footage.
```
**Clip 3 (image-to-video, start = last frame of clip 2)**
```
Continue exactly the same shot and lighting. The drum completes another slow revolution: a second clean splice joint enters from the top, a thin perfectly straight horizontal step line across the full width of the black rubber strip with a small even overlap, a bright highlight on its upper edge and a narrow shadow below. It moves smoothly down through the centre of the frame. No gaps, no folds, no bubbles, no angle. Static camera, realistic.
```

### Video 2 — DEFECTS (expected result: FAIL with the named defect)

Same camera, drum, strip and light as Video 1 — only the joint changes. One defect per clip so each one is clearly visible.

**Clip 1 — OPEN SPLICE (gap)** (text-to-video)
```
Industrial machine-vision inspection footage, locked-off static camera looking straight down at the top of a large horizontal steel tire-building drum. Matte medium-grey brushed steel drum fills the frame. A flat strip of black uncured rubber ply, about 60 percent of the frame width, runs straight from top to bottom in the centre with grey steel visible on both sides. The drum rotates slowly so the strip moves downward. Low-angle white LED light from the top of the frame rakes across the surface. A defective splice passes through the centre of the frame: the two cut ends of the rubber strip do NOT meet — there is a clearly visible open gap, a straight horizontal band of bare shiny grey steel drum about the width of a pencil, running across the full width of the strip between the two black rubber ends. The gap edges are straight and parallel. Sharp focus, realistic, 1080p.
```
**Clip 2 — EXCESS OVERLAP** (image-to-video from a GOOD-strip frame, or text-to-video with the Clip 1 scene text)
```
Same static top-down shot, same grey drum, same black rubber strip and raking light from the top. The drum rotates slowly. A defective splice passes through the centre: the start of the rubber strip lies on top of the end of the strip with a very large overlap — a wide double-thickness band about the width of a thumb across the full width of the strip, clearly thicker and raised, with a bright highlight on its upper edge and a dark shadow line along its lower edge. Both edges are straight and horizontal. No gaps. Realistic machine-vision footage.
```
**Clip 3 — ANGLED SPLICE** (image-to-video, start = last frame of clip 2)
```
Same static top-down shot, same drum, strip and lighting. The drum rotates slowly. A defective splice passes through the centre: the joint line is cut at a visible diagonal — it runs across the strip tilted about 10 to 15 degrees from horizontal, one side higher than the other, a thin step line with a highlight on its upper edge and a narrow shadow below. Otherwise clean, no gaps, no folds. Realistic.
```
**Optional Clip 4 — FOLD / WRINKLE**
```
Same static top-down shot, same drum, strip and lighting. A defective splice passes through the centre: a straight horizontal joint line, but in the middle of the strip the rubber is folded and wrinkled at the joint — a small raised crease and a trapped air bubble making an irregular bump with uneven highlights and shadows. Realistic.
```

### Tips
- Generate each clip 2–3 times and keep the one where the joint stays **straight and the same width** for the whole pass; AI often morphs the joint mid-clip.
- If the strip drifts sideways or the camera moves, regenerate — the measurement assumes a fixed camera.
- Best consistency: first make one still image of the scene (Kling image generator, same Clip 1 text), then build **every** clip with image-to-video from that still.
