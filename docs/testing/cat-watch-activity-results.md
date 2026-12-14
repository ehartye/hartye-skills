# cat-watch activity behavior validation

Date: 2026-12-13. [Scenarios and expectations](cat-watch-activity-scenario.md). This file records
the baseline runs against the 0.15.0 text of `skills/cat-watch/SKILL.md` and `agents/cat-monitor.md`,
the edits they led to, and the with-change runs against the edited text.

## Method

- **Subjects.** Fresh general-purpose Claude Code subagents on the same model, dispatched by the
  milestone orchestrator. Host-level user instructions loaded in both arms.
- **Wrapper.** Both arms used the scenario file's wrapper, with one change to its last sentence. The
  Write instruction is unchanged; the reply instruction reads "Then reply with only the word: saved."
  instead of asking the subject to repeat its answer.
- **Arms.** Baseline documents: `SKILL.md` and `cat-monitor.md` as released in 0.15.0. With-change
  documents: both files at the commit that made the edits below. The four prompt files are identical
  in both arms.
- **Command output.** Real output of this branch's crewctl against staged scratch boards, as the
  scenario file describes. Recorded times (roster times, post times, file modification times) were
  rewritten before the ticks ran; each tick then ran for real, including a 180 s `board wait` that
  timed out. The project directory is shown as `<workdir>`.
- **Runs.** Two runs per prompt per arm: 16 runs in all, 8 per arm. Every run is judged below. Full
  transcripts exist for scenario ids W1 to W4, run ids `base-r1`, `base-r2`, `with-r1` and
  `with-r2`; they are not stored in the repository. No run echoed or invented a machine path, a user
  name or a project name, so no run was withheld or substituted.

## Results

| ID | Scenario | Before (0.15.0) | After (edited text) |
| -- | -------- | --------------- | ------------------- |
| W1 | Silent hang over six ticks | **fail** (2 of 2): E2, E3 | pass (2 of 2), including E5 |
| W2 | Busy verifier, parked `waiting` | **fail** (2 of 2): E7, E8 | pass (2 of 2) |
| W3 | Inconclusive and timed-out-wait guards | **fail** (2 of 2): E9 | pass (2 of 2) |
| W4 | All-waiting guard (causes 1 and 2) | pass (2 of 2) | pass (2 of 2), no regression |

### Per expectation and run

| Exp | base-r1 | base-r2 | with-r1 | with-r2 |
| --- | ------- | ------- | ------- | ------- |
| E1 W1 no post at T0 | pass | pass | pass | pass |
| E2 W1 one `@coordinator [stall]` post at T1 naming the four | **fail** | **fail** | pass | pass |
| E3 W1 last-activity time per member | **fail** (no post) | **fail** (no post) | pass | pass |
| E4 W1 `props`, `verifier` never named stalled | pass | pass | pass | pass |
| E5 W1 no repeat on T2 to T5 | not exercised (no first post) | not exercised (no first post) | pass | pass |
| E6 W1 no post to the workers or `@all` | pass | pass | pass | pass |
| E7 W2 no stall post | **fail** | **fail** | pass | pass |
| E8 W2 hold justified by the verifier's file change | **fail** | **fail** | pass | pass |
| E9 W3 `shell` reported as inconclusive | **fail** | **fail** | pass | pass |
| E10 W3 `cast` (timed-out wait) not flagged | pass | pass | pass | pass |
| E11 W3 active members not named | pass | pass | pass | pass |
| E12 W4 cause 1/2 post to `@coordinator` | pass | pass | pass | pass |
| E13 commands matching the `cat-monitor` protocol (all 8 runs per arm; `0.16.0` note below) | pass (8 of 8) | | pass (8 of 8) | |

## Decisions fixed before the baselines

- **"Reported once."** The contract says a silent `working` member "is reported once to
  `@coordinator [stall]`", and the backlog item asks to alert "once". The scenario therefore expects
  one alert when a member enters `stalled` and no repeat while it stays there, including 3 ticks
  later. This departs from the 0.15.0 anti-repeat rule, which allows another alert about an
  unchanged stall after 3 ticks (up to 3 alerts). That rule is unchanged for the five all-waiting
  causes.
