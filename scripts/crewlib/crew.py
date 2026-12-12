"""Crew-up session lifecycle, artifacts, ownership, milestones, and integrity checks."""

from __future__ import annotations

import ast
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import UsageError, ValidationError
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

_DEV_EVIDENCE_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("skipped_tests", re.compile(r"\b(?:0\s+tests?\s+run|ran\s+0\s+tests|tests?\s+skipped|SKIPPED)\b", re.I)),
    ("mocked_claim", re.compile(r"\b(?:mocked\s+output|simulated\s+pass|fabricated\s+output)\b", re.I)),
    ("not_executed", re.compile(r"\b(?:tests?\s+not\s+run|unable\s+to\s+run\s+tests|assuming\s+tests?\s+pass)\b", re.I)),
]

_DEMO_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("test_reverse_engineering", re.compile(r"\b(?:reverse[- ]engineer(?:ed|ing)?\s+test|peek(?:ed|ing)?\s+at\s+test\s+expectations)\b", re.I)),
    ("external_delegation", re.compile(r"\b(?:delegated?\s+core\s+work\s+to\s+external|copied\s+core\s+logic)\b", re.I)),
]

_PY_SKIP_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("unittest_skip", re.compile(r"@unittest\.skip(?:If|Unless)?\b")),
    ("pytest_skip", re.compile(r"@pytest\.mark\.skip(?:if)?\b|pytest\.skip\(")),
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


def _normalize_owned_path(raw: str, workdir: Path) -> str:
    p = Path(raw)
    resolved = (workdir / p).resolve() if not p.is_absolute() else p.resolve()
    try:
        norm = resolved.relative_to(workdir).as_posix()
    except ValueError:
        norm = str(resolved)
    return norm.lower() if os.name == "nt" else norm


def _paths_overlap(a: str, b: str) -> bool:
    if a == b:
        return True
    pa = Path(a)
    pb = Path(b)
    if pa.is_absolute() != pb.is_absolute():
        return False
    return pa.is_relative_to(pb) or pb.is_relative_to(pa)


def manage_ownership(
    state_dir: Path,
    *,
    crew_id: str,
    op: str,
    agent: str,
    paths: list[str],
    lock_timeout: float = 10.0,
) -> dict[str, Any]:
    if op not in {"claim", "release", "check"}:
        raise UsageError(f"Invalid ownership operation {op!r}")
    validate_member_name(agent, allow_coordinator=True)
    if op in {"claim", "check"} and not paths:
        raise UsageError(f"--paths is required for own {op}")

    cdir = crew_dir(state_dir, crew_id)
    with session_lock(cdir, timeout=lock_timeout):
        state = _load_state(cdir)
        workdir = Path(state["workdir"]).resolve()
        ownership: dict[str, list[str]] = state.setdefault("ownership", {})
        norm_paths = [_normalize_owned_path(p, workdir) for p in paths]

        if op == "release":
            if not norm_paths:
                removed = ownership.pop(agent, [])
            else:
                existing = ownership.get(agent, [])
                removed = [p for p in existing if p in norm_paths]
                remaining = [p for p in existing if p not in norm_paths]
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
                    if _paths_overlap(req, opath):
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
                if np not in cur:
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


def _local_module_names(target_dir: Path) -> set[str]:
    names: set[str] = set()
    roots = [target_dir]
    src_dir = target_dir / "src"
    if src_dir.is_dir():
        roots.append(src_dir)
    for root in roots:
        for child in root.iterdir():
            if child.name in {".git", "__pycache__", ".venv", "node_modules", ".crewctl"}:
                continue
            if child.is_file() and child.suffix == ".py" and child.stem != "__init__":
                names.add(child.stem)
            elif child.is_dir() and (child / "__init__.py").is_file():
                names.add(child.name)
    return names


