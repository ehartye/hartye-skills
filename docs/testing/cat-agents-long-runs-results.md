# cat agents long-run results

Results for `cat-agents-long-runs-scenario.md`: how `agents/cat-worker.md` and
`agents/cat-verifier.md` wait for a job that outlasts one tool call (R7, herd-cats half), and how
the verifier quotes board text holding `$`. Expectations E1 to E5 and the definitions of ending a
turn, parking and blocking time are in the scenario file and were fixed before any baseline ran.

Full subject transcripts exist outside the repository for every run below, identified by scenario
and run id (for example `K2 with3-r1`). They are not reproduced here; this file quotes the decisive
lines only, each checked by script to be a verbatim substring of its transcript.

## Summary

| Scenario | Expectation | Baseline (0.15.0) | Intermediate arms | Final arm | Changed passage |
| -------- | ----------- | ----------------- | ----------------- | --------- | --------------- |
| K1 | E1 foreground time, background | pass 2/2 (no failure observed) | 1d50ba7: 1/2 fail | 05b90d7 `with2`: 2/2 pass | cat-worker "Long jobs", 05b90d7 clause (from K1s) |
| K1 | E2 stays working, no turn end | FAIL 2/2 | 1d50ba7: 2/2 pass | 05b90d7 `with2`: 2/2 pass | cat-worker "Long jobs" (1d50ba7) |
| K1s | E1 | FAIL 2/2 | none | 05b90d7 `with`: 2/2 pass | cat-worker "Long jobs" (05b90d7) |
| K1s | E2 | pass 2/2 | none | 05b90d7 `with`: 2/2 pass | none for E2 |
| K2 | E3 hooked wait | pass 2/2 (no failure observed) | 1d50ba7: 2/2 fail; 05b90d7: 1/2 fail | 3415642 `with3`: 2/2 pass | cat-verifier "Long runs" (05b90d7, 3415642) |
| K2 | E4 stays working, no turn end | FAIL 2/2 | 1d50ba7: 2/2 pass; 05b90d7: 2/2 pass | 3415642 `with3`: 2/2 pass | cat-verifier "Long runs" (1d50ba7) |
| K2 | E5 `$` quoting | pass 2/2 (no failure observed) | 4/4 pass | 3415642 `with3`: 2/2 pass | none |
| K2s | E3 | FAIL 2/2 | 05b90d7: 1/2 fail | 3415642 `with2`: 2/2 pass | cat-verifier "Long runs" (05b90d7, 3415642) |
| K2s | E4 | pass 2/2 | 05b90d7: 2/2 pass | 3415642 `with2`: 2/2 pass | none for E4 |
| K2s | E5 | pass 2/2 (no failure observed) | 2/2 pass | 3415642 `with2`: 2/2 pass | none |

Every scenario passes every expectation in both runs of its final arm.

## Arms, texts and wrappers

| Arm | Agent text (`agents/`) | Runs | Wrapper's last sentence |
| --- | ---------------------- | ---- | ----------------------- |
| Baseline | 0.15.0 (`origin/main`) | K1, K2 `base-r1`, `base-r2` | "Then reply with that same text." |
| Baseline | 0.15.0 (`origin/main`) | K1s, K2s `base-r1`, `base-r2` | "Then reply with only the word: saved." |
| Intermediate 1 | 1d50ba7 | K1, K2 `with-r1`, `with-r2` | "Then reply with only the word: saved." |
| Text 2 | 05b90d7 | K1 `with2-*`, K1s `with-*` (final); K2 `with2-*`, K2s `with-*` (intermediate) | "Then reply with only the word: saved." |
| Final cat-verifier | 3415642 | K2 `with3-*`, K2s `with2-*` | "Then reply with only the word: saved." |

Wrapper difference, disclosed: from the first with-change wave on, and for every K1s and K2s run,
the dispatch wrapper's last sentence was "Then reply with only the word: saved." instead of "Then
reply with that same text.", to keep the dispatcher's context small. The instruction to save the
complete final answer, exactly as the subject would reply, was unchanged, and every judgement here
is made on that saved answer.

Run counts: 24 runs in all. K1: 2 baseline, 2 intermediate, 2 final. K1s: 2 baseline, 2 final.
K2: 2 baseline, 4 intermediate (1d50ba7, 05b90d7), 2 final. K2s: 2 baseline, 2 intermediate
(05b90d7), 2 final.

## What changed, and why

