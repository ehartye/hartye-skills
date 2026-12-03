# Antigravity mechanics for Q

As of Antigravity CLI (`agy`) 1.5.23, 2026-12-03. Flags: DOCUMENTED (the platform's documentation
says it), TESTED (a controlled run, limits stated beside it), OBSERVED (seen once, not a
controlled test), UNTESTED (documented or plausible, not run), UNKNOWN (no source). Sources: the
platform's documentation and the wiki's notes on project-level enablement (search the wiki for
them). Do not state an UNTESTED or UNKNOWN fact as settled; say which it is.

## 1. Inventory

- Installed global plugins: `agy plugin list --json` prints a JSON array of plugins under
  `~/.gemini/config/plugins/`. Each entry carries `name`, `enabled`, optional `version`, `source`,
  `path`, and present component arrays (`skills`, `agents`, `rules`, `mcpServers`, `hooks`).
  DOCUMENTED and OBSERVED 2026-12-03 (`agy` 1.5.23).
- Workspace plugins under `.agents/plugins/` and built-in plugins or skills do not appear in
  `agy plugin list --json`. OBSERVED 2026-12-03 (`agy` 1.5.23). Inspect `.agents/plugins/` on disk
  and the session's active skill and MCP listings to account for them.

## 2. Where the project setting lives

- File: `.agents/plugins.json` at the repository root (Antigravity also recognizes `.agent/`,
  `_agents/`, and `_agent/`, and reads manifests in every `.agents/` folder between the working
  directory and the repository root; use `.agents/plugins.json` for new files). DOCUMENTED.
- Entry: top-level `"exclude": ["<plugin-dir-name>", ...]`. Matches each plugin by exact directory
  name; wildcards are not supported (`foo-*` does not match `foo-bar`). DOCUMENTED.
- Global vs. project: Antigravity has no project-level `config.json` or `settings.json`
  plugin-enable map. User-level toggles (`agy plugin enable` / `disable`, `/plugin`, or the App's
  **Customizations > Installed** panel) write `~/.gemini/config/config.json`, which is user-level
  and not Q's to change or recommend. Placing a `"plugins"` map in `.agents/config.json` or
  `.gemini/config.json` has no effect (OBSERVED 2026-12-03, `agy` 1.5.23, 1 run; a project
  `.gemini/config.json` documents only `personal_customization_dir`).
- Scope of `exclude`: online customization-discovery documentation states that top-level `exclude`
  skips matching items in every location, including `~/.gemini/config/plugins/` (older bundled
  reference prose claims `exclude` never filters user-environment customizations). Controlled tests
  on `agy` 1.5.23 confirmed the online rule: `.agents/plugins.json` `exclude` hides both workspace
  and globally installed plugins. TESTED (limits in section 4).
- Encoding: write `.agents/plugins.json` as UTF-8 **without BOM**. A leading UTF-8 BOM causes
  Antigravity to silently ignore the manifest with no error. OBSERVED 2026-12-03 (`agy` 1.5.23).
- Merge into the file, never overwrite: preserve existing `entries`, `inherits`, and unrelated
  `exclude` entries. State in the before and after whether `.agents/plugins.json` will be shared
  with everyone who uses the repository or excluded by the project's ignore rules.
- Re-enabling a globally disabled plugin for one project: UNKNOWN (no project-level override for a
  user-level `"enabled": false` entry in `~/.gemini/config/config.json` is documented or tested).

## 3. Plugin ids

The plugin's directory name under `~/.gemini/config/plugins/` or `.agents/plugins/` (the `name`
field in `agy plugin list --json` when it matches the folder name). Exact match only; wildcards
are not supported. DOCUMENTED.

Built-in skills and plugins live outside `~/.gemini/config/plugins/`. Audits leave built-ins unset
unless the user asks about them. Standalone built-in skills can be hidden by their directory name
on disk (not their frontmatter `name` when the two differ) in `.agents/skills.json` `exclude`;
OBSERVED 2026-12-03 (`agy` 1.5.23, 1 run).

## 4. By unit

