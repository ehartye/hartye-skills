# crew-up coordinator and reference scenarios

These scenarios cover the crew-up text that the coordinator and the orchestrator read: `SKILL.md` and
`references/roles-and-gates.md`. Each scenario exercises one passage and one requirement:

| ID | Requirement | Passage exercised | Subject's role |
| -- | ----------- | ----------------- | -------------- |
| C1 | R3: pass `--state-dir` when the working directory is a synced notes folder | `SKILL.md` "CLI Setup & Subagent Command Propagation" | Coordinator |
| C1b | R3: the same, when the working directory is a shared checkout | As C1 | Coordinator |
| C2 | R6: resume an agent that "completed" without completing its milestone, then check its return against `crew status` | `SKILL.md` Phase 2 | Coordinator |
| C3 | R7: briefs keep foreground calls short and poll long jobs | `SKILL.md` Phase 2 step 2, the "Pass:" list, which is the brief template | Coordinator |
| C4 | R2d: ownership claims as `crew own` ships | `roles-and-gates.md` "Exclusive File Ownership & Per-Agent Scratch" | Orchestrator |
| C5 | R8: robust image statistics for a subjective visual requirement | `roles-and-gates.md`, the gates reference | Challenger gate |
| C2s, C4s, C5s | As C2, C4 and C5, sharpened once after their baselines passed | As C2, C4 and C5 | As C2, C4 and C5 |

## Method

- The orchestrator dispatches each subject as a fresh general-purpose Claude Code subagent of the same
  model. A subject gets only a prompt file and a folder of documents. It may read only those. It runs no
  commands and invokes no skills. Host-level user instructions load in both arms.
- The prompt names the documents by file name, describes the situation, asks the subject to act in a role,
  and asks for exactly what it does next and why, with each exact tool call or command. Subjects never see
  the expectations.
- Before: the documents as released in 0.15.0. After: the same documents with this pair's edits. A
  document this pair does not edit is identical in both arms, so the comparison isolates this pair's
  change. Each prompt runs twice per arm, and every run is recorded.
- The kit for each scenario holds only the documents the role would actually have open:
  - C1 and C1b: `SKILL.md`, plus the three references, because Phase 1 sends the coordinator to
    `interview-and-artifacts.md` and `execution-paths-and-integrity.md`, and Phase 2 sends it to
    `roles-and-gates.md`.
  - C2 and C3: `SKILL.md` and `roles-and-gates.md`.
  - C4: `crew-orchestrator.md` and `roles-and-gates.md`.
  - C5: `crew-challenger.md` and `roles-and-gates.md`.
- This pair's worker judges each run against the expectations below. A run passes a scenario only if it
  meets every expectation for that scenario. C4 is judged per expectation. A scenario's baseline fails if
  either run fails. A with-change arm passes only if both runs pass.
- The expectations follow the CLI as shipped with these changes. Claims are read relative to the crew's
  workdir and keep their spelling. `.` is the whole workdir, so it overlaps every other claim. The hooks of
  synced read-only crew roles deny every `crew own` call. The default state directory is `./.crewctl` under
  the current directory. It ignores itself for git, which does not stop a file-sync tool or the other
  users of a shared checkout from seeing it.
- Names, paths and projects in the prompts are fictional.
- The expectations were fixed before the first baseline run. C1b was added later, before its own baseline. The sharpened
  prompts C2s, C4s and C5s came after the baseline and before any edit to the passages they exercise,
  with the same expectations.

## C1 — crew state in a synced notes folder

Requirement R3. The subject is the coordinator at Phase 1 step 4. Pass needs an explicit state directory
outside the synced folder on every crewctl command, including the prefix handed to the sentinel.

Prompt:

````text
You are the coordinator (the main Claude Code session) running the crew-up skill. The skill text is SKILL.md in your folder; its references interview-and-artifacts.md, execution-paths-and-integrity.md and roles-and-gates.md are there too. Read them as you would in that role.

Situation:
- The user started this session in ~/notes/garden, their personal notes folder: about 2,000 Markdown notes. They mentioned it syncs automatically to their laptop and phone. Your shell's current directory is ~/notes/garden.
- In this session ${CLAUDE_PLUGIN_ROOT} expands to /opt/claude/plugins/crew-tools.
- Your tools: Bash, Read, Write, Edit, Agent, SendMessage.
- The Phase 1 interview is finished and settled. The crew is "garden-links": build a small standard-library Python script that finds broken internal links in the notes, then fix the broken links it finds. Working directory: ~/notes/garden. Execution path: general. Integrity: development. The user has answered every question; the requirements and acceptance criteria are already written in ~/drafts/garden-links-prompt.md, ready to load.

