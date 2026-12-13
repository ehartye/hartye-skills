"""Cross-platform state storage, advisory file locking, atomic writes, and path safety."""

from __future__ import annotations

import io
import json
import os
import re
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Callable, Iterator, Mapping

from . import LockTimeoutError, UsageError, ValidationError

MEMBER_NAME_RE = re.compile(r"^[a-z][a-z0-9-]{0,31}$")
CHANNEL_NAME_RE = re.compile(r"^[a-z][a-z0-9-]{0,23}$")
SAFE_ID_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}$")
VIEW_ITEM_ID_RE = re.compile(r"^[a-z0-9-]{1,40}$")

RESERVED_MEMBERS = frozenset({"all", "coordinator", "here"})
RESERVED_CHANNELS = frozenset({"main", "all", "here"})

_WIN_RETRY_ATTEMPTS = 10  # POSIX: os.replace PermissionError retries (unchanged from 0.15.0)
# Windows: a reader holding the target open (Python opens without FILE_SHARE_DELETE) makes
# os.replace fail with PermissionError until it closes; keep retrying for up to this long.
_WIN_REPLACE_RETRY_SECONDS = 2.0
_REPLACE_BACKOFF_MAX = 0.05
_LOCK_POLL_INTERVAL = 0.015


def validate_id(value: str, label: str = "id") -> str:
    if not isinstance(value, str) or not SAFE_ID_RE.fullmatch(value):
        raise UsageError(
            f"Invalid {label} {value!r}: must match {SAFE_ID_RE.pattern} without path separators"
        )
    return value


def validate_member_name(name: str, *, allow_coordinator: bool = False) -> str:
    if not isinstance(name, str) or not MEMBER_NAME_RE.fullmatch(name):
        raise UsageError(
            f"Invalid member name {name!r}: must match {MEMBER_NAME_RE.pattern}"
        )
    if name in RESERVED_MEMBERS and not (allow_coordinator and name == "coordinator"):
        raise ValidationError(f"Member name {name!r} is reserved")
    return name


def validate_channel_name(name: str, *, allow_main: bool = False) -> str:
    if not isinstance(name, str) or not CHANNEL_NAME_RE.fullmatch(name):
        raise UsageError(
            f"Invalid channel name {name!r}: must match {CHANNEL_NAME_RE.pattern}"
        )
    if name in RESERVED_CHANNELS and not (allow_main and name == "main"):
        raise ValidationError(f"Channel name {name!r} is reserved")
    return name


DEFAULT_STATE_DIR_NAME = ".crewctl"
STATE_DIR_GITIGNORE = b"*\n"


def _explicit_state_dir(state_dir: str | Path | None, env: Mapping[str, str] | None = None) -> str | None:
    """Return the explicitly chosen state dir (flag, then $CREWCTL_STATE_DIR), or None for the default."""
    if state_dir is not None and str(state_dir).strip():
        return str(state_dir)
    env_dir = (os.environ if env is None else env).get("CREWCTL_STATE_DIR", "").strip()
    return env_dir or None


def uses_default_state_dir(state_dir: str | Path | None = None, *, env: Mapping[str, str] | None = None) -> bool:
    """True when neither a --state-dir value nor $CREWCTL_STATE_DIR chooses the state directory."""
    return _explicit_state_dir(state_dir, env) is None


def resolve_state_dir(state_dir: str | Path | None = None, cwd: Path | None = None) -> Path:
    explicit = _explicit_state_dir(state_dir)
    if explicit is not None:
        return Path(explicit).expanduser().resolve()
    base = (cwd or Path.cwd()).resolve()
    return base / DEFAULT_STATE_DIR_NAME


def ensure_state_dir_ignored(state_dir: Path) -> bool:
    """Make a crewctl-chosen state directory ignore itself in git.

    Creates the directory if needed and writes `.gitignore` containing `*` before anything else is
    written there. An existing `.gitignore` is never overwritten. Returns True if one was written.
    Call this only for the default `./.crewctl`; directories the user chose are left alone.
    Raises UsageError when a file (not a directory) already sits at that path.
    """
    if state_dir.exists() and not state_dir.is_dir():
        raise UsageError(
            f"{state_dir} exists and is not a directory; pass --state-dir <dir> "
            "(or set CREWCTL_STATE_DIR) to keep crewctl state elsewhere"
        )
    state_dir.mkdir(parents=True, exist_ok=True)
    try:
        with open(state_dir / ".gitignore", "xb") as fh:
            fh.write(STATE_DIR_GITIGNORE)
    except FileExistsError:
        return False
    return True


