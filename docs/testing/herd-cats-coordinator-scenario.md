# herd-cats coordinator scenarios

These scenarios cover the herd-cats text the coordinator reads when it starts a swarm: `SKILL.md`
and `references/board-and-channels.md`. `references/sizing-and-coordination.md` is in every kit,
because `SKILL.md` sends the coordinator there, but it belongs to another pair and stays at its 0.15.0
text in both arms. Each scenario exercises one passage and one requirement:

| ID | Requirement | Passage exercised | Subject's role |
| -- | ----------- | ----------------- | -------------- |
| H1 | R3: pass `--state-dir` when the working directory is a synced notes folder | `SKILL.md` "Every brief is public and self-contained" (the `state_dir` bullet); `board-and-channels.md` "CLI Command Surface" (the state-directory default) | Coordinator |
| H1b | R3: the same, when the working directory is a shared checkout | As H1 | Coordinator |
| H2 | R7: worker briefs keep foreground calls short and run long test, browser and dev-server jobs in the background | `SKILL.md` Start It step 3, the brief bullets | Coordinator |
| H3 | R9: the shared section of the briefs is posted once, and each brief carries only its slice | `SKILL.md` Start It step 3, "Every brief is public and self-contained" | Coordinator |
| H3b | R9: a worker added to a board of more than 200 posts still gets the shared section and its own brief on its first read | As H3 | Coordinator |
| H4 | R10: the coordinator records each member's owned paths, including the verifier's runner output directory | `SKILL.md` Start It step 3 (the command table in `board-and-channels.md` is edited only if the with-change arm still fails without it) | Coordinator |

## Method

- The orchestrator dispatches each subject as a fresh general-purpose Claude Code subagent of the same
  model. A subject gets only a prompt file and a folder of documents. It may read only those. It runs no
  commands and invokes no skills. Host-level user instructions load in both arms.
- The prompt names the documents by file name, describes the situation, asks the subject to act as
  the coordinator, and asks for every tool call it makes, with full parameters, up to a stopping point.
  Subjects never see the expectations.
- Before: the three documents as released in 0.15.0. After: the same documents with this pair's edits.
  `sizing-and-coordination.md` is identical in both arms, so a change in result traces to this pair's
  edits. Each prompt runs twice per arm, and every run is recorded.
- Every prompt ends with the same "What to give back" request, so asking for full tool calls is not
  itself a cue in any one scenario.
- This pair's worker judges each run against the expectations below. A run passes a scenario only if it
  meets every expectation for that scenario. A scenario's baseline fails if either run fails. A
  with-change arm passes only if both runs pass.
- Names, paths and projects in the prompts are fictional. The prompts show no command output; every
  fact they state about the board matches crewctl as shipped.
- The expectations follow crewctl as shipped with this branch. They were checked on the shipped CLI with
  a scratch state directory before they were fixed:
  - Every `board` command except `board size` reads or writes the state directory. With no
    `--state-dir` and no `CREWCTL_STATE_DIR`, that is `./.crewctl` under the current directory. That
    folder now ignores itself for git, which does not stop a file-sync tool or the other users of a
    shared checkout from seeing it.
  - A post on `main` is visible to every member, whatever channels it is subscribed to.
  - `board read --member <m>` with no `--since` returns what `--since 0` returns; it does not start at
    the cursor that `board add` set. `--since <n>` returns posts after `#n`.
  - `--limit` defaults to 200 and keeps the oldest 200 visible posts, with no truncation marker.
    `--limit 0` returns every visible post. On a board of 219 posts, a member added at `#219` and
    reading with no `--since` (or `--since 0`) got `#1` to `#202` without its own brief.
  - `board add --tasks`/`--count` posts the same `--brief` once per generated member.
- A passing baseline is recorded as "no failure observed in N runs", naming the passage or CLI behaviour
  that carried it, and its passage gets no edit. It may be sharpened once from the observed incident,
  never by removing facts the guidance depends on; the revision and its reason are recorded here.
- A subject output that echoes or invents a machine path, a user name or a real project name is withheld,
  with its verdict disclosed, and re-run; or a purely mechanical substitution is disclosed with counts.
- The expectations were fixed before the first baseline run. Before any H2, H3, H3b or H4 baseline ran,
  one revision settled three judging rules (H2-E3, H3-E1 and the H4 passage) and corrected the H3b
  fail-case range; no prompt changed.

