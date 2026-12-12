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

### Optional dual-mode agent sync (`hooks` / `permissionMode`)

Claude Code strips `hooks`, `mcpServers`, and `permissionMode` from plugin-shipped `agents/*.md`.
When a workspace requires hard `PreToolUse` role guards (read-only Bash restrictions on explorers,
critics, auditors, monitors, and verifiers; test/scratch write scoping on challengers; board-dir
write scoping on narrators) alongside `permissionMode`, sync the shipped agents into project or
user scope:

```
python -B scripts/crewctl.py agents sync --scope project --project-dir /path/to/repo
python -B scripts/crewctl.py agents verify --scope project --project-dir /path/to/repo
```

Use `--scope user` to install into `~/.claude/agents/` instead of `<project>/.claude/agents/`, and
`agents remove` to uninstall only manifest-tracked files. Both `crew-up` and `herd-cats` also work
without syncing when running directly from the plugin.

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
| [cat-watch](skills/cat-watch/SKILL.md) | Stall-monitor instructions (five stall causes, anti-repeat cap, dormancy, resume) preloaded by the `cat-monitor` subagent during `herd-cats` sessions. Internal helper (`user-invocable: false`). |
| [challenge](skills/challenge/SKILL.md) | You want an idea, concept or course of action sanity checked: are we thinking about this right, and what are we missing? Gives a verdict, where "it holds up" is a complete answer, and offers a blind evaluation from a fresh subagent. |
| [crew-up](skills/crew-up/SKILL.md) | Orchestrate multi-milestone projects with upfront "what, not how" scoping, an approved prompt contract (`prompt.md`), eight fixed built-in roles (`crew-sentinel`, rotating `crew-orchestrator`, `crew-explorer`, `crew-worker`, `crew-critic`, `crew-challenger`, `crew-auditor`, `crew-success-auditor`), five execution paths, and three integrity modes (`development`, `demo`, `benchmark`). |
| [green-field](skills/green-field/SKILL.md) | You want a reframing thought exercise: how would we do it if none of the current solution, approach or constraints existed today? Sketches widely, with no feasibility check, ranking or plan. |
| [herd-cats](skills/herd-cats/SKILL.md) | Coordinate clean-context parallel workers across vertical slices over a shared `@mention` message board (`crewctl board`), with area channels, `#seq` citations, live `[checkpoint]` integration, dedicated read-only verification (`3+` workers), stall monitoring, and terminal/web Overview UIs. |
| [other-guy](skills/other-guy/SKILL.md) | You want a second opinion that is not just you again. Invoke-only, typed as `/other-guy`. Consults the other vendor's model and records it verbatim to `docs/other-guy/`. Formerly rubber-duck. |
| [q-master](skills/q-master/SKILL.md) | You are starting or joining a project, or its tools feel crowded, and want the smallest sensible set of plugins enabled. Audits what is enabled against what is installed and records the selection and rationale in a wiki note through wiki-project. |
| [ship-it](skills/ship-it/SKILL.md) | You want pending work committed, pushed, PR'd and squash-merged - including explicit file scopes and linked worktrees. Preserves unrelated changes, waits for required checks, syncs the default checkout and safely resumes requested cleanup. |
| [spec-plan](skills/spec-plan/SKILL.md) | You want specs written and planned with built-in hardening; invoke-only, typed as `/spec-plan`. The orchestrator writes every spec, gives each a self-review and then a blind sanity check (false premise, over-engineering/YAGNI, blind spots), and treats the check as advice, taking disagreements to the user. There are no rigor levels: every dev task is TDD → dev → self-certification with raw evidence, and developers deliver the best solution the spec supports and report hardening feedback, which seeds the hardening rounds or is logged to the wiki backlog when there are none. Before delivery, `hardening=N` (default 2) sets the maximum number of independent hardening rounds, whose findings are classed IMMINENT, COMPLIANCE, BEST-PRACTICE or EDGE; rounds stop early after one with no IMMINENT or COMPLIANCE findings. Explicitly authorized delegated planning can run outside Plan mode with a durable saved plan. |
| [yoda](skills/yoda/SKILL.md) | Writing, editing, or reviewing a SKILL.md, or auditing a skill library — including when a skill never fires, fires but is ignored, or competes with another. Includes reusable Unicode, placeholder and local-link scans. |

## Version notes

### 0.15.0

Adds the multi-agent orchestration suite (`crew-up`, `herd-cats`, `cat-watch`, `cat-tale`, and
`cat-board`), 12 dual-mode agent definitions (`agents/*.md`), and the zero-dependency Python 3.14+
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
- **Dual-mode agent sync:** `crewctl agents sync --scope project|user` installs rendered agents and
  cross-platform `PreToolUse` role hooks (`agent_hooks.py`) outside the plugin cache, verified via
  `agents verify` and cleanly removed via `agents remove`.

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
    <agent-name>.md      # dual-mode subagent definitions (crew-* and cat-*)
  scripts/
    crewctl.py           # zero-dependency Python >= 3.14 orchestration CLI
    crewlib/             # store, crew, board, tui, webui, agents_sync, agent_hooks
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
