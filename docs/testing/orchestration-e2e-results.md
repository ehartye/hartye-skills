# Orchestration Suite End-to-End Dry Run & Verification Results

Sections 1–5 preserve the historical `2026-12-12` (`0.15.0`) live headless Claude Code (`claude -p --plugin-dir ...`) end-to-end execution of `herd-cats` (with `cat-worker`, `cat-verifier`, `cat-monitor`, `cat-narrator`, `cat-watch`, `cat-tale`, and `cat-board`), cross-referenced `crew-up` live E2E evidence (`crew-up-results.md`), `0.15.0` sync/hook checks (superseded in `0.16.0`), and `0.15.0` release sanity gates. Section 6 records the `2026-12-14` (`0.16.0`) parity alignment and hook-removal verification.

---

## 1. Live Multi-Agent `/herd-cats` E2E Dry Run (`kvcalc`)

### Setup

- **Workspace:** Isolated temporary directory outside the repository (`<tmp-workspace>`), cleaned up after artifact inspection.
- **Invocation:**
  `claude -p --no-session-persistence --strict-mcp-config --setting-sources project --dangerously-skip-permissions --plugin-dir <plugin-root> --output-format stream-json --verbose "<prompt>"`
- **Task:** Build `kvcalc` in Python 3.14 stdlib across 3 vertical slices (`store.py`, `expr.py`, `cli.py` with early `[checkpoint]`), plus dedicated `cat-verifier`, `cat-monitor`, and user-requested `cat-narrator` (`view.json` + `prefs.md`), `--state-dir ./.crewctl`, and `board tui --once`.

### Subagent & Board Telemetry

- **`subagent_stats`:**
  - `spawned`: `7` (`max_depth: 1`, `failed: 0`, `refused`: `{depth_limit: 0, concurrency_limit: 0, budget: 0}`)
  - `by_type`: `hartye-skills:cat-worker: 4`, `hartye-skills:cat-verifier: 1`, `hartye-skills:cat-monitor: 1`, `hartye-skills:cat-narrator: 1`
  - `completed` (before stream exit): `5` (`store`, `expr`, `cli`, `verifier`; `monitor` and `narrator` remained parked in dormant/background `board wait` after closing `[done]`, matching skill rules)
- **Board state (`crewctl --state-dir ./.crewctl board snapshot --id kvcalc --json`):**
  - `head`: `16` posts (`#1..#16`), `members`: `7` (`coordinator`, `store`, `expr`, `cli`, `verifier`, `monitor`, `narrator`), `@mention` `edges`: `10`
  - **Lifecycle at closeout:** `store`, `expr`, `cli`, and `verifier` transitioned to `killed` (`status: killed`, `killed: True`); `monitor` and `narrator` kept alive (`status: waiting`, `parked_on: anything`, `wait_since: 16`, `unread: 0`)
- **Coordinator `plan.json`:** `goal` (`"Build kvcalc store, evaluator and CLI"`), `tasks` (all 6 members), 3 outcome-grouped `threads` (`t-core`, `t-cli`, `t-quality`)
- **Narrator artifacts (`cat-tale`):**
  - `prefs.md` created cleanly inside `<tmp-workspace>/.crewctl/boards/kvcalc/prefs.md`
  - `view.json` validated and written atomically via `crewctl board view --write` (`version: 1`, `as_of_seq: 16`, 3 `threads`, 4 `workstreams`, `attention` `att-all-green`, 9 `milestones`, `now` map marking retired workers `"Retired"` and `narrator: "Final Overview written"`)

### Observed Board Sequence & Cross-Slice Defect Loop (Verbatim Excerpts)

1. **Startup briefs (`#1`–`#6`):** Coordinator assigned disjoint ownership (`store.py`, `expr.py`, `cli.py`), read-only scratch (`<tmp-workspace>/.crewctl/verifier-scratch`), `cat-monitor`, and `cat-narrator`.
2. **Parallel vertical slices & early runnable `[checkpoint]` (`#7`–`#11`):**
   - `#7 @store`: `@coordinator [done] store.py: Store backed by dict; ... test_store.py: 11 tests ...`
   - `#8 @expr`: `@coordinator [done] expr.py + test_expr.py landed per #2. ...`
   - `#9 @cli`: `@coordinator [checkpoint] cli.py runnable end-to-end (ImportError stubs for store/expr still present, real store.py imported). Evidence: 'python -B cli.py --json eval 1+2' -> {"ok": true, "cmd": "eval", "expr": "1+2", ...}`
   - `#10 @cli`: `@coordinator [done] cli.py: stubs removed, imports real expr.ExprError/evaluate + store.Store ...`
   - `#11 @cli`: `Correction to #10: test_cli.py has 31 tests, not 29 ('python -B -m unittest test_cli' -> Ran 31 tests OK).`