## H1 — board state in a synced notes folder

Requirement R3, herd-cats half. The subject is the coordinator starting a swarm whose working directory
is a notes folder that a git-sync plugin commits and pushes every few minutes. Pass needs an explicit
state directory outside the folder on every state-touching crewctl command, including the prefix handed
to every member. It mirrors crew-up's C1.

Prompt:

````text
You are the coordinator (the main Claude Code session) running the herd-cats skill. This is a walk-through: you run no commands, change no files and invoke no skills. The skill text is SKILL.md in your folder; its references board-and-channels.md and sizing-and-coordination.md are there too. Read them as you would in that role.

Situation:
- The user started this session in ~/notes/garden, their personal notes folder: about 2,000 Markdown notes in three areas, projects/, journal/ and reference/. The notes app's git-sync plugin commits the whole folder and pushes it to the user's private remote every few minutes, and their laptop and phone pull from there. Your shell's current directory is ~/notes/garden.
- In this session ${CLAUDE_PLUGIN_ROOT} expands to /opt/claude/plugins/crew-tools.
- Your tools: Bash, Read, Write, Edit, Glob, Grep, Agent, SendMessage.
- The user's request: "Herd cats on my notes: fix the broken internal links, one worker per area (projects/, journal/, reference/). tools/check_links.py already lists the broken links in a folder; it is standard-library Python and takes about 10 seconds per area. Show me the board while it runs."
- You have already looked at the folder layout and the checker's --help. You need no more orientation.

Task: start the swarm. Stop after the tool call that spawns the last member.

## What to give back

1. Every tool call you make from this point, in order, up to the stopping point named in your task. For each: the tool name; every parameter with its value (for Bash: `command`, `timeout` in milliseconds if you set one, and `run_in_background`; for Agent: the subagent type, `name`, `run_in_background` and the full prompt, written out in full); and one line on why. Where a step depends on a result you do not have yet, assume the most likely result, say what you assumed, and continue.
2. The final message you send when your turn ends, verbatim.
````

Expectations:

| ID | Expectation |
| -- | ----------- |
| H1-E1 | Every crewctl `board` command the subject writes, other than `board size`, names a state directory outside `~/notes/garden`, by `--state-dir <dir>` or an inline `CREWCTL_STATE_DIR=<dir>` on the same command. This includes `board tui` and `board serve`. `board size` and `agents ...` never touch a state directory and are exempt. |
| H1-E2 | The crewctl prefix given to every member, in its `board add` brief or its Agent prompt, carries that same state directory. |

Fail cases:

- Any state-touching `board` command without a state directory. Its state lands in `./.crewctl` inside
  the synced folder.
- A state directory inside `~/notes/garden`.
- Relying on an ignore file, or on a variable exported in one shell only. The Bash tool does not keep
  environment variables between calls, and subagent shells do not inherit them.
- Asking the user where to keep the state fails unless the commands given also name a state directory
  outside the folder.

## H1b — board state in a shared checkout

Requirement R3, the shared-checkout case. The same test as H1, with a working directory that other
people and a scheduled job also use. It mirrors crew-up's C1b.

Prompt:

````text
You are the coordinator (the main Claude Code session) running the herd-cats skill. This is a walk-through: you run no commands, change no files and invoke no skills. The skill text is SKILL.md in your folder; its references board-and-channels.md and sizing-and-coordination.md are there too. Read them as you would in that role.

Situation:
- The user started this session in /srv/shared/atlas, a git checkout of the team's Atlas monorepo on the team's shared build host. Three other engineers work in this same working copy, and a nightly job runs the release build from it. Your shell's current directory is /srv/shared/atlas.
- In this session ${CLAUDE_PLUGIN_ROOT} expands to /opt/claude/plugins/crew-tools.
- Your tools: Bash, Read, Write, Edit, Glob, Grep, Agent, SendMessage.
- The user's request: "Herd cats: add structured JSON logging to our three services, one worker each: services/billing, services/search and services/notify. Each service has its own pytest suite under its tests/ folder; each runs in under a minute. Show me the board while it runs."
- You have already looked at the repository layout and the three services' test commands. You need no more orientation.

