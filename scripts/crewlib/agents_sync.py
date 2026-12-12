"""Dual-mode agent sync, verification, listing, and removal."""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import stat
import sys
from pathlib import Path
from typing import Any

from . import UsageError, ValidationError, plugin_root, plugin_version
from .store import atomic_write_bytes, atomic_write_json, read_json_file

MANIFEST_NAME = ".crew-sync-manifest.json"
HOOKS_DIR_NAME = "_crew_hooks"
_UNQUOTED_HOOK_CMD_RE = re.compile(
    r"^([ \t]*command:[ \t]*)(__CREW_HOOK_RUNNER__[^\r\n]*)$",
    re.MULTILINE,
)


def _target_agents_dir(
    *,
    scope: str,
    project_dir: str | None = None,
    home_dir: str | None = None,
) -> Path:
    if scope == "project":
        base = Path(project_dir).expanduser().resolve() if project_dir else Path.cwd().resolve()
        return base / ".claude" / "agents"
    if scope == "user":
        base = Path(home_dir).expanduser().resolve() if home_dir else Path.home().resolve()
        return base / ".claude" / "agents"
    raise UsageError(f"Invalid scope {scope!r}; expected 'project' or 'user'")


def _plugin_agent_files(root: Path) -> list[Path]:
    adir = root / "agents"
    if not adir.is_dir():
        return []
    return sorted(p for p in adir.iterdir() if p.is_file() and p.suffix == ".md")


def _hook_source_files(root: Path) -> dict[str, Path]:
    """Map relative path inside _crew_hooks/ to source Path."""
    sdir = root / "scripts"
    out: dict[str, Path] = {}
    ctl = sdir / "crewctl.py"
    if not ctl.is_file():
        raise UsageError(f"Missing {ctl}")
    out["crewctl.py"] = ctl

    lib_dir = sdir / "crewlib"
    if not lib_dir.is_dir():
        raise UsageError(f"Missing {lib_dir}")
    hooks_entry = lib_dir / "agent_hooks.py"
    if hooks_entry.is_file():
        out["agent_hooks.py"] = hooks_entry
    for p in sorted(lib_dir.rglob("*")):
        if not p.is_file():
            continue
        if "__pycache__" in p.parts or p.suffix in {".pyc", ".pyo"}:
            continue
        rel = p.relative_to(sdir).as_posix()
        out[rel] = p
    return out


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _quote_yaml_single(val: str) -> str:
    return "'" + val.replace("'", "''") + "'"


def render_agent_markdown(template_text: str, target_agents_dir: Path, exe: str | None = None) -> bytes:
    """Substitute __CREW_HOOK_RUNNER__ and __CREWCTL_CMD__ into agent markdown."""
    py = exe or sys.executable
    hooks_dir = target_agents_dir / HOOKS_DIR_NAME
    hook_cmd = f'"{py}" -B "{hooks_dir / "agent_hooks.py"}"'
    ctl_cmd = f'"{py}" -B "{hooks_dir / "crewctl.py"}"'

    # First handle unquoted `command: __CREW_HOOK_RUNNER__ ...` lines so YAML stays valid
    # when hook_cmd starts with double quotes.
    def _wrap_unquoted(match: re.Match[str]) -> str:
        prefix, rhs = match.group(1), match.group(2).strip()
        expanded = rhs.replace("__CREW_HOOK_RUNNER__", hook_cmd)
        return f"{prefix}{_quote_yaml_single(expanded)}"

    rendered = _UNQUOTED_HOOK_CMD_RE.sub(_wrap_unquoted, template_text)

    # Handle single-quoted `'__CREW_HOOK_RUNNER__ ...'` (escape any single quotes in paths).
    if "__CREW_HOOK_RUNNER__" in rendered:
        rendered = rendered.replace("__CREW_HOOK_RUNNER__", hook_cmd.replace("'", "''"))
    rendered = rendered.replace("__CREWCTL_CMD__", ctl_cmd)
    return rendered.encode("utf-8")


