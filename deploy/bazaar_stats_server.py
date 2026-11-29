#!/usr/bin/env python3
"""
TypeFree Bazaar Anonymous Download Counter Service (`typefree.xuezhao.space/api/v1/bazaar/*`).

Why this exists instead of GitHub Stars:
- GitHub does not count Raw JSON pulls (`raw.githubusercontent.com`), and GitHub Stars only reflect
  web developers clicking Star rather than mobile IME users downloading skins inside the app.
- Even GitHub Release asset counters lack rolling 7-day (`downloads7d`) windows.

Endpoints:
- `POST /api/v1/bazaar/download`
    Body: `{"itemId": "eva-unit01-mecha", "kind": "theme", "anonToken": "<salted-sha256>"}`
    Deduplicates per `(item_id, day_utc, salted_token_hash)` so 1 device counts at most once per day per item.
    Stores zero IP addresses and zero PII.
- `GET /api/v1/bazaar/stats`
    Returns `{"schema": "typefree.bazaar.stats.v1", "items": {"<id>": {"downloadsTotal": N, "downloads7d": M}}}`.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import sqlite3
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, Tuple

SAFE_ID_RE = re.compile(r"^[a-zA-Z0-9._-]{1,64}$")


class BazaarStatsStore:
    def __init__(self, db_path: str | Path, server_salt: str = "tf-bazaar-v1") -> None:
        self.db_path = str(db_path)
        self.server_salt = server_salt
        self._lock = threading.Lock()
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=5.0)
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        return conn

    def _init_db(self) -> None:
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        with self._lock, self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS item_totals (
                    item_id TEXT PRIMARY KEY,
                    kind TEXT NOT NULL,
                    downloads_total INTEGER NOT NULL DEFAULT 0,
                    updated_day TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS daily_dedup (
                    item_id TEXT NOT NULL,
                    day_iso TEXT NOT NULL,
                    voter_hash TEXT NOT NULL,
                    PRIMARY KEY (item_id, day_iso, voter_hash)
                );
                CREATE TABLE IF NOT EXISTS daily_counts (
                    item_id TEXT NOT NULL,
                    day_iso TEXT NOT NULL,
                    downloads INTEGER NOT NULL DEFAULT 0,
                    PRIMARY KEY (item_id, day_iso)
                );
                """
            )

    def record_download(
        self,
        item_id: str,
        kind: str,
        anon_token: str,
        today: dt.date | None = None,
    ) -> Tuple[bool, Dict[str, int]]:
        clean_id = (item_id or "").strip().lower()
        if not SAFE_ID_RE.match(clean_id):
            raise ValueError("invalid itemId")
        clean_kind = "layout" if (kind or "").strip().lower() == "layout" else "theme"
        day = today or dt.datetime.now(dt.timezone.utc).date()
        day_iso = day.isoformat()
        voter_hash = hashlib.sha256(
            f"{self.server_salt}:{day_iso}:{(anon_token or 'anon')[:128]}".encode("utf-8")
        ).hexdigest()[:32]

        with self._lock, self._connect() as conn:
            cur = conn.execute(
                "INSERT OR IGNORE INTO daily_dedup(item_id, day_iso, voter_hash) VALUES (?, ?, ?)",
                (clean_id, day_iso, voter_hash),
            )
            counted = cur.rowcount > 0
            if counted:
                conn.execute(
                    """
                    INSERT INTO item_totals(item_id, kind, downloads_total, updated_day)
                    VALUES (?, ?, 1, ?)
                    ON CONFLICT(item_id) DO UPDATE SET
                        downloads_total = downloads_total + 1,
                        updated_day = excluded.updated_day
                    """,
                    (clean_id, clean_kind, day_iso),
                )
                conn.execute(
                    """
                    INSERT INTO daily_counts(item_id, day_iso, downloads)
                    VALUES (?, ?, 1)
                    ON CONFLICT(item_id, day_iso) DO UPDATE SET
                        downloads = downloads + 1
                    """,
                    (clean_id, day_iso),
                )
                cutoff_30d = (day - dt.timedelta(days=31)).isoformat()
                conn.execute("DELETE FROM daily_dedup WHERE day_iso < ?", (cutoff_30d,))
                conn.execute("DELETE FROM daily_counts WHERE day_iso < ?", (cutoff_30d,))

            stats = self._query_single_unlocked(conn, clean_id, day)
            return counted, stats

    def _query_single_unlocked(self, conn: sqlite3.Connection, item_id: str, today: dt.date) -> Dict[str, int]:
        cutoff_7d = (today - dt.timedelta(days=6)).isoformat()
        row_tot = conn.execute(
            "SELECT downloads_total FROM item_totals WHERE item_id = ?",
            (item_id,),
        ).fetchone()
        row_7d = conn.execute(
            "SELECT COALESCE(SUM(downloads), 0) FROM daily_counts WHERE item_id = ? AND day_iso >= ?",
            (item_id, cutoff_7d),
        ).fetchone()
        return {
            "downloadsTotal": int(row_tot[0]) if row_tot else 0,
            "downloads7d": int(row_7d[0]) if row_7d else 0,
        }

    def snapshot_all(self, today: dt.date | None = None) -> Dict[str, Dict[str, Any]]:
        day = today or dt.datetime.now(dt.timezone.utc).date()
        cutoff_7d = (day - dt.timedelta(days=6)).isoformat()
        with self._lock, self._connect() as conn:
            totals = {
                r[0]: int(r[1])
                for r in conn.execute("SELECT item_id, downloads_total FROM item_totals").fetchall()
            }
            recent = {
                r[0]: int(r[1])
                for r in conn.execute(
                    "SELECT item_id, COALESCE(SUM(downloads), 0) FROM daily_counts WHERE day_iso >= ? GROUP BY item_id",
                    (cutoff_7d,),
                ).fetchall()
            }
        out: Dict[str, Dict[str, Any]] = {}
        for item_id, total in totals.items():
            out[item_id] = {
                "downloadsTotal": total,
                "downloads7d": recent.get(item_id, 0),
            }
        return out


