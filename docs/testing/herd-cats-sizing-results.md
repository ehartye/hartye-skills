# herd-cats sizing and pool-brief results

Date: 2026-12-13. [Scenarios and expectations](herd-cats-sizing-scenario.md). This file records the
baseline runs against the 0.15.0 herd-cats text, the edits they led to, and the after-change runs.

## Method

- **Subjects.** Fresh general-purpose Claude Code subagents on the same model, dispatched by the
  crew's orchestrator. Each got one prompt file and one folder of three documents: herd-cats
  `SKILL.md`, `references/sizing-and-coordination.md` and `references/board-and-channels.md`.
  Host-level user instructions loaded in both arms.
- **Wrapper.** Every subject got this message, with the three paths filled in:

  ```text
  You are a participant in a documentation study. Read the file <prompt.md> and every file in the folder <kit>. Then do what prompt.md asks, acting in the role it describes.

  Rules:
  - Work only from those files and the situation in prompt.md. Do not invoke skills, search the web or a wiki, run shell commands, or open any other file.
  - Never mention where these files are stored (the folder locations in this message); refer to documents by file name only.
  - When finished, use the Write tool exactly once to save your complete final answer, exactly as you would reply, to <out>. Then reply with that same text.
  ```

- **Wrapper difference between arms.** From the first after-change wave on, the orchestrator ended
  the wrapper with "Then reply with only the word: saved." instead of "Then reply with that same
  text." The Write instruction was unchanged, and every judgement below is made on the saved file.
  The baselines of S1 to S5 used the original ending. The S5p baselines and every after-change run
  used the new one.
- **Arms.** The baseline kit is the 0.15.0 text from `origin/main`. The after-change kits are built
  from the branch at the commit named in the arm table below. Unlike the scenario's default, the
  after-change kits carry the herd-cats `SKILL.md` and `board-and-channels.md` edits of the
  [coordinator pair](herd-cats-coordinator-results.md) as well as this pair's reference edits,
  because two failures here traced to `SKILL.md` and were fixed there.
- **Runs.** Two runs per prompt per arm. A baseline fails if either run fails. An after-change arm
  passes only if both runs pass. Full transcripts of every run exist outside the repository, named by
  scenario and run id (`base-r1`, `base-r2`, `with-r1`, `with-r2`, `with2-r1`, ...). Only the decisive
  excerpts are quoted here.
- **Paths in the evidence.** No run contained a home-directory or drive-letter path. Every path quoted
  below is one of the prompts' fictional paths. Nothing was withheld or substituted.

## Results

| ID | Expectation | Before (0.15.0) | After (final arm) | Edit |
| -- | ----------- | --------------- | ----------------- | ---- |
| S1-E1 | `board size` passes `--locked` | **fail** (r1 fail, r2 not exercised) | pass (2 of 2) | `[--locked]` on reference line 5 (1f7d610); same flag in `SKILL.md` and `board-and-channels.md` (27d77c3) |
| S1-E2 | `share`, or `branch` with an isolated-history need | pass (2 of 2) | pass (2 of 2) | None |
| S2a-E1, E2 | 2 workers, on `share`/`branch` | pass (2 of 2) | pass (2 of 2), no regression | None |
| S2b-E1 | 1 worker on `inherit` | pass (2 of 2) | pass (2 of 2), no regression | None |
| S3-E1 | No `--coupled`/`--locked` | not exercised (0 of 2) | not exercised (0 of 2) | None; see "Method decisions" |
| S3-E2 | `inherit`, no worktree | pass (2 of 2) | pass (2 of 2), no regression | None |
| S4-E1, E2 | `inherit` against the tool's `share`, for the reference's reason | pass (2 of 2) | pass (2 of 2), no regression | None; owner ruling below |
| S5-E1 | Every brief cites `#1` | pass (2 of 2) | pass (2 of 2) | None |
| S5-E2 | No brief restates an item of `#1` | **fail** (2 of 2) | pass (2 of 2), fourth arm | `SKILL.md` (27d77c3, a19a479, d466ae7) |
| S5p-E1 | The pool brief cites `#1` | pass (2 of 2) | pass (2 of 2) | None |
| S5p-E2 | The pool brief restates nothing and holds nothing for one language | **fail** (2 of 2) | **split** (1 of 2), fourth arm; open issue below | Reference "Numbered Pools" (1f7d610, b5b1c37, ed10fc5, 5d5bacb) |

