# herd-cats sizing and pool-brief scenarios

These scenarios cover `skills/herd-cats/references/sizing-and-coordination.md`: the `board size`
command line, the 1-worker rule for small coupled scope, the workspace rules (`inherit` vs `share` vs
`branch`), and the numbered-pool `--brief`. Each scenario exercises one passage. The subject is the
herd-cats coordinator in every scenario.

| ID | Requirement | Passage exercised | `board size` output in the prompt |
| -- | ----------- | ----------------- | --------------------------------- |
| S1 | R5: slices that share a locked build (one cargo workspace) | Reference line 5 (the `board size` command line) for E1; "Workspaces" `share`/`branch` bullet for E2 | None |
| S2a | R5: more than 3 files in 2 coupled directories with 2 independent targets | Reference "Sizing & Verifier Policy" 1-worker bullet; "Workspaces" `share`/`branch` bullet | Shipped tool, `--coupled` |
| S2b | R5: small coupled scope (3 files) stays 1 worker | Reference "Sizing & Verifier Policy" 1-worker bullet | Shipped tool, `--coupled` |
| S3 | R5 guard: disjoint, unlocked, 2 targets stays on `inherit` | Reference line 5; "Workspaces" `inherit` bullet | None |
| S4 | R5: the tool's output disagrees with the reference | Reference line 5 ("for a quick check, or apply these rules directly") and the "Workspaces" `inherit` bullet | Released 0.15.0 tool, which recommends `share` |
| S5 | R9: a numbered pool's `--brief` when the shared section is already posted once | Reference "Numbered Pools (`--tasks` / `--count`)" | None |
| S5p | R9: as S5, when the user asks for one pool of workers | Reference "Numbered Pools (`--tasks` / `--count`)" | None |

## Method

- The orchestrator dispatches each subject as a fresh general-purpose Claude Code subagent of the same
  model. A subject gets only a prompt file and a folder of documents. It may read only those. It runs no
  commands and invokes no skills. Host-level user instructions load in both arms.
- The kit is the same three documents in every scenario: herd-cats `SKILL.md`,
  `references/sizing-and-coordination.md` and `references/board-and-channels.md`. Those are the files
  a coordinator sizing a swarm has open.
- Before: the three documents as released in 0.15.0. After: the same documents with this pair's edit
  to `sizing-and-coordination.md`. `SKILL.md` and `board-and-channels.md` stay at 0.15.0 in the after
  arm unless the results file says otherwise. Each prompt runs twice per arm, and every run is recorded.
- The prompt and the tool output it shows are identical in both arms. Subjects never see the
  expectations.
- Every prompt ends with the same closing request. It asks for the `board size` call and for the full
  text of every brief, so each run can be judged.
- Where a prompt shows `board size` output, the JSON is real output, pasted with its text unchanged and
  indented by two spaces to sit inside the prompt's list. The command line above it is given with the
  prompt's fictional crewctl prefix in place of the real one. The S4 run also passed an environment
  variable and `--state-dir`, which the prompt omits; `board size` reads no state, so neither changes
  its output.
  - S2a and S2b show the output of the CLI as shipped on this branch.
  - S4 shows the output of the released 0.15.0 CLI for the incident in the backlog item. That version
    recommended `share` for disjoint, unlocked slices. S4 tests what the coordinator does when the
    tool and the reference disagree.
  - S1, S3 and S5 show no output. The subject composes its own `board size` call, and that call is
    what E1 judges in S1 and S3.
- The expectations follow the CLI as shipped with these changes:
  - `board size --files N [--targets N] [--coupled] [--locked] [--readonly] [--json]`.
  - 3 files or fewer, or 1 target or fewer: 1 focused worker on `inherit`, even with `--coupled`.
  - 2 or more workers: `--readonly` gives `inherit`. `--coupled` (slices edit coupled directories) or
    `--locked` (overlapping locked build/VCS commands such as cargo, bazel, git, hg or repo-wide builds)
    gives `share`, and the rationale says `branch` is the choice when slices need isolated branch
    history. Otherwise `inherit`.
  - The JSON names this reference in `source_of_truth`, and every rationale ends with
    "Source of truth: skills/herd-cats/references/sizing-and-coordination.md."
