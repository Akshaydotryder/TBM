"""Stage B — geometric splice measurement (overlap / gap / angle in mm).

Method (per narrow column band across the strip, so angled splices don't smear):
  1. Take the intensity profile along the strip length inside the splice box.
  2. Normalise it: 0 = plain strip level, 1 = bare drum level.
  3. GAP   : a bright run (>= ``gap_level``) wider than ``min_gap_mm`` whose
             plateau reaches ``gap_plateau`` -> drum is visible -> open splice.
  4. OVERLAP: raking light gives a highlight peak at the upper layer's start
             (``e_up``) and a shadow (darker than strip) right after the lower
             layer's end (``e_low``). overlap = e_low - e_up.
  5. Robust aggregation over bands (median + inlier filter) and a line fit of
     edge positions across the width gives the splice angle.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import cv2
import numpy as np

from tbm.core.config import MeasurementSettings
from tbm.domain.models import Localisation, Measurement, SegmentMeasurement


@dataclass(frozen=True)
class _Levels:
    strip: float
    drum: float

    @property
    def contrast(self) -> float:
        return self.drum - self.strip


def _to_gray(image: np.ndarray) -> np.ndarray:
    if image.ndim == 3:
        image = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    return image.astype(np.float32)


def _smooth(profile: np.ndarray, sigma: float) -> np.ndarray:
    if sigma <= 0:
        return profile
    k = max(3, int(sigma * 6) | 1)
    return cv2.GaussianBlur(profile.reshape(-1, 1), (1, k), sigma).ravel()


def _estimate_levels(gray: np.ndarray, loc: Localisation, y1: int, y2: int) -> _Levels:
    h, w = gray.shape
    sx1, sx2 = loc.strip_x1, loc.strip_x2
    inner = slice(sx1 + (sx2 - sx1) // 10, sx2 - (sx2 - sx1) // 10)
    outside_rows = np.r_[0:max(0, y1), min(h, y2):h]
    if outside_rows.size >= 10:
        strip = float(np.median(gray[outside_rows][:, inner]))
    else:
        strip = float(np.percentile(gray[:, inner], 30))
    margin = max(3, (sx2 - sx1) // 50)
    drum_cols = np.r_[0:max(0, sx1 - margin), min(w, sx2 + margin):w]
    if drum_cols.size >= 10:
        drum = float(np.median(gray[:, drum_cols]))
    else:
        drum = float(np.percentile(gray[y1:y2, inner], 99))
    return _Levels(strip=strip, drum=drum)


def _subpixel_peak(arr: np.ndarray, i: int) -> float:
    if 0 < i < len(arr) - 1:
        a, b, c = arr[i - 1], arr[i], arr[i + 1]
        denom = a - 2 * b + c
        if abs(denom) > 1e-9:
            return i + 0.5 * (a - c) / denom
    return float(i)


def _crossing(arr: np.ndarray, start: int, step: int, level: float) -> float:
    """Sub-pixel position where ``arr`` crosses ``level`` walking from ``start``."""
    i = start
    while 0 <= i + step < len(arr):
        a, b = arr[i], arr[i + step]
        if (a - level) * (b - level) <= 0 and a != b:
            return i + step * (level - a) / (b - a)
        i += step
    return float(i)


class SpliceMeasurer:
    """Measures a splice given the image and the Stage A localisation."""

    def __init__(self, cfg: MeasurementSettings) -> None:
        self.cfg = cfg

    def measure(self, image: np.ndarray, loc: Localisation, px_per_mm: float) -> Measurement:
        gray = _to_gray(image)
        h, w = gray.shape
        if loc.splice_box is None:
            return self._empty(px_per_mm)
        box = loc.splice_box.clip(w, h)
        levels = _estimate_levels(gray, loc, box.y1, box.y2)
        if levels.contrast < 15:
            return self._empty(px_per_mm)

        n = self.cfg.n_segments
        sx1, sx2 = loc.strip_x1, loc.strip_x2
        inset = (sx2 - sx1) * 0.06
        centres = np.linspace(sx1 + inset, sx2 - inset, n)
        segs: list[SegmentMeasurement] = []
        for xc in centres:
            seg = self._measure_band(gray, int(round(xc)), box.y1, box.y2, levels, px_per_mm)
            if seg is not None:
                segs.append(seg)
        return self._aggregate(segs, px_per_mm)

    # ------------------------------------------------------------------ bands
    def _measure_band(
        self, gray: np.ndarray, xc: int, y1: int, y2: int, lv: _Levels, ppm: float
    ) -> SegmentMeasurement | None:
        half = self.cfg.band_px // 2
        cols = gray[y1:y2, max(0, xc - half): xc + half + 1]
        if cols.size == 0 or cols.shape[0] < 8:
            return None
        prof = np.median(cols, axis=1)
        prof = _smooth(prof, self.cfg.smooth_sigma_px)
        norm = (prof - lv.strip) / lv.contrast

        gap = self._find_gap(norm, ppm)
        if gap is not None:
            top, bot = gap
            return SegmentMeasurement(
                x_center=float(xc), kind="gap", value_mm=(bot - top) / ppm,
                edge_top_px=y1 + top, edge_bottom_px=y1 + bot,
            )
        ov = self._find_overlap(norm, ppm)
        if ov is not None:
            e_up, e_low = ov
            return SegmentMeasurement(
                x_center=float(xc), kind="overlap", value_mm=(e_low - e_up) / ppm,
                edge_top_px=y1 + e_up, edge_bottom_px=y1 + e_low,
            )
        return SegmentMeasurement(
            x_center=float(xc), kind="none", value_mm=0.0, edge_top_px=math.nan, edge_bottom_px=math.nan
        )

    def _find_gap(self, norm: np.ndarray, ppm: float) -> tuple[float, float] | None:
        bright = norm >= self.cfg.gap_level
        if not bright.any():
            return None
        best: tuple[int, int] | None = None
        i, n = 0, len(norm)
        while i < n:
            if bright[i]:
                j = i
                while j < n and bright[j]:
                    j += 1
                if best is None or (j - i) > (best[1] - best[0]):
                    best = (i, j)
                i = j
            else:
                i += 1
        assert best is not None
        s, e = best
        if (e - s) / ppm < self.cfg.min_gap_mm:
            return None
        if np.percentile(norm[s:e], 75) < self.cfg.gap_plateau:
            return None
        top = _crossing(norm, s, -1, self.cfg.gap_level) if s > 0 else float(s)
        bot = _crossing(norm, e - 1, +1, self.cfg.gap_level) if e < n else float(e)
        return top, bot

    def _find_overlap(self, norm: np.ndarray, ppm: float) -> tuple[float, float] | None:
        c = self.cfg
        peak = int(np.argmax(norm))
        if norm[peak] < c.edge_min_strength * 2:
            return None
        e_up = _subpixel_peak(norm, peak)
        window = int(c.max_overlap_mm * ppm)
        seg = norm[peak + 1: min(len(norm), peak + 1 + window)]
        below = np.flatnonzero(seg < -c.edge_min_strength)
        if below.size == 0:
            return None
        first_dark = peak + 1 + int(below[0])
        # The lower layer's end is the steep drop INTO the shadow, i.e. just before the
        # first dark sample. Search only a short window before it so the highlight's own
        # falling flank (right after the peak) is never mistaken for it.
        reach = max(c.min_edge_separation_px, int(round(c.shadow_search_mm * ppm)))
        lo = max(peak + 1, first_dark - reach)
        grad = np.gradient(norm)
        region = grad[lo: first_dark + 1]
        if region.size == 0:
            return None
        e_low = _subpixel_peak(-grad, lo + int(np.argmin(region)))
        if e_low - e_up < 0.5:
            return None
        return e_up, e_low

    # -------------------------------------------------------------- aggregate
    def _aggregate(self, segs: list[SegmentMeasurement], ppm: float) -> Measurement:
        gaps = [s for s in segs if s.kind == "gap"]
        ovs = [s for s in segs if s.kind == "overlap"]
        min_bands = max(1, len(segs) // 4)
        if len(gaps) >= min_bands:
            kind, chosen = "gap", gaps
        elif ovs:
            kind, chosen = "overlap", ovs
        else:
            return self._empty(ppm, segments=tuple(segs))

        vals = np.array([s.value_mm for s in chosen])
        med = float(np.median(vals))
        inl = [s for s in chosen if abs(s.value_mm - med) <= self.cfg.segment_inlier_mm]
        inl = inl or chosen
        v = np.array([s.value_mm for s in inl])
        angle = self._angle(inl)
        value = float(np.median(v))
        return Measurement(
            kind=kind,
            overlap_mm=value if kind == "overlap" else 0.0,
            gap_mm=value if kind == "gap" else 0.0,
            overlap_min_mm=float(v.min()),
            overlap_max_mm=float(v.max()),
            angle_deg=angle,
            px_per_mm=ppm,
            valid_segments=len(inl),
            segments=tuple(segs),
        )

    @staticmethod
    def _angle(segs: list[SegmentMeasurement]) -> float:
        if len(segs) < 2:
            return 0.0
        xs = np.array([s.x_center for s in segs])
        ys = np.array([(s.edge_top_px + s.edge_bottom_px) / 2 for s in segs])
        slope = np.polyfit(xs, ys, 1)[0]
        return float(math.degrees(math.atan(slope)))

    @staticmethod
    def _empty(ppm: float, segments: tuple[SegmentMeasurement, ...] = ()) -> Measurement:
        return Measurement(
            kind="none", overlap_mm=0.0, gap_mm=0.0, overlap_min_mm=0.0, overlap_max_mm=0.0,
            angle_deg=0.0, px_per_mm=ppm, valid_segments=0, segments=segments,
        )
