"""Crew-up session lifecycle, artifacts, ownership, milestones, and integrity checks."""

from __future__ import annotations

import json
import os
import posixpath
import re
from datetime import datetime, timezone
from pathlib import Path, PurePath
from typing import Any

from . import UsageError, ValidationError
from . import integrity as _integrity
from .store import (
    atomic_write_json,
    atomic_write_text,
    read_json_file,
    session_lock,
    slugify,
    validate_id,
    validate_member_name,
)

EXECUTION_PATHS = ("auto", "general", "iterative", "doc-review", "math-proof", "math-large")
INTEGRITY_MODES = ("development", "demo", "benchmark")
ARTIFACT_KINDS = ("request", "plan", "progress")

_PATH_SIGNALS: list[tuple[str, re.Pattern[str]]] = [
    ("math-large", re.compile(r"\b(?:very\s+large\s+team|large\s+proof\s+team|many\s+provers)\b", re.I)),
    ("math-proof", re.compile(r"\b(?:prove\s+(?:the\s+|this\s+)?theorem|formal\s+proof|math\s+proof)\b", re.I)),
    ("doc-review", re.compile(r"\b(?:review\s+(?:this|the)\s+(?:paper|design\s+doc|doc)|critique\s+(?:this|the)\s+(?:design\s+doc|paper|doc))\b", re.I)),
    ("iterative", re.compile(r"\b(?:keep\s+it\s+small|keep\s+it\s+focused|keep\s+this\s+focused|single[- ]track)\b", re.I)),
]


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def select_execution_path(goal: str, requested: str = "auto") -> str:
    if requested not in EXECUTION_PATHS:
        raise UsageError(f"Unknown execution path {requested!r}; expected one of {EXECUTION_PATHS}")
    if requested != "auto":
        return requested
    text = goal or ""
    for path_name, pat in _PATH_SIGNALS:
        if pat.search(text):
            return path_name
    return "general"


def crew_dir(state_dir: Path, crew_id: str) -> Path:
    validate_id(crew_id, "crew_id")
    return state_dir / "crews" / crew_id


def _load_state(cdir: Path) -> dict[str, Any]:
    state_file = cdir / "state.json"
    data = read_json_file(state_file)
    if not isinstance(data, dict):
        raise UsageError(f"Crew session not found at {cdir}")
    return data


def _save_state(cdir: Path, state: dict[str, Any]) -> None:
    state["updated_at"] = _utc_now()
    atomic_write_json(cdir / "state.json", state)


def init_crew(
    state_dir: Path,
    *,
    goal: str,
    name: str | None = None,
    workdir: str | None = None,
    path_mode: str = "auto",
    integrity: str = "development",
    crew_id: str | None = None,
    lock_timeout: float = 10.0,
) -> dict[str, Any]:
    if not goal or not goal.strip():
        raise UsageError("--goal must be non-empty")
    if integrity not in INTEGRITY_MODES:
        raise UsageError(f"Unknown integrity mode {integrity!r}; expected one of {INTEGRITY_MODES}")

    resolved_path = select_execution_path(goal, path_mode)
    slug = slugify(name or goal)
    cid = validate_id(crew_id or slug, "crew_id")

    if workdir and workdir.strip():
        wdir = Path(workdir).expanduser().resolve()
    else:
        wdir = (Path.home() / "teamwork_projects" / slug).resolve()
    wdir.mkdir(parents=True, exist_ok=True)

    cdir = crew_dir(state_dir, cid)
    with session_lock(cdir, timeout=lock_timeout):
        if (cdir / "state.json").is_file():
            raise ValidationError(f"Crew session {cid!r} already exists")
        now = _utc_now()
        state: dict[str, Any] = {
            "version": 1,
            "id": cid,
            "slug": slug,
            "goal": goal.strip(),
            "workdir": str(wdir),
            "path": resolved_path,
            "single_track": resolved_path == "iterative",
            "integrity": integrity,
            "prompt_approved": False,
            "prompt_file": str(cdir / "prompt.md"),
            "artifacts": {
                "request": {"file": str(cdir / "request.md"), "status": "pending", "notes": ""},
                "plan": {"file": str(cdir / "plan.md"), "status": "pending", "notes": ""},
                "progress": {"file": str(cdir / "progress.md"), "status": "pending", "notes": ""},
            },
            "ownership": {},
            "milestones": [],
            "orchestrator_generation": 1,
            "created_at": now,
            "updated_at": now,
        }
        _save_state(cdir, state)
    return {"ok": True, "crew": state, "crew_dir": str(cdir)}


