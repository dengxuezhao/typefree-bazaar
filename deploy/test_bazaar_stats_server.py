#!/usr/bin/env python3
"""Unit tests for TypeFree Bazaar Stats Server anti-abuse rate limits & 14-day community leaderboard."""

from __future__ import annotations

import datetime as dt
import tempfile
import unittest
from pathlib import Path

from bazaar_stats_server import BazaarStatsStore, resolve_client_ip


class BazaarStatsServerTest(unittest.TestCase):
    def test_dedup_ip_quotas_and_community_leaderboard(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "stats.sqlite3"
            store = BazaarStatsStore(
                db_path,
                server_salt="unit-salt",
                max_per_ip_item_daily=3,
                max_per_ip_global_daily=5,
            )
            day1 = dt.date(2026, 11, 20)
            day10 = dt.date(2026, 11, 29)

            # 1. Official starter item records stats normally but is excluded from community leaderboard
            ok, st = store.record_download("zelda-tears-zonai", "theme", "tok_device_01", "203.0.113.9", today=day10)
            self.assertTrue(ok)
            self.assertEqual(st["downloadsTotal"], 1)
            ok_wk, _ = store.record_download("weekday-almanac-v2", "theme", "tok_device_01", "203.0.113.9", today=day10)
            self.assertTrue(ok_wk)

            # 2. Same device same day deduplicated
            ok_dup, _ = store.record_download("p5r-phantom-red", "theme", "tok_device_01", "198.51.100.8", today=day10)
            self.assertTrue(ok_dup)
            ok_dup2, st_dup = store.record_download("p5r-phantom-red", "theme", "tok_device_01", "198.51.100.8", today=day10)
            self.assertFalse(ok_dup2)
            self.assertEqual(st_dup["downloadsTotal"], 1)

            # 3. Random anonToken flood from same IP capped at max_per_ip_item_daily=3
            for idx in range(2, 10):
                counted, _ = store.record_download(
                    "p5r-phantom-red",
                    "theme",
                    f"tok_random_bot_{idx:02d}",
                    "198.51.100.8",
                    today=day10,
                )
                if idx <= 3:
                    self.assertTrue(counted)
                else:
                    self.assertFalse(counted)

            snap = store.snapshot_all(today=day10)
            self.assertEqual(snap["p5r-phantom-red"]["downloadsTotal"], 3)

            # 4. Global per-IP daily quota (5) blocks scraping across distinct items from same IP
            self.assertTrue(store.record_download("miku-cyan-cat", "theme", "tok_miku_01", "198.51.100.8", today=day10)[0])
            self.assertTrue(store.record_download("arknights-rhodes", "theme", "tok_ark_01", "198.51.100.8", today=day10)[0])
            self.assertFalse(store.record_download("thinkpad-trackpoint", "theme", "tok_tp_01", "198.51.100.8", today=day10)[0])

            # 5. 14d vs 7d window separation & official starter exclusion in leaderboard
            store.record_download("miku-cyan-cat", "theme", "tok_early_bird_1", "192.0.2.55", today=day1)
            store.record_download("miku-cyan-cat", "theme", "tok_early_bird_2", "192.0.2.56", today=day1)
            store.record_download("miku-cyan-cat", "theme", "tok_early_bird_3", "192.0.2.57", today=day1)

            board = store.community_leaderboard(today=day10, exclude_official=True)
            ids = [row["itemId"] for row in board]
            self.assertNotIn("zelda-tears-zonai", ids)
            self.assertNotIn("weekday-almanac-v2", ids)
            self.assertEqual(board[0]["itemId"], "miku-cyan-cat")
            self.assertEqual(board[0]["downloads14d"], 4)
            self.assertEqual(board[0]["downloads7d"], 1)

    def test_resolve_client_ip_ignores_spoofed_headers_from_non_loopback(self) -> None:
        spoof_headers = {"X-Real-IP": "1.2.3.4", "X-Forwarded-For": "5.6.7.8"}
        self.assertEqual(resolve_client_ip("198.51.100.77", spoof_headers), "198.51.100.77")
        self.assertEqual(resolve_client_ip("127.0.0.1", spoof_headers), "1.2.3.4")


if __name__ == "__main__":
    unittest.main()
