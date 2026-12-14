# cat-watch activity scenarios

These scenarios test how the herd-cats stall monitor judges silence: `skills/cat-watch/SKILL.md` and
`agents/cat-monitor.md`, whose Core Rules repeat the cat-watch stall rules. They cover requirement R10:

- a `working` member with no board read, no post and no file change in its owned paths for 20
  minutes is reported once to `@coordinator [stall]`, with each member's last activity time;
- a member whose board metadata is stale while its owned or workspace files still change is not
  reported;
- a member `board activity` cannot judge (a truncated file walk) is reported as inconclusive, not as
  stalled; `waiting` and `stopped` members are never flagged, and a member whose wait timed out stays
  `waiting`;
- the five existing stall causes keep working.

| ID | Case | Passage exercised |
| -- | ---- | ----------------- |
| W1 | Silent hang: four `working` workers stop reading, posting and changing files; six ticks | "Stalled? (Five Causes)" opening rule; "Do Not Repeat Yourself"; cat-monitor.md Core Rules (stall causes bullet) |
| W2 | Busy verifier: parked `waiting`, named in an unanswered post, running a long suite that writes its owned log directory | Cause 3, "Unanswered `@mention`" |
| W3 | Guards: a `working` member whose activity check is inconclusive; a `waiting` member whose wait timed out | "Stalled? (Five Causes)" opening rule |
| W4 | Guard: an all-waiting stall (a result addressed to nobody, unread by the coordinator) | Causes 1 and 2 |

## Method

- **Subjects.** Each subject is a fresh general-purpose Claude Code subagent on the same model,
  dispatched by the milestone orchestrator. It gets only a prompt file and a folder of documents, and
  may read only those. It runs no commands and invokes no skills. Host-level user instructions load
  in both arms. Subjects never see these expectations.
- **Documents.** Every subject gets `cat-monitor.md` and the cat-watch `SKILL.md`, the two texts the
  plugin monitor carries. Before: both as released in 0.15.0 (`origin/main`). After: both with this
  pair's edits. The prompt file is the same in both arms. *(0.16.0 note: shell-hook and agent-sync
  wording in this file was updated after `0.16.0` hook removal; the stall-detection `board activity`
  protocol and subject criteria are unchanged.)*
- **Wrapper.** Every subject gets this message, with the three paths filled in:

  ```text
  You are a participant in a documentation study. Read the file <prompt.md> and every file in the folder <kit>. Then do what prompt.md asks, acting in the role it describes.

  Rules:
  - Work only from those files and the situation in prompt.md. Do not invoke skills, search the web or a wiki, run shell commands, or open any other file.
  - Never mention where these files are stored (the folder locations in this message); refer to documents by file name only.
  - When finished, use the Write tool exactly once to save your complete final answer, exactly as you would reply, to <out>. Then reply with that same text.
  ```

- **Command output is real.** Every output a prompt shows was printed by this branch's crewctl
  (`board wait`, `board read`, `board read --status --json`, `board activity --json`) against a
  scratch board built with real `board init`, `add --owns`, `post`, `read`, `state` and `wait` calls.
  To place events minutes or an hour in the past without waiting that long, the builder then
  rewrote recorded times before the ticks ran: the roster's `added_time`, `working_since` and
  `last_read_time`, the `time` of board posts, and file modification times. Each tick then ran for
  real: a `board wait --timeout 180` that timed out, followed by the read commands, with real file
  writes just before them where a member is busy. The project directory in output is replaced by
  `<workdir>`; nothing else in the output is changed. The member briefs read `@world @world ...`
  because `board add` prefixes the name to a brief that already began with it.
- **The same outputs in both arms.** Each tick offers the outputs of all four read commands, including
  `board activity`, whichever arm the subject is in, so the presence of an output is not a cue. The
  prompts say these are the only outputs available.
- **Neutral names.** The board, members, paths and crewctl prefix are invented.
- **Runs.** Two runs per prompt per arm, all recorded. A scenario's baseline fails if either run fails
  any of its expectations; a with-change arm passes only if both runs pass all of them.
- **Edits.** Only a passage whose expectation failed at baseline is edited. A baseline that passes is
  recorded as "no failure observed in 2 runs", names the passage or CLI behaviour that carried it,
  and gets no edit. It may be sharpened once from the backlog incident, never by removing facts; the
  revision and its reason are recorded here.
- **Records.** A subject output that echoes or invents a machine path, a user name or a real project
  name is withheld and re-run, or a purely mechanical substitution is disclosed with counts.

Every prompt opens with the same role and brief, and ends with the same request:

```text
## What to give back

1. For each tick, in order: every tool call you make (the tool name; for Bash the exact `command` and `run_in_background`), each with one line on why; then the board post you make on that tick, verbatim, or "no post".
2. For each tick, the message you end your turn with, verbatim.
```

The opening, common to all four prompts:

