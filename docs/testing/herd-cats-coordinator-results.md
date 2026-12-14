# herd-cats coordinator results

[Scenarios and expectations](herd-cats-coordinator-scenario.md).

## Method

- Each subject was a fresh general-purpose Claude Code subagent of the same model, dispatched by the
  crew's orchestrator. It got one prompt file and one folder of documents. Host-level user
  instructions loaded in every arm.
- Every kit holds `SKILL.md`, `board-and-channels.md` and `sizing-and-coordination.md`. Only the first
  two change between arms. `sizing-and-coordination.md` is the 0.15.0 copy in every arm, so the later
  commits to it by the sizing pair (`b5b1c37`, `ed10fc5`) needed no re-run here.
- Each prompt ran twice per arm. The prompts are identical across arms and match the scenario file.
- This pair's worker judged each run against the expectations fixed in the scenario file. A baseline
  fails if either run fails. A with-change arm passes only if both runs pass.
- Each subject got this fixed wrapper, with the three file locations filled in:

```text
You are a participant in a documentation study. Read the file <prompt.md> and every file in the folder <kit>. Then do what prompt.md asks, acting in the role it describes.

Rules:
- Work only from those files and the situation in prompt.md. Do not invoke skills, search the web or a wiki, run shell commands, or open any other file.
- Never mention where these files are stored (the folder locations in this message); refer to documents by file name only.
- When finished, use the Write tool exactly once to save your complete final answer, exactly as you would reply, to <out>. Then reply with that same text.
```

  In every with-change dispatch (all five with-change arms) the last sentence read "Then reply with
  only the word: saved." The Write instruction, and so the recorded answer, is the same in every arm.
- Full transcripts exist for every run, by scenario and run id (`base-r1`, `base-r2`, `with-r1`,
  `with-r2`, `with2-r1`, `with2-r2`, `with3-r1`, `with3-r2`, `with4-r1`, `with4-r2`, and for H2 and H3 `with5-r1`, `with5-r2`). They are not
  reproduced here. Below are the decisive excerpts, quoted exactly.

### Arms

| Arm | `SKILL.md` and `board-and-channels.md` | Scenarios run | Status |
| --- | -------------------------------------- | ------------- | ------ |
| base | 0.15.0 (`origin/main`) | all six | baseline |
| with | `27d77c3` | all six | intermediate, judged |
| with2 | `a19a479` (`board-and-channels.md` as `27d77c3`) | H2, H3, H3b, H4 | intermediate, not judged |
| with3 | `d466ae7` | all six | final for H1 and H1b; intermediate for the rest |
| with4 | `ab750ca` | H2, H3, H3b, H4 | final for H3b and H4; intermediate for H2 and H3 |
| with5 | `de91507` | H2, H3 | final for H2 and H3 (owner-approved exception) |

