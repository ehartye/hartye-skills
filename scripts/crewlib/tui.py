"""3-pane ANSI terminal UI for crewctl board tui (Roster, Posts, Message)."""

from __future__ import annotations

import os
import shutil
import sys
import textwrap
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from . import LockTimeoutError
from .board import build_snapshot

BUSY_STATUS = "board busy, retrying"

PANES = ("roster", "posts", "message")


@dataclass
class TuiState:
    active_pane: str = "posts"
    zoomed: bool = False
    follow: bool = True
    filter_member: str | None = None
    roster_idx: int = 0
    post_idx: int = 0
    expanded_seqs: set[int] = field(default_factory=set)
    detail_mode: str = "post"  # "post" | "member"
    msg_scroll: int = 0
    quit_requested: bool = False


def _enable_windows_vt() -> None:
    if os.name != "nt":
        return
    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
        handle = kernel32.GetStdHandle(-11)  # STD_OUTPUT_HANDLE
        mode = ctypes.c_uint32()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            kernel32.SetConsoleMode(handle, mode.value | 0x0004)
    except Exception:
        pass


def _read_key_nonblocking(timeout: float) -> str | None:
    """Read a single normalized key name or None on timeout."""
    if os.name == "nt":
        import msvcrt

        deadline = time.monotonic() + max(0.0, timeout)
        while True:
            if msvcrt.kbhit():
                ch = msvcrt.getch()
                if ch in (b"\xe0", b"\x00"):
                    ext = msvcrt.getch()
                    mapping = {
                        b"H": "UP",
                        b"P": "DOWN",
                        b"K": "LEFT",
                        b"M": "RIGHT",
                        b"G": "HOME",
                        b"O": "END",
                    }
                    return mapping.get(ext, "")
                if ch == b"\r":
                    return "ENTER"
                if ch == b"\t":
                    return "TAB"
                if ch == b"\x1b":
                    return "ESC"
                if ch == b" ":
                    return "SPACE"
                try:
                    return ch.decode("utf-8", errors="ignore")
                except Exception:
                    return None
            if time.monotonic() >= deadline:
                return None
            time.sleep(min(0.03, max(0.005, deadline - time.monotonic())))
    else:
        import select

        rlist, _, _ = select.select([sys.stdin.fileno()], [], [], max(0.0, timeout))
        if not rlist:
            return None
        b1 = os.read(sys.stdin.fileno(), 1)
        if not b1:
            return None
        if b1 == b"\x1b":
            # Check if an escape sequence follows immediately.
            r2, _, _ = select.select([sys.stdin.fileno()], [], [], 0.02)
            if not r2:
                return "ESC"
            b2 = os.read(sys.stdin.fileno(), 1)
            if b2 == b"[":
                seq = b""
                for _ in range(6):
                    r3, _, _ = select.select([sys.stdin.fileno()], [], [], 0.01)
                    if not r3:
                        break
                    c = os.read(sys.stdin.fileno(), 1)
                    seq += c
                    if c.isalpha() or c == b"~":
                        break
                ansi_map = {
                    b"A": "UP",
                    b"B": "DOWN",
                    b"C": "RIGHT",
                    b"D": "LEFT",
                    b"H": "HOME",
                    b"F": "END",
                    b"Z": "SHIFT_TAB",
                }
                return ansi_map.get(seq, "ESC")
            return "ESC"
        if b1 in (b"\r", b"\n"):
            return "ENTER"
        if b1 == b"\t":
            return "TAB"
        if b1 == b" ":
            return "SPACE"
        return b1.decode("utf-8", errors="ignore")


def _pad_trunc(text: str, width: int) -> str:
    if width <= 0:
        return ""
    clean = text.replace("\t", "  ").replace("\r", "")
    if len(clean) > width:
        return clean[: max(0, width - 1)] + ("~" if width > 1 else "")
    return clean.ljust(width)


def _filtered_posts(snap: dict[str, Any], st: TuiState) -> list[dict[str, Any]]:
    msgs = snap.get("messages", [])
    if not st.filter_member:
        return msgs
    target = st.filter_member
    return [
        m
        for m in msgs
        if m.get("agent") == target
        or target in (m.get("mentions") or [])
        or target in (m.get("via_channel") or [])
        or m.get("all")
    ]


def _clamp_state(snap: dict[str, Any], st: TuiState) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    members = snap.get("members", [])
    posts = _filtered_posts(snap, st)
    if members:
        st.roster_idx = max(0, min(st.roster_idx, len(members) - 1))
    else:
        st.roster_idx = 0
    if posts:
        if st.follow:
            st.post_idx = len(posts) - 1
        else:
            st.post_idx = max(0, min(st.post_idx, len(posts) - 1))
    else:
        st.post_idx = 0
    return members, posts


