"""Black-box unit and integration tests for `crewctl agents` sync/verify/remove and `agent_hooks.py`."""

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

EXPECTED_AGENTS = {
    "cat-monitor",
    "cat-narrator",
    "cat-verifier",
    "cat-worker",
    "crew-auditor",
    "crew-challenger",
    "crew-critic",
    "crew-explorer",
    "crew-orchestrator",
    "crew-sentinel",
    "crew-success-auditor",
    "crew-worker",
}

# Reads [[role, payload], ...] as UTF-8 JSON on stdin; argv[1] is the synced `_crew_hooks` dir.
# Calls the synced agent_hooks.main(["--role", role]) once per case with that case's payload as
# stdin, and captures the exit code, stdout and stderr a hook process would return.
_ONE_PROCESS_DRIVER = r"""
import io, json, sys
sys.path.insert(0, sys.argv[1])
import agent_hooks
import crewlib.store
cases = json.loads(sys.stdin.buffer.read().decode("utf-8"))
real_stdout, real_stderr = sys.stdout, sys.stderr
results = []
for role, payload in cases:
    sys.stdin, sys.stdout, sys.stderr = io.StringIO(json.dumps(payload)), io.StringIO(), io.StringIO()
    rc = agent_hooks.main(["--role", role])
    results.append({"returncode": rc, "stdout": sys.stdout.getvalue(), "stderr": sys.stderr.getvalue()})
sys.stdout, sys.stderr = real_stdout, real_stderr
print(json.dumps({"module": agent_hooks.__file__, "store": crewlib.store.__file__, "results": results}))
"""


class AgentsSyncAndHooksTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="crewctl-sync-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.project_dir = self.root / "proj"
        self.project_dir.mkdir(parents=True, exist_ok=True)
        self.home_dir = self.root / "home"
        self.home_dir.mkdir(parents=True, exist_ok=True)
        self.state_dir = self.root / "state"
        self.crewctl_home = self.home_dir / ".claude" / "crewctl"

    def _env(self) -> dict[str, str]:
        env = os.environ.copy()
        env["CREWCTL_STATE_DIR"] = str(self.state_dir)
        env["CREWCTL_HOME"] = str(self.crewctl_home)
        env["HOME"] = str(self.home_dir)
        env["USERPROFILE"] = str(self.home_dir)
        return env

    def run_cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-B", str(CREWCTL), *args],
            cwd=str(self.project_dir),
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

    def test_agents_list_plugin_scope_all_12(self) -> None:
        data = self.run_json("agents", "list", "--scope", "plugin")
        self.assertTrue(data["ok"])
        names = {a["name"] for a in data["agents"]}
        self.assertEqual(names, EXPECTED_AGENTS)

    def test_sync_project_and_user_dry_run_verify_and_remove(self) -> None:
        # Dry-run creates no files
        dry = self.run_json("agents", "sync", "--scope", "project", "--project-dir", str(self.project_dir), "--dry-run")
        self.assertTrue(dry["dry_run"])
        self.assertEqual(dry["agents_count"], 12)
        self.assertFalse((self.project_dir / ".claude" / "agents").exists())

        # Unrelated user agent file must be preserved across sync + remove
        agents_dir = self.project_dir / ".claude" / "agents"
        agents_dir.mkdir(parents=True, exist_ok=True)
        unrelated = agents_dir / "custom-user-agent.md"
        unrelated.write_text("---\nname: custom-user-agent\n---\nKeep me\n", encoding="utf-8")

        synced = self.run_json("agents", "sync", "--scope", "project", "--project-dir", str(self.project_dir))
        self.assertTrue(synced["ok"])
        self.assertEqual(len(synced["synced_agents"]), 12)
        self.assertTrue((agents_dir / "_crew_hooks" / "agent_hooks.py").is_file())
        self.assertTrue((agents_dir / "_crew_hooks" / "crewctl.py").is_file())

        manifest_path = agents_dir / ".crew-sync-manifest.json"
        self.assertTrue(manifest_path.is_file())
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(set(manifest["agents"].keys()), {f"{n}.md" for n in EXPECTED_AGENTS})

        # Verify zero remaining placeholders and quoted sys.executable substitution
        quoted_exe = f'"{sys.executable}"'
        for name in EXPECTED_AGENTS:
            rendered = (agents_dir / f"{name}.md").read_text(encoding="utf-8")
            self.assertNotIn("__CREW_HOOK_RUNNER__", rendered)
            self.assertNotIn("__CREWCTL_CMD__", rendered)
            self.assertIn(quoted_exe, rendered)

        # Clean verify passes
        ver_ok = self.run_json("agents", "verify", "--scope", "project", "--project-dir", str(self.project_dir))
        self.assertTrue(ver_ok["ok"])
        self.assertEqual(ver_ok["verified_agents"], 12)

        # Modified agent file fails verify (exit 1)
        target_agent = agents_dir / "crew-explorer.md"
        orig_agent = target_agent.read_bytes()
        target_agent.write_text("# drifted\n", encoding="utf-8")
        ver_drift = self.run_json("agents", "verify", "--scope", "project", "--project-dir", str(self.project_dir), expected_rc=1)
        self.assertEqual(ver_drift["issues"][0]["kind"], "drifted_agent")

        # Missing agent file fails verify (exit 1)
        target_agent.unlink()
        ver_miss = self.run_json("agents", "verify", "--scope", "project", "--project-dir", str(self.project_dir), expected_rc=1)
        self.assertEqual(ver_miss["issues"][0]["kind"], "missing_agent")
        target_agent.write_bytes(orig_agent)

        # Modified and missing hook file fails verify (exit 1)
        hook_file = agents_dir / "_crew_hooks" / "agent_hooks.py"
        orig_hook = hook_file.read_bytes()
        hook_file.write_text("# tampered\n", encoding="utf-8")
        ver_hdrift = self.run_json("agents", "verify", "--scope", "project", "--project-dir", str(self.project_dir), expected_rc=1)
        self.assertEqual(ver_hdrift["issues"][0]["kind"], "drifted_hook")

        hook_file.unlink()
        ver_hmiss = self.run_json("agents", "verify", "--scope", "project", "--project-dir", str(self.project_dir), expected_rc=1)
        self.assertEqual(ver_hmiss["issues"][0]["kind"], "missing_hook")
        hook_file.write_bytes(orig_hook)

        # List project scope shows managed vs unmanaged
        listed = self.run_json("agents", "list", "--scope", "project", "--project-dir", str(self.project_dir))
        by_name = {a["name"]: a for a in listed["agents"]}
        self.assertTrue(by_name["crew-explorer"]["managed"])
        self.assertFalse(by_name["custom-user-agent"]["managed"])

        # Remove cleans only manifest-tracked files and preserves custom-user-agent.md
        removed = self.run_json("agents", "remove", "--scope", "project", "--project-dir", str(self.project_dir))
        self.assertTrue(removed["ok"])
        self.assertTrue(removed["removed_hooks"])
        self.assertFalse((agents_dir / "_crew_hooks").exists())
        self.assertFalse(manifest_path.exists())
        self.assertFalse((agents_dir / "crew-explorer.md").exists())
        self.assertTrue(unrelated.is_file())

        # User scope with custom --home-dir
        user_sync = self.run_json("agents", "sync", "--scope", "user", "--home-dir", str(self.home_dir))
        self.assertTrue(user_sync["ok"])
        self.assertTrue((self.home_dir / ".claude" / "agents" / ".crew-sync-manifest.json").is_file())
        self.assertTrue(self.run_json("agents", "verify", "--scope", "user", "--home-dir", str(self.home_dir))["ok"])

    def _run_hook(self, hook_script: Path, role: str, payload: dict) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-B", str(hook_script), "--role", role],
            input=json.dumps(payload),
            cwd=str(self.project_dir),
            env=self._env(),
            capture_output=True,
            text=True,
            timeout=20,
        )

    def _run_hooks_in_one_process(
        self, hook_script: Path, cases: list[tuple[str, dict, str, str]]
    ) -> list[subprocess.CompletedProcess[str]]:
        """Run every case through the synced hook script's own `main()` in ONE interpreter.

        The interpreter imports the synced `_crew_hooks/agent_hooks.py` (and with it the synced
        `_crew_hooks/crewlib`) with the hook's environment, and feeds each payload on a fresh
        stdin, so a case sees what a hook process sees minus the interpreter start-up.
        """
        res = subprocess.run(
            [sys.executable, "-B", "-c", _ONE_PROCESS_DRIVER, str(hook_script.parent)],
            input=json.dumps([[role, payload] for role, payload, _, _ in cases]),
            cwd=str(self.project_dir),
            env=self._env(),
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=60,
        )
        self.assertEqual(res.returncode, 0, f"driver failed\nstdout={res.stdout}\nstderr={res.stderr}")
        data = json.loads(res.stdout)
        # The code under test is the synced copy, not the repository's scripts/.
        self.assertEqual(Path(data["module"]).resolve(), hook_script.resolve())
        self.assertTrue(
            Path(data["store"]).resolve().is_relative_to(hook_script.parent.resolve()),
            f"crewlib.store loaded from {data['store']}",
        )
        return [
            subprocess.CompletedProcess(["agent_hooks.main", "--role", role], r["returncode"], r["stdout"], r["stderr"])
            for (role, _, _, _), r in zip(cases, data["results"], strict=True)
        ]

    def _assert_denied(self, res: subprocess.CompletedProcess[str], ctx: str) -> None:
        self.assertEqual(res.returncode, 2, f"{ctx}: expected exit 2, got {res.returncode}\nstdout={res.stdout}\nstderr={res.stderr}")
        out = json.loads(res.stdout)
        hook_out = out["hookSpecificOutput"]
        self.assertEqual(hook_out["hookEventName"], "PreToolUse")
        self.assertEqual(hook_out["permissionDecision"], "deny")
        self.assertTrue(hook_out.get("permissionDecisionReason"))

    def test_agent_hooks_pretooluse_contracts(self) -> None:
        self.run_json("agents", "sync", "--scope", "project", "--project-dir", str(self.project_dir))
        hook_script = self.project_dir / ".claude" / "agents" / "_crew_hooks" / "agent_hooks.py"
        ctl_path = self.project_dir / ".claude" / "agents" / "_crew_hooks" / "crewctl.py"
        cwd_str = str(self.project_dir)

        # (role, payload, "allow" | "deny", context): the full case matrix, in one table.
        cases: list[tuple[str, dict, str, str]] = []

        def bash_payload(command: str) -> dict:
            return {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": cwd_str}

        def write_payload(tool: str, path: str) -> dict:
            return {"tool_name": tool, "tool_input": {"file_path": path}, "cwd": cwd_str}

        def bash(role: str, command: str, verdict: str, ctx: str) -> None:
            cases.append((role, bash_payload(command), verdict, ctx))

        def write(role: str, tool: str, path: str, verdict: str, ctx: str) -> None:
            cases.append((role, write_payload(tool, path), verdict, ctx))

        board_read = f'"{sys.executable}" -B "{ctl_path}" board read --id b1'

        # Read-only roles
        for role in ("crew-explorer", "crew-critic", "crew-auditor", "crew-success-auditor", "cat-verifier", "cat-monitor"):
            # Write/Edit tools always denied
            for tool in ("Write", "Edit"):
                write(role, tool, "x.py", "deny", f"{role} {tool}")

            # Read-only git & crewctl board read allowed
            bash(role, "git status", "allow", f"{role} git status")
            bash(role, board_read, "allow", f"{role} crewctl board read")

            # Disallowed shell redirection, mutating commands, and git writes
            for bad_cmd in ("echo hi > out.txt", "rm -f foo.py", "git commit -m nope", "sed -i 's/a/b/' f.py"):
                bash(role, bad_cmd, "deny", f"{role} {bad_cmd}")

        # unittest allowed for crew-auditor/cat-verifier, denied for cat-monitor
        for runner_role in ("crew-auditor", "cat-verifier"):
            bash(runner_role, "python -m unittest discover -s docs/testing", "allow", f"{runner_role} unittest")
        bash("cat-monitor", "python -m unittest", "deny", "cat-monitor unittest")

        # crew-challenger: allowed ONLY in test/scratch paths
        challenger_test = str(self.project_dir / "tests" / "test_api.py")
        for allowed_path in (
            challenger_test,
            str(self.project_dir / "docs" / "testing" / "test_probe.py"),
            str(self.project_dir / ".crew" / "scratch" / "challenger" / "repro.py"),
        ):
            write("crew-challenger", "Write", allowed_path, "allow", f"crew-challenger allowed {allowed_path}")

        challenger_product = str(self.project_dir / "scripts" / "crewctl.py")
        for blocked_path in (challenger_product, str(self.project_dir / "src" / "app.py")):
            write("crew-challenger", "Edit", blocked_path, "deny", f"crew-challenger blocked {blocked_path}")

        # cat-narrator: allowed ONLY in active board dir or cat-tale defaults dir, and Bash only crewctl board
        narrator_view = str(self.state_dir / "boards" / "b1" / "view.json")
        narrator_allowed = (
            narrator_view,
            str(self.state_dir / "boards" / "b1" / "view.html"),
            str(self.state_dir / "boards" / "b1" / "prefs.md"),
            str(self.crewctl_home / "cat-tale" / "default_prefs.md"),
            str(self.crewctl_home / "cat-tale" / "default_view.html"),
        )
        for np in narrator_allowed:
            write("cat-narrator", "Write", np, "allow", f"cat-narrator allowed {np}")

        narrator_board_log = str(self.state_dir / "boards" / "b1" / "board.jsonl")
        narrator_blocked = (
            narrator_board_log,
            str(self.state_dir / "boards" / "b1" / "members.json"),
            str(self.project_dir / "src" / "app.py"),
            str(self.crewctl_home / "cat-tale" / "other.md"),
        )
        for np in narrator_blocked:
            write("cat-narrator", "Write", np, "deny", f"cat-narrator blocked {np}")

        bash(
            "cat-narrator",
            f'"{sys.executable}" -B "{ctl_path}" board view --id b1 --write view.json',
            "allow",
            "cat-narrator bash",
        )
        for bad_nbash in (
            f'"{sys.executable}" -B "{ctl_path}" board post --id b1 --from narrator --text hi',
            "ls -la",
            "rm -rf src crewctl.py board read",
            'python -c "open(\'x\',\'w\')" crewctl.py board read',
        ):
            bash("cat-narrator", bad_nbash, "deny", f"cat-narrator bash {bad_nbash}")

        # Gate 2 regressions: bypass vectors for read-only roles & crew-challenger
        bypass_cmds = (
            "rm -rf src crewctl.py board read",
            'python -c "open(\'x\',\'w\')" crewctl.py board read',
            'git status "$(rm -rf src)"',
            'echo "`touch pwned`"',
            "env rm -rf src",
            "awk 'BEGIN{system(\"id\")}'",
            "find . -ok rm {} ;",
            "git -c core.sshCommand=evil status",
            "git diff --output=out.txt",
            'python -Bc "import os" audit_scan.py',
        )
        for cmd in bypass_cmds:
            bash("crew-explorer", cmd, "deny", f"crew-explorer bypass {cmd}")

        # crew-challenger Gate 2 regressions
        bash("crew-challenger", "git -C repo commit -m x", "deny", "crew-challenger git -C commit")
        outside_test = str((self.root / "outside" / "test_escape.py").resolve())
        for bad_path in (str(self.project_dir / "src" / "contest.py"), outside_test):
            write("crew-challenger", "Write", bad_path, "deny", f"crew-challenger Write {bad_path}")
        write(
            "crew-challenger", "Write", str(self.project_dir / "tests" / "test_ok.py"), "allow",
            "crew-challenger Write tests/test_ok.py",
        )

        self.assertEqual(len(cases), 84, "the case matrix lost or gained a case")

        # Every case, judged by the synced hook's main() in one interpreter.
        results = self._run_hooks_in_one_process(hook_script, cases)
        for (role, payload, verdict, ctx), res in zip(cases, results, strict=True):
            if verdict == "deny":
                self._assert_denied(res, ctx)
            else:
                self.assertEqual(res.returncode, 0, f"{ctx}: {res.stderr}")

        # The standalone-script boundary: for every hooked role, one allow and one deny from the
        # table also run as a real `python -B _crew_hooks/agent_hooks.py --role <role>` process,
        # and the process must give the same exit code and output as the one-interpreter run.
        def key(role: str, payload: dict) -> tuple[str, str]:
            return role, json.dumps(payload, sort_keys=True)

        table = {key(role, payload): (verdict, ctx, res) for (role, payload, verdict, ctx), res in zip(cases, results, strict=True)}
        read_only_roles = ("crew-explorer", "crew-critic", "crew-auditor", "crew-success-auditor", "cat-verifier", "cat-monitor")
        process_cases: list[tuple[str, dict]] = []
        for role in read_only_roles:
            process_cases += [(role, bash_payload(board_read)), (role, bash_payload("echo hi > out.txt"))]
        process_cases += [
            ("crew-challenger", write_payload("Write", challenger_test)),
            ("crew-challenger", write_payload("Edit", challenger_product)),
            ("cat-narrator", write_payload("Write", narrator_view)),
            ("cat-narrator", write_payload("Write", narrator_board_log)),
        ]
        self.assertEqual(
            {(role, table[key(role, payload)][0]) for role, payload in process_cases},
            {(role, verdict) for role in (*read_only_roles, "crew-challenger", "cat-narrator") for verdict in ("allow", "deny")},
        )
        for role, payload in process_cases:
            verdict, ctx, in_one = table[key(role, payload)]
            res = self._run_hook(hook_script, role, payload)
            if verdict == "deny":
                self._assert_denied(res, f"process {ctx}")
            else:
                self.assertEqual(res.returncode, 0, f"process {ctx}: {res.stderr}")
            self.assertEqual((res.returncode, res.stdout.strip()), (in_one.returncode, in_one.stdout.strip()), ctx)

    def test_agents_remove_ignores_unsafe_manifest_entries(self) -> None:
        self.run_json("agents", "sync", "--scope", "project", "--project-dir", str(self.project_dir))
        agents_dir = self.project_dir / ".claude" / "agents"
        manifest_path = agents_dir / ".crew-sync-manifest.json"
        outside_md = self.project_dir / ".claude" / "escape.md"
        outside_md.write_text("keep outside\n", encoding="utf-8")
        sub_dir = agents_dir / "nested"
        sub_dir.mkdir(exist_ok=True)
        nested_md = sub_dir / "bad.md"
        nested_md.write_text("keep nested\n", encoding="utf-8")
        non_md = agents_dir / "notes.txt"
        non_md.write_text("keep txt\n", encoding="utf-8")

        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["agents"]["../escape.md"] = "deadbeef"
        manifest["agents"]["nested/bad.md"] = "deadbeef"
        manifest["agents"]["notes.txt"] = "deadbeef"
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

        removed = self.run_json("agents", "remove", "--scope", "project", "--project-dir", str(self.project_dir))
        self.assertIn("crew-explorer.md", removed["removed_agents"])
        self.assertNotIn("../escape.md", removed["removed_agents"])
        self.assertTrue(outside_md.is_file())
        self.assertTrue(nested_md.is_file())
        self.assertTrue(non_md.is_file())


if __name__ == "__main__":
    unittest.main()
