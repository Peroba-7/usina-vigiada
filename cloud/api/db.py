"""Armazenamento em SQLite.

Suficiente para o demo. Na fase 3 do roadmap troca para TimescaleDB
mantendo a mesma interface.
"""

from __future__ import annotations

import json
import sqlite3
import threading
import time

from .alerts import Alert

SCHEMA = """
CREATE TABLE IF NOT EXISTS telemetry (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    site TEXT NOT NULL,
    device TEXT NOT NULL,
    ts REAL NOT NULL,
    data TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_tel_site_ts ON telemetry(site, ts);
CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    site TEXT NOT NULL,
    ts REAL NOT NULL,
    severity TEXT NOT NULL,
    kind TEXT NOT NULL,
    message TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_alert_site_ts ON alerts(site, ts);
"""


class Store:
    def __init__(self, path: str = ":memory:") -> None:
        self._lock = threading.Lock()
        self._db = sqlite3.connect(path, check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        self._db.executescript(SCHEMA)

    def add_telemetry(self, t: dict) -> None:
        with self._lock:
            self._db.execute(
                "INSERT INTO telemetry (site, device, ts, data) VALUES (?, ?, ?, ?)",
                (t["site"], t["device"], t["ts"], json.dumps(t)),
            )
            self._db.commit()

    def latest(self, site: str, device: str | None = None) -> dict | None:
        q = "SELECT data FROM telemetry WHERE site = ?"
        args: list = [site]
        if device:
            q += " AND device = ?"
            args.append(device)
        with self._lock:
            row = self._db.execute(q + " ORDER BY ts DESC LIMIT 1", args).fetchone()
        return json.loads(row["data"]) if row else None

    def history(self, site: str, minutes: float) -> list[dict]:
        since = time.time() - minutes * 60
        with self._lock:
            rows = self._db.execute(
                "SELECT data FROM telemetry WHERE site = ? AND ts >= ? ORDER BY ts",
                (site, since),
            ).fetchall()
        return [json.loads(r["data"]) for r in rows]

    def add_alert(self, a: Alert) -> None:
        with self._lock:
            self._db.execute(
                "INSERT INTO alerts (site, ts, severity, kind, message) VALUES (?, ?, ?, ?, ?)",
                (a.site, a.ts, a.severity, a.kind, a.message),
            )
            self._db.commit()

    def alerts(self, site: str, limit: int = 50) -> list[dict]:
        with self._lock:
            rows = self._db.execute(
                "SELECT site, ts, severity, kind, message FROM alerts"
                " WHERE site = ? ORDER BY ts DESC LIMIT ?",
                (site, limit),
            ).fetchall()
        return [dict(r) for r in rows]

    def sites(self) -> list[str]:
        with self._lock:
            rows = self._db.execute("SELECT DISTINCT site FROM telemetry ORDER BY site").fetchall()
        return [r["site"] for r in rows]
