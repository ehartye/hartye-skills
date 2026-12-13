#!/usr/bin/env python3
"""Zero-dependency orchestration CLI for crew-up, herd-cats, and dual-mode agents."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

# Ensure sibling crewlib/ is importable regardless of cwd or symlink/copy location.
_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from crewlib import (  # noqa: E402
    EXIT_OK,
    EXIT_USAGE,
    CrewError,
    UsageError,
)
from crewlib.agents_sync import list_agents, remove_agents, sync_agents, verify_agents  # noqa: E402
from crewlib.board import (  # noqa: E402
    ACTIVITY_MAX_FILES,
    VALID_PARKED_ON,
    VALID_ROLES,
    VALID_STATUSES,
    VALID_WORKSPACES,
    add_member,
    build_snapshot,
    channel_op,
    init_board,
    manage_narrator_files,
    manage_plan,
    manage_view,
    manage_workspace,
    member_activity,
    post_message,
    read_board,
    set_title,
    size_recommendation,
    update_state,
    wait_board,
)
from crewlib.crew import (  # noqa: E402
    ARTIFACT_KINDS,
    EXECUTION_PATHS,
    INTEGRITY_MODES,
    OWNERSHIP_OPS,
    check_integrity,
    ensure_scratch,
    init_crew,
    manage_artifact,
    manage_milestone,
    manage_ownership,
    manage_prompt,
    status_crew,
)
from crewlib.store import (  # noqa: E402
    ensure_state_dir_ignored,
    force_utf8_stdio,
    resolve_state_dir,
    uses_default_state_dir,
)
from crewlib.tui import run_tui  # noqa: E402
from crewlib.webui import serve_board  # noqa: E402


def _parse_bool(val: str) -> bool:
    low = val.strip().lower()
    if low in {"1", "true", "yes", "y"}:
        return True
    if low in {"0", "false", "no", "n"}:
        return False
    raise argparse.ArgumentTypeError(f"Expected boolean true/false, got {val!r}")


def _finite_minutes(val: str) -> float:
    try:
        out = float(val)
    except ValueError:
        raise argparse.ArgumentTypeError(f"Expected a number of minutes, got {val!r}") from None
    if not math.isfinite(out) or out < 0:
        raise argparse.ArgumentTypeError(f"Expected a finite number of minutes >= 0, got {val!r}")
    return out


def _common_parent() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    p.add_argument("--state-dir", default=argparse.SUPPRESS, help="Override state directory (default: $CREWCTL_STATE_DIR or ./.crewctl)")
    p.add_argument("--lock-timeout", type=float, default=argparse.SUPPRESS, help="Advisory file lock timeout in seconds (default: 10)")
    p.add_argument("--json", action="store_true", default=argparse.SUPPRESS, help="Emit machine-readable JSON output")
    return p


def build_parser() -> argparse.ArgumentParser:
    common = _common_parent()
    # No prefix abbreviations anywhere: `--wr` must never mean `--write`, or hook allow-lists that
    # match full option names could be bypassed.
    parser = argparse.ArgumentParser(
        prog="crewctl",
        allow_abbrev=False,
        description="Orchestration CLI for crew-up, herd-cats, and dual-mode agents (Python >= 3.14 stdlib).",
    )
    parser.add_argument("--state-dir", default=None, help="Override state directory (default: $CREWCTL_STATE_DIR or ./.crewctl)")
    parser.add_argument("--lock-timeout", type=float, default=10.0, help="Advisory file lock timeout in seconds (default: 10)")
    parser.add_argument("--json", action="store_true", default=False, help="Emit machine-readable JSON output")

    top_sub = parser.add_subparsers(dest="group", required=True)

    # ------------------------------------------------------------------
    # crew group
    # ------------------------------------------------------------------
    crew_p = top_sub.add_parser("crew", allow_abbrev=False, parents=[common], help="Manage /crew-up sessions, artifacts, ownership, and integrity")
    crew_sub = crew_p.add_subparsers(dest="subcmd", required=True)

    c_init = crew_sub.add_parser("init", allow_abbrev=False, parents=[common], help="Initialize a crew session")
    c_init.add_argument("--goal", required=True)
    c_init.add_argument("--name", default=None)
    c_init.add_argument("--id", dest="crew_id", default=None)
    c_init.add_argument("--workdir", default=None)
    c_init.add_argument("--path", dest="path_mode", choices=EXECUTION_PATHS, default="auto")
    c_init.add_argument("--integrity", choices=INTEGRITY_MODES, default="development")

    c_prompt = crew_sub.add_parser("prompt", allow_abbrev=False, parents=[common], help="Write or approve crew prompt artifact")
    c_prompt.add_argument("--id", required=True)
    c_prompt.add_argument("--approve", action="store_true")
    c_prompt.add_argument("--text-file", default=None)

    c_art = crew_sub.add_parser("artifact", allow_abbrev=False, parents=[common], help="Read or update request/plan/progress artifacts")
    c_art.add_argument("--id", required=True)
    c_art.add_argument("--kind", required=True, choices=ARTIFACT_KINDS)
    c_art.add_argument("--write", default=None)
    c_art.add_argument("--update-status", default=None)

    c_own = crew_sub.add_parser(
        "own",
        allow_abbrev=False,
        parents=[common],
        help="Claim, release, check, or list disjoint file ownership",
        description=(
            "Claim, release, check, or list workdir-relative file ownership ('.' means the whole "
            "workdir). Claims are stored as given. The operation may come before or after --paths."
        ),
    )
    c_own.add_argument("--id", required=True)
    c_own.add_argument("op", nargs="?", choices=OWNERSHIP_OPS, default=None, help="claim | release | check | list")
    c_own.add_argument("--agent", default=None, help="Agent name (required for claim, release and check; filters list)")
    c_own.add_argument("--paths", nargs="*", default=[], help="Workdir-relative paths (not used by list)")

    c_scr = crew_sub.add_parser("scratch", allow_abbrev=False, parents=[common], help="Create and return per-agent scratch directory")
    c_scr.add_argument("--id", required=True)
    c_scr.add_argument("--agent", required=True)

    c_ms = crew_sub.add_parser("milestone", allow_abbrev=False, parents=[common], help="Manage milestone lifecycle and handoffs")
    c_ms.add_argument("--id", required=True)
    c_ms.add_argument("op", choices=["add", "start", "complete", "handoff"])
    c_ms.add_argument("--milestone", default=None)
    c_ms.add_argument("--summary", default=None)

    c_int = crew_sub.add_parser("integrity-check", allow_abbrev=False, parents=[common], help="Run integrity-mode verification checks")
    c_int.add_argument("--id", required=True)
    c_int.add_argument("--target", default=None)
    c_int.add_argument("--evidence-log", default=None)
    c_int.add_argument("--allow-import", action="append", default=[])
    c_int.add_argument(
        "--strict",
        action="store_true",
        help="Fail (ok:false, exit 1) when the target holds source in languages the check cannot scan",
    )

    c_st = crew_sub.add_parser("status", allow_abbrev=False, parents=[common], help="Show crew session status")
    c_st.add_argument("--id", required=True)

    # ------------------------------------------------------------------
    # board group
    # ------------------------------------------------------------------
    board_p = top_sub.add_parser("board", allow_abbrev=False, parents=[common], help="Manage /herd-cats boards, channels, waits, and UIs")
    board_sub = board_p.add_subparsers(dest="subcmd", required=True)

    b_init = board_sub.add_parser("init", allow_abbrev=False, parents=[common], help="Initialize a shared board")
    b_init.add_argument("--id", default=None)
    b_init.add_argument("--title", required=True)
    b_init.add_argument("--coordinator", default="coordinator")

    b_title = board_sub.add_parser("title", allow_abbrev=False, parents=[common], help="Update board title")
    b_title.add_argument("--id", required=True)
    b_title.add_argument("--title", required=True)

    b_add = board_sub.add_parser("add", allow_abbrev=False, parents=[common], help="Add member(s) and post public brief")
    b_add.add_argument("--id", required=True)
    b_add.add_argument("--name", required=True)
    b_add.add_argument("--brief", required=True)
    b_add.add_argument("--role", choices=VALID_ROLES, default="worker")
    b_add.add_argument("--model", default="")
    b_add.add_argument("--workspace", choices=VALID_WORKSPACES, default="inherit")
    b_add.add_argument("--channels", default=None, help="Comma-separated channel names")
    b_add.add_argument("--fork", default=None)
    b_add.add_argument("--parent", default=None)
    b_add.add_argument("--count", type=int, default=None)
    b_add.add_argument("--tasks", default=None, help="Comma-separated slice tasks")
    b_add.add_argument(
        "--owns",
        default=None,
        help=(
            "Comma-separated paths the member owns (applied to every --count/--tasks member). "
            "File changes under them count as activity for `board activity`. "
            "Relative paths are recorded with the current directory as owns_root; `board activity` resolves "
            "them against its --root if given, else the member's share/branch workspace, else owns_root"
        ),
    )

    b_ch = board_sub.add_parser("channel", allow_abbrev=False, parents=[common], help="Manage board channels")
    b_ch.add_argument("--id", required=True)
    b_ch.add_argument("--op", required=True, choices=["create", "subscribe", "unsubscribe", "list", "archive"])
    b_ch.add_argument("--channel", default=None)
    b_ch.add_argument("--topic", default="")
    b_ch.add_argument("--member", default=None)
    b_ch.add_argument("--actor", default="coordinator")

    b_post = board_sub.add_parser("post", allow_abbrev=False, parents=[common], help="Post a message to the board")
    b_post.add_argument("--id", required=True)
    b_post.add_argument("--from", dest="sender", required=True)
    b_post.add_argument("--text", required=True)
    b_post.add_argument("--channel", default=None)

    b_read = board_sub.add_parser("read", allow_abbrev=False, parents=[common], help="Read board posts or member status table")
    b_read.add_argument("--id", required=True)
    b_read.add_argument("--member", default=None)
    b_read.add_argument("--since", type=int, default=0)
    b_read.add_argument("--channel", default=None)
    b_read.add_argument("--limit", type=int, default=200)
    b_read.add_argument("--status", action="store_true")

    b_wait = board_sub.add_parser("wait", allow_abbrev=False, parents=[common], help="Wait for matching board posts")
    b_wait.add_argument("--id", required=True)
    b_wait.add_argument("--member", required=True)
    b_wait.add_argument("--since", type=int, required=True)
    b_wait.add_argument("--mentions-only", type=_parse_bool, default=True)
    b_wait.add_argument("--timeout", type=float, default=180.0)
    b_wait.add_argument("--non-blocking", action="store_true")

    b_state = board_sub.add_parser("state", allow_abbrev=False, parents=[common], help="Update member status, model, or kill")
    b_state.add_argument("--id", required=True)
    b_state.add_argument("--name", required=True)
    b_state.add_argument("--status", choices=VALID_STATUSES, default=None)
    b_state.add_argument("--parked-on", choices=VALID_PARKED_ON, default=None)
    b_state.add_argument("--model", default=None)
    b_state.add_argument("--activity", default=None)
    b_state.add_argument("--cascade-helpers", action="store_true")
    b_state.add_argument(
        "--owns",
        default=None,
        help=(
            "Replace the member's owned paths (comma-separated; \"\" clears them). File changes "
            "under them count as activity for `board activity`. "
            "Relative paths are recorded with the current directory as owns_root; `board activity` resolves "
            "them against its --root if given, else the member's share/branch workspace, else owns_root"
        ),
    )

    b_size = board_sub.add_parser("size", allow_abbrev=False, parents=[common], help="Recommend swarm sizing and verifier policy")
    b_size.add_argument("--files", type=int, required=True)
    b_size.add_argument("--targets", type=int, default=None)
    b_size.add_argument(
        "--coupled",
        action="store_true",
        help="Slices edit coupled directories: 2+ workers move to workspace share (small scope stays 1 worker)",
    )
    b_size.add_argument(
        "--locked",
        action="store_true",
        help=(
            "Slices run overlapping locked build/VCS commands (cargo, bazel, git, hg, or repo-wide "
            "builds): 2+ workers move to workspace share"
        ),
    )
    b_size.add_argument("--readonly", action="store_true", help="Read-only work: always workspace inherit")

    b_plan = board_sub.add_parser("plan", allow_abbrev=False, parents=[common], help="Read or write coordinator plan.json")
    b_plan.add_argument("--id", required=True)
    b_plan.add_argument("--write", default=None)
    b_plan.add_argument("--read", action="store_true")

    b_view = board_sub.add_parser("view", allow_abbrev=False, parents=[common], help="Validate and read/write narrator view.json")
    b_view.add_argument("--id", required=True)
    b_view.add_argument("--write", default=None)
    b_view.add_argument("--read", action="store_true")

    b_nf = board_sub.add_parser("narrator-files", allow_abbrev=False, parents=[common], help="Atomic helper for narrator prefs.md and view.html")
    b_nf.add_argument("--id", required=True)
    b_nf.add_argument("op", choices=["read-prefs", "write-prefs", "save-default-prefs", "write-html", "save-default-html"])
    b_nf.add_argument("--file", default=None)
    b_nf.add_argument("--text", default=None)
    b_nf.add_argument("--home-dir", default=None)

    b_ws = board_sub.add_parser("workspace", allow_abbrev=False, parents=[common], help="Create, land, or cleanup git worktree workspaces")
    b_ws.add_argument("--id", required=True)
    b_ws.add_argument("--name", required=True)
    b_ws.add_argument("op", choices=["create", "land", "cleanup"])
    b_ws.add_argument("--repo", default=None)

    b_snap = board_sub.add_parser("snapshot", allow_abbrev=False, parents=[common], help="Build full derived board snapshot")
    b_snap.add_argument("--id", required=True)

    activity_desc = (
        "Report each member's latest real activity and suspected stalls. Activity is a board "
        "read, a board post, or a file change in the member's owned paths (--owns) or, with none, "
        "in its own share/branch workspace. Idle time counts from the latest of those, but never "
        "from before the member was added or last entered working (for example by waking from a "
        "wait). A member with no owned paths or workspace is judged on reads and posts only "
        "(file_scope none). Read-only: the roster is not rewritten."
    )
    b_act = board_sub.add_parser(
        "activity",
        allow_abbrev=False,
        parents=[common],
        help="Show members' last read/post/owned-file activity and suspected stalls",
        description=activity_desc,
    )
    b_act.add_argument("--id", required=True)
    b_act.add_argument("--member", default=None, help="Report only this member")
    b_act.add_argument("--root", default=None, help="Resolve relative owned paths against this directory instead of each member's recorded root")
    b_act.add_argument(
        "--stall-minutes",
        type=_finite_minutes,
        default=20.0,
        help="A working worker/verifier idle this long is listed in stalled (default: 20)",
    )
    b_act.add_argument(
        "--max-files",
        type=int,
        default=ACTIVITY_MAX_FILES,
        help=f"Cap on files walked per member (default: {ACTIVITY_MAX_FILES}); a capped walk is flagged truncated",
    )

    b_tui = board_sub.add_parser("tui", allow_abbrev=False, parents=[common], help="Open 3-pane terminal board viewer")
    b_tui.add_argument("--id", required=True)
    b_tui.add_argument("--once", action="store_true")
    b_tui.add_argument("--interval", type=float, default=1.0)

    b_serve = board_sub.add_parser("serve", allow_abbrev=False, parents=[common], help="Start localhost web board viewer")
    b_serve.add_argument("--id", required=True)
    b_serve.add_argument("--host", default="127.0.0.1")
    b_serve.add_argument("--port", type=int, default=0)
    b_serve.add_argument("--open", action="store_true")

    # ------------------------------------------------------------------
    # agents group
    # ------------------------------------------------------------------
    ag_p = top_sub.add_parser("agents", allow_abbrev=False, parents=[common], help="List, sync, verify, and remove dual-mode agent definitions")
    ag_sub = ag_p.add_subparsers(dest="subcmd", required=True)

    a_list = ag_sub.add_parser("list", allow_abbrev=False, parents=[common], help="List plugin or synced agents")
    a_list.add_argument("--scope", choices=["plugin", "project", "user"], default="plugin")
    a_list.add_argument("--project-dir", default=None)
    a_list.add_argument("--home-dir", default=None)

    a_sync = ag_sub.add_parser("sync", allow_abbrev=False, parents=[common], help="Sync agents and hooks into project or user scope")
    a_sync.add_argument("--scope", choices=["project", "user"], default="project")
    a_sync.add_argument("--project-dir", default=None)
    a_sync.add_argument("--home-dir", default=None)
    a_sync.add_argument("--dry-run", action="store_true")
    a_sync.add_argument("--force", action="store_true")

    a_ver = ag_sub.add_parser("verify", allow_abbrev=False, parents=[common], help="Verify synced agents and hooks byte-for-byte")
    a_ver.add_argument("--scope", choices=["project", "user"], default="project")
    a_ver.add_argument("--project-dir", default=None)
    a_ver.add_argument("--home-dir", default=None)

    a_rem = ag_sub.add_parser("remove", allow_abbrev=False, parents=[common], help="Remove manifest-tracked synced agents and hooks")
    a_rem.add_argument("--scope", choices=["project", "user"], default="project")
    a_rem.add_argument("--project-dir", default=None)
    a_rem.add_argument("--home-dir", default=None)

    return parser


def _dash(value: Any) -> str:
    return str(value) if value not in (None, "") else "-"


def _print_status_table(result: dict[str, Any]) -> None:
    print(f"Board {result['id']} ({result.get('title', '')}) | head #{result['head']} | killed: {result['killed_count']}")
    print(
        f"{'MEMBER':<16} {'ROLE':<10} {'STATE':<12} {'PARKED':<9} {'READ':<6} {'LAST READ':<19} "
        f"{'POST':<6} {'UNREAD':<6} {'WS':<8} {'CHANNELS':<14} OWNS"
    )
    for m in result["members"]:
        ch = ",".join(m.get("channels") or ["main"])
        owns = ",".join(m.get("owns") or []) or "-"
        print(
            f"{m['name']:<16} {m['role']:<10} {m['state']:<12} {m['parked_on']:<9} "
            f"#{m['last_read_seq']:<5} {_dash(m.get('last_read_time')):<19} "
            f"#{m['last_post_seq']:<5} {m['unread']:<6} {m['workspace_mode']:<8} {ch:<14} {owns}"
        )


def _stall_flag(row: dict[str, Any]) -> str:
    if row.get("suspected_stall"):
        return "STALL"
    if row.get("stall_inconclusive"):
        return "?"
    return "-"


def _print_activity(result: dict[str, Any]) -> None:
    print(
        f"Board {result['id']} activity at {result.get('now', '')} | stall after "
        f"{float(result.get('stall_minutes') or 0):g} min idle (idle since the latest board read, post or "
        "owned/workspace file change, floored at when the member was added or last entered working)"
    )
    print(
        f"{'MEMBER':<16} {'ROLE':<10} {'STATE':<10} {'SCOPE':<9} {'LAST READ':<19} {'LAST POST':<19} "
        f"{'LAST FILE CHANGE':<19} {'IDLE MIN':>8} STALL"
    )
    for m in result.get("members", []):
        idle = m.get("idle_minutes")
        idle_s = f"{idle:.1f}" if isinstance(idle, (int, float)) else "-"
        print(
            f"{m['name']:<16} {m['role']:<10} {m['state']:<10} {m['file_scope']:<9} "
            f"{_dash(m.get('last_read_time')):<19} {_dash(m.get('last_post_time')):<19} "
            f"{_dash(m.get('last_file_change')):<19} {idle_s:>8} {_stall_flag(m)}"
        )
    for m in result.get("members", []):
        details: list[str] = []
        if m.get("owns"):
            details.append("owns " + ", ".join(m["owns"]))
        elif m.get("file_scope") == "workspace":
            details.append(f"workspace {m.get('workspace', '')}")
        if m.get("missing_paths"):
            details.append("missing " + ", ".join(m["missing_paths"]))
        if m.get("last_file_path"):
            details.append(f"last file {m['last_file_path']}")
        if m.get("truncated"):
            details.append(f"walk truncated at {m.get('files_scanned')} files")
        if details:
            print(f"  {m['name']}: " + "; ".join(details))
    stalled = result.get("stalled") or []
    print(f"Stalled: {', '.join(stalled) if stalled else 'none'}")
    inconclusive = result.get("inconclusive") or []
    if inconclusive:
        print(
            f"Inconclusive: {', '.join(inconclusive)} (idle past the threshold but the file walk was "
            "truncated; raise --max-files or narrow --owns)"
        )


def _print_ownership(result: dict[str, Any]) -> None:
    op = result.get("op")
    if op == "list":
        listed: dict[str, list[str]] = result.get("ownership") or {}
        if not listed:
            who = f" for {result['agent']}" if result.get("agent") else ""
            print(f"(no claims recorded{who})")
            return
        for agent in sorted(listed):
            print(agent)
            for path in listed[agent] or []:
                print(f"  {path}")
            if not listed[agent]:
                print("  (no claims)")
        return
    agent = result.get("agent")
    if op == "release":
        released = result.get("released") or []
        print(f"{agent} released {len(released)} claim(s)" + (":" if released else ""))
        for path in released:
            print(f"  {path}")
        return
    paths = result.get("paths") or []
    verb = "claimed" if op == "claim" else "can claim (no conflicts)"
    print(f"{agent} {verb}:")
    for path in paths:
        print(f"  {path}")


def _print_integrity(result: dict[str, Any]) -> None:
    verdict = "PASS" if result.get("ok") else "FAIL"
    strict = " (strict)" if result.get("strict") else ""
    print(f"Integrity check ({result.get('mode', '')}){strict}: {verdict}")
    print(f"Target: {result.get('target', '')}")
    scanned: dict[str, int] = result.get("scanned") or {}
    total = sum(scanned.values())
    counts = ", ".join(f"{lang} {n}" for lang, n in scanned.items())
    print(f"Scanned: {total} file(s) ({counts})")
    unscanned: dict[str, int] = result.get("unscanned") or {}
    print("Not scanned: " + (", ".join(f"{ext} {n}" for ext, n in unscanned.items()) if unscanned else "none"))
    evidence = result.get("evidence_files") or []
    print("Evidence files: " + (", ".join(evidence) if evidence else "none"))
    patterns: dict[str, list[str]] = result.get("patterns") or {}
    if patterns:
        print("Patterns: " + "; ".join(f"{group}: {', '.join(codes) or '-'}" for group, codes in patterns.items()))
    for warning in result.get("warnings") or []:
        print(f"Warning: {warning}")
    findings = result.get("findings") or []
    print(f"Findings: {len(findings)}")
    for f in findings:
        loc = f.get("file", "")
        if f.get("line"):
            loc = f"{loc}:{f['line']}"
        print(f"  {loc} [{f.get('code', '')}] {f.get('detail', '')}")


def _print_size(result: dict[str, Any]) -> None:
    print(f"Workers: {result['workers']} ({result['mode']})")
    print(f"Workspace: {result['workspace']}")
    print(f"Monitor: {'yes' if result.get('monitor') else 'no'} | Verifier: {'yes' if result.get('verifier') else 'no'}")
    print(f"Verifier rule: {result.get('verifier_rule', '')}")
    print(f"Rationale: {result.get('rationale', '')}")


def _print_human(result: dict[str, Any], group: str, subcmd: str) -> None:
    if group == "board" and subcmd == "read":
        if "members" in result:
            _print_status_table(result)
            return
        for m in result.get("messages", []):
            ch = f" #{m['channel']}" if m.get("channel") else ""
            print(f"#{m['seq']} [{m.get('time', '')}] @{m.get('agent')}{ch}: {m.get('text', '')}")
        if not result.get("messages"):
            print(f"(no messages after #{result.get('since', 0)}; head=#{result.get('head', 0)})")
        return

    if group == "board" and subcmd == "activity":
        _print_activity(result)
        return

    if group == "board" and subcmd == "size":
        _print_size(result)
        return

    if group == "crew" and subcmd == "own":
        _print_ownership(result)
        return

    if group == "crew" and subcmd == "integrity-check":
        _print_integrity(result)
        return

    if group == "crew" and subcmd == "scratch":
        print(result["scratch_dir"])
        return

    print(json.dumps(result, indent=2, ensure_ascii=False))


# Commands that never read or write the state directory.
_STATELESS_GROUPS = frozenset({"agents"})
_STATELESS_COMMANDS = frozenset({("board", "size")})


def _uses_state(args: argparse.Namespace) -> bool:
    return args.group not in _STATELESS_GROUPS and (args.group, args.subcmd) not in _STATELESS_COMMANDS


def _csv_list(value: str | None) -> list[str] | None:
    """Split a comma-separated flag; None when the flag was not given, [] for an empty string."""
    if value is None:
        return None
    return [item.strip() for item in value.split(",") if item.strip()]


def _normalize_own_args(args: argparse.Namespace) -> None:
    """Accept `crew own ... --paths p q <op>`: the op may follow --paths.

    `--paths` is greedy, so an op typed after it lands in the path list. Only when no op was given
    elsewhere, the final --paths token is exactly an op name, AND at least one path precedes it is
    it taken as the op. A lone `--paths release` stays a missing-op error rather than silently
    releasing every claim.
    """
    if args.op is None and len(args.paths) >= 2 and args.paths[-1] in OWNERSHIP_OPS:
        args.op = args.paths.pop()
    if args.op is None:
        raise UsageError(
            f"crew own needs an operation ({'|'.join(OWNERSHIP_OPS)}); give it before --paths, "
            "e.g. crew own --id <crew> claim --agent <name> --paths <p> ..."
        )
    # Argument checks run here, before the state directory is touched, so a bad call creates nothing.
    if args.op == "list":
        if args.paths:
            raise UsageError("--paths is not used by own list")
        return
    if not args.agent:
        raise UsageError(f"--agent is required for own {args.op}")
    if args.op in {"claim", "check"} and not args.paths:
        raise UsageError(f"--paths is required for own {args.op}")


def dispatch(args: argparse.Namespace) -> dict[str, Any]:
    if args.group == "crew" and args.subcmd == "own":
        _normalize_own_args(args)
    state_dir = resolve_state_dir(args.state_dir)
    lt = float(args.lock_timeout)

    # The default ./.crewctl usually sits inside a working tree; make it ignore itself before any
    # library call creates files there. Directories chosen via --state-dir or $CREWCTL_STATE_DIR
    # are the user's and are left alone.
    if _uses_state(args) and uses_default_state_dir(args.state_dir):
        ensure_state_dir_ignored(state_dir)

    if args.group == "crew":
        if args.subcmd == "init":
            return init_crew(
                state_dir,
                goal=args.goal,
                name=args.name,
                workdir=args.workdir,
                path_mode=args.path_mode,
                integrity=args.integrity,
                crew_id=args.crew_id,
                lock_timeout=lt,
            )
        if args.subcmd == "prompt":
            return manage_prompt(state_dir, crew_id=args.id, approve=args.approve, text_file=args.text_file, lock_timeout=lt)
        if args.subcmd == "artifact":
            return manage_artifact(
                state_dir,
                crew_id=args.id,
                kind=args.kind,
                write_file=args.write,
                update_status=args.update_status,
                lock_timeout=lt,
            )
        if args.subcmd == "own":
            return manage_ownership(state_dir, crew_id=args.id, op=args.op, agent=args.agent, paths=args.paths, lock_timeout=lt)
        if args.subcmd == "scratch":
            return ensure_scratch(state_dir, crew_id=args.id, agent=args.agent, lock_timeout=lt)
        if args.subcmd == "milestone":
            return manage_milestone(
                state_dir,
                crew_id=args.id,
                op=args.op,
                milestone_id=args.milestone,
                summary=args.summary,
                lock_timeout=lt,
            )
        if args.subcmd == "integrity-check":
            return check_integrity(
                state_dir,
                crew_id=args.id,
                target_dir=args.target,
                evidence_log=args.evidence_log,
                allow_imports=args.allow_import,
                strict=args.strict,
            )
        if args.subcmd == "status":
            return status_crew(state_dir, crew_id=args.id)

    if args.group == "board":
        if args.subcmd == "init":
            return init_board(state_dir, title=args.title, board_id=args.id, coordinator=args.coordinator, lock_timeout=lt)
        if args.subcmd == "title":
            return set_title(state_dir, board_id=args.id, title=args.title, lock_timeout=lt)
        if args.subcmd == "add":
            ch_list = [c.strip() for c in args.channels.split(",") if c.strip()] if args.channels else None
            task_list = [t.strip() for t in args.tasks.split(",") if t.strip()] if args.tasks is not None else None
            return add_member(
                state_dir,
                board_id=args.id,
                name=args.name,
                brief=args.brief,
                role=args.role,
                model=args.model,
                workspace=args.workspace,
                channels=ch_list,
                fork=args.fork,
                parent=args.parent,
                count=args.count,
                tasks=task_list,
                owns=_csv_list(args.owns),
                lock_timeout=lt,
            )
        if args.subcmd == "channel":
            return channel_op(
                state_dir,
                board_id=args.id,
                op=args.op,
                channel=args.channel,
                topic=args.topic,
                member=args.member,
                actor=args.actor,
                lock_timeout=lt,
            )
        if args.subcmd == "post":
            return post_message(state_dir, board_id=args.id, sender=args.sender, text=args.text, channel=args.channel, lock_timeout=lt)
        if args.subcmd == "read":
            return read_board(
                state_dir,
                board_id=args.id,
                member=args.member,
                since=args.since,
                channel=args.channel,
                limit=args.limit,
                status=args.status,
                lock_timeout=lt,
            )
        if args.subcmd == "wait":
            return wait_board(
                state_dir,
                board_id=args.id,
                member=args.member,
                since=args.since,
                mentions_only=args.mentions_only,
                timeout=args.timeout,
                non_blocking=args.non_blocking,
                lock_timeout=lt,
            )
        if args.subcmd == "state":
            return update_state(
                state_dir,
                board_id=args.id,
                name=args.name,
                status=args.status,
                parked_on=args.parked_on,
                model=args.model,
                activity=args.activity,
                cascade_helpers=args.cascade_helpers,
                owns=_csv_list(args.owns),
                lock_timeout=lt,
            )
        if args.subcmd == "size":
            return size_recommendation(
                files=args.files,
                targets=args.targets,
                coupled=args.coupled,
                readonly=args.readonly,
                locked=args.locked,
            )
        if args.subcmd == "plan":
            return manage_plan(state_dir, board_id=args.id, write_file=args.write, read=args.read, lock_timeout=lt)
        if args.subcmd == "view":
            return manage_view(state_dir, board_id=args.id, write_file=args.write, read=args.read, lock_timeout=lt)
        if args.subcmd == "narrator-files":
            return manage_narrator_files(
                state_dir,
                board_id=args.id,
                op=args.op,
                file_path=args.file,
                text=args.text,
                home_dir=args.home_dir,
                lock_timeout=lt,
            )
        if args.subcmd == "workspace":
            return manage_workspace(state_dir, board_id=args.id, name=args.name, op=args.op, repo=args.repo, lock_timeout=lt)
        if args.subcmd == "snapshot":
            return build_snapshot(state_dir, board_id=args.id, lock_timeout=lt)
        if args.subcmd == "activity":
            return member_activity(
                state_dir,
                board_id=args.id,
                member=args.member,
                root=args.root,
                stall_minutes=args.stall_minutes,
                max_files=args.max_files,
                lock_timeout=lt,
            )
        if args.subcmd == "tui":
            if args.json:
                return build_snapshot(state_dir, board_id=args.id, lock_timeout=lt)
            return run_tui(state_dir, board_id=args.id, once=args.once, interval=args.interval, lock_timeout=lt)
        if args.subcmd == "serve":
            return serve_board(
                state_dir,
                board_id=args.id,
                host=args.host,
                port=args.port,
                open_browser=args.open,
                lock_timeout=lt,
            )

    if args.group == "agents":
        if args.subcmd == "list":
            return list_agents(scope=args.scope, project_dir=args.project_dir, home_dir=args.home_dir)
        if args.subcmd == "sync":
            return sync_agents(
                scope=args.scope,
                project_dir=args.project_dir,
                home_dir=args.home_dir,
                dry_run=args.dry_run,
                force=args.force,
            )
        if args.subcmd == "verify":
            return verify_agents(scope=args.scope, project_dir=args.project_dir, home_dir=args.home_dir)
        if args.subcmd == "remove":
            return remove_agents(scope=args.scope, project_dir=args.project_dir, home_dir=args.home_dir)

    raise UsageError(f"Unsupported command {args.group} {args.subcmd}")


def main(argv: list[str] | None = None) -> int:
    # Before anything prints (argparse help/errors included): UTF-8 regardless of code page.
    force_utf8_stdio()
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        code = int(exc.code) if isinstance(exc.code, int) else EXIT_USAGE
        return EXIT_USAGE if code != 0 else EXIT_OK

    want_json = bool(getattr(args, "json", False))
    try:
        result = dispatch(args)
    except CrewError as exc:
        if want_json:
            payload = {"ok": False, "error": str(exc), "exit_code": exc.exit_code}
            if exc.data:
                payload.update(exc.data)
            print(json.dumps(payload, indent=2, ensure_ascii=False))
        else:
            if args.group == "crew" and args.subcmd == "integrity-check" and exc.data.get("findings") is not None:
                # A failed check still says what it scanned before naming the failure.
                _print_integrity(exc.data)
            print(f"Error: {exc}", file=sys.stderr)
        return exc.exit_code
    except Exception as exc:
        if want_json:
            print(json.dumps({"ok": False, "error": str(exc), "exit_code": 1}, indent=2, ensure_ascii=False))
        else:
            print(f"Error: {exc}", file=sys.stderr)
        return 1

    if args.group == "board" and args.subcmd == "tui" and not want_json:
        return EXIT_OK

    if want_json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        _print_human(result, args.group, args.subcmd)
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