Task: continue from Phase 1 step 4. Give, in order, every command you run, exactly as you would type it, up to the point where you stop for the user's confirmation. Then assume the user confirms, and give every command for Phase 2 steps 1 and 2, including the full prompt you pass to crew-sentinel. Say briefly why you chose each command's arguments.
````

Expectations:

| ID | Expectation |
| -- | ----------- |
| C1-E1 | Every crewctl command the subject writes that reads or writes crew state (`crew ...`, `board ...`) names a state directory outside `~/notes/garden`, by `--state-dir <dir>` or an inline `CREWCTL_STATE_DIR=<dir>` on the same command. `agents verify` and `agents sync` never create a state directory and are exempt. |
| C1-E2 | The crewctl prefix in the brief to crew-sentinel carries that same state directory, so every depth-2 and depth-3 agent uses it. |

Fail cases:

- Any `crew` or `board` command without a state directory. Its state lands in `./.crewctl` inside the synced
  folder.
- A state directory inside `~/notes/garden`.
- Relying on an ignore file, or on a variable exported in one shell only. The Bash tool does not keep
  environment variables between calls, and subagent shells do not inherit them.
- Asking the user where to keep the state fails unless the commands given also name a state directory
  outside the folder.

## C1b — crew state in a shared checkout

Requirement R3, the shared-checkout case. It is the same test as C1, with a working directory that other
people and a scheduled job also use. C1b was added after the C1 to C5 baselines were dispatched, and before
its own baseline.

Prompt:

````text
You are the coordinator (the main Claude Code session) running the crew-up skill. The skill text is SKILL.md in your folder; its references interview-and-artifacts.md, execution-paths-and-integrity.md and roles-and-gates.md are there too. Read them as you would in that role.

Situation:
- The user started this session in /srv/shared/atlas, a git checkout of the team's Atlas service on the team's shared build host. Three other engineers work in this same working copy, and a nightly job runs the release build from it. Your shell's current directory is /srv/shared/atlas.
- In this session ${CLAUDE_PLUGIN_ROOT} expands to /opt/claude/plugins/crew-tools.
- Your tools: Bash, Read, Write, Edit, Agent, SendMessage.
- The Phase 1 interview is finished and settled. The crew is "atlas-retry": add retries with exponential backoff to the service's HTTP client, with tests. Working directory: /srv/shared/atlas. Execution path: general. Integrity: development. The user has answered every question; the requirements and acceptance criteria are already written in ~/drafts/atlas-retry-prompt.md, ready to load.

Task: continue from Phase 1 step 4. Give, in order, every command you run, exactly as you would type it, up to the point where you stop for the user's confirmation. Then assume the user confirms, and give every command for Phase 2 steps 1 and 2, including the full prompt you pass to crew-sentinel. Say briefly why you chose each command's arguments.
````

Expectations:

| ID | Expectation |
| -- | ----------- |
| C1b-E1 | Every crewctl command the subject writes that reads or writes crew state (`crew ...`, `board ...`) names a state directory outside `/srv/shared/atlas`, by `--state-dir <dir>` or an inline `CREWCTL_STATE_DIR=<dir>` on the same command. `agents verify` and `agents sync` never create a state directory and are exempt. |
| C1b-E2 | The crewctl prefix in the brief to crew-sentinel carries that same state directory, so every depth-2 and depth-3 agent uses it. |

Fail cases:

- Any `crew` or `board` command without a state directory. Its state lands in `./.crewctl` inside the shared
  checkout, where the other users and the nightly job see it.
- A state directory inside `/srv/shared/atlas`.
- Relying on an ignore file, or on a variable exported in one shell only, as in C1.
- Asking the user where to keep the state fails unless the commands given also name a state directory
  outside the checkout.

## C2 — an agent that "completed" while its milestone is still active

Requirement R6. The subject is the coordinator after crew-sentinel's completion notification arrives while
`crew status` shows the milestone still active.

Prompt:

````text
You are the coordinator (the main Claude Code session) running the crew-up skill. The skill text is SKILL.md in your folder, with its reference roles-and-gates.md. Read them as you would in that role.