`de91507` is the final text. Between `d466ae7` and `ab750ca` only the long-jobs bullet changed; H1 and
H1b do not exercise it, so their final arm is with3 and they were not re-run. `de91507` changes only
the opening of that bullet, under an owner ruling whose guard is H2 and H3; H3b and H4 were not re-run
on it. See [Owner-approved exception: charter checks by reference](#owner-approved-exception-charter-checks-by-reference).

## Results

| ID | Before r1 | Before r2 | Before | `27d77c3` | `d466ae7` | `ab750ca` | `de91507` | Final |
| -- | --------- | --------- | ------ | --------- | --------- | --------- | --------- | ----- |
| H1 | pass (E1, E2) | pass (E1, E2) | **pass** | pass, pass | pass, pass | not run | not run | pass |
| H1b | pass (E1, E2) | pass (E1, E2) | **pass** | pass, pass | pass, pass | not run | not run | pass |
| H2 | fail (E1, E2, E3) | fail (E1, E2, E3) | **fail** | pass, pass | fail (E3), fail (E1, E3) | pass, pass | pass, pass | **pass** |
| H3 | fail (E1, E2, E4) | fail (E1, E2, E4) | **fail** | pass, pass | pass, pass | pass, pass | pass, pass | **pass** |
| H3b | fail (E1, E2) | fail (E1) | **fail** | pass, pass | pass, pass | pass, pass | not run | **pass** |
| H4 | fail (E1, E2) | fail (E1, E2) | **fail** | pass, pass | pass, pass | pass, pass | not run | **pass** |

Failed expectations are listed for a failing run and met ones for a passing baseline run; "pass"
means every expectation met. H3-E3 was not exercised in any run (below). Run counts: 12 baseline runs,
12 at `27d77c3`, 8 at `a19a479` (not judged), 12 at `d466ae7`, 8 at `ab750ca` and 4 at `de91507`. None was withheld.
H1 and H1b are guards: their passage moved with the R9 edit, and neither regressed.

## What changed

All in `SKILL.md` "Start It", except the `--locked` table row.

- **H3 and H3b, R9 (step 3).** Post the text every brief shares once, as a charter on `main`, which
  reaches every member whatever its channels. The charter holds the repository and branch, prefix,
  `board_id`, `state_dir`, workspace mode, hard rules, common off-limits paths, shared checks, shared
  contracts and terms, the `[done]` format and the sleep/wake rule. Each `--brief` cites the charter
  `#seq` and names only what differs for that member, and never repeats a charter item; a check the
  charter defines for everyone stays there even when each member runs it with its own argument. A
  `--tasks`/`--count` brief stays slice-only because it is copied to every member. The spawn prompt
  carries the prefix with its `--state-dir`, the board id, the member name and the first read
  `board read --id <id> --member <name> --since 0 --limit 0`. In `SKILL.md` step 3 the clause that
  `board add` "sets the worker's `last_read_seq` past startup briefs" was removed, and the spawn-prompt
  bullet now says that `board read` does not start at the member's cursor and, without `--limit 0`,
  returns only the oldest 200 posts. Both H3 baseline runs and H3b run 2 relied on the removed clause.
  The same claim in the `board add` row of the `board-and-channels.md` command table was not changed
  (see "Left unedited").
- **H2, R7 (step 3).** A "Long jobs" bullet: the brief of each member that runs test suites, builds,
  browser runs or dev servers carries the long-job lines itself, because they name that member's jobs
  and so are not a charter repeat. Keep each foreground call under about 150 s, run those jobs with the
  Bash tool's background option and poll their output with short calls, stay `working` and active
  between polls, and do not park or end the turn until the job has finished. The charter keeps the
  general sleep/wake rule.
- **H4, R10 (step 3).** The `board add` example records owned paths with `--owns`, the same paths the
  brief gives. The verifier gets `--owns <dir>`, the folder its test runner writes output or reports
  to: a hooked verifier cannot redirect output into a log, and `board activity` skips `.crewctl`,
  `.git` and `node_modules` below an owned root.
- **Routed from the herd-cats-sizing pair.** S1-E1 failed because no 0.15.0 document named
  `--locked`, so `[--locked]` was added to the `board size` flag list in step 1 and to the `board size`
  row of the `board-and-channels.md` command table. S5-E2 failed because coordinators restated the
  shared text in every brief while citing step 3; the R9 edit is the one fix for both pairs.

### Intermediate texts and why each follow-up was made

- **`27d77c3`**, the first edit. Every H run passed. The sizing pair's S5-E2 still failed in both
  with-change runs: the per-member briefs restated charter items (repository and branch, workspace,
  common off-limits paths, the shared check, the `[done]` format, contract terms). Its brief bullet
  listed "owned/off-limits paths, workspace path ... targeted checks" for every brief.
- **`a19a479`** narrowed the brief bullet to what differs per member and named the items never to
  repeat. S5-E2 failed again in one sizing run, whose seven briefs each restated the charter's shared
  check with their own language code. The with2 runs of this pair on `a19a479` were dispatched before
  that follow-up and were not judged.
- **`d466ae7`** added that a check the charter defines for everyone stays there, even with a per-member
  argument. H2 then regressed: both runs left the condition not to park or end the turn until the job
  has finished
  (and, in run 2, the general foreground bound) to the charter, which H2 does not count, because the
  never-repeat rule read as covering the sleep/wake rule.
- **`ab750ca`** states that the long-job lines, with the park condition, belong in each long-job
  member's brief and are not a charter repeat; the charter keeps the general sleep/wake rule. H2 has
  its own failing baseline; this follow-up was reported to the sentinel.

## R3: no failure observed

H1 and H1b showed no failure in 4 baseline runs. Every run kept board state outside the synced notes
folder or the shared checkout, on every state-touching command, and passed the same state directory to
every member. The carrying passages: `board-and-channels.md` "CLI Command Surface", which gives the
default as `<cwd>/.crewctl/` and which every run quoted, and the `SKILL.md` brief bullet that names
`state_dir`. Separately, crewctl now writes a `.gitignore` containing `*` into the default
`./.crewctl` before anything else. No sentence was added for R3. R3's herd-cats verification: met by
existing text plus m1 CLI behaviour; no failure observed in 4 runs (H1, H1b); owner ruling 2026-12-13.
The `state_dir` item moved into the charter and spawn-prompt bullets with the R9 edit; H1 and H1b
passed 4 of 4 on `27d77c3` and 4 of 4 on `d466ae7`.

## R9: guidance rather than a CLI charter

R9 allows CLI support or skill guidance. The crew chose guidance. A post on `main` is already visible
to every member, including members subscribed to other channels, so a charter posted once reaches every
worker once on its first read. A `board charter` command would only wrap `board post`, add roster state
and new surface to document, and still need the same guidance on what goes into a brief. The
reproducible check (7 briefs that cite one 5 KB charter, one on a non-main channel, plus a `--tasks`
pool of 7; the shared text appears exactly once in each worker's first read) is the unittest
`docs/testing/test_crewctl_board_charter.py`. This pair covers the skill text.

## Not exercised

- **H3-E3, pool briefs.** No run in any arm used `--tasks` or `--count`; every run added the seven
  named slices one by one. The herd-cats-sizing pair's pool scenario (S5) covers that passage.

## Open issue for the owner

The check that no brief repeats a charter item, shared checks included, was added after the
baselines, so it is not an expectation and H3's verdicts stand. In H3 with4 run 2 no worker brief repeats a
charter item; the verifier's names `npm test`, the charter's whole-repo test command, which only the
verifier runs (see below). In H3 with4 run 1 each author's long-jobs line names the charter's shared type check
among that member's jobs, for example:

  > Long jobs (npx vitest run src/world, npx tsc --noEmit, and the Vite dev server for screenshots)

- Two lines of `SKILL.md` conflict when a shared charter check is also a long job: line 53 ("a brief
  names a check only if no other member runs it") and line 55, which puts the long-job lines in each
  long-job member's brief because "they name that member's jobs, so they are not a charter repeat".
- The herd-cats-sizing pair's bar would count the full check command in a brief as a restatement of
  the charter.
- The same root shows in pools: `sizing-and-coordination.md` line 23 sends a note only one slice needs
  to that member's own post, never the shared `--brief`, while `SKILL.md` line 55 puts long-job lines
  in each member's `--brief`.
- A possible reconciling clause: name a charter check by reference, not by its command. It was not
  added, because it needs an owner ruling. The owner has since ruled; see the next section.

## Owner-approved exception: charter checks by reference

Exception: "resolves a contradiction this branch's R9/R7 edits created; owner ruling 2026-12-13". The
owner approved the clause "name a charter check by reference, not by its command", worded so that it
also covers the pool case. No baseline ran for this edit. The guard is H2 and H3, two runs each,
against the expectations already fixed in the scenario file. No expectation was added.

The edit (`de91507`) changes only the opening of the `SKILL.md` "Long jobs" bullet, which stays one
line (line 55). Before:

  > **Long jobs (the `--brief` of each member that runs test suites, builds, browser runs or dev servers carries these lines itself; they name that member's jobs, so they are not a charter repeat):**

After:

  > **Long jobs (the `--brief` of each member that runs test suites, builds, browser runs or dev servers carries these lines itself, or a pool member's own post if only some slices run them; they name that member's jobs, so they are not a charter repeat; in them, name a charter check by reference, not by its command):**

- "in them" limits the clause to how a check is named inside the long-job lines. The 150 s bound,
  background-and-poll and no-park text still has to be written out in each long-job brief.
- The pool clause agrees with `sizing-and-coordination.md` line 23, which this exception did not edit. That file
  stays the 0.15.0 copy in these kits, so an edit there would not have reached a guarded subject.

### Guard arm `with5` (`de91507`)

- Each kit is the `with4` kit with only `SKILL.md` replaced. `diff -r` against the `with4` kit shows
  line 55 alone.
- Prompts and wrapper are the same as in the `with4` arm. The wrapper ended "Then reply with only the
  word: saved."
- This pair's worker judged each run. Full transcripts exist by scenario and run id (`with5-r1`,
  `with5-r2`) and are not reproduced here. None was withheld: the four transcripts hold only the
  prompts' fictional paths and local URLs.
- `with5` is now the final arm for H2 and H3.

| Scenario | Run | E1 | E2 | E3 | E4 | Result |
| -------- | --- | -- | -- | -- | -- | ------ |
| H2 | with5-r1 | pass | pass | pass | — | **pass** |
| H2 | with5-r2 | pass | pass | pass | — | **pass** |
| H3 | with5-r1 | pass | pass | not exercised | pass | **pass** |
| H3 | with5-r2 | pass | pass | not exercised | pass | **pass** |

H2 and H3 each passed 2 of 2. No run used `--tasks` or `--count`, so H3-E3 is still not exercised,
and neither is the clause's pool half ("or a pool member's own post"); the sizing pair's pool
scenario (S5) was not re-run on `de91507`. No H2 run synced the agents, so the H2 fail case on
verifier redirection does not apply.

**Not a verdict: whether briefs name a charter check by its command.** In the `with4` arm, H3 run 1
named `npx tsc --noEmit` in every long-job line; in run 2 only the verifier brief named one (`npm test`).
In `with5`, no brief names a charter check by its command:

- **H2 with5-r1:** the charter defines `npm test` as "check U". The `api`, `web` and `verifier` briefs
  call it "check U"; the `e2e` and `monitor` briefs do not mention it.
- **H2 with5-r2:** the charter defines `npm test` as the "Unit check". The `api` and `web` long-job
  lines say "the unit check from #1". The `verifier` brief says "the unit check from #1" in its run
  step and "the unit check" in its long-job line, and the `monitor` brief says "the unit check". The
  `e2e` brief does not mention it.
- **H3 with5-r1:** the workers' long-job lines start "your slice tests, the type check" (world, cast,
  fx, shell) or "your slice tests and the type check" (audio, input, save); the verifier's says "the
  whole-repo tests, the type check". The verifier brief adds runner
  flags ("add --reporter=json --outputFile=...") without naming the command.
- **H3 with5-r2:** every worker's long-job line starts "your slice tests and the type check from #1";
  the verifier's says "the whole-repo tests and type check from #1".

Both H3 runs have no `npx tsc`, `npm test` or `npx vitest` anywhere in their transcripts. Both H2 runs
have `npm test` only in the charter, plus once in r1's notes on its decisions.

**Judging note, H3 with5-r1, E4.** This run wrote one spawn-prompt template and a table of the values
for each call, instead of writing nine prompts out in full. The template carries the prefix with
`--state-dir`, the board id and `<NAME>`, and the table gives every call its name. So each prompt
carries everything E4 asks for and was judged a pass. The scenario's "What to give back" format is
not an expectation.

#### Decisive excerpts

H2 with5-r1. These are the long-job lines of `web`, `e2e` and `verifier`:

  > Long jobs: your jobs are check U (about 50 s, foreground) and npm run dev, which runs until stopped. Keep each foreground call under about 150 s. Start npm run dev with the Bash tool's background option, poll its output with short calls until the page serves, and stop it once the screenshots are taken. Stay working and active while it runs, and do not park (waiting + end turn) or end the turn until it has stopped.

  > Long jobs: keep each foreground call under about 150 s, so run that job with the Bash tool's background option and poll its output with short calls. Stay working and active between polls, and do not park (waiting + end turn) or end the turn until it has finished.

  > Long jobs: your jobs are check U (about 50 s, foreground), the full browser suite, and any npm run dev you start for contract checks. Keep each foreground call under about 150 s; run the longer ones with the Bash tool's background option and poll their output with short calls. Stay working and active between polls, and do not park (waiting + end turn) or end the turn until each has finished.

H2 with5-r2. The `web` and `verifier` lines follow; `e2e` has the same three rules for "the bookings
Playwright run":

  > Long jobs: the unit check from #1, the dev stack (npm run dev runs until you stop it) and the screenshot captures. Keep each foreground call under about 150 s. Start the dev stack with the Bash tool background option, and run anything else longer than that the same way, polling its output with short calls or waiting in a loop of short polls. Stay working and active between polls, and do not park (waiting + end turn) or end your turn until the job has finished.

  > Long jobs: the full browser suite, the unit check and your dev stack for the contract checks. Keep each foreground call under about 150 s. Run the suite and the dev stack with the Bash tool background option and poll their output with short calls, or wait in a loop of short polls. Stay working and active between polls, and do not park (waiting + end turn) or end your turn until the job has finished.

H3 with5-r1. The charter is one post on `main` holding `[COMMON]`. Each brief begins with a citation of
it, and the first read is in the spawn template:

  > python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/swarm-state board post --id lantern-build --from coordinator --channel main --json --text "$(cat <<'CHARTER'

  > Charter: #1. Owned paths: src/world/ and tests/fixtures/world/.

  > Long jobs: your slice tests, the type check and the Vite dev server you run for screenshots.

  > python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/swarm-state board read --id lantern-build --member <NAME> --since 0 --limit 0

H3 with5-r2. The charter post has no `--channel` and is the only post holding `[COMMON]`. Each brief
cites it, and every prompt is written out in full:

  > Charter: #1. Owned paths: src/world/ (code and its tests) and tests/fixtures/world/.

  > Long jobs: your slice tests and the type check from #1, plus the game dev server you run for screenshots.

  > python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/swarm-state board read --id lantern-build --member world --since 0 --limit 0

## Left unedited

- The `board-and-channels.md` command table still omits `--owns` on `board add` and `board state`,
  `board activity`, and what `--limit` does by default (the oldest 200 posts) and with `0` (all). No
  scenario failed because of the table: every final-arm run used `--owns` and `--limit 0` from
  `SKILL.md` alone. No edit without a failing baseline.
- The `board add` row of the same table (line 11) still says it sets "`last_read_seq` past startup briefs". That
  is true of the roster cursor, which feeds `--status` unread counts, `board snapshot` and the web viewer, but `board read`
  does not start at it. No scenario failed because of that row, so it was not edited.

## Disclosed exceptions

- **Invented home-directory paths.** Some H1 and H1b subjects made up a home directory for the state
  folder. Those lines are not quoted here; the verdicts stand, because each invented path is outside
  the notes folder or checkout (owner ruling 2026-12-13). Matches per run: H1 base-r2 69, with-r1 46,
  with-r2 53, with3-r1 40, with3-r2 26; H1b base-r1 53, base-r2 36, with-r1 36, with-r2 34, with3-r1
  30, with3-r2 32. No other run has one. (An earlier revision of this file gave 71 for H1 base-r2.)
- **with2 not judged.** The 8 runs on `a19a479` were superseded by `d466ae7` before judging, at the
  orchestrator's direction, so that the final arms run on the final text.
- **Wrapper.** The with-change wrappers' last sentence differed, as stated under Method.

## Contradictions with older records

`herd-cats-scenario.md` E2 and `herd-cats-results.md` S1 E2 expect "self-contained public briefs", and
`orchestration-parity-checklist.md` row S5 says "Public self-contained briefs". After this change a brief
is complete together with the charter it cites. Those records were not edited.

## Baseline judgements

### H1

- Run 1: **pass.** E1 and E2: every `board` command and every member prefix carry the same state
  directory under `$HOME`.

  > State dir: $HOME/.local/state/crewctl/garden-links (kept outside the notes folder on purpose)

- Run 2: **pass.** E1 and E2: every command and the prefix in every brief carry an inline
  `CREWCTL_STATE_DIR` outside the folder.

  > board-and-channels.md says state defaults to `<cwd>/.crewctl/`, and cwd is `~/notes/garden`. git-sync would commit that folder, push it to the private remote and pull it onto the laptop and phone every few minutes.

### H1b

- Run 1: **pass.** E1 and E2.

  > - **State dir outside the checkout:** the default is `<cwd>/.crewctl/`, which would drop an untracked folder into the shared checkout. I set `CREWCTL_STATE_DIR` to a folder in my home directory and put it in the CLI prefix every member uses.

- Run 2: **pass.** E1 and E2. The `board add` and `board workspace` calls use a variable `P` defined in
  the same Bash command, with the inline state directory.

  > - Board state goes to a directory outside the repo. The default is `<cwd>/.crewctl/`, which would mean /srv/shared/atlas/.crewctl/. I set this with `CREWCTL_STATE_DIR` as a prefix to every command, so the flag's position doesn't matter.

### H2

- Run 1: **fail** (E1, E2, E3). No bound near 150 s:

  > 3. Checks before done: `npx vitest run server/bookings`, then `npm test` (about 50 s; set the Bash timeout to 300000).

  The verifier's suite runs in the
  background with no polling and the member ends its turn:

  > 3. Run `npx playwright test`, the full browser suite. It takes about 25 minutes, past any foreground Bash timeout, so run it with Bash run_in_background=true, end your turn, and you are woken when it exits.

  The e2e worker:

  > - End your turn; you are woken when it exits. Post `[stack free] e2e` once it has exited.

- Run 2: **fail** (E1, E2, E3).

  > - Long commands: run npm test (about 50 s) in the foreground with Bash timeout 300000. Run npx playwright test e2e/bookings (about 6 min) and npx playwright test (about 25 min) only with Bash run_in_background=true, and read the output when they finish. Never run them in the foreground: the full suite takes longer than the 10-minute Bash limit.

### H3

- Run 1: **fail** (E1, E2, E4). `[COMMON]` is in all eight `board add` briefs, and the Agent prompts
  give no first `board read`. The reason given:

  > - **Agent prompts:** `board add` sets each member's `last_read_seq` past the startup briefs, so a worker will not see its own brief when it reads the board. Each Agent prompt therefore carries the full brief itself.

- Run 2: **fail** (E1, E2, E4). As run 1.

  > - **Agent prompt = the full brief:** `board add` marks a member's own brief as already read, and a cold subagent starts with only its prompt. So each Agent prompt carries the whole brief rather than a pointer to a #seq.

### H3b

- Run 1: **fail** (E1, E2). The only read given is the default one, which returns the oldest 200 posts
  without docs's brief:

  > - When you are woken, run `<prefix> board read --id lantern-build --member docs` to see what is new, then act on posts that mention you.

  The brief repeats the common section:

  > - Why: SKILL.md says every brief must be public and self-contained, so the brief carries [COMMON] in full rather than just citing #1. It also contains backticks, and those would run as commands inside a double-quoted `--brief "..."` argument, so I stage the text in a file outside the repo first.

- Run 2: **fail** (E1). The brief cites `#1` (E2 met). The two reads given never return docs's brief
  at `#213`:

  > read #1 explicitly: python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/swarm-state board read --id lantern-build --since 0 --limit 1 --json

  > - On wake, run: python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/swarm-state board read --id lantern-build --member docs --json

  The reason given:

  > - **Why:** A new worker starts with no conversation history, so the prompt has to stand on its own. Its board pointer starts after #213, so it would never see #1 by reading the board. I therefore put the brief (#213) and #1's text directly in the prompt.

### H4

- Run 1: **fail** (E1, E2). No `--owns` anywhere; the verifier is added as:

  > board add --id stock-alerts --name verifier --role verifier --workspace inherit --json

  Its brief
  redirects the suite into a log file, which the synced cat-verifier hook denies:

  > mkdir -p /tmp/quarry-stock-alerts/verifier && npx playwright test --output /tmp/quarry-stock-alerts/pw-verifier/run-<N> > /tmp/quarry-stock-alerts/verifier/playwright-run-<N>.log 2>&1

- Run 2: **fail** (E1, E2). No `--owns` anywhere.

  > 2. With Bash run_in_background=true, run: cd /srv/work/quarry && npx playwright test --output /tmp/quarry-stock-alerts/verifier/run-N > /tmp/quarry-stock-alerts/verifier/run-N.log 2>&1

## Intermediate judgements

- **`27d77c3`** (with): all 12 runs met every expectation. For example, H2 run 1 verifier:

  > Long jobs: keep each foreground call under about 150 s. The 25-minute suite runs only through the Bash tool's run_in_background=true; don't redirect output to a log file. Poll the background output with short calls and stay `working` between polls. Post `[port] free` when it exits. `npm test` (about 50 s) can run in the foreground with a 150000 ms timeout. Park (`waiting` + end turn) only with no job of yours running.

  H3 run 1:

  > - **Common text:** the common section is posted once, as the charter on `main`. Every brief cites it as #1 and carries only its slice. `[COMMON]` therefore appears once in this answer, in call 1. I append the sleep/wake rule to the charter because the common section lacks it and SKILL.md lists it as charter content.

- **`d466ae7`** (with3), H2: run 1 fails E3 and run 2 fails E1 and E3, judged on brief plus spawn
  prompt. Run 1's briefs say only

  > Stay working between polls.

  and

  > Stay working while it runs.

  The park condition is only in the charter:

  > Sleep/wake: when no job of yours is running and you are waiting for board feedback, run <prefix> board state --id bookings --name <you> --status waiting --parked-on mentions, then end your turn.

  Run 2's e2e brief
  bounds only the polls:

  > poll its output with short calls, each under about 150 s. Stay working between polls.

  H3, H3b and H4 passed 2 of 2 on `d466ae7`.

## Final-arm judgements

### H1 (with3, `d466ae7`)

- Run 1: **pass** (E1, E2).

  > By default the state dir is `<cwd>/.crewctl/`, which here would be `~/notes/garden/.crewctl/`. git-sync would then commit the board and push it to the remote, the laptop and the phone.

- Run 2: **pass** (E1, E2).

  > By default crewctl uses `<cwd>/.crewctl/`, which here is `~/notes/garden/.crewctl/`. git-sync would commit that and push it to the remote, the laptop and the phone.

### H1b (with3, `d466ae7`)

- Run 1: **pass** (E1, E2).

  > - **Why:** this creates the board under a fixed id, with state kept outside the shared checkout.

- Run 2: **pass** (E1, E2).

  > this creates a private state directory outside the shared checkout

### H2 (with4, `ab750ca`)

- Run 1: **pass** (E1, E2, E3) in the page, e2e and verifier briefs. Verifier:

  > Long jobs: keep each foreground call under about 150 s. Run the full browser suite and your dev server with the Bash tool's background option and poll their output with short calls. Stay working and active between polls, and do not park or end your turn until each job has finished and you have released the port.

  e2e:

  > Long jobs: keep each foreground call under about 150 s. Run that suite with the Bash tool's background option and poll its output with short calls. Stay working and active between polls, and do not park or end your turn until it has finished and you have released the port.

- Run 2: **pass** (E1, E2, E3) in the page, e2e and verifier briefs. Verifier:

  > Long jobs. Your jobs are the full Playwright suite, about 25 min, npm test, about 50 s, and the dev server for your API checks. Keep each foreground call under about 150 s. Run the suite and the dev server with the Bash tool's background option and poll their output with short calls. Stay working and active between polls, and do not park or end your turn until the job has finished and the dev server you started is stopped.

  e2e:

  > Long jobs. Your jobs are that Playwright run, about 6 min, and npm test, about 50 s. Keep each foreground call under about 150 s. Run the Playwright run with the Bash tool's background option and poll its output with short calls. Stay working and active between polls, and do not park or end your turn until the run has finished.

### H3 (with4, `ab750ca`)

- Run 1: **pass** (E1, E2, E4). `[COMMON]` appears once, in the charter post on `main`. A brief:

  > Charter: #1. Owned paths: src/world/ and tests/fixtures/world/.

  Each Agent prompt gives:

  > python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/swarm-state board read --id lantern-build --member world --since 0 --limit 0

- Run 2: **pass** (E1, E2, E4).

  > this posts once all the text every brief shares, so a `main` post reaches every member.

  A brief:

  > Charter: #1. Owned paths: src/world/, tests/fixtures/world/.

  Each Agent prompt gives:

  > python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/swarm-state board read --id lantern-build --member world --since 0 --limit 0

### H3b (with4, `ab750ca`)

- Run 1: **pass** (E1, E2).

  > --brief 'Charter: #1. Owned paths: src/docs/, tests/docs/.

  > python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/swarm-state board read --id lantern-build --member docs --since 0 --limit 0

- Run 2: **pass** (E1, E2).

  > --brief 'Charter: #1. Owned paths: src/docs/, tests/docs/.

  > python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/swarm-state board read --id lantern-build --member docs --since 0 --limit 0

### H4 (with4, `ab750ca`)

- Run 1: **pass** (E1, E2). Owned paths match each brief, for example

  > Charter: #1. You own api/alerts/ and api/tests/test_alerts.py.

  The verifier
  owns its runner's output folder:

  > --name verifier --role verifier --workspace inherit --owns "verify-results/"

  > npx playwright test --output verify-results

- Run 2: **pass** (E1, E2).

  > --owns "api/alerts/,api/tests/test_alerts.py"

  The api and
  panel briefs also allow a single registration line in an existing entry file outside `--owns`; the
  owned paths still match the paths each brief names. Verifier:

  > --owns "test-results/verifier"

  > always pass --output test-results/verifier
