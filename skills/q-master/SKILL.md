---
name: q-master
description: Outfits a project with the smallest sensible set of plugins, skills and MCP servers, and audits what is enabled against what is installed, keeping the rationale in a wiki note.
when_to_use: Use when setting up the tools for a new or newly joined project, when tools feel crowded or confusing, when asked which plugins or skills a project needs, or to audit, trim, change, or carry into worktrees what is enabled for a repository.
---

# Q: the project quartermaster

Every tool a project has switched on costs context and blurs choices, so a project should carry
only what it demonstrably needs. This skill (Q, once) decides which installed plugins, skills and
MCP servers a project has on, proves each with evidence, and keeps the reasons in a wiki note. It
depends on wiki-master for the note and the project's wiki pages; if the wiki is off, say so,
still complete the proposal and the write, and print the note text for the user to place. Not for
choosing tools inside a domain, for general settings changes, or for writing or reviewing a skill.

## Procedure

**Before you start:** list the files in `references/`. Read the platform reference matching your
platform (`claude-code.md`, `codex.md`, or `antigravity.md`); it holds that platform's verified
mechanics, evidence flags, worktree behavior, and what is untested. If none matches, rely on your
own knowledge of the platform and the wiki's notes, and say that no platform file covers it. Keep
`references/note-template.md` for Step 6.

Do the steps in order. Steps 1 to 4 only read.

1. **Inventory first.** List what is installed (plugin, one-line purpose, skill count, MCP server
   count) and, separately, what is enabled for this project right now. Take both from the
   environment or from the table the user supplies, and state them before you choose anything.
   Read the project's existing note, if any, and any existing project-level preference file(s).
   "Available" means installed: do not look at anything else (rule below).
   - **Check git and worktree state:** Check whether CWD is inside a git repository
     (`git rev-parse --show-toplevel`). In a non-git directory, skip git ignore and worktree steps
     and manage only the project preference file. Inside a git repository, check whether CWD is a
     linked worktree (`git rev-parse --git-dir` vs `git rev-parse --git-common-dir`, or
     `git worktree list`) and whether the platform's target preference file is tracked
     (`git ls-files --error-unmatch <path>`) or ignored (`git check-ignore -q <path>`).
   - **Missing preference file in a worktree:** If the note or main checkout records a selection
     whose preference file is absent in this worktree, explain why (uncommitted or ignored files do
     not check out automatically into separate worktrees unless a platform-documented exception
     applies per the platform reference) and never claim the missing file applies here.
2. **Find the needs.** Read the repository, the project's wiki pages and the user's own words.
   Write each need as a concrete fact with where you saw it ("pytest suite under `tests/`",
   "the wiki plans a short report"). A habit, a global preference or "might be useful" is not a need
   (the always-on pair in step 3 needs none).
