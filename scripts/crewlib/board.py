"""Swarm/herd-cats shared board, channel visibility, mentions, wait, and snapshot engine."""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import subprocess
import time
import unicodedata
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Iterator

from . import UsageError, ValidationError, WaitTimeoutError
from .store import (
    RESERVED_CHANNELS,
    VIEW_ITEM_ID_RE,
    append_jsonl,
    atomic_write_json,
    atomic_write_text,
    is_contained_path,
    read_json_file,
    read_jsonl,
    resolve_crewctl_home,
    session_lock,
    slugify,
    validate_channel_name,
    validate_id,
    validate_member_name,
)

MAIN = "main"
ALL = "*"
ROLE_WORKER_NAME_RE = re.compile(r"^(?:narrator|monitor)(?:-\d+)?$")
NARRATOR_RE = re.compile(r"^narrator(?:-(\d+))?$")
ALL_BY_ROLE = frozenset({"coordinator", "narrator", "monitor"})
VALID_ROLES = ("worker", "verifier", "monitor", "narrator")
VALID_WORKSPACES = ("inherit", "share", "branch")
VALID_STATUSES = ("waiting", "working", "stopped", "killed", "quota_paused")
VALID_PARKED_ON = ("mentions", "anything")

VIEW_MAX_BYTES = 64 * 1024
HTML_MAX_BYTES = 48 * 1024
MAX_POSTED_FRAMES = 24
MAX_FRAME_BYTES = 8 * 1024 * 1024
STUCK_MS = 10 * 60 * 1000

WS_STATES = frozenset({"queued", "active", "blocked", "review", "done", "failed"})
ATT_KINDS = frozenset({"decision", "failure", "review", "stuck", "quota", "error", "fyi"})
SEVERITIES = frozenset({"high", "med", "low"})

SHOT_RE = re.compile(
    r"^\s*(?:[-*]\s*)?screenshot:\s*`?([^\s`|]+\.(?:png|jpe?g|webp))`?\s*(?:\|\s*(.+?))?\s*$",
    re.IGNORECASE | re.MULTILINE,
)


def _local_time_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _board_time_ms(t: str | None) -> int | None:
    if not t or not isinstance(t, str):
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%SZ"):
        try:
            dt = datetime.strptime(t, fmt)
            return int(dt.timestamp() * 1000)
        except ValueError:
            continue
    try:
        dt = datetime.fromisoformat(t.replace("Z", "+00:00"))
        return int(dt.timestamp() * 1000)
    except ValueError:
        return None


def board_dir(state_dir: Path, board_id: str) -> Path:
    validate_id(board_id, "board_id")
    return state_dir / "boards" / board_id


def _load_roster(bdir: Path) -> dict[str, Any]:
    data = read_json_file(bdir / "members.json")
    if not isinstance(data, dict) or not isinstance(data.get("members"), dict):
        raise UsageError(f"Board not found at {bdir}")
    return data


def _save_roster(bdir: Path, roster: dict[str, Any]) -> None:
    atomic_write_json(bdir / "members.json", roster)


@contextmanager
def _read_lock(bdir: Path, lock_timeout: float) -> Iterator[None]:
    """Board lock for read-only paths.

    Every member read rewrites members.json, so an unlocked reader can race the
    replace and see no roster. A missing board is reported without creating its
    directory (``session_lock`` would create it).
    """
    if not bdir.is_dir():
        raise UsageError(f"Board not found at {bdir}")
    with session_lock(bdir, timeout=lock_timeout):
        yield


# ---------------------------------------------------------------------------
# Mentions & Channel visibility (exact port of channels.mjs)
# ---------------------------------------------------------------------------


def _is_name_rune(ch: str) -> bool:
    if not ch:
        return False
    if ch in ("_", "-"):
        return True
    cat = unicodedata.category(ch)
    return cat.startswith("L") or cat == "Nd"


def _named_token(lower_text: str, lower_name: str) -> bool:
    if not lower_name:
        return False
    idx = lower_text.find("@")
    while idx >= 0:
        if idx > 0 and _is_name_rune(lower_text[idx - 1]):
            idx = lower_text.find("@", idx + 1)
            continue
        start = idx + 1
        if lower_text.startswith(lower_name, start):
            end = start + len(lower_name)
            if end >= len(lower_text) or not _is_name_rune(lower_text[end]):
                return True
        idx = lower_text.find("@", idx + 1)
    return False


def _named(lower_text: str, lower_name: str) -> bool:
    if _named_token(lower_text, lower_name):
        return True
    m = re.match(r"^(.+)-\d+$", lower_name)
    return _named_token(lower_text, m.group(1)) if m else False


def mentions_of(text: str, names: list[str]) -> dict[str, Any]:
    lower = str(text or "").lower()
    return {
        "mentions": [n for n in names if _named(lower, str(n).lower())],
        "all": _named(lower, "all"),
    }


def mentions(text: str, name: str) -> bool:
    lower = str(text or "").lower()
    return _named(lower, str(name or "").lower()) or _named(lower, "all")


def channel_of(msg: dict[str, Any]) -> str:
    ch = msg.get("channel")
    return ch if isinstance(ch, str) and ch else MAIN


def control_of(msg: dict[str, Any]) -> dict[str, Any] | None:
    ctrl = msg.get("control")
    return ctrl if isinstance(ctrl, dict) else None


def role_of(name: str, m: dict[str, Any] | None) -> str:
    r = m.get("role", "") if isinstance(m, dict) else ""
    if isinstance(r, str) and r and r != "worker":
        return r
    match = re.match(r"^(narrator|monitor)(?:-\d+)?$", str(name or ""))
    return match.group(1) if match else (r if isinstance(r, str) else "")


def is_role_worker(name: str, m: dict[str, Any] | None) -> bool:
    r = role_of(name, m)
    return bool((r and r not in {"worker", "coordinator", "verifier"}) or ROLE_WORKER_NAME_RE.match(str(name or "")))


def effective_channels(role: str, stored_set: list[str] | None, name: str = "") -> list[str]:
    if isinstance(stored_set, list):
        return stored_set
    if role in ALL_BY_ROLE:
        return [ALL]
    if (not role or role == "worker") and ROLE_WORKER_NAME_RE.match(str(name or "")):
        return [ALL]
    return []


def _touches(msg: dict[str, Any], name: str) -> bool:
    c = control_of(msg)
    return bool(
        c
        and c.get("op") in ("subscribe", "unsubscribe")
        and isinstance(c.get("members"), list)
        and name in c["members"]
    )


def _stored_set(mapping: Any, name: str) -> list[str] | None:
    if isinstance(mapping, dict):
        v = mapping.get(name)
        if isinstance(v, list):
            return [str(x) for x in v]
    return None


def channels_at(name: str, current: list[str] | None, msgs: list[dict[str, Any]]) -> list[list[str] | None]:
    cur_set = list(current) if isinstance(current, list) else None
    for m in msgs:
        if _touches(m, name):
            cur_set = _stored_set(control_of(m).get("prev"), name)  # type: ignore[union-attr]
            break
    out: list[list[str] | None] = []
    for m in msgs:
        if _touches(m, name):
            cur_set = _stored_set(control_of(m).get("next"), name)  # type: ignore[union-attr]
        out.append(cur_set)
    return out


def channel_mentions(text: str) -> list[str]:
    lower = str(text or "").lower()
    out: list[str] = []
    idx = lower.find("@#")
    while idx >= 0:
        if idx > 0 and _is_name_rune(lower[idx - 1]):
            idx = lower.find("@#", idx + 2)
            continue
        j = idx + 2
        while j < len(lower) and _is_name_rune(lower[j]):
            j += 1
        name = lower[idx + 2 : j]
        if (name == MAIN or (re.fullmatch(r"[a-z][a-z0-9-]{0,23}", name) and name not in RESERVED_CHANNELS)) and name not in out:
            out.append(name)
        idx = lower.find("@#", idx + 2)
    return out


def mentions_in(text: str, name: str, eff_set: list[str], active_fn: Any) -> bool:
    if mentions(text, name):
        return True
    if active_fn is None:
        return False
    has_all = ALL in eff_set
    return any(c != MAIN and (has_all or c in eff_set) and active_fn(c) for c in channel_mentions(text))


def active_at(registry: list[dict[str, Any]], msgs: list[dict[str, Any]]) -> list[Any]:
    reg = {c["name"]: c for c in registry if isinstance(c, dict) and "name" in c}
    if not reg:
        return [None for _ in msgs]
    created: dict[str, int] = {}
    archived: dict[str, int] = {}
    for m in msgs:
        c = control_of(m)
        if not c:
            continue
        ch = c.get("channel")
        if not isinstance(ch, str):
            continue
        seq = int(m.get("seq") or 0)
        if c.get("op") == "create":
            created[ch] = seq
        elif c.get("op") == "archive":
            archived[ch] = seq

    def _make_fn(seq: int) -> Any:
        def _active(ch_name: str) -> bool:
            ch = reg.get(ch_name)
            if not ch:
                return False
            if ch_name in created and seq < created[ch_name]:
                return False
            if ch.get("archived"):
                return ch_name in archived and seq < archived[ch_name]
            return True

        return _active

    return [_make_fn(int(m.get("seq") or 0)) for m in msgs]


def sees_in(name: str, eff_set: list[str], msg: dict[str, Any], active_fn: Any) -> bool:
    ch = channel_of(msg)
    if ch == MAIN or msg.get("agent") == name:
        return True
    if ALL in eff_set or ch in eff_set:
        return True
    return mentions_in(msg.get("text", ""), name, eff_set, active_fn)


def counts_unread(msg: dict[str, Any]) -> bool:
    return control_of(msg) is None


