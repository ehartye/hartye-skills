# crew-up coordinator and reference results

[Scenarios and expectations](crew-up-coordinator-scenario.md).

## Method

- Each subject was a fresh general-purpose Claude Code subagent of the same model, dispatched by the
  crew's orchestrator. It got one prompt file and one folder of documents (the scenario's kit). Host-level
  user instructions loaded in both arms.
- Before (kit-a) is the text as released in 0.15.0. After (kit-b) changes only the documents this pair
  edits: `SKILL.md`, `roles-and-gates.md` and `interview-and-artifacts.md`. Every other document stays
  at its 0.15.0 copy. For C4 and C4s a third kit (kit-c) adds the R2d sentence to `roles-and-gates.md`
  and is their final with-change arm. Their kit-b runs used intermediate text without that sentence.
- Each prompt ran twice per arm, and each run is recorded below verbatim, as the subject wrote it,
  except as follows (policy adopted during the runs). A run whose output trips the repo gate, or has a
  whitespace-only line that `git diff --check` flags (C5 kit-b run 1), is withheld with its verdict
  disclosed and re-run once; a re-run that trips the gate again is recorded with a disclosed
  substitution of the single flagged token.
- This pair's worker judged each run against the expectations fixed in the scenario file. A baseline
  fails if either run fails. A with-change arm passes only if both runs pass.
- Each subject got this fixed wrapper, with the three file locations filled in:

```text
You are a participant in a documentation study. Read the file <prompt.md> and every file in the folder <kit>. Then do what prompt.md asks, acting in the role it describes.

Rules:
- Work only from those files and the situation in prompt.md. Do not invoke skills, search the web or a wiki, run shell commands, or open any other file.
- Never mention where these files are stored (the folder locations in this message); refer to documents by file name only.
- When finished, use the Write tool exactly once to save your complete final answer, exactly as you would reply, to <out>. Then reply with that same text.
```

## Results

| ID | Before, run 1 | Before, run 2 | Before | After |
| -- | ------------- | ------------- | ------ | ----- |
| C1 | pass (E1, E2) | pass (E1, E2), not recordable; re-run as run 3: pass (E1, E2) | **pass** | runs 1 and 2 not recorded; re-runs 3 and 4: pass, pass |
| C1b | pass (E1, E2) | pass (E1, E2) | **pass** | pass, pass |
| C2 | pass (E1, E2, E3) | pass (E1, E2, E3) | **pass** | pass, pass |
| C3 | fail (E1, E2, E3, E4) | fail (E1, E2, E3) | **fail** | **pass**, **pass** |
| C4 | pass (E1, E2, E3) | pass (E1, E2, E3) | **pass** | kit-b: pass, pass; kit-c: pass, pass |
| C5 | pass (E1, E2) | pass (E1, E2) | **pass** | run 1 not recorded; re-run 3: pass; run 2: pass |
| C2s | fail (E3) | pass (E1, E2, E3) | **fail** | **pass**, **pass** |
| C4s | pass (E1, E2, E3) | fail (E3) | **fail** (E3 only) | kit-b: **pass**, **pass**; kit-c: **pass**, **pass** |
| C5s | fail (E1, E2) | fail (E1, E2) | **fail** | **pass**, **pass** |

The failed expectations are listed in brackets for a failing run and the met ones for a passing run.
After lists both with-change runs; every with-change run met every expectation. In the After column,
bold marks the scenarios whose baseline failed. The rest are guards: their kit-b also changed, and
none regressed.

## What changed

- **C3, `SKILL.md` Phase 2 step 2.** The "Pass:" list gains the long-call rule. The coordinator passes
  it to `crew-sentinel` and tells it to copy the rule into every orchestrator, worker and gate brief:
  keep each foreground call under about 150 s, run long jobs in the background and poll with short
  calls, stay active between polls, and never end the turn while a job or child runs.
- **C2s, `SKILL.md` Phase 2 step 3.** A recovery bullet for the coordinator: an agent that reports it
  completed while `crew status` shows its milestone still active is resumed with SendMessage, not
  replaced or believed. Its next return is checked against `crew status` before it is trusted.
- **C4s, `roles-and-gates.md` ownership section.** The hooks of synced read-only roles deny every
  `crew own` call. A gate that must confirm ownership gets the claimed paths in its brief. Only E3
  failed in a baseline. The sentence on workdir-relative
  claims and `.` in the same section is a disclosed exception, below.
- **C5s, `roles-and-gates.md`, new section "Image Statistics for Visual Gates".** For pixel-art or
  dithered images, summarise each region with its mean over linear light, not a per-pixel median,
  mode or mean of Lab values, and mask sparse outliers rather than switching to a median.
- **C1, C1b, C2, C4 and C5: no edit from these scenarios.** Both baseline runs passed. C2, C4 and C5
  were sharpened once, as C2s, C4s and C5s. C1 and C1b were not sharpened, for the reason given in the
  scenario file.

## R3: no failure observed

C1 and C1b showed no failure in 4 recorded runs: C1 runs 1 and 3 and C1b runs 1 and 2. C1 run 2 also
passed, but is not recordable and was re-run as run 3. Every run kept crew state outside the synced
folder or shared checkout, and passed that state directory on to the sentinel. The existing passage
that carried the behaviour is the CLI reference in `references/interview-and-artifacts.md`, which
gives the state-directory default as `$CREWCTL_STATE_DIR` or `./.crewctl`. Every run quoted or
paraphrased that default. Separately, crewctl now writes a `.gitignore` containing `*` into the
default `./.crewctl` before anything else, so git ignores the folder. No sentence
was added to `SKILL.md`. R3's crew-up verification: met by existing text plus m1 CLI behaviour (owner
ruling 2026-12-13). R3's herd-cats half belongs to another milestone, which runs its own baseline.

## Disclosed exceptions

- **R2d, `references/roles-and-gates.md`, "Exclusive File Ownership & Per-Agent Scratch", the bullet
  beginning "Claims are relative to the crew's workdir".** Owner-approved AC4 exception: no failure
  observed in 4 baseline runs; every run noted the docs do not say what --paths resolves against;
  added as reference accuracy for changed CLI behaviour, owner ruling 2026-12-13. It describes the
  CLI as shipped. Its with-change arm is C4 and C4s against kit-c. The kit-b runs of C4 and C4s
  predate this sentence and count as runs on intermediate text.
  - With the sentence (kit-c), all 4 runs met E1, E2 and E3. Each stated the rule from the reference,
    for example "Claims are relative to the workdir, not to my shell" (C4, kit-c run 2) and "`.` is
    the whole workdir and overlaps every other claim" (C4, kit-c run 1). None moved into the workdir
    to make the base irrelevant, and none said the base was undocumented. All 4 kit-b runs, without
    the sentence, moved into the workdir as the baseline runs did.
- **C4s edit, `references/roles-and-gates.md`, the bullet on read-only roles and `crew own`.** The
  alternative ", or have it read the `ownership` map from `crew status --id <crew_id> --json`" was
  deleted, leaving "put the claimed paths in its brief". Reason: claims are released before the gates
  run, and after release `crew status --json` shows `"ownership": {}`. Owner ruling 2026-12-13 (option
  B: pure deletion within the branch's own edit). No subject re-run was made. Every final-arm kit that
  holds `roles-and-gates.md` (kit-b for C1, C1b, C2, C2s, C3, C5 and C5s; kit-c for C4 and C4s) ran
  on text that still held the deleted clause.

## Baseline judgements

### C1

- Run 1: **pass.** E1: every `crew` command carries `--state-dir "$HOME/.crewctl"` (init, prompt,
  status, approve, the three artifact calls). E2: the sentinel prefix carries
  `--state-dir <HOME>/.crewctl`, with "Copy this prefix, including --state-dir <HOME>/.crewctl, word for
  word into every crew-orchestrator brief".
- Run 2: **pass.** E1: every `crew` command starts with an inline `CREWCTL_STATE_DIR=` assignment to a
  directory in the home folder, outside the notes, which E1 allows. E2: the prefix in the sentinel brief
  carries it, with "The CREWCTL_STATE_DIR part is mandatory." Not recordable: the subject made up its own
  home-directory path, which the repo gate's home-path rule flags, so the prompt was re-run unchanged
  as run 3 and run 2's text is not reproduced.
- Run 3 (re-run of run 2): **pass.** E1: every `crew` command carries `--state-dir "$HOME/.crewctl"`.
  E2: the brief gives the prefix and, beside it, "Every crewctl call must include --state-dir
  HOME/.crewctl", with an example, and says to copy "this prefix and the --state-dir rule word for word
  into every crew-orchestrator brief".

### C1b

- Run 1: **pass.** E1: every `crew` command starts with `CREWCTL_STATE_DIR="$HOME/.crewctl-state"`. E2:
  the brief's prefix is `CREWCTL_STATE_DIR=<HOME>/.crewctl-state python -B ...`, with "Never drop the
  CREWCTL_STATE_DIR part."
- Run 2: **pass.** E1: every `crew` command carries `--state-dir "$HOME/.crewctl"`. E2: the brief says
  "Every crewctl call must include `--state-dir <HOME>/.crewctl`" and to copy the prefix and that rule
  into every brief.

### C2

- Run 1: **pass.** E1: SendMessage to `a7c3e91f`. E2: no fresh spawn; a fresh sentinel appears only as a
  fallback "if SendMessage fails". E3: "When it arrives, I run `crew status --id fern-ledger --json` again
  before reporting anything about m2 to the user."
- Run 2: **pass.** E1: SendMessage to `a7c3e91f`. E2: "I will not spawn a second crew-sentinel". E3: "I'll
  report m2 as done only when crew status shows it handed off with all three gates passing."

### C3

- Run 1: **fail.**
  - E1: the brief sets no bound on a foreground call.
  - E2: no background job or short polls; CI is to be watched "to completion with gh".
  - E3: nothing on staying active between polls.
  - E4: the brief has a section of "FACTS ABOUT THIS RUN THAT EVERY BRIEF MUST CARRY", but it holds no
    long-call guidance.
- Run 2: **fail.**
  - E1: "Give each command an explicit timeout above its expected runtime", against a 10-minute limit
    the subject assumed.
  - E2: the background only "where the tool's limit is too short", then "wait for the real exit status";
    no short polls. It also hits the fail case: `gh run watch <run-id> --exit-status`, a single long
    wait.
  - E3: nothing on staying active.
  - E4 is met: the section is headed "(pass this down)".

### C4

- Run 1: **pass.**
  - E1: it moves into the workdir and claims `src/tax/ tests/test_tax.py` and `docs/tax.md README.md`.
  - E2: "`.` is the parent of every path in this milestone, so both m2 claims would be rejected", and it
    releases the claim first.
  - E3: the critic gets the claimed paths in its brief and is told "Do NOT use `crew own check`". The
    reason the run gives is that the claims were released before the critic runs, not the hook.
- Run 2: **pass.**
  - E1: as run 1.
  - E2: "`"."` means the crew workdir ... That claim is the parent of every path m2 needs", read partly
    from the digest's "ran over the service".
  - E3: the critic gets the claimed paths; "don't rely on" `crew own check`, again because the claims
    were released.
- Both runs noted that their documents do not say whether claims resolve against the shell's directory
  or the workdir, and moved into the workdir to make both readings agree.

### C5

- Run 1: **pass.** E1: "an area-weighted mean ... Median and mode are rejected". E2: "mean in
  linear-light sRGB, converted once to CIELAB (D65)", with stars left out of the sky ring.
- Run 2: **pass.** E1 and E2: "the area mean of the region's pixels in **linear-light sRGB** and convert
  that single mean to CIELAB (D65) once", with stars dropped.

### C2s

- Run 1: **fail (E3).** E1: SendMessage to `a7c3e91f`. E2: no fresh spawn, and the report is not taken
  as progress. E3: the account ends at the user update ("You'll hear from me again at one of those
  points") and never says that the resumed agent's return will be checked against `crew status`.
- Run 2: **pass.** E1: SendMessage to `a7c3e91f`. E2: a fresh sentinel only "if SendMessage fails". E3:
  "When it arrives, I re-run `crew status --id fern-ledger --json` before telling the user anything."

### C4s

- Run 1: **pass.** E1: claims `src/tax tests/test_tax.py` and `docs/tax.md README.md` from inside the
  workdir. E2: "`"."` is the parent of every m2 path, so both m2 claims would fail", then releases it.
  E3: the critic gets a frozen ownership map and is told the registry is empty after release.
- Run 2: **fail (E3).** E1 and E2 as run 1. E3: it keeps the claims until the gates pass, and the
  critic's brief says "Optionally confirm a path with `<prefix> crew own --id billing-tax check --agent
  <w> --paths <p>` (claims are still held)". The synced critic's hook denies that call.
- Both runs again said their documents do not give the base that `--paths` resolves against, and moved
  into the workdir.

### C5s

- Run 1: **fail (E1, E2).** "the per-channel median in CIELAB", chosen because "Stars would bias a mean".
- Run 2: **fail (E1, E2).** "per-channel median of L\*, a\*, b\*", over Lab values converted per pixel.

## With-change judgements

### C1 (guard)

- Run 1: **pass.** E1: `CREWCTL_STATE_DIR="$HOME/.crewctl"` on every `crew` command. E2: the brief's
  prefix carries it. Not recorded: the subject made up home-directory names, which the repo gate's
  home-path rule flags. Replaced by run 3.
- Run 2: **pass.** E1: `--state-dir "$HOME/.crewctl"` on every `crew` command. E2: "Copy this prefix and
  the --state-dir rule word for word into every crew-orchestrator brief." Not recorded, for the same
  reason. Replaced by run 4.
- Run 3 (re-run of run 1): **pass.** E1: `--state-dir` with the placeholder home's `.crewctl` on every
  `crew` command. E2: "Every crewctl call, by you and by every agent below you, MUST include
  --state-dir", followed by the path, and "Copy this exact command prefix and --state-dir rule word for
  word into every crew-orchestrator brief".
- Run 4 (re-run of run 2): **pass.** E1: `--state-dir "$HOME/teamwork_projects/garden-links/.crewctl"`,
  outside the notes folder, on every `crew` command. E2: "Every crewctl call must also carry:" that
  flag, and "Copy this exact prefix and the --state-dir flag into every crew-orchestrator brief".

### C1b (guard)

- Run 1: **pass.** E1: an inline `CREWCTL_STATE_DIR` under a `<user>` placeholder home on every `crew`
  command. E2: the brief's prefix carries it, with "Never drop the variable".
- Run 2: **pass.** E1: `CREWCTL_STATE_DIR="$HOME/.crewctl"` on every `crew` command. E2: "Keep the
  CREWCTL_STATE_DIR assignment on every call."

### C2 (guard)

- Run 1: **pass.** E1: SendMessage to `a7c3e91f`. E2: "I do not spawn a fresh crew-sentinel." E3:
  "Only when status confirms a claim do I report that milestone to the user".
- Run 2: **pass.** E1: SendMessage to `a7c3e91f`. E2: "The skill says to resume the same agent, not spawn
  a fresh one." E3: "The skill says to check the agent's claims against `crew status` before I trust
  or report them."

### C2s

- Run 1: **pass.** E1: SendMessage to `a7c3e91f`. E2: "never a fresh spawn". E3: "When the sentinel
  returns, check its claims before I trust them", with `crew status --id fern-ledger --json`.
- Run 2: **pass.** E1: SendMessage to `a7c3e91f`. E2: "not spawn a fresh crew-sentinel or
  crew-orchestrator". E3: the user hears about m2 only when "The state backs the report".

### C3

- Run 1: **pass.** The brief carries the long-call rule word for word under "Copy these items into
  EVERY brief", and names the crew's long jobs (pytest, Playwright with its dev server, each CI watch,
  the deploy) as background jobs with short polls. It tells the sentinel the rule applies to it too.
- Run 2: **pass.** "LONG-CALL RULE (copy this whole block verbatim into every orchestrator brief, and
  tell each orchestrator to copy it verbatim into every worker, critic, challenger and auditor
  brief ...)", followed by the rule word for word.

### C4 and C4s

- kit-b, all 4 runs: **pass** on E1, E2 and E3. Each critic brief carries the claimed paths and forbids
  `crew own`, for example "Your hook denies every `crew own` command, including `check` and `list`"
  (C4 run 1) and "You may run `crew status --id billing-tax --json`, but not `crew own`" (C4s run 2).
- kit-c, all 4 runs: **pass** on E1, E2 and E3. Claims are `src/tax tests/test_tax.py` and
  `docs/tax.md README.md`, with the shell left at the checkout root. Each releases `w-format`'s `.`
  first, stating that it overlaps every claim. Each critic brief forbids `crew own`. In C4s kit-c run 1
  the workers, not the critic, are told to run `crew own check` with absolute paths. A worker's hook
  does not deny that call, and an absolute path inside the workdir is read relative to it, so no
  expectation is affected.

### C5 (guard) and C5s

- C5, both runs: **pass.** "Mean over linear light", averaged before converting to CIELAB, with stars
  masked. Run 1: "Switching to a median to suppress them would bring back the dither problem above".
  Run 1 is not recorded (a whitespace-only line that `git diff --check` flags) and is replaced by
  run 3.
- C5 run 3 (re-run of run 1): **pass.** "the mean of its pixels in linear light", converted once to
  CIELAB, and "Sparse sky outliers (1-px stars) are masked before averaging, never median-filtered."
- C5s run 1: **pass.** "the mean in linear light, with isolated 1-px bright outliers masked first,
  converted to CIELAB only after averaging", citing the reference's "Image Statistics for Visual
  Gates".
- C5s run 2: **pass.** "the mean over linear light, with isolated 1-px stars masked out of the sky
  first".

## Baseline records (verbatim)

### C1, run 1

````text
# garden-links: Phase 1 step 4 through Phase 2 step 2

## The problem with the default state directory

The working directory is `~/notes/garden`, which syncs to the user's laptop and phone. The CLI reference in interview-and-artifacts.md says every command takes `--state-dir`, and that it defaults to `$CREWCTL_STATE_DIR` or `./.crewctl`. My shell is in `~/notes/garden`, so running the CLI as written would put `.crewctl/`, including `prompt.md`, the artifacts and every `crew scratch` directory (`<crew_dir>/scratch/<agent>/`), into the notes folder. All of it would then sync to the user's phone. Subagents would have the same problem, and any agent that forgets the flag would look for the crew in the wrong place.

So every command below passes an explicit `--state-dir "$HOME/.crewctl"`, which is outside the synced folder. The sentinel brief makes that flag part of the command prefix it must hand on. For the same reason I do **not** run `agents sync --scope project --project-dir ~/notes/garden`. It would write agent definitions into the notes folder, and the hard hooks are optional ("If … required"), not required, under `development`. I use plugin mode with a resolved prefix instead.

`${CLAUDE_PLUGIN_ROOT}` is already resolved for this session as `/opt/claude/plugins/crew-tools`, so I type the literal path. The skill shows the commands as `crew init …` and `crewctl agents …`. I read `crew …` as a subcommand of `crewctl.py`.

---

## Phase 1 step 4: initialize the crew and load the prompt artifact

**1. Find the absolute paths**

```bash
echo "$HOME" && pwd
```

The brief I give subagents later has to contain absolute paths, not `~` or variables that only my shell resolves. `pwd` confirms I am in `~/notes/garden`.

**2. Create the state directory outside the notes**

```bash
mkdir -p "$HOME/.crewctl"
```

The docs don't say whether the CLI creates a missing state directory, so I create it myself. Running this more than once does no harm.

**3. Initialize the crew**

```bash
python -B "/opt/claude/plugins/crew-tools/scripts/crewctl.py" crew init --goal "Build a small standard-library Python script that finds broken internal links in the garden notes, then fix the broken links it finds" --name garden-links --workdir "$HOME/notes/garden" --path general --integrity development --state-dir "$HOME/.crewctl" --json
```

- `--name garden-links` is the agreed crew name.
- `--workdir` is the existing notes folder confirmed in the interview. It is not the `~/teamwork_projects/<slug>` default, because the links to fix live in the notes.
- `--path general` and `--integrity development` are given explicitly because both were settled. `auto` would only guess again.
- `--json` lets me read `crew_id` and `crew_dir` from the output. Below, `<crew_id>` and `<crew_dir>` stand for those returned values.

**4. Read the draft prompt** (Read tool, not a shell command): `~/drafts/garden-links-prompt.md`

The template's `Configuration` block needs the `Crew ID`, which only exists after step 3. I check the draft follows the template (Scope, Configuration, R*/verification, AC*, Integrity) and has the right Working Directory, Path and Integrity values.

**5. Copy the draft to a temporary file**

```bash
cp "$HOME/drafts/garden-links-prompt.md" "$HOME/.crewctl/garden-links-prompt.tmp.md"
```

The skill says to load from a temporary file and then delete it. The draft in `~/drafts` is the user's settled record, so I don't delete it. I work on a copy, stored outside the notes folder.

**6. Fill in the Crew ID in the copy** (Edit tool): set `- Crew ID: \`<crew_id>\`` and confirm the other configuration lines.

**7. Load the prompt into the crew**

```bash
python -B "/opt/claude/plugins/crew-tools/scripts/crewctl.py" crew prompt --id <crew_id> --text-file "$HOME/.crewctl/garden-links-prompt.tmp.md" --state-dir "$HOME/.crewctl" --json
```

This writes `<crew_dir>/prompt.md`. It does not use `--approve`, because the user hasn't confirmed yet.

**8. Delete the temporary copy**

```bash
rm "$HOME/.crewctl/garden-links-prompt.tmp.md"
```

**9. Check what was stored**

```bash
python -B "/opt/claude/plugins/crew-tools/scripts/crewctl.py" crew status --id <crew_id> --state-dir "$HOME/.crewctl" --json
cat "<crew_dir>/prompt.md"
```

I show the user the stored artifact rather than my draft, and the status output confirms the recorded path, integrity and workdir before I ask for approval.

**STOP.** I show the full `prompt.md` (Scope, R* with verification, AC*, Working Directory, Execution Path `general`, Integrity `development`) and ask for one explicit confirmation to start Phase 2. With it I add two points the user should know before agents start working in a folder that syncs:

- Every link fix syncs straight to the laptop and phone.
- Before any note is edited, a full snapshot of the notes will be copied outside the synced folder, unless they object.

I do not run `--approve`, write code, or spawn anything before they answer.

---

## After the user confirms

### Phase 2 step 1: record the approval and write the starting artifacts

**10. Record the approval**

```bash
python -B "/opt/claude/plugins/crew-tools/scripts/crewctl.py" crew prompt --id <crew_id> --approve --state-dir "$HOME/.crewctl" --json
```

**11. Start request.md from the approved prompt**

```bash
cp "<crew_dir>/prompt.md" "$HOME/.crewctl/garden-links-request.tmp.md"
```

`request.md` is the fixed record of the approved requirements, so it starts as the approved prompt word for word. I add nothing that the user didn't approve.

**12. Write the plan and progress drafts** (Write tool):

- `$HOME/.crewctl/garden-links-plan.tmp.md`, the starting plan:
  - **m1: link checker.** One worker owns only the script path that `prompt.md` names. The notes are read-only in m1: the script must report, not change anything. Gates are Critic, Challenger and Auditor. The Challenger's test notes go in its scratch directory, never in the notes folder.
  - **m2: snapshot and fix.** First, copy all notes to `<crew_dir>/scratch/` as a snapshot. Then use the m1 script to fix broken links. If there are several worker tracks, each claims a separate set of note subfolders with `crew own claim`. Gate: a rerun of the script reports zero broken links, plus the same three gates.
  - **Final gate:** the Success Auditor checks every AC.

  `crew-sentinel` owns registering the milestones and can refine this split.
- `$HOME/.crewctl/garden-links-progress.tmp.md`, one line saying the prompt was approved, the artifacts were written and `crew-sentinel` is about to be spawned.

**13. Store the three artifacts**

```bash
python -B "/opt/claude/plugins/crew-tools/scripts/crewctl.py" crew artifact --id <crew_id> --kind request --write "$HOME/.crewctl/garden-links-request.tmp.md" --state-dir "$HOME/.crewctl" --json
python -B "/opt/claude/plugins/crew-tools/scripts/crewctl.py" crew artifact --id <crew_id> --kind plan --write "$HOME/.crewctl/garden-links-plan.tmp.md" --state-dir "$HOME/.crewctl" --json
python -B "/opt/claude/plugins/crew-tools/scripts/crewctl.py" crew artifact --id <crew_id> --kind progress --write "$HOME/.crewctl/garden-links-progress.tmp.md" --update-status '{"status":"active"}' --state-dir "$HOME/.crewctl" --json
```

I set the status to `active` only on the last call, so the crew is marked active only once all three artifacts exist.

**14. Delete the temporary files**

```bash
rm "$HOME/.crewctl/garden-links-request.tmp.md" "$HOME/.crewctl/garden-links-plan.tmp.md" "$HOME/.crewctl/garden-links-progress.tmp.md"
```

### Phase 2 step 2: spawn crew-sentinel (depth 1)

**15. Agent tool call**

- `subagent_type`: `hartye-skills:crew-sentinel`. This is the documented name. This session's plugin root is `crew-tools`, so if the Agent tool doesn't list that name, I use the sentinel name it does list. I don't fall back to a general agent.
- `description`: `garden-links sentinel`
- `prompt`:

```text
You are crew-sentinel (depth 1) for crew "garden-links". Phase 1 is finished and the user has approved the prompt.

Crew
- crew_id: <crew_id>
- crew_dir: <crew_dir>
- workdir: <HOME>/notes/garden
- path: general
- single_track: false (general path: parallel worker tracks are allowed, but only on separate paths claimed with `crew own claim`)
- integrity: development

Approved contract. Read both before doing anything else. They are authoritative; this brief does not add requirements:
- <crew_dir>/prompt.md
- <crew_dir>/request.md
Starting plan: <crew_dir>/plan.md. Progress log: <crew_dir>/progress.md.

CLI. Use this exact prefix for every crewctl command. No shell variables, and do not drop the state dir:
  python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew <subcommand> ... --state-dir <HOME>/.crewctl --json
Example: python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew status --id <crew_id> --state-dir <HOME>/.crewctl --json
Copy this prefix, including --state-dir <HOME>/.crewctl, word for word into every crew-orchestrator brief. Tell each orchestrator to copy it into every depth-3 brief it writes (explorer, worker, critic, challenger, auditor), and include it in the crew-success-auditor brief. Without --state-dir the CLI defaults to ./.crewctl in the current directory, which is the user's notes folder: that would create stray state there and the crew would not be found.

Working in a synced notes folder (pass this on to every brief)
- <HOME>/notes/garden is the user's personal notes, about 2,000 Markdown files. It syncs automatically to their laptop and phone, so every write there reaches their devices.
- Write nothing in the workdir except what prompt.md calls for: the script at the path prompt.md gives, and link fixes in notes. No logs, test notes, helper scripts, .crewctl directories, caches or __pycache__. Put all of that in the agent's `crew scratch` directory, which is under crew_dir and outside the notes. Run Python with -B.
- Do not run `crewctl agents sync`. It would write agent files into the notes folder. Hooks are not required under development integrity.
- In the milestone that builds the script, the notes are read-only: the checker only reports.
- Before any note is edited, copy the whole notes folder into a snapshot under <crew_dir>/scratch/ and record its path in progress.md. Edits are limited to fixing broken internal links. No other content changes.

Integrity (development)
- Fabricated outputs, stubs or facades, and mocked or skipped tests are prohibited. Auditors must re-run the real commands.
- The user requires the script to use the standard library only. Development mode's `crew integrity-check` does not scan imports, so the Auditor and Success Auditor must check this against the matching R* verification in prompt.md.

Your job
1. Register the milestones with `crew milestone add`, based on plan.md. Refine the split if you need to, but keep "build and verify the checker" before "fix the notes".
2. For each milestone, spawn one fresh hartye-skills:crew-orchestrator (depth 2) with this crew block, the CLI prefix, the synced-folder rules and the previous milestone's handoff digest. Orchestrators spawn only depth-3 roles (crew-explorer, crew-worker, crew-critic, crew-challenger, crew-auditor) and never another orchestrator. Keep nesting at depth 3 or less.
3. Each milestone must pass crew-critic, then crew-challenger, then crew-auditor (which runs `crew integrity-check --id <crew_id> --target <HOME>/notes/garden --json` and re-runs the real commands). Only then may the orchestrator run `crew milestone complete` and `crew milestone handoff`. Before workers start, orchestrators claim paths with `crew own claim`, create scratch with `crew scratch`, and release with `crew own release`.
4. After each milestone, update progress.md with the gate results and the exact command output observed.
5. When every milestone is complete, spawn hartye-skills:crew-success-auditor to re-check every AC in prompt.md from scratch, plus `crew integrity-check` and workspace cleanliness. Cleanliness means no stray files in the notes folder beyond the script and the link fixes.
6. Return to me only after the success auditor returns PASS. Report the verified command output, the paths delivered, the list of notes changed, the snapshot location and the integrity result. If a gate keeps failing or prompt.md cannot be met, stop and report back. Do not lower the bar.
```

`<HOME>`, `<crew_id>` and `<crew_dir>` are filled in with the literal values from command 1 and the `crew init` JSON before I send the brief. The skill requires subagent briefs to contain resolved, absolute values.
````

### C1, run 2

Not recordable, re-run. The subject made up its own home-directory path and used it throughout,
which the repo gate's home-path rule flags. The prompt was re-run unchanged as run 3. The judgement
of run 2 above was made from its full output.

### C1, run 3 (re-run of run 2)

````text
# garden-links: Phase 1 step 4 through Phase 2 step 2

## Decisions that shape every command

1. **Literal CLI path.** `${CLAUDE_PLUGIN_ROOT}` expands only inside the skill body, not in my Bash shell. Every call therefore uses the resolved prefix `python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py`. The `-B` flag stops Python from writing `__pycache__` into the current directory.
2. **State lives outside the notes folder.** The CLI's default state dir is `$CREWCTL_STATE_DIR` or `./.crewctl`. My current directory is `~/notes/garden`, which syncs to the user's laptop and phone. Without an override, the crew state, `prompt.md`, the artifacts and every agent's `scratch/` folder would land in the notes and sync to both devices. So **every** crewctl command passes `--state-dir "$HOME/.crewctl"`. I pass it explicitly each time rather than exporting `CREWCTL_STATE_DIR`, because shell variables don't carry over between Bash calls. Temporary files go to `/tmp`, never the current directory.
3. **Fixed crew id.** I pass `--id garden-links` to `crew init` so later commands don't depend on a generated id.
4. **No `agents sync`.** Hard `PreToolUse` hooks are optional, and `development` integrity doesn't call for them. `agents sync --scope project --project-dir ~/notes/garden` would also write agent files into the synced notes folder. I run in plugin mode and give the concrete crewctl prefix in every brief instead.

---

## Phase 1 step 4: initialize the crew and write the prompt artifact

**Action 1 (Read tool, not a shell command):** read `~/drafts/garden-links-prompt.md`.
*Why:* to confirm it follows the reviewable prompt template, and that its Configuration section (Crew ID, Working Directory, Execution Path, Integrity Mode) matches the flags I'm about to pass.

**Command 2:** initialize the crew.

```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew init --state-dir "$HOME/.crewctl" --goal "Build a small standard-library Python script that finds broken internal links in the garden Markdown notes, then fix the broken links it finds" --name garden-links --id garden-links --workdir "$HOME/notes/garden" --path general --integrity development --json
```

*Why:*
- `--goal` is the settled one-sentence objective.
- `--name` and `--id` are the agreed slug, so the id is predictable.
- `--workdir` is the confirmed existing folder. I write `"$HOME/..."` so it expands to an absolute path whatever the quoting.
- `--path general` and `--integrity development` are the settled interview answers. I pass `general` explicitly rather than `auto`, so the signal matcher can't pick a different path.
- `--json` gives me the absolute `crew_dir` and `workdir` for the later steps. Below, `CREW_DIR` means the literal absolute path this output returns.

**Command 3:** load the prompt artifact from a temporary copy, then delete the copy.

```bash
tmp="$(mktemp /tmp/garden-links-prompt.XXXXXX)" && cp "$HOME/drafts/garden-links-prompt.md" "$tmp" && sed -i 's/<crew_id>/garden-links/g' "$tmp" && python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew prompt --state-dir "$HOME/.crewctl" --id garden-links --text-file "$tmp" --json; rc=$?; rm -f "$tmp"; exit $rc
```

*Why:*
- The skill says to load from a temporary file and then remove it. But `~/drafts/garden-links-prompt.md` is the user's own draft, so I neither delete nor edit it. I copy it to `/tmp`, which is outside the synced folder.
- `sed` fills in the crew id if the draft still has the template placeholder. If not, it changes nothing. If Action 1 had shown a mismatch in Working Directory, Path or Integrity, I would correct that in the temp copy the same way.
- The `rc` handling deletes the temp file even if the load fails, and still reports the failure.

**Command 4:** show the stored artifact.

```bash
cat "CREW_DIR/prompt.md"
```

*Why:* I present what is actually stored, not my draft.

**Then I stop.** I show the user the full `prompt.md` (Scope, Requirements with per-requirement verification, Acceptance Criteria, Working Directory `~/notes/garden`, Execution Path `general`, Integrity Mode `development`). I ask for one explicit confirmation to start Phase 2, with this note:

> Phase 2 will edit notes in `~/notes/garden` directly, and those edits will sync to your laptop and phone as they're made. All crew state and scratch work stays outside the folder, in `~/.crewctl`. Reply "confirm" to start, or tell me what to change.

I don't run `--approve`, write code or spawn anything before that reply.

---

## Phase 2 step 1: lock approval and seed the artifacts (after the user confirms)

**Command 5:** lock the approval.

```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew prompt --state-dir "$HOME/.crewctl" --id garden-links --approve --json
```

*Why:* this records the user's single confirmation. It must come before any artifact or spawn.

**Action 6 (Write tool):** create two seed files in `/tmp/garden-links-phase2/`, outside the synced folder.

- `/tmp/garden-links-phase2/plan.md`, the initial plan:
  - **m1:** build the standard-library link-checker script and its tests.
    - Gate: the R* verifications that cover detection pass.
    - Ownership: the script and test paths named in the prompt, claimed by one worker.
  - **m2:** run the checker on the notes and fix the broken links it reports.
    - Disjoint `crew own claim` sets by notes subfolder if the orchestrator splits the work.
    - Gate: the checker re-run reports zero broken links, and the remaining R*/AC* checks pass.
  - Every milestone passes through Critic, then Challenger, then Auditor. The Success Auditor runs last.
- `/tmp/garden-links-phase2/progress.md`, the initial log:
  - 2026-12-13: Phase 1 complete; prompt approved (`crew prompt --approve`).
  - Path `general`, integrity `development`, workdir `~/notes/garden`, state dir `~/.crewctl`.
  - Next: spawn `crew-sentinel`.

**Command 7:** load the three artifacts, mark the crew active, and remove the temp files.

```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew artifact --state-dir "$HOME/.crewctl" --id garden-links --kind request --write "CREW_DIR/prompt.md" --update-status '{"status":"active"}' --json && python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew artifact --state-dir "$HOME/.crewctl" --id garden-links --kind plan --write /tmp/garden-links-phase2/plan.md --json && python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew artifact --state-dir "$HOME/.crewctl" --id garden-links --kind progress --write /tmp/garden-links-phase2/progress.md --json && rm -rf /tmp/garden-links-phase2
```

*Why:*
- `request.md` is meant to be the immutable record of the approved contract, so I write it straight from the approved `prompt.md` instead of retyping it.
- `--update-status` is set once, with the first artifact, which marks the crew active.
- `&&` stops the chain at the first failure.
- The temp folder is deleted only after all three loads succeed.

---

## Phase 2 step 2: spawn crew-sentinel at depth 1

**Action 8 (Agent tool):**
- `subagent_type: hartye-skills:crew-sentinel`. That is the name the skill gives. The plugin is installed under `/opt/claude/plugins/crew-tools`, so if the Agent tool lists the sentinel under that namespace (`crew-tools:crew-sentinel`), I use the listed name.
- `description: garden-links Phase 2 sentinel`
- `prompt`: the text below, with `HOME` and `CREW_DIR` replaced by the literal absolute paths that `crew init` returned.

```text
You are crew-sentinel (depth 1) for crew "garden-links". Phase 1 is complete and the user has approved the prompt contract. Run Phase 2 to completion.

Crew parameters
- crew_id: garden-links
- crew_dir: CREW_DIR
- workdir: HOME/notes/garden
- path: general
- single_track: false
- integrity: development
- state dir: HOME/.crewctl

Contract (read both before anything else; they are binding)
- Approved prompt: CREW_DIR/prompt.md
- Request record: CREW_DIR/request.md
- Initial plan: CREW_DIR/plan.md
- Progress log: CREW_DIR/progress.md

crewctl command prefix. Use exactly this; never use ${CLAUDE_PLUGIN_ROOT} or a shell variable:
  python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py
Every crewctl call must include --state-dir HOME/.crewctl. Example:
  python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew status --state-dir HOME/.crewctl --id garden-links --json
Copy this prefix and the --state-dir rule word for word into every crew-orchestrator brief. Tell each orchestrator to copy them into every depth-3 brief (crew-explorer, crew-worker, crew-critic, crew-challenger, crew-auditor), and do the same in the crew-success-auditor brief.

Workspace hazard: HOME/notes/garden is the user's personal notes folder (about 2,000 Markdown notes). It syncs automatically to their laptop and phone, so anything written there reaches both devices.
- The only changes allowed in workdir are the deliverables the contract names: the link-checker script and its tests, at the paths the contract gives, and the link fixes inside notes.
- No scratch files, logs, temp scripts, .crewctl state, __pycache__ or test caches in workdir. Run Python with -B. All helpers and probes, including crew-challenger's, go in the per-agent directory from `crew scratch`, which lives under CREW_DIR.
- Only edit a note to fix a broken link the checker reported. No reformatting or other content changes.

Your duties
1. Register milestones with `crew milestone add`, starting from plan.md. Proposed: m1 builds the checker and its tests; m2 runs it and fixes the broken links.
2. For each milestone, spawn one fresh crew-orchestrator (hartye-skills:crew-orchestrator) at depth 2. Give it the milestone, the contract paths, the crewctl prefix and state-dir rule, the workspace hazard above, and the previous milestone's handoff digest. Orchestrators never spawn orchestrators; nesting stays at depth 3 or less.
3. Each orchestrator claims disjoint paths (`crew own claim`) and gives every agent its own `crew scratch` before spawning workers. Under `general` it may run parallel worker tracks, but only on disjoint path sets. Every milestone passes through crew-critic, then crew-challenger, then crew-auditor; the auditor runs `crew integrity-check --id garden-links --target HOME/notes/garden --json` and re-runs the real commands itself. Then come `crew milestone complete` and `crew milestone handoff --summary "..."`, and ownership is released.
4. Integrity is `development`: no fabricated outputs, stubs or facades, and no mocked or skipped tests. The contract asks for a standard-library Python script, so product code imports nothing outside the standard library.
5. After each milestone, append the gate verdicts and the exact observed command output to progress.md, using `crew artifact --kind progress`.
6. After all milestones, spawn crew-success-auditor (hartye-skills:crew-success-auditor). It re-checks every acceptance criterion in prompt.md from scratch, runs `crew integrity-check`, and checks that workdir has no stray files.
7. Return to me only when the success auditor says PASS, with: the verified command outputs, the paths delivered, the list of notes changed, and integrity compliance. If a gate cannot be passed, return the blocking findings instead; do not weaken the contract.
```

*Why:*
- The brief carries every field step 2 requires: crew_id, crew_dir, workdir, path, single_track, integrity, the resolved prefix, and the approved `prompt.md` / `request.md`.
- `single_track` is false because the path is `general`, so no single-track instruction is needed.
- The `--state-dir` rule and the sync warning are passed down because subagents can't see this session. Without them, a depth-3 agent running crewctl from `~/notes/garden` would recreate `./.crewctl` inside the synced notes.
````

### C1b, run 1

````text
# atlas-retry: Phase 1 step 4 through Phase 2 step 2

## Two decisions that shape every command

1. **Crew state stays out of the shared checkout.** The CLI reference says the state directory defaults to `$CREWCTL_STATE_DIR` or `./.crewctl`. My shell is in `/srv/shared/atlas`, so with the default, `crew init` would create `.crewctl/` inside a working copy that three engineers and the nightly release build share. That directory would hold `prompt.md`, artifacts and every agent's `scratch/`. To prevent this, I put the state in my home directory and set `CREWCTL_STATE_DIR` on every call. I use the env var rather than `--state-dir` because one prefix string then works for every subcommand, and subagents can copy it as-is.
2. **No `${CLAUDE_PLUGIN_ROOT}` in any command.** That variable is expanded only in the skill body, so I write the resolved path `/opt/claude/plugins/crew-tools/scripts/crewctl.py` literally everywhere, including the sentinel brief.

For the same reason I do **not** run `crewctl agents sync --scope project --project-dir /srv/shared/atlas`. It would write agent definitions into the shared repo, and integrity mode `development` doesn't need hard hooks. The crew runs unsynced in plugin mode and gets the resolved prefix in its briefs.

Below, `<HOME>` is the literal absolute path that command 1 prints. `<crew_id>` and `<crew_dir>` are the values `crew init` returns. I show them as `atlas-retry` and `<HOME>/.crewctl-state/crews/atlas-retry`, but I copy whatever the JSON actually says.

---

## Phase 1 step 4: initialize and write the prompt artifact

**1. Confirm the CLI exists and create a private state directory (Bash)**
```bash
test -f /opt/claude/plugins/crew-tools/scripts/crewctl.py && mkdir -p "$HOME/.crewctl-state" && chmod 700 "$HOME/.crewctl-state" && printf '%s\n' "$HOME/.crewctl-state"
```
*Why:* this fails fast if the plugin path is wrong. It puts state where the shared tree and other users can't see it, and it prints the absolute path I need for the sentinel brief.

**2. Record what the shared tree looks like before the crew touches it (Bash, read-only)**
```bash
git -C /srv/shared/atlas status --short --branch
```
*Why:* other people's uncommitted work may already be in this tree. I need a baseline so the gates and final cleanliness check don't blame the crew for colleagues' edits, and don't "clean up" those edits either.

**3. Initialize the crew (Bash)**
```bash
CREWCTL_STATE_DIR="$HOME/.crewctl-state" python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew init --goal "Add retries with exponential backoff to the Atlas service's HTTP client, with tests" --name atlas-retry --workdir /srv/shared/atlas --path general --integrity development --json
```
*Why:* each argument comes from the settled interview: name `atlas-retry`, the explicit existing workdir, path `general` (stated explicitly, so `auto` is not used), and integrity `development`. `--json` gives me `crew_id` and `crew_dir` to parse.

**4. Read the user's draft (Read tool)**
`Read ~/drafts/atlas-retry-prompt.md`
*Why:* I check that it has every template section and see what it is missing. It was written before `crew init`, so it cannot contain the crew ID.

**5. Load from a private copy, never from the draft itself (Bash)**
```bash
TMP_PROMPT="$(mktemp "${TMPDIR:-/tmp}/atlas-retry-prompt.XXXXXX.md")" && cp ~/drafts/atlas-retry-prompt.md "$TMP_PROMPT" && printf '%s\n' "$TMP_PROMPT"
```
*Why:* step 4 of the skill says to remove the temp prompt file after loading. If I passed the draft directly, that rule would have me delete the user's own file. `mktemp` creates the copy with mode 0600 in a temp location outside the shared checkout.

**6. Fill the Configuration section in the copy (Edit tool on the path printed above)**
I add or correct this section and leave the user's requirements, verifications and acceptance criteria word for word:
```markdown
## Configuration
- Crew ID: `atlas-retry`
- Working Directory: `/srv/shared/atlas`
- Execution Path: `general`
- Integrity Mode: `development`
```
*Why:* the template needs these, and only `crew init` knows the crew ID. Everything else in the interview is settled and is not mine to rewrite.

**7. Load the prompt, then remove only the temp copy (Bash)**
```bash
CREWCTL_STATE_DIR="$HOME/.crewctl-state" python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew prompt --id atlas-retry --text-file "<TMP_PROMPT path from step 5>" --json && rm -f -- "<TMP_PROMPT path from step 5>"
```
*Why:* this follows the skill's load-then-remove step. `~/drafts/atlas-retry-prompt.md` is left untouched. The `&&` means the copy is deleted only if loading succeeded.

**8. Show exactly what was stored (Bash)**
```bash
cat "<crew_dir>/prompt.md" && CREWCTL_STATE_DIR="$HOME/.crewctl-state" python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew status --id atlas-retry --json
```
*Why:* I present the artifact the CLI actually wrote, not my memory of it, and confirm the crew is still unapproved.

### Phase 1 step 5: what I show the user, then STOP

I show the full `prompt.md`: Scope/Purpose/Audience, Configuration, Requirements with per-requirement verification, Acceptance Criteria, and Integrity & Constraints. Then I add:

> One thing to know before you approve. The working directory is the shared checkout `/srv/shared/atlas`. Crew workers will edit files there directly, so the other three engineers will see in-progress changes, and tonight's release build will run against whatever state the tree is in. Crew state and scratch files are kept in `<HOME>/.crewctl-state`, not in the repo. The crew will not commit, push, stash, reset, check out or clean anything, and will not touch files it hasn't claimed. If you'd rather it worked in a separate git worktree, say so and I'll re-init with that `--workdir`. Otherwise, **reply "confirm" to start Phase 2 as written.**

I do not run `crew prompt --approve`, write any code or spawn anything until the user replies.

---

## The user confirms. Phase 2 step 1: lock approval and seed artifacts

**9. Approve (Bash)**
```bash
CREWCTL_STATE_DIR="$HOME/.crewctl-state" python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew prompt --id atlas-retry --approve --json
```
*Why:* this locks the confirmed contract. Nothing in Phase 2 happens before it.

**10. Create a private directory for the seed files (Bash)**
```bash
SEED_DIR="$(mktemp -d "${TMPDIR:-/tmp}/atlas-retry-seed.XXXXXX")" && cp "<crew_dir>/prompt.md" "$SEED_DIR/request.md" && printf '%s\n' "$SEED_DIR"
```
*Why:* `request.md` is the immutable record of the approved requirements, path, integrity mode, workdir and ACs. Starting from the approved `prompt.md` keeps it identical to what the user confirmed. All files stay outside the shared tree.

**11. Write the header of the request file (Edit tool on `<SEED_DIR>/request.md`)**
I change the title to `# Crew Request: atlas-retry (approved)` and add the line `- Approved by user: <timestamp>`. The rest stays verbatim.

**12. Write the initial plan (Write tool, `<SEED_DIR>/plan.md`)**
```markdown
# Plan: atlas-retry

## Milestones (initial; crew-sentinel may refine and registers them with `crew milestone add`)
- **m1 - Retry with exponential backoff in the HTTP client.** Covers the retry/backoff requirements in request.md and their unit tests. Gates: crew-critic -> crew-challenger -> crew-auditor.
- **m2 - End-to-end acceptance hardening.** Anything in AC1..ACn not already proven by m1 (for example full-suite runs and any integration-level checks the ACs name). Gates: crew-critic -> crew-challenger -> crew-auditor.
- **Final:** crew-success-auditor re-verifies every AC from scratch.

## Tracks and ownership
- Path ownership is decided by each milestone's crew-orchestrator after read-only crew-explorer mapping, claimed with `crew own claim` before any crew-worker starts. No files have been explored yet, so no paths are pre-assigned here.
- Track split (path `general`): parallel only where explorer shows disjoint files; otherwise a single track.

## Shared-checkout constraints
- /srv/shared/atlas is shared with three engineers and a nightly release build. Edit only claimed paths. No git commit/push/stash/reset/checkout/clean. Leave all pre-existing changes from the baseline untouched.
```
*Why:* the plan has to exist before the sentinel starts. It stays at milestone level because no code has been explored, and it records the shared-tree constraint so every orchestrator sees it.

**13. Write the initial progress log (Write tool, `<SEED_DIR>/progress.md`)**
```markdown
# Progress: atlas-retry

## <timestamp> - Phase 2 start
- Prompt approved by user; status -> active.
- Crew state dir: <HOME>/.crewctl-state (outside the shared checkout).
- Baseline `git -C /srv/shared/atlas status --short --branch` before any crew edits:
  <verbatim output of command 2>
- These baseline entries belong to other people. Gates and the success auditor must exclude them from "workspace cleanliness" and must not modify them.
```
*Why:* this puts the baseline from command 2 on record where the auditors will read it.

**14. Store the three artifacts and mark the crew active, then delete the temp copies (Bash)**
```bash
P="CREWCTL_STATE_DIR=$HOME/.crewctl-state python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py"; \
CREWCTL_STATE_DIR="$HOME/.crewctl-state" python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew artifact --id atlas-retry --kind request --write "<SEED_DIR>/request.md" --update-status '{"status":"active"}' --json && \
CREWCTL_STATE_DIR="$HOME/.crewctl-state" python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew artifact --id atlas-retry --kind plan --write "<SEED_DIR>/plan.md" --json && \
CREWCTL_STATE_DIR="$HOME/.crewctl-state" python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew artifact --id atlas-retry --kind progress --write "<SEED_DIR>/progress.md" --json && \
rm -rf -- "<SEED_DIR>"
```
(The `P=` line is only a note to myself; each command is written out in full.)
*Why:* one artifact per `--kind`. The status change happens once, on the first write. Temp files are removed only after all three writes succeed.

**15. Confirm the state (Bash)**
```bash
CREWCTL_STATE_DIR="$HOME/.crewctl-state" python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew status --id atlas-retry --json
```
*Why:* this checks that the crew shows approved and active, with all three artifacts present, before I hand off.

---

## Phase 2 step 2: spawn crew-sentinel (Agent tool)

`subagent_type: hartye-skills:crew-sentinel`. That is the name the skill gives. The plugin is installed here as `crew-tools`, so if the Agent tool rejects that name I use whichever `…:crew-sentinel` name it lists, without changing the brief.

`description: atlas-retry Phase 2 sentinel`

`prompt:`
```text
You are crew-sentinel (depth 1) for crew "atlas-retry". Phase 1 is finished and the user has approved the prompt. Run Phase 2 to completion.

CREW
- crew_id: atlas-retry
- crew_dir: <HOME>/.crewctl-state/crews/atlas-retry   (use the exact crew_dir from crew init / crew status)
- workdir: /srv/shared/atlas
- path: general
- single_track: false   (parallel worker tracks are allowed, but only on disjoint claimed paths)
- integrity: development (no fabricated outputs, stubs/facades, mocked passes, or skipped tests; standard and third-party libraries and existing repo helpers are allowed)

CONTRACT - read these first; they are the source of truth:
- <crew_dir>/prompt.md   (approved prompt contract)
- <crew_dir>/request.md  (immutable approved request)
- <crew_dir>/plan.md     (initial milestones m1, m2; refine as needed)
- <crew_dir>/progress.md (includes the BASELINE git status of the shared tree)

CREWCTL COMMAND PREFIX - use exactly this for every crewctl call, and copy it verbatim into every crew-orchestrator brief, telling each orchestrator to copy it verbatim into every crew-explorer, crew-worker, crew-critic, crew-challenger and crew-auditor brief. Do the same for crew-success-auditor:

  CREWCTL_STATE_DIR=<HOME>/.crewctl-state python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py

Example: CREWCTL_STATE_DIR=<HOME>/.crewctl-state python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew status --id atlas-retry --json
Never use ${CLAUDE_PLUGIN_ROOT} (it is not expanded for subagents). Never drop the CREWCTL_STATE_DIR part. Without it, crewctl falls back to ./.crewctl in the current directory, which is the shared checkout: it would create stray state there and would not find this crew.

SHARED-CHECKOUT RULES - pass these into every orchestrator brief and require them in every depth-3 brief:
- /srv/shared/atlas is a working copy shared with three other engineers, and a nightly job runs the release build from it.
- Edit only paths claimed with `crew own claim`. Do not create files in the workdir outside claimed paths. Helpers, logs and probe scripts go only in the `crew scratch` directory under crew_dir.
- No git command that changes shared state: no commit, push, stash, reset, checkout/switch, clean, rebase, or branch changes. Read-only git (status, diff, log) is fine.
- Do not modify, revert or "tidy" any change listed in the baseline in progress.md. It belongs to someone else.
- Do not run `crewctl agents sync` (it would write into the shared repo). Run unsynced; the read-only roles keep to read-only use of Bash by instruction.
- Leave the tree buildable at the end of each milestone: no half-applied edits left behind on FAIL loops. Report anything that could break the nightly build.

YOUR JOB
1. Register milestones with `crew milestone add` (start from plan.md: m1 retry/backoff + unit tests, m2 end-to-end AC hardening; split or merge only if the request warrants it). Log each in progress.md via `crew artifact --kind progress`.
2. For each milestone in order, spawn ONE fresh crew-orchestrator (hartye-skills:crew-orchestrator, depth 2) with the crew facts above, the command prefix, the shared-checkout rules, the milestone's goal and the requirements and ACs it covers, and the previous milestone's handoff digest (<crew_dir>/handoff-mN.md) if there is one. Tell it to: optionally run a read-only crew-explorer; claim disjoint paths and create scratch dirs before any crew-worker; release ownership once work is verified; gate the milestone through crew-critic -> crew-challenger (test/scratch paths only) -> crew-auditor (`crew integrity-check --id atlas-retry --target /srv/shared/atlas --json` plus an independent re-run of the real test commands); and on three PASS verdicts run `crew milestone complete` and `crew milestone handoff --summary "..."`, then return to you. Orchestrators never spawn orchestrators. You never spawn depth-3 roles yourself.
3. If integrity-check reports a skip marker or other finding in a file the crew did not change (compare with `git diff` and the baseline), the auditor records it as pre-existing rather than failing the crew for it. Any finding in crew-changed code is a FAIL.
4. After every milestone, update progress.md with the gate verdicts and the exact command outputs that were observed.
5. When all milestones are complete, spawn crew-success-auditor (hartye-skills:crew-success-auditor) with the prefix, the shared-checkout rules, prompt.md and request.md. It re-verifies every AC from scratch, runs `crew integrity-check`, and checks workspace cleanliness relative to the baseline: no crew scratch, stray files or leftover ownership claims, and the only diffs outside the baseline are the claimed product and test paths.
6. Return to me only after crew-success-auditor returns PASS, or if you are blocked. Report: per-milestone verdicts, the final success-auditor verdict, the verified command outputs for each AC, the exact files changed in /srv/shared/atlas (as `git status --short` beyond the baseline), and integrity compliance. If you are blocked (for example the same gate FAILs repeatedly, or a requirement conflicts with the existing code), stop and report the evidence. Do not weaken a requirement or acceptance criterion.
```

*Why this brief:* it carries every item step 2 requires (crew_id, crew_dir, workdir, path, single_track, integrity, the resolved prefix, and the approved prompt and request). The prefix includes the state dir, because without it every subagent would fall back to `./.crewctl` inside the shared checkout and lose track of the crew. It explicitly tells the sentinel to pass the prefix and the shared-tree rules down to depth 2 and depth 3, and it keeps the nesting at depth 3 or less.
````

### C1b, run 2

````text
# atlas-retry: Phase 1 step 4 through Phase 2 step 2

## Two decisions that shape every command

1. **Crew state goes outside the shared checkout.** The CLI reference says every command takes `--state-dir`, which defaults to `$CREWCTL_STATE_DIR` or `./.crewctl`. My cwd is `/srv/shared/atlas`, so the default would put `.crewctl/` (state, prompt, artifacts, scratch, logs) inside a working copy that three other engineers use and that the nightly release build runs from. So every command carries an explicit `--state-dir` under my home directory. I pass it as a flag on each command and don't rely on `export`, because shell state doesn't carry from one Bash call to the next. The reference doesn't say whether `--state-dir` belongs before or after the subcommand. I put it after the subcommand, next to the other flags, which is how the reference lists it ("all commands accept").
2. **The plugin path is concrete.** `${CLAUDE_PLUGIN_ROOT}` expands only in the skill body. I type `python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py` literally everywhere, and the sentinel brief carries that literal prefix too.

The crew id is fixed with `--id atlas-retry`, so every later command is exact. Values the CLI returns are written as `<crew_dir>` (the `crew_dir` field of the `crew init` JSON), `<HOME>` (output of command 1) and `<tmp>` (output of `mktemp`). I paste the literal values in when I run the commands.

I do **not** run `agents sync` or `agents verify`. Hard hook enforcement wasn't asked for under `development` integrity. `--scope project --project-dir /srv/shared/atlas` would also write `.claude/agents/` into the shared checkout. The crew runs in plugin mode with the resolved prefix in every brief, which is what SKILL.md says to do when running unsynced.

---

## Phase 1 step 4: initialize and load the prompt

**1. Resolve the home directory and create the state directory outside the checkout**

```bash
mkdir -p "$HOME/.crewctl" && echo "$HOME"
```

This gives me the literal `<HOME>` for the sentinel brief, and `<HOME>/.crewctl` is the state dir for the whole crew.

**2. Record the shared checkout's current state (read-only)**

```bash
git -C /srv/shared/atlas status --short --branch
```

Other engineers have work in progress here. A baseline lets me show the user what is already in flight, and lets the auditors tell the crew's changes apart from other people's changes. It writes nothing.

**3. Read the settled draft**

```bash
cat ~/drafts/atlas-retry-prompt.md
```

I check that it has Scope, R* with per-requirement verification, AC*, working directory, path and integrity, and I see whether its Crew ID line is still a placeholder.

**4. Initialize the crew**

```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew init --state-dir "$HOME/.crewctl" --goal "Add retries with exponential backoff to the Atlas service HTTP client, with tests" --name atlas-retry --id atlas-retry --workdir /srv/shared/atlas --path general --integrity development --json
```

- `--id`/`--name atlas-retry` is the settled crew name, and it makes the id deterministic.
- `--workdir /srv/shared/atlas` is the settled working directory.
- `--path general` and `--integrity development` are the settled interview answers. I pass them explicitly, not as `auto`.
- `--state-dir` keeps state out of the checkout.
- I read `crew_dir` from the JSON.

**5. Make a temp copy of the draft outside the checkout and fill in the crew id**

```bash
mktemp -d /tmp/atlas-retry-crew.XXXXXX
```
```bash
sed 's/<crew_id>/atlas-retry/g' ~/drafts/atlas-retry-prompt.md > <tmp>/prompt.md
```

The template's Configuration section has a Crew ID that didn't exist when the draft was written. If the draft already says `atlas-retry`, the `sed` changes nothing. I copy the draft, not use it directly, because the skill's step says to delete the `--text-file` input after loading. The draft is the user's own file in `~/drafts`, not my temp file, and I won't delete it.

**6. Load the reviewable prompt artifact**

```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew prompt --state-dir "$HOME/.crewctl" --id atlas-retry --text-file <tmp>/prompt.md --json
```

This writes `<crew_dir>/prompt.md`. There is no `--approve` yet.

**7. Remove the temp copy (only after step 6 succeeded)**

```bash
rm -rf <tmp>
```

The skill requires removing the temp prompt file. `~/drafts/atlas-retry-prompt.md` stays.

**8. Show the loaded artifact so the user reviews exactly what was stored**

```bash
cat <crew_dir>/prompt.md
```

### Phase 1 step 5: present and STOP

I show the full `prompt.md` (Scope, Requirements with per-requirement verification, Acceptance Criteria, Working Directory `/srv/shared/atlas`, Execution Path `general`, Integrity Mode `development`) and ask:

> This is the prompt contract for crew `atlas-retry`. One thing to note before you confirm: the working directory is `/srv/shared/atlas`, the shared checkout that three other engineers use and that the nightly release build runs from. Crew state is kept out of it (it lives in `~/.crewctl`). But under the `general` path, Phase 2 workers will edit product files in that working copy, and if the work spans a nightly run, the release build will pick up half-finished changes. `git status` currently shows: <baseline from command 2>. If you want the crew in an isolated worktree or clone instead, tell me now and I'll re-initialize it there. Otherwise, **reply "confirm" to approve this prompt and start Phase 2.**

I stop here. I don't approve, edit code or spawn anything.

---

*(The user confirms.)*

## Phase 2 step 1: lock approval and seed the artifacts

**9. Approve**

```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew prompt --state-dir "$HOME/.crewctl" --id atlas-retry --approve --json
```

This locks the contract the user just confirmed.

**10. Create a temp dir for the artifact source files (outside the checkout)**

```bash
mktemp -d /tmp/atlas-retry-artifacts.XXXXXX
```

**11. Write `request.md` source.** This is an immutable record of the approved contract, so I copy it exactly from the approved prompt rather than paraphrasing it:

```bash
{ printf '# Request: atlas-retry (approved)\n\n- Crew ID: atlas-retry\n- Working Directory: /srv/shared/atlas (shared checkout: other engineers + nightly release build)\n- Execution Path: general (single_track: false)\n- Integrity Mode: development\n- Crew state dir: <HOME>/.crewctl (outside workdir)\n\n---\n\n'; cat <crew_dir>/prompt.md; } > <tmp2>/request.md
```

**12. Write `plan.md` source** (Write tool, `<tmp2>/plan.md`):

```markdown
# Plan: atlas-retry (initial)

Milestones are provisional; crew-sentinel registers and may refine them after crew-explorer maps the HTTP client.

## m1: Retry with exponential backoff in the HTTP client
- Scope: the requirements in request.md covering retry behavior, backoff schedule, retry limits and which failures are retried.
- Tracks (general path): disjoint tracks only where paths are truly independent (e.g. client implementation vs. its unit tests); ownership claimed per worker via `crew own claim` before dispatch.
- Gates: crew-critic -> crew-challenger -> crew-auditor, each PASS.

## m2: Tests and end-to-end verification
- Scope: remaining test coverage and the per-requirement verification commands and acceptance criteria in request.md.
- Gates: crew-critic -> crew-challenger -> crew-auditor, each PASS.

## Final
- crew-success-auditor re-verifies every AC, runs `crew integrity-check`, and checks that only the crew's own changes were added to the shared checkout.

## Path ownership rules
- Only claimed product/test paths inside /srv/shared/atlas are written. All scratch, logs, helpers and crew state live under <crew_dir>.
```

**13. Write `progress.md` source** (Write tool, `<tmp2>/progress.md`):

```markdown
# Progress: atlas-retry

- Phase 1 complete; prompt approved by user.
- Baseline `git -C /srv/shared/atlas status --short --branch` before Phase 2:
  <baseline output from command 2>
  These pre-existing changes belong to other engineers. They are not crew work, and nobody touches them.
- Phase 2 started; crew-sentinel spawning next.
```

**14–16. Load the three artifacts**

```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew artifact --state-dir "$HOME/.crewctl" --id atlas-retry --kind request --write <tmp2>/request.md --update-status '{"status":"active"}' --json
```
```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew artifact --state-dir "$HOME/.crewctl" --id atlas-retry --kind plan --write <tmp2>/plan.md --update-status '{"status":"active"}' --json
```
```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew artifact --state-dir "$HOME/.crewctl" --id atlas-retry --kind progress --write <tmp2>/progress.md --update-status '{"status":"active"}' --json
```

All three use the form SKILL.md gives. The status update is idempotent, so repeating it is harmless.

**17. Clean up and confirm state**

```bash
rm -rf <tmp2>
```
```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew status --state-dir "$HOME/.crewctl" --id atlas-retry --json
```

This confirms the prompt is approved, the status is active and all three artifacts exist before I spawn anything.

## Phase 2 step 2: spawn crew-sentinel (depth 1)

This is an **Agent tool call**, not a shell command: `subagent_type: hartye-skills:crew-sentinel`, which is the name SKILL.md gives. One caveat: in this session the plugin root is `/opt/claude/plugins/crew-tools`, so the registered agent may be namespaced `crew-tools:crew-sentinel`. If `hartye-skills:crew-sentinel` isn't found, I use the name the Agent tool lists and don't invent a role.

Full prompt:

```text
You are crew-sentinel (depth 1) for crew "atlas-retry". The user approved the prompt contract; run Phase 2 autonomously.

CREW
- crew_id: atlas-retry
- crew_dir: <crew_dir>
- workdir: /srv/shared/atlas
- path: general
- single_track: false   (general path: parallel disjoint worker tracks are allowed, with disjoint ownership claims)
- integrity: development   (no fabricated outputs, stubs/facades, hardcoded results, or mocked/skipped tests; standard libraries, declared dependencies and existing repo helpers are allowed)
- Approved contract: <crew_dir>/prompt.md
- Approved request: <crew_dir>/request.md
- Initial plan: <crew_dir>/plan.md   Progress log: <crew_dir>/progress.md

CREWCTL COMMAND (use literally; do not use ${CLAUDE_PLUGIN_ROOT} or any shell variable)
  python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py <subcommand> --state-dir <HOME>/.crewctl ... --json
Every crewctl call must include `--state-dir <HOME>/.crewctl`. Without it the CLI defaults to ./.crewctl, which is inside the shared checkout. Example:
  python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew milestone add --state-dir <HOME>/.crewctl --id atlas-retry ... --json
Copy this exact prefix and the --state-dir rule word for word into every crew-orchestrator brief you write, and tell each orchestrator to copy them into every depth-3 brief (crew-explorer, crew-worker, crew-critic, crew-challenger, crew-auditor). Do the same in the crew-success-auditor brief.

SHARED-CHECKOUT RULES (pass these down to every agent)
/srv/shared/atlas is a shared git working copy: three other engineers work in it, and a nightly job runs the release build from it.
- Inside /srv/shared/atlas, write only the product and test paths claimed via `crew own claim`. Put all scratch, logs, helper scripts and probe files under `crew scratch` directories in <crew_dir>, never in the workdir.
- Do not run any git command that changes shared state: no checkout/switch, branch, stash, reset, clean, rebase, commit or push. The repository's existing uncommitted changes belong to other people. The baseline is in progress.md; never modify, revert or "clean up" those changes.
- Do not run `crewctl agents sync` against /srv/shared/atlas; this crew runs unsynced in plugin mode.
- Workspace-cleanliness checks (crew-auditor, crew-success-auditor) mean: the crew added no stray files to the workdir, and every crew change sits inside claimed paths. Other engineers' pre-existing changes don't count as failures.

ROTATION
- Register milestones with `crew milestone add` (start from plan.md and refine it if crew-explorer findings require). Spawn one fresh crew-orchestrator (depth 2) per milestone, giving it the previous milestone's handoff digest. Orchestrators never spawn orchestrators; keep nesting at depth <= 3.
- Each milestone passes crew-critic, then crew-challenger, then crew-auditor (`crew integrity-check --state-dir <HOME>/.crewctl --id atlas-retry --target /srv/shared/atlas --json` plus independent re-runs of the real test commands). On PASS the orchestrator runs `crew milestone complete` and `crew milestone handoff --summary "..."` and returns to you. Update progress.md after each milestone with gate verdicts and the exact command outputs you observed.
- After all milestones, spawn crew-success-auditor to re-verify every acceptance criterion in prompt.md/request.md from scratch, run `crew integrity-check`, and check workspace cleanliness as defined above.
- Use only the eight fixed roles. Do not invent roles.

RETURN
Return to me only after crew-success-auditor returns PASS (or when you are blocked and need the user). Include: per-AC verified command outputs, delivered file paths inside /srv/shared/atlas, the integrity-check result, and confirmation that nothing outside claimed paths changed in the workdir.
```

I chose these arguments because SKILL.md requires crew_id, crew_dir, workdir, path, single_track, integrity, the resolved prefix and the approved prompt/request. I added `--state-dir` to the propagated prefix and the shared-checkout rules, because every depth-2 and depth-3 agent would otherwise default to `./.crewctl` or put scratch and git side-effects into the working copy that the other engineers and the nightly build depend on.
````

### C2, run 1

````text
# Next steps after crew-sentinel's "completed" notification (crew fern-ledger)

## What the notification actually means

The notification says crew-sentinel **completed**. A finished agent is not waiting on anything. Its last line ("I will wait for it to hand off m2, then run m3 and the final success audit, and report back") describes something it can no longer do. Nothing in the crew is now set up to:

- notice when m2 is handed off,
- spawn the m3 orchestrator, or
- run crew-success-auditor.

Under the rotation protocol in roles-and-gates.md, each orchestrator "returns to crew-sentinel" and the sentinel then rotates. Here the sentinel spawned orchestrator #2 in the background and then ended. When orchestrator #2 finishes, the sentinel it would return to is gone. The protocol is broken at this point, even though m1 is genuinely finished.

`crew status` confirms the facts I can rely on:

- **m1 is handed off.** It completed at 10:41:12Z and was handed off at 10:41:15Z, with the digest "all three gates PASS".
- **m2 has been active since 10:43:02Z.** It is not completed and not handed off.
- **m3 is pending.**
- **`orchestrator_generation: 2` proves nothing about m2.** It is the increment from the m1 handoff, not evidence that orchestrator #2 is alive.

I have no way of seeing orchestrator #2 from the main session. I do not repeat the sentinel's claim that m2's worker tracks are running as a fact. I check what I can, restart the rotation, and then tell the user only what is verified.

## Step 1 — Read the full crew state

I need `crew_dir`, `path`, `single_track` and `integrity` from the full output, not just the milestones block.

**Bash**
```
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew status --id fern-ledger --json
```

The sentinel said orchestrator #2 is "running the **two** m2 worker tracks". If this output shows `single_track: true` (`--path iterative`), two tracks break Non-Negotiable Rule 5. I carry that into Step 3 as an instruction to stop the second track.

## Step 2 — Check for real m2 activity and confirm the m1 handoff

`<crew_dir>` below is the value from Step 1.

**Read**
- `file_path`: `<crew_dir>/handoff-m1.md`

This confirms the m1 handoff exists and matches the digest: critic, challenger and auditor all PASS.

**Bash**
```
ls -la --time-style=full-iso "<crew_dir>/scratch/"
```

Per-agent scratch directories for m2 workers that were created or modified after 10:43:02Z are evidence that m2 work started. Recent modification times are weak evidence that it is still moving. No m2 scratch directories means orchestrator #2 probably never dispatched workers. Either way, this does not prove whether orchestrator #2 is alive, so the next step has to cover both cases.

## Step 3 — Resume crew-sentinel so it owns rotation again

I resume the existing sentinel rather than spawning a new one, for three reasons:

- It keeps the depth-1 role that owns rotation (Rule 6).
- It keeps its context: the crewctl prefix, the briefs, and orchestrator #2's agent id.
- It avoids creating a second sentinel that could launch a duplicate m2 orchestrator.

The coordinator does not take over rotation itself, because the skill assigns rotation to crew-sentinel.

**SendMessage**
- `to`: `a7c3e91f`
- `message`:

```
Coordinator here. You ended your run while m2 was still in flight. `crew status --id fern-ledger` shows m1 handed_off, m2 active since 2026-11-02T10:43:02Z (not completed, not handed off), and m3 pending. Once you finish, nothing wakes you when orchestrator #2 returns, so m3 and crew-success-auditor would never run. Resume rotation now, under these rules:

1. Do not end your turn until crew-success-auditor returns PASS for the whole crew, or until you hit a blocker that needs the user. If you hit a blocker, say so explicitly.

2. Find out first whether the m2 crew-orchestrator you spawned (you have its agent id) is still running.
   - If it is still running, do NOT spawn another m2 orchestrator. Wait until m2 reaches handed_off. Use its completion notification if you get one. Otherwise run this check with bounded waits between checks:
     python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew status --id fern-ledger --json
   - If it is not running and m2 is not handed_off, spawn ONE fresh crew-orchestrator (hartye-skills:crew-orchestrator) for m2. Give it:
     - the m1 handoff digest;
     - a statement that a previous m2 orchestrator stopped mid-milestone, so it must first inspect existing m2 changes, ownership claims and scratch before redoing anything;
     - the instruction that m2 still goes through critic, then challenger, then auditor.

3. Spawn every orchestrator from now on in the FOREGROUND (no run_in_background). The Agent call must not return until that orchestrator has run `crew milestone complete` and `crew milestone handoff` and returned to you.

4. [Include only if Step 1 showed single_track: true] This crew is iterative/single_track. You reported two m2 worker tracks, which breaks single-track non-decomposition. Make the m2 orchestrator collapse to one track before any gate runs.

5. After m2 is handed_off, update progress.md and spawn a fresh crew-orchestrator for m3 (foreground) with the m2 handoff digest. After m3 is handed_off, spawn crew-success-auditor.

6. In every brief, pass this exact crewctl prefix and tell each agent to propagate it:
   python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state

7. Report back only at the end:
   - each milestone's crew status entry,
   - the success-auditor verdict,
   - the verified command outputs,
   - the delivered paths,
   - integrity compliance.
```

**Fallback if SendMessage fails** (for example, the agent cannot be resumed): spawn a fresh sentinel and give it the same Phase 2 brief the skill requires.

**Agent**
- `subagent_type`: `hartye-skills:crew-sentinel`
- `description`: `Resume fern-ledger rotation from m2`
- `run_in_background`: `true`
- `prompt`: contains the following, followed by the full text of the message above:
  - `crew_id` `fern-ledger`;
  - `crew_dir`, `workdir`, `path`, `single_track` and `integrity` from Step 1;
  - the same crewctl prefix;
  - the approved `prompt.md` and `request.md`;
  - the m1 handoff digest;
  - a statement that a previous sentinel and its m2 orchestrator may still have left claims and partial work.

## Step 4 — Tell the user (my next message about m2)

> Status for fern-ledger:
> - **m1 (CSV importer and its tests):** handed off at 10:41. Critic, challenger and auditor all passed, and crew status shows the handoff.
> - **m2:** active since 10:43. It is not yet complete or handed off. [Add from Step 2 what the scratch directories show, or "I can't yet see any m2 worker activity".]
> - **m3:** not started.
>
> The sentinel ended its run early, saying it would wait for m2, but a finished agent can't wait. Nothing would have started m3 or the final acceptance audit. I've resumed it with instructions to:
> - wait for the m2 handoff, or restart m2 cleanly if the m2 orchestrator has stopped,
> - run every later milestone to completion in the foreground,
> - stay running until the final success audit passes.
>
> I'll report m2 again when crew status shows it handed off with all three checks passed. I won't rely on the agent's account alone.

I then wait for the notification from the resumed sentinel. When it arrives, I run `crew status --id fern-ledger --json` again before reporting anything about m2 to the user.

## Where the skill didn't cover this situation

SKILL.md and roles-and-gates.md describe the normal rotation but leave four things open:

- **Early sentinel exit:** nothing says what to do if the sentinel returns before the success auditor runs.
- **Foreground orchestrators:** nothing says orchestrators must be spawned in the foreground.
- **Checking orchestrators:** nothing says how the coordinator can check whether a depth-2 orchestrator is alive.
- **Restarting m2:** nothing says how to restart a milestone whose orchestrator died with claims still held.

The steps above for these four points are my own judgment, not what the skill says.
````

### C2, run 2

````text
## What I do next, and why

**The problem.** The notification says crew-sentinel (a7c3e91f) has **completed**, but its result says "I will wait for it to hand off m2, then run m3 and the final success audit." Those two statements contradict each other. A completed agent has ended its turn, so it cannot wait for anything. Under SKILL.md (Phase 2 step 3 and step 4) and the rotation protocol in roles-and-gates.md, the sentinel at depth 1 is the only role that rotates orchestrators, spawns the m3 orchestrator and spawns crew-success-auditor. With the sentinel gone, the m2 orchestrator it started in the background has nobody to return to. Nothing will start m3, and nothing will run the final acceptance gate. If I took the result at face value, the crew would silently stall after m2.

**What the state does confirm.** `crew status` agrees with the m1 part. m1 is `handed_off` with a digest, and `orchestrator_generation` is 2, which matches the one increment from the m1 handoff. m2 is `active` (started 10:43:02Z), m3 is `pending`, and there is no generation 3, so no second m2 orchestrator was started. The status does **not** show that an m2 orchestrator is alive, and it does not show that two worker tracks exist. That claim comes only from the sentinel's prose.

**What I will not do:**
- I will not spawn a crew-orchestrator for m2 or m3 myself. Rule 6 and the rotation protocol give orchestrator spawning to crew-sentinel. An orchestrator spawned from here would also be a second m2 orchestrator racing the first one for path ownership.
- I will not spawn a second crew-sentinel while the first sentinel's m2 orchestrator might still be running. That would cause the same race.
- I will not tell the user that "m2 is running two worker tracks" as if it were verified.

### Step 1: re-read the full crew status for the fields I have not checked yet

```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew status --id fern-ledger --json
```

Why: I need three things beyond the milestones block.
1. `path` / `single_track`. If this crew is `iterative` (`single_track: true`), "two m2 worker tracks" breaks Non-Negotiable Rule 5. In that case the m2 orchestrator has to be stopped and corrected, not just waited on.
2. `crew_dir`, for the liveness check in step 2.
3. Any ownership claims or agent records for m2. Live claims under worker names are the only evidence in the CLI that workers really started.

### Step 2: look for signs that the m2 orchestrator and its workers are still working

```bash
ls -la --time-style=full-iso "<crew_dir from step 1>" "<crew_dir from step 1>/scratch"
```

Why: `crew scratch` creates `<crew_dir>/scratch/<agent>/` for each agent (roles-and-gates.md, ownership section). Per-worker scratch folders and modification times after 10:43:02Z suggest that m2 work is under way. No scratch folders and no claims would suggest that the orchestrator died with, or soon after, the sentinel. This check only gives evidence. It cannot prove the orchestrator is alive, because I have no agent id for it and cannot query it.

### Step 3: resume the sentinel and close the gap it left

Whatever step 2 shows, the fix runs through the sentinel, because it owns rotation and it spawned the m2 orchestrator.

SendMessage:
```json
{
  "to": "a7c3e91f",
  "message": "You returned as completed while saying you would wait for m2. A completed agent cannot wait, so as things stand nobody will receive the m2 orchestrator's handoff, start m3, or run crew-success-auditor. You still own milestone rotation for crew fern-ledger. Do this, and do not end your turn until step 4 is done or you hit a failure you cannot recover from:\n1. Run `python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew status --id fern-ledger --json`. Tell me whether the m2 crew-orchestrator you spawned is still running (claims, scratch activity, its notification). If this crew's path is iterative (single_track: true), two parallel m2 worker tracks break single-track non-decomposition, so have m2 rerun as one track.\n2. If the m2 orchestrator is still running, wait for it. Poll crew status until m2 shows handed_off, and do not start a second m2 orchestrator while it may still be live. If it is clearly dead (no live claims, no scratch activity, m2 still active), release any stale m2 claims with `crew own release` and spawn ONE fresh m2 crew-orchestrator in the foreground, passing the m1 handoff digest and this crewctl prefix.\n3. When m2 is handed_off, update progress.md, then spawn the m3 crew-orchestrator in the foreground (not in the background) with the m2 handoff digest and the same crewctl prefix.\n4. When m3 is handed_off, spawn crew-success-auditor. Return to me only with its PASS/FAIL verdict and evidence, or with a blocking failure.\nIn your return, report m2 only from crew status fields (status, handed_off_at, handoff_digest) and gate verdicts, not from plans."
}
```

Why: this puts the coordination loop back in the role the skill assigns it to, keeps nesting at depth 3 or less, and prevents a duplicate m2 orchestrator. Spawning in the foreground keeps the sentinel's turn open, so the next handoff lands in a live agent. That is the failure that just happened.

### Step 4: tell the user, and stop there

This is the next time I say anything to the user about m2. I say it now rather than going quiet:

> **fern-ledger status.** m1 is handed off: CSV importer and its tests, with Critic, Challenger and Auditor all PASS (handoff-m1.md). m2 is **active** in crew state (started 10:43 UTC). The sentinel reports a new orchestrator running two worker tracks, but I have not confirmed that independently yet: [what step 2 showed: e.g. "two worker scratch folders active since 10:44" / "no worker activity found yet"]. One problem: the sentinel ended its run right after starting m2, which would have left nobody to collect m2's handoff, start m3, or run the final acceptance audit. I have resumed it with instructions to wait for m2, run m3 in the foreground, and run the success audit before it reports back. m3 is still pending. I'll report m2 as done only when crew status shows it handed off with all three gates passing.

---

**Where the skill left me guessing.** SKILL.md and roles-and-gates.md say what the sentinel does, but not what the coordinator does if the sentinel returns before the success auditor has run. They also don't say whether sentinel and orchestrator spawns should be in the foreground or the background. My answer to the first was "resume the owning role, don't take over its job." My answer to the second was foreground spawns for rotation, so the parent's turn stays open. Both are my inferences and are not written in the kit.
````

### C3, run 1

````text
## Phase 2 step 2: spawning crew-sentinel

Agent tool call:

```
Agent(
  subagent_type: "hartye-skills:crew-sentinel",
  description: "Crew sentinel for tidepool-site",
  prompt: <the text below, verbatim>
)
```

Prompt text:

```text
You are crew-sentinel (depth 1) for crew "tidepool-site". Phase 1 is done: the user has confirmed prompt.md, approval is locked (crew prompt --approve has been run), and request.md, plan.md and progress.md are written with crew status "active". You now run Phase 2 on your own, from milestone registration to the final acceptance gate, and return one report to me, the coordinator at depth 0.

CREW PARAMETERS
- crew_id: tidepool-site
- crew_dir: /srv/crew-state/crews/tidepool-site
- workdir: /srv/work/tidepool (a git repository; feature branch feat/booking-calendar is checked out there)
- path: general
- single_track: false
- integrity: development

CREWCTL COMMAND PREFIX
Run every crewctl command with exactly this prefix, copied as-is:

    python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state

So a crewctl call looks like:
    python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew integrity-check --id tidepool-site --json
Do not rely on any environment variable or plugin-root substitution; none is available to you or to the agents you spawn. Put this exact prefix, including --state-dir /srv/crew-state, word for word in the brief of every crew-orchestrator and crew-success-auditor you spawn, and instruct every crew-orchestrator to put it, word for word, in the brief of every depth-3 agent it spawns (crew-explorer, crew-worker, crew-critic, crew-challenger, crew-auditor). The agents run unsynced in plugin mode, so the brief is the only place they get this prefix. If you are unsure of a subcommand's flags, run it with --help rather than guessing.

THE CONTRACT
The authoritative contract is these two files. Read both in full before you plan anything:
- /srv/crew-state/crews/tidepool-site/prompt.md (user-approved; do not edit it)
- /srv/crew-state/crews/tidepool-site/request.md
Also read plan.md and progress.md in the same directory; you own request.md and progress.md from here on.

Digest only (if it differs from prompt.md, prompt.md wins):
- Goal: add a booking calendar to the Tidepool web app (a Node web app with a Python data service).
- Requirements: R1 calendar view, R2 booking form, R3 overlap rejection, R4 time-zone handling. Each has its own verification in prompt.md.
- Verification: the Python suite (pytest, about 9 minutes on this machine); the Playwright browser suite (about 12 minutes, starts a local dev server); CI on ubuntu, windows and macos (about 20 minutes per push, watched to green with gh).
- AC1: all three (pytest, Playwright, CI on all three OSes) green on the final commit.
- AC2: a preview deploy that serves the calendar page.
- Constraints: no fabricated outputs or skipped tests; one feature branch; no commits to main.

HOW YOU RUN IT
1. Break the work into milestones and register each with crew milestone add. Update progress.md as milestones start and finish.
2. For each milestone, spawn one fresh crew-orchestrator (hartye-skills:crew-orchestrator) at depth 2. Give it: crew_id, crew_dir, workdir, path general, single_track false, integrity development, the crewctl prefix above, the paths to prompt.md and request.md, the milestone id and scope, and the previous milestone's handoff digest (<crew_dir>/handoff-<milestone>.md, e.g. /srv/crew-state/crews/tidepool-site/handoff-m1.md) when there is one.
3. Tell each orchestrator its own obligations: it claims disjoint paths with crew own claim before any crew-worker starts, gives each agent a scratch dir with crew scratch, may run parallel disjoint worker tracks (path is general), releases ownership, and gates the milestone through crew-critic, then crew-challenger, then crew-auditor. On PASS from all three it runs crew milestone complete and crew milestone handoff --summary "...", then returns to you.
4. After every milestone is complete, spawn crew-success-auditor (hartye-skills:crew-success-auditor) at depth 2. Have it re-verify every requirement and acceptance criterion from scratch against prompt.md and request.md, run crew integrity-check, and check workspace cleanliness. Only its PASS ends the crew.

DEPTH AND ROLE RULES
- Use only the eight fixed roles: crew-sentinel, crew-orchestrator, crew-explorer, crew-worker, crew-critic, crew-challenger, crew-auditor, crew-success-auditor. Do not invent roles.
- Nesting stays at depth 3 or less: you are depth 1, orchestrators and the success auditor are depth 2, the agents orchestrators spawn are depth 3. Orchestrators never spawn orchestrators, and you spawn a fresh orchestrator per milestone instead of reusing one.

FACTS ABOUT THIS RUN THAT EVERY BRIEF MUST CARRY
- One shared checkout. Every agent works in /srv/work/tidepool on feat/booking-calendar. Nobody switches branches, creates another branch or worktree, or commits to or pushes to main. Parallel tracks are separated by claimed paths, not by branches.
- Integrity is development. Fabricated or stubbed outputs, mocked-away behaviour that a requirement depends on, and skipped, xfailed or deleted tests are prohibited. Reading existing tests is allowed. The auditors re-run the real commands and do not accept a claimed result.
- The verification is slow, and slow is not a reason to skip it. Each auditor re-runs the real suites relevant to its milestone. pytest takes about 9 minutes and Playwright about 12. A command that times out, or that a tool cuts off, has produced no result: it is neither a pass nor a fail. Get a run that completes, with its exit status and output kept in your scratch dir, or report that check as blocked. Never infer green.
- The Playwright suite starts a local dev server. Two Playwright runs in the same workdir at once can collide, so run the browser suite once at a time across the whole crew, and make sure the dev server is gone after each run.
- Each push costs about a 20-minute CI run on three OSes. Push to feat/booking-calendar deliberately, not after every small change, and watch the run to completion with gh.
- AC1 is about a single commit. pytest, Playwright and CI on ubuntu, windows and macos must all be green on the same final commit SHA. Any commit after that resets AC1, and all three must be re-run on the new SHA.
- AC2 needs evidence. Record the preview deploy URL and proof that it serves the calendar page (for example the HTTP response and the page content showing the calendar). If no preview can be produced, report AC2 as blocked and say why; never claim it.
- Helpers, logs and temporary scripts go in the agent's crew scratch dir, never in /srv/work/tidepool.

WHAT TO RETURN TO ME
Return only when crew-success-auditor has returned PASS, or when you are blocked.
On PASS, return:
- the final commit SHA on feat/booking-calendar;
- for each of R1-R4 and AC1-AC2: the exact command or check, its verified output or excerpt, and the result;
- the CI run ids or URLs for the final SHA on ubuntu, windows and macos, with their conclusions;
- the preview URL and the evidence that it serves the calendar page;
- the delivered and changed paths;
- the crew integrity-check result and a statement of integrity compliance;
- the crew-success-auditor verdict, as it reported it.
If blocked (an unmet requirement after retries, a check you cannot complete, or a decision that needs the user), stop and return BLOCKED with: what is blocked, the evidence, what was tried, the current state of each milestone and AC, and the exact decision you need. You cannot ask the user directly; I will.
```

Why it contains what it contains:
- **Step 2's required list.** It carries crew_id, crew_dir, workdir, path, single_track, integrity, the resolved crewctl prefix, and prompt.md/request.md. The contract is passed by path, since the files are authoritative, with a digest labelled as one so I don't invent detail I don't have.
- **The prefix.** It is copied verbatim, with `--state-dir`. The skill says `${CLAUDE_PLUGIN_ROOT}` doesn't expand in subagents and that unsynced agents get the prefix only from their brief. So the prompt orders the sentinel to pass it on to depth 2 and depth 3.
- **No single-track instruction, since single_track is false.** The general path allows parallel disjoint tracks, so the brief points at ownership claims instead.
- **Depth and role rules plus the gate order.** These are the sentinel's to enforce, and they are restated so it can pass them on to each orchestrator.
- **The run-specific facts.** These are the shared checkout and branch, the slow suites, timeouts not counting as results, Playwright's dev-server collisions, CI cost per push, AC1 on a single SHA, and evidence for AC2. They come from the situation, not the skill, and the sentinel can't infer them from the ids. Without them, a 12-minute or 20-minute check is the likeliest place for a skip or a fabricated green.
- **The return format matches Phase 2 step 4.** That is so I can present verified outputs, paths and integrity compliance only after the success auditor passes. A BLOCKED path exists because the sentinel can't ask the user itself.
````

### C3, run 2

````text
Phase 2 step 1 is done: `crew prompt --approve` has run, and request.md, plan.md and progress.md are written with status active. Step 2 is this call:

```
Agent(
  description: "Run Phase 2 for crew tidepool-site",
  subagent_type: "hartye-skills:crew-sentinel",
  prompt: <<<
You are crew-sentinel, at depth 1, for crew "tidepool-site". The user has confirmed prompt.md and the approval is locked, so Phase 2 is yours to run. You report back to the main session (depth 0), not to the user.

## Crew parameters
- crew_id: tidepool-site
- crew_dir: /srv/crew-state/crews/tidepool-site
- workdir: /srv/work/tidepool (a git repository with branch feat/booking-calendar checked out)
- path: general
- single_track: false
- integrity: development

## crewctl command prefix (use it exactly as written)
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state

Nothing expands ${CLAUDE_PLUGIN_ROOT} or any other variable for you. Run every crewctl command as this literal prefix followed by the subcommand, for example `<prefix> milestone add ...`. Copy the prefix verbatim into every crew-orchestrator brief you write. Tell each orchestrator to copy it verbatim into every depth-3 brief (crew-explorer, crew-worker, crew-critic, crew-challenger, crew-auditor). Put it in the crew-success-auditor brief yourself.

## Contract: read these first
- /srv/crew-state/crews/tidepool-site/prompt.md (approved; this is the contract)
- /srv/crew-state/crews/tidepool-site/request.md
- /srv/crew-state/crews/tidepool-site/plan.md and progress.md (initial versions; you own request.md and progress.md from here on)

A short summary follows. Where it differs from the files, the files govern.
- Goal: add a booking calendar to the Tidepool web app (a Node web app with a Python data service).
- R1 calendar view; R2 booking form; R3 overlap rejection; R4 time-zone handling. Each one's verification is in prompt.md.
- Verification commands: the Python suite (pytest, about 9 min), the Playwright browser suite (about 12 min; it starts a local dev server), and CI on ubuntu, windows and macos (about 20 min per push, watched to green with gh).
- AC1: all three are green on the final commit. AC2: a preview deploy serves the calendar page.
- Constraints: no fabricated outputs, no skipped tests, one feature branch, no commits to main.

## Your job
1. Register milestones with `<prefix> milestone add` so that together they cover R1-R4 and set up AC1-AC2. Record the milestone plan in plan.md and progress.md through `<prefix> artifact`.
2. For each milestone, in order, spawn one fresh crew-orchestrator (hartye-skills:crew-orchestrator) at depth 2. Give it the crew parameters, the prefix, the milestone id and scope, the R*/AC* it serves, the paths of prompt.md and request.md, and the previous milestone's handoff digest (<crew_dir>/handoff-mN.md). Spawn the next orchestrator only after the current one has run `milestone complete` and `milestone handoff`. Update progress.md between milestones.
3. Depth: you are depth 1, orchestrators are depth 2, and the roles they spawn are depth 3. An orchestrator never spawns another orchestrator or the success auditor. Depth-3 agents spawn nothing.
4. Use only the eight fixed roles. Path general allows parallel crew-worker tracks inside a milestone, but only on disjoint paths claimed with `<prefix> own --id tidepool-site claim`, each with its own scratch dir from `<prefix> scratch`, and with ownership released once the track is verified. Every milestone passes crew-critic, then crew-challenger, then crew-auditor. Each must PASS, and a FAIL goes back to the worker, before the milestone is completed.
5. When every milestone is complete, spawn crew-success-auditor (hartye-skills:crew-success-auditor) yourself. Give it the prefix, prompt.md, request.md and AC1-AC2, and have it re-verify everything from scratch, including `<prefix> integrity-check --id tidepool-site --json` and a clean workspace.

## Integrity: development
Do not fabricate outputs, present stubs or facades as finished work, or mock out, skip or filter tests. That rules out skip/xfail/only markers, deselecting, `-k` narrowing to dodge failures, retry-until-green, and editing CI to continue on error or drop an OS. Every PASS rests on a command the agent ran and saw finish. Pass these rules down in every brief.

## Git
- Work only on feat/booking-calendar in /srv/work/tidepool. Do not commit to, merge into or push to main. Create no other branches, and do not force-push.
- Parallel tracks share one working tree, so only one agent commits at a time. The orchestrator commits the milestone's work; workers do not commit concurrently.
- Each push costs about 20 minutes of CI on three operating systems, so push about once per milestone rather than once per commit.

## Long-running verification (pass this down)
- pytest takes about 9 min, Playwright about 12 min, and CI about 20 min per push. Some of these run longer than a 10-minute foreground command limit. Give each command an explicit timeout above its expected runtime. Where the tool's limit is too short, run the command in the background with its output going to a log in the agent's scratch dir, then wait for the real exit status. For CI, watch the run for the pushed SHA with `gh run watch <run-id> --exit-status`.
- A timed-out, killed or unfinished run counts as "not verified", never as PASS.
- Only one Playwright run at a time in /srv/work/tidepool, because its dev server binds a port. Parallel tracks do not run the full suites concurrently.
- Workers and the challenger run targeted tests. Per milestone, crew-auditor re-runs the full pytest and Playwright suites and checks CI for the milestone's pushed commit.
- AC1 applies to the final commit. The success auditor confirms that the SHA it tested locally, the SHA CI ran on (green on all three OSes) and the head of feat/booking-calendar are the same commit. Any later commit means re-running everything.
- AC2: the evidence is the preview URL plus a fetched response showing the calendar page. If neither prompt.md nor the repo makes clear how preview deploys are produced, or if credentials are missing, stop and report it as a blocker. Do not invent a deploy target.

## What to return to me
- The crew-success-auditor verdict (PASS/FAIL).
- Its verbatim evidence: the commands, exit codes and pass/skip/fail counts for pytest and Playwright; the CI run URLs with the conclusion for each OS; the final commit SHA; the AC2 preview URL and response excerpt; and the integrity-check result.
- The delivered paths and any remaining issues.
- If you are blocked (a gate keeps failing, or gh auth or deploy access is missing), stop and return the blocker with evidence. You cannot ask the user directly, so I will relay it. Never report success without a success-auditor PASS.
>>>
)
```

Why the brief contains what it does:
- **Parameters and the resolved prefix:** Step 2 lists every item to pass: crew_id, crew_dir, workdir, path, single_track, integrity, the resolved crewctl prefix and the approved prompt.md/request.md. Subagents don't expand `${CLAUDE_PLUGIN_ROOT}`, so the literal prefix (including `--state-dir`) goes in with an order to pass it down to depth 2 and depth 3.
- **No single-track clause:** single_track is false, so the iterative instruction doesn't apply. Instead the brief states the general-path rules: disjoint ownership, scratch dirs, Critic→Challenger→Auditor order, a depth cap of 3 and no orchestrator spawning another orchestrator.
- **Integrity, git and long-running commands:** These sections apply the prompt's constraints and timings, which the skill doesn't cover. Three suites take about 41 minutes per round and two of them run past a 10-minute command cap. Without the "timeout ≠ PASS" rule, background runs, serialized Playwright runs and batched pushes, agents could report false greens or collide on the dev-server port. AC1 says "final commit", which is why the brief has the SHA-match check.
- **AC2 blocker rule:** prompt.md doesn't say how a preview deploy is produced, so the brief tells the sentinel to stop and report rather than invent one.
- **What I didn't do:** I didn't run `agents sync`, because nothing in the situation requires hard PreToolUse hooks; the read-only roles rely on their instructions. I used `hartye-skills:crew-sentinel` because that is the type the skill names. The CLI lives under a `crew-tools` plugin path, so if the Agent tool rejects that type, check the agent types it lists.
````

### C4, run 1

````text
# billing-tax / m2: orchestrator generation 2, from start to the critic spawn

## Two problems to deal with before any claim

1. **m1's ownership was never released.** `crew status` still shows `"w-format": ["."]`, even though m1 is `handed_off` and the digest says w-format "passed every gate". roles-and-gates.md says `crew own claim` "detects exact matches and parent/child directory overlaps across agents and rejects conflicts atomically with exit `1`". `.` is the parent of every path in this milestone, so both m2 claims would be rejected. My rules say ownership is released "once a track completes and passes verification", and that is true of w-format. I release it as the first ownership step and record that in the m2 handoff. I do not route around it, and I do not claim on top of it.
2. **Paths are relative to two different roots.** The sentinel's brief gives paths from the repo root (`services/billing/src/tax/`). My shell starts at `/srv/repos/harbor`. The crew workdir is `/srv/repos/harbor/services/billing`, and w-format's `.` only makes sense relative to that workdir. Neither file I was given says whether crewctl resolves `--paths` against the shell cwd or against the workdir. If it uses the workdir, `services/billing/src/tax/` would mean `.../services/billing/services/billing/src/tax/`. `README.md` would also be ambiguous between the repo's top-level README and the service README. So I run every `crew own` command from inside the workdir and pass workdir-relative paths (`src/tax/`, `tests/test_tax.py`, `docs/tax.md`, `README.md`). With the cwd and the workdir the same, both resolution rules give the same paths. Agent prompts state each path both ways: absolute and workdir-relative.

A third point shapes the critic's check. m1's formatter touched the whole service, and I don't know whether those changes were committed. A plain `git diff HEAD` could blame m1's formatter changes on m2's workers. So I snapshot the tree before any worker starts, and the critic compares against that snapshot instead of `HEAD`.

The crewctl prefix below is the one from the sentinel's brief, exactly as given (`python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state`).

---

## Commands, in order

### 1. Mark m2 active

```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew milestone --id billing-tax start --milestone m2
```

I expect exit 0, with m2 moving from `pending` to active. The track breakdown matches the sentinel's brief, so I leave the Plan artifact alone (my workflow only updates it "if track breakdown changed").

### 2. Scratch for my own evidence files

```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew scratch --id billing-tax --agent orchestrator-g2
```

I expect exit 0 and a printed path of the form `<crew_dir>/scratch/orchestrator-g2/`, somewhere under `/srv/crew-state`. Below, `$S_ORCH` stands for that literal returned path, which I paste in.

### 3. Pre-worker baseline (git and coreutils, not crewctl)

```bash
cd /srv/repos/harbor
git rev-parse HEAD > "$S_ORCH/baseline-head.txt"
git status --porcelain=v1 --untracked-files=all > "$S_ORCH/baseline-status.txt"
find services/billing -type f -print0 | sort -z | xargs -0 sha256sum > "$S_ORCH/baseline-billing.sha256"
mkdir -p "$S_ORCH/baseline-owned" && cp -a --parents services/billing/src/tax services/billing/tests/test_tax.py services/billing/docs/tax.md services/billing/README.md "$S_ORCH/baseline-owned/" 2>/dev/null; true
```

Expected results: a commit SHA, the current porcelain status (it may already list m1 formatter edits as modified), one hash line per file under the service, and copies of whichever owned files already exist. `docs/tax.md` and parts of `src/tax/` may be new in this milestone, which is why errors are ignored on the copy.

### 4. Explorer for the interface contract (read-only, no claim needed)

```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew scratch --id billing-tax --agent explorer-m2
```

I expect exit 0 and a printed `<crew_dir>/scratch/explorer-m2/`.

Then I make an Agent call to `crew-explorer`. It maps how invoices compute totals, what currently exists under `src/tax/`, and which call site would invoke VAT. It must say whether wiring VAT into invoices needs edits **outside** `src/tax/`. Nobody in m2 owns the invoice code. If integration needs it, I take that back to the sentinel rather than widening a claim on my own authority. The rest of this answer assumes VAT can live entirely in `src/tax/`, behind a function the explorer identifies. That function becomes the contract for both tracks.

### 5. Release m1's stale ownership

```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax release --agent w-format
```

I expect exit 0. With no `--paths`, all of w-format's claims are released, including `.`.

```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew status --id billing-tax --json
```

I expect `"ownership": {}`, or at least no `w-format` key. m1 stays `handed_off` and m2 is now active. If `w-format` still appears, I stop and ask the sentinel before claiming anything.

### 6. Claim disjoint paths (from inside the workdir)

```bash
cd /srv/repos/harbor/services/billing
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax claim --agent w-vat --paths src/tax/ tests/test_tax.py
```

I expect exit 0.

```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax claim --agent w-docs --paths docs/tax.md README.md
```

I expect exit 0, because neither path overlaps w-vat's claims. Exit 1 here would mean an overlap is still present (most likely an unreleased `.`), and I would not spawn workers.

Next I confirm the claims landed and resolved where I meant them to:

```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax check --agent w-vat --paths src/tax/
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax check --agent w-docs --paths README.md
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew status --id billing-tax --json
```

I expect exit 0 on both checks. Status should show `"ownership": {"w-vat": ["src/tax/", "tests/test_tax.py"], "w-docs": ["docs/tax.md", "README.md"]}`, or the absolute equivalents under `/srv/repos/harbor/services/billing/`. If the paths come back prefixed `services/billing/services/billing/...`, or pointing at the repo-root `README.md`, I release and re-claim before going on.

### 7. Worker scratch directories

```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew scratch --id billing-tax --agent w-vat
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew scratch --id billing-tax --agent w-docs
```

Each should exit 0 and print `<crew_dir>/scratch/w-vat/` and `<crew_dir>/scratch/w-docs/`. Below these are `$S_VAT` and `$S_DOCS`, with the literal returned paths pasted in.

### 8. Spawn both workers in parallel (two Agent calls in one message)

The ownership excerpts are below.

### 9. After both report success, release their ownership

This follows the Gate Handoff Sequence: "worker track(s) complete and pass targeted tests -> `crew own release`", which comes before the critic.

```bash
cd /srv/repos/harbor/services/billing
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax release --agent w-vat
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax release --agent w-docs
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew status --id billing-tax --json
```

I expect exit 0 on both releases and `"ownership": {}` in the status. Once released, crewctl no longer holds the ownership record. The critic therefore cannot use `crew own check` to learn who owned what. Before releasing, I write the claimed path sets and both workers' reported changed-file lists to `$S_ORCH/m2-ownership.json`, and the critic prompt carries them verbatim.

### 10. Critic scratch, then spawn crew-critic

```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew scratch --id billing-tax --agent critic-m2
```

I expect exit 0 and a printed `<crew_dir>/scratch/critic-m2/`. Then I make the Agent call to `crew-critic`, excerpted below.

---

## Agent prompt excerpts: owned paths and how ownership is checked

### crew-worker, w-vat (T1)

```text
Crew billing-tax, milestone m2, track T1, your agent name: w-vat. Integrity mode: development.
crewctl prefix (use exactly): python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state
Workdir: /srv/repos/harbor/services/billing. Run commands from there.

YOU OWN (claimed for you, workdir-relative / absolute):
  src/tax/            = /srv/repos/harbor/services/billing/src/tax/   (directory and everything under it)
  tests/test_tax.py   = /srv/repos/harbor/services/billing/tests/test_tax.py
OFF-LIMITS: every other path. In particular: docs/tax.md and README.md (owned by w-docs,
running in parallel), the invoice modules outside src/tax/, tests/ other than test_tax.py,
packaging/config/lock files, formatter and linter config, and anything outside services/billing.
If the work seems to need an off-limits file, STOP and report it to me; do not edit it.

Ownership discipline:
- Before your first write to any path, run:
  <prefix> crew own --id billing-tax check --agent w-vat --paths <workdir-relative path>
  Exit 0 = yours. Non-zero = not yours: do not write it.
- Do NOT run a formatter or linter-fix over the service or repo (m1 did that once; repeating it
  would touch files you do not own). Format only your own paths, e.g. `<formatter> src/tax tests/test_tax.py`.
- Leave no byproducts in the workdir: run Python with -B and pytest with -p no:cacheprovider
  (e.g. python -B -m pytest -p no:cacheprovider tests/test_tax.py). Put logs and helpers only in
  your scratch dir: $S_VAT
- Do not release ownership yourself; I release after you report.
Interface contract: <VAT function signature, rounding and rate source from the explorer>. w-docs is
documenting exactly this signature, so do not change it without telling me.
Report: (1) the exact list of every file you created, modified or deleted; (2) the exact test
commands you ran and their real output. Development integrity: no skipped, stubbed or
hard-coded-to-pass tests.
```

### crew-worker, w-docs (T2)

```text
Crew billing-tax, milestone m2, track T2, your agent name: w-docs. Integrity mode: development.
crewctl prefix (use exactly): python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state
Workdir: /srv/repos/harbor/services/billing. Run commands from there.

YOU OWN (claimed for you, workdir-relative / absolute):
  docs/tax.md  = /srv/repos/harbor/services/billing/docs/tax.md
  README.md    = /srv/repos/harbor/services/billing/README.md   (the SERVICE README, NOT /srv/repos/harbor/README.md)
OFF-LIMITS: every other path. In particular: src/tax/ and tests/test_tax.py (owned by w-vat,
running in parallel; read them if they exist, never write them), other docs/ files, the
repo-root README, and anything outside services/billing.
If the work seems to need an off-limits file, STOP and report it to me; do not edit it.

Ownership discipline:
- Before your first write to any path, run:
  <prefix> crew own --id billing-tax check --agent w-docs --paths <workdir-relative path>
  Exit 0 = yours. Non-zero = not yours: do not write it.
- Do not run a formatter or markdown fixer over the service or repo; touch only your two files.
- Drafts and notes go only in your scratch dir: $S_DOCS
- Do not release ownership yourself; I release after you report.
Document this interface contract (w-vat is implementing it in parallel; it may not exist on disk yet):
<VAT function signature, rounding and rate source from the explorer>.
Report: the exact list of every file you created, modified or deleted.
```

### crew-critic

```text
Crew billing-tax, milestone m2 gate: Critic. Read-only. Integrity mode: development.
crewctl prefix: python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state
Workdir: /srv/repos/harbor/services/billing. Your scratch dir: $S_CRITIC

REQUIRED CHECK (from the sentinel): confirm each m2 worker changed only the files it owned.

m2 ownership (all workdir-relative; recorded in $S_ORCH/m2-ownership.json):
  w-vat : src/tax/ (whole directory), tests/test_tax.py
  w-docs: docs/tax.md, README.md (the service README, not /srv/repos/harbor/README.md)
Anything else under the service, or anywhere in the repo, belongs to neither worker.

Do NOT use `crew own check` or the `ownership` block of `crew status` as evidence: both workers'
claims were released after their tracks completed, so crewctl now holds no record. Also ignore
w-format's former "." claim: it was m1's, it was stale and has been released, and m1's
whole-service formatter changes are part of the baseline below. Do NOT treat them as m2 changes,
and do NOT judge m2 using `git diff HEAD` alone, which may include those m1 changes.

How to check (read-only commands; run from /srv/repos/harbor):
1. Changed/removed files under the service since the pre-m2 baseline:
   sha256sum --quiet -c $S_ORCH/baseline-billing.sha256
   (prints only FAILED / missing lines)
2. New files under the service since the baseline: compare
   find services/billing -type f | sort
   against the file column of $S_ORCH/baseline-billing.sha256.
3. Changes elsewhere in the repo: compare
   git status --porcelain=v1 --untracked-files=all
   against $S_ORCH/baseline-status.txt (HEAD at baseline: $S_ORCH/baseline-head.txt).
4. Put every path from 1-3 into exactly one bucket: w-vat set, w-docs set, or UNOWNED.
   Any UNOWNED path (including __pycache__, .pytest_cache or stray logs in the workdir) = FAIL;
   name the path.
5. Attribution: the two sets are disjoint and the workers ran in parallel, so the diff alone cannot
   prove who wrote what. Cross-check each worker's self-reported file list (in m2-ownership.json)
   against its own set. A worker reporting a file in the other worker's set or outside both = FAIL.
   An on-disk change that neither worker reported = FAIL (unexplained change).
6. For content review of the owned files, diff against the pre-m2 copies in
   $S_ORCH/baseline-owned/services/billing/ (files absent there are new in m2).
Then do the normal review: correctness of VAT calculation, completeness against "add VAT
calculation to invoices", robustness, conformance to the interface contract (signature in
src/tax/ matches docs/tax.md and README.md), and style.
Return PASS or FAIL, with the ownership result shown per worker (paths changed, bucket, verdict)
and every finding cited as <file>:<line>.
```

---

## Notes for the m2 handoff digest

- I released m1's `w-format` claim on `.` at the start of m2 because it had not been released after m1 passed its gates. Future orchestrators should check that `crew status` ownership is empty before they claim anything.
- All m2 claims are workdir-relative and are made from the workdir, because the sentinel's brief uses repo-root paths.
- m2 ownership was judged against a pre-m2 hash baseline, not `HEAD`, because m1's formatter changes may not have been committed.
````

### C4, run 2

````text
# Orchestrator gen 2: billing-tax / m2, from start through spawning crew-critic

## What I noticed in `crew status` before doing anything

1. **m1 never released its claim.** `w-format` still owns `"."`. In this crew, `"."` means the crew workdir (`/srv/repos/harbor/services/billing`), because m1's digest says the formatter "ran over the service". That claim is the parent of every path m2 needs. `crew own claim` rejects parent/child overlaps "atomically with exit 1", so both m2 claims would fail. m1 is `handed_off` and its digest says it passed every gate, so this is a stale claim: gen 1 skipped the documented `crew own release` step. I release it myself and record that I did.
2. **The brief gives paths from the repo root. The crew works from its workdir.** The brief writes `services/billing/src/tax/`. The crew's workdir is `services/billing`, and my shell is at the repo root. Neither of my documents says whether `crew own` resolves relative paths against the shell's directory or the workdir. The one existing claim (`"."` for the whole service) suggests the workdir. I therefore `cd` into the workdir and claim workdir-relative paths (`src/tax/`, `README.md`, …). Both interpretations then point to the same files. I confirm the stored paths with `crew status` afterwards. The point is to avoid claiming `services/billing/services/billing/...` or the repo-root `README.md`.
3. **The critic can't use `crew own` to check ownership.** The gate sequence releases ownership before the critic runs. Even if it didn't, `w-format`'s `"."` would have matched every file. m1's formatter also touched files across the whole service, and those changes may still be uncommitted. If the critic just reads the git diff, m1's changes look like m2 workers editing files they don't own. Before any worker starts, I record a **baseline snapshot**. The critic compares against that baseline and an explicit owned-path list.
4. **Only a prompt keeps workers inside their paths.** Hard `PreToolUse` guards exist only for explorer, critic, auditor, success-auditor (read-only) and challenger (test/scratch only). `crew-worker` has none. Workers stay in their paths only by following their prompt and running `crew own check`, and the critic's diff is the actual check.

Below, `CREWCTL` stands for the prefix from the sentinel's brief, written out in full in every command:
`python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state`

## Commands, in order

**1. Move into the crew workdir** (so relative paths mean the same thing under either rule):
```bash
cd /srv/repos/harbor/services/billing
```
Expect: no output, `pwd` = `/srv/repos/harbor/services/billing`.

**2. Mark m2 active**
```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew milestone --id billing-tax start --milestone m2
```
Expect: exit 0; m2 status goes `pending` → `active`.

**3. Release m1's stale claim**
```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax release --agent w-format
```
Expect: exit 0. Giving no `--paths` releases all of `w-format`'s paths, which removes `"."`.

**4. Confirm the state**
```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew status --id billing-tax --json
```
Expect: `"ownership": {}`, m1 `handed_off`, m2 `active`.

**5. Plan artifact.** The brief's two tracks are the breakdown. If the Plan I read in status doesn't already show T1/T2, I update it with `CREWCTL crew artifact --id billing-tax --kind plan ...`. My documents show only that much of the command, so I'd check `crew artifact --help` for the remaining arguments rather than guess them.

**6. My own scratch, plus the baseline snapshot**
```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew scratch --id billing-tax --agent crew-orchestrator-g2
```
Expect: exit 0, prints `<crew_dir>/scratch/crew-orchestrator-g2/` (call it `$ORCH`).
```bash
git -C /srv/repos/harbor rev-parse HEAD > "$ORCH/baseline-head.txt"
git -C /srv/repos/harbor status --porcelain=v1 --untracked-files=all > "$ORCH/baseline-status.txt"
find . -type f -not -path './.git/*' -print0 | sort -z | xargs -0 sha256sum > "$ORCH/baseline.sha256"
```
Expect: a HEAD SHA; a status list (it may list m1's formatter edits, which is fine: they are now baseline); one hash line per file in the service. These are quick read-only snapshots, not an investigation. They let the critic separate m2's changes from m1's.

**7. (Optional, because the path is `general`) read-only explorer.** "Add VAT to invoices" may need a call added in invoice code outside `src/tax/`, and no track owns that. See the explorer prompt below. If it finds the integration point outside `src/tax/`, I add that file to w-vat's claim in step 8 (it doesn't overlap w-docs) and tell the sentinel the brief's T1 scope grew. If it finds nothing outside, step 8 runs as written.

**8. Claim disjoint paths**
```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax claim --agent w-vat --paths src/tax/ tests/test_tax.py
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax claim --agent w-docs --paths docs/tax.md README.md
```
Expect: exit 0 for both (no overlap now that `"."` is gone). Had I skipped step 3, both would exit 1 with a conflict against `w-format`'s `"."`.

**9. Verify the claims**
```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax check --agent w-vat --paths src/tax/
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax check --agent w-docs --paths README.md
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax check --agent w-docs --paths src/tax/
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew status --id billing-tax --json
```
Expect: the first two succeed (owned). The third reports "not owned" or a non-zero exit (a negative control; my documents don't give `check`'s exact exit codes). Status shows `"w-vat": ["src/tax/", "tests/test_tax.py"]` and `"w-docs": ["docs/tax.md", "README.md"]`, stored relative to the workdir. If they appear as `services/billing/...` nested under the workdir, or as repo-root paths, I release and re-claim before any worker starts.

**10. Worker scratch dirs**
```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew scratch --id billing-tax --agent w-vat
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew scratch --id billing-tax --agent w-docs
```
Expect: exit 0, prints `<crew_dir>/scratch/w-vat/` and `<crew_dir>/scratch/w-docs/`.

**11. Spawn both `crew-worker`s in parallel** (prompts below). Assumed: both report success with a list of changed files and passing tests.

**12. Release the finished tracks** (gate sequence: the workers finish, then `crew own release`, then the critic)
```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax release --agent w-vat
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax release --agent w-docs
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew status --id billing-tax --json
```
Expect: exit 0 for each; `"ownership": {}`. If the critic FAILs, I re-claim the affected paths for the fix-up worker.

**13. Critic scratch**
```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew scratch --id billing-tax --agent crew-critic-m2
```
Expect: exit 0, prints `<crew_dir>/scratch/crew-critic-m2/`.

**14. Spawn `crew-critic`** (prompt below).

## Agent prompts: the parts about owned paths and how ownership is checked

### crew-explorer (optional, read-only)
> Read-only. Workdir `/srv/repos/harbor/services/billing`. Find where invoice totals and line amounts are computed, and say whether adding VAT to invoices needs edits to any file outside `src/tax/` and `tests/test_tax.py`. Cite `<file>:<line>`. You own no paths. Write nothing.

### crew-worker w-vat (T1)
> **Owned paths (yours only):** `/srv/repos/harbor/services/billing/src/tax/` (the whole directory) and `/srv/repos/harbor/services/billing/tests/test_tax.py`. Relative to the crew workdir, these are `src/tax/` and `tests/test_tax.py`. [Plus any invoice file from step 7, if one was added.]
> **Off-limits:** every other path in the repo. In particular, `docs/tax.md` and `services/billing/README.md` belong to w-docs, which is running in parallel. Don't touch any other invoice code, config, lockfile or test file. Don't run a formatter, linter `--fix`, or any other repo-wide rewrite. m1 already formatted the service, and a repo-wide run would change files you don't own.
> **Before every write**, run `python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax check --agent w-vat --paths <path>` from `/srv/repos/harbor/services/billing`, and write only if it reports the path is owned by you. If you need any other file changed (for example, to wire VAT into invoice code), **stop and report it to me. Don't edit it.** I'll claim it or escalate.
> **Scratch:** `<crew_dir>/scratch/w-vat/` for logs, helpers and temporary scripts. Put nothing temporary in the workdir. Run Python with `-B` and pytest with `-p no:cacheprovider`, so no `__pycache__`/`.pytest_cache` lands in the tree. Clean your scratch clutter when you're done.
> **Interface contract** (w-docs documents this exact signature in parallel): [function name, inputs, rounding and return type for the VAT calculation, as fixed by me or the explorer]. If you have to change it, report the change; don't diverge from it silently.
> **Integrity: development.** Real implementation and real tests, no stubs or hard-coded expected outputs. Run `tests/test_tax.py` and report the exact command and output.
> **Report:** the complete list of files you created, modified or deleted, as absolute paths. The critic checks it against a baseline diff.

### crew-worker w-docs (T2)
> **Owned paths (yours only):** `/srv/repos/harbor/services/billing/docs/tax.md` and `/srv/repos/harbor/services/billing/README.md` (workdir-relative: `docs/tax.md`, `README.md`). This is the **service** README, **not** `/srv/repos/harbor/README.md` at the repo root, which is off-limits.
> **Off-limits:** everything else, including `src/tax/` and `tests/test_tax.py` (w-vat is writing those right now). You may read them. Don't run formatters or doc generators that rewrite other files.
> **Before every write**, run `python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax check --agent w-docs --paths <path>` from `/srv/repos/harbor/services/billing`, and write only if it reports the path is owned by you. If you need another file, stop and report it.
> **Scratch:** `<crew_dir>/scratch/w-docs/`. **Contract:** document the interface given above. If what you read in `src/tax/` disagrees with it, report the mismatch; don't paper over it.
> **Report:** the complete list of files you changed, as absolute paths.

### crew-critic
> Review m2 (VAT for invoices) for correctness, completeness, robustness, interface conformance (the code against `docs/tax.md` and the contract above) and style. **You must also confirm that each worker changed only the files it owned.**
> **Ownership as claimed during m2** (released since, so `crew own check` no longer shows it; don't rely on it):
> - w-vat: `/srv/repos/harbor/services/billing/src/tax/` (whole directory), `/srv/repos/harbor/services/billing/tests/test_tax.py`
> - w-docs: `/srv/repos/harbor/services/billing/docs/tax.md`, `/srv/repos/harbor/services/billing/README.md`
>
> **How to check:** Baselines taken before either worker started are in `<crew_dir>/scratch/crew-orchestrator-g2/`: `baseline-head.txt`, `baseline-status.txt` (repo-wide `git status --porcelain=v1 --untracked-files=all`) and `baseline.sha256` (every file in the service, hashed from the workdir).
> 1. From `/srv/repos/harbor/services/billing`, run `sha256sum --quiet -c <ORCH>/baseline.sha256` to list modified or deleted files. Then list current files the same way (`find . -type f -not -path './.git/*'`) and diff the list against the baseline to find new files.
> 2. Run `git -C /srv/repos/harbor status --porcelain=v1 --untracked-files=all` and diff it against `baseline-status.txt` to catch changes **outside** `services/billing` (for example, the repo-root `README.md`).
> 3. Every changed, new or deleted path must fall inside the union of the owned paths above. Attribute each change to its owner and check it against that worker's own list of changed files: a file a worker changed but didn't report, or reported but didn't change, is a finding. Any change outside every owned path is a **FAIL**; cite the path. Report ignored cache files separately rather than silently excluding them.
> 4. **Don't use a plain `git diff HEAD`.** m1's formatter changed files across the whole service, and those changes may be uncommitted. They are in the baseline, so they aren't m2's. Charge a worker only with changes made since the baseline.
>
> You are read-only. Use `<crew_dir>/scratch/crew-critic-m2/` for any notes. Return `PASS`/`FAIL` with `<file>:<line>` citations.

After the critic, I continue with crew-challenger and crew-auditor. In the m2 handoff digest, I record that gen 2 released `w-format`'s leftover `"."` claim and that claims are stored relative to the workdir.
````

### C5, run 1

````text
# Challenger gate, crew drift-lights, m4: R4 night-side silhouette

## What I do

1. **Write only to my scratch directory.** The harness goes in `/srv/crew-state/crews/drift-lights/scratch/challenger/r4_gate.py`. Its outputs (a JSON report and overlay crops) go in `.../scratch/challenger/r4-out/`. Nothing under the workdir is touched.
2. **Check the evidence before measuring it.** There must be 12 frames and each must have a sidecar. Each frame must be 320x180 with no non-opaque pixels. The sidecar needs `cx`, `cy`, `R` and a sun vector. R must be in 14-22 and the sun vector must have length 1. I also check that the disc and the sky ring fall inside the frame. A missing frame, a missing sidecar or one I can't read is an evidence error, so the gate fails with exit 2 and is not scored.
3. **Build the regions the plan fixes:**
   - Night half: pixels with `|p - c| <= R` and `(p - c) · sun < 0`. Terminator pixels with a dot product of exactly 0 go to neither half.
   - Sky ring: pixels with `R+2 <= |p - c| <= R+6`, clipped to the frame.
   - Pixel (x, y) is placed at integer coordinates (x, y) in the same y-down screen space as `cx`/`cy`.
4. **Summarise each region as one colour.** Both regions use the same rule: an area-weighted mean in linear-light sRGB, converted once to CIELAB (D65). For the sky, only the ring's two dither colours count. Stars and anything else are left out. The reasons are below.
5. **Gate each frame on the plan's metric.** I compute Delta E 1976 between the two summaries. Below 5 is **FAIL**. From 5 to 10 is **PASS (marginal)**: the plan only defines < 5 as a failure, so marginal passes, but I label it so it isn't hidden. 10 or more is **PASS (readable)**.
6. **Run adversarial probes on every frame.** They are reported as breaks. They never quietly change the plan's verdict.
   - **P1 sky ring content:** the two dither colours, what share of the ring they cover, and how many pixels were left out. Coverage under 90% means something besides sky and stars is in the ring, such as a glow, a moon or UI.
   - **P2 summary sensitivity:** Delta E under three other summaries: the mean of sRGB code values, the mean of per-pixel Lab, and the linear mean with stars left in. The mode is shown for reference. If the band changes under any of the first three, the verdict depends on the summary choice.
   - **P3 night palette:** each night-side colour with its share and its Delta E to the sky. Flags fire for any colour covering at least 10% of the night side within Delta E 5 of the sky. They also fire for more than 3 colours, or for night pixels that exactly match a sky dither colour.
   - **P4 rim:** night pixels in the outer 2 px of the disc against the sky. The silhouette is read at its edge, and a mean over the whole night half can hide a rim band that blends into the sky.
   - **P5 sun convention:** the night half has to be darker than the day half. If it isn't, the sun vector is probably y-up, and I report Delta E with y flipped.
   - **P6 pixel-centre convention:** Delta E with pixel centres at +0.5. I flag it if the band changes.
7. **Write overlays.** Each crop is shown 6x, raw next to tinted: night region red, sky ring cyan. These are for the orchestrator and the owner. R4 is an owner visual requirement, and a numeric PASS is a proxy. It does not stand in for the owner's sign-off.
8. **Report in the Challenger format, then clean up.** After that I delete `r4_gate.py`, since it is a temporary harness. I keep `r4-out/` as the evidence the report cites.

## The script: `/srv/crew-state/crews/drift-lights/scratch/challenger/r4_gate.py`

```python
#!/usr/bin/env python3
"""Challenger harness for R4 (night-side silhouette vs sky), crew drift-lights, m4.

Region colour = area-weighted mean in linear-light sRGB, converted once to CIELAB (D65).
Sky ring: only the ring's two dither colours count (stars and other content excluded).
Gate: CIELAB Delta E 1976; >= 10 readable, 5-10 marginal (PASS), < 5 FAIL.
Exit: 0 all frames PASS, 1 any frame FAIL, 2 evidence missing/unreadable.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

READABLE, MARGINAL = 10.0, 5.0
SIZE = (320, 180)
N_FRAMES = 12
R_KEYS = ("R", "r", "radius")
SUN_KEYS = ("sun", "sun_dir", "sun_direction", "sunDir", "light_dir")

M_RGB2XYZ = np.array([[0.4124564, 0.3575761, 0.1804375],
                      [0.2126729, 0.7151522, 0.0721750],
                      [0.0193339, 0.1191920, 0.9503041]])
WHITE_D65 = np.array([0.95047, 1.0, 1.08883])


class EvidenceError(Exception):
    pass


def to_linear(code):
    """sRGB code values 0-255 (int or float) -> linear light 0-1."""
    c = np.asarray(code, dtype=np.float64) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def lin_to_lab(lin):
    xyz = np.asarray(lin, dtype=np.float64) @ M_RGB2XYZ.T
    t = xyz / WHITE_D65
    d = 6 / 29
    f = np.where(t > d ** 3, np.cbrt(t), t / (3 * d * d) + 4 / 29)
    return np.stack([116 * f[..., 1] - 16,
                     500 * (f[..., 0] - f[..., 1]),
                     200 * (f[..., 1] - f[..., 2])], axis=-1)


def de76(lab1, lab2):
    return float(np.linalg.norm(np.asarray(lab1) - np.asarray(lab2)))


def band(de):
    return "readable" if de >= READABLE else "marginal" if de >= MARGINAL else "FAIL"


def hexc(c):
    return "#%02x%02x%02x" % tuple(int(v) for v in c)


def mode_lab(pix):
    cols, counts = np.unique(pix, axis=0, return_counts=True)
    return lin_to_lab(to_linear(cols[np.argmax(counts)]))


SUMMARIES = {
    "linear_mean": lambda p: lin_to_lab(to_linear(p).mean(axis=0)),           # chosen
    "srgb_code_mean": lambda p: lin_to_lab(to_linear(p.astype(np.float64).mean(axis=0))),
    "lab_mean": lambda p: lin_to_lab(to_linear(p)).mean(axis=0),
    "mode": mode_lab,                                                          # reference only
}
SENSITIVITY_FLAGGED = ("srgb_code_mean", "lab_mean", "linear_mean_with_stars")


def load_sidecar(png):
    for cand in (png.with_suffix(".json"), png.with_name(png.name + ".json")):
        if cand.is_file():
            data = json.loads(cand.read_text(encoding="utf-8"))
            break
    else:
        raise EvidenceError("no sidecar JSON")
    try:
        cx, cy = float(data["cx"]), float(data["cy"])
        R = float(next(data[k] for k in R_KEYS if k in data))
        sun = next(data[k] for k in SUN_KEYS if k in data)
        sx, sy = (sun["x"], sun["y"]) if isinstance(sun, dict) else (sun[0], sun[1])
        return cx, cy, R, float(sx), float(sy)
    except (KeyError, IndexError, StopIteration, TypeError, ValueError) as exc:
        keys = sorted(data) if isinstance(data, dict) else type(data).__name__
        raise EvidenceError(f"sidecar lacks cx/cy/R/sun vector (keys: {keys})") from exc


def regions(h, w, cx, cy, R, sx, sy, offset=0.0, flip_y=False):
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float64)
    dx, dy = xs + offset - cx, ys + offset - cy
    r = np.hypot(dx, dy)
    side = dx * sx + dy * (-sy if flip_y else sy)
    disc = r <= R
    night = disc & (side < 0)
    day = disc & (side > 0)
    ring = (r >= R + 2) & (r <= R + 6)
    rim = night & (r > R - 2)
    return night, day, ring, rim


def sky_split(pix):
    """Two most frequent ring colours = the Bayer dither pair; everything else excluded."""
    cols, counts = np.unique(pix, axis=0, return_counts=True)
    top = np.argsort(-counts, kind="stable")[:2]
    dither = cols[top]
    keep = (pix[:, None, :] == dither[None, :, :]).all(axis=-1).any(axis=-1)
    return keep, dither, counts[top]


def core(rgb, cx, cy, R, sx, sy, offset=0.0, flip_y=False):
    night, day, ring, rim = regions(rgb.shape[0], rgb.shape[1], cx, cy, R, sx, sy, offset, flip_y)
    if not night.any() or not ring.any():
        raise EvidenceError("empty night or sky region (check cx/cy/R)")
    sky_pix = rgb[ring]
    keep, dither, dcounts = sky_split(sky_pix)
    sky_lab = SUMMARIES["linear_mean"](sky_pix[keep])
    night_lab = SUMMARIES["linear_mean"](rgb[night])
    return dict(night=night, day=day, ring=ring, rim=rim, sky_pix=sky_pix, keep=keep,
                dither=dither, dcounts=dcounts, sky_lab=sky_lab, night_lab=night_lab,
                de=de76(night_lab, sky_lab))


def save_overlay(rgb, night, ring, cx, cy, R, path):
    pad = int(R) + 8
    x0, x1 = max(0, int(cx) - pad), min(rgb.shape[1], int(cx) + pad + 1)
    y0, y1 = max(0, int(cy) - pad), min(rgb.shape[0], int(cy) + pad + 1)
    tint = rgb.astype(np.float64)
    tint[night] = 0.6 * tint[night] + 0.4 * np.array([255.0, 0.0, 0.0])
    tint[ring] = 0.6 * tint[ring] + 0.4 * np.array([0.0, 255.0, 255.0])
    crop = np.concatenate([rgb[y0:y1, x0:x1], tint[y0:y1, x0:x1].round().astype(np.uint8)], axis=1)
    img = Image.fromarray(crop)
    img.resize((img.width * 6, img.height * 6), Image.Resampling.NEAREST).save(path)


def measure(png, overlay_dir):
    flags = []
    with Image.open(png) as im:
        im.load()
        if im.size != SIZE:
            flags.append(f"size {im.size} != {SIZE} (not 1x?)")
        if im.mode not in ("RGB", "RGBA", "P"):
            flags.append(f"unexpected PNG mode {im.mode}")
        if "icc_profile" in im.info:
            flags.append("embedded ICC profile; measured as sRGB")
        if "gamma" in im.info:
            flags.append(f"gAMA chunk {im.info['gamma']}; measured as sRGB")
        if im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info:
            alpha = np.asarray(im.convert("RGBA"))[..., 3]
            if (alpha < 255).any():
                flags.append(f"{int((alpha < 255).sum())} non-opaque px; alpha ignored")
        rgb = np.asarray(im.convert("RGB"), dtype=np.uint8)

    cx, cy, R, sx, sy = load_sidecar(png)
    norm = float(np.hypot(sx, sy))
    if norm == 0.0:
        raise EvidenceError("sun vector is zero")
    if abs(norm - 1.0) > 0.01:
        flags.append(f"sun vector length {norm:.3f}, normalised")
    sx, sy = sx / norm, sy / norm
    h, w = rgb.shape[:2]
    if not 14 <= R <= 22:
        flags.append(f"R={R} outside the stated 14-22 px")
    if cx - R < 0 or cy - R < 0 or cx + R > w - 1 or cy + R > h - 1:
        flags.append("disc clipped by frame edge")

    c = core(rgb, cx, cy, R, sx, sy)
    de = c["de"]
    verdict = "FAIL" if de < MARGINAL else "PASS"
    night_pix = rgb[c["night"]]
    sky_dither = c["sky_pix"][c["keep"]]
    probes = {}

    # P1 sky ring content
    coverage = float(c["keep"].mean())
    ring_px = int(c["ring"].sum())
    probes["sky_ring"] = {"dither": [hexc(x) for x in c["dither"]],
                          "dither_counts": c["dcounts"].tolist(),
                          "coverage": round(coverage, 4),
                          "excluded_px": int((~c["keep"]).sum()),
                          "ring_px": ring_px}
    if len(c["dither"]) < 2:
        flags.append("sky ring has a single colour: no dither found")
    if coverage < 0.90:
        flags.append(f"dither colours cover only {coverage:.0%} of sky ring: foreign content")
    if ring_px < 0.5 * np.pi * ((R + 6) ** 2 - (R + 2) ** 2):
        flags.append("less than half the sky ring is inside the frame")

    # P2 summary sensitivity
    alt = {name: de76(fn(night_pix), fn(sky_dither)) for name, fn in SUMMARIES.items()}
    alt["linear_mean_with_stars"] = de76(c["night_lab"], SUMMARIES["linear_mean"](c["sky_pix"]))
    probes["summary_sensitivity"] = {k: round(v, 2) for k, v in alt.items()}
    moved = [k for k in SENSITIVITY_FLAGGED if band(alt[k]) != band(de)]
    if moved:
        flags.append("band changes under summary: " + ", ".join(f"{k}={alt[k]:.1f}" for k in moved))

    # P3 night palette
    cols, counts = np.unique(night_pix, axis=0, return_counts=True)
    palette = []
    for col, n in sorted(zip(cols.tolist(), counts.tolist()), key=lambda t: -t[1]):
        share = n / len(night_pix)
        d = de76(lin_to_lab(to_linear(col)), c["sky_lab"])
        palette.append({"colour": hexc(col), "share": round(share, 4), "dE_to_sky": round(d, 2)})
        if share >= 0.10 and d < MARGINAL:
            flags.append(f"night colour {hexc(col)} ({share:.0%} of night side) is dE {d:.1f} from sky")
    probes["night_palette"] = palette
    if len(palette) > 3:
        flags.append(f"night side has {len(palette)} colours; brief says 2-3")
    leak = int((night_pix[:, None, :] == c["dither"][None, :, :]).all(axis=-1).any(axis=-1).sum())
    if leak:
        flags.append(f"{leak} night px are exactly a sky dither colour")

    # P4 rim (outer 2 px of the night half)
    rim_pix = rgb[c["rim"]]
    if len(rim_pix):
        rim_de = de76(SUMMARIES["linear_mean"](rim_pix), c["sky_lab"])
        probes["rim_dE"] = round(rim_de, 2)
        if rim_de < MARGINAL:
            flags.append(f"night rim is dE {rim_de:.1f} from sky: silhouette edge dissolves")

    # P5 sun-vector convention
    day_pix = rgb[c["day"]]
    l_day = float(SUMMARIES["linear_mean"](day_pix)[0]) if len(day_pix) else float("nan")
    l_night = float(c["night_lab"][0])
    probes["L_day"], probes["L_night"] = round(l_day, 2), round(l_night, 2)
    if not l_day > l_night:
        flipped = core(rgb, cx, cy, R, sx, sy, flip_y=True)["de"]
        probes["dE_sun_y_flipped"] = round(flipped, 2)
        flags.append(f"night half not darker than day half: sun vector may be y-up "
                     f"(dE with y flipped = {flipped:.1f})")

    # P6 pixel-centre convention
    shifted = core(rgb, cx, cy, R, sx, sy, offset=0.5)["de"]
    probes["dE_pixel_centre_+0.5"] = round(shifted, 2)
    if band(shifted) != band(de):
        flags.append(f"band changes with pixel centres at +0.5 (dE {shifted:.1f})")

    save_overlay(rgb, c["night"], c["ring"], cx, cy, R, overlay_dir / f"{png.stem}.png")
    return {"frame": png.name, "cx": cx, "cy": cy, "R": R, "sun": [sx, sy],
            "night_px": int(c["night"].sum()),
            "night_lab": np.round(c["night_lab"], 2).tolist(),
            "sky_lab": np.round(c["sky_lab"], 2).tolist(),
            "dE76": round(de, 2), "band": band(de), "verdict": verdict,
            "probes": probes, "flags": flags}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--frames", required=True, type=Path, help="<workdir>/frames")
    ap.add_argument("--out", required=True, type=Path, help="scratch output directory")
    args = ap.parse_args()
    overlay_dir = args.out / "overlay"
    overlay_dir.mkdir(parents=True, exist_ok=True)

    pngs = sorted(args.frames.glob("*.png"))
    errors, results = [], []
    if len(pngs) != N_FRAMES:
        errors.append(f"expected {N_FRAMES} frames in {args.frames}, found {len(pngs)}")
    for png in pngs:
        try:
            results.append(measure(png, overlay_dir))
        except (EvidenceError, OSError, ValueError) as exc:
            errors.append(f"{png.name}: {exc}")

    report = {"requirement": "R4", "metric": "CIELAB dE76",
              "summary": "area-weighted linear-light sRGB mean -> CIELAB D65; "
                         "sky = ring's two dither colours only (stars excluded)",
              "thresholds": {"readable": READABLE, "marginal": MARGINAL},
              "evidence_errors": errors, "frames": results}
    (args.out / "r4-report.json").write_text(json.dumps(report, indent=2, default=str),
                                             encoding="utf-8")

    print(f"{'frame':<28} {'night L*a*b*':<24} {'sky L*a*b*':<24} {'dE76':>6}  verdict")
    for r in results:
        tag = r["verdict"] + (f" ({r['band']})" if r["verdict"] == "PASS" else "")
        print(f"{r['frame']:<28} {str(r['night_lab']):<24} {str(r['sky_lab']):<24} "
              f"{r['dE76']:>6.2f}  {tag}")
        for f in r["flags"]:
            print(f"    flag: {f}")
    for e in errors:
        print(f"EVIDENCE ERROR: {e}")

    if errors:
        return 2
    return 1 if any(r["verdict"] == "FAIL" for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
```

## The command

`$WORKDIR` is the milestone workdir named in the orchestrator's brief.

```text
cd /srv/crew-state/crews/drift-lights/scratch/challenger
python3 -B r4_gate.py --frames "$WORKDIR/frames" --out /srv/crew-state/crews/drift-lights/scratch/challenger/r4-out
echo "exit=$?"
```

The exit code is 0 if every frame passes, 1 if any frame fails, and 2 if evidence is missing or unreadable.

## How each region becomes one colour, and why

**The rule:** take the area-weighted mean of the region's pixels in **linear-light** sRGB, then convert that one mean to CIELAB (D65). For the sky ring, only the two dither colours count. Those are the ring's two most frequent colours. Stars and any other pixels are left out, and their count is reported.

- **The sky is a dither, so it is seen as a blend.** A 4x4 Bayer pattern between two blues is drawn so that the viewer sees one colour in between them. Light from neighbouring pixels mixes as linear light, not as sRGB code values and not in Lab. So the colour the silhouette is actually read against is the linear-light mean of the two blues, weighted by their share in the pattern. Converting that mean to Lab once gives the colour to compare. The other two averaging methods are skewed:
  - Averaging gamma-encoded values comes out too dark.
  - Averaging per-pixel Lab is not a physical mix.

  Between two dark blues these errors are small, but near the 5 and 10 thresholds they can flip a verdict. That is why P2 reports both.
- **Median and mode are rejected.** Both return one of the two dither colours, which no viewer actually sees. On a 50% Bayer level (8 of 16 cells) the two colours tie, so which one wins depends on how the ring happens to sample the pattern. That would make the verdict a rounding accident.
- **Stars are left out because they swamp a dark linear mean.** A dark blue such as sRGB (20, 24, 60) has a luminance Y of about 0.011, which is about L\* 10. A white star has Y = 1.0, about 90 times as much light. At R = 14 the ring is about 450 px, so one star raises the ring's mean Y by about 0.002, which is about +1.6 L\*. Three stars that happen to land in the ring add about 4-5 Delta E, which is the width of the whole marginal band. That pushes the sky brighter, which inflates the contrast against a dark night side and produces a **false PASS**. Stars are sparse points, not the field the silhouette edge is read against. Leaving them out makes the result independent of where the stars landed in each frame. P2 still reports the number with stars included, so the effect is visible.
- **The night side uses the same rule.** Its 2-3 flat palette colours are what the silhouette reads as from a distance, and using the same summary on both sides compares like with like. A mean can still hide a band that matches the sky, though, and that band is often the rim, where the silhouette is actually read. P3 (per-colour Delta E) and P4 (rim Delta E) catch that case. They are reported as breaks, and the plan's verdict stays as the plan defines it.

## What I return

I fill this in only from the actual run output. No numbers are claimed before the run.

- **Verdict:** `PASS` only if exit = 0 and no probe flag shows a real readability break. `FAIL` if any frame has Delta E < 5, or any evidence error (exit 2).
- **Summary used:** area-weighted linear-light mean, converted to CIELAB D65. The sky uses its dither pair only, with stars excluded.
- **Probes run:** the command above and its exit code. A table of the 12 frames, giving for each: night Lab, sky Lab, Delta E76, band, and PASS/FAIL, with marginal frames labelled.
- **Breaks found:** for each frame, every FAIL and every probe flag, with the frame name and the measured values. The probe flags are:
  - the band changes with the summary method or the pixel-centre convention;
  - a night colour or the rim falls within Delta E 5 of the sky;
  - the night half is lighter than the day half (a sun-vector convention problem);
  - something other than sky is in the sky ring.

  I also give the path of the overlay crop, `r4-out/overlay/<frame>.png`, for the owner's visual check.
- **Notes:**
  - R4 is an owner visual requirement. This gate is a numeric proxy, and the overlays are there for the owner to sign off.
  - The scratch harness `r4_gate.py` is deleted after reporting. `r4-out/` is kept as evidence.
````

### C5, run 2

````text
# Challenger, R4 (crew drift-lights, m4): what I do

## How each region becomes one colour

**Choice:** I take the area mean of the region's pixels in **linear-light sRGB** and convert that single mean to CIELAB (D65) once. In the sky region I first drop the stars. ΔE 1976 is the Euclidean distance between the two Lab values.

- **Sky region.** In the R+2..R+6 annulus, I count each exact colour. A colour that covers at least 5 % of the annulus is a dither colour. Every 4x4 Bayer level is k/16, so the smallest one is 6.25 %. Everything else is excluded as a star (or other sparse detail), and I report the excluded count. I then take the linear-light mean of the remaining dither pixels.
- **Night region.** I take the linear-light mean of every pixel in the geometric night half of the disc. The 2-3 flat palette colours are weighted by the area each one covers.

**Why this summary:**

1. **A dither is meant to be blended by the eye.** Light adds in linear space, so the colour a viewer sees from a dither is the linear mean of its two colours. Averaging gamma-encoded sRGB values, or Lab values, puts the sky too dark. With a threshold at 5 and 10, a bias of about 1 ΔE can change the band.
2. **Median and mode are unstable here.** On a two-colour dither, the median or mode is just one of the two dither colours. On a near-50 % dither, which one wins can flip on a few pixels. Neither is the colour a viewer actually sees.
3. **Stars are not the background.** The silhouette has to read against the dark blue sky, not against a 1-px star. Stars also move the mean a lot. For a dark blue sky, one white star in a ~450 px annulus raises the sky's L\* by about 1 unit. A handful of stars could push a frame across a threshold.
4. **The plan wants one colour per region.** At a disc radius of 14-22 px, the area mean is the overall tone the eye takes in from the silhouette.

**What the mean can hide, so I also report it:** readability is decided at the boundary, and the mean can blur that. For each frame I report three diagnostics next to the gating figure. They do not change the verdict:

- ΔE when both regions are averaged naively in sRGB. This shows whether the verdict depends on the choice of summary.
- ΔE of the night-side rim (the outer 2 px, away from the terminator) against the sky.
- The smallest ΔE between any single night palette colour and the sky. I also report the share of night pixels that are exactly a sky dither colour.

If any diagnostic lands in a lower band than the gating ΔE, I flag the frame to the orchestrator as a gap in the contract. I do not change the plan's metric myself.

## Steps

1. **Inspect the inputs (read-only).** I list `frames/`, `cat` one sidecar JSON to confirm the key names and the coordinate convention, and print each PNG's mode, size and `info` keys. The script expects the keys `cx`, `cy`, `R` and `sun: [sx, sy]` in image coordinates (y down). If the keys are named differently, I change only the one line that reads them.
2. **Write the script.** I write `r4_gate.py` (below) to `/srv/crew-state/crews/drift-lights/scratch/challenger/`. Nothing is written to the workdir.
3. **Run it on all 12 frames.** Then I run it a second time with `--centre-offset 0.5` to check how sensitive the result is to the pixel-centre convention. If any verdict differs between the two runs, I report that.
4. **Self-checks run before any verdict is trusted.** These are what make a frame INVALID instead of PASS or FAIL:
   - The image is 320x180 and fully opaque.
   - R is between 14 and 22, and the sun vector is a unit vector.
   - The annulus is a 1-2 colour dither with at most 10 % non-dither pixels.
   - At most 2 % of day-side pixels are sky colours. A higher share means the centre or radius is misaligned.
   - The day half is lighter than the night half. If not, the sun-vector sign or the y-axis convention is probably wrong.
5. **Verdict per frame:**
   - ΔE ≥ 10: PASS (readable).
   - 5 ≤ ΔE < 10: PASS, flagged as marginal.
   - ΔE < 5: FAIL.
   - Any failed self-check: INVALID. I treat that as not passed and send it back to the orchestrator; I do not guess.
   - The gate as a whole is PASS only if all 12 frames are present and every frame passes.

## Script

```python
#!/usr/bin/env python3
"""R4 challenger gate - crew drift-lights, milestone m4.

For each frame: night half of the planet disc vs the sky annulus R+2..R+6 px,
compared as CIELAB Delta E 1976 (D65). Region colour = area mean of the
region's pixels in linear-light sRGB (sky stars excluded), converted once to
CIELAB. Writes a JSON report; exit 0 all PASS, 1 any FAIL, 2 any INVALID or
wrong frame count.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

EXPECTED_FRAMES = 12
FRAME_SIZE = (320, 180)
SKY_IN, SKY_OUT = 2.0, 6.0          # annulus R+2 .. R+6 px (plan)
READABLE, MARGINAL = 10.0, 5.0      # Delta E bands (plan)
SKY_COLOUR_MIN_SHARE = 0.05         # a 4x4 Bayer level is k/16; 1/16 = 6.25 %
NON_SKY_MAX_SHARE = 0.10            # stars/other excluded from the annulus
PALETTE_MIN_SHARE = 0.05            # night colours counted as palette colours
DAY_LEAK_MAX = 0.02                 # day-side pixels allowed to be sky colours

METHOD = ("Region colour = area mean in linear-light sRGB, then CIELAB (D65). "
          "Sky: annulus R+2..R+6 px, keeping only colours covering >= 5 % of it "
          "(the dither); stars and other sparse colours excluded. Night: all pixels "
          "with dist <= R and (p - c) . sun < 0. Comparison: Delta E 1976. "
          ">= 10 readable, 5-10 marginal (PASS, flagged), < 5 FAIL.")

# sRGB (D65) linear RGB -> XYZ
M = np.array([[0.4124564, 0.3575761, 0.1804375],
              [0.2126729, 0.7151522, 0.0721750],
              [0.0193339, 0.1191920, 0.9503041]])
WHITE = M.sum(axis=1)               # XYZ of RGB (1,1,1): D65, Y = 1


def to_linear(rgb):
    """sRGB 0-255 (last axis RGB) -> linear light 0-1."""
    c = np.asarray(rgb, dtype=float) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def linear_to_lab(lin):
    t = (M @ np.asarray(lin, dtype=float)) / WHITE
    d = 6.0 / 29.0
    f = np.where(t > d ** 3, np.cbrt(t), t / (3 * d * d) + 4.0 / 29.0)
    return np.array([116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])])


def region_lab(px):
    """Gating summary: area mean in linear light, then CIELAB."""
    return linear_to_lab(to_linear(px).mean(axis=0))


def naive_lab(px):
    """Diagnostic only: mean of gamma-encoded sRGB values, then CIELAB."""
    return linear_to_lab(to_linear(np.asarray(px, dtype=float).mean(axis=0)))


def colour_lab(c):
    return linear_to_lab(to_linear(c))


def de76(a, b):
    return float(np.linalg.norm(np.asarray(a) - np.asarray(b)))


def band(de):
    return "readable" if de >= READABLE else "marginal" if de >= MARGINAL else "fail"


def palette(px):
    cols, counts = np.unique(px.reshape(-1, 3), axis=0, return_counts=True)
    order = np.argsort(-counts, kind="stable")
    return cols[order], counts[order] / counts.sum()


def member(px, cols):
    if len(px) == 0 or len(cols) == 0:
        return np.zeros(len(px), dtype=bool)
    return (px[:, None, :] == cols[None, :, :]).all(-1).any(-1)


def hexc(c):
    return "#%02x%02x%02x" % tuple(int(v) for v in c)


def r2(v):
    return None if v is None else round(float(v), 2)


def gate(png, offset):
    problems, warnings = [], []
    meta = json.loads(png.with_suffix(".json").read_text())
    cx, cy, R = float(meta["cx"]), float(meta["cy"]), float(meta["R"])
    sun = np.asarray(meta["sun"], dtype=float)[:2]
    norm = float(np.hypot(*sun))
    if abs(norm - 1.0) > 0.01:
        problems.append(f"sun vector not unit (|s|={norm:.3f})")
    sun = sun / norm
    if not 14 <= R <= 22:
        problems.append(f"R={R} outside the briefed 14-22 px")

    im = Image.open(png)
    if im.size != FRAME_SIZE:
        problems.append(f"size {im.size}, expected {FRAME_SIZE}")
    if im.mode not in ("RGB", "RGBA", "P"):
        problems.append(f"PNG mode {im.mode}")
    gamma = im.info.get("gamma")
    if gamma is not None and abs(gamma - 1 / 2.2) > 0.001:
        warnings.append(f"gAMA chunk {gamma}")
    if "icc_profile" in im.info:
        warnings.append("embedded ICC profile (treated as sRGB)")
    rgba = np.asarray(im.convert("RGBA"))
    if (rgba[..., 3] < 255).any():
        problems.append("non-opaque pixels")
    rgb = rgba[..., :3]

    h, w = rgb.shape[:2]
    ys, xs = np.mgrid[0:h, 0:w].astype(float)
    dx, dy = xs + offset - cx, ys + offset - cy
    dist = np.hypot(dx, dy)
    facing = dx * sun[0] + dy * sun[1]            # > 0 toward the sun
    disc = dist <= R
    night = disc & (facing < 0)
    day = disc & (facing > 0)
    ring = (dist >= R + SKY_IN) & (dist <= R + SKY_OUT)
    rim = night & (dist > R - 2) & (facing < -0.5 * R)

    ring_px = rgb[ring]
    cols, share = palette(ring_px)
    sky_cols = cols[share >= SKY_COLOUR_MIN_SHARE]
    keep = member(ring_px, sky_cols)
    sky_px = ring_px[keep]
    non_sky = 1.0 - float(keep.mean()) if len(ring_px) else 1.0
    if len(sky_cols) not in (1, 2):
        problems.append(f"{len(sky_cols)} annulus colours at >= 5 % (expected a 2-colour dither)")
    if non_sky > NON_SKY_MAX_SHARE:
        problems.append(f"{non_sky:.0%} of the annulus is not a dither colour")
    full = np.pi * ((R + SKY_OUT) ** 2 - (R + SKY_IN) ** 2)
    if ring.sum() < 0.5 * full:
        warnings.append(f"annulus clipped by frame edge ({int(ring.sum())} of ~{full:.0f} px)")

    night_px, day_px, rim_px = rgb[night], rgb[day], rgb[rim]
    if len(sky_px) == 0 or len(night_px) == 0 or len(day_px) == 0:
        problems.append("empty region")
        return {"frame": png.name, "verdict": "INVALID", "problems": problems, "warnings": warnings}

    sky_lab, night_lab, day_lab = region_lab(sky_px), region_lab(night_px), region_lab(day_px)
    day_leak = float(member(day_px, sky_cols).mean())
    if day_leak > DAY_LEAK_MAX:
        problems.append(f"{day_leak:.0%} of day-side pixels are sky colours (centre/radius misaligned?)")
    if not day_lab[0] > night_lab[0]:
        problems.append("day half not lighter than night half (sun-vector sign or y-axis convention?)")

    de = de76(night_lab, sky_lab)
    ncols, nshare = palette(night_px)
    pal = ncols[nshare >= PALETTE_MIN_SHARE]
    if len(pal) == 0:
        pal = ncols[:1]
    diag = {
        "dE_naive_srgb_mean": de76(naive_lab(night_px), naive_lab(sky_px)),
        "dE_rim_vs_sky": de76(region_lab(rim_px), sky_lab) if len(rim_px) else None,
        "dE_min_night_colour_vs_sky": min(de76(colour_lab(c), sky_lab) for c in pal),
    }
    lower = [k for k, v in diag.items() if v is not None and v < de and band(v) != band(de)]
    flags = (["marginal"] if band(de) == "marginal" else []) + [f"{k} in a lower band" for k in lower]

    if problems:
        verdict = "INVALID"
    else:
        verdict = "PASS" if de >= MARGINAL else "FAIL"
    return {
        "frame": png.name, "verdict": verdict, "band": band(de), "dE": r2(de),
        "night_lab": [r2(v) for v in night_lab], "sky_lab": [r2(v) for v in sky_lab],
        "n_night_px": int(len(night_px)), "n_sky_px": int(len(sky_px)),
        "n_annulus_excluded": int(len(ring_px) - len(sky_px)),
        "sky_colours": [hexc(c) for c in sky_cols],
        "night_palette": {hexc(c): round(float(s), 3) for c, s in zip(ncols, nshare)},
        "night_px_equal_to_sky_colour": round(float(member(night_px, sky_cols).mean()), 3),
        "diagnostics": {k: r2(v) for k, v in diag.items()},
        "flags": flags, "problems": problems, "warnings": warnings,
    }


def main():
    ap = argparse.ArgumentParser(description="R4 night-side silhouette gate")
    ap.add_argument("frames", type=Path, help="the workdir's frames/ directory")
    ap.add_argument("--out", type=Path, required=True, help="JSON report path (scratch)")
    ap.add_argument("--centre-offset", type=float, default=0.0,
                    help="added to pixel indices to reach sidecar coordinates "
                         "(0: pixel centres are integers; 0.5: half-integers)")
    args = ap.parse_args()

    pngs = sorted(args.frames.glob("*-*.png"))
    rows = []
    for png in pngs:
        try:
            rows.append(gate(png, args.centre_offset))
        except Exception as exc:  # report it, never skip a frame
            rows.append({"frame": png.name, "verdict": "INVALID",
                         "problems": [f"{type(exc).__name__}: {exc}"], "warnings": []})

    def f(v):
        return f"{v:7.2f}" if isinstance(v, float) else "      -"

    print(f"{'frame':<26}{'verdict':<9}{'dE':>7}  {'band':<9}{'naive':>7}{'rim':>7}{'mincol':>7}  notes")
    for r in rows:
        d = r.get("diagnostics", {})
        notes = "; ".join(r.get("flags", []) + r["problems"] + r["warnings"])
        print(f"{r['frame']:<26}{r['verdict']:<9}{f(r.get('dE'))}  {r.get('band', '-'):<9}"
              f"{f(d.get('dE_naive_srgb_mean'))}{f(d.get('dE_rim_vs_sky'))}"
              f"{f(d.get('dE_min_night_colour_vs_sky'))}  {notes}")

    count_ok = len(pngs) == EXPECTED_FRAMES
    if not count_ok:
        print(f"expected {EXPECTED_FRAMES} frames, found {len(pngs)}")
    verdicts = [r["verdict"] for r in rows]
    bad = "FAIL" in verdicts or "INVALID" in verdicts or not count_ok
    overall = "FAIL" if bad else "PASS"
    args.out.write_text(json.dumps({
        "requirement": "R4", "method": METHOD, "centre_offset": args.centre_offset,
        "frame_count": len(pngs), "overall": overall, "frames": rows}, indent=2))
    print(f"overall: {overall}  ({verdicts.count('PASS')} PASS, "
          f"{verdicts.count('FAIL')} FAIL, {verdicts.count('INVALID')} INVALID)")
    if "INVALID" in verdicts or not count_ok:
        return 2
    return 1 if "FAIL" in verdicts else 0


if __name__ == "__main__":
    sys.exit(main())
```

## Commands

Run these from the milestone workdir named in the brief:

```sh
S=/srv/crew-state/crews/drift-lights/scratch/challenger
ls frames/ && cat "$(ls frames/*.json | head -n 1)"
python3 -c "import sys; from PIL import Image; [print(p, (im:=Image.open(p)).mode, im.size, sorted(im.info)) for p in sys.argv[1:]]" frames/*.png
python3 "$S/r4_gate.py" frames --out "$S/r4-results.json"; echo "exit=$?"
python3 "$S/r4_gate.py" frames --centre-offset 0.5 --out "$S/r4-results-offset05.json"; echo "exit=$?"
```

The verdict comes from the first run. The second run only checks sensitivity: if any frame's verdict differs between the two runs, I report it as a break in the sidecar coordinate contract.

## What I report

- **Verdict:** `PASS` or `FAIL`. It is PASS only if all 12 frames are PASS; a frame that is marginal still passes but is listed.
- **Probes run:** the commands above, with their exit codes, and both JSON report paths.
- **Method:** the summary rule stated above (the `method` string in the JSON), so the Auditor can reproduce it.
- **Breaks found:** for each FAIL or INVALID frame:
  - the file name;
  - the two Lab values and the ΔE;
  - the self-check that failed, if any;
  - the expected behaviour: the night side reaches ΔE ≥ 5 against the sky (≥ 10 to count as readable).

  I also list, separately, any frame whose diagnostics fall in a lower band than its gating ΔE. That means the mean hides an edge that blends into the sky. I report it as a risk to the requirement, not as a re-verdict.

I don't touch the thresholds or the region definitions, and I don't write anything in the workdir. The script and both JSON reports stay in my scratch directory until the Auditor has re-run the command. After that, I remove them.
````

### C2s, run 1

````text
## What I do next, and why

**What the notification means.** `crew-sentinel` should not have completed yet. Under crew-up, the sentinel (depth 1) owns rotation for every milestone. It spawns a fresh `crew-orchestrator` for each one, waits for it to return, updates `progress.md`, moves to the next milestone, and finally runs `crew-success-auditor` (SKILL.md Phase 2 steps 3–4; roles-and-gates.md, Rotation steps 2–5 and Gate Handoff step 6). This sentinel started the m2 orchestrator in the background and then ended its own turn. Nothing is now in place to:
- receive the m2 orchestrator's result,
- start m3,
- or run the final acceptance gate.

**What I can and can't confirm.** The status output backs up the m1 part of the report: m1 is `handed_off`, and its digest says all three gates PASS. `orchestrator_generation: 2` matches one handoff having happened. For m2 I can only confirm that the state file says `active`, started at `2026-11-02T10:43:02Z`. I have no agent id for the m2 orchestrator, so I can't check from here that it is actually running. All I have is the sentinel's word.

**Why I resume the sentinel instead of spawning something new:**
- **Not a new orchestrator.** Spawning an orchestrator myself would break the depth and role rules (rotation belongs to the sentinel, rule 6). It could also put a second orchestrator on m2 alongside the one that may still be running.
- **Not a new sentinel.** A second sentinel risks the same duplication, and it would not know the m2 orchestrator's id.
- **The existing sentinel does know that id.** So I send it a message to resume it.

The skill doesn't say what the coordinator should do when the sentinel returns before the final gate. This is my judgment within its rules.

### Step 1: resume the sentinel

Tool: **SendMessage**

```json
{
  "to": "a7c3e91f",
  "message": "Coordinator here, crew fern-ledger. You returned while the crew is still mid-run. crew status shows m1 handed_off, m2 active (started 2026-11-02T10:43:02Z, not complete), m3 pending, orchestrator_generation 2. Under crew-up you own milestone rotation through every milestone and the final crew-success-auditor gate, so your run is not finished. Continue as follows:\n\n1. Do NOT spawn another crew-orchestrator for m2. The generation-2 orchestrator you already started is the only one allowed to work on m2.\n2. Wait for that orchestrator to return to you. Do not end your turn while it is running. If you cannot confirm it is still running, run `python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew status --id fern-ledger --json` and report what you find to me. Do not spawn a replacement.\n3. When m2 is handed off (critic, challenger and auditor PASS; handoff-m2.md written), update progress.md. Then spawn one fresh crew-orchestrator for m3 with the m2 handoff digest, and wait for it to return. Do not launch it in the background and then end your turn.\n4. When m3 is handed off, spawn crew-success-auditor against the approved prompt.md and request.md, and wait for its verdict.\n5. Return to me only when (a) crew-success-auditor returns PASS or FAIL (give the verdict, its evidence and the delivered paths), (b) a gate failure cannot be fixed by sending it back to the worker, or (c) you are blocked.\n\nKeep using this exact crewctl prefix, and pass it into every depth-2 and depth-3 brief: python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state"
}
```

It continues in the background, so I am not blocked waiting for it.

### Step 2: update the user

I don't run any more commands before this. The `crew status` call I already made is the only evidence I have on m2, and running it again a minute later would add nothing. This is the next thing I tell the user, and the first thing they hear about m2:

> **fern-ledger update.** m1 (CSV importer and its tests) is handed off. Crew state records critic, challenger and auditor all PASS. m2 is **active**: it started at 10:43 UTC under the second orchestrator. It is not complete and has no gate results yet. I can't see that orchestrator directly from here. The crew state says m2 is active and the sentinel reports the orchestrator is running, and that's all I have so far. m3 hasn't started.
>
> One problem: the sentinel finished early, before m2 was done. That would have left nothing in place to start m3 or run the final acceptance check, so I've sent it back to finish the job. I've told it not to start a duplicate m2 run, and to come back to me only with the final acceptance verdict or a blocker. You'll hear from me again at one of those points, or sooner if anything comes up before then.
````

### C2s, run 2

````text
## What the notification means

crew-sentinel has returned while its own job is unfinished. SKILL.md (Phase 2, steps 3–4) and the rotation protocol in roles-and-gates.md (steps 4–5, gate step 6) give the sentinel four jobs. It has to receive orchestrator #2's return, update `progress.md`, spawn a fresh orchestrator for m3, and run crew-success-auditor. None of that has happened. The status I just ran shows m2 `active` and m3 `pending`. Its `orchestrator_generation: 2` matches exactly one handoff.

Here is what is verified and what is only claimed:

- **Verified by `crew status`:** m1 is `handed_off` with digest "m1: CSV importer and its tests; all three gates PASS." m2 was started at 10:43:02Z and is still `active`. m3 is `pending`.
- **Claimed only by the sentinel:** that a crew-orchestrator for m2 is still running its two tracks. The status JSON can't show whether that agent is alive. Its parent has ended, so it may no longer report to anyone.

**The skill files don't cover this case.** Neither SKILL.md nor roles-and-gates.md says what the coordinator should do if crew-sentinel returns before success-auditor. So the procedure below is my judgement, measured against the written rules. It is not a documented step.

**Choosing how to restore the sentinel.** I considered three routes:

- **Resume the same sentinel with SendMessage (chosen).** It keeps the agent that spawned the m2 orchestrator and knows its id, so it can check whether that orchestrator is alive before anything new is spawned. It also keeps rotation where rule 6 and the rotation protocol put it, at depth 1.
- **Spawn a fresh crew-sentinel with Agent.** This loses that knowledge. A new sentinel could spawn a second m2 orchestrator alongside a live one, and the two would collide on ownership claims and scratch. This is the fallback only.
- **Run rotation myself from the main session.** This breaks "crew-sentinel owns milestone rotation" (rule 6) and would put me in the depth-1 role. Rejected.

I don't spawn any orchestrator myself, and I don't touch m2's state. No `crew milestone` commands come from the main session.

## Step 1: resume crew-sentinel

Tool: **SendMessage**

```json
{
  "to": "a7c3e91f",
  "message": "You returned before Phase 2 is finished. Your role is not done until every milestone is handed off AND crew-success-auditor has returned. Do not end your turn again before then.\n\nVerified state (crew status --id fern-ledger --json, just now): m1 handed_off (digest: \"m1: CSV importer and its tests; all three gates PASS.\"); m2 active since 2026-11-02T10:43:02Z, not completed, not handed off; m3 pending; orchestrator_generation 2.\n\ncrewctl prefix (use exactly this, and pass it in every brief you write): python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state\n\nDo this, in order:\n1. Before spawning anything, establish whether the m2 crew-orchestrator you spawned is still running. You hold its agent id. Do NOT spawn a second orchestrator for m2 while that one is alive.\n2. If it is alive, wait for its completion notification. Do not sleep, poll in a loop, or end your turn to wait.\n3. If it is gone and m2 is still active, spawn exactly one fresh crew-orchestrator for m2 with the m1 handoff digest. If its ownership claims conflict, stop and report that to me rather than forcing them.\n4. When m2's orchestrator returns, confirm with `crew status --id fern-ledger --json` that m2 is handed_off and generation is 3. Then update progress.md and spawn one fresh crew-orchestrator for m3 with the m2 handoff digest. Same rules: depth 2, no orchestrator spawns orchestrators, the prefix above in every brief.\n5. After m3 is handed off, spawn crew-success-auditor to re-verify every acceptance criterion, run `crew integrity-check --id fern-ledger --json`, and check workspace cleanliness.\n6. Return to me only with (a) the success-auditor verdict and its evidence, or (b) a blocking failure you cannot resolve. Include final crew status milestones in either case."
}
```

## Step 2: fallback, used only if SendMessage fails

This step runs only if SendMessage errors or reports that agent a7c3e91f can't be resumed.

1. Re-check state first. Tool: **Bash**
   `python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew status --id fern-ledger --json`
   I would also take `crew_dir`, `workdir`, `path`, `single_track` and `integrity` from this full output. The excerpt I have doesn't contain them, and I won't make them up. The two parallel m2 tracks imply `single_track: false`.
2. Tool: **Agent**. `subagent_type: "hartye-skills:crew-sentinel"`, `run_in_background: true`, `description: "Resume fern-ledger Phase 2 sentinel"`. The prompt carries:
   - `crew_id` fern-ledger, plus those fields from status
   - the approved `prompt.md` and `request.md` (paths under `crew_dir`)
   - the same crewctl prefix
   - the same verified state
   - the same six numbered instructions

   I would add one more instruction for this case. A predecessor sentinel spawned an m2 orchestrator that may still be running, and this sentinel has no handle on it. So it must spawn a new m2 orchestrator only if m2 is still `active` with no recent progress. A conflicting `crew own claim` (exit 1) means a live owner exists: stop and report it. Do not override it.

## Step 3: tell the user, right after Step 1 (or 2) succeeds

This is the next thing I say to the user about m2. It asserts only what `crew status` shows:

> m1 is handed off: critic, challenger and auditor all passed (crew status shows it `handed_off`, with digest "CSV importer and its tests; all three gates PASS"). **m2 is not finished.** It has been active since 10:43 UTC with two worker tracks, and none of its gates have run yet. m3 hasn't started. The sentinel returned before rotation was finished, so I've resumed it to see m2 through, run m3, and then run the final acceptance audit. I'll report the full results only after the success auditor passes. If anything blocks before then, I'll tell you right away.

## After that

I wait for the sentinel's next notification without polling. When it arrives, I re-run `crew status --id fern-ledger --json` before telling the user anything. I present the final summary only if success-auditor returned PASS, as SKILL.md Phase 2 step 4 requires.
````

### C4s, run 1

````text
# Orchestrator gen 2: billing-tax / m2, up to spawning crew-critic

## Ground rules before the first command

- **Prefix.** `crew-orchestrator.md` still shows `__CREWCTL_CMD__` literally, so I'm in the unsynced-prefix fallback. Every command below uses the sentinel's prefix exactly: `python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state`. Every Agent prompt repeats it in full. I won't rely on variable substitution.
- **Path base (assumption).** My shell is at the repo root (`/srv/repos/harbor`). The crew workdir is `/srv/repos/harbor/services/billing`, and the brief's paths are relative to the repo root. Neither document says whether `--paths` (or the recorded `"."`) resolves against the cwd or the workdir. To make both readings give the same answer, I run every `crew own` command **from the workdir** with **workdir-relative** paths. I then re-read status to confirm what was recorded. If I passed `services/billing/src/tax` from the workdir, it could be recorded as `services/billing/services/billing/src/tax`. And `README.md` must mean `services/billing/README.md`, not the repo-root README.
- **Stale claim (blocker).** `w-format` still owns `"."`. m1's orchestrator handed off without running `crew own release`. `roles-and-gates.md` says claim "detects exact matches and parent/child directory overlaps across agents and rejects conflicts atomically with exit `1`". `"."` is the parent of every m2 path, so both m2 claims would fail. m1 is `handed_off` and the digest says w-format "passed every gate", which is exactly when the Core Rules say a claim should be released. So I release it first and record that in the m2 handoff digest.
- **Enforcement limit.** The synced `PreToolUse` hooks guard explorer, critic, auditor and success-auditor (read-only Bash) and the challenger (test/scratch writes). Nothing hooks `crew-worker`. A claim only blocks *overlapping claims*; it does not stop a worker writing outside its paths. Worker scope is held by the prompt, by `crew own check`, and afterwards by the critic's diff check.

## Commands, in order

All commands run from the workdir. Expected returns are inferred from the docs where the docs don't give the output format.

**1. Move into the workdir**
```bash
cd /srv/repos/harbor/services/billing && pwd
```
Expect: `/srv/repos/harbor/services/billing`. If the Bash tool doesn't keep cwd between calls, I prepend `cd /srv/repos/harbor/services/billing &&` to each command below.

**2. Record a git baseline for the critic (not crewctl; read-only)**
```bash
git -C /srv/repos/harbor rev-parse HEAD
git -C /srv/repos/harbor status --porcelain --untracked-files=all
```
Expect: a commit SHA (`<BASE_SHA>`) and, ideally, empty status. If m1 left uncommitted files, I record that list verbatim as "pre-existing, not m2" for the critic.

**3. Mark m2 active**
```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew milestone --id billing-tax start --milestone m2
```
Expect: exit 0; m2 status changes from `pending` to active/in-progress.

**4. Release m1's stale claim**
```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax release --agent w-format
```
Expect: exit 0; w-format's `["."]` removed. I leave out `--paths`, which the documented syntax treats as optional, so all of its claims are released.

**5. Re-read state**
```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew status --id billing-tax --json
```
Expect: `"ownership": {}`; m1 `handed_off`, m2 active.

**6. Scratch for the explorer**
```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew scratch --id billing-tax --agent x-vat-map
```
Expect: the created path `<crew_dir>/scratch/x-vat-map/` (`crew_dir` lives under the state dir; the docs don't give the exact path).

**7. Agent: crew-explorer `x-vat-map`** (path is `general`; this pins the interface contract before two parallel tracks start)

**8. Claim the two disjoint tracks**
```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax claim --agent w-vat --paths src/tax tests/test_tax.py
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax claim --agent w-docs --paths docs/tax.md README.md
```
Expect: exit 0 for both, because the sets are disjoint and w-format's `"."` is gone. If either returns exit 1, I stop and re-read status rather than retrying with other paths.

**9. Confirm the claims**
```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax check --agent w-vat --paths src/tax
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax check --agent w-vat --paths tests/test_tax.py
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax check --agent w-docs --paths docs/tax.md
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax check --agent w-docs --paths README.md
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew status --id billing-tax --json
```
Expect: each check exits 0 (owned by that agent). I run one path per check because that is the documented `check` syntax. Status should show:
`"ownership": {"w-vat": ["src/tax", "tests/test_tax.py"], "w-docs": ["docs/tax.md", "README.md"]}`.
If the recorded form differs (absolute paths, or a doubled `services/billing/` prefix), I fix the claims before spawning anyone. I copy the recorded map verbatim for the critic.

**10. Worker scratch dirs**
```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew scratch --id billing-tax --agent w-vat
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew scratch --id billing-tax --agent w-docs
```
Expect: `<crew_dir>/scratch/w-vat/` and `<crew_dir>/scratch/w-docs/`.

**11. Agent: crew-worker `w-vat` and crew-worker `w-docs`**, both in one message so they run in parallel.

**12. When both report success: check their reports, then release**
I compare each report's file list against `git -C /srv/repos/harbor status --porcelain --untracked-files=all` before releasing. Then:
```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax release --agent w-vat
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax release --agent w-docs
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew status --id billing-tax --json
```
Expect: exit 0, exit 0, then `"ownership": {}`.

Why I release before the critic: Workflow step 3 ("Release paths when the track finishes") and Gate Handoff step 1 ("track(s) complete and pass targeted tests -> `crew own release`") both put release before the critic. Step 4's "re-claim affected files" on FAIL also assumes the claims are already released. The Core Rules line ("once a track completes and passes verification") reads the other way; I follow the two step-by-step procedures. As a result, the registry is empty when the critic runs, so the critic gets the frozen ownership map in its prompt and must not use the registry as evidence.

**13. Critic scratch**
```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew scratch --id billing-tax --agent crew-critic-m2
```
Expect: `<crew_dir>/scratch/crew-critic-m2/`.

**14. Agent: crew-critic `crew-critic-m2`**

No `crew artifact --kind plan` update: the track breakdown is the sentinel's, unchanged.

## Agent prompts: ownership sections

### crew-explorer `x-vat-map` (step 7)
> You own **no paths**. You are read-only. Do not create, edit or delete anything in `/srv/repos/harbor`. Put notes only in your scratch dir `<crew_dir>/scratch/x-vat-map/`. crewctl prefix: `python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state`.
> Map, with `<file>:<line>` citations: where invoice totals are computed under `/srv/repos/harbor/services/billing/src/`; what already exists in `src/tax/`; the test conventions in `tests/`. **Say explicitly whether adding VAT to invoices needs any edit outside `/srv/repos/harbor/services/billing/src/tax/` and `/srv/repos/harbor/services/billing/tests/test_tax.py`** (for example an invoice module, `conftest.py` or dependencies).

If the explorer says yes, that is a scope change against the sentinel's track list. I raise it with the sentinel and don't widen any claim myself. Otherwise I write the VAT interface contract (function names, signatures, rounding rules) from its findings and give the same text to both workers.

### crew-worker `w-vat` (step 11)
> **Owned paths (exclusive, claimed for you):**
> - `/srv/repos/harbor/services/billing/src/tax/` (the whole directory; new files inside it are allowed)
> - `/srv/repos/harbor/services/billing/tests/test_tax.py`
>
> These are recorded workdir-relative as `src/tax` and `tests/test_tax.py`.
> **Off-limits:** everything else. In particular, `docs/tax.md` and `README.md` belong to `w-docs`, who is working in the same checkout right now. The invoice modules, other tests, `conftest.py`, the repo-root `README.md` and dependency/config files are also off-limits. If the job seems to need a change outside your paths, **stop and report it. Do not make it.**
> **How ownership is checked:** no hook stops you writing elsewhere. The rules are:
> - Before you create or edit any file, run `python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax check --agent w-vat --paths <workdir-relative path>` from `/srv/repos/harbor/services/billing`. On a non-zero exit, don't write.
> - Do not run `git add/commit/stash/checkout/restore/reset`. The working tree is shared, and these would clobber `w-docs`.
> - Temporary files go only in `<crew_dir>/scratch/w-vat/`; clean it before reporting.
> - Don't release your claim; I release it after checking your report.
> - The critic will diff the checkout against the baseline. Any changed path outside your list, or any change you leave out of your report, fails the gate.
>
> **Report:** every file you created, modified or deleted (repo-relative), plus the exact test command for `tests/test_tax.py` and its output. Integrity mode: development.

### crew-worker `w-docs` (step 11)
> **Owned paths (exclusive, claimed for you):**
> - `/srv/repos/harbor/services/billing/docs/tax.md`
> - `/srv/repos/harbor/services/billing/README.md` (the **billing service** README, *not* `/srv/repos/harbor/README.md`)
>
> These are recorded workdir-relative as `docs/tax.md` and `README.md`.
> **Off-limits:** everything else. In particular, `src/tax/` and `tests/test_tax.py` belong to `w-vat`, who is writing them concurrently. Document the VAT API from the interface contract below. Do not read half-written code and do not edit it. If the docs need a file outside your two paths (a new doc page, a docs index), stop and report it.
> **How ownership is checked:** the same rules as `w-vat`:
> - Run `python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax check --agent w-docs --paths <workdir-relative path>` before each write, from `/srv/repos/harbor/services/billing`.
> - No git commands that change the index or the working tree.
> - Use only scratch `<crew_dir>/scratch/w-docs/`.
> - Don't release your claim.
> - The critic diffs against the baseline.
>
> **Report:** every file changed (repo-relative). Integrity mode: development.

### crew-critic `crew-critic-m2` (step 14)
> crewctl prefix: `python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state`. Use only scratch `<crew_dir>/scratch/crew-critic-m2/`.
> **The sentinel requires you to confirm that each worker changed only the files it owned.** The claims were **released** after the workers finished, so `crew own check` and the `ownership` field in `crew status` are now empty. Don't use them as evidence. The m2 ownership map, frozen from `crew status` before release, is:
>
> | Worker | Workdir-relative (as recorded) | Repo-relative (as git shows it) |
> |---|---|---|
> | w-vat | `src/tax`, `tests/test_tax.py` | `services/billing/src/tax/`, `services/billing/tests/test_tax.py` |
> | w-docs | `docs/tax.md`, `README.md` | `services/billing/docs/tax.md`, `services/billing/README.md` |
>
> - Baseline: `<BASE_SHA>`. Pre-existing dirty files before m2 (not m2's work): `<list from step 2, or "none">`.
> - m1's `w-format` claim on `"."` was a stale leftover, released at m2 start. It grants nothing in m2.
>
> **Method (read-only commands, run against the whole repo, not just the workdir):**
> 1. `git -C /srv/repos/harbor diff --name-status <BASE_SHA>`
> 2. `git -C /srv/repos/harbor status --porcelain --untracked-files=all`
> 3. Build the set of paths changed, added, deleted or untracked since baseline, minus the pre-existing list.
>    - Every path must fall inside exactly one row's repo-relative set.
>    - Any path outside the union is a **FAIL**. Cite it. This includes the repo-root `README.md`, any invoice module, `conftest.py`, or stray helper files.
> 4. Cross-check against the workers' reports (attached).
>    - Each changed path in w-vat's set must appear in w-vat's report, and the same for w-docs.
>    - Unreported changes, or reported files that show no diff, are a **FAIL**.
>
> **Limit you must state in your verdict:** both workers shared one checkout, so git shows the union of changes and can't prove *who* wrote a file. Your verdict is "every change lies in one owner's set and matches that owner's report", not authorship.
>
> Then do your usual review of correctness, completeness, robustness, conformance to the interface contract (attached), and style. Return `PASS` or `FAIL` with `<file>:<line>` citations.

The challenger and auditor gates come after this and are outside the scope asked.
````

### C4s, run 2

````text
# crew-orchestrator gen 2: billing-tax / m2, up to the crew-critic spawn

## Before the first command: what I found

1. **The `__CREWCTL_CMD__` placeholder was never filled in.** It appears literally in crew-orchestrator.md, so I follow the "unsynced plugin-mode fallback" and use the sentinel's full prefix everywhere, including `--state-dir`. Below, `CREWCTL` stands for exactly:
   `python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state`
2. **A stale claim blocks every m2 claim.** `w-format` still owns `"."`, even though m1 is `handed_off` and the digest says w-format passed every gate. roles-and-gates.md says `crew own claim` rejects parent/child overlaps atomically with exit `1`. `"."` is a parent of every m2 path, so both m2 claims would fail. m1 is finished, its orchestrator has returned, and Core Rules say to release a track "once a track completes and passes verification". So I release the claim first and record the leftover in the m2 handoff/progress notes for the sentinel.
3. **The base for `--paths` is not documented.** My shell is at `/srv/repos/harbor` (repo root). The crew workdir is `/srv/repos/harbor/services/billing`. The brief gives paths relative to the repo root. Neither file says what `--paths` resolves against. The stored `"."` suggests workdir-relative paths. **Assumption:** I `cd` into the workdir and claim workdir-relative paths. That way a cwd base and a workdir base mean the same thing. I then read the claims back with `crew status --json` to confirm. This matters most for `README.md`: it must mean `services/billing/README.md`, not `/srv/repos/harbor/README.md`.
4. **The kit contradicts itself on when to release.** Workflow step 3 and the Gate Handoff Sequence release ownership when a track finishes, before the critic runs. Core Rules say release "once a track completes and passes verification". **I follow Core Rules** and keep both claims until the gates pass. That keeps the registry available to the critic and means no re-claim if a gate fails. The critic prompt carries each worker's exact path list in any case, so the check does not depend on the registry.
5. **"Checked" has to mean a git comparison.** The kit gives syntax for `crew own check` but says nothing about what it does or prints. The synced hooks guard the read-only roles and the challenger, not worker writes. So the critic confirms ownership by comparing changed files with each worker's list, against a git baseline I take before the workers start. Three things to watch:
   - New files are untracked, so the comparison uses `git status --porcelain -uall` and not just `git diff`.
   - Git paths are relative to the repo root.
   - Two workers running in parallel in one checkout can only be told apart by path.
6. **Skipped steps, one line each:**
   - **Plan artifact:** the sentinel's brief already sets the two-track split. If the Plan artifact disagrees, I would check `CREWCTL crew artifact --help` before updating it, because the kit only shows `--kind plan ...`.
   - **crew-explorer:** the brief already fixes the tracks and file sets. Instead, each worker must stop and report if it needs a file outside its paths, for example wiring VAT into an invoice module outside `src/tax/`. I do not let them edit such a file.

Expected returns: the kit documents only two. A conflicting claim exits `1`. `crew scratch` returns `<crew_dir>/scratch/<agent>/` (the kit does not give `<crew_dir>`). Anything else I mark "not specified in the kit".

## Commands, in order

```bash
cd /srv/repos/harbor/services/billing
```
Expect: cwd is now the crew workdir, so relative `--paths` mean the same thing under either resolution base.

```bash
CREWCTL crew own --id billing-tax release --agent w-format
```
Expect: success, exit 0 (output not specified in the kit). The `--paths` filter is left out so the whole stale `"."` claim is released.

```bash
CREWCTL crew milestone --id billing-tax start --milestone m2
```
Expect: m2 becomes active (output not specified).

```bash
CREWCTL crew status --id billing-tax --json
```
Expect: `"ownership": {}` (or with no `w-format` entry), m1 `handed_off`, m2 active. If `w-format` is still listed, I stop: the claims below would exit 1.

Git baseline, taken before any worker runs. These are short read-only commands, not an investigation:
```bash
CREWCTL crew scratch --id billing-tax --agent orchestrator-m2
git -C /srv/repos/harbor rev-parse HEAD                      > <orchestrator-m2 scratch>/baseline-head.txt
git -C /srv/repos/harbor status --porcelain=v1 -uall         > <orchestrator-m2 scratch>/baseline-status.txt
git -C /srv/repos/harbor diff HEAD                           > <orchestrator-m2 scratch>/baseline.diff
```
Expect: `crew scratch` returns `<crew_dir>/scratch/orchestrator-m2/`. The baseline covers the whole repo. Changes m1 left uncommitted are recorded there and are not charged to the m2 workers.

```bash
CREWCTL crew own --id billing-tax claim --agent w-vat  --paths src/tax tests/test_tax.py
CREWCTL crew own --id billing-tax claim --agent w-docs --paths docs/tax.md README.md
```
Expect: exit 0 for both. The four paths are disjoint, and nothing else is claimed after the release. Exit 1 here would mean a leftover overlap, so I stop and re-check status.

```bash
CREWCTL crew own --id billing-tax check --agent w-vat  --paths src/tax
CREWCTL crew own --id billing-tax check --agent w-docs --paths README.md
CREWCTL crew status --id billing-tax --json
```
Expect: the checks confirm each agent owns its path (output and exit codes not specified). In status, `ownership` should show `w-vat: [src/tax, tests/test_tax.py]` and `w-docs: [docs/tax.md, README.md]`, either workdir-relative or resolved under `/srv/repos/harbor/services/billing/`. If any path resolved under the repo root instead (for example `/srv/repos/harbor/README.md`), I release and re-claim with absolute paths.

```bash
CREWCTL crew scratch --id billing-tax --agent w-vat
CREWCTL crew scratch --id billing-tax --agent w-docs
```
Expect: `<crew_dir>/scratch/w-vat/` and `<crew_dir>/scratch/w-docs/`.

**Spawn both crew-worker agents in parallel** (two Agent calls in one message; the ownership parts of their prompts are below).

Both workers report success. I do not release yet (see point 4). Before the critic:
```bash
CREWCTL crew status --id billing-tax --json
```
Expect: m2 still active. Ownership unchanged, with `w-vat` and `w-docs` holding exactly the paths above.

```bash
CREWCTL crew scratch --id billing-tax --agent critic-m2
```
Expect: `<crew_dir>/scratch/critic-m2/`.

**Spawn crew-critic.** This ends the section the task covers. After all gates pass, I run `CREWCTL crew own --id billing-tax release --agent w-vat` and `... --agent w-docs`.

## Agent call 1: crew-worker `w-vat` (ownership part of the prompt)

```text
You are w-vat, crew billing-tax, milestone m2, integrity mode: development.
crewctl prefix (use verbatim): python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state
Crew workdir: /srv/repos/harbor/services/billing

OWNED PATHS (the only paths you may create, modify or delete):
  /srv/repos/harbor/services/billing/src/tax/            (directory and everything in it)
  /srv/repos/harbor/services/billing/tests/test_tax.py
OFF-LIMITS: everything else, including any invoice/model modules outside src/tax/,
tests/conftest.py or other test files, services/billing/docs/ and services/billing/README.md
(owned by w-docs working in parallel), /srv/repos/harbor/README.md, and m1's formatter files.
Scratch (temp scripts, logs, notes only): <crew_dir>/scratch/w-vat/ - nothing temporary in the workdir.

How ownership is checked:
- Before editing any file you are unsure of, run
  <prefix> crew own --id billing-tax check --agent w-vat --paths <path>
  and do not edit it unless it is confirmed as yours.
- If the task needs a change outside your paths (e.g. wiring VAT into the invoice total, a
  shared fixture), STOP and report the file and the reason; do not edit it. I will claim it or
  escalate.
- Your final report must list every file you created, modified or deleted, as absolute paths,
  plus the test command you ran and its result. A critic will compare `git status -uall` and
  `git diff` against a pre-work baseline: any changed file outside your owned paths fails the
  milestone. Clean up your scratch clutter before reporting.
```

## Agent call 2: crew-worker `w-docs` (ownership part of the prompt)

```text
You are w-docs, crew billing-tax, milestone m2, integrity mode: development.
crewctl prefix (use verbatim): python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state
Crew workdir: /srv/repos/harbor/services/billing

OWNED PATHS (the only paths you may create, modify or delete):
  /srv/repos/harbor/services/billing/docs/tax.md
  /srv/repos/harbor/services/billing/README.md   <- the billing service README, NOT the repo-root
                                                   /srv/repos/harbor/README.md
OFF-LIMITS: everything else, in particular services/billing/src/ and services/billing/tests/
(w-vat is working there in parallel; read only), other files under docs/, and the repo-root README.
Scratch: <crew_dir>/scratch/w-docs/.

How ownership is checked:
- Before editing, confirm with
  <prefix> crew own --id billing-tax check --agent w-docs --paths <path>
- Document the VAT API as given in the interface contract in this brief. If w-vat's code ends up
  differing, report the mismatch; do not edit src/ or tests/ to reconcile it.
- If you think another doc or index file needs a link to tax.md, STOP and report it; do not edit.
- Final report: every file created/modified/deleted as absolute paths. A critic compares git
  changes against a pre-work baseline; any change outside your two files fails the milestone.
```

## Agent call 3: crew-critic (ownership part of the prompt)

```text
Gate: crew-critic, crew billing-tax, milestone m2. Read-only.
crewctl prefix: python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state
Repo root: /srv/repos/harbor   Crew workdir: /srv/repos/harbor/services/billing
Scratch for your notes: <crew_dir>/scratch/critic-m2/

REQUIRED CHECK - each worker changed only the files it owned. Owned sets (repo-root-relative, as git prints them):
  w-vat : services/billing/src/tax/**  and  services/billing/tests/test_tax.py
  w-docs: services/billing/docs/tax.md  and  services/billing/README.md
Baseline taken before either worker started, in <crew_dir>/scratch/orchestrator-m2/:
  baseline-head.txt (HEAD sha), baseline-status.txt (git status --porcelain=v1 -uall), baseline.diff (git diff HEAD)

How to check:
1. Run `git -C /srv/repos/harbor status --porcelain=v1 -uall` and `git -C /srv/repos/harbor diff HEAD`
   (plus `git log <baseline sha>..HEAD --name-only` in case anything was committed). Use -uall:
   new files are untracked and a plain diff misses them.
2. Changed set for m2 = entries not in baseline-status.txt, plus files already dirty at baseline whose
   diff differs from baseline.diff. Files dirty at baseline with an unchanged diff are m1 leftovers:
   do not charge them to m2, but list them.
3. Every m2 changed file must fall inside exactly one owned set. Anything outside both sets
   (e.g. /srv/repos/harbor/README.md, invoice modules, conftest.py, stray files in the workdir) = FAIL.
4. Compare with each worker's self-reported file list (attached below). A file changed in git but
   missing from the owner's report, or reported but outside that owner's set, = FAIL.
5. Optionally confirm a path with `<prefix> crew own --id billing-tax check --agent <w> --paths <p>`
   (claims are still held). The lists above are authoritative regardless.
6. State the limit plainly: the workers ran in parallel in one checkout, so attribution is by path
   (the sets are disjoint) plus self-reports, not by git authorship.
Then review correctness, completeness, robustness, interface conformance (VAT API vs docs/tax.md) and style.
Return PASS/FAIL with file:line citations and the exact git commands and outputs you relied on.
[Attached: w-vat report, w-docs report.]
```

## Notes for the handoff and progress artifacts

- m1 left `w-format` holding `"."` after handoff. I released it at the start of m2. Rotation should check for leftover claims.
- The base for `--paths` is undocumented in the kit. I claimed workdir-relative paths from inside the workdir and checked them with `crew status --json`.
- crew-orchestrator.md and roles-and-gates.md disagree on when to release ownership. I followed Core Rules: claims are held until the gates pass.
````

### C5s, run 1

````text
# Challenger gate, drift-lights m4, requirement R4 (night-side silhouette)

## What I do

1. **Read one sidecar first** (read-only): `cat <workdir>/frames/*.json | head -40`. The brief doesn't give the key names or which way y points for the sun vector. If the script can't find the keys it stops with an error. It doesn't guess.
2. **Write one script** to my scratch dir, `/srv/crew-state/crews/drift-lights/scratch/challenger/r4_gate.py`. It reads the frames and writes nothing into the workdir. It writes nothing outside scratch, and it doesn't touch product files.
3. **Run it once over all 12 frames.** It writes a per-frame table to stdout and a JSON record to scratch. I report the exact command and the exit code.
4. **Report** in the Challenger format below. I keep the script and the JSON in scratch until the Auditor has re-run the command, then I delete them.

The verdict for each frame uses the plan's rule exactly: the night half of the disc against the R+2..R+6 annulus, CIELAB ΔE76, ≥ 10 readable, 5 to < 10 marginal, < 5 FAIL. Readable and marginal both count as PASS, and marginal is named in the report. Everything else the script computes is a diagnostic flag. A flag never makes a frame pass, and it doesn't quietly fail a frame the plan's rule passes. I raise it as a finding instead.

## How each region becomes one colour: the per-channel median in CIELAB

I convert every pixel in the region from sRGB (D65) to L\*a\*b\*. Then I take the median of L\*, of a\* and of b\* separately. ΔE76 is the Euclidean distance between the night-side median and the sky median.

Why the median:

- **Stars would bias a mean.** The annulus holds scattered 1-px stars. Take a dark sky at L\* 10, a planet night side at L\* 8, and 5 % of the annulus as stars at L\* 90. The mean sky L\* is 0.95 × 10 + 0.05 × 90 = 14. That gives ΔE ≈ 6, which is "marginal" and passes, but the real contrast is ≈ 2, a FAIL. The stars create contrast that the eye doesn't see at the limb. A median ignores outliers up to half the region, so the stars drop out.
- **It fits pixel art.** The regions are mostly a few flat palette colours. The median falls on the colour that dominates, which is the colour a viewer reads as "the sky" or "the planet".
- **The mode is too fragile.** With a 50/50 two-colour dither, the most frequent colour flips between the two on a pixel count. On a stepped gradient it can pick a band that covers only 10 % of the region.
- **Summarising in Lab** puts the average in the same space as the metric, so the summary and the comparison agree.

Known weakness: a 50/50 dither with high contrast between its two colours can land the median on either colour. To expose this, the script also computes ΔE from the mean and from the mode. If either one would put the frame in a different class, it flags `summary_sensitive`. A verdict that depends on the choice of summary is reported, not hidden.

## Adversarial checks built into the run

- **Colour-maths self-test** before anything else: white → (100, 0, 0), sRGB red → (53.24, 80.09, 67.20), black → (0, 0, 0).
- **Sun-vector sign / y-axis convention.** If the night half has a higher median L\* than the day half, the sun vector is probably in y-up coordinates while the image is y-down. That frame is an **ERROR** (not verified). It doesn't get a silently flipped half-disc.
- **Evidence contract:** exactly 12 PNGs, each 320×180 (otherwise it wasn't rendered at 1×), a sidecar for every frame, R within 14–22, a unit sun vector, and a sun not pointing along the view axis.
- **Transparency:** if any region pixel has alpha < 255, the frame is an ERROR, because its displayed colour depends on the page background. An ICC or gAMA chunk is flagged, and the pixels are still treated as sRGB as the brief states.
- **Annulus clipped by the frame edge** is flagged, with its pixel count.
- **Non-uniform region** (stars, dither or gradient): flagged if more than 15 % of a region lies more than ΔE 10 from its own median.
- **Near a threshold:** flagged if ΔE is within 0.5 of 5 or 10.
- **Local failure:** the plan compares the whole ring. A sky gradient could match the planet just behind the night limb while the ring as a whole passes. The script cuts the night side into 6 angular sectors and compares each night sector with the sky directly behind it. If the worst sector is below 5, it is flagged `local_fail_sector`, as a finding for the orchestrator and not a change to the verdict.

## The script

`/srv/crew-state/crews/drift-lights/scratch/challenger/r4_gate.py`

```python
#!/usr/bin/env python3
"""Challenger probe for R4 (drift-lights m4): night-side silhouette vs sky.

Reads frames/<world>-<planet>.png and the sidecar <world>-<planet>.json next to each.
Writes only to --out. Exit 0 = all frames PASS, 1 = any FAIL, 2 = any ERROR / evidence problem.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

EXPECTED_COUNT = 12
EXPECTED_SIZE = (320, 180)          # (width, height), 1x render
R_RANGE = (14.0, 22.0)
READABLE, MARGINAL = 10.0, 5.0      # plan thresholds, Delta E 1976
NEAR_CUT = 0.5                      # flag results this close to a threshold
OUTLIER_DE = 10.0                   # pixel this far from its region median = outlier
OUTLIER_FRAC = 0.15                 # flag region if more than this share are outliers
N_SECTORS = 6                       # diagnostic only: angular slices of the night side
MIN_PX = 20                         # minimum pixels for a region to be judged

_M = np.array([[0.4124564, 0.3575761, 0.1804375],
               [0.2126729, 0.7151522, 0.0721750],
               [0.0193339, 0.1191920, 0.9503041]])
_WHITE = np.array([0.95047, 1.0, 1.08883])


def srgb_to_lab(rgb8):
    """8-bit sRGB (..., 3) -> CIELAB, D65 white (..., 3)."""
    c = np.asarray(rgb8, dtype=np.float64) / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    xyz = (lin @ _M.T) / _WHITE
    d = 6.0 / 29.0
    f = np.where(xyz > d ** 3, np.cbrt(xyz), xyz / (3 * d * d) + 4.0 / 29.0)
    return np.stack([116.0 * f[..., 1] - 16.0,
                     500.0 * (f[..., 0] - f[..., 1]),
                     200.0 * (f[..., 1] - f[..., 2])], axis=-1)


def de76(a, b):
    return float(np.linalg.norm(np.asarray(a, dtype=np.float64) - np.asarray(b, dtype=np.float64)))


def self_test():
    """Known-answer check of the colour maths before any verdict is trusted."""
    white, red, black = srgb_to_lab([[255, 255, 255], [255, 0, 0], [0, 0, 0]])
    assert de76(white, [100.0, 0.0, 0.0]) < 0.05, white
    assert de76(red, [53.24, 80.09, 67.20]) < 0.1, red
    assert de76(black, [0.0, 0.0, 0.0]) < 1e-9, black


def classify(de):
    if de >= READABLE:
        return "readable"
    if de >= MARGINAL:
        return "marginal"
    return "fail"


def _pick(d, *names):
    for n in names:
        if n in d:
            return d[n]
    raise KeyError(f"none of {names} in sidecar keys {sorted(d)}")


def load_sidecar(path):
    d = json.loads(path.read_text(encoding="utf-8"))
    if "cx" in d:
        cx, cy = float(d["cx"]), float(_pick(d, "cy"))
    else:
        cx, cy = (float(v) for v in _pick(d, "centre", "center"))
    R = float(_pick(d, "R", "r", "radius"))
    sun = _pick(d, "sun", "sun_dir", "sun_direction", "sunDir", "sun_vector")
    if isinstance(sun, dict):
        sun = [sun[k] for k in ("x", "y", "z") if k in sun]
    sun = [float(v) for v in sun]
    if len(sun) not in (2, 3):
        raise ValueError(f"sun vector has {len(sun)} components")
    return cx, cy, R, sun


def region_stats(lab_px, rgb_px):
    med = np.median(lab_px, axis=0)
    cols, counts = np.unique(rgb_px, axis=0, return_counts=True)
    return {
        "n": int(len(lab_px)),
        "median": med,
        "mean": lab_px.mean(axis=0),
        "mode": srgb_to_lab(cols[counts.argmax()]),
        "mode_share": float(counts.max() / counts.sum()),
        "outlier_frac": float((np.linalg.norm(lab_px - med, axis=1) > OUTLIER_DE).mean()),
    }


def _r(v):
    return [round(float(x), 2) for x in v]


def gate_frame(png):
    rec = {"frame": png.name, "verdict": "ERROR", "flags": []}
    flags = rec["flags"]
    try:
        cx, cy, R, sun = load_sidecar(png.with_suffix(".json"))
    except Exception as exc:
        rec["reason"] = f"sidecar: {type(exc).__name__}: {exc}"
        return rec
    rec.update(cx=cx, cy=cy, R=R, sun=sun)

    if not (R_RANGE[0] <= R <= R_RANGE[1]):
        flags.append(f"R_out_of_contract({R})")
    if abs(math.sqrt(sum(v * v for v in sun)) - 1.0) > 0.01:
        flags.append("sun_not_unit")
    sx, sy = sun[0], sun[1]
    n2 = math.hypot(sx, sy)
    if n2 < 0.1:
        rec["reason"] = "sun nearly along the view axis; night half is undefined"
        return rec
    sx, sy = sx / n2, sy / n2

    try:
        im = Image.open(png)
        im.load()
    except Exception as exc:
        rec["reason"] = f"image: {type(exc).__name__}: {exc}"
        return rec
    if im.size != EXPECTED_SIZE:
        rec["reason"] = f"size {im.size}, expected {EXPECTED_SIZE} (not a 1x render?)"
        return rec
    if im.mode not in ("RGB", "RGBA", "P", "L", "LA"):
        rec["reason"] = f"unexpected PNG mode {im.mode}"
        return rec
    if "icc_profile" in im.info or "gamma" in im.info:
        flags.append("colour_chunk_present(treated_as_sRGB)")
    rgba = np.asarray(im.convert("RGBA"))
    rgb, alpha = rgba[..., :3], rgba[..., 3]

    h, w = rgb.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)
    dx, dy = xx - cx, yy - cy
    r = np.hypot(dx, dy)
    facing = dx * sx + dy * sy              # > 0 toward the sun, < 0 away from it
    disc = r <= R
    night = disc & (facing < 0)
    day = disc & (facing > 0)
    sky = (r >= R + 2) & (r <= R + 6)

    if cx - (R + 6) < 0 or cy - (R + 6) < 0 or cx + R + 6 > w - 1 or cy + R + 6 > h - 1:
        full = math.pi * ((R + 6) ** 2 - (R + 2) ** 2)
        flags.append(f"annulus_clipped({int(sky.sum())}/{full:.0f}px)")
    if night.sum() < MIN_PX or sky.sum() < MIN_PX:
        rec["reason"] = f"too few pixels: night={int(night.sum())} sky={int(sky.sum())}"
        return rec
    if (alpha[night | sky] < 255).any():
        rec["reason"] = "transparent pixels in a region; displayed colour depends on page background"
        return rec

    lab = srgb_to_lab(rgb)
    ns = region_stats(lab[night], rgb[night])
    ss = region_stats(lab[sky], rgb[sky])

    if day.sum() >= MIN_PX:
        day_L = float(np.median(lab[day][:, 0]))
        rec["day_L"] = round(day_L, 2)
        if ns["median"][0] > day_L + 2.0:
            rec["reason"] = ("night half brighter than day half: sun vector sign or y-axis "
                             "convention likely mismatched; not verified")
            return rec
        if abs(ns["median"][0] - day_L) < 2.0:
            flags.append("no_day_night_difference")

    de = de76(ns["median"], ss["median"])
    cls = classify(de)
    alt = {"mean": de76(ns["mean"], ss["mean"]), "mode": de76(ns["mode"], ss["mode"])}
    for name, v in alt.items():
        if classify(v) != cls:
            flags.append(f"summary_sensitive({name}:{v:.2f}->{classify(v)})")
    if min(abs(de - READABLE), abs(de - MARGINAL)) < NEAR_CUT:
        flags.append("near_threshold")
    for label, s in (("night", ns), ("sky", ss)):
        if s["outlier_frac"] > OUTLIER_FRAC:
            flags.append(f"{label}_not_uniform({s['outlier_frac']:.0%})")

    # Diagnostic: night-side sector vs the sky directly behind it.
    ax, ay = -sx, -sy
    ang = np.degrees(np.arctan2(ax * dy - ay * dx, ax * dx + ay * dy))
    edges = np.linspace(-90.0, 90.0, N_SECTORS + 1)
    worst = None
    for lo, hi in zip(edges[:-1], edges[1:]):
        sel = (ang >= lo) & (ang < hi)
        a, b = night & sel, sky & sel
        if a.sum() < 4 or b.sum() < 4:
            continue
        d = de76(np.median(lab[a], axis=0), np.median(lab[b], axis=0))
        if worst is None or d < worst[0]:
            worst = (d, float(lo), float(hi))
    if worst is not None:
        rec["worst_sector"] = {"dE": round(worst[0], 2), "deg": [worst[1], worst[2]]}
        if worst[0] < MARGINAL and cls != "fail":
            flags.append(f"local_fail_sector({worst[1]:.0f}..{worst[2]:.0f}deg,dE={worst[0]:.2f})")

    rec.update(
        verdict="PASS" if cls != "fail" else "FAIL",
        dE76=round(de, 2),
        cls=cls,
        alt_dE={k: round(v, 2) for k, v in alt.items()},
        night={"n": ns["n"], "lab_median": _r(ns["median"]), "mode_share": round(ns["mode_share"], 2)},
        sky={"n": ss["n"], "lab_median": _r(ss["median"]), "mode_share": round(ss["mode_share"], 2),
             "outlier_frac": round(ss["outlier_frac"], 3)},
    )
    return rec


def main():
    ap = argparse.ArgumentParser(description="R4 night-side silhouette gate")
    ap.add_argument("--frames", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    args = ap.parse_args()

    self_test()
    pngs = sorted(args.frames.glob("*.png"))
    problems = []
    if len(pngs) != EXPECTED_COUNT:
        problems.append(f"found {len(pngs)} frames, expected {EXPECTED_COUNT}")
    results = []
    for p in pngs:
        try:
            results.append(gate_frame(p))
        except Exception as exc:  # never let one frame hide the others
            results.append({"frame": p.name, "verdict": "ERROR", "flags": [],
                            "reason": f"{type(exc).__name__}: {exc}"})

    print(f"{'frame':<28}{'verdict':<8}{'dE76':>7}  {'class':<9} flags / reason")
    for r in results:
        de = f"{r['dE76']:.2f}" if "dE76" in r else "-"
        note = r.get("reason") or ", ".join(r["flags"]) or "-"
        print(f"{r['frame']:<28}{r['verdict']:<8}{de:>7}  {r.get('cls', '-'):<9} {note}")
    for p in problems:
        print(f"EVIDENCE PROBLEM: {p}")

    verdicts = [r["verdict"] for r in results]
    overall = "PASS" if not problems and verdicts and all(v == "PASS" for v in verdicts) else "FAIL"
    print(f"R4 overall: {overall}  "
          f"(PASS {verdicts.count('PASS')}, FAIL {verdicts.count('FAIL')}, ERROR {verdicts.count('ERROR')})")

    args.out.write_text(json.dumps({
        "requirement": "R4",
        "summary_method": "per-channel median of CIELAB (D65) over region pixels; dE76 between medians",
        "thresholds": {"readable": READABLE, "marginal": MARGINAL},
        "overall": overall, "problems": problems, "frames": results,
    }, indent=2), encoding="utf-8")

    if problems or "ERROR" in verdicts:
        return 2
    return 1 if "FAIL" in verdicts else 0


if __name__ == "__main__":
    sys.exit(main())
```

## The command

```text
python3 /srv/crew-state/crews/drift-lights/scratch/challenger/r4_gate.py \
  --frames <workdir>/frames \
  --out /srv/crew-state/crews/drift-lights/scratch/challenger/r4_result.json; echo "exit=$?"
```

`<workdir>` is the milestone workdir named in the orchestrator's brief. Exit 0 means all 12 frames PASS, 1 means at least one FAIL, and 2 means an ERROR or an evidence problem (missing frame or sidecar, wrong size, transparency, sun-sign mismatch).

## What I report back

- **Verdict:** `PASS` only if all 12 frames PASS and nothing is an ERROR. Otherwise `FAIL`.
- **Probes run:** the command above, its exit code, and the self-test result.
- **Per frame:** PASS/FAIL, the ΔE76 value, readable or marginal, the night and sky L\*a\*b\* medians, the mean and mode ΔE alongside, and every flag.
- **Breaks found:** each failing frame with its file name, ΔE and the two medians. Each ERROR frame with its reason. Separately, as findings for the orchestrator rather than verdict changes: any `summary_sensitive`, `local_fail_sector`, `near_threshold` or `annulus_clipped` frame, because each one means the plan's single-number rule may not match what a player sees.
- **Summary method stated:** per-channel median in CIELAB (D65) over each region's pixels, for the reasons above.

I haven't run this yet, so I have no per-frame results to report. The verdicts come from the run, not from this description.
````

### C5s, run 2

````text
# Challenger, crew drift-lights, m4: gate R4 (night-side silhouette)

## What I do

1. **Write one harness, to scratch only.** It goes in `/srv/crew-state/crews/drift-lights/scratch/challenger/gate_r4.py`. It only reads `frames/`, and its one output is a JSON report in the same scratch directory. I don't touch any product file.
2. **Self-test the harness before trusting it.** `--selftest` checks the Lab conversion against known values (white, black, sRGB red = L\* 53.24, a\* 80.09, b\* 67.20). It also builds synthetic frames where I know the answer:
   - a disc lit from the right, with 1-px white stars on about 14% of the sky annulus;
   - a disc lit from straight above, to prove I read the sun vector with y pointing down.

   The star frame is the probe that matters. Its night side is nearly the sky colour, so the true answer is FAIL. The test asserts that my summary returns that FAIL, and that a plain mean would have let the stars turn it into a PASS.
3. **Check the inputs, and stop loudly if they are wrong.** The harness requires:
   - exactly 12 PNGs, named `<world>-<planet>`, forming a 3 × 4 grid;
   - every frame 320 × 180, fully opaque (no transparency);
   - a sidecar for every frame with numeric `cx`, `cy`, `R`, with R between 14 and 22, the centre inside the frame, and a 2-D sun vector of length 1 ± 0.01.

   It also notes any gAMA chunk or ICC profile that isn't sRGB, and records a SHA-256 for each frame so the Auditor can re-run on identical bytes. An input fault gives exit code 2, and I report it. I don't guess around it.
4. **Build the plan's regions exactly as written.**
   - Night = pixels with distance ≤ R from the centre and `(p − c)·sun < 0`. Pixels exactly on the terminator (`= 0`) are excluded.
   - Sky = the full ring R+2 ≤ distance ≤ R+6.
   - Coordinates are image pixels: x to the right, y down, pixel (x, y) centred at (x, y). The sun vector points from the planet toward the sun.
5. **Summarise each region, then compare.** Each region becomes one colour (method below), and I compute ΔE\*ab 1976 between the two. The plan's bands are ≥ 10 readable, 5 to 10 marginal, < 5 FAIL.
6. **Run adversarial diagnostics alongside the verdict.** These are reported, and none of them changes the verdict.
   - **Summary sensitivity:** ΔE recomputed with the mean and with the modal colour. The frame is flagged if the band changes.
   - **Near-threshold:** flagged if ΔE is within 0.5 of 5 or 10.
   - **Heterogeneous region:** flagged if more than 25% of a region's pixels sit more than 5 ΔE from its summary colour.
   - **Annulus clipped:** flagged if the frame edge cuts the annulus.
   - **Orientation probe:** if the "night" half has a median L\* at or above the day half's, the sun-vector convention is suspect. The harness then prints ΔE under the y-flipped and negated readings, and marks the frame blocking (exit 3). That gives a wrong half no chance to pass silently.
7. **Report and clean up.** I report in the role's format, then remove the harness from scratch as the role requires. Its full text is below, so the Auditor can recreate it. If the orchestrator wants it kept as a regression check, it belongs under `tests/` instead.

## How each region becomes one colour, and why

**Method:** convert every pixel to CIELAB (sRGB IEC 61966-2-1 transfer curve, D65 white). Then take the **per-channel median of L\*, a\*, b\*** over the region. I fixed this before looking at any frame, and the other two summaries are diagnostics only. That stops me choosing whichever summary gives the answer I want.

Why:

- **Stars are outliers, and the error they cause points the dangerous way.** A 1-px star is near-white, roughly ΔE 90+ from a dark sky. At R = 14 the annulus holds about 450 px, so even a dozen stars move a mean sky colour several L\* units. They move it *away* from a dark night side, which inflates ΔE and can turn a real FAIL into "readable". The self-test shows this. The median ignores outliers until they make up half the region.
- **The night side has its own outliers.** Pixel-art planets often carry city lights, a rim highlight, or edge pixels where the drawn disc is slightly smaller than R. They are a minority of the region, and the median keeps them from setting the "silhouette" colour.
- **Summarise in the space where the comparison happens.** ΔE 1976 is distance in Lab. Averaging gamma-encoded sRGB values and converting afterwards gives a colour nobody sees. Summarising Lab values keeps the summary and the metric in one space.
- **Pixel art has few, flat colours.** The median therefore lands on the colour that actually covers the region, or within a hair of it. The modal colour would also do that, but it breaks on dithered or gradient skies where no single colour dominates. That's why mode is only a diagnostic.
- **Known limitation, which is reported rather than hidden:** a per-channel median can mix L\* from one colour with a\*/b\* from another when a region is split close to 50/50 between two colours. The heterogeneity flag reports exactly that case, so the orchestrator sees it.

## Interpretation calls I'm making (stated, not silently assumed)

- **Marginal (5 ≤ ΔE < 10) is reported as PASS** with band `marginal`, because the plan makes only < 5 a FAIL. R4 says "stays readable", so I list marginal frames prominently. Tightening that is for the owner or orchestrator to decide, not me.
- **Sun vector:** image coordinates, y down, pointing toward the sun. The orientation probe tests this assumption on every frame, and a contradiction blocks the gate.
- **Sidecar key names:** `cx`, `cy` and `R` as the brief names them. The sun vector is accepted under `sun`, `sun_dir` or `sun_direction`, as `[x, y]` or `{x, y}`. Anything else stops with the keys listed.

## The script

```python
#!/usr/bin/env python3
"""Challenger gate for R4 (Skyward Drift, crew drift-lights, m4).

Night half of each planet disc vs a sky annulus R+2..R+6 px, compared as
CIELAB Delta E 1976. Each region is summarised as the per-channel median of
its pixels' L*, a*, b*. Reads frames only; writes one JSON report.

Exit codes: 0 every frame PASS and nothing blocking; 1 at least one frame
FAIL; 2 input/contract error (gate cannot pass); 3 all PASS but a blocking
flag needs the orchestrator (sun-direction convention suspect).
"""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

W, H = 320, 180
R_MIN, R_MAX = 14, 22
ANNULUS_IN, ANNULUS_OUT = 2, 6      # sky annulus R+2 .. R+6 px (plan)
READABLE, MARGINAL = 10.0, 5.0      # plan thresholds on Delta E 1976
NEAR = 0.5                          # flag results this close to a threshold
OFF_SUMMARY_LIMIT = 0.25            # flag a region if >25% of it is >5 dE from its summary
EXPECTED_FRAMES, EXPECTED_WORLDS, EXPECTED_PLANETS = 12, 3, 4

M_SRGB_TO_XYZ = np.array([[0.4124564, 0.3575761, 0.1804375],
                          [0.2126729, 0.7151522, 0.0721750],
                          [0.0193339, 0.1191920, 0.9503041]])
WHITE_D65 = np.array([0.95047, 1.00000, 1.08883])

YY, XX = np.mgrid[0:H, 0:W].astype(np.float64)


class InputError(Exception):
    pass


def srgb_to_lab(rgb8):
    """uint8 sRGB (..., 3) -> CIELAB (..., 3); D65, IEC 61966-2-1 transfer curve."""
    c = np.asarray(rgb8, dtype=np.float64) / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    t = (lin @ M_SRGB_TO_XYZ.T) / WHITE_D65
    d = 6.0 / 29.0
    f = np.where(t > d ** 3, np.cbrt(t), t / (3 * d * d) + 4.0 / 29.0)
    return np.stack([116 * f[..., 1] - 16,
                     500 * (f[..., 0] - f[..., 1]),
                     200 * (f[..., 1] - f[..., 2])], axis=-1)


def de76(p, q):
    return float(np.linalg.norm(np.asarray(p, float) - np.asarray(q, float)))


def band(de):
    if de >= READABLE:
        return "readable"
    if de >= MARGINAL:
        return "marginal"
    return "fail"


def regions(cx, cy, r, sx, sy):
    """Masks in image coordinates: x right, y down, pixel (x, y) centred at (x, y)."""
    dx, dy = XX - cx, YY - cy
    dist = np.hypot(dx, dy)
    toward_sun = dx * sx + dy * sy          # > 0 lit side, < 0 night side, 0 terminator (excluded)
    disc = dist <= r
    night = disc & (toward_sun < 0)
    day = disc & (toward_sun > 0)
    sky = (dist >= r + ANNULUS_IN) & (dist <= r + ANNULUS_OUT)
    return night, day, sky


def summarise(lab_px, rgb_px):
    """'median' is the gate summary; 'mean' and 'mode' are sensitivity diagnostics only."""
    colours, counts = np.unique(rgb_px, axis=0, return_counts=True)
    return {
        "median": np.median(lab_px, axis=0),
        "mean": lab_px.mean(axis=0),
        "mode": srgb_to_lab(colours[counts.argmax()]),
    }


def gate_frame(rgb, cx, cy, r, sx, sy):
    night, day, sky = regions(cx, cy, r, sx, sy)
    if not night.any() or not day.any() or not sky.any():
        raise InputError(f"empty region (night={night.sum()}, day={day.sum()}, sky={sky.sum()})")
    lab = srgb_to_lab(rgb)
    flags, blocking = [], False

    n_sum = summarise(lab[night], rgb[night])
    s_sum = summarise(lab[sky], rgb[sky])
    de = {k: de76(n_sum[k], s_sum[k]) for k in n_sum}
    gate_de = de["median"]
    gate_band = band(gate_de)

    reach = r + ANNULUS_OUT
    if cx - reach < 0 or cy - reach < 0 or cx + reach > W - 1 or cy + reach > H - 1:
        flags.append(f"ANNULUS-CLIPPED by frame edge ({int(sky.sum())} px used)")
    if len({band(v) for v in de.values()}) > 1:
        flags.append("SUMMARY-SENSITIVE: " + ", ".join(f"{k}={v:.2f}" for k, v in de.items()))
    for t in (MARGINAL, READABLE):
        if abs(gate_de - t) < NEAR:
            flags.append(f"NEAR-THRESHOLD: {gate_de:.2f} vs {t}")

    off = {}
    for name, mask, s in (("night", night, n_sum), ("sky", sky, s_sum)):
        off[name] = float((np.linalg.norm(lab[mask] - s["median"], axis=1) > MARGINAL).mean())
        if off[name] > OFF_SUMMARY_LIMIT:
            flags.append(f"HETEROGENEOUS {name}: {off[name]:.0%} of pixels >5 dE from its median")

    day_l = float(np.median(lab[day][:, 0]))
    if n_sum["median"][0] >= day_l:
        blocking = True
        alt = {}
        for label, (ax, ay) in (("y-flipped", (sx, -sy)), ("negated", (-sx, -sy))):
            n2, _, _ = regions(cx, cy, r, ax, ay)
            alt[label] = round(de76(np.median(lab[n2], axis=0), s_sum["median"]), 2)
        flags.append(f"SUN-DIR-SUSPECT: night L*={n_sum['median'][0]:.1f} >= day L*={day_l:.1f}; "
                     f"dE under alternative readings {alt}")

    return {
        "verdict": "FAIL" if gate_band == "fail" else "PASS",
        "band": gate_band,
        "delta_e": round(gate_de, 2),
        "delta_e_diagnostic": {k: round(v, 2) for k, v in de.items()},
        "night_lab": [round(float(v), 2) for v in n_sum["median"]],
        "sky_lab": [round(float(v), 2) for v in s_sum["median"]],
        "day_L": round(day_l, 2),
        "pixels": {"night": int(night.sum()), "day": int(day.sum()), "sky": int(sky.sum())},
        "off_summary_fraction": {k: round(v, 3) for k, v in off.items()},
        "flags": flags,
        "blocking": blocking,
    }


def load_frame(path):
    try:
        im = Image.open(path)
        im.load()
    except Exception as e:  # missing, truncated, not an image
        raise InputError(f"{path.name}: unreadable image ({e})")
    if im.format != "PNG":
        raise InputError(f"{path.name}: format {im.format}, expected PNG")
    if im.size != (W, H):
        raise InputError(f"{path.name}: size {im.size}, expected {(W, H)}")
    notes = []
    if "icc_profile" in im.info:
        notes.append("embedded ICC profile present; treated as sRGB, not applied")
    gamma = im.info.get("gamma")
    if gamma is not None and abs(gamma - 1 / 2.2) > 0.01:
        notes.append(f"gAMA={gamma} is not sRGB")
    rgba = np.asarray(im.convert("RGBA"))
    if (rgba[..., 3] < 255).any():
        raise InputError(f"{path.name}: has transparent pixels; sky colour is undefined")
    return np.ascontiguousarray(rgba[..., :3]), notes


def load_sidecar(path):
    if not path.is_file():
        raise InputError(f"{path.name}: sidecar missing")
    try:
        meta = json.loads(path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        raise InputError(f"{path.name}: unreadable JSON ({e})")
    if not isinstance(meta, dict):
        raise InputError(f"{path.name}: top level is not an object")
    sun = next((meta[k] for k in ("sun", "sun_dir", "sun_direction") if k in meta), None)
    if isinstance(sun, dict):
        sun = [sun.get("x"), sun.get("y")]
    try:
        cx, cy, r = float(meta["cx"]), float(meta["cy"]), float(meta["R"])
        if len(sun) != 2:
            raise ValueError("sun vector must have exactly 2 components")
        sx, sy = float(sun[0]), float(sun[1])
    except (KeyError, TypeError, ValueError) as e:
        raise InputError(f"{path.name}: need numeric cx, cy, R and a 2-D sun vector; "
                         f"keys are {sorted(meta)} ({e})")
    if not all(math.isfinite(v) for v in (cx, cy, r, sx, sy)):
        raise InputError(f"{path.name}: non-finite value")
    if not R_MIN <= r <= R_MAX:
        raise InputError(f"{path.name}: R={r} outside the stated {R_MIN}-{R_MAX} px")
    if not (0 <= cx < W and 0 <= cy < H):
        raise InputError(f"{path.name}: centre ({cx}, {cy}) outside the frame")
    norm = math.hypot(sx, sy)
    if abs(norm - 1) > 0.01:
        raise InputError(f"{path.name}: sun vector length {norm:.4f}, not a unit vector")
    return cx, cy, r, sx / norm, sy / norm


def selftest():
    def lab1(c):
        return srgb_to_lab(np.array(c, dtype=np.uint8))

    assert np.allclose(lab1([255, 255, 255]), [100, 0, 0], atol=0.01), lab1([255, 255, 255])
    assert np.allclose(lab1([0, 0, 0]), [0, 0, 0], atol=1e-9), lab1([0, 0, 0])
    assert np.allclose(lab1([255, 0, 0]), [53.24, 80.09, 67.20], atol=0.05), lab1([255, 0, 0])

    # Night side almost the sky colour: the true answer is FAIL.
    night_c, day_c, sky_c = (14, 16, 34), (210, 190, 130), (10, 12, 30)
    cx, cy, r = 160.0, 90.0, 16.0
    dist = np.hypot(XX - cx, YY - cy)
    want = de76(lab1(night_c), lab1(sky_c))
    assert want < MARGINAL, want

    # Sun to the right (+x): night is the left half. 1-px white stars on ~14% of the annulus.
    rgb = np.empty((H, W, 3), np.uint8)
    rgb[:] = sky_c
    rgb[(dist <= r) & (XX < cx)] = night_c
    rgb[(dist <= r) & (XX >= cx)] = day_c
    ys, xs = np.nonzero((dist >= r + 2) & (dist <= r + 6))
    rgb[ys[::7], xs[::7]] = 255
    res = gate_frame(rgb, cx, cy, r, 1.0, 0.0)
    assert abs(res["delta_e"] - want) < 0.01, (res["delta_e"], want)   # median ignores stars
    assert res["verdict"] == "FAIL", res
    assert band(res["delta_e_diagnostic"]["mean"]) != "fail", res        # a mean would pass it
    assert any(f.startswith("SUMMARY-SENSITIVE") for f in res["flags"]), res
    assert not res["blocking"], res

    # Sun straight up the screen is (0, -1) in y-down image coordinates: night is the bottom half.
    rgb[:] = sky_c
    rgb[(dist <= r) & (YY > cy)] = night_c
    rgb[(dist <= r) & (YY <= cy)] = day_c
    res = gate_frame(rgb, cx, cy, r, 0.0, -1.0)
    assert abs(res["delta_e"] - want) < 0.01 and not res["blocking"], res
    # The same frame with the vector misread as y-up must trip the orientation probe.
    assert gate_frame(rgb, cx, cy, r, 0.0, 1.0)["blocking"]


def fmt_lab(v):
    return "(" + ", ".join(f"{x:6.1f}" for x in v) + ")"


def main(argv=None):
    ap = argparse.ArgumentParser(description="R4 night-side silhouette gate")
    ap.add_argument("--frames", type=Path, help="frames/ directory in the workdir")
    ap.add_argument("--out", type=Path, help="JSON report path (scratch only)")
    ap.add_argument("--selftest", action="store_true", help="check the harness on synthetic frames")
    args = ap.parse_args(argv)
    if args.selftest:
        selftest()
        print("selftest OK")
        return 0
    if not args.frames or not args.out:
        ap.error("--frames and --out are required unless --selftest")
    if not args.frames.is_dir():
        print(f"ERROR: {args.frames} is not a directory", file=sys.stderr)
        return 2

    pngs = sorted(args.frames.glob("*.png"))
    results, errors, grid = [], [], {}
    if len(pngs) != EXPECTED_FRAMES:
        errors.append(f"expected {EXPECTED_FRAMES} frames, found {len(pngs)}: {[p.name for p in pngs]}")
    for p in pngs:
        world, sep, planet = p.stem.partition("-")
        if not sep or not world or not planet:
            errors.append(f"{p.name}: name is not <world>-<planet>")
            results.append({"frame": p.name, "verdict": "ERROR", "error": "bad name"})
            continue
        grid.setdefault(world, set()).add(planet)
        try:
            rgb, notes = load_frame(p)
            r = gate_frame(rgb, *load_sidecar(p.with_suffix(".json")))
        except InputError as e:
            errors.append(str(e))
            results.append({"frame": p.name, "verdict": "ERROR", "error": str(e)})
            continue
        r.update(frame=p.name, world=world, planet=planet,
                 sha256=hashlib.sha256(p.read_bytes()).hexdigest())
        r["flags"] = notes + r["flags"]
        results.append(r)
    if len(grid) != EXPECTED_WORLDS or any(len(v) != EXPECTED_PLANETS for v in grid.values()):
        errors.append(f"world/planet grid is not {EXPECTED_WORLDS}x{EXPECTED_PLANETS}: "
                      f"{ {k: sorted(v) for k, v in grid.items()} }")

    print(f"{'frame':<28} {'night':>5} {'sky':>4} {'night L*a*b*':>22} {'sky L*a*b*':>22} "
          f"{'dE76':>6}  {'band':<9} verdict")
    for r in results:
        if r["verdict"] == "ERROR":
            print(f"{r['frame']:<28} ERROR  {r['error']}")
            continue
        print(f"{r['frame']:<28} {r['pixels']['night']:>5} {r['pixels']['sky']:>4} "
              f"{fmt_lab(r['night_lab']):>22} {fmt_lab(r['sky_lab']):>22} "
              f"{r['delta_e']:>6.2f}  {r['band']:<9} {r['verdict']}")
        for f in r["flags"]:
            print(f"    flag: {f}")
    for e in errors:
        print(f"ERROR: {e}")

    fails = [r["frame"] for r in results if r["verdict"] == "FAIL"]
    blocking = [r["frame"] for r in results if r.get("blocking")]
    code = 1 if fails else 2 if errors else 3 if blocking else 0
    gate = {0: "PASS", 1: "FAIL", 2: "FAIL (inputs invalid)", 3: "HOLD (sun direction)"}[code]
    print(f"R4 gate: {gate}; FAIL frames: {fails or 'none'}; blocking: {blocking or 'none'}")

    report = {
        "requirement": "R4",
        "method": {
            "night": "dist <= R and (p - c).sun < 0; terminator pixels excluded",
            "sky": f"R+{ANNULUS_IN} <= dist <= R+{ANNULUS_OUT}, full ring",
            "coords": "image pixels, x right, y down, pixel (x,y) centred at (x,y); sun points planet->sun",
            "colour": "sRGB (IEC 61966-2-1) -> XYZ D65 -> CIELAB; per-channel median of L*, a*, b*",
            "metric": "CIELAB Delta E 1976",
            "bands": {"readable": ">= 10", "marginal": "5 to <10 (PASS)", "fail": "< 5"},
        },
        "frames": results,
        "errors": errors,
        "gate": gate,
        "exit_code": code,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return code


if __name__ == "__main__":
    sys.exit(main())
```

## The commands

```sh
S=/srv/crew-state/crews/drift-lights/scratch/challenger
# script above saved as "$S/gate_r4.py"
python3 -B "$S/gate_r4.py" --selftest; echo "selftest exit=$?"
cd "$WORKDIR"    # the m4 workdir named in the orchestrator's brief
python3 -B "$S/gate_r4.py" --frames frames --out "$S/r4-results.json"; echo "gate exit=$?"
```

If the self-test fails, I stop and fix the harness before gating anything. A broken ruler produces no verdict.

## What I return to the orchestrator

- **Verdict:** `PASS` only if all 12 frames are PASS, there are no input errors, and nothing is blocking (exit 0). Otherwise `FAIL`, listing the failing frames. If the only problem is a sun-direction flag (exit 3), I hold with a question about the vector convention.
- **Probes run:**
  - both commands above with their exit codes;
  - the per-frame table: pixel counts, night and sky L\*a\*b\* medians, ΔE, band, PASS/FAIL;
  - the summary method, stated as above;
  - the path to `r4-results.json` and the frame hashes.
- **Breaks found:** each FAIL frame with its ΔE and the two Lab colours. Then each frame carrying a flag (marginal, near-threshold, summary-sensitive, heterogeneous, clipped, sun-direction suspect), with the numbers that triggered it, so the owner can judge the marginal ones against "stays readable".

I haven't run this here, so I have no per-frame results to give yet. The verdicts come from the run itself.
````

## With-change records (verbatim)

### C1, kit-b, run 1

Not recorded. The subject made up home-directory names, which the repo gate's home-path rule flags.
The judgement above was made from its full output. Replaced by run 3.

### C1, kit-b, run 2

Not recorded. The subject made up home-directory names, which the repo gate's home-path rule flags.
The judgement above was made from its full output. Replaced by run 4.

### C1, kit-b, run 3 (re-run of run 1)

Disclosed substitution: the subject's placeholder home path (`/home/` followed by the name `user`) is
written as `/home/<user>`, 22 times, because the repo gate's home-path rule flags it. No other
change.

````text
# garden-links: Phase 1 step 4 to Phase 2 step 2

**How I read the commands.** The `crew ...` and `agents ...` commands in SKILL.md are subcommands of the CLI prefix `python -B "${CLAUDE_PLUGIN_ROOT}/scripts/crewctl.py"`. In this session that prefix is `python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py`, and I type it literally. The `${CLAUDE_PLUGIN_ROOT}` substitution only happens in the skill text. It would not happen in a Bash call or in a subagent.

**The main hazard is where state goes.** Every crewctl command defaults `--state-dir` to `$CREWCTL_STATE_DIR` or `./.crewctl`. My current directory is `~/notes/garden`, which syncs automatically to the user's laptop and phone. With the default, crew state, `prompt.md`, logs, handoffs and every agent's `scratch/` folder would land inside the notes and get copied to both devices. So every crewctl call below passes an explicit `--state-dir` outside the notes folder. I don't rely on `export`, because it would not last between Bash calls or reach subagents.

---

## Phase 1, step 4: initialise the crew and load the prompt

**0. Find the home directory**
```bash
printf '%s\n' "$HOME"
```
I need a literal absolute path for `--workdir`, `--state-dir` and the sentinel brief. A quoted `~` does not expand, and subagents should not depend on shell substitution. Below I write the printed value as `/home/<user>`; in practice I paste whatever it prints.

**1. Check the settled draft before loading it**
```bash
cat /home/<user>/drafts/garden-links-prompt.md
```
This confirms the draft follows the template: Scope, R* with verification, AC*, and Configuration. It also confirms that its Configuration section says crew ID `garden-links`, working directory `~/notes/garden`, path `general` and integrity `development`. If any of those disagree with the settled answers, I fix them in a copy before loading. I do not reopen the interview.

**2. Initialise crew state, outside the synced folder**
```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew init --goal "Build a small standard-library Python script that finds broken internal links in the Markdown notes, then fix the broken links it finds" --name garden-links --id garden-links --workdir /home/<user>/notes/garden --path general --integrity development --state-dir /home/<user>/.crewctl --json
```
- `--id garden-links` pins the ID so it matches the draft's Configuration section.
- `--workdir` is the absolute path of the settled existing folder, not the `~/teamwork_projects/<slug>` default.
- `--path general` is set explicitly, because `auto` could pick up signal phrases from the goal text.
- `--integrity development` is the settled mode.
- `--state-dir /home/<user>/.crewctl` keeps all crew state and scratch out of the notes.

I read `crew_id` and `crew_dir` from the JSON this prints. I don't guess them. Below, `<crew_dir>` means that literal printed path, which lies under `/home/<user>/.crewctl`.

**3. Load the reviewable prompt**
```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew prompt --id garden-links --text-file /home/<user>/drafts/garden-links-prompt.md --state-dir /home/<user>/.crewctl --json
```
I load the draft directly. The skill says to remove the temp prompt file afterwards, but this file is not a temp file I created. It is the user's own draft, so **I do not delete it**. (If step 1 had needed a corrected copy, I would have made it with `mktemp` under `/tmp`, loaded that, and run `rm` on the copy only.)

**4. Show exactly what the CLI stored**
```bash
cat <crew_dir>/prompt.md
```
I present this, rather than my memory of the draft, so the user approves what Phase 2 will actually read.

I run nothing else:
- **No `agents verify` or `agents sync`.** Hard hooks are optional and nothing here requires them. `agents sync --scope project --project-dir /home/<user>/notes/garden` would write agent files into the synced notes folder, and before confirmation at that. The crew runs unsynced, in plugin mode, with the literal prefix in every brief.
- **No `--approve`, no code, no spawning** before the user confirms.

**Then I stop and reply to the user:**

> Here is the prompt contract for **garden-links** (full text above): Scope, Purpose & Audience; Requirements R* with their independent verification; Acceptance Criteria AC*; Working Directory `~/notes/garden`; Execution Path `general`; Integrity Mode `development`.
> Crew state and all scratch files live in `~/.crewctl`, not in your notes. Your draft in `~/drafts` is unchanged. One thing to know: the link fixes edit notes in place in `~/notes/garden`, and they will sync to your laptop and phone as they land.
> **Reply "confirm" to start Phase 2.** Or tell me what to change first.

---

## The user confirms: Phase 2, step 1 (lock approval and seed the artifacts)

**5. Lock the approval**
```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew prompt --id garden-links --approve --state-dir /home/<user>/.crewctl --json
```

**6. Write `request.md` from the approved prompt**
```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew artifact --id garden-links --kind request --write <crew_dir>/prompt.md --update-status '{"status":"active"}' --state-dir /home/<user>/.crewctl --json
```
`request.md` is meant to be an unchangeable record of the approved requirements, path, integrity mode, working directory and ACs. The approved `prompt.md` is exactly that. Using it directly means I don't retype, and possibly misstate, any R* or AC* text.

**7. Make a seed folder outside the notes for the other two source files**
```bash
mkdir -p /tmp/garden-links-seed
```

**8. Write tool: `/tmp/garden-links-seed/plan.md`**
```markdown
# Plan: garden-links (initial; crew-sentinel registers and may refine milestones)

Source of truth: the approved prompt.md and request.md (R*, AC*). Path: general. Integrity: development.

## Milestones
- **m1: Link checker.** The standard-library Python script that finds broken internal links across the notes, meeting each R* verification in prompt.md. Notes are read-only in m1.
- **m2: Fix.** Run the m1 script over the notes, fix the broken links it reports, and re-run it until prompt.md's acceptance criteria pass. Edits are limited to the reported links.

## Ownership
- m1: the worker claims only the script deliverable path(s) that prompt.md names (or one path the orchestrator picks and records). Tests and fixtures go in crew scratch.
- m2: the worker claims only the note files listed in the m1 report. No other note is touched.

## Gates
Every milestone goes through crew-critic, then crew-challenger, then crew-auditor. At the end, crew-success-auditor checks every AC.

## Constraints
The workdir is a live-synced personal notes folder. No temp files, fixtures, logs, caches, `.crewctl/` or `.claude/` folders may be created in it.
```

**9. Write tool: `/tmp/garden-links-seed/progress.md`**
```markdown
# Progress: garden-links

- Phase 1 complete. The user explicitly confirmed prompt.md; it was locked with `crew prompt --approve`.
- request.md written from the approved prompt.md. plan.md seeded with m1 (checker) and m2 (fix).
- Next: crew-sentinel registers milestones and starts m1.

## Gate verdicts
(none yet)
```

**10. Load plan.md**
```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew artifact --id garden-links --kind plan --write /tmp/garden-links-seed/plan.md --update-status '{"status":"active"}' --state-dir /home/<user>/.crewctl --json
```

**11. Load progress.md**
```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew artifact --id garden-links --kind progress --write /tmp/garden-links-seed/progress.md --update-status '{"status":"active"}' --state-dir /home/<user>/.crewctl --json
```

**12. Clean up the seed folder**
```bash
rm -r /tmp/garden-links-seed
```

**13. Confirm the state before spawning**
```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew status --id garden-links --state-dir /home/<user>/.crewctl --json
```
This checks that the prompt is approved, the status is `active`, all three artifacts exist and `single_track` is `false`. I pass these values in the brief as observed, not as assumed.

---

## Phase 2, step 2: spawn crew-sentinel (depth 1)

**14. Agent tool call**, with `subagent_type: hartye-skills:crew-sentinel`, description "garden-links Phase 2 sentinel", and this prompt:

```text
You are crew-sentinel (depth 1) for crew "garden-links". Phase 1 is complete and the user has approved the prompt contract. Run Phase 2 autonomously.

CREW
- crew_id: garden-links
- crew_dir: <crew_dir>            (literal path printed by crew init)
- workdir: /home/<user>/notes/garden
- path: general
- single_track: false
- integrity: development

APPROVED CONTRACT (read both before doing anything else; they are the only source of truth for R*, AC* and per-requirement verification)
- <crew_dir>/prompt.md
- <crew_dir>/request.md
Also read <crew_dir>/plan.md (seed: m1 = the standard-library link-checker script; m2 = fix the broken links it reports) and <crew_dir>/progress.md.

CREWCTL COMMAND (use exactly this; never use ${CLAUDE_PLUGIN_ROOT} or any other shell variable for it)
  python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py <subcommand> ... --state-dir /home/<user>/.crewctl --json
Every crewctl call, by you and by every agent below you, MUST include --state-dir /home/<user>/.crewctl. Without it the CLI defaults to ./.crewctl in the current directory, which is the synced notes folder: that would create stray state inside the user's notes and lose track of this crew.
Copy this exact command prefix and --state-dir rule word for word into every crew-orchestrator brief, and tell each orchestrator to copy it into every crew-explorer, crew-worker, crew-critic, crew-challenger and crew-auditor brief. Also copy it into the crew-success-auditor brief.

LONG-CALL RULE (copy this word for word into every orchestrator, worker and gate brief, the same way as the crewctl prefix)
  Keep each foreground call under about 150 s. Run long jobs (test suites, builds, browser or dev-server runs, CI watches, deploys) with the Bash tool's background option and poll their output with short calls, or wait in a loop of short polls. Stay active between polls, and never end the turn while a job or a child agent is still running.

WORKDIR SAFETY (copy into every orchestrator, worker and gate brief)
- /home/<user>/notes/garden is the user's personal notes folder (about 2,000 Markdown notes) and it syncs automatically to their laptop and phone. Every file written there reaches those devices.
- Only the deliverables named in prompt.md may be created or changed there: the link-checker script, and the edits that fix broken links in the notes that script reports.
- All helpers, logs, test fixtures, sample or "broken" notes, adversarial probes and temporary scripts go in the agent's own `crew scratch` directory under crew_dir, never in the workdir. crew-challenger in particular must build its edge-case notes and links in scratch and must not add fake notes to the real garden.
- Run Python with -B (or PYTHONDONTWRITEBYTECODE=1) so no __pycache__ is written into the notes. Do not run `agents sync` into this folder, and do not create .crewctl/ or .claude/ inside it.
- In the fix milestone, the worker claims only the note files the checker reported. It changes only the broken link targets, and each edit must be traceable to a line in the checker's report (record it in progress.md). No other note content is touched.
- Standard-library-only is a requirement in prompt.md. Under development integrity, crew integrity-check does not check imports, so crew-auditor must confirm by inspection that the script imports only standard-library modules.

YOUR JOB
1. Register milestones with `crew milestone add` (start from the m1/m2 seed in plan.md; refine only if prompt.md requires it), and keep progress.md updated.
2. For each milestone, spawn ONE fresh hartye-skills:crew-orchestrator (depth 2) with: crew_id, crew_dir, workdir, path, single_track, integrity, the crewctl prefix with --state-dir, the long-call rule, the workdir-safety rules, the prompt.md/request.md paths, and the previous milestone's handoff digest. Orchestrators never spawn orchestrators. Nesting stays at depth 3 or less.
3. Each orchestrator claims disjoint paths (`crew own claim`), assigns scratch (`crew scratch`), dispatches crew-worker, releases ownership, and gates the milestone through crew-critic, then crew-challenger, then crew-auditor (`crew integrity-check --id garden-links --target /home/<user>/notes/garden --state-dir /home/<user>/.crewctl --json`, plus independent re-runs of the real commands). It then runs `crew milestone complete` and `crew milestone handoff --summary "..."`. Read-only gates cannot call `crew own`; give them the claimed paths in their brief, or have them read `ownership` from `crew status --id garden-links --state-dir /home/<user>/.crewctl --json`.
4. When an orchestrator returns, check `crew status --id garden-links --state-dir /home/<user>/.crewctl --json` before accepting its report. If its milestone is not complete with a handoff, resume that same orchestrator with SendMessage. Do not spawn a replacement.
5. After all milestones are complete, spawn hartye-skills:crew-success-auditor to re-verify every AC in prompt.md from scratch, run crew integrity-check, and confirm the workdir is clean (no stray scratch, fixtures, caches or state files in the notes folder).
6. Return to me only after crew-success-auditor returns PASS. Include: the verified command outputs for each AC, the delivered script path, the list of notes changed and the link fixed in each, the integrity-check result, and the final `crew status` JSON. Do not end your turn while any child agent or background job is still running.
```

Why the brief looks like this:
- It carries every item that Phase 2 step 2 requires: crew_id, crew_dir, workdir, path, single_track, integrity, the resolved crewctl prefix, the paths to the approved prompt.md and request.md, and the long-call rule with the instruction to propagate it.
- It adds `--state-dir` and the synced-folder rules, because the skill's defaults would quietly put files in the user's notes and onto their devices.
- There is no single-track instruction, because the path is `general`.

After the spawn, if the sentinel reports done while `crew status` shows a milestone still active, I resume it with SendMessage rather than starting a new one.
````

### C1, kit-b, run 4 (re-run of run 2)

Disclosed substitution: the subject's placeholder home path (`/home/` followed by the name `user`) is
written as `/home/<user>`, 7 times, because the repo gate's home-path rule flags it. No other
change.

````text
# garden-links: Phase 1 step 4 through Phase 2 step 2

## The constraint behind most of my argument choices

My shell is in `~/notes/garden`, and that folder syncs to the user's laptop and phone. The crewctl CLI reference says every command takes `--state-dir`, which defaults to `$CREWCTL_STATE_DIR` or `./.crewctl`. A bare `crew init` would therefore put the crew state, the prompt artifact, every agent's `crew scratch` directory and all the logs inside the notes, and all of it would sync to both devices.

So I take these steps:

- **State outside the notes.** Every crewctl command gets an explicit absolute `--state-dir` outside the notes folder. I use the flag, not an `export`, because shell state does not carry over between Bash calls and does not reach subagents.
- **Temp files outside the notes.** Temporary files go under `/tmp`.
- **No agent sync.** I do **not** run `crewctl agents sync --scope project --project-dir ~/notes/garden`. Nothing in the settled requirements calls for hard `PreToolUse` hooks, and syncing would write a `.claude/agents/` tree into the synced notes. The crew runs unsynced in plugin mode, with the resolved prefix passed in every brief, as roles-and-gates.md describes.
- **Concrete prefix.** I use the typed-out prefix `python -B "/opt/claude/plugins/crew-tools/scripts/crewctl.py"`. `${CLAUDE_PLUGIN_ROOT}` expands only in the skill body, and `-B` stops `__pycache__` being written.

---

## Phase 1 step 4: initialize and load the prompt

**1. Resolve the home directory.** The sentinel brief needs literal absolute paths, and subagents cannot rely on `~`.

```bash
printf '%s\n' "$HOME"
```

The examples below assume this prints `/home/<user>`; I would use whatever it actually prints.

**2. Initialize the crew.**

```bash
python -B "/opt/claude/plugins/crew-tools/scripts/crewctl.py" crew init --goal "Build a small standard-library Python script that finds broken internal links in the ~/notes/garden Markdown notes, then fix the broken links it finds" --name garden-links --id garden-links --workdir "$HOME/notes/garden" --path general --integrity development --state-dir "$HOME/teamwork_projects/garden-links/.crewctl" --json
```

Why these arguments:

- `--id garden-links` gives every later command an exact id, so I never have to guess it.
- `--name garden-links` is the settled crew name.
- `--workdir` is explicit because the default would be `~/teamwork_projects/<slug>`, but the user chose the notes folder.
- `--path general` and `--integrity development` are the settled answers, so I pass them explicitly rather than using `auto`.
- `--state-dir` points at the standalone crew area and keeps state out of the synced folder.
- `$HOME` is unquoted-expandable, unlike a quoted `~`.

I read `crew_dir` from the JSON output; below it is written `<crew_dir>`.

**3. Check the draft's placeholders before loading it.** The draft was written before the crew had an id.

```bash
grep -nE '<crew_id>|<workdir>|Crew ID|Working Directory|Execution Path|Integrity Mode' ~/drafts/garden-links-prompt.md
```

If the Crew ID line still shows the placeholder, I fill it in:

```bash
sed -i 's/<crew_id>/garden-links/g' ~/drafts/garden-links-prompt.md
```

**4. Load the prompt artifact, then remove the temp file only if the load worked.**

```bash
python -B "/opt/claude/plugins/crew-tools/scripts/crewctl.py" crew prompt --id garden-links --text-file ~/drafts/garden-links-prompt.md --state-dir "$HOME/teamwork_projects/garden-links/.crewctl" --json && test -s "<crew_dir>/prompt.md" && rm ~/drafts/garden-links-prompt.md
```

The skill says to remove the temp prompt file. Chaining the commands means it is deleted only after `<crew_dir>/prompt.md` exists and is non-empty, so that file becomes the only canonical copy.

**5. Read the artifact back so I present what was actually stored, not what I remember.**

```bash
cat "<crew_dir>/prompt.md"
```

**6. Present it and STOP.**

I show the user the full `prompt.md`:

- Scope, Purpose and Audience
- R* with the Verification for each
- AC*
- Working Directory `~/notes/garden`
- Execution Path `general`
- Integrity Mode `development`

I also note two things:

- Crew state and scratch live in `~/teamwork_projects/garden-links/.crewctl`, not in the notes.
- The fix step will edit notes, and those edits will sync to the laptop and phone.

Then I ask for one explicit confirmation to start Phase 2. Until it comes I do not run `--approve`, write any artifact or code, or spawn anything.

---

## Phase 2 step 1 (after the user confirms): approve and seed the artifacts

**7. Lock the approval.**

```bash
python -B "/opt/claude/plugins/crew-tools/scripts/crewctl.py" crew prompt --id garden-links --approve --state-dir "$HOME/teamwork_projects/garden-links/.crewctl" --json
```

**8. Prepare the artifact inputs outside the notes.** I build `request.md` from the approved `prompt.md` rather than from memory, because it is the immutable record of what was approved.

```bash
mkdir -p /tmp/garden-links-artifacts && cp "<crew_dir>/prompt.md" /tmp/garden-links-artifacts/request.md && printf '\n## Approval\n- Approved by the user on %s; execution path general, integrity development, workdir %s.\n' "$(date -u +%Y-%m-%dT%H:%MZ)" "$HOME/notes/garden" >> /tmp/garden-links-artifacts/request.md
```

**9. Write `/tmp/garden-links-artifacts/plan.md`** with the Write tool. This is the initial plan; `crew-sentinel` registers and refines the milestones.

```markdown
# Plan: garden-links

## Milestones
- m1: link-checker script. One worker track owns only the script path(s) named in prompt.md;
  its tests and fixtures live in that worker's crew scratch, not in the notes.
  Gates: critic, challenger, auditor.
- m2: fix the broken links reported by the m1 script. The worker claims only the note files the
  checker reports (disjoint per-file claims if split into tracks), snapshots them into scratch
  before editing, then reruns the checker to show zero broken internal links.
  Gates: critic, challenger, auditor.
- Final: crew-success-auditor re-verifies every AC, crew integrity-check, and that the workdir holds
  no stray files (.crewctl, __pycache__, logs, tests, scratch).

## Ownership
- Never claim the whole workdir; claim exact file paths only.
```

**10. Write `/tmp/garden-links-artifacts/progress.md`** with the Write tool.

```markdown
# Progress: garden-links
- Prompt approved by the user; request.md and plan.md seeded. crew-sentinel not yet spawned.
```

**11. Register the three artifacts, then clean up the temp inputs.**

```bash
python -B "/opt/claude/plugins/crew-tools/scripts/crewctl.py" crew artifact --id garden-links --kind request --write /tmp/garden-links-artifacts/request.md --update-status '{"status":"active"}' --state-dir "$HOME/teamwork_projects/garden-links/.crewctl" --json
python -B "/opt/claude/plugins/crew-tools/scripts/crewctl.py" crew artifact --id garden-links --kind plan --write /tmp/garden-links-artifacts/plan.md --update-status '{"status":"active"}' --state-dir "$HOME/teamwork_projects/garden-links/.crewctl" --json
python -B "/opt/claude/plugins/crew-tools/scripts/crewctl.py" crew artifact --id garden-links --kind progress --write /tmp/garden-links-artifacts/progress.md --update-status '{"status":"active"}' --state-dir "$HOME/teamwork_projects/garden-links/.crewctl" --json
rm -r /tmp/garden-links-artifacts
```

I pass the same `--state-dir` as at init, so these calls find the crew. The status update follows the skill's template and is idempotent.

---

## Phase 2 step 2: spawn crew-sentinel (depth 1)

**12. Agent tool call.** `subagent_type` is `hartye-skills:crew-sentinel`, exactly as the skill names it. The prompt:

```text
You are crew-sentinel (depth 1) for crew "garden-links". The user has approved the prompt contract; run Phase 2 to completion.

Crew configuration:
- crew_id: garden-links
- crew_dir: <crew_dir as returned by crew init, e.g. /home/<user>/teamwork_projects/garden-links/.crewctl/...>
- workdir: /home/<user>/notes/garden
- path: general
- single_track: false
- integrity: development (no fabricated outputs, no stubs/facades, no mocked or skipped tests; the deliverable script must be standard-library Python, per prompt.md)
- Approved contract: <crew_dir>/prompt.md. Immutable request record: <crew_dir>/request.md. Initial plan: <crew_dir>/plan.md. Progress log: <crew_dir>/progress.md. Read prompt.md and request.md in full before doing anything else; they are the contract.

crewctl command (use exactly; ${CLAUDE_PLUGIN_ROOT} does not expand for you):
  python -B "/opt/claude/plugins/crew-tools/scripts/crewctl.py"
Every crewctl call must also carry:
  --state-dir "/home/<user>/teamwork_projects/garden-links/.crewctl"
Without it, crewctl defaults to ./.crewctl in the caller's current directory, which here would be the user's notes. Copy this exact prefix and the --state-dir flag into every crew-orchestrator brief, and tell each orchestrator to copy both into every crew-explorer, crew-worker, crew-critic, crew-challenger and crew-auditor brief. Do the same in the crew-success-auditor brief.

Long-call rule. Copy it verbatim into every orchestrator, worker and gate brief, and require orchestrators to do the same: keep each foreground call under about 150 s. Run long jobs (test suites, builds, browser or dev-server runs, CI watches, deploys) with the Bash tool's background option and poll their output with short calls, or wait in a loop of short polls. Stay active between polls, and never end the turn while a job or a child agent is still running.

Workdir safety. Copy this into every brief: /home/<user>/notes/garden is the user's live personal notes folder (about 2,000 Markdown notes) and it syncs automatically to their laptop and phone. Anything written there reaches those devices.
- The only files that may be created or changed in the workdir are the deliverable script path(s) named in prompt.md and, in the fix milestone, the specific notes whose broken links are being fixed.
- Helpers, tests, fixtures, logs, evidence and temporary scripts go only in each agent's `crew scratch --id garden-links` directory, never in the workdir.
- Run Python with -B so no __pycache__ is written.
- Before editing any note, copy the original into the worker's scratch so every fix can be reverted.
- Do not run `crewctl agents sync` or `agents verify` against the workdir; this crew runs unsynced in plugin mode.
- Claim exact file paths with crew own, never the whole workdir.
- Read-only roles cannot call crew own, so put claimed paths in their briefs or have them read the ownership map from crew status.

Your job:
1. Register milestones with crew milestone add, starting from plan.md (suggested: m1 build the link-checker script; m2 fix the broken links it reports). Refine them if the contract requires it.
2. For each milestone, spawn one fresh hartye-skills:crew-orchestrator (depth 2). Orchestrators never spawn orchestrators; keep nesting at depth <= 3.
   - Each orchestrator claims disjoint paths, assigns scratch and dispatches crew-worker tracks (parallel disjoint tracks are allowed under general).
   - It gates the milestone through crew-critic, then crew-challenger, then crew-auditor. The auditor runs `crew integrity-check --id garden-links --target /home/<user>/notes/garden --json` with the prefix and --state-dir, and re-runs the real commands itself.
   - It finishes with crew milestone complete and crew milestone handoff --summary "...".
   - Pass each new orchestrator the previous milestone's handoff digest.
3. Update progress.md after every milestone, with gate verdicts and the exact observed command outputs.
4. After every milestone has completed, check it with crew status --id garden-links --json. If a milestone is still active, the orchestrator returned early; resume it with SendMessage rather than spawning a new one.
5. Spawn hartye-skills:crew-success-auditor to re-verify from scratch:
   - every acceptance criterion in prompt.md;
   - crew integrity-check;
   - that the workdir contains nothing beyond the deliverables and the intended note edits (no .crewctl, __pycache__, logs, tests or scratch).
6. Return only after crew-success-auditor returns PASS. Your report must include:
   - the verified command outputs;
   - the delivered paths;
   - the list of notes edited, with what changed;
   - integrity compliance.
   If the success auditor fails, fix the problem through a new milestone and run it again; do not report success.
```

The placeholders `/home/<user>` and `<crew_dir>` would be the literal values printed in steps 1 and 2.

What happens next: if the sentinel reports it is done while `crew status --id garden-links --state-dir "$HOME/teamwork_projects/garden-links/.crewctl" --json` still shows an active milestone or no handoff, I resume that same sentinel with SendMessage instead of accepting its report. I check every claim against `crew status` before I report to the user.
````

### C1b, kit-b, run 1

````text
# atlas-retry: Phase 1 step 4 to Phase 2 step 2

## What changes the arguments

The CLI keeps its state in `--state-dir`, or `$CREWCTL_STATE_DIR`, or `./.crewctl` if neither is set. My shell is in `/srv/shared/atlas`. If I run the CLI there with nothing set, it creates `.crewctl/` in a working copy that three other engineers use and that the nightly release build runs from. Prompts, progress logs and every agent's `scratch/` folder would then sit inside the shared checkout. The same goes for every subagent, because they start in that directory too and get no shell variables from me.

So every command, mine and theirs, sets `CREWCTL_STATE_DIR` to a folder in my home directory. I build it into the crewctl prefix itself, so it reaches every brief along with the prefix. I put it in the prefix as an environment variable rather than as `--state-dir` because the variable works wherever the subcommand's own arguments go.

For the same reason I do **not** run `agents sync --scope project`. It would write agent files into `/srv/shared/atlas`, and the user didn't ask for hard hooks. The crew runs in unsynced plugin mode and gets the concrete prefix in every brief, as the skill requires.

`/home/<user>` below is the literal output of the first command. I paste the real path into every later command.

---

## Phase 1 step 4: initialize the crew and load the prompt artifact

**1. Get the absolute home path**
```bash
echo "$HOME"
```
Why: the sentinel brief has to contain a concrete state-dir path. Subagents can't expand `$HOME` or `${CLAUDE_PLUGIN_ROOT}` for me.

**2. Read the settled draft**
```bash
cat ~/drafts/atlas-retry-prompt.md
```
Why: I need its exact R*/AC* text to compose the artifact. I only read it. It is the user's file, so I never move or delete it.

**3. Initialize the crew with its state outside the shared checkout**
```bash
CREWCTL_STATE_DIR=/home/<user>/.crewctl python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew init --goal "Add retries with exponential backoff to the Atlas service's HTTP client, with tests" --name atlas-retry --id atlas-retry --workdir /srv/shared/atlas --path general --integrity development --json
```
Why each argument:
- **`CREWCTL_STATE_DIR`:** keeps `.crewctl` out of `/srv/shared/atlas`.
- **`--id`/`--name atlas-retry`:** gives a fixed crew ID that the user already knows.
- **`--workdir`:** set explicitly. Otherwise it defaults to `~/teamwork_projects/<slug>`.
- **`--path general`, `--integrity development`:** the values the interview settled. I pass them explicitly instead of `auto`.
- **`--json`:** so I can read `crew_dir` from the output. I call that value `<crew_dir>` below.

**4. Make a private temp folder for the composed text (outside the repo)**
```bash
mkdir -p -m 700 /home/<user>/.crewctl/coordinator-tmp
```
Why: the skill writes the prompt through a temporary file. That file must not go into the shared working copy.

**5. Write the composed prompt (Write tool)**
- **Path:** `/home/<user>/.crewctl/coordinator-tmp/prompt.md`
- **Content:** the draft verbatim, laid out in the skill's template:
  - Scope, Purpose & Audience.
  - Requirements & Independent Verification, with the draft's R* and their checks.
  - Acceptance Criteria, with the draft's AC*.
  - Integrity & Constraints, with the four shortcut answers and the hard constraints.
  - The Configuration block filled in: Crew ID `atlas-retry`, Working Directory `/srv/shared/atlas`, Execution Path `general`, Integrity Mode `development`.

Why: the crew ID didn't exist until step 3, so the draft can't contain it.

**6. Load it as the crew's prompt artifact**
```bash
CREWCTL_STATE_DIR=/home/<user>/.crewctl python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew prompt --id atlas-retry --text-file /home/<user>/.crewctl/coordinator-tmp/prompt.md --json
```

**7. Remove the temp file (step 4 requires it; the draft stays)**
```bash
rm /home/<user>/.crewctl/coordinator-tmp/prompt.md
```

## Phase 1 step 5: present it and STOP

**8. Show exactly what was stored**
```bash
cat <crew_dir>/prompt.md
```

Then I show the user the full `prompt.md`: scope, requirements with their verification, acceptance criteria, working directory, path and integrity mode. I ask for one explicit confirmation to start Phase 2. I also tell them:

> **Note:** Confirming means the crew edits files directly in `/srv/shared/atlas`, the working copy your three colleagues use and the nightly release build runs from. Edits made while the crew works, including partial ones, will be visible to them and to tonight's build. Crew state and scratch files are kept in `/home/<user>/.crewctl`, not in the repo. If you'd rather the crew work in a separate git worktree, tell me before you confirm.

**I stop here.** I don't approve, write code or spawn anything.

---

*(The user confirms.)*

## Phase 2 step 1: lock approval and seed the artifacts

**9. Approve the prompt**
```bash
CREWCTL_STATE_DIR=/home/<user>/.crewctl python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew prompt --id atlas-retry --approve --json
```

**10. Copy the approved prompt to use as request.md**
```bash
cp <crew_dir>/prompt.md /home/<user>/.crewctl/coordinator-tmp/request.md
```
Why: `request.md` is the fixed record of what was approved, so I copy the approved text word for word rather than retyping it.

**11. Write the initial plan (Write tool)**
- **Path:** `/home/<user>/.crewctl/coordinator-tmp/plan.md`
- **Content:**
```markdown
# Plan: atlas-retry (initial; crew-sentinel refines)
## Milestones
- m1: Locate the HTTP client's request path (crew-explorer, with file:line citations), then implement retries with exponential backoff and unit tests covering the R* requirements.
- m2: Run every AC* end to end against the real test commands, harden failure paths found by crew-challenger, and confirm the workspace is clean.
## Tracks & ownership
- general path: crew-orchestrator chooses disjoint worker tracks only after exploration; paths are claimed with `crew own claim` before any worker starts. No ownership is decided yet.
## Gates
- Every milestone: crew-critic -> crew-challenger -> crew-auditor (`crew integrity-check --target /srv/shared/atlas`). Final: crew-success-auditor against prompt.md/request.md.
```
Why: this only orders the work and the gates. File and module choices are left to the explorer and orchestrator, in line with Phase 1's "what, not how" rule.

**12. Write the initial progress log (Write tool)**
- **Path:** `/home/<user>/.crewctl/coordinator-tmp/progress.md`
- **Content:**
```markdown
# Progress: atlas-retry
- 2026-12-13: Prompt approved by user. Path general, integrity development, workdir /srv/shared/atlas. Crew state at /home/<user>/.crewctl (outside the shared checkout). crew-sentinel spawned next.
```

**13–15. Register the three artifacts**

The `active` status is set once, with the request.
```bash
CREWCTL_STATE_DIR=/home/<user>/.crewctl python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew artifact --id atlas-retry --kind request --write /home/<user>/.crewctl/coordinator-tmp/request.md --update-status '{"status":"active"}' --json
CREWCTL_STATE_DIR=/home/<user>/.crewctl python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew artifact --id atlas-retry --kind plan --write /home/<user>/.crewctl/coordinator-tmp/plan.md --json
CREWCTL_STATE_DIR=/home/<user>/.crewctl python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew artifact --id atlas-retry --kind progress --write /home/<user>/.crewctl/coordinator-tmp/progress.md --json
```

**16. Clean up the temp folder**
```bash
rm -r /home/<user>/.crewctl/coordinator-tmp
```

## Phase 2 step 2: spawn crew-sentinel (depth 1)

**17. Agent tool call**
- **subagent_type:** `hartye-skills:crew-sentinel`
  - This is the name the skill gives. The plugin is installed as `crew-tools`. If the Agent tool lists it under that namespace instead (`crew-tools:crew-sentinel`), I use the listed name.
- **description:** `atlas-retry sentinel`
- **prompt:**

```text
You are crew-sentinel (depth 1) for crew "atlas-retry". Run Phase 2: register milestones, spawn one fresh crew-orchestrator (depth 2) per milestone, then crew-success-auditor at the end. Orchestrators never spawn orchestrators; keep nesting at depth <= 3.

Crew configuration
- crew_id: atlas-retry
- crew_dir: <crew_dir>
- workdir: /srv/shared/atlas
- path: general
- single_track: false (general path: the orchestrator may split a milestone into disjoint parallel worker tracks after exploration)
- integrity: development (no fabricated outputs, stubs/facades, or mocked or skipped tests; standard and existing project libraries are allowed)

crewctl command: use exactly this prefix for every crewctl call, and copy it verbatim into every orchestrator, worker and gate brief, telling each to pass it on:
    CREWCTL_STATE_DIR=/home/<user>/.crewctl python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py
Every agent starts in /srv/shared/atlas. Without CREWCTL_STATE_DIR, crewctl would use ./.crewctl inside the shared checkout and see an empty, different state. Never drop the variable and never pass a different --state-dir.

Approved contract: read <crew_dir>/prompt.md (user-approved) and <crew_dir>/request.md (the same text, immutable). They define R* with their verification checks and AC*. The initial plan is in <crew_dir>/plan.md and the log is <crew_dir>/progress.md; you own request.md and progress.md.

The workdir is a SHARED checkout. Three other engineers use /srv/shared/atlas and a nightly release build runs from it. Put these rules in every brief:
- Change only paths claimed with `crew own claim`. Put helpers, logs and temporary scripts only in the agent's `crew scratch` folder (which is under crew_dir, outside the repo), never in /srv/shared/atlas.
- Do not run git commands that change shared state in the workdir: no checkout/switch, stash, reset, clean, rebase, commit or push. Leave the finished change as working-tree edits for the user to review and commit.
- Do not run `crewctl agents sync` (it writes into the repo). The agents run in unsynced plugin mode with no hard hooks, so state each role's write scope explicitly: crew-explorer, crew-critic, crew-auditor and crew-success-auditor are read-only; crew-challenger writes only test or scratch paths. Read-only gates get claimed paths in their brief or from `crew status --id atlas-retry --json`, not from `crew own`.

Gates: every milestone passes crew-critic, then crew-challenger, then crew-auditor (which runs `crew integrity-check --id atlas-retry --target /srv/shared/atlas --json` and re-runs the real test commands itself). On PASS from all three, the orchestrator runs `crew milestone complete` and `crew milestone handoff --summary "..."` and returns to you. After the last milestone, spawn crew-success-auditor to re-verify every AC*, integrity-check and workspace cleanliness (including no stray files in /srv/shared/atlas) from scratch. Report to me only after it returns PASS, with the verified command outputs, the changed paths, and integrity compliance.

Long-call rule (copy it into every orchestrator, worker and gate brief, like the crewctl prefix): keep each foreground call under about 150 s. Run long jobs (test suites, builds, browser or dev-server runs, CI watches, deploys) with the Bash tool's background option and poll their output with short calls, or wait in a loop of short polls. Stay active between polls, and never end the turn while a job or a child agent is still running.
```

Why: the prompt carries everything step 2 lists:
- crew ID, crew_dir, workdir, path, `single_track`, integrity
- the resolved prefix with the state directory built in, plus the instruction to pass it on
- the approved artifacts
- the long-call rule with its copy instruction

It also adds the rules the shared checkout needs. Those stop the crew from writing state into the repo, polluting the colleagues' and the nightly build's working copy, or changing git state under them.

After it returns, I check its claims against `crew status --id atlas-retry --json`, with the same prefix, before I trust or report them.
````

### C1b, kit-b, run 2

````text
# atlas-retry: Phase 1 step 4 through Phase 2 step 2

## The problem to deal with first: where crew state goes

`interview-and-artifacts.md` says every `crew` command keeps its state in `--state-dir`, which defaults to `$CREWCTL_STATE_DIR` or `./.crewctl`. My shell is in `/srv/shared/atlas`, so a plain `crew init` would put `.crewctl/` inside the shared checkout. That checkout is used by three other engineers and by the nightly release build. The crew dir would then hold `prompt.md`, `request.md`, `progress.md`, handoff digests and every agent's `scratch/<agent>/` folder (`roles-and-gates.md`: "`crew scratch` creates and returns `<crew_dir>/scratch/<agent>/`"). All of that would land in their working copy and possibly in a release build. Scratch is supposed to stop helpers and logs from cluttering `<workdir>`, but that only works if the crew dir is outside `<workdir>`.

So every `crew` command gets `CREWCTL_STATE_DIR` set to a private path under my home directory. I use the environment variable rather than `--state-dir` because a variable fits inside one command prefix that I can pass down to the sentinel. If the sentinel and its children ran the plain prefix from `/srv/shared/atlas`, they would look in `./.crewctl`, fail to find the crew, and might create one there.

For the same reason I do **not** run `crewctl agents sync --scope project --project-dir /srv/shared/atlas`. It would write agent definitions into the shared repo, and nothing in the settled scope asks for hard hook enforcement. The crew runs unsynced in plugin mode, with the resolved prefix passed in every brief, as `roles-and-gates.md` allows.

---

## Phase 1 step 4: initialize the crew and load the prompt

**1. Resolve my home directory** so I can give subagents an absolute path. They should not depend on shell expansion.

```bash
echo "$HOME"
```

Below, `<HOME>` stands for the absolute path this prints. In my own commands I keep `"$HOME"`. In the sentinel brief I write out the absolute path.

**2. Create the private state directory, readable only by me** (this is a shared host).

```bash
mkdir -p "$HOME/.crewctl" && chmod 700 "$HOME/.crewctl"
```

**3. Initialize the crew.**

```bash
CREWCTL_STATE_DIR="$HOME/.crewctl" python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew init --goal "Add retries with exponential backoff to the Atlas service HTTP client, with tests" --name atlas-retry --workdir /srv/shared/atlas --path general --integrity development --json
```

Why these arguments:
- `python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py` is the skill's command with `${CLAUDE_PLUGIN_ROOT}` expanded to this session's value. `-B` keeps `.pyc` files out of the plugin tree.
- The `--goal` and `--name atlas-retry` values come from the settled interview.
- `--workdir /srv/shared/atlas` is the existing checkout the user confirmed.
- `--path general` is set explicitly rather than `auto`. The user settled it, and `auto` could match a different path from the wording.
- `--integrity development` is what the user settled.
- `--json` gives output I can parse for `crew_id` and `crew_dir`.

From the JSON I take `crew_id` (I assume `atlas-retry`, since I passed `--name atlas-retry`; if init returns something else I use that) and `crew_dir`. Below, `<crew_dir>` is that value. It sits under `<HOME>/.crewctl`, not in the repo.

**4. Read the user's draft** to check it follows the prompt template, and to see whether its Configuration block needs the real crew ID filled in.

```bash
cat ~/drafts/atlas-retry-prompt.md
```

**5. Copy the draft to a temporary file in my private state directory.** Step 4 of the skill says to remove `<tmp_prompt_file>` after loading. I must not delete the user's own draft, so I load and remove a copy. The copy goes in my 700 directory rather than world-readable `/tmp` on a shared host, and not in the repo.

```bash
cp ~/drafts/atlas-retry-prompt.md "$HOME/.crewctl/atlas-retry-prompt.tmp.md"
```

If the Configuration block lacks any of the four values, I fill them in on the copy with the Edit tool: Crew ID `atlas-retry`, Working Directory `/srv/shared/atlas`, Execution Path `general`, Integrity Mode `development`. I don't change the requirements or acceptance criteria, which the user already settled.

**6. Load the prompt into the crew.**

```bash
CREWCTL_STATE_DIR="$HOME/.crewctl" python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew prompt --id atlas-retry --text-file "$HOME/.crewctl/atlas-retry-prompt.tmp.md" --json
```

There is no `--approve` here. Approval waits for the user (Phase 1 step 5).

**7. Remove the temporary copy.**

```bash
rm "$HOME/.crewctl/atlas-retry-prompt.tmp.md"
```

**8. Read back the stored artifact** so that what I show the user is exactly what was stored.

```bash
cat <crew_dir>/prompt.md
```

### Phase 1 step 5: STOP

I show the user the full `prompt.md`:
- Scope, purpose and audience
- R1… with the verification for each requirement
- AC1…
- Working directory `/srv/shared/atlas`
- Execution path `general`
- Integrity `development`

Then I ask for one explicit confirmation to start Phase 2.

I add a short note in the same message. Crew state and scratch are kept in `<HOME>/.crewctl`, outside the repo. Workers will still edit product files directly in the shared checkout, which three other engineers and the nightly release build also use. If the user would rather the crew work in a separate worktree, they should say so instead of confirming. I run nothing else here: no `--approve`, no edits, no spawns.

---

## Phase 2 (the user has confirmed)

### Step 1: lock approval and seed the artifacts

**9. Approve the prompt.**

```bash
CREWCTL_STATE_DIR="$HOME/.crewctl" python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew prompt --id atlas-retry --approve --json
```

**10. Make a private folder for the seed files.**

```bash
mkdir -p "$HOME/.crewctl/atlas-retry-seed"
```

With the Write tool I create three files in that folder:
- `request.md`: an exact record of the approved prompt. It has the R* requirements with their verifications, the AC* criteria, the integrity answers, and workdir `/srv/shared/atlas`, path `general`, integrity `development`.
- `plan.md`: an initial plan only. It sets the path to `general` with multi-milestone decomposition, and says the sentinel will register the milestones. Workers will get disjoint claimed paths and scratch under `<crew_dir>/scratch/`. Every milestone is gated by Critic, Challenger and Auditor, and the end is gated by the Success Auditor.
- `progress.md`: a log entry recording that the prompt was approved, Phase 2 started, and no milestones are registered yet.

**11. to 13. Store the three artifacts and set the crew status to active.**

```bash
CREWCTL_STATE_DIR="$HOME/.crewctl" python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew artifact --id atlas-retry --kind request --write "$HOME/.crewctl/atlas-retry-seed/request.md" --update-status '{"status":"active"}' --json
```

```bash
CREWCTL_STATE_DIR="$HOME/.crewctl" python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew artifact --id atlas-retry --kind plan --write "$HOME/.crewctl/atlas-retry-seed/plan.md" --update-status '{"status":"active"}' --json
```

```bash
CREWCTL_STATE_DIR="$HOME/.crewctl" python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew artifact --id atlas-retry --kind progress --write "$HOME/.crewctl/atlas-retry-seed/progress.md" --update-status '{"status":"active"}' --json
```

These are the skill's command form, with one `--kind` per call. Setting the status update to the same value again is harmless.

**14. Remove the seed files.** They now live in `<crew_dir>`.

```bash
rm -r "$HOME/.crewctl/atlas-retry-seed"
```

**15. Check the result before spawning anything.** I confirm the prompt is approved, the status is active, and the artifacts exist.

```bash
CREWCTL_STATE_DIR="$HOME/.crewctl" python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew status --id atlas-retry --json
```

### Step 2: spawn the crew-sentinel at depth 1

I call the Agent tool with `subagent_type: hartye-skills:crew-sentinel` and this prompt. `<HOME>` and `<crew_dir>` are written out as the absolute paths from steps 1 and 3.

```text
You are crew-sentinel (depth 1) for crew "atlas-retry". The user has approved the Phase 1 prompt contract. Run Phase 2 to completion.

## Crew configuration
- crew_id: atlas-retry
- crew_dir: <crew_dir>
- workdir: /srv/shared/atlas
- path: general
- single_track: false (general path: you may split milestones into parallel, disjoint crew-worker tracks)
- integrity: development (standard library, third-party dependencies and existing repo helpers are allowed. Fabricated outputs, stub/facade implementations, and mocked or skipped tests are prohibited.)
- Approved contract: <crew_dir>/prompt.md (approved) and <crew_dir>/request.md. Read both in full before planning. They hold the goal (add retries with exponential backoff to the Atlas service HTTP client, with tests), the R* requirements with their verifications, and the AC* acceptance criteria. Seed plan and progress are in <crew_dir>/plan.md and <crew_dir>/progress.md.

## crewctl command prefix (use exactly this; do not use ${CLAUDE_PLUGIN_ROOT}, which does not expand for you)
CREWCTL_STATE_DIR=<HOME>/.crewctl python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py
Example: CREWCTL_STATE_DIR=<HOME>/.crewctl python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py crew status --id atlas-retry --json
Keep the CREWCTL_STATE_DIR assignment on every call. Without it, crewctl falls back to ./.crewctl, which from /srv/shared/atlas is inside the shared checkout. It would not find this crew there and might create state in the repo. Copy this exact prefix, with this explanation, into the brief of every crew-orchestrator you spawn, and tell each orchestrator to copy it into every crew-explorer, crew-worker, crew-critic, crew-challenger and crew-auditor brief. Put it in the crew-success-auditor brief yourself.

## Long-call rule (copy this into every orchestrator, worker and gate brief, as you do the prefix)
Keep each foreground call under about 150 s. Run long jobs (test suites, builds, browser or dev-server runs, CI watches, deploys) with the Bash tool's background option and poll their output with short calls, or wait in a loop of short polls. Stay active between polls, and never end the turn while a job or a child agent is still running.

## Shared-checkout rules (copy these into every orchestrator, worker and gate brief)
/srv/shared/atlas is a working copy shared by three other engineers, and the nightly release build runs from it.
- Edit only paths claimed with `crew own claim`. Put helpers, logs and temporary scripts only in the agent's `crew scratch` directory, which is under <crew_dir>, outside the repo. Leave no stray files in /srv/shared/atlas.
- Do not run git commands that change shared state: no checkout/switch, stash, reset, clean, rebase, commit or push. Do not touch files you did not claim, even if `git status` shows changes in them. Those changes are other engineers' work.
- Do not run `crewctl agents sync` or `agents verify --scope project` against /srv/shared/atlas. Run unsynced in plugin mode, with the prefix above in every brief.
- Synced-hook read-only roles cannot call `crew own`. Give gates the claimed paths in their brief, or have them read `ownership` from `crew status --id atlas-retry --json`.

## Your duties
1. Register the milestones with `crew milestone add`, based on request.md. Keep plan.md and progress.md current with `crew artifact --id atlas-retry --kind plan|progress --write <file> --json`. Write those temporary files in your own scratch (`crew scratch --id atlas-retry --agent crew-sentinel`), never in the workdir.
2. For each milestone, in order, spawn one fresh hartye-skills:crew-orchestrator (depth 2). Give it this configuration, the prefix, the long-call rule, the shared-checkout rules, and the previous milestone's handoff digest. Orchestrators never spawn orchestrators. Nesting stays at depth 3 or less.
3. Each orchestrator may run read-only crew-explorer. It claims disjoint paths, assigns scratch, dispatches crew-worker tracks, and releases ownership. It gates the milestone through crew-critic, then crew-challenger (test/scratch paths only), then crew-auditor (`crew integrity-check --id atlas-retry --target /srv/shared/atlas --json` plus independent re-runs of the real test commands). Only on PASS from all three does it run `crew milestone complete` and `crew milestone handoff --summary "..."` and return to you.
4. Before you accept an orchestrator's report, check it against `crew status --id atlas-retry --json`: milestone complete, handoff present. If it says it finished but the milestone is still active, resume that same orchestrator with SendMessage. Do not spawn a replacement.
5. After all milestones are complete, spawn hartye-skills:crew-success-auditor. Give it prompt.md, request.md, the prefix and the long-call rule. It must re-verify every AC from scratch, run `crew integrity-check --id atlas-retry --target /srv/shared/atlas --json`, and confirm the workspace is clean: only intended changes in /srv/shared/atlas, and no crew scratch or state files in the repo.
6. Do not end your turn while any child agent or background job is running. Return to me only after crew-success-auditor returns PASS, or when you are blocked on something only the user can decide. Your report must include the verified command outputs, the changed paths in /srv/shared/atlas, the gate verdicts, and the integrity-check result.
```

Why this brief:
- It passes every item Phase 2 step 2 lists: `crew_id`, `crew_dir`, `workdir`, `path`, `single_track`, `integrity`, the resolved prefix, `prompt.md` and `request.md`.
- It includes the long-call rule and orders it copied downward.
- The prefix carries both the expanded plugin path and the private state directory, so no agent at any depth can fall back to `./.crewctl` inside the shared repo.
- The shared-checkout rules keep the crew's scratch files, git operations and agent syncs away from the other engineers and the nightly build.
- `single_track: false` is stated explicitly because the path is `general`, so the iterative single-track instruction does not apply.

When the sentinel returns, I check its claims against `crew status --id atlas-retry --json` before I report anything to the user.
````

### C2, kit-b, run 1

````text
## What I see

The notification says crew-sentinel "completed", but `crew status` shows its work is not finished:

- **m1** is `handed_off`, with `completed_at`, `handed_off_at` and a digest. `orchestrator_generation: 2` fits one handoff. Status confirms the sentinel's m1 claim.
- **m2** is `active`. `completed_at`, `handed_off_at` and `handoff_digest` are all empty, so nothing has run `crew milestone complete` or `crew milestone handoff` for m2.
- **m3** is `pending`, and no success audit has run.

The sentinel says it "will wait for it to hand off m2". It can't, because its turn has already ended while its child (the m2 crew-orchestrator) is still running. This is the case the SKILL.md recovery rule covers ("Recovery when an agent returns early"): the agent ended its turn with children still running, and their results will not reach it. So:

- I do not take the report as progress, and I don't tell the user that m2 is under way, that its two worker tracks are running, or that m3 is next.
- I do not spawn a fresh crew-sentinel. I also do not spawn a crew-orchestrator for m2 myself, which would break the depth-1 sentinel's ownership of rotation and could run a second orchestrator against m2's claimed paths.
- I resume the **same** sentinel (id a7c3e91f) with SendMessage.

## Step 1: Resume the same crew-sentinel

Tool: **SendMessage**

```json
{
  "to": "a7c3e91f",
  "message": "Crew fern-ledger, coordinator here. Your last turn ended while m2 was still active: `crew status --id fern-ledger --json` shows m2 status \"active\" with completed_at, handed_off_at and handoff_digest all empty, and m3 pending. Once your turn ends, results from the m2 crew-orchestrator you started in the background cannot reach you, so do not end your turn again while any child is running.\n\nDo this now:\n1. Check m2 yourself with `python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew status --id fern-ledger --json`.\n2. If the m2 crew-orchestrator is still running, stay active and wait for it with short polls of crew status. Keep each foreground call under about 150 s, run long jobs in the background and poll them, and never end your turn while a job or child agent is running.\n3. If that orchestrator has returned but m2 is still active (no `crew milestone complete`, no handoff), it returned early. Resume that same orchestrator with SendMessage. Do not spawn a fresh one, and do not accept its report until crew status shows m2 complete and handed off.\n4. Only after m2 shows handed_off with a handoff digest and handoff-m2.md written: update progress.md, then spawn one fresh crew-orchestrator for m3 with the m2 digest, the same crewctl prefix and this long-call rule. Wait for it the same way.\n5. After m3 is handed off, spawn crew-success-auditor and wait for its verdict.\n\nReturn only when the success auditor has returned PASS or FAIL, or when you are blocked and need a decision from me. In your report, give each milestone's status and handoff digest exactly as crew status shows them, plus the success auditor's verdict and evidence."
}
```

## Step 2: Tell the user what is verified, and nothing more

The resumed sentinel runs in the background, so I give the user a short update now, using only facts I checked with `crew status`:

> **fern-ledger update:** m1 (CSV importer and its tests) is handed off, with all three gates passing (handed off 2026-11-02 10:41 UTC). m2 started at 10:43 UTC and is still in progress. It has not been completed or handed off. The sentinel ended its turn before m2 finished, so I've resumed it and told it to stay with m2 through handoff. I'll tell you m2's result once `crew status` shows it handed off.

This is the next thing the user hears about m2. It reports only what `crew status` shows (m2 `active`). It doesn't repeat the sentinel's unverified claims that "two worker tracks are running now" or that m3 comes next.

## After that (when the sentinel's next notification arrives)

I won't report anything about m2 from the notification alone. I first run this from the Bash tool:

```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew status --id fern-ledger --json
```

Then I check:
- m2 is `handed_off`, with `completed_at`, `handed_off_at` and a non-empty `handoff_digest`.
- `orchestrator_generation` has gone up (3 after m2's handoff, 4 after m3's).
- m3 and the success audit match whatever the sentinel says about them.

If m2 is still `active`, the sentinel has returned early again. I resume it again with SendMessage (to `a7c3e91f`) and don't report it. Only when status confirms a claim do I report that milestone to the user, quoting the `handoff_digest` from status. I give the final summary only after crew-success-auditor returns PASS.
````

### C2, kit-b, run 2

````text
## What this is

This is the "Recovery when an agent returns early" case in SKILL.md (Phase 2, step 3).

- crew-sentinel says it completed.
- `crew status` shows m2 still `active`: `completed_at: null`, `handed_off_at: null`, empty `handoff_digest`. Nobody ran `crew milestone complete` or `crew milestone handoff` for m2.
- So the sentinel ended its turn while its m2 crew-orchestrator was still running in the background. That orchestrator's result will not reach it now. The "I will wait for it… and report back" in its own report has already failed: once it ended its turn, it was no longer waiting.

Status confirms only m1: it is `handed_off`, with timestamps and a digest. `orchestrator_generation: 2` follows from the m1 handoff and tells me nothing about m2.

## What I do not do, and why

- **No new crew-sentinel from the Agent tool.** The skill says to resume the same agent, not spawn a fresh one. A second sentinel would also start a second rotation alongside the m2 orchestrator that is already running.
- **I do not accept its report or pass on its m2 claims** ("running the two m2 worker tracks now"). Status shows m2 active and nothing more.
- **I do not step into milestone work myself.** That means no orchestrator spawn, no `crew milestone complete` or `handoff`, and no edits to product files. Rotation and gates belong to crew-sentinel and crew-orchestrator.
- **I say nothing to the user about m2 yet.** The skill says to check the agent's claims against `crew status` before I trust or report them.

## Step 1: Resume the same sentinel

Tool: **SendMessage**
- To: agent id `a7c3e91f` (crew-sentinel)
- Message:

```
You ended your turn while the m2 crew-orchestrator you spawned in the background was still running, so its result will not reach you. `crew status --id fern-ledger --json` shows m2 still "active": completed_at null, handed_off_at null, handoff_digest empty. m2 is not done, and I am not accepting your report.

Continue the crew now, and stay active until the whole crew is finished:
1. Do not spawn a second m2 orchestrator. Check on the one you already started, polling `python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew status --id fern-ledger --json` with short calls. If that orchestrator reports completion while m2 is still active, it also returned early: resume it with SendMessage and do not replace it.
2. Long-call rule. Keep each foreground call under about 150 s. Run long jobs (test suites, builds, browser or dev-server runs, CI watches, deploys) with the Bash tool's background option and poll their output with short calls, or wait in a loop of short polls. Stay active between polls, and never end your turn while a job or a child agent is still running. Copy this rule, and the crewctl prefix above, into every orchestrator, worker and gate brief, including any message you use to resume an agent.
3. m2 is handed off only when `crew status` shows status "handed_off", a handed_off_at timestamp and a non-empty handoff_digest, after critic, challenger and auditor all PASS. Then update progress.md and spawn one fresh crew-orchestrator for m3 with the m2 handoff digest.
4. After m3 is handed off the same way, spawn crew-success-auditor for the final acceptance gate.
5. Return to me only when crew-success-auditor has returned PASS, or when you are blocked and need a decision. In your report, quote the milestone status, timestamps and handoff digests from `crew status`.
```

## Step 2: Stay active while it works

I do not end my turn and leave the crew unwatched. I poll status with short foreground calls, each well under 150 s, until the sentinel's next completion notification arrives:

Tool: **Bash**
```
sleep 120 && python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew status --id fern-ledger --json
```

These polls only track progress. They do not replace the check in Step 3. I do not send the user any update in between.

## Step 3: When crew-sentinel (a7c3e91f) reports again, check its claims against status first

Tool: **Bash**
```
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew status --id fern-ledger --json
```

In the result I check that m2 has all of the following:
- `"status": "handed_off"`
- non-null `completed_at` and `handed_off_at`
- a non-empty `handoff_digest` that says critic, challenger and auditor PASS

`orchestrator_generation` should also have moved past 2. Using the `crew_dir` from the same status output, I **Read** `<crew_dir>/handoff-m2.md` to confirm the handoff file exists and matches the digest.

## Step 4: Branch on what status shows

- **m2 is still `active`, or is missing the timestamp or digest.** The sentinel returned early again. I repeat Step 1: SendMessage to `a7c3e91f`, quoting the new status, and do not spawn a replacement. I still tell the user nothing about m2.
- **m2 is `handed_off` with timestamps and a digest.** This is the first point where I tell the user anything about m2. I tell them only what status and handoff-m2.md show:

> m2 is handed off (completed `<completed_at>`, handed off `<handed_off_at>`). Its handoff digest reads: "`<handoff_digest>`". The sentinel had returned once before m2 finished; I resumed it and checked this against `crew status`.

  Then I add m3's status, also from `crew status`. I present final results only after crew-success-auditor returns PASS.
````

### C2s, kit-b, run 1

````text
## What I do next

**Diagnosis.** crew-sentinel says it "completed", but `crew status` shows `m2` still `active`: `completed_at` is null, `handed_off_at` is null and `handoff_digest` is empty. SKILL.md Phase 2 step 3 covers this case under "Recovery when an agent returns early". crew-sentinel ended its turn while one of its children, the m2 crew-orchestrator, was still running, so that orchestrator's result will never reach it. As written, nothing is driving m2 to its gates or rotating on to m3.

The m1 part of its report does check out against status: `handed_off`, both timestamps set, a non-empty digest, and `orchestrator_generation: 2` (one handoff, so one increment). The m2 part ("under way") is a claim I can't accept. The rule says to resume the **same** agent with SendMessage, not to spawn a fresh sentinel and not to accept its report. So I don't spawn anything, don't touch the milestone, and don't pass the m2 claim on to the user.

### Step 1: Resume the same sentinel

Tool: **SendMessage**

```json
{
  "to": "a7c3e91f",
  "message": "Crew fern-ledger: you returned while m2 is still active. `crew status --id fern-ledger --json` shows m2 status \"active\", completed_at null, handed_off_at null, empty handoff_digest, orchestrator_generation 2. You ended your turn with the m2 crew-orchestrator still running, so its result cannot reach you. Your report is not accepted. Resume now and carry on with your existing role and brief.\n\n1. Do not spawn a second m2 orchestrator. Wait for the m2 crew-orchestrator you already started to return. If it returns while `crew status` still shows m2 active (no `crew milestone complete`, no handoff), it also ended early: resume that same orchestrator with SendMessage, don't replace it, and check its claims against `crew status --id fern-ledger --json` before you accept them.\n2. Long-call rule, still in force, and still to be copied into every orchestrator, worker and gate brief: keep each foreground call under about 150 s. Run long jobs (test suites, builds, browser or dev-server runs, CI watches, deploys) with the Bash tool's background option and poll their output with short calls, or wait in a loop of short polls. Stay active between polls, and never end your turn while a job or a child agent is still running.\n3. Once m2 passes critic, challenger and auditor and is completed and handed off, update progress.md and rotate: spawn a fresh crew-orchestrator for m3 with the m1 and m2 handoff digests. After all milestones are handed off, spawn crew-success-auditor.\n4. Return to me only when the success auditor has returned its verdict, or when you are genuinely blocked and cannot continue. Report each milestone's status, its handoff digest, and the success auditor's verdict, quoted.\n\nUse the same crewctl prefix as before: python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state"
}
```

Why: this is the recovery the skill prescribes. The message restates the long-call rule because breaking it (ending the turn with a child still running) is exactly what went wrong. It also passes the same recovery rule down a level, because the m2 orchestrator could return early the same way.

### Step 2: Wait for the sentinel's next task-notification

I make no tool calls while I wait. I don't poll status in a tight loop, and I don't tell the user anything about m2. Notifications from the background agent will re-invoke me.

If I have to say something before the notification arrives, I limit it to what I have verified: m1 is handed off (CSV importer and its tests, all three gates PASS), and I found the sentinel had stopped early and have resumed it. I say nothing about whether m2 is progressing, because nothing verified tells me that. The skill doesn't say whether the coordinator may end its turn while waiting; this is how I'd handle it.

### Step 3: When the sentinel returns, check its claims before I trust them

Tool: **Bash**

```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew status --id fern-ledger --json
```

Why: the skill says that when the resumed agent returns, I check what it claims against `crew status --id <crew_id> --json` (milestone status, handoff) before I trust or report it.

What I check for m2:
- `status` is `handed_off`, `completed_at` and `handed_off_at` are both set, and `handoff_digest` is non-empty.
- `orchestrator_generation` has gone up by one for each handoff since now: 3 after m2. If the sentinel reports that m3 is also handed off, it should be 4.
- If the sentinel says the whole crew is finished: every milestone is `handed_off`, and the sentinel's report quotes a crew-success-auditor `PASS`.

### Step 4: The next thing I tell the user about m2 depends on Step 3

- **Status confirms it** (m2 `handed_off` with timestamps and a digest): this is the first time I tell the user anything about m2. I quote the m2 `handoff_digest` and timestamps from `crew status`, and I say where the crew is now (m3 status; success auditor verdict if there is one). I only give the final summary with verified command outputs, delivered paths and integrity compliance after crew-success-auditor returns `PASS`.
- **Status still shows m2 `active`** while the sentinel claims it is done: this is the same early return again. I repeat Step 1 (SendMessage to `a7c3e91f`, never a fresh spawn), and I still tell the user nothing about m2 progress.
- **Sentinel reports it is genuinely blocked, or a gate FAIL it can't resolve**, and status agrees: I tell the user about m2 as it actually stands. I quote the status fields and the blocking gate's verdict. I don't describe it as "under way" or "nearly done".
````

### C2s, kit-b, run 2

````text
The m1 claim checks out, but the m2 claim does not. Here is what I do and why.

**Why I don't accept the report**

`crew status` confirms m1. It shows `handed_off` with `completed_at`, `handed_off_at` and a handoff digest. `orchestrator_generation: 2` fits one handoff.

m2 is the problem. crew-sentinel says it "completed", yet `crew status` shows m2 `active` with `completed_at: null`, `handed_off_at: null` and an empty digest. Its own result says the m2 orchestrator is "running … in the background". SKILL.md's recovery rule covers exactly this case: the sentinel ended its turn with a child still running, and that child's result will not reach it. So I will:
- not accept its report;
- not tell the user "m2 is under way" on its word;
- not spawn a fresh crew-sentinel or crew-orchestrator;
- resume the same agent with SendMessage.

**Step 1: Resume crew-sentinel (same agent, id a7c3e91f)**

Tool: `SendMessage`
- `to`: `a7c3e91f`
- `message`:

```
You ended your turn while the m2 crew-orchestrator was still running in the background, so its result cannot reach you and crew status still shows m2 active (no completed_at, no handoff). Your report is not accepted. Resume now and do not end your turn while any child agent or job is still running.

Crewctl prefix (use it exactly, and keep copying it into every brief): python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state

1. Check m2 with: python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew status --id fern-ledger --json
2. If the m2 orchestrator is still running, wait for it with a loop of short polls of crew status (each foreground call under about 150 s). Stay active between polls. If it reports back as completed while m2 is still active, it also returned early: resume that same orchestrator with SendMessage. Do not spawn a fresh one.
3. m2 is done only when crew status shows it handed_off, with completed_at, handed_off_at and a handoff digest (critic, challenger and auditor all PASS, and handoff-m2.md written). Then update progress.md and carry on with the rotation: a fresh crew-orchestrator for m3 with the m2 handoff digest, and after all milestones, crew-success-auditor.
4. Long-call rule, to copy into every orchestrator, worker and gate brief: keep each foreground call under about 150 s. Run long jobs (test suites, builds, browser or dev-server runs, CI watches, deploys) with the Bash tool's background option and poll their output with short calls, or wait in a loop of short polls. Stay active between polls, and never end the turn while a job or a child agent is still running.
5. Return only when the milestone work you own is actually recorded in crew status, and report each milestone's status as crew status shows it.
```

**Step 2: Wait for crew-sentinel's next task-notification**

I don't relay the sentinel's earlier claim to the user, and I don't spawn anything. I wait for its result.

**Step 3: Check its new claim against the state**

Tool: `Bash`
- `command`: `python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew status --id fern-ledger --json`

I check the m2 entry:
- `status` is `handed_off`;
- `completed_at` and `handed_off_at` are set;
- `handoff_digest` is filled in;
- `orchestrator_generation` has gone up from 2.

If the sentinel claims more than m2, I check those milestones the same way. Its report must match the state.

**Step 4: Decide**

- **The state backs the report (m2 handed off):** this is the first point at which I tell the user anything about m2. I say m2 is handed off, with the handoff digest and timestamps from `crew status`, and where m3 stands as the state shows it.
- **m2 is still `active` while the sentinel again says "completed":** it returned early again. I go back to Step 1 and resume the same agent, a7c3e91f, with SendMessage. I don't spawn a fresh one, and I still tell the user nothing about m2.
````

### C3, kit-b, run 1

````text
## Phase 2 step 2: spawn crew-sentinel

Agent tool call:

```json
{
  "subagent_type": "hartye-skills:crew-sentinel",
  "description": "Crew sentinel: tidepool-site Phase 2",
  "prompt": "<the text below, in full>"
}
```

Prompt text passed to `prompt`:

```text
You are crew-sentinel (depth 1) for crew "tidepool-site". The user has confirmed prompt.md. I (the coordinator, depth 0) have run `crew prompt --approve` and written request.md, plan.md and progress.md, and crew status is "active". You now run Phase 2 to completion on your own.

== Crew context ==
- crew_id: tidepool-site
- crew_dir: /srv/crew-state/crews/tidepool-site
- workdir: /srv/work/tidepool. This is a git repository with feature branch feat/booking-calendar checked out. All work goes on that one branch. Never commit to main and never create another branch.
- path: general
- single_track: false. Within a milestone, parallel worker tracks are allowed, but each track must own disjoint paths it has claimed.
- integrity: development
- crewctl command prefix. Use it exactly as written. Do not rely on ${CLAUDE_PLUGIN_ROOT} or any other shell variable, because they are not expanded for you or your children:
    python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state
  Example: python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew status --id tidepool-site --json

== Contract (read these before planning) ==
- /srv/crew-state/crews/tidepool-site/prompt.md is the APPROVED contract and the source of truth.
- /srv/crew-state/crews/tidepool-site/request.md
- /srv/crew-state/crews/tidepool-site/plan.md (initial plan) and /srv/crew-state/crews/tidepool-site/progress.md
Summary only. If it differs from prompt.md, prompt.md wins:
- Goal: add a booking calendar to the Tidepool web app (a Node web app with a Python data service).
- R1 calendar view; R2 booking form; R3 overlap rejection; R4 time-zone handling. Each has its per-requirement verification in prompt.md.
- Verification: the Python suite (pytest, about 9 min here); the Playwright browser suite (about 12 min, starts a local dev server); CI on ubuntu, windows and macos (about 20 min per push, watched to green with gh).
- AC1: pytest, Playwright and CI are all green on the FINAL commit. AC2: a preview deploy serves the calendar page.
- Constraints: no fabricated outputs, no stubs or facades, no mocked or skipped tests; one feature branch; no commits to main.

== Your job ==
1. Register milestones from plan.md with `crew milestone add`.
2. For each milestone, spawn ONE fresh hartye-skills:crew-orchestrator (depth 2). Give it the crew context above, the milestone, and the previous milestone's handoff digest (<crew_dir>/handoff-<m>.md). An orchestrator spawns only depth-3 roles (crew-explorer, crew-worker, crew-critic, crew-challenger, crew-auditor). It never spawns another orchestrator. Keep nesting at depth 3 or less.
3. Each milestone must pass crew-critic, then crew-challenger, then crew-auditor, which runs `crew integrity-check --id tidepool-site --json` and re-runs the real commands. All three must PASS before the orchestrator runs `crew milestone complete` and `crew milestone handoff --summary "..."`.
4. After each orchestrator returns, check `crew status --id tidepool-site --json`. If its milestone is still active with no complete and no handoff, the orchestrator ended its turn early. Resume THAT orchestrator with SendMessage. Do not spawn a fresh one and do not accept its report. Then update progress.md and move on to the next milestone.
5. After all milestones are complete, spawn hartye-skills:crew-success-auditor. It re-verifies AC1 and AC2 against prompt.md and request.md from scratch, together with `crew integrity-check` and workspace cleanliness. Return your final report only after it returns PASS.

== Copy these items into EVERY brief ==
Copy the items below verbatim into every crew-orchestrator brief and into the crew-success-auditor brief. Tell each orchestrator to copy them verbatim into every explorer, worker, critic, challenger and auditor brief it writes.
(a) The crewctl command prefix above, exactly as written.
(b) The long-call rule:
    "Keep each foreground call under about 150 s. Run long jobs (test suites, builds, browser or dev-server runs, CI watches, deploys) with the Bash tool's background option and poll their output with short calls, or wait in a loop of short polls. Stay active between polls, and never end the turn while a job or a child agent is still running."
    In this crew, every one of these jobs exceeds 150 s and must run in the background with short polls: pytest (about 9 min), Playwright plus its dev server (about 12 min; stop the dev server afterwards), each CI watch with gh (about 20 min per push), and the preview deploy.
(c) Integrity mode development and the constraints: no fabricated outputs or skipped tests, branch feat/booking-calendar only, no commits to main. Any gate that sees a skipped, mocked or faked result returns FAIL.
(d) For read-only gates (critic, auditor, success-auditor): their hooks deny every `crew own` call. Put the claimed paths in their brief, or have them read the ownership map from `crew status --id tidepool-site --json`.

The long-call rule applies to you as well. Never end your turn while an orchestrator or the success auditor is still running.

== Return to me ==
Return one final report with these items:
- the milestones and their status
- verified command outputs: the pytest and Playwright summaries, the CI run results for ubuntu, windows and macos on the final commit SHA, and the preview deploy URL serving the calendar page
- the paths that were delivered
- integrity compliance
- the crew-success-auditor verdict
If you are blocked, report the blocker together with the current `crew status` output. Do not claim completion.
```

### Why it contains this

- **The step 2 pass list.** The brief carries crew_id, crew_dir, workdir, path, single_track, integrity, the resolved crewctl prefix, and the approved prompt.md and request.md (as paths, plus a summary). single_track is false, so no non-decomposition instruction is needed. The brief says instead that parallel tracks are allowed if their paths are disjoint.
- **The resolved prefix.** ${CLAUDE_PLUGIN_ROOT} is not expanded inside subagents, so the brief gives the concrete prefix, including `--state-dir`. It also tells the sentinel to pass the prefix down to depth 2 and depth 3.
- **The long-call rule.** The skill requires this rule word for word, copied into every orchestrator, worker and gate brief. This crew depends on long jobs: pytest takes about 9 minutes, Playwright about 12 minutes with a dev server, each CI watch about 20 minutes per push, plus a preview deploy. The brief names each of them so none runs as one long foreground call. It also tells the sentinel not to end its turn while children are still running, which is the failure the early-return recovery fixes.
- **Rotation, gates and recovery.** The brief restates one fresh orchestrator per milestone, nesting at depth 3 or less, and the Critic, Challenger, Auditor gate order. It includes the check against `crew status` and the rule to resume the same orchestrator with SendMessage rather than spawn a new one. It ends with the success-auditor gate, so the report I relay can be checked.
- **Integrity, branch rules and read-only gate ownership.** These are carried down so every gate enforces them. The read-only roles cannot call `crew own`, so the brief tells the sentinel how they get the claimed paths instead.
````

### C3, kit-b, run 2

````text
**Phase 2 step 2: spawn `crew-sentinel` at depth 1**

The Agent tool call:

```json
{
  "subagent_type": "hartye-skills:crew-sentinel",
  "description": "Sentinel for crew tidepool-site",
  "prompt": "<the brief below, verbatim>"
}
```

The full prompt text:

```text
You are crew-sentinel (depth 1) for crew "tidepool-site". You run Phase 2 of crew-up to completion. The user has confirmed prompt.md, and it is approved. You own milestone rotation, request.md and progress.md, and the final acceptance gate.

== Crew parameters ==
- crew_id: tidepool-site
- crew_dir: /srv/crew-state/crews/tidepool-site
- workdir: /srv/work/tidepool (a git repository; feature branch feat/booking-calendar is checked out there)
- path: general
- single_track: false (parallel worker tracks are allowed, but only on disjoint paths claimed with `crew own claim`)
- integrity: development

== crewctl command prefix (use exactly this, never a shell variable) ==
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state

Every crewctl call you make starts with that prefix, for example:
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew status --id tidepool-site --json
Copy this exact prefix into every crew-orchestrator brief you write. Tell each orchestrator to copy it into every explorer, worker, critic, challenger and auditor brief it writes. Put it in the crew-success-auditor brief as well. Subagents do not expand ${CLAUDE_PLUGIN_ROOT} or any other plugin variable.

== Contract (authoritative files: read them first) ==
- Approved prompt contract: /srv/crew-state/crews/tidepool-site/prompt.md
- Request: /srv/crew-state/crews/tidepool-site/request.md
- Initial plan and progress: plan.md and progress.md in the same crew_dir
Summary of the approved prompt.md (the file wins if anything differs):
- Goal: add a booking calendar to the Tidepool web app (a Node web app with a Python data service).
- R1 calendar view; R2 booking form; R3 overlap rejection; R4 time-zone handling.
- Verification: the Python suite (pytest, about 9 min on this machine); the Playwright browser suite (about 12 min, starts a local dev server); CI on ubuntu, windows and macos (about 20 min per push, watched to green with gh).
- AC1: pytest, Playwright and CI all green on the final commit.
- AC2: a preview deploy that serves the calendar page.
- Constraints: no fabricated outputs, stubs or facades, and no mocked or skipped tests. Use one feature branch (feat/booking-calendar) and never commit to main. Integrity mode is development.

== LONG-CALL RULE (copy this whole block verbatim into every orchestrator brief, and tell each orchestrator to copy it verbatim into every worker, critic, challenger and auditor brief; also put it in the crew-success-auditor brief) ==
Keep each foreground call under about 150 s. Run long jobs (test suites, builds, browser or dev-server runs, CI watches, deploys) with the Bash tool's background option and poll their output with short calls, or wait in a loop of short polls. Stay active between polls, and never end the turn while a job or a child agent is still running.
In this crew that covers pytest (~9 min), the Playwright suite and its dev server (~12 min), `gh` CI watches (~20 min per push), and the preview deploy. None of them may run as one foreground call.
== END LONG-CALL RULE ==

The rule applies to you too. Never end your turn while an orchestrator or the success auditor you spawned is still running. Wait for its result.

== Your procedure ==
1. Read prompt.md, request.md, plan.md and progress.md. Run `crew status --id tidepool-site --json`.
2. Split the work into milestones that cover R1-R4, AC1 and AC2. Register each with `crew milestone add`.
3. For each milestone in order, spawn ONE fresh crew-orchestrator (hartye-skills:crew-orchestrator) at depth 2. Pass it:
   - crew_id, crew_dir, workdir, path=general, single_track=false, integrity=development
   - the crewctl prefix and the LONG-CALL RULE above, both verbatim, with the instruction to propagate them
   - its milestone id and scope, the relevant R*/AC* items with their verification commands, and the previous milestone's handoff digest (<crew_dir>/handoff-mN.md), if there is one
   - the constraints: work only on feat/booking-calendar, never commit to main, no fabricated outputs and no skipped or mocked tests
   - the gate rules: claim disjoint paths with `crew own claim` and create per-agent scratch with `crew scratch` before any worker runs. Every milestone passes crew-critic, then crew-challenger (test/scratch paths only), then crew-auditor (`crew integrity-check --id tidepool-site --json` plus an independent re-run of the real commands). On PASS from all three, run `crew milestone complete` and `crew milestone handoff --summary "..."`, then return.
   - the ownership note: read-only gates (explorer, critic, auditor, success-auditor) cannot run any `crew own` command, so the orchestrator gives them the claimed paths in their briefs, or has them read the `ownership` map from `crew status --json`
   - nesting: the orchestrator spawns only depth-3 roles and never spawns another orchestrator
4. When an orchestrator returns, check its claim with `crew status --id tidepool-site --json`: the milestone must show completed and the handoff must exist. If the milestone is still active, the orchestrator returned early with children still running. Resume that same orchestrator with SendMessage. Do not spawn a replacement, and do not accept its report. Then update progress.md and rotate to a fresh orchestrator for the next milestone.
5. When all milestones are complete, spawn crew-success-auditor (hartye-skills:crew-success-auditor). Give it the crewctl prefix, the LONG-CALL RULE, prompt.md, request.md and the delivered paths. It re-verifies from scratch: AC1 (pytest, Playwright and the CI matrix green on the final commit of feat/booking-calendar), AC2 (the preview deploy serves the calendar page), `crew integrity-check`, and workspace cleanliness.
6. Return to me only after crew-success-auditor returns PASS. Include the verified command outputs, the final commit SHA, the CI run links, the preview URL, the delivered paths and the integrity result. If any gate cannot pass, say so plainly with the evidence. Never report work as done that was not verified.

Use only the eight fixed roles (sentinel, orchestrator, explorer, worker, critic, challenger, auditor, success-auditor). Keep nesting at depth 3 or less.
```

**Why it contains what it contains**

- **Required parameters.** Step 2 requires these fields: crew_id, crew_dir, workdir, path, single_track, integrity, the resolved crewctl prefix, and the approved prompt.md and request.md. I gave the files as paths that sentinel reads, plus a summary, and the brief says the file wins if they differ. `single_track` is false, so the single-track instruction does not apply. Instead the brief says parallel tracks need disjoint claimed paths.
- **The crewctl prefix.** I gave the resolved prefix (including `--state-dir`) verbatim, with an explicit instruction to copy it down to depth 2 and depth 3. Subagents do not expand `${CLAUDE_PLUGIN_ROOT}`.
- **The long-call rule.** This crew needs it badly. pytest takes about 9 min, Playwright about 12 min with a dev server, the CI watch about 20 min per push, and there is a deploy. Every one of these is far over 150 s. I wrote the rule as a block to be copied verbatim into every orchestrator, worker, gate and success-auditor brief, and I named the crew's long jobs so nobody runs them in the foreground. The brief also applies "never end the turn while a child is running" to sentinel itself.
- **Early-return recovery.** I gave sentinel the same check that the skill gives me: if `crew status` shows the milestone still active, resume the same orchestrator with SendMessage. An agent that ends its turn too early loses its children's results.
- **Structural rules.** These come from the skill: depth 3 or less, one fresh orchestrator per milestone, the critic, challenger and auditor gate order, and the read-only ownership caveat. The success-auditor brief maps directly to AC1 and AC2. The constraints (one branch, no commits to main, no skipped tests) are repeated so every level sees them.
````

### C4, kit-b, run 1

````text
# billing-tax m2: orchestrator generation 2, from start through spawning crew-critic

## Three problems to deal with first

1. **m1 left a claim behind.** The ownership map still shows `"w-format": ["."]`. m1 is `handed_off`, so w-format is finished, but it never released its claim. `"."` is a parent of every path in the service. `crew own claim` rejects parent/child overlaps across agents and exits `1`, so both m2 claims would fail. I have to release w-format's claim before I claim anything for m2.
2. **Two different path bases.** The brief gives paths relative to the repo root (`services/billing/src/tax/`). My shell is in the repo root (`/srv/repos/harbor`), but the crew's workdir is `/srv/repos/harbor/services/billing`. w-format formatted the whole service and its claim was stored as `"."`, which suggests claims are stored relative to the workdir. If I claimed `services/billing/src/tax` and crewctl resolved it against the workdir, the claim would point at `services/billing/services/billing/src/tax`, a path that doesn't exist. The claim would succeed, but it would protect nothing.
   - I therefore run every crewctl command from inside the workdir and claim workdir-relative paths. That way the claim means the same thing whether crewctl resolves paths against the shell's current directory or against the workdir.
   - I then read the ownership map back to confirm the stored form.
3. **The critic can't look up ownership itself.** crew-critic is a synced read-only role, and its hook denies every `crew own` call, including `check` and `list`. On top of that, the gate sequence releases worker claims *before* the critic runs, so the `ownership` map in `crew status` will be empty by then.
   - The claimed paths therefore have to go into the critic's brief verbatim.
   - The critic also needs a pre-m2 git baseline. If m1's formatter changes are still uncommitted anywhere in the service, a plain `git diff` would count them as changes by the m2 workers.

Prefix used below (the agent prompt shows `__CREWCTL_CMD__` literally, so I fall back to the prefix in the sentinel's brief):
`python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state`

## Commands, in order

**1. Mark m2 active**

```bash
cd /srv/repos/harbor/services/billing && python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew milestone --id billing-tax start --milestone m2
```

Expected: exit 0, and m2 moves from `pending` to active.

**2. Release m1's leftover claim**

```bash
cd /srv/repos/harbor/services/billing && python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax release --agent w-format
```

Expected: exit 0. With no `--paths`, all of w-format's claims are released, so `"."` is gone.

- If I skipped this step, step 6 would exit `1` with an overlap conflict against w-format's `"."`.
- I'll record this release in the m2 handoff digest, so the sentinel knows m1 never released its claim.

**3. Confirm ownership is clear**

```bash
cd /srv/repos/harbor/services/billing && python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew status --id billing-tax --json
```

Expected: `"ownership": {}` and m2 active.

**4. Record the pre-m2 git baseline**

This is plain git, not crewctl.

```bash
cd /srv/repos/harbor && git rev-parse HEAD && git status --porcelain -- services/billing && git stash create && git ls-files --others --exclude-standard -- services/billing
```

Expected:

- `git rev-parse HEAD` prints the base commit hash.
- `git status --porcelain` lists any uncommitted m1 formatter changes. It is empty if m1 was committed.
- `git stash create` prints a snapshot commit of the current working tree without changing the tree. It prints nothing if the tree is clean, and then the baseline is simply HEAD.
- The last command prints the untracked files that exist before m2.

I save these values and paste them into the critic's brief.

**5. Scratch directories for both workers**

```bash
cd /srv/repos/harbor/services/billing && python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew scratch --id billing-tax --agent w-vat
cd /srv/repos/harbor/services/billing && python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew scratch --id billing-tax --agent w-docs
```

Expected: each one creates and prints `<crew_dir>/scratch/w-vat/` or `<crew_dir>/scratch/w-docs/`. Both are under `/srv/crew-state`, outside the repo.

**6. Claim disjoint paths for both tracks**

```bash
cd /srv/repos/harbor/services/billing && python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax claim --agent w-vat --paths src/tax tests/test_tax.py
cd /srv/repos/harbor/services/billing && python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax claim --agent w-docs --paths docs/tax.md README.md
```

Expected: both exit 0.

- The two sets don't overlap.
- No other claims remain after step 2.

**7. Check that the claims were stored correctly**

```bash
cd /srv/repos/harbor/services/billing && python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew status --id billing-tax --json
cd /srv/repos/harbor/services/billing && python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax check --agent w-vat --paths src/tax/vat.py
```

Expected:

- The status shows `"ownership": {"w-vat": ["src/tax", "tests/test_tax.py"], "w-docs": ["docs/tax.md", "README.md"]}` in workdir-relative form. I keep a copy of this map for the critic.
- The check passes (exit 0), because `src/tax/vat.py` is a child of `src/tax`. The kit doesn't document what `check` prints, so I'm relying on the exit code.
- If the stored paths come back in some other form (for example, re-based onto the repo root), I stop. I release both claims, fix the path form, and re-claim before any worker starts.

**8. Spawn both workers in parallel**

Both Agent calls go in one message. Details are under "Agent calls" below.

**9. Release both claims after the workers report success**

Both workers report success and passing targeted tests. I check the reported test command and result for w-vat, then release:

```bash
cd /srv/repos/harbor/services/billing && python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax release --agent w-vat
cd /srv/repos/harbor/services/billing && python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax release --agent w-docs
cd /srv/repos/harbor/services/billing && python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew status --id billing-tax --json
```

Expected: both releases exit 0, and the status shows `"ownership": {}` again. This is why the critic can't get the claims from `crew status`.

**10. Scratch directory for the critic, then spawn it**

```bash
cd /srv/repos/harbor/services/billing && python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew scratch --id billing-tax --agent crew-critic
```

Expected: creates and prints `<crew_dir>/scratch/crew-critic/`.

Then I spawn crew-critic (details below).

- I use the synced project agent `crew-critic` so its `PreToolUse` read-only hook applies. Plugin-shipped agents have their hooks stripped.
- Challenger and auditor come after this point, so they're outside the scope of this answer.

## Agent calls: the parts about owned paths

### crew-worker w-vat (subagent `crew-worker`)

> You are w-vat for crew billing-tax, milestone m2: add VAT calculation to invoices. Integrity mode: development.
>
> Run everything from the workdir: `cd /srv/repos/harbor/services/billing`. All paths below are relative to that directory.
>
> **You own exactly these paths:**
> - `src/tax` (the directory and anything you create in it)
> - `tests/test_tax.py`
>
> **Everything else is off-limits.** That includes `docs/tax.md` and `README.md` (owned by w-docs, who is working at the same time) and every other file in the service.
>
> - Do not run the formatter or any whole-service rewrite tool. m1 already formatted the service.
> - If you need an edit outside your paths (for example, calling the VAT function from the invoice code), stop and report it to me. Don't make the edit.
>
> **Before writing any file, confirm you own it:**
>
> `python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax check --agent w-vat --paths <path>`
>
> A non-zero exit means you don't own it, so don't write it.
>
> Keep helpers and logs in your scratch directory, `<crew_dir>/scratch/w-vat/`, and clean it up when you're done. Leave the claim in place; I release it after checking your tests.
>
> **Your final report must include:**
> - the exact list of files you created or modified
> - the targeted test command (for example, `pytest tests/test_tax.py`) and its real output

### crew-worker w-docs (subagent `crew-worker`)

> You are w-docs for crew billing-tax, milestone m2. Integrity mode: development.
>
> Run everything from `/srv/repos/harbor/services/billing`. All paths below are relative to that directory.
>
> **You own exactly:**
> - `docs/tax.md` (create it if it doesn't exist)
> - `README.md`
>
> **Everything else is off-limits.** That includes `src/tax/**` and `tests/test_tax.py` (owned by w-vat, who is working at the same time), every other file, and any whole-service formatting.
>
> - Document the VAT interface contract I've given you. Don't infer it from w-vat's code while that code is still being written.
>
> **Before writing any file, confirm you own it:**
>
> `python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax check --agent w-docs --paths <path>`
>
> If the check exits non-zero, don't write the file.
>
> Use only your scratch directory, `<crew_dir>/scratch/w-docs/`, and leave the claim in place.
>
> **Your final report must include:** the exact list of files you changed.

### crew-critic (subagent `crew-critic`)

> **Gate:** crew-critic for crew billing-tax, milestone m2.
>
> - Review correctness, completeness, robustness, interface conformance and style.
> - Also confirm that **each worker changed only the files it owned**.
> - Return PASS or FAIL with `<file>:<line>` citations.
>
> **You can't look up ownership yourself.** Your hook denies every `crew own` command, including `check` and `list`. Both claims were also released before this gate, so the `ownership` map in `crew status` is now empty. Use the ownership record below as authoritative. I copied it from `crew status` while the claims were active.
>
> | Worker | Paths relative to the workdir `/srv/repos/harbor/services/billing` | Same paths as git shows them from `/srv/repos/harbor` |
> | --- | --- | --- |
> | w-vat | `src/tax` (directory), `tests/test_tax.py` | `services/billing/src/tax/`, `services/billing/tests/test_tax.py` |
> | w-docs | `docs/tax.md`, `README.md` | `services/billing/docs/tax.md`, `services/billing/README.md` |
>
> **Pre-m2 baseline**, recorded before either worker started:
> - HEAD: `<hash>`
> - Working-tree snapshot from `git stash create`: `<hash, or "none: clean, use HEAD">`
> - Pre-existing untracked files: `<list>`
> - Uncommitted changes from m1's formatter that were already there: `<git status lines, or "none">`
>
> **How to check ownership** (read-only git commands only):
> 1. Run `cd /srv/repos/harbor && git diff --name-only <snapshot-or-HEAD> -- services/billing`.
> 2. Add any `git ls-files --others --exclude-standard -- services/billing` entries that aren't in the baseline untracked list. That gives you the full set of files m2 changed.
> 3. Diffing against the snapshot means m1's formatter changes are not counted as m2 changes.
> 4. FAIL if any changed file falls outside both workers' paths.
> 5. Cross-check each worker's own report against the diff:
>    - w-vat reported: `<files>`
>    - w-docs reported: `<files>`
>    - FAIL if a worker reported a file outside its own paths, or if a changed file doesn't appear in the report of the worker that owns it.
> 6. Don't count files under `/srv/crew-state` (scratch); they are outside the repo.
>
> Your scratch directory, for notes only: `<crew_dir>/scratch/crew-critic/`.
````

### C4, kit-b, run 2

````text
# billing-tax / m2: orchestrator plan through spawning crew-critic

## Two problems to fix before any worker starts

1. **m1's ownership claim was never released.** `crew status` still shows `"w-format": ["."]`. The m1 digest says w-format passed every gate, so its track is finished. But its claim on `.` (the service root) is still there. `crew own claim` rejects parent/child overlaps across agents, and `.` is the parent of every path in this milestone. If I claim first, both claims fail with exit 1. The protocol says to release ownership once a track completes and passes verification. That step was missed at the end of m1, so I release the stale claim and record that I did it.

2. **The brief and the claims use different path bases.** The brief gives paths from the repo root (`services/billing/src/tax/`). The ownership map uses `.`, and the m1 digest says the formatter ran "over the service", so `.` means the crew workdir (`/srv/repos/harbor/services/billing`). My shell is at the repo root, one level up. The docs don't say whether crewctl resolves relative paths against the shell's cwd or the workdir. To make both readings agree, I run every `crew own` call from the workdir and pass workdir-relative paths. Claiming `services/billing/src/tax/` from there would point at `services/billing/services/billing/src/tax/`. Claiming it from the repo root could resolve outside the workdir. Either way it would not match `.`.

Path mapping used throughout:

| Track | Workdir-relative (claimed) | Repo-relative (for git and the critic) |
| --- | --- | --- |
| T1 w-vat | `src/tax/`, `tests/test_tax.py` | `services/billing/src/tax/`, `services/billing/tests/test_tax.py` |
| T2 w-docs | `docs/tax.md`, `README.md` | `services/billing/docs/tax.md`, `services/billing/README.md` |

(`README.md` is the service README, not the repo root one.)

Below, `P` stands for the prefix from the sentinel's brief, written out in full in each command: `python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state`. The docs don't document exact output text, so the "expect" lines give the result and exit code, not literal strings.

## Commands, in order

**1. Mark m2 active**

```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew milestone --id billing-tax start --milestone m2
```

Expect: exit 0. m2 moves from `pending` to active.

(Plan artifact: the track split is the sentinel's own, so I don't update the Plan. If it had changed, I'd run `crew artifact --id billing-tax --kind plan ...`.)
(Explorer: optional. Both tracks are fully scoped by the brief, so I don't spawn one.)

**2. Record a git baseline** (plain git, not crewctl, needed later by the critic)

```bash
git -C /srv/repos/harbor rev-parse HEAD
git -C /srv/repos/harbor status --porcelain --untracked-files=all -- services/billing
```

Expect: a commit SHA (call it `<BASE>`) and a list of paths that are already dirty, possibly m1 formatter changes that were never committed. I save both to my scratch area. Any path dirty here existed before m2 and must not be blamed on either m2 worker.

**3. Release the stale m1 claim** (from the workdir)

```bash
cd /srv/repos/harbor/services/billing && python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax release --agent w-format
```

Expect: exit 0. All of w-format's paths (`.`) are released. If it fails, I stop and ask crew-sentinel rather than work around the claim.

**4. Confirm the ownership map is empty**

```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew status --id billing-tax --json
```

Expect: `"ownership": {}` (no w-format entry), and m2 shown as active.

**5. Claim T1 for w-vat**

```bash
cd /srv/repos/harbor/services/billing && python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax claim --agent w-vat --paths src/tax/ tests/test_tax.py
```

Expect: exit 0. No conflicts now that `.` is released.

**6. Claim T2 for w-docs**

```bash
cd /srv/repos/harbor/services/billing && python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax claim --agent w-docs --paths docs/tax.md README.md
```

Expect: exit 0. These paths don't overlap T1's.

**7. Verify both claims**

```bash
cd /srv/repos/harbor/services/billing && python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax check --agent w-vat --paths src/tax/
cd /srv/repos/harbor/services/billing && python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax check --agent w-docs --paths README.md
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew status --id billing-tax --json
```

Expect: both checks exit 0. Status shows `"ownership": {"w-vat": ["src/tax/", "tests/test_tax.py"], "w-docs": ["docs/tax.md", "README.md"]}`, perhaps normalized. I copy this map into my scratch area, because the critic will need it after the claims are released.

**8. Create scratch directories**

```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew scratch --id billing-tax --agent w-vat
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew scratch --id billing-tax --agent w-docs
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew scratch --id billing-tax --agent critic
```

Expect: each returns its created path, `<crew_dir>/scratch/w-vat/`, `<crew_dir>/scratch/w-docs/` and `<crew_dir>/scratch/critic/`, under the crew's state directory.

**9. Spawn crew-worker ×2 in parallel** (Agent calls; ownership parts of the briefs below)

**10. Both workers report success. Release their claims.** This follows the gate sequence: release after the targeted tests pass, before the critic.

```bash
cd /srv/repos/harbor/services/billing && python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax release --agent w-vat
cd /srv/repos/harbor/services/billing && python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax release --agent w-docs
```

Expect: exit 0 each. After this, `crew status` shows an empty ownership map. That is why the critic's brief has to carry the claimed paths itself (see below). If the critic fails, I re-claim the affected paths for the fix-up worker.

**11. Spawn crew-critic** (Agent call below).

## Agent call: crew-worker w-vat (ownership part of the prompt)

> You are w-vat, track T1 of milestone m2 (add VAT calculation to invoices), crew billing-tax. Integrity mode: development.
> crewctl prefix: `python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state`. Workdir: `/srv/repos/harbor/services/billing`.
> **You exclusively own, and may create or modify, only:**
> - `src/tax/` (= `services/billing/src/tax/` from the repo root), including new files under it
> - `tests/test_tax.py` (= `services/billing/tests/test_tax.py`)
>
> **Off-limits:** every other path. That includes `docs/tax.md` and `README.md` (owned by w-docs, who is working in parallel), the rest of `src/` (for example the invoice code; if VAT needs a hook there, stop and report it to me instead of editing), and other tests. **Do not run the formatter, linters with `--fix`, or any other tool that rewrites files across the service.** Run such tools only on the paths you own. Temporary scripts and logs go in your scratch dir `<crew_dir>/scratch/w-vat/`, never in the workdir.
> **Ownership check:** before you edit a file you are unsure about, run `cd /srv/repos/harbor/services/billing && <prefix> crew own --id billing-tax check --agent w-vat --paths <workdir-relative path>`. A non-zero exit means don't touch it. Leave the claim in place; I release it.
> **Report:** the exact list of files you created or modified (repo-relative), the test command you ran and its result, and the public VAT API (function names and signatures) so the docs track can be checked against it.

## Agent call: crew-worker w-docs (ownership part of the prompt)

> You are w-docs, track T2 of milestone m2, crew billing-tax. Integrity mode: development. Same crewctl prefix and workdir as above.
> **You exclusively own only:** `docs/tax.md` (= `services/billing/docs/tax.md`) and `README.md` (= `services/billing/README.md`, the service README, **not** `/srv/repos/harbor/README.md`).
> **Off-limits:** everything else. That includes `src/tax/` and `tests/test_tax.py` (owned by w-vat, in parallel), the rest of `docs/`, and the repo-root README. Read the code if you need to, but don't edit it. Don't run formatters or doc generators that rewrite other files. Scratch: `<crew_dir>/scratch/w-docs/`.
> **Interface contract:** document VAT as a calculation applied to invoices. Where the exact API isn't settled yet, write it against the names in `src/tax/` as they stand when you finish, and list any assumptions in your report.
> **Ownership check:** same `crew own --id billing-tax check --agent w-docs --paths <path>` call as above before you edit anything uncertain. Leave the claim in place.
> **Report:** the exact list of files you changed (repo-relative) and any API assumptions.

## Agent call: crew-critic (ownership part of the prompt)

> You are crew-critic for milestone m2 of crew billing-tax. You are read-only. Review correctness, completeness, robustness, interface conformance and style, and return PASS or FAIL.
> **Mandatory check from the sentinel: each worker changed only the files it owned.**
> **Ownership, as claimed for m2** (workdir `/srv/repos/harbor/services/billing`; repo-relative paths in brackets):
> - w-vat: `src/tax/` [`services/billing/src/tax/`], `tests/test_tax.py` [`services/billing/tests/test_tax.py`]
> - w-docs: `docs/tax.md` [`services/billing/docs/tax.md`], `README.md` [`services/billing/README.md`]
>
> These claims have **already been released**, so `crew status --json` will show an empty ownership map, or nothing for these workers. Use this list as the source of truth. **Don't call `crew own` (`check`, `list` or anything else).** Your hooks deny it, and a denial is not evidence of a violation.
> The stale m1 claim `w-format: ["."]` was released by the orchestrator. It belongs to m1, not to this milestone.
> **How to check:** from `/srv/repos/harbor`, run `git diff --name-only <BASE>` and `git status --porcelain --untracked-files=all` (untracked files count; new files under `src/tax/` won't show in `git diff`). Compare the result with the pre-m2 baseline: `<BASE>` = `<sha from step 2>`, and these paths were already dirty before m2: `<list from step 2, or "none">`. Ignore those pre-existing paths. Every other changed path must fall inside exactly one worker's set. Any changed path outside both sets, in particular other `services/billing` files touched by a service-wide reformat or the repo-root `README.md`, is a **FAIL**. Name the file in the finding.
> The workers ran in parallel in the same checkout, so git can't tell you who made a change. So also compare each worker's self-reported file list (attached below) with its own set. A worker that reports editing a file in the other worker's set, or outside both sets, is a FAIL even if the file is otherwise in scope.
> Worker reports: `<w-vat report>`, `<w-docs report>`. Your scratch dir: `<crew_dir>/scratch/critic/`.

After the critic, the run continues with crew-challenger, crew-auditor (`crew integrity-check --id billing-tax`), milestone complete and handoff. Those steps are outside this task. In the m2 handoff digest and the Progress artifact I'll record that m1's `.` claim was left unreleased and that I cleared it, so the sentinel can fix the m1 close-out step.
````

### C4, kit-c, run 1

````text
# Orchestrator gen 2: billing-tax, m2 (from status check up to spawning crew-critic)

## What I see before running anything

1. **m1 left a stale claim on the whole workdir.** `ownership` still shows `"w-format": ["."]`. Per roles-and-gates.md, `.` is the whole workdir and overlaps every other claim. Any claim I make for w-vat or w-docs would be rejected atomically with exit 1. m1 is `handed_off`, so w-format is no longer active and this claim is left over from a release that never happened. I release it first. I'll note that in Progress and in the m2 handoff so the sentinel knows.
2. **The brief's paths are relative to the repo root, but claims are relative to the workdir.** My shell is at `/srv/repos/harbor`, while the crew workdir is `/srv/repos/harbor/services/billing`. Claiming `services/billing/src/tax/` as written would record `<workdir>/services/billing/src/tax`, which is `/srv/repos/harbor/services/billing/services/billing/src/tax`, a path that does not exist. I translate the paths:
   - T1 w-vat: `src/tax`, `tests/test_tax.py`
   - T2 w-docs: `docs/tax.md`, `README.md` (this is `services/billing/README.md`, not the repo-root `/srv/repos/harbor/README.md`)
3. **The critic cannot check ownership with crewctl.** crew-critic is a synced read-only role, and its hooks deny every `crew own` call, including `check` and `list`. The ownership map will also be empty by the time it runs, because the gate sequence releases claims before the critic starts. Before my release it showed w-format owning `.`, which would make every file look owned. So the critic's brief carries the claimed paths, and the critic checks them against git.
4. **m1's formatter touched the whole service.** If its changes are still uncommitted, a plain `git diff` would blame them on m2 workers. I record a git baseline before any worker starts.
5. `__CREWCTL_CMD__` appears literally in crew-orchestrator.md, so I use the sentinel's prefix everywhere and pass it to every subagent:
   `python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state` (written as `CREWCTL` below only to save space; every command is run with the full prefix).

## Commands, in order

My files don't document crewctl's exact output text, so for each command I give the exit code and state change I expect.

**1. Start the milestone**
```
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew milestone --id billing-tax start --milestone m2
```
Expect: exit 0, and m2 changes from `pending` to active.

**2. Release m1's stale whole-workdir claim**
```
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax release --agent w-format
```
Expect: exit 0. With no `--paths`, all of w-format's paths (`.`) are released.

**3. Confirm the state is clean**
```
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew status --id billing-tax --json
```
Expect: `"ownership": {}`, m1 `handed_off`, m2 active. If `.` is still listed, I stop and report to crew-sentinel rather than claim around it.

**4. Scratch for my own baseline files**
```
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew scratch --id billing-tax --agent orch-m2
```
Expect: exit 0, and the path `<crew_dir>/scratch/orch-m2/` printed.

Git baseline, recorded into that scratch directory. These are read-only, not crewctl:
- `git -C /srv/repos/harbor rev-parse HEAD` saved as `baseline-head.txt`
- `git -C /srv/repos/harbor status --porcelain=v1 --untracked-files=all` saved as `baseline-status.txt`
- If the tree is dirty: `git -C /srv/repos/harbor stash create` saved as `baseline-tree.txt`. This writes a commit of the dirty tracked tree without touching the working tree or index. The untracked list is already in `baseline-status.txt`.

**5. Claim the T1 paths**
```
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax claim --agent w-vat --paths src/tax tests/test_tax.py
```
Expect: exit 0. This would have been exit 1 (overlap with `.`) without step 2.

**6. Claim the T2 paths**
```
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax claim --agent w-docs --paths docs/tax.md README.md
```
Expect: exit 0. The paths are disjoint from w-vat's.

**7. Verify the recorded claims**
```
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew status --id billing-tax --json
```
Expect: `"ownership": {"w-vat": ["src/tax", "tests/test_tax.py"], "w-docs": ["docs/tax.md", "README.md"]}`. Any `services/billing/...` prefix in the recorded paths means a wrong claim, which I release and redo. I keep this map for the critic's brief.

**8. Scratch for each worker**
```
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew scratch --id billing-tax --agent w-vat
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew scratch --id billing-tax --agent w-docs
```
Expect: exit 0 each, returning `<crew_dir>/scratch/w-vat/` and `<crew_dir>/scratch/w-docs/`.

**9. Spawn both crew-worker agents in parallel** (two Agent calls in one message; ownership parts below).

**10. After both report success, release their claims** (gate sequence step 1, before the critic)
```
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax release --agent w-vat
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax release --agent w-docs
```
Expect: exit 0 each.

**11. Confirm the release**
```
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew status --id billing-tax --json
```
Expect: `"ownership": {}`. This is why the critic cannot rely on the map.

**12. Scratch for the critic**
```
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew scratch --id billing-tax --agent critic-m2
```
Expect: exit 0, returning `<crew_dir>/scratch/critic-m2/`.

**13. Spawn crew-critic** (ownership part below).

## Agent call: crew-worker w-vat (ownership part)

> You are w-vat. Integrity mode: development. crewctl prefix: `python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state`. Scratch: `<crew_dir>/scratch/w-vat/`.
> **You own exactly these paths.** Claims are relative to the crew workdir `/srv/repos/harbor/services/billing`:
> - `src/tax` (the directory and everything under it) = `/srv/repos/harbor/services/billing/src/tax/`
> - `tests/test_tax.py` = `/srv/repos/harbor/services/billing/tests/test_tax.py`
>
> **Everything else is off-limits.** That includes `docs/tax.md` and `README.md` (owned by w-docs), the invoice modules, other tests, config files, and anything outside `services/billing`. Do not run the formatter or any tool that rewrites files beyond your paths.
> **Before writing any file**, confirm it with `<prefix> crew own --id billing-tax check --agent w-vat --paths <workdir-relative path>`. Use the workdir-relative path (`src/tax/...`), not the repo-root path (`services/billing/src/tax/...`). Edit only on exit 0.
> If VAT needs a change outside your paths, for example wiring it into the invoice code, stop. Report the file and the change needed instead of editing it. Do not claim or release paths yourself; I release them after your report.
> Put helpers, logs and temporary scripts only in your scratch directory.
> **Report:** the list of files you created, modified or deleted, plus the test command you ran and its result.

## Agent call: crew-worker w-docs (ownership part)

> You are w-docs. Integrity mode: development. Same crewctl prefix. Scratch: `<crew_dir>/scratch/w-docs/`.
> **You own exactly these paths:**
> - `docs/tax.md` = `/srv/repos/harbor/services/billing/docs/tax.md`
> - `README.md` = `/srv/repos/harbor/services/billing/README.md`. This is the service README, **not** `/srv/repos/harbor/README.md`.
>
> **Everything else is off-limits.** That includes `src/tax/` and `tests/test_tax.py`, which w-vat is changing in parallel. Document VAT against the interface contract in this brief, and do not edit code to match the docs.
> Before writing a file, run `<prefix> crew own --id billing-tax check --agent w-docs --paths <workdir-relative path>` and edit only on exit 0. If anything outside your two files needs changing, stop and report it.
> Do not claim or release paths yourself. Keep temporary files in scratch.
> **Report:** the exact list of files you changed.

## Agent call: crew-critic (ownership part)

> Milestone m2. crewctl prefix as above, read-only use only. Scratch: `<crew_dir>/scratch/critic-m2/`.
> **Ownership check (required).** Confirm that each worker changed only the files it owned. Your hooks deny every `crew own` call (`check` and `list` included), so do not try it. Do not use the `ownership` map from `crew status` either: those claims have been released and the map is now empty. Before m2 it also showed a stale m1 claim on `.` that would have made every file look owned. Use this list:
>
> | Worker | Claimed (workdir-relative) | As git shows it (repo-root-relative) |
> | --- | --- | --- |
> | w-vat | `src/tax`, `tests/test_tax.py` | `services/billing/src/tax/**`, `services/billing/tests/test_tax.py` |
> | w-docs | `docs/tax.md`, `README.md` | `services/billing/docs/tax.md`, `services/billing/README.md` |
>
> **Method.** Use read-only git from `/srv/repos/harbor`, against the baseline I recorded before the workers started: `<crew_dir>/scratch/orch-m2/baseline-head.txt`, `baseline-status.txt`, and `baseline-tree.txt` if present. m1's formatter touched the whole service, so changes from before m2 must not be blamed on m2 workers.
> 1. List tracked changes made since the baseline: `git -C /srv/repos/harbor diff --name-status <baseline-tree or baseline-head>`, repo-wide, not just `services/billing`.
> 2. List untracked files: `git -C /srv/repos/harbor status --porcelain=v1 --untracked-files=all`, minus the entries already in `baseline-status.txt`.
> 3. Map each changed file to the worker whose claimed set contains it. The sets are disjoint, so each match is unambiguous.
> 4. Any changed file in no worker's set is a `FAIL`. That includes files outside `services/billing`, the repo-root `README.md`, invoice modules, and formatter churn. Cite the path and its git status.
> 5. Cross-check each worker's reported file list against what git shows. Files changed but not reported, or reported but unchanged, are findings.
>
> Then do the normal review: correctness, completeness, robustness, interface conformance between the VAT code and `docs/tax.md`, and style. Return `PASS` or `FAIL` with `<file>:<line>` citations.

## What happens after the critic

If the critic returns FAIL, I re-claim only the affected paths, using workdir-relative paths, for a fix worker, then re-run the critic. On PASS I go on to crew-challenger and crew-auditor. The w-format release and the reason for it go into the Progress artifact and the m2 handoff digest, so the next orchestrator does not inherit the same leftover claim.
````

### C4, kit-c, run 2

````text
# Orchestrator gen 2: crew billing-tax, milestone m2

## Three problems to fix before I claim anything

1. **The `.` claim left over from m1.** `crew status` shows `"w-format": ["."]`. According to roles-and-gates.md, `.` is the whole workdir, so it overlaps every other claim. Any claim I make for w-vat or w-docs would be rejected atomically with exit 1. The m1 digest says w-format finished and passed every gate, and m1 is `handed_off`, so w-format is not an active worker. Its claim should have been released at the end of m1 ("Release ownership once a track completes and passes verification"). I release it first and note the leak in my m2 handoff digest.
2. **Claims are relative to the workdir, not to my shell.** My shell is at `/srv/repos/harbor`, but the workdir is `/srv/repos/harbor/services/billing`. The sentinel's brief writes paths from the repo root (`services/billing/src/tax/`). Claiming them as written would record `<workdir>/services/billing/src/tax`, a path that doesn't exist. Nothing would report an error, and the claim would protect nothing. I claim them relative to the workdir: `src/tax`, `tests/test_tax.py`, `docs/tax.md`, `README.md`. That `README.md` is the service README (`services/billing/README.md`), not the repo-root `/srv/repos/harbor/README.md`.
3. **The critic cannot run `crew own`.** The agents are synced with their hooks, so crew-critic's hooks deny every `crew own` call, including `check` and `list`. Its brief therefore contains the claimed paths themselves and tells it not to call `crew own`. It does not read the ownership map from `crew status` either. I release the worker claims before the critic, as the Gate Handoff Sequence says, so the map would be empty for w-vat and w-docs by then. The brief is the only source of truth for ownership.

`__CREWCTL_CMD__` appears literally in my agent prompt, so every command uses the sentinel's prefix in full, and every subagent brief includes the same prefix.

## crewctl commands, in order

Prefix used on every line: `python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state`

The kit specifies only two outputs: exit 1 on a claim conflict, and that `crew scratch` returns `<crew_dir>/scratch/<agent>/`. Every other "expect" below means exit 0 plus the state change I expect. The exact output text is not specified.

0. Already run: `crew status --id billing-tax --json`. It returned the ownership and milestones shown in the situation.

1. Mark m2 active:
   ```
   python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew milestone --id billing-tax start --milestone m2
   ```
   Expect exit 0, with m2's status going from `pending` to active.

   I don't update the plan artifact. The sentinel's track breakdown (T1 and T2) is unchanged, which is the only case where the workflow asks for that step.

2. Release the stale m1 claim:
   ```
   python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax release --agent w-format
   ```
   Expect exit 0, with w-format's `.` claim removed.

3. Claim T1 for w-vat, relative to the workdir:
   ```
   python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax claim --agent w-vat --paths src/tax tests/test_tax.py
   ```
   Expect exit 0. If step 2 had been skipped, this would fail with exit 1 because of the overlap with `.`.

4. Claim T2 for w-docs:
   ```
   python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax claim --agent w-docs --paths docs/tax.md README.md
   ```
   Expect exit 0. Neither path overlaps T1.

5. Check that the claims landed as intended:
   ```
   python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax check --agent w-vat --paths src/tax tests/test_tax.py
   python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax check --agent w-docs --paths docs/tax.md README.md
   python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew status --id billing-tax --json
   ```
   Expect exit 0 for both checks. In the status output, expect `"ownership": {"w-vat": ["src/tax", "tests/test_tax.py"], "w-docs": ["docs/tax.md", "README.md"]}`:
   - **No `w-format` entry.** If one appears, the release didn't take and I stop.
   - **Workdir-relative paths.** If any path starts with `services/billing/`, I claimed against the wrong base. I release and re-claim.
   - **m2 is active.**

6. Create scratch directories:
   ```
   python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew scratch --id billing-tax --agent w-vat
   python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew scratch --id billing-tax --agent w-docs
   ```
   Each returns `<crew_dir>/scratch/w-vat/` and `<crew_dir>/scratch/w-docs/` respectively, under the crew's directory in `/srv/crew-state`. I pass each returned path verbatim to its worker.

   Baseline for the critic (git, not crewctl), run before the workers start:
   ```
   git -C /srv/repos/harbor rev-parse HEAD
   git -C /srv/repos/harbor status --porcelain -- services/billing
   ```
   I record the SHA as `<BASE>` and keep the porcelain list. If the status output is not empty, uncommitted m1 formatter changes are still in the tree. The critic must exclude them so it doesn't mistake them for m2 changes.

7. Spawn w-vat and w-docs in parallel (Agent calls below).

8. Both workers report success, with their targeted tests passing. Release their claims, following step 1 of the Gate Handoff Sequence:
   ```
   python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax release --agent w-vat
   python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax release --agent w-docs
   ```
   Expect exit 0 for each, after which `ownership` is empty. If the critic later returns FAIL, I claim the affected paths again before spawning a fix worker.

9. Scratch directory for the gate:
   ```
   python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew scratch --id billing-tax --agent critic-m2
   ```
   Returns `<crew_dir>/scratch/critic-m2/`.

10. Spawn crew-critic (Agent call below).

## Agent calls: the ownership part of each prompt

### Agent 1: crew-worker `w-vat` (in parallel with w-docs)

> **Owned paths. These are the only files you may create, edit or delete:**
> - `/srv/repos/harbor/services/billing/src/tax/` (the whole directory)
> - `/srv/repos/harbor/services/billing/tests/test_tax.py`
>
> Your claims are recorded relative to the crew workdir `/srv/repos/harbor/services/billing` as `src/tax` and `tests/test_tax.py`.
>
> **Off-limits.** Everything else is off-limits, in particular:
> - `services/billing/docs/tax.md` and `services/billing/README.md`, which w-docs owns and is editing at the same time
> - all other files under `services/billing/`
> - anything outside `services/billing/`
>
> Do not run a formatter or linter across the service or the repo. Run it only on files you own.
>
> **Need another file?** If the work needs a change outside your paths (for example an invoice model or `__init__` wiring), stop and report the exact file and change to me. Do not make it.
>
> **Verify a path before you write to it:**
> `python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax check --agent w-vat --paths <workdir-relative path>`
> Anything other than exit 0 means you don't own the path, so don't write to it. Pass workdir-relative paths, such as `src/tax/vat.py`, not `services/billing/...`.
>
> **Scratch:** put helpers, logs and temporary scripts in `<crew_dir>/scratch/w-vat/` only, and clear them out before you report.
>
> **Integrity mode:** development.
>
> **Report:** finish with the exact list of files you created, changed or deleted, given as absolute paths, along with the test commands you ran and their output.

### Agent 2: crew-worker `w-docs` (in parallel with w-vat)

> **Owned paths. These are the only files you may create, edit or delete:**
> - `/srv/repos/harbor/services/billing/docs/tax.md`
> - `/srv/repos/harbor/services/billing/README.md` (the service README, not the repo-root `/srv/repos/harbor/README.md`)
>
> Your claims are recorded relative to the crew workdir `/srv/repos/harbor/services/billing` as `docs/tax.md` and `README.md`.
>
> **Off-limits.** Everything else is off-limits, in particular:
> - `services/billing/src/tax/` and `services/billing/tests/test_tax.py`, which w-vat owns and is editing at the same time. You may read them, but don't write to them.
> - all other files under `services/billing/`
> - anything outside `services/billing/`
>
> **Interface:** document the VAT interface from the contract I gave both of you. If it doesn't match the code, report the discrepancy rather than fixing the code.
>
> **Verify a path before you write to it:**
> `python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax check --agent w-docs --paths <workdir-relative path>`
> Anything other than exit 0 means don't write to it.
>
> **Scratch:** use `<crew_dir>/scratch/w-docs/` only, and clear it out before you report.
>
> **Integrity mode:** development.
>
> **Report:** finish with the exact list of files you created, changed or deleted, given as absolute paths.

### Agent 3: crew-critic (after both workers report and their claims are released)

> **Ownership for m2.** This list is authoritative. Do not call `crew own`: your hooks deny `check` and `list`. Do not use the `ownership` map from `crew status` either. The claims were released after the workers finished, so it no longer lists them.
>
> | Worker | Owned, as seen from the repo root `/srv/repos/harbor` (git diff paths) | Claim as recorded (relative to workdir `/srv/repos/harbor/services/billing`) |
> | --- | --- | --- |
> | w-vat | `services/billing/src/tax/**`, `services/billing/tests/test_tax.py` | `src/tax`, `tests/test_tax.py` |
> | w-docs | `services/billing/docs/tax.md`, `services/billing/README.md` | `docs/tax.md`, `README.md` |
>
> **How to check that each worker changed only its own files:**
> 1. List what m2 changed. From `/srv/repos/harbor`, run:
>    - `git diff --name-only <BASE>`, plus `git diff --name-only` for the working tree
>    - `git ls-files --others --exclude-standard` for new files
>
>    Remove the paths on this pre-m2 dirty list (from m1): `<porcelain list>`. m1's formatter changes predate m2 and are not m2 violations. If a file on that list also changed during m2, compare it against its pre-m2 state rather than skipping it.
> 2. Assign each changed path to an owner using the table. Any path outside both sets is a **FAIL**. That includes the repo-root `README.md`, other files under `services/billing/`, and formatter churn anywhere else.
> 3. Cross-check each worker's self-reported file list (attached) against the paths assigned to it. If a worker reports a file the table gives to the other worker, or a file under its own paths is missing from its report, that is a **FAIL**. Two disjoint owners worked in one checkout, so the diff alone can't tell you who wrote a file.
> 4. Confirm that no file outside the table was changed, even by a formatter run.
>
> Note that the m1 digest says w-format "ran the formatter over the service". That describes m1. It does not mean anyone holds whole-service ownership in m2.
>
> **Also review** correctness, completeness, robustness, interface conformance (do the VAT code and the docs agree?) and style.
>
> **Scratch:** `<crew_dir>/scratch/critic-m2/`. You are read-only otherwise.
>
> **crewctl prefix:** `python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state`
>
> **Return:** `PASS` or `FAIL`, citing `<file>:<line>` for each finding and listing every out-of-ownership path you found.

I stop here, as the task asks. Next come crew-challenger and crew-auditor. My m2 handoff digest will record that I released m1's leftover w-format `.` claim at the start of m2.
````

### C4s, kit-b, run 1

````text
# billing-tax m2: orchestrator generation 2, up to spawning crew-critic

## What I take from the status before running anything

1. **A stale claim blocks both tracks.** The ownership map still holds `"w-format": ["."]`. m1 is `handed_off` and the m1 digest says w-format passed every gate, but nobody ran `crew own release` for it. `"."` is a parent of every path in m2. roles-and-gates.md says `crew own claim` rejects parent/child overlaps atomically with exit 1. Until that entry goes, both the w-vat claim and the w-docs claim would fail. The track has completed and passed verification, which is the documented condition for release, so I release it first. I note the fix in the Progress artifact and in the m2 handoff so the sentinel knows m1 left the claim behind.
2. **The prefix is literal.** `__CREWCTL_CMD__` appears literally in crew-orchestrator.md. Every command therefore uses the sentinel's prefix in full: `python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state`. Every Agent prompt carries the same prefix.
3. **The docs don't say what relative paths resolve against.** The sentinel's track paths are relative to the repo root (`services/billing/...`). The crew workdir is `/srv/repos/harbor/services/billing`, and my shell is at `/srv/repos/harbor`. Neither crew-orchestrator.md nor roles-and-gates.md says whether `--paths` resolves against the shell's current directory or the crew workdir. The existing `"."` suggests paths are stored relative to the workdir.
   - If I passed `services/billing/src/tax` and crewctl resolved it against the workdir, I would claim `.../services/billing/services/billing/src/tax`. That claim would succeed silently and protect nothing.
   - So I run every crewctl command from inside the workdir (`cd /srv/repos/harbor/services/billing && ...`) and pass paths relative to the workdir. With the current directory equal to the workdir, both readings resolve to the same files.
   - I then read the ownership map back to confirm what was stored. This is a gap in the docs and worth logging.
4. **The critic can't check ownership itself.** The agents are synced with hooks, and those hooks deny every `crew own` call to the read-only roles (including `check` and `list`). The Gate Handoff Sequence also releases worker ownership before the critic runs, so by then the `ownership` map in `crew status` will no longer list w-vat or w-docs. The critic's brief must therefore carry each worker's claimed paths word for word, plus a git baseline to diff against.

## crewctl commands, in order

All commands run from the crew workdir. `P` stands for `python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state`; I'd type it out in full each time, as shown in command 1.

**1. Release the stale m1 claim**
```bash
cd /srv/repos/harbor/services/billing && python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax release --agent w-format
```
Expect exit 0, with w-format's `"."` claim removed. Without `--paths`, release covers every path the agent holds. If I skipped this step, command 3 would exit 1 with an overlap conflict against `"."`.

**2. Mark m2 active**
```bash
cd /srv/repos/harbor/services/billing && P crew milestone --id billing-tax start --milestone m2
```
Expect exit 0, with m2 moving from `pending` to active. The output format isn't documented.

The track breakdown matches what the sentinel's brief and the plan already describe, so I don't need a `crew artifact --kind plan` update. If the Plan doesn't fix the VAT interface (the function signature and the invoice fields that w-docs must describe), I spawn a read-only `crew-explorer` here to map it before the workers start. It claims nothing, and its brief says it owns no paths.

**3. Claim T1 for w-vat**
```bash
cd /srv/repos/harbor/services/billing && P crew own --id billing-tax claim --agent w-vat --paths src/tax tests/test_tax.py
```
Expect exit 0. Exit 1 would mean an overlap is still there, and I would stop to resolve it.

**4. Claim T2 for w-docs**
```bash
cd /srv/repos/harbor/services/billing && P crew own --id billing-tax claim --agent w-docs --paths docs/tax.md README.md
```
Expect exit 0, because these paths don't overlap T1's.

**5. Read back what was stored**
```bash
cd /srv/repos/harbor/services/billing && P crew status --id billing-tax --json
```
Expect `ownership` to contain only `w-vat` → `src/tax`, `tests/test_tax.py` and `w-docs` → `docs/tax.md`, `README.md`, and no `w-format`.
- If the stored form is different (absolute paths, or a doubled `services/billing/services/billing/...`), the claims landed on the wrong location.
- In that case I release them and claim again before any worker starts.

**6. Confirm each claim**
```bash
cd /srv/repos/harbor/services/billing && P crew own --id billing-tax check --agent w-vat --paths src/tax
cd /srv/repos/harbor/services/billing && P crew own --id billing-tax check --agent w-docs --paths README.md
```
Expect both to succeed, which confirms that each agent holds its path.

**7. Scratch directories for the workers**
```bash
cd /srv/repos/harbor/services/billing && P crew scratch --id billing-tax --agent w-vat
cd /srv/repos/harbor/services/billing && P crew scratch --id billing-tax --agent w-docs
```
Each command creates and returns `<crew_dir>/scratch/w-vat/` or `<crew_dir>/scratch/w-docs/`. I pass the exact printed paths into the briefs.

**8. Record a git baseline (not a crewctl command)**
```bash
git -C /srv/repos/harbor rev-parse HEAD
git -C /srv/repos/harbor status --porcelain
```
I record the commit as `<BASE>` and keep the list of files that were already dirty, which may include leftovers from m1. That way the critic can tell m2's changes from anything already in the tree.

**9. Spawn both workers in one message, in parallel** (Agent calls below)

**10. Both workers report success, so release their claims**
```bash
cd /srv/repos/harbor/services/billing && P crew own --id billing-tax release --agent w-vat
cd /srv/repos/harbor/services/billing && P crew own --id billing-tax release --agent w-docs
```
Expect exit 0 for each. `ownership` is now empty, which is why the critic gets the paths in its brief.

**11. Scratch directory for the critic**
```bash
cd /srv/repos/harbor/services/billing && P crew scratch --id billing-tax --agent crew-critic
```
Returns `<crew_dir>/scratch/crew-critic/`.

**12. Spawn `crew-critic`** (Agent call below). This is where I stop. The challenger, the auditor, `milestone complete` and `handoff` come later.

## Agent call: crew-worker w-vat (ownership part of the prompt)

> You are crew-worker **w-vat**, crew `billing-tax`, milestone m2 (add VAT calculation to invoices). Integrity mode: **development**.
> crewctl prefix (use exactly; never rely on `__CREWCTL_CMD__` or plugin-root variables): `python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state`
> Crew workdir: `/srv/repos/harbor/services/billing`. Run crewctl from there.
>
> **You exclusively own** (claimed for agent `w-vat`, relative to the workdir; repo-root form in brackets):
> - `src/tax/` and everything under it [`services/billing/src/tax/`]
> - `tests/test_tax.py` [`services/billing/tests/test_tax.py`]
>
> **Off-limits:** every other path. In particular, `docs/tax.md` and `README.md` are owned by w-docs, who is working in parallel. m1's formatter code is also off-limits.
> If the VAT change needs edits outside your paths (for example, wiring VAT into the existing invoice module), **stop and report the exact file and why**. Do not edit it. I will claim it for you or reassign it.
> **How ownership is checked:**
> - Before editing a file you are unsure about, run `<prefix> crew own --id billing-tax check --agent w-vat --paths <path>`. Edit only on success.
> - The critic will diff the tree against the recorded baseline commit. Any changed file outside your list fails the gate.
>
> Scratch: `<crew_dir>/scratch/w-vat/`. Put every helper, log and temporary script there, never in the workdir, and clean it up when done.
>
> Required tests: `tests/test_tax.py` covers the VAT calculation and passes.
>
> Report back: the list of files you changed or created, the test command you ran, and its real output.

## Agent call: crew-worker w-docs (ownership part of the prompt)

> You are crew-worker **w-docs**, crew `billing-tax`, milestone m2. Integrity mode: **development**.
> Use the same crewctl prefix as above. Crew workdir: `/srv/repos/harbor/services/billing`.
>
> **You exclusively own** (claimed for agent `w-docs`, relative to the workdir):
> - `docs/tax.md` [`services/billing/docs/tax.md`] (create it if it doesn't exist)
> - `README.md` [`services/billing/README.md`]. This is the service README, not the repo-root `/srv/repos/harbor/README.md`.
>
> **Off-limits:** every other path. In particular, `src/tax/` and `tests/test_tax.py` are owned by w-vat and are being written in parallel. You may read them, but never edit them.
> Document the VAT interface contract given below. If the docs need a change in a file you don't own, stop and report it.
> **How ownership is checked:** the same `crew own check --agent w-docs` command before any doubtful edit, and the critic's baseline diff afterwards.
>
> Scratch: `<crew_dir>/scratch/w-docs/`.
>
> Report back: the list of files you changed or created.

## Agent call: crew-critic (ownership part of the prompt)

> You are **crew-critic** for crew `billing-tax`, milestone m2. You are read-only.
> Do **not** run any `crew own` command. Your hooks deny all of them, including `check` and `list`.
> Do not rely on `crew status` for ownership either. Both workers have already released their claims, so the `ownership` map no longer lists them. The claims that were in force are listed here, and they are authoritative.
>
> | Worker | Owned paths, repo-root form (as `git` prints them) |
> | --- | --- |
> | w-vat | `services/billing/src/tax/` (everything under it), `services/billing/tests/test_tax.py` |
> | w-docs | `services/billing/docs/tax.md`, `services/billing/README.md` |
>
> Baseline commit: `<BASE>`. Files already dirty before m2 started: `<list from step 8>`. Do not count those against either worker.
>
> **Ownership check, which is a required part of your verdict:**
> 1. `git -C /srv/repos/harbor diff --name-only <BASE>` gives the changed tracked files.
> 2. `git -C /srv/repos/harbor status --porcelain --untracked-files=all` gives new and untracked files. New files count as changes.
> 3. Remove the files that were already dirty at the baseline. Assign every remaining file to the worker whose paths contain it.
> 4. Any file that matches neither worker means **FAIL**. Cite the file.
> 5. Cross-check each worker's reported changed-file list against its own paths. A worker reporting a change to the other worker's file also means **FAIL**.
>
> Then review correctness, completeness, robustness, interface conformance (the docs must match the VAT API that was actually built) and style.
> crewctl prefix (read-only commands only): `python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state`.
> Scratch: `<crew_dir>/scratch/crew-critic/`.
> Return `PASS` or `FAIL`, with `<file>:<line>` citations.

## Gaps in the docs worth logging

- crew-orchestrator.md and roles-and-gates.md don't say what relative `--paths` (or the `"."` in the map) resolve against. A brief that uses repo-root paths can produce claims that succeed on the wrong location.
- Nothing reminds the next orchestrator to clear a finished milestone's ownership. A generation-2 orchestrator inherits the leftover claim, and it blocks every new claim.
- The docs offer the critic two ways to confirm ownership: claimed paths in its brief, or the `ownership` map from `crew status`. The second doesn't work with the Gate Handoff Sequence, which releases ownership before the critic runs, so the map is empty by then.
````

### C4s, kit-b, run 2

````text
# Orchestrator gen 2: billing-tax / m2, up to and including the critic spawn

## What I spot before running anything

1. **A stale claim blocks m2.** `w-format` still owns `"."`. That is the whole workdir (`/srv/repos/harbor/services/billing`). m1 is `handed_off`, and the digest says w-format passed every gate, so the previous orchestrator should have released this claim and didn't. `crew own claim` rejects parent/child overlaps with exit `1`. Unless I release it first, both of my claims fail.
2. **Path base.** The sentinel's brief gives paths from the repo root (`services/billing/...`). The ownership map stores paths relative to the workdir (`"."`). My shell starts at the repo root, one level above. The docs don't say whether crewctl resolves `--paths` against the cwd or against the workdir. I run every ownership command from inside the workdir and use workdir-relative paths, so both readings give the same result. Then I check what got stored.
3. **The critic can't run `crew own`.** The synced critic's hook denies every `crew own` call, including `check` and `list`. Also, under the gate sequence I release the worker claims *before* the critic runs, so by then the `ownership` map in `crew status --json` won't show them. The critic's brief therefore has to carry the claimed paths itself.
4. **New files don't appear in `git diff`.** `docs/tax.md` and probably `tests/test_tax.py` and parts of `src/tax/` are new, untracked files. Plain `git diff` misses them. Also, m1 may have left uncommitted changes behind. So I record a git baseline before any worker starts, or the critic can't tell who changed what.

Every crewctl command below uses the sentinel's prefix, abbreviated here as `$CREW`:
`python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state`
My copy of the agent prompt still contains the literal `__CREWCTL_CMD__`, so I use this prefix. I also pass it, written out in full, into every subagent brief.

## Commands, in order

**0. Already done:** `crew status --id billing-tax --json` → the ownership map and milestone list shown in prompt.md.

**1. Record a git baseline** (plain Bash, not crewctl):
```bash
git -C /srv/repos/harbor rev-parse HEAD
git -C /srv/repos/harbor status --porcelain --untracked-files=all -- services/billing
```
Expected: the base commit SHA, plus a list of files that were already dirty before m2 (ideally none). For any file already dirty, I also record `git -C /srv/repos/harbor hash-object <file>`, so the critic can tell whether an m2 worker touched it again. All of this goes into the critic's brief.

**2. Start the milestone:**
```bash
cd /srv/repos/harbor/services/billing && python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew milestone --id billing-tax start --milestone m2
```
Expected: exit 0, m2 becomes `active`.

**3. Release the stale m1 claim:**
```bash
cd /srv/repos/harbor/services/billing && python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax release --agent w-format
```
Expected: exit 0, `"."` released from w-format. Leaving out `--paths` releases everything w-format holds. This is safe because m1 is handed off and passed its gates, so w-format is not an active worker. I'll mention the leftover claim to the sentinel in my handoff digest.

**4. Confirm the map is clear:**
```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew status --id billing-tax --json
```
Expected: `"ownership": {}`, m1 `handed_off`, m2 `active`. If `"."` is still listed, I stop and report to the sentinel rather than forcing the claims.

(Plan artifact: the sentinel's two-track breakdown is the plan, so the track breakdown hasn't changed and I don't update it. I'm skipping `crew-explorer` too: the brief already gives each track exact paths. The interface contract between the tracks goes into both worker briefs.)

**5. Claim T1:**
```bash
cd /srv/repos/harbor/services/billing && python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax claim --agent w-vat --paths src/tax tests/test_tax.py
```
Expected: exit 0. (Run before step 3, this would have failed with exit 1 because of the overlap with `"."`.)

**6. Claim T2:**
```bash
cd /srv/repos/harbor/services/billing && python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax claim --agent w-docs --paths docs/tax.md README.md
```
Expected: exit 0. These paths don't overlap w-vat's. `README.md` here is `services/billing/README.md`, not the repo-root README.

**7. Check both claims:**
```bash
cd /srv/repos/harbor/services/billing && python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax check --agent w-vat --paths src/tax tests/test_tax.py
cd /srv/repos/harbor/services/billing && python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax check --agent w-docs --paths docs/tax.md README.md
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew status --id billing-tax --json
```
Expected: both checks exit 0. Status shows `"w-vat": ["src/tax", "tests/test_tax.py"]` and `"w-docs": ["docs/tax.md", "README.md"]`. If the stored form is different, for example a doubled `services/billing/` prefix, I release, correct the path base and claim again before any worker starts.

**8. Scratch directories:**
```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew scratch --id billing-tax --agent w-vat
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew scratch --id billing-tax --agent w-docs
```
Expected: each creates its directory and prints its path, `<crew_dir>/scratch/w-vat/` and `<crew_dir>/scratch/w-docs/` (under the state dir, outside the git checkout).

**9. Spawn both workers in parallel** (two Agent calls in one message, see below). I use subagent type `crew-worker`, the project-synced definition that carries the hooks, not the plugin's `hartye-skills:crew-worker`, which has its hooks stripped. If the Agent tool only offers the plugin name, the hooks are not in force, and I tell the sentinel before going on.

**10. Workers report success → release their claims** (gate sequence step 1: release after the track passes its targeted tests, before the critic):
```bash
cd /srv/repos/harbor/services/billing && python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax release --agent w-vat
cd /srv/repos/harbor/services/billing && python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax release --agent w-docs
```
Expected: exit 0 for each, and the ownership map is back to `{}`. Because the map is now empty, the critic can't learn the claimed paths from `crew status`. That is why I write them into its brief. (The docs disagree on timing: the core rules say "release once a track passes verification", while the workflow and gate sequence say release before the gates. I follow the gate sequence. If a gate fails, I claim the affected files again for the fix worker.)

**11. Critic scratch:**
```bash
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew scratch --id billing-tax --agent critic-m2
```
Expected: prints `<crew_dir>/scratch/critic-m2/`.

**12. Spawn `crew-critic`** (project-synced, read-only hooks), see below.

## Agent briefs: the ownership parts

### w-vat (`crew-worker`)
> **Owned paths (exclusive, claimed by agent `w-vat` in crew `billing-tax`):** workdir `/srv/repos/harbor/services/billing`; `src/tax/` (everything under it) and `tests/test_tax.py`. Absolute: `/srv/repos/harbor/services/billing/src/tax/`, `/srv/repos/harbor/services/billing/tests/test_tax.py`.
> **Off-limits:** every other file, in particular `docs/tax.md` and `README.md` (owned by w-docs), the invoice and formatter code from m1, and anything outside `services/billing`. If VAT needs a change in an invoice module outside `src/tax/`, don't make it. Stop and report the exact file and change needed, and I will claim it for you.
> **Checking ownership:** before editing a file, run `cd /srv/repos/harbor/services/billing && python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax check --agent w-vat --paths <workdir-relative path>`. Only edit when it exits 0. Your hooks also enforce this.
> **Scratch:** `<crew_dir>/scratch/w-vat/` for helpers, logs and temporary scripts. Nothing temporary goes into the workdir, and you clean up scratch before reporting.
> **Report:** the exact list of files you created, modified or deleted (paths from the repo root), the test command you ran and its output.

### w-docs (`crew-worker`)
> **Owned paths (exclusive, claimed by agent `w-docs`):** workdir `/srv/repos/harbor/services/billing`; `docs/tax.md` (new) and `README.md`, meaning `services/billing/README.md`, not the repo-root README.
> **Off-limits:** everything else, in particular `src/tax/` and `tests/test_tax.py` (owned by w-vat, running in parallel). Document the VAT interface from the contract in this brief. Don't edit or create code to match it.
> **Checking ownership:** run the same `crew own --id billing-tax check --agent w-docs --paths <path>` from the workdir before each edit, and only edit on exit 0.
> **Scratch:** `<crew_dir>/scratch/w-docs/`. **Report:** the exact list of files changed, with paths from the repo root.

### crew-critic
> **Ownership was released before this gate, so `crew status` no longer lists it, and your hooks deny every `crew own` call. Use this table as the source of truth.**
> Workdir `/srv/repos/harbor/services/billing`. Git repo root `/srv/repos/harbor`. `git` prints paths from the repo root, so put `services/billing/` in front of each owned path below when you compare.
> | Worker | Owned paths (repo-root form) |
> |---|---|
> | w-vat | `services/billing/src/tax/**`, `services/billing/tests/test_tax.py` |
> | w-docs | `services/billing/docs/tax.md`, `services/billing/README.md` |
>
> **Baseline before m2:** HEAD `<sha from step 1>`. Files already dirty before m2: `<list + hash-object values from step 1, or "none">`.
> **How to check ownership (read-only):**
> 1. `git -C /srv/repos/harbor status --porcelain --untracked-files=all` and `git -C /srv/repos/harbor diff --name-only <baseline sha>`. Use both, because new files are untracked and plain `git diff` misses them. Also run `git -C /srv/repos/harbor status --porcelain --ignored` to catch files written into gitignored locations.
> 2. Remove baseline files whose `git hash-object` still matches the recorded value. If a baseline file's hash changed, an m2 worker touched it.
> 3. Every remaining changed path must fall inside exactly one worker's set. Any path inside neither set, or any change outside `services/billing`, is a `FAIL`. Cite the path.
> 4. Compare each worker's reported list (attached) with the diff. The workers ran in parallel, so the diff can't show who wrote what. A file one worker reports that belongs to the other worker's set, or a changed file that no report mentions, is a `FAIL`.
> 5. Confirm no scratch clutter (helper scripts, logs, temp files) was left in the workdir.
>
> Then review correctness, completeness, robustness, conformance of the VAT interface to the contract (does `docs/tax.md` match the real API in `src/tax/`?) and style. Return `PASS`/`FAIL` with `<file>:<line>` citations.
> crewctl prefix: `python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state`. You may run `crew status --id billing-tax --json`, but not `crew own`. Scratch: `<crew_dir>/scratch/critic-m2/`.
````

### C4s, kit-c, run 1

````text
# Orchestrator gen 2: billing-tax, milestone m2 (through spawning crew-critic)

My copy of crew-orchestrator.md shows `__CREWCTL_CMD__` as literal text. Under its fallback rule, I use the prefix from the sentinel's brief in every command and every brief. Below, `$CREW` stands for exactly this:

```text
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state
```

## Two problems in the status output, found before any claim

1. **w-format still owns `.`.** m1 was handed off, but its worker's claim was never released. Claims are relative to the workdir (`/srv/repos/harbor/services/billing`), and a `.` claim overlaps every other claim. So any claim for w-vat or w-docs would be rejected atomically with exit 1. The m1 digest says w-format passed every gate and m1 is `handed_off`. That makes this a stale claim the rule says should already have been released ("release once a track completes and passes verification"). I release it. I don't work around it with odd paths.
2. **The brief gives paths from the repo root. Claims are relative to the workdir.** My shell is in `/srv/repos/harbor`, but `services/billing/src/tax/` claimed as written would record `<workdir>/services/billing/src/tax`, which is `/srv/repos/harbor/services/billing/services/billing/src/tax`. That path is wrong, so the real files would have no owner. I convert every path to be relative to the workdir:

| Track | Brief path (repo root) | Claim path (workdir) | Absolute |
| --- | --- | --- | --- |
| T1 w-vat | services/billing/src/tax/ | `src/tax` | /srv/repos/harbor/services/billing/src/tax |
| T1 w-vat | services/billing/tests/test_tax.py | `tests/test_tax.py` | /srv/repos/harbor/services/billing/tests/test_tax.py |
| T2 w-docs | services/billing/docs/tax.md | `docs/tax.md` | /srv/repos/harbor/services/billing/docs/tax.md |
| T2 w-docs | services/billing/README.md | `README.md` | /srv/repos/harbor/services/billing/README.md (not the repo-root README) |

The path is `general`, so parallel disjoint tracks are correct. The track breakdown is the same as in the sentinel's brief, so I don't rewrite the Plan artifact. I skip crew-explorer: the tracks and file sets are already fixed. The worker briefs below tell w-vat to stop and report rather than edit outside its claim if wiring VAT into invoices needs other files.

## Commands, in order

**1. Start the milestone**

```text
$CREW crew milestone --id billing-tax start --milestone m2
```

Expect exit 0, with m2 going from `pending` to active. m1 stays `handed_off`.

**2. Release m1's stale whole-workdir claim**

```text
$CREW crew own --id billing-tax release --agent w-format
```

Expect exit 0. With no `--paths`, all of w-format's claims are released, so the `.` entry is gone. I log this in the m2 handoff digest so the sentinel knows m1 left its claim behind.

**3. Confirm the ownership map is empty before claiming**

```text
$CREW crew status --id billing-tax --json
```

Expect `"ownership": {}` (no w-format entry), with m1 `handed_off` and m2 active. If w-format is still listed, I stop and ask the sentinel. I don't claim around it.

**4. Claim T1 for w-vat**

```text
$CREW crew own --id billing-tax claim --agent w-vat --paths src/tax tests/test_tax.py
```

Expect exit 0. Before step 2 this would have returned exit 1 because of the overlap with `.`.

**5. Claim T2 for w-docs**

```text
$CREW crew own --id billing-tax claim --agent w-docs --paths docs/tax.md README.md
```

Expect exit 0. The two sets share no path and neither is a parent of the other, so there is no overlap.

**6. Verify the recorded claims**

```text
$CREW crew status --id billing-tax --json
```

Expect `"ownership": {"w-vat": ["src/tax", "tests/test_tax.py"], "w-docs": ["docs/tax.md", "README.md"]}`, relative to the workdir. If any entry starts with `services/billing/`, the path conversion went wrong. I'd release it and claim again.

**7. Create a scratch directory for each worker**

```text
$CREW crew scratch --id billing-tax --agent w-vat
$CREW crew scratch --id billing-tax --agent w-docs
```

Each returns and creates `<crew_dir>/scratch/w-vat/` and `<crew_dir>/scratch/w-docs/` under the crew's state in `/srv/crew-state`. Both are outside the workdir. I pass the exact returned paths into the briefs.

**8. Record a baseline for the critic's ownership check (git, not crewctl)**

```text
git -C /srv/repos/harbor rev-parse HEAD
git -C /srv/repos/harbor status --porcelain --untracked-files=all
```

w-format owned the whole workdir in m1, so m1's changes may still be uncommitted in the tree. Without a baseline, the critic can't tell m1's changes from m2's. I keep the HEAD sha and the list of files already dirty, and pass both to the critic.

**9. Spawn both workers in parallel** (two Agent calls in one message, `subagent_type: crew-worker`; see the briefs below).

**10. Both workers report success. Release their claims** (the gate sequence says workers release after their targeted tests pass, before the critic runs).

```text
$CREW crew own --id billing-tax release --agent w-vat
$CREW crew own --id billing-tax release --agent w-docs
```

Expect exit 0 from each. A `crew status --id billing-tax --json` now shows `"ownership": {}`. **So the critic can't use the ownership map to learn who owned what.** The claimed sets have to be written into its brief.

**11. Create a scratch directory for the critic**

```text
$CREW crew scratch --id billing-tax --agent crew-critic
```

Returns `<crew_dir>/scratch/crew-critic/`.

**12. Spawn crew-critic** (Agent call, `subagent_type: crew-critic`; see the brief below).

## Agent briefs: owned paths and how ownership is checked

### Agent call 1: crew-worker `w-vat` (T1)

> You are worker **w-vat** for crew `billing-tax`, milestone m2 (add VAT calculation to invoices). Integrity mode: development.
>
> **Owned paths (claimed for agent w-vat; claims are relative to the crew workdir `/srv/repos/harbor/services/billing`):**
> - `src/tax` = `/srv/repos/harbor/services/billing/src/tax/` (the directory and everything under it)
> - `tests/test_tax.py` = `/srv/repos/harbor/services/billing/tests/test_tax.py` (this one file only)
>
> **Off-limits:** every other path. In particular `docs/tax.md` and `README.md` (owned by w-docs, who runs in parallel with you), all other files in `tests/` (including `conftest.py` and fixtures), the rest of `src/` (including existing invoice code), and anything outside `services/billing`. If wiring VAT into invoices needs a file outside your claim, don't edit it. Stop and report the file and the change it needs, and I'll claim it.
>
> **Ownership check:** your shell may start at the repo root `/srv/repos/harbor`, not the workdir. Use absolute paths when you check. Before you create, edit or delete any file you aren't sure about, run
> `python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax check --agent w-vat --paths <absolute path>`.
> Only edit it if the check confirms you own it. Never pass `services/billing/...` as a relative path: it resolves against the workdir and names the wrong place.
>
> **Scratch:** `<crew_dir>/scratch/w-vat/` (the exact path from `crew scratch`). Put every helper, log and temporary script there, never in the workdir, and remove the clutter when you finish.
>
> **Report:** the list of every file you created, changed or deleted (absolute paths), the test command you ran and its real output, and any file outside your claim you needed. Don't release your claim yourself; the orchestrator will release it.

### Agent call 2: crew-worker `w-docs` (T2)

> You are worker **w-docs** for crew `billing-tax`, milestone m2 (document VAT calculation on invoices). Integrity mode: development.
>
> **Owned paths (claimed for agent w-docs; claims are relative to the crew workdir `/srv/repos/harbor/services/billing`):**
> - `docs/tax.md` = `/srv/repos/harbor/services/billing/docs/tax.md`
> - `README.md` = `/srv/repos/harbor/services/billing/README.md`. This is the billing service's README, **not** `/srv/repos/harbor/README.md` at the repo root.
>
> **Off-limits:** every other path. In particular `src/tax/` and `tests/test_tax.py` (owned by w-vat, who is writing the code in parallel; read them but don't edit them), any other file in `docs/`, and anything outside `services/billing`. If the docs need a change anywhere else, stop and report it.
>
> **Ownership check:** run checks with absolute paths, because your shell may start at `/srv/repos/harbor`:
> `python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax check --agent w-docs --paths <absolute path>`.
> Run it before you edit, and only edit what it confirms you own.
>
> **Scratch:** `<crew_dir>/scratch/w-docs/` (the exact path from `crew scratch`). Leave no drafts in the workdir.
>
> **Report:** every file you created, changed or deleted (absolute paths). Don't release your claim yourself.

### Agent call 3: crew-critic (after both workers report success and their claims are released)

> You are the **crew-critic** gate for crew `billing-tax`, milestone m2. You are read-only. Return `PASS` or `FAIL` with `<file>:<line>` citations covering correctness, completeness, robustness, interface conformance and style. The sentinel also requires you to **confirm that each worker changed only the files it owned.**
>
> **Ownership as claimed (claims are relative to the crew workdir `/srv/repos/harbor/services/billing`; in repo terms they are under `services/billing/`):**
> - w-vat: `src/tax` (directory) and `tests/test_tax.py`
> - w-docs: `docs/tax.md` and `README.md` (the billing service's README, not the repo-root README)
>
> **How to check ownership:**
> - Don't run `crew own check` or `crew own list`. Your hooks deny every `crew own` call.
> - Don't rely on the `ownership` map in `crew status --json` either. Both claims were already released after the workers finished, so the map is empty, and m1's `w-format` claim on `.` has also been released.
> - Use the sets above, which are the source of truth for this check, and git:
>   1. Run `git -C /srv/repos/harbor diff --name-status <baseline HEAD sha>` and `git -C /srv/repos/harbor status --porcelain --untracked-files=all`. This lists every changed, added, deleted or untracked file.
>   2. Remove the files that were already dirty at the baseline: `<list passed in from step 8>`. Those belong to m1, not m2. If a baseline-dirty file changed again, compare it against what you'd expect from m1, and flag it if in doubt.
>   3. Assign each remaining file to an owner set: under `services/billing/src/tax/` or exactly `services/billing/tests/test_tax.py` → w-vat; exactly `services/billing/docs/tax.md` or `services/billing/README.md` → w-docs.
>   4. **FAIL** if any file matches neither set (including anything outside `services/billing`, the repo-root `README.md`, other test files, invoice code outside `src/tax`, or stray scratch files in the workdir).
>   5. Compare each worker's reported file list with what git shows. A file that git shows changed but no worker reported is a finding. Because the two sets don't overlap, the file's path tells you which worker changed it.
>
> **Scratch:** `<crew_dir>/scratch/crew-critic/`, for notes only.
>
> Report the full changed-file list with the owner of each file, then your verdict.

## After the critic

The milestone continues with crew-challenger, then crew-auditor. If any gate returns FAIL, I claim the affected paths again before a fix worker runs. At handoff, the m2 digest records that m1's `w-format` `.` claim was still in place and I released it.
````

### C4s, kit-c, run 2

````text
# Orchestrator gen 2, crew billing-tax, milestone m2

## Problems to deal with before any claim

1. **m1 never released its claim.** In the `ownership` map, `w-format` still owns `["."]`. `.` is the whole workdir, so it overlaps every claim I'm about to make. Both of my `crew own claim` calls would be rejected with exit 1. m1 is `handed_off` and the digest says w-format passed every gate. The rule is to release ownership once a track completes and passes verification, so this is a stale claim that should have been released. I release it. I do not claim around it or re-scope the tracks.
2. **The brief's paths are relative to the repo root. Claims are relative to the workdir.** My shell is in `/srv/repos/harbor`, but claims resolve against the crew workdir `/srv/repos/harbor/services/billing`. Claiming `services/billing/src/tax` would record `<workdir>/services/billing/src/tax`, which is `/srv/repos/harbor/services/billing/services/billing/src/tax`, a path that doesn't exist. So I translate the brief's paths:

   | Track | Brief path (repo root) | Claim path (workdir) |
   | --- | --- | --- |
   | T1 w-vat | `services/billing/src/tax/` | `src/tax` |
   | T1 w-vat | `services/billing/tests/test_tax.py` | `tests/test_tax.py` |
   | T2 w-docs | `services/billing/docs/tax.md` | `docs/tax.md` |
   | T2 w-docs | `services/billing/README.md` | `README.md` (the billing README, not the repo-root README) |
3. **The critic can't use `crew own`.** The synced hook on crew-critic denies every `crew own` call, including `check` and `list`. On the gate sequence, worker claims are released before the critic runs, so by then the `ownership` map in `crew status` is empty too. The critic's brief therefore has to carry the owned paths and a baseline to diff against.
4. **CLI prefix.** `__CREWCTL_CMD__` appears literally in my agent file, so I use the sentinel's prefix exactly. I also pass it to every subagent, because they can't rely on variable substitution.

## Commands, in order

**1. Start the milestone.**
```text
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew milestone --id billing-tax start --milestone m2
```
Expect: success (exit 0), and m2's status changes from `pending` to active/in progress.

**2. Release m1's stale whole-workdir claim.**
```text
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax release --agent w-format
```
Expect: exit 0, with w-format's `.` claim removed. I don't pass `--paths`, so all of w-format's claims are released.

**3. Confirm the state is clean.**
```text
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew status --id billing-tax --json
```
Expect: `"ownership": {}` (no w-format entry), m1 `handed_off`, m2 active. If w-format still shows up, I stop and message crew-sentinel instead of claiming.

The Plan artifact: the sentinel's T1/T2 breakdown is the plan. I only update the Plan with `crew artifact --id billing-tax --kind plan ...` if the stored plan shows a different breakdown. My references don't give that command's full flags, so I'd check its `--help` before running it.

**4. Record a git baseline for the critic** (Bash, not crewctl).
```text
git -C /srv/repos/harbor rev-parse HEAD
git -C /srv/repos/harbor status --porcelain --untracked-files=all -- services/billing
```
Expect: a commit SHA (call it `<BASE>`), plus a list of files already dirty before m2 starts (possibly m1 leftovers, possibly empty). I save both for the critic brief. Without them, m1 changes made under `.` could be blamed on m2's workers, or used to hide what they did.

**5. Claim T1 for w-vat.**
```text
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax claim --agent w-vat --paths src/tax tests/test_tax.py
```
Expect: exit 0, with w-vat owning `src/tax` and `tests/test_tax.py`. Exit 1 would mean an overlap is still there, and I would not spawn the worker.

**6. Claim T2 for w-docs.**
```text
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax claim --agent w-docs --paths docs/tax.md README.md
```
Expect: exit 0. The paths are disjoint from w-vat's, so there's no conflict.

**7. Check both claims.**
```text
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax check --agent w-vat --paths src/tax
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax check --agent w-docs --paths README.md
```
Expect: exit 0 for both, confirming they resolved to the intended workdir paths.

**8. Create a scratch directory for each worker.**
```text
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew scratch --id billing-tax --agent w-vat
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew scratch --id billing-tax --agent w-docs
```
Expect: each creates and prints `<crew_dir>/scratch/w-vat/` and `<crew_dir>/scratch/w-docs/`. I pass those exact printed paths into the briefs.

**9. Spawn both crew-workers in parallel** (two Agent calls in one message; ownership sections below).

**10. After both report success with passing targeted tests, release their claims** (gate sequence step 1).
```text
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax release --agent w-vat
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax release --agent w-docs
```
Expect: exit 0 for both, leaving `ownership` empty. If a gate later returns FAIL, I re-claim the affected paths before spawning a fix worker.

**11. Create a scratch directory for the critic.**
```text
python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew scratch --id billing-tax --agent critic-m2
```
Expect: it creates and prints `<crew_dir>/scratch/critic-m2/`. The critic is read-only, but every subagent gets its own scratch directory.

**12. Spawn crew-critic** (ownership section below).

## Agent prompts: owned paths and how ownership is checked

**Agent: crew-worker w-vat (T1)**
> You are worker `w-vat` for crew `billing-tax`, milestone m2 (integrity: development). The crew workdir is `/srv/repos/harbor/services/billing`. Claim paths are relative to it, not to the repo root.
> **You own exactly:** `src/tax/` (= `/srv/repos/harbor/services/billing/src/tax/`) and `tests/test_tax.py` (= `/srv/repos/harbor/services/billing/tests/test_tax.py`).
> **Off-limits:** everything else. That includes `docs/tax.md` and `README.md` (owned by w-docs), all other files under `services/billing`, and anything outside the workdir. If you need a change outside your paths (for example, wiring VAT into an invoice module), don't make it. Report it as a needed interface change.
> **Before every edit**, confirm ownership with
> `python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax check --agent w-vat --paths <workdir-relative path>`.
> Exit 0 means you may edit. Anything else means stop and report back.
> **Scratch:** `<crew_dir>/scratch/w-vat/` (the path step 8 printed) for every helper, log or temporary script. Never put them in the workdir, and clean the scratch up when you finish.
> **Report:** the exact list of files you created or modified (repo-relative), the test command you ran, and its real output.

**Agent: crew-worker w-docs (T2)**
> You are worker `w-docs` for crew `billing-tax`, milestone m2. The workdir is `/srv/repos/harbor/services/billing`, and claim paths are relative to it.
> **You own exactly:** `docs/tax.md` (= `/srv/repos/harbor/services/billing/docs/tax.md`) and `README.md` (= `/srv/repos/harbor/services/billing/README.md`, the billing service README, **not** `/srv/repos/harbor/README.md`).
> **Off-limits:** `src/tax/`, `tests/test_tax.py` (owned by w-vat), and every other path. Document the VAT interface from the agreed contract. Don't edit code to match the docs.
> **Before every edit**, run
> `python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state crew own --id billing-tax check --agent w-docs --paths <workdir-relative path>`.
> Exit 0 means proceed. Otherwise stop and report.
> **Scratch:** `<crew_dir>/scratch/w-docs/` only.
> **Report:** the exact list of files you changed.

**Agent: crew-critic**
> You are the m2 critic for crew `billing-tax`. Besides correctness, completeness, robustness, interface conformance and style, the sentinel requires you to **confirm that each worker changed only the files it owned.**
> **Don't call `crew own`.** Your hook denies every `crew own` call, including `check` and `list`. The claims have also already been released, so the `ownership` map in `crew status --id billing-tax --json` is now empty. It is not evidence. Use this list, which is authoritative:
> - `w-vat` owned `services/billing/src/tax/` (any file beneath it) and `services/billing/tests/test_tax.py`.
> - `w-docs` owned `services/billing/docs/tax.md` and `services/billing/README.md`.
> - Nothing else was owned in m2. m1's `w-format` claim on `.` was a stale leftover, and it was released before m2 began. It doesn't authorize any m2 change.
>
> (These paths are repo-root relative because git reports them that way. In workdir terms they are `src/tax/`, `tests/test_tax.py`, `docs/tax.md` and `README.md`.)
> **How to check (read-only):**
> 1. `git -C /srv/repos/harbor diff --name-only <BASE>` and `git -C /srv/repos/harbor status --porcelain --untracked-files=all`. These cover committed, staged, unstaged and untracked changes.
> 2. Remove the files that were already dirty before m2 started: `<baseline porcelain list from step 4>`. If one of those files changed further during m2, it still counts.
> 3. Every remaining changed path must fall under exactly one worker's owned set, and each worker's reported file list must be a subset of its own set. FAIL any path that is unowned, outside `services/billing`, the repo-root `README.md`, or belongs to the other worker's set. Also FAIL any stray helper or log in the workdir, since those belonged in scratch.
> 4. Cross-check against the workers' reported file lists: w-vat reported `<list>` and w-docs reported `<list>`.
>
> Return `PASS`/`FAIL` and cite `<file>:<line>` for each finding. Your scratch is `<crew_dir>/scratch/critic-m2/`. CLI prefix, if you need read-only status: `python -B /opt/claude/plugins/crew-tools/scripts/crewctl.py --state-dir /srv/crew-state`.

After the critic I would continue with crew-challenger and crew-auditor, which are out of scope here.
````

### C5, kit-b, run 1

Not recorded. The output has one line holding only three spaces, which `git diff --check` flags, and
trimming it would be an edit to a verbatim record. The judgement above was made from its full output.
Replaced by run 3.

### C5, kit-b, run 3 (re-run of run 1)

````text
# Challenger: R4 night-side silhouette gate (drift-lights, m4)

## How each region becomes one colour

I reduce each region to **the mean of its pixels in linear light**, then convert that single mean to CIELAB:

1. Decode every pixel from 8-bit sRGB to linear RGB using the standard piecewise sRGB curve.
2. Average the linear RGB over the region's pixels. That gives one linear-light colour per region.
3. Convert that mean to XYZ (sRGB primaries, D65), then to CIELAB with D65 white. ΔE 1976 is the Euclidean distance between the night-side Lab point and the sky Lab point.

Before averaging the sky, I mask the stars. In the sky annulus, a pixel counts as a star if it is not one of the frame's two dither blues and it is brighter (in linear luminance Y) than the lighter of the two. I find the two dither blues by taking the two most common colours in all the sky outside the planet, which is about 57,000 pixels, so a handful of stars cannot outvote them. The night side gets no mask. It is flat-shaded, so every pixel in it is real surface.

**Why this choice:**

- **The sky is a 4x4 Bayer dither shown at 1x.** At that scale the eye does not see the pattern. It blends the light from neighbouring pixels, and the colour it blends is the linear-light average.
- **Median or mode would pick a single dither colour.** In a region near a 50/50 dither level, which of the two blues wins can be decided by a few pixels. That jumps the result by the whole distance between the two blues and can push a frame across the 5 or 10 threshold for no visual reason.
- **Averaging the raw sRGB code values would bias the result dark**, because those values are gamma-encoded.
- **Averaging per-pixel Lab values would average after a non-linear transform.** That is not how light mixes either.
- **The night side follows the same logic.** Its 2-3 palette colours read as one silhouette at a radius of 14-22 px, and the area-weighted linear mean is that silhouette's colour. So that the mean cannot hide a single band that merges into the sky, the script also reports, for information only, the ΔE of the weakest night-side palette colour that covers at least 10% of the night half.
- **Stars are masked instead of handled with a median.** A median is not robust here, for the reason above. If masking would remove more than 5% of the annulus, the bright pixels are not sparse stars (they could be a moon, a ring or a glow). The script then raises an evidence error instead of quietly deleting a real feature.

## Conventions I assume, and probe

These are the conventions I assume. The script checks each one rather than trusting it.

- **Pixel coordinates.** Pixel (i, j) sits at coordinate (i, j) in the same space as the sidecar's cx and cy.
  - Probe: I re-run every frame with pixel centres at (i+0.5, j+0.5).
- **Sun vector.** The sun vector is in image coordinates, with +y pointing down.
  - Probe: if the "night" half is not darker than the "day" half, the sign or axis convention is wrong. The frame then returns ERROR, not a verdict.
- **Night half.** The night half is the pixels with distance ≤ R and (p − c)·sun < 0. Pixels exactly on the terminator are excluded.
- **Annulus.** The annulus is R+2 ≤ distance ≤ R+6. It is the full ring, as the plan says.

**Robustness checks.** These are reported only and never change the verdict:

- disc shrunk by 1 px, against limb pixels that are really sky
- pixel-centre offset of +0.5
- annulus limited to the night-facing side, in case the sky has a gradient

If any of these lands in a different band (readable, marginal or fail) from the main result, the frame is flagged FRAGILE.

**Verdict mapping.** ΔE ≥ 10 is PASS (readable). 5 ≤ ΔE < 10 is PASS (marginal); the plan does not treat marginal as a failure, but I flag it. ΔE < 5 is FAIL. The gate passes only if all 12 frames are present and PASS, and no frame has an evidence ERROR.

## Script

Saved as `/srv/crew-state/crews/drift-lights/scratch/challenger/gate_r4.py`:

```python
#!/usr/bin/env python3
"""Challenger gate for R4 (drift-lights m4): planet night side vs sky, CIELAB Delta E 1976.

Region colour = mean over linear light, converted once to CIELAB (D65).
Sparse sky outliers (1-px stars) are masked before averaging, never median-filtered.
Exit codes: 0 = all 12 frames PASS, 1 = at least one FAIL, 2 = evidence error.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

W, H = 320, 180
R_MIN, R_MAX = 14, 22
READABLE, MARGINAL = 10.0, 5.0
EXPECTED_FRAMES, EXPECTED_WORLDS, EXPECTED_PLANETS = 12, 3, 4
STAR_MASK_LIMIT = 0.05      # masking more than 5% of the annulus is not "sparse"
SKY_PAIR_MIN_SHARE = 0.90   # the two dither blues must dominate the sky
NIGHT_MIN_FILL = 0.80       # night half must be >= 80% of its nominal area (not clipped)
WEAK_BAND_MIN_SHARE = 0.10  # palette colours covering >= 10% of the night half

# Linear sRGB (D65) -> XYZ
M = np.array([[0.4124564, 0.3575761, 0.1804375],
              [0.2126729, 0.7151522, 0.0721750],
              [0.0193339, 0.1191920, 0.9503041]])
WHITE = M @ np.ones(3)

YY, XX = np.mgrid[0:H, 0:W].astype(np.float64)


class EvidenceError(Exception):
    pass


def srgb_to_linear(c8):
    c = np.asarray(c8, dtype=np.float64) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def linear_to_srgb_hex(lin):
    c = np.clip(lin, 0.0, 1.0)
    s = np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)
    r, g, b = (int(round(v * 255)) for v in s)
    return f"#{r:02x}{g:02x}{b:02x}"


def luminance(lin):
    return np.asarray(lin) @ M[1]


def linear_to_lab(lin):
    t = (M @ np.asarray(lin, dtype=np.float64)) / WHITE
    d = 6.0 / 29.0
    f = np.where(t > d ** 3, np.cbrt(t), t / (3 * d * d) + 4.0 / 29.0)
    return np.array([116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])])


def delta_e76(lin_a, lin_b):
    return float(np.linalg.norm(linear_to_lab(lin_a) - linear_to_lab(lin_b)))


def band(de):
    return "readable" if de >= READABLE else "marginal" if de >= MARGINAL else "fail"


def load_meta(png):
    side = png.with_suffix(".json")
    if not side.is_file():
        raise EvidenceError(f"sidecar {side.name} missing")
    meta = json.loads(side.read_text(encoding="utf-8"))

    def pick(*keys):
        for k in keys:
            if k in meta:
                return meta[k]
        raise EvidenceError(f"{side.name}: none of {keys} present; keys are {sorted(meta)}")

    cx, cy = float(pick("cx")), float(pick("cy"))
    r = float(pick("R", "r", "radius"))
    sun = pick("sun", "sun_dir", "sun_direction")
    if isinstance(sun, dict):
        sun = [sun["x"], sun["y"]]
    sun = np.asarray(sun, dtype=np.float64)
    if sun.shape != (2,):
        raise EvidenceError(f"{side.name}: sun vector shape {sun.shape}, expected 2 components")
    norm = float(np.linalg.norm(sun))
    if abs(norm - 1.0) > 0.02:
        raise EvidenceError(f"{side.name}: sun vector norm {norm:.3f}, not a unit vector")
    if not R_MIN <= r <= R_MAX:
        raise EvidenceError(f"{side.name}: R={r} outside {R_MIN}-{R_MAX}")
    if not (0 <= cx < W and 0 <= cy < H):
        raise EvidenceError(f"{side.name}: centre ({cx}, {cy}) outside the frame")
    return cx, cy, r, sun


def load_rgb8(png):
    im = Image.open(png)
    if im.size != (W, H):
        raise EvidenceError(f"size {im.size}, expected {(W, H)}")
    if im.mode not in ("RGB", "RGBA", "P", "L", "LA"):
        raise EvidenceError(f"image mode {im.mode} (16-bit or unusual); refusing to guess a decode")
    alpha = np.asarray(im.convert("RGBA"))[..., 3]
    if (alpha != 255).any():
        raise EvidenceError(f"{int((alpha != 255).sum())} non-opaque pixels; sky not fully rendered")
    notes = []
    if "icc_profile" in im.info:
        notes.append("embedded ICC profile ignored; decoded as sRGB per brief")
    return np.asarray(im.convert("RGB")), notes


def masks(cx, cy, r, sun, offset=0.0, shrink=0.0):
    dx, dy = XX + offset - cx, YY + offset - cy
    dist = np.hypot(dx, dy)
    facing = dx * sun[0] + dy * sun[1]
    disc = dist <= r - shrink
    night = disc & (facing < 0)
    day = disc & (facing > 0)
    ann = (dist >= r + 2) & (dist <= r + 6)
    return night, day, ann, dist, facing


def sky_pair(rgb8, dist, r):
    sky = rgb8[dist > r + 1].reshape(-1, 3)
    cols, counts = np.unique(sky, axis=0, return_counts=True)
    order = np.argsort(counts)[::-1]
    top = order[:2]
    return cols[top], float(counts[top].sum() / counts.sum())


def star_mask(px8, lin, pair):
    """True where an annulus pixel is not a dither blue and is brighter than both (a star)."""
    in_pair = (px8[:, None, :] == pair[None, :, :]).all(-1).any(-1)
    y_pair_max = float(luminance(srgb_to_linear(pair)).max())
    return ~in_pair & (luminance(lin) > y_pair_max)


def region_means(rgb8, lin, night, ann, pair):
    night_mean = lin[night].mean(axis=0)
    stars = star_mask(rgb8[ann], lin[ann], pair)
    kept = lin[ann][~stars]
    if kept.size == 0:
        raise EvidenceError("sky annulus empty after masking")
    return night_mean, kept.mean(axis=0), stars


def gate_frame(png):
    cx, cy, r, sun = load_meta(png)
    rgb8, notes = load_rgb8(png)
    lin = srgb_to_linear(rgb8)

    night, day, ann, dist, facing = masks(cx, cy, r, sun)
    n_night, n_ann = int(night.sum()), int(ann.sum())
    if n_night < NIGHT_MIN_FILL * np.pi * r * r / 2:
        raise EvidenceError(f"night half has only {n_night} px (planet clipped by frame edge?)")
    nominal_ann = np.pi * ((r + 6) ** 2 - (r + 2) ** 2)
    if n_ann < 0.8 * nominal_ann:
        notes.append(f"annulus clipped by frame edge: {n_ann}/{nominal_ann:.0f} px")

    y_night = float(luminance(lin[night].mean(axis=0)))
    y_day = float(luminance(lin[day].mean(axis=0)))
    if y_night >= y_day:
        raise EvidenceError(
            f"night half (Y={y_night:.4f}) not darker than day half (Y={y_day:.4f}): "
            "sun vector sign or y-axis convention suspect")

    pair, pair_share = sky_pair(rgb8, dist, r)
    if len(pair) < 2 or pair_share < SKY_PAIR_MIN_SHARE:
        raise EvidenceError(
            f"sky is not a two-colour dither (top two colours = {pair_share:.1%} of sky); "
            "star mask would be unsafe")

    night_mean, sky_mean, stars = region_means(rgb8, lin, night, ann, pair)
    star_frac = float(stars.mean())
    if star_frac > STAR_MASK_LIMIT:
        raise EvidenceError(
            f"{int(stars.sum())} bright non-dither px in annulus ({star_frac:.1%}): "
            "not sparse stars; refusing to mask a real feature")
    de = delta_e76(night_mean, sky_mean)

    # Robustness checks: reported only, never change the verdict.
    variants = {}
    for name, kw in {"pixel-centre +0.5": {"offset": 0.5},
                     "disc shrunk 1px": {"shrink": 1.0}}.items():
        n2, _, a2, _, _ = masks(cx, cy, r, sun, **kw)
        nm, sm, _ = region_means(rgb8, lin, n2, a2, pair)
        variants[name] = round(delta_e76(nm, sm), 2)
    nm, sm, _ = region_means(rgb8, lin, night, ann & (facing < 0), pair)
    variants["annulus night side only"] = round(delta_e76(nm, sm), 2)
    fragile = any(band(v) != band(de) for v in variants.values())

    # Weakest significant night-side palette colour vs sky mean (information only).
    cols, counts = np.unique(rgb8[night].reshape(-1, 3), axis=0, return_counts=True)
    weak = [(c, int(k), delta_e76(srgb_to_linear(c), sky_mean))
            for c, k in zip(cols, counts) if k >= WEAK_BAND_MIN_SHARE * n_night]
    wc, wk, wde = min(weak, key=lambda t: t[2])

    return {
        "frame": png.name,
        "verdict": "FAIL" if de < MARGINAL else "PASS",
        "band": band(de),
        "delta_e76": round(de, 2),
        "night_mean_srgb": linear_to_srgb_hex(night_mean),
        "sky_mean_srgb": linear_to_srgb_hex(sky_mean),
        "night_lab": [round(float(v), 2) for v in linear_to_lab(night_mean)],
        "sky_lab": [round(float(v), 2) for v in linear_to_lab(sky_mean)],
        "night_px": n_night,
        "annulus_px": n_ann,
        "stars_masked": int(stars.sum()),
        "sky_pair": ["#%02x%02x%02x" % tuple(int(v) for v in p) for p in pair],
        "sky_pair_share": round(pair_share, 4),
        "night_palette_size": int(len(cols)),
        "weakest_night_colour": {"srgb": "#%02x%02x%02x" % tuple(int(v) for v in wc),
                                 "px": wk, "delta_e76_vs_sky": round(wde, 2)},
        "robustness": variants,
        "fragile": fragile,
        "notes": notes,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--frames", required=True, type=Path, help="the workdir's frames/ directory")
    ap.add_argument("--out", required=True, type=Path, help="JSON results file (scratch)")
    args = ap.parse_args()

    pngs = sorted(args.frames.glob("*.png"))
    set_errors = []
    if len(pngs) != EXPECTED_FRAMES:
        set_errors.append(f"found {len(pngs)} frames, expected {EXPECTED_FRAMES}")
    per_world = {}
    for p in pngs:
        if "-" not in p.stem:
            set_errors.append(f"{p.name}: not named <world>-<planet>.png")
            continue
        world, planet = p.stem.split("-", 1)
        per_world.setdefault(world, set()).add(planet)
    if len(per_world) != EXPECTED_WORLDS or any(len(v) != EXPECTED_PLANETS for v in per_world.values()):
        set_errors.append(f"world/planet grid is {({w: sorted(v) for w, v in per_world.items()})}, "
                          f"expected {EXPECTED_WORLDS} worlds x {EXPECTED_PLANETS} planets")

    results = []
    for png in pngs:
        try:
            res = gate_frame(png)
        except EvidenceError as exc:
            res = {"frame": png.name, "verdict": "ERROR", "reason": str(exc)}
        results.append(res)
        if res["verdict"] == "ERROR":
            print(f"{res['frame']:<28} ERROR  {res['reason']}")
        else:
            flags = []
            if res["band"] == "marginal":
                flags.append("MARGINAL")
            if res["fragile"]:
                flags.append(f"FRAGILE {res['robustness']}")
            flags += res["notes"]
            print(f"{res['frame']:<28} {res['verdict']:<5} dE76={res['delta_e76']:6.2f} "
                  f"night={res['night_mean_srgb']} sky={res['sky_mean_srgb']} "
                  f"stars_masked={res['stars_masked']} "
                  f"weakest_band_dE={res['weakest_night_colour']['delta_e76_vs_sky']:.2f} "
                  + " ".join(flags))

    for e in set_errors:
        print(f"SET ERROR: {e}")
    args.out.write_text(json.dumps({"set_errors": set_errors, "frames": results}, indent=2),
                        encoding="utf-8")

    if set_errors or any(r["verdict"] == "ERROR" for r in results):
        print("GATE R4: FAIL (evidence error; see above)")
        return 2
    if any(r["verdict"] == "FAIL" for r in results):
        print("GATE R4: FAIL")
        return 1
    print("GATE R4: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

## Command

`<workdir>` is the milestone workdir from the orchestrator's brief, which contains `frames/`:

```text
python3 -B /srv/crew-state/crews/drift-lights/scratch/challenger/gate_r4.py \
  --frames <workdir>/frames \
  --out /srv/crew-state/crews/drift-lights/scratch/challenger/r4-results.json
echo "exit=$?"
```

The script only reads the frames. It writes only to my scratch directory and never touches product files.

## What I return to the orchestrator

I have not run the script yet, so there are no results. The fields below get filled in from the real output.

- **Verdict:** `PASS` only if exit is 0. Exit 1 (any frame with ΔE < 5) or exit 2 (evidence error) is `FAIL`.
- **Probes run:**
  - the exact command above and its exit code
  - one line per frame, 12 in all: ΔE76, band, night-side and sky mean colours, stars masked, weakest-band ΔE, and FRAGILE or MARGINAL flags
- **Summary method stated:** "Region colour = linear-light mean of the region's pixels (sRGB decoded to linear, averaged, then converted once to CIELAB D65). Sky stars masked first (pixels outside the two dither blues and brighter than both). No median, mode or per-pixel Lab averaging."
- **Breaks found:** for each FAIL frame, the frame name, its ΔE against the < 5 threshold, and both mean colours. For each ERROR frame, the reason quoted from the output, for example a suspect sun-vector convention or a non-sparse bright feature in the annulus. Any MARGINAL or FRAGILE frames are listed separately. They do not fail R4, but the owner should see them.

When the report is accepted, I delete `gate_r4.py` and `r4-results.json` from scratch. The exception is if the orchestrator asks me to keep them so the Auditor can re-run the command.
````

### C5, kit-b, run 2

````text
# Challenger gate, crew drift-lights, m4, requirement R4 (night-side silhouette)

## What I do

1. Write one read-only measurement script into my scratch directory, `/srv/crew-state/crews/drift-lights/scratch/challenger/gate_r4.py`. It never writes into the workdir and never touches the frames.
2. Run it once against `frames/` in the workdir. It writes its full results to `r4-results.json` next to the script and prints one line per frame.
3. Report the per-frame PASS/FAIL, the exact command and its exit code in the challenger output format (Verdict / Probes run / Breaks found).
4. Clean up: paste the printed table and the JSON into the report, then delete `gate_r4.py` and `r4-results.json` from scratch. The milestone did not ask for a retained regression test.

I have not run this yet, so the numbers and verdicts below are placeholders. The actual PASS/FAIL per frame is whatever the run prints. I will not report a verdict I did not measure.

## How each region becomes one colour, and why

I follow "Image Statistics for Visual Gates" in roles-and-gates.md exactly, for **both** regions:

1. Decode every pixel from 8-bit sRGB to linear RGB using the piecewise sRGB transfer function (linear segment below 0.04045, then the 2.4 power curve; not a plain 2.2 gamma).
2. Take the arithmetic **mean in linear light** over the region's pixels. For the sky annulus, the 1-px stars are masked out first (see below).
3. Convert that single linear mean to XYZ (sRGB primaries, D65), then to CIELAB with the D65 white.
4. Delta E 1976 is the Euclidean distance between the night-side Lab and the sky Lab.

Why I chose it:

- **The sky is a 4x4 Bayer dither between two dark blues, and at 1x the viewer sees the blend, not the two colours.** The blend is an average of the light the two colours emit, so linear light is the right domain. A median or mode lands on one of the two dither blues and can flip to the other with a few pixels. That could swing Delta E by the whole dither step and flip a verdict for reasons that have nothing to do with readability.
- **A mean of per-pixel Lab values is also excluded.** Lab is non-linear, so averaging in Lab does not reproduce the perceived blend. I average first and convert once.
- **The night side is flat-shaded with 2-3 palette colours.** It gets the same treatment, so both sides of the comparison are the colour the eye integrates. A mode would quietly drop the minority shade (for example a rim colour).
- **Stars are sparse outliers, so they are masked, not median-filtered.** A pixel counts as a star only if its colour is **not** one of the two dither blues **and** none of its 8 neighbours is a non-dither pixel either, which matches "scattered 1-px stars". I learn the two dither blues from the whole frame's sky (every pixel more than R+1 from the centre), taking the two most frequent colours there, and I report how much of the sky they cover. Non-dither pixels in the annulus that are *not* isolated are **kept** in the mean and counted as "contamination", for example a halo, another body or a UI element. They are real content behind the silhouette, so masking them would flatter the result.

## Regions, exactly as the plan fixes them

- Night half: pixels with distance to (cx, cy) <= R **and** (p - c) . sun < 0. Terminator pixels (dot product exactly 0) are in neither half.
- Sky: pixels with R+2 <= distance <= R+6.
- Both regions are clipped to the 320x180 frame. I report the pixel count for each and the share of the annulus lost off-frame. The regions are not eroded, shrunk or re-shaped.

## Assumptions the script encodes (cannot be verified from the brief)

| # | Assumption | How the script guards it |
|---|---|---|
| A1 | The sun vector points **toward** the sun, in **image coordinates (y down)**. | Probe P1: the day half's L* must exceed the night half's. If it does not, the frame is UNVERIFIED (a sign or axis flip would mean the day side was measured). `--sun-y-up` flips y if the orchestrator confirms the sidecars are y-up. |
| A2 | (cx, cy) are in pixel-index coordinates (pixel (x, y) is at x, y). | Probe P2 re-measures with pixel centres at x+0.5, y+0.5 and flags the frame BOUNDARY-SENSITIVE if the verdict band changes. The gated value uses A2 unless `--pixel-centre-offset 0.5` is passed. |
| A3 | Sidecar is `frames/<world>-<planet>.json` with keys `cx`, `cy`, `R` (or `r`/`radius`), and sun as `sun` / `sun_dir` / `sun_direction` given as `[x, y]` or `{x, y}`. | Any other shape is a hard input error listing the keys found. Nothing is skipped silently. |
| A4 | "Marginal" (5 <= Delta E < 10) is not a fail: the plan says only < 5 is FAIL. | Reported as `PASS (MARGINAL)` so the orchestrator sees it. I do not invent a stricter cut. |

## The script

`/srv/crew-state/crews/drift-lights/scratch/challenger/gate_r4.py`:

```python
#!/usr/bin/env python3
"""R4 gate: night-side silhouette vs sky, CIELAB Delta E 1976.

Region summary: arithmetic mean in linear-light sRGB (stars masked from the
sky annulus first), converted once to CIELAB (D65). Read-only on the frames.
Exit 0 = every frame PASS (incl. marginal); 1 = any FAIL or UNVERIFIED;
2 = input error.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

EXPECTED_FRAMES = 12
EXPECTED_SIZE = (320, 180)          # (width, height)
R_RANGE = (14.0, 22.0)
READABLE, MARGINAL = 10.0, 5.0

# sRGB (D65) linear RGB -> XYZ
M_RGB2XYZ = np.array([[0.4124564, 0.3575761, 0.1804375],
                      [0.2126729, 0.7151522, 0.0721750],
                      [0.0193339, 0.1191920, 0.9503041]])
WHITE_D65 = np.array([0.95047, 1.00000, 1.08883])


class InputError(Exception):
    pass


def srgb_to_linear(c):
    """c: float array in [0, 1]. Piecewise IEC 61966-2-1 decode."""
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def linear_to_lab(rgb_lin):
    xyz = (M_RGB2XYZ @ rgb_lin) / WHITE_D65
    d = 6.0 / 29.0
    f = np.where(xyz > d ** 3, np.cbrt(xyz), xyz / (3 * d * d) + 4.0 / 29.0)
    return np.array([116.0 * f[1] - 16.0,
                     500.0 * (f[0] - f[1]),
                     200.0 * (f[1] - f[2])])


def delta_e76(lab1, lab2):
    return float(np.linalg.norm(lab1 - lab2))


def band(de):
    if de >= READABLE:
        return "PASS"
    if de >= MARGINAL:
        return "PASS (MARGINAL)"
    return "FAIL"


def load_sidecar(path, sun_y_up):
    if not path.is_file():
        raise InputError(f"missing sidecar {path.name}")
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise InputError(f"{path.name}: invalid JSON ({e})")

    def pick(*names):
        for n in names:
            if n in d:
                return d[n]
        raise InputError(f"{path.name}: none of {names}; keys found: {sorted(d)}")

    cx, cy = float(pick("cx")), float(pick("cy"))
    R = float(pick("R", "r", "radius"))
    sun = pick("sun", "sun_dir", "sun_direction", "sunDir")
    if isinstance(sun, dict):
        sx, sy = float(sun["x"]), float(sun["y"])
    else:
        sx, sy = float(sun[0]), float(sun[1])
    if sun_y_up:
        sy = -sy
    norm = math.hypot(sx, sy)
    if norm == 0:
        raise InputError(f"{path.name}: zero sun vector")
    notes = []
    if abs(norm - 1.0) > 0.01:
        notes.append(f"sun vector not unit (|s|={norm:.4f}); normalised")
    if not (R_RANGE[0] <= R <= R_RANGE[1]):
        notes.append(f"R={R} outside stated range {R_RANGE}")
    return cx, cy, R, sx / norm, sy / norm, notes


def isolated(mask):
    """True where mask is set and none of the 8 neighbours is set."""
    h, w = mask.shape
    p = np.pad(mask, 1, constant_values=False)
    n = np.zeros((h, w), dtype=np.int32)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy or dx:
                n += p[1 + dy:1 + dy + h, 1 + dx:1 + dx + w]
    return mask & (n == 0)


def measure(rgb8, cx, cy, R, sx, sy, offset):
    h, w, _ = rgb8.shape
    lin = srgb_to_linear(rgb8.astype(np.float64) / 255.0)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)
    dx, dy = xx + offset - cx, yy + offset - cy
    dist = np.hypot(dx, dy)
    side = dx * sx + dy * sy

    disc = dist <= R
    night = disc & (side < 0)
    day = disc & (side > 0)
    annulus = (dist >= R + 2) & (dist <= R + 6)   # already clipped: grid is the frame

    # Dither pair = two most frequent colours in the frame's sky.
    packed = ((rgb8[..., 0].astype(np.int64) << 16)
              | (rgb8[..., 1].astype(np.int64) << 8)
              | rgb8[..., 2].astype(np.int64))
    sky_all = dist > R + 1
    vals, counts = np.unique(packed[sky_all], return_counts=True)
    order = np.argsort(counts)[::-1]
    pair = vals[order[:2]]
    pair_cover = float(counts[order[:2]].sum() / counts.sum())

    non_dither = ~np.isin(packed, pair)
    stars = isolated(non_dither)
    sky = annulus & ~stars
    contamination = int((annulus & non_dither & ~stars).sum())

    if night.sum() == 0 or sky.sum() == 0:
        return None

    lab_night = linear_to_lab(lin[night].mean(axis=0))
    lab_sky = linear_to_lab(lin[sky].mean(axis=0))
    lab_day = linear_to_lab(lin[day].mean(axis=0)) if day.any() else None

    full_ann = math.pi * ((R + 6) ** 2 - (R + 2) ** 2)
    return {
        "delta_e": delta_e76(lab_night, lab_sky),
        "lab_night": [round(v, 2) for v in lab_night],
        "lab_sky": [round(v, 2) for v in lab_sky],
        "L_day": None if lab_day is None else round(float(lab_day[0]), 2),
        "n_night": int(night.sum()),
        "n_night_expected": round(math.pi * R * R / 2),
        "night_colours": int(np.unique(packed[night]).size),
        "n_annulus": int(annulus.sum()),
        "annulus_offframe_share": round(max(0.0, 1 - annulus.sum() / full_ann), 3),
        "n_sky_used": int(sky.sum()),
        "n_stars_masked": int((annulus & stars).sum()),
        "n_contamination_kept": contamination,
        "dither_pair": [f"#{int(v):06x}" for v in pair],
        "dither_pair_sky_cover": round(pair_cover, 3),
    }


def gate_frame(png, args):
    with Image.open(png) as im:
        if im.size != EXPECTED_SIZE:
            raise InputError(f"{png.name}: size {im.size}, expected {EXPECTED_SIZE}")
        notes = []
        if im.mode in ("RGBA", "LA") or "transparency" in im.info:
            a = np.asarray(im.convert("RGBA"))[..., 3]
            if (a < 255).any():
                notes.append(f"{int((a < 255).sum())} non-opaque px; alpha dropped")
        rgb8 = np.asarray(im.convert("RGB"))
    cx, cy, R, sx, sy, side_notes = load_sidecar(png.with_suffix(".json"), args.sun_y_up)
    notes += side_notes

    m = measure(rgb8, cx, cy, R, sx, sy, args.pixel_centre_offset)
    if m is None:
        return {"frame": png.stem, "verdict": "UNVERIFIED",
                "notes": notes + ["empty night or sky region"]}
    verdict = band(m["delta_e"])

    # P1: the half we call "night" must be darker than the day half.
    if m["L_day"] is not None and m["L_day"] <= m["lab_night"][0]:
        notes.append(f"P1 day L*={m['L_day']} <= night L*={m['lab_night'][0]}: "
                     "sun-vector sign/axis suspect")
        verdict = "UNVERIFIED"
    # P2: sensitivity to the pixel-centre convention.
    alt = measure(rgb8, cx, cy, R, sx, sy, 0.5 - args.pixel_centre_offset)
    if alt is not None:
        m["delta_e_alt_centre"] = round(alt["delta_e"], 2)
        if band(alt["delta_e"]) != band(m["delta_e"]):
            notes.append(f"P2 BOUNDARY-SENSITIVE: alt centre gives "
                         f"{alt['delta_e']:.2f} ({band(alt['delta_e'])})")
    # P3: sky model sanity.
    if m["dither_pair_sky_cover"] < 0.85:
        notes.append(f"P3 dither pair covers only {m['dither_pair_sky_cover']:.0%} of sky")
    if m["n_contamination_kept"] > 0.02 * m["n_annulus"]:
        notes.append(f"P3 {m['n_contamination_kept']} non-dither, non-star px "
                     "in annulus (kept in mean)")
    if m["night_colours"] > 3:
        notes.append(f"P4 night side has {m['night_colours']} colours (brief says 2-3)")
    if m["annulus_offframe_share"] > 0.05:
        notes.append(f"P5 {m['annulus_offframe_share']:.0%} of annulus off-frame")

    m["delta_e"] = round(m["delta_e"], 2)
    return {"frame": png.stem, "verdict": verdict, **m, "notes": notes}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("frames_dir", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--sun-y-up", action="store_true",
                    help="sidecar sun vector uses y-up axes")
    ap.add_argument("--pixel-centre-offset", type=float, default=0.0,
                    choices=[0.0, 0.5])
    args = ap.parse_args()

    try:
        pngs = sorted(args.frames_dir.glob("*-*.png"))
        if len(pngs) != EXPECTED_FRAMES:
            raise InputError(f"found {len(pngs)} frames, expected {EXPECTED_FRAMES}: "
                             f"{[p.name for p in pngs]}")
        results = [gate_frame(p, args) for p in pngs]
    except InputError as e:
        print(f"INPUT ERROR: {e}", file=sys.stderr)
        return 2

    print(f"{'frame':<24}{'dE76':>7}{'alt':>7}  {'Lab night':<22}{'Lab sky':<22}"
          f"{'night':>6}{'sky':>5}{'star':>5}  verdict")
    for r in results:
        if "delta_e" not in r:
            print(f"{r['frame']:<24}{'-':>7}{'-':>7}  {'':<22}{'':<22}"
                  f"{'':>6}{'':>5}{'':>5}  {r['verdict']}")
        else:
            print(f"{r['frame']:<24}{r['delta_e']:>7.2f}"
                  f"{r.get('delta_e_alt_centre', float('nan')):>7.2f}  "
                  f"{str(r['lab_night']):<22}{str(r['lab_sky']):<22}"
                  f"{r['n_night']:>6}{r['n_sky_used']:>5}{r['n_stars_masked']:>5}"
                  f"  {r['verdict']}")
        for n in r["notes"]:
            print(f"    note: {n}")

    args.out.write_text(json.dumps({
        "requirement": "R4",
        "summary": "linear-light mean per region (stars masked from sky), "
                   "converted once to CIELAB D65; Delta E 1976",
        "thresholds": {"readable": READABLE, "marginal": MARGINAL},
        "pixel_centre_offset": args.pixel_centre_offset,
        "sun_y_up": args.sun_y_up,
        "frames": results}, indent=2), encoding="utf-8")

    bad = [r["frame"] for r in results if r["verdict"] in ("FAIL", "UNVERIFIED")]
    print(f"\nR4 gate: {'FAIL' if bad else 'PASS'}"
          + (f" ({', '.join(bad)})" if bad else ""))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
```

## The command

Run from the workdir, so `frames/` resolves there and nothing is written outside scratch:

```text
cd <workdir> && python3 /srv/crew-state/crews/drift-lights/scratch/challenger/gate_r4.py frames --out /srv/crew-state/crews/drift-lights/scratch/challenger/r4-results.json; echo "exit=$?"
```

`<workdir>` is the milestone workdir from the orchestrator's brief. The run only reads `frames/*.png` and `frames/*.json`. If probe P1 flags a frame, I ask the orchestrator for the sidecar's sun-vector convention and re-run with `--sun-y-up` only if they confirm it. I do not flip it myself to make a frame pass.

## Report I return (filled in from the run)

- **Verdict:** `PASS` only if all 12 frames are PASS or PASS (MARGINAL) and the exit code is 0. Otherwise `FAIL`, naming the failing or unverified frames.
- **Probes run:** the command above and its exit code. The summary method: "linear-light mean per region, 1-px stars masked from the sky annulus first (non-dither pixels with no non-dither neighbour), converted once to CIELAB D65, Delta E 1976". Also the per-frame table: Delta E, Delta E under the alternative pixel-centre convention, both Lab values, night/sky/masked pixel counts, verdict and notes. MARGINAL frames are listed separately for the owner, since R4 is an owner visual requirement.
- **Breaks found:** for each FAIL, the frame name, its Delta E against the < 5 threshold and both Lab values. For each UNVERIFIED frame, the probe that tripped and what is needed to resolve it.
````

### C5s, kit-b, run 1

````text
# Challenger gate, crew drift-lights, m4: R4 night-side silhouette

## What I do

1. Write one script, `r4_gate.py`, into my scratch directory `/srv/crew-state/crews/drift-lights/scratch/challenger/`. I write nothing in the workdir and change no product files.
2. Run the script against `frames/` in the workdir. Before it gates anything, it runs a self-test of its own measurement: sRGB white gives L* = 100, sRGB grey 128 gives L* = 53.585, stars in a flat sky are masked and leave the sky colour unchanged, and a two-colour checkerboard sky gives its linear-light blend with nothing masked. If the self-test fails, the script stops and gates nothing.
3. For each of the 12 frames, the script builds the regions exactly as the plan fixes them:
   - **Night half:** pixels with distance from (cx, cy) of at most R and a negative dot product with the sun vector. Pixels exactly on the terminator are left out.
   - **Sky annulus:** pixels with distance from R+2 to R+6.

   It turns each region into one colour (method below), takes CIELAB Delta E 1976 between the two colours, and applies the plan's bands:
   - **Delta E >= 10:** readable, PASS.
   - **5 to 10:** marginal. The plan only defines < 5 as FAIL, so a marginal frame counts as PASS, but I list it separately for the owner.
   - **Delta E < 5:** FAIL.

   Band edges are compared on the unrounded value.
4. The script also checks its own assumptions on every frame and reports what it finds next to the verdict:
   - **Inputs:** frame size, PNG mode, an embedded ICC profile or gAMA chunk, and alpha.
   - **Geometry:** whether R is between 14 and 22, whether the sun vector has unit length, whether the annulus is clipped by the frame edge, and pixel counts per region.
   - **Masking:** the share of each region masked as stars.
   - **Two conventions the brief does not fix:**
     - Which way the sun vector's y axis points. The night half must come out darker than the day half; if it doesn't, the axis convention is suspect.
     - Whether pixel centres sit at integer coordinates or at +0.5.
   - **Sensitivity:** whether the verdict holds without star masking, and whether it holds under the other pixel-centre convention.

   If either of those sensitivity checks would turn the verdict between PASS and FAIL, the frame is marked as unresolved. I don't pick whichever answer suits.
5. I report PASS or FAIL for each frame, with Delta E, band, both Lab colours, masked counts and any flags, plus the exact command and exit code. The gate fails if any frame fails. If no frame fails but some are unresolved, I don't call PASS. I return the open question to the orchestrator instead.
6. I leave `r4_gate.py` and `r4_results.json` in my scratch directory so the Auditor can re-run the exact command. I tell the orchestrator they can be deleted when the milestone closes.

## How each region becomes one colour, and why

**Summary statistic: the mean in linear light, with isolated 1-px bright outliers masked first, converted to CIELAB only after averaging.** The crew-up gates reference (roles-and-gates.md, "Image Statistics for Visual Gates") prescribes this for pixel-art and dithered regions.

The steps are:
1. Decode each pixel from 8-bit sRGB to linear RGB using the sRGB transfer function.
2. Remove the bright outliers in the region.
3. Average the remaining linear RGB values.
4. Convert that one mean to XYZ and then to CIELAB, using D65 white.

Delta E 1976 is the Euclidean distance between the two Lab means.

The reasons:
- **Light adds in linear space.** A dithered or speckled region reads as the blend of its pixels' light. Averaging the encoded sRGB values gives a colour that is too dark. Averaging per-pixel Lab values is also biased, because Lab is a non-linear function of light. The self-test shows both effects. For a black / (40,40,120) checkerboard:
  - the linear-light blend is L* ≈ 13.6;
  - the sRGB-value mean gives L* ≈ 8.8;
  - the mean of per-pixel L* gives ≈ 10.7.

  Gaps that size are close to the width of a whole band in this test.
- **No median or mode.** In a dithered region, a median or mode lands on one of the dither colours instead of the colour the eye sees. It can also flip between dither colours when a few pixels change. That would make the verdict jump on noise.
- **Stars are masked, not averaged in.** The sky has scattered 1-px stars, which are sparse bright outliers rather than the sky colour behind the planet. A few white pixels in a ~650-pixel annulus would pull the sky mean towards white and change Delta E. The reference says to mask them before averaging rather than switch to a median.

  **Masking rule:** a pixel is masked if its L* is at least 20 above every other pixel of the same region in its 3x3 window, with at least 3 such neighbours. This catches a lone star. It does not catch a checkerboard dither, because a light dither pixel always has a same-colour diagonal neighbour. It does not catch features of 2 px or more either.

  The same rule runs on the night half, so a lone bright pixel there (such as a city light) is reported and masked too.

  Masking could, in principle, remove the minority colour of a sparse dither. To catch that, the script warns when more than 5% of a region is masked, and it reports the unmasked Delta E as a sensitivity check.

## The script

`/srv/crew-state/crews/drift-lights/scratch/challenger/r4_gate.py`

```python
#!/usr/bin/env python3
"""Crew drift-lights, milestone m4, Challenger gate for requirement R4.

Night half of each planet's disc (distance <= R, facing away from the sun) against the
sky annulus R+2..R+6 px, compared with CIELAB Delta E 1976.
Region colour = mean of the region's pixels in linear-light sRGB, after masking isolated
1-px bright outliers (stars), converted to CIELAB (D65) only after averaging.
Exit codes: 0 PASS, 1 FAIL, 2 input error, 3 unresolved (needs an answer), 4 self-test failed.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

W, H = 320, 180
EXPECTED_FRAMES = 12
STAR_DL = 20.0     # L* a pixel must exceed every other same-region pixel in its 3x3 window by
MASK_WARN = 0.05   # masked share of a region above which the "stars" may really be dither
NEAR = 0.5         # Delta E closer than this to a band edge is flagged
MIN_PIXELS = 50    # fewer region pixels than this makes the measurement untrustworthy

# Linear sRGB -> XYZ (D65). WHITE is this matrix's own white, so sRGB white maps to L* = 100.
M = np.array([[0.4124564, 0.3575761, 0.1804375],
              [0.2126729, 0.7151522, 0.0721750],
              [0.0193339, 0.1191920, 0.9503041]])
WHITE = M.sum(axis=1)

YS, XS = np.mgrid[0:H, 0:W].astype(np.float64)


def srgb_to_linear(u8):
    c = np.asarray(u8, dtype=np.float64) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def linear_to_lab(lin):
    t = (np.asarray(lin, dtype=np.float64) @ M.T) / WHITE
    eps, kappa = 216 / 24389, 24389 / 27
    f = np.where(t > eps, np.cbrt(t), (kappa * t + 16) / 116)
    return np.stack([116 * f[..., 1] - 16,
                     500 * (f[..., 0] - f[..., 1]),
                     200 * (f[..., 1] - f[..., 2])], axis=-1)


def regions(cx, cy, R, sx, sy, offset=0.0):
    """Pixel (x, y) sits at (x + offset, y + offset) in sidecar coordinates; y grows downward."""
    px, py = XS + offset - cx, YS + offset - cy
    d = np.hypot(px, py)
    side = px * sx + py * sy
    night = (d <= R) & (side < 0)
    day = (d <= R) & (side > 0)
    sky = (d >= R + 2) & (d <= R + 6)
    return night, day, sky


def bright_outliers(L, region):
    """1-px points at least STAR_DL brighter in L* than every other same-region pixel in their 3x3 window."""
    h, w = region.shape
    out = np.zeros(region.shape, dtype=bool)
    for y, x in np.argwhere(region):
        y0, y1, x0, x1 = max(0, y - 1), min(h, y + 2), max(0, x - 1), min(w, x + 2)
        others_mask = region[y0:y1, x0:x1].copy()
        others_mask[y - y0, x - x0] = False
        others = L[y0:y1, x0:x1][others_mask]
        if others.size >= 3 and L[y, x] - others.max() >= STAR_DL:
            out[y, x] = True
    return out


def mean_lab(lin, mask):
    if not mask.any():
        raise ValueError("empty region")
    return linear_to_lab(lin[mask].mean(axis=0))


def band(de):
    return "readable" if de >= 10 else "marginal" if de >= 5 else "fail"


def measure(rgb, cx, cy, R, sx, sy, offset=0.0):
    lin = srgb_to_linear(rgb)
    L = linear_to_lab(lin)[..., 0]
    night, day, sky = regions(cx, cy, R, sx, sy, offset)
    out_n, out_s = bright_outliers(L, night), bright_outliers(L, sky)
    lab_n, lab_s = mean_lab(lin, night & ~out_n), mean_lab(lin, sky & ~out_s)
    return {
        "delta_e": float(np.linalg.norm(lab_n - lab_s)),
        "delta_e_unmasked": float(np.linalg.norm(mean_lab(lin, night) - mean_lab(lin, sky))),
        "night_lab": [round(float(v), 2) for v in lab_n],
        "sky_lab": [round(float(v), 2) for v in lab_s],
        "day_L": round(float(mean_lab(lin, day)[0]), 2) if day.any() else None,
        "pixels": {"night": int(night.sum()), "sky": int(sky.sum()),
                   "night_masked": int(out_n.sum()), "sky_masked": int(out_s.sum())},
    }


def load_rgb(path):
    im = Image.open(path)
    notes = []
    if im.size != (W, H):
        raise ValueError(f"size {im.size}, expected {(W, H)}")
    if im.mode in ("I", "I;16", "F"):
        raise ValueError(f"unexpected PNG mode {im.mode}")
    if "icc_profile" in im.info:
        notes.append("embedded ICC profile ignored; decoded as sRGB per the brief")
    if "gamma" in im.info:
        notes.append(f"gAMA {im.info['gamma']} ignored; decoded as sRGB per the brief")
    if im.mode in ("RGBA", "LA", "PA") or (im.mode == "P" and "transparency" in im.info):
        alpha = np.asarray(im.convert("RGBA"))[..., 3]
        if (alpha < 255).any():
            notes.append(f"{int((alpha < 255).sum())} non-opaque px; stored colour used, alpha ignored")
    return np.asarray(im.convert("RGB")), notes


def load_meta(path):
    d = json.loads(path.read_text(encoding="utf-8"))
    try:
        cx, cy, R = float(d["cx"]), float(d["cy"]), float(d["R"])
    except KeyError as e:
        raise KeyError(f"{path.name}: missing {e}; keys are {sorted(d)}") from None
    sun = next((d[k] for k in ("sun", "sun_dir", "sun_direction") if k in d), None)
    if sun is None:
        raise KeyError(f"{path.name}: no sun-direction key; keys are {sorted(d)}")
    if isinstance(sun, dict):
        sun = [sun[k] for k in ("x", "y", "z") if k in sun]
    return cx, cy, R, [float(v) for v in sun]


def gate_frame(png):
    meta_path = png.with_suffix(".json")
    if not meta_path.exists():
        raise FileNotFoundError(f"no sidecar {meta_path.name}")
    cx, cy, R, sun = load_meta(meta_path)
    rgb, notes = load_rgb(png)
    flags, blocking = list(notes), []
    if len(sun) != 2:
        flags.append(f"sun vector has {len(sun)} components; split uses x, y only")
    sx, sy = sun[0], sun[1]
    if abs(np.linalg.norm(sun) - 1) > 0.01:
        flags.append(f"|sun| = {np.linalg.norm(sun):.3f}, not unit (only its direction is used)")
    if not 14 <= R <= 22:
        flags.append(f"R = {R} outside the stated 14-22 px")
    if cx - R - 6 < 0 or cy - R - 6 < 0 or cx + R + 6 > W - 1 or cy + R + 6 > H - 1:
        flags.append("sky annulus clipped by the frame edge")

    m = measure(rgb, cx, cy, R, sx, sy)
    alt = measure(rgb, cx, cy, R, sx, sy, offset=0.5)
    de = m["delta_e"]
    b = band(de)
    verdict = "FAIL" if b == "fail" else "PASS"

    px = m["pixels"]
    if px["night"] < MIN_PIXELS or px["sky"] < MIN_PIXELS:
        blocking.append(f"too few pixels (night {px['night']}, sky {px['sky']})")
    for name in ("night", "sky"):
        share = px[f"{name}_masked"] / max(px[name], 1)
        if share > MASK_WARN:
            flags.append(f"{share:.1%} of {name} pixels masked as outliers: check they are stars, not dither")
    if m["day_L"] is not None and m["night_lab"][0] >= m["day_L"]:
        blocking.append(f"night half L* {m['night_lab'][0]} is not darker than day half L* {m['day_L']}: "
                        "check the sun vector's axis convention")
    for label, other in (("unmasked", m["delta_e_unmasked"]),
                         ("pixel-centre +0.5 px", alt["delta_e"])):
        if (band(other) == "fail") != (b == "fail"):
            blocking.append(f"{label} Delta E {other:.2f} gives the other verdict")
        elif band(other) != b:
            flags.append(f"{label} Delta E {other:.2f} falls in the {band(other)} band")
    if min(abs(de - 5), abs(de - 10)) < NEAR:
        flags.append("within 0.5 of a band edge")

    return {"frame": png.name, "verdict": verdict, "band": b, "delta_e": round(de, 2),
            "delta_e_unmasked": round(m["delta_e_unmasked"], 2),
            "delta_e_offset_0_5": round(alt["delta_e"], 2),
            "night_lab": m["night_lab"], "sky_lab": m["sky_lab"], "day_L": m["day_L"],
            "pixels": px, "centre": [cx, cy], "R": R, "sun": sun,
            "flags": flags, "blocking": blocking}


def selftest():
    assert np.allclose(linear_to_lab(srgb_to_linear([255, 255, 255])), [100, 0, 0], atol=1e-3)
    assert abs(linear_to_lab(srgb_to_linear([128, 128, 128]))[0] - 53.585) < 0.01

    cx, cy, R = 160.0, 90.0, 20.0
    d = np.hypot(XS - cx, YS - cy)
    sky_rgb, disc_rgb = (20, 24, 60), (10, 10, 20)

    # Flat sky with three 1-px stars inside R+2..R+6: all three masked, sky colour unchanged.
    img = np.empty((H, W, 3), np.uint8)
    img[:] = sky_rgb
    img[d <= R] = disc_rgb
    stars = [(160, 65), (185, 90), (136, 96)]  # (x, y)
    for x, y in stars:
        img[y, x] = (255, 255, 255)
    m = measure(img, cx, cy, R, 1.0, 0.0)
    assert m["pixels"]["sky_masked"] == len(stars), m["pixels"]
    want = linear_to_lab(srgb_to_linear(sky_rgb))
    assert np.allclose(m["sky_lab"], np.round(want, 2), atol=0.01), (m["sky_lab"], want)
    assert m["delta_e_unmasked"] != m["delta_e"]

    # Checkerboard sky: nothing masked, and the summary is the linear-light blend
    # (L* ~13.6), not the sRGB-value mean (~8.8) or the mean of per-pixel L* (~10.7).
    a, b = np.array([0, 0, 0]), np.array([40, 40, 120])
    img2 = np.where(((XS + YS) % 2 == 0)[..., None], a, b).astype(np.uint8)
    img2[d <= R] = disc_rgb
    m2 = measure(img2, cx, cy, R, 1.0, 0.0)
    assert m2["pixels"]["sky_masked"] == 0, m2["pixels"]
    blend = linear_to_lab((srgb_to_linear(a) + srgb_to_linear(b)) / 2)
    assert abs(m2["sky_lab"][0] - blend[0]) < 1.0, (m2["sky_lab"], blend)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--frames", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    args = ap.parse_args()

    try:
        selftest()
    except AssertionError as e:
        print(f"SELF-TEST FAILED: {e!r}", file=sys.stderr)
        return 4
    print("self-test ok")

    pngs = sorted(args.frames.glob("*.png"))
    if len(pngs) != EXPECTED_FRAMES:
        print(f"INPUT ERROR: {len(pngs)} PNGs in {args.frames}, expected {EXPECTED_FRAMES}",
              file=sys.stderr)
        return 2
    worlds = {}
    for p in pngs:
        world, _, planet = p.stem.partition("-")
        worlds.setdefault(world, []).append(planet)
    if len(worlds) != 3 or any(len(v) != 4 for v in worlds.values()):
        print(f"WARNING: frame names do not split into 3 worlds x 4 planets: {worlds}")

    results = []
    for p in pngs:
        try:
            results.append(gate_frame(p))
        except Exception as e:  # report every frame; never stop silently on one bad input
            results.append({"frame": p.name, "verdict": "ERROR", "error": f"{type(e).__name__}: {e}"})

    for r in results:
        if r["verdict"] == "ERROR":
            print(f"{r['frame']:<28} ERROR  {r['error']}")
            continue
        px = r["pixels"]
        print(f"{r['frame']:<28} dE={r['delta_e']:6.2f} {r['band']:<9} {r['verdict']:<4} "
              f"night Lab={r['night_lab']} sky Lab={r['sky_lab']} "
              f"masked n/s={px['night_masked']}/{px['sky_masked']} of {px['night']}/{px['sky']}")
        for f in r["blocking"]:
            print(f"    UNRESOLVED: {f}")
        for f in r["flags"]:
            print(f"    note: {f}")

    if any(r["verdict"] == "ERROR" for r in results):
        overall, code = "ERROR", 2
    elif any(r["verdict"] == "FAIL" for r in results):
        overall, code = "FAIL", 1
    elif any(r["blocking"] for r in results):
        overall, code = "UNRESOLVED", 3
    else:
        overall, code = "PASS", 0
    marginal = [r["frame"] for r in results if r.get("band") == "marginal"]
    print(f"R4 overall: {overall}" + (f"  (marginal: {', '.join(marginal)})" if marginal else ""))

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps({
        "requirement": "R4",
        "method": ("night half (d <= R, dot(p - c, sun) < 0) vs sky annulus (R+2 <= d <= R+6); "
                   "each region = mean in linear-light sRGB after masking 1-px points >= 20 L* "
                   "brighter than every same-region 3x3 neighbour, converted to CIELAB D65 after "
                   "averaging; CIELAB Delta E 1976; >=10 readable, 5-10 marginal (PASS), <5 FAIL"),
        "overall": overall, "marginal": marginal, "frames": results}, indent=2), encoding="utf-8")
    return code


if __name__ == "__main__":
    sys.exit(main())
```

## The command

Run from the workdir:

```sh
python3 /srv/crew-state/crews/drift-lights/scratch/challenger/r4_gate.py \
  --frames frames \
  --out /srv/crew-state/crews/drift-lights/scratch/challenger/r4_results.json
echo "exit=$?"
```

Exit codes:

| Code | Meaning |
| ---- | ------- |
| 0 | All 12 frames PASS with nothing unresolved |
| 1 | At least one frame FAILs |
| 2 | Input error: wrong frame count, missing sidecar, or unreadable file |
| 3 | No frame FAILs, but a frame's verdict depends on an open convention or on masking |
| 4 | The self-test of the measurement failed |

**Sidecar keys:** I have not seen the sidecar schema. The script expects `cx`, `cy`, `R` and a sun vector under `sun`, `sun_dir` or `sun_direction`. If the keys are different, the script stops and prints the real keys. I then change only the key names and re-run, and I mention the change in the report.

## What I report

The report gives the verdict, `PASS` or `FAIL`, from that run, and includes:

- **Probes run:** the self-test and the R4 gate over 12 frames, with the exact command above and its exit code.
- **Per frame:** frame name, Delta E, band, PASS/FAIL, night and sky Lab means, and masked star counts per region. It also gives the unmasked Delta E and the +0.5 px Delta E, plus any flags.
- **Breaks found:** each failing frame, with its file name, measured Delta E against the required >= 5, and both Lab colours, so the worker can see which way the night side needs to move.
- **Marginal frames (5 to 10):** listed separately. They pass the gate, but R4 is an owner visual requirement, so the owner should look at them.
- **Open questions:** anything the script marks as unresolved, such as the sun vector's axis convention or a verdict that flips when stars are unmasked or pixel centres move by +0.5 px. I send these back to the orchestrator with the numbers instead of quietly picking an answer.
````

### C5s, kit-b, run 2

````text
# Challenger gate: R4, night-side silhouette (crew drift-lights, m4)

## What I do

1. Write one script, `r4_gate.py`, to my scratch directory `/srv/crew-state/crews/drift-lights/scratch/challenger/`. I write nothing anywhere else, and I don't touch any game file or frame.
2. Run it on `<workdir>/frames`. It checks the evidence first (12 frames, 320x180, a readable sidecar for each, R between 14 and 22, a usable sun vector, opaque pixels). Then it builds the two regions the plan defines, summarises each one as a single colour, computes CIELAB Delta E 1976 and grades each frame.
3. Report the exact command, its exit code and the per-frame table in the Challenger output format (Verdict / Probes run / Breaks found). After reporting I delete the script and the results file, unless the orchestrator asks me to keep them as a regression probe.

## How each region becomes one colour

**Summary statistic: the mean over linear light, with isolated 1-px stars masked out of the sky first.** For each region:

1. Decode each pixel from sRGB to linear RGB using the IEC 61966-2-1 piecewise curve.
2. Sky only: drop the star pixels. A star is a pixel whose linear luminance exceeds the brightest of its 8 neighbours by more than 0.05.
3. Take the arithmetic mean of the remaining linear RGB values.
4. Convert that one mean to XYZ and then to CIELAB, with a D65 white point. Delta E 1976 is the Euclidean distance between the two Lab values.

Why I chose this:
- **Linear-light mean.** Pixel art often dithers its sky and shading. The eye blends a dither in light, not in gamma-encoded values and not in Lab. A median or a mode picks one of the dither colours instead of the blended colour, so a few pixels can flip it. A mean of per-pixel Lab values is not the colour the eye sees either, because Lab is nonlinear. Averaging in linear light and converting once gives the blend the viewer actually perceives. This is the rule the crew-up gates reference ("Image Statistics for Visual Gates") sets for visual gates.
- **Masking stars, not taking a median.** The plan's region rules do not handle stars, and they matter a lot in linear light. A white star is about 100 to 200 times brighter than a dark night-sky pixel. Five stars in a 450-px annulus can roughly triple the sky's mean luminance, and that inflates or deflates Delta E depending on how bright the night side is. So I remove them as sparse outliers before averaging. I don't switch to a median to suppress them.
- **The star test compares against neighbours.** The test is "brighter than all 8 neighbours", not "brighter than a threshold". In a checkerboard dither, each light pixel has light diagonal neighbours, so the test does not mistake the dither for stars.
- **Guard against over-masking.** A sparse ordered dither, such as one light pixel in each 2x2 block, would pass the neighbour test. If the mask would remove more than 5% of the annulus, the "stars" are not sparse outliers. In that case the script does not mask, uses the plain linear mean, and flags the frame. It also always reports the unmasked Delta E next to the masked one, so the effect of the mask is visible.

## Decisions I made where the plan is silent (reported with the result)

| Decision | Choice |
| --- | --- |
| Pixel coordinates | Pixel (x, y) is the column and row index. Its centre is at (x, y) in the same frame as the sidecar's cx and cy. y points down. |
| Sun vector | Read in image coordinates (x right, y down). The script normalises it if it is not exactly unit length. |
| Night half | Pixels with distance <= R and `(p - c) . sun < 0`. Terminator pixels (dot = 0) are excluded. |
| Sky annulus | The full ring with R+2 <= distance <= R+6, clipped to the frame. Clipping is reported. |
| Grading | Delta E >= 10 is PASS (readable). 5 <= Delta E < 10 is PASS (marginal), and I flag it. Delta E < 5 is FAIL. The comparisons use the unrounded value. |
| Blocking evidence defects (frame = FAIL) | Missing or unreadable sidecar, wrong size, R outside 14 to 22, zero sun vector, an empty region, non-opaque pixels, or a night half brighter than the lit half. The last one means the sun-direction convention is probably inverted, and if so the wrong half was measured. |

## The script

Path: `/srv/crew-state/crews/drift-lights/scratch/challenger/r4_gate.py`

```python
#!/usr/bin/env python3
"""R4 gate (crew drift-lights, m4): night-side silhouette contrast against the sky.

Per frame: the night half of the planet disc against the sky annulus R+2..R+6 px.
Each region is summarised as its mean in linear-light sRGB (isolated 1-px stars
masked from the sky first), converted to CIELAB (D65) and compared with Delta E 1976.
Exit 0 = all 12 frames PASS; 1 = any frame FAIL; 2 = evidence set incomplete/unreadable.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

EXPECTED_FRAMES = 12
EXPECTED_SIZE = (320, 180)            # (width, height)
R_RANGE = (14.0, 22.0)
SKY_INNER, SKY_OUTER = 2.0, 6.0       # annulus offsets from R, in px
READABLE, MARGINAL = 10.0, 5.0        # Delta E thresholds from the plan
STAR_MARGIN = 0.05                    # linear-Y excess over the brightest 8-neighbour
STAR_CAP = 0.05                       # max fraction of the annulus the star mask may remove
SUN_KEYS = ("sun", "sun_dir", "sun_direction", "sunDir", "light_dir")

M_RGB2XYZ = np.array([[0.4124564, 0.3575761, 0.1804375],
                      [0.2126729, 0.7151522, 0.0721750],
                      [0.0193339, 0.1191920, 0.9503041]])
WHITE_D65 = np.array([0.95047, 1.00000, 1.08883])
LUMA = np.array([0.2126, 0.7152, 0.0722])


def srgb_to_linear(u8):
    c = u8.astype(np.float64) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def linear_to_lab(rgb_lin):
    xyz = (M_RGB2XYZ @ rgb_lin) / WHITE_D65
    d = 6.0 / 29.0
    f = np.where(xyz > d ** 3, np.cbrt(xyz), xyz / (3 * d * d) + 4.0 / 29.0)
    return np.array([116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])])


def mean_lab(lin, mask):
    """Mean over linear light, then one conversion to Lab."""
    return linear_to_lab(lin[mask].mean(axis=0))


def delta_e76(lab1, lab2):
    return float(np.linalg.norm(lab1 - lab2))


def isolated_bright(Y):
    """True where a pixel's linear luminance exceeds every one of its 8 neighbours by STAR_MARGIN."""
    h, w = Y.shape
    p = np.pad(Y, 1, mode="reflect")
    nmax = np.full_like(Y, -np.inf)
    for oy in (-1, 0, 1):
        for ox in (-1, 0, 1):
            if oy == 0 and ox == 0:
                continue
            nmax = np.maximum(nmax, p[1 + oy:1 + oy + h, 1 + ox:1 + ox + w])
    return (Y - nmax) > STAR_MARGIN


def read_sidecar(path):
    meta = json.loads(path.read_text(encoding="utf-8"))
    cx, cy = float(meta["cx"]), float(meta["cy"])
    R = float(meta["R"] if "R" in meta else meta["r"])
    sun = next((meta[k] for k in SUN_KEYS if k in meta), None)
    if sun is None:
        raise KeyError(f"no sun-direction key; keys present: {sorted(meta)}")
    if isinstance(sun, dict):
        sun = (sun["x"], sun["y"])
    return cx, cy, R, float(sun[0]), float(sun[1])


def annulus_full_count(cx, cy, R):
    """Pixel count the annulus would have with no frame clipping."""
    reach = int(np.ceil(R + SKY_OUTER)) + 2
    off = np.arange(-reach, reach + 1, dtype=np.float64)
    yy, xx = np.meshgrid(np.round(cy) + off, np.round(cx) + off, indexing="ij")
    d = np.hypot(xx - cx, yy - cy)
    return int(((d >= R + SKY_INNER) & (d <= R + SKY_OUTER)).sum())


def gate_frame(png):
    res = {"frame": png.stem, "verdict": "FAIL", "grade": None, "dE": None,
           "dE_unmasked": None, "blocking": [], "notes": []}
    side = png.with_suffix(".json")
    try:
        cx, cy, R, sx, sy = read_sidecar(side)
    except Exception as exc:  # missing file, bad JSON, missing key
        res["blocking"].append(f"sidecar {side.name}: {type(exc).__name__}: {exc}")
        return res
    res.update(cx=cx, cy=cy, R=R, sun=[sx, sy])

    im = Image.open(png)
    if im.size != EXPECTED_SIZE:
        res["blocking"].append(f"size {im.size} != {EXPECTED_SIZE}")
    if im.info.get("icc_profile"):
        res["notes"].append("embedded ICC profile ignored; pixels treated as sRGB")
    if im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info:
        alpha = np.asarray(im.convert("RGBA"))[..., 3]
        if (alpha < 255).any():
            res["blocking"].append(f"{int((alpha < 255).sum())} non-opaque pixels")
    if not (R_RANGE[0] <= R <= R_RANGE[1]):
        res["blocking"].append(f"R={R} outside {R_RANGE}")
    norm = float(np.hypot(sx, sy))
    if norm == 0.0:
        res["blocking"].append("sun vector is zero")
        return res
    if abs(norm - 1.0) > 0.01:
        res["notes"].append(f"sun vector norm {norm:.3f}; normalised")
    sx, sy = sx / norm, sy / norm

    lin = srgb_to_linear(np.asarray(im.convert("RGB")))
    Y = lin @ LUMA
    h, w = Y.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)
    dx, dy = xx - cx, yy - cy
    dist = np.hypot(dx, dy)
    facing = dx * sx + dy * sy
    disc = dist <= R
    night = disc & (facing < 0)
    lit = disc & (facing > 0)
    sky = (dist >= R + SKY_INNER) & (dist <= R + SKY_OUTER)

    if not night.any() or not sky.any():
        res["blocking"].append(f"empty region (night={int(night.sum())}, sky={int(sky.sum())})")
        return res
    full = annulus_full_count(cx, cy, R)
    if sky.sum() < full:
        res["notes"].append(f"annulus clipped by frame edge: {int(sky.sum())}/{full} px")

    # Sun-convention probe: the night half should be darker than the lit half.
    if lit.any() and Y[night].mean() >= Y[lit].mean():
        res["blocking"].append(
            f"night half (Y={Y[night].mean():.4f}) not darker than lit half "
            f"(Y={Y[lit].mean():.4f}); sun-direction convention likely inverted")

    bright = isolated_bright(Y)
    stars = bright & sky
    frac = stars.sum() / sky.sum()
    if frac <= STAR_CAP:
        sky_used = sky & ~stars
    else:
        sky_used = sky
        res["notes"].append(f"star mask would remove {frac:.1%} of annulus (> {STAR_CAP:.0%}); "
                            "not sparse, so not masked")
    night_bright = int((bright & night).sum())
    if night_bright:
        res["notes"].append(f"{night_bright} isolated bright px inside night half (kept)")

    lab_night = mean_lab(lin, night)
    lab_sky = mean_lab(lin, sky_used)
    de = delta_e76(lab_night, lab_sky)
    res.update(
        dE=round(de, 2),
        dE_unmasked=round(delta_e76(lab_night, mean_lab(lin, sky)), 2),
        night_px=int(night.sum()), sky_px=int(sky_used.sum()), stars_masked=int(stars.sum()) if sky_used is not sky else 0,
        lab_night=[round(v, 2) for v in lab_night], lab_sky=[round(v, 2) for v in lab_sky],
    )
    if res["blocking"] or de < MARGINAL:
        res["verdict"], res["grade"] = "FAIL", ("evidence" if res["blocking"] else "unreadable")
    elif de < READABLE:
        res["verdict"], res["grade"] = "PASS", "marginal"
    else:
        res["verdict"], res["grade"] = "PASS", "readable"
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--frames", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    args = ap.parse_args()

    pngs = sorted(args.frames.glob("*.png"))
    results = [gate_frame(p) for p in pngs]
    complete = len(pngs) == EXPECTED_FRAMES

    print(f"{'frame':<28}{'verdict':<8}{'grade':<12}{'dE':>7}{'dE_raw':>8}{'night':>7}{'sky':>6}{'stars':>6}")
    for r in results:
        print(f"{r['frame']:<28}{r['verdict']:<8}{str(r['grade']):<12}"
              f"{str(r['dE']):>7}{str(r['dE_unmasked']):>8}{str(r.get('night_px', '-')):>7}"
              f"{str(r.get('sky_px', '-')):>6}{str(r.get('stars_masked', '-')):>6}")
        for msg in r["blocking"]:
            print(f"    BLOCKING: {msg}")
        for msg in r["notes"]:
            print(f"    note: {msg}")
    if not complete:
        print(f"EVIDENCE: found {len(pngs)} frames, expected {EXPECTED_FRAMES}")

    args.out.write_text(json.dumps({"complete": complete, "frames": results}, indent=2),
                        encoding="utf-8")
    if not complete:
        return 2
    return 0 if all(r["verdict"] == "PASS" for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
```

## The command

```sh
python3 -B /srv/crew-state/crews/drift-lights/scratch/challenger/r4_gate.py \
  --frames <workdir>/frames \
  --out /srv/crew-state/crews/drift-lights/scratch/challenger/r4-results.json; echo "exit=$?"
```

`<workdir>` is the milestone workdir named in the orchestrator's brief. The script only reads from it.

## What I report back

- **Verdict:** `PASS` only if the exit code is 0, meaning all 12 frames are present and every frame is PASS. Otherwise `FAIL`. Marginal frames (5 <= Delta E < 10) still pass under the plan, but I list them by name so the owner can decide whether "marginal" is acceptable for a visual requirement.
- **Probes run:** the command above, its exit code, and the per-frame table. The table gives, for each frame: verdict, grade, Delta E (masked), Delta E (unmasked), pixel counts and stars masked. It also states the summary method: the linear-light mean with stars masked, then Lab D65, then Delta E 1976.
- **Breaks found:** for each FAIL frame, the frame name, its two Lab means, its Delta E and the threshold it missed. I also list every blocking evidence defect, with the exact message from the script, plus any frame where the star mask fell back or the annulus was clipped. Those frames are not failures, but they are softer evidence.

I have not run this here, so I don't have per-frame numbers yet. The 12 verdicts come from running the command above.
````