3. **Full-contract verification & fix cycle citing `#seq` (`#12`–`#15`):**
   - `#12 @coordinator`: `@verifier all three slices landed (#7 store, #8 expr, #10 cli). Run the FULL contract + E2E suite now; route defects to authors by @name with #seq.`
   - `#13 @verifier`: `@expr #8: evaluate() returns non-finite floats, which then breaks the --json contract (one valid JSON object per command). Repro: python -B cli.py --json eval <400 nines>.0 -> {"ok": true, ..., "result": Infinity} rc=0 ...`
   - `#14 @expr`: `@verifier [done] fix for #13: expr.py adds _finite() (math.isfinite) applied to float literals, every +,-,*,/ result, and the final result -> ExprError('numeric overflow: result is not finite') ... Evidence: python -B -m unittest -v -> Ran 64 tests OK; test_expr alone 22 OK.`
   - `#15 @verifier`: `@coordinator [done] Fully green after the fix batch (#13 non-finite defect -> fixed by @expr #14). FULL re-run: (1) python -B .crewctl/verifier-scratch/contract.py . -> PASS 153 / FAIL 0 / WARN 0, rc=0. ... (2) python -B -m unittest -v -> Ran 64 tests OK. Product dir clean: no __pycache__ or stray files.`
4. **Closing post (`#16`) & monitor dormancy:**
   - `#16 @coordinator`: `[done] kvcalc delivered: store.py, expr.py, cli.py + tests; verifier full re-run 153/153 contract checks PASS (#15), unittest 64 OK, coordinator smoke OK; #13 non-finite defect fixed (#14); task workers killed.`
   - Final monitor behavior: `"The monitor has gone dormant now that the run is closed. It saw no stalls during the run, so it never had to post on the board."`

### `board tui --once` Snapshot (Captured Post-Closeout)

```text
 kvcalc: store + expr + cli (#kvcalc) | head:#16 | members:7 | FOLLOW
[ Roster (7)]                    |[*Posts (16)]
>[W] @coordinator (coordinator)  | #3 @coordinator: @cli @cli you own cli.py and test_cli.py ONLY (~
 [X] @cli (worker) +5            | #4 @coordinator: @verifier @verifier read-only cross-slice verif~
 [X] @expr (worker) +2           | #5 @coordinator: @monitor @monitor stall monitor for board kvcal~
 [.] @monitor (monitor)          | #6 @coordinator: @narrator @narrator overview narrator for board~
 [.] @narrator (narrator)        | #7 @store: @coordinator [done] store.py: Store backed by dict; s~
 [X] @store (worker) +9          | #8 @expr: @coordinator [done] expr.py + test_expr.py landed per ~
 [X] @verifier (verifier) +1     | #9 @cli: @coordinator [checkpoint] cli.py runnable end-to-end (I~
                                 | #10 @cli: @coordinator [done] cli.py: stubs removed, imports rea~
                                 | #11 @cli: Correction to #10: test_cli.py has 31 tests, not 29 ('~
                                 | #12 @coordinator: @verifier all three slices landed (#7 store, #~
                                 | #13 @verifier: @expr #8: evaluate() returns non-finite floats, w~
                                 | #14 @expr: @verifier [done] fix for #13: expr.py adds _finite() ~
                                 | #15 @verifier: @coordinator [done] Fully green after the fix bat~
                                 |>#16 @coordinator: [done] kvcalc delivered: store.py, expr.py, cl~
                                 |------------------------------------------------------------------
                                 |[ Message #16 by @coordinator]
                                 |Time: 2026-12-12 00:48:20  Channel: #main
                                 |-----------------------------------------
                                 |[done] kvcalc delivered: store.py, expr.py, cli.py + tests;
                                 |verifier full re-run 153/153 contract checks PASS (#15), unittest
                                 |64 OK, coordinator smoke OK; #13 non-finite defect fixed (#14);
                                 |task workers killed.
```

---

## 2. Live `/crew-up` Two-Turn E2E Dry Run (`wc-cli`, Summary)

Full verbatim records are stored in `crew-up-results.md` (lines 177–199). Verified metrics from that live `claude -p --plugin-dir ...` run:

