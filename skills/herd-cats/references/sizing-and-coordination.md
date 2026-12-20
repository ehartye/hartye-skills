# Sizing, Workspaces, Forks, Pools, and Quotas

## Sizing & Verifier Policy

Run `crewctl board size --files <n> [--targets <n>] [--coupled] [--locked] [--readonly] --json` for a quick check, or apply these rules directly:

- **`1` task worker (`workspace: inherit`):** Default whenever in doubt between `1` and `2`. Fits single bug fixes, 1–3 coupled files, single scripts/configs/artifacts, sequential setup/repairs, or refactors where step B depends on step A. Omit `cat-monitor`, `cat-narrator`, and a separate `cat-verifier`.
- **`2` task workers:** Coordinator performs direct cross-slice integration verification once both slices land; omit a separate `cat-verifier` unless the user asks for independent verification. Add `cat-monitor`.
- **`3-5` task workers (or user-requested `verifier`):** Add `cat-monitor` and one dedicated read-only `cat-verifier` (`workspace: inherit`) early (roughly 1 verifier per 3–4 authors).
  - Existing suite: `verifier` runs it plus cross-slice regression checks.
  - New or untested components: brief `verifier` to build and run a breadth-first suite covering the **entire external contract** (every public interface, CLI flag/command/endpoint, output and state invariant, error/boundary path, and cross-slice interaction — never a happy-path-only smoke) and delete temporary check scripts afterward.
  - After every fix batch, `verifier` re-runs the **full** suite (never only the patched test).

## Numbered Pools (`--tasks` / `--count`)

When the user explicitly asks for many homogeneous workers or sharded slices under one role:

```text
crewctl board add --id <id> --name worker --tasks "slice-a,slice-b,slice-c" --brief "<slice task line>. Read charter #<seq> first." --json
crewctl board add --id <id> --name probe --count 3 --brief "<slice task line>. Read charter #<seq> first." --json
```

This creates `<name>-1`..`<name>-k` and copies the `--brief` to every member, and `--tasks` appends `Slice: <task>` to each copy, so it stays slice-only: the shared text goes in the charter, posted once on `main`, and the `--brief` cites its `#seq`; a note only one slice needs goes to that member (`@<name>-k`) in its own post after `board add`, never in the shared `--brief`. Posting `@<name>` (or `board state --name <name>`) addresses the whole group; `@<name>-1` targets a single copy.

## Context Forking (`--fork`)

Pass `--fork <member>` (or `--fork coordinator`) to `board add` when a new worker needs prior reads, decisions, or reasoning from an existing member instead of starting cold (e.g., splitting an investigation or replacing a killed worker whose history matters), and pass a warm handoff summary in the spawned subagent's prompt.

## Workspaces (`inherit` vs `share` vs `branch`)

- **`inherit`:** Default for `1`-worker tasks, read-only investigators, `cat-verifier`, and `2+` authors editing strictly disjoint files without shared build/VCS locks.
- **`share` / `branch`:** Use when `2+` parallel authors run overlapping locked build/VCS commands (`cargo`, `bazel`, `git`, `hg`), repo-wide builds, or edit coupled directories (`branch` isolates branch history).
- Create worktrees cleanly under `<repo>-worktrees/<board_id>-<name>` on `cat/<board_id>/<name>`:
  ```text
  crewctl board workspace --id <id> --name <member> create [--repo <repo>] --json
  ```
- **Immediate fallback:** If `share`/`branch` is unsupported or fails (e.g., non-git directory), `workspace create` falls back immediately to `inherit` on disjoint files — never retry `share` in a loop. Use separate build directories or serialize locked builds instead, and make no unrequested branches, commits, PRs, or pushes.
- **Land before `kill`:** `board state --status killed` does not automatically merge worktree edits. Always require the author to commit in its workspace, run `crewctl board workspace --id <id> --name <member> land`, verify the merged result, then run `cleanup` before killing the worker.

## Worker Helpers & Orphan Cleanup

A worker whose slice splits cleanly may spawn helpers via `board add --parent <worker_name>` (inheriting the parent's channels unless overridden). Leave helpers to their parent to integrate and `kill`. If the coordinator kills a parent worker early, `board state --status killed` reports `orphaned_helpers`; pass `--cascade-helpers` or kill/re-brief them explicitly.

## Model Choice & Quota Switching

- **Model choice:** Apply any model and effort choices at launch. `board add --model` and `board state --model` only record the requested model.
- **Quota exhaustion (`quota_paused`):** Never `kill` and re-`add` a member that hit quota — killing destroys its conversation state. If the host supports switching in place, switch there while `waiting`/`quota_paused` and record the change below. Otherwise keep the member paused and report the limitation.
  ```text
  crewctl board state --id <id> --name <member> --model <new_model> --status waiting --json
  ```
  Then wake it via `SendMessage` or post `@<member>` on the board so it resumes from its existing context, and tell the user which member switched and why.
