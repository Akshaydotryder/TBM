"""Live inspection loop: reads a frame source in a background thread, inspects
every Nth frame, applies temporal voting, logs confirmed splices, and keeps the
latest annotated JPEG for MJPEG streaming."""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field

from tbm.capture.sources import FrameSource, open_source
from tbm.core.config import Settings
from tbm.core.errors import ConflictError
from tbm.core.logging import get_logger
from tbm.domain.models import InspectionResult, SpliceClass
from tbm.pipeline.decision import TemporalVoter
from tbm.pipeline.inspector import Inspector
from tbm.storage.events import EventStore
from tbm.vision.overlay import draw_result, encode_jpeg

log = get_logger(__name__)

BLACK_FRAME_WARNING = (
    "Camera is sending black frames: open the webcam privacy shutter / press the camera key "
    "(F10 on many ASUS laptops), and make sure no other app (Teams, Zoom, Camera) is using it. "
    "No rig yet? Click 'Demo images'."
)


@dataclass
class LiveStatus:
    running: bool = False
    source: str | None = None
    frames_read: int = 0
    frames_inspected: int = 0
    fps: float = 0.0
    last_result: dict | None = None
    last_confirmed: dict | None = None
    error: str | None = None
    warning: str | None = None
    started_at: float | None = None
    counts: dict = field(default_factory=dict)


class LiveInspectionService:
    def __init__(self, settings: Settings, inspector: Inspector, events: EventStore) -> None:
        self.settings = settings
        self.inspector = inspector
        self.events = events
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._frame_lock = threading.Lock()
        self._jpeg: bytes | None = None
        self._frame_seq = 0
        self.status = LiveStatus()

    # ---------------------------------------------------------------- control
    def start(self, source: str | None = None) -> LiveStatus:
        if self._thread and self._thread.is_alive():
            raise ConflictError("Live inspection is already running; stop it first")
        src = open_source(self.settings.camera, source)  # raises CameraError early
        self._stop.clear()
        self.status = LiveStatus(running=True, source=src.description, started_at=time.time())
        self._thread = threading.Thread(target=self._run, args=(src,), name="live-inspection", daemon=True)
        self._thread.start()
        log.info("Live inspection started", extra={"source": src.description})
        return self.status

    def stop(self, timeout: float = 5.0) -> LiveStatus:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=timeout)
        self.status.running = False
        log.info("Live inspection stopped")
        return self.status

    def latest_jpeg(self) -> tuple[int, bytes | None]:
        with self._frame_lock:
            return self._frame_seq, self._jpeg

    # ------------------------------------------------------------------- loop
    def _run(self, src: FrameSource) -> None:
        voter = TemporalVoter(self.settings.spec.min_frames_for_decision)
        every_n = self.settings.camera.process_every_n
        last_class: SpliceClass | None = None
        t_window, n_window = time.monotonic(), 0
        result: InspectionResult | None = None
        cam = self.settings.camera
        dark_run = 0
        try:
            while not self._stop.is_set():
                frame = src.read()
                if frame is None:
                    self.status.error = "source ended or returned no frame"
                    break
                self.status.frames_read += 1
                n_window += 1
                dark_run = dark_run + 1 if float(frame.mean()) < cam.black_frame_level else 0
                self.status.warning = BLACK_FRAME_WARNING if dark_run >= cam.black_frame_count else None
                if self.status.frames_read % every_n == 0 or result is None:
                    result = self.inspector.inspect(frame)
                    self.status.frames_inspected += 1
                    self.status.last_result = result.to_dict()
                    m = result.measurement
                    value = 0.0
                    if m is not None:
                        value = m.gap_mm if m.kind == "gap" else m.overlap_mm
                    voted = voter.update(result.splice_class, value)
                    if voted and voted[0] is not last_class:
                        last_class = voted[0]
                        self.events.add(result, source=self.status.source or "live")
                        self.status.last_confirmed = {"splice_class": voted[0].value, "value_mm": round(voted[1], 2)}
                        self.status.counts[voted[0].value] = self.status.counts.get(voted[0].value, 0) + 1
                    if result.splice_class is SpliceClass.NO_SPLICE:
                        last_class = None
                annotated = draw_result(frame, result)
                jpg = encode_jpeg(annotated)
                with self._frame_lock:
                    self._jpeg = jpg
                    self._frame_seq += 1
                now = time.monotonic()
                if now - t_window >= 1.0:
                    self.status.fps = n_window / (now - t_window)
                    t_window, n_window = now, 0
        except Exception as exc:  # keep the API alive; surface the error in status
            log.exception("Live inspection crashed")
            self.status.error = f"{type(exc).__name__}: {exc}"
        finally:
            src.close()
            self.status.running = False