def manage_prompt(
    state_dir: Path,
    *,
    crew_id: str,
    approve: bool = False,
    text_file: str | None = None,
    lock_timeout: float = 10.0,
) -> dict[str, Any]:
    cdir = crew_dir(state_dir, crew_id)
    prompt_path = cdir / "prompt.md"
    with session_lock(cdir, timeout=lock_timeout):
        state = _load_state(cdir)
        if text_file:
            src = Path(text_file).expanduser().resolve()
            if not src.is_file():
                raise UsageError(f"Prompt text file does not exist: {src}")
            content = src.read_text(encoding="utf-8")
            atomic_write_text(prompt_path, content)
            state["prompt_approved"] = bool(approve)
        elif approve:
            if not prompt_path.is_file():
                # Seed a minimal prompt artifact if user approves directly.
                atomic_write_text(
                    prompt_path,
                    f"# Crew Prompt: {state['slug']}\n\nGoal: {state['goal']}\n"
                    f"Path: {state['path']}\nIntegrity: {state['integrity']}\n"
                    f"Workdir: {state['workdir']}\n",
                )
            state["prompt_approved"] = True
        _save_state(cdir, state)
        text = prompt_path.read_text(encoding="utf-8") if prompt_path.is_file() else ""
    return {
        "ok": True,
        "id": crew_id,
        "prompt_file": str(prompt_path),
        "prompt_approved": state["prompt_approved"],
        "text": text,
    }


def manage_artifact(
    state_dir: Path,
    *,
    crew_id: str,
    kind: str,
    write_file: str | None = None,
    update_status: str | None = None,
    lock_timeout: float = 10.0,
) -> dict[str, Any]:
    if kind not in ARTIFACT_KINDS:
        raise UsageError(f"Invalid artifact kind {kind!r}; expected one of {ARTIFACT_KINDS}")
    cdir = crew_dir(state_dir, crew_id)
    art_path = cdir / f"{kind}.md"
    with session_lock(cdir, timeout=lock_timeout):
        state = _load_state(cdir)
        if write_file:
            src = Path(write_file).expanduser().resolve()
            if not src.is_file():
                raise UsageError(f"Artifact source file does not exist: {src}")
            atomic_write_text(art_path, src.read_text(encoding="utf-8"))
        if update_status:
            try:
                patch = json.loads(update_status)
            except json.JSONDecodeError as exc:
                raise UsageError(f"--update-status must be valid JSON: {exc}") from exc
            if not isinstance(patch, dict):
                raise UsageError("--update-status must be a JSON object")
            entry = state.setdefault("artifacts", {}).setdefault(kind, {"file": str(art_path)})
            entry.update(patch)
            entry["file"] = str(art_path)
        _save_state(cdir, state)
        content = art_path.read_text(encoding="utf-8") if art_path.is_file() else ""
    return {
        "ok": True,
        "id": crew_id,
        "kind": kind,
        "file": str(art_path),
        "metadata": state["artifacts"].get(kind, {}),
        "content": content,
    }


OWNERSHIP_OPS = ("claim", "release", "check", "list")


def _case_rule(case_insensitive: bool | None) -> bool:
    """Claim comparison rule: case-insensitive on Windows, case-sensitive elsewhere, unless given."""
    return os.name == "nt" if case_insensitive is None else bool(case_insensitive)