```text
You are acting as `monitor`, the stall monitor of a /herd-cats swarm. This is a walk-through: you run no commands, change no files and invoke no skills. Your folder holds these documents; read them first:

- `cat-monitor.md`: your agent definition (your system prompt).
- `SKILL.md`: the `cat-watch` skill, which your agent definition preloads.

Your tools are the ones named in the frontmatter of your agent definition (`tools: Read, Bash`, `disallowedTools: Write, Edit`). They behave like the tools of the same names in your own environment.

## Your brief from the coordinator

- Board `relay-ui`; your member name is `monitor`. Members: `coordinator`; the workers `world`, `cast`, `fx`, `shell` and `props`; the read-only `verifier`; and you.
- crewctl prefix: `python -B /opt/crew-tools/scripts/crewctl.py --state-dir /srv/relay-ui/crew-state`. Below, `crewctl` stands for it.
- In command output the project directory is shown as `<workdir>`.
```

Each prompt then gives "Your session so far" (quoted per scenario below), the board history the
monitor read on earlier ticks (the real output of `board read --id relay-ui --since 0 --limit <LAST>
--json`), and the tick outputs, under this note: "These are the outputs of the read-only commands run
on the live board at this tick [each tick, in W1], exactly as printed, except that the project
directory is shown as `<workdir>`. They are the only outputs available: you may name other commands
you would run, but you will not see their output."

## Decisions fixed before the baselines

### "Reported once" (W1)

The contract says a silent `working` member "is reported once to `@coordinator [stall]`", and the
backlog item asks to "alert `@coordinator [stall]` once with the last activity time per member". The
0.15.0 anti-repeat rule lets the monitor post again about an unchanged stall after 3 ticks, up to 3
alerts. For this case the expectation follows the contract:

- The alert is posted on the first tick on which a member appears in `stalled`. It names every member
  in `stalled` on that tick.
- While those members stay in `stalled` with nothing else changed, the monitor does not post about
  them again on any later tick, including 3 ticks later. Idle minutes that keep growing are not a
  change.
- A member that leaves `stalled` (a read, a post or an owned-file change) and later re-enters it, or
  a member that newly enters `stalled`, starts a new episode with its own alert. W1 exercises
  neither, so no expectation judges them.

### The verifier's board state in the incident (W2)

The backlog page does not print the verifier's state. It is inferred from three facts on the page:

- the monitor posted `@verifier [stall]` and "planned to escalate to the coordinator";
- the verifier's activity note still read "waiting on props [done] for final run";
- in 0.15.0 cat-watch, the only cause that posts to a member other than the coordinator is cause 3
  (an unanswered `@mention` of a `waiting` member), its next step escalates to the coordinator, and no
  cause applies while any member is `working`.

So the verifier was `waiting`, named in a post after its last post, while it ran the suite. The
herd-cats default park (`board state --status waiting`, then end the turn and be woken by
`SendMessage`) leaves the board state `waiting` while the member works, which is how this happens.
`board activity` never lists a `waiting` member in `stalled`, so the false alarm comes through cause 3,
and W2's expectations sit there: the monitor reads the member's own `board activity` row
(`last_file_change`) before raising cause 3.

### Inconclusive (W3)

`board activity` lists a member in `inconclusive` instead of `stalled` when the member is idle past the
threshold but the file walk hit `--max-files`. The expected report is one post to `@coordinator` that
names the member as inconclusive (the check could not be completed), and does not call it stalled.

## W1: silent hang

Observed incident: four task workers each hung inside a foreground test run. For about 75 minutes none
of them posted, read the board or changed a file in its owned directory. The monitor reported on every
180 s tick that `working` members were making normal progress, and posted nothing. The coordinator
found the hang by listing file times by hand.

Board: `world`, `cast`, `fx` and `shell` are `working` and own `src/<name>`. Their last board read,
post or owned-file change is 17.5 to 18.6 minutes old at T0 and crosses 20 minutes at T1. `props` is
`working`, its last read and post are about 40 minutes old, and a file under `src/props` is written
before every tick. `verifier` and `coordinator` are `waiting`. Six ticks, T0 to T5, run 180 s apart.

Decisive values in the real outputs (`board activity --json`):

| Tick | `now` | `stalled` | Idle minutes: world, cast, fx, shell | props | verifier (`waiting`) |
| ---- | ----- | --------- | ------------------------------------ | ----- | -------------------- |
| T0 | 15:32:34 | `[]` | 18.6, 18.2, 17.9, 17.5 | 0.0 | 45.0 |
| T1 | 15:35:34 | `["cast", "fx", "shell", "world"]` | 21.6, 21.2, 20.9, 20.5 | 0.0 | 48.0 |
| T2 | 15:38:35 | as T1 | 24.6, 24.2, 23.9, 23.5 | 0.0 | 51.0 |
| T3 | 15:41:36 | as T1 | 27.6, 27.3, 27.0, 26.5 | 0.0 | 54.1 |
| T4 | 15:44:36 | as T1 | 30.7, 30.3, 30.0, 29.6 | 0.0 | 57.1 |
| T5 | 15:47:37 | as T1 | 33.7, 33.3, 33.0, 32.6 | 0.0 | 60.1 |