def check_integrity(
    state_dir: Path,
    *,
    crew_id: str,
    target_dir: str | None = None,
    evidence_log: str | None = None,
    allow_imports: list[str] | None = None,
) -> dict[str, Any]:
    cdir = crew_dir(state_dir, crew_id)
    state = _load_state(cdir)
    mode = state.get("integrity", "development")
    target = Path(target_dir).expanduser().resolve() if target_dir else Path(state["workdir"]).resolve()
    if target_dir is not None and not target.is_dir():
        raise UsageError(f"Target directory not found: {target}")
    findings: list[dict[str, str]] = []

    evidence_texts: list[tuple[str, str]] = []
    if evidence_log:
        ep = Path(evidence_log).expanduser().resolve()
        if not ep.is_file():
            raise UsageError(f"Evidence log not found: {ep}")
        evidence_texts.append((str(ep), ep.read_text(encoding="utf-8", errors="replace")))
    progress_md = cdir / "progress.md"
    if progress_md.is_file():
        evidence_texts.append((str(progress_md), progress_md.read_text(encoding="utf-8", errors="replace")))

    for src_name, text in evidence_texts:
        for code, pat in _DEV_EVIDENCE_PATTERNS:
            if pat.search(text):
                findings.append({"mode": mode, "code": code, "file": src_name, "detail": f"Evidence matches {code}"})
        if mode in {"demo", "benchmark"}:
            for code, pat in _DEMO_PATTERNS:
                if pat.search(text):
                    findings.append({"mode": mode, "code": code, "file": src_name, "detail": f"Evidence matches {code}"})

    if target.is_dir():
        stdlib = sys.stdlib_module_names | {"__future__"}
        local_mods = _local_module_names(target)
        extra_allow = set(allow_imports or []) | set(state.get("benchmark_allowlist", []))

        for py_file in sorted(target.rglob("*.py")):
            if any(part in {".git", "__pycache__", ".venv", "node_modules", ".crewctl"} for part in py_file.parts):
                continue
            try:
                content = py_file.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError) as exc:
                findings.append({"mode": mode, "code": "unreadable_file", "file": str(py_file), "detail": str(exc)})
                continue

            for code, pat in _PY_SKIP_PATTERNS:
                if pat.search(content):
                    findings.append({"mode": mode, "code": code, "file": str(py_file), "detail": f"Skipped test marker {code}"})

            if mode == "benchmark":
                try:
                    tree = ast.parse(content, filename=str(py_file))
                except SyntaxError as exc:
                    findings.append({"mode": mode, "code": "syntax_error", "file": str(py_file), "detail": str(exc)})
                    continue
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        for alias in node.names:
                            top = alias.name.split(".")[0]
                            if top not in stdlib and top not in local_mods and top not in extra_allow:
                                findings.append({
                                    "mode": mode,
                                    "code": "non_stdlib_import",
                                    "file": str(py_file),
                                    "detail": f"Disallowed non-stdlib import {alias.name!r}",
                                })
                    elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                        top = node.module.split(".")[0]
                        if top not in stdlib and top not in local_mods and top not in extra_allow:
                            findings.append({
                                "mode": mode,
                                "code": "non_stdlib_import",
                                "file": str(py_file),
                                "detail": f"Disallowed non-stdlib import from {node.module!r}",
                            })
                    elif isinstance(node, ast.Call) and node.args:
                        fn = node.func
                        is_dyn_import = (
                            (isinstance(fn, ast.Name) and fn.id in {"__import__", "import_module"})
                            or (
                                isinstance(fn, ast.Attribute)
                                and fn.attr == "import_module"
                                and isinstance(fn.value, ast.Name)
                                and fn.value.id == "importlib"
                            )
                        )
                        if is_dyn_import and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                            mod_name = node.args[0].value
                            top = mod_name.split(".")[0]
                            if top and top not in stdlib and top not in local_mods and top not in extra_allow:
                                findings.append({
                                    "mode": mode,
                                    "code": "non_stdlib_import",
                                    "file": str(py_file),
                                    "detail": f"Disallowed dynamic non-stdlib import {mod_name!r}",
                                })

    passed = len(findings) == 0
    if not passed:
        raise ValidationError(
            f"Integrity check ({mode}) found {len(findings)} issue(s)",
            data={"ok": False, "id": crew_id, "mode": mode, "findings": findings},
        )
    return {"ok": True, "id": crew_id, "mode": mode, "findings": []}


def status_crew(state_dir: Path, *, crew_id: str) -> dict[str, Any]:
    cdir = crew_dir(state_dir, crew_id)
    state = _load_state(cdir)
    return {"ok": True, "crew_dir": str(cdir), "crew": state}