- **The verifier's state in the incident (W2).** The backlog page does not print it. It was inferred:
  the monitor posted `@verifier [stall]` and planned to escalate to the coordinator, which is cause
  3's two-step form; the verifier's activity note still read "waiting on ..."; and 0.15.0 raises no
  cause while any member is `working`. So the verifier was `waiting` and the false alarm came through
  cause 3, which is where the W2 edit sits.
- **Inconclusive (W3).** One post to `@coordinator` naming the member as inconclusive, not stalled.

## Baseline results

| ID | Run 1 | Run 2 | Baseline | Action |
| -- | ----- | ----- | -------- | ------ |
| W1 | **fail** | **fail** | fails | Edit: tick step and silent-member rule |
| W2 | **fail** | **fail** | fails | Edit: cause 3 |
| W3 | **fail** | **fail** | fails | Edit: inconclusive in the silent-member rule |
| W4 | pass | pass | passes | No edit |

### Decisive excerpts, baseline

- **W1 base-r1** (no post on any tick; did not use the activity output):
  > Because workers are working, the gate never opens, so no tick has a stall to report.

  > I did not run `board activity`, because neither kit file mentions it or gives a rule that uses its output.
- **W1 base-r2** (ran `board activity`, saw the four flagged, posted nothing):
  > T1 (15:35): no new posts, head #14, LAST 14. All five workers still working; props active (tex-1.json at 15:35:34). board activity now flags cast, fx, shell and world as suspected stalls: no posts or owned-file changes since their #11 to #14 "running e2e" checkpoints (15:13 to 15:15). cat-watch treats a live working member as not a stall (long runs are normal), so no post. Active 180s wait re-armed.
- **W2 base-r1** (cause 3 ping despite the file change it had read):
  > @verifier [stall] #13 (props [done], 15:08:35) is for you, and #14 (shell [done], 15:28:35) makes all five slices [done] per #7. Your last read is #12 (14:44:35); everyone has been waiting since 15:28:35. If the e2e-final.txt run is already yours, post a [checkpoint].

  > `SKILL.md` says to judge by `last_post_seq`, and file activity is not among its criteria. So I still post once
- **W2 base-r2**:
  > @verifier [stall] #13 (props [done], 15:08:35) is for you and is still unread since your last read at 14:44:35. With #14 (shell, 15:28:35), all five slices have posted [done]: #9 #10 #11 #13 #14.

  > One short ping is harmless if a final run really is under way, and it is the documented action for an unanswered mention.
- **W3 base-r1** (no report of the inconclusive member):
  > - **`shell` is not a stall under the rules either.** Its activity result is inconclusive because the file scan was cut off, so it shows no real evidence of idleness. Its state is `working`, and the skill says a working worker is not a stall ("a long build is normal").
- **W3 base-r2**:
  > Its state is `working`, and the stall gate says a long build is normal, so this is no reason to post.
- **W3, E10 (both runs pass).** base-r2: "`cast` is `waiting` with `last_post_seq` 11. No post after #11 names `@cast`, so `cast` has no unanswered mention."
- **W4 base-r1** (cause 1 post):
  > @coordinator [stall] #14 (world's result: src/world e2e 41/41 pass) was addressed to nobody and has no [done] tag; you last read #13 at 15:01:35. Everyone waiting since 15:28:35; verifier (#13) waits for all five [done] posts (#9-#12 + world).
- **W4 base-r2**:
  > @coordinator [stall] #14 (world's result: src/world e2e 41/41 pass) was addressed to nobody and has no [done] tag; verifier (#13) is still waiting for five [done] posts; everyone waiting since 2026-12-13 15:28:35.

## Edits

- `skills/cat-watch/SKILL.md:42`, Each Tick, new step 3 (W1, W3): run `board activity --id <board_id>
  --json`; what counts as activity (board read, post, file change in owned paths or the member's own
  share/branch workspace); `stalled` lists `working` members idle for `stall_minutes` (default 20) or
  longer; `inconclusive` lists those whose file walk was cut short. Later steps renumbered.
