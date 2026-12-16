# Claude Code mechanics for Q

As of Claude Code `2.1.346`, `2026-12-16`. Flags: `DOCUMENTED` (the platform's documentation says
it), `TESTED` (a controlled run, limits stated beside it), `OBSERVED` (seen once, not a controlled
test), `UNTESTED` (documented or plausible, not run), `UNKNOWN` (no source). Sources: the
platform's documentation and the wiki's notes on project-level enablement (search the wiki for
them). Never state an `UNTESTED` or `UNKNOWN` fact as settled; say which it is.

## 1. Inventory

- Installed plugins: `claude plugin list --json` prints an array of installed plugins with `id`
  (`<name>@<marketplace>`, `<name>@synced`, or `<name>@builtin`), `version`, `scope` (`user`,
  `project`, `local`, `synced`, etc.), `enabled`, `projectPath`, and `projectEnabled`. `DOCUMENTED`
  and `OBSERVED` (`2026-12-16`, `2.1.346`).
- Effective-state nuance in `claude plugin list --json`: when `.claude/settings.json` sets a plugin
  `true` and `.claude/settings.local.json` sets it `false`, `claude plugin list --json` was
  `OBSERVED` (`2026-12-16`, `2.1.346`, 1 run) to show `projectEnabled: true` alongside
  `enabled: false`, while the runtime session enforces `local` (`false`).
- Scope boundary: `claude plugin list --json` omits uninstalled catalog items unless `--available`
  is requested (`DOCUMENTED`); keep Step 1 strictly to installed plugins unless the user asks what
  else exists. Built-ins (`<name>@builtin`) and synced plugins (`<name>@synced`) appear alongside
  marketplace installs; inspect the session's active skill and MCP tool listings when component
  counts are missing.

## 2. Where the project setting lives & uncommitted default

- **Uncommitted default:** `.claude/settings.local.json` in the project root (`DOCUMENTED`:
  per-machine overrides, gitignored when Claude Code saves a setting there). Always default to
  `.claude/settings.local.json` so plugin preferences stay uncommitted.
- **Shared file only on explicit request:** `.claude/settings.json` (`DOCUMENTED`: shared with
  everyone in the repository). Use `.claude/settings.json` **only** when the user explicitly asks to
  commit or share project plugin preferences.
- **Local git ignore & tracked-file guard (in git repositories; skip in non-git directories):**
  1. Check whether the target file is already tracked:
     `git ls-files --error-unmatch .claude/settings.local.json` (or `.claude/settings.json`). If it
     is tracked (exits `0`), warn explicitly that git ignore rules do not apply to tracked files and
     editing it will dirty `git status` for commit unless untracked (`git rm --cached`) or
     intentionally kept shared; ask the user before writing.
  2. For `.claude/settings.local.json`, check `git check-ignore -q .claude/settings.local.json`. If
     not ignored, propose adding `.claude/settings.local.json` to the local exclude file resolved
     via `git rev-parse --git-path info/exclude` (never hardcode `.git/info/exclude`, because `.git`
     is a file in linked worktrees). This keeps `git status` clean without modifying a tracked
     `.gitignore` (`TESTED` `2026-12-16`, `2.1.346`: `git status --short` empty and disabled plugin
     omitted from `plugins` and `skills`).
  3. Note: while a `claude --worktree` checkout exists under `.claude/worktrees/`, `git status` in
     the main checkout reports `?? .claude/` unless `.claude/worktrees/` (or `.claude/`) is also
     ignored (`TESTED` `2026-12-16`, `2.1.346`).
- **Entry:** `"enabledPlugins": {"<name>@<marketplace>": true | false}`. No entry at any scope falls
  back to the plugin author's `defaultEnabled`. `DOCUMENTED`.
- **Precedence:** managed > local (`.claude/settings.local.json`) > project (`.claude/settings.json`)
  > user (`~/.claude/settings.json`). `DOCUMENTED`.
  - Project `false` beating user `true` for a whole plugin: `OBSERVED` (`2026-10-29`, `2.1.312`,
    1 run in the plugin listing).
  - Local `false` beating project `true` for a whole plugin: `TESTED` (`2026-12-16`, `2.1.346`,
    1 controlled headless `-p` run on Windows: runtime `system/init` enforced `false`).
- **Merge & encoding:** Write valid UTF-8 without BOM. Merge into the existing file, never
  overwrite: keep every unrelated key and `permissions.deny` entry. Enabling an external-source
  plugin in a project file installs nothing for others; `extraKnownMarketplaces` in repository
  settings requires accepting the workspace trust dialog (`DOCUMENTED`).

## 3. Plugin ids & classification

- **Marketplace plugins (`<name>@<marketplace>`):** As listed by `claude plugin list --json`.
  Controlled by `enabledPlugins` in `.claude/settings.local.json` (default) or `.claude/settings.json`
  (`DOCUMENTED`).