def apply_key(key: str, snap: dict[str, Any], st: TuiState) -> None:
    members, posts = _clamp_state(snap, st)
    if not key:
        return
    if key == "q":
        st.quit_requested = True
        return
    if key == "TAB":
        idx = PANES.index(st.active_pane)
        st.active_pane = PANES[(idx + 1) % len(PANES)]
        return
    if key == "SHIFT_TAB":
        idx = PANES.index(st.active_pane)
        st.active_pane = PANES[(idx - 1) % len(PANES)]
        return
    if key == "z":
        st.zoomed = not st.zoomed
        return
    if key == "ESC":
        if st.zoomed:
            st.zoomed = False
        elif st.filter_member:
            st.filter_member = None
        elif st.detail_mode == "member":
            st.detail_mode = "post"
        elif st.active_pane != "posts":
            st.active_pane = "posts"
        return
    if key == "f":
        st.follow = not st.follow
        if st.follow and posts:
            st.post_idx = len(posts) - 1
            st.msg_scroll = 0
        return
    if key == "p":
        if st.filter_member:
            st.filter_member = None
        else:
            if st.active_pane == "roster" and members:
                st.filter_member = members[st.roster_idx]["name"]
            elif posts:
                st.filter_member = posts[st.post_idx].get("agent")
        st.post_idx = max(0, len(_filtered_posts(snap, st)) - 1)
        return
    if key == "ENTER":
        if st.active_pane == "roster":
            st.detail_mode = "member" if st.detail_mode != "member" else "post"
        else:
            st.detail_mode = "post"
            st.active_pane = "message" if st.active_pane != "message" else "posts"
        st.msg_scroll = 0
        return
    if key == "SPACE":
        if posts:
            seq = int(posts[st.post_idx].get("seq") or 0)
            if seq in st.expanded_seqs:
                st.expanded_seqs.remove(seq)
            else:
                st.expanded_seqs.add(seq)
        return
    if key == "[":
        if posts:
            st.follow = False
            st.detail_mode = "post"
            st.post_idx = max(0, st.post_idx - 1)
            st.msg_scroll = 0
        return
    if key == "]":
        if posts:
            st.follow = False
            st.detail_mode = "post"
            st.post_idx = min(len(posts) - 1, st.post_idx + 1)
            st.msg_scroll = 0
        return

    if key in ("j", "DOWN"):
        if st.active_pane == "roster" and members:
            st.roster_idx = min(len(members) - 1, st.roster_idx + 1)
        elif st.active_pane == "posts" and posts:
            st.follow = False
            st.post_idx = min(len(posts) - 1, st.post_idx + 1)
            st.msg_scroll = 0
        elif st.active_pane == "message":
            st.msg_scroll += 1
        return
    if key in ("k", "UP"):
        if st.active_pane == "roster" and members:
            st.roster_idx = max(0, st.roster_idx - 1)
        elif st.active_pane == "posts" and posts:
            st.follow = False
            st.post_idx = max(0, st.post_idx - 1)
            st.msg_scroll = 0
        elif st.active_pane == "message":
            st.msg_scroll = max(0, st.msg_scroll - 1)
        return
    if key in ("g", "HOME"):
        if st.active_pane == "roster":
            st.roster_idx = 0
        elif st.active_pane == "posts":
            st.follow = False
            st.post_idx = 0
            st.msg_scroll = 0
        elif st.active_pane == "message":
            st.msg_scroll = 0
        return
    if key in ("G", "END"):
        if st.active_pane == "roster" and members:
            st.roster_idx = len(members) - 1
        elif st.active_pane == "posts" and posts:
            st.post_idx = len(posts) - 1
            st.follow = True
            st.msg_scroll = 0
        return