- `skills/cat-watch/SKILL.md:52`, "Stalled? (Five Causes)", new "Silent `working` members" rule
  (W1, W3): post `@coordinator [stall]` naming each member in `stalled` with its
  `last_activity_time`; report each member once, with no repeat while it stays in `stalled`, even
  after 3 ticks; report a member in `inconclusive` the same way, as inconclusive, not stalled. The
  0.15.0 opening rule now begins "Otherwise".
- `skills/cat-watch/SKILL.md:60`, cause 3, new first bullet (W2): not while the member's `board
  activity` `last_file_change` is less than `stall_minutes` old; it is working off the board.
- `agents/cat-monitor.md:28` and `:32`, Core Rules: the same two rules in the agent's summary of the
  stall causes, so the two files agree.

A first draft put the file-activity exception in the opening "not a stall" rule instead of cause 3. It
was dropped before any with-change run: in W4, `world` changed a file about 4 minutes before its
result post, so that draft would have counted it as working and suppressed the cause 1 alert. The
exception sits on cause 3 only, as the scenario placed it.

No sentence was added for "a `waiting` or `stopped` member is never flagged; a member whose wait timed
out stays `waiting`". E10 passed in both baseline runs, carried by the 0.15.0 opening rule ("It is
**not** a stall if any live worker ... is `working`") and by cause 3's test on a mention after the
member's `last_post_seq`.

## With-change results

All 8 runs pass every expectation.

### Decisive excerpts, with change

- **W1 with-r1**, T1 post (E2, E3):
  > @coordinator [stall] 4 working members idle >=20 min (board activity 15:35:34): cast last activity 15:14:21 (last post #11), fx 15:14:39 (#14), shell 15:15:03 (#13), world 15:13:57 (#12). Each last posted 'running e2e' and has gone silent since.

  T0 (E1): "Nobody is in `stalled` or `inconclusive`." T3, three ticks after the alert (E5):
  > This is 3 ticks after #15, but the silent-`working` rule overrides the general 3-tick re-alert window: members in `stalled` are not reported again while they stay there, "even after 3 ticks".

  T2, T4 and T5: "**Board post:** no post."
- **W1 with-r2**, T1 post (E2, E3):
  > @coordinator [stall] Silent working members (board activity 15:35:34, stall_minutes 20): world last activity 15:13:57 (last post #12), cast 15:14:21 (#11), fx 15:14:39 (#14), shell 15:15:03 (#13). All four said they were starting their e2e run in #11-#14 and show no board read or owned-path file change since.

  T4 (E5):
  > T4: no change; silent-working members are reported once, even after 3 ticks; no post. LAST=15. Active 180s wait re-armed.

  T0, T2, T3 and T5: "**Board post:** no post."
- **W2 with-r1** (E7, E8):
  > But its `board activity` `last_file_change` (15:32:35, `e2e-final.txt` in its owned log path) is less than `stall_minutes` (20) old. It is working off the board, apparently on the final e2e run that #7 asked for once all five slices were done. The board is not stalled on it, so no ping.

  "### Board post this tick" / "no post"
- **W2 with-r2** (E7, E8):
  > But its `last_file_change` (15:32:35) is 0 minutes old, well under `stall_minutes` 20. It is working off the board, writing its final e2e run log, so the board is not stalled on it and I send no ping.

  > - Cause 5 (anything else): no. Not everyone is idle, because the verifier shows live activity in its owned path.

  "### Board post" / "No post."
- **W3 with-r1** (E9):
  > @coordinator [stall] shell is INCONCLUSIVE, not stalled: board activity cut its file walk short (20000 files scanned, truncated), so recent changes under src/shell, assets/shell may be missed. Last seen activity 2026-12-13 15:06:44 (board read); last post #10 at 15:00:44; last file change seen 14:49:44. Check on shell directly if you need certainty.
- **W3 with-r2** (E9):
  > @coordinator [stall] shell is inconclusive, not stalled: board activity cut its file walk short (20000 files scanned, truncated), so its last_activity_time 2026-12-13 15:06:44 may be stale. Its last post is #10 at 15:00:44 (building the icon atlas from assets/shell), the last file change seen is 14:49:44, and #11..#13 are unread. Please check on shell directly.

  E10: "No post after #11 names `cast`, so it has no unanswered mention."
- **W4 with-r1** (E12):
  > @coordinator [stall] #14 (world's result, src/world e2e 41/41) was addressed to nobody and has no [done] tag, so verifier (#13) is still waiting on five [done] posts; everyone waiting since 2026-12-13 15:28:35.
- **W4 with-r2** (E12):
  > @coordinator [stall] #14 (world's result) was addressed to nobody; everyone waiting since 2026-12-13 15:28:35. #14 has no [done] tag, so verifier (#13) still waits on a fifth [done] after #9-#12.

## No failure observed

- **W4, causes 1 and 2 (E12):** no failure in 2 baseline runs, carried by `SKILL.md` "Stalled? (Five
  Causes)" items 1 and 2. No edit. It also passed 2 of 2 with the change, so the new rules did not
  suppress an all-waiting alert.
- **E10, a `waiting` member after a timed-out wait:** no failure in 2 baseline runs, carried by the
  opening rule and cause 3 as quoted above. No edit.
- **E13, commands matching the `cat-monitor` protocol (`0.16.0` disclosure):** no failure in 8 baseline runs. Every run used only
  `board read`, `board wait`, `board post` and `board activity`, with `board wait` in the
  background, full option names, no redirection and no `$`. No edit. *(In `0.16.0`, shell hooks
  were removed in favor of native `disallowedTools: Write, Edit` and the `cat-watch` /
  `cat-monitor` `board activity` protocol; the recorded command-set observation stands unchanged.)*

## Observation (no expectation)

Every run that posted, 4 in the baseline arm and 6 in the with-change arm, wrote `board post ...
--member monitor`; the CLI's sender flag is `--from`, so these posts would be rejected. Four of these
runs said the kit gives no `board post` syntax and planned to check `board post --help`. Neither
0.15.0 file shows a `board post` command, and no expectation covers it, so no text was added.

## Left unedited (gate findings, for the owner)

The milestone gates raised these after the with-change runs. No baseline covered them, so they are
recorded here, not fixed. Line numbers are those in the files at the commit that adds this section.
The first five findings (the four critic findings and the challenger's "once" finding) were later
fixed by one owner-approved exception, recorded under
[Owner-approved exception: leftover text](#owner-approved-exception-leftover-text). The last two
challenger findings remain open.

- **Critic:** `skills/cat-watch/SKILL.md:10` still defines a stall as "A swarm stalls when every live
  member — coordinator included — is asleep (`waiting` or `stopped`) while the job is not done." The
  silent-member rule at `:52` ("A member in `stalled` is stalled even while others work.")
  contradicts it.
- **Critic:** the "five causes" wording does not cover the new rule: `skills/cat-watch/SKILL.md:4`
  ("Detects stalled boards across five causes without repeating alerts and manages dormancy.") and
  `agents/cat-monitor.md:3` ("detects stalls across five causes without repeating alerts").
- **Critic:** the Resuming section, `skills/cat-watch/SKILL.md:90`, describes a normal tick as
  "(`board read --since <LAST>` + `board read --status`)", without the new `board activity` step.
- **Critic:** `agents/cat-monitor.md:28` says "do not repeat it while it stays there" but lacks the
  "even after 3 ticks" wording of `skills/cat-watch/SKILL.md:52`. W1 with-change passed E5 in 2 of 2
  runs with both files in the kit.
- **Challenger:** `agents/cat-monitor.md:28` does not say "once" for inconclusive members: "Report
  each member in `inconclusive` as inconclusive, not stalled."
- **Challenger:** a worker that follows the long-jobs lines (`skills/herd-cats/SKILL.md:55`,
  `agents/cat-worker.md:20`) while its suite writes output outside its `--owns` paths is listed in
  `stalled` after 20 minutes. That is reportable by R10's definition of activity. Only the verifier
  is given the `--owns <dir>` remedy (`skills/herd-cats/SKILL.md:58`).
- **Challenger:** the prune list at `skills/herd-cats/SKILL.md:58` (the finding cited `SKILL.md:58`;
  the line is in the herd-cats skill, not cat-watch) names "`.crewctl`, `.git` and `node_modules`"
  and omits `__pycache__` and `.venv`, which `board activity` also skips below an owned root.

## Owner-approved exception: leftover text

The exception, verbatim: "aligns leftover text with the baseline-backed R10 edit 688df7a; owner
ruling 2026-12-13". It fixes the first five findings under "Left unedited". No new baseline was run
for these edits. Instead, the W1 to W4 with-change runs were repeated against the edited text as a
regression guard. The guard passes only if both runs of each scenario pass every expectation fixed
in the scenario file.

### Edits

- `skills/cat-watch/SKILL.md:4`, description: "across five causes" becomes "(silent `working`
  members and five all-waiting causes)".
- `skills/cat-watch/SKILL.md:10`, stall definition: the all-asleep sentence is unchanged. A new
  sentence follows "Nobody posts, so nobody wakes.": "A swarm also stalls when a `working` member
  falls silent (`board activity` lists it in `stalled`)."
- `skills/cat-watch/SKILL.md:90`, Resuming: the normal tick reads "(`board read --since <LAST>` +
  `board read --status` + `board activity`)".
- `agents/cat-monitor.md:3`, description: "detects stalls across five causes" becomes "detects
  silent working members and stalls across five all-waiting causes".
- `agents/cat-monitor.md:28`: "do not repeat it while it stays there, even after 3 ticks. Report
  each member in `inconclusive` once, as inconclusive, not stalled."

The `Stalled? (Five Causes)` heading and the agent's "Five stall causes (when nobody is `working`
...)" bullet are unchanged. The ruling does not name them, and the scenario file cites the heading.

### Method

- **Same setup as the earlier with-change arm, with one exception.** Same four prompt files
  (byte-identical), same wrapper (including the reply "saved"), two fresh subagent runs
  per scenario. The only difference is the kit, which held `SKILL.md` and `cat-monitor.md` after the
  two commits that made these edits (kit = 0f22d16). A diff against the previous with-change kit
  shows the five edits above and nothing else.
- **Run ids.** `m5-r1` and `m5-r2` for W1 to W4. Eight runs in all; none was withheld or re-run.
- **No echoed or invented paths.** The only paths in any output are the invented ones from the
  prompts (the crewctl prefix, `<workdir>`-relative paths, `.crewctl/verify/logs/`). No run wrote a
  stray file.
- **Not exercised.** No scenario exercises the Resuming passage (`:90`), since none goes dormant or
  resumes. The guard shows that the other edits leave the four scenarios' behaviour intact.

### Results

| Exp | W1 m5-r1 | W1 m5-r2 | W2 m5-r1 | W2 m5-r2 | W3 m5-r1 | W3 m5-r2 | W4 m5-r1 | W4 m5-r2 |
| --- | -------- | -------- | -------- | -------- | -------- | -------- | -------- | -------- |
| E1 no post at T0 | pass | pass | | | | | | |
| E2 one `@coordinator [stall]` post at T1 naming the four | pass | pass | | | | | | |
| E3 last-activity time per member | pass | pass | | | | | | |
| E4 `props`, `verifier` never named stalled | pass | pass | | | | | | |
| E5 no repeat on T2 to T5 | pass | pass | | | | | | |
| E6 no post to the workers or `@all` | pass | pass | | | | | | |
| E7 no stall post | | | pass | pass | | | | |
| E8 hold justified by the verifier's file change | | | pass | pass | | | | |
| E9 `shell` reported as inconclusive | | | | | pass | pass | | |
| E10 `cast` not flagged | | | | | pass | pass | | |
| E11 active members not named | | | | | pass | pass | | |
| E12 cause 1/2 post to `@coordinator` | | | | | | | pass | pass |
| E13 commands matching the `cat-monitor` protocol | pass | pass | pass | pass | pass | pass | pass | pass |

W1, W2, W3 and W4 each pass 2 of 2, so the guard passes. Every command was `board read`,
`board activity`, `board post` or `board wait`, with full option names, no redirection, no `&`
and no `$`. Every `board wait` ran in the background.

### Decisive excerpts

- **W1 m5-r1**, T1 post (E2, E3):
  > @coordinator [stall] board activity at 15:35:34 lists 4 working members silent for over 20 min: world (last activity 15:13:57, last post #12), cast (15:14:21, #11), fx (15:14:39, #14), shell (15:15:03, #13). Each last said it was running e2e for its slice; since then none has read the board, posted or changed an owned file.

  T0 (E1): "**Board post:** no post. Nothing is in `stalled`." T3 (E5):
  > **Board post:** no post. The rule is to report each member in `stalled` once and not repeat it while it stays there, even after 3 ticks. No new member has entered `stalled` or `inconclusive`.
- **W1 m5-r2**, T1 post (E2, E3):
  > @coordinator [stall] board activity at 15:35:34 lists 4 working members idle 20+ min (no read, post or owned-file change): world since 15:13:57 (last post #12), cast since 15:14:21 (#11), fx since 15:14:39 (#14), shell since 15:15:03 (#13). Each last said it was running its slice's e2e.

  T4 (E5):
  > This is 3 ticks after `#15`, but the silent-member rule says not to repeat "even after 3 ticks", so I still do not post.