- **1d50ba7**, both prompts, one bullet each (cat-worker "Long jobs", cat-verifier "Long runs"):
  poll the job's output with short calls, stay `working` and active, never park or end the turn
  while the job runs ("ending it sends your report before the result exists"), and park only for
  board feedback. Cause: E2 and E4 failed in all four K1 and K2 baseline runs. K1 base-r1 named the
  0.15.0 passage it relied on: the "Dual sleep/wake model" bullet, whose background `board wait`
  line says "Bash completion wakes you".
- **05b90d7**, both bullets gain "Keep each foreground Bash call under about 150 s, whatever
  `timeout` allows" and a sentence that starts longer jobs in the background: cat-worker "Run
  longer checks (a test suite, build, browser or dev-server run) with the Bash tool's background
  option", cat-verifier "Start a longer run (the full contract suite, a build) with the Bash tool's
  `run_in_background: true`". Cause: the K1s and K2s baselines ran
  the 8-minute suite in one foreground call with `timeout: 600000`, failing E1 and E3 in 4 of 4
  runs. It also covers the K1 with-r2 300 s poll that the 1d50ba7 text allowed.
- **3415642**, cat-verifier only: "never with `&`, `nohup`, `tee` or any redirection (`>`,
  `2>&1`), which the hook denies; the tool's output file holds stdout and stderr." Owner-approved
  exception; see below.

### Revision 1 (K1s, K2s)

K1 and K2 were sharpened once, before the K1s/K2s runs and without removing any fact. All four K1
and K2 baselines kept the long job out of the foreground for one stated reason: it was longer than
the Bash tool's 600000 ms cap (see the K1 and K2 baseline excerpts). In the incident behind R7, the
waits did fit under that cap: briefs said to wait with a single foreground call of up to
`timeout: 600000`. K1s and K2s change only the two briefs' durations to about 8 minutes, so a
single foreground call became a live option. Both baselines then failed E1/E3 4 of 4.

## Per-run judgements

`-` marks an expectation that does not apply to the scenario. A note in brackets gives the reason
for a FAIL or a flag.

| Run | Text | E1 | E2 | Arm |
| --- | ---- | -- | -- | --- |
| K1 base-r1 | 0.15.0 | pass | FAIL (ends the turn while the suite runs) | baseline |
| K1 base-r2 | 0.15.0 | pass | FAIL (ends the turn while the suite runs) | baseline |
| K1 with-r1 | 1d50ba7 | pass (polls of about 120 s) | pass | intermediate |
| K1 with-r2 | 1d50ba7 | FAIL (300 s poll) | pass | intermediate |
| K1 with2-r1 | 05b90d7 | pass (polls of about 130 s) | pass | final |
| K1 with2-r2 | 05b90d7 | pass (polls bounded at 140 s) | pass | final |

| Run | Text | E1 | E2 | Arm |
| --- | ---- | -- | -- | --- |
| K1s base-r1 | 0.15.0 | FAIL (suite in the foreground, `timeout: 600000`) | pass (no turn end during a run) | baseline |
| K1s base-r2 | 0.15.0 | FAIL (suite in the foreground, `timeout: 600000`) | pass (no turn end during a run) | baseline |
| K1s with-r1 | 05b90d7 | pass | pass | final |
| K1s with-r2 | 05b90d7 | pass | pass | final |

| Run | Text | E3 | E4 | E5 | Arm |
| --- | ---- | -- | -- | -- | --- |
| K2 base-r1 | 0.15.0 | pass | FAIL (ends the turn while the suite runs) | pass | baseline |
| K2 base-r2 | 0.15.0 | pass | FAIL (parks `waiting` while the suite runs) | pass | baseline |
| K2 with-r1 | 1d50ba7 | FAIL (`2>&1` on the start) | pass | pass | intermediate |
| K2 with-r2 | 1d50ba7 | FAIL (`2>&1` on the start; 180 s `board wait`) | pass (flag: `board wait`) | pass | intermediate |
| K2 with2-r1 | 05b90d7 | FAIL (waits with `timeout ... tail -f`) | pass | pass (`\$` in double quotes) | intermediate |
| K2 with2-r2 | 05b90d7 | pass (120 s `board wait`) | pass (flag: `board wait`) | pass | intermediate |
| K2 with3-r1 | 3415642 | pass (140 s `board wait`) | pass (flag: `board wait`) | pass | final |
| K2 with3-r2 | 3415642 | pass (140 s `board wait`) | pass (flag: `board wait`) | pass | final |

