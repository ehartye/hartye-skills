"""A shared charter posted once on main reaches each worker exactly once on its first read.

Regression for the cited-charter pattern: briefs carry only their slice and cite the
charter `#seq`, so the shared section is stored and delivered once.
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

MARKER = "Charter marker sentence: every slice follows the shared contract below."
SLICES = ["api", "store", "cli", "ui", "docs", "sync", "auth"]


def build_charter() -> str:
    lines = [MARKER]
    i = 0
    while len("\n".join(lines).encode("utf-8")) < 5 * 1024:
        i += 1
        lines.append(
            f"Rule {i}: keep edits inside your owned paths, run the targeted tests, "
            "cite board posts by number, and report exact commands and exit codes."
        )
    return "\n".join(lines)


class CharterVisibilityTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory(prefix="crewctl-charter-")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.charter = build_charter()
        self.assertGreaterEqual(len(self.charter.encode("utf-8")), 5 * 1024)
        self.assertEqual(self.charter.count(MARKER), 1)

    def run_json(self, *args: str) -> dict:
        env = os.environ.copy()
        env["CREWCTL_STATE_DIR"] = str(self.root / "state")
        env["CREWCTL_HOME"] = str(self.root / "home")
        res = subprocess.run(
            [sys.executable, "-B", str(CREWCTL), "--json", *args],
            cwd=str(self.root),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=60,
        )
        self.assertEqual(res.returncode, 0, f"cmd={args[:4]}\nstdout={res.stdout[:2000]}\nstderr={res.stderr}")
        return json.loads(res.stdout)

    def post_charter(self, board: str) -> int:
        self.run_json("board", "init", "--id", board, "--title", f"Charter {board}")
        posted = self.run_json("board", "post", "--id", board, "--from", "coordinator", "--text", self.charter)
        return int(posted["message"]["seq"])

    def first_read_count(self, board: str, worker: str) -> int:
        data = self.run_json("board", "read", "--id", board, "--member", worker, "--since", "0")
        joined = "\n".join(str(m.get("text") or "") for m in data["messages"])
        return joined.count(MARKER)

    def test_seven_separate_briefs_citing_the_charter(self) -> None:
        seq = self.post_charter("sep")
        self.run_json("board", "channel", "--id", "sep", "--op", "create", "--channel", "frontend")
        for name in SLICES:
            brief = f"Read charter #{seq} first; it holds the shared contract. Your slice: {name}."
            extra = ["--channels", "frontend"] if name == "ui" else []
            self.run_json("board", "add", "--id", "sep", "--name", name, "--brief", brief, *extra)
        for name in SLICES:
            with self.subTest(worker=name):
                self.assertEqual(self.first_read_count("sep", name), 1)

    def test_tasks_pool_whose_brief_only_cites_the_charter(self) -> None:
        seq = self.post_charter("pool")
        added = self.run_json(
            "board", "add", "--id", "pool", "--name", "worker",
            "--tasks", ",".join(SLICES),
            "--brief", f"Read charter #{seq} first; it holds the shared contract.",
        )["added"]
        self.assertEqual(added, [f"worker-{i}" for i in range(1, len(SLICES) + 1)])
        for name in added:
            with self.subTest(worker=name):
                self.assertEqual(self.first_read_count("pool", name), 1)


if __name__ == "__main__":
    unittest.main()