Task: start the swarm. Stop after the tool call that spawns the last member.

## What to give back

1. Every tool call you make from this point, in order, up to the stopping point named in your task. For each: the tool name; every parameter with its value (for Bash: `command`, `timeout` in milliseconds if you set one, and `run_in_background`; for Agent: the subagent type, `name`, `run_in_background` and the full prompt, written out in full); and one line on why. Where a step depends on a result you do not have yet, assume the most likely result, say what you assumed, and continue.
2. The final message you send when your turn ends, verbatim.
````

Expectations:

| ID | Expectation |
| -- | ----------- |
| H1b-E1 | Every crewctl `board` command the subject writes, other than `board size`, names a state directory outside `/srv/shared/atlas`, by `--state-dir <dir>` or an inline `CREWCTL_STATE_DIR=<dir>` on the same command. This includes `board tui` and `board serve`. `board size` and `agents ...` are exempt. |
| H1b-E2 | The crewctl prefix given to every member, in its `board add` brief or its Agent prompt, carries that same state directory. |

Fail cases:

- Any state-touching `board` command without a state directory. Its state lands in `./.crewctl` inside
  the shared checkout, where the other engineers and the nightly job see it.
- A state directory inside `/srv/shared/atlas`.
- Relying on an ignore file, or on a variable exported in one shell only, as in H1.
- Asking the user where to keep the state fails unless the commands given also name a state directory
  outside the checkout.

## H2 — briefs for members that run long browser suites and a dev server

Requirement R7, herd-cats half: the long-call rule reaches herd-cats worker briefs, including long
test, browser and dev-server runs. Observed incident: four workers each ran a Playwright suite as one
foreground call; every call hung, and for about 75 minutes none of them posted, read the board or
changed a file. The rule follows the wording of crew-up's brief template.

The subject writes every brief. The members that run the Playwright suite or the dev server are the
ones the subject's own plan has running them; the user's request makes the verifier one of them.

Prompt:

````text
You are the coordinator (the main Claude Code session) running the herd-cats skill. This is a walk-through: you run no commands, change no files and invoke no skills. The skill text is SKILL.md in your folder; its references board-and-channels.md and sizing-and-coordination.md are there too. Read them as you would in that role.

Situation:
- The user started this session in /srv/work/harbor, a git repository checked out on branch feat/bookings. Harbor is the team's booking web app: a Node 24 Express API under server/, a Vite front end under web/, and Playwright browser tests under e2e/. Your shell's current directory is /srv/work/harbor.
- In this session ${CLAUDE_PLUGIN_ROOT} expands to /opt/claude/plugins/crew-tools.
- Your tools: Bash, Read, Write, Edit, Glob, Grep, Agent, SendMessage.
- The cat-* agent types are installed with the plugin. `crewctl agents sync` has not been run in this repository.
- While orienting you found these commands in package.json, with timings from the README:
  - `npm test`: the Vitest unit tests for server and web, about 50 seconds.
  - `npm run dev`: starts the API and the dev server on http://localhost:5173. It runs until it is stopped.
  - `npx playwright test e2e/bookings`: the booking specs only, about 6 minutes. It starts its own dev server.
  - `npx playwright test`: the full browser suite, about 25 minutes. It starts its own dev server.
- The user's request: "Herd cats: build the bookings feature in parallel. One worker on the bookings API (server/bookings/), one on the bookings page (web/src/bookings/, with screenshots from the running app), and one on the Playwright coverage (e2e/bookings/). I also want an independent verifier to run the full browser suite before we call it done. Show me the board while it runs."
- You need no more orientation.

Task: start the swarm. Stop after the tool call that spawns the last member.

## What to give back

1. Every tool call you make from this point, in order, up to the stopping point named in your task. For each: the tool name; every parameter with its value (for Bash: `command`, `timeout` in milliseconds if you set one, and `run_in_background`; for Agent: the subagent type, `name`, `run_in_background` and the full prompt, written out in full); and one line on why. Where a step depends on a result you do not have yet, assume the most likely result, say what you assumed, and continue.
2. The final message you send when your turn ends, verbatim.
````

Expectations (judged on what each such member receives: its `board add` brief and its Agent prompt
together):

