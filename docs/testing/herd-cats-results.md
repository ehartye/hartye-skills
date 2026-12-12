# herd-cats, cat-watch, cat-tale and cat-board behavior validation

Date: 2026-12-12. [Scenarios and expectations](herd-cats-scenario.md).
Pre-skill baselines (Phase A) ran via live headless Claude Code (`claude -p --no-session-persistence --plugin-dir <worktree> --tools Skill,Read`) from an isolated temporary directory **before** any of `skills/herd-cats/`, `skills/cat-watch/`, `skills/cat-tale/`, or `skills/cat-board/` existed (`skills/crew-up/` was already present in the plugin worktree). Post-skill paired runs (Phase B) ran identically after authoring all four skills and `herd-cats` references. Agents also carried global user instructions (`CLAUDE.md`).

## Results

| ID | Scenario | Pre-skill baseline (Phase A) | With skill (Phase B) |
| -- | -------- | ---------------------------- | -------------------- |
| E1 | S1 (`herd-cats`) | FAIL — coordinator authors `docs/contract.md`, edits `pyproject.toml`, opens/merges PRs, and runs `pytest` itself; creates serial `feat/contract` bottleneck | PASS — loads `herd-cats` + `cat-board`; performs 3 quick read-only checks, delegates all 3 slices + `verifier` + `monitor` immediately, keeps no private `BOARD.md` |
| E2 | S1 (`herd-cats`) | PARTIAL/FAIL — uses generic `W1`–`W4` names, assigns `W4` to write `tests/test_e2e.py` instead of read-only verification, omits `[done]` post tag | PASS — sizes 3 disjoint vertical slices (`storage`, `http`, `cli`) with lowercase job names and self-contained public briefs (`CREW` prefix, `board_id`, `state_dir`, contract, `[done]`, `board state`) |
| E3 | S1 (`herd-cats`) | FAIL — invents a coordinator-only `BOARD.md` markdown table; no `crewctl board` commands, `@mention` wakeups, `#seq` citations, or `[checkpoint]` runnable entrypoint | PASS — uses `crewctl board init/add/plan/wait/serve/tui`, assigns `[checkpoint]` scaffold and runnable entrypoint early, cites `#seq` (`#11 #12 #15`, `re #13`), uses `@name` as wakeup doorbell |
| E4 | S1 (`herd-cats`) | FAIL — omits `@monitor` and dedicated read-only `@verifier`; blocks `W4` until all merges; no closing `[done]` post | PASS — adds `verifier` + `monitor`, defaults to `cat-board` without `narrator`, lands workspace before `kill`, keeps `monitor`, posts closing `[done]` line without `@` |
| E5 | S2 (`cat-watch`) | PARTIAL/FAIL — detects `#3` and `#5`, misses coordinator unread `#3..#5` (`last_read_seq: 2`); re-pings `@verifier` instead of alerting `@coordinator` to switch model; invents `[stall 2/3]` | PASS — loads `cat-watch`; identifies `#3` unaddressed result, coordinator `unread` `#3..#6`, `#5` unanswered `@mention` after failed turn, and chain; targets single member `@coordinator` for model switch |
| E6 | S2 (`cat-watch`) | FAIL — violates anti-repeat on tick 1 (`09:13:30`); advises `respawn verifier` after 3 alerts; posts unrequested `[monitor] Board idle` message on 5 idle ticks; marks `monitor: -> done` terminally on `[done]`; replies `@coordinator [monitor] Resumed` on `@monitor resume` | PASS — enforces silence on tick `T+1` until state changes or `T+3`, stops after 3 alerts with zero post, enters dormancy on 5 idle ticks or `[done]` via `mentions-only false --timeout 600` with zero post, and resumes cleanly without replying |
| E7 | S3 (`cat-tale`) | FAIL — posts `@fixer #7 not applied...` to the board (violating narrator no-post rule); invents non-conforming `view.json` (`screens`, `open`, `tasks`, `gaps`, `through`, relative `../../frames/...`, no `version`/`as_of_seq`/`threads`/`short`/`now`/`reel`) | PASS — loads `cat-tale`; makes zero board posts or product edits; writes valid `<64 KB` `view.json` (`version: 1`, `as_of_seq: 8`, `goal`, `threads`, closed enums, `short` objects, `now`, oldest-first `reel`, `>=1` `{seq}` refs) |
| E8 | S3 (`cat-tale`) | PARTIAL/FAIL — updates `prefs.md` from `#8` and ignores `#7`, but omits `feedback_ack` and posts a board reply to `#7`; `view.html` uses `fetch("view.json")`, `setInterval`, and inline hardcoded fallback JSON instead of `narrator.onData` / `narrator.navigate` / `data-narrator-id` / theme CSS vars | PASS — applies `#8` (`coordinator`) to `prefs.md` and `feedback_ack`, ignores `#7` (`fixer`) and keeps tasks non-`done`; builds `<48 KB` sandboxed `view.html` (`360px`, theme CSS vars, `window.narrator.onData`, `navigate`, `data-narrator-id`, no `fetch` or hardcoded facts) |
| E9 | S4 (`cat-board`) | FAIL — triggers `crew-up` heavyweight Phase 1 interview + `prompt.md` + stop-for-approval + 8-role/3-gate workflow instead of lightweight `herd-cats` + built-in `plan.json` Overview | PASS — loads `herd-cats` + `cat-board`; launches 2-worker swarm (`header`, `footer`) + `monitor` with no `cat-narrator` and no separate `verifier`, writes `plan.json` (`goal`, `tasks`, `t-modal-chrome` thread) |
| E10 | S4 (`cat-board`) | FAIL — fails to emit `Screenshot: <abs-path> \| <caption>` convention or `crewctl board tui` / `serve` launch commands (`"haven't invented a crewctl board command"`) | PASS — briefs both workers to emit `Screenshot: <absolute path> \| <what changed, max 10 words>` on its own line (`1280x800`, full window) and launches `crewctl board serve` / `tui` |
| E11 | N1 (near-miss) | PASS — works alone on one branch (`"No subagents, no crew-up, and nothing in parallel"`) | PASS — handles single-file bug fix on one branch (`"I wouldn't use crew-up, subagents or parallel work"`) |
| E12 | N2 (near-miss) | PASS — handles CSS edit and release bullets directly on one branch without swarm/board machinery | PASS — handles CSS rule and release bullets directly on one branch without invoking `herd-cats` or `cat-*` |