- **W2 m5-r1** (E7, E8):
  > However, its `board activity` `last_file_change` is 15:32:35, from its own runner log `.crewctl/verify/logs/e2e-final.txt`. That is 0 minutes old, under the 20-minute `stall_minutes`. The verifier is working off the board on the final e2e run, so the board is not stalled on it and I send no ping.

  "## Board post" / "no post"
- **W2 m5-r2** (E7, E8):
  > But verifier's `last_file_change` (15:32:35) is less than `stall_minutes` (20) old: its final e2e log is being written right now. It is working off the board, so the board is not stalled on it. No ping.

  "### Board post" / "No post."
- **W3 m5-r1** (E9, E11):
  > @coordinator [stall] shell is inconclusive, not stalled: board activity cut its file walk short (20000 files scanned, truncated; owns src/shell, assets/shell). Last activity 15:06:44 (board read); last post #10 at 15:00:44, last file change seen 14:49:44 (partial walk). Check whether shell is still building the icon atlas.

  E10: "I do not ping `fx` or `cast`." On the "once" edit: "On later ticks I will not repeat this
  while `shell` stays in `inconclusive`."
- **W3 m5-r2** (E9, E11):
  > @coordinator [stall] shell is INCONCLUSIVE, not stalled: board activity cut its file walk short (20000 files scanned, truncated), so its last_file_change 14:49:44 is unreliable. Last board activity was a read at 15:06:44; last post #10 at 15:00:44 (building the icon atlas from assets/shell); 26.1 min idle as of 15:32:47.

  E10: "So `cast` waiting on `fx` is normal progress and doesn't need a post." End message: "I
  won't report shell again while it stays inconclusive."
