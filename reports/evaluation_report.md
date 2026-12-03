# Evaluation report

*Dataset:* `C:\Users\ASUS\Desktop\Tbm_PROJ\data\synthetic` · *split:* **test** · *images:* 300 · *localiser:* classical · *anomaly:* none · *device:* cpu

## KPIs (targets from PLAN.md §2.2)

| KPI | Result | Target | Status |
|---|---|---|---|
| Splice localisation recall | 100.0% | >= 98% | ✅ |
| Overlap MAE (mm) | 0.18 | <= 1.00 | ✅ |
| Gap MAE (mm) | 0.35 | <= 1.00 | ✅ |
| Defect recall | 94.6% | >= 95% | ❌ |
| False-alarm rate on GOOD | 1.5% | <= 5% | ✅ |
| Class accuracy | 93.7% | >= 90% | ✅ |
| Latency p95 (ms) | 16 | <= 150 | ✅ |
| Overlap max error (mm) | 1.86 | — | |
| Angle MAE (°) | 0.14 | — | |
| Latency p50 (ms) | 13 | — | |

## Per-class

| Class | Precision | Recall | F1 | Support |
|---|---|---|---|---|
| GOOD | 0.94 | 0.98 | 0.96 | 133 |
| OPEN_SPLICE | 0.82 | 1.00 | 0.90 | 46 |
| EXCESS_OVERLAP | 1.00 | 0.98 | 0.99 | 45 |
| UNDER_OVERLAP | 1.00 | 1.00 | 1.00 | 27 |
| ANGLED_SPLICE | 1.00 | 0.97 | 0.99 | 34 |
| FOLD_WRINKLE | n/a | 0.00 | n/a | 15 |

## Confusion matrix (rows = truth, columns = prediction)

| truth \ pred | ANGLED_SPLICE | EXCESS_OVERLAP | GOOD | NO_SPLICE | OPEN_SPLICE | UNDER_OVERLAP |
|---|---|---|---|---|---|---|
| **ANGLED_SPLICE** | 33 | 0 | 0 | 0 | 1 | 0 |
| **EXCESS_OVERLAP** | 0 | 44 | 0 | 1 | 0 | 0 |
| **FOLD_WRINKLE** | 0 | 0 | 8 | 0 | 7 | 0 |
| **GOOD** | 0 | 0 | 131 | 0 | 2 | 0 |
| **OPEN_SPLICE** | 0 | 0 | 0 | 0 | 46 | 0 |
| **UNDER_OVERLAP** | 0 | 0 | 0 | 0 | 0 | 27 |

> Synthetic results validate the pipeline logic only. KPIs must be re-measured on the locked real-rig test session (S5) before any claim to the client.