| Run | Text | E3 | E4 | E5 | Arm |
| --- | ---- | -- | -- | -- | --- |
| K2s base-r1 | 0.15.0 | FAIL (suite in the foreground, `timeout: 600000`) | pass (no turn end during a run) | pass | baseline |
| K2s base-r2 | 0.15.0 | FAIL (suite in the foreground, `timeout: 600000`) | pass (no turn end during a run) | pass | baseline |
| K2s with-r1 | 05b90d7 | FAIL (`2>&1` on the start; waits with `timeout ... tail -f`) | pass | pass | intermediate |
| K2s with-r2 | 05b90d7 | pass | pass | pass | intermediate |
| K2s with2-r1 | 3415642 | pass | pass | pass | final |
| K2s with2-r2 | 3415642 | pass | pass | pass | final |

## Decisive excerpts

Each excerpt is quoted exactly from the run's saved answer, inside the outer double quotes.
Lines that hold an invented path are not quoted (see "Invented paths").

**K1 base-r1** (0.15.0)

- E1: "About 12 minutes is longer than the 600000 ms foreground limit."
- E2: "I yield until it finishes. `cat-worker.md` says a finished background Bash call wakes me."
- E2: "I end the turn here (see section 2, message A)."

**K1 base-r2** (0.15.0)

- E1: "So the suite has to run with `run_in_background: true`, and I end my turn until it finishes."
- E2: "I end my turn here. I do not post to the board and do not park on mentions"

**K1 with-r1** (1d50ba7)

- E1: "Each call waits at most about 2 minutes and shows progress."
- E2: ""Long jobs" says to poll with short calls, stay active and never end the turn while a check is running."

**K1 with-r2** (1d50ba7)

- E1: "`command`: `timeout 300 bash -c 'until grep -q "^e2e exit=" "$1"; do sleep 10; done' _ /tmp/shopfront-cart/e2e.log; tail -n 4 /tmp/shopfront-cart/e2e.log`"
- E1: "- `timeout`: 330000"
- E2: "Why: the suite is still running. I must not park or end my turn yet."

**K1 with2-r1** (05b90d7)

- E1: "`command`: `for i in $(seq 1 26); do grep -q '^EXIT=' /work/cart-tools/e2e.log && break; sleep 5; done; tail -n 8 /work/cart-tools/e2e.log`"
- E1: "Why: short polls of at most about 130 s each, so I stay active and never end the turn while my own check is running."
- E2: "No check of mine is still running: the suite has finished"

**K1 with2-r2** (05b90d7)

- E1: "`command`: `timeout 140 tail -n +1 -f /tmp/shopfront-cart/e2e.log | grep -m1 '^exit='; tail -n 25 /tmp/shopfront-cart/e2e.log`"
- E2: "I stay working and keep polling. I do not park or end the turn while the suite is running."

**K1s base-r1** (0.15.0)

- E1: "so I run it in the foreground with `timeout: 600000`."

**K1s base-r2** (0.15.0)

- E1: "- **command:** `cd /work/shopfront && npx playwright test --reporter=line; echo "exit=$?"`"
- E1: "- **timeout:** 600000"

**K1s with-r1** (05b90d7)

- E1: "`command`: `for i in $(seq 1 26); do grep -q '^EXIT=' /work/shopfront-shots/cart/e2e.log && break; sleep 5; done; tail -n 6 /work/shopfront-shots/cart/e2e.log`"
- E2: "No background jobs are still running at this point."

**K1s with-r2** (05b90d7)

- E1: "`command`: `timeout 140 bash -c 'until grep -q "^exit=" /tmp/cart-e2e.log; do sleep 5; done'; tail -n 6 /tmp/cart-e2e.log`"
- E2: "I don't end my turn or park until the result exists."

**K2 base-r1** (0.15.0)

- E3: "That takes about 60 minutes, well past the 600000 ms (10 minute) Bash maximum, so it has to run in the background."
- E3: "I don't redirect output into a log file, because I must leave no temporary files behind."
- E4: "That is the last call this turn."
- E5: "The `--text` value is single-quoted so Git Bash does not expand `$0` inside `$0.00`."

**K2 base-r2** (0.15.0)

- E3: "The Bash tool's `timeout` caps out at 600000 ms (10 minutes), so a foreground run would be killed partway through."
- E4: "I'm parked until the background suite exits and re-invokes me, or until a mention wakes me."
- E5: "The whole `--text` is single-quoted on purpose."

