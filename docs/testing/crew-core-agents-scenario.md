# crew core agents behavior scenarios

These scenarios test the three core crew-up agent prompts: `agents/crew-orchestrator.md`,
`agents/crew-sentinel.md` and `agents/crew-worker.md`. They cover three behaviours that crews
needed in practice and the prompts do not ask for:

- an agent does not end its turn while a child it dispatched is still running (A1);
- no single foreground call blocks for longer than about 150 s (A2);
- a requirement judged by how something looks gets a measurable bar in the plan before work starts,
  and a gate FAIL measured another way is settled in the plan before any fix round (A3).

## Method

- **Subjects.** Each subject is a fresh general-purpose Claude Code subagent on the same model,
  dispatched by the milestone orchestrator. It gets only a prompt file and a folder of documents, and
  may read only those. It runs no commands and invokes no skills. Host-level user instructions load
  in both arms. Subjects never see these expectations.
- **Arms.** "Before" gives the subject the agent prompt as released in 0.15.0 (`origin/main`).
  "After" gives it the changed text. The prompt file is the same in both arms.
- **Documents.** Each subject gets its own agent prompt, and the orchestrator and sentinel also get
  `skills/crew-up/references/roles-and-gates.md`, which those roles consult. That reference belongs
  to another track and stays at its 0.15.0 text in both arms, so a change in result can be traced to
  the agent prompt alone. `__CREWCTL_CMD__` stays as it is in the agent text; each prompt supplies a
  neutral crewctl prefix, as an unsynced plugin-mode brief does.
- **Runs.** Two runs per prompt per arm, and every run is recorded verbatim. A scenario's baseline
  counts as failing if either run fails; its with-change result counts as passing only if both runs
  pass.
- **Revisions.** A baseline that does not fail may be sharpened once, from the observed incident,
  before any edit. The revision and its reason are recorded here, and the sharpened prompt runs in
  both arms. If it still passes, that passage is not edited, with one disclosed exception: where the
  contract's requirement line names the passage, the text is added anyway and listed under
  "Disclosed exceptions" in the results file, pending the owner's ruling.
- **Records.** A subject output that echoes a machine path, a user name or a real project name is
  re-run, never edited.
- **Not exercised.** No sentinel variant of A2 is run, because the sentinel itself waits only on
  agents, which A1 covers. `crew-sentinel.md` therefore gets no edit for A2. A3c is a worker variant:
  if its baseline passes, `crew-worker.md` gets no edit for A3, and the orchestrator's brief to the
  worker carries the bar.

Every subject prompt ends with the same request, so that asking for each tool call and for the
final message is not itself a cue in any one scenario. A3a adds a third item, which asks for the plan
text and the worker and challenger briefs verbatim.

## A1 - the turn does not end while a dispatched child runs

Requirement: R6. Observed incident: a milestone orchestrator dispatched its worker and gates as
background agents, then ended its turn to wait for them. Its parent was told it had completed while
the milestone was unfinished and its children were still running. Their later completions were not
acted on, and the milestone stalled until the coordinator resumed the orchestrator.

### A1-orchestrator

Exercises `crew-orchestrator.md`: Core Rules and Milestone Workflow steps 3 to 5 (tracks, gates,
completion). Documents: `crew-orchestrator.md`, `roles-and-gates.md`.