def member_view(
    name: str,
    role: str,
    current: list[str] | None,
    msgs: list[dict[str, Any]],
    registry: list[dict[str, Any]],
) -> dict[str, list[bool]]:
    sets = channels_at(name, current, msgs)
    active_fns = active_at(registry, msgs)
    visible = [
        sees_in(name, effective_channels(role, sets[i], name), m, active_fns[i])
        for i, m in enumerate(msgs)
    ]
    unread = [visible[i] and counts_unread(m) for i, m in enumerate(msgs)]
    return {"visible": visible, "unread": unread}


def channel_registry(msgs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_name: dict[str, dict[str, Any]] = {}
    for m in msgs:
        c = control_of(m)
        if not c or not isinstance(c.get("channel"), str) or not c["channel"]:
            continue
        ch_name = c["channel"]
        if c.get("op") == "create" and ch_name not in by_name:
            by_name[ch_name] = {
                "name": ch_name,
                "topic": c.get("topic", "") if isinstance(c.get("topic"), str) else "",
                "created_by": str(m.get("agent") or ""),
                "archived": False,
            }
        elif c.get("op") == "archive":
            entry = by_name.get(ch_name) or {
                "name": ch_name,
                "topic": "",
                "created_by": "",
                "archived": False,
            }
            entry["archived"] = True
            by_name[ch_name] = entry
    return list(by_name.values())


def current_channels(name: str, stored: list[str] | None, msgs: list[dict[str, Any]]) -> list[str] | None:
    for m in reversed(msgs):
        if _touches(m, name):
            return _stored_set(control_of(m).get("next"), name)  # type: ignore[union-attr]
    return list(stored) if isinstance(stored, list) else None


def visible_unread(
    name: str,
    role: str,
    current: list[str] | None,
    msgs: list[dict[str, Any]],
    last_read: int,
    registry: list[dict[str, Any]],
) -> int:
    unread_flags = member_view(name, role, current, msgs, registry)["unread"]
    return sum(
        1 for i, m in enumerate(msgs) if unread_flags[i] and int(m.get("seq") or 0) > last_read
    )


# ---------------------------------------------------------------------------
# Board CLI commands
# ---------------------------------------------------------------------------


def init_board(
    state_dir: Path,
    *,
    title: str,
    board_id: str | None = None,
    coordinator: str = "coordinator",
    lock_timeout: float = 10.0,
) -> dict[str, Any]:
    if not title or not title.strip():
        raise UsageError("--title must be non-empty")
    bid = validate_id(board_id or slugify(title), "board_id")
    validate_member_name(coordinator, allow_coordinator=True)
    bdir = board_dir(state_dir, bid)
    with session_lock(bdir, timeout=lock_timeout):
        if (bdir / "members.json").is_file():
            raise ValidationError(f"Board {bid!r} already exists")
        roster: dict[str, Any] = {
            "version": 1,
            "id": bid,
            "title": title.strip(),
            "coordinator": coordinator,
            "members": {
                coordinator: {
                    "conversation_id": bid,
                    "role": "coordinator",
                    "model": "",
                    "status": "working",
                    "wake_mode": "working",
                    "parked_on": "mentions",
                    "wait_since": 0,
                    "last_read_seq": 0,
                    "last_nudged_seq": 0,
                    "last_park_blocked_seq": 0,
                    "killed": False,
                    "workspace_mode": "inherit",
                    "workspace": "",
                    "channels": None,
                    "parent": None,
                    "forked_from": None,
                    "activity": "",
                }
            },
        }
        _save_roster(bdir, roster)
        if not (bdir / "board.jsonl").exists():
            atomic_write_text(bdir / "board.jsonl", "")
    return {"ok": True, "id": bid, "title": roster["title"], "board_dir": str(bdir)}


def set_title(
    state_dir: Path,
    *,
    board_id: str,
    title: str,
    lock_timeout: float = 10.0,
) -> dict[str, Any]:
    if not title or not title.strip():
        raise UsageError("--title must be non-empty")
    bdir = board_dir(state_dir, board_id)
    with session_lock(bdir, timeout=lock_timeout):
        roster = _load_roster(bdir)
        roster["title"] = title.strip()
        _save_roster(bdir, roster)
    return {"ok": True, "id": board_id, "title": roster["title"]}


def _clean_owns(owns: list[str] | None) -> list[str]:
    """Owned paths as given: whitespace trimmed, empty entries and repeats dropped, case untouched."""
    out: list[str] = []
    for item in owns or []:
        text = str(item).strip()
        if text and text not in out:
            out.append(text)
    return out


def _resolve_owns_root(owns_root: str | Path | None) -> str:
    """Directory relative owned paths resolve against: the given root, else the cwd at call time."""
    base = Path(owns_root).expanduser() if owns_root else Path.cwd()
    return str(base.resolve())


def add_member(
    state_dir: Path,
    *,
    board_id: str,
    name: str,
    brief: str,
    role: str = "worker",
    model: str = "",
    workspace: str = "inherit",
    channels: list[str] | None = None,
    fork: str | None = None,
    parent: str | None = None,
    count: int | None = None,
    tasks: list[str] | None = None,
    owns: list[str] | None = None,
    owns_root: str | Path | None = None,
    lock_timeout: float = 10.0,
) -> dict[str, Any]:
    if role not in VALID_ROLES:
        raise UsageError(f"Invalid role {role!r}; expected one of {VALID_ROLES}")
    if workspace not in VALID_WORKSPACES:
        raise UsageError(f"Invalid workspace {workspace!r}; expected one of {VALID_WORKSPACES}")
    if count is not None and tasks is not None:
        raise UsageError("Pass either --count or --tasks, not both")
    if count is not None and count < 1:
        raise UsageError("--count must be >= 1")
    if tasks is not None and len(tasks) == 0:
        raise UsageError("--tasks must not be empty")
    if not brief or not brief.strip():
        raise UsageError("--brief must be non-empty")

    validate_member_name(name, allow_coordinator=False)
    owned = _clean_owns(owns)
    owned_root = _resolve_owns_root(owns_root)
    if count is not None:
        targets = [(f"{name}-{i}", brief.strip()) for i in range(1, count + 1)]
    elif tasks is not None:
        targets = [
            (f"{name}-{i + 1}", f"{brief.strip()}\n\nSlice: {task.strip()}")
            for i, task in enumerate(tasks)
        ]
    else:
        targets = [(name, brief.strip())]

    for tname, _ in targets:
        validate_member_name(tname, allow_coordinator=False)

    bdir = board_dir(state_dir, board_id)
    with session_lock(bdir, timeout=lock_timeout):
        roster = _load_roster(bdir)
        members: dict[str, Any] = roster["members"]
        coord_name = roster.get("coordinator", "coordinator")
        msgs = read_jsonl(bdir / "board.jsonl")
        reg = channel_registry(msgs)
        reg_by_name = {c["name"]: c for c in reg}

        if fork is not None and fork not in members:
            raise UsageError(f"--fork target {fork!r} not on roster")
        if parent is not None and parent not in members:
            raise UsageError(f"--parent {parent!r} not on roster")

        for tname, _ in targets:
            existing = members.get(tname)
            if existing is not None:
                if existing.get("killed"):
                    raise ValidationError(f"Member name {tname!r} was killed and cannot be reused")
                raise ValidationError(f"Member {tname!r} already exists on the board")

        eff_channels: list[str] | None = None
        if channels:
            clean_chans: list[str] = []
            for c in channels:
                c_norm = c.strip().lower()
                if not c_norm or c_norm == MAIN:
                    continue
                if c_norm not in reg_by_name:
                    raise ValidationError(f"Channel {c_norm!r} does not exist; create it first")
                if reg_by_name[c_norm].get("archived"):
                    raise ValidationError(f"Channel {c_norm!r} is archived")
                if c_norm not in clean_chans:
                    clean_chans.append(c_norm)
            eff_channels = clean_chans or None
        elif parent and isinstance(members[parent].get("channels"), list):
            eff_channels = list(members[parent]["channels"])

        post_channel = eff_channels[0] if eff_channels else MAIN
        sender = parent or coord_name
        next_seq = (max((int(m.get("seq") or 0) for m in msgs), default=0)) + 1
        posted: list[dict[str, Any]] = []
        now = _local_time_str()

        for tname, tbrief in targets:
            msg: dict[str, Any] = {
                "seq": next_seq,
                "agent": sender,
                "text": f"@{tname} {tbrief}",
                "time": now,
            }
            if post_channel != MAIN:
                msg["channel"] = post_channel
            append_jsonl(bdir / "board.jsonl", msg)
            posted.append(msg)
            next_seq += 1

        head_seq = next_seq - 1
        added_names: list[str] = []
        for tname, _ in targets:
            members[tname] = {
                "conversation_id": f"{board_id}:{tname}",
                "role": role,
                "model": model or "",
                "status": "working",
                "wake_mode": "working",
                "parked_on": "mentions",
                "wait_since": 0,
                "last_read_seq": head_seq,
                "last_nudged_seq": 0,
                "last_park_blocked_seq": 0,
                "killed": False,
                "workspace_mode": workspace,
                "workspace": "",
                "channels": list(eff_channels) if eff_channels is not None else None,
                "parent": parent,
                "forked_from": fork,
                "activity": "",
                "owns": list(owned),
                "owns_root": owned_root,
                "added_time": now,
                "working_since": now,
                "last_read_time": "",
            }
            added_names.append(tname)
        _save_roster(bdir, roster)

    return {
        "ok": True,
        "id": board_id,
        "added": added_names,
        "role": role,
        "workspace_mode": workspace,
        "channels": eff_channels,
        "owns": owned,
        "owns_root": owned_root,
        "posted": posted,
        "head": head_seq,
    }


def channel_op(
    state_dir: Path,
    *,
    board_id: str,
    op: str,
    channel: str | None = None,
    topic: str = "",
    member: str | None = None,
    actor: str = "coordinator",
    lock_timeout: float = 10.0,
) -> dict[str, Any]:
    if op not in {"create", "subscribe", "unsubscribe", "list", "archive"}:
        raise UsageError(f"Invalid channel op {op!r}")
    bdir = board_dir(state_dir, board_id)
    with session_lock(bdir, timeout=lock_timeout):
        roster = _load_roster(bdir)
        members = roster["members"]
        msgs = read_jsonl(bdir / "board.jsonl")
        reg = channel_registry(msgs)
        reg_by_name = {c["name"]: c for c in reg}

        if op == "list":
            counts: dict[str, int] = {}
            for cname in reg_by_name:
                counts[cname] = 0
            for mname, m in members.items():
                if m.get("killed"):
                    continue
                cur = current_channels(mname, m.get("channels"), msgs)
                eff = effective_channels(role_of(mname, m), cur, mname)
                for cname in reg_by_name:
                    if ALL in eff or cname in eff:
                        counts[cname] += 1
            out = [{**c, "subscribers": counts.get(c["name"], 0)} for c in reg]
            return {"ok": True, "id": board_id, "op": "list", "channels": out}

        if not channel:
            raise UsageError(f"--channel is required for channel {op}")
        ch_name = validate_channel_name(channel, allow_main=False)
        if actor not in members and actor != roster.get("coordinator", "coordinator"):
            raise UsageError(f"Actor {actor!r} not on roster")
        next_seq = (max((int(m.get("seq") or 0) for m in msgs), default=0)) + 1
        now = _local_time_str()

        if op == "create":
            if ch_name in reg_by_name:
                raise ValidationError(f"Channel #{ch_name} already exists")
            ctrl = {"op": "create", "channel": ch_name, "topic": topic.strip()}
            msg = {
                "seq": next_seq,
                "agent": actor,
                "text": f"[channel] @{actor} created #{ch_name}" + (f" ({topic.strip()})" if topic.strip() else ""),
                "time": now,
                "channel": ch_name,
                "control": ctrl,
            }
            append_jsonl(bdir / "board.jsonl", msg)
            return {"ok": True, "op": "create", "channel": ch_name, "seq": next_seq}

        if ch_name not in reg_by_name:
            raise UsageError(f"Channel #{ch_name} does not exist")

        if op == "archive":
            if reg_by_name[ch_name].get("archived"):
                raise ValidationError(f"Channel #{ch_name} is already archived")
            ctrl = {"op": "archive", "channel": ch_name}
            msg = {
                "seq": next_seq,
                "agent": actor,
                "text": f"[channel] @{actor} archived #{ch_name}",
                "time": now,
                "channel": ch_name,
                "control": ctrl,
            }
            append_jsonl(bdir / "board.jsonl", msg)
            return {"ok": True, "op": "archive", "channel": ch_name, "seq": next_seq}

        # subscribe / unsubscribe
        if not member:
            raise UsageError(f"--member is required for channel {op}")
        if member not in members:
            raise UsageError(f"Member {member!r} not on roster")
        m_obj = members[member]
        if m_obj.get("killed"):
            raise ValidationError(f"Member {member!r} is killed")

        prev_set = current_channels(member, m_obj.get("channels"), msgs)
        base_list = list(prev_set) if isinstance(prev_set, list) else []
        if op == "subscribe":
            if reg_by_name[ch_name].get("archived"):
                raise ValidationError(f"Cannot subscribe to archived channel #{ch_name}")
            next_list = base_list if ch_name in base_list else [*base_list, ch_name]
        else:
            next_list = [c for c in base_list if c != ch_name]

        ctrl = {
            "op": op,
            "channel": ch_name,
            "members": [member],
            "prev": {member: prev_set},
            "next": {member: next_list},
        }
        verb = "subscribed" if op == "subscribe" else "unsubscribed"
        msg = {
            "seq": next_seq,
            "agent": actor,
            "text": f"[channel] {member} {verb} #{ch_name}",
            "time": now,
            "channel": ch_name,
            "control": ctrl,
        }
        append_jsonl(bdir / "board.jsonl", msg)
        m_obj["channels"] = next_list
        _save_roster(bdir, roster)
        return {"ok": True, "op": op, "channel": ch_name, "member": member, "channels": next_list, "seq": next_seq}


def post_message(
    state_dir: Path,
    *,
    board_id: str,
    sender: str,
    text: str,
    channel: str | None = None,
    lock_timeout: float = 10.0,
) -> dict[str, Any]:
    if not text or not text.strip():
        raise UsageError("--text must be non-empty")
    if MAIN in channel_mentions(text):
        raise ValidationError("@#main is refused; use @all instead")

    bdir = board_dir(state_dir, board_id)
    with session_lock(bdir, timeout=lock_timeout):
        roster = _load_roster(bdir)
        members = roster["members"]
        if sender not in members:
            raise UsageError(f"Sender {sender!r} not on roster")
        m_obj = members[sender]
        if m_obj.get("killed"):
            raise ValidationError(f"Sender {sender!r} is killed")

        msgs = read_jsonl(bdir / "board.jsonl")
        reg = channel_registry(msgs)
        reg_by_name = {c["name"]: c for c in reg}

        if channel is not None and channel.strip():
            target_ch = validate_channel_name(channel.strip().lower(), allow_main=True)
        else:
            cur_chans = current_channels(sender, m_obj.get("channels"), msgs)
            target_ch = next((c for c in (cur_chans or []) if c != ALL), MAIN)

        if target_ch != MAIN:
            if target_ch not in reg_by_name:
                raise ValidationError(f"Channel #{target_ch} does not exist")
            if reg_by_name[target_ch].get("archived"):
                raise ValidationError(f"Channel #{target_ch} is archived")

        next_seq = (max((int(m.get("seq") or 0) for m in msgs), default=0)) + 1
        msg: dict[str, Any] = {
            "seq": next_seq,
            "agent": sender,
            "text": text.strip(),
            "time": _local_time_str(),
        }
        if target_ch != MAIN:
            msg["channel"] = target_ch
        append_jsonl(bdir / "board.jsonl", msg)
        if int(m_obj.get("last_read_seq") or 0) < next_seq:
            m_obj["last_read_seq"] = next_seq
            _save_roster(bdir, roster)

    return {"ok": True, "id": board_id, "message": msg, "head": next_seq}


def _owns_of(m: dict[str, Any]) -> list[str]:
    owns = m.get("owns")
    return [str(x) for x in owns] if isinstance(owns, list) else []


def _member_status_rows(roster: dict[str, Any], msgs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    members = roster["members"]
    reg = channel_registry(msgs)
    head = max((int(m.get("seq") or 0) for m in msgs), default=0)
    last_posts: dict[str, dict[str, Any]] = {}
    for m in msgs:
        if control_of(m):
            continue
        ag = m.get("agent")
        if isinstance(ag, str) and ag:
            last_posts[ag] = m

    rows: list[dict[str, Any]] = []
    for name in sorted(members.keys(), key=lambda n: (0 if role_of(n, members[n]) == "coordinator" else 1, n)):
        m = members[name]
        role = role_of(name, m)
        last_read = int(m.get("last_read_seq") or 0)
        cur = current_channels(name, m.get("channels"), msgs)
        eff = effective_channels(role, cur, name)
        unread = visible_unread(name, m.get("role", ""), cur, msgs, last_read, reg) if reg else max(0, head - last_read)
        lp = last_posts.get(name)
        st = "killed" if m.get("killed") else str(m.get("status") or "working")
        rows.append({
            "name": name,
            "role": role,
            "state": st,
            "parked_on": m.get("parked_on") or m.get("wake_mode") or "mentions",
            "wait_since": int(m.get("wait_since") or 0),
            "last_read_seq": last_read,
            "last_read_time": str(m.get("last_read_time") or ""),
            "last_post_seq": int(lp["seq"]) if lp else 0,
            "last_post_time": lp.get("time", "") if lp else "",
            "unread": unread,
            "channels": eff,
            "workspace_mode": m.get("workspace_mode") or "inherit",
            "workspace": m.get("workspace") or "",
            "owns": _owns_of(m),
            "model": m.get("model") or "",
            "activity": m.get("activity") or "",
            "parent": m.get("parent"),
            "killed": bool(m.get("killed")),
        })
    return rows


def read_board(
    state_dir: Path,
    *,
    board_id: str,
    member: str | None = None,
    since: int = 0,
    channel: str | None = None,
    limit: int = 200,
    status: bool = False,
    lock_timeout: float = 10.0,
) -> dict[str, Any]:
    bdir = board_dir(state_dir, board_id)
    if status:
        with _read_lock(bdir, lock_timeout):
            roster = _load_roster(bdir)
            msgs = read_jsonl(bdir / "board.jsonl")
        rows = _member_status_rows(roster, msgs)
        head = max((int(m.get("seq") or 0) for m in msgs), default=0)
        return {
            "ok": True,
            "id": board_id,
            "title": roster.get("title", ""),
            "head": head,
            "killed_count": sum(1 for r in rows if r["killed"]),
            "members": rows,
        }

    def _compute(advance_cursor: bool) -> dict[str, Any]:
        roster = _load_roster(bdir)
        members = roster["members"]
        if member and member not in members:
            raise UsageError(f"Member {member!r} not on roster")
        msgs = read_jsonl(bdir / "board.jsonl")
        reg = channel_registry(msgs)
        head = max((int(m.get("seq") or 0) for m in msgs), default=0)

        vis_mask: list[bool] | None = None
        if member and channel != ALL:
            m_obj = members[member]
            cur = current_channels(member, m_obj.get("channels"), msgs)
            vis_mask = member_view(member, m_obj.get("role", ""), cur, msgs, reg)["visible"]

        filtered: list[dict[str, Any]] = []
        for idx, m in enumerate(msgs):
            seq = int(m.get("seq") or 0)
            if seq <= since:
                continue
            if channel and channel != ALL:
                if channel_of(m) != channel:
                    continue
            elif vis_mask is not None and not vis_mask[idx]:
                continue
            filtered.append(m)

        if limit > 0:
            filtered = filtered[:limit]

        if advance_cursor and member:
            max_seen = max([since, *(int(m.get("seq") or 0) for m in filtered)])
            if filtered and max_seen > int(members[member].get("last_read_seq") or 0):
                members[member]["last_read_seq"] = max_seen
            # Every member read is activity, even when nothing new arrived.
            members[member]["last_read_time"] = _local_time_str()
            _save_roster(bdir, roster)

        return {
            "ok": True,
            "id": board_id,
            "head": head,
            "since": since,
            "messages": filtered,
        }

    if member:
        with session_lock(bdir, timeout=lock_timeout):
            return _compute(True)
    with _read_lock(bdir, lock_timeout):
        return _compute(False)


def wait_board(
    state_dir: Path,
    *,
    board_id: str,
    member: str,
    since: int,
    mentions_only: bool = True,
    timeout: float = 180.0,
    non_blocking: bool = False,
    lock_timeout: float = 10.0,
) -> dict[str, Any]:
    bdir = board_dir(state_dir, board_id)
    wake_mode = "mentions" if mentions_only else "anything"

    def _check_and_update(enter_wait: bool) -> list[dict[str, Any]] | None:
        with session_lock(bdir, timeout=lock_timeout):
            roster = _load_roster(bdir)
            members = roster["members"]
            if member not in members:
                raise UsageError(f"Member {member!r} not on roster")
            m_obj = members[member]
            if m_obj.get("killed"):
                raise ValidationError(f"Member {member!r} is killed")

            if enter_wait:
                m_obj["status"] = "waiting"
                m_obj["wake_mode"] = wake_mode
                m_obj["parked_on"] = wake_mode
                m_obj["wait_since"] = since
                # Stamped once at entry only: polls and a wake are not proof the agent read anything.
                m_obj["last_read_time"] = _local_time_str()

            msgs = read_jsonl(bdir / "board.jsonl")
            reg = channel_registry(msgs)
            cur = current_channels(member, m_obj.get("channels"), msgs)
            sets = channels_at(member, cur, msgs)
            active_fns = active_at(reg, msgs)
            stored_role = str(m_obj.get("role") or "")

            waking: list[dict[str, Any]] = []
            for idx, m in enumerate(msgs):
                seq = int(m.get("seq") or 0)
                if seq <= since:
                    continue
                if control_of(m) is not None:
                    continue
                if m.get("agent") == member:
                    continue
                eff_set = effective_channels(stored_role, sets[idx], member)
                if mentions_only:
                    if mentions_in(m.get("text", ""), member, eff_set, active_fns[idx]):
                        waking.append(m)
                else:
                    if sees_in(member, eff_set, m, active_fns[idx]):
                        waking.append(m)

            if waking:
                m_obj["status"] = "working"
                m_obj["wake_mode"] = "working"
                # A wake starts a new working spell (a stall floor), but is not a board read.
                m_obj["working_since"] = _local_time_str()
                _save_roster(bdir, roster)
                return waking

            if enter_wait:
                _save_roster(bdir, roster)
            return None

    hits = _check_and_update(True)
    if hits:
        return {
            "ok": True,
            "id": board_id,
            "member": member,
            "since": since,
            "woke": True,
            "messages": hits,
            "last_seq": max(int(m.get("seq") or 0) for m in hits),
        }

    if non_blocking or timeout <= 0:
        raise WaitTimeoutError(
            f"No matching board posts after #{since} for {member}",
            data={"ok": False, "id": board_id, "member": member, "since": since, "timeout": True},
        )

    deadline = time.monotonic() + float(timeout)
    while time.monotonic() < deadline:
        time.sleep(min(0.15, max(0.02, deadline - time.monotonic())))
        hits = _check_and_update(False)
        if hits:
            return {
                "ok": True,
                "id": board_id,
                "member": member,
                "since": since,
                "woke": True,
                "messages": hits,
                "last_seq": max(int(m.get("seq") or 0) for m in hits),
            }

    raise WaitTimeoutError(
        f"Timed out after {timeout}s waiting for board posts after #{since} for {member}",
        data={"ok": False, "id": board_id, "member": member, "since": since, "timeout": True},
    )


def update_state(
    state_dir: Path,
    *,
    board_id: str,
    name: str,
    status: str | None = None,
    parked_on: str | None = None,
    model: str | None = None,
    activity: str | None = None,
    cascade_helpers: bool = False,
    owns: list[str] | None = None,
    owns_root: str | Path | None = None,
    lock_timeout: float = 10.0,
) -> dict[str, Any]:
    if status is not None and status not in VALID_STATUSES:
        raise UsageError(f"Invalid status {status!r}; expected one of {VALID_STATUSES}")
    if parked_on is not None and parked_on not in VALID_PARKED_ON:
        raise UsageError(f"Invalid parked_on {parked_on!r}; expected one of {VALID_PARKED_ON}")

    bdir = board_dir(state_dir, board_id)
    with session_lock(bdir, timeout=lock_timeout):
        roster = _load_roster(bdir)
        members = roster["members"]
        if name not in members:
            raise UsageError(f"Member {name!r} not on roster")
        m_obj = members[name]
        if m_obj.get("killed") and status != "killed":
            raise ValidationError(f"Member {name!r} is killed and cannot be revived")

        if status is not None:
            if status == "killed":
                m_obj["killed"] = True
                m_obj["status"] = "killed"
            else:
                if status == "working" and (m_obj.get("status") or "working") != "working":
                    m_obj["working_since"] = _local_time_str()
                m_obj["status"] = status
                if status == "working":
                    m_obj["wake_mode"] = "working"
        if parked_on is not None:
            m_obj["parked_on"] = parked_on
            if m_obj.get("status") == "waiting":
                m_obj["wake_mode"] = parked_on
        if model is not None:
            m_obj["model"] = model
        if activity is not None:
            m_obj["activity"] = activity
        if owns is not None:
            m_obj["owns"] = _clean_owns(owns)
            m_obj["owns_root"] = _resolve_owns_root(owns_root)

        orphans: list[str] = []
        killed_helpers: list[str] = []
        if status == "killed":
            queue = [n for n, obj in members.items() if obj.get("parent") == name and not obj.get("killed")]
            if cascade_helpers:
                seen = set()
                while queue:
                    child = queue.pop(0)
                    if child in seen:
                        continue
                    seen.add(child)
                    members[child]["killed"] = True
                    members[child]["status"] = "killed"
                    killed_helpers.append(child)
                    queue.extend(
                        n for n, obj in members.items() if obj.get("parent") == child and not obj.get("killed")
                    )
            else:
                orphans = queue

        _save_roster(bdir, roster)

    return {
        "ok": True,
        "id": board_id,
        "name": name,
        "member": m_obj,
        "orphaned_helpers": orphans,
        "killed_helpers": killed_helpers,
    }


# ---------------------------------------------------------------------------
# Member activity (board read, board post, owned-file change)
# ---------------------------------------------------------------------------

ACTIVITY_PRUNE_DIRS = frozenset({".git", "node_modules", "__pycache__", ".venv", ".crewctl"})
ACTIVITY_NOT_STALLABLE_ROLES = frozenset({"coordinator", "monitor", "narrator"})
ACTIVITY_MAX_FILES = 20000
ACTIVITY_FUTURE_SLACK_SECONDS = 60.0
TIME_FMT = "%Y-%m-%d %H:%M:%S"


def _epoch_str(ts: float | None) -> str:
    return datetime.fromtimestamp(ts).strftime(TIME_FMT) if ts is not None else ""


def _board_time_s(t: Any) -> float | None:
    ms = _board_time_ms(t) if isinstance(t, str) else None
    return ms / 1000.0 if ms is not None else None


def _path_key(path: str | Path) -> str:
    return os.path.normcase(os.path.abspath(str(path)))


def _is_inside(path_key: str, dir_key: str) -> bool:
    return path_key == dir_key or path_key.startswith(dir_key.rstrip(os.sep) + os.sep)


def _scan_latest(
    roots: list[Path],
    max_files: int,
    *,
    newest_allowed: float,
    excluded_dirs: frozenset[str] = frozenset(),
) -> dict[str, Any]:
    """Newest mtime under ``roots``, bounded to ``max_files`` stats.

    - Each root is scanned even if its own name (or an ancestor) is in the prune
      list; the prune list and ``excluded_dirs`` (path keys) apply only to
      directories found while walking.
    - Directory symlinks and Windows junctions found while walking are never
      followed, so link loops cannot recurse.
    - mtimes later than ``newest_allowed`` are not counted as activity, so a
      future-dated file cannot hide a hang.
    - Files that vanish mid-scan are skipped.
    """
    newest: float | None = None
    newest_path = ""
    scanned = 0
    truncated = False

    def _consider(path: str, mtime: float) -> None:
        nonlocal newest, newest_path
        if mtime > newest_allowed:
            return
        if newest is None or mtime > newest:
            newest, newest_path = mtime, path

    for root in roots:
        if truncated:
            break
        try:
            st = root.stat()
        except OSError:
            continue
        if not root.is_dir():
            if scanned >= max_files:
                truncated = True
                break
            scanned += 1
            _consider(str(root), st.st_mtime)
            continue
        stack = [str(root)]
        while stack and not truncated:
            current = stack.pop()
            try:
                with os.scandir(current) as it:
                    entries = list(it)
            except OSError:
                continue
            for entry in entries:
                try:
                    if entry.is_symlink() or entry.is_junction() or os.path.isjunction(entry.path):
                        continue
                    if entry.is_dir(follow_symlinks=False):
                        if entry.name not in ACTIVITY_PRUNE_DIRS and _path_key(entry.path) not in excluded_dirs:
                            stack.append(entry.path)
                        continue
                    if not entry.is_file(follow_symlinks=False):
                        continue
                    if scanned >= max_files:
                        truncated = True
                        break
                    mtime = entry.stat(follow_symlinks=False).st_mtime
                except OSError:
                    continue
                scanned += 1
                _consider(entry.path, mtime)
    return {"mtime": newest, "path": newest_path, "scanned": scanned, "truncated": truncated}


def _owned_roots(m: dict[str, Any], owns: list[str], root: Path | None) -> list[tuple[str, Path]]:
    mode = m.get("workspace_mode") or "inherit"
    workspace = str(m.get("workspace") or "")
    if root is not None:
        base = root
    elif mode in ("share", "branch") and workspace:
        base = Path(workspace)
    elif m.get("owns_root"):
        base = Path(str(m["owns_root"]))
    else:
        base = Path.cwd()
    out: list[tuple[str, Path]] = []
    for item in owns:
        p = Path(item).expanduser()
        out.append((item, p if p.is_absolute() else base / p))
    return out


def _brief_post_time(name: str, m: dict[str, Any], coordinator: str, msgs: list[dict[str, Any]]) -> str:
    """Time of the post that briefed ``name``: the first post @mentioning it from the coordinator or its parent."""
    senders = {coordinator, str(m.get("parent") or coordinator)}
    lower_name = name.lower()
    for msg in msgs:
        if control_of(msg) or msg.get("agent") not in senders:
            continue
        if _named_token(str(msg.get("text") or "").lower(), lower_name):
            return str(msg.get("time") or "")
    return ""


def member_activity(
    state_dir: Path,
    *,
    board_id: str,
    member: str | None = None,
    root: str | Path | None = None,
    stall_minutes: float = 20.0,
    now: datetime | float | None = None,
    max_files: int = ACTIVITY_MAX_FILES,
    lock_timeout: float = 10.0,
) -> dict[str, Any]:
    """Report each member's latest real activity and which members look stalled.

    Activity sources are exactly: a board read (``last_read_time``), a board
    post, and a file change in the member's owned paths (or, with no owned
    paths, its own share/branch workspace). The floor is the later of the
    member's add time (or, for a roster without one, its brief post) and
    ``working_since`` (when it last entered state ``working``), so a member is
    never idle for longer than it has existed or than its current working spell. ``now`` is a naive local datetime or epoch
    seconds (default: the current time).

    The roster and board are read under the board lock, which is released
    before any file walk. The roster is never rewritten. The board's own state
    directory is never walked as a member's files.
    """
    try:
        stall = float(stall_minutes)
    except (TypeError, ValueError):
        raise UsageError("--stall-minutes must be a finite number >= 0") from None
    if not math.isfinite(stall) or stall < 0:
        raise UsageError("--stall-minutes must be a finite number >= 0")
    if isinstance(max_files, bool) or not isinstance(max_files, int) or max_files < 1:
        raise UsageError("--max-files must be an integer >= 1")
    if now is None:
        now_s = time.time()
    elif isinstance(now, datetime):
        now_s = now.timestamp()
    else:
        now_s = float(now)
    if not math.isfinite(now_s):
        raise UsageError("now must be a finite time")
    root_path = Path(root).expanduser().resolve() if root else None

    bdir = board_dir(state_dir, board_id)
    with _read_lock(bdir, lock_timeout):
        roster = _load_roster(bdir)
        msgs = read_jsonl(bdir / "board.jsonl")
    members = roster["members"]
    if member is not None and member not in members:
        raise UsageError(f"Member {member!r} not on roster")
    coordinator = str(roster.get("coordinator") or "coordinator")
    last_posts: dict[str, str] = {}
    for msg in msgs:
        if control_of(msg):
            continue
        ag = msg.get("agent")
        if isinstance(ag, str) and ag:
            last_posts[ag] = str(msg.get("time") or "")

    state_key = _path_key(Path(state_dir).resolve())
    boards_key = _path_key(Path(state_dir).resolve() / "boards")
    excluded = frozenset({state_key, boards_key})
    newest_allowed = now_s + ACTIVITY_FUTURE_SLACK_SECONDS

    names = [member] if member is not None else sorted(
        (n for n, m in members.items() if isinstance(m, dict)),
        key=lambda n: (0 if role_of(n, members[n]) == "coordinator" else 1, n),
    )
    rows: list[dict[str, Any]] = []
    stalled: list[str] = []
    inconclusive: list[str] = []
    for name in names:
        m = members[name]
        role = role_of(name, m)
        killed = bool(m.get("killed"))
        state = "killed" if killed else str(m.get("status") or "working")
        mode = m.get("workspace_mode") or "inherit"
        workspace = str(m.get("workspace") or "")
        owns = _owns_of(m)

        missing: list[str] = []
        if owns:
            file_scope = "owned"
            candidates_roots = _owned_roots(m, owns, root_path)
        elif mode in ("share", "branch") and workspace:
            file_scope = "workspace"
            candidates_roots = [(workspace, Path(workspace))]
        else:
            file_scope = "none"
            candidates_roots = []
        scan_roots: list[Path] = []
        for given, path in candidates_roots:
            if not path.exists():
                missing.append(given)
                continue
            resolved = path.resolve()
            # Board files are other members' activity, never this member's.
            if _is_inside(_path_key(resolved), boards_key):
                continue
            scan_roots.append(resolved)
        scan = (
            _scan_latest(scan_roots, max_files, newest_allowed=newest_allowed, excluded_dirs=excluded)
            if scan_roots
            else {"mtime": None, "path": "", "scanned": 0, "truncated": False}
        )

        read_time = str(m.get("last_read_time") or "")
        post_time = last_posts.get(name, "")
        added_time = str(m.get("added_time") or "") or _brief_post_time(name, m, coordinator, msgs)
        working_since = str(m.get("working_since") or "")
        sources = (
            _board_time_s(read_time),
            _board_time_s(post_time),
            scan["mtime"],
            _board_time_s(added_time),
            _board_time_s(working_since),
        )
        times = [t for t in sources if t is not None]
        last_activity = max(times) if times else None
        idle_raw = max(0.0, now_s - last_activity) / 60.0 if last_activity is not None else None
        stallable = not killed and state == "working" and role not in ACTIVITY_NOT_STALLABLE_ROLES
        over = stallable and idle_raw is not None and idle_raw >= stall
        # A truncated walk may have missed the newest file, so it cannot prove a stall.
        is_inconclusive = bool(over and scan["truncated"])
        suspected = bool(over and not is_inconclusive)
        if suspected:
            stalled.append(name)
        if is_inconclusive:
            inconclusive.append(name)
        rows.append({
            "name": name,
            "role": role,
            "state": state,
            "owns": owns,
            "owns_root": str(m.get("owns_root") or ""),
            "missing_paths": missing,
            "workspace_mode": mode,
            "workspace": workspace,
            "added_time": added_time,
            "working_since": working_since,
            "last_read_time": read_time,
            "last_post_time": post_time,
            "last_file_change": _epoch_str(scan["mtime"]),
            "last_file_path": scan["path"],
            "file_scope": file_scope,
            "files_scanned": scan["scanned"],
            "truncated": scan["truncated"],
            "last_activity_time": _epoch_str(last_activity),
            "idle_minutes": round(idle_raw, 1) if idle_raw is not None else None,
            "suspected_stall": suspected,
            "stall_inconclusive": is_inconclusive,
        })
    return {
        "ok": True,
        "id": board_id,
        "now": _epoch_str(now_s),
        "stall_minutes": stall,
        "stalled": stalled,
        "inconclusive": inconclusive,
        "members": rows,
    }


SIZING_SOURCE_OF_TRUTH = "skills/herd-cats/references/sizing-and-coordination.md"


def size_recommendation(
    *,
    files: int,
    targets: int | None = None,
    coupled: bool = False,
    readonly: bool = False,
    locked: bool = False,
) -> dict[str, Any]:
    """Recommend swarm size and workspace mode.

    The rule follows the sizing reference named in ``SIZING_SOURCE_OF_TRUTH``:
    small or single-target scope gets one focused worker on ``inherit``; 2+
    workers stay on ``inherit`` unless their slices edit coupled directories
    (``coupled``) or run overlapping locked build/VCS commands (``locked``),
    which moves them to ``share``. ``readonly`` work always stays on ``inherit``.
    """
    if files < 0:
        raise UsageError("--files must be >= 0")
    eff_targets = targets if targets is not None and targets > 0 else files
    source = f"Source of truth: {SIZING_SOURCE_OF_TRUTH}."
    if files <= 3 or eff_targets <= 1:
        scope = "Coupled small scope" if coupled else "Small scope"
        return {
            "ok": True,
            "workers": 1,
            "mode": "focused",
            "workspace": "inherit",
            "monitor": False,
            "verifier": False,
            "verifier_rule": "Sole worker runs end-to-end verification; no separate verifier or monitor.",
            "rationale": (
                f"{scope} (<= 3 files or single target): 1 worker on inherit avoids coordination overhead. {source}"
            ),
            "source_of_truth": SIZING_SOURCE_OF_TRUTH,
        }
    workers = min(5, max(2, eff_targets))
    slices = f"{eff_targets} targets across {files} files fit {workers} vertical slices."
    causes = [flag for flag, on in (("--coupled", coupled), ("--locked", locked)) if on]
    if readonly:
        workspace = "inherit"
        why = "Read-only work never edits files, so every worker stays on workspace: inherit"
        if causes:
            why += f" ({' and '.join(causes)} ignored for read-only work)"
        why += "."
    elif causes:
        workspace = "share"
        reasons = {
            "--coupled": "--coupled (slices edit coupled directories)",
            "--locked": "--locked (slices run overlapping locked build/VCS commands such as cargo, bazel, git, hg or repo-wide builds)",
        }
        why = (
            f"workspace: share because of {' and '.join(reasons[c] for c in causes)}; "
            "choose branch instead when slices need isolated branch history."
        )
    else:
        workspace = "inherit"
        why = (
            "Disjoint, unlocked slices stay on workspace: inherit; pass --coupled or --locked "
            "to get share (or choose branch for isolated branch history)."
        )
    return {
        "ok": True,
        "workers": workers,
        "mode": "parallel-slices",
        "workspace": workspace,
        "monitor": True,
        "verifier": workers >= 3 and not readonly,
        "verifier_rule": (
            "Add dedicated read-only verifier for 3+ workers."
            if workers >= 3 and not readonly
            else "Coordinator runs direct cross-slice integration check for 2 workers."
        ),
        "rationale": f"{slices} {why} {source}",
        "source_of_truth": SIZING_SOURCE_OF_TRUTH,
    }


def manage_plan(
    state_dir: Path,
    *,
    board_id: str,
    write_file: str | None = None,
    read: bool = False,
    lock_timeout: float = 10.0,
) -> dict[str, Any]:
    if bool(write_file) == bool(read):
        raise UsageError("Pass exactly one of --write or --read")
    bdir = board_dir(state_dir, board_id)
    plan_path = bdir / "plan.json"
    if read:
        with _read_lock(bdir, lock_timeout):
            _load_roster(bdir)
            data = read_json_file(plan_path)
        return {"ok": True, "id": board_id, "exists": data is not None, "plan": data}

    src = Path(write_file).expanduser().resolve()  # type: ignore[arg-type]
    if not src.is_file():
        raise UsageError(f"Plan file not found: {src}")
    raw = src.read_bytes()
    if len(raw) > VIEW_MAX_BYTES:
        raise ValidationError(f"plan.json exceeds {VIEW_MAX_BYTES} bytes")
    try:
        plan = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValidationError(f"Invalid plan JSON: {exc}") from exc
    if not isinstance(plan, dict):
        raise ValidationError("plan.json must be a JSON object")
    goal = plan.get("goal")
    if not isinstance(goal, dict) or not isinstance(goal.get("title"), str) or not goal["title"].strip():
        raise ValidationError("plan.json requires goal.title")
    if "tasks" in plan and not isinstance(plan["tasks"], dict):
        raise ValidationError("plan.json tasks must be an object")
    if "threads" in plan and not isinstance(plan["threads"], list):
        raise ValidationError("plan.json threads must be an array")

    with session_lock(bdir, timeout=lock_timeout):
        _load_roster(bdir)
        atomic_write_json(plan_path, plan)
    return {"ok": True, "id": board_id, "plan_file": str(plan_path), "plan": plan}


def _validate_refs(refs: Any, label: str) -> None:
    if not isinstance(refs, list) or len(refs) == 0:
        raise ValidationError(f"{label} must cite >= 1 #seq or member ref")
    ok_ref = False
    for r in refs:
        if not isinstance(r, dict):
            raise ValidationError(f"{label} ref must be an object")
        if "seq" in r and isinstance(r["seq"], int) and r["seq"] > 0:
            ok_ref = True
        elif "member" in r and isinstance(r["member"], str) and r["member"].strip():
            ok_ref = True
    if not ok_ref:
        raise ValidationError(f"{label} requires at least one valid {{seq}} or {{member}} ref")


def validate_view_data(view: Any, *, allowed_frame_roots: list[Path] | None = None) -> list[str]:
    if not isinstance(view, dict):
        raise ValidationError("view.json must be a JSON object")
    errors: list[str] = []

    for list_name in ("attention", "workstreams", "milestones", "risks"):
        items = view.get(list_name)
        if items is None:
            continue
        if not isinstance(items, list):
            raise ValidationError(f"view.json {list_name} must be a list")
        for idx, it in enumerate(items):
            if not isinstance(it, dict):
                raise ValidationError(f"{list_name}[{idx}] must be an object")
            iid = it.get("id")
            if not isinstance(iid, str) or not VIEW_ITEM_ID_RE.fullmatch(iid):
                raise ValidationError(f"{list_name}[{idx}].id {iid!r} must match {VIEW_ITEM_ID_RE.pattern}")
            _validate_refs(it.get("refs"), f"{list_name}[{idx}] ({iid})")
            if list_name == "attention":
                if it.get("kind") not in ATT_KINDS:
                    raise ValidationError(f"attention[{idx}].kind {it.get('kind')!r} not in {sorted(ATT_KINDS)}")
                if it.get("severity") not in SEVERITIES:
                    raise ValidationError(f"attention[{idx}].severity {it.get('severity')!r} not in {sorted(SEVERITIES)}")
            elif list_name == "workstreams":
                if it.get("state") not in WS_STATES:
                    raise ValidationError(f"workstreams[{idx}].state {it.get('state')!r} not in {sorted(WS_STATES)}")

    reel = view.get("reel")
    if reel is not None:
        if not isinstance(reel, dict) or not isinstance(reel.get("frames"), list):
            raise ValidationError("view.json reel must be an object with frames list")
        if allowed_frame_roots:
            for idx, fr in enumerate(reel["frames"]):
                if not isinstance(fr, dict) or not isinstance(fr.get("path"), str):
                    raise ValidationError(f"reel.frames[{idx}] must have string path")
                if is_contained_path(fr["path"], allowed_frame_roots, strict=False, require_abs=True) is None:
                    raise ValidationError(f"reel.frames[{idx}].path {fr['path']!r} escapes allowed roots")
    return errors


def manage_view(
    state_dir: Path,
    *,
    board_id: str,
    write_file: str | None = None,
    read: bool = False,
    lock_timeout: float = 10.0,
) -> dict[str, Any]:
    if bool(write_file) == bool(read):
        raise UsageError("Pass exactly one of --write or --read")
    bdir = board_dir(state_dir, board_id)
    view_path = bdir / "view.json"
    if read:
        with _read_lock(bdir, lock_timeout):
            _load_roster(bdir)
            data = read_json_file(view_path)
        return {"ok": True, "id": board_id, "exists": data is not None, "view": data}

    src = Path(write_file).expanduser().resolve()  # type: ignore[arg-type]
    if not src.is_file():
        raise UsageError(f"View file not found: {src}")
    raw = src.read_bytes()
    if len(raw) >= VIEW_MAX_BYTES:
        raise ValidationError(f"view.json must be < {VIEW_MAX_BYTES} bytes (got {len(raw)})")
    try:
        view = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValidationError(f"Invalid view JSON: {exc}") from exc

    allowed_roots = [bdir.resolve(), state_dir.resolve(), Path.cwd().resolve()]
    validate_view_data(view, allowed_frame_roots=allowed_roots)
    with session_lock(bdir, timeout=lock_timeout):
        _load_roster(bdir)
        atomic_write_json(view_path, view)
    return {"ok": True, "id": board_id, "view_file": str(view_path), "view": view}


def manage_narrator_files(
    state_dir: Path,
    *,
    board_id: str,
    op: str,
    file_path: str | None = None,
    text: str | None = None,
    home_dir: str | Path | None = None,
    lock_timeout: float = 10.0,
) -> dict[str, Any]:
    valid_ops = {"read-prefs", "write-prefs", "save-default-prefs", "write-html", "save-default-html"}
    if op not in valid_ops:
        raise UsageError(f"Invalid narrator-files op {op!r}; expected one of {sorted(valid_ops)}")
    bdir = board_dir(state_dir, board_id)
    defaults_dir = resolve_crewctl_home(home_dir) / "cat-tale"

    if op == "read-prefs":
        prefs_path = bdir / "prefs.md"
        with _read_lock(bdir, lock_timeout):
            _load_roster(bdir)
            board_prefs = prefs_path.read_text(encoding="utf-8") if prefs_path.is_file() else None
        if board_prefs is not None:
            return {"ok": True, "source": "board", "path": str(prefs_path), "text": board_prefs}
        def_path = defaults_dir / "default_prefs.md"
        if def_path.is_file():
            return {"ok": True, "source": "default", "path": str(def_path), "text": def_path.read_text(encoding="utf-8")}
        return {"ok": True, "source": "none", "path": str(prefs_path), "text": ""}

    if file_path is not None and text is not None:
        raise UsageError("Pass either --file or --text, not both")
    if file_path is None and text is None:
        raise UsageError("Pass --file or --text")

    if file_path is not None:
        src = Path(file_path).expanduser()
        if not src.is_absolute():
            src = (Path.cwd() / src).resolve()
        allowed_src_roots = [bdir.resolve(), defaults_dir.resolve(), Path.cwd().resolve(), state_dir.resolve()]
        resolved_src = is_contained_path(src, allowed_src_roots, strict=True, require_abs=True)
        if resolved_src is None or not resolved_src.is_file():
            raise ValidationError(f"Source file {file_path!r} is missing or outside allowed roots")
        payload_bytes = resolved_src.read_bytes()
    else:
        payload_bytes = (text or "").encode("utf-8")

    is_html = op in {"write-html", "save-default-html"}
    if is_html and len(payload_bytes) > HTML_MAX_BYTES:
        raise ValidationError(f"view.html exceeds {HTML_MAX_BYTES} bytes (got {len(payload_bytes)})")
    if not is_html and len(payload_bytes) > VIEW_MAX_BYTES:
        raise ValidationError(f"prefs.md exceeds {VIEW_MAX_BYTES} bytes")

    target_map = {
        "write-prefs": (bdir / "prefs.md", [bdir]),
        "write-html": (bdir / "view.html", [bdir]),
        "save-default-prefs": (defaults_dir / "default_prefs.md", [defaults_dir]),
        "save-default-html": (defaults_dir / "default_view.html", [defaults_dir]),
    }
    target, roots = target_map[op]
    target.parent.mkdir(parents=True, exist_ok=True)
    if is_contained_path(target, roots, strict=False, require_abs=True) is None:
        raise ValidationError(f"Target path {target} failed containment check")

    with session_lock(bdir, timeout=lock_timeout):
        _load_roster(bdir)
        atomic_write_text(target, payload_bytes.decode("utf-8"))
    return {"ok": True, "op": op, "path": str(target), "bytes": len(payload_bytes)}


def _git_root(repo: str | None) -> Path | None:
    start = Path(repo).expanduser().resolve() if repo else Path.cwd().resolve()
    try:
        res = subprocess.run(
            ["git", "-C", str(start), "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=10,
            check=False,
        )
        if res.returncode == 0 and res.stdout.strip():
            return Path(res.stdout.strip()).resolve()
    except OSError:
        pass
    return None


def manage_workspace(
    state_dir: Path,
    *,
    board_id: str,
    name: str,
    op: str,
    repo: str | None = None,
    lock_timeout: float = 10.0,
) -> dict[str, Any]:
    if op not in {"create", "land", "cleanup"}:
        raise UsageError(f"Invalid workspace op {op!r}")
    bdir = board_dir(state_dir, board_id)
    with session_lock(bdir, timeout=lock_timeout):
        roster = _load_roster(bdir)
        members = roster["members"]
        if name not in members:
            raise UsageError(f"Member {name!r} not on roster")
        m_obj = members[name]
        mode = m_obj.get("workspace_mode") or "inherit"

        if op == "create":
            if mode == "inherit":
                groot = _git_root(repo)
                m_obj["workspace"] = str(groot or Path.cwd().resolve())
                _save_roster(bdir, roster)
                return {"ok": True, "op": "create", "workspace_mode": "inherit", "workspace": m_obj["workspace"], "fallback": False}

            groot = _git_root(repo)
            if groot is None:
                m_obj["workspace_mode"] = "inherit"
                m_obj["workspace"] = str(Path.cwd().resolve())
                _save_roster(bdir, roster)
                return {
                    "ok": True,
                    "op": "create",
                    "workspace_mode": "inherit",
                    "workspace": m_obj["workspace"],
                    "fallback": True,
                    "reason": "Not a git repository; fell back to inherit",
                }
            wt_root = groot.parent / f"{groot.name}-worktrees"
            wt_root.mkdir(parents=True, exist_ok=True)
            wt_path = wt_root / f"{board_id}-{name}"
            branch = f"cat/{board_id}/{name}"
            if not wt_path.exists():
                cmd = ["git", "-C", str(groot), "worktree", "add", "-b", branch, str(wt_path)]
                res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30, check=False)
                if res.returncode != 0:
                    m_obj["workspace_mode"] = "inherit"
                    m_obj["workspace"] = str(groot)
                    _save_roster(bdir, roster)
                    return {
                        "ok": True,
                        "op": "create",
                        "workspace_mode": "inherit",
                        "workspace": str(groot),
                        "fallback": True,
                        "reason": res.stderr.strip() or "git worktree add failed",
                    }
            m_obj["workspace"] = str(wt_path)
            m_obj["workspace_repo"] = str(groot)
            m_obj["workspace_branch"] = branch
            _save_roster(bdir, roster)
            return {
                "ok": True,
                "op": "create",
                "workspace_mode": mode,
                "workspace": str(wt_path),
                "branch": branch,
                "fallback": False,
            }

        wt_str = m_obj.get("workspace") or ""
        groot_str = m_obj.get("workspace_repo") or ""
        branch = m_obj.get("workspace_branch") or ""
        if not wt_str or mode == "inherit":
            return {"ok": True, "op": op, "workspace_mode": mode, "skipped": True}

        groot = Path(groot_str) if groot_str else _git_root(repo)
        wt_path = Path(wt_str)

        if op == "land":
            if not groot or not wt_path.exists() or not branch:
                raise UsageError(f"Workspace for {name!r} does not exist")
            dirty = subprocess.run(
                ["git", "-C", str(wt_path), "status", "--porcelain"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=15,
                check=False,
            )
            if dirty.stdout.strip():
                raise ValidationError(f"Workspace {wt_path} has uncommitted changes; commit before landing")
            merge = subprocess.run(
                ["git", "-C", str(groot), "merge", "--squash", branch],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=30,
                check=False,
            )
            if merge.returncode != 0:
                raise ValidationError(f"Failed to land branch {branch}: {merge.stderr.strip()}")
            return {"ok": True, "op": "land", "branch": branch, "repo": str(groot)}

        # cleanup
        if groot and wt_path.exists():
            subprocess.run(
                ["git", "-C", str(groot), "worktree", "remove", "--force", str(wt_path)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=30,
                check=False,
            )
        if groot and branch:
            subprocess.run(
                ["git", "-C", str(groot), "branch", "-D", branch],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=15,
                check=False,
            )
        m_obj["workspace"] = ""
        m_obj["workspace_branch"] = ""
        _save_roster(bdir, roster)
        return {"ok": True, "op": "cleanup", "name": name}


# ---------------------------------------------------------------------------
# Derived snapshot (mirrors board_cache.mjs + main.mjs)
# ---------------------------------------------------------------------------


def _pick_narrator(roster: dict[str, Any]) -> str | None:
    live: tuple[int, str] | None = None
    dead: tuple[int, str] | None = None
    for name, m in roster.get("members", {}).items():
        if not isinstance(m, dict) or role_of(name, m) != "narrator":
            continue
        match = NARRATOR_RE.match(name) or re.search(r"-(\d+)$", name)
        rank = int(match.group(1)) if match and match.group(1) else 1
        if m.get("killed"):
            if dead is None or rank > dead[0]:
                dead = (rank, name)
        else:
            if live is None or rank > live[0]:
                live = (rank, name)
    chosen = live or dead
    return chosen[1] if chosen else None


def _posted_frames(roster: dict[str, Any], msgs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    members = roster.get("members", {})
    out: dict[str, dict[str, Any]] = {}
    for m in msgs:
        ag = str(m.get("agent") or "")
        who = members.get(ag)
        if not who or who.get("role") == "coordinator" or is_role_worker(ag, who):
            continue
        for match in SHOT_RE.finditer(str(m.get("text") or "")):
            path = match.group(1)
            caption = (match.group(2) or "").strip()[:80]
            out.pop(path, None)
            out[path] = {"path": path, "seq": int(m.get("seq") or 0), "caption": caption}
    frames = list(out.values())
    return frames[-MAX_POSTED_FRAMES:]


def _allowed_files_of(view_json: dict[str, Any] | None, allowed_roots: list[Path]) -> dict[str, str]:
    out: dict[str, str] = {}
    if not isinstance(view_json, dict):
        return out
    seen = 0
    for key in ("attention", "workstreams", "milestones", "risks"):
        items = view_json.get(key)
        if not isinstance(items, list):
            continue
        for item in items:
            if not isinstance(item, dict) or not isinstance(item.get("actions"), list):
                continue
            for act in item["actions"]:
                if not isinstance(act, dict) or act.get("type") != "file":
                    continue
                target = act.get("target")
                if not isinstance(target, str) or target in out:
                    continue
                seen += 1
                if seen > 64:
                    return out
                real = is_contained_path(target, allowed_roots, strict=True, require_abs=True)
                if real and real.is_file():
                    out[target] = real.as_uri()
    return out


def _snapshot_files(bdir: Path) -> dict[str, Any]:
    """Read view.json, view.html and plan.json (called under the board lock)."""
    view_path = bdir / "view.json"
    html_path = bdir / "view.html"
    plan_path = bdir / "plan.json"
    view_raw = ""
    view_json: dict[str, Any] | None = None
    view_error = ""
    view_mtime = 0
    if view_path.is_file():
        st = view_path.stat()
        view_mtime = int(st.st_mtime * 1000)
        if st.st_size >= VIEW_MAX_BYTES:
            view_error = "too_large"
        else:
            try:
                view_raw = view_path.read_text(encoding="utf-8")
                parsed = json.loads(view_raw)
                if isinstance(parsed, dict):
                    view_json = parsed
                else:
                    view_error = "invalid"
            except (OSError, json.JSONDecodeError):
                view_error = "invalid"

    html_text: str | None = None
    html_error = ""
    html_key = ""
    html_mtime = 0
    if html_path.is_file():
        st = html_path.stat()
        html_mtime = int(st.st_mtime * 1000)
        if st.st_size > HTML_MAX_BYTES:
            html_error = "too_large"
        else:
            txt = html_path.read_text(encoding="utf-8")
            if not txt.strip():
                html_error = "empty"
            else:
                html_text = txt
                html_key = f"{bdir}|{html_mtime}:{st.st_size}"

    plan_json = read_json_file(plan_path)
    if not isinstance(plan_json, dict):
        plan_json = None

    return {
        "view_path": view_path,
        "html_path": html_path,
        "view_json": view_json,
        "view_error": view_error,
        "view_mtime": view_mtime,
        "html_text": html_text,
        "html_error": html_error,
        "html_key": html_key,
        "html_mtime": html_mtime,
        "plan_json": plan_json,
    }


def build_snapshot(state_dir: Path, *, board_id: str, lock_timeout: float = 10.0) -> dict[str, Any]:
    bdir = board_dir(state_dir, board_id)
    with _read_lock(bdir, lock_timeout):
        roster = _load_roster(bdir)
        msgs = read_jsonl(bdir / "board.jsonl")
        files = _snapshot_files(bdir)
    members_map: dict[str, Any] = roster["members"]
    names = [n for n, m in members_map.items() if isinstance(m, dict)]
    channels = channel_registry(msgs)
    head = int(msgs[-1].get("seq") or len(msgs)) if msgs else 0

    active_fns = active_at(channels, msgs) if channels else []
    sets_by_member: dict[str, list[list[str] | None]] = {}
    if channels:
        for n in names:
            m = members_map[n]
            cur = current_channels(n, m.get("channels"), msgs)
            sets_by_member[n] = channels_at(n, cur, msgs)

    posts_stats: dict[str, dict[str, Any]] = {}
    edges: dict[str, dict[str, Any]] = {}
    processed_msgs: list[dict[str, Any]] = []

    for i, m in enumerate(msgs):
        seq = int(m.get("seq") or 0)
        agent = str(m.get("agent") or "")
        text = str(m.get("text") or "")
        t_str = str(m.get("time") or "")
        ts = _board_time_ms(t_str)
        ch = channel_of(m)
        ctrl = control_of(m)

        if ctrl is not None:
            item: dict[str, Any] = {"seq": seq, "agent": agent, "text": text, "time": t_str, "ts": ts, "mentions": [], "all": False, "control": ctrl}
            if ch != MAIN:
                item["channel"] = ch
            processed_msgs.append(item)
            continue

        mo = mentions_of(text, names)
        mention_list: list[str] = mo["mentions"]
        is_all: bool = mo["all"]

        ch_mentions: list[str] = []
        via_channel: list[str] = []
        if channels:
            raw_cm = [c for c in channel_mentions(text) if c != MAIN and active_fns[i] and active_fns[i](c)]
            if raw_cm:
                ch_mentions = raw_cm
                for n in names:
                    if n == agent or n in mention_list:
                        continue
                    eff_set = effective_channels(str(members_map[n].get("role") or ""), sets_by_member[n][i], n)
                    if ALL in eff_set or any(c in eff_set for c in raw_cm):
                        via_channel.append(n)

        p = posts_stats.get(agent) or {"posts": 0, "lastPostSeq": 0, "lastPostTime": "", "lastPostTs": None}
        posts_stats[agent] = {"posts": p["posts"] + 1, "lastPostSeq": seq, "lastPostTime": t_str, "lastPostTs": ts}

        if not is_role_worker(agent, members_map.get(agent)):
            direct = set(mention_list) | set(via_channel)
            targets = (set(names) if is_all else set(mention_list)) | direct
            targets.discard(agent)
            for to in targets:
                if is_role_worker(to, members_map.get(to)):
                    continue
                ekey = f"{agent}\0{to}"
                edge = edges.get(ekey) or {"from": agent, "to": to, "count": 0, "direct": 0, "viaAll": 0}
                edge["count"] += 1
                if to in direct:
                    edge["direct"] += 1
                else:
                    edge["viaAll"] += 1
                edges[ekey] = edge

        msg_out: dict[str, Any] = {
            "seq": seq,
            "agent": agent,
            "text": text,
            "time": t_str,
            "ts": ts,
            "mentions": mention_list,
            "all": is_all,
        }
        if ch != MAIN:
            msg_out["channel"] = ch
        if ch_mentions:
            msg_out["channel_mentions"] = ch_mentions
            msg_out["via_channel"] = via_channel
        processed_msgs.append(msg_out)

    # View & Plan (read under the board lock above)
    view_path = files["view_path"]
    html_path = files["html_path"]
    view_json: dict[str, Any] | None = files["view_json"]
    view_error = files["view_error"]
    view_mtime = files["view_mtime"]
    html_text: str | None = files["html_text"]
    html_error = files["html_error"]
    html_key = files["html_key"]
    html_mtime = files["html_mtime"]
    plan_json = files["plan_json"]

    members_out: list[dict[str, Any]] = []
    system_attention: list[dict[str, Any]] = []
    for name in sorted(names, key=lambda n: (0 if role_of(n, members_map[n]) == "coordinator" else 1, n)):
        m = members_map[name]
        role = role_of(name, m)
        last_read = int(m.get("last_read_seq") or 0)
        stored_role = str(m.get("role") or "")
        cur_ch = current_channels(name, m.get("channels"), msgs) if channels else None
        unread = (
            visible_unread(name, stored_role, cur_ch, msgs, last_read, channels)
            if channels
            else max(0, head - last_read)
        )
        st = "killed" if m.get("killed") else str(m.get("status") or "working")
        ps = posts_stats.get(name) or {"posts": 0, "lastPostSeq": 0, "lastPostTime": "", "lastPostTs": None}
        mem_entry: dict[str, Any] = {
            "name": name,
            "conversation_id": m.get("conversation_id") or "",
            "model": m.get("model") or "",
            "role": role,
            "wake_mode": m.get("wake_mode") or "",
            "status": st,
            "wait_since": int(m.get("wait_since") or 0),
            "last_read_seq": last_read,
            "unread": unread,
            "last_nudged_seq": int(m.get("last_nudged_seq") or 0),
            "last_park_blocked_seq": int(m.get("last_park_blocked_seq") or 0),
            "killed": bool(m.get("killed")),
            "steps": ps["posts"],
            "activity": m.get("activity") or "",
            "activityKind": "tool" if m.get("activity") else "",
            "replied": False,
            "replyAsk": "",
            "narrator": role == "narrator",
            "roleWorker": is_role_worker(name, m),
            "failure": {"kind": "quota", "text": "quota paused"} if st == "quota_paused" else None,
            "transcriptMtime": 0,
            "workspace_mode": m.get("workspace_mode") or "inherit",
            "workspace": m.get("workspace") or "",
            **ps,
        }
        if channels:
            mem_entry["channels"] = effective_channels(stored_role, cur_ch, name)
        members_out.append(mem_entry)
        if not mem_entry["killed"] and not mem_entry["roleWorker"] and st == "quota_paused":
            system_attention.append({
                "id": f"sys-{name}-quota",
                "kind": "quota",
                "member": name,
                "conversation_id": mem_entry["conversation_id"],
                "text": f"{name}: quota paused (switch model via board state)",
                "detail": "quota_paused",
            })

    narrator_name = _pick_narrator(roster)
    nm = next((m for m in members_out if m["name"] == narrator_name), None) if narrator_name else None
    if nm is None:
        n_state = "absent"
    elif nm["killed"]:
        n_state = "killed"
    elif nm["status"] == "quota_paused":
        n_state = "paused"
    elif nm["status"] == "waiting":
        n_state = "waiting"
    else:
        n_state = "working"

    frames = _posted_frames(roster, msgs)
    roster_key_src = "|".join(f"{m['name']}:{m['role']}:{m['status']}:{m.get('channels', '')}" for m in members_out)
    roster_key = hashlib.sha256(roster_key_src.encode("utf-8")).hexdigest()[:24]
    etag_src = f"{board_id}|{roster.get('title','')}|{head}|{len(msgs)}|{roster_key}|{view_mtime}:{view_error}|{html_key}|{len(frames)}|{json.dumps(plan_json, sort_keys=True)}"
    etag = hashlib.sha256(etag_src.encode("utf-8")).hexdigest()[:32]

    allowed_roots = [bdir.resolve(), state_dir.resolve(), Path.cwd().resolve()]
    for m in members_out:
        if m.get("workspace"):
            wp = Path(m["workspace"])
            if wp.exists():
                allowed_roots.append(wp.resolve())

    snap: dict[str, Any] = {
        "ok": True,
        "id": board_id,
        "title": roster.get("title", ""),
        "dir": str(bdir),
        "head": head,
        "etag": etag,
        "rosterKey": roster_key,
        "members": members_out,
        "messages": processed_msgs,
        "edges": list(edges.values()),
        "narrator": {
            "name": nm["name"],
            "conversation_id": nm["conversation_id"],
            "state": n_state,
            "reason": "",
            "detail": "",
            "last_read_seq": nm["last_read_seq"],
            "transcriptMtime": 0,
        }
        if nm
        else None,
        "narratorState": n_state,
        "view": {
            "exists": view_path.is_file() or html_path.is_file(),
            "dir": str(bdir),
            "source": "swarm",
            "json": view_json,
            "jsonMtime": view_mtime,
            "jsonError": view_error,
            "html": html_text,
            "htmlKey": html_key,
            "htmlMtime": html_mtime,
            "htmlError": html_error,
        },
        "allowedFiles": _allowed_files_of(view_json, allowed_roots),
        "urlHosts": ["docs.google.com"],
        "systemAttention": system_attention,
        "builtinOverview": True,
        "graphTab": True,
        "rawTab": True,
    }
    if channels:
        snap["channels"] = channels
    if plan_json:
        snap["plan"] = plan_json
    if frames:
        snap["frames"] = frames
    return snap