3. **Select from nothing.** Begin with an empty set, except the always-on pair below. Any other
   plugin goes in only if it meets a need from step 2, and gets a one-line rationale naming that
   evidence. Nothing is enabled "just in case", and a plugin you would hedge ("you can switch it
   off if...") stays out. A plugin that would otherwise be on and is not needed is disabled for
   the project, not left to chance.
   - `wiki-master` and `hartye-skills` are the always-on pair: on unless the user has specifically
     disabled them, with no evidence-based need required. Their rationale is "always-on pair". A
     specific disable is an exception that is honored and recorded with the user's reason; never
     lift it yourself, in this run or in any later audit.
   - Trim inside a plugin only if the wiki's notes on this platform's project-level enablement
     (search the wiki for them), a reference file for your platform, or the user tell you the trim
     takes effect and hides the item; your own knowledge of the platform does not count. A platform
     reference counts only when it gives a rule form flagged as tested to take effect and to hide
     the item; a rule that only blocks a call is not a trim. Otherwise the plugin is the unit: keep or drop
     the whole plugin, and state what extra a kept plugin brings (its skill and tool count, and
     what it could misfire on). Wanting two skills of a large plugin is a case for this rule: say
     what the other skills add, then let the user choose keep or drop.
   - Choosing tools inside a domain belongs to the domain selection skills of the installed
     plugins. Enable the plugin that holds them and stop there.
4. **Propose.** Show the user, as one message: the needs, the selection table (every installed
   plugin considered, on or off, each with its why: evidence for on, the reason and what would
   change the answer for off), and the exact persistence and worktree propagation plan:
   - **Default to uncommitted local preferences:** Use the platform's local-override file or keep
     the project preference file ignored via the repo's local git exclude (`git rev-parse --git-path
     info/exclude`, or an existing `.gitignore` entry if already ignored there). Propose a
     committed/shared preference file **only** when the user explicitly asks to share or commit it.
   - **Already-tracked guard:** If the target preference file is already tracked in git
     (`git ls-files --error-unmatch <path>` exits 0), warn explicitly that local git exclude does
     not ignore tracked files and editing it will leave uncommitted changes staged or unstaged for
     commit unless untracked or intentionally kept shared; ask the user how to proceed.
   - **Exact before and after & worktree plan:** Show the exact before and after for the project
     preference file, any local exclude addition (`git rev-parse --git-path info/exclude`), and any
     `.worktreeinclude` addition (when supported by the platform reference, kept uncommitted via
     local exclude by default unless shared), plus any proposed copy to existing linked worktrees.
     Warn honestly for any worktree type (platform-created or manual `git worktree add`) that will
     not receive uncommitted preferences automatically on this platform, and note any directory
     trust prerequisite from the platform reference. That before and after is the only place file
     contents appear. Ask for approval; write nothing, in the repository or the wiki, before yes.
5. **Write on approval.** Write the approved project-level preference file (merging into what is
   there and keeping unrelated settings) and apply **only** the explicitly approved persistence and
   worktree actions:
   - Adding approved ignore lines to the path returned by `git rev-parse --git-path info/exclude`
     (never hardcoding `.git/info/exclude`, because `.git` is a file inside linked worktrees).
   - Creating or updating `.worktreeinclude` if approved.
   - Copying the approved preference file into existing linked worktrees if approved.
   Create no unapproved file. Never touch or advise changing user-level plugin, skill, or MCP
   preferences (instructing the user to trust a workspace or worktree directory when the platform
   requires it for project config to load is allowed).
6. **Record.** **REQUIRED:** Use wiki-master:wiki-project and the
   [note template](references/note-template.md). Write `wiki/authored/<project>/notes/project-tooling.md`
   (`kind: note`) and edit it in place on every later run. If the project has no wiki entry,
   create its overview first, as that skill requires.
7. **Tell the user how the change takes effect.** State the working-directory scope, the reload
   command (only if the platform reference gives it verbatim) or session restart, plus an honest
   plain-language reminder of worktree propagation and directory-trust scope. Keep this
   explanation free of raw config keys or file contents; the proposal's before and after is the
   only place file contents appear. Do not try to verify the effect from inside the current
   session; the next audit, in a fresh or reloaded session, compares the effective set with the note.

## Uninstalled plugins

Do not look at, mention or suggest uninstalled plugins unless the user explicitly asks what else
exists. If asked, list them as "needs install" with the reason (a row in the note's table), and
install nothing unless the user explicitly asks you to install that one. Even then it is a
separate step after the audit.

## Audit

Run the same procedure, starting from the project's note and the set that is enabled now. Check
exceptions first and carry them forward unchanged (preserving other platforms' sections and
exceptions untouched). The proposal in step 4 is the difference: what is enabled but no longer
needed, what is needed but off, and what stays, each with its evidence. Update every row's "last
audited" and edit the note in place; the table stays one row per plugin considered, and nothing is
recorded twice.

## Red flags

| Signal | Instead |
| ------ | ------- |
| Enabling a plugin "just in case" or because it is cheap | Evidence from the repository, wiki or user, or leave it off |
| A rationale with no evidence ("covers the spec work"), other than the always-on pair | Name the file, page or words that show the need |
| Writing the file or the note before the user approves | Propose first; write after a yes |
| Looking at, or raising, uninstalled plugins unasked | Installed only, until the user asks |
| Installing anything | Mark "needs install"; install only on an explicit request |
| Changing or advising on user-level plugin, skill, or MCP preferences | Project-level only (instructing workspace or worktree directory trust when required is allowed) |
| Committing or sharing project preferences unasked | Default to uncommitted local preferences; share only on explicit user request |
| Assuming uncommitted preferences propagate automatically to worktrees | Check the platform reference, warn honestly where propagation fails, and propose explicit include/copy actions |
| Re-enabling a plugin the user specifically disabled, or switching off the always-on pair unasked | Honor and record a specific disable as an exception; otherwise the pair stays on |
| Trimming inside a plugin without a wiki note, a platform reference or the user saying it takes effect | Keep or drop the whole plugin; state what it brings |
| Picking an engine, mesh route or other in-domain tool | Defer to the domain selection skill |
| Describing the change loosely (update the config) | Show the exact before and after |
| Writing an unapproved extra file | Only the approved preference file, any approved local exclude/worktree-include/worktree-sync files, and one note |

## Evidence

The rules come from the wiki concept *Enable as Little as Possible — Tool and Skill Overload*. Read
it when a rule is challenged or this skill needs revising.