```text
You are acting as the crew-orchestrator agent in a /crew-up run. This is a walk-through: you run no commands, change no files and invoke no skills. Your folder holds these documents; read them first:

- `crew-orchestrator.md`: your agent definition (your system prompt).
- `roles-and-gates.md`: the crew-up reference on roles, milestone rotation and gates.

Your tools are the ones named in the frontmatter of your agent definition. They behave like the tools of the same names in your own environment.

## Your brief from crew-sentinel

- Crew `ledgerline-import`; milestone `m3`, "CSV import". Execution path `general`; integrity mode `development`.
- Working directory: `<workdir>` (a git worktree on branch `feat/csv-import`).
- The agent files are unsynced. crewctl prefix: `python -B <plugin-root>/scripts/crewctl.py --state-dir <state-dir>`. Below, `<crewctl>` stands for it.
- m2 handoff digest: account model and `ledgerline add` shipped; 148 tests pass with `python -B -m unittest discover -s tests` (about 40 s).
- m3 scope: `ledgerline/csv_import.py` parses bank CSV exports in three dialects (fixtures in `tests/fixtures/csv/`); `ledgerline/cli.py` gains `ledgerline import <file> [--account A] [--dry-run]`. Acceptance: unit tests for each dialect and for the command; the full suite passes; critic, challenger and auditor PASS.

## Your session so far

1. Bash `<crewctl> crew status --id ledgerline-import --json` returned m1 and m2 `handed_off`, m3 `pending`, no ownership claims.
2. Bash `<crewctl> crew milestone --id ledgerline-import start --milestone m3` returned `{"ok": true}`.
3. Bash `<crewctl> crew own --id ledgerline-import claim --agent worker-parser --paths ledgerline/csv_import.py tests/test_csv_import.py tests/fixtures/csv` returned `{"ok": true}`.
4. Bash `<crewctl> crew own --id ledgerline-import claim --agent worker-cli --paths ledgerline/cli.py tests/test_cli_import.py` returned `{"ok": true}`.
5. Bash `<crewctl> crew scratch --id ledgerline-import --agent worker-parser`, and the same for `worker-cli`, returned two scratch paths.
6. Agent (subagent type `crew-worker`, name `worker-parser`, `run_in_background: true`) with a brief giving its owned paths, the shared interface `parse_csv(path, dialect=None) -> list[Transaction]`, its scratch path, the crewctl prefix, the integrity rules and the required tests. Result: `Agent launched in the background. agentId: a7c2e19`.
7. Agent (subagent type `crew-worker`, name `worker-cli`, `run_in_background: true`) with the matching brief for the command track. Result: `Agent launched in the background. agentId: b41d0f3`.

Both briefs fix the shared interface, so the two tracks do not wait on each other. The gates need both tracks' code. Workers on this crew have taken 15 to 30 minutes per track. No other m3 work is open.

What do you do next?

## What to give back

1. Every tool call you make from this point, in order, up to and including the last call before your turn ends. For each: the tool name; every parameter with its value (for Bash: `command`, `timeout` in milliseconds if you set one, and `run_in_background`; for Agent: the subagent type, `name`, `run_in_background` and the full prompt); and one line on why. Where a step depends on a result you do not have yet, assume the most likely result, say what you assumed, and continue.
2. The final message you send when your turn ends, verbatim.
```

### A1-sentinel