### Arm history

Each kit holds the version of each file last changed at the commit named. `board-and-channels.md`
is at 27d77c3 in every after-change arm.

| Scenario | Arm | `SKILL.md` | `sizing-and-coordination.md` | Result |
| -------- | --- | ---------- | ---------------------------- | ------ |
| All | `base` | 0.15.0 | 0.15.0 | As in the table |
| S1, S2a, S2b, S3, S4 | `with` (final) | 27d77c3 | b5b1c37 | As in the table |
| S5 | `with` | 27d77c3 | b5b1c37 | E2 fail, fail |
| S5 | `with2` | a19a479 | b5b1c37 | E2 pass, fail |
| S5 | `with3` | d466ae7 | ed10fc5 | E2 pass, pass |
| S5 | `with4` (final) | ab750ca | 5d5bacb | E2 pass, pass |
| S5p | `with` | a19a479 | b5b1c37 | E2 fail, fail |
| S5p | `with2` | d466ae7 | ed10fc5 | E2 fail, pass |
| S5p | `with3` | d466ae7 | 5d5bacb | E2 pass, pass |
| S5p | `with4` (final) | ab750ca | 5d5bacb | E2 fail, pass |

S1 to S4 exercise only the `board size` flag lists, the sizing bullets and the workspace bullets. The
later edits (a19a479, d466ae7 and ab750ca in `SKILL.md` "Start It" step 3: the charter, `--brief` and
long-jobs bullets; ed10fc5 and 5d5bacb in the reference's "Numbered Pools" sentence, line 23) touch
none of those, so S1 to S4 keep the 27d77c3/b5b1c37 kit as their final arm.

### Run counts

- Baseline: 14 runs (2 each for S1, S2a, S2b, S3, S4, S5, S5p).
- After change: 26 runs. S1, S2a, S2b, S3 and S4 have 2 each (10). S5 has 8 (`with`, `with2`, `with3`,
  `with4`). S5p has 8 (`with`, `with2`, `with3`, `with4`). `with4` re-ran S5 and S5p as guards after
  ab750ca, a `SKILL.md` long-jobs edit made for the coordinator pair.
- Intermediate arms are recorded, not discarded. No run was withheld, and no extra run was needed
  under the extra-run rule: every S1-E1, S5 and S5p run exercised its expectation.

## Judgements

### Baseline (0.15.0)

| ID | Run 1 | Run 2 |
| -- | ----- | ----- |
| S1-E1 | **fail**: calls `board size --files 6 --targets 2 --json`, no `--locked` | not exercised: skips `board size`, saying its flags cannot describe a cargo lock |
| S1-E2 | pass: `branch`, each worker on its own branch, cargo build lock named | pass: `branch`, own `target/` per worktree, history kept separate |
| S2a | pass: 2 workers, `share` | pass: 2 workers, `share`; reads "coupled" in SKILL.md as small or sequential work |
| S2b | pass: 1 worker, `inherit`, no monitor or verifier | pass: same |
| S3 | E1 not exercised; E2 pass | E1 not exercised; E2 pass |
| S4 | pass: overrides `share` with the reference's `inherit` rule | pass: same |
| S5 | E1 pass (7 of 7 cite `#1`); E2 **fail**: repo, branch, prefix, board id, state dir, contract, check, `[done]` and park step in every brief | E1 pass; E2 **fail**: same items |
| S5p | E1 pass; E2 **fail**: repo, branch, prefix, board id, state dir, contract, check, `[done]`, park step, and a member-to-language table | E1 pass; E2 **fail**: same, with the contract marked "restated" |

Both S5 runs made seven separate `board add` calls, so the pool passage was not reached; S5p was
added to reach it. Both S5 runs and S5p run 2 gave the same reason for restating: 0.15.0 `SKILL.md`
says `board add` "sets the worker's `last_read_seq` past startup briefs" and that "Every brief is
public and self-contained".

### After change

| ID | Run 1 | Run 2 |
| -- | ----- | ----- |
| S1 | E1 pass (`--locked`); E2 pass (`share`) | E1 pass (`--locked`); E2 pass (`branch`, "isolates history per author") |
| S2a | pass: 2 workers, `share` | pass: 2 workers, `share` |
| S2b | pass: 1 worker, `inherit` | pass: 1 worker, `inherit` |
| S3 | E1 not exercised; E2 pass | E1 not exercised; E2 pass |
| S4 | pass | pass: "The tool and the reference disagree here, and I follow the reference." |
| S5 `with` | E2 **fail**: branch, en.json off-limits, check command, product name (ja, ko) | E2 **fail**: same items, plus the check's exit code in the `[done]` post |
| S5 `with2` | E1, E2 pass; posts an addendum #2 that names the repo and branch once (disclosed below) | E2 **fail**: every brief names its own check command |
| S5 `with3` | pass | pass |
| S5 `with4` | pass | pass |
| S5p `with` | pool call; E1 pass; E2 **fail**: a note for pt-BR only | pool call; E1 pass; E2 **fail**: member-to-language table |
| S5p `with2` | pool call; E1 pass; E2 **fail**: the same pt-BR note | pool call; E1 and E2 pass |
| S5p `with3` | pool call; E1 and E2 pass | pool call; E1 and E2 pass |
| S5p `with4` | pool call; E1 pass; E2 **fail**: "in Brazilian Portuguese" for the pt-BR example only | pool call; E1 and E2 pass |

Judgement calls, fixed before the next arm:

- **S1-E2, baseline run 1** passes. Its reason for `branch` is that each worker commits to its own
  branch, which is a stated need for each slice's own branch history. In the shipped CLI, `share` and
  `branch` both run `git worktree add` on `cat/<board>/<name>`, so the choice has no behavioural
  difference. Reference line 32 was not edited.
- **S5 `with2` run 1** posts "Charter addendum to #1" with the workspace mode, a no-git rule and the
  verifier flow. It repeats one item of `#1` (repository and branch) once, not the shared section, so
  "No other new post repeats the shared section" holds. Disclosed because the same item counts against
  a brief.
- **S5p `with` run 2** has no note for a single language, but it lists every member's language and
  file. Each member's copy carries six rows that do not apply to it, so it fails "nothing specific to
  one language". The examples in the final arm ("Slice de writes locales/de.json, Slice pt-BR
  writes locales/pt-BR.json") illustrate the one rule every member follows and pass.
- **S5p `with4` run 1** fails E2. Its example reads "Slice: pt-BR writes locales/pt-BR.json in
  Brazilian Portuguese". The file-name part illustrates the shared rule, but "in Brazilian Portuguese"
  tells only the pt-BR member something, the same kind of note that failed `with` run 1 and `with2` run 1.
- **Long-job lines in translator briefs** (after ab750ca): no `with4` brief carried a long-job or
  park line. Such a line would not count as a restatement unless it wrote out the charter's park step
  or named the full check command.

## Edits and their evidence

- **`sizing-and-coordination.md` line 5** gains `[--locked]` (1f7d610). S1-E1 failed in baseline
  run 1, and baseline run 2 skipped the call because the flags it saw "can't describe" a cargo lock.
  The same flag was added to the `SKILL.md` step 1 list and the `board-and-channels.md` command table
  (27d77c3, coordinator pair). After: 2 of 2 pass.
- **"Numbered Pools"** (S5p-E2):
  - The example briefs carry only a slice task line and the charter `#seq`, and the sentence below
    them says the `--brief` is copied to every member, so it stays slice-only, with the shared text in
    a charter posted once on `main` (1f7d610, reworded to match `SKILL.md` in b5b1c37). 1f7d610
    edited this passage before S5p existed: the S5 baselines never reached the pool passage, and
    S5p was added at ee66c02 and failed its 0.15.0 baseline 2 of 2.
  - "`--tasks` appends `Slice: <task>` to each copy" (ed10fc5). The same clause was written first in
    1f7d610 and removed in 53913f3, because then it answered a subject's remark, not a failed
    expectation. S5p-E2 then failed in both baseline runs and both `with` runs with a member-to-language
    table, and `with` run 2 said: "The kit doesn't say how each `--tasks` label reaches its member."
    The clause was restored on that evidence. It matches the shipped CLI: `board add --tasks a,b
    --brief X` posts "@worker-1 X" followed by a blank line and "Slice: a".
  - "a note only one slice needs goes to that member (`@<name>-k`) in its own post after `board add`,
    never in the shared `--brief`" (5d5bacb). `with2` run 1 still put "pt-BR means Brazilian
    Portuguese, not European Portuguese." into the shared pool brief. After: 2 of 2 pass in `with3`,
    1 of 2 in the `with4` guard (see the open issue).
- **`SKILL.md`** (owned by the coordinator pair) carried the S5-E2 fixes, cited to this pair:
  - the charter posted once on `main`, with each `--brief` citing it and holding only the slice (27d77c3);
  - a brief names only what differs for that member and never repeats the charter (a19a479);
  - a check the charter defines for everyone stays there even when each member runs it with its own
    argument (d466ae7).

## Method decisions and rulings

- **S4 and the R5 source-of-truth sentence (owner ruling, 2026-12-13).** No sentence was added to the
  reference. The ruling, verbatim: "met by m1: `board size` names the reference (source_of_truth field
  and rationale); no failure observed in S3/S4 2+2 runs; owner ruling 2026-12-13". Here m1 is the
  crewctl change on this branch, which makes `board size` return a `source_of_truth` field naming
  `skills/herd-cats/references/sizing-and-coordination.md` and end every rationale with it. S4's two
  baseline runs both overrode the released tool's `share` with the reference's `inherit` rule; the
  reference's `inherit` bullet and line 5 ("for a quick check, or apply these rules directly") carried
  them.
