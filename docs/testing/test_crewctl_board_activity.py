"""Member activity: owned paths per member, read stamps, and stall judgement from real activity."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
import time
import unittest
from datetime import datetime, timedelta
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from crewlib import UsageError, WaitTimeoutError  # noqa: E402
from crewlib.board import (  # noqa: E402
    add_member,
    init_board,
    member_activity,
    post_message,
    read_board,
    update_state,
    wait_board,
)
from crewlib.store import atomic_write_json, session_lock  # noqa: E402

FMT = "%Y-%m-%d %H:%M:%S"
BOARD = "b1"


def epoch(stamp: str) -> float:
    return datetime.strptime(stamp, FMT).timestamp()


def stamp(ts: float) -> str:
    return datetime.fromtimestamp(ts).strftime(FMT)


def touch(path: Path, mtime: float) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("x", encoding="utf-8")
    os.utime(path, (mtime, mtime))
    return path


class MemberActivityTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory(prefix="crewctl-activity-")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.state = self.root / "state"
        self.repo = self.root / "repo"
        self.repo.mkdir()
        init_board(self.state, title="Activity", board_id=BOARD)

    # -- helpers -----------------------------------------------------------

    @property
    def bdir(self) -> Path:
        return self.state / "boards" / BOARD

    def roster(self) -> dict:
        return json.loads((self.bdir / "members.json").read_text(encoding="utf-8"))

    def locked_roster(self) -> dict:
        """Roster read under the board lock, for reads that race a concurrent writer."""
        with session_lock(self.bdir):
            return self.roster()

    def patch_member(self, name: str, **fields: object) -> None:
        """Set roster fields the way a past event (an earlier read, a workspace create) left them."""
        with session_lock(self.bdir):
            data = self.roster()
            data["members"][name].update(fields)
            atomic_write_json(self.bdir / "members.json", data)

    def add(self, name: str, **kwargs: object) -> dict:
        kwargs.setdefault("owns_root", self.repo)
        return add_member(self.state, board_id=BOARD, name=name, brief=f"Slice for {name}", **kwargs)

    def read(self, name: str) -> dict:
        return read_board(self.state, board_id=BOARD, member=name, since=0)

    def activity(self, **kwargs: object) -> dict:
        return member_activity(self.state, board_id=BOARD, **kwargs)

    @staticmethod
    def row(report: dict, name: str) -> dict:
        return next(r for r in report["members"] if r["name"] == name)

    # -- the two cases from the field ----------------------------------------

    def test_silent_hang_is_reported_with_last_activity_time(self) -> None:
        self.add("world", owns=["src/world"])
        self.read("world")
        read_time = self.roster()["members"]["world"]["last_read_time"]
        self.assertTrue(read_time)
        touch(self.repo / "src" / "world" / "scene.txt", epoch(read_time) - 60)
        now = epoch(read_time) + 75 * 60

        report = self.activity(now=now)
        self.assertEqual(report["stalled"], ["world"])
        self.assertEqual(report["stall_minutes"], 20.0)
        self.assertEqual(report["now"], stamp(now))
        row = self.row(report, "world")
        self.assertTrue(row["suspected_stall"])
        self.assertEqual(row["file_scope"], "owned")
        self.assertEqual(row["last_activity_time"], read_time)
        self.assertEqual(row["last_read_time"], read_time)
        self.assertEqual(row["last_post_time"], "")
        self.assertEqual(row["last_file_change"], stamp(epoch(read_time) - 60))
        self.assertEqual(Path(row["last_file_path"]).resolve(), (self.repo / "src" / "world" / "scene.txt").resolve())
        self.assertGreaterEqual(row["idle_minutes"], 75.0)
        self.assertFalse(self.row(report, "coordinator")["suspected_stall"])

    def test_busy_verifier_with_stale_board_metadata_is_not_stalled(self) -> None:
        self.add("verifier", role="verifier", owns=[".crewctl/verify/logs"])
        self.read("verifier")
        post_message(self.state, board_id=BOARD, sender="verifier", text="waiting on props before the final run")
        m = self.roster()["members"]["verifier"]
        board_last = max(epoch(m["last_read_time"]), epoch(self.row(self.activity(), "verifier")["last_post_time"]))
        now = board_last + 75 * 60
        log = touch(self.repo / ".crewctl" / "verify" / "logs" / "e2e-final.txt", now - 60)

        report = self.activity(now=now)
        self.assertEqual(report["stalled"], [])
        row = self.row(report, "verifier")
        self.assertFalse(row["suspected_stall"])
        self.assertEqual(row["file_scope"], "owned")
        self.assertEqual(Path(row["last_file_path"]).resolve(), log.resolve())
        self.assertEqual(row["last_activity_time"], stamp(now - 60))
        self.assertEqual(row["idle_minutes"], 1.0)
        self.assertEqual(row["files_scanned"], 1)

    # -- read stamps -----------------------------------------------------------

    def test_woken_wait_does_not_count_as_a_later_read(self) -> None:
        head = self.add("cast")["head"]
        self.assertEqual(self.roster()["members"]["cast"]["last_read_time"], "")
        result: dict = {}

        def _wait() -> None:
            try:
                result["data"] = wait_board(self.state, board_id=BOARD, member="cast", since=head, timeout=20.0)
            except Exception as exc:  # surfaced by the assertion below
                result["error"] = exc

        waiter = threading.Thread(target=_wait)
        waiter.start()
        try:
            deadline = time.monotonic() + 15
            while self.locked_roster()["members"]["cast"].get("status") != "waiting":
                self.assertLess(time.monotonic(), deadline, "wait never entered")
                time.sleep(0.02)
            entry_stamp = self.locked_roster()["members"]["cast"]["last_read_time"]
            self.assertTrue(entry_stamp, "wait entry must stamp last_read_time")
            # Make the entry stamp old so a stamp on wake would be visible.
            old = stamp(epoch(entry_stamp) - 2 * 3600)
            self.patch_member("cast", last_read_time=old)
            post_message(self.state, board_id=BOARD, sender="coordinator", text="@cast wake up")
        finally:
            waiter.join(timeout=20)
        self.assertFalse(waiter.is_alive())
        self.assertNotIn("error", result)
        self.assertTrue(result["data"]["woke"])

        m = self.roster()["members"]["cast"]
        self.assertEqual(m["status"], "working")
        self.assertEqual(m["last_read_time"], old)
        report = self.activity(now=epoch(old) + 30 * 60)
        self.assertIn("cast", report["stalled"])
        row = self.row(report, "cast")
        self.assertEqual(row["file_scope"], "none")
        self.assertEqual(row["last_activity_time"], old)

    def test_non_blocking_wait_entry_stamps_once(self) -> None:
        head = self.add("fx")["head"]
        with self.assertRaises(WaitTimeoutError):
            wait_board(self.state, board_id=BOARD, member="fx", since=head, non_blocking=True)
        self.assertTrue(self.roster()["members"]["fx"]["last_read_time"])

    def test_read_with_no_new_posts_still_stamps(self) -> None:
        head = self.add("shell")["head"]
        before = self.roster()["members"]["shell"]
        self.assertEqual(before["last_read_time"], "")
        out = read_board(self.state, board_id=BOARD, member="shell", since=head)
        self.assertEqual(out["messages"], [])
        after = self.roster()["members"]["shell"]
        self.assertTrue(after["last_read_time"])
        self.assertEqual(after["last_read_seq"], before["last_read_seq"])

        old = stamp(epoch(after["last_read_time"]) - 3600)
        self.patch_member("shell", last_read_time=old)
        read_board(self.state, board_id=BOARD, member="shell", since=head)
        self.assertNotEqual(self.roster()["members"]["shell"]["last_read_time"], old)

    def test_status_rows_carry_owns_and_last_read_time(self) -> None:
        self.add("world", owns=["src/world", "docs/world.md"])
        self.read("world")
        rows = read_board(self.state, board_id=BOARD, status=True)["members"]
        world = next(r for r in rows if r["name"] == "world")
        self.assertEqual(world["owns"], ["src/world", "docs/world.md"])
        self.assertEqual(world["last_read_time"], self.roster()["members"]["world"]["last_read_time"])
        coord = next(r for r in rows if r["name"] == "coordinator")
        self.assertEqual(coord["owns"], [])
        self.assertEqual(coord["last_read_time"], "")

    # -- scope and resolution ------------------------------------------------

    def test_file_scope_none_is_judged_on_read_and_post_only(self) -> None:
        self.add("plain")
        post = post_message(self.state, board_id=BOARD, sender="plain", text="starting")["message"]
        # An inherit workspace path (as `workspace create` records it) is not scanned.
        self.patch_member("plain", workspace=str(self.repo))
        post_ts = epoch(post["time"])
        touch(self.repo / "fresh.txt", post_ts + 24 * 60)

        early = self.row(self.activity(now=post_ts + 5 * 60), "plain")
        self.assertFalse(early["suspected_stall"])
        late = self.activity(now=post_ts + 25 * 60)
        row = self.row(late, "plain")
        self.assertIn("plain", late["stalled"])
        self.assertEqual(row["file_scope"], "none")
        self.assertEqual(row["files_scanned"], 0)
        self.assertEqual(row["last_file_change"], "")
        self.assertEqual(row["last_file_path"], "")
        self.assertEqual(row["last_activity_time"], post["time"])
        self.assertEqual(row["last_post_time"], post["time"])

    def test_relative_owns_resolve_against_owns_root_then_root_then_share_workspace(self) -> None:
        base = time.time() - 3 * 3600
        owns_root = self.root / "owner"
        cli_root = self.root / "cli-root"
        share_ws = self.root / "share-ws"
        abs_dir = self.root / "absolute"
        f_owner = touch(owns_root / "pkg" / "a.txt", base + 60)
        f_cli = touch(cli_root / "pkg" / "a.txt", base + 120)
        f_share = touch(share_ws / "pkg" / "a.txt", base + 180)
        f_abs = touch(abs_dir / "b.txt", base + 240)

        self.add("rel", owns=["pkg"], owns_root=owns_root)
        self.add("absw", owns=[str(abs_dir)])
        self.add("sharer", owns=["pkg"], workspace="share")
        self.patch_member("sharer", workspace=str(share_ws))
        self.add("wsonly", workspace="branch")
        self.patch_member("wsonly", workspace=str(share_ws))

        report = self.activity(now=base + 3600)
        self.assertEqual(Path(self.row(report, "rel")["last_file_path"]).resolve(), f_owner.resolve())
        self.assertEqual(Path(self.row(report, "rel")["owns_root"]).resolve(), owns_root.resolve())
        self.assertEqual(Path(self.row(report, "absw")["last_file_path"]).resolve(), f_abs.resolve())
        self.assertEqual(Path(self.row(report, "sharer")["last_file_path"]).resolve(), f_share.resolve())
        ws_row = self.row(report, "wsonly")
        self.assertEqual(ws_row["file_scope"], "workspace")
        self.assertEqual(Path(ws_row["last_file_path"]).resolve(), f_share.resolve())

        with_root = self.activity(now=base + 3600, root=cli_root)
        self.assertEqual(Path(self.row(with_root, "rel")["last_file_path"]).resolve(), f_cli.resolve())
        self.assertEqual(Path(self.row(with_root, "sharer")["last_file_path"]).resolve(), f_cli.resolve())
        self.assertEqual(Path(self.row(with_root, "absw")["last_file_path"]).resolve(), f_abs.resolve())

    def test_git_and_other_pruned_descendants_are_skipped(self) -> None:
        base = time.time() - 3 * 3600
        owned = self.repo / "app"
        source = touch(owned / "src" / "main.txt", base)
        for pruned in (".git", "node_modules", "__pycache__", ".venv", ".crewctl"):
            touch(owned / pruned / "inner" / "fresh.txt", base + 3000)
        self.add("app", owns=["app"])
        row = self.row(self.activity(now=base + 3600, member="app"), "app")
        self.assertEqual(Path(row["last_file_path"]).resolve(), source.resolve())
        self.assertEqual(row["files_scanned"], 1)
        self.assertFalse(row["truncated"])

    def test_owned_file_and_missing_path(self) -> None:
        base = time.time() - 3 * 3600
        single = touch(self.repo / "notes.md", base)
        self.add("solo", owns=["notes.md", "does-not-exist"])
        row = self.row(self.activity(now=base + 60, member="solo"), "solo")
        self.assertEqual(Path(row["last_file_path"]).resolve(), single.resolve())
        self.assertEqual(row["files_scanned"], 1)

    def test_walk_is_bounded_and_reports_truncated(self) -> None:
        base = time.time() - 3 * 3600
        for i in range(5):
            touch(self.repo / "many" / f"f{i}.txt", base + i)
        self.add("many", owns=["many"])
        capped = self.row(self.activity(now=base + 60, member="many", max_files=3), "many")
        self.assertTrue(capped["truncated"])
        self.assertEqual(capped["files_scanned"], 3)
        full = self.row(self.activity(now=base + 60, member="many"), "many")
        self.assertFalse(full["truncated"])
        self.assertEqual(full["files_scanned"], 5)

    # -- who can be stalled ----------------------------------------------------

    def test_only_working_task_members_and_verifier_can_be_stalled(self) -> None:
        self.add("worker")
        self.add("checker", role="verifier")
        self.add("mon", role="monitor")
        self.add("monitor-2")
        self.add("narr", role="narrator")
        self.add("gone")
        self.add("parked")
        self.add("halted")
        for name in ("worker", "checker", "mon", "monitor-2", "narr", "gone", "parked", "halted"):
            self.read(name)
        self.read("coordinator")
        update_state(self.state, board_id=BOARD, name="gone", status="killed")
        update_state(self.state, board_id=BOARD, name="parked", status="waiting")
        update_state(self.state, board_id=BOARD, name="halted", status="stopped")

        report = self.activity(now=time.time() + 10 * 3600)
        self.assertEqual(sorted(report["stalled"]), ["checker", "worker"])
        for name in ("coordinator", "mon", "monitor-2", "narr", "gone", "parked", "halted"):
            with self.subTest(name=name):
                row = self.row(report, name)
                self.assertFalse(row["suspected_stall"])
                self.assertGreaterEqual(row["idle_minutes"], 599.0)
        self.assertEqual(self.row(report, "gone")["state"], "killed")
        self.assertEqual(self.row(report, "monitor-2")["role"], "monitor")

    def test_never_active_member_is_idle_from_its_add_time(self) -> None:
        self.add("silent")
        added = self.roster()["members"]["silent"]["added_time"]
        self.assertTrue(added)
        row = self.row(self.activity(now=epoch(added) + 30 * 60, member="silent"), "silent")
        self.assertEqual(row["last_activity_time"], "")
        self.assertEqual(row["added_time"], added)
        self.assertEqual(row["idle_minutes"], 30.0)
        self.assertTrue(row["suspected_stall"])

    def test_member_filter_stall_minutes_and_unknown_member(self) -> None:
        self.add("world")
        self.read("world")
        read_time = self.roster()["members"]["world"]["last_read_time"]
        report = self.activity(member="world", now=epoch(read_time) + 30 * 60, stall_minutes=45)
        self.assertEqual([r["name"] for r in report["members"]], ["world"])
        self.assertEqual(report["stalled"], [])
        self.assertEqual(report["stall_minutes"], 45)
        with self.assertRaises(UsageError):
            self.activity(member="nobody")

    # -- recording owned paths -------------------------------------------------

    def test_tasks_and_count_expansion_carry_owns_and_state_replaces_them(self) -> None:
        out = self.add("slice", tasks=["a", "b", "c"], owns=["shared/x", " docs "])
        self.assertEqual(out["added"], ["slice-1", "slice-2", "slice-3"])
        members = self.roster()["members"]
        for name in out["added"]:
            with self.subTest(name=name):
                self.assertEqual(members[name]["owns"], ["shared/x", "docs"])
                self.assertEqual(Path(members[name]["owns_root"]).resolve(), self.repo.resolve())
        pooled = self.add("probe", count=2, owns=["probe"])
        for name in pooled["added"]:
            self.assertEqual(self.roster()["members"][name]["owns"], ["probe"])

        other = self.root / "elsewhere"
        other.mkdir()
        res = update_state(self.state, board_id=BOARD, name="slice-2", owns=["only/b"], owns_root=other)
        self.assertEqual(res["member"]["owns"], ["only/b"])
        m = self.roster()["members"]["slice-2"]
        self.assertEqual(m["owns"], ["only/b"])
        self.assertEqual(Path(m["owns_root"]).resolve(), other.resolve())
        self.assertEqual(self.roster()["members"]["slice-1"]["owns"], ["shared/x", "docs"])

        update_state(self.state, board_id=BOARD, name="slice-3", activity="busy")
        self.assertEqual(self.roster()["members"]["slice-3"]["owns"], ["shared/x", "docs"])
        update_state(self.state, board_id=BOARD, name="slice-3", owns=[])
        self.assertEqual(self.roster()["members"]["slice-3"]["owns"], [])

    def test_owns_root_defaults_to_resolved_cwd(self) -> None:
        add_member(self.state, board_id=BOARD, name="local", brief="Slice", owns=["x"])
        self.assertEqual(Path(self.roster()["members"]["local"]["owns_root"]), Path.cwd().resolve())


if __name__ == "__main__":
    unittest.main()