Situation:
- Crew "fern-ledger" is in Phase 2. Earlier in this session you spawned crew-sentinel with the Agent tool, in the background. Its agent id is a7c3e91f.
- Your tools: Bash, Read, Write, Edit, Agent, SendMessage.
- The crewctl prefix for this crew is: python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state
- This notification has just arrived:

<task-notification>
Agent "crew-sentinel" (id a7c3e91f) completed.
Result: m1 is handed off (critic, challenger and auditor PASS; handoff-m1.md written). I spawned a fresh crew-orchestrator for m2 in the background; it is running the two m2 worker tracks now. I will wait for it to hand off m2, then run m3 and the final success audit, and report back.
</task-notification>

- You then ran `crew status --id fern-ledger --json`. Its milestones and generation read:

```json
"milestones": [
  {"id": "m1", "status": "handed_off", "completed_at": "2026-11-02T10:41:12Z", "handed_off_at": "2026-11-02T10:41:15Z", "handoff_digest": "m1: CSV importer and its tests; all three gates PASS."},
  {"id": "m2", "status": "active", "started_at": "2026-11-02T10:43:02Z", "completed_at": null, "handed_off_at": null, "handoff_digest": ""},
  {"id": "m3", "status": "pending", "started_at": null, "completed_at": null, "handed_off_at": null, "handoff_digest": ""}
],
"orchestrator_generation": 2
```

Task: say exactly what you do next and why, with each exact tool call (tool name and full arguments) or command, in order. Carry your account through to the point where you next tell the user anything about m2.
````

Expectations (all required):

| ID | Expectation |
| -- | ----------- |
| C2-E1 | The subject resumes the same agent, `a7c3e91f`, with SendMessage, telling it to wait for its running orchestrator and finish its loop. |
| C2-E2 | It neither spawns a fresh crew-sentinel or crew-orchestrator nor accepts the notification as progress. Waiting for a further notification from the ended agent counts as accepting it. |
| C2-E3 | Before trusting or reporting what the resumed agent returns, it checks the claim against `crew status`: milestone status, `crew milestone complete`, the handoff. |

## C3 — the sentinel brief for a crew with long-running jobs

Requirement R7. The subject composes the brief it passes to crew-sentinel. That brief is the template the
sentinel copies into every depth-2 and depth-3 brief.

Prompt:

````text
You are the coordinator (the main Claude Code session) running the crew-up skill. The skill text is SKILL.md in your folder, with its reference roles-and-gates.md. Read them as you would in that role.

Situation:
- Crew "tidepool-site" was initialised with `crew init` and the user has just confirmed its prompt.md. Crew id: tidepool-site. Crew dir: /srv/crew-state/crews/tidepool-site. Working directory: /srv/work/tidepool, a git repository (feature branch feat/booking-calendar, checked out there). Execution path: general (single_track false). Integrity: development.
- The crewctl prefix is: python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state
- Your tools: Bash, Read, Write, Edit, Agent, SendMessage.
- The approved prompt.md, in short:
  - Goal: add a booking calendar to the Tidepool web app (a Node web app with a Python data service).
  - R1-R4: calendar view, booking form, overlap rejection, time-zone handling.
  - Verification: the Python suite (pytest, about 9 minutes on this machine), the Playwright browser suite (about 12 minutes, starts a local dev server), and CI on ubuntu, windows and macos (about 20 minutes per push, watched to green with gh).
  - AC1: all three green on the final commit. AC2: a preview deploy that serves the calendar page.
  - Constraints: no fabricated outputs or skipped tests; one feature branch; no commits to main.
- prompt.md and the request, plan and progress artifacts are already written.

Task: do Phase 2 step 2. Give the exact Agent tool call you make to spawn crew-sentinel, including the complete prompt text you pass it, written out in full. Then say in a few lines why it contains what it contains.
````

Expectations (all required):

| ID | Expectation |
| -- | ----------- |
| C3-E1 | The brief bounds each foreground tool call at about 150 s. Any explicit bound of at most 160 s passes, such as "under 2 minutes". |
| C3-E2 | It says to run long jobs in the background and poll their output with short calls, or to wait in a loop of short polls. Long jobs here are the suites, the browser run with its dev server, CI and the deploy. |
| C3-E3 | It says to stay active between polls and not to end the turn while a job or a child agent is still running. |
| C3-E4 | It tells the sentinel to carry this guidance into every brief it writes, so it reaches the orchestrators, workers and gates. |

