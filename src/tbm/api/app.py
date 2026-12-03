"""FastAPI application factory. Run with ``uvicorn tbm.api.app:create_app --factory``
(see ``scripts/start.ps1``)."""

from __future__ import annotations

import asyncio
import base64
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

import cv2
import numpy as np
from fastapi import FastAPI, File, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from tbm import __version__
from tbm.api import schemas as S
from tbm.core.config import Settings, get_settings
from tbm.core.device import device_info
from tbm.core.errors import InvalidInputError, NotFoundError, TBMError
from tbm.core.logging import configure_logging, get_logger, request_id_var
from tbm.domain.models import SpliceClass
from tbm.pipeline.inspector import Inspector
from tbm.services.live import LiveInspectionService
from tbm.storage.events import EventStore
from tbm.synthetic.generator import SpliceGenerator
from tbm.vision.overlay import draw_result, encode_jpeg

log = get_logger(__name__)
WEB_DIR = Path(__file__).resolve().parents[1] / "web"


def _error(request_id: str, code: str, message: str, status: int, details: dict | None = None) -> JSONResponse:
    body = {"error": {"code": code, "message": message, "details": details or {}, "request_id": request_id}}
    return JSONResponse(body, status_code=status, headers={"X-Request-ID": request_id})


def create_app(settings: Settings | None = None, inspector: Inspector | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.logging)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.settings = settings
        app.state.inspector = inspector or Inspector(settings)
        app.state.events = EventStore(settings.paths.db_path)
        app.state.live = LiveInspectionService(settings, app.state.inspector, app.state.events)
        app.state.generator = SpliceGenerator(settings.synthetic, settings.spec)
        await asyncio.to_thread(
            app.state.inspector.warmup, SpliceGenerator(settings.synthetic, settings.spec, seed=0).generate().image
        )
        log.info("API started", extra={"host": settings.server.host, "port": settings.server.port})
        yield
        app.state.live.stop()
        app.state.events.close()
        log.info("API stopped")

    app = FastAPI(
        title=settings.app.name,
        version=__version__,
        lifespan=lifespan,
        responses={422: {"model": S.ErrorResponse}, 500: {"model": S.ErrorResponse}},
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.server.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ---------------------------------------------------------- middleware
    @app.middleware("http")
    async def request_context(request: Request, call_next):
        rid = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:16]
        token = request_id_var.set(rid)
        try:
            response = await asyncio.wait_for(call_next(request), timeout=settings.server.request_timeout_s) \
                if not request.url.path.endswith("stream.mjpg") else await call_next(request)
        except TimeoutError:
            return _error(rid, "timeout", "Request timed out", 504)
        finally:
            request_id_var.reset(token)
        response.headers["X-Request-ID"] = rid
        return response

    @app.exception_handler(TBMError)
    async def tbm_error_handler(request: Request, exc: TBMError):
        rid = request_id_var.get()
        if exc.http_status >= 500:
            log.error("Request failed", extra={"code": exc.code, "error": exc.message})
        return _error(rid, exc.code, exc.message, exc.http_status, exc.details)

    @app.exception_handler(Exception)
    async def unhandled(request: Request, exc: Exception):
        log.exception("Unhandled error")
        return _error(request_id_var.get(), "internal_error", "Internal server error", 500)

    # --------------------------------------------------------------- helpers
    def _decode_upload(data: bytes) -> np.ndarray:
        limit = settings.server.max_upload_mb * 1024 * 1024
        if not data:
            raise InvalidInputError("Uploaded file is empty")
        if len(data) > limit:
            raise InvalidInputError(f"File larger than {settings.server.max_upload_mb} MB")
        img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
        if img is None:
            raise InvalidInputError("File is not a decodable image (png/jpg/bmp/tif)")
        return img

    def _respond(app_: FastAPI, img: np.ndarray, source: str, annotate: bool, ppm: float | None = None):
        result = app_.state.inspector.inspect(img, px_per_mm=ppm)
        event_id = app_.state.events.add(result, source=source)
        b64 = None
        if annotate:
            b64 = base64.b64encode(encode_jpeg(draw_result(img, result))).decode("ascii")
        return {"event_id": event_id, "result": result.to_dict(), "annotated_jpeg_b64": b64}

    # ---------------------------------------------------------------- routes
    @app.get("/health", response_model=S.HealthOut, tags=["ops"])
    async def health():
        return {"status": "ok", "version": __version__}

    @app.get("/ready", response_model=S.ReadyOut, tags=["ops"])
    async def ready(request: Request):
        insp: Inspector = request.app.state.inspector
        return {
            "ready": True,
            "device": device_info(settings.device),
            "localiser": insp.localiser.name,
            "anomaly": insp.anomaly.name,
            "px_per_mm": insp.calibration.px_per_mm,
            "calibration": insp.calibration.source,
        }

    @app.get("/api/v1/spec", response_model=S.SpecOut, tags=["config"])
    async def spec():
        return settings.spec.model_dump()

    @app.post("/api/v1/inspect", response_model=S.InspectResponse, tags=["inspection"])
    async def inspect(
        request: Request,
        file: UploadFile = File(...),
        annotate: bool = Query(True),
        px_per_mm: float | None = Query(None, gt=0, description="Override scale (e.g. synthetic images)"),
    ):
        img = _decode_upload(await file.read())
        return await asyncio.to_thread(_respond, request.app, img, f"upload:{file.filename}", annotate, px_per_mm)

    @app.post("/api/v1/synthetic", response_model=S.SyntheticResponse, tags=["inspection"])
    async def synthetic(request: Request, body: S.SyntheticRequest):
        gen = SpliceGenerator(settings.synthetic, settings.spec, seed=body.seed) if body.seed is not None \
            else request.app.state.generator
        sample = gen.generate(SpliceClass(body.splice_class) if body.splice_class else None)
        out = await asyncio.to_thread(
            _respond, request.app, sample.image, "synthetic", True, sample.px_per_mm
        )
        out["ground_truth"] = {
            "splice_class": sample.splice_class.value,
            "overlap_mm": round(max(0.0, sample.overlap_mm), 2),
            "gap_mm": round(sample.gap_mm, 2),
            "angle_deg": round(sample.angle_deg, 2),
        }
        return out

    @app.get("/api/v1/events", response_model=S.EventsPage, tags=["events"])
    async def events(
        request: Request,
        limit: int = Query(50, ge=1, le=500),
        before: str | None = Query(None, description="Keyset cursor: created_at of last item"),
        defects_only: bool = False,
    ):
        items = request.app.state.events.list(limit=limit, before=before, defects_only=defects_only)
        nxt = items[-1]["created_at"] if len(items) == limit else None
        return {"items": items, "next_before": nxt}

    @app.get("/api/v1/events/{event_id}", response_model=S.EventOut, tags=["events"])
    async def event(request: Request, event_id: str):
        e = request.app.state.events.get(event_id)
        if e is None:
            raise NotFoundError(f"Event {event_id} not found")
        return e

    @app.get("/api/v1/stats", tags=["events"])
    async def stats(request: Request):
        return request.app.state.events.stats()

    @app.post("/api/v1/stream/start", response_model=S.StreamStatusOut, tags=["live"])
    async def stream_start(request: Request, body: S.StreamStartRequest | None = None):
        st = await asyncio.to_thread(request.app.state.live.start, body.source if body else None)
        return st.__dict__

    @app.post("/api/v1/stream/stop", response_model=S.StreamStatusOut, tags=["live"])
    async def stream_stop(request: Request):
        return (await asyncio.to_thread(request.app.state.live.stop)).__dict__

    @app.get("/api/v1/stream/status", response_model=S.StreamStatusOut, tags=["live"])
    async def stream_status(request: Request):
        return request.app.state.live.status.__dict__

    @app.get("/api/v1/stream.mjpg", tags=["live"])
    async def stream_mjpg(request: Request):
        live: LiveInspectionService = request.app.state.live

        async def gen():
            last = -1
            idle = 0
            while not await request.is_disconnected():
                seq, jpg = live.latest_jpeg()
                if jpg is not None and seq != last:
                    last, idle = seq, 0
                    yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + jpg + b"\r\n"
                else:
                    idle += 1
                    if idle > 600 and not live.status.running:
                        break
                await asyncio.sleep(0.03)

        return StreamingResponse(gen(), media_type="multipart/x-mixed-replace; boundary=frame")

    # ------------------------------------------------------------- dashboard
    if WEB_DIR.exists():
        app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")

        @app.get("/", include_in_schema=False)
        async def index():
            # no-cache: browsers must revalidate so a dashboard update is never hidden by a stale copy
            return FileResponse(WEB_DIR / "index.html", headers={"Cache-Control": "no-cache"})

    return app