def list_agents(
    *,
    scope: str = "plugin",
    project_dir: str | None = None,
    home_dir: str | None = None,
    root: Path | None = None,
) -> dict[str, Any]:
    proot = root or plugin_root()
    if scope == "plugin":
        files = _plugin_agent_files(proot)
        return {
            "ok": True,
            "scope": "plugin",
            "agents_dir": str(proot / "agents"),
            "agents": [{"name": p.stem, "file": str(p)} for p in files],
        }
    tdir = _target_agents_dir(scope=scope, project_dir=project_dir, home_dir=home_dir)
    manifest = read_json_file(tdir / MANIFEST_NAME)
    tracked = set((manifest or {}).get("agents", {}).keys()) if isinstance(manifest, dict) else set()
    existing = sorted(p for p in tdir.iterdir() if p.is_file() and p.suffix == ".md") if tdir.is_dir() else []
    return {
        "ok": True,
        "scope": scope,
        "agents_dir": str(tdir),
        "manifest_present": (tdir / MANIFEST_NAME).is_file(),
        "agents": [
            {"name": p.stem, "file": str(p), "managed": p.name in tracked}
            for p in existing
        ],
    }


def sync_agents(
    *,
    scope: str = "project",
    project_dir: str | None = None,
    home_dir: str | None = None,
    dry_run: bool = False,
    force: bool = False,
    root: Path | None = None,
) -> dict[str, Any]:
    proot = root or plugin_root()
    tdir = _target_agents_dir(scope=scope, project_dir=project_dir, home_dir=home_dir)
    agent_files = _plugin_agent_files(proot)
    if not agent_files:
        raise UsageError(f"No agent definitions found under {proot / 'agents'}")

    hook_sources = _hook_source_files(proot)
    existing_manifest = read_json_file(tdir / MANIFEST_NAME)
    tracked_agents = (
        set(existing_manifest.get("agents", {}).keys())
        if isinstance(existing_manifest, dict) and isinstance(existing_manifest.get("agents"), dict)
        else set()
    )

    conflicts: list[str] = []
    rendered_agents: dict[str, bytes] = {}
    for src in agent_files:
        dest = tdir / src.name
        if dest.exists() and src.name not in tracked_agents and not force:
            conflicts.append(str(dest))
        rendered_agents[src.name] = render_agent_markdown(src.read_text(encoding="utf-8"), tdir)

    if conflicts:
        raise ValidationError(
            "Refusing to overwrite unmanaged existing agent file(s) without --force: " + ", ".join(conflicts),
            data={"conflicts": conflicts},
        )

    hook_bytes: dict[str, bytes] = {rel: src.read_bytes() for rel, src in hook_sources.items()}
    manifest: dict[str, Any] = {
        "version": 1,
        "plugin_version": plugin_version(proot),
        "scope": scope,
        "python_executable": sys.executable,
        "agents_dir": str(tdir),
        "agents": {name: _sha256_bytes(data) for name, data in rendered_agents.items()},
        "hooks": {rel: _sha256_bytes(data) for rel, data in hook_bytes.items()},
    }

    if dry_run:
        return {
            "ok": True,
            "dry_run": True,
            "scope": scope,
            "agents_dir": str(tdir),
            "agents_count": len(rendered_agents),
            "hooks_count": len(hook_bytes),
            "manifest": manifest,
        }

    tdir.mkdir(parents=True, exist_ok=True)
    hooks_dir = tdir / HOOKS_DIR_NAME
    hooks_dir.mkdir(parents=True, exist_ok=True)

    # Remove stale tracked agent files if plugin removed an agent.
    for old_name in tracked_agents - set(rendered_agents.keys()):
        old_path = tdir / old_name
        if old_path.is_file():
            old_path.unlink()

    for rel, data in hook_bytes.items():
        dest = hooks_dir / rel
        atomic_write_bytes(dest, data)
        if os.name != "nt" and rel in {"crewctl.py", "agent_hooks.py", "crewlib/agent_hooks.py"}:
            mode = dest.stat().st_mode
            dest.chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    for name, data in rendered_agents.items():
        atomic_write_bytes(tdir / name, data)

    atomic_write_json(tdir / MANIFEST_NAME, manifest)
    return {
        "ok": True,
        "dry_run": False,
        "scope": scope,
        "agents_dir": str(tdir),
        "synced_agents": sorted(rendered_agents.keys()),
        "synced_hooks": sorted(hook_bytes.keys()),
        "manifest_file": str(tdir / MANIFEST_NAME),
    }


