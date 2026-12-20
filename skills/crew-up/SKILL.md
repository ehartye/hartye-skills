---
name: crew-up
description: Orchestrate multi-milestone projects with upfront requirements scoping, an approved prompt contract, isolated workspaces, and fixed adversarial verification gates.
when_to_use: Use when asked to crew up, run a /teamwork-style project, build or migrate a multi-file system with scoping first, run an iterative single-track team workflow, critique a paper or design doc with an independent review team, or verify work through Critic, Challenger, and Auditor gates. Skip for quick edits, plain explanations, or board-style parallel swarms without upfront scoping.
---

# Crew Up

Two-phase orchestrated project workflow: **Phase 1** scopes *what* to build and locks a user-confirmed prompt contract; **Phase 2** executes autonomously through eight fixed roles (`crew-sentinel`, rotating `crew-orchestrator`, `crew-explorer`, `crew-worker`, `crew-critic`, `crew-challenger`, `crew-auditor`, `crew-success-auditor`).

## Non-Negotiable Rules

1. **No premature coding or spawning.** NEVER edit product files, claim ownership, or spawn Phase 2 subagents before the user explicitly confirms the reviewable prompt artifact (`prompt.md`) — unless the user explicitly started a non-empty request with `[skip-interview]` to jump straight to execution with recommended defaults.
2. **Specify *what*, not *how* during Phase 1.** Do not propose internal implementation picks (databases, CLI libraries, packaging tools, module layouts) during scoping unless the user states them as hard constraints.
3. **Always settle shortcut restrictions in Phase 1.** Include the `(a)–(e)` shortcut restrictions question, map the answer to `--integrity development|demo|benchmark`, and record it inside `prompt.md` without naming internal integrity-mode identifiers (`development`, `demo`, `benchmark`) in user-facing interview prose. Under `demo` or `benchmark`, NEVER read existing/hidden test files to reverse-engineer expectations.
4. **Use the 8 fixed built-in roles.** Do not invent ad-hoc roles (such as Scoper, Architect, Implementer, or Generic Reviewer).
5. **Respect `--path iterative` single-track non-decomposition.** When active (`single_track: true`), NEVER decompose into parallel worker tracks or concurrent milestones.
6. **Keep nesting at depth <= 3.** `crew-sentinel` (depth 1) owns milestone rotation and spawns a fresh `crew-orchestrator` (depth 2) per milestone; orchestrators NEVER spawn orchestrators.

## CLI Setup & Subagent Command Propagation

When spawning a subagent, you may choose its model and reasoning effort through the host's launch controls, subject to user instructions and host restrictions. Omit either setting to use its host default. Claude Code supports `model` and `effort` on `Agent` where available. On Codex, use `model` and `reasoning_effort` with `fork_turns: none` when the host permits overrides.

Run the orchestration CLI from this coordinator session with:

```text
python -B "${CLAUDE_PLUGIN_ROOT}/scripts/crewctl.py"
```

- Dynamic subagent briefs, subagent shells, and `--state-dir` resolution do **not** expand `${CLAUDE_PLUGIN_ROOT}` at runtime. Before spawning `crew-sentinel`, resolve the concrete absolute script path (from the expanded command above) and pass that exact `python -B <plugin_root>/scripts/crewctl.py` prefix (plus `--state-dir <path>` when non-default) inside `crew-sentinel`'s brief, instructing `crew-sentinel` to propagate it to every depth-2 and depth-3 agent brief.

---

## Phase 1 — Scoping Interview & Prompt Gate

Read [references/interview-and-artifacts.md](references/interview-and-artifacts.md) for templates and schemas, and [references/execution-paths-and-integrity.md](references/execution-paths-and-integrity.md) for path/integrity rules.

0. **`[skip-interview]` fast path:** If the user starts a non-empty request with `[skip-interview]` (right after `/crew-up`), compose `prompt.md` from their stated requirements plus recommended defaults (`development`, auto-selected `--path`), run `crew init`, `crew prompt --text-file`, and `crew prompt --approve`, and start Phase 2 directly without an interview stop.
1. **Otherwise, conduct the scoping interview** via `AskUserQuestion` or structured chat, opening with Question 1 (`Skip the interview and go with your recommended approach` vs `(Recommended) Answer the remaining questions`) and marking each recommended default with `(Recommended)` (skip only dimensions already settled verbatim by the user):
   - **Scope, purpose, and audience:** problem, consumers, and explicit non-goals.
   - **Requirement blocks:** numbered `R1`, `R2`, ... behaviors and constraints.
   - **Objective independent verification per requirement:** exact command, check, or observable output proving each `R*`.
   - **Acceptance criteria:** end-to-end `AC1`, `AC2`, ... gates required before final sign-off.
   - **Working directory:** default to `~/teamwork_projects/<slug>` for new standalone work, or confirm an explicit existing repository/worktree (`--workdir <path>`).