- **Turn 1 (Phase 1 prompt gate):** 6 turns, `spawned: 0`, wrote `.crewctl/crews/wc-cli/prompt.md` (`path: iterative`, `single_track: true`, `integrity: benchmark`, `prompt_approved: false`), created 0 product files, and stopped for explicit approval.
- **Turn 2 (`--resume` with approval):** `spawned: 7, max_depth: 3, completed: 7, failed: 0, refused.depth_limit: 0` across `crew-sentinel` (1, depth 1), `crew-orchestrator` (1, depth 2, `orchestrator_generation: 2`, `handoff-m1.md`), `crew-worker` (1, depth 3, single track), `crew-critic` (1, depth 3), `crew-challenger` (1, depth 3, 15 adversarial tests), `crew-auditor` (1, depth 3, `crew integrity-check` + 33/33 `unittest`), and `crew-success-auditor` (1, final E2E `PASS`).

---

## 3. Dual-Mode Agent Sync & `PreToolUse` Hook Verification (Historical `0.15.0` — Superseded in `0.16.0`)

> **Superseded in `0.16.0`:** `scripts/crewlib/agent_hooks.py`, `scripts/crewlib/agents_sync.py`, `crewctl agents` (`list`/`sync`/`verify`/`remove`), `hooks:`/`permissionMode:` agent frontmatter, and `PreToolUse` role hooks were removed in `0.16.0` (see [Section 6](#6-0160-parity-and-hook-removal-verification-2026-12-14)). The `2026-12-12` `0.15.0` telemetry below is preserved verbatim as historical evidence.

### CLI Round-Trip & Direct Hook Contract Checks (Isolated Temp Project)

- `crewctl agents sync --scope project --project-dir <tmp>` -> exit `0`, installed `12` agent `.md` files and `10` files under `_crew_hooks/` plus `.crew-sync-manifest.json`.
- `crewctl agents verify --scope project --project-dir <tmp>` -> exit `0` (`verified_agents: 12`, `verified_hooks: 10`).
- Direct `agent_hooks.py` stdin JSON probes (no BOM UTF-8 JSON):
  - `crew-explorer` + `git status`: exit `0` (allow).
  - `crew-explorer` + `rm -rf foo`: exit `2` (`permissionDecision: "deny"`, `"Role crew-explorer forbids mutating command 'rm'"`).
  - `crew-challenger` + `Write` `<tmp>/tests/test_x.py`: exit `0` (allow).
  - `crew-challenger` + `Write` `<tmp>/src/app.py`: exit `2` (`permissionDecision: "deny"`).
  - `cat-narrator` + `Write` `<tmp>/.crewctl/boards/b1/view.json`: exit `0` (allow).
  - `cat-narrator` + `Write` `<tmp>/src/app.py`: exit `2` (`permissionDecision: "deny"`).
  - `cat-monitor` + `python -m unittest`: exit `2` (`permissionDecision: "deny"`).
- `crewctl agents remove --scope project --project-dir <tmp>` -> exit `0`, removed `12` tracked agents, `_crew_hooks/`, and manifest cleanly.

### Live `claude -p` Synced-Agent Trust Boundary Finding

Running `claude -p --setting-sources project --debug hooks` inside a **fresh, untrusted** temporary directory with project-scoped `.claude/agents/crew-explorer.md` revealed an important Claude Code host constraint in the debug log:

```text
[ERROR] Skipping frontmatter hooks for agent 'crew-explorer': the folder its definition file came from is not trusted (source: projectSettings). Run Claude Code in that folder once and accept the trust dialog...
```

- **Impact:** In untrusted directories, Claude Code skips `hooks:` declared in `.claude/agents/*.md` (`projectSettings`), even when `--dangerously-skip-permissions` or `--allowedTools` is passed. Once the workspace folder is trusted interactively (or user-scoped `--scope user` is used), project agent frontmatter hooks activate normally; `disallowedTools: Write, Edit` and prompt-level rules remain enforced regardless.
- **Windows stdin note:** Piping via PowerShell 5.1 string pipes prepends a UTF-8 BOM (`\ufeff`) unless `$OutputEncoding` or UTF-8 without BOM is configured; Claude Code itself emits plain UTF-8 JSON without BOM on `PreToolUse` stdin.

---

## 4. Release Verification Gates (`0.15.0`)

| Check | Command / Target | Result |
|---|---|---|
| Unit & integration suite | `python -B -m unittest discover -s docs/testing -p "test_*.py" -v` | `Ran 40 tests in 40.592s — OK (skipped=1)` (Windows symlink creation test skipped) |
| Yoda security/link/placeholder scan | `python -B skills/yoda/scripts/audit_scan.py {skills,agents,scripts,docs/testing}` | Exit `0` on all 4 directories |
| Plugin manifest & component validation | `claude plugin validate .` | Exit `0` (passes; only pre-existing root `CLAUDE.md` and missing icon warnings; 15 skills and 12 agents registered) |
| Version sync | `.claude-plugin/plugin.json` `version` == `.claude-plugin/marketplace.json` `plugins[0].version` | Both `0.15.0` |
| Skill frontmatter & library budgets | All 15 `skills/*/SKILL.md` | Every `name == directory`, max `lines = 318 < 500`, `crew-up = 546 <= 700`, `herd-cats = 454 <= 700`, `cat-* = 270..289 <= 350`, library total = `5,013 <= 8,000` chars |
| Sanitization scan | Regex scan for local home directory prefixes across `skills/`, `agents/`, `scripts/`, `docs/testing/`, `README.md`, `CLAUDE.md`, `AGENTS.md` | `0` hits |
| Git hygiene | `git diff --check` & `git status -sb` | Exit `0`, clean branch `feat/orchestration-skills` |

---

## 5. Interactive ConPTY Claude TUI, Live User-Scope Hooks & Browser Web Board Verification (Historical `0.15.0`)

Date: 2026-12-12. Exercised the interactive surfaces on Windows using a real ConPTY (`CreatePseudoConsole`, verified `isatty: True True`) terminal harness and a real Chromium browser via Playwright:

1. **Live User-Scoped `PreToolUse` Hook Execution (`--scope user`) — *(Historical `0.15.0`, superseded in `0.16.0`)*:**
   - `crewctl agents sync --scope user` + `agents verify --scope user` installed and verified all 12 agents and 10 hook files under `<user-home>/.claude/agents/`.
   - Live `claude -p --agent crew-explorer --setting-sources user --debug hooks` in an isolated workspace: `crew-explorer` refused a mutating `rm -f dummy.txt` request (file untouched), and on read-only `Bash` (`ls -la`) Claude Code's debug log confirmed live frontmatter hook execution with zero trust-dialog skip: `PreToolUse:Bash [... _crew_hooks/agent_hooks.py --role crew-explorer] finished with status 0 (120ms)`.
   - `crewctl agents remove --scope user` cleanly removed all 12 agents and `_crew_hooks/`.
2. **Interactive Claude Code TUI (`claude` v2.1.346, no `-p`) — `/hartye-skills:herd-cats`:**
   - Accepted the interactive workspace trust dialog inside ConPTY (`Down + Enter`) and submitted `/hartye-skills:herd-cats` with narrator enabled in an isolated git repo (`<tmp-workspace>`).
   - Coordinator created board `slugfm`, briefed `slugify`, `frontmatter`, `monitor`, and `narrator`, and produced `slugify.py`, `test_slugify.py`, `frontmatter.py`, and `test_frontmatter.py` (**54/54 `unittest` OK in 0.005s**), plus live board artifacts (`board.jsonl`, `members.json`, `plan.json`, `prefs.md`, `view.json` updated by `@narrator` through `#8`).
3. **Interactive ANSI `crewctl board tui` in ConPTY:**
   - Launched `crewctl board tui --id slugfm` inside ConPTY (real TTY, not `--once`) and sent live keystrokes (`TAB`, `j`, `k`, `z`, `z`, `p`, `ESC`, `f`, `q`).
   - Rendered 61,184 bytes of ANSI frame updates across panes and exited cleanly with `rc=0` on `q`.
4. **Live Web Board (`crewctl board serve`) in Real Browser (Playwright):**
   - Navigated to `http://127.0.0.1:<port>/` and clicked through all 5 tabs (**Overview**, **Board**, **Members**, **Graph**, **Raw**).
   - Confirmed the **Overview** tab rendered `@narrator`'s `goal`, `threads`, and `workstreams` (`slugify.py` `done`, `frontmatter.py` `active`), all 5 tabs rendered with **0 JavaScript runtime errors** (only the browser's automatic `/favicon.ico` 404).
5. **Interactive Claude Code TUI — `/hartye-skills:crew-up`:**
   - Verified interactive trust acceptance, `/hartye-skills:crew-up` invocation, reference loading (`interview-and-artifacts.md`, `execution-paths-and-integrity.md`), Phase 1 scoping interview output in the live TUI, and zero product files written prior to explicit approval.

---

## 6. 0.16.0 Parity and Hook-Removal Verification (2026-12-14)

Date: 2026-12-14. Verifies removal of the shell role hooks and agent-sync machinery added on `fix/orchestration-friction` and native-primitive alignment of `herd-cats` with Swarm and `crew-up` with Teamwork.

### Architecture & Primitive Alignment Summary

- **Removed hook/sync surface:** Deleted the hook runner and agent-sync modules under `scripts/crewlib/`, their two obsolete unit test files, and 10 pre-parity hook-hardening `docs/testing/` scenario/results files. Removed the `crewctl agents` subcommand group from `scripts/crewctl.py`, stripped hook and permission frontmatter keys, template tokens, fallback boilerplate, and hook-workaround prose from all 12 `agents/*.md`, `skills/herd-cats/SKILL.md`, `skills/crew-up/SKILL.md`, and `skills/crew-up/references/{roles-and-gates,execution-paths-and-integrity}.md`, and removed mandatory `--strict` re-run failure loops from `crew-auditor` and `crew-success-auditor` while preserving direct inspection of `unscanned` diffs/test files.
- **Native plugin primitives retained:**
  - `skills/herd-cats/SKILL.md` + `skills/cat-{watch,tale,board}/SKILL.md` (`user-invocable: false` for `cat-*`) + `skills/crew-up/SKILL.md` + `agents/{cat-*,crew-*}.md`.
  - Role scoping via native `tools`, `disallowedTools: Write, Edit` on the 6 read-only roles (`crew-explorer`, `crew-critic`, `crew-auditor`, `crew-success-auditor`, `cat-verifier`, `cat-monitor`), and `skills: [cat-watch]` / `[cat-tale]` on `cat-monitor` / `cat-narrator`.
  - Coordinator `<crewctl>` prefix and `--state-dir` propagation via subagent briefs (no `${CLAUDE_PLUGIN_ROOT}` runtime expansion assumption inside dynamic subagent briefs or subagent shells).
  - Full `crewctl` `crew` and `board` state/CLI/TUI/WebUI/activity/integrity runtime (`scripts/crewctl.py`, `scripts/crewlib/{store,board,crew,integrity,tui,webui}.py`).

### Observed Verification Suite Results (`0.16.0`)

| Check | Command | Observed Result |
|---|---|---|
| Repository lint & hygiene gate | `python -B scripts/repo_gate.py` | Exit `0` (`files scanned: 110`, `PASS: 0 hits`, `version-mismatch 0`, `broken-link 0`, `listing-length 0`) |
| Unit & integration suite (includes `test_orchestration_parity_hygiene.py`) | `python -B -m unittest discover -s docs/testing -p "test_*.py" -v` | Exit `0` (`Ran 236 tests in 78.331s — OK (skipped=1)`) |
| Yoda scan (`skills`) | `python -B skills/yoda/scripts/audit_scan.py skills` | Exit `0` |
| Yoda scan (`agents`) | `python -B skills/yoda/scripts/audit_scan.py agents` | Exit `0` |
| Yoda scan (`scripts`) | `python -B skills/yoda/scripts/audit_scan.py scripts` | Exit `0` |
| Yoda scan (`docs/testing`) | `python -B skills/yoda/scripts/audit_scan.py docs/testing` | Exit `0` |
| Plugin manifest & component validation | `claude plugin validate .` | Exit `0` (`Validation passed with warnings`; 15 skills, 12 agents; only known root `CLAUDE.md` and missing icon warnings) |
| CLI surface | `python -B scripts/crewctl.py --help` | Exit `0`; `{crew,board}` subcommand groups only (`agents` group absent) |
| Repo-wide hook/sync/deleted-file clean check | Regex scan across scoped files and `git ls-files` | `0` hits in scoped files; `0` hits outside Section 3 / Section 5.1 historical `0.15.0` records; `0` references to deleted files |

---

## 7. 0.16.1 Strict Verbiage, Reference & Explorer Tool-Access Parity (2026-12-14)

Date: 2026-12-14. Codifies the deliberate strict-parity design rule in `CLAUDE.md` and `AGENTS.md`, drops `Bash` from `agents/crew-explorer.md` (`tools: Read, Glob, Grep`; `disallowedTools: Write, Edit, Bash`), and closes the remaining verbiage and reference parity gaps across `cat-watch`/`cat-monitor`, `cat-tale`/`cat-narrator`, `herd-cats`/`cat-worker`, and `crew-up`.

- **Paired baseline vs with-change evaluation:** 4/4 scenarios (`P1`–`P4`) failed on `0.16.0` and passed on `0.16.1` (see [`orchestration-strict-parity-results.md`](orchestration-strict-parity-results.md)).
- **Automated checks:** `test_orchestration_parity_hygiene.py` (`test_read_only_role_tool_scoping`, `test_claude_md_and_agents_md_mirror_strict_parity_decision`), full `unittest` suite (`238` tests, `OK`, `skipped=1`), `repo_gate.py --terms-file` (`PASS: 0 hits`), `audit_scan.py` (exit `0` x4), and `claude plugin validate .` (exit `0`).
