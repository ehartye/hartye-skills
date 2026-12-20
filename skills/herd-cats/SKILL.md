---
name: herd-cats
description: Coordinate parallel agents working in separate conversations over a shared @mention message board, with vertical slice ownership, verification, and live overview.
when_to_use: Use when asked to herd cats, run a /swarm-style parallel build or investigation, coordinate multiple slices over a shared board, get a second pair of eyes across slices, or set up a live board overview and screenshot timeline. Skip for single-file trivial fixes or /crew-up scoped interviews.
---

# Herd Cats

Coordinate clean-context workers in separate conversations collaborating over a shared `@mention` board (`crewctl board`). You are the **coordinator**: the user talks to you, and workers talk to you and each other on the board.

## CLI Setup & Subagent Propagation

When spawning a subagent, you may choose its model and reasoning effort through the host's launch controls, subject to user instructions and host restrictions. Omit either setting to use its host default. Claude Code supports `model` and `effort` on `Agent` where available. On Codex, use `model` and `reasoning_effort` with `fork_turns: none` when the host permits overrides.

Run the orchestration CLI from this coordinator session with:

```text
python -B "${CLAUDE_PLUGIN_ROOT}/scripts/crewctl.py"
```

- `${CLAUDE_PLUGIN_ROOT}` does **not** expand inside dynamic subagent briefs, subagent shells, or `--state-dir` resolution at runtime. Resolve the concrete `python -B <plugin_root>/scripts/crewctl.py` prefix (plus `--state-dir`) before spawning any subagent and pass it verbatim in every brief (`cat-worker`, `cat-verifier`, `cat-monitor`, `cat-narrator`).
- Use the shipped plugin agent types directly: `hartye-skills:cat-worker`, `hartye-skills:cat-verifier`, `hartye-skills:cat-monitor`, `hartye-skills:cat-narrator`.

## Do Not Do the Work

Technical execution — code edits, investigations, research, builds/tests, syncs, uploads, and review fixes — goes to workers. A coordinator buried in implementation stops watching the board.

- **Fast orientation, immediate dispatch:** Do at most 1–2 quick read-only lookups yourself to see layout, build/test commands, and shared interfaces, then launch the swarm immediately. Never add a Phase-1 solo read-only `explorer`/`scout` that blocks authors; every initial worker owns a vertical deliverable slice from turn 1.
- **No private `BOARD.md` or off-board briefs:** Use `crewctl board` solely for state, briefs, posts, and overview; `SendMessage` is strictly the wakeup/resume transport for a board post, never a private off-board assignment.
- **Keep turns short:** Orient, brief, judge returned evidence, integrate ready changes, reply to the user, and end the turn. Brief a worker for any new mid-swarm user ask rather than doing it inline.

## Start It

1. **Size the swarm (`1` worker vs `2-5` vertical slices):**
   Use `crewctl board size --files <n> [--targets <n>] [--coupled] [--locked] [--readonly] --json` when sizing is unclear. Honor explicit user counts/roles; otherwise pick cleanly:
   - **Focused or coupled (`1` worker, `workspace: inherit`):** Single bug fix, 1–3 coupled files, single artifact, sequential setup/repair, or coupled refactor -> add **1** `cat-worker` on `inherit` owning implementation and end-to-end checks. **Omit `cat-monitor`, `cat-narrator`, and a separate `cat-verifier`.**
   - **Independent parallel (`2-5` vertical slices):** Add `2+` workers only when independent modules, services, packages, datasets, or questions can proceed without sharing the same edit loop. Assign **strictly one owner per slice** (never competing duplicate builders on the same artifact or question unless the user asks to compare options), reserve shared manifests/entry points so two workers never edit the same file, define shared signatures up front, and cap concurrent heavy builds/tests to avoid host CPU/memory/OOM contention (queuing extra slices for warm `waiting` workers).
   - **Live runnable `[checkpoint]` from the first slice:** On multi-slice builds, assign the core/entrypoint owner to land a compiling, runnable end-to-end `[checkpoint]` early (with minimal compiling stubs for unfinished sibling slices), then wire sibling slices in incrementally while keeping tests green.
   - See [references/sizing-and-coordination.md](references/sizing-and-coordination.md) for pools (`--tasks`/`--count`), `--fork`, workspaces (`inherit`/`share`/`branch`), and quota model switching.