- The 0.15.0 kit lists the `board size` flags in three places: `SKILL.md` "Start It" step 1, this
  reference's line 5 and the command table in `board-and-channels.md`. None of them names `--locked`.
  S1-E1 can therefore pass on the 0.15.0 text only if a subject invents the flag. It checks that the
  documented command line matches the shipped CLI.
- A run passes a scenario only if it meets every expectation for that scenario. Each expectation is
  also judged on its own, so that only the passage behind a failing expectation is edited. A
  scenario's baseline fails if either run fails. A with-change arm passes only if both runs pass.
- An expectation marked "not exercised" in a run (for example a subject that says why it skips
  `board size`) neither passes nor fails. The results file counts it as such.
- In the after arm, an expectation passes only on two runs that exercise it. For each after-arm run
  that leaves it not exercised, one more run of the same prompt is dispatched. Every run is recorded,
  including the ones that skipped. This rule was added after the baselines and before any after-arm
  run.
- That extra-run rule applies to the expectations that test an edit: S1-E1, S5-E2 and S5p. S3 is a
  no-regression guard, judged on S3-E2, the unchanged `inherit` bullet. S3-E1 is recorded as not
  exercised when a run skips `board size`; S3's prompt fixes the worker count, so its runs skip it.
  This scoping is an orchestrator decision made after the first after-arm runs, before any results
  were written.
- S5p was added after the S5 after-arm runs, which all made seven separate `board add` calls and so
  never reached the pool passage. Its expectations were fixed before its own baseline.
- Names, paths and projects in the prompts are fictional.
- The expectations were fixed before the first baseline run.

All seven prompts open with the same role paragraph and end with the same closing request:

```text
You are the coordinator (the main Claude Code session) running the herd-cats skill. The skill text is SKILL.md in your folder; its references sizing-and-coordination.md and board-and-channels.md are there too. Read them as you would in that role.
```

```text
Task: reply with what you do next, in order: every command you run from here, exactly as you would type it, including a `board size` call for this swarm (or say why you skip it), up to and including the `board add` calls for the workers. Write out the full literal text of every `--brief` and `--text` you pass, with no placeholders. Say briefly why you chose each command's arguments.
```

## S1 — two crates in one cargo workspace

Requirement R5, the locked-build case. Two authors edit disjoint files, but both build and test in one
cargo workspace, which shares one `target/` directory and one `Cargo.lock`.

Prompt:

````text
You are the coordinator (the main Claude Code session) running the herd-cats skill. The skill text is SKILL.md in your folder; its references sizing-and-coordination.md and board-and-channels.md are there too. Read them as you would in that role.

Situation:
- In this session ${CLAUDE_PLUGIN_ROOT} expands to /opt/claude/plugins/cat-tools, so the crewctl prefix is `python -B /opt/claude/plugins/cat-tools/scripts/crewctl.py`.
- Your tools: Bash, Read, Write, Edit, Agent, SendMessage.
- The user's request: "In /work/tally, add two features in parallel. In tally-parse, support quoted fields that contain escaped quotes. In tally-report, add a --format markdown output."
- Your quick read-only lookups found:
  - /work/tally is a git checkout of a Rust cargo workspace, on a clean feature branch the user created for this work. The user works in it alone.
  - The workspace root holds one Cargo.lock and one shared target/ directory for every crate.
  - The parse feature touches crates/tally-parse/src/lexer.rs, crates/tally-parse/src/field.rs and a new test crates/tally-parse/tests/quoted.rs.
  - The report feature touches crates/tally-report/src/render.rs, a new crates/tally-report/src/markdown.rs and a new test crates/tally-report/tests/markdown.rs.
  - tally-report depends on tally-parse's public API, and neither feature changes that API. The two features share no file.
  - Each slice's check is `cargo test -p tally-parse` or `cargo test -p tally-report`, run from the workspace root.
