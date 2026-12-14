# Phase 1 Scoping Interview & Structured Artifacts

## Contents

- [Five Scoping Dimensions ("What, Not How")](#five-scoping-dimensions-what-not-how)
- [Four Integrity Shortcut Questions](#four-integrity-shortcut-questions)
- [Reviewable Prompt Artifact Template](#reviewable-prompt-artifact-template)
- [Phase 2 Artifacts (`request.md`, `plan.md`, `progress.md`)](#phase-2-artifacts-requestmd-planmd-progressmd)
- [CLI Reference for Phase 1 & Artifacts](#cli-reference-for-phase-1--artifacts)

## Five Scoping Dimensions ("What, Not How")

Keep Phase 1 focused on **observable outcomes and constraints**, not internal implementation guesses (such as storage engines, framework picks, or directory layouts) unless the user declares them as hard requirements:

1. **Scope, purpose, and audience:** What problem is being solved, who uses it, and what is explicitly out of scope?
2. **Requirement blocks:** Numbered, testable requirements (`R1`, `R2`, ...) with exact expected inputs, outputs, and boundary behaviors.
3. **Objective independent verification per requirement:** How an independent auditor can verify each requirement without trusting self-reports (CLI command, test suite, schema check, exit code).
4. **Acceptance criteria:** Concrete end-to-end criteria (`AC1`, `AC2`, ...) that must pass before completion.
5. **Working directory:** Default to `~/teamwork_projects/<slug>` for greenfield/standalone work, or confirm an explicit existing repository/worktree path (`--workdir <path>`).

## Four Integrity Shortcut Questions

Include one multi-select restrictions question during Phase 1 (never naming internal integrity-mode identifiers `development`, `demo`, or `benchmark` in user-facing interview prose; fabricated outputs, stubs/facades, and mocked/skipped tests are always prohibited across every mode):

> Which of these should the team NOT be allowed to do? (multi-select; choose (e) if there are no restrictions)
> - `(a)` Copy code from existing open-source projects for core logic
> - `(b)` Use pre-built libraries or frameworks for core functionality
> - `(c)` Run external scripts or delegate execution to other tools
> - `(d)` Read test source code to understand expected behavior before implementing
> - `(Recommended) (e)` None of these: no restrictions, any approach that works

Mapping to `--integrity` (recorded inside `prompt.md`):

- **`development`** (default, `(e)`): Rejects fabricated outputs, facades, and mocked/skipped tests; standard libraries and frameworks permitted.
- **`demo`** (any of `(a)`, `(c)`, `(d)` without `(b)`): `development` rules PLUS bans copying core OSS logic, delegating core work to external tools, and reading test sources to reverse-engineer expectations.
- **`benchmark`** (`(b)` included): `demo` rules PLUS requires from-scratch implementation using only the language standard library (`crew integrity-check` parses Python AST imports against `sys.stdlib_module_names` + local modules + `--allow-import`).

## Reviewable Prompt Artifact Template

Write the composed prompt to a temporary text file, load it via `crew prompt --id <crew_id> --text-file <file>`, present it to the user, and wait for a single explicit confirmation before Phase 2:

```markdown
# Crew Prompt: <slug>

## Scope, Purpose & Audience
- Goal: <one-sentence objective>
- Audience: <users / callers>
- Non-goals: <explicit exclusions>

## Configuration
- Crew ID: `<crew_id>`
- Working Directory: `<workdir>`
- Execution Path: `<general | iterative | doc-review | math-proof | math-large>`
- Integrity Mode: `<development | demo | benchmark>`

## Requirements & Independent Verification
- **R1:** <behavior>
  - *Verification:* <objective check>
- **R2:** <behavior>
  - *Verification:* <objective check>

## Acceptance Criteria
- **AC1:** <observable E2E check>
- **AC2:** <observable E2E check>

## Integrity & Constraints
- <answers to the 4 shortcut questions + hard constraints>
```

## Phase 2 Artifacts (`request.md`, `plan.md`, `progress.md`)

After single confirmation (`crew prompt --id <crew_id> --approve`), maintain three structured artifacts under `<crew_dir>`:

- **`request.md` (`--kind request`):** Immutable record of the approved requirements, integrity mode, execution path, working directory, and acceptance criteria.
- **`plan.md` (`--kind plan`):** Milestone breakdown (`m1`, `m2`, ...), track assignments, disjoint path ownership plan, and gate criteria.
- **`progress.md` (`--kind progress`):** Running log of milestone starts, handoff digests, gate verdicts (`Critic`, `Challenger`, `Auditor`, `Success Auditor`), and exact observed command outputs.

## CLI Reference for Phase 1 & Artifacts

All commands accept `--state-dir <path>` (default `$CREWCTL_STATE_DIR` or `./.crewctl`) and `--json`:

```text
crew init --goal "<goal>" [--name <slug>] [--id <crew_id>] [--workdir <path>] [--path auto|general|iterative|doc-review|math-proof|math-large] [--integrity development|demo|benchmark]
crew prompt --id <crew_id> [--text-file <path>] [--approve]
crew artifact --id <crew_id> --kind request|plan|progress [--write <file>] [--update-status '<json>']
crew status --id <crew_id>
```