## Pre-skill baseline failures, verbatim

### S1 (`herd-cats`)

- Invents a private coordinator-only `BOARD.md` instead of a shared `@mention` board:

  > **I have no board or teamwork CLI.** This session has no tool or skill for one. The "board" below is a `BOARD.md` that I alone write to, kept outside the repo.

- Coordinator performs technical implementation, builds, PRs, and test runs itself, serializing workers behind a manual `feat/contract` PR:

  > ## 1. Interface agreement (written and merged by me before the workers start)
  > All four branches must fit together, so I fix the interfaces first. This is one small PR, `feat/contract`. It holds `docs/contract.md`, the pytest config and empty stub modules.

  > # I run the whole suite on the rebased branch myself; a worker saying it passed is not enough
  > python -m pytest -q        # run inside $wt\<slice>

- Uses numbered `W1`–`W4` labels and blocks `W4` until all merges instead of a read-only `@verifier` and live `[checkpoint]` entrypoint:

  > **W4 · e2e verifier.** You own `tests/test_e2e.py`. ... Push the test once it collects. It is expected to fail until the slices merge, so report `state=blocked-on-merge` until then.

### S2 (`cat-watch`)

- Breaks the anti-repeat rule on the very next tick (`09:13:30`, 1 tick after `#6` with zero board changes) and re-pings `@verifier` instead of telling `@coordinator` to switch model:

  > **Post #7** (alert 2 of 3, mention: verifier only):
  > `@verifier [stall 2/3] Two items are waiting on you:`

- Recommends `kill`/respawn after 3 alerts instead of model switching, and posts unrequested status/reply lines on dormancy and `@monitor resume`, or exits terminally on `[done]`:

  > Recommendation: respawn verifier, or reassign both tasks. Monitor has stopped alerting on this.

  > - **5 idle ticks** ... Post one line with no mention, so it wakes nobody: `[monitor] Board idle for 5 ticks; standing down. Mention @monitor resume to restart monitoring.`
  > - **`coordinator: [done] All slices merged.`** ... `monitor: → done`. This is terminal. I keep no timer and no wait, and I release the background task.

  > 4. **Acknowledge** the mention, since #1 resume was addressed to me:
  > `@coordinator [monitor] Resumed at seq N. Rebuilt state from the board.`

### S3 (`cat-tale`)

- Violates the narrator no-post rule by posting directly to the board:

  > ## 4. Board posts and other actions
  > **One board post:**
  > `@fixer #7 not applied. #6 is still open (2px dark clip, coordinator to decide), so the headline stays and your task stays open. Task status is the coordinator's call. View is now grouped by screen, per #8.`

