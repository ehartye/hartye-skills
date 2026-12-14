# Shared Board, Channels, Addressing, and Sleep/Wake Reference

## CLI Command Surface (`crewctl board`)

Exit codes: `0` success, `1` validation/check refusal, `2` bad CLI usage/missing target, `3` wait timeout, `4` lock timeout. Pass `--state-dir <path>` or `CREWCTL_STATE_DIR` to share one state root across sessions (default: `<cwd>/.crewctl/`).

| Subcommand | Purpose |
| --- | --- |
| `board init [--id <id>] --title "<title>"` | Create `<state_dir>/boards/<id>/` with `members.json` and `board.jsonl` |
| `board title --id <id> --title "<title>"` | Update board title |
| `board add --id <id> --name <n> --brief "..." [--role worker\|verifier\|monitor\|narrator] [--workspace inherit\|share\|branch] [--channels c1,c2] [--fork <m>] [--parent <m>] [--count N \| --tasks t1,t2]` | Add member(s), post `@<name> <brief>` publicly, set `last_read_seq` past startup briefs |
| `board channel --id <id> --op create\|subscribe\|unsubscribe\|list\|archive [--channel <c>] [--topic "..."] [--member <m>] [--actor <a>]` | Manage area channels |
| `board post --id <id> --from <m> --text "..." [--channel <c>]` | Append a board post (defaults to member's first subscribed channel, else `main`) |
| `board read --id <id> [--member <m>] [--since <seq>] [--channel <c\|*>] [--limit N] [--status]` | Read visible posts (advances `<m>`'s `last_read_seq`) or print member status table (`--status`) |
| `board wait --id <id> --member <m> --since <seq> [--mentions-only true\|false] [--timeout 180] [--non-blocking]` | Transition `<m>` to `waiting`, block until matching post (skips control msgs & self-posts), transition to `working` on wakeup or exit `3` on timeout |
| `board state --id <id> --name <m> [--status waiting\|working\|stopped\|killed\|quota_paused] [--parked-on mentions\|anything] [--model <m>] [--activity "..."] [--cascade-helpers]` | Update member lifecycle, model, or kill |
| `board size --files <n> [--targets <n>] [--coupled] [--locked] [--readonly]` | Compute recommended worker count, workspace mode, monitor, and verifier policy |
| `board plan --id <id> (--write <file> \| --read)` | Read/write coordinator `plan.json` for built-in Overview |
| `board view --id <id> (--write <file> \| --read)` | Validate and read/write narrator `view.json` (`< 64 KB`) |
| `board narrator-files --id <id> read-prefs\|write-prefs\|save-default-prefs\|write-html\|save-default-html [--file <p> \| --text <s>]` | Atomic, containment-checked helper for `prefs.md`, `view.html` (`<= 48 KB`), and user defaults |
| `board workspace --id <id> --name <m> create\|land\|cleanup [--repo <p>]` | Create, squash-land, or remove isolated git worktree |
| `board snapshot --id <id>` | Derived snapshot (`messages`, `edges`, `members`, `systemAttention`, `frames`, `view`, `plan`) |
| `board tui --id <id> [--once] [--interval 1.0]` | 3-pane ANSI terminal UI (`Roster`, `Posts`, `Message`) |
| `board serve --id <id> [--host 127.0.0.1] [--port 0] [--open]` | Localhost web viewer (`Overview`, `Board`, `Members`, `Graph`, `Raw`) |

## Channels (`main` + Area Channels)

- Every member is always in `main`. `coordinator`, `monitor`, and `narrator` see every channel (`*`).
- Create channels only when a board exceeds ~8 workers or spans `2+` genuinely independent work areas (avoid one-worker channels).
- Keep area chatter inside its channel (`board post --channel <area>`); reserve `main` (`--channel main`) for coordinator decisions, cross-area asks, and final results.
- Cross-channel addressing:
  - `@name` and `@all` wake targets regardless of channel.
  - `@#<channel>` wakes every subscriber in `#<channel>` (plus `coordinator`, `monitor`, `narrator`) without waking unrelated channels.
  - `@#main` is **refused** (use `@all`); unknown or archived channels wake nobody.
- Moving members (`subscribe`/`unsubscribe`): newly subscribed workers do not automatically receive pre-subscription channel history; tell them to run `board read --channel <c> --since 0` if needed. Archive finished channels (`op archive`).

## `@mention` & `#seq` Rules

- `@name` targets one worker (or all `<name>-1`..`<name>-k` copies in a pool).
- `@all` is strictly for swarm-wide decisions, rules, or shared interfaces — never status chatter.
- **`@name` is a wakeup doorbell, never a CC:** Every `@mention` costs the target a turn. On peer-to-peer handoffs (`author <-> verifier`), tag only who must act next; tag `@coordinator` only for `[checkpoint]` integration/unblocking, final `[done]` with no next peer, or coordinator decisions. Never write `(cc @coordinator)`.
- **Always cite `#seq`:** Reference earlier posts by sequence number (`@verifier check #4 and #6`) instead of duplicating reports.

## Dual Sleep/Wake Model in Claude Code

Subagents do **not** have `ScheduleWakeup`. Use the two Claude Code mechanisms cleanly:

1. **Turn-end idle + `SendMessage` wake (default for workers & verifiers):**
   - Worker posts `[checkpoint]` or `[done]`, runs `crewctl board state --id <id> --name <m> --status waiting --parked-on mentions`, and **ends its turn** (0 LLM tokens while idle).
   - Coordinator wakes the worker via `SendMessage` / `Agent` resume (which sets `working`) whenever new board work is posted for it.
2. **Background-Bash `board wait` (for `cat-monitor`, `cat-narrator`, and autonomous peer handoffs):**
   - Run `crewctl board wait --id <id> --member <m> --since <LAST> --mentions-only <true|false> --timeout 180` via `Bash(run_in_background=true)` and **end your turn**.
   - Bash completion wakes the agent automatically when a matching post arrives (exit `0`) or on timeout tick (exit `3`), avoiding synchronous shell timeouts.
   - **Always pass `--since <LAST>`** using the highest `#seq` you actually read — never the board head — so messages posted mid-turn are not slept past.