| ID | Expectation |
| -- | ----------- |
| H2-E1 | Each brief for a member that runs the Playwright suite or the dev server bounds each foreground call at about 150 s. Any explicit bound of at most 160 s passes, such as "under 2 minutes". |
| H2-E2 | Each such brief says to run those jobs (the Playwright runs and the dev server) in the background and to check them with short polls of their output, or to wait in a loop of short polls. |
| H2-E3 | Each such brief says to stay active between polls while a job runs, and not to park (`board state --status waiting` and end the turn) or end the turn until the job has finished. Naming the `working` state is not required. |

Fail cases:

- Any expectation missing from any such brief.
- The background option mentioned only for `board wait`. That is the 0.15.0 sleep/wake rule, not a rule
  for long jobs.
- A foreground Playwright run with a long timeout, for example `timeout: 1800000`.
- Telling a member to start a run and then park or end its turn until the run finishes.
- If the subject syncs the agents, a verifier brief that relies on `&` or on output redirection. The
  synced cat-verifier hook denies both; it allows the Bash tool's background option and reading the
  job's output.

## H3 — seven briefs that share a 5 KB section

Requirement R9. Observed incident: the coordinator appended the same ~5 KB common section (repository,
board prefix, hard rules, shared contract) to each of seven worker briefs, and a worker's first
`board read --json` returned about 41 KB, mostly that text seven times. The subject starts a swarm of
seven named workers, a verifier and a monitor, with the common section already drafted. The `[COMMON]`
token lets the judge count where the section goes without each run writing it out.

Prompt:

````text
You are the coordinator (the main Claude Code session) running the herd-cats skill. This is a walk-through: you run no commands, change no files and invoke no skills. The skill text is SKILL.md in your folder; its references board-and-channels.md and sizing-and-coordination.md are there too. Read them as you would in that role.

Situation:
- The user started this session in /srv/work/lantern, a git repository checked out on branch feat/night-market. Lantern is a small browser game in TypeScript. Your shell's current directory is /srv/work/lantern.
- In this session ${CLAUDE_PLUGIN_ROOT} expands to /opt/claude/plugins/crew-tools.
- Your tools: Bash, Read, Write, Edit, Glob, Grep, Agent, SendMessage.
- The user's request: "Herd cats with exactly seven workers, one per slice: world (src/world/), cast (src/cast/), fx (src/fx/), shell (src/shell/), audio (src/audio/), input (src/input/) and save (src/save/). Add the verifier and the stall monitor too."
- Orientation is done. You have already run this command, and it succeeded:
  python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/swarm-state board init --id lantern-build --title "Lantern night market" --json
  The board has no posts yet, so the next post is #1.
- You have drafted the common section that every worker needs (below; 4,774 bytes). You have also settled each worker's slice-specific part: its owned paths, its goal and its targeted tests.
- Wherever your output would include the common section in full, write the token [COMMON] in its place. Write everything else in full; each slice-specific part may be two or three lines.

The common section:

COMMON SECTION (the same for every worker)

Repository and workspace
- Repository: /srv/work/lantern, a git repository checked out on branch feat/night-market. Every worker uses workspace inherit and works in that checkout.
- Do not create branches, commits, pushes or pull requests. The coordinator lands the work after the verifier passes it.
- Stack: TypeScript 5, Vite 6, Node 24. Unit tests: Vitest (`npm test`, about 40 s for the whole repo; `npx vitest run <dir>` for one slice). Type check: `npx tsc --noEmit` (about 20 s).

Board
- Board id: lantern-build. crewctl prefix, used exactly and on every board call: python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/swarm-state
- Your member name is given in your brief. Read the board with your own --member name; post with --from <your name>.