def make_handler(store: BazaarStatsStore):
    class Handler(BaseHTTPRequestHandler):
        def _send_json(self, status: int, obj: Dict[str, Any]) -> None:
            body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "public, max-age=30" if status == 200 and self.command == "GET" else "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            if self.path.split("?")[0] == "/api/v1/bazaar/stats":
                self._send_json(200, {"schema": "typefree.bazaar.stats.v1", "items": store.snapshot_all()})
            elif self.path.split("?")[0] == "/healthz":
                self._send_json(200, {"ok": True})
            else:
                self._send_json(404, {"error": "not_found"})

        def do_POST(self) -> None:
            if self.path.split("?")[0] != "/api/v1/bazaar/download":
                self._send_json(404, {"error": "not_found"})
                return
            length = int(self.headers.get("Content-Length") or "0")
            if length <= 0 or length > 4096:
                self._send_json(400, {"error": "invalid_payload_size"})
                return
            try:
                payload = json.loads(self.rfile.read(length).decode("utf-8"))
                counted, stats = store.record_download(
                    item_id=str(payload.get("itemId", "")),
                    kind=str(payload.get("kind", "theme")),
                    anon_token=str(payload.get("anonToken", "")),
                )
                self._send_json(200, {"ok": True, "counted": counted, **stats})
            except Exception as exc:
                self._send_json(400, {"error": str(exc)})

        def log_message(self, fmt: str, *args: Any) -> None:
            return

    return Handler


def main() -> None:
    host = os.environ.get("BAZAAR_STATS_HOST", "127.0.0.1")
    port = int(os.environ.get("BAZAAR_STATS_PORT", "18791"))
    db_file = os.environ.get("BAZAAR_STATS_DB", "./data/bazaar_stats.sqlite3")
    salt = os.environ.get("BAZAAR_STATS_SALT", "tf-bazaar-prod-salt")
    store = BazaarStatsStore(db_file, server_salt=salt)
    srv = ThreadingHTTPServer((host, port), make_handler(store))
    print(f"TypeFree Bazaar Stats server listening on http://{host}:{port}")
    srv.serve_forever()


if __name__ == "__main__":
    main()