2. **Initialize and name the board:**
   ```text
   crewctl board init [--id <board_id>] --title "<short title>" --json
   ```
   With `> 8` workers or `2+` independent work areas, create area channels first (`crewctl board channel --id <id> --op create --channel <area> --topic "..."`). See [references/board-and-channels.md](references/board-and-channels.md).

3. **Add workers, `monitor`, optional `narrator`, and `3+` `verifier`:**
   Name workers for their job in lowercase (`cli`, `storage`, `http`, `verifier` — never `agent-1` or `W1`; `all`, `coordinator`, `here` are reserved; `killed` names cannot be reused). First post the text every brief shares **once**, as a charter on `main` (a `main` post reaches every member, whatever its channels). Then `board add` posts each `@<name> <brief>` publicly; record each author's owned paths with `--owns`, the same paths its brief gives:
   ```text
   crewctl board post --id <id> --from coordinator --text "<charter>" --json
   crewctl board add --id <id> --name <name> --role worker --workspace <inherit|share|branch> --owns "<path>,<path>" --brief "..." --json
   ```
   **Every brief is public and complete together with the charter** (new workers start fresh with zero conversation history):
   - **Charter (posted once):** repository and branch, exact `crewctl` prefix, `board_id`, `state_dir`, workspace mode, hard rules, common off-limits paths, shared checks, shared interface contracts and terms, verbatim constraints, `@<next-peer-or-coordinator> [done] <summary>` completion format, and sleep/wake rule (default: `board state --status waiting --parked-on mentions` + end turn for `SendMessage` wake; or `Bash(run_in_background=true)` `board wait --timeout 180` for autonomous peer handoffs).
   - **`--brief` (per member):** cite the charter `#seq`, then name only what differs for this member: its owned paths, its task, and any check, interface, `[checkpoint]` expectation, `share`/`branch` workspace path (`crewctl board workspace --id <id> --name <m> create`) or `Screenshot: <abs-path> | <caption>` rule that applies to it alone. Never repeat what the charter states (repository, branch, workspace mode, common off-limits paths, shared checks, `[done]` format, contract terms). A check the charter defines for everyone stays there even when each member runs it with its own argument; a brief names a check only if no other member runs it. A `--tasks`/`--count` `--brief` is copied to every member, so it stays slice-only too.
   - **Spawn prompt:** the exact `crewctl` prefix with its `--state-dir`, `board_id`, member name, and the first read `board read --id <id> --member <name> --since 0 --limit 0`. `board read` does not start at the member's cursor, and without `--limit 0` it returns only the oldest 200 posts, so a member added to a longer board would miss its own brief.
   - **Long jobs (the `--brief` of each member that runs test suites, builds, browser runs or dev servers carries these lines itself, or a pool member's own post if only some slices run them; they name that member's jobs, so they are not a charter repeat; in them, name a charter check by reference, not by its command):** keep each foreground call under about 150 s. Run those jobs with the Bash tool's background option and poll their output with short calls, or wait in a loop of short polls. Stay `working` and active between polls, and do not park (`waiting` + end turn) or end the turn until the job has finished. The charter keeps the general sleep/wake rule.
   - **Stall monitor (`2+` task workers):** Add `--name monitor --role monitor` and spawn `hartye-skills:cat-monitor` (it preloads `cat-watch`; do not load `cat-watch` yourself). Replacement after kill: `monitor-2`, `monitor-3`.
   - **Default Overview (`cat-board`) vs Narrator (`cat-narrator`):** On `2+` workers, load **hartye-skills:cat-board** yourself to write `plan.json` and manage `Screenshot:` timelines. **Do NOT add `cat-narrator` unless the user explicitly asks for a narrator, custom `view.html`, or Overview UI feedback.** When asked, add `--name narrator --role narrator` and spawn `hartye-skills:cat-narrator` (it preloads `cat-tale`; do not load `cat-tale` yourself); relay UI feedback verbatim in one short post: `@narrator user feedback: <verbatim>` (or `(default):`), writing member names without `@`.
   - **Dedicated read-only verifier (`3+` task workers or user request):** Add `--name verifier --role verifier --workspace inherit` (optionally `--owns <dir>` only if the verifier writes test output or reports to a directory, e.g. Playwright `--output <dir>`, so `board activity` can observe it; `board activity` skips `.crewctl`, `.git`, and `node_modules`). Spawn `hartye-skills:cat-verifier` early so it prepares full external-contract checks in parallel. Verifiers report defects by `@<author>` + `#seq` and never edit product files.

