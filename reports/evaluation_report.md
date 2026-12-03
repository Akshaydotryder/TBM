# Evaluation report

*Dataset:* `C:\Users\ASUS\Desktop\Tbm_PROJ\data\synthetic` · *split:* **test** · *images:* 300 · *localiser:* classical · *anomaly:* anomalib:patchcore · *device:* cuda

## KPIs (targets from PLAN.md §2.2)

| KPI | Result | Target | Status |
|---|---|---|---|
| Splice localisation recall | 100.0% | >= 98% | ✅ |
| Overlap MAE (mm) | 0.18 | <= 1.00 | ✅ |
| Gap MAE (mm) | 0.35 | <= 1.00 | ✅ |
| Defect recall | 99.4% | >= 95% | ✅ |
| False-alarm rate on GOOD | 6.0% | <= 5% | ❌ |
| Class accuracy | 94.3% | >= 90% | ✅ |
| Latency p95 (ms) | 30 | <= 150 | ✅ |
| Overlap max error (mm) | 1.86 | — | |
| Angle MAE (°) | 0.14 | — | |
| Latency p50 (ms) | 26 | — | |

## Per-class

| Class | Precision | Recall | F1 | Support |
|---|---|---|---|---|
| GOOD | 1.00 | 0.94 | 0.97 | 133 |
| OPEN_SPLICE | 0.82 | 1.00 | 0.90 | 46 |
| EXCESS_OVERLAP | 1.00 | 0.98 | 0.99 | 45 |
| UNDER_OVERLAP | 1.00 | 1.00 | 1.00 | 27 |
| ANGLED_SPLICE | 1.00 | 0.97 | 0.99 | 34 |
| FOLD_WRINKLE | 0.57 | 0.53 | 0.55 | 15 |

## Confusion matrix (rows = truth, columns = prediction)

| truth \ pred | ANGLED_SPLICE | EXCESS_OVERLAP | FOLD_WRINKLE | GOOD | NO_SPLICE | OPEN_SPLICE | UNDER_OVERLAP |
|---|---|---|---|---|---|---|---|
| **ANGLED_SPLICE** | 33 | 0 | 0 | 0 | 0 | 1 | 0 |
| **EXCESS_OVERLAP** | 0 | 44 | 0 | 0 | 1 | 0 | 0 |
| **FOLD_WRINKLE** | 0 | 0 | 8 | 0 | 0 | 7 | 0 |
| **GOOD** | 0 | 0 | 6 | 125 | 0 | 2 | 0 |
| **OPEN_SPLICE** | 0 | 0 | 0 | 0 | 0 | 46 | 0 |
| **UNDER_OVERLAP** | 0 | 0 | 0 | 0 | 0 | 0 | 27 |

> Synthetic results validate the pipeline logic only. KPIs must be re-measured on the locked real-rig test session (S5) before any claim to the client.