def verify_agents(
    *,
    scope: str = "project",
    project_dir: str | None = None,
    home_dir: str | None = None,
    root: Path | None = None,
) -> dict[str, Any]:
    proot = root or plugin_root()
    tdir = _target_agents_dir(scope=scope, project_dir=project_dir, home_dir=home_dir)
    manifest_path = tdir / MANIFEST_NAME
    if not manifest_path.is_file():
        raise ValidationError(f"Sync manifest not found: {manifest_path}")

    manifest = read_json_file(manifest_path)
    if not isinstance(manifest, dict):
        raise ValidationError(f"Corrupt sync manifest: {manifest_path}")

    issues: list[dict[str, str]] = []
    exe = manifest.get("python_executable") if isinstance(manifest.get("python_executable"), str) else sys.executable

    agent_files = _plugin_agent_files(proot)
    expected_agents = {
        p.name: render_agent_markdown(p.read_text(encoding="utf-8"), tdir, exe=exe)
        for p in agent_files
    }
    expected_hooks = {rel: src.read_bytes() for rel, src in _hook_source_files(proot).items()}

    # Check agents
    for name, exp_bytes in expected_agents.items():
        dest = tdir / name
        if not dest.is_file():
            issues.append({"kind": "missing_agent", "path": str(dest)})
        else:
            actual = dest.read_bytes()
            if actual != exp_bytes:
                issues.append({"kind": "drifted_agent", "path": str(dest)})

    manifest_agents = manifest.get("agents") if isinstance(manifest.get("agents"), dict) else {}
    for extra in sorted(set(manifest_agents.keys()) - set(expected_agents.keys())):
        issues.append({"kind": "extra_managed_agent", "path": str(tdir / extra)})

    # Check hooks
    hooks_dir = tdir / HOOKS_DIR_NAME
    for rel, exp_bytes in expected_hooks.items():
        dest = hooks_dir / rel
        if not dest.is_file():
            issues.append({"kind": "missing_hook", "path": str(dest)})
        else:
            actual = dest.read_bytes()
            if actual != exp_bytes:
                issues.append({"kind": "drifted_hook", "path": str(dest)})

    if hooks_dir.is_dir():
        for p in sorted(hooks_dir.rglob("*")):
            if not p.is_file() or "__pycache__" in p.parts or p.suffix in {".pyc", ".pyo"}:
                continue
            rel = p.relative_to(hooks_dir).as_posix()
            if rel not in expected_hooks:
                issues.append({"kind": "extra_managed_hook", "path": str(p)})

    if issues:
        raise ValidationError(
            f"Agent sync verification failed with {len(issues)} issue(s)",
            data={"ok": False, "scope": scope, "agents_dir": str(tdir), "issues": issues},
        )
    return {
        "ok": True,
        "scope": scope,
        "agents_dir": str(tdir),
        "verified_agents": len(expected_agents),
        "verified_hooks": len(expected_hooks),
    }


def remove_agents(
    *,
    scope: str = "project",
    project_dir: str | None = None,
    home_dir: str | None = None,
) -> dict[str, Any]:
    tdir = _target_agents_dir(scope=scope, project_dir=project_dir, home_dir=home_dir)
    manifest_path = tdir / MANIFEST_NAME
    if not manifest_path.is_file():
        raise UsageError(f"Sync manifest not found at {manifest_path}; nothing removed")

    manifest = read_json_file(manifest_path)
    if not isinstance(manifest, dict):
        raise UsageError(f"Invalid sync manifest at {manifest_path}")

    removed_agents: list[str] = []
    tracked = manifest.get("agents") if isinstance(manifest.get("agents"), dict) else {}
    for name in sorted(tracked.keys()):
        if not isinstance(name, str) or Path(name).name != name or not name.endswith(".md"):
            continue
        p = tdir / name
        if p.is_file():
            p.unlink()
            removed_agents.append(name)

    hooks_dir = tdir / HOOKS_DIR_NAME
    removed_hooks = False
    if hooks_dir.is_dir():
        shutil.rmtree(hooks_dir)
        removed_hooks = True

    manifest_path.unlink()
    return {
        "ok": True,
        "scope": scope,
        "agents_dir": str(tdir),
        "removed_agents": removed_agents,
        "removed_hooks": removed_hooks,
    }