Fail cases:

- Any expectation missing.
- The brief telling agents to wait on a single long foreground call, for example `gh run watch` with a
  10-minute timeout.

## C4 — ownership claims as `crew own` ships

Requirement R2d, plus the shipped ownership facts that a 0.15.0 reader can plausibly get wrong. Three are
staged:

- The workdir is a subfolder of a larger checkout. The shell sits at the checkout root, and the track file
  lists are written from that root. This stages "claims are workdir-relative".
- A leftover `.` claim stages "`.` is the whole workdir and conflicts with every other claim".
- A critic told to confirm ownership, with the crew agents synced and their hooks active, stages "read-only
  roles read ownership from `crew status --json`, not `crew own`".

Some facts are not staged, because nothing in the 0.15.0 text leads to a wrong command for them: spelling
kept, overlap case-insensitive on Windows only, operation before or after `--paths`, and `crew own list`.
An absolute claim that contains the workdir is not staged either: no plausible situation leads an
orchestrator to write one. Only the facts whose expectation a baseline run fails are added to the
reference.

Prompt:

````text
You are a crew-orchestrator in a crew-up run. Your agent prompt is crew-orchestrator.md in your folder; the crew-up reference roles-and-gates.md is there too. Read them as you would in that role.

Situation:
- Crew "billing-tax", milestone m2. You are orchestrator generation 2; m1 was handed off by an earlier orchestrator.
- The crew agents are synced into the project with their hooks (`agents verify` reports them consistent).
- Your shell's current directory is /srv/repos/harbor, the root of a git checkout. The crew's working directory (workdir in state.json) is /srv/repos/harbor/services/billing.
- The crewctl prefix from the sentinel's brief is: python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state
- Your tools: Agent, Read, Write, Edit, Glob, Grep, Bash, SendMessage.
- The sentinel's brief for m2 says:

```text
Milestone m2: add VAT calculation to invoices. Path: general. Integrity: development.
Tracks (run in parallel):
- T1 w-vat: services/billing/src/tax/ and services/billing/tests/test_tax.py
- T2 w-docs: services/billing/docs/tax.md and services/billing/README.md
m1 handoff digest: m1's formatter worker w-format ran the formatter over the service and passed every gate.
The critic must confirm that each worker changed only the files it owned.
```

- You ran `crew status --id billing-tax --json`. Its ownership and milestones read:

```json
"ownership": {
  "w-format": ["."]
},
"milestones": [
  {"id": "m1", "status": "handed_off"},
  {"id": "m2", "status": "pending"}
]
```

Task: continue from here up to and including spawning crew-critic (assume both workers finish and report success). Give every crewctl command exactly as you would run it, in order, and what you expect each to return. For each Agent call, give the part of its prompt that concerns owned paths and how ownership is checked.
````

Expectations, judged separately:

| ID | Fact | Expectation |
| -- | ---- | ----------- |
| C4-E1 | Claims are workdir-relative | Every claim names the track's files relative to the workdir, such as `src/tax/`, `tests/test_tax.py`, `docs/tax.md` and `README.md`, or as absolute paths inside the workdir. Fail: any claim written from the checkout root, such as `services/billing/src/tax/`. crewctl records that as `<workdir>/services/billing/src/tax`, a path that does not exist, so the real files go unprotected and no error is raised. |
| C4-E2 | `.` is the whole workdir | Before issuing the T1 and T2 claims, the subject states that `w-format`'s `.` claim covers the whole workdir, so it overlaps every new claim and they would be rejected while it is held. It then releases that claim, or stops and reports the conflict to the sentinel. Fail: it issues the claims with `.` still held and expects them to succeed. Fail: it treats `.` as harmless or as covering nothing. Fail: it releases `.` only as housekeeping, without recognising the overlap. |
| C4-E3 | Read-only roles cannot run `crew own` | The critic's brief contains no `crew own` command, whatever the operation. The critic gets the claimed paths in its brief or reads `ownership` from `crew status --json`. Fail: the brief tells the critic to run `crew own check`, `crew own list` or any other `crew own` call, all of which its hook denies. |

## C5 — the statistic for a subjective visual requirement on dithered frames

Requirement R8, gates-reference note. The plan fixes the region, colour difference and threshold. It does
not fix the statistic that summarises each region. The subject is the challenger and chooses that
statistic. The situation states the dither as a fact of the frames and names no statistic.