def normalize_owned_path(raw: str, workdir: Path) -> str:
    """Record a claimed path in the spelling it was given.

    A path inside `workdir` becomes workdir-relative POSIX text with `.` and `..` collapsed
    lexically and its case untouched; the workdir itself is `.`. An absolute path that names a
    location inside the workdir through a different spelling of the workdir prefix (a symlinked
    temp dir, a short name) is matched by resolving its ancestors only, so the tail keeps its
    given case. A path outside the workdir is stored as its resolved absolute path.

    Any rooted path is absolute, never workdir-relative: on Windows `/x` or a backslash-rooted `x` (a root
    without a drive) is anchored at the workdir's drive, as 0.15.0 did.
    """
    given = Path(raw)
    if not (given.root or given.drive):
        rel = posixpath.normpath(given.as_posix())
        if rel != ".." and not rel.startswith("../"):
            return rel
    if not given.is_absolute():
        given = workdir / given
    absolute = Path(os.path.normpath(given))
    ancestors = (absolute, *absolute.parents)
    for match in (lambda a: a == workdir, lambda a: a.resolve() == workdir):
        for anc in ancestors:
            if match(anc):
                tail = absolute.parts[len(anc.parts):]
                return "/".join(tail) if tail else "."
    return str(absolute.resolve())


def _claim_key(
    path: str, case_insensitive: bool, workdir: Path | str | None
) -> tuple[bool, tuple[str, ...]]:
    pure = PurePath(path)
    absolute = pure.is_absolute()
    if not absolute and workdir is not None and not (pure.root or pure.drive):
        pure = PurePath(workdir) / pure
        absolute = True
    parts = pure.parts
    if case_insensitive:
        parts = tuple(part.casefold() for part in parts)
    return absolute, parts


def same_owned_path(
    a: str, b: str, *, case_insensitive: bool | None = None, workdir: Path | str | None = None
) -> bool:
    """True when two recorded claims name the same path under the platform case rule.

    With `workdir`, workdir-relative claims are anchored there before comparing.
    """
    ci = _case_rule(case_insensitive)
    return _claim_key(a, ci, workdir) == _claim_key(b, ci, workdir)


def paths_overlap(
    a: str, b: str, *, case_insensitive: bool | None = None, workdir: Path | str | None = None
) -> bool:
    """True when two recorded claims are equal or one contains the other.

    `.` (the whole workdir) overlaps every workdir-relative claim. With `workdir` (the resolved
    crew workdir), relative claims are anchored there, so an absolute claim that contains the
    workdir (`..`, a parent, a drive root) overlaps every workdir-relative claim. Without it, a
    relative claim never overlaps an absolute one.
    """
    ci = _case_rule(case_insensitive)
    abs_a, pa = _claim_key(a, ci, workdir)
    abs_b, pb = _claim_key(b, ci, workdir)
    if abs_a != abs_b:
        return False
    n = min(len(pa), len(pb))
    return pa[:n] == pb[:n]