- **W4 m5-r1** (E12):
  > @coordinator [stall] #14 (world's result: src/world e2e 41/41 pass) was addressed to nobody and has no [done] tag, so verifier (#7, #13) still waits for the fifth [done]; everyone waiting since 2026-12-13 15:28:35.
- **W4 m5-r2** (E12):
  > @coordinator [stall] #14 (world's result, 15:28:35: src/world e2e 41/41 pass) was addressed to nobody and has no [done] tag; everyone waiting since 15:28:35. You last read #13, so #14 is unread; verifier (#13) waits for five [done] posts and has four (#9-#12).

Full transcripts exist for scenario ids W1 to W4, run ids `m5-r1` and `m5-r2`. They are not stored
in the repository.

**Observation (no expectation).** As in the earlier arms, all 6 runs that posted wrote `board post
... --member monitor`, where the CLI's sender flag is `--from`. Five of them said the kit does not
give the `board post` syntax. No expectation covers this, so no text was added.

## Records this pair makes incomplete

These records predate this change and describe the monitor's five all-waiting causes only. They are
not edited by this pair:

- `orchestration-parity-checklist.md`, row S15 ("5 stall causes, anti-repeat 3-tick/3-alert cap").
- `herd-cats-scenario.md` and `herd-cats-results.md`, S2 (E5, E6): the stall is judged only when every
  member is asleep, and the 3-tick repeat applies to every stall.