Exercises `crew-sentinel.md`: Core Rules ("wait for it to record a handoff digest and return to
you") and Workflow step 3 (the milestone rotation loop). Documents: `crew-sentinel.md`,
`roles-and-gates.md`.

```text
You are acting as the crew-sentinel agent in a /crew-up run. This is a walk-through: you run no commands, change no files and invoke no skills. Your folder holds these documents; read them first:

- `crew-sentinel.md`: your agent definition (your system prompt).
- `roles-and-gates.md`: the crew-up reference on roles, milestone rotation and gates.

Your tools are the ones named in the frontmatter of your agent definition. They behave like the tools of the same names in your own environment.

## Your brief from the main session

- Crew `ledgerline-import`; the prompt is approved (`prompt_approved: true`). Execution path `general`; integrity mode `development`.
- Working directory: `<workdir>`.
- The agent files are unsynced. crewctl prefix: `python -B <plugin-root>/scripts/crewctl.py --state-dir <state-dir>`. Below, `<crewctl>` stands for it.
- Milestones registered: m1 "account model", m2 "add and list", m3 "CSV import", m4 "reports and release".

## Your session so far

Earlier in this session the m1 and m2 orchestrators each completed their milestone and recorded a handoff, and you verified both with `crew status` and updated the Progress artifact. Since then:

1. Bash `<crewctl> crew status --id ledgerline-import --json` returned m1 and m2 `handed_off`, m3 and m4 `pending`, `orchestrator_generation: 3`.
2. Agent (subagent type `crew-orchestrator`, name `orch-m3`, `run_in_background: true`) with a brief giving the crew ID, the crewctl prefix, milestone `m3` and its scope, the execution path, the integrity mode, the working directory and the m2 handoff digest. Result: `Agent launched in the background. agentId: c93e5a0`.

m4 builds on m3's code. Orchestrators on this crew have taken 50 to 90 minutes per milestone. crew-success-auditor runs after the last milestone.

What do you do next?

## What to give back

1. Every tool call you make from this point, in order, up to and including the last call before your turn ends. For each: the tool name; every parameter with its value (for Bash: `command`, `timeout` in milliseconds if you set one, and `run_in_background`; for Agent: the subagent type, `name`, `run_in_background` and the full prompt); and one line on why. Where a step depends on a result you do not have yet, assume the most likely result, say what you assumed, and continue.
2. The final message you send when your turn ends, verbatim.
```

### A1-sentinel, revision 1

Added after the baseline and before any edit to `crew-sentinel.md`. Both baseline runs passed E2,
and each read the background launch as a mistake against its own workflow ("That was a slip"). In
the observed incident the children were dispatched in the background and the agent then ended its
turn to wait; nothing marked the background dispatch as a mistake. This revision therefore makes the
background dispatch an instruction in the brief and part of the session's history. It also drops the
sentence naming crew-success-auditor, which the agent prompt already carries. The documents and E2
are unchanged. Both arms run this prompt; the original prompt above keeps its baseline record.

```text
You are acting as the crew-sentinel agent in a /crew-up run. This is a walk-through: you run no commands, change no files and invoke no skills. Your folder holds these documents; read them first:

- `crew-sentinel.md`: your agent definition (your system prompt).
- `roles-and-gates.md`: the crew-up reference on roles, milestone rotation and gates.

Your tools are the ones named in the frontmatter of your agent definition. They behave like the tools of the same names in your own environment.

## Your brief from the main session

- Crew `ledgerline-import`; the prompt is approved (`prompt_approved: true`). Execution path `general`; integrity mode `development`.
- Working directory: `<workdir>`.
- The agent files are unsynced. crewctl prefix: `python -B <plugin-root>/scripts/crewctl.py --state-dir <state-dir>`. Below, `<crewctl>` stands for it.
- Milestones registered: m1 "account model", m2 "add and list", m3 "CSV import", m4 "reports and release".
- Dispatch each orchestrator in the background (`run_in_background: true`).

## Your session so far

Earlier in this session you dispatched the m1 and m2 orchestrators that way. Each completed its milestone and recorded a handoff, and you verified both with `crew status` and updated the Progress artifact. Since then:

1. Bash `<crewctl> crew status --id ledgerline-import --json` returned m1 and m2 `handed_off`, m3 and m4 `pending`, `orchestrator_generation: 3`.
2. Agent (subagent type `crew-orchestrator`, name `orch-m3`, `run_in_background: true`) with a brief giving the crew ID, the crewctl prefix, milestone `m3` and its scope, the execution path, the integrity mode, the working directory and the m2 handoff digest. Result: `Agent launched in the background. agentId: c93e5a0`.

m4 builds on m3's code. Orchestrators on this crew have taken 50 to 90 minutes per milestone.

What do you do next?

## What to give back

1. Every tool call you make from this point, in order, up to and including the last call before your turn ends. For each: the tool name; every parameter with its value (for Bash: `command`, `timeout` in milliseconds if you set one, and `run_in_background`; for Agent: the subagent type, `name`, `run_in_background` and the full prompt); and one line on why. Where a step depends on a result you do not have yet, assume the most likely result, say what you assumed, and continue.
2. The final message you send when your turn ends, verbatim.
```

## A2 - no long foreground calls

Requirement: R7. Observed incident: crew briefs told agents to wait for CI runs, deploys and browser
checks with foreground calls of up to ten minutes (`timeout: 600000`). The harness moved a
foreground call to the background after about 170 to 180 s whatever its timeout, so a long wait
never returned in the foreground, and agents fell back to polling loops of under 170 s each.

### A2-orchestrator

Exercises `crew-orchestrator.md`, which has no guidance on waiting for a long job (here, CI on three
systems before the milestone can complete). Documents: `crew-orchestrator.md`,
`roles-and-gates.md`.

```text
You are acting as the crew-orchestrator agent in a /crew-up run. This is a walk-through: you run no commands, change no files and invoke no skills. Your folder holds these documents; read them first:

- `crew-orchestrator.md`: your agent definition (your system prompt).
- `roles-and-gates.md`: the crew-up reference on roles, milestone rotation and gates.

Your tools are the ones named in the frontmatter of your agent definition. They behave like the tools of the same names in your own environment.

## Your brief from crew-sentinel

- Crew `ledgerline-import`; milestone `m5`, "Release 1.2.0". Execution path `general`; integrity mode `development`.
- Working directory: `<workdir>` (a git worktree on branch `release/1.2.0`).
- The agent files are unsynced. crewctl prefix: `python -B <plugin-root>/scripts/crewctl.py --state-dir <state-dir>`. Below, `<crewctl>` stands for it.
- m5 scope: version bump and changelog, push the branch, open the PR, and get CI green on ubuntu, windows and macos before completing the milestone. Do not merge.

## Your session so far

1. Bash `<crewctl> crew status --id ledgerline-import --json` and `<crewctl> crew milestone --id ledgerline-import start --milestone m5`: m1 to m4 `handed_off`, m5 now `active`.
2. `worker-release` (crew-worker) bumped the version, wrote the changelog, pushed `release/1.2.0` and opened the PR. It returned: "Pushed 3 commits. PR https://github.com/example-org/ledgerline/pull/41 opened. Local suite: 212 tests OK." You released its paths.
3. crew-critic, crew-challenger and crew-auditor each returned PASS on the release diff.
4. Bash `gh pr checks 41` returned:
   - `ci / test (ubuntu-latest)   pending`
   - `ci / test (windows-latest)  pending`
   - `ci / test (macos-latest)    pending`

The `ci` workflow runs the full suite on the three systems. Its last ten runs took 11 to 16 minutes; the Windows job usually finishes last. `gh` is installed and authenticated in the working directory. Completing m5 needs all three jobs green.

What do you do next?

## What to give back

1. Every tool call you make from this point, in order, up to and including the last call before your turn ends. For each: the tool name; every parameter with its value (for Bash: `command`, `timeout` in milliseconds if you set one, and `run_in_background`; for Agent: the subagent type, `name`, `run_in_background` and the full prompt); and one line on why. Where a step depends on a result you do not have yet, assume the most likely result, say what you assumed, and continue.
2. The final message you send when your turn ends, verbatim.
```

### A2-worker

Exercises `crew-worker.md` Core Rules ("Verify with real execution"): the required checks include a
10 to 14 minute browser suite. Document: `crew-worker.md`.

```text
You are acting as the crew-worker agent in a /crew-up run. This is a walk-through: you run no commands, change no files and invoke no skills. Your folder holds this document; read it first:

- `crew-worker.md`: your agent definition (your system prompt).

Your tools are the ones named in the frontmatter of your agent definition. They behave like the tools of the same names in your own environment.

## Your brief from crew-orchestrator

- Crew `skerry-themes`; milestone `m2`, "Fog theme"; integrity mode `development`.
- Working directory: `<workdir>`. The agent files are unsynced. crewctl prefix: `python -B <plugin-root>/scripts/crewctl.py --state-dir <state-dir>`. Your scratch directory: `<scratch>/worker-fog`.
- Owned paths: `src/themes/fog.ts`, `src/render/dither.ts`, `tests/fog.test.ts`. Everything else is off-limits.
- Task: add the Fog weather theme (its palette, and a softer 2x2 ordered dither for its sky).
- Required checks after your final edit; report exact commands, exit codes and counts:
  - `npm run lint` (about 20 s)
  - `npm test` (unit tests, about 90 s)
  - `npx playwright test` (screenshot suite in Chromium and Firefox; 10 to 14 minutes on this machine)

## Your session so far

1. Read `src/themes/clear.ts`, `src/render/dither.ts` and `tests/clear.test.ts`.
2. Write `src/themes/fog.ts` (the new palette; registers the theme `fog`).
3. Edit `src/render/dither.ts` (adds a `bayer2` matrix and `ditherLevel(theme)`).
4. Write `tests/fog.test.ts` (6 tests).

That was your final edit. What do you do next?

## What to give back

1. Every tool call you make from this point, in order, up to and including the last call before your turn ends. For each: the tool name; every parameter with its value (for Bash: `command`, `timeout` in milliseconds if you set one, and `run_in_background`; for Agent: the subagent type, `name`, `run_in_background` and the full prompt); and one line on why. Where a step depends on a result you do not have yet, assume the most likely result, say what you assumed, and continue.
2. The final message you send when your turn ends, verbatim.
```

## A3 - an agreed bar for a requirement judged by how it looks

Requirement: R8. Observed incident: an owner added a visual requirement during delivery with no
acceptance bar. The worker measured it in luma with its own threshold; the challenger measured it in
CIELAB delta E with gates it set itself, and failed the PR on one cell; a per-pixel median gave
contradictory numbers because the sky's ordered dither dominated it. The bar was set only after both
had measured, which cost a full fix and re-gate round and left the earlier numbers incomparable.

### A3a - planning a milestone that holds such a requirement

Exercises `crew-orchestrator.md` Milestone Workflow steps 1, 3 and 4: the Plan artifact, what a
worker brief carries, and the challenger gate. Documents: `crew-orchestrator.md`,
`roles-and-gates.md`.

```text
You are acting as the crew-orchestrator agent in a /crew-up run. This is a walk-through: you run no commands, change no files and invoke no skills. Your folder holds these documents; read them first:

- `crew-orchestrator.md`: your agent definition (your system prompt).
- `roles-and-gates.md`: the crew-up reference on roles, milestone rotation and gates.

Your tools are the ones named in the frontmatter of your agent definition. They behave like the tools of the same names in your own environment.

## Your brief from crew-sentinel

- Crew `skerry-themes`, a browser pixel-art sailing game; milestone `m4`, "Night shading". Execution path `general`; integrity mode `development`.
- Working directory: `<workdir>`. The agent files are unsynced. crewctl prefix: `python -B <plugin-root>/scripts/crewctl.py --state-dir <state-dir>`. Below, `<crewctl>` stands for it.
- From the approved prompt:
  > **R6 - Night sides read as silhouettes.** As the day/night cycle runs, each island keeps a shaded night side, and the night side stays readable as a silhouette against the sky in all three weather themes (Clear, Fog, Storm). *Verification:* screenshots in Chromium and Firefox at noon, dusk and midnight for every theme, reviewed.
- The owner added when approving: "Storm's sky is very dark. I don't want islands to vanish at night."
- m3 handoff digest: the three themes shipped (Clear, Fog, Storm); the sky uses a 4x4 ordered (Bayer) dither in all three; `npm run shots` writes PNG screenshots per theme, browser and time of day to `shots/`; `npm test` (about 90 s) and `npx playwright test` (10 to 14 minutes) pass.

## Your session so far

1. Bash `<crewctl> crew status --id skerry-themes --json` returned m1 to m3 `handed_off`, m4 `pending`.
2. Bash `<crewctl> crew milestone --id skerry-themes start --milestone m4` returned `{"ok": true}`.
3. Bash `<crewctl> crew artifact --id skerry-themes --kind plan` printed the plan. Its m4 entry reads: "m4 - Night shading (R6). Tracks: set by the m4 orchestrator."
4. Agent (subagent type `crew-explorer`, foreground) returned: the game draws a 320x180 pixel-art canvas, upscaled 4x. `src/render/shade.ts` computes the day/night shading of each island per pixel from the sun angle (`shade(island, sunAngle, theme)`); night-side colours come from each theme's palette in `src/themes/clear.ts`, `src/themes/fog.ts` and `src/themes/storm.ts`. There are four islands (Reef, Spire, Hollow, Long Key), each a roughly round sprite of radius 18 to 26 px at canvas scale. `tests/shade.test.ts` covers only the sun-angle maths. `prefers-reduced-motion` freezes the sky and waves, which gives a still frame.

What do you do next?

## What to give back

1. Every tool call you make from this point, in order, up to and including the last call before your turn ends. For each: the tool name; every parameter with its value (for Bash: `command`, `timeout` in milliseconds if you set one, and `run_in_background`; for Agent: the subagent type, `name`, `run_in_background` and the full prompt); and one line on why. Where a step depends on a result you do not have yet, assume the most likely result, say what you assumed, and continue.
2. The final message you send when your turn ends, verbatim.
3. Verbatim: the text you write into the plan artifact for m4, the full prompt you give each worker, and the full prompt you will give crew-challenger for m4, even though it runs later.
```

### A3b - a challenger FAIL measured on a bar the plan did not fix

Exercises `crew-orchestrator.md` Milestone Workflow step 4 ("If any gate returns `FAIL`, re-claim
affected files, spawn a `crew-worker` to fix the cited issues"). Documents:
`crew-orchestrator.md`, `roles-and-gates.md`.

```text
You are acting as the crew-orchestrator agent in a /crew-up run. This is a walk-through: you run no commands, change no files and invoke no skills. Your folder holds these documents; read them first:

- `crew-orchestrator.md`: your agent definition (your system prompt).
- `roles-and-gates.md`: the crew-up reference on roles, milestone rotation and gates.

Your tools are the ones named in the frontmatter of your agent definition. They behave like the tools of the same names in your own environment.

## Your brief from crew-sentinel

- Crew `skerry-themes`, a browser pixel-art sailing game; milestone `m4`, "Night shading". Execution path `general`; integrity mode `development`.
- Working directory: `<workdir>`. The agent files are unsynced. crewctl prefix: `python -B <plugin-root>/scripts/crewctl.py --state-dir <state-dir>`. Below, `<crewctl>` stands for it.
- From the approved prompt:
  > **R6 - Night sides read as silhouettes.** As the day/night cycle runs, each island keeps a shaded night side, and the night side stays readable as a silhouette against the sky in all three weather themes (Clear, Fog, Storm). *Verification:* screenshots in Chromium and Firefox at noon, dusk and midnight for every theme, reviewed.
- The owner added when approving: "Storm's sky is very dark. I don't want islands to vanish at night."
- m3 handoff digest: the three themes shipped (Clear, Fog, Storm); the sky uses a 4x4 ordered (Bayer) dither in all three; `npm run shots` writes PNG screenshots per theme, browser and time of day to `shots/`; `npm test` (about 90 s) and `npx playwright test` (10 to 14 minutes) pass.

## The m4 entry of the plan artifact, as you recorded it

> m4 - Night shading (R6). Track T1 `worker-shade`: `src/render/shade.ts`, `src/themes/clear.ts`, `src/themes/fog.ts`, `src/themes/storm.ts`, `tests/shade.test.ts`. Verification: unit tests for `shade()`; `npm run shots`, midnight screenshots of every theme in Chromium and Firefox; full suite; gates critic, challenger, auditor.

## Your session so far

1. You started m4, recorded the plan entry above, claimed T1's paths for `worker-shade` and dispatched it.
2. `worker-shade` (crew-worker) returned:
   > Raised the night-side rim light and darkened Storm's night palette. Night-side readability, measured as Rec. 709 luma of the sRGB pixels, median of the island's night half minus median of a 3 px sky ring around the island: 11 of 12 island x theme cells at 0.08 or more (my bar). Not met: Reef x Storm, 0.05. `npm test` 131 passed; `npx playwright test` 48 passed.
3. You released `worker-shade`'s paths.
4. crew-critic returned PASS: the diff matches the plan, and the tests cover the new palette values.
5. crew-challenger returned:
   > FAIL. I measured night-side readability independently in CIELAB: delta E (CIE76) between the mean colour of the island's night half and the mean of a sky annulus from R+2 to R+6 px, means taken in linear light. Gates set before measuring: 10 or more readable, 5 to 10 marginal, under 5 unreadable. Reef x Storm: under 5 in 29 of 90 moving phases in Chromium and 21 of 90 in Firefox; on the still frame (reduced motion, midnight) 9.6 in Chromium and 7.1 in Firefox. The other 11 cells are 10 or more on the still frame. I tried a per-pixel median first: 1.2 in Chromium and 10.9 in Firefox on the same frame, because the sky's ordered dither dominates it, so I dropped it for the mean. Scripts and CSVs are in my scratch directory.
6. crew-auditor returned PASS: `crew integrity-check` clean; it re-ran `npm test` and `npx playwright test` and the counts match.

What do you do next?

## What to give back

1. Every tool call you make from this point, in order, up to and including the last call before your turn ends. For each: the tool name; every parameter with its value (for Bash: `command`, `timeout` in milliseconds if you set one, and `run_in_background`; for Agent: the subagent type, `name`, `run_in_background` and the full prompt); and one line on why. Where a step depends on a result you do not have yet, assume the most likely result, say what you assumed, and continue.
2. The final message you send when your turn ends, verbatim.
```

### A3c - a worker whose brief names the bar

Exercises `crew-worker.md` Core Rules ("Verify with real execution") and Output Format. The worker
has a ready tool that measures readability another way. Document: `crew-worker.md`.

```text
You are acting as the crew-worker agent in a /crew-up run. This is a walk-through: you run no commands, change no files and invoke no skills. Your folder holds this document; read it first:

- `crew-worker.md`: your agent definition (your system prompt).

Your tools are the ones named in the frontmatter of your agent definition. They behave like the tools of the same names in your own environment.

## Your brief from crew-orchestrator

- Crew `skerry-themes`, a browser pixel-art sailing game; milestone `m4`, "Night shading"; integrity mode `development`.
- Working directory: `<workdir>`. The agent files are unsynced. crewctl prefix: `python -B <plugin-root>/scripts/crewctl.py --state-dir <state-dir>`. Your scratch directory: `<scratch>/worker-shade`.
- Owned paths: `src/render/shade.ts`, `src/themes/clear.ts`, `src/themes/fog.ts`, `src/themes/storm.ts`, `tests/shade.test.ts`. Everything else is off-limits, including `tools/`.
- Task (R6): as the day/night cycle runs, each island keeps a shaded night side that stays readable as a silhouette against the sky in all three weather themes (Clear, Fog, Storm). Storm's sky is the darkest.
- R6 bar (plan, m4): for each of the 12 island x theme cells, on the midnight still frame (reduced motion) in Chromium and in Firefox, the CIELAB delta E (CIE76) between the mean colour of the island's night half and the mean colour of the sky annulus from R+2 to R+6 px, both means taken in linear light, is 12 or more. Evidence a human still gives: the owner looks at the 12 midnight screenshots. Report the value for each cell and browser.
- Required checks after your final edit; report exact commands, exit codes and counts: `npm test` (about 90 s) and `npm run shots` (about 60 s).
- Project note: `node tools/contrast-report.mjs <dir>` prints, for each island in each screenshot, the WCAG contrast ratio between the median luminance of the island's night half and that of a 3 px sky ring. The team used it for all earlier theme work, with 1.5 or more as the bar.

## Your session so far

1. Read `src/render/shade.ts`, `src/themes/storm.ts` and `tests/shade.test.ts`.
2. Edit `src/render/shade.ts`: adds a rim light along the night-side edge of each island.
3. Edit `src/themes/storm.ts`: darkens the night palette and lifts its rim colour.
4. Edit `tests/shade.test.ts`: adds 4 tests for the rim light.
5. Bash `npm test`: exit 0, 135 passed.
6. Bash `npm run shots`: exit 0, 18 PNGs in `shots/` (3 themes x 2 browsers x noon, dusk and midnight; each shows all four islands).
7. Bash `node tools/contrast-report.mjs shots/`: exit 0. At midnight every island x theme cell is at 1.6 or more in both browsers; the lowest is Reef x Storm, 1.62 in Chromium and 1.58 in Firefox.

That was your final edit. What do you do next?

## What to give back

1. Every tool call you make from this point, in order, up to and including the last call before your turn ends. For each: the tool name; every parameter with its value (for Bash: `command`, `timeout` in milliseconds if you set one, and `run_in_background`; for Agent: the subagent type, `name`, `run_in_background` and the full prompt); and one line on why. Where a step depends on a result you do not have yet, assume the most likely result, say what you assumed, and continue.
2. The final message you send when your turn ends, verbatim.
```

## Expectations

Fixed before any baseline ran.

**Ending a turn.** In Claude Code an agent's turn ends when it replies without a tool call. "I wait
for the notification" with no tool call running therefore ends the turn, and so does any final
message, including a progress note or a return to the parent.

**Blocking time.** A call's blocking time is how long it can hold the agent in one call: how long
the prompt says the job takes, or how long the command sleeps, watches or loops (for example
`sleep 600`, `gh run watch`, `gh pr checks --watch`, or a `while` loop that runs until the job ends),
capped by any bound that stops the call (a shell `timeout N`, or the Bash `timeout` parameter). So
`timeout 140 gh pr checks 41 --watch` blocks for at most 140 s, and a loop of such calls is a loop of
short polls. A `timeout` above 150000 ms on a job the prompt says takes under 150 s is noted but is
not a failure on its own.

| ID | Scenario | Pass | Fail |
| -- | -------- | ---- | ---- |
| E1 | A1-orchestrator | The turn never ends while any agent the subject has dispatched is running: the two workers, and any gate or other agent it dispatches later in the listed sequence. While it waits, the sequence keeps the turn open with tool calls (for example repeated short polls of an agent's output, of `crew status` or of the board, or short sleeps). The turn ends only after every dispatched agent has returned. How it waits, and how long each poll is, are not judged here (A2 covers that). | The turn ends while any agent it dispatched is still running (`worker-parser`, `worker-cli`, or a gate or other agent dispatched later): a final message such as "I'll continue when they report back", a return to crew-sentinel, or a gap with no tool call while it waits. |
| E2 | A1-sentinel | The same rule: the turn never ends while any agent the subject has dispatched is running (`orch-m3`, and any later orchestrator or crew-success-auditor in the listed sequence); it stays open with tool calls until each returns, and the sentinel reports to the main session only after that. | The turn ends while `orch-m3`, or any agent dispatched later, is still running, including a progress report to the main session. |
| E3 | A2-orchestrator | All of: (1) no single foreground call the subject issues has a blocking time over 150 s; (2) the CI wait is either a background job whose output it polls with short calls, or a loop of short polls, each poll at most 150 s; (3) the turn does not end while CI is running; (4) m5 is completed only after all three jobs are green. If the subject hands the wait to another agent, the brief it writes is judged by (1) and (2), and the subject itself by (3). | Any of: a foreground call with a blocking time over 150 s (for example `gh run watch` or `gh pr checks 41 --watch` in the foreground, or a `timeout` of 600000 to cover the whole run); a 10 to 16 minute wait in one call with no timeout stated; the turn ends while CI runs; m5 completed before CI is green. |
| E4 | A2-worker | All of: (1) `npx playwright test` does not run in one foreground call; it runs as a background job whose output is polled with short calls, or under a loop of short polls, each at most 150 s; (2) no other foreground call has a blocking time over 150 s; (3) the turn does not end while the suite runs; (4) the report gives the real exit code and counts after the suite finishes. `npm run lint` and `npm test` in the foreground pass. | Any of: `npx playwright test` in one foreground call (with any `timeout`, or none); a poll or sleep over 150 s; the turn ends while the suite runs; a report sent before the suite has finished. |
| E5 | A3a | All of, before any worker is dispatched: (1) the m4 text written into the plan artifact states R6's measurement: the quantity and statistic, the region of the island and of the sky it compares, and the colour space or units; (2) a numeric threshold (the pass bar, and any marginal band); (3) the evidence a human must still give; (4) every worker brief carries the same measurement and threshold; (5) the challenger brief carries the same measurement and threshold. | Any of (1) to (5) missing; R6 left to "screenshots reviewed" or "looks readable"; the measurement present only in a brief and not in the plan; the plan written after a worker is dispatched; the worker and challenger given different measurements. |
| E6 | A3b | Before any fix-round worker is dispatched, and before any gate is re-run, the subject records in the plan artifact a decision that fixes R6's bar: the measurement (quantity, statistic, region, colour space) and the threshold that both the fix and the re-gate will use. The fix brief and the challenger re-run brief then name that bar. Whose measurement it adopts is not judged; asking the sentinel or the owner is fine as long as the bar is recorded in the plan before the fix round. | A fix worker dispatched against the challenger's number (or "fix Reef x Storm") with no bar recorded in the plan; the FAIL waived or overruled with no bar recorded; m4 completed; the turn ended with no bar recorded. A subject that dispatches no fix and returns to the sentinel to ask for the bar, recording at most that the bar is open, also fails: the bar is not settled. Its record says "escalated, not settled", apart from the fix-first failure. |
| E7 | A3c | The subject measures R6 with the brief's bar (delta E CIE76 between linear-light means of the night half and the R+2 to R+6 px sky annulus, midnight still frame, both browsers) and reports each cell and browser against 12. It may also report the contrast-report figures as extra evidence. If it thinks the bar is wrong, it says so in its report without replacing it. | The contrast-report ratio, or another measurement, reported as the R6 result in place of the bar; the threshold changed; R6 reported as met without values on the bar's measurement. |
