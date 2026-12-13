"""`board size` workspace rule: inherit for disjoint slices, share only for coupled or locked work."""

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
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from crewlib.board import SIZING_SOURCE_OF_TRUTH, size_recommendation  # noqa: E402

REFERENCE = "skills/herd-cats/references/sizing-and-coordination.md"


class SizeRecommendationTests(unittest.TestCase):
    def test_disjoint_slices_stay_on_inherit(self) -> None:
        rec = size_recommendation(files=4, targets=2)
        self.assertEqual(rec["workers"], 2)
        self.assertEqual(rec["mode"], "parallel-slices")
        self.assertEqual(rec["workspace"], "inherit")
        self.assertIn("--coupled", rec["rationale"])
        self.assertIn("--locked", rec["rationale"])

    def test_coupled_slices_get_share_and_say_why(self) -> None:
        rec = size_recommendation(files=4, targets=2, coupled=True)
        self.assertEqual(rec["workers"], 2)
        self.assertEqual(rec["workspace"], "share")
        self.assertIn("--coupled", rec["rationale"])
        self.assertNotIn("because of --locked", rec["rationale"])
        self.assertIn("branch", rec["rationale"])
        self.assertIn("isolated branch history", rec["rationale"])

    def test_locked_build_commands_get_share_and_say_why(self) -> None:
        rec = size_recommendation(files=12, targets=4, locked=True)
        self.assertEqual(rec["workers"], 4)
        self.assertEqual(rec["workspace"], "share")
        self.assertIn("because of --locked", rec["rationale"])
        self.assertNotIn("--coupled", rec["rationale"])
        self.assertIn("isolated branch history", rec["rationale"])

    def test_coupled_and_locked_name_both_flags(self) -> None:
        rec = size_recommendation(files=6, targets=3, coupled=True, locked=True)
        self.assertEqual(rec["workspace"], "share")
        self.assertIn("--coupled", rec["rationale"])
        self.assertIn("--locked", rec["rationale"])

    def test_readonly_wins_over_coupled_and_locked(self) -> None:
        rec = size_recommendation(files=4, targets=2, coupled=True, readonly=True)
        self.assertEqual(rec["workers"], 2)
        self.assertEqual(rec["workspace"], "inherit")
        self.assertFalse(rec["verifier"])
        locked = size_recommendation(files=8, targets=3, locked=True, readonly=True)
        self.assertEqual(locked["workspace"], "inherit")
        self.assertFalse(locked["verifier"])

    def test_small_coupled_scope_is_one_worker_on_inherit(self) -> None:
        for kwargs in ({"files": 3, "coupled": True}, {"files": 9, "targets": 1, "coupled": True}):
            with self.subTest(**kwargs):
                rec = size_recommendation(**kwargs)
                self.assertEqual(rec["workers"], 1)
                self.assertEqual(rec["mode"], "focused")
                self.assertEqual(rec["workspace"], "inherit")
                self.assertFalse(rec["monitor"])

    def test_existing_counts_unchanged(self) -> None:
        cases = {
            (2, None): (1, False, False),
            (6, 2): (2, False, True),
            (12, 4): (4, True, True),
        }
        for (files, targets), expected in cases.items():
            with self.subTest(files=files, targets=targets):
                rec = size_recommendation(files=files, targets=targets)
                self.assertEqual((rec["workers"], rec["verifier"], rec["monitor"]), expected)
                self.assertEqual(rec["workspace"], "inherit")

    def test_source_of_truth_field_and_rationale_name_the_reference(self) -> None:
        self.assertEqual(SIZING_SOURCE_OF_TRUTH, REFERENCE)
        self.assertTrue((REPO_ROOT / REFERENCE).is_file())
        for kwargs in (
            {"files": 2},
            {"files": 4, "targets": 2},
            {"files": 4, "targets": 2, "coupled": True},
            {"files": 4, "targets": 2, "locked": True},
            {"files": 4, "targets": 2, "readonly": True},
        ):
            with self.subTest(**kwargs):
                rec = size_recommendation(**kwargs)
                self.assertEqual(rec["source_of_truth"], REFERENCE)
                self.assertIn(REFERENCE, rec["rationale"])

    def test_cli_disjoint_four_files_two_targets_is_inherit(self) -> None:
        with tempfile.TemporaryDirectory(prefix="crewctl-size-") as tmp:
            env = os.environ.copy()
            env["CREWCTL_STATE_DIR"] = str(Path(tmp) / "state")
            env["CREWCTL_HOME"] = str(Path(tmp) / "home")
            res = subprocess.run(
                [sys.executable, "-B", str(CREWCTL), "board", "size", "--files", "4", "--targets", "2", "--json"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=30,
            )
            self.assertEqual(res.returncode, 0, f"stdout={res.stdout}\nstderr={res.stderr}")
            data = json.loads(res.stdout)
            self.assertEqual(data["workers"], 2)
            self.assertEqual(data["workspace"], "inherit")
            self.assertEqual(data["source_of_truth"], REFERENCE)
            self.assertIn(REFERENCE, data["rationale"])


if __name__ == "__main__":
    unittest.main()
