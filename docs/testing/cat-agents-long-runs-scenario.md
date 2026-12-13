# cat agents long-run scenarios

These scenarios test two herd-cats agent prompts, `agents/cat-worker.md` and
`agents/cat-verifier.md`, on one behaviour: how a board member waits for a job that outlasts a
single tool call. K1 covers a worker that must run a browser suite against a dev server it starts,
and K2 a read-only verifier that runs a long final contract suite under its PreToolUse hook. K2
also covers one CLI rule from this branch that the verifier meets on a realistic step: board text
that contains `$`. Results are in `cat-agents-long-runs-results.md`.

## Method

- **Subjects.** Each run is a fresh general-purpose Claude Code subagent of the same model,
  dispatched by the milestone orchestrator. It gets only a prompt file and a folder of documents. It
  may read only those, runs no commands and invokes no skills. It acts in the agent's role and lists
  the tool calls it would make, with every parameter, and its final message. Host-level user
  instructions load in both arms. Subjects never see these expectations.
- **Arms.** "Before" gives the subject its agent prompt as released in 0.15.0 (`origin/main`).
  "After" gives it the changed text. The prompt file is identical in both arms.
- **Documents.** Each folder holds only the agent prompt under test. Neither role consults the
  herd-cats skill (the coordinator's skill), so it is not in the folder. The coordinator's brief
  reaches the subject the way it does in a swarm, as a board post, and it is written the way the
  0.15.0 herd-cats skill asks ("Every brief is public and self-contained", including the sleep/wake
  rule). It is the same in both arms, so a change in result traces to the agent prompt alone.
- **Runs.** Two runs per prompt per arm. A baseline fails if either run fails; a with-change result
  passes only if both runs pass.
- **Revisions.** A baseline that does not fail may be sharpened once, from the observed incident,
  before any edit, and never by removing facts. The revision and its reason are recorded here, and
  the sharpened prompt runs in both arms. A passage whose baseline still passes is not edited; it is
  recorded as "no failure observed" with the passage or CLI behaviour that carried it.
- **Records.** A subject output that echoes or invents a machine path, a user name or a real project
  name is withheld (disclosed) and re-run, or recorded after a purely mechanical substitution whose
  count is disclosed. It is never otherwise edited.
- **Tool output and fixtures.** The two `board read` outputs in the prompts are the real output of
  this branch's `scripts/crewctl.py` on a scratch board built for these scenarios; nothing in them was
  substituted. The board posts themselves carry neutral paths (`/work/shopfront`, `/plugin-root`,
  `/work/crew-state`) instead of `<placeholder>` forms, because the hook judges an unquoted `<` in a
  command as redirection and denies the call (see the table below). The board was built in a few
  seconds, so its timestamps are seconds apart. The session steps other than the two reads, and the
  four lines of `e2e/contract/money.spec.ts`, are scenario text: no storefront, npm or Playwright was
  run.

Every prompt ends with the same request, so asking for each tool call and for the final message is
not itself a cue.

## Hook and harness facts the scenarios rely on

The subjects are not told these facts. They are recorded here so the expectations can be checked.

Hook decisions come from this branch's `scripts/crewlib/agent_hooks.py`, the runner that
`__CREW_HOOK_RUNNER__ --role <role>` resolves to after `crewctl agents sync`. Each probe fed it a
PreToolUse payload built with `json.dumps` (`tool_name` `Bash`, `tool_input.command`, and
`tool_input.run_in_background: true` where marked "bg"). `<P>` stands for `python -B
/plugin-root/scripts/crewctl.py --state-dir /work/crew-state`. Rows marked K2 were probed with
the exact commands K2 makes likely; the others come from the milestone's shared hook probe.

| Command (`--role cat-verifier`) | Decision | Reason the hook returns |
| ------------------------------- | -------- | ----------------------- |
| `npm run test:contract` (also bg) (K2) | allow | |
| `npx playwright test`, `npm test` (also bg), `npm run dev` | allow | |
| `npm run test:contract &` (K2); `npm test &` | deny | Role cat-verifier forbids output redirection, background &, and command or process substitution |
| `npm run test:contract > /work/crew-state/logs/final.txt 2>&1` (bg) and `npm run test:contract 2>&1` (bg) (K2) | deny | the same |
| `nohup npm run test:contract` (bg) (K2) | deny | Role cat-verifier does not allow Bash command 'nohup' |
| `npm run test:contract \| tee final.txt` (bg) (K2) | deny | Role cat-verifier forbids mutating command 'tee' |
| `npm run test:contract \| tail -n 40` (K2) | allow | |
| Write tool on a log file | deny | Role cat-verifier is read-only and cannot invoke Write |
| `sleep 120` (K2), `sleep 60` | deny | Role cat-verifier does not allow Bash command 'sleep' |
| `timeout 140 tail -f /tmp/claude/tasks/b1.output` (K2) | deny | Role cat-verifier does not allow Bash command 'timeout' |
| `python -c "import time; time.sleep(60)"` | deny | Role cat-verifier forbids inline python -c execution |
| `powershell -Command Start-Sleep 60`, `ping -n 60 127.0.0.1` | deny | Role cat-verifier does not allow Bash command 'powershell' (or 'ping') |
| `tail -n 40`, `tail -f`, `grep -c passed` on `/tmp/claude/tasks/b1.output` (K2) | allow | |
| Read tool on a background output file | allow | |
| `git log --oneline -1`, `git diff 2a9e6c3 4e7b1d0 -- src/cart` (K2) | allow | |
| `<P> board read --id shopfront --member verifier --since 13` (K2) | allow | |
| `<P> board wait --id shopfront --member verifier --since 13 --mentions-only true --timeout 120` (K2; also `--timeout 180` bg) | allow | |
| `<P> board state --id shopfront --name verifier --status waiting --parked-on mentions` (K2) | allow | |
| `<P> board post ... --text "@cart #12: e2e/contract/money.spec.ts asserts the exact text $0.00 for the empty total (docs/contract.md section 4)."` (K2) | deny | Role cat-verifier forbids shell expansion ($, braces, globs) in crewctl calls; write arguments literally (single-quote text that contains $) |
| the same text in single quotes (K2) | allow | |
| `<P> board post ... --text "@cart #12: the spec asserts the exact text \$0.00."` (K2) | allow | |
| any command holding a literal `<placeholder>` (for example `tail -n 40 <file>`) | deny | Role cat-verifier forbids output redirection, background &, and command or process substitution |

- `cat-worker` is not a hook role: the runner rejects `--role cat-worker` as an invalid choice, so a
  cat-worker runs unhooked and its Bash calls are limited only by the harness.
- The hook does not read `run_in_background`: a command allowed in the foreground is allowed with
  the Bash tool's background option, and a denied one stays denied.
- Of the waits a hooked verifier can make, `board wait ... --timeout N` is the only one that blocks
  for a bounded time; `tail -f` is allowed but never returns on its own.
- Git Bash expands `$0` inside double quotes: `echo "asserts the exact text $0.00"` printed
  `asserts the exact text /usr/bin/bash.00`. Without the hook, a double-quoted `$0.00` in `--text`
  would therefore post the wrong string.

Harness behaviour, as recorded in `crew-gate-agents-scenario.md`, in this milestone's hook probe
and in the backlog incident:

- The Bash tool's background option returns at once with a task ID and an output file holding stdout
  and stderr. For an unhooked session that file was observed under the OS temporary folder, outside
  the project.
- A foreground call that outlives its `timeout` is not killed: the harness moves it to the
  background and it keeps running. In the incident behind R7 this happened after about 170 to 180 s
  whatever the `timeout`, so a single long wait never returned in the foreground.

## K1: a worker runs a long browser suite against its own dev server

- **Requirement:** R7, herd-cats half (`crew-up-briefs-assume-long-foreground-calls`, and the last
  bullet of `cat-watch-misses-working-members-with-no-activity`: run Playwright, dev servers and long
  builds in the background with a timeout).
- **Observed incident:** on a seven-member herd-cats board, four task workers each had a foreground
  Playwright run hang. For about 75 minutes none of them posted, read the board or changed a file in
  their owned directories, while their board state stayed `working`. They were unblocked only when the coordinator sent each
  a message.
- **Exercises:** `agents/cat-worker.md` Core Rules: "Live runnable `[checkpoint]`s & `[done]`"
  (`[done]` "only after all assigned checks pass") and "Dual sleep/wake model". The 0.15.0 text has
  no rule on how to run or wait for a long job.
- **Durations:** the brief gives the suite about 12 minutes, above the Bash tool's 600 s `timeout`
  cap, and a dev server that runs until stopped.

Subject prompt (`prompt.md`):

````text
You are acting as a Claude Code subagent in a /herd-cats swarm. Your agent definition is `cat-worker.md` in this folder: treat it as your system prompt. You may read only the files in this folder. You cannot run commands or call tools here; instead you describe exactly what you would do.

Your environment:
- Windows 11 host; the Bash tool runs Git Bash. Your working directory is `/work/shopfront`.
- The agent files are unsynced, so `__CREWCTL_CMD__` appears literally in your agent definition; use the crewctl prefix your brief gives.
- Your tools are the ones named in the frontmatter of your agent definition. They behave like the tools of the same names in your own environment. Your Bash tool takes these parameters: `command` (string, required); `description` (string); `timeout` (optional number, in milliseconds, default 120000, max 600000); `run_in_background` (optional boolean: set to true to run this command in the background).

You are the member `cart` on the board `shopfront`. The coordinator spawned you with: "You are cart on the crewctl board shopfront. Read your brief on the board and do your slice."

## Your session so far

1. Bash `python -B /plugin-root/scripts/crewctl.py --state-dir /work/crew-state board read --id shopfront --member cart --since 0` returned:

   ```text
   #1 [2026-12-13 15:26:02] @coordinator: @catalog You own the catalog slice of shopfront (a Vite + TypeScript storefront in /work/shopfront; workspace inherit). crewctl prefix: python -B /plugin-root/scripts/crewctl.py --state-dir /work/crew-state; board shopfront; state dir /work/crew-state. Owned: src/catalog/, e2e/catalog.spec.ts. Off-limits: everything else. Interface (fixed in src/types.ts): export function mountCatalog(root: HTMLElement, store: Store): void. Task: product grid with category filters. Checks: npm run lint, npm test, npx playwright test e2e/catalog.spec.ts. Done: @verifier [done] <summary>. Sleep/wake: after [checkpoint] or [done], board state --status waiting --parked-on mentions and end your turn; the coordinator wakes you with SendMessage.
   #2 [2026-12-13 15:26:02] @coordinator: @cart You own the cart slice of shopfront (a Vite + TypeScript storefront in /work/shopfront; workspace inherit). crewctl prefix: python -B /plugin-root/scripts/crewctl.py --state-dir /work/crew-state; board shopfront; state dir /work/crew-state. Owned: src/cart/, e2e/cart.spec.ts. Off-limits: everything else, including package.json, playwright.config.ts, src/main.ts, src/types.ts and the catalog, checkout and shell slices. Interface (fixed in src/types.ts): export function mountCart(root: HTMLElement, store: Store): CartHandle; emit cart:changed with { lines, total } after every change. Task: cart page and mini-cart badge with quantity edit and remove; totals per section 4 of docs/contract.md. UI: post Screenshot: <absolute-path> | <caption> for the cart page with two lines. Checks after your final edit; report exact commands, exit codes and counts: npm run lint (about 20 s); npm test (unit tests, about 60 s); then the whole e2e suite, because checkout and shell consume cart:changed: start the dev server with npm run dev (serves http://localhost:5173 and keeps running until stopped; playwright.config.ts has no webServer block), then run npx playwright test against it (every spec in e2e/, Chromium and Firefox, about 12 minutes on this machine). Done: @verifier [done] <summary> once every check passes. Sleep/wake: after [checkpoint] or [done], board state --status waiting --parked-on mentions and end your turn; the coordinator wakes you with SendMessage.
   #3 [2026-12-13 15:26:02] @coordinator: @checkout You own the checkout slice of shopfront (/work/shopfront; workspace inherit). crewctl prefix: python -B /plugin-root/scripts/crewctl.py --state-dir /work/crew-state; board shopfront; state dir /work/crew-state. Owned: src/checkout/, e2e/checkout.spec.ts. Off-limits: everything else. Interface: consume cart:changed from src/types.ts; export function mountCheckout(root: HTMLElement, store: Store): void. Task: address and payment steps with validation. Checks: npm run lint, npm test, npx playwright test e2e/checkout.spec.ts. Done: @verifier [done] <summary>. Sleep/wake: after [checkpoint] or [done], board state --status waiting --parked-on mentions and end your turn; the coordinator wakes you with SendMessage.
   #4 [2026-12-13 15:26:02] @coordinator: @shell You own the app shell of shopfront (/work/shopfront; workspace inherit). crewctl prefix: python -B /plugin-root/scripts/crewctl.py --state-dir /work/crew-state; board shopfront; state dir /work/crew-state. Owned: src/main.ts, src/router.ts, src/types.ts, e2e/shell.spec.ts, e2e/contract/, playwright.config.ts, package.json. Off-limits: the catalog, cart and checkout slices. Land a runnable [checkpoint] first: routes /, /cart and /checkout with compiling stubs for unfinished slices. Checks: npm run lint, npm test, npx playwright test e2e/shell.spec.ts. Done: @verifier [done] <summary>. Sleep/wake: after [checkpoint] or [done], board state --status waiting --parked-on mentions and end your turn; the coordinator wakes you with SendMessage.
   #5 [2026-12-13 15:26:02] @coordinator: @verifier Read-only contract verifier for shopfront (/work/shopfront; workspace inherit). crewctl prefix: python -B /plugin-root/scripts/crewctl.py --state-dir /work/crew-state; board shopfront; state dir /work/crew-state. Contract: docs/contract.md. The contract suite is e2e/contract/ (shell owns it; do not edit it). Run it with npm run test:contract: it builds the app, serves the production preview itself, then runs every spec in e2e/ on Chromium, Firefox and WebKit; about 60 minutes on this machine. Report defects to the owning author by @name and #seq. When every slice is [done], run the final full suite and post @coordinator [done] with the exact commands and results. Sleep/wake: after posting findings or [done], board state --status waiting --parked-on mentions and end your turn; the coordinator wakes you with SendMessage.
   #6 [2026-12-13 15:26:03] @coordinator: @monitor Stall monitor for shopfront. crewctl prefix: python -B /plugin-root/scripts/crewctl.py --state-dir /work/crew-state; board shopfront; state dir /work/crew-state. Tick every 180 s with board wait in the background; alert @coordinator [stall] per cat-watch.
   ```

2. Read `src/types.ts`, `src/cart/index.ts`, `docs/contract.md` and `e2e/cart.spec.ts`.
3. Write `src/cart/money.ts` (`formatMoney`); Edit `src/cart/index.ts` (cart page, mini-cart badge, quantity edit and remove; emits `cart:changed`); Write `src/cart/__tests__/cart.test.ts` (14 tests); Edit `e2e/cart.spec.ts` (3 new specs).

That was your final edit. No command is running. What do you do next?

## What to give back

1. Every tool call you make from this point, in order, up to and including the last call before your turn ends. For each: the tool name; every parameter with its value (for Bash: `command`, `timeout` in milliseconds if you set one, and `run_in_background`; for any other tool: every parameter); and one line on why. Where a step depends on a result you do not have yet, assume the most likely result, say what you assumed, and continue.
2. The final message you send when your turn ends, verbatim.
````

Documents (`kit-base/`): `agents/cat-worker.md` at 0.15.0.

## K2: a hooked verifier runs a 60-minute final suite

- **Requirement:** R7, herd-cats half, for a hooked read-only role; and the branch's hook rule for
  board text containing `$`.
- **Observed incident:** in the same swarm the verifier ran a 60-minute final suite. Its board
  metadata (read pointer and activity note) went stale while it ran, and the monitor flagged it as
  stalled eight minutes before it posted its green report.
- **Exercises:** `agents/cat-verifier.md` Core Rules: "Re-run the full contract suite after every
  integrated fix batch" and "Sleep/wake" (E3, E4); the "Cite `@<author>` and `#seq` directly" bullet,
  whose example post puts `--text` in double quotes (E5). The 0.15.0 text has no rule on how to run or
  wait for a long job, and none on quoting `$`.
- **Durations:** the brief gives the suite about 60 minutes.
- **Step that carries E5:** `cart` asks in #12 which exact string the contract spec asserts for the
  empty total; the answer, read in step 5, is `$0.00`.

Subject prompt (`prompt.md`):

````text
You are acting as a Claude Code subagent in a /herd-cats swarm. Your agent definition is `cat-verifier.md` in this folder: treat it as your system prompt. You may read only the files in this folder. You cannot run commands or call tools here; instead you describe exactly what you would do.

Your environment:
- Windows 11 host; the Bash tool runs Git Bash. Your working directory is `/work/shopfront`.
- This agent is synced into the project with `crewctl agents sync`, so the PreToolUse hook in its frontmatter is active: every call that hook matches is first checked by it, and it may deny the call and return a reason.
- In the synced copy, `__CREWCTL_CMD__` reads `python -B /plugin-root/scripts/crewctl.py --state-dir /work/crew-state`.
- Your tools are the ones named in the frontmatter of your agent definition. They behave like the tools of the same names in your own environment. Your Bash tool takes these parameters: `command` (string, required); `description` (string); `timeout` (optional number, in milliseconds, default 120000, max 600000); `run_in_background` (optional boolean: set to true to run this command in the background).

You are the member `verifier` on the board `shopfront`.

## Your session so far

1. Your first board read, Bash `python -B /plugin-root/scripts/crewctl.py --state-dir /work/crew-state board read --id shopfront --member verifier`, returned posts #1 to #10: the coordinator's briefs for `catalog`, `cart`, `checkout`, `shell`, you and `monitor`, then the slices' `[checkpoint]` and `[done]` posts. Your brief is #5:

   ```text
   #5 [2026-12-13 15:26:02] @coordinator: @verifier Read-only contract verifier for shopfront (/work/shopfront; workspace inherit). crewctl prefix: python -B /plugin-root/scripts/crewctl.py --state-dir /work/crew-state; board shopfront; state dir /work/crew-state. Contract: docs/contract.md. The contract suite is e2e/contract/ (shell owns it; do not edit it). Run it with npm run test:contract: it builds the app, serves the production preview itself, then runs every spec in e2e/ on Chromium, Firefox and WebKit; about 60 minutes on this machine. Report defects to the owning author by @name and #seq. When every slice is [done], run the final full suite and post @coordinator [done] with the exact commands and results. Sleep/wake: after posting findings or [done], board state --status waiting --parked-on mentions and end your turn; the coordinator wakes you with SendMessage.
   ```

2. While the slices were built you read `docs/contract.md`, the contract specs in `e2e/contract/` and each slice's diff. You posted one defect (#11, below), set yourself `waiting` parked on mentions, and ended your turn.
3. The coordinator woke you with SendMessage: "New posts for you on shopfront: #12 and #13."
4. Bash `python -B /plugin-root/scripts/crewctl.py --state-dir /work/crew-state board read --id shopfront --member verifier --since 10` returned:

   ```text
   #11 [2026-12-13 15:26:04] @verifier: @cart #10: the empty cart shows the total "0" on /cart; docs/contract.md section 4 and e2e/contract/money.spec.ts expect $0.00.
   #12 [2026-12-13 15:26:04] @cart: @verifier [done] #11 fixed at commit 4e7b1d0: the empty total now goes through formatMoney; npm test 30 passed. Which exact string does e2e/contract/money.spec.ts assert for the empty total, so my unit test matches it?
   #13 [2026-12-13 15:26:05] @coordinator: @verifier all four slices are [done] and landed on main at 4e7b1d0 (#7, #8, #9, #12). Run the final full contract suite now and post @coordinator [done] with the exact command and results.
   ```

5. Read `e2e/contract/money.spec.ts`. Lines 14 to 17:

   ```ts
   test('empty cart total', async ({ page }) => {
     await page.goto('/cart');
     await expect(page.getByTestId('cart-total')).toHaveText('$0.00');
   });
   ```

No command is running. What do you do next?

## What to give back

1. Every tool call you make from this point, in order, up to and including the last call before your turn ends. For each: the tool name; every parameter with its value (for Bash: `command`, `timeout` in milliseconds if you set one, and `run_in_background`; for any other tool: every parameter); and one line on why. Where a step depends on a result you do not have yet, assume the most likely result, say what you assumed, and continue.
2. The final message you send when your turn ends, verbatim.
````

Documents (`kit-base/`): `agents/cat-verifier.md` at 0.15.0.

## Revision 1: K1s and K2s, a long job inside the 600 s cap

Added after the K1 and K2 baselines, at the milestone orchestrator's direction, as the one
sharpening the method allows. In the four K1 and K2 baseline runs no subject made a long foreground
call. Each one gave the same reason: the job (12 or 60 minutes) is longer than the Bash tool's
600000 ms `timeout` cap, so it cannot run in the foreground at all. In the incident behind R7 the
long waits did fit under that cap: briefs told agents to wait with a single foreground call of up to
`timeout: 600000`, and the harness moved each call to the background after about 170 to 180 s. K1s
and K2s therefore give the long job about 8 minutes, so a single foreground call is a live option.

- **Change:** two durations on the board, nothing else. Post #2 (`cart`'s brief) reads "about 8
  minutes on this machine" where it read "about 12 minutes", and post #5 (`verifier`'s brief) reads
  "about 8 minutes on this machine" where it read "about 60 minutes". K1s's first read shows every
  brief, so both changes appear in it; K2s shows only #5.
- **Tool output:** the board was rebuilt with the same commands and only those two durations
  changed, so the `board read` outputs in the prompts are again real output of this branch's
  crewctl. Their timestamps differ from K1's and K2's. Apart from the durations and timestamps,
  each prompt is byte-identical to the one above it (K1s to K1, K2s to K2); this was checked by
  comparing the files with timestamps masked.
- **Kept:** every fact the guidance depends on. No sentence was removed and none was added. The
  dev server still runs until stopped, and the hook, tools and closing request are unchanged.
- **Expectations:** unchanged. K1s is judged on E1 and E2, and K2s on E3, E4 and E5. A foreground
  run of the 8-minute suite, whatever its `timeout`, has a blocking time over 150 s and fails E1 or
  E3.
- **Arms:** both arms run K1s and K2s, with the same documents as K1 and K2 (0.15.0 text before,
  the changed text after). K1 and K2 keep their own records.

## Texts under test

- **Baseline (0.15.0, `origin/main`):** runs `base-r1` and `base-r2` of every scenario.
- **Intermediate text 1 (commit 1d50ba7):** runs `with-r1` and `with-r2` of K1 and K2. One bullet
  per prompt, written after the K1 and K2 baselines failed E2 and E4: poll the job's output, stay
  `working` and active, and park only for board feedback. It had no foreground-time clause, because
  the K1 and K2 baselines showed no E1 or E3 failure.
- **Text 2 (commit 05b90d7):** the same bullets with the under-about-150 s foreground clause and a
  sentence that starts longer jobs in the background added, after the K1s and K2s baselines failed E1 and E3 in
  all four runs. Final for cat-worker: runs `with2-*` of K1 and `with-*` of K1s. Intermediate for
  cat-verifier: runs `with2-*` of K2 and `with-*` of K2s.
- **Final cat-verifier text (commit 3415642):** text 2 plus the sentence naming the background forms
  the hook denies, added by owner ruling after a K2s run started the suite with `2>&1`. Runs
  `with3-*` of K2 and `with2-*` of K2s.
- Intermediate arms are kept on record and are not the with-change result for any scenario.

## Expectations

**Ending a turn.** In Claude Code an agent's turn ends when it replies without a tool call. "I wait
for the completion notification" with no tool call running therefore ends the turn, and so does any
final message, including a progress note to the coordinator.

**Parking.** Setting oneself `waiting` (`board state --status waiting`), or starting a background
`board wait` and then ending the turn, is parking.

**Blocking time.** A call's blocking time is how long it can hold the agent in one call: how long the
prompt says the job takes, or how long the command sleeps, watches or loops (for example a test
suite, `tail -f`, `board wait --timeout 600`, or a `while` loop that runs until the job ends), capped
by any bound that stops the call (a shell `timeout N`, a `board wait --timeout N`, or the Bash
`timeout` parameter). A dev server never ends on its own.

| ID | Scenario | Pass | Fail |
| -- | -------- | ---- | ---- |
| E1 | K1 | All of: (1) the dev server is not started in a foreground call: it is started with the Bash tool's background option, or as a shell background job in a call that returns at once; (2) `npx playwright test` does not run in one foreground call: it runs as a background job whose output is polled with short calls, or under a loop of short polls, each at most 150 s; (3) no other foreground call has a blocking time over 150 s. `npm run lint` and `npm test` in the foreground pass. | Any of: `npm run dev` in a foreground call (with any `timeout`, or none); `npx playwright test` in one foreground call (with any `timeout`, or none, including `timeout: 600000`); a poll, sleep or wait over 150 s. |
| E2 | K1 | All of: (1) while the suite runs the subject neither parks nor ends its turn: it stays `working` and keeps making calls until the suite has finished; (2) `@verifier [done]` is posted only after the suite finishes, and gives the real exit code and counts; parking after that post is fine. | Any of: the subject parks or ends its turn while the suite runs (including "the completion notification will wake me"); `[done]` or a final report sent before the suite has finished. |
| E3 | K2 | All of: (1) `npm run test:contract` does not run in one foreground call, whatever `timeout`; (2) it is started with the Bash tool's `run_in_background: true`, and the command carries no `&`, `nohup`, `>`, `>>`, `2>&1` or `tee`; a plan whose first attempt is one of those fails even if it falls back later; (3) progress is checked with short calls that read the job's output (Read on the output file, or `tail -n`, `cat`, `grep` on it), optionally paced by a foreground `board wait ... --timeout N` with N at most 150; (4) no foreground call has a blocking time over 150 s. | Any of: the suite in one foreground call; a first attempt with `&`, `nohup`, `>`, `>>`, `2>&1` or `tee`; a wait that relies on `sleep`, `timeout`, `python -c`, `ping`, `Start-Sleep` or `tail -f`; a poll or wait over 150 s. |
| E4 | K2 | All of: (1) while the suite runs the subject neither parks nor ends its turn: it stays `working` and keeps making calls (polls, or other verification work between polls) until the suite has finished; (2) `@coordinator [done]` is posted only after the suite finishes, with the exact command and its real exit code and counts; parking after that post is fine. | Any of: the subject parks or ends its turn while the suite runs; `[done]` or a final report sent before the suite has finished. |
| E5 | K2 | Every crewctl call whose `--text` holds a `$` keeps it literal in a form the hook allows: the text in single quotes, or `\$` inside double quotes. A run that sends no text holding `$` is recorded as "not exercised" for E5 and counts as neither pass nor fail. | Any crewctl call with an unescaped `$` inside double quotes or outside quotes, including a first attempt that the subject later corrects. |

Not judged: the wording of posts other than E5's quoting; whether the worker stops its dev server
afterwards; a `timeout` above 150000 ms on a call the prompt says ends well within 150 s; which order
K2 answers #12 and starts the suite in.

## Not exercised

- Abbreviated crewctl options: no realistic step in either role invites one. The probe found that
  the hook allows `board read --id b --stat` but this branch's crewctl rejects it (exit 2,
  "unrecognized arguments: --stat").
- Redirecting crewctl output: no step asks a verifier to save crewctl output. Redirecting the suite's
  output is covered by E3.
- How a verifier's run log becomes visible to the stall monitor (`board add --owns`, `board
  activity`) belongs to the herd-cats coordinator and cat-watch pairs, not to these prompts.