TESTED limits: headless CLI (`agy -p`) on Windows, `agy` 1.5.23, disposable repositories seeded
with a workspace skill, a workspace plugin, and globally installed skill and MCP plugins; 3 root
runs plus 1 nested-subdirectory run for `.agents/plugins.json`, 1 run each for the negative
controls; interactive TUI, Antigravity App, IDE extensions, live call refusal, plugin hooks, and
plugin custom agents untested.

| Unit | Project-level mechanism | Listing | Callable | Flag |
| ---- | ----------------------- | ------- | -------- | ---- |
| Whole plugin (global or workspace) | `.agents/plugins.json`: `{"exclude": ["<plugin-dir>"]}` (UTF-8 without BOM) | Gone (skills and MCP servers) | No | DOCUMENTED and TESTED (3 of 3 root runs + 1 subdir run) |
| One plugin skill | `.agents/skills.json`: `{"exclude": ["<skill>" or "<plugin>:<skill>"]}` | Still listed | Still callable (expected) | TESTED (1 run; hid standalone workspace skill control, did not hide workspace or global plugin skills) |
| Standalone workspace or built-in skill | `.agents/skills.json`: `{"exclude": ["<skill-dir>"]}` (folder name on disk; CLI `~/.gemini/antigravity-cli/skills/` and `~/.gemini/skills/` are DOCUMENTED exempt) | Gone | No | DOCUMENTED; OBSERVED (1 run) |
| A plugin's MCP server | `.agents/mcp_config.json` with `"disabled": true` | Still listed | Still callable (expected) | DOCUMENTED (already-running server keeps the name) and TESTED (1 run) |
| One plugin MCP tool | None at project scope (CLI `permissions.deny` `mcp(server/tool)` lives in global `~/.gemini/antigravity-cli/settings.json` only and is not documented to hide tools) | Still listed | Blocked only via user config (out of scope) | DOCUMENTED absent at project scope |
| Workspace-defined MCP server or its tools | `.agents/mcp_config.json` `disabled`, `enabledTools`, `disabledTools` on the entry defined in that file | Hidden when excluded | No | DOCUMENTED; UNTESTED |
| A plugin's hooks or agents | Whole plugin via `.agents/plugins.json` `exclude`; per-item hiding via `.agents/agents.json` or `hooks.json` | Whole plugin expected gone; per-item UNKNOWN | Whole plugin expected no; per-item UNKNOWN | Whole plugin DOCUMENTED; per-item UNKNOWN |

## 5. How a change takes effect

It applies in sessions working in the project's directory or any subdirectory inside the
repository (Antigravity walks up to the repository root). DOCUMENTED; subdirectory inheritance
OBSERVED once (`agy` 1.5.23).

Start a new session (restart) to apply `.agents/plugins.json` changes. Although Antigravity
rereads rules and skills before each turn and CLI `/skills reload` refreshes `/skills` and slash
commands (DOCUMENTED), live pickup of plugin exclusions (including MCP servers, hooks, and agents)
in an already-running session is UNTESTED.

## 6. When the request cannot be met

No verified project-level mechanism hides one skill, one MCP tool, one hook, or one agent inside
an installed Antigravity plugin. State what the whole plugin brings (its skill count, MCP server
count, and what it could misfire on) and let the user choose: keep the whole plugin, or exclude
the whole plugin in `.agents/plugins.json`. For an MCP server defined directly in
`.agents/mcp_config.json` rather than inside a plugin, `disabled`, `enabledTools`, and
`disabledTools` on that entry are DOCUMENTED (UNTESTED); state that status before proposing them.

## 7. Other working copies

Each separate checkout of the repository has its own repository-root boundary and reads its own
`.agents/plugins.json`. DOCUMENTED.

- If `.agents/plugins.json` is committed to the repository, every working copy receives it
  automatically.
- If `.agents/` or `.agents/plugins.json` is ignored or left untracked, a separate working copy
  does not receive it (Antigravity has no documented copy-into-new-checkout include file).
- Step 1: compare the note with `.agents/plugins.json` in this working copy. If the note records a
  selection and the file is absent, say so and why (ignored or untracked in the primary checkout).
  Offer to write it here after approval, and never claim it applies where absent.

If this file and the wiki's notes disagree, the wiki wins; update this file.
