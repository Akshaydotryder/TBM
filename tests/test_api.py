"""API contract tests (behaviour, not just status codes)."""

from __future__ import annotations

import cv2
import pytest
from fastapi.testclient import TestClient

from tbm.api.app import create_app
from tbm.synthetic.generator import SpliceGenerator


@pytest.fixture()
def client(settings):
    with TestClient(create_app(settings)) as c:
        yield c


def test_health_and_ready(client):
    assert client.get("/health").json()["status"] == "ok"
    r = client.get("/ready").json()
    assert r["ready"] is True and r["localiser"] == "classical" and r["anomaly"] == "none"


def test_request_id_propagates(client):
    r = client.get("/health", headers={"X-Request-ID": "abc123"})
    assert r.headers["X-Request-ID"] == "abc123"


def test_inspect_upload_persists_event(client, settings):
    s = SpliceGenerator(settings.synthetic, settings.spec, seed=7).generate()
    ok, buf = cv2.imencode(".png", s.image)
    r = client.post("/api/v1/inspect?px_per_mm=6", files={"file": ("s.png", buf.tobytes(), "image/png")})
    assert r.status_code == 200
    body = r.json()
    assert body["result"]["splice_class"] in {"GOOD", "OPEN_SPLICE", "EXCESS_OVERLAP", "UNDER_OVERLAP",
                                              "ANGLED_SPLICE", "FOLD_WRINKLE", "NO_SPLICE"}
    assert body["annotated_jpeg_b64"]
    ev = client.get(f"/api/v1/events/{body['event_id']}").json()
    assert ev["id"] == body["event_id"]
    assert ev["splice_class"] == body["result"]["splice_class"]


def test_inspect_rejects_non_image(client):
    r = client.post("/api/v1/inspect", files={"file": ("x.txt", b"not an image", "text/plain")})
    assert r.status_code == 422
    err = r.json()["error"]
    assert err["code"] == "invalid_input" and err["request_id"]


def test_inspect_rejects_empty(client):
    r = client.post("/api/v1/inspect", files={"file": ("x.png", b"", "image/png")})
    assert r.status_code == 422


def test_synthetic_endpoint_returns_ground_truth(client):
    r = client.post("/api/v1/synthetic", json={"splice_class": "OPEN_SPLICE", "seed": 3})
    assert r.status_code == 200
    body = r.json()
    assert body["ground_truth"]["splice_class"] == "OPEN_SPLICE"
    assert body["result"]["splice_class"] == "OPEN_SPLICE"
    assert abs(body["result"]["measurement"]["gap_mm"] - body["ground_truth"]["gap_mm"]) < 1.0


def test_synthetic_rejects_unknown_class(client):
    assert client.post("/api/v1/synthetic", json={"splice_class": "BANANA"}).status_code == 422


def test_events_pagination_and_stats(client):
    for i in range(5):
        client.post("/api/v1/synthetic", json={"seed": i})
    p1 = client.get("/api/v1/events?limit=2").json()
    assert len(p1["items"]) == 2 and p1["next_before"]
    p2 = client.get(f"/api/v1/events?limit=2&before={p1['next_before']}").json()
    ids1 = {e["id"] for e in p1["items"]}
    assert not ids1 & {e["id"] for e in p2["items"]}
    assert client.get("/api/v1/stats").json()["total"] == 5


def test_event_not_found(client):
    r = client.get("/api/v1/events/doesnotexist")
    assert r.status_code == 404 and r.json()["error"]["code"] == "not_found"


def test_stream_bad_source_is_503_and_status_stays_stopped(client):
    r = client.post("/api/v1/stream/start", json={"source": "no/such/folder"})
    assert r.status_code == 503 and r.json()["error"]["code"] == "camera_error"
    assert client.get("/api/v1/stream/status").json()["running"] is False


def test_stream_from_folder_runs_and_stops(client, settings, tmp_path):
    gen = SpliceGenerator(settings.synthetic, settings.spec, seed=11)
    for i in range(3):
        cv2.imwrite(str(tmp_path / f"{i}.png"), gen.generate().image)
    r = client.post("/api/v1/stream/start", json={"source": str(tmp_path)})
    assert r.status_code == 200 and r.json()["running"] is True
    assert client.post("/api/v1/stream/start", json={"source": str(tmp_path)}).status_code == 409
    st = client.post("/api/v1/stream/stop").json()
    assert st["running"] is False


def test_dashboard_served(client):
    r = client.get("/")
    assert r.status_code == 200 and "TBM Splice Inspection" in r.text
    assert r.headers["cache-control"] == "no-cache"


def test_auto_backends_fall_back_when_no_weights(tmp_path):
    from tbm.core.config import load_settings
    from tbm.pipeline.inspector import Inspector

    s = load_settings(environ={
        "TBM__LOGGING__FILE": "", "TBM__DEVICE__PREFER": "cpu",
        "TBM__LOCALISER__BACKEND": "auto", "TBM__LOCALISER__RFDETR__WEIGHTS": str(tmp_path / "none.pth"),
        "TBM__ANOMALY__BACKEND": "auto", "TBM__ANOMALY__WEIGHTS": str(tmp_path / "none.pt"),
        "TBM__CALIBRATION__FILE": str(tmp_path / "none.yaml"),
    })
    insp = Inspector(s)
    assert insp.localiser.name == "classical"
    assert insp.anomaly.name == "none"


def test_demo_source_keyword_resolves_to_config_folder(settings, tmp_path):
    from tbm.capture.sources import FolderSource, open_source

    gen = SpliceGenerator(settings.synthetic, settings.spec, seed=5)
    cv2.imwrite(str(tmp_path / "a.png"), gen.generate().image)
    cam = settings.camera.model_copy(update={"demo_source": str(tmp_path)})
    src = open_source(cam, "demo")
    assert isinstance(src, FolderSource) and src.read() is not None


def test_black_camera_frames_raise_a_warning(client, tmp_path):
    import time

    import numpy as np

    for i in range(8):
        cv2.imwrite(str(tmp_path / f"{i}.png"), np.zeros((240, 320, 3), np.uint8))
    assert client.post("/api/v1/stream/start", json={"source": str(tmp_path)}).status_code == 200
    deadline = time.monotonic() + 10
    st = {}
    while time.monotonic() < deadline:
        st = client.get("/api/v1/stream/status").json()
        if st.get("warning"):
            break
        time.sleep(0.1)
    client.post("/api/v1/stream/stop")
    assert st["warning"] and "black frames" in st["warning"]