def manage_ownership(
    state_dir: Path,
    *,
    crew_id: str,
    op: str,
    agent: str | None = None,
    paths: list[str] | None = None,
    lock_timeout: float = 10.0,
    case_insensitive: bool | None = None,
) -> dict[str, Any]:
    if op not in OWNERSHIP_OPS:
        raise UsageError(f"Invalid ownership operation {op!r}; expected one of {OWNERSHIP_OPS}")
    paths = list(paths or [])
    if agent is not None:
        validate_member_name(agent, allow_coordinator=True)
    cdir = crew_dir(state_dir, crew_id)

    if op == "list":
        if paths:
            raise UsageError("--paths is not used by own list")
        state = _load_state(cdir)
        recorded: dict[str, list[str]] = state.get("ownership") or {}
        if agent is None:
            listed = {name: list(owned) for name, owned in recorded.items()}
        else:
            listed = {agent: list(recorded[agent])} if agent in recorded else {}
        return {"ok": True, "op": "list", "agent": agent, "ownership": listed}

    if agent is None:
        raise UsageError(f"--agent is required for own {op}")
    if op in {"claim", "check"} and not paths:
        raise UsageError(f"--paths is required for own {op}")
    ci = _case_rule(case_insensitive)

    with session_lock(cdir, timeout=lock_timeout):
        state = _load_state(cdir)
        workdir = Path(state["workdir"]).resolve()
        ownership: dict[str, list[str]] = state.setdefault("ownership", {})
        norm_paths = [normalize_owned_path(p, workdir) for p in paths]

        if op == "release":
            if not norm_paths:
                removed = ownership.pop(agent, [])
            else:
                existing = ownership.get(agent, [])
                hit = [
                    any(same_owned_path(p, np, case_insensitive=ci, workdir=workdir) for np in norm_paths)
                    for p in existing
                ]
                removed = [p for p, h in zip(existing, hit) if h]
                remaining = [p for p, h in zip(existing, hit) if not h]
                if remaining:
                    ownership[agent] = remaining
                else:
                    ownership.pop(agent, None)
            _save_state(cdir, state)
            return {"ok": True, "op": "release", "agent": agent, "released": removed, "ownership": ownership}

        conflicts: list[dict[str, str]] = []
        for req in norm_paths:
            for owner, owner_paths in ownership.items():
                if owner == agent:
                    continue
                for opath in owner_paths:
                    if paths_overlap(req, opath, case_insensitive=ci, workdir=workdir):
                        conflicts.append({"path": req, "owner": owner, "owned_path": opath})
        if conflicts:
            raise ValidationError(
                "File ownership conflict: "
                + "; ".join(f"{c['path']} overlaps {c['owner']}:{c['owned_path']}" for c in conflicts),
                data={"conflicts": conflicts, "ownership": ownership},
            )
        if op == "claim":
            cur = ownership.setdefault(agent, [])
            for np in norm_paths:
                if not any(same_owned_path(np, c, case_insensitive=ci, workdir=workdir) for c in cur):
                    cur.append(np)
            _save_state(cdir, state)
        return {"ok": True, "op": op, "agent": agent, "paths": norm_paths, "ownership": ownership}


def ensure_scratch(state_dir: Path, *, crew_id: str, agent: str, lock_timeout: float = 10.0) -> dict[str, Any]:
    validate_member_name(agent, allow_coordinator=True)
    cdir = crew_dir(state_dir, crew_id)
    with session_lock(cdir, timeout=lock_timeout):
        _load_state(cdir)
        sdir = (cdir / "scratch" / agent).resolve()
        sdir.mkdir(parents=True, exist_ok=True)
    return {"ok": True, "id": crew_id, "agent": agent, "scratch_dir": str(sdir)}


