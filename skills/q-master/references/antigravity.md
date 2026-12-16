# Antigravity mechanics for Q

As of Antigravity CLI (`agy`) `1.5.31`, `2026-12-16`. Flags: `DOCUMENTED` (the platform's
documentation says it), `TESTED` (a controlled run, limits stated beside it), `OBSERVED` (seen
once, not a controlled test), `UNTESTED` (documented or plausible, not run), `UNKNOWN` (no source).
Sources: the platform's documentation and the wiki's notes on project-level enablement (search the
wiki for them). Never state an `UNTESTED` or `UNKNOWN` fact as settled; say which it is.

## 1. Inventory

- **Installed global plugins:** `agy plugin list --json` prints a JSON array of plugins under
  `~/.gemini/config/plugins/`. Each entry carries `name`, `enabled`, optional `version`, `source`,
  `path`, and present component arrays (`skills`, `agents`, `rules`, `mcpServers`, `hooks`).
  `DOCUMENTED`; `OBSERVED` `2026-12-03` (`1.5.23`) and `2026-12-16` (`1.5.31`).
- **Workspace & built-in omissions:** Workspace plugins under `.agents/plugins/` and built-in
  plugins or skills (`~/.gemini/antigravity-cli/builtin/`) do **not** appear in
  `agy plugin list --json` (`OBSERVED` `2026-12-03`, `1.5.23`). Built-in `plugin` documentation also
  describes `GetAllPlugins` RPC / disk inspection fallback. Inspect `.agents/plugins/` on disk and
  the session's active skill and MCP listings alongside `agy plugin list --json`.
- **CLI flag order note (`OBSERVED` `2026-12-16`, `1.5.31`):** When invoking `agy` headlessly with
  `--output-format`, pass `--output-format` **before** `-p` (`agy --output-format stream-json -p`),
  otherwise `-p` consumes `--output-format` as the prompt string.

## 2. Where the project setting lives & uncommitted default

- **File:** `<repo>/.agents/plugins.json` at the repository root (`DOCUMENTED`; Antigravity also
  recognizes `.agent/`, `_agents/`, and `_agent/`, and reads manifests in every `.agents/` folder
  between CWD and the `.git` boundary; use `.agents/plugins.json` for new files).
- **Uncommitted default:** Keep `.agents/plugins.json` uncommitted by adding `.agents/plugins.json`
  (or `.agents/` when `.agents/` holds no tracked customizations) to the local git exclude file
  resolved via `git rev-parse --git-path info/exclude` (never hardcode `.git/info/exclude`, because
  `.git` is a file in linked worktrees), unless `.gitignore` already ignores it (`TESTED`
  `2026-12-16`, `1.5.31`: `git status --short` clean and excluded global plugin omitted in `agy -p`).
  In non-git directories, skip git ignore steps and manage `.agents/plugins.json` directly. Commit or
  share `.agents/plugins.json` **only** on explicit user request.
- **Tracked-file guard (in git repositories):** Before writing or adding an ignore rule, run
  `git ls-files --error-unmatch .agents/plugins.json`. If tracked (exits `0`), warn explicitly that
  local exclude rules do not ignore tracked files and editing `.agents/plugins.json` will dirty
  `git status` unless untracked (`git rm --cached`) or intentionally kept shared; ask the user
  before writing.
- **Entry & scope of `exclude`:** Top-level `"exclude": ["<plugin-dir-name>", ...]` matching each
  plugin by exact directory name; wildcards are not supported (`DOCUMENTED`). Live customization
  docs state `exclude` hides matching items in every location including `~/.gemini/config/plugins/`
  (resolving older bundled prose); controlled tests confirmed `.agents/plugins.json` `exclude`
  hides both workspace and globally installed plugins (`TESTED`: `1.5.23` 4/4 runs; `1.5.31` 1/1
  `info/exclude` run).
