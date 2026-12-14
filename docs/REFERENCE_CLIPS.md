# Reference reel — real TBM footage review

Output: `data/videos/tbm_reference_reel.mp4` (99 s, 1280×720, captioned; not in git).
Built from 4 downloaded videos (`BTU TYRE BUILDING MACHINE.mp4` and its `360P` copy are identical).

| # | Reel time | Source (time) | What it shows | Relevant use case |
|---|---|---|---|---|
| 1 | 0:00–0:09 | VMI MAXX (0:00–0:09) | Automated TBM overview | Context |
| 2 | 0:09–0:19 | VMI MAXX (1:14–1:24) | Ply applied onto the drum by the servicer | Ply overlap / splice |
| 3 | 0:19–0:27 | BTU (0:52–1:00) | Inner liner on drum; operator cuts and joins the splice | **Ply overlap / splice** |
| 4 | 0:27–0:35 | BTU (1:19–1:27) | Operator presses / stitches the splice by hand | **Ply overlap / splice** |
| 5 | 0:35–0:48 | Indian plant (1:44–1:57) | Ply/belt fed onto the drum | Ply overlap, misalignment |
| 6 | 0:48–1:01 | Indian plant (2:00–2:13) | Red centre-line marks on drum | **Misalignment** (reference line) |
| 7 | 1:01–1:13 | BTU (2:04–2:16) | Carcass on drum with marking line | Misalignment |
| 8 | 1:13–1:20 | VMI MAXX (1:26–1:33) | Carcass shaping close-up, ply seams | Splice / surface anomaly |
| 9 | 1:20–1:30 | Motorcycle TBM (0:21–0:31) | Operator places each component by hand | Missing component, SOP |
| 10 | 1:30–1:39 | VMI MAXX (0:21–0:30) | Green tire removed from drum | Context |

## Finding: the current splice model cannot run on this footage
Running the splice inspector on 1 frame/s of the best segments: mostly `NO_SPLICE`, and every `OPEN_SPLICE` was **false** (machine edges / drum slots read as gaps). The model expects a fixed, close, top-down view of the splice; these are hand-held, side-on factory shots with operators in the way. No clip shows a splice clearly enough to measure overlap in mm.

What the footage *is* good for: context in the pitch; segment 6 (red centre-line on drum) is a plausible base for a misalignment demo; segment 9 for operator / missing-component use cases.

## Licence caveat
These are third-party videos (one carries a Douyin watermark; VMI MAXX is VMI's marketing video). Use for **internal review only**; do not show to the client or publish without the owners' permission.