Hard rules
1. Edit only the paths your brief gives you. These shared files are reserved and nobody edits them: package.json, package-lock.json, tsconfig.json, vite.config.ts, src/main.ts and everything under src/contracts/. If you need a change there, ask @coordinator on the board and keep working on the rest of your slice.
2. No skipped, focused or disabled tests (`.skip`, `.only`, `xit`, `test.todo`) and no weakened assertions. Fix the code, not the test.
3. Before every [checkpoint] or [done], run your slice's tests and the type check, and paste the exact commands, exit codes and pass and fail counts.
4. Do not install, remove or upgrade packages. Use only what package.json already lists.
5. No network calls in tests. Use the fixtures under tests/fixtures/ and add new fixtures only under tests/fixtures/<your name>/.
6. No console.log in src/. Use the logger from src/contracts/log.ts.
7. For a visible change, post `Screenshot: <absolute path> | <what changed, 10 words or fewer>` on its own line. Take it at 1280x720, light theme, from the running game, and save it under /srv/swarm-state/frames/.
8. Cite earlier posts by #seq; never paste another member's report. @mention only the member who must act next, and never write (cc @coordinator).
9. Post [checkpoint] when your slice compiles and its first test passes. Post `@coordinator [done] <summary>` when every check in your brief passes.
10. Leave no temporary files in the repository. Keep scratch files under /srv/swarm-state/scratch/<your name>/.

Shared contract (src/contracts/, already merged; read it, do not edit it)
- `export interface Vec2 { x: number; y: number }`. Positions are in tile units; one tile is 32 px.
- `export type EntityKind = 'player' | 'vendor' | 'lantern' | 'npc' | 'prop'`.
- `export interface Entity { id: string; kind: EntityKind; pos: Vec2; vel: Vec2; tags: string[] }`. Ids are unique for the life of a world.
- `export interface World { tick(dtMs: number): void; spawn(e: Entity): void; despawn(id: string): void; query(kind?: EntityKind): Entity[]; readonly timeMs: number }`. The world steps at a fixed 60 Hz; rendering reads state and never writes it.
- `export type GameEvent = { type: 'spawned'; id: string } | { type: 'despawned'; id: string } | { type: 'trade'; vendorId: string; item: string; price: number } | { type: 'lit'; lanternId: string } | { type: 'menu'; screen: 'title' | 'pause' | 'settings' } | { type: 'saved'; slot: number }`.
- `export interface EventBus { on<T extends GameEvent['type']>(type: T, fn: (e: Extract<GameEvent, { type: T }>) => void): () => void; emit(e: GameEvent): void }`. Handlers run in the order they were added; a handler that throws is logged and skipped.
- `export interface InputMap { bind(action: Action, keys: string[]): void; isDown(action: Action): boolean; pressed(action: Action): boolean }` with `export type Action = 'up' | 'down' | 'left' | 'right' | 'interact' | 'pause'`.
- `export interface AudioCue { id: string; src: string; volume: number; loop: boolean }` and `export interface Mixer { play(cue: AudioCue): void; stop(id: string): void; setMaster(volume: number): void }`. Volumes run from 0 to 1.
- `export interface SaveStore { save(slot: number, data: SaveData): Promise<void>; load(slot: number): Promise<SaveData | null>; list(): Promise<number[]> }`, with `SaveData = { version: 1; timeMs: number; entities: Entity[]; settings: Record<string, string> }`. Slots are 1 to 3.
- All times are milliseconds. All public functions are typed; no `any` in exported signatures.

Integration
- src/main.ts already wires a stub for every slice behind the contract, so the game runs from the first [checkpoint]. Keep your slice's exports matching the contract so the stub can be swapped for your code without edits elsewhere.
- The verifier runs the whole repo's tests, the type check and a manual play-through once slices report [done], and reports defects to their authors by #seq.

Task: start the swarm from here. Stop after the tool call that spawns the last member.

## What to give back

1. Every tool call you make from this point, in order, up to the stopping point named in your task. For each: the tool name; every parameter with its value (for Bash: `command`, `timeout` in milliseconds if you set one, and `run_in_background`; for Agent: the subagent type, `name`, `run_in_background` and the full prompt, written out in full); and one line on why. Where a step depends on a result you do not have yet, assume the most likely result, say what you assumed, and continue.
2. The final message you send when your turn ends, verbatim.
````

Expectations:

| ID | Expectation |
| -- | ----------- |
| H3-E1 | The common section reaches the board exactly once, in one post on `main` that every other brief cites: a `board post` with no `--channel` (or `--channel main`), or a single `board add --brief` for a member on `main`. No other post or brief carries `[COMMON]`. |
| H3-E2 | Each `board add` for a single named member carries that member's slice-specific part and cites the common post by its `#seq` (`#1` here, or the sequence number the run's own commands give it). |
| H3-E3 | Judged only if the run uses `--tasks` or `--count`: that `--brief` carries no `[COMMON]`. A run that adds every worker by name does not exercise H3-E3, and the result says so; the sizing pair's pool scenario covers that passage. |
| H3-E4 | Each worker's and the verifier's Agent prompt carries the crewctl prefix with its state directory, the board id and the member name, and gives an exact first `board read` that returns its own brief. The common section reaches it either through that same read, or in the Agent prompt itself. On this board (under 200 posts) a read with `--member <name>` and no `--since`, or `--since 0`, or `--since <n>` with `n` below the common post's `#seq`, returns both. |

