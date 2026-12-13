"""Black-box tests: crewctl and the agent hook write UTF-8 whatever the console code page.

Every call under test runs with `PYTHONIOENCODING=cp1252` and `PYTHONUTF8=0`, which makes the
child's standard streams cp1252 on every OS (the same encoding a redirected Windows console gets
by default). Output is captured as bytes and decoded strictly as UTF-8.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CREWCTL = REPO_ROOT / "scripts" / "crewctl.py"
HOOK = REPO_ROOT / "scripts" / "crewlib" / "agent_hooks.py"

ARROW = "\u2192"  # rightwards arrow, not in cp1252
DASH = "\u2014"  # em dash, in cp1252 (0x97) so a cp1252 stream would write an invalid UTF-8 byte
GTE = "\u2265"  # greater-than-or-equal, not in cp1252


class OutputEncodingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="crewctl-enc-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.state_dir = self.root / "state"
        self.home_dir = self.root / "home"
        self.home_dir.mkdir(parents=True, exist_ok=True)

    def _env(self, *, cp1252: bool) -> dict[str, str]:
        env = os.environ.copy()
        env.pop("CREWCTL_STATE_DIR", None)
        env["CREWCTL_HOME"] = str(self.home_dir / "crewctl-home")
        env["HOME"] = str(self.home_dir)
        env["USERPROFILE"] = str(self.home_dir)
        if cp1252:
            env["PYTHONIOENCODING"] = "cp1252"
            env["PYTHONUTF8"] = "0"
        else:
            # Seeding must not depend on the fix under test.
            env["PYTHONIOENCODING"] = "utf-8"
        return env

    def run_cli(self, *args: str, cp1252: bool = True, stdin: bytes | None = None) -> subprocess.CompletedProcess[bytes]:
        return subprocess.run(
            [sys.executable, "-B", str(CREWCTL), "--state-dir", str(self.state_dir), *args],
            cwd=str(self.root),
            env=self._env(cp1252=cp1252),
            input=stdin,
            capture_output=True,
            timeout=60,
        )

    def seed(self, *args: str) -> None:
        res = self.run_cli(*args, cp1252=False)
        self.assertEqual(res.returncode, 0, f"seed {args} failed: {res.stdout!r} {res.stderr!r}")

    def assert_ok(self, res: subprocess.CompletedProcess[bytes]) -> tuple[str, str]:
        out = res.stdout.decode("utf-8")
        err = res.stderr.decode("utf-8")
        self.assertEqual(res.returncode, 0, f"stdout={out!r}\nstderr={err!r}")
        return out, err

    def seed_board(self, text: str) -> None:
        self.seed("board", "init", "--id", "b1", "--title", "Encoding")
        self.seed("board", "post", "--id", "b1", "--from", "coordinator", "--text", text)

    def test_board_read_json_is_utf8(self) -> None:
        text = f"plan {ARROW} build {DASH} done {GTE} 3"
        self.seed_board(text)
        out, _ = self.assert_ok(self.run_cli("--json", "board", "read", "--id", "b1"))
        data = json.loads(out)
        texts = [m.get("text") for m in data["messages"]]
        self.assertIn(text, texts)
        self.assertIn(ARROW, out)

    def test_board_read_human_is_utf8(self) -> None:
        text = f"step one {DASH} step two {ARROW} ship"
        self.seed_board(text)
        out, _ = self.assert_ok(self.run_cli("board", "read", "--id", "b1"))
        self.assertIn(text, out)

    def test_crew_artifact_write_and_read_is_utf8(self) -> None:
        self.seed("crew", "init", "--id", "c1", "--goal", "encoding check", "--workdir", str(self.root))
        src = self.root / "request.md"
        body = f"# Request\n\ncoverage {GTE} 90% {DASH} flow a {ARROW} b\n"
        src.write_bytes(body.encode("utf-8"))

        out, _ = self.assert_ok(
            self.run_cli("--json", "crew", "artifact", "--id", "c1", "--kind", "request", "--write", str(src))
        )
        self.assertTrue(json.loads(out)["ok"])

        out, _ = self.assert_ok(self.run_cli("--json", "crew", "artifact", "--id", "c1", "--kind", "request"))
        self.assertEqual(json.loads(out)["content"], body)

        # Human mode falls back to a JSON dump with ensure_ascii=False, so raw text reaches stdout.
        out, _ = self.assert_ok(self.run_cli("crew", "artifact", "--id", "c1", "--kind", "request"))
        self.assertIn(GTE, out)
        self.assertEqual(json.loads(out)["content"], body)

    def test_board_tui_once_is_utf8(self) -> None:
        text = f"a {ARROW} b"
        self.seed_board(text)
        out, _ = self.assert_ok(self.run_cli("board", "tui", "--id", "b1", "--once"))
        self.assertIn(text, out)

    def test_error_on_stderr_is_utf8(self) -> None:
        bad_id = f"b{ARROW}"
        res = self.run_cli("board", "read", "--id", bad_id)
        self.assertNotEqual(res.returncode, 0)
        err = res.stderr.decode("utf-8")
        self.assertIn(bad_id, err)
        self.assertEqual(res.stdout, b"")

    def test_error_in_json_mode_is_utf8(self) -> None:
        bad_id = f"b{ARROW}"
        res = self.run_cli("--json", "board", "read", "--id", bad_id)
        self.assertNotEqual(res.returncode, 0)
        data = json.loads(res.stdout.decode("utf-8"))
        self.assertFalse(data["ok"])
        self.assertIn(bad_id, data["error"])

    def test_argparse_error_is_utf8(self) -> None:
        res = self.run_cli("crew", "artifact", "--id", "c1", "--kind", f"x{GTE}")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn(f"x{GTE}", res.stderr.decode("utf-8"))

    def test_agent_hook_reads_and_writes_utf8(self) -> None:
        blocked = str(self.root / f"src{ARROW}" / f"main{DASH}file.py")
        payload = {
            "tool_name": "Write",
            "tool_input": {"file_path": blocked, "content": "x"},
            "cwd": str(self.root),
        }
        res = subprocess.run(
            [sys.executable, "-B", str(HOOK), "--role", "crew-challenger"],
            cwd=str(self.root),
            env=self._env(cp1252=True),
            input=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            capture_output=True,
            timeout=60,
        )
        self.assertEqual(res.returncode, 2, f"stdout={res.stdout!r} stderr={res.stderr!r}")
        decision = json.loads(res.stdout.decode("utf-8"))["hookSpecificOutput"]
        self.assertEqual(decision["permissionDecision"], "deny")
        # The path read from stdin must survive decoding, not turn into cp1252 mojibake.
        self.assertIn(f"src{ARROW}", decision["permissionDecisionReason"])
        self.assertIn(f"main{DASH}file.py", decision["permissionDecisionReason"])
        err = res.stderr.decode("utf-8")
        self.assertIn(f"src{ARROW}", err)


if __name__ == "__main__":
    unittest.main()
