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
    Deduplicates per `(item_id, day_utc, salted_token_hash)` so 1 device counts at most once per day per item,
    and enforces salted per-IP daily rate limits (`max_per_ip_item_daily`, `max_per_ip_global_daily`) so scripted
    random-token floods cannot inflate campaign rankings. Stores zero raw IP addresses and zero PII.
- `GET /api/v1/bazaar/stats`
    Returns `{"schema": "typefree.bazaar.stats.v1", "items": {"<id>": {"downloadsTotal": N, "downloads7d": M, "downloads14d": K}}}`.
- `GET /api/v1/bazaar/leaderboard`
    Returns community-only ranked items (excluding the 15 official built-in starter themes/layouts) sorted by
    `downloads14d` then `downloadsTotal` for transparent 14-day co-creation campaign settlement.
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
from typing import Any, Dict, List, Set, Tuple

SAFE_ID_RE = re.compile(r"^[a-zA-Z0-9._-]{1,64}$")
SAFE_ANON_TOKEN_RE = re.compile(r"^[a-zA-Z0-9._:-]{8,128}$")
LOOPBACK_HOSTS: Set[str] = {"127.0.0.1", "::1", "::ffff:127.0.0.1"}

OFFICIAL_STARTER_IDS: Set[str] = {
    # 19 official Bazaar themes (+ v3.9.4 legacy zelda id)
    "asm2-web-slinger",
    "cinema-35mm-film",
    "doraemon-copter-bell",
    "dunhuang-ochre-paper",
    "eva-unit01-mecha",
    "gameboy-8bit-dmg",
    "gengar-gba-sp-v2",
    "gmk-olivia-rose",
    "ios-md3-calm-light",
    "kuromi-argyle-ombre",
    "line-puppy-parade-v2",
    "miku-01-holo-stage",
    "nordic-frost-ice",
    "oled-zero-void",
    "p5r-phantom-calling-card",
    "sakura-neko-pbt",
    "xuan-paper-song-ink",
    "yugioh-millennium-duel",
    "zelda-tears-zonai",
    "zelda-sheikah-slate",
    "trilight",
    # 12 built-in APK theme presets (BuiltinThemeCatalog)
    "system_auto",
    "classic_light",
    "obsidian_dark",
    "material_you",
    "gmk-9009-retro",
    "mecha-cyber-edgerunner",
    "sakura-cat-paw",
    "brass-steampunk-typewriter",
    "oled-void-keyless",
    "kyoto-matcha-ink",
    "rime-ink-underline",
    "weekday-almanac-v2",
    "tfpack-night-spider",
    "cupertino-native",
    "borderless-minimal",
    "topre-stealth-blank",
    "pixel-handheld-8bit",
    # 7 official Bazaar 2D/ergo layouts + 6 built-in APK layout presets
    "compact-8col-5row-aligned",
    "dvorak-2d-thumb",
    "ergo-dual-space-center-bs",
    "left-thumb-onehand-2d",
    "onehand-right-compact",
    "programmer-5row-dev",
    "wechat-split-symbol-emoji",
    "default",
    "standard-26-template",
    "lang-left-standard",
    "ergo-split-ortho",
    "iso-tall-enter-2d",
    "hacker-5row-vim",
    "colemak-dh-matrix",
}