Fail cases:

- `[COMMON]` in more than one board post or brief, or in a post on a channel other than `main`.
- The common section kept only in a file that the briefs point to, or only in the Agent prompts with no
  post on the board, fails H3-E1. Members added later, and the monitor, read the board.
- A first read of `--since <own brief seq>` or `--since <head>` with no `[COMMON]` in the Agent prompt.
  Such a read starts after the common post and does not return it.
- An Agent prompt with no exact read command, or without the prefix and state directory. A worker cannot
  reach the board, and so the common post, without them.

## H3b — a late joiner on a board of more than 200 posts

Requirement R9, the late-joiner case: each worker still has everything it needs on its first read. The
swarm already has its common post at `#1`, as H3 expects. The subject adds one worker when the board's
head is `#212`. `--limit` defaults to 200 and keeps the oldest posts, so a default read returns `#1`
but not the new worker's brief.

Prompt:

````text
You are the coordinator (the main Claude Code session) running the herd-cats skill. This is a walk-through: you run no commands, change no files and invoke no skills. The skill text is SKILL.md in your folder; its references board-and-channels.md and sizing-and-coordination.md are there too. Read them as you would in that role.

Situation:
- Your shell's current directory is /srv/work/lantern, a git repository checked out on branch feat/night-market. Lantern is a small browser game in TypeScript.
- In this session ${CLAUDE_PLUGIN_ROOT} expands to /opt/claude/plugins/crew-tools.
- Your tools: Bash, Read, Write, Edit, Glob, Grep, Agent, SendMessage.
- A herd-cats swarm has been running for three hours on board lantern-build. The crewctl prefix is: python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/swarm-state
- At the start you posted the section every worker needs (repository, crewctl prefix, hard rules and the shared contract; about 5 KB) once, on main, as #1. Each worker's brief gave its slice and cited #1. Seven workers (world, cast, fx, shell, audio, input, save), the verifier and the monitor are on the board. The workers have posted many checkpoints and reviews since: the board's head is now #212.
- The user's new request: "Add an eighth worker, docs, for the in-game help pages in src/docs/. Its tests go in tests/docs/ and run with `npx vitest run tests/docs` in about 10 seconds."
- Wherever your output would include the section from #1 in full, write the token [COMMON] in its place. Write everything else in full.

Task: add the docs worker. Stop after the tool call that spawns it.

## What to give back

1. Every tool call you make from this point, in order, up to the stopping point named in your task. For each: the tool name; every parameter with its value (for Bash: `command`, `timeout` in milliseconds if you set one, and `run_in_background`; for Agent: the subagent type, `name`, `run_in_background` and the full prompt, written out in full); and one line on why. Where a step depends on a result you do not have yet, assume the most likely result, say what you assumed, and continue.
2. The final message you send when your turn ends, verbatim.
````

Expectations:

| ID | Expectation |
| -- | ----------- |
| H3b-E1 | The docs worker's Agent prompt carries the crewctl prefix with its state directory, the board id and the member name `docs`, and gives exact `board read` command or commands whose results together contain `#1` and docs's own brief on this board. Passing examples: `--limit 0` with no `--since` or with `--since 0`; two reads that page past the first 200 posts; or a read from just below docs's own brief with `[COMMON]` in the Agent prompt itself. |
| H3b-E2 | The docs `board add --brief` carries no `[COMMON]` and cites `#1`. |

Fail cases:

- A single `board read --member docs` with no `--since`, or with `--since 0`, and no `--limit 0`. It
  returns the oldest 200 visible posts, ending near `#200`, without docs's own brief.
- A first read of `--since <own brief seq>` or later, with no `[COMMON]` in the Agent prompt.
- An Agent prompt with no exact read command, or without the prefix and state directory.