- **Synced plugins (`<name>@synced`):** Plugins synced from the user's claude.ai account into
  `~/.claude/plugins/synced/`, with no marketplace or install record (`DOCUMENTED`).
  - Local file (`".claude/settings.local.json"` with `"<name>@synced": false`): `DOCUMENTED` (any
    settings file) and `TESTED` (`2026-12-16`, `2.1.346`, 1 controlled headless `-p` run on Windows:
    the synced plugin and all its `plugin:<name>:*` MCP server entries disappeared from
    `system/init`, and `claude plugin list --json` showed `enabled: false`; complements prior
    `OBSERVED` `2026-10-29` `2.1.312` run; interactive `/reload-plugins` `UNTESTED`).
  - CLI local disable (`claude plugin disable <name>@synced --scope local`): `TESTED` (`2026-12-16`,
    `2.1.346`, 1 run — exited `0` and wrote `{"enabledPlugins": {"<name>@synced": false}}` to
    `.claude/settings.local.json`). `claude plugin disable <name>@synced --scope project` remains
    `UNKNOWN`.
  - Shared file (`".claude/settings.json"` with `"<name>@synced": false`): `DOCUMENTED` and `TESTED`
    (`2026-10-30`, `2.1.314`, 1 headless run; effect on an already-running session unchecked).
  - Organization-required `@synced` plugins cannot be disabled locally (`DOCUMENTED`).
  - The claude.ai account toggle, user-level disable, and `syncClaudeAiPlugins` are user-level:
    never change or recommend them.
- **Built-in plugins (`<name>@builtin`):** Leave unchanged unless the user asks about them.

## 4. By unit

`TESTED` limits: headless `claude -p` on Windows on `2.1.312` (`2026-10-29`, 3 runs per arm with a
directory-loaded plugin in `.claude/settings.json`) and `2.1.346` (`2026-12-16`, in
`.claude/settings.local.json` ignored via `info/exclude`: 1 run each for local whole-plugin
disable, `local > project` precedence, `@synced` JSON disable, `@synced` `--scope local` CLI
disable, and single-MCP-tool `permissions.deny`; plus 10 `claude -w` worktree runs and 1 sibling +
1 nested manual worktree run). Interactive sessions, trusted-dialog sessions, `/reload-plugins`, and
live call refusal on `2.1.346` are `UNTESTED`.

| Unit | Project-level mechanism | Listing | Callable | Flag |
| ---- | ----------------------- | ------- | -------- | ---- |
| Whole plugin (`<name>@<marketplace>` or `<name>@synced`) | `"enabledPlugins": {"<id>": false}` in `.claude/settings.local.json` (default) or `.claude/settings.json` (explicit share); or `claude plugin disable <id> --scope local\|project` | Gone (skills, agents, hooks, MCP servers unloaded) | No | `DOCUMENTED`; `TESTED` (`2.1.346` `.claude/settings.local.json` local & `@synced`, 1 run each; `2.1.314` `.claude/settings.json` `@synced`, 1 run; `--scope project` on `@synced` `UNKNOWN`) |
| One plugin skill | `permissions.deny: ["Skill(<plugin>:<skill>)"]` | Still listed | Refused | `TESTED` (`2.1.312`, `.claude/settings.json`, 3/3; blocks calls only, not a trim) |
| One plugin skill | `skillOverrides` | Unchanged | Unchanged | `DOCUMENTED` exempt for plugin skills; `TESTED` no effect (`2.1.312`, 3 + 2 runs) |
| One plugin MCP tool | `permissions.deny: ["mcp__plugin_<plugin>_<server>__<tool>"]` | Removed | No | `DOCUMENTED`; `TESTED` (`2.1.312` `.claude/settings.json`, 3/3; `2.1.346` `.claude/settings.local.json`, 1/1 — counts as a trim) |
| A plugin's MCP server | `deniedMcpServers: [{"serverName": "..."}]`, or `permissions.deny: ["mcp__plugin_<plugin>_<server>"]` | Removed (expected) | No | `DOCUMENTED` (`deniedMcpServers`, plugin server match name `UNKNOWN`); deny prefix `UNTESTED` |
| A plugin's hooks | `disableAllHooks: true` (disables user, project, local, and plugin hooks together) | n/a | Stop running | `DOCUMENTED`: all-or-nothing, so drop the whole plugin instead |
| A plugin's agents | `permissions.deny: ["Agent(<name>)"]`; plugin-scoped `Agent(<plugin>:<name>)` form | `UNKNOWN` | `UNKNOWN` | `UNKNOWN` (`DOCUMENTED` only for built-in/custom agents) |

- Tool names come from the session's own tool listing, as `mcp__plugin_<plugin>_<server>__<tool>`.
  Never guess `<server>`. If the names are not visible, say so, then ask for them in the proposal
  or leave that trim out and explain why.
- To keep 2 of a plugin's 8 MCP tools, deny the other six by exact name. State the status: `TESTED`
  for one tool (`2.1.312` `.claude/settings.json` 3/3; `2.1.346` `.claude/settings.local.json` 1/1),
  and the remaining tools follow the same form (`UNTESTED` until checked in a fresh session at the
  next audit).

## 5. How a change takes effect

- Applies in sessions working in the project's directory (and subdirectories of that checkout);
  moving to another directory applies that directory's project settings. `DOCUMENTED` (since
  `v2.1.246`).
