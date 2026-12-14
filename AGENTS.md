# AGENTS.md — hartye-skills

> Mirrors `CLAUDE.md` for tools that read `AGENTS.md`. Change `CLAUDE.md` first, then copy the change here.

This repo is a Claude Code plugin: a grab bag of general-purpose utility skills. It ships no
runtime code of its own. The deliverable is the prose in `skills/*/SKILL.md`.

## Admission criteria

Before adding a skill, it must clear all three:

1. **Cross-application** — useful in 2+ unrelated projects. Project-specific guidance goes in that
   project's `AGENTS.md`, not here.
2. **Self-contained** — no shared state or load-order dependency on other skills in this plugin.
3. **Small** — a `SKILL.md` plus, at most, a script or a reference file.

**Graduation rule:** the moment a skill needs hooks, an MCP server, persistent storage, or a UI, it
has outgrown this repo. Split it into its own repo and add a marketplace entry, matching the
pattern of `agent-stalker` and `md-publisher`. Do not grow this plugin sideways into an
application.

### Orchestration Suite Exception

A scoped exception applies solely to the `crew-up` and `herd-cats` orchestration suite
(`skills/crew-up/`, `skills/herd-cats/`, `skills/cat-watch/`, `skills/cat-tale/`,
`skills/cat-board/`, `agents/`, `scripts/crewctl.py`, and `scripts/crewlib/`):

- **Runtime CLI, plugin agents, persistent state, and UI:** The suite may ship a
  dependency-free Python (`>= 3.14`) CLI (`scripts/crewctl.py`, `scripts/crewlib/`), plugin
  subagent definitions (`agents/`), persistent local `.crewctl/` session state, and a local
  terminal/web board UI (`board tui`, `board serve`).
- **Multi-file Tier-3 references:** `skills/crew-up/` and `skills/herd-cats/` may organize domain
  references across multiple files under `references/`.
- **Noun-first `cat-*` internal helper skill naming:** The internal `user-invocable: false` helper
  skills (`cat-watch`, `cat-tale`, `cat-board`) may use noun-first `cat-*` names matching their
  role family.
- **Deliberate strict parity with reference `/swarm` and `/teamwork`:** `herd-cats` (with
  `cat-watch`, `cat-tale`, `cat-board`, and `agents/cat-*.md`) and `crew-up` (with
  `agents/crew-*.md`) are faithful replicas of reference `/swarm` and `/teamwork` on Claude Code's
  native plugin primitives. Keep all agent verbiage and guidance, all skill verbiage, guidance, and
  references, and all tool access and permissions as close as possible to their reference
  counterparts — without extra hooks, shell parsers, sync machinery, or custom security guardrails.
  Treat this parity rule as a gate against raised friction items: challenge and reject any proposed
  friction fix that pulls role phrasing, workflow, references, or tool permissions away from
  reference behavior unless an unavoidable Claude Code host constraint (subagent depth cap 5, no
  `ScheduleWakeup`, or ~150 s foreground `Bash` backgrounding) strictly requires the minimal
  adaptation.

The admission criteria, verb-first naming convention, and graduation rule remain strictly in force
for all other skills in this repository.

## Derived skills

A skill adapted from third-party work keeps that work's license, which overrides the repo's MIT.
Put the license file and a `NOTICE` in the skill's own directory, state the changes made (Apache 2.0
§4(b) requires it), and add a row to the license table in `README.md`. `skills/beautiful/` is the
worked example.

## Authoring discipline

Writing or editing a `SKILL.md` is TDD applied to process documentation, and the Prime Directive
holds (`hartye-skills:yoda` holds the method and the evidence):

> No skill without a failing test first.

That applies to edits, not just new skills. Run the baseline scenario against a subagent *without*
the skill, record the failure verbatim, then write the minimum that fixes it.

## Conventions

- **Directory name = skill name = frontmatter `name`.** Verb-first and hyphenated
  (`checking-broken-links`, not `link-checker`).
- **Frontmatter: `name` and `description` carry the contract.** The Agent Skills spec requires
  both, and requires `name` to match the directory. Claude Code supports many more optional keys
  (`when_to_use`, `disable-model-invocation`, `user-invocable`, `argument-hint`, `context`, …) —
  use them where they earn their place, knowing each one is a portability cost outside Claude Code.
- **`description` carries the capability; `when_to_use` carries the triggers.** The Agent Skills
  spec defines `description` as "what the skill does and when to use it," so a capability sentence
  belongs there; put the concrete trigger phrases, symptoms and error strings in `when_to_use`.
  The real rule is narrower than "never say WHAT": **never let a description read as a procedure
  the model could follow instead of the body.** "Gets a second opinion from another vendor's
  model" is a capability. "First check frontmatter, then measure the description, then run a
  baseline" is a procedure, and that is the shape that becomes a shortcut.
  Existing skills opening with "Use when…" are fine and are not being rewritten — that form also
  satisfies the rule. See `hartye-skills:yoda` for the evidence and the contested history.
- **Budget words by how the skill loads, not by a flat cap.** The usual ~500-word guidance for
  skills exists to protect context in skills that load into *every* conversation. Nothing
  here does — these are model-invoked on demand, so the cost is paid only when the skill is
  actually relevant. Be concise because concision is clearer, not to hit a number.
  - A skill that is one procedure should read as one procedure; if it needs eight steps, write
    eight steps.
  - Push genuinely optional reference — API tables, exhaustive syntax — into a sibling file the
    skill links to.
  - If a skill is long because it covers two unrelated jobs, that's a split, not a trim.
- **Cross-reference by name, never with `@`.** Write `**REQUIRED:** Use hartye-skills:yoda`.
  An `@path` force-loads the file and burns context immediately.
- **Self-contained guidance.** A skill's body and references never require, or send the reader to, a
  skill from another plugin, unless the skill declares that dependency in its opening paragraph
  (`spec-plan` declares wiki-master). Cite external evidence as a source, not as a dependency.
- **No narrative.** "In session 2026-08-03 we discovered…" is not a skill. Skills are reusable
  technique, not a log of how something got solved once.

## Slash commands

**Do not add a `commands/` directory.** Slash commands and skills merged in Claude Code v2.1.3;
the docs state that `.claude/commands/deploy.md` and `.claude/skills/deploy/SKILL.md` "both create
`/deploy` and work the same way," and the plugins reference is blunt: *"Use `skills/` for new
plugins."* A skill is already invocable as `/<skill-name>`, so a command wrapper is a redundant
second definition of the same trigger.

Invocation is controlled from the skill's own frontmatter instead:

- `disable-model-invocation: true` — only reachable by typing `/name`; Claude will not load it automatically.
- `user-invocable: false` — hidden from the `/` menu; background knowledge only.
- `argument-hint` / `arguments` — autocomplete hint and named `$name` substitution.

## Releasing

The version lives in two files and they must not drift:

- `.claude-plugin/plugin.json`
- `.claude-plugin/marketplace.json`

Bump both and update the Skills table in `README.md`. Before tagging, run both checks from the
repository root:

1. `python -B scripts/repo_gate.py --terms-file <private-terms-file>` must exit 0. It checks,
   among other things, that the two versions agree. The terms file lists private names and is
   kept outside the repository; CI runs the gate without it.
2. `claude plugin validate .` must pass. Two warnings are known: CLAUDE.md at the plugin root is
   not loaded as project context, and the icon is missing.

Then tag. The published marketplace entry lives in `ehartye/hartye-claude-plugins` and is updated
separately.

## Git

Never commit directly to `main`. Work on a feature branch or a worktree, rebase onto latest, and
squash-merge.