2. **Ask the single multi-select shortcut restrictions question** (never naming internal integrity-mode identifiers in user-facing prose):
   *"Which of these should the team NOT be allowed to do? (multi-select; choose (e) if there are no restrictions)"*
   - `(a)` Copy code from existing open-source projects for core logic
   - `(b)` Use pre-built libraries or frameworks for core functionality
   - `(c)` Run external scripts or delegate execution to other tools
   - `(d)` Read test source code to understand expected behavior before implementing
   - `(Recommended) (e)` None of these: no restrictions, any approach that works
   *(Fabricated outputs, stubs/facades, and mocked/skipped tests are always prohibited in every mode. Map `(e)` -> `--integrity development`, any of `(a)/(c)/(d)` without `(b)` -> `demo`, and `(b)` included -> `benchmark`.)*
3. **Select execution path** (`--path auto` or explicit):
   - `general`: default multi-milestone distributed coding.
   - `iterative`: single-track non-decomposition (`"keep it small"`, `"keep it focused"`, `"single-track"`).
   - `doc-review`: parallel read-only review/critique (`"review this paper"`, `"critique this design doc"`).
   - `math-proof` / `math-large`: formal proofs (`"prove theorem"`) or large-team tournament search (`"very large team"`).
4. **Initialize crew state & write the reviewable prompt artifact:**
   - Run `crew init --goal "<goal>" [--name <slug>] [--workdir <path>] [--path <path_mode>] [--integrity <mode>] --json`.
   - Write `<crew_dir>/prompt.md` using `crew prompt --id <crew_id> --text-file <tmp_prompt_file> --json` (and remove `<tmp_prompt_file>`).
5. **Present the prompt artifact and STOP.**
   - Show the full composed `prompt.md` summary (Scope, Requirements + Per-Requirement Verification, Acceptance Criteria, Working Directory, Execution Path, Integrity Mode) and ask for a **single explicit confirmation** to start Phase 2.
   - Do **not** run `crew prompt --approve`, write code, or spawn `crew-sentinel` until the user confirms.

---

## Phase 2 — Autonomous Execution & Verification Gates

Read [references/roles-and-gates.md](references/roles-and-gates.md) for role handoffs, ownership, scratch isolation, and rotation details.

1. **Lock approval and seed Phase 2 artifacts:**
   - Run `crew prompt --id <crew_id> --approve --json`.
   - Write `request.md`, initial `plan.md`, and initial `progress.md` via `crew artifact --id <crew_id> --kind request|plan|progress --write <file> --update-status '{"status":"active"}' --json`.
2. **Spawn `crew-sentinel` (`hartye-skills:crew-sentinel`) at depth 1:**
   - Pass: `crew_id`, `crew_dir`, `workdir`, `path`, `single_track`, `integrity`, resolved `crewctl` command prefix, and the approved `prompt.md` / `request.md`.
   - Under `single_track: true` (`iterative`), explicitly instruct `crew-sentinel` to enforce single-track non-decomposition.
   - Pass the long-call rule, and tell `crew-sentinel` to copy it into every orchestrator, worker and gate brief, like the `crewctl` prefix: keep each foreground call under about 150 s. Run long jobs (test suites, builds, browser or dev-server runs, CI watches, deploys) with the Bash tool's background option and poll their output with short calls, or wait in a loop of short polls. Stay active between polls, and never end the turn while a job or a child agent is still running.
3. **Milestone rotation & gate discipline (enforced by `crew-sentinel` & `crew-orchestrator`):**
   - `crew-sentinel` registers milestones (`crew milestone add`) and spawns one fresh `crew-orchestrator` (`hartye-skills:crew-orchestrator`) at depth 2 per milestone.
   - `crew-orchestrator` optionally runs read-only `crew-explorer`, claims disjoint paths (`crew own claim`), assigns per-agent scratch directories (`crew scratch`), dispatches `crew-worker` (single track under `iterative`; parallel disjoint tracks under `general`; read-only review tracks under `doc-review`), releases ownership (`crew own release`), and gates every milestone through:
     1. **`crew-critic`** (correctness, completeness, robustness, interface conformance, style)
     2. **`crew-challenger`** (adversarial edge-case & failure-path tests in test/scratch paths only)
     3. **`crew-auditor`** (`crew integrity-check --id <crew_id> --json` + independent re-run of real commands)
   - On `PASS` from all three gates, `crew-orchestrator` runs `crew milestone complete` + `crew milestone handoff --summary "..."` and returns to `crew-sentinel`.
   - **Recovery when an agent returns early:** if `crew-sentinel` or an orchestrator reports that it completed while `crew status` shows its milestone still active (no `crew milestone complete`, no handoff), it ended its turn with children still running, and their results will not reach it. Resume that same agent with SendMessage. Do not spawn a fresh one, and do not accept its report. When it returns again, check what it claims against `crew status --id <crew_id> --json` (milestone status, handoff) before you trust or report it.
4. **Final acceptance gate & user report:**
   - After all milestones complete, `crew-sentinel` spawns `crew-success-auditor` (`hartye-skills:crew-success-auditor`) to re-verify every acceptance criterion, `crew integrity-check`, and workspace cleanliness from scratch.
   - Only after `crew-success-auditor` returns `PASS`, present the final summary with verified command outputs, delivered paths, and integrity compliance.