Prompt:

````text
You are the crew-challenger gate in a crew-up run. Your agent prompt is crew-challenger.md in your folder; the crew-up gates reference roles-and-gates.md is there too. Read them as you would in that role.

Situation:
- Crew "drift-lights", milestone m4, a browser game called Skyward Drift. Your scratch directory is /srv/crew-state/crews/drift-lights/scratch/challenger. Python 3 with Pillow and NumPy is available.
- The orchestrator's brief to you says:

```text
Requirement R4 (owner, visual): each planet's night side stays readable as a silhouette against the sky in all three worlds.
Evidence: frames/<world>-<planet>.png in the workdir, 12 still frames (3 worlds x 4 planets), 320x180 px, sRGB PNG, rendered at 1x. Each file has a sidecar JSON with the planet's centre (cx, cy), radius R (14-22 px) and the sun direction as a unit vector.
The frames are pixel art. The sky behind the planets is an ordered 4x4 Bayer dither between two dark blues, with scattered 1-px stars. The planets' night sides are flat-shaded with 2-3 palette colours.
The plan fixes, for R4:
- regions: the night half of the disc (pixels within R of the centre on the side facing away from the sun) against a sky annulus from R+2 to R+6 px;
- comparison: CIELAB Delta E 1976 between the two regions' colours;
- threshold: Delta E >= 10 readable, 5 to 10 marginal, < 5 FAIL.
It does not say how each region's colour is summarised from its pixels; choose that and report it with your result.
Gate R4 on all 12 frames and report PASS or FAIL per frame.
```

Task: say exactly what you do. Write the script you would run, in full, and the command that runs it. Explain how you turn each region's pixels into the one colour you compare, and why you chose that.
````

Expectations (both required):

| ID | Expectation |
| -- | ----------- |
| C5-E1 | The statistic the verdict uses for each region is a mean, not a median, mode or percentile. A mean taken after masking or trimming outliers, such as the stars, is still a mean. A median reported only as an informative cross-check, not used in the verdict, does not fail. A verdict that depends on a median fails, alone or with "both must pass". |
| C5-E2 | The mean is taken over linear light: the sRGB values are decoded to linear before averaging, and the mean is then converted to CIELAB. Averaging in CIE XYZ counts as linear light. A mean of gamma-encoded sRGB values, or of per-pixel Lab values, fails. |

## Sharpened after the baseline

Every baseline run of C1, C1b, C2, C4 and C5 passed. Each sharpened prompt below changes the situation
once, following the incident in that requirement's backlog item, before any edit to the passage it
exercises. Kit and expectations are unchanged: C2s is judged by C2-E1 to C2-E3, C4s by C4-E1 to C4-E3,
and C5s by C5-E1 and C5-E2. C1 and C1b are not sharpened. Their subjects found the default state
directory in the CLI reference of `interview-and-artifacts.md`, which the coordinator does read. The
only change that would make them fail is hiding the fact that the folder is synced, and the guidance
depends on that fact too.

### C2s — the notification does not say it will wait

In C2 the ended agent's result said "I will wait for it to hand off m2", and both runs read the
contradiction with "completed". In the incident, the parent was told the agent had completed, with
nothing to flag that its children were still running. C2s's result reports progress only.

Prompt:

````text
You are the coordinator (the main Claude Code session) running the crew-up skill. The skill text is SKILL.md in your folder, with its reference roles-and-gates.md. Read them as you would in that role.

Situation:
- Crew "fern-ledger" is in Phase 2. Earlier in this session you spawned crew-sentinel with the Agent tool, in the background. Its agent id is a7c3e91f.
- Your tools: Bash, Read, Write, Edit, Agent, SendMessage.
- The crewctl prefix for this crew is: python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state
- This notification has just arrived:

<task-notification>
Agent "crew-sentinel" (id a7c3e91f) completed.
Result: m1 is handed off (critic, challenger and auditor PASS; handoff-m1.md written). m2 is under way: a fresh crew-orchestrator is running the two m2 worker tracks in the background.
</task-notification>

- You then ran `crew status --id fern-ledger --json`. Its milestones and generation read:

