"""Tests: state directory handling.

The default `./.crewctl` state directory ignores itself, and nothing else is touched; a file in
its place is a clear usage error; state files read during a concurrent atomic replace are not
reported missing.

The CLI cases run `scripts/crewctl.py` in a subprocess with `CREWCTL_STATE_DIR` removed from the
environment, so the state directory falls back to `./.crewctl` under the subprocess cwd.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CREWCTL = REPO_ROOT / "scripts" / "crewctl.py"
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from crewlib import UsageError  # noqa: E402
from crewlib.store import (  # noqa: E402
    atomic_write_json,
    ensure_state_dir_ignored,
    read_bytes_retrying,
    read_json_file,
    uses_default_state_dir,
)


class StateGitignoreCliTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="crewctl-gitignore-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.home_dir = self.root / "home"
        self.home_dir.mkdir(parents=True, exist_ok=True)
        self.work = self.root / "work"
        self.work.mkdir()

    def _env(self, **extra: str) -> dict[str, str]:
        env = os.environ.copy()
        env.pop("CREWCTL_STATE_DIR", None)
        env["CREWCTL_HOME"] = str(self.home_dir / "crewctl-home")
        env["HOME"] = str(self.home_dir)
        env["USERPROFILE"] = str(self.home_dir)
        env["XDG_CONFIG_HOME"] = str(self.home_dir / "xdg")
        env["GIT_CONFIG_NOSYSTEM"] = "1"
        env["GIT_CONFIG_GLOBAL"] = os.devnull
        env["GIT_TERMINAL_PROMPT"] = "0"
        env["PYTHONIOENCODING"] = "utf-8"
        env.update(extra)
        return env

    def run_cli(self, *args: str, cwd: Path | None = None, **extra_env: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-B", str(CREWCTL), *args],
            cwd=str(cwd or self.work),
            env=self._env(**extra_env),
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=60,
        )

    def ok(self, *args: str, cwd: Path | None = None, **extra_env: str) -> subprocess.CompletedProcess[str]:
        res = self.run_cli(*args, cwd=cwd, **extra_env)
        self.assertEqual(res.returncode, 0, f"cmd={args}\nstdout={res.stdout}\nstderr={res.stderr}")
        return res

    def git(self, *args: str) -> str:
        res = subprocess.run(
            ["git", *args],
            cwd=str(self.work),
            env=self._env(),
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=60,
        )
        self.assertEqual(res.returncode, 0, f"git {args}: {res.stderr}")
        return res.stdout

    def test_default_state_dir_in_git_repo_is_ignored(self) -> None:
        self.git("init", "-q")
        (self.work / "tracked-candidate.txt").write_text("x\n", encoding="utf-8")

        self.ok("board", "init", "--id", "b1", "--title", "Ignored")
        self.ok("board", "post", "--id", "b1", "--from", "coordinator", "--text", "hello")
        self.ok("crew", "init", "--id", "c1", "--goal", "ignored state", "--workdir", str(self.work))
        self.ok("crew", "scratch", "--id", "c1", "--agent", "worker-a")

        state = self.work / ".crewctl"
        self.assertEqual((state / ".gitignore").read_bytes(), b"*\n")
        written = [p for p in state.rglob("*") if p.is_file() and p.name != ".gitignore"]
        self.assertTrue(written, "expected board/crew files under the default state dir")

        status = self.git("status", "--porcelain", "--untracked-files=all")
        lines = [ln for ln in status.splitlines() if ln.strip()]
        # Positive control: git status sees ordinary untracked files in this repo.
        self.assertTrue(any("tracked-candidate.txt" in ln for ln in lines), status)
        self.assertFalse([ln for ln in lines if ".crewctl" in ln], status)

    def test_stateless_commands_create_no_state_dir(self) -> None:
        self.ok("board", "size", "--files", "4", "--targets", "2")
        self.ok("--json", "board", "size", "--files", "1")
        self.ok("--help")
        self.ok("board", "--help")
        self.ok("agents", "list")
        parse_error = self.run_cli("board", "read")
        self.assertNotEqual(parse_error.returncode, 0)
        bad_choice = self.run_cli("crew", "artifact", "--id", "c1", "--kind", "nope")
        self.assertNotEqual(bad_choice.returncode, 0)
        # crew own argument errors are caught before the state directory is touched.
        for own_args in (
            ("--agent", "wa", "--paths", "src"),  # no operation anywhere
            ("claim", "--paths", "src"),  # claim without --agent
            ("check", "--agent", "wa"),  # check without --paths
            ("list", "--paths", "src"),  # list takes no paths
        ):
            res = self.run_cli("crew", "own", "--id", "c1", *own_args)
            self.assertEqual(res.returncode, 2, f"{own_args}: {res.stderr}")
        self.assertFalse((self.work / ".crewctl").exists())

    def test_existing_default_dir_without_gitignore_gets_one(self) -> None:
        state = self.work / ".crewctl"
        (state / "boards").mkdir(parents=True)
        self.ok("board", "init", "--id", "b1", "--title", "Backfill")
        self.assertEqual((state / ".gitignore").read_bytes(), b"*\n")

    def test_existing_gitignore_is_not_overwritten(self) -> None:
        state = self.work / ".crewctl"
        state.mkdir()
        (state / ".gitignore").write_bytes(b"boards/\n")
        self.ok("board", "init", "--id", "b1", "--title", "Keep")
        self.assertEqual((state / ".gitignore").read_bytes(), b"boards/\n")

    def test_default_path_holding_a_file_is_a_clear_usage_error(self) -> None:
        (self.work / ".crewctl").write_text("not a directory\n", encoding="utf-8")
        res = self.run_cli("board", "init", "--id", "b1", "--title", "Blocked")
        self.assertEqual(res.returncode, 2, res.stderr)
        self.assertIn("exists and is not a directory", res.stderr)
        self.assertIn("--state-dir", res.stderr)
        self.assertNotIn("Traceback", res.stderr)
        self.assertNotIn("WinError", res.stderr)
        self.assertTrue((self.work / ".crewctl").is_file())

    def test_explicit_state_dir_flag_is_left_alone(self) -> None:
        explicit = self.root / "explicit-state"
        self.ok("--state-dir", str(explicit), "board", "init", "--id", "b1", "--title", "Explicit")
        self.assertTrue(explicit.is_dir())
        self.assertFalse((explicit / ".gitignore").exists())
        self.assertFalse((self.work / ".crewctl").exists())

    def test_explicit_dot_crewctl_flag_is_left_alone(self) -> None:
        # Same path as the default, but chosen explicitly: not crewctl's to ignore.
        self.ok("--state-dir", str(self.work / ".crewctl"), "board", "init", "--id", "b1", "--title", "Explicit")
        self.assertFalse((self.work / ".crewctl" / ".gitignore").exists())

    def test_env_state_dir_is_left_alone(self) -> None:
        env_dir = self.root / "env-state"
        self.ok("board", "init", "--id", "b1", "--title", "Env", CREWCTL_STATE_DIR=str(env_dir))
        self.assertTrue(env_dir.is_dir())
        self.assertFalse((env_dir / ".gitignore").exists())
        self.assertFalse((self.work / ".crewctl").exists())


class StateGitignoreHelperTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="crewctl-gitignore-unit-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()

    def test_new_dir_holds_only_the_gitignore(self) -> None:
        state = self.root / ".crewctl"
        self.assertTrue(ensure_state_dir_ignored(state))
        self.assertEqual(sorted(p.name for p in state.iterdir()), [".gitignore"])
        self.assertEqual((state / ".gitignore").read_bytes(), b"*\n")
        self.assertFalse(ensure_state_dir_ignored(state))

    def test_file_in_place_of_the_dir_raises_usage_error(self) -> None:
        blocker = self.root / ".crewctl"
        blocker.write_bytes(b"x")
        with self.assertRaises(UsageError):
            ensure_state_dir_ignored(blocker)
        self.assertEqual(blocker.read_bytes(), b"x")

    def test_uses_default_state_dir_precedence(self) -> None:
        self.assertTrue(uses_default_state_dir(None, env={}))
        self.assertTrue(uses_default_state_dir("  ", env={"CREWCTL_STATE_DIR": " "}))
        self.assertFalse(uses_default_state_dir("somewhere", env={}))
        self.assertFalse(uses_default_state_dir(None, env={"CREWCTL_STATE_DIR": "elsewhere"}))



class StateFileReadTests(unittest.TestCase):
    """read_json_file/read_jsonl retry a Windows sharing/lock violation; elsewhere nothing changes."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="crewctl-read-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.target = self.root / "roster.json"
        self.target.write_bytes(b'{"members": {"a": 1}}')

    def _lock(self):  # Windows only: hold a byte-range lock so other handles' reads fail.
        import msvcrt

        holder = open(self.target, "r+b")
        msvcrt.locking(holder.fileno(), msvcrt.LK_NBLCK, 1)
        return holder

    def _unlock(self, holder) -> None:
        import msvcrt

        holder.seek(0)
        msvcrt.locking(holder.fileno(), msvcrt.LK_UNLCK, 1)

    def test_permission_error_is_retried_until_the_file_is_readable(self) -> None:
        if os.name == "nt":
            holder = self._lock()
            self.addCleanup(holder.close)
            released: list[float] = []

            def release_on_first_wait(delay: float) -> None:
                if not released:
                    self._unlock(holder)
                released.append(delay)

            raw = read_bytes_retrying(self.target, sleep=release_on_first_wait)
            self.assertEqual(json.loads(raw), {"members": {"a": 1}})
            self.assertGreaterEqual(len(released), 1, "the first read must have failed and waited")
        else:
            waits: list[float] = []
            raw = read_bytes_retrying(self.target, sleep=waits.append)
            self.assertEqual(json.loads(raw), {"members": {"a": 1}})
            self.assertEqual(waits, [])
        self.assertEqual(read_json_file(self.target), {"members": {"a": 1}})

    def test_permanent_lock_gives_up_and_retry_off_does_not_wait(self) -> None:
        if os.name == "nt":
            holder = self._lock()
            self.addCleanup(holder.close)
            waits: list[float] = []
            self.assertIsNone(read_bytes_retrying(self.target, retry_seconds=0.05, sleep=waits.append))
            self.assertTrue(waits)
            no_waits: list[float] = []
            self.assertIsNone(read_bytes_retrying(self.target, retry_permission=False, sleep=no_waits.append))
            self.assertEqual(no_waits, [])
            self._unlock(holder)
        self.assertEqual(read_json_file(self.target), {"members": {"a": 1}})

    def test_missing_file_and_directory_return_default_without_waiting(self) -> None:
        waits: list[float] = []
        self.assertIsNone(read_bytes_retrying(self.root / "absent.json", retry_permission=True, sleep=waits.append))
        self.assertIsNone(read_bytes_retrying(self.root, retry_permission=True, sleep=waits.append))
        self.assertEqual(waits, [])
        self.assertEqual(read_json_file(self.root / "absent.json", default={}), {})

    def test_reader_never_sees_a_missing_file_during_concurrent_replace(self) -> None:
        # Real writer/reader race through atomic_write_json (NamedTemporaryFile + os.replace).
        import threading

        stop = threading.Event()
        errors: list[BaseException] = []

        def writer() -> None:
            try:
                for i in range(400):
                    atomic_write_json(self.target, {"members": {"a": i}})
            except BaseException as exc:  # noqa: BLE001 - surfaced through the assertion below
                errors.append(exc)
            finally:
                stop.set()

        t = threading.Thread(target=writer)
        t.start()
        misses = 0
        reads = 0
        while not stop.is_set():
            reads += 1
            if read_json_file(self.target) is None:
                misses += 1
            # Yield between reads, as a polling viewer does, so the writer's replace is not starved
            # for longer than its retry budget; every read still races a replace.
            time.sleep(0)
        t.join()
        self.assertEqual(errors, [])
        self.assertGreater(reads, 0)
        self.assertEqual(misses, 0, f"{misses} of {reads} reads reported the file missing")


if __name__ == "__main__":
    unittest.main()
