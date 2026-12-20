# hartye-skills

A grab bag of general-purpose utility skills for Claude Code.

Where [h-superpowers](https://github.com/ehartye/hartye-superpowers) covers *process* — how to plan,
test, debug, and review — this plugin covers *utilities*: small, self-contained techniques that are
useful across many unrelated projects and don't justify a plugin of their own.

## What belongs here

A skill earns a place in this plugin when it is:

- **Cross-application.** Useful in at least two unrelated projects. Anything project-specific
  belongs in that project's `CLAUDE.md` or its own `.claude/skills/`.
- **Self-contained.** No shared state with the other skills here. Each one stands alone.
- **Too small to be its own plugin.** If it grows hooks, an MCP server, a database, or a web UI,
  it has outgrown the grab bag — split it out into its own repo and marketplace entry.

If a skill needs more than a `SKILL.md` plus a script or two, that's the signal to graduate it.

## Install

Via the `hartye-plugins` marketplace:

```
/plugin marketplace add ehartye/hartye-claude-plugins
/plugin install hartye-skills@hartye-plugins
```

For local development against this checkout:

```
/plugin marketplace add /absolute/path/to/hartye-skills
/plugin install hartye-skills@hartye-skills-dev
```

## Skills

<!-- Keep this table in sync as skills are added. -->

Wiki-backed skills target wiki-master 0.89.0 or later and its six-role catalog.

| Skill | Use when |
| ----- | -------- |
| [ask-me](skills/ask-me/SKILL.md) | You are offering a free moment, or want the agent to ask you what it is waiting on. Groups pending decisions, explains each one in full for a reader with no memory of the session, gives recommendations, waits for each submitted answer, and supports multiple selections through native controls or text. |
| [beautiful](skills/beautiful/SKILL.md) | Building or reshaping any user-facing interface, or a design reads as templated and AI-generated. Covers aesthetic direction, typography, palette, layout, motion, and interface copy. |
| [brief-me](skills/brief-me/SKILL.md) | You want a brief on a request before anything happens. Reports only what is already in context, keeping facts, inferences, general background and unknowns apart, then offers a follow-up research request. |
| [cat-board](skills/cat-board/SKILL.md) | Built-in coordinator Overview (`plan.json`), `Screenshot:` timeline lines, and `board tui` / `board serve` launch for active `herd-cats` sessions. Internal helper (`user-invocable: false`). |
| [cat-tale](skills/cat-tale/SKILL.md) | Overview narrator instructions (`view.json`, `prefs.md`, optional sandboxed `view.html`) preloaded by the `cat-narrator` subagent during `herd-cats` sessions. Internal helper (`user-invocable: false`). |
| [cat-watch](skills/cat-watch/SKILL.md) | Stall-monitor instructions (silent `working` members judged by `board activity` and reported once, five all-waiting causes, anti-repeat cap, dormancy, resume) preloaded by the `cat-monitor` subagent during `herd-cats` sessions. Internal helper (`user-invocable: false`). |
| [challenge](skills/challenge/SKILL.md) | You want an idea, concept or course of action sanity checked: are we thinking about this right, and what are we missing? Gives a verdict, where "it holds up" is a complete answer, and offers a blind evaluation from a fresh subagent. |
| [crew-up](skills/crew-up/SKILL.md) | Orchestrate multi-milestone projects with upfront "what, not how" scoping, an approved prompt contract (`prompt.md`), optional per-agent model and reasoning effort choices, eight fixed built-in roles (`crew-sentinel`, rotating `crew-orchestrator`, `crew-explorer`, `crew-worker`, `crew-critic`, `crew-challenger`, `crew-auditor`, `crew-success-auditor`), five execution paths, and three integrity modes (`development`, `demo`, `benchmark`). |
| [green-field](skills/green-field/SKILL.md) | You want a reframing thought exercise: how would we do it if none of the current solution, approach or constraints existed today? Sketches widely, with no feasibility check, ranking or plan. |
| [herd-cats](skills/herd-cats/SKILL.md) | Coordinate clean-context parallel workers across vertical slices over a shared `@mention` message board (`crewctl board`), with optional per-agent model and reasoning effort choices, a charter posted once and slice-only briefs, area channels, `#seq` citations, live `[checkpoint]` integration, dedicated read-only verification (`3+` workers), activity-based stall monitoring (`--owns`, `board activity`), and terminal/web Overview UIs. |
| [other-guy](skills/other-guy/SKILL.md) | You want a second opinion that is not just you again. Invoke-only, typed as `/other-guy`. Consults the other vendor's model and records it verbatim to `docs/other-guy/`, with any absolute paths made repo-relative and disclosed. Formerly rubber-duck. |
| [q-master](skills/q-master/SKILL.md) | You are starting or joining a project, or its tools feel crowded, and want the smallest sensible set of plugins enabled. Defaults to uncommitted local plugin preferences across Claude Code, Codex, and Antigravity, carries them into platform and manual git worktrees, audits what is enabled against what is installed, and records the selection and rationale in a wiki note through wiki-project. |
| [ship-it](skills/ship-it/SKILL.md) | You want pending work committed, pushed, PR'd and squash-merged - including explicit file scopes and linked worktrees. Preserves unrelated changes, waits for required checks, syncs the default checkout and safely resumes requested cleanup. |
| [spec-plan](skills/spec-plan/SKILL.md) | You want specs written and planned with built-in hardening; invoke-only, typed as `/spec-plan`. The orchestrator writes every spec, gives each a self-review and then a blind sanity check (false premise, over-engineering/YAGNI, blind spots), and treats the check as advice, taking disagreements to the user. There are no rigor levels: every dev task is TDD → dev → self-certification with raw evidence, and developers deliver the best solution the spec supports and report hardening feedback, which seeds the hardening rounds or is logged to the wiki backlog when there are none. Before delivery, `hardening=N` (default 2) sets the maximum number of independent hardening rounds, whose findings are classed IMMINENT, COMPLIANCE, BEST-PRACTICE or EDGE; rounds stop early after one with no IMMINENT or COMPLIANCE findings. Explicitly authorized delegated planning can run outside Plan mode with a durable saved plan. |
| [yoda](skills/yoda/SKILL.md) | Writing, editing, or reviewing a SKILL.md, or auditing a skill library — including when a skill never fires, fires but is ignored, or competes with another. Includes reusable Unicode, placeholder and local-link scans. |

## Version notes

### 0.16.3

`herd-cats` and `crew-up` dispatchers can choose a model and reasoning effort when
launching subagents in Claude Code and Codex. Omitted settings use host defaults.
The board records model requests. The host applies them.

### 0.16.2

Cross-platform uncommitted defaults and git worktree guidance for `q-master`:

- **Unified cross-platform workflow (`skills/q-master/SKILL.md`, `references/note-template.md`):**
  Defaults to uncommitted project plugin preferences ignored via `git rev-parse --git-path
  info/exclude` (allowing committed shared files only on explicit request), adds a tracked-file
  guard (`git ls-files --error-unmatch`), detects linked worktrees via `--git-dir` vs
  `--git-common-dir`, and handles non-git directories cleanly.
- **Claude Code, Codex, and Antigravity references (`references/claude-code.md`,
  `references/codex.md`, `references/antigravity.md`):** Adds `references/codex.md` (`codex-cli`
  `0.177.4`: `.codex/config.toml` + trust gate, `codex exec --worktree` `.worktreeinclude` gap vs
  Desktop App, manual `git worktree add` copy + trust inheritance, and remote/managed plugins) and
  updates `claude-code.md` (`2.1.346`: `.claude/settings.local.json` default, `claude -w` native
  copy, `.worktreeinclude`, `@synced` local disable, manual sibling/nested worktrees) and
  `antigravity.md` (`1.5.31`: `.agents/plugins.json` UTF-8 without BOM + `info/exclude`, manual
  worktree copy/sync). Verified by headless CLI probes and paired RED/GREEN scenario checks in
  [`docs/testing/q-master-cross-platform-results.md`](docs/testing/q-master-cross-platform-results.md).

### 0.16.1

Tightens orchestration parity across tool permissions, skill/agent verbiage, and governance:

- **Deliberate strict-parity design rule (`CLAUDE.md` / `AGENTS.md`):** Codifies under
  `Orchestration Suite Exception` that `herd-cats`/`cat-*` and `crew-up`/`crew-*` keep all agent
  verbiage and guidance, skill verbiage, guidance, and references, and tool access and permissions
  as close as possible to reference `/swarm` and `/teamwork` — challenging any raised friction item
  that would pull them apart unless an unavoidable Claude Code host constraint requires it.
- **Pure read-only `crew-explorer`:** Drops `Bash` from `agents/crew-explorer.md`
  (`tools: Read, Glob, Grep`; `disallowedTools: Write, Edit, Bash`) and removes its `crewctl` shell
  instructions while keeping `Bash` on test-running and board-driven roles.
- **Skill & agent verbiage alignment:** Fixes the double-`@mention` leak in `cat-watch`/`cat-monitor`
  stall escalations, aligns `crew-up` Phase 1 with `[skip-interview]` and the single `(a)–(e)`
  shortcut restrictions question (never naming internal integrity modes in user-facing interview
  prose), adds `cat-tale` copy-style, worker-ask attribution, and reel-filter rules, and restores
  `herd-cats` public-board-only coordination, regression-revert, stop-when-green, and clean-shutdown
  guidance. Verified by paired baseline vs with-change runs in
  [`docs/testing/orchestration-strict-parity-results.md`](docs/testing/orchestration-strict-parity-results.md).

### 0.16.0

Aligns `herd-cats` with Swarm and `crew-up` with Teamwork using native plugin subagent primitives,
removes shell role hooks and the separate agent-sync machinery, fixes orchestration friction,
and adds a repository lint and hygiene gate.

- **`crewctl` output:** JSON, human output, errors and help are written as UTF-8 whatever the console
  code page, so posts holding `—`, `→` or `≥` no longer crash or mojibake when stdout is redirected
  on Windows. `PYTHONIOENCODING` is no longer needed. Abbreviated options (`--pa`, `--state`) are now
  usage errors on every subcommand.
- **`crew own`:** claims keep the spelling you give (workdir-relative; `.` is the whole workdir);
  overlap is still case-insensitive on Windows. The operation is accepted before or after
  `--paths`, and a missing one names the fix. New `crew own --id <crew> list [--agent <a>] [--json]`
  prints each agent's claims as stored.
- **Default state directory:** when `crewctl` creates `./.crewctl` itself (no `--state-dir`, no
  `CREWCTL_STATE_DIR`), the folder ignores itself with a `.gitignore` holding `*`, so it cannot be
  committed by accident. Stateless commands (`board size`, `--help`) do not create it.
- **`crew integrity-check`:** reports what it read (`scanned` files per language, `unscanned` source
  per extension, `evidence_files`, `patterns`, `warnings`), warns on source it cannot read, and with
  the new `--strict` turns that into `unscanned_source` findings and `ok: false`. It now also finds
  JavaScript/TypeScript skip and focus markers (`.skip`, `.only`, `.todo`, `xit`, `xdescribe`, `fit(`
  in test files), Go `t.Skip*` in `*_test.go`, Rust `#[ignore]`, and more Python forms (`skipTest(`,
  `raise SkipTest`, `expectedFailure`, `xfail`). `crew-auditor` and `crew-success-auditor` report
  the coverage fields and inspect `unscanned` diffs and test files directly whenever `unscanned` is
  non-empty, treating an empty result as no evidence for code the check did not scan.
- **`board size`:** two or more workers on disjoint files get `workspace: inherit`; `share` is
  recommended only with `--coupled` or the new `--locked` (overlapping locked build or VCS
  commands), and the rationale says why. The JSON names the herd-cats sizing reference as the source
  of truth, and the reference documents `--locked`.
- **Activity tracking:** `board add` and `board state` take `--owns "<path>,<path>"` to record a
  member's owned paths, `board read --member` stamps `last_read_time`, and the new read-only
  `board activity --id <board> [--member <m>] [--stall-minutes 20] [--json]` reports each member's
  last read, post and owned-file change, with `stalled` and `inconclusive` lists. `board read
  --status` shows `owns` and `last_read_time`.
- **Board locking:** board reads take the board lock; `snapshot`, `tui` and `serve` honour
  `--lock-timeout` and ride out a busy board (the TUI shows "board busy, retrying", `serve` answers
  503, `tui --once` exits 4). On Windows, state reads and atomic writes retry briefly on sharing
  violations.
- **`herd-cats` briefs:** the text every brief shares is posted once as a charter on `main`, each
  `--brief` names only what differs and cites the charter `#seq`, and the spawn prompt's first read
  is `board read --since 0 --limit 0` so a late member sees its own brief. A long-job brief names
  a charter check by reference, not by its command.
- **`cat-watch`:** each tick runs `board activity`. A `working` member with no board read, post or
  owned-file change for 20 minutes (the default) is reported once to `@coordinator [stall]` with its
  `last_activity_time`, even while others work; an inconclusive walk is reported as such; an
  unanswered mention is not chased while the member's files are still changing. A dedicated
  verifier optionally gets `--owns <log dir>` when writing reports to a directory so `board activity`
  observes it. The skill's stall definition, its description and `cat-monitor`'s now name both
  silent `working` members and the five all-waiting causes, and the resume tick also runs `board activity`.
- **Agents and skill prose:** the `crew-orchestrator` and `crew-sentinel` prompts now say not to end
  the turn while a worker or gate they dispatched still runs, and `crew-up` gives the coordinator a
  recovery step for one that returned early (resume it with SendMessage, check its report against
  `crew status`). The worker, orchestrator, gate, `cat-worker` and `cat-verifier` prompts, the
  `crew-up` brief template and `herd-cats` long-job briefs keep each foreground call under about
  150 s and wait for long suites, builds, browser or dev-server runs in the background with short
  polls. A requirement judged by eye or ear gets its metric, threshold and human evidence written
  into the plan before work starts; `crew-challenger` reports the metric and threshold for every
  subjective finding, and the gates reference adds a note on image statistics for visual gates.
  `roles-and-gates.md` says claims are workdir-relative.
- **Native plugin-primitive parity (hooks and sync removed):** removes the hook runner and
  agent-sync modules (`scripts/crewlib/`), the `crewctl agents` subcommand group, hook/permission
  frontmatter keys, and hook-workaround rules across all 12 `agents/*.md` and both orchestration skills. Read-only
  roles (`crew-explorer`, `crew-critic`, `crew-auditor`, `crew-success-auditor`, `cat-verifier`,
  `cat-monitor`) use native `disallowedTools: Write, Edit`, `cat-monitor` / `cat-narrator` preload
  `skills: [cat-watch]` / `[cat-tale]`, coordinators always propagate the resolved `<crewctl>`
  prefix in subagent briefs, and verification gates freely run any project test suite, output
  redirection, or `crew own list` directly against ground truth.
- **Repository gate:** `python -B scripts/repo_gate.py [--terms-file <file>]` (Python 3.14, standard
  library only) checks for private terms, home-directory, drive-letter and vault paths, manifest
  version drift, skill directory/`name` mismatches, over-long listings, stray argument
  placeholders, broken relative links and invisible characters, and exits non-zero naming file,
  line and rule. CI runs it without a terms file, and the Releasing section of `CLAUDE.md` names it
  with `claude plugin validate .` as a release step.
- **Public-tree hygiene:** the rubber-duck record's absolute links are repo-relative (disclosed in
  the record), and the `other-guy` record step now says recorded paths stay repo-relative and name
  no machine or user.