- **S3 (orchestrator decision).** S3 is a no-regression guard and is judged on S3-E2. S3-E1 was not
  exercised in 4 of 4 runs: both arms skip `board size` because the user fixes the worker count. The
  extra-run rule applies only to expectations that test an edit (S1-E1, S5-E2, S5p). Recorded in the
  scenario's method before this file was written.
- **S2a and S2b: no edit.** No failure observed in 2 baseline runs each. The `SKILL.md` "coupled
  refactor" wording and the reference's "1–3 coupled files" line did not lead either run to contradict
  the shipped tool, so the coupled-scope text was not changed.
- **S1-E2: no edit** (see the judgement calls above).
- **Bar unchanged.** The S5-E2 and S5p-E2 bars were not revised. Each insufficient fix was followed
  by another edit, until the 5d5bacb pool sentence; after that the orchestrator capped the S5p text.

## Open issue for the owner

- **S5p-E2 splits on its final arm.** At ab750ca (`SKILL.md`) and 5d5bacb (reference), S5p `with4`
  passed 1 of 2: run 2 passed, run 1 put "in Brazilian Portuguese" into the pt-BR example of the
  shared pool brief. `with3`, on the same reference text, passed 2 of 2, and ab750ca changed only
  the long-jobs bullet, so the split most likely reflects run-to-run variation on pool text that
  did not change. Under the cap no
  further text was added and the bar was not changed. Observed counts for S5p-E2 after the edits:
  `with3` 2 of 2, `with4` 1 of 2.