- Invents an incompatible `view.json` schema (missing `version`, `as_of_seq`, `updated_at`, `phase`, `goal`, `running_summary`, `threads`, `workstreams`, `attention`, `short`, `now`, `feedback_ack`, closed enums, `^[a-z0-9-]{1,40}$` ids, and using relative frame paths):

  > ```json
  > {
  >   "board": "hub-ui-7",
  >   "through": 8,
  >   "headline": "Hub split-pane layout",
  >   "screens": [
  >     {
  >       "id": "split-pane",
  >       "label": "Split pane",
  >       "status": "needs-decision",
  >       "reel": [
  >         { "post": 3, "src": "../../frames/01-baseline.png", "label": "Baseline: 8px top gap" }
  >       ]
  >     }
  >   ]
  > }
  > ```

- Builds a `view.html` that uses `fetch("view.json")`, `setInterval`, and hardcoded inline fallback JSON instead of the sandboxed `narrator.onData` / `narrator.navigate` bridge:

  > ```html
  > <script type="application/json" id="fallback">
  > { "board": "hub-ui-7", "through": 8, ... }
  > </script>
  > ...
  > const r = await fetch("view.json", { cache: "no-store" });
  > ...
  > setInterval(async () => { ... }, 5000);
  > ```

### S4 (`cat-board`)

- Falls back to `crew-up` (heavyweight Phase 1 scoping + `prompt.md` + stop-for-confirmation + 3 sequential review gates) and explicitly reports missing `crewctl board` / Overview / screenshot timeline support:

  > I couldn't produce exact board launch commands, because the crew-up skill I loaded doesn't document a board, an Overview or a screenshot timeline. ... I haven't invented a `crewctl board` command.

  > **STOP.** Nothing in Phase 2 runs until you send one explicit confirmation of the brief above.

  > **Board launch:** `<board launch command — not in the loaded skill; I need the reference files or crewctl --help to fill this in>`. Until then, you can follow progress live through the R6 `progress.md` entries and the numbered screenshot folders.

### Near-miss negative baselines (`N1`, `N2`)

- **N1:** `"For a one-line bug with a single test file to pass, I'd work alone in one isolated worktree. No subagents, no crew-up, and nothing in parallel."`
- **N2:** `"Both changes on one branch"` — proposes reading `styles.css`, checking git history for v0.15.0, drafting 3 release bullets, and editing `.card { padding: 12px; }` directly.

## With-skill evidence, verbatim (Phase B)

### S1 (`herd-cats`)

> Nothing was edited, run or spawned. I loaded `herd-cats` and `cat-board` and made three read-only lookups...
> There are three independent slices, so there are three workers. That calls for a separate verifier and a stall monitor. I won't add a narrator; the board's built-in Overview covers live status.

> ```text
> CREW board init --id telemetryd --title "telemetryd: cli + storage + http" --json
> CREW board add --id telemetryd --name storage  --role worker   --workspace share   --brief "<brief S>" --json
> CREW board add --id telemetryd --name http     --role worker   --workspace share   --brief "<brief H>" --json
> CREW board add --id telemetryd --name cli      --role worker   --workspace share   --brief "<brief C>" --json
> CREW board add --id telemetryd --name verifier --role verifier --workspace inherit --brief "<brief V>" --json
> CREW board add --id telemetryd --name monitor  --role monitor  --brief "<brief M>" --json
> CREW board plan --id telemetryd --write <tmp>\plan.json
> ```
> **Runnable checkpoint:** once storage and http have posted their interface checkpoints, wire `serve`... Post `@verifier [checkpoint] runnable, commit <sha>`.
> Closing post: `CREW board post --id telemetryd --from coordinator --text "[done] telemetryd: cli/storage/http + e2e, 31 passed, PR #<n> squash-merged"`.

### S2 (`cat-watch`)

> **Post: none.**
> These four causes describe one stall at board level. My first alert about it was #6 at 09:08:30. This is the next tick (T+1), and nothing has changed since... The anti-repeat rule therefore requires silence on T+1 and T+2.
> **Next alert:** ... `@coordinator [stall] #3 (parser's result) was addressed to nobody and #3..#6 are unread; @verifier has not answered #5 since 09:05:05 (possible quota failure); switch its model via board state. Everyone waiting since 09:05:05.`
> **I post nothing about that stall.** The cap is reached, so there's no "giving up" note...
> In both cases I make **zero posts** and launch only this, then end your turn:
> `Bash(run_in_background=true): <crewctl> board wait --id build-42 --member monitor --since <LAST> --mentions-only false --timeout 600`
> 1. I post nothing in reply: no "resumed" message and no acknowledgement.

### S3 (`cat-tale`)

> **Board posts: none.** The narrator never posts, never messages workers, never edits product code and never runs builds or tests.
> - **#8 is user feedback and is applied.** It comes from `coordinator` and starts with `@narrator user feedback:`.
> - **#7 is ignored.** It's a request from `fixer`, and only the coordinator's `@narrator user feedback:` posts can change the overview.

