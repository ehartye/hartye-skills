"""Black-box CLI tests for the crewctl surface added on top of the library features.

Covers `crew own` (op position, list), `crew integrity-check --strict` and its human report,
`board size --locked`, `board add/state --owns`, `board activity`, and one cp1252 output check.
Every call is a real subprocess against real temp state.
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

ARROW = "\u2192"
EXIT_USAGE = 2


class _CliCase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="crewctl-surface-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.state_dir = self.root / "state"
        self.home_dir = self.root / "home"
        self.home_dir.mkdir()
        self.work = self.root / "work"
        self.work.mkdir()

    def _env(self, *, cp1252: bool = False) -> dict[str, str]:
        env = os.environ.copy()
        env.pop("CREWCTL_STATE_DIR", None)
        env["CREWCTL_HOME"] = str(self.home_dir / "crewctl-home")
        env["HOME"] = str(self.home_dir)
        env["USERPROFILE"] = str(self.home_dir)
        if cp1252:
            env["PYTHONIOENCODING"] = "cp1252"
            env["PYTHONUTF8"] = "0"
        else:
            env["PYTHONIOENCODING"] = "utf-8"
        return env

    def run_cli(self, *args: str, cp1252: bool = False) -> tuple[int, str, str]:
        res = subprocess.run(
            [sys.executable, "-B", str(CREWCTL), "--state-dir", str(self.state_dir), *args],
            cwd=str(self.work),
            env=self._env(cp1252=cp1252),
            capture_output=True,
            timeout=60,
        )
        return res.returncode, res.stdout.decode("utf-8"), res.stderr.decode("utf-8")

    def ok(self, *args: str) -> str:
        rc, out, err = self.run_cli(*args)
        self.assertEqual(rc, 0, f"cmd={args}\nstdout={out}\nstderr={err}")
        return out

    def ok_json(self, *args: str) -> dict:
        return json.loads(self.ok("--json", *args))


class CrewOwnCliTests(_CliCase):
    def setUp(self) -> None:
        super().setUp()
        self.ok("crew", "init", "--id", "c1", "--goal", "own surface", "--workdir", str(self.work))

    def ownership(self) -> dict[str, list[str]]:
        return self.ok_json("crew", "own", "--id", "c1", "list")["ownership"]

    def test_op_after_paths_works_for_claim_check_release(self) -> None:
        res = self.ok_json("crew", "own", "--id", "c1", "--agent", "wa", "--paths", "README.md", "src", "claim")
        self.assertEqual(res["op"], "claim")
        self.assertEqual(self.ownership(), {"wa": ["README.md", "src"]})

        chk = self.ok_json("crew", "own", "--id", "c1", "--agent", "wb", "--paths", "docs", "check")
        self.assertEqual(chk["op"], "check")
        self.assertEqual(chk["paths"], ["docs"])
        self.assertNotIn("wb", self.ownership())

        rc, out, _ = self.run_cli("--json", "crew", "own", "--id", "c1", "--agent", "wb", "--paths", "src", "check")
        self.assertEqual(rc, 1)
        self.assertTrue(json.loads(out)["conflicts"])

        rel = self.ok_json("crew", "own", "--id", "c1", "--agent", "wa", "--paths", "src", "release")
        self.assertEqual(rel["released"], ["src"])
        self.assertEqual(self.ownership(), {"wa": ["README.md"]})

    def test_op_before_paths_still_works_and_later_op_names_stay_paths(self) -> None:
        # With the op given first, a trailing token spelled like an op is a path, not the op.
        self.ok_json("crew", "own", "--id", "c1", "claim", "--agent", "wa", "--paths", "src", "list")
        self.assertEqual(self.ownership(), {"wa": ["src", "list"]})

    def test_missing_op_is_a_usage_error_naming_the_position(self) -> None:
        rc, out, err = self.run_cli("crew", "own", "--id", "c1", "--agent", "wa", "--paths", "src")
        self.assertEqual(rc, EXIT_USAGE)
        self.assertIn("claim|release|check|list", err)
        self.assertIn("before --paths", err)
        self.assertEqual(out, "")
        self.assertEqual(self.ownership(), {})

    def test_lone_op_token_in_paths_is_not_taken_as_the_op(self) -> None:
        self.ok("crew", "own", "--id", "c1", "claim", "--agent", "wa", "--paths", "README.md", "src")
        # With no op and no path before it, `--paths release` must not release every claim.
        for op in ("release", "claim", "check", "list"):
            rc, _, err = self.run_cli("crew", "own", "--id", "c1", "--agent", "wa", "--paths", op)
            self.assertEqual(rc, EXIT_USAGE, f"{op}: {err}")
            self.assertIn("before --paths", err)
        self.assertEqual(self.ownership(), {"wa": ["README.md", "src"]})
        # A path before the trailing op makes it the op.
        rel = self.ok_json("crew", "own", "--id", "c1", "--agent", "wa", "--paths", "src", "release")
        self.assertEqual(rel["released"], ["src"])
        self.assertEqual(self.ownership(), {"wa": ["README.md"]})

    def test_abbreviated_options_are_rejected(self) -> None:
        for abbrev in ("--pa", "--p"):
            rc, _, err = self.run_cli("crew", "own", "--id", "c1", "claim", "--agent", "wa", abbrev, "src")
            self.assertEqual(rc, EXIT_USAGE, f"{abbrev}: {err}")
            self.assertIn("unrecognized arguments", err)
        rc, _, err = self.run_cli("crew", "own", "--id", "c1", "claim", "--ag", "wa", "--paths", "src")
        self.assertEqual(rc, EXIT_USAGE, err)
        self.assertEqual(self.ownership(), {})

        plan = self.root / "plan-src.md"
        plan.write_text("# overwritten plan\n", encoding="utf-8")
        before = self.ok_json("crew", "artifact", "--id", "c1", "--kind", "plan")["content"]
        for abbrev in ("--wr", "--w"):
            rc, _, err = self.run_cli("crew", "artifact", "--id", "c1", "--kind", "plan", abbrev, str(plan))
            self.assertEqual(rc, EXIT_USAGE, f"{abbrev}: {err}")
        self.assertEqual(self.ok_json("crew", "artifact", "--id", "c1", "--kind", "plan")["content"], before)

        rc, _, err = self.run_cli("--state", str(self.state_dir), "crew", "own", "--id", "c1", "list")
        self.assertEqual(rc, EXIT_USAGE, err)

        # Full spellings still work.
        self.ok("crew", "own", "--id", "c1", "claim", "--agent", "wa", "--paths", "src")
        self.assertEqual(self.ownership(), {"wa": ["src"]})
        self.ok("crew", "artifact", "--id", "c1", "--kind", "plan", "--write", str(plan))
        self.assertEqual(
            self.ok_json("crew", "artifact", "--id", "c1", "--kind", "plan")["content"], "# overwritten plan\n"
        )

    def test_list_all_one_unknown_json_and_human(self) -> None:
        self.ok("crew", "own", "--id", "c1", "claim", "--agent", "wa", "--paths", "README.md", "src")
        self.ok("crew", "own", "--id", "c1", "claim", "--agent", "wb", "--paths", "docs")

        everyone = self.ok_json("crew", "own", "--id", "c1", "list")
        self.assertEqual(everyone["ownership"], {"wa": ["README.md", "src"], "wb": ["docs"]})

        one = self.ok_json("crew", "own", "--id", "c1", "list", "--agent", "wb")
        self.assertEqual(one["ownership"], {"wb": ["docs"]})

        unknown = self.ok_json("crew", "own", "--id", "c1", "list", "--agent", "nobody")
        self.assertEqual(unknown["ownership"], {})

        human = self.ok("crew", "own", "--id", "c1", "list").splitlines()
        self.assertEqual(human, ["wa", "  README.md", "  src", "wb", "  docs"])
        self.assertEqual(self.ok("crew", "own", "--id", "c1", "list", "--agent", "wb").splitlines(), ["wb", "  docs"])
        self.assertIn("no claims recorded for nobody", self.ok("crew", "own", "--id", "c1", "list", "--agent", "nobody"))

    def test_agent_optional_only_for_list(self) -> None:
        self.ok("crew", "own", "--id", "c1", "list")
        for op in ("claim", "check", "release"):
            rc, _, err = self.run_cli("crew", "own", "--id", "c1", op, "--paths", "src")
            self.assertEqual(rc, EXIT_USAGE, f"{op}: {err}")
            self.assertIn("--agent is required", err)

    def test_claim_release_check_human_output(self) -> None:
        out = self.ok("crew", "own", "--id", "c1", "claim", "--agent", "wa", "--paths", "README.md")
        self.assertEqual(out.splitlines(), ["wa claimed:", "  README.md"])
        out = self.ok("crew", "own", "--id", "c1", "check", "--agent", "wb", "--paths", "docs")
        self.assertEqual(out.splitlines(), ["wb can claim (no conflicts):", "  docs"])
        out = self.ok("crew", "own", "--id", "c1", "release", "--agent", "wa")
        self.assertEqual(out.splitlines(), ["wa released 1 claim(s):", "  README.md"])


class IntegrityCliTests(_CliCase):
    def setUp(self) -> None:
        super().setUp()
        self.ok("crew", "init", "--id", "c1", "--goal", "integrity surface", "--workdir", str(self.work))
        self.target = self.root / "shader-only"
        self.target.mkdir()
        (self.target / "blur.glsl").write_text("void main() {}\n", encoding="utf-8")

    def test_unscanned_only_target_warns_and_strict_fails(self) -> None:
        res = self.ok_json("crew", "integrity-check", "--id", "c1", "--target", str(self.target))
        self.assertTrue(res["ok"])
        self.assertEqual(res["unscanned"], {".glsl": 1})
        self.assertTrue(any(".glsl" in w for w in res["warnings"]))

        rc, out, _ = self.run_cli("--json", "crew", "integrity-check", "--id", "c1", "--target", str(self.target), "--strict")
        self.assertEqual(rc, 1)
        data = json.loads(out)
        self.assertFalse(data["ok"])
        self.assertTrue(data["strict"])
        self.assertIn("unscanned_source", [f["code"] for f in data["findings"]])

    def test_human_report_names_what_was_scanned(self) -> None:
        (self.target / "util.py").write_text("X = 1\n", encoding="utf-8")
        out = self.ok("crew", "integrity-check", "--id", "c1", "--target", str(self.target))
        self.assertIn("PASS", out)
        self.assertIn("Scanned: 1 file(s) (python 1,", out)
        self.assertIn("Not scanned: .glsl 1", out)
        self.assertIn("Evidence files:", out)
        self.assertIn("Warning:", out)
        self.assertIn("Findings: 0", out)

        rc, out, err = self.run_cli("crew", "integrity-check", "--id", "c1", "--target", str(self.target), "--strict")
        self.assertEqual(rc, 1)
        self.assertIn("FAIL", out)
        self.assertIn("Scanned: 1 file(s)", out)
        self.assertIn("[unscanned_source]", out)
        self.assertIn("Error:", err)

    def test_human_findings_carry_file_and_line(self) -> None:
        marker = "@unittest." + "skip"
        (self.target / "test_x.py").write_text(
            f"import unittest\n\n\nclass T(unittest.TestCase):\n    {marker}('x')\n    def test_a(self):\n        pass\n",
            encoding="utf-8",
        )
        rc, out, _ = self.run_cli("crew", "integrity-check", "--id", "c1", "--target", str(self.target))
        self.assertEqual(rc, 1)
        self.assertIn(f"{self.target / 'test_x.py'}:5 [unittest_skip]", out)


class BoardSizeCliTests(_CliCase):
    def size(self, *flags: str) -> dict:
        return self.ok_json("board", "size", "--files", "4", "--targets", "2", *flags)

    def test_workspace_rule(self) -> None:
        self.assertEqual(self.size()["workspace"], "inherit")
        self.assertEqual(self.size("--coupled")["workspace"], "share")
        locked = self.size("--locked")
        self.assertEqual(locked["workspace"], "share")
        self.assertIn("--locked", locked["rationale"])
        self.assertEqual(self.size("--readonly", "--locked")["workspace"], "inherit")

    def test_human_output_shows_workspace_and_rationale(self) -> None:
        out = self.ok("board", "size", "--files", "4", "--targets", "2", "--coupled")
        self.assertIn("Workspace: share", out)
        self.assertIn("Rationale:", out)
        self.assertIn("--coupled", out)

    def test_help_describes_locked(self) -> None:
        out = self.ok("board", "size", "--help")
        for word in ("--locked", "cargo", "bazel", "git", "hg"):
            self.assertIn(word, out)


class BoardActivityCliTests(_CliCase):
    def setUp(self) -> None:
        super().setUp()
        self.ok("board", "init", "--id", "b1", "--title", "Activity")

    def status_row(self, name: str) -> dict:
        rows = self.ok_json("board", "read", "--id", "b1", "--status")["members"]
        return next(r for r in rows if r["name"] == name)

    def test_owns_add_replace_clear_and_pool(self) -> None:
        self.ok("board", "add", "--id", "b1", "--name", "wa", "--brief", "slice a", "--owns", "src/a, README.md")
        self.assertEqual(self.status_row("wa")["owns"], ["src/a", "README.md"])

        self.ok("board", "state", "--id", "b1", "--name", "wa", "--owns", "src/b")
        self.assertEqual(self.status_row("wa")["owns"], ["src/b"])

        self.ok("board", "state", "--id", "b1", "--name", "wa", "--status", "waiting")
        self.assertEqual(self.status_row("wa")["owns"], ["src/b"], "--owns absent must not touch owns")

        self.ok("board", "state", "--id", "b1", "--name", "wa", "--owns", "")
        self.assertEqual(self.status_row("wa")["owns"], [])

        self.ok("board", "add", "--id", "b1", "--name", "pool", "--brief", "slices", "--tasks", "x,y", "--owns", "shared")
        self.assertEqual(self.status_row("pool-1")["owns"], ["shared"])
        self.assertEqual(self.status_row("pool-2")["owns"], ["shared"])

    def test_status_human_table_shows_owns_and_last_read(self) -> None:
        self.ok("board", "add", "--id", "b1", "--name", "wa", "--brief", "slice a", "--owns", "src/a")
        self.ok("board", "read", "--id", "b1", "--member", "wa")
        row = self.status_row("wa")
        out = self.ok("board", "read", "--id", "b1", "--status")
        self.assertIn("OWNS", out.splitlines()[1])
        self.assertIn("LAST READ", out.splitlines()[1])
        line = next(ln for ln in out.splitlines() if ln.startswith("wa "))
        self.assertIn("src/a", line)
        self.assertTrue(row["last_read_time"])
        self.assertIn(row["last_read_time"], line)

    def test_activity_json_fields_stall_and_member_filter(self) -> None:
        (self.work / "src").mkdir()
        (self.work / "src" / "a.py").write_text("x = 1\n", encoding="utf-8")
        self.ok("board", "add", "--id", "b1", "--name", "wa", "--brief", "slice a", "--owns", "src")
        self.ok("board", "add", "--id", "b1", "--name", "wb", "--brief", "slice b")

        res = self.ok_json("board", "activity", "--id", "b1", "--stall-minutes", "0")
        names = [m["name"] for m in res["members"]]
        self.assertEqual(set(names), {"coordinator", "wa", "wb"})
        self.assertEqual(res["stall_minutes"], 0)
        self.assertIn("wa", res["stalled"])
        self.assertIn("wb", res["stalled"])
        self.assertNotIn("coordinator", res["stalled"])
        wa = next(m for m in res["members"] if m["name"] == "wa")
        for key in (
            "state", "owns", "workspace_mode", "workspace", "last_read_time", "last_post_time",
            "last_file_change", "last_file_path", "file_scope", "last_activity_time", "idle_minutes",
            "suspected_stall",
        ):
            self.assertIn(key, wa)
        self.assertEqual(wa["file_scope"], "owned")
        self.assertEqual(Path(wa["last_file_path"]).resolve(), (self.work / "src" / "a.py").resolve())
        self.assertEqual(next(m for m in res["members"] if m["name"] == "wb")["file_scope"], "none")

        relaxed = self.ok_json("board", "activity", "--id", "b1")
        self.assertEqual(relaxed["stall_minutes"], 20)
        self.assertEqual(relaxed["stalled"], [])

        only = self.ok_json("board", "activity", "--id", "b1", "--member", "wb")
        self.assertEqual([m["name"] for m in only["members"]], ["wb"])

        rc, _, err = self.run_cli("board", "activity", "--id", "b1", "--member", "ghost")
        self.assertEqual(rc, EXIT_USAGE)
        self.assertIn("ghost", err)

    def test_activity_human_table(self) -> None:
        self.ok("board", "add", "--id", "b1", "--name", "wa", "--brief", "slice a", "--owns", "src")
        out = self.ok("board", "activity", "--id", "b1", "--stall-minutes", "0")
        lines = out.splitlines()
        header = lines[1]
        for col in ("MEMBER", "STATE", "SCOPE", "LAST READ", "LAST POST", "LAST FILE CHANGE", "IDLE MIN", "STALL"):
            self.assertIn(col, header)
        self.assertIn("idle since the latest board read, post or owned/workspace file change", lines[0])
        self.assertIn("floored at when the member was added or last entered working", lines[0])
        wa_line = next(ln for ln in lines if ln.startswith("wa "))
        self.assertIn("owned", wa_line)
        self.assertTrue(wa_line.rstrip().endswith("STALL"))
        coord_line = next(ln for ln in lines if ln.startswith("coordinator "))
        self.assertFalse(coord_line.rstrip().endswith("STALL"))
        detail = next(ln for ln in lines if ln.startswith("  wa: "))
        self.assertEqual(detail, "  wa: owns src; missing src")
        self.assertEqual(lines[-1], "Stalled: wa")

    def test_activity_inconclusive_and_missing_paths(self) -> None:
        src = self.work / "src"
        src.mkdir()
        for name in ("a.py", "b.py", "c.py"):
            (src / name).write_text("x = 1\n", encoding="utf-8")
        self.ok("board", "add", "--id", "b1", "--name", "wa", "--brief", "slice a", "--owns", "src,ghost")

        res = self.ok_json("board", "activity", "--id", "b1", "--stall-minutes", "0", "--max-files", "1")
        wa = next(m for m in res["members"] if m["name"] == "wa")
        self.assertTrue(wa["truncated"])
        self.assertTrue(wa["stall_inconclusive"])
        self.assertFalse(wa["suspected_stall"])
        self.assertEqual(wa["missing_paths"], ["ghost"])
        self.assertEqual(res["inconclusive"], ["wa"])
        self.assertNotIn("wa", res["stalled"])

        lines = self.ok("board", "activity", "--id", "b1", "--stall-minutes", "0", "--max-files", "1").splitlines()
        wa_line = next(ln for ln in lines if ln.startswith("wa "))
        self.assertTrue(wa_line.rstrip().endswith("?"))
        detail = next(ln for ln in lines if ln.startswith("  wa: "))
        self.assertIn("missing ghost", detail)
        self.assertIn("walk truncated", detail)
        self.assertTrue(lines[-1].startswith("Inconclusive: wa "), lines[-1])
        self.assertIn("Stalled: none", lines)

    def test_activity_rejects_non_finite_stall_minutes(self) -> None:
        for bad in ("nan", "inf", "-1"):
            rc, _, err = self.run_cli("board", "activity", "--id", "b1", "--stall-minutes", bad)
            self.assertEqual(rc, EXIT_USAGE, f"{bad}: {err}")

    def test_activity_help_says_what_counts(self) -> None:
        out = " ".join(self.ok("board", "activity", "--help").split())
        self.assertIn("a board read, a board post, or a file change in the member's owned paths", out)
        self.assertIn("share/branch workspace", out)
        self.assertIn("never from before the member was added or last entered working", out)
        self.assertNotIn("exactly", out)

    def test_activity_human_output_is_utf8_under_cp1252(self) -> None:
        owned = f"src{ARROW}ui"
        self.ok("board", "add", "--id", "b1", "--name", "wa", "--brief", "slice a", "--owns", owned)
        rc, out, err = self.run_cli("board", "activity", "--id", "b1", cp1252=True)
        self.assertEqual(rc, 0, err)
        self.assertIn(f"  wa: owns {owned}; missing {owned}", out.splitlines())


if __name__ == "__main__":
    unittest.main()
