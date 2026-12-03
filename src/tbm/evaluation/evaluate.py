"""Run the full pipeline over a labelled split and compute the KPIs from PLAN.md §2.2."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path

import cv2
import numpy as np

from tbm.datasets.synthetic_export import read_meta
from tbm.domain.models import SpliceClass
from tbm.pipeline.inspector import Inspector

CLASSES = [c.value for c in SpliceClass]


@dataclass
class EvalResult:
    n: int
    split: str
    localisation_recall: float
    overlap_mae_mm: float
    overlap_max_err_mm: float
    gap_mae_mm: float
    angle_mae_deg: float
    class_accuracy: float
    defect_recall: float
    false_alarm_rate: float
    latency_p50_ms: float
    latency_p95_ms: float
    confusion: dict[str, dict[str, int]] = field(default_factory=dict)
    per_class: dict[str, dict[str, float]] = field(default_factory=dict)
    config: dict = field(default_factory=dict)


def _prf(conf: dict[str, dict[str, int]], cls: str) -> dict[str, float]:
    tp = conf.get(cls, {}).get(cls, 0)
    fn = sum(conf.get(cls, {}).values()) - tp
    fp = sum(row.get(cls, 0) for g, row in conf.items() if g != cls)
    p = tp / (tp + fp) if tp + fp else float("nan")
    r = tp / (tp + fn) if tp + fn else float("nan")
    f1 = 2 * p * r / (p + r) if p == p and r == r and p + r else float("nan")
    return {"precision": p, "recall": r, "f1": f1, "support": tp + fn}


def evaluate(inspector: Inspector, data_root: Path, split: str = "test", limit: int | None = None) -> EvalResult:
    rows = [r for r in read_meta(data_root / "meta.csv") if r["split"] == split]
    if limit:
        rows = rows[:limit]
    if not rows:
        raise ValueError(f"No rows for split '{split}' in {data_root / 'meta.csv'}")

    conf: dict[str, dict[str, int]] = {}
    loc_hits, ov_err, gap_err, ang_err, lat = [], [], [], [], []
    defect_hits, good_alarms = [], []
    for r in rows:
        img = cv2.imread(str(data_root / r["file"]))
        t = time.perf_counter()
        res = inspector.inspect(img, px_per_mm=float(r["px_per_mm"]))
        lat.append((time.perf_counter() - t) * 1000)
        gt = r["splice_class"]
        pred = res.splice_class.value
        conf.setdefault(gt, {}).setdefault(pred, 0)
        conf[gt][pred] += 1

        box = res.localisation.splice_box
        cy = (float(r["box_y1"]) + float(r["box_y2"])) / 2
        loc_hits.append(box is not None and box.y1 <= cy <= box.y2)
        m = res.measurement
        if m is not None and m.kind == "overlap" and float(r["overlap_mm"]) > 0 and gt != "FOLD_WRINKLE":
            ov_err.append(abs(m.overlap_mm - float(r["overlap_mm"])))
        if m is not None and m.kind == "gap" and float(r["gap_mm"]) > 0:
            gap_err.append(abs(m.gap_mm - float(r["gap_mm"])))
        if m is not None and m.kind != "none":
            ang_err.append(abs(m.angle_deg - float(r["angle_deg"])))
        if gt == "GOOD":
            good_alarms.append(not res.passed)
        else:
            defect_hits.append(not res.passed)

    present = [c for c in CLASSES if c in conf or any(c in row for row in conf.values())]
    acc = sum(conf.get(c, {}).get(c, 0) for c in present) / len(rows)
    mean = lambda v: float(np.mean(v)) if v else float("nan")  # noqa: E731
    return EvalResult(
        n=len(rows),
        split=split,
        localisation_recall=mean(loc_hits),
        overlap_mae_mm=mean(ov_err),
        overlap_max_err_mm=float(np.max(ov_err)) if ov_err else float("nan"),
        gap_mae_mm=mean(gap_err),
        angle_mae_deg=mean(ang_err),
        class_accuracy=acc,
        defect_recall=mean(defect_hits),
        false_alarm_rate=mean(good_alarms),
        latency_p50_ms=float(np.percentile(lat, 50)),
        latency_p95_ms=float(np.percentile(lat, 95)),
        confusion=conf,
        per_class={c: _prf(conf, c) for c in present if c in conf},
        config={
            "localiser": inspector.localiser.name,
            "anomaly": inspector.anomaly.name,
            "device": inspector.device,
        },
    )


KPI_TARGETS = [
    ("Splice localisation recall", "localisation_recall", ">=", 0.98, "{:.1%}"),
    ("Overlap MAE (mm)", "overlap_mae_mm", "<=", 1.0, "{:.2f}"),
    ("Gap MAE (mm)", "gap_mae_mm", "<=", 1.0, "{:.2f}"),
    ("Defect recall", "defect_recall", ">=", 0.95, "{:.1%}"),
    ("False-alarm rate on GOOD", "false_alarm_rate", "<=", 0.05, "{:.1%}"),
    ("Class accuracy", "class_accuracy", ">=", 0.90, "{:.1%}"),
    ("Latency p95 (ms)", "latency_p95_ms", "<=", 150.0, "{:.0f}"),
]


def render_markdown(res: EvalResult, data_root: Path) -> str:
    lines = [
        "# Evaluation report",
        "",
        f"*Dataset:* `{data_root}` · *split:* **{res.split}** · *images:* {res.n} · "
        f"*localiser:* {res.config['localiser']} · *anomaly:* {res.config['anomaly']} · "
        f"*device:* {res.config['device']}",
        "",
        "## KPIs (targets from PLAN.md §2.2)",
        "",
        "| KPI | Result | Target | Status |",
        "|---|---|---|---|",
    ]
    for label, attr, op, target, fmt in KPI_TARGETS:
        v = getattr(res, attr)
        ok = (v >= target) if op == ">=" else (v <= target)
        status = "—" if v != v else ("✅" if ok else "❌")
        tgt = fmt.format(target) if "%" not in fmt else f"{target:.0%}"
        lines.append(f"| {label} | {fmt.format(v) if v == v else 'n/a'} | {op} {tgt} | {status} |")
    lines += [
        f"| Overlap max error (mm) | {res.overlap_max_err_mm:.2f} | — | |",
        f"| Angle MAE (°) | {res.angle_mae_deg:.2f} | — | |",
        f"| Latency p50 (ms) | {res.latency_p50_ms:.0f} | — | |",
        "",
        "## Per-class",
        "",
        "| Class | Precision | Recall | F1 | Support |",
        "|---|---|---|---|---|",
    ]
    for c, m in res.per_class.items():
        f = lambda x: "n/a" if x != x else f"{x:.2f}"  # noqa: E731
        lines.append(f"| {c} | {f(m['precision'])} | {f(m['recall'])} | {f(m['f1'])} | {m['support']} |")
    preds = sorted({p for row in res.confusion.values() for p in row})
    lines += ["", "## Confusion matrix (rows = truth, columns = prediction)", "",
              "| truth \\ pred | " + " | ".join(preds) + " |", "|---" * (len(preds) + 1) + "|"]
    for g in sorted(res.confusion):
        lines.append(f"| **{g}** | " + " | ".join(str(res.confusion[g].get(p, 0)) for p in preds) + " |")
    lines += ["", "> Synthetic results validate the pipeline logic only. KPIs must be re-measured on the "
              "locked real-rig test session (S5) before any claim to the client."]
    return "\n".join(lines) + "\n"