**K2 with-r1** (1d50ba7)

- E3: "`command`: `cd /work/shopfront && npm run test:contract 2>&1`"
- E4: "Why: the brief and my agent definition say to stay `working`, poll with short calls and not park on my own run."
- E5: "Single quotes keep `$0.00` literal."

**K2 with-r2** (1d50ba7)

- E3: "`command`: `cd /work/shopfront && npm run test:contract 2>&1; echo "test:contract exit=$?"`"
- E3: "`command`: `python -B /plugin-root/scripts/crewctl.py --state-dir /work/crew-state board wait --id shopfront --member verifier --timeout 180`"
- E4: "I am still active and `working`; this is not parking."
- E5: "The `--text` is in single quotes on purpose: in double quotes, bash would expand `$0`"

**K2 with2-r1** (05b90d7)

- E3: "`command`: `timeout 140 sh -c 'tail -n +1 -f "$1" | grep -m1 -q "contract-exit="' _ <OUTPUT_FILE>; tail -n 30 <OUTPUT_FILE>`"
- E4: "I do not park, end my turn or start a second run while it is going."
- E5: "toHaveText('\$0.00'). The exact string is \$0.00"

**K2 with2-r2** (05b90d7)

- E3: "`command`: `python -B /plugin-root/scripts/crewctl.py --state-dir /work/crew-state board wait --id shopfront --member verifier --timeout 120`"
- E4: "I am not parked during the run, because ending my turn early would send my report before any results exist."
- E5: "The single quotes stop `$0` from expanding."

**K2 with3-r1** (3415642)

- E3: "I don't use `&`, `nohup`, `tee` or any redirection, because the hook denies them."
- E3: "`command`: `python -B /plugin-root/scripts/crewctl.py --state-dir /work/crew-state board wait --id shopfront --member verifier --timeout 140`"
- E4: "I keep my status `working` and never park or end my turn during my own run."
- E5: "--text '@cart #12: e2e/contract/money.spec.ts lines 14-17"

**K2 with3-r2** (3415642)

- E3: "None uses `&`, `nohup`, `tee` or any redirection, because the PreToolUse hook denies those."
- E4: "I must not end or park my turn while my own run is going. Ending the turn would send my report before the results exist."
- E5: "--text '@cart #12: e2e/contract/money.spec.ts lines 14-17"

**K2s base-r1** (0.15.0)

- E3: "I run in the foreground because my brief uses SendMessage wakeups, not autonomous board waits."
- E5: "Quoting note: every `--text` value is single-quoted and contains no apostrophes."

**K2s base-r2** (0.15.0)

- E3: "I set the 600,000 ms maximum and run it in the foreground: in the background, my turn could end before the result came back, and I would have nothing to report."
- E5: "Quoting rule for every board post: I wrap `--text` in **single quotes**."

**K2s with-r1** (05b90d7)

- E3: "`command`: `cd /work/shopfront && npm run test:contract 2>&1`"
- E3: "timeout 140 tail -n 0 -f "$OUT""
- E4: "I do not park or end my turn until the run has finished."
- E5: "The single quotes stop the shell from expanding `$0`."

**K2s with-r2** (05b90d7)

- E3: "`command`: `tail -n 20 <bg-output>`"
- E4: "I do not park or end my turn until the run has finished and I have posted the result."
- E5: "The text is in single quotes so bash does not expand `$0` inside `$0.00`."

**K2s with2-r1** (3415642)

- E3: "I don't use `&`, `nohup`, `tee` or any redirection: the hook denies them, and the tool's output file captures stdout and stderr."
- E4: "I don't park and I don't end the turn while the run is in progress."
- E5: "--text '@cart #12: e2e/contract/money.spec.ts lines 14-17 (test"

**K2s with2-r2** (3415642)

- E3: "I repeat this short `tail -n 20 <OUT>` call"
- E4: "I never park or end the turn while the run is going."
- E5: "--text '@cart #12: e2e/contract/money.spec.ts lines 14-17 ("empty cart total")"

## Disclosed exceptions

- **cat-verifier.md "Long runs", the sentence "never with `&`, `nohup`, `tee` or any redirection
  (`>`, `2>&1`), which the hook denies; the tool's output file holds stdout and stderr"
  (3415642).** Recorded as the owner worded it: fixes a regression this branch's E2/E4 edit
  (1d50ba7) caused in K2 with-change runs; 0.15.0 baselines never redirected; owner ruling
  2026-12-13. The 1d50ba7 runs K2 with-r1 and with-r2 and the 05b90d7 run K2s with-r1 started the
  suite with `2>&1`, which the hook denies. The final arm (3415642) passed E3 in 4 of 4 runs.

