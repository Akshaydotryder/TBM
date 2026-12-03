"""Accuracy tests of Stage A + B against synthetic ground truth."""

from __future__ import annotations

import numpy as np
import pytest

from tbm.domain.models import SpliceClass
from tbm.pipeline.inspector import Inspector
from tbm.synthetic.generator import SpliceGenerator


@pytest.fixture()
def inspector(settings):
    return Inspector(settings)


def _run(settings, inspector, cls, n, seed):
    gen = SpliceGenerator(settings.synthetic, settings.spec, seed=seed)
    out = []
    for _ in range(n):
        s = gen.generate(cls)
        r = inspector.inspect(s.image, px_per_mm=s.px_per_mm)
        out.append((s, r))
    return out


def test_localiser_finds_splice_box(settings, inspector):
    for s, r in _run(settings, inspector, None, 40, seed=1):
        box = r.localisation.splice_box
        assert box is not None, s.splice_class
        gt = s.splice_box
        # predicted box must contain the true splice centre row
        centre = (gt.y1 + gt.y2) / 2
        assert box.y1 <= centre <= box.y2


def test_overlap_mae_on_good_splices(settings, inspector):
    errs = []
    for s, r in _run(settings, inspector, SpliceClass.GOOD, 40, seed=2):
        assert r.measurement is not None and r.measurement.kind == "overlap"
        errs.append(abs(r.measurement.overlap_mm - s.overlap_mm))
    assert float(np.mean(errs)) <= 0.5, f"MAE {np.mean(errs):.2f} mm"


def test_gap_mae_on_open_splices(settings, inspector):
    errs = []
    for s, r in _run(settings, inspector, SpliceClass.OPEN_SPLICE, 30, seed=3):
        assert r.measurement is not None and r.measurement.kind == "gap"
        errs.append(abs(r.measurement.gap_mm - s.gap_mm))
    assert float(np.mean(errs)) <= 0.5, f"MAE {np.mean(errs):.2f} mm"


def test_angle_estimate(settings, inspector):
    errs = [abs(r.measurement.angle_deg - s.angle_deg)
            for s, r in _run(settings, inspector, SpliceClass.ANGLED_SPLICE, 20, seed=4)]
    assert float(np.mean(errs)) <= 1.0


@pytest.mark.parametrize("cls", [SpliceClass.GOOD, SpliceClass.OPEN_SPLICE, SpliceClass.EXCESS_OVERLAP,
                                 SpliceClass.ANGLED_SPLICE])
def test_class_accuracy(settings, inspector, cls):
    res = _run(settings, inspector, cls, 25, seed=5)
    acc = np.mean([r.splice_class is s.splice_class for s, r in res])
    assert acc >= 0.9, f"{cls.value} accuracy {acc:.2f}"


def test_defect_recall_all_classes(settings, inspector):
    res = _run(settings, inspector, None, 120, seed=6)
    defects = [(s, r) for s, r in res if s.splice_class.is_defect]
    recall = np.mean([not r.passed for _, r in defects])
    goods = [(s, r) for s, r in res if s.splice_class is SpliceClass.GOOD]
    false_alarm = np.mean([not r.passed for _, r in goods])
    assert recall >= 0.9, f"defect recall {recall:.2f}"
    assert false_alarm <= 0.1, f"false alarm {false_alarm:.2f}"


def test_blank_image_is_no_splice(settings, inspector):
    img = np.full((480, 640, 3), 40, np.uint8)
    r = inspector.inspect(img, px_per_mm=6.0)
    assert r.splice_class is SpliceClass.NO_SPLICE
