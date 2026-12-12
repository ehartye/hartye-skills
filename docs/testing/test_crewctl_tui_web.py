"""Black-box unit and integration tests for `crewctl board tui` and `crewctl board serve`."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CREWCTL = REPO_ROOT / "scripts" / "crewctl.py"
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from crewlib.tui import TuiState, apply_key, render_frame  # noqa: E402


class BoardTuiAndWebTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="crewctl-web-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.state_dir = self.root / "state"
        self.home_dir = self.root / "home"
        self.home_dir.mkdir(parents=True, exist_ok=True)
        self.outside_dir = tempfile.TemporaryDirectory(prefix="crewctl-outside-")
        self.addCleanup(self.outside_dir.cleanup)
        self.outside_root = Path(self.outside_dir.name)

    def _env(self) -> dict[str, str]:
        env = os.environ.copy()
        env["CREWCTL_STATE_DIR"] = str(self.state_dir)
        env["CREWCTL_HOME"] = str(self.home_dir / ".claude" / "crewctl")
        env["HOME"] = str(self.home_dir)
        env["USERPROFILE"] = str(self.home_dir)
        return env

    def run_cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-B", str(CREWCTL), *args],
            cwd=str(self.root),
            env=self._env(),
            capture_output=True,
            text=True,
            timeout=30,
        )

    def run_json(self, *args: str, expected_rc: int = 0) -> dict:
        res = self.run_cli("--json", *args)
        self.assertEqual(
            res.returncode,
            expected_rc,
            f"cmd={args}\nstdout={res.stdout}\nstderr={res.stderr}",
        )
        return json.loads(res.stdout)

    def _seed_board(self, board_id: str = "ui1") -> Path:
        self.run_json("board", "init", "--id", board_id, "--title", "UI Board")
        self.run_json("board", "add", "--id", board_id, "--name", "worker-1", "--brief", "Build UI")
        shot = (self.state_dir / "boards" / board_id / "shot.png").resolve()
        shot.write_bytes(b"\x89PNG\r\n\x1a\nFAKEPNG")
        self.run_json(
            "board",
            "post",
            "--id",
            board_id,
            "--from",
            "worker-1",
            "--text",
            f"@coordinator First checkpoint\nScreenshot: {shot} | Checkpoint 1",
        )
        return shot

    def test_tui_once_json_and_three_pane_ansi_rendering(self) -> None:
        self._seed_board("tui1")

        # --once --json returns full snapshot
        snap = self.run_json("board", "tui", "--id", "tui1", "--once")
        self.assertEqual(snap["id"], "tui1")
        self.assertEqual(len(snap["members"]), 2)
        self.assertGreaterEqual(len(snap["messages"]), 2)

        # --once plain text renders 3 panes
        plain = self.run_cli("board", "tui", "--id", "tui1", "--once")
        self.assertEqual(plain.returncode, 0)
        self.assertIn("Roster", plain.stdout)
        self.assertIn("Posts", plain.stdout)
        self.assertIn("Message", plain.stdout)
        self.assertIn("worker-1", plain.stdout)

        # ANSI rendering and keybindings
        st = TuiState()
        ansi_out = render_frame(snap, st, width=100, height=28, use_ansi=True)
        self.assertIn("\x1b[", ansi_out)
        self.assertIn("Roster", ansi_out)
        self.assertIn("Posts", ansi_out)
        self.assertIn("Message", ansi_out)

        apply_key("TAB", snap, st)
        self.assertEqual(st.active_pane, "message")
        apply_key("SHIFT_TAB", snap, st)
        self.assertEqual(st.active_pane, "posts")
        apply_key("SPACE", snap, st)
        self.assertTrue(st.expanded_seqs)
        apply_key("z", snap, st)
        self.assertTrue(st.zoomed)
        apply_key("ESC", snap, st)
        self.assertFalse(st.zoomed)
        apply_key("q", snap, st)
        self.assertTrue(st.quit_requested)

    def _http_get(self, url: str) -> tuple[int, dict[str, str], bytes]:
        try:
            with urllib.request.urlopen(url, timeout=10) as resp:
                return resp.status, dict(resp.headers.items()), resp.read()
        except urllib.error.HTTPError as err:
            try:
                return err.code, dict(err.headers.items()), err.read()
            finally:
                err.close()

    def test_serve_live_http_endpoints_and_frame_containment(self) -> None:
        shot = self._seed_board("web1")

        # Seed plan.json first (Overview fallback before view.json exists)
        plan_file = self.root / "plan.json"
        plan_file.write_text(
            json.dumps({"goal": {"title": "Fallback Plan"}, "tasks": {"t1": "Render"}, "threads": [{"id": "th", "title": "UI", "tasks": ["t1"]}]}),
            encoding="utf-8",
        )
        self.run_json("board", "plan", "--id", "web1", "--write", str(plan_file))

        with subprocess.Popen(
            [sys.executable, "-B", str(CREWCTL), "board", "serve", "--id", "web1", "--port", "0"],
            cwd=str(self.root),
            env=self._env(),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        ) as proc:
            try:
                line = proc.stdout.readline().strip() if proc.stdout else ""
                self.assertIn("http://", line, f"Failed to start server: {line!r}")
                base_url = line.split(" at ", 1)[1].rstrip("/")

                # 1. Root HTML includes sandboxed iframe, CSP, feedback bridge
                code, hdrs, html_bytes = self._http_get(f"{base_url}/")
                self.assertEqual(code, 200)
                self.assertIn("text/html", hdrs.get("Content-Type", ""))
                html = html_bytes.decode("utf-8")
                self.assertIn('sandbox', html)
                self.assertIn('allow-scripts', html)
                self.assertIn("Content-Security-Policy", html)
                self.assertIn("FEEDBACK_INTENT", html)

                # Gate 2 regression: every $('...') ID reference in served HTML/JS exists as an id="..." in the DOM/templates
                static_dom = html.split("<script>", 1)[0]
                self.assertIn('id="members"', static_dom)
                self.assertIn('id="tab-members"', static_dom)
                script_body = html.split("<script>", 1)[1]
                static_ids = set(re.findall(r'id="([^"]+)"', static_dom))
                dynamic_ids = set(re.findall(r'id="([^"]+)"', script_body))
                referenced_ids = set(re.findall(r"\$\('([^']+)'\)", script_body))
                self.assertTrue(referenced_ids)
                missing_ids = referenced_ids - (static_ids | dynamic_ids)
                self.assertEqual(missing_ids, set(), f"Dangling $('...') IDs in served HTML: {sorted(missing_ids)}")

                # 2. /api/swarm JSON with plan.json fallback + Screenshot: frame
                code, _, sw_bytes = self._http_get(f"{base_url}/api/swarm")
                self.assertEqual(code, 200)
                sw = json.loads(sw_bytes.decode("utf-8"))
                self.assertEqual(sw["plan"]["goal"]["title"], "Fallback Plan")
                self.assertIsNone(sw["view"]["json"])
                self.assertEqual(len(sw["frames"]), 1)
                self.assertEqual(sw["frames"][0]["path"], str(shot))

                # 3. Write view.json and view.html; verify /api/swarm updates
                view_file = self.root / "view.json"
                view_file.write_text(
                    json.dumps({
                        "as_of_seq": sw["head"],
                        "goal": {"title": "Narrated View", "line": "Active"},
                        "workstreams": [{"id": "ws-ui", "title": "UI", "state": "active", "short": "Live", "refs": [{"seq": 1}]}],
                        "reel": {"frames": [{"path": str(shot), "seq": sw["head"], "caption": "Checkpoint 1"}]},
                    }),
                    encoding="utf-8",
                )
                self.run_json("board", "view", "--id", "web1", "--write", str(view_file))
                self.run_json("board", "narrator-files", "--id", "web1", "write-html", "--text", "<body><p>Custom</p></body>")

                code, _, sw2_bytes = self._http_get(f"{base_url}/api/swarm")
                self.assertEqual(code, 200)
                sw2 = json.loads(sw2_bytes.decode("utf-8"))
                self.assertEqual(sw2["view"]["json"]["goal"]["title"], "Narrated View")
                self.assertIn("<p>Custom</p>", sw2["view"]["html"])

                # 4. /api/swarm/raw returns raw members, board, view
                code, _, raw_bytes = self._http_get(f"{base_url}/api/swarm/raw")
                self.assertEqual(code, 200)
                raw = json.loads(raw_bytes.decode("utf-8"))["raw"]
                self.assertIn("worker-1", raw["members"])
                self.assertIn("Screenshot:", raw["board"])
                self.assertIn("Narrated View", raw["view"])

                # 5. /api/frame serves valid PNG inside session root (including Windows drive paths)
                q_valid = urllib.parse.quote(str(shot), safe="")
                code, hdrs, png_bytes = self._http_get(f"{base_url}/api/frame?path={q_valid}")
                self.assertEqual(code, 200)
                self.assertEqual(hdrs.get("Content-Type"), "image/png")
                self.assertEqual(png_bytes, b"\x89PNG\r\n\x1a\nFAKEPNG")

                # 6. /api/frame rejects .. / % / out-of-root path escapes
                secret = self.outside_root / "secret.png"
                secret.write_bytes(b"\x89PNGSECRET")
                escape_paths = [
                    str(self.state_dir / "boards" / "web1" / ".." / ".." / "outside" / "secret.png"),
                    f"{self.state_dir}/boards/web1/%2e%2e/secret.png",
                    str(secret),
                    "../secret.png",
                ]
                for esc in escape_paths:
                    q_bad = urllib.parse.quote(esc, safe="")
                    code, _, body = self._http_get(f"{base_url}/api/frame?path={q_bad}")
                    self.assertIn(code, (400, 403, 404), f"Expected 4xx rejection for {esc!r}, got {code}")
                    self.assertNotIn(b"SECRET", body)
            finally:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=5)


if __name__ == "__main__":
    unittest.main()