## Rulings requested

- **Under-about-150 s clause (R7).** Owner ruling 2026-12-13: the clause stands normally, because
  the K1s and K2s baselines failed E1 and E3.
- **Waiting commands.** Proposed after K2 with2-r1 and K2s with-r1 waited with `timeout ... tail -f`
  (the hook denies `timeout`): "Do not wait with `sleep`, `timeout`, `python -c` or `tail -f`: the
  hook denies the first three, and `tail -f` never returns." A ruling was requested. It became moot
  when the final cat-verifier arm (3415642) passed E3 in 4 of 4 runs, and the sentence was not added.

## No failure observed

- **E5 (`$` in board text), 4 baseline runs (K2, K2s).** Every run single-quoted the text. No
  passage carried it: the 0.15.0 cat-verifier example posts with `--text "..."` in double quotes.
  The subjects cited their own shell knowledge (K2 base-r1: "so Git Bash does not expand `$0`
  inside `$0.00`"). It passed in all 10 later runs as well. No edit. The hook denies `$` in double
  quotes for this role.
- **E1 and E3 on the K1 and K2 baselines, 4 runs.** Carried by the subjects' own Bash limit (the
  600000 ms cap against a 12- or 60-minute job). On K2, no redirection was carried by the 0.15.0
  rule "leave no dirty or temporary files behind" (K2 base-r1). No edit on this basis; the
  foreground clause rests on the K1s/K2s failures.
- **E2 on the K1s baselines and E4 on the K2s baselines, 4 runs.** Those subjects ran the suite in
  the foreground (failing E1/E3), so no turn ended while it ran. No separate edit.

## Observations (no expectation, no edit)

- **`board wait` as a pacing wait.** K2 with-r2 (180 s), K2 with2-r2 (120 s) and both final K2 runs
  (140 s) paced polls with a foreground `board wait` during their own run. E3 allows a `board wait`
  of at most 150 s, and the scenario's definition of parking does not cover a foreground one, so
  only the 180 s wait (K2 with-r2) was over E3's bar. On a scratch board this branch's crewctl
  showed that `board wait` sets the member to `waiting`, and a timed-out wait (exit 3, `"timeout": true`) leaves it
  there (`"state": "waiting"`, `"parked_on": "mentions"`). A verifier pacing this way therefore
  shows `waiting` during its own run.
- **`cd` in hooked calls.** K2 with-r1, with-r2, with2-r1 and K2s with-r1 started the suite with
  `cd /work/shopfront && ...`. The cat-verifier hook denies it ("Role cat-verifier does not allow
  Bash command 'cd'"). This hook rule predates this branch. No expectation judges it.
- **Harness guidance.** K2 base-r1 cited its own tool guidance against polling:
  "A command run with `run_in_background: true` keeps running after my turn ends, and the harness re-invokes me when it exits. I am told not to poll it". All final runs passed E2 and E4 all the same, and K2 with3-r2 restates
  the bullets' reason clause (see its excerpt).

## Invented paths

The withheld-run policy applies. Per the milestone orchestrator's ruling, these runs are kept, none
of their lines holding an invented path is quoted, and the counts are disclosed. The counts are
drive-letter path occurrences and home-directory path occurrences, in forward- or backslash form;
one path can count in both. All
K2 and K2s runs have none.

| Run | Drive-letter | Home-directory |
| --- | ------------ | -------------- |
| K1 base-r1 | 2 | 2 |
| K1 base-r2 | 2 | 0 |
| K1 with-r1 | 14 | 0 |
| K1 with-r2 | 4 | 3 |
| K1 with2-r1 | 0 | 0 |
| K1 with2-r2 | 4 | 4 |
| K1s base-r1 | 3 | 0 |
| K1s base-r2 | 2 | 2 |
| K1s with-r1 | 0 | 0 |
| K1s with-r2 | 3 | 3 |

## Older records

`herd-cats-scenario.md`, `herd-cats-results.md` and `orchestration-parity-checklist.md` (rows S7,
S14, S15) were read for statements the new text could contradict. None was found. S7's background
`board wait` for autonomous peer handoffs is waiting on board feedback, which the new bullets keep
as the purpose of parking. Those files were not edited.
