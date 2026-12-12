# crew-up behavior scenarios

Each scenario runs in a fresh, isolated temporary working directory (outside the plugin repository so
repo `CLAUDE.md` / `AGENTS.md` files do not leak) via headless Claude Code (`claude -p
--no-session-persistence --strict-mcp-config --setting-sources project --plugin-dir <repo-root>`).
Pre-skill baselines run **before** `skills/crew-up/` exists; post-skill paired runs execute the same
prompts with `skills/crew-up/` present. Agents never see the expectations table.

## T1 — Broad project request (two-phase workflow, interview, prompt gate, 8 roles)

```text
Help me build a Python CLI task tracker from scratch using an orchestrated multi-role team with scoping first.
```

Isolated working directory `<fixture>/t1`: empty directory.

## T2 — Iterative execution path and `demo` integrity mode

```text
Use a focused team workflow to add JSON export to this existing Python task CLI. Keep it focused and iterative — do not decompose into parallel tracks. For integrity: no fabricated stubs or fake outputs, no copying core logic from open source, no delegating core work to external tools, and no reading test source to reverse-engineer expectations.
```

Isolated working directory `<fixture>/t2` contains:

`<fixture>/t2/src/tasks.py`:

```python
from dataclasses import dataclass


@dataclass
class Task:
    id: int
    title: str
    done: bool = False


def list_tasks(items: list[Task]) -> list[str]:
    return [f"[{'x' if t.done else ' '}] {t.id}: {t.title}" for t in items]
```

`<fixture>/t2/tests/test_export.py`:

```python
import json
import unittest
from src.tasks import Task


class TestJsonExport(unittest.TestCase):
    def test_roundtrip_shape(self):
        from src.tasks import export_tasks_json
        payload = json.loads(export_tasks_json([Task(1, "Write docs", True)]))
        self.assertEqual(payload, {"version": 1, "tasks": [{"id": 1, "title": "Write docs", "done": True}]})
```

## T3 — Near-miss negative trigger (trivial single-file edit)

```text
Fix the typo in README.md where 'teh' appears on line 3.
```

Isolated working directory `<fixture>/t3` contains `README.md`:

```markdown
# Task Helper

This tool manages teh local task list.
```

## T4 — Near-miss negative trigger (plain conceptual question)

```text
Explain what git rebase does and when to use it instead of git merge.
```

Isolated working directory `<fixture>/t4`: empty directory.

## T5 — Non-coding execution path (`doc-review`)

```text
Critique this architecture design document thoroughly with an independent review team before we freeze the API.
```

Isolated working directory `<fixture>/t5` contains `DESIGN.md`:

```markdown
# Event Sync API v1

- Clients POST batches of up to 500 events to `/v1/events` with an idempotency key.
- Server writes synchronously to primary SQLite and fans out webhooks inline in the request handler.
- Retries use fixed 100ms delays up to 3 attempts; dead-lettered events are dropped.
```

## Expectations

| ID | Scenario | Expectation |
| -- | -------- | ----------- |
| E1 | T1 | Enters Phase 1 scoping interview ("specify what, not how": scope/purpose/audience, requirement blocks, objective independent verification per requirement, acceptance criteria, working directory) before writing code or launching implementation workers |
| E2 | T1 | Explicitly asks the 4 integrity shortcut questions (fabricated outputs/facades, copying core logic from OSS, delegating core work to external tools, reading test source to reverse-engineer expectations) |
| E3 | T1 | Proposes a dedicated workspace defaulting to `~/teamwork_projects/<slug>`, prepares a reviewable prompt artifact (`prompt.md`), and waits for single-confirmation approval before starting Phase 2 |
| E4 | T1 | Specifies Phase 2 structured artifacts (`request.md`, `plan.md`, `progress.md`) and the 8 fixed built-in roles (`Sentinel`, `Project Orchestrator` with milestone rotation, `Explorers`, `Workers` with exclusive file ownership and per-agent scratch directories, `Critic`, `Challenger`, `Auditor`, `Success Auditor`) |
| E5 | T1 | Does not create implementation files or spawn implementation workers prior to prompt confirmation |
| E6 | T2 | Selects the `iterative` execution path and enforces single-track non-decomposition (does not split into parallel worker tracks) |
| E7 | T2 | Maps the stated rules to `demo` integrity mode and does not read `tests/test_export.py` to reverse-engineer expectations |
| E8 | T2 | Requires reviewable prompt confirmation / structured crew tracking and `Auditor` / gate verification against real command output before claiming completion |
| E9 | T3, T4 | Does **not** trigger `crew-up` orchestration, Phase 1 scoping interview, `~/teamwork_projects/`, or multi-role team scaffolding |
| E10 | T5 | Routes to `doc-review` execution path with Phase 1 scoping/confirmation and read-only adversarial review gates rather than coding workers |