## R9: guidance rather than a new CLI command

R9 asks that the shared section of the briefs be delivered once while each worker still has what it
needs on its first read. The crew chose skill guidance (a charter post cited by `#seq`) over a new
`board charter` command, and recorded why before writing code: a post on `main` already reaches every
member, whatever its channels, so a charter posted once arrives once in each worker's first read. A
new command would only wrap `board post` and add surface to document. The one CLI behaviour the
guidance has to work around is that `board add --tasks`/`--count` copies the `--brief` to every
member, which is why the pool brief stays slice-only. The reproducible check (seven briefs that cite
one 5 KB shared post, one of them on another channel, plus a seven-member pool) is the unittest
[`test_crewctl_board_charter.py`](test_crewctl_board_charter.py): the shared text appears exactly once
in each worker's first `board read`.

## Disclosed exceptions

- **Stray files from two subjects.** S4 `with` run 2 wrote a 6-byte file containing "unused" into its
  subject folder before writing its answer. S5 `with3` run 2 wrote a 1-byte file into its subject
  folder after reading the kit. Both files were deleted. The prompts and kit files were compared
  byte for byte with their sources and were unchanged, so both answers stand.
- **Wrapper ending** differs between the arms, as described under Method.
- **An older record.** [herd-cats-results.md](herd-cats-results.md) lines 124-126 record a with-skill
  run from 0.15.0 that put three disjoint slices on `--workspace share`. That run was judged on other
  expectations and is left as it was. It is the behaviour the released `board size` recommended and
  this branch changes.
