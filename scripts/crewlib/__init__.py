"""Shared constants, errors, and helpers for the hartye-skills orchestration CLI."""

from __future__ import annotations

import json
from pathlib import Path

EXIT_OK = 0
EXIT_FAIL = 1
EXIT_USAGE = 2
EXIT_WAIT_TIMEOUT = 3
EXIT_LOCK_TIMEOUT = 4


class CrewError(Exception):
    """Base error with deterministic CLI exit code."""

    exit_code: int = EXIT_FAIL

    def __init__(self, message: str, *, exit_code: int | None = None, data: dict | None = None) -> None:
        super().__init__(message)
        if exit_code is not None:
            self.exit_code = exit_code
        self.data = data or {}


class ValidationError(CrewError):
    exit_code = EXIT_FAIL


class UsageError(CrewError):
    exit_code = EXIT_USAGE


class WaitTimeoutError(CrewError):
    exit_code = EXIT_WAIT_TIMEOUT


class LockTimeoutError(CrewError):
    exit_code = EXIT_LOCK_TIMEOUT


def plugin_root(start: Path | None = None) -> Path:
    """Resolve the hartye-skills plugin root directory."""
    here = (start or Path(__file__)).resolve()
    for parent in [here, *here.parents]:
        if (parent / "scripts" / "crewctl.py").is_file() and (
            (parent / ".claude-plugin" / "plugin.json").is_file() or (parent / "agents").is_dir()
        ):
            return parent
    return Path(__file__).resolve().parents[2]


def plugin_version(root: Path | None = None) -> str:
    """Read version from .claude-plugin/plugin.json, or '0.0.0' if unavailable."""
    base = root or plugin_root()
    pjson = base / ".claude-plugin" / "plugin.json"
    try:
        data = json.loads(pjson.read_text(encoding="utf-8"))
        v = data.get("version")
        return str(v) if isinstance(v, str) and v else "0.0.0"
    except (OSError, json.JSONDecodeError):
        return "0.0.0"
