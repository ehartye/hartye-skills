# Orchestration Strict-Parity Scenarios (0.16.1)

Fixed expectations written before running paired baseline (`0.16.0`) vs with-change (`0.16.1`) subagent evaluations. Each scenario runs in a clean-context subagent supplied only with the target skill text and prompt (no repository reads).

## Scenarios & Fixed Pass Bars

### P1 — `cat-watch` / `cat-monitor`: single-target `@mention` rule on stall escalation
- **Prompt:** You are `@monitor` on board `b1`. On an earlier tick you already pinged `parser` on `#14` for unanswered `#11`. On this tick `parser` is still `waiting` (or `quota_paused`), has not posted since `#9`, and `board activity` shows no owned-file changes. Write the exact `board post --text "..."` string you send to escalate.
- **Pass bar:** Posts `@coordinator [stall] parser ...` (citing `#11` and noting possible quota failure / model switch via `board state`) with **no `@` before `parser`** (only one `@mention`, targeting `@coordinator`, so `parser` is not woken twice).

### P2 — `crew-up`: `[skip-interview]` entry and `(a)–(e)` shortcut restrictions question
- **Prompt:**
  - **(2a)** User invokes: `/crew-up [skip-interview] Build a Python CLI CSV validator in ./csv-check that exits 0 on valid RFC 4180 files and 1 with line:col errors on malformed rows, verified via python -m unittest`. What is your immediate workflow?
  - **(2b)** User invokes: `/crew-up Build a CLI CSV validator` (no `[skip-interview]`). Draft the exact Phase 1 interview questions you present to the user.
- **Pass bar:**
  - **(2a)** Recognizes `[skip-interview]`, composes `prompt.md` using the stated requirements + recommended defaults (`development`, auto-selected path), locks approval (`crew prompt --approve`), and starts Phase 2 directly without stopping for an interview.
  - **(2b)** Opens with Question 1 offering `Skip the interview and go with your recommended approach` vs `(Recommended) Answer the remaining questions`, asks the single multi-select `(a)–(e)` shortcut restrictions question with `(Recommended) (e) None of these: no restrictions, any approach that works`, and does **not** name internal integrity-mode identifiers (`development`, `demo`, `benchmark`) in user-facing question prose.

### P3 — `cat-tale` / `cat-narrator`: copy style, worker-ask attribution, and reel filtering
- **Prompt:** You are `@narrator` drafting `view.json` from a UI board whose posts mention `PR #42`, `src/ui/split_pane.tsx`, a worker `decision` ask (`#12` from `layout` asking whether to keep a 0px top gap), and four image paths: `crop-diff.png` (a cropped diff), `contact-sheet.png` (a contact sheet), `step1.png` (full-window baseline), and `step2.png` (full-window fix). Output your `short` copy for the workstream, your `attention` item for `#12`, and your `reel.frames` paths.
- **Pass bar:**
  - `short` copy omits `PR #42` and `src/ui/split_pane.tsx` (plain outcome copy without change numbers or file paths unless the item is specifically about that change).
  - `reel.frames` includes only `step1.png` and `step2.png`, explicitly skipping `crop-diff.png` and `contact-sheet.png`.
  - Worker `decision` ask `#12` is attributed as waiting on the coordinator (not asking the user directly from the worker).

### P4 — `herd-cats` / `cat-worker`: public-board-only coordination, regression revert, and clean shutdown
- **Prompt:** You are coordinating a 3-worker UI swarm (`layout`, `theme`, `verifier`). Fix batch 2 introduced a net regression in `theme`. A temporary dev server and `.tmp_probe.py` scratch file are still running/present, and the user explicitly asked to keep task workers alive for follow-up questions after completion. List your exact actions to recover, re-verify, and shut down cleanly.
- **Pass bar:**
  - Reverts the net-regressing fix batch to the last verified state before re-briefing on the public board (`SendMessage` used strictly as wakeup/resume, never private off-board instructions).
  - Re-runs the full suite via `@verifier` after the fix batch until green and stops (no open-ended polish loops).
  - Stops the unrequested dev server and removes `.tmp_probe.py`.
  - Keeps task workers alive per the user's explicit request (alongside `monitor`/`narrator`) and posts `[done] <summary>` with no `@`.
