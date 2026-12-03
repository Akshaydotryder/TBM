# Backup AI use cases (NOT in CEO's list) — parked for later

Status: **BACKUP / parked** (decided 2026-12-03). Current focus is the CEO's defect-detection use cases.
Evidence & sources: see `reports/TBM industry AI landscape.md` §5.

| # | Use case | Real-world backing | Ease | Pitch value |
|---|---|---|---|---|
| 1 | **Foreign-object detection** on tread/ply before it goes on the drum (plastic liner, wood chips, debris) | VMI MAXX Foreign Object Detection (2024, camera + AI, retrofittable) | ★★★★ | Same anomaly tech as demo; each catch = one tire not scrapped |
| 2 | **Green-tire post-build inspection station** (splice check, radial run-out, visual check before curing) | DataVision GT-SCAN; Mesnac PRO-VIS run-out control | ★★★ | Catches defects while tire is still reworkable |
| 3 | **Predictive splice / uniformity ML from TBM sensor (PLC) data** | Bridgestone patent US12090718 (neural net predicts splice tolerance), Bridgestone EXAMATION (480 pts/tire, >15% uniformity), Kalypso/Rockwell | ★★ (needs PLC data) | Highest ROI in literature; move from detect → predict |
| 4 | **Closed-loop correction** — vision measures offset, machine auto-adjusts servicer/applicator | Delta SCARA vision X/Y/θ correction; VMI self-adjusting processes | ★★ | Detect → prevent |
| 5 | **TBM stop-reason video + green-tire buffer counting (OEE)** | Fabrico camera add-on | ★★★★ | Cheap, fast ROI, low risk |
| 6 | **Bead / apex inspection** (presence, orientation, 360°) | Bead-apex 360° inspection patents (US11533441) | ★★★ | Mis-seated bead = critical defect |
| 7 | **Material roll label + expiry / tack-age check** (old components lose tack → scrap) | DataVision label inspection; Apollo barcode traceability | ★★★★ | OCR + rules, easy |
| 8 | **AI on X-ray / shearography inspection** (different station from TBM) | Hankook (+KAIST), Nexen (+Neurocle), Michelin TreadVision, Sailun dataset | ★★★ | Proven; public X-ray datasets exist |
| 9 | **Operator safety** — hand/body in danger zone near rotating drum, PPE check | PPE vision patent US9143843; ERJ on TBM safety zones | ★★★★ | Easy with person/pose detection; plant-management appeal |
| 10 | **Knowledge assistant / agentic AI for TBM troubleshooting** | CEAT agentic chatbots with video knowledge base | ★★★ | GenAI angle, low data need |