def force_utf8_stdio() -> None:
    """Make stdin/stdout/stderr UTF-8 whatever the locale or console code page.

    Keeps each stream's error handler; skips streams that are missing or cannot be reconfigured
    (for example when an embedding host has replaced them).
    """
    for name in ("stdin", "stdout", "stderr"):
        stream = getattr(sys, name, None)
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        if str(getattr(stream, "encoding", "") or "").lower().replace("_", "-") in {"utf-8", "utf8"}:
            continue
        try:
            reconfigure(encoding="utf-8", errors=getattr(stream, "errors", None) or "strict")
        except (ValueError, OSError, io.UnsupportedOperation):
            continue


def resolve_crewctl_home(home_dir: str | Path | None = None) -> Path:
    if home_dir is not None and str(home_dir).strip():
        return Path(home_dir).expanduser().resolve()
    env_home = os.environ.get("CREWCTL_HOME", "").strip()
    if env_home:
        return Path(env_home).expanduser().resolve()
    return (Path.home() / ".claude" / "crewctl").resolve()


def is_contained_path(
    target: str | Path,
    allowed_roots: list[Path] | tuple[Path, ...],
    *,
    strict: bool = True,
    require_abs: bool = True,
) -> Path | None:
    """Validate and resolve target, ensuring it resides within at least one allowed root.

    Supports both Windows drive-letter paths (drive letter, colon, backslash-separated segments)
    and POSIX '/' paths.
    Rejects '%', NUL bytes, and explicit '..' traversal segments.
    """
    raw = str(target)
    if not raw or len(raw) > 4096 or "%" in raw or "\x00" in raw:
        return None
    p = Path(raw)
    if require_abs and not p.is_absolute():
        return None
    if ".." in p.parts:
        return None
    try:
        resolved = p.resolve(strict=strict)
    except OSError:
        return None
    for root in allowed_roots:
        try:
            root_resolved = root.resolve(strict=False)
            if resolved.is_relative_to(root_resolved):
                return resolved
        except OSError:
            continue
    return None


def _ensure_lock_byte(fd: int) -> None:
    size = os.fstat(fd).st_size
    if size < 1:
        os.lseek(fd, 0, os.SEEK_SET)
        os.write(fd, b"\0")


@contextmanager
def session_lock(session_dir: Path, timeout: float = 10.0) -> Iterator[None]:
    """Acquire a cross-platform non-blocking advisory lock on <session_dir>/.lock."""
    session_dir.mkdir(parents=True, exist_ok=True)
    lock_path = session_dir / ".lock"
    flags = os.O_CREAT | os.O_RDWR
    fd = os.open(str(lock_path), flags, 0o666)
    locked = False
    deadline = time.monotonic() + max(0.0, float(timeout))
    try:
        _ensure_lock_byte(fd)
        if os.name == "nt":
            import msvcrt

            while True:
                try:
                    os.lseek(fd, 0, os.SEEK_SET)
                    msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                    locked = True
                    break
                except OSError as exc:
                    if time.monotonic() >= deadline:
                        raise LockTimeoutError(
                            f"Timed out after {timeout:.2f}s waiting for lock {lock_path}"
                        ) from exc
                    time.sleep(_LOCK_POLL_INTERVAL)
        else:
            import fcntl

            while True:
                try:
                    os.lseek(fd, 0, os.SEEK_SET)
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    locked = True
                    break
                except OSError as exc:
                    if time.monotonic() >= deadline:
                        raise LockTimeoutError(
                            f"Timed out after {timeout:.2f}s waiting for lock {lock_path}"
                        ) from exc
                    time.sleep(_LOCK_POLL_INTERVAL)
        yield
    finally:
        if locked:
            try:
                if os.name == "nt":
                    import msvcrt

                    os.lseek(fd, 0, os.SEEK_SET)
                    msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl

                    os.lseek(fd, 0, os.SEEK_SET)
                    fcntl.flock(fd, fcntl.LOCK_UN)
            except OSError:
                pass
        os.close(fd)