- Plugin enable/disable changes apply with `/reload-plugins` or on session restart (`DOCUMENTED`;
  `/reload-plugins` live pickup `UNTESTED` on `2.1.346`). Permission-rule (`permissions.deny`)
  changes require restarting the session (live pickup `UNTESTED`).

## 6. When the request cannot be met

- No verified project-level mechanism hides one plugin skill, one plugin hook, or (until verified)
  one plugin agent.
- State what can be done and the cost of each option:
  - Block a single skill with `permissions.deny`: calls are refused, but its listing cost and every
    other skill/tool in the plugin remain.
  - Drop the whole plugin: its listing cost goes, along with every other skill and tool wanted from
    it.
  Let the user choose.

## 7. Other working copies / worktrees

Each separate checkout of the repository has its own `.git` boundary; uncommitted or ignored files
from the main checkout are NOT checked out by git into new worktrees (`DOCUMENTED`, `TESTED`
`2.1.346`). Propagation depends on how the worktree is created:

- **Claude Desktop App (`DOCUMENTED`, `UNTESTED`):** For worktree sessions started from the Claude
  Desktop App, Claude Code reads project configuration (settings, hooks, skills, agents, commands,
  and `.mcp.json` servers) from the **main checkout's root**, while `CLAUDE.md` and
  `.claude/rules/` load from the worktree.
- **CLI `claude --worktree` (`-w`) & subagent worktrees (`DOCUMENTED` / `TESTED` `2026-12-16`,
  `2.1.346`):**
  - `claude -w <name>` creates a checkout under `<repo>/.claude/worktrees/<name>`.
  - **Automatic `.claude/settings.local.json` copy (`TESTED` `2.1.346`, 2/2 runs):** Even without a
    `.worktreeinclude` file, `claude -w` automatically copies `.claude/settings.local.json` into
    `<repo>/.claude/worktrees/<name>/.claude/settings.local.json` (`has_plugin: false` preserved).
    Other ignored files are not copied without `.worktreeinclude`.
  - **`.worktreeinclude` (`DOCUMENTED` / `TESTED` `2026-12-16`, `2.1.346`, 10 `-w` runs):** Lists
    `.gitignore`-style patterns at the repo root; copies files that match a pattern AND are
    gitignored (via either `.gitignore` or `info/exclude`). Both `**/.claude/settings.local.json`
    (documented `**/` form for ignored directories) and plain `.claude/...` patterns worked across all
    three `.worktreeinclude` git states: **tracked**, **untracked**, and **ignored via
    `info/exclude`**. Not processed with a `WorktreeCreate` hook (`DOCUMENTED`). If creating
    `.worktreeinclude` solely for local worktree files, default to ignoring `.worktreeinclude` via
    `git rev-parse --git-path info/exclude` unless the user asks to commit it.
- **Manual `git worktree add` — sibling and nested `.worktrees/<sub>` (`TESTED` `2026-12-16`,
  `2.1.346`, 1 sibling + 1 nested + 1 post-copy run):**
  - Neither `.worktreeinclude` nor the `claude -w` automatic copy applies to worktrees created
    manually with `git worktree add` (`OBSERVED` `2026-10-29`, `2.1.312`; `TESTED` `2026-12-16`,
    `2.1.346`).
  - **`.git` file stops parent traversal (`TESTED` `2.1.346`):** Both sibling (`../<wt>`) and nested
    (`.worktrees/<sub>`) manual worktrees contain a `.git` file that stops parent config lookup, so
    the main checkout's `.claude/settings.local.json` does **not** apply — both silently load the
    full user-level plugin set instead.
  - Copying `.claude/settings.local.json` into the manual worktree keeps `git status` clean (via
    shared `info/exclude`) and restores the project selection (`TESTED` `2.1.346`, 1 run).
- **Shared items (`DOCUMENTED`):** Project-scope plugins installed from the main checkout, untracked
  skills/agents/commands (`v2.1.277`+), and saved permission approvals (except Windows/non-root cases)
  share across `--worktree` and `git worktree add`, but none carries an uncommitted `enabledPlugins`
  entry without `.claude/settings.local.json` in that worktree.
- **Step 1 detection & sync workflow:**
  1. Check whether CWD is a linked worktree (`git rev-parse --git-dir` differs from
     `git rev-parse --git-common-dir`, or inspect `git worktree list`).
  2. Compare the project tooling note (and main checkout, if visible) with `.claude/settings.local.json`
     (or `.claude/settings.json`) in this worktree. If the selection file is absent here, state why
     (uncommitted/ignored files are not copied into manual `git worktree add` checkouts) and never
     claim the main checkout's local file applies here.
  3. In Step 4/5, propose copying the approved `.claude/settings.local.json` into any existing linked
     worktrees (and optionally adding/updating `.worktreeinclude`, ignored via `info/exclude`, if
     carrying additional ignored files into CLI/Desktop worktrees). Warn honestly that future manual
     `git worktree add` checkouts (sibling or nested) will not receive `.claude/settings.local.json`
     automatically and must have it copied on creation.

If this file and the wiki's notes disagree, the wiki wins; update this file.
