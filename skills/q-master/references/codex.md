# Codex mechanics for Q

As of Codex CLI `0.177.4`, `2026-12-16`. Flags: `DOCUMENTED` (the platform's documentation says it),
`TESTED` (a controlled run, limits stated beside it), `OBSERVED` (seen once, not a controlled test),
`UNTESTED` (documented or plausible, not run), `UNKNOWN` (no source). Sources: the platform's
documentation and the wiki's notes on project-level enablement (search the wiki for them). Never
state an `UNTESTED` or `UNKNOWN` fact as settled; say which it is.

## 1. Inventory

- **Windows PowerShell shim note (`OBSERVED` `2026-12-16`, `0.177.4`):** In Windows PowerShell with a
  restricted script execution policy, invoking bare `codex` fails on `codex.ps1`; invoke
  `cmd /c codex ...` or `codex.exe` directly.
- **Installed plugin inventory:** `codex plugin list --json` returns `{"installed": [...],
  "available": [...]}` (`DOCUMENTED`; `OBSERVED` `2026-12-16`, `0.177.4`). `available` is empty
  unless `--available` is passed. If remote catalog lookup hangs or times out (`OBSERVED`
  `2026-11-19`), use `codex plugin list --marketplace <name> --json` to read local marketplaces
  (`OBSERVED` `2026-12-16`, `0.177.4`).
- Each `installed[]` entry provides identity (`pluginId`, `name`, `marketplaceName`, `version`),
  state (`installed`, `enabled`), origin (`source`, `marketplaceSource`), and policy
  (`installPolicy`, `authPolicy`). `DOCUMENTED`.
- **Cache vs installation & missing counts:** Marketplace refreshes can still install or update files
  for a disabled plugin, so stale cache directories are **not** installations (`DOCUMENTED`). Consult
  `codex plugin marketplace list` or cached package manifests only to supply missing skill/MCP
  counts for entries already present in `installed[]`; report unknown counts explicitly instead of
  guessing.
- **Scope boundary:** Do not pass `--available` or raise uninstalled plugins unless the user
  explicitly asks what else exists (`DOCUMENTED` separate arrays).

## 2. Where the project setting lives & uncommitted default

- **File:** `<repo>/.codex/config.toml` (`DOCUMENTED`). Codex walks from the project root (`.git`
  boundary by default, or `project_root_markers`) down to the current working directory and loads
  every `.codex/config.toml` it finds; closest wins (`DOCUMENTED`). **There is NO
  `.codex/config.local.toml` variant (`DOCUMENTED`).**
- **Uncommitted default:** Keep `.codex/config.toml` uncommitted by adding `.codex/config.toml` to
  the local git exclude file resolved via `git rev-parse --git-path info/exclude` (never hardcode
  `.git/info/exclude`, because `.git` is a file in linked worktrees), unless `.gitignore` already
  ignores `.codex/config.toml` or `.codex/`. In non-git directories, skip git ignore steps and
  manage `.codex/config.toml` directly. Commit/share `.codex/config.toml` **only** on explicit user
  request. (`TESTED` `2026-12-16`, `0.177.4`: `git status --short` clean and disabled plugin hidden
  when trusted).
- **Tracked-file guard (in git repositories):** Before writing or adding an ignore rule, run
  `git ls-files --error-unmatch .codex/config.toml`. If tracked (exits `0`), warn explicitly that
  local exclude rules do not ignore tracked files and editing `.codex/config.toml` will dirty
  `git status` unless untracked (`git rm --cached`) or intentionally kept shared; ask the user
  before writing.
- **Entry:** `[plugins."<name>@<marketplace>"]` with `enabled = true | false` (`DOCUMENTED`;
  `TESTED` `2026-12-16`, `0.177.4`).
- **Precedence:** CLI flags / `--config` overrides > project `.codex/config.toml` (project root to
  CWD, closest wins; **trusted projects only**) > profile `~/.codex/<profile>.config.toml` > user
  `~/.codex/config.toml` > cloud-managed defaults > system config > built-in defaults (`DOCUMENTED`).
- **Trust gate (`DOCUMENTED`; `TESTED` `2026-12-16`, `0.177.4`):** Codex loads `.codex/` layers
  (`.codex/config.toml`, project hooks, project rules) **only when the project path is trusted**
  (`[projects.'<path>'].trust_level = "trusted"` in `~/.codex/config.toml`). If the project is
  untrusted, Codex silently ignores `.codex/config.toml` (printing a warning in `app-server` /
  `exec` stderr) and keeps user-level plugins active (`TESTED` `0.177.4`: trusting a parent home
  folder does not automatically trust subdirectories inside it). Never edit `~/.codex/config.toml`
  yourself; instruct the user to trust the project/worktree via Codex's onboarding or `/permissions`
  prompt when required.
- **Forbidden project keys (`DOCUMENTED`):** Codex ignores and prints a startup warning for these
  keys in `.codex/config.toml`: `openai_base_url`, `chatgpt_base_url`, `apps_mcp_product_sku`,
  `model_provider`, `model_providers`, `notify`, `profile`, `profiles`,
  `experimental_realtime_ws_base_url`, and `otel`.
- **Merge & encoding:** Write valid UTF-8 without BOM. Merge into existing TOML, preserve unrelated
  tables, standalone MCP entries, and keys, and never overwrite the file wholesale.

## 3. Plugin ids & classification

- **Ordinary local-marketplace plugins (`<name>@<marketplace>`):** Controlled in a trusted project's
  `.codex/config.toml` via `[plugins."<name>@<marketplace>"]` `enabled = true | false` (`DOCUMENTED`;
  `TESTED` `2026-12-16`, `0.177.4`). Repository-local development marketplaces
  (`$REPO_ROOT/.agents/plugins/marketplace.json`) use the same table (`DOCUMENTED`; `OBSERVED`
  `2026-12-03`, `0.169.0-alpha.11.1`).
- **Workspace-managed / Admin > Plugins / remote curated plugins:** Plugins imported or governed by
  workspace policy (such as remote curated catalogs) keep workspace-managed state; local project
  `[plugins."..."]` switches do **not** override workspace-managed policy (`DOCUMENTED`; `OBSERVED`
  `2026-12-03`, `0.169.0-alpha.11.1` where `plugin/list` kept a remote plugin `enabled: true`
  despite project config). Explain this limitation instead of claiming a local switch disables them.
- **Bundled / shared runtimes:** If a bundled or shared runtime has unverified dependency effects on
  other tools or plugins, preserve its current state and explain that limitation rather than blindly
  disabling it.

## 4. By unit

`TESTED` limits: `codex-cli 0.177.4` (`2026-12-16`, Windows `codex app-server --stdio` RPC
`skills/list` & `plugin/list`, and `codex exec --ephemeral --json` using ephemeral `-c
'projects={...}'` trust isolation: 1 baseline + 1 untrusted + 1 trusted run for local-marketplace
whole-plugin disable via `.codex/config.toml` ignored in `info/exclude`; plus 7 `codex exec
--worktree` runs and 1 sibling + 1 nested + 4 trust-state manual worktree runs). Interactive Codex
TUI, Codex Desktop App `.worktreeinclude`, `[[skills.config]]`, and project-scoped MCP
server/tool filtering inside plugins remain `UNTESTED`/`UNKNOWN`.

| Unit | Project-level mechanism | Listing | Callable | Flag |
| ---- | ----------------------- | ------- | -------- | ---- |
| Whole local-marketplace plugin | `[plugins."<name>@<marketplace>"]` `enabled = false` in trusted `.codex/config.toml` | Gone (skills removed from `skills/list` and model catalog) | No | `DOCUMENTED`; `TESTED` (`0.177.4`, `2026-12-16`, 1/1 trusted `app-server` + `exec` when ignored via `info/exclude`; ignored when untrusted) |
| Workspace-managed / remote plugin | Local `[plugins."..."]` does not change workspace-managed state | Unchanged | Unchanged | `DOCUMENTED` separate managed policy; `OBSERVED` (`0.169.0-alpha.11.1`, `2026-12-03`) |
| One plugin skill | `[[skills.config]]` (`path = "..."`, `enabled = false`) | `UNKNOWN` | `UNKNOWN` | `DOCUMENTED` for `~/.codex/config.toml` (user scope) only; reach in `.codex/config.toml` and for plugin skills `UNTESTED`/`UNKNOWN` (not a verified trim) |
| One plugin skill (author-side) | `allow_implicit_invocation: false` in `agents/openai.yaml` | `UNKNOWN` | Explicit `$skill` stays callable | `DOCUMENTED` author-side metadata (not a project config switch) |
| A plugin's MCP server or its tools | `[plugins.<plugin>.mcp_servers.<server>]` `enabled = false`, `enabled_tools`, `disabled_tools` | `UNKNOWN` (whether filtered definitions consume context tokens is `UNKNOWN`) | `UNKNOWN` at project scope | `DOCUMENTED` under user config (`~/.codex/config.toml`); reach in project `.codex/config.toml` `UNTESTED` |
| Project-defined MCP server or its tools | `[mcp_servers.<id>]` `enabled = false`, `enabled_tools`, `disabled_tools` in trusted `.codex/config.toml` | `UNTESTED` | `UNTESTED` | `DOCUMENTED` for trusted `.codex/config.toml`; `UNTESTED` |
| A plugin's hooks or subagents | Project `.codex/` hooks require trust; per-item disable inside a plugin | `UNKNOWN` | `UNKNOWN` | `UNKNOWN` |

- Whole local-marketplace plugin is the verified Codex selection unit (`TESTED`). Treat individual
  plugin-skill hiding as `UNTESTED`/`UNKNOWN`, and treat `[plugins.<plugin>.mcp_servers.<server>]`
  in `.codex/config.toml` as `UNTESTED` at project scope unless verified in a fresh session.

## 5. How a change takes effect

- Applies in sessions working inside the trusted project directory (`.codex/config.toml` walked
  from project root to CWD; closest wins). `DOCUMENTED`.
- Restart Codex / start a fresh session for `.codex/config.toml` changes to take effect (no
  in-session plugin reload command is documented; `DOCUMENTED` restart required for `config.toml`
  plugin/skill settings).
- Never verify inside the current session; compare CLI `codex plugin list --json` and a fresh
  session's exposed skill/tool catalogs at the next audit (`DOCUMENTED` / `TESTED`).

## 6. When the request cannot be met

- **Untrusted folder:** Codex ignores `.codex/config.toml` until the user trusts the project or
  worktree; instruct the user to trust the directory in Codex without editing `~/.codex/config.toml`
  yourself.
- **Workspace-managed / remote plugin:** Cannot be overridden by local `.codex/config.toml`; explain
  that workspace/admin policy governs it.
- **Trimming one skill inside a plugin:** No verified project-level mechanism hides one plugin skill;
  state what the whole plugin brings (skill/MCP counts and misfire risk) and let the user choose
  keep vs disable whole plugin.
- **Trimming MCP tools inside a plugin:** `[plugins.<plugin>.mcp_servers.<server>]` `enabled_tools`
  and `disabled_tools` are `DOCUMENTED` for user config and `UNTESTED` in project `.codex/config.toml`;
  if proposed, mark them `UNTESTED` and verify in a fresh session.
- **Shared/bundled runtime with unknown dependencies:** Preserve its current state and explain why.

## 7. Other working copies / worktrees

Each separate checkout has its own `.git` boundary; uncommitted or ignored files from the main
checkout are NOT checked out by git into linked worktrees (`DOCUMENTED`, `TESTED` `2026-12-16`,
`0.177.4`).

- **Codex Desktop App managed worktrees (`$CODEX_HOME/worktrees`, `DOCUMENTED`, `UNTESTED`):** The
  ChatGPT/Codex Desktop App creates managed worktrees under `$CODEX_HOME/worktrees` and documents
  `.worktreeinclude` at the repository root (`.gitignore`-style patterns) to copy **gitignored**
  files (such as `.codex/config.toml` or `**/.codex/config.toml`) into app-managed worktrees.
  Desktop App `.worktreeinclude` behavior is `UNTESTED`.
- **CLI `codex exec --worktree` (`TESTED` `2026-12-16`, `0.177.4`, 6/6 matrix runs + 2 trust
  control runs):**
  - Creates a detached-HEAD worktree at `$CODEX_HOME/worktrees/<id>/<repo>` (note: `--worktree`
    cannot be combined with `--ephemeral`).
  - **Honest CLI gap — `.worktreeinclude` is NOT honored (`TESTED` `0.177.4`, 0/6 runs):** Across
    all 6 tested combinations (`.codex/config.toml` ignored via `info/exclude` or `.gitignore`,
    crossed with `.worktreeinclude` tracked, untracked, or ignored via `info/exclude`),
    `codex exec --worktree` copied **zero** ignored files into `$CODEX_HOME/worktrees/<id>/<repo>`,
    leaving user-level plugins enabled (`TESTED`).
- **Manual `git worktree add` — sibling and nested `.worktrees/<sub>` (`DOCUMENTED` & `TESTED`
  `2026-12-16`, `0.177.4`, 1 sibling + 1 nested + 4 trust-state runs):**
  - `.worktreeinclude` explicitly does **not** apply to worktrees created manually from the command
    line (`DOCUMENTED`).
  - **`.git` file stops parent traversal (`TESTED` `0.177.4`):** Both sibling (`../<wt>`) and nested
    (`.worktrees/<sub>`) manual worktrees lack `.codex/config.toml` and stop parent traversal at
    their `.git` file, so the main checkout's `.codex/config.toml` does **not** apply — both load
    user-level plugins instead.
- **Trust inheritance across worktrees (`TESTED` `2026-12-16`, `0.177.4`):**
  - Both `codex exec --worktree` and manual `git worktree add` checkouts **inherit trust when the
    main repository is trusted** in `~/.codex/config.toml` (`TESTED` `0.177.4`: once
    `.codex/config.toml` is present in the worktree, trusting the main repo lets the worktree load
    `.codex/config.toml`; if neither the main repo nor the worktree is trusted, Codex warns and
    ignores `.codex/config.toml`, requiring the user to trust the folder).
- **Step 1 detection & sync workflow:**
  1. Check whether CWD is a linked worktree (`git rev-parse --git-dir` differs from
     `git rev-parse --git-common-dir`, or inspect `git worktree list`).
  2. Compare the project tooling note (and main checkout, if visible) with `.codex/config.toml` in
     this worktree. If `.codex/config.toml` is absent here, state why (uncommitted/ignored files are
     not copied into CLI `--worktree` or manual `git worktree add` checkouts) and never claim the
     main checkout's uncommitted file applies here.
  3. In Step 4/5, propose copying `.codex/config.toml` into any existing linked worktrees (where
     shared `info/exclude` keeps `git status` clean; `TESTED` `0.177.4`). Only if the user uses
     Codex Desktop App, offer creating/updating `.worktreeinclude` (defaulting `.worktreeinclude`
     itself to locally ignored via `git rev-parse --git-path info/exclude` unless the user asks to
     commit it). Warn honestly that **CLI `codex exec --worktree` and manual `git worktree add`
     (sibling or nested) will NOT copy an uncommitted `.codex/config.toml` automatically**, so each
     new CLI or manual worktree needs `.codex/config.toml` copied into it (plus a trusted main repo
     or worktree).

If this file and the wiki's notes disagree, the wiki wins; update this file.
