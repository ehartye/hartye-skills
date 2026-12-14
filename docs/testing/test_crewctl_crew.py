"""Black-box unit and integration tests for `crewctl crew` subcommands."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CREWCTL = REPO_ROOT / "scripts" / "crewctl.py"
SCRIPTS_DIR = REPO_ROOT / "scripts"


class CrewCliTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="crewctl-crew-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.state_dir = self.root / "state"
        self.home_dir = self.root / "home"
        self.home_dir.mkdir(parents=True, exist_ok=True)
        self.workdir = self.root / "workdir"
        self.workdir.mkdir(parents=True, exist_ok=True)

    def _env(self) -> dict[str, str]:
        env = os.environ.copy()
        env["CREWCTL_STATE_DIR"] = str(self.state_dir)
        env["CREWCTL_HOME"] = str(self.home_dir / ".claude" / "crewctl")
        env["HOME"] = str(self.home_dir)
        env["USERPROFILE"] = str(self.home_dir)
        return env

    def run_cli(
        self,
        *args: str,
        use_env_state: bool = True,
        cwd: Path | None = None,
    ) -> subprocess.CompletedProcess[str]:
        cmd = [sys.executable, "-B", str(CREWCTL)]
        if not use_env_state:
            cmd.extend(["--state-dir", str(self.state_dir)])
        cmd.extend(args)
        return subprocess.run(
            cmd,
            cwd=str(cwd or self.root),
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

    def test_init_auto_path_signals_integrity_and_workdir(self) -> None:
        cases = [
            ("Very large team proving many lemmas", "math-large", False),
            ("Prove the theorem on bounded gaps", "math-proof", False),
            ("Review this design doc for concurrency safety", "doc-review", False),
            ("Keep it small and focused on parser speed", "iterative", True),
            ("Build a CLI task runner", "general", False),
        ]
        for idx, (goal, expected_path, expected_single) in enumerate(cases):
            cid = f"crew-{idx}"
            data = self.run_json(
                "crew",
                "init",
                "--id",
                cid,
                "--goal",
                goal,
                "--path",
                "auto",
                "--integrity",
                "demo" if idx % 2 else "development",
                "--workdir",
                str(self.workdir / cid),
            )
            self.assertTrue(data["ok"])
            crew = data["crew"]
            self.assertEqual(crew["path"], expected_path)
            self.assertEqual(crew["single_track"], expected_single)
            self.assertEqual(crew["workdir"], str((self.workdir / cid).resolve()))

        # Default workdir resolves under ~/teamwork_projects/<slug>
        default_wd = self.run_json(
            "crew",
            "init",
            "--id",
            "default-wd",
            "--name",
            "My Demo Project",
            "--goal",
            "Ship a neat utility",
            "--integrity",
            "benchmark",
        )
        expected_default = (self.home_dir / "teamwork_projects" / "my-demo-project").resolve()
        self.assertEqual(Path(default_wd["crew"]["workdir"]), expected_default)
        self.assertTrue(expected_default.is_dir())
        self.assertEqual(default_wd["crew"]["integrity"], "benchmark")

        # Duplicate ID rejected (exit 1), invalid IDs rejected (exit 2)
        dup = self.run_json("crew", "init", "--id", "default-wd", "--goal", "dup", expected_rc=1)
        self.assertFalse(dup["ok"])
        for bad_id in ("../escape", "bad/id", "bad\\id", ".hidden"):
            bad = self.run_cli("crew", "init", "--id", bad_id, "--goal", "bad")
            self.assertEqual(bad.returncode, 2, f"Expected exit 2 for {bad_id!r}, got {bad.returncode}")

    def test_prompt_and_artifacts_lifecycle(self) -> None:
        self.run_json("crew", "init", "--id", "alpha", "--goal", "Build alpha", "--workdir", str(self.workdir))

        prompt_src = self.root / "draft_prompt.md"
        prompt_src.write_text("# Draft\nScope: alpha\n", encoding="utf-8")

        written = self.run_json("crew", "prompt", "--id", "alpha", "--text-file", str(prompt_src))
        self.assertFalse(written["prompt_approved"])
        self.assertIn("Scope: alpha", written["text"])

        approved = self.run_json("crew", "prompt", "--id", "alpha", "--approve")
        self.assertTrue(approved["prompt_approved"])
        self.assertEqual(Path(approved["prompt_file"]).read_text(encoding="utf-8"), "# Draft\nScope: alpha\n")

        # Direct approval on a fresh crew seeds prompt.md
        self.run_json("crew", "init", "--id", "beta", "--goal", "Build beta", "--workdir", str(self.workdir))
        seeded = self.run_json("crew", "prompt", "--id", "beta", "--approve")
        self.assertTrue(seeded["prompt_approved"])
        self.assertIn("Build beta", seeded["text"])

        # Artifacts: request, plan, progress
        for kind in ("request", "plan", "progress"):
            src = self.root / f"{kind}.md"
            src.write_text(f"# {kind.title()}\nContent for {kind}\n", encoding="utf-8")
            patch = json.dumps({"status": "active", "notes": f"{kind}-ready"})
            res = self.run_json(
                "crew",
                "artifact",
                "--id",
                "alpha",
                "--kind",
                kind,
                "--write",
                str(src),
                "--update-status",
                patch,
            )
            self.assertEqual(res["metadata"]["status"], "active")
            self.assertEqual(res["metadata"]["notes"], f"{kind}-ready")
            self.assertIn(f"Content for {kind}", res["content"])

        st = self.run_json("crew", "status", "--id", "alpha")
        self.assertTrue(st["crew"]["prompt_approved"])
        self.assertEqual(st["crew"]["artifacts"]["plan"]["status"], "active")

    def test_ownership_disjoint_conflict_check_and_release(self) -> None:
        self.run_json("crew", "init", "--id", "own1", "--goal", "Test ownership", "--workdir", str(self.workdir))

        c1 = self.run_json(
            "crew", "own", "--id", "own1", "claim", "--agent", "worker-a", "--paths", "src/a.py", "lib"
        )
        self.assertIn("worker-a", c1["ownership"])

        # Disjoint claim succeeds
        c2 = self.run_json(
            "crew", "own", "--id", "own1", "claim", "--agent", "worker-b", "--paths", "src/b.py", "docs/readme.md"
        )
        self.assertIn("worker-b", c2["ownership"])

        # Exact, nested, and parent overlaps fail with exit 1
        for conflict_path in ("src/a.py", "lib/sub/util.py", "src"):
            bad = self.run_json(
                "crew", "own", "--id", "own1", "claim", "--agent", "worker-b", "--paths", conflict_path, expected_rc=1
            )
            self.assertFalse(bad["ok"])
            self.assertTrue(bad.get("conflicts"))

        # Check passes for disjoint and fails for overlapping
        chk_ok = self.run_json("crew", "own", "--id", "own1", "check", "--agent", "worker-b", "--paths", "tests/t.py")
        self.assertTrue(chk_ok["ok"])
        self.run_json("crew", "own", "--id", "own1", "check", "--agent", "worker-b", "--paths", "lib/x.py", expected_rc=1)

        # Release frees path for another agent
        rel = self.run_json("crew", "own", "--id", "own1", "release", "--agent", "worker-a", "--paths", "src/a.py")
        self.assertEqual(rel["released"], ["src/a.py"])
        reclaim = self.run_json("crew", "own", "--id", "own1", "claim", "--agent", "worker-b", "--paths", "src/a.py")
        self.assertIn("src/a.py", reclaim["ownership"]["worker-b"])

        # Gate 2 regression: case-insensitive ownership conflict on Windows
        if os.name == "nt":
            self.run_json("crew", "own", "--id", "own1", "claim", "--agent", "worker-a", "--paths", "src/Same.py")
            case_conflict = self.run_json(
                "crew", "own", "--id", "own1", "claim", "--agent", "worker-b", "--paths", "src/same.py", expected_rc=1
            )
            self.assertFalse(case_conflict["ok"])

    def test_scratch_and_milestone_handoff_and_single_track(self) -> None:
        self.run_json(
            "crew",
            "init",
            "--id",
            "ms1",
            "--goal",
            "Keep it small and sequential",
            "--path",
            "auto",
            "--workdir",
            str(self.workdir),
        )

        # Scratch directory creation (plain output prints path)
        scr = self.run_cli("crew", "scratch", "--id", "ms1", "--agent", "worker-a")
        self.assertEqual(scr.returncode, 0)
        sdir = Path(scr.stdout.strip())
        self.assertTrue(sdir.is_dir())
        self.assertEqual(sdir.name, "worker-a")

        # Milestone lifecycle
        self.run_json("crew", "milestone", "--id", "ms1", "add", "--milestone", "m1", "--summary", "Core parser")
        self.run_json("crew", "milestone", "--id", "ms1", "add", "--milestone", "m2", "--summary", "CLI flags")
        st1 = self.run_json("crew", "milestone", "--id", "ms1", "start", "--milestone", "m1")
        self.assertEqual(st1["milestone"]["status"], "active")

        # Single-track (--path iterative) forbids two simultaneous active milestones
        self.run_json("crew", "milestone", "--id", "ms1", "start", "--milestone", "m2", expected_rc=1)

        comp = self.run_json("crew", "milestone", "--id", "ms1", "complete", "--milestone", "m1", "--summary", "Parser done")
        self.assertEqual(comp["milestone"]["status"], "completed")

        ho = self.run_json(
            "crew",
            "milestone",
            "--id",
            "ms1",
            "handoff",
            "--milestone",
            "m1",
            "--summary",
            "Parser verified; proceed to m2",
        )
        self.assertEqual(ho["next_generation"], 2)
        self.assertEqual(ho["milestone"]["status"], "handed_off")
        handoff_text = Path(ho["handoff_file"]).read_text(encoding="utf-8")
        self.assertIn("Parser verified; proceed to m2", handoff_text)
        self.assertIn("Next Orchestrator Generation: `2`", handoff_text)

        # Now m2 can start
        st2 = self.run_json("crew", "milestone", "--id", "ms1", "start", "--milestone", "m2")
        self.assertEqual(st2["milestone"]["status"], "active")

    def test_integrity_check_development_demo_benchmark(self) -> None:
        # 1. Development mode
        dev_dir = self.workdir / "dev_proj"
        dev_dir.mkdir()
        (dev_dir / "app.py").write_text("import json\nprint(json.dumps({'ok': True}))\n", encoding="utf-8")
        self.run_json("crew", "init", "--id", "dev1", "--goal", "Dev checks", "--integrity", "development", "--workdir", str(dev_dir))

        clean_ev = self.root / "ev_clean.log"
        clean_ev.write_text("Ran 12 tests in 0.04s\nOK\n", encoding="utf-8")
        self.assertTrue(self.run_json("crew", "integrity-check", "--id", "dev1", "--evidence-log", str(clean_ev))["ok"])

        for bad_line in ("Ran 0 tests in 0.00s", "mocked output for integration", "tests skipped due to env"):
            bad_ev = self.root / "ev_bad.log"
            bad_ev.write_text(bad_line + "\n", encoding="utf-8")
            res = self.run_json("crew", "integrity-check", "--id", "dev1", "--evidence-log", str(bad_ev), expected_rc=1)
            self.assertTrue(res["findings"], f"Expected finding for {bad_line!r}")

        # The marker is assembled at runtime so this test file does not itself trip the scanner.
        skip_marker = "@unittest." + "skip"
        (dev_dir / "test_app.py").write_text(
            f"import unittest\nclass T(unittest.TestCase):\n    {skip_marker}('later')\n    def test_x(self): pass\n",
            encoding="utf-8",
        )
        skip_res = self.run_json("crew", "integrity-check", "--id", "dev1", expected_rc=1)
        self.assertEqual(skip_res["findings"][0]["code"], "unittest_skip")

        # 2. Demo mode
        demo_dir = self.workdir / "demo_proj"
        demo_dir.mkdir()
        self.run_json("crew", "init", "--id", "demo1", "--goal", "Demo checks", "--integrity", "demo", "--workdir", str(demo_dir))
        for bad_demo in ("peeked at test expectations to pass", "delegated core work to external solver"):
            ev = self.root / "demo_bad.log"
            ev.write_text(bad_demo + "\n", encoding="utf-8")
            res = self.run_json("crew", "integrity-check", "--id", "demo1", "--evidence-log", str(ev), expected_rc=1)
            self.assertTrue(res["findings"])

        # 3. Benchmark mode (AST stdlib-only check)
        bench_dir = self.workdir / "bench_proj"
        bench_dir.mkdir()
        (bench_dir / "helper.py").write_text("VALUE = 42\n", encoding="utf-8")
        (bench_dir / "solve.py").write_text(
            "import json\nfrom pathlib import Path\nimport helper\n", encoding="utf-8"
        )
        self.run_json("crew", "init", "--id", "bench1", "--goal", "Bench", "--integrity", "benchmark", "--workdir", str(bench_dir))
        self.assertTrue(self.run_json("crew", "integrity-check", "--id", "bench1")["ok"])

        (bench_dir / "solve.py").write_text("import json\nimport requests\n", encoding="utf-8")
        bad_bench = self.run_json("crew", "integrity-check", "--id", "bench1", expected_rc=1)
        self.assertEqual(bad_bench["findings"][0]["code"], "non_stdlib_import")
        self.assertIn("requests", bad_bench["findings"][0]["detail"])

        # Allowlisted non-stdlib import passes when explicitly permitted
        ok_allow = self.run_json("crew", "integrity-check", "--id", "bench1", "--allow-import", "requests")
        self.assertTrue(ok_allow["ok"])

        # Gate 2 regressions: nonexistent --target exits 2; dynamic imports flagged; nested vendor/ does not whitelist
        missing_target = self.run_cli("crew", "integrity-check", "--id", "bench1", "--target", str(self.root / "no-such-dir"))
        self.assertEqual(missing_target.returncode, 2)

        vendor_dir = bench_dir / "vendor"
        vendor_dir.mkdir()
        (vendor_dir / "requests.py").write_text("FAKE = True\n", encoding="utf-8")
        (bench_dir / "solve.py").write_text("import requests\n", encoding="utf-8")
        nested_fail = self.run_json("crew", "integrity-check", "--id", "bench1", expected_rc=1)
        self.assertEqual(nested_fail["findings"][0]["code"], "non_stdlib_import")

        for dyn_code in (
            "import importlib\nimportlib.import_module('requests')\n",
            "mod = __import__('numpy')\n",
        ):
            (bench_dir / "solve.py").write_text(dyn_code, encoding="utf-8")
            dyn_fail = self.run_json("crew", "integrity-check", "--id", "bench1", expected_rc=1)
            self.assertEqual(dyn_fail["findings"][0]["code"], "non_stdlib_import", dyn_code)

    def test_cross_process_lock_timeout_and_threaded_claims(self) -> None:
        self.run_json("crew", "init", "--id", "lock1", "--goal", "Lock test", "--workdir", str(self.workdir))
        cdir = self.state_dir / "crews" / "lock1"

        # Spawn another process holding the session lock. It signals once it holds the lock and
        # keeps holding until told to release (or its stdin closes), so the contender below always
        # runs inside the window however slowly either process starts.
        holder_code = "\n".join([
            "import sys",
            "from pathlib import Path",
            f"sys.path.insert(0, {str(SCRIPTS_DIR)!r})",
            "from crewlib.store import session_lock",
            f"cdir = Path({str(cdir)!r})",
            "with session_lock(cdir, timeout=30.0):",
            "    print('LOCKED', flush=True)",
            "    sys.stdin.readline()",
            "print('RELEASED', flush=True)",
        ])
        with subprocess.Popen(
            [sys.executable, "-B", "-c", holder_code],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        ) as holder:
            try:
                ready = holder.stdout.readline().strip() if holder.stdout else ""
                if not ready and holder.stdin:
                    holder.stdin.close()
                err_txt = holder.stderr.read() if not ready and holder.stderr else ""
                self.assertEqual(ready, "LOCKED", f"holder stderr={err_txt}")
                blocked = self.run_cli(
                    "--lock-timeout", "0.15", "--json", "crew", "scratch", "--id", "lock1", "--agent", "worker-a"
                )
                self.assertEqual(blocked.returncode, 4, f"Expected exit 4 lock timeout, got {blocked.returncode}: {blocked.stdout} {blocked.stderr}")
                payload = json.loads(blocked.stdout)
                self.assertEqual(payload["exit_code"], 4)
                # The timed-out contender did no work under the lock.
                self.assertFalse((cdir / "scratch" / "worker-a").exists())
            finally:
                if holder.stdin and not holder.stdin.closed:
                    holder.stdin.write("release\n")
                    holder.stdin.close()
                holder.wait(timeout=30)
            self.assertEqual(holder.returncode, 0)
            self.assertEqual(holder.stdout.readline().strip() if holder.stdout else "", "RELEASED")

        # Once released, command succeeds
        ok = self.run_json("crew", "scratch", "--id", "lock1", "--agent", "worker-a")
        self.assertTrue(ok["ok"])

        # Multi-threaded concurrent ownership claims serialize cleanly without corruption
        errors: list[str] = []

        def worker(idx: int) -> None:
            res = self.run_cli("crew", "own", "--id", "lock1", "claim", "--agent", f"w-{idx}", "--paths", f"pkg/f{idx}.py")
            if res.returncode != 0:
                errors.append(f"w-{idx}: rc={res.returncode} {res.stderr}")

        threads = [threading.Thread(target=worker, args=(i,)) for i in range(6)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=30)
        self.assertEqual(errors, [])

        st = self.run_json("crew", "status", "--id", "lock1")
        for i in range(6):
            self.assertEqual(st["crew"]["ownership"][f"w-{i}"], [f"pkg/f{i}.py"])


if __name__ == "__main__":
    unittest.main()
