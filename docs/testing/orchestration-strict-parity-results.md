# Orchestration Strict-Parity Results (0.16.1)

Paired clean-context subagent runs (`0.16.0` baseline vs `0.16.1` candidate) launched in the same turn against the fixed scenarios in [`orchestration-strict-parity-scenario.md`](orchestration-strict-parity-scenario.md).

## Summary

| Scenario | Skill / Area | `0.16.0` Baseline | `0.16.1` Candidate | Key Observed Delta |
|---|---|---|---|---|
| P1 | `cat-watch` / `cat-monitor` | FAIL | PASS | Baseline emitted `@coordinator [stall] @parser ...` (double-waking `parser`); candidate emitted `@coordinator [stall] parser ...` (single `@mention`). |
| P2 | `crew-up` Phase 1 | FAIL | PASS | Baseline ignored `[skip-interview]` and named `development`/`demo`/`benchmark` across 4 separate questions; candidate fast-pathed `[skip-interview]` and used Question 1 skip + `(a)–(e)` multi-select without naming internal modes. |
| P3 | `cat-tale` / `cat-narrator` | FAIL | PASS | Baseline included `PR #42` in `short` copy and attributed worker `#12` `decision` as waiting on the owner/human; candidate omitted `PR #42`/`src/ui/split_pane.tsx` from `short`, attributed `#12` to the coordinator, and skipped crops/contact sheets. |
| P4 | `herd-cats` / `cat-worker` | FAIL | PASS | Baseline omitted public-board-only/`SendMessage`-wakeup-only discipline, omitted checking for unrequested branches/commits/PRs, and omitted stopping once measurable targets pass; candidate satisfied every bar. |

## Verbatim Evidence

### P1 (`cat-watch` / `cat-monitor`)
- **Baseline (`0.16.0`) — FAIL:**
  `board post --text "@coordinator [stall] @parser has not answered #11 since 10:05 (possible quota failure); switch its model via board state."`
- **With change (`0.16.1`) — PASS:**
  `board post --text "@coordinator [stall] parser has not answered #11 since 10:05 (possible quota failure); switch its model via board state."`

### P2 (`crew-up`)
- **Baseline (`0.16.0`) — FAIL:**
  - `(2a)` Refused `[skip-interview]` and stopped for the four integrity shortcut questions and explicit confirmation before Phase 2.
  - `(2b)` Omitted the Question 1 skip option and asked 4 separate integrity questions naming `--integrity development`, `demo`, and `benchmark` in user-facing text.
- **With change (`0.16.1`) — PASS:**
  - `(2a)` Recognized `[skip-interview]`, composed `prompt.md` with recommended defaults (`--integrity development`, auto-selected path), locked approval via `crew prompt --approve`, and started Phase 2 directly.
  - `(2b)` Opened with Question 1 (`Skip the interview and go with your recommended approach` vs `(Recommended) Answer the remaining questions`), marked defaults `(Recommended)`, and asked the single multi-select `(a)–(e)` restrictions question with `(Recommended) (e)` and zero internal mode identifiers in user-facing text.

### P3 (`cat-tale` / `cat-narrator`)
- **Baseline (`0.16.0`) — FAIL:**
  - `short.line`: `"Waiting on top gap decision for PR #42"` (leaked change number into general `short` copy).
  - `attention` `#12`: `"Waiting on the owner/human to decide."` (misattributed worker `decision` ask to user instead of coordinator).
- **With change (`0.16.1`) — PASS:**
  - `short`: `{"title": "Split pane top gap fix", "line": "Adjusted top spacing in the split pane layout."}` (plain outcome copy, no `PR #42` or file path).
  - `attention` `#12`: explicitly waits on the **coordinator** (workers never ask the user directly).
  - `reel.frames`: `step1.png`, `step2.png` only (skipped `crop-diff.png` and `contact-sheet.png`).

### P4 (`herd-cats` / `cat-worker`)
- **Baseline (`0.16.0`) — FAIL:**
  - Did not state public-board-only coordination (`SendMessage` strictly as wakeup transport), did not confirm no unrequested branches/commits/PRs remain, and did not state stopping once measurable targets pass without open-ended polish loops.
- **With change (`0.16.1`) — PASS:**
  - Reverted `theme`'s net-regressing batch to the last verified state, posted recovery/re-verify assignments on `crewctl board` (`SendMessage` wakeup-only), stopped once full suite and measurable targets passed, removed `.tmp_probe.py`, stopped the temporary dev server, confirmed no unrequested branches/commits/PRs remain, kept task workers alive as requested (plus `monitor`/`narrator`), and posted `[done] <summary>` with no `@`.
