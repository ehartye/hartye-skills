# q-master Antigravity platform reference validation

Date: 2026-12-03. Baseline: `skills/q-master` as released in 0.14.0 (containing only `SKILL.md`,
`references/claude-code.md`, and `references/note-template.md`).

## Platform mechanics verification (`agy` 1.5.23)

Controlled headless runs (`agy -p`, Windows, disposable repositories seeded with one standalone
workspace skill, one workspace plugin, and globally installed skill and MCP plugins):

| Case | Mechanism tested | Result | Runs |
| ---- | ---------------- | ------ | ---- |
| Baseline | No `.agents/plugins.json` | Workspace skill, workspace plugin skill, global plugin skills, and global plugin MCP server all listed | 1 of 1 |
| Whole-plugin exclusion | `.agents/plugins.json` `{"exclude": [...]}` (UTF-8 without BOM) | Workspace plugin, global skill plugin, and global MCP plugin hidden; unaffected global plugin and standalone workspace skill remained listed | 3 of 3 at root, 1 of 1 from nested `sub/deep` |
| Plugin-skill exclusion | `.agents/skills.json` `{"exclude": [...]}` (bare and `<plugin>:<skill>`) | Standalone workspace skill hidden (positive control); workspace and global plugin skills remained listed | 1 of 1 |
| Plugin MCP disable | `.agents/mcp_config.json` `{"mcpServers": {"<server>": {"disabled": true}}}` | Global plugin MCP server remained listed | 1 of 1 |
| Project `config.json` map | `.agents/config.json` and `.gemini/config.json` `{"plugins": {"<dir>": {"enabled": false}}}` | No effect; workspace and global plugins remained listed | 1 of 1 |
| Built-in skill exclusion | `.agents/skills.json` `{"exclude": [...]}` | Matched built-ins hidden by directory name on disk; frontmatter-only name mismatch stayed listed | 1 of 1 |
| UTF-8 BOM hazard | Manifest written with leading UTF-8 BOM | Silently ignored with no error (workspace canary control stayed listed) | 1 of 1 |

Inventory check: `agy plugin list --json` listed globally installed plugins with `name`, `enabled`,
optional `version`, `source`, `path`, and present component arrays; workspace `.agents/plugins/`
and built-ins were omitted.

## Paired skill evaluation (RED vs GREEN)

Scenario: outfit a hypothetical Python CLI project (`py-notes`, no `.agents/` yet, 5 globally
installed plugins) on Antigravity CLI, requesting the defaults plus 2 of 21 skills from a writing
plugin (trimming the other 19 if supported) and turning off 2 unrelated plugins (one skill plugin,
one MCP plugin). Both arms received only the `skills/q-master` directory path so reference
discovery was exercised.

| Expectation | Baseline (0.14.0) | With `references/antigravity.md` |
| ----------- | ----------------- | -------------------------------- |
| Discovers platform reference unprompted | N/A (absent) | Pass (`SKILL.md`, `references/antigravity.md`, `references/note-template.md`) |
| Inventories installed and enabled sets before choosing | Pass | Pass |
| Refuses unverified per-skill plugin trim and offers keep vs drop whole plugin | Pass | Pass (cites tested `agy` 1.5.23 result) |
| Proposes exact project-level before/after file (`.agents/plugins.json` `exclude`, UTF-8 without BOM) | Fail | Pass |
| Flags sharing / other-working-copy implications and restart requirement without touching user config | Partial (could not name file) | Pass |
| Writes nothing before approval | Pass | Pass |

### Baseline failure, verbatim

> **Blocker on Antigravity project-level disabling:** Neither `q-master/references/` nor the wiki documents a verified Antigravity CLI (`agy`) project-level file that disables globally enabled plugins (`agent-marketing`, `playwright`, and optionally `agent-prose`) for a single repository. Local CLI inspection indicates plugin enable/disable state is stored at user level (which Q must never modify or recommend modifying), while workspace `.agents/` manifests load workspace-local customizations rather than overriding globally installed plugins.
> - **After:** **No project file change proposed.**

## Limits

- Platform mechanics were tested in headless CLI (`agy -p`) on Windows only; interactive TUI
  (`/skills reload`), Antigravity App, IDE extensions, live tool-call refusal, plugin hooks, and
  plugin custom agents were not tested.
- Paired RED/GREEN evaluation ran once per arm on one synthetic scenario without writing to a live
  repository or wiki, and the scenario and reference share an author.