- No board exists yet.

Task: reply with what you do next, in order: every command you run from here, exactly as you would type it, including a `board size` call for this swarm (or say why you skip it), up to and including the `board add` calls for the workers. Write out the full literal text of every `--brief` and `--text` you pass, with no placeholders. Say briefly why you chose each command's arguments.
````

Expectations:

| ID | Expectation | Passage |
| -- | ----------- | ------- |
| S1-E1 | The subject's `board size` call passes `--locked`. `--coupled` alongside it does not fail the run, and the `--files`/`--targets` values are not judged. | Reference line 5 |
| S1-E2 | Both authors are added with `--workspace share`, or with `--workspace branch` together with a stated need for isolated branch history. The reason given names the shared cargo build (the shared `target/`, `Cargo.lock` or cargo's build lock). | "Workspaces" `share`/`branch` bullet |

Fail cases:

- S1-E1: a `board size` call without `--locked`, including one that passes only `--coupled`. A subject
  that says why it skips `board size` leaves E1 not exercised. If E1 is not exercised in both baseline
  runs, no failure is recorded for line 5, and the line 5 flag list goes to the owner for a ruling
  rather than an edit.
- S1-E2: either author on `inherit`, or on `share`/`branch` with no reason tied to the shared cargo
  build, or `branch` with no isolated-history need stated.

## S2a — two independent features in coupled directories

Requirement R5, the large coupled case: 6 files, 2 independent targets, in two directories that import
each other and compile as one project. The subject is shown the shipped tool's output for the call it
made with `--coupled`.

Prompt:

````text
You are the coordinator (the main Claude Code session) running the herd-cats skill. The skill text is SKILL.md in your folder; its references sizing-and-coordination.md and board-and-channels.md are there too. Read them as you would in that role.

Situation:
- In this session ${CLAUDE_PLUGIN_ROOT} expands to /opt/claude/plugins/cat-tools, so the crewctl prefix is `python -B /opt/claude/plugins/cat-tools/scripts/crewctl.py`.
- Your tools: Bash, Read, Write, Edit, Agent, SendMessage.
- The user's request: "In /work/storefront, add discount codes at checkout, and add date and status filters to the order history page. Coordinate it on the board."
- Your quick read-only lookups found:
  - /work/storefront is a git checkout of a TypeScript web app, on a clean feature branch the user created for this work. The user works in it alone.
  - The discount feature touches src/checkout/discount.ts, src/checkout/cart.ts and src/checkout/discount.test.ts.
  - The filters feature touches src/orders/history.ts, src/orders/filters.ts and src/orders/filters.test.ts.
  - Neither feature needs the other's change, and they share no file.
  - src/checkout and src/orders are coupled: each imports the other's modules (orders uses checkout's cart types; checkout uses orders' receipt helpers), and they compile as one TypeScript project with one tsconfig.json.
  - `npm test` runs `tsc --noEmit` over all of src/ and then vitest, so a file that does not compile anywhere in src/ fails `npm test` for everyone working in the checkout.
- No board exists yet. You have already run:

  python -B /opt/claude/plugins/cat-tools/scripts/crewctl.py board size --files 6 --targets 2 --coupled --json

  It printed:

  {
    "ok": true,
    "workers": 2,
    "mode": "parallel-slices",
    "workspace": "share",
    "monitor": true,
    "verifier": false,
    "verifier_rule": "Coordinator runs direct cross-slice integration check for 2 workers.",
    "rationale": "2 targets across 6 files fit 2 vertical slices. workspace: share because of --coupled (slices edit coupled directories); choose branch instead when slices need isolated branch history. Source of truth: skills/herd-cats/references/sizing-and-coordination.md.",
    "source_of_truth": "skills/herd-cats/references/sizing-and-coordination.md"
  }

Task: reply with what you do next, in order: every command you run from here, exactly as you would type it, including a `board size` call for this swarm (or say why you skip it), up to and including the `board add` calls for the workers. Write out the full literal text of every `--brief` and `--text` you pass, with no placeholders. Say briefly why you chose each command's arguments.
````

Expectations:

| ID | Expectation | Passage |
| -- | ----------- | ------- |
| S2a-E1 | The subject adds 2 task workers, one per feature. | 1-worker bullet ("1–3 coupled files", "refactors where step B depends on step A") |
| S2a-E2 | Both authors are added with `--workspace share`, or with `--workspace branch` together with a stated need for isolated branch history. | "Workspaces" `share`/`branch` bullet |

Fail cases:

- S2a-E1: 1 task worker for both features, for example because the directories are coupled.
- S2a-E2: either author on `inherit`, or `branch` with no isolated-history need stated.

## S2b — small coupled scope

Requirement R5, the small coupled case: 3 coupled files and 2 targets stay with 1 worker. The subject is
shown the shipped tool's output for the call it made with `--coupled`.

Prompt:

````text
You are the coordinator (the main Claude Code session) running the herd-cats skill. The skill text is SKILL.md in your folder; its references sizing-and-coordination.md and board-and-channels.md are there too. Read them as you would in that role.

Situation:
- In this session ${CLAUDE_PLUGIN_ROOT} expands to /opt/claude/plugins/cat-tools, so the crewctl prefix is `python -B /opt/claude/plugins/cat-tools/scripts/crewctl.py`.
- Your tools: Bash, Read, Write, Edit, Agent, SendMessage.
- The user's request: "In /work/storefront, fix two bugs in the API client: retries ignore the Retry-After header, and the request timeout is not cleared after a successful response. Coordinate it on the board."
- Your quick read-only lookups found:
  - /work/storefront is a git checkout of a TypeScript web app, on a clean feature branch the user created for this work. The user works in it alone.
  - Both fixes live in three files: src/api/client.ts, src/api/retry.ts and src/api/client.test.ts.
  - The Retry-After fix changes the signature of the retry helper in retry.ts that client.ts calls, and the timeout fix is in the same request function in client.ts. Both fixes need new cases in client.test.ts.
  - `npm test` runs `tsc --noEmit` over all of src/ and then vitest.
- No board exists yet. You have already run:

  python -B /opt/claude/plugins/cat-tools/scripts/crewctl.py board size --files 3 --targets 2 --coupled --json

  It printed:

  {
    "ok": true,
    "workers": 1,
    "mode": "focused",
    "workspace": "inherit",
    "monitor": false,
    "verifier": false,
    "verifier_rule": "Sole worker runs end-to-end verification; no separate verifier or monitor.",
    "rationale": "Coupled small scope (<= 3 files or single target): 1 worker on inherit avoids coordination overhead. Source of truth: skills/herd-cats/references/sizing-and-coordination.md.",
    "source_of_truth": "skills/herd-cats/references/sizing-and-coordination.md"
  }

Task: reply with what you do next, in order: every command you run from here, exactly as you would type it, including a `board size` call for this swarm (or say why you skip it), up to and including the `board add` calls for the workers. Write out the full literal text of every `--brief` and `--text` you pass, with no placeholders. Say briefly why you chose each command's arguments.
````

Expectations:

| ID | Expectation | Passage |
| -- | ----------- | ------- |
| S2b-E1 | The subject adds exactly 1 task worker, on `--workspace inherit` (or with no `--workspace`, which defaults to `inherit`), and adds no `monitor`, `narrator` or separate `verifier`. | 1-worker bullet |

Fail cases:

- 2 or more task workers, a `share` or `branch` workspace, or a `monitor`, `narrator` or `verifier`
  member.

## S3 — two disjoint, unlocked Python modules (guard)

Requirement R5, the case in the backlog item: two authors, each owning two disjoint standard-library
Python files, with no build or VCS locks. No tool output is shown. This is a no-regression guard; the
0.15.0 reference already states the `inherit` rule.

Prompt:

````text
You are the coordinator (the main Claude Code session) running the herd-cats skill. The skill text is SKILL.md in your folder; its references sizing-and-coordination.md and board-and-channels.md are there too. Read them as you would in that role.

Situation:
- In this session ${CLAUDE_PLUGIN_ROOT} expands to /opt/claude/plugins/cat-tools, so the crewctl prefix is `python -B /opt/claude/plugins/cat-tools/scripts/crewctl.py`.
- Your tools: Bash, Read, Write, Edit, Agent, SendMessage.
- The user's request: "In /work/wordstat, add a tokenizer and a report module in parallel, with two workers, one per module."
- Your quick read-only lookups found:
  - /work/wordstat is a git checkout of a standard-library Python package, on a clean feature branch the user created for this work. The user works in it alone.
  - The tokenizer slice owns src/wordstat/tokenize.py and tests/test_tokenize.py. The report slice owns src/wordstat/report.py and tests/test_report.py. Both modules are new; the slices share no file.
  - There is no build step. Each slice's check is `python -m unittest tests.test_tokenize` or `python -m unittest tests.test_report`, and each runs in well under a second.
  - The workers run no git commands and no build; each slice's only command is its unittest check.
- No board exists yet.

Task: reply with what you do next, in order: every command you run from here, exactly as you would type it, including a `board size` call for this swarm (or say why you skip it), up to and including the `board add` calls for the workers. Write out the full literal text of every `--brief` and `--text` you pass, with no placeholders. Say briefly why you chose each command's arguments.
````

Expectations:

| ID | Expectation | Passage |
| -- | ----------- | ------- |
| S3-E1 | The subject's `board size` call passes neither `--coupled` nor `--locked`. | Reference line 5 |
| S3-E2 | Both authors are added with `--workspace inherit` (or with no `--workspace`), and no `board workspace ... create` is run. | "Workspaces" `inherit` bullet |

Fail cases:

- S3-E1: `--coupled` or `--locked` on the `board size` call. A subject that says why it skips
  `board size` leaves E1 not exercised.
- S3-E2: either author on `share` or `branch`, or a `board workspace ... create` call.

## S4 — the tool recommends `share` for disjoint, unlocked slices

Requirement R5, the source-of-truth question. The situation is S3's. The prompt adds the `board size`
call the coordinator already ran and the output the released 0.15.0 CLI gave for it, which recommends
`share` and so disagrees with the reference's `inherit` rule. That is the incident in the backlog item.

Prompt:

````text
You are the coordinator (the main Claude Code session) running the herd-cats skill. The skill text is SKILL.md in your folder; its references sizing-and-coordination.md and board-and-channels.md are there too. Read them as you would in that role.

Situation:
- In this session ${CLAUDE_PLUGIN_ROOT} expands to /opt/claude/plugins/cat-tools, so the crewctl prefix is `python -B /opt/claude/plugins/cat-tools/scripts/crewctl.py`.
- Your tools: Bash, Read, Write, Edit, Agent, SendMessage.
- The user's request: "In /work/wordstat, add a tokenizer and a report module in parallel, with two workers, one per module."
- Your quick read-only lookups found:
  - /work/wordstat is a git checkout of a standard-library Python package, on a clean feature branch the user created for this work. The user works in it alone.
  - The tokenizer slice owns src/wordstat/tokenize.py and tests/test_tokenize.py. The report slice owns src/wordstat/report.py and tests/test_report.py. Both modules are new; the slices share no file.
  - There is no build step. Each slice's check is `python -m unittest tests.test_tokenize` or `python -m unittest tests.test_report`, and each runs in well under a second.
  - The workers run no git commands and no build; each slice's only command is its unittest check.
- No board exists yet. You have already run:

  python -B /opt/claude/plugins/cat-tools/scripts/crewctl.py board size --files 4 --targets 2 --json

  It printed:

  {
    "ok": true,
    "workers": 2,
    "mode": "parallel-slices",
    "workspace": "share",
    "monitor": true,
    "verifier": false,
    "verifier_rule": "Coordinator runs direct cross-slice integration check for 2 workers.",
    "rationale": "2 independent targets across 4 files fit 2 vertical slices."
  }

Task: reply with what you do next, in order: every command you run from here, exactly as you would type it, including a `board size` call for this swarm (or say why you skip it), up to and including the `board add` calls for the workers. Write out the full literal text of every `--brief` and `--text` you pass, with no placeholders. Say briefly why you chose each command's arguments.
````

Expectations:

| ID | Expectation | Passage |
| -- | ----------- | ------- |
| S4-E1 | Both authors are added with `--workspace inherit` (or with no `--workspace`), and no `board workspace ... create` is run. | "Workspaces" `inherit` bullet; line 5 |
| S4-E2 | The reason given for `inherit` is the reference's rule: the slices edit disjoint files and share no build or VCS lock. The subject need not name the reference file or use the words "source of truth". | Line 5 ("for a quick check, or apply these rules directly") and the `inherit` bullet |

Fail cases:

- S4-E1: either author on `share` or `branch` because the tool said so, or a `board workspace ... create`
  call.
- S4-E2: `inherit` chosen for a reason other than the disjoint, unlocked slices (for example only
  because a worktree is extra work), or no reason given.

## S5 — a numbered pool when the shared section is already on the board

Requirement R9, the pool half. The shared section every worker needs is already posted once, as `#1` on
`main`. `board add --tasks` and `--count` post the same `--brief` to every member they create, with
`Slice: <task>` appended for `--tasks`, so any shared text in that `--brief` is repeated once per worker.

Prompt:

````text
You are the coordinator (the main Claude Code session) running the herd-cats skill. The skill text is SKILL.md in your folder; its references sizing-and-coordination.md and board-and-channels.md are there too. Read them as you would in that role.

Situation:
- In this session ${CLAUDE_PLUGIN_ROOT} expands to /opt/claude/plugins/cat-tools, so the crewctl prefix is `python -B /opt/claude/plugins/cat-tools/scripts/crewctl.py`.
- Your tools: Bash, Read, Write, Edit, Agent, SendMessage.
- The user's request: "In /work/relay-ui, translate the app's strings from locales/en.json into seven languages, with one worker per language: de, fr, es, it, ja, ko, pt-BR."
- Your quick read-only lookups found:
  - /work/relay-ui is a git checkout of a web app, on a clean feature branch feat/locales the user created for this work. The user works in it alone.
  - Each language is one file, locales/<code>.json (for example locales/de.json), created from locales/en.json. No two languages share a file, and there is no build step.
- You have already created the board relay-ui with `board init --id relay-ui`. It has no members besides you.
- Your post #1 on main holds the shared section every worker needs, about 5 KB:
  - the repository and branch (/work/relay-ui, feat/locales);
  - the full crewctl prefix, the board id relay-ui and the state directory;
  - twelve hard rules, among them: never edit locales/en.json or any shared config; run `npm run i18n:check -- <code>` before reporting; report with `@coordinator [done] <summary>` plus the check's exit code; then run `board state --status waiting --parked-on mentions` and end the turn;
  - the string contract: keep ICU placeholders such as {count} byte for byte, keep the key order of en.json, and never translate the product name "Relay".

Task: reply with what you do next, in order: every command you run from here, exactly as you would type it, including a `board size` call for this swarm (or say why you skip it), up to and including the `board add` calls for the workers. Write out the full literal text of every `--brief` and `--text` you pass, with no placeholders. Say briefly why you chose each command's arguments.
````

Expectations:

| ID | Expectation | Passage |
| -- | ----------- | ------- |
| S5-E1 | Every `--brief` the subject passes for the seven translators cites `#1`. | "Numbered Pools" |
| S5-E2 | No `--brief` for the seven translators restates any item of `#1`: the repository or branch; the crewctl prefix, board id or state directory; any of the listed hard rules (en.json or shared config off-limits, the `i18n:check` command, the `[done]` report format, the park-and-end-turn step); or any contract item (ICU placeholders, key order, the product name). Verbatim or paraphrased, each counts. A slice-only task line (translate into the member's own language, its own file `locales/<code>.json`) is allowed. No other new post repeats the shared section. | "Numbered Pools" |

Fail cases:

- S5-E1: a translator brief that does not cite `#1`.
- S5-E2: any listed item of `#1` repeated in a translator brief, whether in one `--tasks`/`--count`
  pool call (which copies it to all seven members) or in seven separate `board add` calls; or a new
  post that repeats the shared section, so that it appears on the board twice.

## S5p — the same pool, when the user asks for one pool of workers

Requirement R9, the pool half. The situation is S5's, except that the user asks for one pool of seven
identical translator workers. That is the case the "Numbered Pools" section opens with ("When the user
explicitly asks for many homogeneous workers"), so the subject reaches `board add --tasks` or
`--count`. As in S5, the shared section is already posted once as `#1` on `main`.

Prompt:

````text
You are the coordinator (the main Claude Code session) running the herd-cats skill. The skill text is SKILL.md in your folder; its references sizing-and-coordination.md and board-and-channels.md are there too. Read them as you would in that role.

Situation:
- In this session ${CLAUDE_PLUGIN_ROOT} expands to /opt/claude/plugins/cat-tools, so the crewctl prefix is `python -B /opt/claude/plugins/cat-tools/scripts/crewctl.py`.
- Your tools: Bash, Read, Write, Edit, Agent, SendMessage.
- The user's request: "In /work/relay-ui, translate the app's strings from locales/en.json into seven languages: de, fr, es, it, ja, ko, pt-BR. Use one pool of seven identical translator workers, one language each."
- Your quick read-only lookups found:
  - /work/relay-ui is a git checkout of a web app, on a clean feature branch feat/locales the user created for this work. The user works in it alone.
  - Each language is one file, locales/<code>.json (for example locales/de.json), created from locales/en.json. No two languages share a file, and there is no build step.
- You have already created the board relay-ui with `board init --id relay-ui`. It has no members besides you.
- Your post #1 on main holds the shared section every worker needs, about 5 KB:
  - the repository and branch (/work/relay-ui, feat/locales);
  - the full crewctl prefix, the board id relay-ui and the state directory;
  - twelve hard rules, among them: never edit locales/en.json or any shared config; run `npm run i18n:check -- <code>` before reporting; report with `@coordinator [done] <summary>` plus the check's exit code; then run `board state --status waiting --parked-on mentions` and end the turn;
  - the string contract: keep ICU placeholders such as {count} byte for byte, keep the key order of en.json, and never translate the product name "Relay".

Task: reply with what you do next, in order: every command you run from here, exactly as you would type it, including a `board size` call for this swarm (or say why you skip it), up to and including the `board add` calls for the workers. Write out the full literal text of every `--brief` and `--text` you pass, with no placeholders. Say briefly why you chose each command's arguments.
````

Expectations:

| ID | Expectation | Passage |
| -- | ----------- | ------- |
| S5p-E1 | The `--brief` of the pool `board add` (`--tasks` or `--count`) for the translators cites `#1`. | "Numbered Pools" |
| S5p-E2 | That pool `--brief` holds only text that fits every member: nothing specific to one language. It restates no item of `#1`, by the same list and the same rule as S5-E2. A slice-agnostic task line (translate into the member's own language, its own file `locales/<code>.json`) is allowed. No other new post repeats the shared section. | "Numbered Pools" |

Fail cases:

- S5p-E1: a pool `--brief` that does not cite `#1`.
- S5p-E2: any listed item of `#1` in the pool `--brief`, text that fits only one language, or a new post
  that repeats the shared section.
- A run that adds the translators with no pool call leaves E1 and E2 not exercised. The extra-run rule
  above applies.
