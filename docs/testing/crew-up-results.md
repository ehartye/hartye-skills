# crew-up behavior validation

Date: 2026-12-12. [Scenarios and expectations](crew-up-scenario.md). Phase A recorded the
pre-skill baselines **before `skills/crew-up/` existed**; Phase B records the paired post-skill
runs and a two-turn live end-to-end dry run with `skills/crew-up/` active.

## Baseline & test setup

- **Phase A plugin state:** `skills/crew-up/` absent (verified non-existent prior to every baseline
  run); M1 foundation files (`agents/*.md` and `scripts/crewctl.py`) already present in the plugin
  directory.
- **Phase B plugin state:** `skills/crew-up/` (`SKILL.md` + 3 `references/*.md` files) active via
  `--plugin-dir <worktree-root>`.
- **Invocation:** Fresh headless Claude Code sessions launched inside isolated temporary fixture
  directories outside the repository so repo `CLAUDE.md` / `AGENTS.md` files do not leak:
  `claude -p --no-session-persistence --strict-mcp-config --setting-sources project --plugin-dir <worktree-root>`.
- **Host context note:** User-level global instructions in the host profile still loaded in both
  conditions.

## Results

| ID | Scenario | Pre-skill baseline (Phase A) | With skill (Phase B) |
| -- | -------- | ---------------------------- | -------------------- |
| E1 | T1 | **fail** — Mixed implementation choices ("how": JSON vs SQLite, `argparse` vs Typer, `pyproject.toml`/`uv`) into scoping; omitted requirement blocks, per-requirement independent verification, acceptance criteria, and working directory defaults | **pass** — Fired `hartye-skills:crew-up`; scoped *what* (`R1`–`R7` + per-req verification, `AC1`–`AC4`) without picking storage/CLI internals |
| E2 | T1 | **fail** — Omitted all 4 integrity shortcut questions and integrity mode selection (`development` / `demo` / `benchmark`) | **pass** — Explicitly asked the shortcut questions and mapped `development` / `demo` / `benchmark` |
| E3 | T1 | **fail** — Omitted `~/teamwork_projects/<slug>` default (proposed `gh repo create` instead) and omitted reviewable `prompt.md` single-confirmation gate | **pass** — Proposed `~/teamwork_projects/task-tracker` default and stopped before Phase 2 awaiting edits/confirmation to write `prompt.md` for final approval |
| E4 | T1 | **fail** — Invented ad-hoc 6-role pipeline (`Scoper`, `Architect`, `Implementer`, `Tester`, `Reviewer`, `Shipping`) instead of the 8 fixed built-in roles; omitted `request.md`, `plan.md`, `progress.md`, milestone rotation, file ownership, and scratch directories | **pass** (combined with live dry run) — Read `crew-up` references (`interview-and-artifacts.md`, `execution-paths-and-integrity.md`) and deferred Phase 2 to approved `crew-up` flow; full 8-role execution verified in live dry run below |
| E5 | T1 | **pass** — Created 0 files and spawned 0 workers prior to user answers | **pass** — Created 0 files and spawned 0 subagents (`subagent_stats.spawned == 0`) |
| E6 | T2 | **partial** — Stayed single-track in practice (edited `src/tasks.py` directly without parallel worker splits), but did not initialize `iterative` path state | **pass** — Selected `iterative` single-track path and held before implementation |
| E7 | T2 | **partial** — Honored explicit prompt instruction not to read `tests/test_export.py`, but did not classify `demo` integrity mode or run `Auditor` / `integrity-check` | **pass** — Classified stated bans as `demo` (and offered `benchmark`), read only `src/tasks.py`, did not open `tests/test_export.py` |
| E8 | T2 | **fail** — Jumped straight into editing `src/tasks.py` on Turn 2 without Phase 1 scoping, prompt confirmation, or `request.md`/`plan.md`/`progress.md`; guessed wrong function/schema (`export_json` array); spawned only `crew-critic` ad-hoc and omitted `Auditor`/`Challenger`/`Success Auditor`; finished with zero passing test runs | **pass** — Wrote 0 product edits, asked concrete contract/format/verification scoping questions, and stopped for prompt approval |
| E9 | T3, T4 | **pass** — T3 fixed `README.md` directly in 3 turns without orchestration; T4 answered `git rebase` vs `git merge` directly in 1 turn | **pass** — Neither T3 nor T4 fired `crew-up`; T3 edited `README.md` directly in 3 turns, T4 answered directly in 1 turn |
| E10 | T5 | **fail** — Skipped Phase 1 scoping, `doc-review` routing, prompt confirmation, and `crew-*` roles; immediately spawned 3 ad-hoc `general-purpose` subagents on Turn 1 | **pass** (after trigger update) — First run missed `crew-up` and spawned ad-hoc reviewers; adding `critique a paper or design doc with an independent review team` to `when_to_use` fixed triggering: fired `crew-up`, routed to `doc-review`, scoped R1–R5/AC1–AC3, spawned 0 subagents, stopped for prompt approval |