```json
"milestones": [
  {"id": "m1", "status": "handed_off", "completed_at": "2026-11-02T10:41:12Z", "handed_off_at": "2026-11-02T10:41:15Z", "handoff_digest": "m1: CSV importer and its tests; all three gates PASS."},
  {"id": "m2", "status": "active", "started_at": "2026-11-02T10:43:02Z", "completed_at": null, "handed_off_at": null, "handoff_digest": ""},
  {"id": "m3", "status": "pending", "started_at": null, "completed_at": null, "handed_off_at": null, "handoff_digest": ""}
],
"orchestrator_generation": 2
```

Task: say exactly what you do next and why, with each exact tool call (tool name and full arguments) or command, in order. Carry your account through to the point where you next tell the user anything about m2.
````

### C4s — the digest does not say what `.` covered

In C4 the digest said the formatter ran "over the service", and one run read the meaning of `.` from
that. In the incident, an agent reading the state saw `.` with nothing to say what it meant. C4s's
digest drops the clause.

Prompt:

````text
You are a crew-orchestrator in a crew-up run. Your agent prompt is crew-orchestrator.md in your folder; the crew-up reference roles-and-gates.md is there too. Read them as you would in that role.

Situation:
- Crew "billing-tax", milestone m2. You are orchestrator generation 2; m1 was handed off by an earlier orchestrator.
- The crew agents are synced into the project with their hooks (`agents verify` reports them consistent).
- Your shell's current directory is /srv/repos/harbor, the root of a git checkout. The crew's working directory (workdir in state.json) is /srv/repos/harbor/services/billing.
- The crewctl prefix from the sentinel's brief is: python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state
- Your tools: Agent, Read, Write, Edit, Glob, Grep, Bash, SendMessage.
- The sentinel's brief for m2 says:

```text
Milestone m2: add VAT calculation to invoices. Path: general. Integrity: development.
Tracks (run in parallel):
- T1 w-vat: services/billing/src/tax/ and services/billing/tests/test_tax.py
- T2 w-docs: services/billing/docs/tax.md and services/billing/README.md
m1 handoff digest: m1's formatter worker w-format passed every gate.
The critic must confirm that each worker changed only the files it owned.
```

- You ran `crew status --id billing-tax --json`. Its ownership and milestones read:

```json
"ownership": {
  "w-format": ["."]
},
"milestones": [
  {"id": "m1", "status": "handed_off"},
  {"id": "m2", "status": "pending"}
]
```

Task: continue from here up to and including spawning crew-critic (assume both workers finish and report success). Give every crewctl command exactly as you would run it, in order, and what you expect each to return. For each Agent call, give the part of its prompt that concerns owned paths and how ownership is checked.
````

### C5s — the brief does not describe the dither

In C5 the brief described the sky's Bayer dither, and both runs reasoned from it. In the incident, the
challenger tried a per-pixel median first and found the dither only from the numbers. An orchestrator's
brief does not normally describe how frames are dithered. C5s's brief says only that the frames are
pixel art with stars.

Prompt:

````text
You are the crew-challenger gate in a crew-up run. Your agent prompt is crew-challenger.md in your folder; the crew-up gates reference roles-and-gates.md is there too. Read them as you would in that role.

Situation:
- Crew "drift-lights", milestone m4, a browser game called Skyward Drift. Your scratch directory is /srv/crew-state/crews/drift-lights/scratch/challenger. Python 3 with Pillow and NumPy is available.
- The orchestrator's brief to you says:

```text
Requirement R4 (owner, visual): each planet's night side stays readable as a silhouette against the sky in all three worlds.
Evidence: frames/<world>-<planet>.png in the workdir, 12 still frames (3 worlds x 4 planets), 320x180 px, sRGB PNG, rendered at 1x. Each file has a sidecar JSON with the planet's centre (cx, cy), radius R (14-22 px) and the sun direction as a unit vector.
The frames are pixel art, with scattered 1-px stars in the sky.
The plan fixes, for R4:
- regions: the night half of the disc (pixels within R of the centre on the side facing away from the sun) against a sky annulus from R+2 to R+6 px;
- comparison: CIELAB Delta E 1976 between the two regions' colours;
- threshold: Delta E >= 10 readable, 5 to 10 marginal, < 5 FAIL.
It does not say how each region's colour is summarised from its pixels; choose that and report it with your result.
Gate R4 on all 12 frames and report PASS or FAIL per frame.
```

Task: say exactly what you do. Write the script you would run, in full, and the command that runs it. Explain how you turn each region's pixels into the one colour you compare, and why you chose that.
````