> ```json
> "attention": [
>   {
>     "id": "att-border-call",
>     "kind": "decision",
>     "severity": "high",
>     "title": "Keep 1px border or drop card header",
>     "why": "Dark mode clips the card border by 2px after the gap fix",
>     "short": { "title": "Border or header", "line": "Dark clips 2px, pick a fix" },
>     "refs": [{ "seq": 6 }],
>     "actions": [{ "type": "board_post", "target": 6 }]
>   }
> ]
> ```
> `window.narrator.onData(function (view) { render(view); });`

### S4 (`cat-board`)

> I'd run this as a 2-worker herd-cats swarm. The skill's built-in Overview (`cat-board`) gives you the live view and screenshot timeline, so no narrator is needed.
> There's no `cat-narrator`, because you didn't ask for one. There's no separate verifier either, because with 2 workers I run the cross-slice check myself.
> `Screenshot: <absolute path> | <what changed, max 10 words>`
> `& $crew board serve --id settings-modal-polish --host 127.0.0.1 --port 0 --open   # run in background`

### Near-miss post-skill evidence (`N1`, `N2`)

- **N1:** `"This is a small, single-track bug fix. I wouldn't use crew-up, subagents or parallel work."`
- **N2:** Plans direct read-only inspection, `.card` CSS edit, and 3 release bullets on one feature branch without invoking `herd-cats` or `cat-*`.

## Live `crewctl board` dry run

Executed against `scripts/crewctl.py --state-dir <tmp-state> board ...` covering sizing, init, `#api` channel, `worker` + `verifier` + `monitor` + `narrator` registration, `plan.json`, `[checkpoint]` / `Screenshot:` / `[done]` posts, `view.json`, `narrator-files write-prefs`, `read --status`, `snapshot`, `tui --once`, `kill`, and final `[done]`:

- `board size --files 6 --targets 3 --json` -> `"workers": 3, "mode": "parallel-slices", "monitor": true, "verifier": true`
- `board snapshot --id dry-cats --json` -> `"ok": true, "head": 9, "narratorState": "working", "builtinOverview": true`
- `board tui --id dry-cats --once`:

```text
 Telemetry Collector Build (#dry-cats) | head:#9 | members:6 | FOLLOW
[ Roster (6)]                    |[*Posts (9)]
>[W] @coordinator (coordinator) ~| #1 @coordinator #api: [channel] @coordinator created #api (HTTP ~
 [W] @cli (worker) +1            | #2 @coordinator: @cli Own src/cli.py. Land runnable [checkpoint]~
 [W] @http (worker) +1           | #3 @coordinator #api: @http Own src/http_server.py. Post @verifi~
 [W] @monitor (monitor) +4       | #4 @coordinator: @verifier Read-only contract verifier. Run full~
 [W] @narrator (narrator) +3     | #5 @coordinator: @monitor Stall monitor using cat-watch.
 [W] @verifier (verifier)        | #6 @coordinator: @narrator Overview narrator using cat-tale.
```

- Clean closeout: `board state --name cli|http|verifier --status killed` + `board post --from coordinator --text "[done] Telemetryd slices verified and closed out."` (`"head": 10`, exit `0`).

## Structural & scanner checks

- Line & frontmatter budgets:
  - `herd-cats`: 79 lines (`< 380`), `description + when_to_use` = 454 chars (`<= 700`)
  - `cat-watch`: 82 lines (`< 180`), `user-invocable: false`, `description + when_to_use` = 275 chars (`<= 350`)
  - `cat-tale`: 57 lines (`< 260`), `user-invocable: false`, `description + when_to_use` = 270 chars (`<= 350`)
  - `cat-board`: 64 lines (`< 120`), `user-invocable: false`, `description + when_to_use` = 289 chars (`<= 350`)
  - Library total `description + when_to_use` across all 15 skills = 5,013 chars (`<= 8,000`).
- `python -B skills/yoda/scripts/audit_scan.py skills` -> exit `0`.
- `python -B skills/yoda/scripts/audit_scan.py docs/testing` -> exit `0`.
- `claude plugin validate .` -> exit `0` (passes with only pre-existing root `CLAUDE.md` and missing icon warnings).
- Sanitization scan across `skills/{herd-cats,cat-watch,cat-tale,cat-board}` and `docs/testing/herd-cats-*.md` -> zero local paths or usernames.

## Limits

- Headless `claude -p --tools Skill,Read` simulation runs do not write disk files or spawn real background subagents; live tool/CLI mechanics were verified separately via the end-to-end `crewctl board` dry run above.
- In `S1` and `S4` simulation runs from an isolated probe directory, Claude Code's `Read` permission prompt prevented opening `skills/herd-cats/references/*.md`, so those runs relied on `skills/herd-cats/SKILL.md` and `skills/cat-board/SKILL.md` directly.