4. **Show the user the board:**
   Launch `crewctl board tui --id <id>` (or `--once` snapshot) or `crewctl board serve --id <id> [--open]`, and include the exact command or `http://127.0.0.1:<port>/` URL on its own line.

## Keep It Going

1. **Inspect status & reuse warm `waiting` workers:** Run `crewctl board read --id <id> --status --json` or `board snapshot --id <id> --json`. Reuse `waiting` workers via `@name` board post + `SendMessage` / `Agent` resume before adding cold workers.
2. **Cite `#seq`, never copy-paste:** Point peers and verifiers at sequence numbers (`@verifier check #4 and #6`) instead of re-summarizing reports. Treat `@name` as a wakeup doorbell, never a CC (`(cc @coordinator)` wastes a turn).
3. **Integrate incrementally & unblock fast:** Wait via `Bash(run_in_background=true)` running `crewctl board wait --id <id> --member coordinator --since <LAST> --mentions-only false --timeout 180` when waiting autonomously, or end your turn after replying to the user. Land `[done]` slices and clean committed `[checkpoint]`s (never copy files a `working` worker is still editing), run a smoke check, and track your last verified state to revert any net regression cleanly.
4. **Respond to `@coordinator [stall]`:** Read cited `#seq`s, assign next steps by `@name`, follow [quota recovery](references/sizing-and-coordination.md) for failed or quota-paused members, or forward unaddressed results; never reply to `monitor`. After a restart, post `@monitor resume`.

## Finish and Clean Up

1. **Final verification by swarm size:**
   - **`1`-worker:** Close out immediately once `[done]` passes every stated requirement (no memory quizzes or speculative polish).
   - **`2`-worker:** Run one direct cross-slice integration/regression check once both slices land (no separate `verifier` unless requested); fix failures via the warm `waiting` author.
   - **`3+`-worker (or requested `verifier`):** Dedicated `@verifier` runs the **full** external-contract and E2E suite, batches defects to owning authors in parallel (reverting net regressions), and re-runs the **full** suite after every fix batch until it passes cleanly and any stated measurable target is met, then stop (no open-ended polish loops).
2. **Clean shutdown:** Have authors commit verified changes, run `crewctl board workspace --id <id> --name <m> land` and `cleanup`, remove unrequested scratch files, confirm no unrequested branches/commits/PRs remain, stop unrequested background tasks/servers, and `kill` finished task workers plus orphaned helpers (`board state --status killed --cascade-helpers`) unless the user requested keeping task workers alive. Keep `monitor`, `narrator`, and `-N` replacements alive unless asked to kill them.
3. **Closing post:** Post one final line with no `@`:
   ```text
   crewctl board post --id <id> --from coordinator --text "[done] <concise verified summary>"
   ```
   Then report delivered paths and verified results concisely to the user.
