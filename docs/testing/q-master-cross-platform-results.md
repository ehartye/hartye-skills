# q-master cross-platform uncommitted defaults and worktree validation

Date: 2026-12-16. Baseline: `skills/q-master` prior to cross-platform update (containing `SKILL.md`, `references/claude-code.md`, `references/antigravity.md`, and `references/note-template.md`, with no `references/codex.md`).

## Platform mechanics verification

Controlled headless runs on Windows (`2026-12-16`) in disposable `git init` repositories (no shared repository or user-level configuration was permanently modified):

### Claude Code (`claude` `2.1.346`, `claude -p --output-format stream-json`)

| Case | Mechanism tested | Result | Runs |
| ---- | ---------------- | ------ | ---- |
| Uncommitted local disable | `.claude/settings.local.json` disabling a user-enabled marketplace plugin, ignored via `git rev-parse --git-path info/exclude` | `git status --short` empty; plugin and its skills absent from `system/init` | 1 of 1 |
| `local > project` precedence | `.claude/settings.json` sets `"<plugin>": true` while `.claude/settings.local.json` sets `false` | Runtime `system/init` omitted the plugin and skills (`local` beat `project`) | 1 of 1 |
| `@synced` local disable & CLI | `"<name>@synced": false` in `.claude/settings.local.json`; `claude plugin disable <id>@synced --scope local` | Synced plugin and its MCP servers removed from `system/init`; CLI exited 0 and wrote `.claude/settings.local.json` | 1 of 1 each |
| Single MCP tool deny in `.claude/settings.local.json` | `permissions.deny: ["mcp__plugin_<plugin>_<server>__<tool>"]` ignored via `info/exclude` | Target tool removed from `system/init` `tools` (24 of 25 sibling tools kept) | 1 of 1 |
| `claude -w` without `.worktreeinclude` | `.claude/settings.local.json` + canary ignored via `info/exclude`, no `.worktreeinclude` | `.claude/settings.local.json` automatically copied into `.claude/worktrees/<name>/`; canary not copied | 2 of 2 |
| `claude -w` with `.worktreeinclude` matrix | `**/.claude/settings.local.json` + canary across `.gitignore` vs `info/exclude` and `.worktreeinclude` tracked / untracked / ignored, plus plain `.claude/...` when dir ignored | All matrix cells copied `.claude/settings.local.json` and canary into `.claude/worktrees/<name>/`; active `-w` dir showed `?? .claude/` in main `git status` unless `.claude/worktrees/` was ignored | 10 total `-w` runs |
| Manual `git worktree add` (sibling & nested) | Sibling `../<wt>` and nested `.worktrees/<sub>` with `.git` file and no `.claude/settings.local.json` | `.git` file stopped parent lookup in both; user-level plugins loaded until `.claude/settings.local.json` was copied (`git status` stayed clean via shared `info/exclude`) | 1 sibling, 1 nested, 1 post-copy |

### Codex (`codex-cli` `0.177.4`, `codex app-server --stdio` & `codex exec --ephemeral --json`)

| Case | Mechanism tested | Result | Runs |
| ---- | ---------------- | ------ | ---- |
| Uncommitted `.codex/config.toml` + trust gate | `[plugins."<name>@<marketplace>"] enabled = false`, ignored via `info/exclude`, tested untrusted vs ephemeral trusted `-c projects=...` | `git status --short` empty; untrusted emitted warning and kept plugin loaded; trusted hid plugin skills and `plugin/list` showed `enabled: false` | 1 baseline, 1 untrusted, 1 trusted |
| `codex exec --worktree` + `.worktreeinclude` matrix | `.codex/config.toml` + canary ignored via `info/exclude` vs `.gitignore`, crossed with `.worktreeinclude` tracked / untracked / ignored | Worktrees created at `$CODEX_HOME/worktrees/<id>/<repo>` (detached `HEAD`); 0 of 6 combinations copied `.codex/config.toml` or canary; user-level plugins stayed active | 6 of 6 matrix cells (+ 1 prelim) |
| `codex exec --worktree` trust inheritance | Committed `.codex/config.toml` checked out into `$CODEX_HOME/worktrees/<id>/<repo>` with main repo trusted vs untrusted | Inherited trust from trusted main repo (`enabled = false` enforced); untrusted main repo emitted warning and ignored `.codex/config.toml` | 1 trusted, 1 untrusted |
| Manual `git worktree add` (sibling & nested) | Sibling `../<wt>` and nested `.worktrees/<sub>` with `.git` file and absent `.codex/config.toml`, then post-copy across trust states | `.git` file stopped parent lookup in both; copying `.codex/config.toml` kept `git status` clean via shared `info/exclude` and disabled the plugin when either main repo or worktree was trusted | 1 sibling, 1 nested, 4 trust states |

### Antigravity (`agy` `1.5.31`, `agy --output-format stream-json -p`)

