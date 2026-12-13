"""Tests: board viewers honour --lock-timeout and survive a board lock held by another command.

The lock is real: the test holds the board's advisory lock with `store.session_lock`, exactly as
a long `board workspace create` or `land` would, while crewctl runs in a subprocess or the
viewer's refresh runs in-process.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "scripts"
CREWCTL = SCRIPTS_DIR / "crewctl.py"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from crewlib import EXIT_LOCK_TIMEOUT  # noqa: E402
from crewlib.board import board_dir, build_snapshot, init_board, post_message  # noqa: E402
from crewlib.store import session_lock  # noqa: E402
from crewlib.tui import BUSY_STATUS, TuiState, first_snapshot, refresh_snapshot, render_frame  # noqa: E402
from crewlib.webui import start_server  # noqa: E402

# Far below the 10 s default, with headroom for interpreter start-up on slow CI machines.
FAST_ENOUGH_S = 8.0


class TuiLockTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="crewctl-tuilock-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.state_dir = self.root / "state"
        init_board(self.state_dir, title="Lock", board_id="b1")
        self.bdir = board_dir(self.state_dir, "b1")

    def run_cli(self, *args: str) -> tuple[int, str, str, float]:
        env = os.environ.copy()
        env.pop("CREWCTL_STATE_DIR", None)
        env["PYTHONIOENCODING"] = "utf-8"
        start = time.monotonic()
        res = subprocess.run(
            [sys.executable, "-B", str(CREWCTL), "--state-dir", str(self.state_dir), *args],
            cwd=str(self.root),
            env=env,
            capture_output=True,
            timeout=60,
        )
        return res.returncode, res.stdout.decode("utf-8"), res.stderr.decode("utf-8"), time.monotonic() - start

    def test_snapshot_and_tui_once_time_out_with_the_given_lock_timeout(self) -> None:
        # 0.1 s keeps each held-lock run short; "Timed out after 0.10s" still proves the given value,
        # not the 10 s default, reached the lock wait.
        with session_lock(self.bdir, timeout=5):
            for args in (
                ("board", "snapshot", "--id", "b1", "--lock-timeout", "0.1"),
                ("board", "tui", "--id", "b1", "--once", "--lock-timeout", "0.1"),
                ("--lock-timeout", "0.1", "board", "tui", "--id", "b1", "--once"),
            ):
                rc, out, err, elapsed = self.run_cli(*args)
                self.assertEqual(rc, EXIT_LOCK_TIMEOUT, f"{args}: {out} {err}")
                self.assertIn("Timed out after 0.10s", err)
                self.assertLess(elapsed, FAST_ENOUGH_S, f"{args} took {elapsed:.1f}s")
            rc, out, _, _ = self.run_cli("--json", "board", "snapshot", "--id", "b1", "--lock-timeout", "0.1")
            self.assertEqual(rc, EXIT_LOCK_TIMEOUT)
            self.assertFalse(json.loads(out)["ok"])
        # Released: the same commands succeed.
        rc, out, err, _ = self.run_cli("board", "tui", "--id", "b1", "--once", "--lock-timeout", "0.3")
        self.assertEqual(rc, 0, err)
        self.assertIn("Lock", out)

    def test_refresh_survives_a_held_lock_and_recovers(self) -> None:
        last = build_snapshot(self.state_dir, board_id="b1")
        post_message(self.state_dir, board_id="b1", sender="coordinator", text="after the first frame")

        with session_lock(self.bdir, timeout=5):
            snap, status = refresh_snapshot(self.state_dir, board_id="b1", last=last, lock_timeout=0.05)
            self.assertIs(snap, last, "a busy board keeps the last frame")
            self.assertEqual(status, BUSY_STATUS)
            frame = render_frame(snap, TuiState(), width=120, height=20, use_ansi=False, status=status)
            self.assertIn(BUSY_STATUS, frame.splitlines()[0])

        snap, status = refresh_snapshot(self.state_dir, board_id="b1", last=last, lock_timeout=0.05)
        self.assertIsNone(status)
        self.assertGreater(snap["head"], last["head"])
        frame = render_frame(snap, TuiState(), width=120, height=20, use_ansi=False, status=status)
        self.assertNotIn(BUSY_STATUS, frame)

    def test_first_snapshot_waits_out_a_busy_board(self) -> None:
        lock = session_lock(self.bdir, timeout=5)
        lock.__enter__()
        busy_calls: list[bool] = []

        def release_after_first_wait() -> bool:
            if not busy_calls:
                lock.__exit__(None, None, None)
            busy_calls.append(True)
            return True

        snap = first_snapshot(self.state_dir, board_id="b1", lock_timeout=0.05, on_busy=release_after_first_wait)
        self.assertIsNotNone(snap)
        self.assertEqual(snap["id"], "b1")
        self.assertEqual(len(busy_calls), 1, "one timed-out attempt, then success once released")

    def test_first_snapshot_stops_when_the_viewer_quits_while_busy(self) -> None:
        calls: list[bool] = []

        def quit_on_third_wait() -> bool:
            calls.append(True)
            return len(calls) < 3

        with session_lock(self.bdir, timeout=5):
            snap = first_snapshot(self.state_dir, board_id="b1", lock_timeout=0.05, on_busy=quit_on_third_wait)
        self.assertIsNone(snap)
        self.assertEqual(len(calls), 3)

    def test_web_api_reports_busy_then_recovers(self) -> None:
        server, url = start_server(self.state_dir, board_id="b1", port=0, lock_timeout=0.2)
        import threading

        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)

        with session_lock(self.bdir, timeout=5):
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(url + "api/swarm", timeout=20)
            self.assertEqual(ctx.exception.code, 503)
            body = json.loads(ctx.exception.read().decode("utf-8"))
            ctx.exception.close()
            self.assertTrue(body["busy"])

        with urllib.request.urlopen(url + "api/swarm", timeout=20) as resp:
            self.assertEqual(resp.status, 200)
            self.assertEqual(json.loads(resp.read().decode("utf-8"))["id"], "b1")


if __name__ == "__main__":
    unittest.main()
