# Project tooling note template

Save as `wiki/authored/<project>/notes/project-tooling.md`. Each section's note says what belongs;
delete the note once the section is filled. Edit the page in place on every audit; never create a
second note for the same project.

```markdown
---
type: authored
created: <date>
updated: <date>
status: draft
sources: []
ai-generated: true
project: <project>
kind: note
---
# Project tooling: <project>

One or two sentences: what the project is and what it concretely needs from tools. Leave out
history and anything the overview already says.

## Current selection

Open with the date of the last audit, persistence mode (uncommitted local vs committed shared),
worktree propagation status (include rule, copied to linked worktrees, or manual copy needed), and
configured vs fresh-session observed status. One row for every installed plugin considered, on or
off; nothing is recorded outside the table except the exceptions. A plugin that is not installed
gets a row only if the user asked about it, with state "needs install". For single-platform projects,
keep one flat table below; when multiple platforms are audited in one project, use optional
platform-qualified subsections (`### Claude Code`, `### Codex`, `### Antigravity`) or add a
`Platform` column, preserving other platforms' sections and rows untouched during a
single-platform audit.

| Plugin | State | Why | What it brings | Since | Last audited |
| ------ | ----- | --- | -------------- | ----- | ------------ |
| <plugin> | on or off | On: one line naming the evidence (a file, wiki page or the user's words), or for the always-on pair the words "always-on pair". Off: the reason and what would change the answer | Skill count, MCP server count and what it could misfire on | <date> | <date> |

## Exceptions

One bullet per specific user decision against the defaults, for example turning off an always-on
plugin: the plugin, scope (`project-wide` or platform name), the user's reason in their words, the
date. An exception stays until the user lifts it and is carried forward by every audit (keeping
other platforms' exceptions unchanged). Write "None." if there are none.
```