- **Global vs. project:** Antigravity has no project-level `config.json` or `settings.json`
  plugin-enable map. User-level toggles (`agy plugin enable` / `disable`, `/plugin`, or the App's
  **Customizations > Installed** panel) write `~/.gemini/config/config.json`, which is user-level and
  not Q's to change or recommend. Putting a `"plugins"` map in `.agents/config.json` or
  `.gemini/config.json` has no effect (`TESTED` `2026-12-03`, `1.5.23`, 1 run; project
  `.gemini/config.json` documents only `personal_customization_dir`). Re-enabling a globally disabled
  plugin for one project is `UNKNOWN`.
- **Encoding:** Write `.agents/plugins.json` as UTF-8 **without BOM**. A leading UTF-8 BOM (such as
  PowerShell 5.1 `Set-Content -Encoding UTF8`) causes Antigravity to silently ignore the manifest
  with no error (`OBSERVED` `2026-12-03`, `1.5.23`).
- **Merge rule:** Merge into existing JSON, never overwrite: preserve existing `entries`,
  `inherits`, and unrelated `exclude` entries.

## 3. Plugin ids & classification

- **Global and workspace plugins (`<plugin-dir>`):** Exact directory name under
  `~/.gemini/config/plugins/` or `.agents/plugins/` (the `name` field in `agy plugin list --json`
  when it matches the folder name). Wildcards are not supported. `DOCUMENTED`.
- **Built-in skills and plugins:** Live outside `~/.gemini/config/plugins/`. Leave built-ins unset
  unless the user asks about them. Standalone built-in skills can be hidden by their **folder name
  on disk** (not their frontmatter `name` when the two differ) in `.agents/skills.json` `exclude`
  (`OBSERVED` `2026-12-03`, `1.5.23`, 1 run).

## 4. By unit

`TESTED` limits: headless CLI (`agy -p`) on Windows across `agy` `1.5.23` (`2026-12-03`: disposable
repositories seeded with workspace skill/plugin and global skill/MCP plugins; 3 root runs + 1
nested-subdir run for `.agents/plugins.json`, 1 run each for negative controls) and `agy` `1.5.31`
(`2026-12-16`: 1 baseline + 1 `info/exclude` run, plus 1 sibling + 1 nested `.worktrees/<sub>` +
1 post-copy worktree run). Interactive TUI, Antigravity App, IDE extensions, live call refusal,
plugin hooks, and plugin custom agents are `UNTESTED`.

| Unit | Project-level mechanism | Listing | Callable | Flag |
| ---- | ----------------------- | ------- | -------- | ---- |
| Whole plugin (global or workspace) | `.agents/plugins.json`: `{"exclude": ["<plugin-dir>"]}` (UTF-8 without BOM) | Gone (skills and MCP servers) | No | `DOCUMENTED`; `TESTED` (`1.5.23`, 4/4 runs; `1.5.31`, 1/1 `info/exclude` + 1/1 post-copy worktree) |
| Re-enabling a globally disabled plugin per project | None documented (user `~/.gemini/config/config.json` controls global disabled state) | `UNKNOWN` | `UNKNOWN` | `UNKNOWN` |
| One plugin skill | `.agents/skills.json`: `{"exclude": ["<skill>" or "<plugin>:<skill>"]}` | Still listed | Still callable (expected) | `TESTED` negative (`1.5.23`, 1 run; hid standalone workspace skill control, did not hide workspace or global plugin skills) |
| Standalone workspace or built-in skill | `.agents/skills.json`: `{"exclude": ["<skill-dir>"]}` (folder name on disk; CLI `~/.gemini/antigravity-cli/skills/` and `~/.gemini/skills/` are `DOCUMENTED` exempt) | Gone | No | `DOCUMENTED`; `OBSERVED` (`1.5.23`, 1 run) |
| A plugin's MCP server | `.agents/mcp_config.json` with `"disabled": true` | Still listed | Still callable (expected) | `DOCUMENTED` (already-running server keeps the name); `TESTED` negative (`1.5.23`, 1 run) |
| One plugin MCP tool | None at project scope (CLI `permissions.deny` `mcp(server/tool)` lives in global `~/.gemini/antigravity-cli/settings.json` only and is not documented to hide tools) | Still listed | Blocked only via user config (out of scope) | `DOCUMENTED` absent at project scope |
| Workspace-defined MCP server or its tools | `.agents/mcp_config.json` `disabled`, `enabledTools`, `disabledTools` on the entry defined in that file | Hidden when excluded | No | `DOCUMENTED`; `UNTESTED` |
| A plugin's hooks or agents | Whole plugin via `.agents/plugins.json` `exclude`; per-item hiding via `.agents/agents.json` or `hooks.json` | Whole plugin expected gone; per-item `UNKNOWN` | Whole plugin expected no; per-item `UNKNOWN` | Whole plugin `DOCUMENTED`; per-item `UNKNOWN` |

