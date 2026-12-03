"""Build a complete synthetic dataset in the formats every stage needs:

<out>/
  coco/{train,valid,test}/*.png + _annotations.coco.json   -> RF-DETR (Stage A)
  anomaly/{train,valid,test}/{good,defect}/*.png            -> Anomalib (Stage C)
  meta.csv                                                  -> ground truth for evaluation
"""

from __future__ import annotations

import csv
import json
import shutil
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from tbm.core.config import Settings
from tbm.core.logging import get_logger
from tbm.domain.models import BBox, SpliceClass
from tbm.synthetic.generator import SpliceGenerator, SyntheticSample
from tbm.vision.localiser import ClassicalLocaliser

log = get_logger(__name__)

SPLITS = ("train", "valid", "test")
META_FIELDS = ["file", "split", "splice_class", "overlap_mm", "gap_mm", "angle_deg", "px_per_mm",
               "box_x1", "box_y1", "box_x2", "box_y2", "strip_x1", "strip_x2"]


@dataclass(frozen=True)
class ExportSummary:
    out_dir: Path
    counts: dict[str, dict[str, int]]


def _coco_skeleton() -> dict:
    # Roboflow-style COCO: category 0 is the super-category, 1 is the object class.
    return {
        "info": {"description": "TBM synthetic splices"},
        "licenses": [],
        "categories": [
            {"id": 0, "name": "splices", "supercategory": "none"},
            {"id": 1, "name": "splice", "supercategory": "splices"},
        ],
        "images": [],
        "annotations": [],
    }


def crop_for_anomaly(image: np.ndarray, box: BBox, size: int) -> np.ndarray:
    crop = image[box.y1:box.y2, box.x1:box.x2]
    return cv2.resize(crop, (size, size), interpolation=cv2.INTER_AREA)


def _assign_split(i: int, n: int, ratios: dict[str, float]) -> str:
    edges = np.cumsum([ratios[s] for s in SPLITS]) / sum(ratios.values())
    frac = (i + 0.5) / n
    return SPLITS[int(np.searchsorted(edges, frac))]


def export_synthetic(settings: Settings, n: int, out_dir: Path, *, overwrite: bool = True,
                     seed: int | None = None) -> ExportSummary:
    cfg = settings.synthetic
    if overwrite and out_dir.exists():
        shutil.rmtree(out_dir)
    for s in SPLITS:
        (out_dir / "coco" / s).mkdir(parents=True, exist_ok=True)
        for k in ("good", "defect"):
            (out_dir / "anomaly" / s / k).mkdir(parents=True, exist_ok=True)

    gen = SpliceGenerator(cfg, settings.spec, seed=cfg.seed if seed is None else seed)
    loc = ClassicalLocaliser(settings.localiser)
    coco = {s: _coco_skeleton() for s in SPLITS}
    counts: dict[str, dict[str, int]] = {s: {} for s in SPLITS}
    rows: list[dict] = []
    ann_id = 1

    for i in range(n):
        split = _assign_split(i, n, cfg.splits)
        sample: SyntheticSample = gen.generate()
        name = f"syn_{i:05d}_{sample.splice_class.value.lower()}.png"
        img_path = out_dir / "coco" / split / name
        cv2.imwrite(str(img_path), sample.image)

        h, w = sample.image.shape[:2]
        b = sample.splice_box
        cc = coco[split]
        image_id = len(cc["images"]) + 1
        cc["images"].append({"id": image_id, "file_name": name, "width": w, "height": h})
        cc["annotations"].append({
            "id": ann_id, "image_id": image_id, "category_id": 1,
            "bbox": [b.x1, b.y1, b.width, b.height], "area": b.width * b.height, "iscrowd": 0,
        })
        ann_id += 1

        # anomaly crop from the *localiser* box (what inference will see), GT box as fallback
        found = loc.locate(sample.image, sample.px_per_mm).splice_box or b
        kind = "good" if sample.splice_class is SpliceClass.GOOD else "defect"
        if not (split == "train" and kind == "defect"):  # anomaly training uses GOOD only
            crop = crop_for_anomaly(sample.image, found, settings.anomaly.image_size)
            cv2.imwrite(str(out_dir / "anomaly" / split / kind / name), crop)

        counts[split][sample.splice_class.value] = counts[split].get(sample.splice_class.value, 0) + 1
        rows.append({
            "file": f"coco/{split}/{name}", "split": split, "splice_class": sample.splice_class.value,
            "overlap_mm": round(max(0.0, sample.overlap_mm), 3), "gap_mm": round(sample.gap_mm, 3),
            "angle_deg": round(sample.angle_deg, 3), "px_per_mm": sample.px_per_mm,
            "box_x1": b.x1, "box_y1": b.y1, "box_x2": b.x2, "box_y2": b.y2,
            "strip_x1": sample.strip_x1, "strip_x2": sample.strip_x2,
        })

    for s in SPLITS:
        (out_dir / "coco" / s / "_annotations.coco.json").write_text(json.dumps(coco[s]), encoding="utf-8")
    with (out_dir / "meta.csv").open("w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=META_FIELDS)
        wr.writeheader()
        wr.writerows(rows)
    log.info("Synthetic dataset written", extra={"out": str(out_dir), "n": n, "counts": counts})
    return ExportSummary(out_dir=out_dir, counts=counts)


def read_meta(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as fh:
        return list(csv.DictReader(fh))