- **Tests and CI:** removes obsolete hook/sync unit tests and adds
  `test_orchestration_parity_hygiene.py` (frontmatter quoting, zero hook/sync tokens in agents,
  absent hook/sync modules, and `crewctl` CLI surface), while keeping all `crewctl` board, crew,
  activity, charter, size, CLI surface, integrity, ownership, encoding, gitignore, TUI/WebUI, and
  `repo_gate` tests, with no default-suite test launching an agent session. The CI job timeout goes
  from 5 to 10 minutes.

See the validation records:
[`herd-cats` sizing](docs/testing/herd-cats-sizing-results.md),
[`cat-watch` activity](docs/testing/cat-watch-activity-results.md),
[`other-guy` record paths](docs/testing/other-guy-record-paths-results.md),
[orchestration parity checklist](docs/testing/orchestration-parity-checklist.md), and
[0.16.0 parity & hook-removal verification](docs/testing/orchestration-e2e-results.md#6-0160-parity-and-hook-removal-verification-2026-12-14).

### 0.15.0

Adds the multi-agent orchestration suite (`crew-up`, `herd-cats`, `cat-watch`, `cat-tale`, and
`cat-board`), 12 plugin subagent definitions (`agents/*.md`), and the zero-dependency Python 3.14+
CLI (`scripts/crewctl.py`, `scripts/crewlib/`):

- **`crew-up`:** Two-phase project orchestration with upfront scoping, single-confirmation prompt
  contract, dedicated workspaces, disjoint file ownership, per-agent scratch directories,
  depth-safe milestone rotation (`crew-sentinel` -> `crew-orchestrator`), five execution paths
  (`general`, `iterative`, `doc-review`, `math-proof`, `math-large`), and three integrity modes
  (`development`, `demo`, `benchmark`) enforced by `crew integrity-check` and adversarial gates.
- **`herd-cats` + `cat-*`:** Shared `@mention` board orchestration with `1` vs `2-5` vertical-slice
  sizing, runnable `[checkpoint]` integration, area channels (`@#channel`), `board workspace`
  isolation (`inherit`/`share`/`branch`), `cat-watch` stall monitoring, `cat-board` built-in
  Overview + `Screenshot:` timeline (`board tui` and localhost `board serve`), and optional
  user-requested `cat-tale` (`view.json` / sandboxed `view.html`).
- **Plugin subagent packaging:** Ships 12 role definitions under `agents/*.md` (`crew-*` and
  `cat-*`); in `0.16.0`, the separate 0.15.0 agent-sync helper was removed in favor of native
  plugin primitives (`tools`, `disallowedTools`, `skills`, and coordinator prefix propagation).

See the validation records:
[`crew-up` behavior validation](docs/testing/crew-up-results.md),
[`herd-cats` and `cat-*` behavior validation](docs/testing/herd-cats-results.md),
[orchestration parity checklist](docs/testing/orchestration-parity-checklist.md), and
[live E2E dry-run results](docs/testing/orchestration-e2e-results.md).

### 0.14.1

q-master adds a platform reference for Google Antigravity (`skills/q-master/references/antigravity.md`),
covering `agy plugin list --json` inventory scope, whole-plugin project exclusion via
`.agents/plugins.json` (`exclude`, UTF-8 without BOM), negative-control results for per-skill and
plugin-MCP trimming, reload/restart limits, and working-copy behavior. See the
[validation record](docs/testing/q-master-antigravity-results.md).

### 0.14.0

spec-plan's developer briefs now ask for the best solution the spec supports and for hardening
feedback. The feedback seeds the hardening rounds, or goes to the wiki backlog when no round will check
it, as with `hardening=0`. See the
[validation record](docs/testing/spec-plan-developer-feedback-results.md).

### 0.13.2

ask-me now writes each question for a reader with no memory of the session: the situation, what every
name refers to and what each option does are explained in full. Questions are about twice as long. See
the [validation record](docs/testing/ask-me-cold-reader-results.md), including its limits.

### 0.13.1

Python 3.14 is the only supported version for yoda's bundled scanner, and its CI runs on 3.14. The
scanner's behavior is unchanged.

### 0.13.0

Adds three thinking skills: brief-me (a context-only report, then a research offer), challenge (a
fresh-perspective sanity check, then a blind evaluation offer) and green-field (a reframing thought
exercise). rubber-duck is renamed other-guy and is now invoke-only, typed as `/other-guy`. It records
to `docs/other-guy/`; existing `docs/rubber-duck/` records stay where they are. Phrases such as
"challenge", "sanity check" and "red-team" now load challenge.
See the [validation record](docs/testing/thinking-skills-results.md).

### 0.12.0

spec-plan-ii replaces spec-plan and takes its name: `/spec-plan` now runs the hardening workflow (self-review, blind sanity check, test-first self-certified development, `hardening=N` rounds), and `/spec-plan-ii` no longer exists. The `rigor=standard|enhanced` argument is gone; use `hardening=N` instead. Specs already saved by the old skill are still plannable: planning runs any missing self-review or sanity check before it plans them. Earlier validation records under `docs/testing/` keep the names they were written with.

### 0.11.1

spec-plan-ii now closes a finished spec with "When you're ready, tell me `/plan the spec`." in place
of a skill-specific command. `hardening=N` can go in the planning request, for example
`/plan the spec hardening=3`. See the [validation record](docs/testing/spec-plan-ii-results.md).

### 0.11.0

Adds spec-plan-ii, a spec-and-plan skill with self-review, blind sanity checks, test-first
self-certified development and independent hardening rounds. It shares no files with spec-plan and
is being evaluated alongside it. Both spec skills now set `disable-model-invocation: true`, so each
runs only from its slash command; spec-plan is otherwise unchanged.
See the [validation record](docs/testing/spec-plan-ii-results.md).

### 0.10.1

Spec-plan marks each absorbed backlog item with a `specced-in: ["[[<spec>|WPn]]"]` frontmatter
key instead of a `Specced in [[<spec>]] (WP-n)` prose line. wiki-master 0.95.0 or later validates
the key and lists the spec's items on the roadmap; an older wiki-master ignores it.
See the [validation record](docs/testing/spec-plan-specced-in-results.md).

### 0.10.0

Yoda bundles a read-only Python scanner for suspicious Unicode, invocation placeholders and
relative Markdown links/anchors, including untracked text files. Findings need contextual review;
it does not certify safety or replace length/frontmatter checks.
See the [validation record](docs/testing/yoda-scanner-results.md).


### 0.9.8

Ship-it supports literal explicit paths without including other staged work, waits for required
checks, verifies the reviewed head at merge, and synchronizes a separate default checkout.
Requested worktree cleanup preserves dirty, ignored or newly committed work; conditional ref
deletion rejects concurrent advances. Interrupted releases resume from verified state.
See the [validation record](docs/testing/ship-it-worktree-results.md).

### 0.9.7

Spec-plan supports explicitly authorized delegated planning outside Plan mode, with a saved
complete plan and regular todos or a durable task table. It retains readiness, selected
review/TDD rigor, unresolved-decision gates and execution authorization boundaries.
See [PR #38](https://github.com/ehartye/hartye-skills/pull/38) and the
[validation record](docs/testing/spec-plan-delegated-results.md).

## Layout

```
hartye-skills/
  .claude-plugin/
    plugin.json          # plugin manifest (name, version, metadata)
    marketplace.json     # dev-loopback marketplace for local install
  agents/
    <agent-name>.md      # plugin subagent definitions (crew-* and cat-*)
  scripts/
    crewctl.py           # zero-dependency Python >= 3.14 orchestration CLI
    crewlib/             # store, crew, board, integrity, tui, webui
  skills/
    <skill-name>/
      SKILL.md           # required — the skill itself
      <supporting files> # only when a script or heavy reference is needed
  README.md
  CLAUDE.md              # conventions for working in this repo
```

Every skill is invocable as `/<skill-name>` on its own — slash commands and skills are one
mechanism — so there is no `commands/` directory. Control invocation from the skill's own
frontmatter (`disable-model-invocation`, `user-invocable`) rather than a wrapper file.

## Adding a skill

See `CLAUDE.md` for the full working agreement. The short version:

1. Write a baseline test first — see the `yoda` skill. No skill ships
   without watching an agent fail without it.
2. Create `skills/<verb-first-name>/SKILL.md` with `name` and `description` frontmatter. The
   `description` states what the skill does, never as a procedure; put the triggers in `when_to_use`.
3. Add a row to the Skills table above.
4. Bump the version in **both** `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json`.

## License

MIT — see [LICENSE](LICENSE) — **except** where a skill directory carries its own license file,
which takes precedence for that skill:

| Skill | License | Why |
| ----- | ------- | --- |
| [beautiful](skills/beautiful/) | Apache 2.0 | Derived from Anthropic's `frontend-design` skill. See [NOTICE](skills/beautiful/NOTICE) for source commits and changes, [LICENSE.txt](skills/beautiful/LICENSE.txt) for terms. |

Apache 2.0 is compatible with this repo, but it is not MIT: it obliges us to ship the license text,
retain attribution, and state our changes. Any future skill derived from third-party work follows
the same pattern — license file plus `NOTICE` in its own directory, and a row here.

## Wiki integration compatibility

Version 0.9.2 migrates spec-plan and q-master to the five wiki-master roles and requires wiki-master 0.88.0 or later for those workflows.
