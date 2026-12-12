"""Black-box unit and integration tests for `crewctl board` subcommands."""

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


class BoardCliTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="crewctl-board-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.state_dir = self.root / "state"
        self.home_dir = self.root / "home"
        self.home_dir.mkdir(parents=True, exist_ok=True)

    def _env(self) -> dict[str, str]:
        env = os.environ.copy()
        env["CREWCTL_STATE_DIR"] = str(self.state_dir)
        env["CREWCTL_HOME"] = str(self.home_dir / ".claude" / "crewctl")
        env["HOME"] = str(self.home_dir)
        env["USERPROFILE"] = str(self.home_dir)
        env["GIT_CONFIG_NOSYSTEM"] = "1"
        env["GIT_CONFIG_GLOBAL"] = os.devnull
        env["GIT_TERMINAL_PROMPT"] = "0"
        return env

    def run_cli(self, *args: str, cwd: Path | None = None, timeout: float = 30.0) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-B", str(CREWCTL), *args],
            cwd=str(cwd or self.root),
            env=self._env(),
            capture_output=True,
            text=True,
            timeout=timeout,
        )

    def run_json(self, *args: str, expected_rc: int = 0, cwd: Path | None = None) -> dict:
        res = self.run_cli("--json", *args, cwd=cwd)
        self.assertEqual(
            res.returncode,
            expected_rc,
            f"cmd={args}\nstdout={res.stdout}\nstderr={res.stderr}",
        )
        return json.loads(res.stdout)

    def test_init_title_add_pools_reserved_and_killed_non_reuse(self) -> None:
        init = self.run_json("board", "init", "--id", "b1", "--title", "Initial Swarm")
        self.assertTrue(init["ok"])
        self.assertEqual(init["title"], "Initial Swarm")

        upd = self.run_json("board", "title", "--id", "b1", "--title", "Renamed Swarm")
        self.assertEqual(upd["title"], "Renamed Swarm")

        # Reserved names refused
        for reserved in ("all", "coordinator", "here"):
            res = self.run_json("board", "add", "--id", "b1", "--name", reserved, "--brief", "nope", expected_rc=1)
            self.assertFalse(res["ok"])

        # Single member, --count pool, --tasks pool, --fork, --parent
        single = self.run_json("board", "add", "--id", "b1", "--name", "alice", "--brief", "Own API")
        self.assertEqual(single["added"], ["alice"])

        pool_count = self.run_json(
            "board", "add", "--id", "b1", "--name", "shard", "--brief", "Shard work", "--count", "2"
        )
        self.assertEqual(pool_count["added"], ["shard-1", "shard-2"])

        pool_tasks = self.run_json(
            "board", "add", "--id", "b1", "--name", "slice", "--brief", "Build slice", "--tasks", "auth,billing"
        )
        self.assertEqual(pool_tasks["added"], ["slice-1", "slice-2"])
        self.assertIn("Slice: auth", pool_tasks["posted"][0]["text"])
        self.assertIn("Slice: billing", pool_tasks["posted"][1]["text"])

        forked = self.run_json(
            "board", "add", "--id", "b1", "--name", "bob", "--brief", "Forked worker", "--fork", "alice", "--parent", "alice"
        )
        self.assertEqual(forked["added"], ["bob"])

        # Kill alice and verify name cannot be reused
        self.run_json("board", "state", "--id", "b1", "--name", "alice", "--status", "killed")
        readd = self.run_json("board", "add", "--id", "b1", "--name", "alice", "--brief", "Revive", expected_rc=1)
        self.assertIn("killed", readd["error"].lower())

    def test_channels_visibility_mentions_prefix_and_status_table(self) -> None:
        self.run_json("board", "init", "--id", "ch1", "--title", "Channel Test")
        self.run_json("board", "channel", "--id", "ch1", "--op", "create", "--channel", "backend", "--topic", "API")
        self.run_json("board", "channel", "--id", "ch1", "--op", "create", "--channel", "frontend", "--topic", "UI")
        self.run_json("board", "channel", "--id", "ch1", "--op", "create", "--channel", "old", "--topic", "Temp")

        self.run_json("board", "add", "--id", "ch1", "--name", "api", "--brief", "Backend", "--channels", "backend")
        self.run_json("board", "add", "--id", "ch1", "--name", "ui", "--brief", "Frontend", "--channels", "frontend")
        self.run_json("board", "add", "--id", "ch1", "--name", "worker", "--brief", "Pool", "--count", "2", "--channels", "backend")

        # Subscribe & unsubscribe
        sub = self.run_json("board", "channel", "--id", "ch1", "--op", "subscribe", "--channel", "frontend", "--member", "api")
        self.assertEqual(sub["channels"], ["backend", "frontend"])
        unsub = self.run_json("board", "channel", "--id", "ch1", "--op", "unsubscribe", "--channel", "frontend", "--member", "api")
        self.assertEqual(unsub["channels"], ["backend"])

        # @#main refused
        self.run_json("board", "post", "--id", "ch1", "--from", "coordinator", "--text", "Ping @#main", expected_rc=1)

        # Archive channel 'old' and verify posting to archived/unknown channel fails or addresses nobody
        self.run_json("board", "channel", "--id", "ch1", "--op", "archive", "--channel", "old")
        self.run_json("board", "post", "--id", "ch1", "--from", "coordinator", "--text", "hi", "--channel", "old", expected_rc=1)
        self.run_json("board", "post", "--id", "ch1", "--from", "coordinator", "--text", "hi", "--channel", "unknown", expected_rc=1)

        # Addressing @#old or @#unknown in main calls nobody in snapshot via_channel
        self.run_json("board", "post", "--id", "ch1", "--from", "coordinator", "--text", "Notice @#old and @#unknown")
        # Post on backend channel (hidden from ui), post on main with @#backend, and post @worker pool prefix
        p_back = self.run_json("board", "post", "--id", "ch1", "--from", "api", "--channel", "backend", "--text", "Schema ready")
        p_front = self.run_json("board", "post", "--id", "ch1", "--from", "ui", "--channel", "frontend", "--text", "Need @#backend")
        p_pool = self.run_json("board", "post", "--id", "ch1", "--from", "coordinator", "--text", "@worker sync up")

        # ui should NOT see backend post when reading as member ui, SHOULD see frontend post & main posts
        ui_read = self.run_json("board", "read", "--id", "ch1", "--member", "ui", "--since", "0")
        ui_seqs = [m["seq"] for m in ui_read["messages"]]
        self.assertNotIn(p_back["message"]["seq"], ui_seqs)
        self.assertIn(p_front["message"]["seq"], ui_seqs)
        self.assertIn(p_pool["message"]["seq"], ui_seqs)

        # last_read_seq advanced for ui
        status_json = self.run_json("board", "read", "--id", "ch1", "--status")
        ui_row = next(r for r in status_json["members"] if r["name"] == "ui")
        self.assertGreaterEqual(ui_row["last_read_seq"], p_pool["message"]["seq"])

        # Human --status roster table
        table = self.run_cli("board", "read", "--id", "ch1", "--status")
        self.assertEqual(table.returncode, 0)
        self.assertIn("MEMBER", table.stdout)
        self.assertIn("worker-1", table.stdout)

        # Pool prefix @worker expands to worker-1 and worker-2 in snapshot
        snap = self.run_json("board", "snapshot", "--id", "ch1")
        pool_msg = next(m for m in snap["messages"] if m["seq"] == p_pool["message"]["seq"])
        self.assertIn("worker-1", pool_msg["mentions"])
        self.assertIn("worker-2", pool_msg["mentions"])

        # Archived/unknown channel addressing has no via_channel targets
        ghost_msg = next(m for m in snap["messages"] if "@#old" in m["text"])
        self.assertEqual(ghost_msg.get("via_channel", []), [])

        ch_list = self.run_json("board", "channel", "--id", "ch1", "--op", "list")
        by_name = {c["name"]: c for c in ch_list["channels"]}
        self.assertTrue(by_name["old"]["archived"])
        self.assertGreaterEqual(by_name["backend"]["subscribers"], 3)

    def test_wait_skips_control_and_self_timeout_and_concurrent_wakeup(self) -> None:
        self.run_json("board", "init", "--id", "w1", "--title", "Wait Test")
        self.run_json("board", "channel", "--id", "w1", "--op", "create", "--channel", "dev")
        add = self.run_json("board", "add", "--id", "w1", "--name", "alice", "--brief", "Waiter")
        since_seq = add["head"]

        # Control message & self-post must NOT wake alice
        self.run_json("board", "channel", "--id", "w1", "--op", "subscribe", "--channel", "dev", "--member", "alice")
        self.run_json("board", "post", "--id", "w1", "--from", "alice", "--text", "@alice self note")

        nb = self.run_json(
            "board", "wait", "--id", "w1", "--member", "alice", "--since", str(since_seq), "--non-blocking", expected_rc=3
        )
        self.assertTrue(nb["timeout"])

        # After non-blocking wait entry, alice is waiting/mentions
        st = self.run_json("board", "read", "--id", "w1", "--status")
        alice_row = next(r for r in st["members"] if r["name"] == "alice")
        self.assertEqual(alice_row["state"], "waiting")
        self.assertEqual(alice_row["parked_on"], "mentions")

        # Real short timeout returns exit 3 cleanly
        timed_out = self.run_cli(
            "board", "wait", "--id", "w1", "--member", "alice", "--since", str(since_seq), "--timeout", "0.2"
        )
        self.assertEqual(timed_out.returncode, 3)

        # Concurrent wakeup from main thread while subprocess waits
        with subprocess.Popen(
            [
                sys.executable,
                "-B",
                str(CREWCTL),
                "--json",
                "board",
                "wait",
                "--id",
                "w1",
                "--member",
                "alice",
                "--since",
                str(since_seq),
                "--timeout",
                "8.0",
            ],
            cwd=str(self.root),
            env=self._env(),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        ) as proc:
            try:
                time.sleep(0.25)
                # Post unrelated message without @alice first (should stay waiting)
                self.run_json("board", "post", "--id", "w1", "--from", "coordinator", "--text", "General note")
                time.sleep(0.15)
                self.assertIsNone(proc.poll(), "mentions-only wait woke on unmentioned post")
                # Now post @alice
                wake_post = self.run_json("board", "post", "--id", "w1", "--from", "coordinator", "--text", "@alice wake now")
                out, err = proc.communicate(timeout=10)
                self.assertEqual(proc.returncode, 0, f"stderr={err}")
                woke_data = json.loads(out)
                self.assertTrue(woke_data["woke"])
                self.assertEqual(woke_data["last_seq"], wake_post["message"]["seq"])
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait(timeout=5)

        # Member status transitioned back to working on wakeup
        st2 = self.run_json("board", "read", "--id", "w1", "--status")
        alice_row2 = next(r for r in st2["members"] if r["name"] == "alice")
        self.assertEqual(alice_row2["state"], "working")

    def test_state_transitions_model_switch_and_cascade_helpers(self) -> None:
        self.run_json("board", "init", "--id", "st1", "--title", "State Test")
        self.run_json("board", "add", "--id", "st1", "--name", "lead", "--brief", "Lead", "--model", "sonnet")
        self.run_json("board", "add", "--id", "st1", "--name", "helper", "--brief", "Helper", "--parent", "lead")

        for status in ("waiting", "working", "stopped", "quota_paused"):
            upd = self.run_json(
                "board", "state", "--id", "st1", "--name", "lead", "--status", status, "--model", "opus", "--activity", f"in-{status}"
            )
            self.assertEqual(upd["member"]["status"], status)
            self.assertEqual(upd["member"]["model"], "opus")
            self.assertEqual(upd["member"]["conversation_id"], "st1:lead")

        # Snapshot surfaces systemAttention for quota_paused non-roleWorker
        snap = self.run_json("board", "snapshot", "--id", "st1")
        self.assertTrue(any(item["kind"] == "quota" and item["member"] == "lead" for item in snap["systemAttention"]))

        # Kill with --cascade-helpers kills child helper too
        killed = self.run_json("board", "state", "--id", "st1", "--name", "lead", "--status", "killed", "--cascade-helpers")
        self.assertEqual(killed["killed_helpers"], ["helper"])
        st = self.run_json("board", "read", "--id", "st1", "--status")
        by_name = {m["name"]: m for m in st["members"]}
        self.assertEqual(by_name["lead"]["state"], "killed")
        self.assertEqual(by_name["helper"]["state"], "killed")

    def test_size_plan_view_narrator_files_and_torn_jsonl_recovery(self) -> None:
        s1 = self.run_json("board", "size", "--files", "2")
        self.assertEqual((s1["workers"], s1["verifier"], s1["monitor"]), (1, False, False))

        s2 = self.run_json("board", "size", "--files", "6", "--targets", "2")
        self.assertEqual((s2["workers"], s2["verifier"], s2["monitor"]), (2, False, True))

        s3 = self.run_json("board", "size", "--files", "12", "--targets", "4")
        self.assertEqual((s3["workers"], s3["verifier"], s3["monitor"]), (4, True, True))

        self.run_json("board", "init", "--id", "v1", "--title", "View & Narrator")
        self.run_json("board", "add", "--id", "v1", "--name", "w1", "--brief", "Build UI")
        shot_path = (self.state_dir / "boards" / "v1" / "frame1.png").resolve()
        shot_path.write_bytes(b"\x89PNG\r\n\x1a\n")
        p_shot = self.run_json(
            "board",
            "post",
            "--id",
            "v1",
            "--from",
            "w1",
            "--text",
            f"@coordinator UI ready\nScreenshot: {shot_path} | Initial render",
        )

        # plan.json write & read
        plan_file = self.root / "plan.json"
        plan_file.write_text(
            json.dumps({"goal": {"title": "Ship board"}, "tasks": {"t1": "Core"}, "threads": [{"id": "th1", "title": "Main", "tasks": ["t1"]}]}),
            encoding="utf-8",
        )
        self.run_json("board", "plan", "--id", "v1", "--write", str(plan_file))
        plan_read = self.run_json("board", "plan", "--id", "v1", "--read")
        self.assertEqual(plan_read["plan"]["goal"]["title"], "Ship board")

        # Valid view.json
        valid_view = {
            "as_of_seq": p_shot["message"]["seq"],
            "goal": {"title": "Ship board", "line": "On track"},
            "threads": [{"id": "core", "title": "Core", "workstreams": ["ws-1"]}],
            "workstreams": [{"id": "ws-1", "title": "UI slice", "state": "active", "short": "Rendering", "refs": [{"seq": 1}]}],
            "attention": [{"id": "att-1", "kind": "fyi", "severity": "low", "title": "FYI", "refs": [{"member": "w1"}]}],
            "reel": {"frames": [{"path": str(shot_path), "seq": p_shot["message"]["seq"], "caption": "Initial"}]},
        }
        view_file = self.root / "view.json"
        view_file.write_text(json.dumps(valid_view), encoding="utf-8")
        self.assertTrue(self.run_json("board", "view", "--id", "v1", "--write", str(view_file))["ok"])

        # Schema & limit rejections
        bad_cases = [
            {**valid_view, "workstreams": [{"id": "Bad_ID", "title": "x", "state": "active", "refs": [{"seq": 1}]}]},
            {**valid_view, "workstreams": [{"id": "ws-1", "title": "x", "state": "bogus", "refs": [{"seq": 1}]}]},
            {**valid_view, "attention": [{"id": "att-1", "kind": "unknown", "severity": "low", "title": "x", "refs": [{"seq": 1}]}]},
            {**valid_view, "workstreams": [{"id": "ws-1", "title": "x", "state": "active", "refs": []}]},
            {**valid_view, "goal": {"title": "x", "line": "a" * (65 * 1024)}},
        ]
        for idx, bad in enumerate(bad_cases):
            bf = self.root / f"bad_view_{idx}.json"
            bf.write_text(json.dumps(bad), encoding="utf-8")
            self.run_json("board", "view", "--id", "v1", "--write", str(bf), expected_rc=1)

        # narrator-files atomic writes, size limit (<= 48 KB HTML), containment, defaults
        self.run_json("board", "narrator-files", "--id", "v1", "write-prefs", "--text", "Prefer concise cards")
        self.run_json("board", "narrator-files", "--id", "v1", "save-default-prefs", "--text", "Default prefs")
        rp = self.run_json("board", "narrator-files", "--id", "v1", "read-prefs")
        self.assertEqual((rp["source"], rp["text"]), ("board", "Prefer concise cards"))

        self.run_json("board", "narrator-files", "--id", "v1", "write-html", "--text", "<body><div>Hi</div></body>")
        big_html_file = self.root / "big.html"
        big_html_file.write_text("<body>" + ("x" * (48 * 1024 + 10)) + "</body>", encoding="utf-8")
        self.run_json("board", "narrator-files", "--id", "v1", "write-html", "--file", str(big_html_file), expected_rc=1)

        outside = self.root / "outside.html"
        outside.write_text("<body>secret</body>", encoding="utf-8")
        # Wait: outside is inside self.root, not cwd unless cwd != self.root; test explicit ../ escape
        self.run_json(
            "board", "narrator-files", "--id", "v1", "write-html", "--file", "../escape.html", expected_rc=1
        )

        # Snapshot check: @mention edges, frames, unread counts
        snap = self.run_json("board", "snapshot", "--id", "v1")
        self.assertTrue(any(e["from"] == "w1" and e["to"] == "coordinator" for e in snap["edges"]))
        self.assertEqual(len(snap["frames"]), 1)
        self.assertEqual(snap["frames"][0]["caption"], "Initial render")

        # Torn trailing line in board.jsonl without trailing newline:
        # 1) read/snapshot ignores torn line, 2) subsequent post still appends cleanly on a new line
        bjsonl = self.state_dir / "boards" / "v1" / "board.jsonl"
        with open(bjsonl, "a", encoding="utf-8") as fh:
            fh.write('{"seq":999,"agent":"w1","text":"torn')
        snap2 = self.run_json("board", "snapshot", "--id", "v1")
        self.assertEqual(snap2["head"], snap["head"])

        after_torn = self.run_json("board", "post", "--id", "v1", "--from", "w1", "--text", "Recovered after torn line")
        snap3 = self.run_json("board", "snapshot", "--id", "v1")
        read3 = self.run_json("board", "read", "--id", "v1", "--since", str(snap["head"]))
        self.assertEqual(snap3["head"], after_torn["message"]["seq"])
        self.assertTrue(any(m["text"] == "Recovered after torn line" for m in read3["messages"]))

        # Oversized view.html (> HTML_MAX_BYTES = 49,152) triggers htmlError and is not served
        (self.state_dir / "boards" / "v1" / "view.html").write_text("<body>" + ("x" * 50000) + "</body>", encoding="utf-8")
        snap4 = self.run_json("board", "snapshot", "--id", "v1")
        self.assertTrue(snap4["view"]["htmlError"])
        self.assertIsNone(snap4["view"]["html"])

    def test_workspace_git_worktree_create_land_cleanup(self) -> None:
        repo = self.root / "repo"
        repo.mkdir()
        env = self._env()

        def git(*args: str) -> None:
            res = subprocess.run(["git", "-C", str(repo), *args], env=env, capture_output=True, text=True, timeout=20)
            self.assertEqual(res.returncode, 0, f"git {args}: {res.stdout}\n{res.stderr}")

        git("init", "-b", "main")
        git("config", "user.name", "Test")
        git("config", "user.email", "test@example.invalid")
        (repo / "base.txt").write_text("base\n", encoding="utf-8")
        git("add", "base.txt")
        git("commit", "-m", "Initial")

        self.run_json("board", "init", "--id", "ws1", "--title", "Worktree Test")
        self.run_json("board", "add", "--id", "ws1", "--name", "w1", "--brief", "Feature", "--workspace", "branch")

        created = self.run_json("board", "workspace", "--id", "ws1", "--name", "w1", "create", "--repo", str(repo))
        self.assertFalse(created["fallback"])
        wt_path = Path(created["workspace"])
        self.assertTrue(wt_path.is_dir())

        # Uncommitted change refuses land
        (wt_path / "feat.txt").write_text("feature work\n", encoding="utf-8")
        self.run_json("board", "workspace", "--id", "ws1", "--name", "w1", "land", "--repo", str(repo), expected_rc=1)

        # Commit change in worktree, then land into main repo
        wt_add = subprocess.run(["git", "-C", str(wt_path), "add", "feat.txt"], env=env, capture_output=True, text=True)
        self.assertEqual(wt_add.returncode, 0)
        wt_commit = subprocess.run(
            ["git", "-C", str(wt_path), "commit", "-m", "Add feat"], env=env, capture_output=True, text=True
        )
        self.assertEqual(wt_commit.returncode, 0)

        landed = self.run_json("board", "workspace", "--id", "ws1", "--name", "w1", "land", "--repo", str(repo))
        self.assertTrue(landed["ok"])
        self.assertEqual((repo / "feat.txt").read_text(encoding="utf-8"), "feature work\n")

        # Cleanup removes worktree and branch
        cleaned = self.run_json("board", "workspace", "--id", "ws1", "--name", "w1", "cleanup", "--repo", str(repo))
        self.assertTrue(cleaned["ok"])
        self.assertFalse(wt_path.exists())


if __name__ == "__main__":
    unittest.main()