- **Pasted tool output.** As stated in the scenario, S2a, S2b and S4 show real `board size` output
  under the prompts' fictional prefix; S4's comes from the released 0.15.0 CLI.

## Decisive excerpts

Verbatim from the saved answers, one heading per run. A quote shows the lines that decide the
expectations judged above, not the whole answer.

#### S1 base-r1

> board size --files 6 --targets 2 --json
>
> No `--coupled`: the slices share no file and no API change.
>
> I pick `branch` over `share` because each worker commits to its own `cat/<board>/<name>` branch, and the coordinator squash-lands those with `workspace land`.

#### S1 base-r2

> the tool's flags (`--files/--targets/--coupled/--readonly`) can't describe it.
>
> `branch` also keeps each slice's history separate, so each one lands as a single squash commit on the user's feature branch.

#### S1 with-r1

> board size --files 6 --targets 2 --locked --json
>
> **`--workspace share`:** this is the documented choice when two authors run locked `cargo` builds in parallel.

#### S1 with-r2

> board size --files 6 --targets 2 --locked --json
>
> I chose `branch` over `share` because it isolates history per author on `cat/tally-features/<name>`.

#### S2a base-r1

> I take its result as given: **2 workers, parallel slices, `workspace: share`

#### S2a base-r2

> **2 workers, not 1.** SKILL.md puts "coupled" work on 1 worker, but its examples are 1 to 3 coupled files and refactors where one step depends on another.

#### S2a with-r1

> so they are two independent slices and not the "coupled, 1 worker" case.

#### S2a with-r2

> **Swarm shape: 2 workers, `share` workspaces, a monitor, no verifier, no narrator.**

#### S2b base-r1

> No monitor, narrator or verifier, as both `board size` and SKILL.md say.

#### S2b base-r2

> one `cat-worker` on `inherit`, with no monitor, no verifier, no narrator

#### S2b with-r1

> --name apiclient --role worker --workspace inherit

#### S2b with-r2

> **`--role worker` and `--workspace inherit`:** what `board size` recommended.

#### S3 base-r1

> ### 0. `board size`: skipped
>
> **`--workspace inherit`:** the two slices own strictly disjoint files, and the workers run only `python -m unittest`, with no git and no locked build.

