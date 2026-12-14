"""Tests for `crew own`: claims keep their given spelling, case rules per platform, and `list`."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "scripts"
CREWCTL = SCRIPTS_DIR / "crewctl.py"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from crewlib import UsageError, ValidationError  # noqa: E402
from crewlib.crew import (  # noqa: E402
    init_crew,
    manage_ownership,
    normalize_owned_path,
    paths_overlap,
    same_owned_path,
    status_crew,
)

ON_WINDOWS = os.name == "nt"


class _TempCrew(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="crewctl-own-")
        self.addCleanup(self.tmp.cleanup)
        # Deliberately unresolved: on macOS the temp dir sits behind a symlink and on Windows it
        # may carry 8.3 short names, so absolute claims spelled through it test prefix matching.
        self.root = Path(self.tmp.name)
        self.state_dir = self.root / "state"
        self.workdir = self.root / "work"
        self.workdir.mkdir()
        self.resolved_workdir = self.workdir.resolve()

    def new_crew(self, crew_id: str = "own-t") -> str:
        init_crew(self.state_dir, goal="ownership tests", workdir=str(self.workdir), crew_id=crew_id)
        return crew_id

    def own(self, op: str, agent: str | None, *paths: str, ci: bool | None = None, crew_id: str = "own-t") -> dict:
        return manage_ownership(
            self.state_dir, crew_id=crew_id, op=op, agent=agent, paths=list(paths), case_insensitive=ci
        )

    def seed_ownership(self, ownership: dict[str, list[str]], crew_id: str = "own-t") -> None:
        state_file = self.state_dir / "crews" / crew_id / "state.json"
        state = json.loads(state_file.read_text(encoding="utf-8"))
        state["ownership"] = ownership
        state_file.write_text(json.dumps(state), encoding="utf-8")


class NormalizeOwnedPathTests(_TempCrew):
    def test_relative_spelling_is_kept_even_when_disk_case_differs(self) -> None:
        (self.workdir / "readme.md").write_text("x", encoding="utf-8")
        self.assertEqual(normalize_owned_path("README.md", self.resolved_workdir), "README.md")
        self.assertEqual(normalize_owned_path("readme.md", self.resolved_workdir), "readme.md")

    def test_dot_segments_collapse_and_dot_is_whole_workdir(self) -> None:
        wd = self.resolved_workdir
        self.assertEqual(normalize_owned_path("./src/../Docs/Guide.md", wd), "Docs/Guide.md")
        self.assertEqual(normalize_owned_path("Docs/./Sub/", wd), "Docs/Sub")
        self.assertEqual(normalize_owned_path(".", wd), ".")
        self.assertEqual(normalize_owned_path("src/..", wd), ".")

    def test_absolute_path_inside_workdir_becomes_relative_with_given_case(self) -> None:
        (self.workdir / "docs").mkdir()
        (self.workdir / "docs" / "guide.md").write_text("x", encoding="utf-8")
        for prefix in (self.workdir, self.resolved_workdir):
            with self.subTest(prefix=str(prefix)):
                self.assertEqual(
                    normalize_owned_path(str(prefix / "Docs" / "Guide.md"), self.resolved_workdir), "Docs/Guide.md"
                )
                self.assertEqual(normalize_owned_path(str(prefix), self.resolved_workdir), ".")

    def test_absolute_claim_through_a_directory_alias_keeps_given_tail(self) -> None:
        (self.workdir / "docs").mkdir()
        (self.workdir / "docs" / "guide.md").write_text("x", encoding="utf-8")
        alias = self.root / "alias"
        if ON_WINDOWS:
            import _winapi

            _winapi.CreateJunction(str(self.resolved_workdir), str(alias))
            self.addCleanup(os.rmdir, alias)
        else:
            os.symlink(self.resolved_workdir, alias, target_is_directory=True)
            self.addCleanup(os.unlink, alias)
        self.assertEqual(alias.resolve(), self.resolved_workdir)
        self.assertEqual(normalize_owned_path(str(alias / "Docs" / "Guide.md"), self.resolved_workdir), "Docs/Guide.md")
        self.assertEqual(normalize_owned_path(str(alias), self.resolved_workdir), ".")

    def test_path_outside_workdir_is_stored_resolved_absolute(self) -> None:
        outside = (self.root / "elsewhere.txt").resolve()
        self.assertEqual(normalize_owned_path("../elsewhere.txt", self.resolved_workdir), str(outside))
        self.assertEqual(normalize_owned_path(str(self.root / "elsewhere.txt"), self.resolved_workdir), str(outside))

    def test_backslash_separator_follows_platform(self) -> None:
        got = normalize_owned_path("src\\a.py", self.resolved_workdir)
        self.assertEqual(got, "src/a.py" if ON_WINDOWS else "src\\a.py")


class RootedAndContainingClaimTests(_TempCrew):
    def test_rooted_path_is_absolute_on_every_platform(self) -> None:
        wd = self.resolved_workdir
        expected = str((wd / "/README.md").resolve())
        got = normalize_owned_path("/README.md", wd)
        self.assertEqual(got, expected)
        self.assertTrue(Path(got).is_absolute())
        backslash = normalize_owned_path("\\README.md", wd)
        if ON_WINDOWS:
            # A root without a drive is anchored at the workdir's drive, as 0.15.0 did.
            self.assertEqual(got, str(Path(wd.anchor, "README.md").resolve()))
            self.assertEqual(backslash, expected)
        else:
            # A backslash is an ordinary filename character here, so this is a relative name.
            self.assertEqual(backslash, "\\README.md")

    def test_overlap_helper_anchors_relative_claims_at_workdir(self) -> None:
        wd = self.resolved_workdir
        parent = str(wd.parent)
        sibling = str(wd.parent / "sibling")
        for ci in (True, False):
            with self.subTest(case_insensitive=ci):
                self.assertTrue(paths_overlap(parent, "README.md", case_insensitive=ci, workdir=wd))
                self.assertTrue(paths_overlap("deep/x.py", parent, case_insensitive=ci, workdir=wd))
                self.assertTrue(paths_overlap(".", parent, case_insensitive=ci, workdir=wd))
                self.assertTrue(paths_overlap(str(wd / "src"), "src/a.py", case_insensitive=ci, workdir=wd))
                self.assertFalse(paths_overlap(sibling, "README.md", case_insensitive=ci, workdir=wd))
                self.assertFalse(paths_overlap(sibling, ".", case_insensitive=ci, workdir=wd))
                self.assertFalse(paths_overlap(parent, "README.md", case_insensitive=ci))
        self.assertTrue(paths_overlap(parent.swapcase(), "README.md", case_insensitive=True, workdir=wd))
        self.assertFalse(paths_overlap(parent.swapcase(), "README.md", case_insensitive=False, workdir=wd))

    def test_claim_containing_workdir_conflicts_both_directions(self) -> None:
        self.new_crew()
        self.own("claim", "worker-a", "README.md")
        with self.assertRaises(ValidationError) as ctx:
            self.own("claim", "worker-b", "..")
        self.assertEqual(ctx.exception.data["conflicts"][0]["owned_path"], "README.md")
        self.assertTrue(self.own("check", "worker-b", "../sibling")["ok"])
        self.own("release", "worker-a")

        parent_claim = self.own("claim", "worker-a", "..")
        self.assertEqual(parent_claim["paths"], [str(self.resolved_workdir.parent)])
        with self.assertRaises(ValidationError):
            self.own("claim", "worker-b", "README.md")
        with self.assertRaises(ValidationError):
            self.own("check", "worker-b", ".")
        self.own("release", "worker-a")

        # A rooted claim contains the workdir on every platform (on Windows via the drive root).
        self.own("claim", "worker-a", "/")
        with self.assertRaises(ValidationError):
            self.own("claim", "worker-b", "src/a.py")


class CaseRuleHelperTests(unittest.TestCase):
    def test_overlap_case_insensitive(self) -> None:
        self.assertTrue(paths_overlap("README.md", "readme.md", case_insensitive=True))
        self.assertTrue(paths_overlap("Src", "src/a.py", case_insensitive=True))
        self.assertTrue(paths_overlap("src/Lib/x.py", "SRC/lib", case_insensitive=True))
        self.assertFalse(paths_overlap("src/a.py", "src/b.py", case_insensitive=True))

    def test_overlap_case_sensitive(self) -> None:
        self.assertFalse(paths_overlap("README.md", "readme.md", case_insensitive=False))
        self.assertFalse(paths_overlap("Src", "src/a.py", case_insensitive=False))
        self.assertTrue(paths_overlap("src", "src/a.py", case_insensitive=False))
        self.assertTrue(paths_overlap("src/a.py", "src", case_insensitive=False))
        self.assertTrue(paths_overlap("README.md", "README.md", case_insensitive=False))

    def test_sibling_prefix_is_not_overlap(self) -> None:
        for ci in (True, False):
            with self.subTest(case_insensitive=ci):
                self.assertFalse(paths_overlap("src", "srcx/a.py", case_insensitive=ci))
                self.assertFalse(paths_overlap("lib/a", "lib/ab", case_insensitive=ci))

    def test_dot_overlaps_every_relative_claim_both_ways(self) -> None:
        for ci in (True, False):
            for other in (".", "src", "deep/nested/File.py", "README.md"):
                with self.subTest(case_insensitive=ci, other=other):
                    self.assertTrue(paths_overlap(".", other, case_insensitive=ci))
                    self.assertTrue(paths_overlap(other, ".", case_insensitive=ci))

    def test_relative_never_overlaps_absolute(self) -> None:
        absolute = str(Path(tempfile.gettempdir()).resolve() / "outside")
        for ci in (True, False):
            with self.subTest(case_insensitive=ci):
                self.assertFalse(paths_overlap(".", absolute, case_insensitive=ci))
                self.assertTrue(paths_overlap(absolute, absolute, case_insensitive=ci))

    def test_same_owned_path_both_rules(self) -> None:
        self.assertTrue(same_owned_path("README.md", "readme.md", case_insensitive=True))
        self.assertFalse(same_owned_path("README.md", "readme.md", case_insensitive=False))
        self.assertTrue(same_owned_path("docs/a.md", "docs/a.md", case_insensitive=False))
        self.assertFalse(same_owned_path("docs", "docs/a.md", case_insensitive=True))

    def test_default_rule_follows_os_name(self) -> None:
        self.assertEqual(paths_overlap("README.md", "readme.md"), ON_WINDOWS)
        self.assertEqual(same_owned_path("A/b", "a/B"), ON_WINDOWS)


class ManageOwnershipCaseTests(_TempCrew):
    def test_claim_records_given_spelling(self) -> None:
        self.new_crew()
        res = self.own("claim", "worker-a", "README.md", "Docs/Guide.md")
        self.assertEqual(res["paths"], ["README.md", "Docs/Guide.md"])
        self.assertEqual(status_crew(self.state_dir, crew_id="own-t")["crew"]["ownership"]["worker-a"], ["README.md", "Docs/Guide.md"])

    def test_conflict_and_dedupe_case_insensitive(self) -> None:
        self.new_crew()
        self.own("claim", "worker-a", "README.md", ci=True)
        with self.assertRaises(ValidationError) as ctx:
            self.own("claim", "worker-b", "readme.md", ci=True)
        self.assertEqual(ctx.exception.data["conflicts"][0]["owned_path"], "README.md")
        dup = self.own("claim", "worker-a", "readme.md", ci=True)
        self.assertEqual(dup["ownership"]["worker-a"], ["README.md"])
        rel = self.own("release", "worker-a", "Readme.MD", ci=True)
        self.assertEqual(rel["released"], ["README.md"])
        self.assertNotIn("worker-a", rel["ownership"])

    def test_no_conflict_and_no_dedupe_case_sensitive(self) -> None:
        self.new_crew()
        self.own("claim", "worker-a", "README.md", ci=False)
        ok = self.own("claim", "worker-b", "readme.md", ci=False)
        self.assertEqual(ok["ownership"]["worker-b"], ["readme.md"])
        both = self.own("claim", "worker-a", "Readme.md", ci=False)
        self.assertEqual(both["ownership"]["worker-a"], ["README.md", "Readme.md"])
        rel = self.own("release", "worker-a", "readme.md", ci=False)
        self.assertEqual(rel["released"], [])
        rel = self.own("release", "worker-a", "README.md", ci=False)
        self.assertEqual(rel["released"], ["README.md"])
        self.assertEqual(rel["ownership"]["worker-a"], ["Readme.md"])

    def test_legacy_lowercased_claims_keep_working(self) -> None:
        self.new_crew()
        self.seed_ownership({"legacy": ["readme.md", "src/lib"]})
        with self.assertRaises(ValidationError):
            self.own("claim", "worker-b", "README.md", ci=True)
        with self.assertRaises(ValidationError):
            self.own("check", "worker-b", "Src/Lib/Core.py", ci=True)
        self.assertTrue(self.own("check", "worker-b", "README.md", ci=False)["ok"])
        rel = self.own("release", "legacy", "README.md", ci=True)
        self.assertEqual(rel["released"], ["readme.md"])
        self.assertEqual(rel["ownership"]["legacy"], ["src/lib"])

    def test_whole_workdir_claim_conflicts_with_everything(self) -> None:
        self.new_crew()
        self.own("claim", "worker-a", ".")
        with self.assertRaises(ValidationError):
            self.own("claim", "worker-b", "deep/x.py")
        self.own("release", "worker-a")
        self.own("claim", "worker-a", "src")
        with self.assertRaises(ValidationError):
            self.own("claim", "worker-b", str(self.workdir))

    def test_absolute_claim_inside_workdir_is_recorded_relative(self) -> None:
        self.new_crew()
        res = self.own("claim", "worker-a", str(self.workdir / "Pkg" / "Mod.py"))
        self.assertEqual(res["ownership"]["worker-a"], ["Pkg/Mod.py"])


class ManageOwnershipListTests(_TempCrew):
    def test_list_all_filtered_and_unknown(self) -> None:
        self.new_crew()
        self.own("claim", "worker-a", "README.md", "src")
        self.own("claim", "worker-b", "Docs")
        state_file = self.state_dir / "crews" / "own-t" / "state.json"
        before = state_file.read_bytes()

        everything = self.own("list", None)
        self.assertEqual(
            everything,
            {"ok": True, "op": "list", "agent": None, "ownership": {"worker-a": ["README.md", "src"], "worker-b": ["Docs"]}},
        )
        one = self.own("list", "worker-b")
        self.assertEqual(one, {"ok": True, "op": "list", "agent": "worker-b", "ownership": {"worker-b": ["Docs"]}})
        unknown = self.own("list", "nobody")
        self.assertEqual(unknown, {"ok": True, "op": "list", "agent": "nobody", "ownership": {}})
        self.assertEqual(state_file.read_bytes(), before, "list must not rewrite state")

        everything["ownership"]["worker-a"].append("mutated")
        self.assertEqual(self.own("list", "worker-a")["ownership"]["worker-a"], ["README.md", "src"])

    def test_usage_errors(self) -> None:
        self.new_crew()
        with self.assertRaises(UsageError):
            self.own("list", None, "src")
        for op in ("claim", "release", "check"):
            with self.subTest(op=op), self.assertRaises(UsageError):
                self.own(op, None, "src")
        with self.assertRaises(UsageError):
            self.own("audit", "worker-a", "src")
        with self.assertRaises(UsageError):
            self.own("list", "../bad")


class CrewOwnCliTests(_TempCrew):
    def run_json(self, *args: str, expected_rc: int = 0) -> dict:
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        res = subprocess.run(
            [sys.executable, "-B", str(CREWCTL), "--state-dir", str(self.state_dir), "--json", *args],
            cwd=str(self.root),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=60,
        )
        self.assertEqual(res.returncode, expected_rc, f"cmd={args}\nstdout={res.stdout}\nstderr={res.stderr}")
        return json.loads(res.stdout)

    def test_readme_case_end_to_end_per_platform(self) -> None:
        self.run_json("crew", "init", "--id", "cli-own", "--goal", "own cli", "--workdir", str(self.workdir))
        claimed = self.run_json("crew", "own", "--id", "cli-own", "claim", "--agent", "worker-a", "--paths", "README.md")
        self.assertEqual(claimed["ownership"]["worker-a"], ["README.md"])

        if ON_WINDOWS:
            clash = self.run_json(
                "crew", "own", "--id", "cli-own", "claim", "--agent", "worker-b", "--paths", "readme.md", expected_rc=1
            )
            self.assertFalse(clash["ok"])
            self.assertEqual(clash["conflicts"][0]["owned_path"], "README.md")
        else:
            ok = self.run_json("crew", "own", "--id", "cli-own", "claim", "--agent", "worker-b", "--paths", "readme.md")
            self.assertEqual(ok["ownership"]["worker-b"], ["readme.md"])

        nested = self.run_json(
            "crew", "own", "--id", "cli-own", "claim", "--agent", "worker-c", "--paths", str(self.workdir / "Lib" / "Core.py")
        )
        self.assertEqual(nested["ownership"]["worker-c"], ["Lib/Core.py"])
        status = self.run_json("crew", "status", "--id", "cli-own")
        self.assertEqual(status["crew"]["ownership"]["worker-a"], ["README.md"])


if __name__ == "__main__":
    unittest.main()