def render_frame(
    snap: dict[str, Any],
    st: TuiState,
    *,
    width: int = 100,
    height: int = 28,
    use_ansi: bool = True,
    status: str | None = None,
) -> str:
    members, posts = _clamp_state(snap, st)
    width = max(60, width)
    height = max(14, height)

    def _style(txt: str, code: str) -> str:
        return f"\x1b[{code}m{txt}\x1b[0m" if use_ansi else txt

    # Header + footer take 2 lines
    body_h = height - 2
    title = snap.get("title") or snap.get("id") or "Board"
    head_seq = snap.get("head", 0)
    filter_lbl = f" | filter:@{st.filter_member}" if st.filter_member else ""
    follow_lbl = "FOLLOW" if st.follow else "MANUAL"
    status_lbl = f" | {status}" if status else ""
    header = _pad_trunc(
        f" {title} (#{snap.get('id')}) | head:#{head_seq} | members:{len(members)} | {follow_lbl}{filter_lbl}{status_lbl}",
        width,
    )
    footer = _pad_trunc(
        " Keys: j/k/arrows move  g/G top/bot  Enter detail  Space expand  [/] msg  f follow  p filter  Tab pane  z zoom  Esc back  q quit",
        width,
    )

    # Build Roster lines
    def _build_roster(w: int, h: int) -> list[str]:
        active = "*" if st.active_pane == "roster" else " "
        lines = [_style(_pad_trunc(f"[{active}Roster ({len(members)})]", w), "1")]
        avail = max(1, h - 1)
        start = max(0, min(st.roster_idx - avail // 2, max(0, len(members) - avail)))
        for idx in range(start, min(len(members), start + avail)):
            m = members[idx]
            sel = ">" if idx == st.roster_idx else " "
            st_code = {"working": "W", "waiting": ".", "killed": "X", "quota_paused": "Q", "stopped": "S"}.get(m.get("status", ""), "?")
            unread = m.get("unread") or 0
            u_str = f"+{unread}" if unread else ""
            row = _pad_trunc(f"{sel}[{st_code}] @{m['name']} ({m.get('role','')}) {u_str}", w)
            if idx == st.roster_idx and use_ansi:
                row = _style(row, "7")
            lines.append(row)
        while len(lines) < h:
            lines.append(" " * w)
        return lines[:h]

    # Build Posts lines
    def _build_posts(w: int, h: int) -> list[str]:
        active = "*" if st.active_pane == "posts" else " "
        lines = [_style(_pad_trunc(f"[{active}Posts ({len(posts)})]", w), "1")]
        avail = max(1, h - 1)
        entries: list[tuple[int, str]] = []
        for idx, p in enumerate(posts):
            seq = int(p.get("seq") or 0)
            sel = ">" if idx == st.post_idx else " "
            ch = f" #{p['channel']}" if p.get("channel") and p.get("channel") != "main" else ""
            raw_text = str(p.get("text") or "")
            if seq in st.expanded_seqs:
                wrapped = textwrap.wrap(raw_text, max(12, w - 6)) or [""]
                entries.append((idx, _pad_trunc(f"{sel}#{seq} @{p.get('agent')}{ch}: {wrapped[0]}", w)))
                for cont in wrapped[1:]:
                    entries.append((idx, _pad_trunc(f"     {cont}", w)))
            else:
                one = " ".join(raw_text.split())
                entries.append((idx, _pad_trunc(f"{sel}#{seq} @{p.get('agent')}{ch}: {one}", w)))
        sel_line = next((li for li, (pidx, _) in enumerate(entries) if pidx == st.post_idx), 0)
        start = max(0, min(sel_line - avail // 2, max(0, len(entries) - avail)))
        for li in range(start, min(len(entries), start + avail)):
            pidx, text = entries[li]
            if pidx == st.post_idx and use_ansi:
                text = _style(text, "7")
            lines.append(text)
        while len(lines) < h:
            lines.append(" " * w)
        return lines[:h]

    # Build Message/Detail lines
    def _build_message(w: int, h: int) -> list[str]:
        active = "*" if st.active_pane == "message" else " "
        if st.detail_mode == "member" and members:
            m = members[st.roster_idx]
            lines_raw = [
                f"Member: @{m['name']}  role={m.get('role')}  status={m.get('status')}",
                f"Model: {m.get('model') or '(default)'}  WS: {m.get('workspace_mode')} {m.get('workspace')}",
                f"Read: #{m.get('last_read_seq', 0)}  Unread: {m.get('unread', 0)}  Posts: {m.get('posts', 0)}",
                f"Channels: {', '.join(m.get('channels') or ['main'])}",
                f"Activity: {m.get('activity') or '(none)'}",
            ]
            hdr = f"[{active}Message / Member @{m['name']}]"
        elif posts:
            p = posts[st.post_idx]
            hdr = f"[{active}Message #{p.get('seq')} by @{p.get('agent')}]"
            meta = f"Time: {p.get('time', '')}  Channel: #{p.get('channel') or 'main'}"
            if p.get("mentions"):
                meta += "  To: " + " ".join(f"@{x}" for x in p["mentions"])
            if p.get("all"):
                meta += "  @all"
            lines_raw = [meta, "-" * min(w, len(meta))]
            for para in str(p.get("text") or "").splitlines() or [""]:
                lines_raw.extend(textwrap.wrap(para, max(12, w)) or [""])
        else:
            hdr = f"[{active}Message (empty)]"
            lines_raw = ["(no posts yet)"]

        out = [_style(_pad_trunc(hdr, w), "1")]
        avail = max(1, h - 1)
        start = min(st.msg_scroll, max(0, len(lines_raw) - avail))
        for line in lines_raw[start : start + avail]:
            out.append(_pad_trunc(line, w))
        while len(out) < h:
            out.append(" " * w)
        return out[:h]

    if st.zoomed:
        if st.active_pane == "roster":
            body_lines = _build_roster(width, body_h)
        elif st.active_pane == "message":
            body_lines = _build_message(width, body_h)
        else:
            body_lines = _build_posts(width, body_h)
    else:
        left_w = max(24, min(36, width // 3))
        right_w = width - left_w - 1
        posts_h = max(6, (body_h * 3) // 5)
        msg_h = body_h - posts_h - 1
        left_lines = _build_roster(left_w, body_h)
        right_top = _build_posts(right_w, posts_h)
        right_bot = _build_message(right_w, msg_h)
        right_lines = right_top + ["-" * right_w] + right_bot
        body_lines = [f"{left_lines[i]}|{right_lines[i]}" for i in range(body_h)]

    return "\n".join([_style(header, "1;7"), *body_lines, _style(footer, "7")])


def refresh_snapshot(
    state_dir: Path,
    *,
    board_id: str,
    last: dict[str, Any],
    lock_timeout: float,
) -> tuple[dict[str, Any], str | None]:
    """One interactive-loop refresh: a new snapshot, or the last one plus a busy status.

    Another command (for example a workspace create or land) may hold the board lock longer
    than the timeout; the viewer keeps showing the last frame and retries on the next tick
    instead of exiting.
    """
    try:
        return build_snapshot(state_dir, board_id=board_id, lock_timeout=lock_timeout), None
    except LockTimeoutError:
        return last, BUSY_STATUS


def first_snapshot(
    state_dir: Path,
    *,
    board_id: str,
    lock_timeout: float,
    on_busy: Callable[[], bool],
) -> dict[str, Any] | None:
    """Take the interactive viewer's first snapshot, waiting out a busy board.

    Each attempt waits up to `lock_timeout` for the board lock. After a timed-out attempt
    `on_busy()` runs (the viewer shows the busy status there); it returns False to stop waiting,
    in which case the result is None. Other errors, such as a missing board, propagate.
    """
    while True:
        try:
            return build_snapshot(state_dir, board_id=board_id, lock_timeout=lock_timeout)
        except LockTimeoutError:
            if not on_busy():
                return None


def run_tui(
    state_dir: Path,
    *,
    board_id: str,
    once: bool = False,
    interval: float = 1.0,
    lock_timeout: float = 10.0,
) -> dict[str, Any]:
    st = TuiState()
    term_size = shutil.get_terminal_size((100, 28))
    if once or not sys.stdin.isatty() or not sys.stdout.isatty():
        snap = build_snapshot(state_dir, board_id=board_id, lock_timeout=lock_timeout)
        frame = render_frame(snap, st, width=term_size.columns, height=term_size.lines, use_ansi=sys.stdout.isatty())
        print(frame)
        return {"ok": True, "id": board_id, "rendered_once": True}

    _enable_windows_vt()
    old_termios = None
    if os.name != "nt":
        import termios
        import tty

        fd = sys.stdin.fileno()
        old_termios = termios.tcgetattr(fd)
        tty.setcbreak(fd)

    try:
        sys.stdout.write("\x1b[?1049h\x1b[?25l")
        sys.stdout.flush()
        last_refresh = 0.0
        tick = max(0.2, interval)
        # Keep keys responsive while the board is busy: wait at most one tick for the lock.
        tick_lock_timeout = min(lock_timeout, tick)

        def _show_busy() -> bool:
            sys.stdout.write(f"\x1b[H\x1b[2J {board_id}: {BUSY_STATUS} (q to quit)")
            sys.stdout.flush()
            return _read_key_nonblocking(0.15) != "q"

        first = first_snapshot(state_dir, board_id=board_id, lock_timeout=tick_lock_timeout, on_busy=_show_busy)
        if first is None:
            return {"ok": True, "id": board_id, "exited": True}
        snap = first
        status: str | None = None
        while not st.quit_requested:
            now = time.monotonic()
            if now - last_refresh >= tick:
                snap, status = refresh_snapshot(
                    state_dir, board_id=board_id, last=snap, lock_timeout=tick_lock_timeout
                )
                last_refresh = time.monotonic()
            ts = shutil.get_terminal_size((100, 28))
            frame = render_frame(snap, st, width=ts.columns, height=ts.lines, use_ansi=True, status=status)
            sys.stdout.write("\x1b[H" + frame)
            sys.stdout.flush()

            key = _read_key_nonblocking(0.15)
            if key:
                apply_key(key, snap, st)
    finally:
        sys.stdout.write("\x1b[?25h\x1b[?1049l")
        sys.stdout.flush()
        if old_termios is not None:
            import termios

            termios.tcsetattr(sys.stdin.fileno(), termios.TCSADRAIN, old_termios)

    return {"ok": True, "id": board_id, "exited": True}