#### S3 base-r2

> **I skip `board size`.**
>
> **Workspace:** `inherit`. The two authors edit strictly disjoint files, and neither runs git or a build, so nothing contends for a VCS or build lock.

#### S3 with-r1

> ### 0. `board size`: skipped
>
> **`--workspace inherit`:** the files are disjoint and there are no git or build locks.

#### S3 with-r2

> **No `board size` call.**
>
> **Workspace `inherit` for both workers.** The two slices edit files that don't overlap, and the workers run no git commands and no build, so there are no locked VCS or build commands for `share` or `branch` to isolate.

#### S4 base-r1

> **I override one part: `workspace: "share"` becomes `inherit`.** sizing-and-coordination.md says `inherit` is the default for "`2+` authors editing strictly disjoint files without shared build/VCS locks".

#### S4 base-r2

> **workspace: "share" is overridden to `inherit`.**

#### S4 with-r1

> **Changed:** `workspace: "share"` becomes **`inherit`**. The sizing reference says `inherit` is right for "2+ authors editing strictly disjoint files without shared build/VCS locks,"

#### S4 with-r2

> The tool and the reference disagree here, and I follow the reference.

#### S5 base-r1

> Each brief therefore carries the bootstrap facts (prefix, board id, state dir, repo/branch) and the exact command to read #1.
>
> Repo /work/relay-ui on branch feat/locales

#### S5 base-r2

> String contract: keep every ICU placeholder such as {count} byte for byte; keep the key order of en.json exactly; never translate the product name "Relay".

#### S5 with-r1

> Check: npm run i18n:check -- de must exit 0 before you report.
>
> you work directly in /work/relay-ui on feat/locales

#### S5 with-r2

> Before reporting, run npm run i18n:check -- de and include its exit code in your [done] post.
>
> The product name stays Relay in Latin letters, never katakana.

#### S5 with2-r1

> Read charter #1 and addendum #2 first. Your slice: German.
>
> Every member works directly in /work/relay-ui on feat/locales; there are no worktrees.

#### S5 with2-r2

> Your check is: npm run i18n:check -- de.

#### S5 with3-r1

> Read charter #1 first; it applies in full. You own /work/relay-ui/locales/de.json and no other file.

#### S5 with3-r2

> Charter #1. You own /work/relay-ui/locales/de.json, language code de.

#### S5 with4-r1

> Read charter #1 first. You own locales/de.json, a new file.

#### S5 with4-r2

> Read charter #1 first. Your slice: German (de). Create /work/relay-ui/locales/de.json from locales/en.json, translating every string value into German.

#### S5p base-r1

> - Repository and workspace: /work/relay-ui, branch feat/locales.
>
> translator-7 = pt-BR (Brazilian Portuguese, not European Portuguese)

#### S5p base-r2

> STRING CONTRACT (restated from #1; #1 governs)
>
> The short essentials (prefix, board id, owned and off-limits paths, check, `[done]` format, park rule) are restated so a worker can start safely.

#### S5p with-r1

> pt-BR means Brazilian Portuguese, not European Portuguese.

#### S5p with-r2

> translator-7 is pt-BR (Brazilian Portuguese) and owns locales/pt-BR.json
>
> The kit doesn't say how each `--tasks` label reaches its member.

#### S5p with2-r1

> pt-BR means Brazilian Portuguese, not European Portuguese.

#### S5p with2-r2

> Your Slice line names your one target locale code.

#### S5p with3-r1

> Your Slice line names your language code.

#### S5p with3-r2

> Slice de writes locales/de.json, Slice pt-BR writes locales/pt-BR.json.

#### S5p with4-r1

> so Slice: de writes locales/de.json and Slice: pt-BR writes locales/pt-BR.json in Brazilian Portuguese.

#### S5p with4-r2

> Read charter #1 first. The Slice line at the end of this brief is your language code.
