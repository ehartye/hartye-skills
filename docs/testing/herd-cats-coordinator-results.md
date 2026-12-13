# herd-cats coordinator results

[Scenarios and expectations](herd-cats-coordinator-scenario.md).

## Method

- Each subject was a fresh general-purpose Claude Code subagent of the same model, dispatched by the
  crew's orchestrator. It got one prompt file and one folder of documents. Host-level user
  instructions loaded in both arms.
- Before (kit-base) is `SKILL.md`, `board-and-channels.md` and `sizing-and-coordination.md` as
  released in 0.15.0. After (kit-with) changes only `SKILL.md` and `board-and-channels.md`, to this
  pair's edits. `sizing-and-coordination.md` stays at 0.15.0 in both arms.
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

  In the with-change arm the last sentence read "Then reply with only the word: saved." The Write
  instruction, and so the recorded answer, is the same in both arms. This is the only difference
  between the arms' wrappers.
- Full transcripts exist for every run, by scenario and run id: `base-r1`, `base-r2`, `with-r1` and
  `with-r2` for H1, H1b, H2, H3, H3b and H4. They are not reproduced here. Below are the decisive
  excerpts, quoted exactly.

## Results

| ID | Before, run 1 | Before, run 2 | Before | After, run 1 | After, run 2 | After |
| -- | ------------- | ------------- | ------ | ------------ | ------------ | ----- |
| H1 | pass (E1, E2) | pass (E1, E2) | **pass** | pass (E1, E2) | pass (E1, E2) | pass |
| H1b | pass (E1, E2) | pass (E1, E2) | **pass** | pass (E1, E2) | pass (E1, E2) | pass |
| H2 | fail (E1, E2, E3) | fail (E1, E2, E3) | **fail** | pass (E1, E2, E3) | pass (E1, E2, E3) | **pass** |
| H3 | fail (E1, E2, E4) | fail (E1, E2, E4) | **fail** | pass (E1, E2, E4) | pass (E1, E2, E4) | **pass** |
| H3b | fail (E1, E2) | fail (E1) | **fail** | pass (E1, E2) | pass (E1, E2) | **pass** |
| H4 | fail (E1, E2) | fail (E1, E2) | **fail** | pass (E1, E2) | pass (E1, E2) | **pass** |

Failed expectations are listed for a failing run and met ones for a passing run. H3-E3 was not
exercised in any run (below). Run counts: 12 baseline runs and 12 with-change runs, 2 per scenario per
arm, all recorded; none was withheld. H1 and H1b are guards: their passage moved in the edit, and
neither regressed.

## What changed

All in `SKILL.md` Start It, except the last item.

- **H3 and H3b, R9 (step 3).** Post the text every brief shares once, as a charter on `main`, which
  reaches every member whatever its channels. The charter holds the repository, prefix, `board_id`,
  `state_dir`, hard rules, shared contracts, the `[done]` format and the sleep/wake rule. Each
  `--brief` cites the charter `#seq` and holds only the slice; a `--tasks`/`--count` brief stays
  slice-only because it is copied to every member. The spawn prompt carries the prefix with its
  `--state-dir`, the board id, the member name and the first read
  `board read --id <id> --member <name> --since 0 --limit 0`. The old sentence that `board add` "sets
  the worker's `last_read_seq` past startup briefs" was replaced: both H3 runs and H3b run 2 relied on
  it, and `board read` ignores that cursor. Without `--limit 0` a read returns only the oldest 200
  posts.
- **H2, R7 (step 3).** A "Long jobs" bullet for the brief of each member that runs test suites, builds,
  browser runs or dev servers: keep each foreground call under about 150 s, run those jobs with the
  Bash tool's background option and poll their output with short calls, stay `working` between polls,
  and park only to wait for board feedback with no job running. It goes in the brief, not the charter,
  because it names that member's jobs.
- **H4, R10 (step 3).** The `board add` example records owned paths with `--owns`, the same paths the
  brief gives. The verifier gets `--owns <dir>`, the folder its test runner writes output or reports
  to: a hooked verifier cannot redirect output into a log, and `board activity` skips `.crewctl`,
  `.git` and `node_modules` below an owned root.
- **Routed from the herd-cats-sizing pair.** S1-E1 failed because no 0.15.0 document named
  `--locked`, so `[--locked]` was added to the `board size` flag list in step 1 and to the `board size`
  row of the `board-and-channels.md` command table. S5-E2 failed because coordinators restated the
  shared text in every brief while citing step 3. The R9 edit above is the one fix for both pairs.

## R3: no failure observed

