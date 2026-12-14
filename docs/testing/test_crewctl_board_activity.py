"""Member activity: owned paths per member, read stamps, and stall judgement from real activity."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
import time
import unittest
from datetime import datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from crewlib import LockTimeoutError, UsageError, WaitTimeoutError  # noqa: E402
from crewlib.board import (  # noqa: E402
    add_member,
    build_snapshot,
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

    def drop_fields(self, name: str, *fields: str) -> None:
        """Remove roster fields, as on a roster written by an older crewctl."""
        with session_lock(self.bdir):
            data = self.roster()
            for field in fields:
                data["members"][name].pop(field, None)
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

    def wait_then_wake(self, name: str, waited_minutes: float) -> dict:
        """Park ``name`` in a real background wait, backdate its entry, then wake it with a mention.

        Returns the roster entry after the wake plus the backdated ``entry`` read stamp.
        """
        head = self.add(name)["head"]
        self.assertEqual(self.roster()["members"][name]["last_read_time"], "")
        result: dict = {}

        def _wait() -> None:
            try:
                result["data"] = wait_board(self.state, board_id=BOARD, member=name, since=head, timeout=20.0)
            except Exception as exc:  # surfaced by the assertion below
                result["error"] = exc

        waiter = threading.Thread(target=_wait)
        waiter.start()
        try:
            deadline = time.monotonic() + 15
            while self.locked_roster()["members"][name].get("status") != "waiting":
                self.assertLess(time.monotonic(), deadline, "wait never entered")
                time.sleep(0.02)
            entry_stamp = self.locked_roster()["members"][name]["last_read_time"]
            self.assertTrue(entry_stamp, "wait entry must stamp last_read_time")
            # Backdate the wait entry (and the add and working start before it) so a
            # stamp written on wake is distinguishable from the entry stamp.
            entry = stamp(epoch(entry_stamp) - waited_minutes * 60)
            earlier = stamp(epoch(entry) - 60)
            self.patch_member(name, last_read_time=entry, added_time=earlier, working_since=earlier)
            post_message(self.state, board_id=BOARD, sender="coordinator", text=f"@{name} wake up")
        finally:
            waiter.join(timeout=20)
        self.assertFalse(waiter.is_alive())
        self.assertNotIn("error", result)
        self.assertTrue(result["data"]["woke"])
        m = self.roster()["members"][name]
        self.assertEqual(m["status"], "working")
        self.assertGreaterEqual(epoch(m["working_since"]), epoch(entry_stamp))
        return {**m, "entry": entry}

    def test_woken_wait_does_not_count_as_a_later_read(self) -> None:
        m = self.wait_then_wake("cast", waited_minutes=120)
        self.assertEqual(m["last_read_time"], m["entry"])
        woke = m["working_since"]
        report = self.activity(now=epoch(woke) + 30 * 60)
        self.assertIn("cast", report["stalled"])
        row = self.row(report, "cast")
        self.assertEqual(row["file_scope"], "none")
        self.assertEqual(row["last_read_time"], m["entry"])
        self.assertEqual(row["working_since"], woke)
        self.assertEqual(row["last_activity_time"], woke)

    def test_woken_member_gets_grace_from_its_wake(self) -> None:
        m = self.wait_then_wake("world", waited_minutes=45)
        woke = epoch(m["working_since"])
        fresh = self.activity(now=woke + 60, member="world")
        row = self.row(fresh, "world")
        self.assertEqual(fresh["stalled"], [])
        self.assertFalse(row["suspected_stall"])
        self.assertLessEqual(row["idle_minutes"], 1.0)
        self.assertEqual(row["last_read_time"], m["entry"])

        later = self.activity(now=woke + 30 * 60, member="world")
        self.assertEqual(later["stalled"], ["world"])
        self.assertEqual(self.row(later, "world")["idle_minutes"], 30.0)

    def test_working_since_set_on_entering_working_only(self) -> None:
        self.add("shell")
        m = self.roster()["members"]["shell"]
        self.assertEqual(m["working_since"], m["added_time"])
        old = stamp(epoch(m["added_time"]) - 3600)
        self.patch_member("shell", working_since=old)

        update_state(self.state, board_id=BOARD, name="shell", status="working")
        self.assertEqual(self.roster()["members"]["shell"]["working_since"], old)
        update_state(self.state, board_id=BOARD, name="shell", status="waiting")
        self.assertEqual(self.roster()["members"]["shell"]["working_since"], old)
        update_state(self.state, board_id=BOARD, name="shell", status="working")
        entered = self.roster()["members"]["shell"]["working_since"]
        self.assertNotEqual(entered, old)
        self.assertGreater(epoch(entered), epoch(old))
        update_state(self.state, board_id=BOARD, name="shell", activity="still going", status="working")
        self.assertEqual(self.roster()["members"]["shell"]["working_since"], entered)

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
        report = self.activity(now=base + 60)
        row = self.row(report, "solo")
        self.assertEqual(Path(row["last_file_path"]).resolve(), single.resolve())
        self.assertEqual(row["files_scanned"], 1)
        self.assertEqual(row["missing_paths"], ["does-not-exist"])
        self.assertEqual(self.row(report, "coordinator")["missing_paths"], [])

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
        self.assertEqual(row["last_activity_time"], added)
        self.assertEqual(row["last_read_time"], "")
        self.assertEqual(row["last_post_time"], "")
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


    # -- add-time floor ----------------------------------------------------------

    def test_freshly_added_member_with_old_owned_files_is_not_stalled(self) -> None:
        touch(self.repo / "src" / "app.py", time.time() - 24 * 3600)
        self.add("fresh", owns=["src"])
        added = self.roster()["members"]["fresh"]["added_time"]
        report = self.activity(now=epoch(added) + 60, member="fresh")
        row = self.row(report, "fresh")
        self.assertFalse(row["suspected_stall"])
        self.assertEqual(report["stalled"], [])
        self.assertLessEqual(row["idle_minutes"], 1.0)

    def test_legacy_member_without_add_time_falls_back_to_its_brief_post(self) -> None:
        # Neither legacy nor helper posts anything itself, so their only activity is the
        # brief-post fallback and every expected time below is one exact post time.
        brief = self.add("legacy")["posted"][0]
        self.add("lead")
        helper = add_member(self.state, board_id=BOARD, name="helper", brief="Sub-slice", parent="lead")
        helper_brief = helper["posted"][0]
        self.assertEqual(helper_brief["agent"], "lead")
        # A later mention by the coordinator must not replace the first (brief) post.
        post_message(self.state, board_id=BOARD, sender="coordinator", text="@legacy and @helper later note")
        for name in ("legacy", "helper"):
            self.drop_fields(name, "added_time", "working_since", "last_read_time", "owns", "owns_root")
        # A roster member with no add time and no brief post that names it.
        with session_lock(self.bdir):
            data = self.roster()
            data["members"]["ghost"] = dict(data["members"]["legacy"])
            atomic_write_json(self.bdir / "members.json", data)

        now = epoch(brief["time"]) + 30 * 60
        report = self.activity(now=now)
        legacy = self.row(report, "legacy")
        self.assertEqual(legacy["added_time"], brief["time"])
        self.assertEqual(legacy["working_since"], "")
        self.assertEqual(legacy["last_post_time"], "")
        self.assertEqual(legacy["last_activity_time"], brief["time"])
        self.assertEqual(legacy["idle_minutes"], 30.0)
        self.assertTrue(legacy["suspected_stall"])
        helper_row = self.row(report, "helper")
        self.assertEqual(helper_row["added_time"], helper_brief["time"])
        self.assertEqual(helper_row["last_post_time"], "")
        self.assertEqual(helper_row["last_activity_time"], helper_brief["time"])
        ghost = self.row(report, "ghost")
        self.assertEqual(ghost["added_time"], "")
        self.assertIsNone(ghost["idle_minutes"])
        self.assertFalse(ghost["suspected_stall"])
        self.assertIn("legacy", report["stalled"])
        self.assertIn("helper", report["stalled"])
        self.assertNotIn("ghost", report["stalled"])

    # -- locked reads ----------------------------------------------------------

    def test_roster_reads_wait_for_the_board_lock(self) -> None:
        self.add("world")
        calls = {
            "activity": lambda: member_activity(self.state, board_id=BOARD, lock_timeout=0.2),
            "status": lambda: read_board(self.state, board_id=BOARD, status=True, lock_timeout=0.2),
            "read": lambda: read_board(self.state, board_id=BOARD, lock_timeout=0.2),
            "snapshot": lambda: build_snapshot(self.state, board_id=BOARD, lock_timeout=0.2),
        }
        with session_lock(self.bdir):
            for label, call in calls.items():
                with self.subTest(call=label), self.assertRaises(LockTimeoutError):
                    call()
        for label, call in calls.items():
            with self.subTest(call=label):
                self.assertTrue(call()["ok"])

    def test_missing_board_is_reported_without_creating_it(self) -> None:
        with self.assertRaises(UsageError):
            member_activity(self.state, board_id="absent")
        with self.assertRaises(UsageError):
            read_board(self.state, board_id="absent", status=True)
        self.assertFalse((self.state / "boards" / "absent").exists())

    def test_reads_never_fail_while_members_rewrite_the_roster(self) -> None:
        self.add("world")
        errors: list[BaseException] = []

        def _reader() -> None:
            try:
                for _ in range(150):
                    read_board(self.state, board_id=BOARD, member="world", since=0)
            except BaseException as exc:  # reported by the assertion below
                errors.append(exc)

        writer = threading.Thread(target=_reader)
        writer.start()
        try:
            for _ in range(150):
                self.assertEqual(self.row(self.activity(), "world")["name"], "world")
                self.assertTrue(read_board(self.state, board_id=BOARD, status=True)["ok"])
        finally:
            writer.join(timeout=60)
        self.assertFalse(writer.is_alive())
        self.assertEqual(errors, [])

    # -- input and scan hardening ----------------------------------------------

    def test_future_dated_files_are_not_activity(self) -> None:
        self.add("fut", owns=["fut"])
        self.read("fut")
        read_time = self.roster()["members"]["fut"]["last_read_time"]
        now = epoch(read_time) + 75 * 60
        future = touch(self.repo / "fut" / "future.txt", now + 3600)

        row = self.row(self.activity(now=now, member="fut"), "fut")
        self.assertTrue(row["suspected_stall"])
        self.assertEqual(row["last_file_change"], "")
        self.assertEqual(row["last_activity_time"], read_time)

        os.utime(future, (now + 30, now + 30))
        near = self.row(self.activity(now=now, member="fut"), "fut")
        self.assertFalse(near["suspected_stall"])
        self.assertEqual(Path(near["last_file_path"]).resolve(), future.resolve())

    def test_non_finite_or_invalid_thresholds_are_usage_errors(self) -> None:
        for bad in (float("nan"), float("inf"), float("-inf"), -1.0):
            with self.subTest(stall_minutes=bad), self.assertRaises(UsageError) as ctx:
                self.activity(stall_minutes=bad)
            self.assertIn("--stall-minutes", str(ctx.exception))
        for bad in (0, -3):
            with self.subTest(max_files=bad), self.assertRaises(UsageError) as ctx:
                self.activity(max_files=bad)
            self.assertIn("--max-files", str(ctx.exception))

    def test_truncated_walk_makes_a_stall_inconclusive(self) -> None:
        self.add("many", owns=["many"])
        self.add("quiet")
        self.read("many")
        self.read("quiet")
        read_time = max(epoch(self.roster()["members"][n]["last_read_time"]) for n in ("many", "quiet"))
        now = read_time + 75 * 60
        for i in range(5):
            touch(self.repo / "many" / f"f{i}.txt", read_time - 600 + i)

        report = self.activity(now=now, max_files=3)
        many = self.row(report, "many")
        self.assertTrue(many["truncated"])
        self.assertFalse(many["suspected_stall"])
        self.assertTrue(many["stall_inconclusive"])
        self.assertEqual(report["inconclusive"], ["many"])
        self.assertEqual(report["stalled"], ["quiet"])
        self.assertFalse(self.row(report, "quiet")["stall_inconclusive"])
        self.assertFalse(self.row(report, "coordinator")["stall_inconclusive"])

        full = self.activity(now=now)
        self.assertEqual(sorted(full["stalled"]), ["many", "quiet"])
        self.assertEqual(full["inconclusive"], [])

    def test_directory_links_and_junctions_are_not_followed(self) -> None:
        base = time.time() - 3 * 3600
        owned = self.repo / "linked"
        source = touch(owned / "a.txt", base)
        outside = self.root / "outside"
        touch(outside / "fresh.txt", base + 600)
        links = {"loop": owned, "out": outside}
        made: list[str] = []
        if os.name == "nt":
            import _winapi

            for name, target in links.items():
                _winapi.CreateJunction(str(target), str(owned / name))
                self.addCleanup(os.rmdir, owned / name)
                self.assertTrue(os.path.isjunction(owned / name))
                made.append(name)
        for name, target in links.items():
            link = owned / f"{name}-symlink"
            try:
                os.symlink(target, link, target_is_directory=True)
            except OSError as exc:
                # Windows without the symlink privilege; the junctions above cover this OS.
                self.assertEqual(os.name, "nt", f"symlink creation failed: {exc}")
                continue
            self.addCleanup(os.unlink, link)
            made.append(link.name)
        self.assertGreaterEqual(len(made), 2)

        self.add("linked", owns=["linked"])
        row = self.row(self.activity(now=base + 3600, member="linked"), "linked")
        self.assertEqual(Path(row["last_file_path"]).resolve(), source.resolve())
        self.assertEqual(row["files_scanned"], 1)
        self.assertFalse(row["truncated"])

    def test_board_state_dir_inside_owned_paths_is_not_walked(self) -> None:
        inner_state = self.repo / "swarm-state"
        init_board(inner_state, title="Inner", board_id="inner")
        add_member(inner_state, board_id="inner", name="owner", brief="Whole repo", owns=["."], owns_root=self.repo)
        add_member(
            inner_state, board_id="inner", name="checker", role="verifier", brief="Verify",
            owns=["swarm-state/verify/logs"], owns_root=self.repo,
        )
        add_member(inner_state, board_id="inner", name="other", brief="Other slice")
        post_message(inner_state, board_id="inner", sender="other", text="progress from another member")

        now = time.time() + 2 * 3600
        own_file = touch(self.repo / "src" / "owner.txt", now - 3 * 3600)
        for path in (inner_state / "boards").rglob("*"):
            if path.is_file():
                os.utime(path, (now - 60, now - 60))
        log = touch(inner_state / "verify" / "logs" / "run.txt", now - 30)

        report = member_activity(inner_state, board_id="inner", now=now)
        owner = self.row(report, "owner")
        self.assertNotEqual(Path(owner["last_file_path"]).resolve(), log.resolve())
        self.assertEqual(Path(owner["last_file_path"]).resolve(), own_file.resolve())
        self.assertTrue(owner["suspected_stall"])
        checker = self.row(report, "checker")
        self.assertEqual(Path(checker["last_file_path"]).resolve(), log.resolve())
        self.assertFalse(checker["suspected_stall"])
        self.assertIn("owner", report["stalled"])
        self.assertNotIn("checker", report["stalled"])


if __name__ == "__main__":
    unittest.main()