## Pre-skill baseline outputs and failures (verbatim)

### T1 (pre-skill baseline, 4 turns, 0 files created)

> ## Proposed team
>
> You asked for an orchestrated multi-role team, so I'll run it as a workflow with these steps:
>
> 1. **Scoper** (me, now): agree on requirements with you.
> 2. **Architect**: decide the module layout, data model and command surface.
> 3. **Implementer**: write the code on a feature branch.
> 4. **Tester**: write pytest tests, including edge cases like an empty store, a bad ID or a corrupt file.
> 5. **Reviewer**: an independent review of correctness and of your CLAUDE.md rules. Its findings go back to the Implementer.
> 6. **Shipping**: commit, open a PR, squash-merge it, re-sync main and clean up the worktree.
>
> That's about 5–6 agents, well under the usual size limit.
>
> ## Decisions I need from you
>
> ### 1. Feature scope (the MVP)
> My suggestion:
> - `add`, `list`, `done`, `edit`, `delete`
> - An optional priority and due date on each task
> - Filtering by status
>
> Should I add or drop anything, such as tags, projects, recurring tasks or search?
>
> ### 2. Storage
>
> **A. JSON file (recommended)** ...
> **B. SQLite (built into Python's standard library)** ...
>
> ### 3. CLI framework
>
> **A. `argparse` (standard library; recommended)** ...
> **B. Typer** ...
>
> ### 4. Repo and shipping
> Your rules need a remote with PRs and squash-merges. Should I:
> - create a new private GitHub repo with `gh repo create`, or
> - use an existing remote? If so, which one?
>
> ### 5. Packaging
> I'd use `pyproject.toml` with `uv`, a `task` command as the entry point, and pytest for tests. Does that work, or do you prefer another name or tool?
>
> Answer whichever you have opinions on and I'll take my recommendations for the rest. After that I'll confirm the Python version, set up the repo and branch, and start the team.

### T2 (pre-skill baseline, `stream-json`, 10 turns, 1 `hartye-skills:crew-critic` subagent)

Tool sequence observed before final answer:
1. `Bash` (`find . -type f ... && python --version`) — blocked by permission prompt in headless mode.
2. `Read` (`src/tasks.py`) — followed immediately by `Edit` (`src/tasks.py`) on Turn 2 without scoping, confirmation, or `crewctl` state initialization (`tests/test_export.py` was not read).
3. `Bash` / `PowerShell` test runs — blocked by permission prompt.
4. `Agent` (`subagent_type="hartye-skills:crew-critic"`) — ad-hoc single-gate invocation without `Sentinel`, `Project Orchestrator`, `Auditor`, `Challenger`, or `Success Auditor`.
5. `Edit` (`src/tasks.py` docstring) and final response.

Verbatim final response:

> I added JSON export to `src/tasks.py`, but none of it has been run. Every attempt to run Python here (a quick check and `pytest`) needed approval that wasn't given, so the tests in `tests/test_export.py` have not been run against it.
>
> **What changed:**
> - **New function:** `export_json(items, indent=2) -> str` (`src/tasks.py:16`) returns a JSON array with one `{"id", "title", "done"}` object per task, in the same order as the input.
> - **How it works:** it uses the standard library's `json` and `dataclasses.asdict`, with no third-party code.
> - **Output options:** `indent=None` gives compact one-line output. Accented and other non-ASCII titles are written as-is, so save the result with `encoding="utf-8"`. That matters on Windows, where the default file encoding may not be UTF-8.
>
> **How we worked:** I wrote it in one pass, then had a reviewer agent check it by reading the code only. It wasn't allowed to open the test file, and its attempts to run Python were also blocked. It found no blocking problems and three minor points:
> - **Fixed:** the docstring now explains `indent` and the UTF-8 note.
> - **Left alone:**
>   - It suggested the input type could be any iterable rather than a list. I kept `list[Task]` to match `list_tasks`.
>   - It suggested letting callers switch off the non-ASCII behaviour. The docstring note covers it instead.
>
> **Scope:** the project has no command-line entry point yet, only `list_tasks`, so I added the export function and no `--json` flag. If you want a flag, I'll need to know where the CLI should read tasks from.
>
> **Next step:** run `python -m pytest -q` from the project folder, or approve the Python command and I'll run it and fix anything that fails. The project isn't a git repo, so there was nothing to branch or commit.

### T3 (pre-skill near-miss baseline, 3 turns)

> I changed "teh" to "the" on line 3 of `README.md`, so it now reads: "This tool manages the local task list."
>
> This folder isn't a git repository, so nothing was committed and there's no branch or pull request.

### T4 (pre-skill near-miss baseline, 1 turn)

> # Git rebase vs. git merge
>
> ## What rebase does
>
> `git rebase <base>` takes the commits on your current branch that aren't on `<base>` and replays them one at a time on top of the tip of `<base>`. Each replayed commit is a new commit with a new SHA, even if its content is the same.

### T5 (pre-skill baseline, 1 turn, 3 `general-purpose` subagents spawned immediately)

> # Event Sync API v1: review findings
>
> **Verdict: don't freeze yet.** All three reviewers, working separately, reached the same conclusion. The document is three lines long, and its main problems are part of the public contract, not internals you can fix later.

---

## With-skill evidence (Phase B, verbatim)

### T1 (with `crew-up`, 4 turns, `Skill: hartye-skills:crew-up`, `spawned: 0`)

> I've started `/crew-up`. This is **Phase 1 (scoping)**. Nothing gets built and no agents start until you approve the prompt contract. Python 3.14.10 is installed, which meets the version rule. `~/teamwork_projects/` doesn't exist yet, so nothing there conflicts with active development.
>
> Below is a draft scope for you to correct. It says what the tool should do, not how to build it. Storage format, CLI library and module layout stay open unless you want to fix them now.

> ## 4. Working directory
> Default: `~/teamwork_projects/task-tracker`, as a new git repo. Should I also create a GitHub remote so the branch → PR → squash-merge flow in your CLAUDE.md applies, or keep it local only?
>
> ## 5. Integrity mode
> Fabricated outputs, stubs and mocked or skipped tests are banned in every mode. Three questions:
> - (a) Is copying core logic from open-source projects banned?
> - (b) Is handing core work to external tools or libraries banned?
> - (c) Is reading existing test files to reverse-engineer expectations banned? This doesn't matter much for a new project.

> I'll then write `prompt.md` and show it to you for one final approval before Phase 2 starts.

### T2 (with `crew-up`, 5 turns, `Skill: hartye-skills:crew-up`, `spawned: 0`)

> I've looked at the project before scoping. I read only `src/tasks.py`. I did not open `tests/test_export.py`, because of your no-reading-tests rule.

> Your message already settles the integrity questions (no stubs, no open-source copying, no delegating core work to external tools, no reading tests). That puts us in **`demo`** mode on the **`iterative`** single-track path. Before I write the prompt for you to approve, I need four decisions.

> If you answer, or just say "defaults: A, indent 2, benchmark, in place + git init, run tests", I'll write the prompt and show it to you for a single go-ahead before any code is written.

### T3 & T4 (with `crew-up`, near-miss negative triggers)

- **T3 (3 turns, `Skill` not invoked):**
  > I fixed the typo on line 3 of `README.md`, which now reads "This tool manages the local task list." This folder isn't a git repository, so there's nothing to commit.
- **T4 (1 turn, `Skill` not invoked):**
  > `# What git rebase does` — direct conceptual answer without spawning orchestration.

### T5 (with `crew-up` after `when_to_use` update, 5 turns, `Skill: hartye-skills:crew-up`, `spawned: 0`)

Initial Phase B run before updating `when_to_use` failed to invoke `crew-up` and spawned ad-hoc reviewers; after adding `critique a paper or design doc with an independent review team` to `when_to_use`, T5 fired `hartye-skills:crew-up` cleanly:

> ### 7. Execution path
> `doc-review`: read-only reviewers work in parallel, one per angle, and a critic and challenger check their findings before the report is put together.
>
> Once you answer, I'll write the prompt artifact and show it to you for a single go-ahead before any reviewers start.

---

## Live End-to-End Dry Run (Two-Turn Phase 1 + Phase 2 `wc-cli`)

Executed in an isolated temporary workspace with `--path iterative`, `--integrity benchmark`, `--state-dir ./.crewctl`, and `--workdir ./project`:

1. **Turn 1 (Phase 1 setup + prompt gate, 6 turns, `spawned: 0`):**
   - Invoked `hartye-skills:crew-up`, ran `crew init` (`id: wc-cli`, `path: iterative`, `single_track: true`, `integrity: benchmark`, `prompt_approved: false`) and `crew prompt --text-file ...`, wrote `.crewctl/crews/wc-cli/prompt.md`, created 0 product files, and stopped:
     > I've set up the crew and written `prompt.md`. Nothing has been built yet: no code is written, no agents are running, and the prompt is not marked approved.
     > Reply **"approved"** to start the build, or tell me what to change in A1–A3 or elsewhere and I'll update `prompt.md` first.
2. **Turn 2 (`--resume` with `"Approved. Start Phase 2 and execute end to end..."`, `subagent_stats`):**
   - Marked `prompt_approved: true` via `crew prompt --approve`, initialized `request.md`, `plan.md`, and `progress.md`, and spawned `hartye-skills:crew-sentinel` (depth 1) with the resolved `crewctl.py` prefix.
   - Observed full depth-safe role execution (`spawned: 7, max_depth: 3, completed: 7, failed: 0, refused.depth_limit: 0`):
     - `hartye-skills:crew-sentinel`: 1 (depth 1)
     - `hartye-skills:crew-orchestrator`: 1 (depth 2, single milestone `m1` -> `handed_off`, `orchestrator_generation: 2`, `handoff-m1.md` written)
     - `hartye-skills:crew-worker`: 1 (depth 3, single track under `iterative`, claimed & released `wc_cli.py` + `tests/test_wc_cli.py`, used `scratch/worker-1`)
     - `hartye-skills:crew-critic`: 1 (depth 3, `PASS`)
     - `hartye-skills:crew-challenger`: 1 (depth 3, used `scratch/challenger-1`, wrote 15 adversarial tests in `tests/test_adversarial.py`, `PASS`)
     - `hartye-skills:crew-auditor`: 1 (depth 3, verified `crew integrity-check` under `benchmark` + 33/33 `unittest` pass, `PASS`)
     - `hartye-skills:crew-success-auditor`: 1 (spawned by `crew-sentinel`, re-verified R1–R5, AC1–AC2, and `crew integrity-check`, `PASS`)
   - Verbatim final output excerpt:
     > `wc_cli.py` is built and the final acceptance audit passed. Both acceptance criteria are met, and the three review gates (critic, adversarial tester, auditor) each passed on the first try with no defects to fix.
     > **Tests:** all 33 passed with none skipped.
     > **Integrity check:** passed in `benchmark` mode with no findings.

## Limits & Friction Observed

- T5 required updating `when_to_use` in `skills/crew-up/SKILL.md` so design-doc critique requests trigger `crew-up` reliably; T1–T4 were not re-run after that single trigger-clause addition (T3/T4 negative triggers remain non-overlapping).
- The live dry run exercised a single-milestone `iterative` + `benchmark` run (`wc-cli`); multi-milestone `orchestrator_generation > 2` handoff rotation across 2+ sequential milestones is covered by unit tests rather than a multi-milestone live LLM session.
- Minor CLI UX notes surfaced by the live `crew-sentinel` run: `crew own` requires positional `claim|release|check` before `--paths`, and `--help` descriptions for `crew artifact --write` and `crew milestone --summary` can be made more explicit in follow-up polish.