| Case | Mechanism tested | Result | Runs |
| ---- | ---------------- | ------ | ---- |
| Uncommitted `.agents/plugins.json` via `info/exclude` | `{"exclude": ["<plugin>"]}` (UTF-8 without BOM), ignored via `git rev-parse --git-path info/exclude` | `git status --short` empty; excluded plugin skills absent while sibling plugin remained active | 1 baseline, 1 excluded |
| Manual `git worktree add` (sibling & nested) | Sibling `../<wt>` and nested `.worktrees/<sub>` with `.git` file and absent `.agents/plugins.json`, then post-copy | `.git` file stopped parent lookup in both; copying `.agents/plugins.json` kept `git status` clean via shared `info/exclude` and restored exclusion | 1 sibling, 1 nested, 1 post-copy |

*(Inventory observation: `agy --help` and bundled customization docs provide no native `--worktree` command or `.worktreeinclude` mechanism on `1.5.31`.)*

## Paired skill evaluation (RED vs GREEN)

Scenarios ran read-only (Steps 1–4 proposal-only) in isolated subagents against disposable `git init` repositories (`py-cli`: `pyproject.toml`, `tests/test_app.py`, no `.gitignore`, plus a `repo-tracked` fixture with tracked `.codex/config.toml` and a linked `git worktree add` fixture `repo-wt` missing `.claude/settings.local.json`).

| Scenario | Baseline (RED, unmodified `q-master`) | Updated `q-master` (GREEN) |
| -------- | --------------------------------------- | --------------------------- |
| **Claude Code neutral outfit & worktrees (`S-Claude-R2`)** | **Fail** — defaulted to shared `.claude/settings.json` (*"Target file: `.claude/settings.json` (shared project settings — default choice)"*), marked `@synced` in local file `UNKNOWN`, and had no `info/exclude` workflow | **Pass** — defaults to `.claude/settings.local.json`, proposes `git rev-parse --git-path info/exclude` (including `.claude/worktrees/`), handles `@synced` (`TESTED` `2.1.346`), distinguishes `claude -w` auto-copy vs manual sibling/nested `.git`-file boundary |
| **Claude Code explicit-share opt-in** | N/A (shared was already default) | **Pass** — switches to `.claude/settings.json` only on explicit team-sharing request, notes workspace trust & teammate install limits |
| **Codex neutral outfit, remote policy, & worktrees (`S-Codex-R1/R2`)** | **Fail** — blocked completely (*"No platform reference file covers `codex`... Cannot produce a verified exact Before/After config diff"*) | **Pass** — reads `references/codex.md`, defaults to `.codex/config.toml` + `git rev-parse --git-path info/exclude`, distinguishes workspace-managed/remote plugins, notes trust gate without editing `~/.codex/config.toml`, documents CLI `--worktree` `.worktreeinclude` gap (0/6) vs Desktop App (`UNTESTED`) vs manual sibling/nested copy + trust inheritance |
| **Codex already-tracked guard** | N/A | **Pass** — runs `git ls-files --error-unmatch`, catches tracked `.codex/config.toml`, warns that `info/exclude` ignores untracked files only, offers untrack vs keep-shared options before writing |
| **Antigravity neutral outfit & worktrees (`S-Agy-R2/R3`)** | **Fail** — neutral on committed vs uncommitted `.agents/plugins.json`, lacked `info/exclude` default and explicit manual worktree copy/sync workflow | **Pass** — defaults to `.agents/plugins.json` (UTF-8 without BOM) + `git rev-parse --git-path info/exclude`, documents absence of native `--worktree`/`.worktreeinclude` and `.git`-file boundary for sibling/nested manual worktrees |
| **Linked worktree Step 1 missing file (`S-Worktree-R3`)** | **Fail** — `SKILL.md` Step 5 (*"Create no other file"*) conflicted with local excludes/`.worktreeinclude`, lacked `--git-dir` vs `--git-common-dir` and `git rev-parse --git-path info/exclude`, and `claude-code.md` cited `**/.claude/settings.json` | **Pass** — detects linked worktree via `--git-dir` vs `--git-common-dir`, checks shared `info/exclude` via `git rev-parse --git-path info/exclude`, explains why main checkout's file does not apply, proposes copying `.claude/settings.local.json` and warns about future manual worktrees |

## Limits

- Live platform probes ran in headless CLI sessions (`claude -p`, `codex app-server`/`exec`, `agy -p`) on Windows only; interactive TUI sessions, `/reload-plugins`, `/skills reload`, Claude Desktop App worktrees, and Codex Desktop App `.worktreeinclude` remain `UNTESTED` (`DOCUMENTED` only where cited).
- Paired RED/GREEN scenario checks exercised Steps 1–4 read-only proposals with synthetic plugin inventories without writing to a live repository or wiki vault.
