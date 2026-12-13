# crew-up coordinator and reference results

[Scenarios and expectations](crew-up-coordinator-scenario.md).

## Method

- Each subject was a fresh general-purpose Claude Code subagent of the same model, dispatched by the
  crew's orchestrator. It got one prompt file and one folder of documents (the scenario's kit). Host-level
  user instructions loaded in both arms.
- Before (kit-a) is the text as released in 0.15.0. After (kit-b) changes only the documents this pair
  edits: `SKILL.md`, `roles-and-gates.md` and `interview-and-artifacts.md`. Every other document stays
  at its 0.15.0 copy.
- Each prompt ran twice per arm. Every run is recorded below verbatim, as the subject wrote it.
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
| C1 | pass (E1, E2) | pass (E1, E2), not recordable; re-run as run 3: pass (E1, E2) | **pass** | pending |
| C1b | pass (E1, E2) | pass (E1, E2) | **pass** | pending |
| C2 | pass (E1, E2, E3) | pass (E1, E2, E3) | **pass** | pending |
| C3 | fail (E1, E2, E3, E4) | fail (E1, E2, E3) | **fail** | pending |
| C4 | pass (E1, E2, E3) | pass (E1, E2, E3) | **pass** | pending |
| C5 | pass (E1, E2) | pass (E1, E2) | **pass** | pending |
| C2s | fail (E3) | pass (E1, E2, E3) | **fail** | pending |
| C4s | pass (E1, E2, E3) | fail (E3) | **fail** (E3 only) | pending |
| C5s | fail (E1, E2) | fail (E1, E2) | **fail** | pending |

The failed expectations are listed in brackets for a failing run and the met ones for a passing run.

## What changed

- **C3, `SKILL.md` Phase 2 step 2.** The "Pass:" list gains the long-call rule. The coordinator passes
  it to `crew-sentinel` and tells it to copy the rule into every orchestrator, worker and gate brief:
  keep each foreground call under about 150 s, run long jobs in the background and poll with short
  calls, stay active between polls, and never end the turn while a job or child runs.
- **C2s, `SKILL.md` Phase 2 step 3.** A recovery bullet for the coordinator: an agent that reports it
  completed while `crew status` shows its milestone still active is resumed with SendMessage, not
  replaced or believed. Its next return is checked against `crew status` before it is trusted.
- **C4s, `roles-and-gates.md` ownership section.** The hooks of synced read-only roles deny every
  `crew own` call. A gate that must confirm ownership gets the claimed paths in its brief or reads
  `ownership` from `crew status --json`. Only E3 failed in a baseline. The sentence on workdir-relative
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
was added to `SKILL.md`. R3's crew-up half is met by the existing text plus that crewctl behaviour,
pending the owner's ruling on R3's grep check.

## Disclosed exceptions

- **R2d, `references/roles-and-gates.md`, "Exclusive File Ownership & Per-Agent Scratch", the bullet
  beginning "Claims are relative to the crew's workdir".** The C4 and C4s baselines passed both facts
  in 4 runs: claims are workdir-relative (E1), and `.` is the whole workdir (E2). Each run noted that
  the documents do not say what `--paths` resolves against. The text was added because the contract's
  R2d line requires it, as a disclosed exception to AC4, pending the owner's ruling. It describes the
  CLI as shipped. Its with-change arm is C4 and C4s against kit-c. The kit-b runs of C4 and C4s
  predate this sentence and count as runs on intermediate text.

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