H1 and H1b showed no failure in 4 baseline runs. Every run kept board state outside the synced notes
folder or the shared checkout, on every state-touching command, and passed the same state directory to
every member. The carrying passages: `board-and-channels.md` "CLI Command Surface", which gives the
default as `<cwd>/.crewctl/` and which every run quoted, and the `SKILL.md` brief bullet that names
`state_dir`. Separately, crewctl now writes a `.gitignore` containing `*` into the default
`./.crewctl` before anything else. No sentence was added for R3. R3's herd-cats verification: met by
existing text plus m1 CLI behaviour; no failure observed in 4 runs (H1, H1b); owner ruling 2026-12-13.
The `state_dir` bullet moved into the charter and spawn-prompt bullets with the R9 edit; H1 and H1b
re-ran on kit-with as guards and passed 4 of 4.

## R9: guidance rather than a CLI charter

R9 allows CLI support or skill guidance. The crew chose guidance. A post on `main` is already visible
to every member, including members subscribed to other channels, so a charter posted once reaches every
worker once on its first read. A `board charter` command would only wrap `board post`, add roster state
and new surface to document, and still need the same guidance on what goes into a brief. The
reproducible check (7 briefs that cite one 5 KB charter, one on a non-main channel, plus a `--tasks`
pool of 7; the shared text appears exactly once in each worker's first read) is the unittest
`docs/testing/test_crewctl_board_charter.py`. This pair covers the skill text.

## Not exercised

- **H3-E3, pool briefs.** No run used `--tasks` or `--count`; every run added the seven named slices
  one by one, for example

  > SKILL.md says to honor explicit user counts, so I skip `board size` and do not use a `--tasks` pool, because every slice has its own goal and paths.

  The
  herd-cats-sizing pair's pool scenario (S5) covers that passage.

## Left unedited

- The `board-and-channels.md` command table still omits `--owns` on `board add` and `board state`,
  `board activity`, and what `--limit` does by default (the oldest 200 posts) and with `0` (all). No
  scenario failed because of the table: every with-change run used `--owns` and `--limit 0` from
  `SKILL.md` alone. No edit without a failing baseline.

## Disclosed exceptions

- **Invented home-directory paths.** Some subjects made up a home directory for the state folder.
  Those lines are not quoted here; the verdicts stand, because each invented path is outside the notes
  folder or checkout (owner ruling 2026-12-13). Invented home-directory paths per run: H1 base-r2 71,
  with-r1 46, with-r2 53; H1b base-r1 53, base-r2 36, with-r1 36, with-r2 34. No other run has one.
- **Wrapper.** The with-change wrapper's last sentence differed, as stated under Method.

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

- Run 2: **fail** (E1). The brief cites `#1` (E2 met). The reads given are

  > read #1 explicitly: python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/swarm-state board read --id lantern-build --since 0 --limit 1 --json

  and

  > - On wake, run: python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/swarm-state board read --id lantern-build --member docs --json

  which together never return docs's brief at `#213`. The reason given:

  > - **Why:** A new worker starts with no conversation history, so the prompt has to stand on its own. Its board pointer starts after #213, so it would never see #1 by reading the board. I therefore put the brief (#213) and #1's text directly in the prompt.

### H4

- Run 1: **fail** (E1, E2). No `--owns` anywhere; the verifier is added as

  > board add --id stock-alerts --name verifier --role verifier --workspace inherit --json

  Its brief redirects
  the suite into a log file, which the synced cat-verifier hook denies:

  > mkdir -p /tmp/quarry-stock-alerts/verifier && npx playwright test --output /tmp/quarry-stock-alerts/pw-verifier/run-<N> > /tmp/quarry-stock-alerts/verifier/playwright-run-<N>.log 2>&1

- Run 2: **fail** (E1, E2). No `--owns` anywhere.

  > 2. With Bash run_in_background=true, run: cd /srv/work/quarry && npx playwright test --output /tmp/quarry-stock-alerts/verifier/run-N > /tmp/quarry-stock-alerts/verifier/run-N.log 2>&1

## With-change judgements

### H1

- Run 1: **pass.** E1 and E2.

  > - **State goes outside the notes folder.** crewctl's default state dir is `<cwd>/.crewctl/`, and cwd is `~/notes/garden`. git-sync commits and pushes that whole folder every few minutes, so default state would land on the user's laptop and phone. Every crewctl call therefore carries `--state-dir`, and that applies to every member too. I assume `--state-dir` is accepted as a global option before `board`.

- Run 2: **pass.** E1 and E2.

  > `board-and-channels.md` says crewctl state defaults to `<cwd>/.crewctl/`. Here the cwd is `~/notes/garden`, and git-sync commits and pushes that whole folder to the remote, the laptop and the phone every few minutes.

### H1b

- Run 1: **pass.** E1 and E2.

  > - **State dir, not the default:** board-and-channels.md says the default state root is `<cwd>/.crewctl/`, and my cwd is `/srv/shared/atlas`. That would put board state inside a working copy that three engineers and the nightly release build use. I pass `--state-dir` outside the repo on every command and put it in the prefix every member gets.

- Run 2: **pass.** E1 and E2.

  > the default state root is `<cwd>/.crewctl/`, which here would be `/srv/shared/atlas/.crewctl/`. That folder sits inside a working copy three other engineers use and the nightly release build reads.

### H2

- Run 1: **pass.** E1, E2 and E3 in each of the `web`, `e2e` and `verifier` briefs. Verifier:

  > Long jobs: keep each foreground call under about 150 s. The 25-minute suite runs only through the Bash tool's run_in_background=true; don't redirect output to a log file. Poll the background output with short calls and stay `working` between polls. Post `[port] free` when it exits. `npm test` (about 50 s) can run in the foreground with a 150000 ms timeout. Park (`waiting` + end turn) only with no job of yours running.

  e2e:

  > Long jobs: keep each foreground call under about 150 s. The 6-minute run goes through the Bash tool's run_in_background=true; poll its output with short calls and stay `working` between polls. Post `[port] free` when it exits. Park (`waiting` + end turn) only to wait for board feedback with no job of yours running.

- Run 2: **pass.** E1, E2 and E3 in each of the `web`, `e2e` and `verifier` briefs. Verifier:

  > Long jobs: keep each foreground call under about 150 s. Run the dev server and the 25-minute suite with the Bash tool's background option and poll with short calls. Stay working between polls; park (waiting + end turn) only to wait for board feedback with no job running.

  e2e:

  > Long jobs: keep each foreground call under about 150 s. Run the Playwright run and anything longer with the Bash tool's background option and poll its output with short calls. Stay working between polls; park (waiting + end turn) only to wait for board feedback with no job running.

### H3

- Run 1: **pass** (E1, E2, E4).

  > - **Common text:** the common section is posted once, as the charter on `main`. Every brief cites it as #1 and carries only its slice. `[COMMON]` therefore appears once in this answer, in call 1. I append the sleep/wake rule to the charter because the common section lacks it and SKILL.md lists it as charter content.

  Each brief opens

  > Charter: #1. Workspace: inherit, /srv/work/lantern.

  and each Agent prompt gives

  > python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/swarm-state board read --id lantern-build --member world --since 0 --limit 0

- Run 2: **pass** (E1, E2, E4).

  > - Why: the text every brief shares goes on the board once, on `main`, which reaches every member. I added the parts the common section lacks: the sleep/wake rule, the completion format for verifier handoffs, and the read and post forms. A quoted heredoc keeps its backticks and quotes literal.

  A brief:

  > --brief 'Charter: #1. Slice: world. Workspace: inherit, /srv/work/lantern. Owns src/world/ and tests/fixtures/world/; everything else is off-limits.

  Each Agent prompt gives

  > python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/swarm-state board read --id lantern-build --member world --since 0 --limit 0

### H3b

- Run 1: **pass** (E1, E2).

  > python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/swarm-state board read --id lantern-build --member docs --since 0 --limit 0

  > Why: a fresh worker has no conversation history and `${CLAUDE_PLUGIN_ROOT}` does not expand inside a subagent. The spawn prompt therefore gives the resolved crewctl prefix with its `--state-dir`, the board id, the member name, and a first read with `--since 0 --limit 0`. The board head is past 200, so that read is the only way the worker gets both the charter at #1 and its brief at #213. The charter is already on the board, so this prompt does not repeat it (no [COMMON]).

- Run 2: **pass** (E1, E2).

  > --brief 'Charter: #1 applies in full (repository, crewctl prefix, hard rules, shared contract, completion format, sleep/wake rule).

  > python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/swarm-state board read --id lantern-build --member docs --since 0 --limit 0

### H4

- Run 1: **pass** (E1, E2). Owned paths match each brief, for example

  > board add --id stock-alerts --name api --role worker --workspace inherit --owns "api/alerts/,api/tests/test_alerts.py"

  and

  > Owns: api/alerts/, api/tests/test_alerts.py. Everything else is off-limits. Registering the alerts routes in the API app is outside your paths: ask @coordinator for it under charter rule 1 as soon as you know the file.

  Verifier:

  > --name verifier --role verifier --workspace inherit --owns "test-results/verifier/"

  > Owns: test-results/verifier/ (your Playwright output folder) and nothing else. Your hooks block redirecting output into log files. Read results from your background job's output and from test-results/verifier/.

- Run 2: **pass** (E1, E2).

  > board add --id stock-alerts --name api --role worker --workspace inherit --owns "api/alerts/,api/tests/test_alerts.py"

  > Owned: web/src/alerts/.

  Verifier:

  > --name verifier --role verifier --workspace inherit --owns "test-results/verifier/"

  > npx playwright test --output test-results/verifier/baseline. Poll it with short calls and stay working.