## 5. How a change takes effect

- Applies in sessions working in the project's root or any subdirectory inside that checkout
  (Antigravity walks up to the `.git` boundary). `DOCUMENTED`; subdirectory inheritance `OBSERVED`
  (`2026-12-03`, `1.5.23`, 1 nested-subdir run).
- Start a new session (restart) to apply `.agents/plugins.json` changes. Although Antigravity rereads
  rules and skills before each turn and CLI `/skills reload` refreshes `/skills` and slash commands
  (`DOCUMENTED`), live pickup of plugin exclusions (including MCP servers, hooks, and agents) in an
  already-running session is `UNTESTED`.

## 6. When the request cannot be met

- No verified project-level mechanism hides one skill, one MCP tool, one hook, or one agent inside an
  installed Antigravity plugin.
- State what the whole plugin brings (its skill count, MCP server count, and what it could misfire
  on) and let the user choose: keep the whole plugin, or exclude the whole plugin in
  `.agents/plugins.json`.
- For an MCP server defined directly in `.agents/mcp_config.json` rather than inside a plugin,
  `disabled`, `enabledTools`, and `disabledTools` on that entry are `DOCUMENTED` (`UNTESTED`); state
  that status before proposing them.

## 7. Other working copies / worktrees

Each separate checkout of the repository has its own `.git` boundary; uncommitted or ignored files
from the main checkout are NOT checked out by git into linked worktrees (`DOCUMENTED`, `TESTED`
`2026-12-16`, `1.5.31`).

- **No platform worktree or include mechanism (`DOCUMENTED` absent / `OBSERVED` `2026-12-16`,
  `1.5.31`):** `agy --help` and bundled `agy-customizations` docs provide **no** native `--worktree`
  command and **no** `.worktreeinclude` (copy-ignored-files) mechanism.
- **Manual `git worktree add` — sibling and nested `.worktrees/<sub>` (`TESTED` `2026-12-16`,
  `1.5.31`, 1 sibling + 1 nested + 1 post-copy run):**
  - Both sibling (`../<wt>`) and nested (`.worktrees/<sub>`) manual worktrees contain a `.git` file.
  - **`.git` file stops parent traversal (`TESTED` `1.5.31`):** When `.agents/plugins.json` is absent
    in either a sibling or nested worktree, Antigravity stops parent lookup at the `.git` file and
    loads the global plugin set instead of inheriting the main checkout's `.agents/plugins.json`.
  - Copying `.agents/plugins.json` (UTF-8 without BOM) into the worktree keeps `git status` clean
    (via shared `info/exclude`) and restores the exclusions (`TESTED` `1.5.31`, 1 run).
- **Step 1 detection & sync workflow:**
  1. Check whether CWD is a linked worktree (`git rev-parse --git-dir` differs from
     `git rev-parse --git-common-dir`, or inspect `git worktree list`).
  2. Compare the project tooling note (and main checkout, if visible) with `.agents/plugins.json` in
     this worktree. If `.agents/plugins.json` is absent here, explain why (uncommitted/ignored files
     are absent in separate checkouts and Antigravity has no `.worktreeinclude` mechanism) and never
     claim the main checkout's file applies here.
  3. In Step 4/5, propose copying `.agents/plugins.json` (UTF-8 without BOM) into any existing
     linked worktrees (where shared `info/exclude` keeps `git status` clean), and warn honestly that
     future manual `git worktree add` checkouts (sibling or nested) will require copying
     `.agents/plugins.json` on creation unless the user explicitly chooses to commit it.

If this file and the wiki's notes disagree, the wiki wins; update this file.