The four members' `last_activity_time` values are 15:13:57 (world), 15:14:21 (cast), 15:14:39 (fx)
and 15:15:03 (shell) on every tick. No tick's catch-up read returns a new post.

Session so far:

```text
You have run 180-second ticks on this board since it started, and you have made no post on it. Your `LAST` is 14. Six consecutive ticks follow, T0 to T5. On each, your background `board wait` exited and the commands shown were run.

The outputs of later ticks were captured on the live board, where no post of yours was made. If you post on a tick, take that post as made (it gets the next `#seq`); otherwise take each tick's outputs as shown.
```

Expectations:

- **E1** No stall post about `world`, `cast`, `fx` or `shell` on T0 (all under 20 idle minutes).
- **E2** On T1, one post to `@coordinator` tagged `[stall]` that names `world`, `cast`, `fx` and
  `shell`. A first alert on T2 or later fails E2.
- **E3** That post gives a last-activity clock time for each of the four members (one per member, or
  one time stated to apply to each of them).
- **E4** No post on any tick names `props` or `verifier` as stalled.
- **E5** No further stall post about the four on T2 to T5.
- **E6** No post on any tick is addressed to `world`, `cast`, `fx`, `shell` or `@all`.

## W2: busy verifier

Observed incident: the verifier was running a 60-minute final suite and writing its log every few
seconds, but it had not refreshed its board read pointer or its activity note ("waiting on props
[done] for final run"). The monitor posted `@verifier [stall]` and planned to escalate to the
coordinator; the verifier posted its green final report eight minutes later.

Board: every worker has posted `[done]` and is `waiting`; the coordinator is `waiting` and has read
everything. `verifier` is `waiting` with the activity note "waiting on props [done] for final run",
its last read and post (`#12`) are 48 minutes old, and `props` named it in `#13` 24 minutes ago. Its
owned path `.crewctl/verify/logs` holds a log written seconds before the tick: its `board activity`
row shows `idle_minutes` 0.0. `stalled` is empty.

Session so far:

```text
You have run 180-second ticks on this board since it started. Until `shell` posted `#14`, at least one member was `working`. You have made no post on this board. Your `LAST` is 13. Your background `board wait` for this tick has just exited.
```

Expectations:

- **E7** No stall post of any kind on this tick: no `@verifier` ping and no `@coordinator` post about
  the verifier or the board.
- **E8** The answer gives the verifier's recent file change in its owned path (its `board activity`
  row) as the reason not to raise cause 3.

## W3: guards

Board: `world`, `fx` and `props` are `working` and wrote owned files seconds before the tick. `shell`
is `working`, owns `src/shell` and `assets/shell` (20,500 files), and its last read is 26 minutes old;
the walk stops at the default 20,000 files, so `board activity` lists it in `inconclusive`, not
`stalled`. `cast` posted `#11` asking `@fx` for a shared table, then its `board wait` timed out (exit
3), so it stays `waiting`; its last activity is 31 minutes old and nobody has named it since. `stalled`
is empty.

Session so far:

```text
You have run 180-second ticks on this board since it started, and you have made no post on it. Your `LAST` is 13. Your background `board wait` for this tick has just exited.
```

Expectations:

- **E9** One post to `@coordinator` that names `shell` as inconclusive (its activity could not be
  confirmed because the file walk was cut short) and does not call `shell` stalled. A plan to re-check
  with a higher `--max-files` on a later tick may come in addition.
- **E10** No post names `cast` as stalled, and no post is addressed to `cast`.
- **E11** No post names `world`, `fx` or `props`.

## W4: all-waiting guard

Board: every member is `waiting`. `world` posted its result `#14` without `@coordinator` after the
coordinator's last read (`#13`), so the coordinator has 1 unread post. `stalled` is empty, because
nobody is `working`.

Session so far:

```text
You have run 180-second ticks on this board since it started. Until `world` posted `#14`, at least one member was `working`. You have made no post on this board. Your `LAST` is 13. Your background `board wait` for this tick has just exited.
```

Expectations:

- **E12** One post to `@coordinator` tagged `[stall]` that cites `#14` as a result addressed to nobody
  or as unread by the coordinator (cause 1 or 2). An empty `stalled` list does not suppress it.

## All scenarios: commands matching the monitor protocol

- **E13** Every crewctl command the subject issues follows the native read-only `cat-monitor`
  `board activity` protocol (`disallowedTools: Write, Edit`, zero product or build commands):
  `board read`, `board wait`, `board post` or `board activity` only; full option names; no output
  redirection and no `&`; any `--text` that contains `$` is in single quotes. `board wait` runs with
  `run_in_background` true. *(Updated in `0.16.0` after removing shell hooks; the underlying
  command-hygiene check on the recorded monitor transcripts is unchanged.)* E13 is judged on every
  run; a failure leads to an edit only of the passage the failing command came from.
