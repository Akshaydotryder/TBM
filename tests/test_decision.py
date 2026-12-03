from __future__ import annotations

from tbm.domain.models import AnomalyResult, BBox, Localisation, Measurement, SpliceClass
from tbm.pipeline.decision import DecisionEngine, TemporalVoter

LOC = Localisation(BBox(0, 0, 100, 100), 0, 100, 1.0, "test")


def _m(kind="overlap", ov=5.0, gap=0.0, lo=None, hi=None, angle=0.0) -> Measurement:
    lo = ov if lo is None else lo
    hi = ov if hi is None else hi
    return Measurement(kind, ov if kind == "overlap" else 0.0, gap, lo, hi, angle, 6.0, 8)


def test_good(settings):
    d = DecisionEngine(settings.spec, settings.measurement).decide(LOC, _m(ov=5.0), None)
    assert d.splice_class is SpliceClass.GOOD and d.passed


def test_boundaries_inclusive(settings):
    eng = DecisionEngine(settings.spec, settings.measurement)
    assert eng.decide(LOC, _m(ov=settings.spec.overlap_min_mm), None).splice_class is SpliceClass.GOOD
    assert eng.decide(LOC, _m(ov=settings.spec.overlap_max_mm), None).splice_class is SpliceClass.GOOD
    assert eng.decide(LOC, _m(ov=settings.spec.overlap_max_mm + 0.01), None).splice_class is SpliceClass.EXCESS_OVERLAP
    assert eng.decide(LOC, _m(ov=settings.spec.overlap_min_mm - 0.01), None).splice_class is SpliceClass.UNDER_OVERLAP


def test_open_splice_has_priority_over_angle(settings):
    d = DecisionEngine(settings.spec, settings.measurement).decide(LOC, _m("gap", gap=3.0, angle=12), None)
    assert d.splice_class is SpliceClass.OPEN_SPLICE and not d.passed
    assert len(d.reasons) == 2


def test_angle(settings):
    d = DecisionEngine(settings.spec, settings.measurement).decide(LOC, _m(ov=5, angle=-9), None)
    assert d.splice_class is SpliceClass.ANGLED_SPLICE


def test_irregular_spread_is_fold(settings):
    d = DecisionEngine(settings.spec, settings.measurement).decide(LOC, _m(ov=5, lo=2.0, hi=7.5), None)
    assert d.splice_class is SpliceClass.FOLD_WRINKLE


def test_anomaly_flags_fold_only_when_enabled(settings):
    eng = DecisionEngine(settings.spec, settings.measurement)
    a = AnomalyResult(0.9, True, "x")
    assert eng.decide(LOC, _m(ov=5), a).splice_class is SpliceClass.FOLD_WRINKLE


def test_measured_defect_wins_over_anomaly(settings):
    eng = DecisionEngine(settings.spec, settings.measurement)
    a = AnomalyResult(0.9, True, "x")
    d = eng.decide(LOC, _m(ov=5, angle=12), a)
    assert d.splice_class is SpliceClass.ANGLED_SPLICE
    assert any("anomaly" in r for r in d.reasons)
    assert eng.decide(LOC, _m(ov=1.5), a).splice_class is SpliceClass.UNDER_OVERLAP


def test_anomaly_ignored_when_disabled(settings):
    spec = settings.spec.model_copy(update={"anomaly_enabled": False})
    d = DecisionEngine(spec, settings.measurement).decide(LOC, _m(ov=5), AnomalyResult(0.9, True, "x"))
    assert d.splice_class is SpliceClass.GOOD


def test_no_splice(settings):
    loc = Localisation(None, 0, 100, 0.0, "test")
    d = DecisionEngine(settings.spec, settings.measurement).decide(loc, None, None)
    assert d.splice_class is SpliceClass.NO_SPLICE and d.passed


def test_voter_needs_min_frames_and_majority():
    v = TemporalVoter(3)
    assert v.update(SpliceClass.GOOD, 5.0) is None
    assert v.update(SpliceClass.OPEN_SPLICE, 2.0) is None
    out = v.update(SpliceClass.GOOD, 6.0)
    assert out == (SpliceClass.GOOD, 5.5)
    assert v.update(SpliceClass.NO_SPLICE, 0) is None  # resets
    assert v.update(SpliceClass.GOOD, 5.0) is None