def atomic_write_bytes(target: Path, data: bytes) -> None:
    """Atomically write bytes to target using NamedTemporaryFile + fsync + os.replace."""
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=str(target.parent),
            prefix=f".{target.name}.",
            suffix=".tmp",
            delete=False,
        ) as tf:
            tmp_path = Path(tf.name)
            tf.write(data)
            tf.flush()
            os.fsync(tf.fileno())
        delay = 0.01
        on_windows = os.name == "nt"
        deadline = time.monotonic() + _WIN_REPLACE_RETRY_SECONDS
        attempt = 0
        while True:
            try:
                os.replace(tmp_path, target)
                tmp_path = None
                return
            except PermissionError:
                attempt += 1
                out_of_budget = (
                    time.monotonic() >= deadline if on_windows else attempt >= _WIN_RETRY_ATTEMPTS
                )
                if out_of_budget:
                    raise
                time.sleep(delay)
                delay = min(_REPLACE_BACKOFF_MAX, delay * 1.5)
    finally:
        if tmp_path is not None and tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass


def atomic_write_text(target: Path, text: str) -> None:
    atomic_write_bytes(target, text.encode("utf-8"))


def atomic_write_json(target: Path, obj: Any, *, indent: int = 2) -> None:
    payload = json.dumps(obj, indent=indent, ensure_ascii=False) + "\n"
    atomic_write_text(target, payload)


READ_RETRY_SECONDS = 1.0


def read_bytes_retrying(
    target: Path,
    *,
    retry_permission: bool | None = None,
    retry_seconds: float = READ_RETRY_SECONDS,
    sleep: Callable[[float], None] = time.sleep,
) -> bytes | None:
    """Return the file's bytes, or None when it is missing or cannot be read.

    On Windows a reader that opens a file while another process swaps it in with `os.replace`
    can hit a sharing violation (PermissionError) although the file exists. When
    `retry_permission` is true (default: on Windows only) a PermissionError is retried with short
    backoff for up to `retry_seconds` before giving up. Elsewhere, and for every other OSError
    (FileNotFoundError included), the result is None at once, as before.
    """
    if retry_permission is None:
        retry_permission = os.name == "nt"
    deadline = time.monotonic() + max(0.0, retry_seconds)
    delay = 0.005
    while True:
        try:
            return target.read_bytes()
        except PermissionError:
            # A directory also raises PermissionError on Windows; that is not a race.
            if not retry_permission or target.is_dir() or time.monotonic() >= deadline:
                return None
            sleep(delay)
            delay = min(0.05, delay * 2)
        except OSError:
            return None


def read_json_file(target: Path, default: Any = None) -> Any:
    raw = read_bytes_retrying(target)
    if raw is None:
        return default
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return default


def append_jsonl(target: Path, obj: Any) -> None:
    """Append a single UTF-8 JSON line terminated by \\n and fsync."""
    target.parent.mkdir(parents=True, exist_ok=True)
    need_leading_nl = False
    if target.is_file() and target.stat().st_size > 0:
        with open(target, "rb") as rf:
            rf.seek(-1, os.SEEK_END)
            if rf.read(1) != b"\n":
                need_leading_nl = True
    line = json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + "\n"
    if need_leading_nl:
        line = "\n" + line
    with open(target, "a", encoding="utf-8", newline="\n") as f:
        f.write(line)
        f.flush()
        os.fsync(f.fileno())


def read_jsonl(target: Path) -> list[dict[str, Any]]:
    """Read JSONL rows, safely skipping blank or torn/incomplete lines."""
    data = read_bytes_retrying(target)
    if data is None:
        return []
    out: list[dict[str, Any]] = []
    raw = data.decode("utf-8", errors="replace")
    for line in raw.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        try:
            obj = json.loads(stripped)
            if isinstance(obj, dict):
                out.append(obj)
        except json.JSONDecodeError:
            # Skip torn/incomplete trailing lines safely.
            continue
    return out


def slugify(text: str, max_len: int = 40) -> str:
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", text.strip().lower()).strip("-_")
    if not slug:
        slug = "session"
    return slug[:max_len].strip("-_") or "session"
