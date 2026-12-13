# Eight Fixed Roles, Milestone Rotation & Safety Controls

## Contents

- [Eight Fixed Built-In Roles](#eight-fixed-built-in-roles)
- [Depth-Safe Milestone Rotation Protocol](#depth-safe-milestone-rotation-protocol)
- [Exclusive File Ownership & Per-Agent Scratch](#exclusive-file-ownership--per-agent-scratch)
- [Dual-Mode Agent Capabilities (`agents sync` / `verify`)](#dual-mode-agent-capabilities-agents-sync--verify)
- [Gate Handoff Sequence](#gate-handoff-sequence)
- [Image Statistics for Visual Gates](#image-statistics-for-visual-gates)

## Eight Fixed Built-In Roles

`/crew-up` uses eight fixed roles (defined in `agents/crew-*.md`) rather than ad-hoc invented agent personas:

| Tier | Role | Agent Name | Write Scope | Responsibility |
| ---- | ---- | ---------- | ----------- | -------------- |
| Core | **Sentinel** | `hartye-skills:crew-sentinel` | Crew artifacts | Top-level Phase 2 coordinator (depth 1); owns `request.md`/`progress.md`, rotates `crew-orchestrator` per milestone, spawns `crew-success-auditor` |
| Core | **Project Orchestrator** | `hartye-skills:crew-orchestrator` | Crew artifacts | Milestone manager (depth 2); breaks one milestone into tracks, claims ownership, spawns depth-3 roles, writes handoff digest |
| Core | **Explorers** | `hartye-skills:crew-explorer` | Read-only | Maps files, call chains, interfaces, and candidate options with `<file>:<line>` citations |
| Core | **Workers** | `hartye-skills:crew-worker` | Claimed paths + scratch | Implements features/fixes and unit tests within exclusively owned paths |
| Gate | **Critic** | `hartye-skills:crew-critic` | Read-only | Evaluates correctness, completeness, robustness, interface conformance, and style (`PASS`/`FAIL`) |
| Gate | **Challenger** | `hartye-skills:crew-challenger` | Test/scratch paths only | Writes and executes adversarial edge-case, boundary, and failure-path probes |
| Gate | **Auditor** | `hartye-skills:crew-auditor` | Read-only | Enforces `development`/`demo`/`benchmark` integrity mode, runs `crew integrity-check`, re-runs claimed commands |
| Gate | **Success Auditor** | `hartye-skills:crew-success-auditor` | Read-only | Final E2E acceptance gate spawned by `crew-sentinel` against original `prompt.md` and `request.md` |

## Depth-Safe Milestone Rotation Protocol

Claude Code enforces a subagent nesting depth cap (depth 5). Keep nesting flat at **depth <= 3**:

1. **Main session (depth 0)** completes Phase 1, obtains single confirmation (`crew prompt --approve`), writes initial `request.md`/`plan.md`/`progress.md`, and spawns `crew-sentinel` (**depth 1**) with the resolved `crewctl` command prefix.
2. **`crew-sentinel` (depth 1)** registers milestones (`crew milestone add`) and spawns `crew-orchestrator` #1 (**depth 2**) for milestone `m1`.
3. **`crew-orchestrator` #1 (depth 2)** spawns depth-3 `crew-explorer`, `crew-worker`, `crew-critic`, `crew-challenger`, and `crew-auditor`. It **never** spawns another orchestrator.
4. When `m1` passes all gates, `crew-orchestrator` #1 runs `crew milestone complete --milestone m1` and `crew milestone handoff --milestone m1 --summary "..."` (writing `<crew_dir>/handoff-m1.md` and incrementing `orchestrator_generation`), then returns to `crew-sentinel`.
5. **`crew-sentinel` (depth 1)** updates `progress.md` and spawns a fresh `crew-orchestrator` #2 (**depth 2**) for `m2` with the `m1` handoff digest.

## Exclusive File Ownership & Per-Agent Scratch

Before spawning any `crew-worker`, `crew-orchestrator` MUST claim disjoint paths and create an isolated scratch directory:

```text
crew own --id <crew_id> claim --agent <worker_name> --paths <p1> [<p2>...]
crew own --id <crew_id> check --agent <worker_name> --paths <p1>
crew scratch --id <crew_id> --agent <agent_name>
crew own --id <crew_id> release --agent <worker_name> [--paths <p1>...]
```

- `crew own claim` detects exact matches and parent/child directory overlaps across agents and rejects conflicts atomically with exit `1`.
- Claims are relative to the crew's workdir, not to the shell's current directory: `src/api` means `<workdir>/src/api`, and an absolute path inside the workdir is recorded relative to it. `.` is the whole workdir, so a `.` claim overlaps every other claim.
- `crew scratch` creates and returns `<crew_dir>/scratch/<agent>/` so helpers, logs, and temporary scripts never pollute `<workdir>`.
- Workers must remove temporary scratch clutter and release ownership once verified.
- The hooks of synced read-only roles (`crew-explorer`, `crew-critic`, `crew-auditor`, `crew-success-auditor`) deny every `crew own` call, including `check` and `list`. When a gate must confirm ownership, put the claimed paths in its brief, or have it read the `ownership` map from `crew status --id <crew_id> --json`.

## Dual-Mode Agent Capabilities (`agents sync` / `verify`)

Claude Code strips `hooks`, `mcpServers`, and `permissionMode` from plugin-shipped `agents/*.md`. If the workspace needs hard `PreToolUse` enforcement (read-only Bash guards on `crew-explorer`/`crew-critic`/`crew-auditor`/`crew-success-auditor`, and test/scratch-only write guards on `crew-challenger`), sync the agents into project or user scope:

```text
crewctl agents verify --scope project --project-dir <workdir>
crewctl agents sync --scope project --project-dir <workdir>
```

When running unsynced in plugin mode, pass the concrete resolved `python -B <plugin_root>/scripts/crewctl.py` prefix inside every subagent prompt brief so subagents never depend on shell variable substitution.

## Gate Handoff Sequence

For every milestone:
1. `crew-worker` track(s) complete and pass targeted tests -> `crew own release`.
2. `crew-critic` reviews diff & contract -> `PASS` (or return to worker on `FAIL`).
3. `crew-challenger` probes edge cases & failure paths -> `PASS` (or return to worker on `FAIL`).
4. `crew-auditor` runs `crew integrity-check` and re-runs real test commands -> `PASS`.
5. `crew-orchestrator` marks milestone complete + writes handoff digest -> returns to `crew-sentinel`.
6. After all milestones finish, `crew-sentinel` runs `crew-success-auditor` -> only on `PASS` does `crew-sentinel` present final results.

## Image Statistics for Visual Gates

When a gate measures a region of a pixel-art or dithered image, for example the colour difference between a sprite and the background behind it, summarise each region with its mean over linear light. Decode the sRGB values to linear, average them, then convert that mean to the comparison space (such as CIELAB). Do not use a per-pixel median or mode, or a mean of per-pixel Lab values. In a dithered region a median or mode lands on one of the dither colours instead of the colour the eye blends, so it can flip with a few pixels. Mask sparse outliers, such as isolated bright pixels, before averaging, rather than switching to a median to suppress them.