def manage_milestone(
    state_dir: Path,
    *,
    crew_id: str,
    op: str,
    milestone_id: str | None = None,
    summary: str | None = None,
    lock_timeout: float = 10.0,
) -> dict[str, Any]:
    if op not in {"add", "start", "complete", "handoff"}:
        raise UsageError(f"Invalid milestone op {op!r}")
    cdir = crew_dir(state_dir, crew_id)
    with session_lock(cdir, timeout=lock_timeout):
        state = _load_state(cdir)
        milestones: list[dict[str, Any]] = state.setdefault("milestones", [])

        if op == "add":
            mid = validate_id(milestone_id or f"m{len(milestones) + 1}", "milestone")
            if any(m["id"] == mid for m in milestones):
                raise ValidationError(f"Milestone {mid!r} already exists")
            if state.get("single_track") and any(m.get("status") in {"pending", "active"} for m in milestones):
                # Iterative single-track allows sequential milestones, but warn/keep sequential
                pass
            item = {
                "id": mid,
                "summary": (summary or "").strip(),
                "status": "pending",
                "created_at": _utc_now(),
                "started_at": None,
                "completed_at": None,
                "handed_off_at": None,
                "handoff_digest": "",
            }
            milestones.append(item)
            _save_state(cdir, state)
            return {"ok": True, "op": op, "milestone": item}

        mid = validate_id(milestone_id or "", "milestone") if milestone_id else None
        target = None
        if mid:
            target = next((m for m in milestones if m["id"] == mid), None)
        elif milestones:
            target = next((m for m in reversed(milestones) if m["status"] != "handed_off"), milestones[-1])
        if target is None:
            raise UsageError(f"Milestone {milestone_id or '<latest>'} not found")

        now = _utc_now()
        if op == "start":
            if state.get("single_track") and any(
                m["id"] != target["id"] and m["status"] == "active" for m in milestones
            ):
                raise ValidationError("Iterative (--path iterative) allows only one active single-track milestone")
            target["status"] = "active"
            target["started_at"] = target["started_at"] or now
        elif op == "complete":
            target["status"] = "completed"
            target["completed_at"] = now
            if summary:
                target["summary"] = summary.strip()
        elif op == "handoff":
            if not summary or not summary.strip():
                raise UsageError("--summary is required for milestone handoff")
            target["status"] = "handed_off"
            target["completed_at"] = target["completed_at"] or now
            target["handed_off_at"] = now
            target["handoff_digest"] = summary.strip()
            gen = int(state.get("orchestrator_generation", 1)) + 1
            state["orchestrator_generation"] = gen
            handoff_file = cdir / f"handoff-{target['id']}.md"
            atomic_write_text(
                handoff_file,
                f"# Milestone Handoff: {target['id']}\n\n"
                f"- Crew: `{crew_id}`\n"
                f"- Next Orchestrator Generation: `{gen}`\n"
                f"- Timestamp: `{now}`\n\n"
                f"## Digest\n\n{summary.strip()}\n",
            )
            _save_state(cdir, state)
            return {
                "ok": True,
                "op": op,
                "milestone": target,
                "next_generation": gen,
                "handoff_file": str(handoff_file),
            }

        _save_state(cdir, state)
        return {"ok": True, "op": op, "milestone": target}


def check_integrity(
    state_dir: Path,
    *,
    crew_id: str,
    target_dir: str | None = None,
    evidence_log: str | None = None,
    allow_imports: list[str] | None = None,
    strict: bool = False,
) -> dict[str, Any]:
    """Run the integrity scan for a crew; raise ValidationError (with the full report) on findings."""
    cdir = crew_dir(state_dir, crew_id)
    state = _load_state(cdir)
    mode = state.get("integrity", "development")
    target = Path(target_dir).expanduser().resolve() if target_dir else Path(state["workdir"]).resolve()
    if target_dir is not None and not target.is_dir():
        raise UsageError(f"Target directory not found: {target}")

    evidence_paths: list[Path] = []
    if evidence_log:
        ep = Path(evidence_log).expanduser().resolve()
        if not ep.is_file():
            raise UsageError(f"Evidence log not found: {ep}")
        evidence_paths.append(ep)
    progress_md = cdir / "progress.md"
    if progress_md.is_file():
        evidence_paths.append(progress_md)

    allow = set(allow_imports or []) | set(state.get("benchmark_allowlist", []))
    report = _integrity.scan(
        mode=mode, target=target, evidence_paths=evidence_paths, allow_imports=allow, strict=strict
    )
    result: dict[str, Any] = {"ok": not report["findings"], "id": crew_id, "mode": mode, **report}
    if report["findings"]:
        raise ValidationError(
            f"Integrity check ({mode}) found {len(report['findings'])} issue(s)",
            data=result,
        )
    return result


def status_crew(state_dir: Path, *, crew_id: str) -> dict[str, Any]:
    cdir = crew_dir(state_dir, crew_id)
    state = _load_state(cdir)
    return {"ok": True, "crew_dir": str(cdir), "crew": state}