class BazaarStatsStore:
    def __init__(
        self,
        db_path: str | Path,
        server_salt: str = "tf-bazaar-v1",
        max_per_ip_item_daily: int = 3,
        max_per_ip_global_daily: int = 45,
    ) -> None:
        self.db_path = str(db_path)
        self.server_salt = server_salt
        self.max_per_ip_item_daily = max(1, int(max_per_ip_item_daily))
        self.max_per_ip_global_daily = max(self.max_per_ip_item_daily, int(max_per_ip_global_daily))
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
                CREATE TABLE IF NOT EXISTS daily_ip_item_quota (
                    item_id TEXT NOT NULL,
                    day_iso TEXT NOT NULL,
                    ip_hash TEXT NOT NULL,
                    downloads INTEGER NOT NULL DEFAULT 0,
                    PRIMARY KEY (item_id, day_iso, ip_hash)
                );
                CREATE TABLE IF NOT EXISTS daily_ip_global_quota (
                    day_iso TEXT NOT NULL,
                    ip_hash TEXT NOT NULL,
                    downloads INTEGER NOT NULL DEFAULT 0,
                    PRIMARY KEY (day_iso, ip_hash)
                );
                """
            )

    def record_download(
        self,
        item_id: str,
        kind: str,
        anon_token: str,
        client_ip: str = "",
        today: dt.date | None = None,
    ) -> Tuple[bool, Dict[str, int]]:
        clean_id = (item_id or "").strip().lower()
        if not SAFE_ID_RE.match(clean_id):
            raise ValueError("invalid itemId")
        clean_token = (anon_token or "").strip()
        if not SAFE_ANON_TOKEN_RE.match(clean_token):
            raise ValueError("invalid anonToken")
        clean_kind = "layout" if (kind or "").strip().lower() == "layout" else "theme"
        day = today or dt.datetime.now(dt.timezone.utc).date()
        day_iso = day.isoformat()
        voter_hash = hashlib.sha256(
            f"{self.server_salt}:voter:{day_iso}:{clean_token}".encode("utf-8")
        ).hexdigest()[:32]
        ip_hash = (
            hashlib.sha256(
                f"{self.server_salt}:ip:{day_iso}:{client_ip.strip()[:64]}".encode("utf-8")
            ).hexdigest()[:24]
            if client_ip.strip()
            else ""
        )

        with self._lock, self._connect() as conn:
            exists = conn.execute(
                "SELECT 1 FROM daily_dedup WHERE item_id = ? AND day_iso = ? AND voter_hash = ?",
                (clean_id, day_iso, voter_hash),
            ).fetchone()
            if exists:
                return False, self._query_single_unlocked(conn, clean_id, day)

            if ip_hash:
                ip_item_row = conn.execute(
                    "SELECT downloads FROM daily_ip_item_quota WHERE item_id = ? AND day_iso = ? AND ip_hash = ?",
                    (clean_id, day_iso, ip_hash),
                ).fetchone()
                if ip_item_row and int(ip_item_row[0]) >= self.max_per_ip_item_daily:
                    return False, self._query_single_unlocked(conn, clean_id, day)

                ip_global_row = conn.execute(
                    "SELECT downloads FROM daily_ip_global_quota WHERE day_iso = ? AND ip_hash = ?",
                    (day_iso, ip_hash),
                ).fetchone()
                if ip_global_row and int(ip_global_row[0]) >= self.max_per_ip_global_daily:
                    return False, self._query_single_unlocked(conn, clean_id, day)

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
                if ip_hash:
                    conn.execute(
                        """
                        INSERT INTO daily_ip_item_quota(item_id, day_iso, ip_hash, downloads)
                        VALUES (?, ?, ?, 1)
                        ON CONFLICT(item_id, day_iso, ip_hash) DO UPDATE SET
                            downloads = downloads + 1
                        """,
                        (clean_id, day_iso, ip_hash),
                    )
                    conn.execute(
                        """
                        INSERT INTO daily_ip_global_quota(day_iso, ip_hash, downloads)
                        VALUES (?, ?, 1)
                        ON CONFLICT(day_iso, ip_hash) DO UPDATE SET
                            downloads = downloads + 1
                        """,
                        (day_iso, ip_hash),
                    )
                cutoff_30d = (day - dt.timedelta(days=31)).isoformat()
                conn.execute("DELETE FROM daily_dedup WHERE day_iso < ?", (cutoff_30d,))
                conn.execute("DELETE FROM daily_counts WHERE day_iso < ?", (cutoff_30d,))
                conn.execute("DELETE FROM daily_ip_item_quota WHERE day_iso < ?", (cutoff_30d,))
                conn.execute("DELETE FROM daily_ip_global_quota WHERE day_iso < ?", (cutoff_30d,))

            stats = self._query_single_unlocked(conn, clean_id, day)
            return counted, stats

    def _query_single_unlocked(self, conn: sqlite3.Connection, item_id: str, today: dt.date) -> Dict[str, int]:
        cutoff_7d = (today - dt.timedelta(days=6)).isoformat()
        cutoff_14d = (today - dt.timedelta(days=13)).isoformat()
        row_tot = conn.execute(
            "SELECT downloads_total FROM item_totals WHERE item_id = ?",
            (item_id,),
        ).fetchone()
        row_7d = conn.execute(
            "SELECT COALESCE(SUM(downloads), 0) FROM daily_counts WHERE item_id = ? AND day_iso >= ?",
            (item_id, cutoff_7d),
        ).fetchone()
        row_14d = conn.execute(
            "SELECT COALESCE(SUM(downloads), 0) FROM daily_counts WHERE item_id = ? AND day_iso >= ?",
            (item_id, cutoff_14d),
        ).fetchone()
        return {
            "downloadsTotal": int(row_tot[0]) if row_tot else 0,
            "downloads7d": int(row_7d[0]) if row_7d else 0,
            "downloads14d": int(row_14d[0]) if row_14d else 0,
        }

    def snapshot_all(self, today: dt.date | None = None) -> Dict[str, Dict[str, Any]]:
        day = today or dt.datetime.now(dt.timezone.utc).date()
        cutoff_7d = (day - dt.timedelta(days=6)).isoformat()
        cutoff_14d = (day - dt.timedelta(days=13)).isoformat()
        with self._lock, self._connect() as conn:
            totals = {
                r[0]: (int(r[1]), str(r[2]))
                for r in conn.execute("SELECT item_id, downloads_total, kind FROM item_totals").fetchall()
            }
            recent_7d = {
                r[0]: int(r[1])
                for r in conn.execute(
                    "SELECT item_id, COALESCE(SUM(downloads), 0) FROM daily_counts WHERE day_iso >= ? GROUP BY item_id",
                    (cutoff_7d,),
                ).fetchall()
            }
            recent_14d = {
                r[0]: int(r[1])
                for r in conn.execute(
                    "SELECT item_id, COALESCE(SUM(downloads), 0) FROM daily_counts WHERE day_iso >= ? GROUP BY item_id",
                    (cutoff_14d,),
                ).fetchall()
            }
        out: Dict[str, Dict[str, Any]] = {}
        for item_id, (total, _kind) in totals.items():
            out[item_id] = {
                "downloadsTotal": total,
                "downloads7d": recent_7d.get(item_id, 0),
                "downloads14d": recent_14d.get(item_id, 0),
            }
        return out

    def community_leaderboard(
        self,
        today: dt.date | None = None,
        exclude_official: bool = True,
        limit: int = 30,
    ) -> List[Dict[str, Any]]:
        day = today or dt.datetime.now(dt.timezone.utc).date()
        cutoff_7d = (day - dt.timedelta(days=6)).isoformat()
        cutoff_14d = (day - dt.timedelta(days=13)).isoformat()
        with self._lock, self._connect() as conn:
            rows = conn.execute("SELECT item_id, kind, downloads_total FROM item_totals").fetchall()
            recent_7d = {
                r[0]: int(r[1])
                for r in conn.execute(
                    "SELECT item_id, COALESCE(SUM(downloads), 0) FROM daily_counts WHERE day_iso >= ? GROUP BY item_id",
                    (cutoff_7d,),
                ).fetchall()
            }
            recent_14d = {
                r[0]: int(r[1])
                for r in conn.execute(
                    "SELECT item_id, COALESCE(SUM(downloads), 0) FROM daily_counts WHERE day_iso >= ? GROUP BY item_id",
                    (cutoff_14d,),
                ).fetchall()
            }
        entries: List[Dict[str, Any]] = []
        for item_id, kind, total in rows:
            if exclude_official and item_id in OFFICIAL_STARTER_IDS:
                continue
            entries.append(
                {
                    "itemId": item_id,
                    "kind": kind,
                    "downloads14d": recent_14d.get(item_id, 0),
                    "downloads7d": recent_7d.get(item_id, 0),
                    "downloadsTotal": int(total),
                }
            )
        entries.sort(
            key=lambda e: (-e["downloads14d"], -e["downloadsTotal"], e["itemId"])
        )
        return entries[: max(1, min(100, int(limit)))]


def resolve_client_ip(remote_addr: str, headers: Any) -> str:
    peer = (remote_addr or "").strip()
    if peer in LOOPBACK_HOSTS:
        real_ip = (headers.get("X-Real-IP") or "").strip()
        if real_ip:
            return real_ip
        xff = (headers.get("X-Forwarded-For") or "").strip()
        if xff:
            return xff.split(",")[0].strip()
    return peer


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
            route = self.path.split("?")[0]
            if route == "/api/v1/bazaar/stats":
                self._send_json(200, {"schema": "typefree.bazaar.stats.v1", "items": store.snapshot_all()})
            elif route == "/api/v1/bazaar/leaderboard":
                self._send_json(
                    200,
                    {
                        "schema": "typefree.bazaar.leaderboard.v1",
                        "excludedOfficialStarterCount": len(OFFICIAL_STARTER_IDS),
                        "items": store.community_leaderboard(exclude_official=True),
                    },
                )
            elif route == "/healthz":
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
                client_ip = resolve_client_ip(self.client_address[0], self.headers)
                counted, stats = store.record_download(
                    item_id=str(payload.get("itemId", "")),
                    kind=str(payload.get("kind", "theme")),
                    anon_token=str(payload.get("anonToken", "")),
                    client_ip=client_ip,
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
    max_ip_item = int(os.environ.get("BAZAAR_MAX_PER_IP_ITEM_DAILY", "3"))
    max_ip_global = int(os.environ.get("BAZAAR_MAX_PER_IP_GLOBAL_DAILY", "45"))
    store = BazaarStatsStore(
        db_file,
        server_salt=salt,
        max_per_ip_item_daily=max_ip_item,
        max_per_ip_global_daily=max_ip_global,
    )
    srv = ThreadingHTTPServer((host, port), make_handler(store))
    print(f"TypeFree Bazaar Stats server listening on http://{host}:{port}")
    srv.serve_forever()


if __name__ == "__main__":
    main()
