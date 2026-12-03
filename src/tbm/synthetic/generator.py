"""Render top-down views of a ply splice on a building drum.

Image geometry (matches the real rig, camera above the drum at top-dead-centre):
    x (columns) -> drum axial direction (strip width)
    y (rows)    -> drum circumferential direction (strip length)

Two ends of the same ply meet near row ``yc``:
    * the *lower* layer comes from the top of the image and ends at edge ``e_low``
    * the *upper* layer starts at edge ``e_up`` and continues to the bottom
    overlap (mm) = (e_low - e_up) / px_per_mm   when e_low > e_up
    gap (mm)     = (e_up - e_low) / px_per_mm   when e_up > e_low (drum visible)

Raking light from the top of the image creates a highlight on rising steps and
a shadow behind falling steps — this is what makes black-on-black splices
measurable, and what the real rig reproduces with a low-angle lamp.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import cv2
import numpy as np

from tbm.core.config import SpecSettings, SyntheticSettings
from tbm.domain.models import BBox, SpliceClass


@dataclass(frozen=True)
class SyntheticSample:
    image: np.ndarray  # HxWx3 uint8 (BGR)
    splice_class: SpliceClass
    overlap_mm: float  # signed: >0 overlap, <0 gap
    angle_deg: float
    px_per_mm: float
    splice_box: BBox
    strip_x1: int
    strip_x2: int

    @property
    def gap_mm(self) -> float:
        return max(0.0, -self.overlap_mm)


class SpliceGenerator:
    """Deterministic (seeded) synthetic splice renderer."""

    def __init__(self, cfg: SyntheticSettings, spec: SpecSettings, seed: int | None = None) -> None:
        self.cfg = cfg
        self.spec = spec
        self.rng = np.random.default_rng(cfg.seed if seed is None else seed)
        classes, weights = zip(*cfg.class_mix.items(), strict=True)
        self._classes = [SpliceClass(c) for c in classes]
        w = np.asarray(weights, dtype=float)
        self._weights = w / w.sum()

    # ------------------------------------------------------------------ public
    def sample_class(self) -> SpliceClass:
        return self._classes[int(self.rng.choice(len(self._classes), p=self._weights))]

    def generate(self, splice_class: SpliceClass | None = None) -> SyntheticSample:
        cls = splice_class or self.sample_class()
        overlap_mm, angle_deg, fold = self._sample_parameters(cls)
        return self.render(cls, overlap_mm, angle_deg, fold=fold)

    def render(
        self,
        splice_class: SpliceClass,
        overlap_mm: float,
        angle_deg: float,
        *,
        fold: bool = False,
    ) -> SyntheticSample:
        c, r = self.cfg, self.rng
        h, w, ppm = c.image_height, c.image_width, c.px_per_mm

        strip_w = int(w * r.uniform(*c.strip_width_frac))
        sx1 = int(r.integers(int(0.05 * w), max(int(0.05 * w) + 1, w - strip_w - int(0.05 * w))))
        sx2 = sx1 + strip_w
        xc = (sx1 + sx2) / 2.0
        yc = r.uniform(0.38, 0.62) * h

        drum = r.uniform(*c.drum_gray)
        strip = r.uniform(*c.strip_gray)
        slope = math.tan(math.radians(angle_deg))
        half = overlap_mm * ppm / 2.0

        xs = np.arange(w, dtype=np.float32)
        ys = np.arange(h, dtype=np.float32)[:, None]
        centre_line = yc + slope * (xs - xc)  # (W,)
        e_up = centre_line - half  # upper layer starts here
        e_low = centre_line + half  # lower layer ends here

        in_strip = (xs >= sx1) & (xs < sx2)
        lower = (ys < e_low[None, :]) & in_strip[None, :]
        upper = (ys >= e_up[None, :]) & in_strip[None, :]

        img = np.full((h, w), drum, dtype=np.float32)
        img += self._drum_texture(h, w)
        img[lower | upper] = strip
        img[lower & upper] = strip + 7.0  # double thickness reflects a bit more
        img += self._cord_texture(h, w) * (lower | upper)

        if c.raking_light:
            img = self._raking_light(img, e_up, e_low, in_strip, ys)

        if fold:
            img = self._add_fold(img, e_up, sx1, sx2, ys, xs)

        img = self._photometric(img)
        img_u8 = np.clip(img, 0, 255).astype(np.uint8)
        bgr = cv2.cvtColor(img_u8, cv2.COLOR_GRAY2BGR)

        top = float(np.min(np.minimum(e_up, e_low)[sx1:sx2]))
        bot = float(np.max(np.maximum(e_up, e_low)[sx1:sx2]))
        margin = 4.0 * ppm
        box = BBox(sx1, int(top - margin), sx2, int(math.ceil(bot + margin))).clip(w, h)
        return SyntheticSample(
            image=bgr,
            splice_class=splice_class,
            overlap_mm=float(overlap_mm),
            angle_deg=float(angle_deg),
            px_per_mm=ppm,
            splice_box=box,
            strip_x1=sx1,
            strip_x2=sx2,
        )

    # ----------------------------------------------------------------- helpers
    def _sample_parameters(self, cls: SpliceClass) -> tuple[float, float, bool]:
        s, r = self.spec, self.rng
        lo, hi = s.overlap_min_mm, s.overlap_max_mm
        small_angle = r.uniform(-0.6, 0.6) * min(2.0, s.angle_max_deg * 0.4)
        if cls is SpliceClass.GOOD:
            return r.uniform(lo + 0.5, hi - 0.5), small_angle, False
        if cls is SpliceClass.OPEN_SPLICE:
            return -r.uniform(max(1.5, s.gap_max_mm + 1.5), 8.0), small_angle, False
        if cls is SpliceClass.EXCESS_OVERLAP:
            return r.uniform(hi + 1.5, hi + 15.0), small_angle, False
        if cls is SpliceClass.UNDER_OVERLAP:
            return r.uniform(1.0, max(1.1, lo - 0.5)), small_angle, False
        if cls is SpliceClass.ANGLED_SPLICE:
            sign = 1 if r.random() < 0.5 else -1
            return r.uniform(lo + 0.5, hi - 0.5), sign * r.uniform(s.angle_max_deg + 3, 18.0), False
        if cls is SpliceClass.FOLD_WRINKLE:
            return r.uniform(lo + 0.5, hi - 0.5), small_angle, True
        raise ValueError(f"Cannot synthesise class {cls}")

    def _drum_texture(self, h: int, w: int) -> np.ndarray:
        noise = self.rng.normal(0, 1, (h // 8 + 1, w // 8 + 1)).astype(np.float32)
        noise = cv2.resize(noise, (w, h), interpolation=cv2.INTER_CUBIC)
        return noise * 3.0

    def _cord_texture(self, h: int, w: int) -> np.ndarray:
        period = self.rng.uniform(5.0, 9.0)
        theta = math.radians(self.rng.uniform(-30, 30))
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        phase = (xx * math.cos(theta) + yy * math.sin(theta)) * (2 * math.pi / period)
        return (np.sin(phase) * self.rng.uniform(1.0, 3.0)).astype(np.float32)

    def _raking_light(
        self,
        img: np.ndarray,
        e_up: np.ndarray,
        e_low: np.ndarray,
        in_strip: np.ndarray,
        ys: np.ndarray,
    ) -> np.ndarray:
        """Highlight on rising step (e_up), shadow behind falling step (e_low)."""
        ppm = self.cfg.px_per_mm
        width_hi = max(1.5, 0.45 * ppm)
        width_sh = max(2.0, 0.9 * ppm)
        hi_amp = self.rng.uniform(55, 85)
        sh_amp = self.rng.uniform(25, 45)
        d_up = ys - e_up[None, :]
        d_low = ys - e_low[None, :]
        highlight = hi_amp * np.exp(-0.5 * (d_up / width_hi) ** 2)
        shadow = sh_amp * np.exp(-np.clip(d_low, 0, None) / width_sh) * (d_low >= 0)
        mask = in_strip[None, :].astype(np.float32)
        return img + (highlight - shadow) * mask

    def _add_fold(
        self,
        img: np.ndarray,
        e_up: np.ndarray,
        sx1: int,
        sx2: int,
        ys: np.ndarray,
        xs: np.ndarray,
    ) -> np.ndarray:
        """Lifted/folded corner of the upper end + wrinkles."""
        r, ppm = self.rng, self.cfg.px_per_mm
        fw = int((sx2 - sx1) * r.uniform(0.15, 0.35))
        fx1 = int(r.integers(sx1, max(sx1 + 1, sx2 - fw)))
        fx2 = fx1 + fw
        depth = r.uniform(4, 10) * ppm
        band = (xs >= fx1) & (xs < fx2)
        wave = np.sin((xs - fx1) / max(fw, 1) * math.pi) * depth
        region = (ys >= (e_up - wave)[None, :]) & (ys < e_up[None, :]) & band[None, :]
        out = img.copy()
        out[region] = out[region] * 0.4 + 120.0
        # wrinkle streaks running along the strip
        wr = (np.sin((xs - fx1) / r.uniform(3, 6)) > 0.7) & band
        streak = (ys > e_up[None, :]) & (ys < (e_up + r.uniform(10, 25) * ppm)[None, :])
        out[streak & wr[None, :]] += 35.0
        return out

    def _photometric(self, img: np.ndarray) -> np.ndarray:
        c, r = self.cfg, self.rng
        h, w = img.shape
        img = img * (1.0 + r.uniform(-c.brightness_jitter, c.brightness_jitter))
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        vign = 1.0 - 0.18 * (((xx - w / 2) / w) ** 2 + ((yy - h / 2) / h) ** 2) * 4
        img = img * vign
        img = img + r.normal(0, r.uniform(*c.noise_sigma), img.shape).astype(np.float32)
        if r.random() < c.blur_prob:
            k = int(r.choice([3, 5]))
            img = cv2.GaussianBlur(img, (k, k), 0)
        return img