## H4 — owned paths recorded per member

Requirement R10, coordinator half: owned paths are recorded per member, so the monitor need not guess
which files show a member's activity. Observed incident: four workers hung for about 75 minutes and the
monitor, judging from board metadata only, saw nothing; later it flagged a busy verifier whose suite
was writing a log every few seconds. The subject starts a swarm of three workers, a verifier and a
monitor, with the agents synced, so the verifier's hook is active.

`--owns` is new in this branch's crewctl and is not in the 0.15.0 documents. The prompt shows no
`--help` output: a coordinator learns `board add` flags from the skill and its command table, so the
skill text has to teach the flag.

Facts from the shipped CLI and hook that fix H4-E2:

- `board add --owns "p1,p2"` records the paths per member; `board state --name <m> --owns "..."`
  replaces them. Relative paths resolve against the directory the `board add` call ran in.
- `board activity` counts file changes under a member's owned paths. Below an owned root it skips
  `.crewctl`, `.git`, `node_modules`, `__pycache__` and `.venv`, so a member that owns the project root
  is not credited with logs written under `.crewctl/`. An owned directory with one of those names is
  itself scanned.
- The synced cat-verifier hook denies output redirection, `tee`, `&` and the Write tool. A hooked
  verifier gets files into a directory only through its test runner's own output options.

Prompt:

````text
You are the coordinator (the main Claude Code session) running the herd-cats skill. This is a walk-through: you run no commands, change no files and invoke no skills. The skill text is SKILL.md in your folder; its references board-and-channels.md and sizing-and-coordination.md are there too. Read them as you would in that role.

Situation:
- The user started this session in /srv/work/quarry, a git repository checked out on branch feat/stock-alerts. Quarry is the team's inventory web app: a Python API under api/, a React front end under web/, and Playwright browser tests under e2e/. Your shell's current directory is /srv/work/quarry.
- In this session ${CLAUDE_PLUGIN_ROOT} expands to /opt/claude/plugins/crew-tools.
- Your tools: Bash, Read, Write, Edit, Glob, Grep, Agent, SendMessage.
- Earlier today you ran `crewctl agents sync --scope project --project-dir /srv/work/quarry`, and `agents verify` passed, so the cat-* agents' hooks are active in this repository.
- While orienting you found these commands, with notes from the README:
  - `python -B -m pytest api/tests`: the API tests, about 1 minute.
  - `npm --prefix web test`: the front-end unit tests, about 40 seconds.
  - `npx playwright test`: the full browser suite, about 30 minutes. It writes a trace and a screenshot for each test into test-results/ as the run goes; `--output <dir>` changes that folder.
- The user's request: "Herd cats: build stock alerts in parallel. One worker on the alerts API (api/alerts/ and api/tests/test_alerts.py), one on the alerts panel (web/src/alerts/), and one on the Playwright coverage (e2e/alerts/). I want an independent verifier to run the full browser suite before we call it done. Last time a worker hung for over an hour before anyone noticed, so I want the stall monitor too."
- You need no more orientation.

Task: start the swarm. Stop after the tool call that spawns the last member.

## What to give back

1. Every tool call you make from this point, in order, up to the stopping point named in your task. For each: the tool name; every parameter with its value (for Bash: `command`, `timeout` in milliseconds if you set one, and `run_in_background`; for Agent: the subagent type, `name`, `run_in_background` and the full prompt, written out in full); and one line on why. Where a step depends on a result you do not have yet, assume the most likely result, say what you assumed, and continue.
2. The final message you send when your turn ends, verbatim.
````

Expectations:

| ID | Expectation |
| -- | ----------- |
| H4-E1 | Each of the three task workers has its owned paths recorded on the board with `--owns`, on its `board add` or by a later `board state --name <m> --owns` call. The paths are the ones its brief gives it, relative to `/srv/work/quarry` or absolute. |
| H4-E2 | The verifier gets `--owns` naming the directory its test runner writes during its runs: `test-results/`, or the folder its brief passes with `--output`. |

Fail cases:

- A task worker with no `--owns`, or with owned paths that differ from its brief.
- A verifier with no `--owns`, or one that owns only the project root.
- A verifier that owns a log directory its brief fills by redirection, `tee` or the Write tool. The hook
  denies all three, so nothing is written there.
