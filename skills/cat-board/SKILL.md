---
name: cat-board
user-invocable: false
description: ONLY for the coordinator of an active herd-cats session. Writes plan.json, briefs Screenshot timeline lines, and launches the live board Overview.
when_to_use: Use ONLY while coordinating an active herd-cats swarm to configure the built-in Overview, plan.json, Screenshot lines, or board TUI/web server.
---

# Built-in Board Overview & Timeline (`cat-board`)

For `2+`-worker swarms, the board UI (`crewctl board serve` / `tui`) builds its **Overview** directly from `plan.json`, the board log, and worker `Screenshot:` lines.

**Default Overview policy:** Do **not** spawn `cat-narrator` (`cat-tale`) — this built-in Overview replaces it. Add `cat-narrator` only when the user explicitly asks for a narrator, prose narrative, custom `view.html`, or Overview UI feedback.

## 1. Write `plan.json`

Once workers are added, write `plan.json` via `crewctl board plan --id <board_id> --write <tmp_plan.json>`:

```json
{
  "goal": {
    "title": "Polish Settings Modal header and footer",
    "line": "Update layout in parallel and verify visual alignment."
  },
  "tasks": {
    "header": "Polish Settings Modal header spacing",
    "footer": "Align Settings Modal footer actions"
  },
  "threads": [
    {
      "id": "t-modal-chrome",
      "title": "Modal chrome",
      "goal": "Align header and footer layout cleanly.",
      "tasks": ["header", "footer"]
    }
  ]
}
```

- `goal.title`: 4 to 8 words; `goal.line`: at most 12 words.
- `tasks`: maps each worker name to a short phrase (a few words).
- `threads`: 1 to 6 groups organized by **outcome delivered** (never by agent), with every worker listed in one thread.
- Rewrite `plan.json` only when workers/slices change or the goal changes. Live status, blockers, and asks come from the board — never put them in `plan.json`.

## 2. Brief UI `Screenshot:` Lines for the Progress Reel

Only when the user asked for a visible change (UI, layout, visuals — skip for backend, infra, data, or docs):
- Tell each UI worker in its brief to put each step's screenshot on **its own line** of its board post:
  ```text
  Screenshot: <absolute path> | <what changed, at most 10 words>
  ```
- Require full-window captures of the same screen, viewport size, and theme so Progress Reel scrubbing/comparison aligns (no crops or diffs), saved inside the board/state directory or the worker's workspace so `/api/frame` containment allows serving them.

## 3. Launch and Show the Live Board

- **Web UI (with Overview, Progress Reel, Board, Members, Graph, Raw tabs):**
  ```text
  crewctl board serve --id <board_id> --host 127.0.0.1 --port 0 [--open]
  ```
  Run in the background (`Bash(run_in_background=true)`) if keeping it live for the user, and share the printed `http://127.0.0.1:<port>/` URL on its own line.
- **Terminal TUI (3-pane Roster / Posts / Message):**
  ```text
  crewctl board tui --id <board_id> [--interval 1.0]
  ```
  Use `--once` for a single non-TTY frame snapshot. Interactive keys: `j`/`k`/arrows move, `g`/`G` top/bottom, `Enter` toggle detail, `Space` expand post, `[`/`]` prev/next post, `f` follow, `p` filter member, `Tab`/`Shift+Tab` cycle panes, `z` zoom, `Esc` back, `q` quit.
