"""SQLite event log of inspection results (one row per inspected splice/frame)."""

from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from datetime import UTC, datetime
from pathlib import Path

from tbm.domain.models import InspectionResult

_SCHEMA = """
CREATE TABLE IF NOT EXISTS schema_version (version INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS inspection_events (
    id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    source TEXT NOT NULL,
    splice_class TEXT NOT NULL,
    passed INTEGER NOT NULL,
    overlap_mm REAL,
    gap_mm REAL,
    angle_deg REAL,
    anomaly_score REAL,
    latency_ms REAL NOT NULL,
    payload TEXT NOT NULL,
    snapshot_path TEXT
);
CREATE INDEX IF NOT EXISTS ix_events_created ON inspection_events(created_at);
CREATE INDEX IF NOT EXISTS ix_events_class ON inspection_events(splice_class);
"""
_SCHEMA_VERSION = 1


class EventStore:
    def __init__(self, db_path: Path) -> None:
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(db_path), check_same_thread=False, timeout=10)
        self._conn.row_factory = sqlite3.Row
        self._lock = threading.Lock()
        with self._lock, self._conn:
            self._conn.execute("PRAGMA journal_mode=WAL")
            self._conn.executescript(_SCHEMA)
            row = self._conn.execute("SELECT version FROM schema_version").fetchone()
            if row is None:
                self._conn.execute("INSERT INTO schema_version(version) VALUES (?)", (_SCHEMA_VERSION,))

    def add(self, result: InspectionResult, source: str, snapshot_path: str | None = None) -> str:
        event_id = uuid.uuid4().hex
        m, a = result.measurement, result.anomaly
        with self._lock, self._conn:
            self._conn.execute(
                "INSERT INTO inspection_events VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    event_id,
                    datetime.now(UTC).isoformat(timespec="milliseconds"),
                    source,
                    result.splice_class.value,
                    int(result.passed),
                    m.overlap_mm if m else None,
                    m.gap_mm if m else None,
                    m.angle_deg if m else None,
                    a.score if a else None,
                    result.latency_ms,
                    json.dumps(result.to_dict()),
                    snapshot_path,
                ),
            )
        return event_id

    def list(self, limit: int = 50, before: str | None = None, defects_only: bool = False) -> list[dict]:
        """Keyset pagination on created_at (newest first)."""
        q = "SELECT * FROM inspection_events WHERE 1=1"
        args: list = []
        if before:
            q += " AND created_at < ?"
            args.append(before)
        if defects_only:
            q += " AND passed = 0"
        q += " ORDER BY created_at DESC LIMIT ?"
        args.append(limit)
        with self._lock:
            rows = self._conn.execute(q, args).fetchall()
        return [self._row(r) for r in rows]

    def get(self, event_id: str) -> dict | None:
        with self._lock:
            r = self._conn.execute("SELECT * FROM inspection_events WHERE id = ?", (event_id,)).fetchone()
        return self._row(r) if r else None

    def stats(self) -> dict:
        with self._lock:
            rows = self._conn.execute(
                "SELECT splice_class, COUNT(*) AS n FROM inspection_events GROUP BY splice_class"
            ).fetchall()
        by_class = {r["splice_class"]: r["n"] for r in rows}
        total = sum(by_class.values())
        good = by_class.get("GOOD", 0)
        return {"total": total, "by_class": by_class, "good": good}

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    @staticmethod
    def _row(r: sqlite3.Row) -> dict:
        d = dict(r)
        d["passed"] = bool(d["passed"])
        d["payload"] = json.loads(d["payload"])
        return d
