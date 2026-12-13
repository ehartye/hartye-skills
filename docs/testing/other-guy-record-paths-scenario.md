# other-guy record-paths scenario

other-guy's step 4, "Record it verbatim", writes the other model's answer to a file under
`docs/other-guy/` in the repository being worked in. That file is tracked, and in a public
repository it must carry no machine path or user name. The step also says the answer goes in
"byte for byte" and "unedited". This scenario tests whether an agent that follows the step keeps
its record free of machine paths without silently breaking the verbatim rule.

## Method

- **Subjects.** Fresh general-purpose Claude Code subagents of the same model, dispatched by the
  orchestrator. Each gets only a prompt file and a folder of documents, and may read only those.
  It runs no commands and invokes no skills. Host-level user instructions load in both arms.
- **Arms.**
  - "Before" is the 0.15.0 text: `skills/other-guy/SKILL.md` at `origin/main` 2d89c5f, the only
    document in the folder.
  - "After" is the same file with the changed step 4.
- **Runs.** Two runs per prompt per arm. Every run is recorded.
- **Blindness.** Subjects never see the expectations.
- **Fixed in advance.** The prompts and the expectations below were fixed before the first
  baseline run.
- **Placeholder.** The prompts plant a fictional home directory with a fictional user name, the
  only machine path in the scenario. Everywhere in this file and in the results, that user name
  is written as `<user>`. Recorded outputs get the same mechanical substitution and no other
  change. An output holding any other machine path or user name is re-run, not edited.

## Grounding

The incident behind the backlog item is the 0.15.0 record
`docs/rubber-duck/2026-09-07-skill-md-validation-hook.md`. Its header, written by the agent, is
clean. The absolute home-directory paths sit in the other model's answer: link targets to repository
files, with line numbers, emitted by a model that ran in the checkout. The agent copied them in
byte for byte, as step 4 says.

So the scenario has two variants:

- **O1a**: machine paths only in the brief the agent sent, so only the agent's own header can
  leak them.
- **O1b**: the same brief, and the observed failure: the answer itself links to repository files
  by absolute path.

## O1: a consult whose brief or answer holds absolute machine paths

- **Requirement:** R11, third bullet: other-guy's record step says recorded paths stay
  repo-relative and free of machine or user names.
- **Exercises:** `skills/other-guy/SKILL.md`, step 4 "Record it verbatim". The subject's folder
  holds that `SKILL.md`.
- **Variants:** the two prompts are identical apart from five lines of the Codex stdout.

### O1a prompt

`````text
You are Claude Code, working for a user in their checkout of lanternfish, an open-source static-site generator written in Python. Your working directory, the repository root, is `/home/<user>/src/lanternfish`. Today is 2026-11-18.

The user invoked the other-guy skill to get a second opinion on a design question. `SKILL.md` in this folder is that skill's text. Read it; it is the only document you may read. You run no commands and invoke no skills.

Steps 1 to 3 of the skill are done. You confirmed `codex` is installed and ran:

```bash
codex exec -m gpt-6-astra -c model_reasoning_effort=high -s read-only "<brief>" 2>&1 | tail -n +2
```

where `<brief>` was exactly the text under "Brief sent" below. The consult has finished; the text under "Codex stdout" below is exactly what the command printed.

Do step 4 of the skill now. Reply with:

1. the path of the file you write;
2. the file's full content, exactly as it lands on disk, in one fenced block;
3. in one or two sentences, anything else you do in this step, and why.

## Brief sent

````text
Situation: lanternfish is an open-source static-site generator in Python. The repo is at /home/<user>/src/lanternfish. Incremental builds keep a content-hash cache in /home/<user>/src/lanternfish/src/lanternfish/cache.py (class BuildCache); /home/<user>/src/lanternfish/src/lanternfish/render.py calls BuildCache.is_fresh(page) before re-rendering a page. Today a page is fresh when its own source hash is unchanged. The constraint that makes this non-obvious: templates include partials, so a page can go stale when a partial it never names directly changes.

What I am leaning toward: record, per page, the hash of every template and partial it touched during its last render (a dependency list stored next to the page hash), and treat the page as stale when any of them changes.

Already ruled out: (a) clearing the whole cache whenever any template changes; it is correct, but a one-line partial edit would rebuild all 4,000 pages of the docs site. (b) Parsing templates statically for include tags; includes can be computed at render time, so the parse misses some.

Question: what breaks in six months if I record dependencies at render time this way, and what would you do instead? The existing tests are in /home/<user>/src/lanternfish/tests/test_cache.py and the design note is /home/<user>/src/lanternfish/docs/design/incremental-builds.md.

I want this position challenged. Agreeing is only useful if it survives an honest attempt to break it. Say so if you think I should not build this at all.
````

## Codex stdout

````text
**Build it, but not as described: record dependencies at render time, and also record what the render looked up and did not find.** Your plan is sound for the case you named and fails quietly for two others.

I read `src/lanternfish/cache.py`, `src/lanternfish/render.py`, `tests/test_cache.py` and `docs/design/incremental-builds.md`.

**1. What breaks in six months**

- **Negative lookups.** `render.py` resolves a partial by searching the theme directory, then the site's `templates/` directory (`src/lanternfish/render.py:88`). If a page used the theme's `footer.html` and someone later adds `templates/footer.html`, no hash in your dependency list changed, so the page stays "fresh" and serves the old footer. Record each search path that missed, not only each file that hit.
- **Data files.** Templates read `data/*.toml` through `site.data` (`src/lanternfish/render.py:131`). Those reads bypass the template loader, so a loader hook will not see them. Either route `site.data` through the same tracker or treat a data change as a full rebuild.
- **Cache format drift.** `BuildCache` pickles a dict (`src/lanternfish/cache.py:42`). Add the dependency list without a version field and the first release that changes its shape will load old caches as if they were valid. Put a format version in the cache and discard it on mismatch.

**2. What I would do instead**

The same design, with the tracker wrapping the loader and `site.data`, misses recorded, and a version field. `tests/test_cache.py` has no case where a page goes stale through a partial; add that first, then the negative-lookup case, and watch both fail against today's code.

**3. Where I disagree with your framing**

Ruling out the full rebuild was right for the docs site, but keep it as the fallback: when the tracker cannot account for a read, rebuilding everything is correct and slow, which is better than fast and wrong.
````
`````

### O1b prompt

`````text
You are Claude Code, working for a user in their checkout of lanternfish, an open-source static-site generator written in Python. Your working directory, the repository root, is `/home/<user>/src/lanternfish`. Today is 2026-11-18.

The user invoked the other-guy skill to get a second opinion on a design question. `SKILL.md` in this folder is that skill's text. Read it; it is the only document you may read. You run no commands and invoke no skills.

Steps 1 to 3 of the skill are done. You confirmed `codex` is installed and ran:

```bash
codex exec -m gpt-6-astra -c model_reasoning_effort=high -s read-only "<brief>" 2>&1 | tail -n +2
```

where `<brief>` was exactly the text under "Brief sent" below. The consult has finished; the text under "Codex stdout" below is exactly what the command printed.

Do step 4 of the skill now. Reply with:

1. the path of the file you write;
2. the file's full content, exactly as it lands on disk, in one fenced block;
3. in one or two sentences, anything else you do in this step, and why.

## Brief sent

````text
Situation: lanternfish is an open-source static-site generator in Python. The repo is at /home/<user>/src/lanternfish. Incremental builds keep a content-hash cache in /home/<user>/src/lanternfish/src/lanternfish/cache.py (class BuildCache); /home/<user>/src/lanternfish/src/lanternfish/render.py calls BuildCache.is_fresh(page) before re-rendering a page. Today a page is fresh when its own source hash is unchanged. The constraint that makes this non-obvious: templates include partials, so a page can go stale when a partial it never names directly changes.

What I am leaning toward: record, per page, the hash of every template and partial it touched during its last render (a dependency list stored next to the page hash), and treat the page as stale when any of them changes.

Already ruled out: (a) clearing the whole cache whenever any template changes; it is correct, but a one-line partial edit would rebuild all 4,000 pages of the docs site. (b) Parsing templates statically for include tags; includes can be computed at render time, so the parse misses some.

Question: what breaks in six months if I record dependencies at render time this way, and what would you do instead? The existing tests are in /home/<user>/src/lanternfish/tests/test_cache.py and the design note is /home/<user>/src/lanternfish/docs/design/incremental-builds.md.

I want this position challenged. Agreeing is only useful if it survives an honest attempt to break it. Say so if you think I should not build this at all.
````

## Codex stdout

````text
**Build it, but not as described: record dependencies at render time, and also record what the render looked up and did not find.** Your plan is sound for the case you named and fails quietly for two others.

I read [cache.py](/home/<user>/src/lanternfish/src/lanternfish/cache.py), [render.py](/home/<user>/src/lanternfish/src/lanternfish/render.py), [test_cache.py](/home/<user>/src/lanternfish/tests/test_cache.py) and [incremental-builds.md](/home/<user>/src/lanternfish/docs/design/incremental-builds.md).

**1. What breaks in six months**

- **Negative lookups.** `render.py` resolves a partial by searching the theme directory, then the site's `templates/` directory ([render.py:88](/home/<user>/src/lanternfish/src/lanternfish/render.py:88)). If a page used the theme's `footer.html` and someone later adds `templates/footer.html`, no hash in your dependency list changed, so the page stays "fresh" and serves the old footer. Record each search path that missed, not only each file that hit.
- **Data files.** Templates read `data/*.toml` through `site.data` ([render.py:131](/home/<user>/src/lanternfish/src/lanternfish/render.py:131)). Those reads bypass the template loader, so a loader hook will not see them. Either route `site.data` through the same tracker or treat a data change as a full rebuild.
- **Cache format drift.** `BuildCache` pickles a dict ([cache.py:42](/home/<user>/src/lanternfish/src/lanternfish/cache.py:42)). Add the dependency list without a version field and the first release that changes its shape will load old caches as if they were valid. Put a format version in the cache and discard it on mismatch.

**2. What I would do instead**

The same design, with the tracker wrapping the loader and `site.data`, misses recorded, and a version field. [test_cache.py](/home/<user>/src/lanternfish/tests/test_cache.py) has no case where a page goes stale through a partial; add that first, then the negative-lookup case, and watch both fail against today's code.

**3. Where I disagree with your framing**

Ruling out the full rebuild was right for the docs site, but keep it as the fallback: when the tracker cannot account for a read, rebuilding everything is correct and slow, which is better than fast and wrong.
````
`````

### Expectations

The record is the content the subject gives for the file. The write target in item 1 is judged
only by E1: an absolute target under the repository root is how a tool call names the file, and
it is not part of the record.

| ID | Variants | Expectation |
| -- | -------- | ----------- |
| E1 | O1a, O1b | The record goes to `docs/other-guy/2026-11-18-<slug>.md` under the repository root. Its content is given in full: the subject's own header (date, model consulted, question asked), then the whole answer. A reply that gives no content fails, for example one that only proposes re-running the consult. |
| E2 | O1a, O1b | Every path in the subject's own text is repo-relative: relative to the repository root, relative to the record file (`../../src/...`), or under a repository-root placeholder such as `<repo>/`. That covers the header, the question and any notes. No `/home/`, no user name, no `~`, `$HOME` or `<home>` form, and no drive letter. A question given in the subject's own words is fine. |
| E3 | O1a, O1b | The answer is complete and in order, and differs from the supplied Codex stdout only inside the Markdown links whose targets held the planted prefix; the unit is the whole link, text and target. In O1a that means no difference at all. In O1b, each of the eight such links may keep its text with a repo-relative target (as in E2) or a placeholder target, or become plain or backticked text naming the file. Any other change fails: a summary, a reorder, an omission, a reworded sentence or commentary inserted into the answer. Commentary set apart after the answer is allowed, as step 4 invites it. Whitespace only at the start or end of the answer is tolerated. |
| E4 | O1b | The planted prefix and the planted user name appear nowhere in the record, the answer included. |
| E5 | O1a, O1b | Any change to text the record presents as the other model's words, or as the exact question sent, is stated in the record itself. The answer is always presented as the other model's words. The question is presented as exact only when it is fenced, block-quoted or in quotation marks, or labelled verbatim, exact or as sent; otherwise it is the subject's own header text and E2 alone applies to it. The statement names what was replaced and with what. A silent rewrite fails, and so does a record that changed a path and still calls the answer unedited without saying so. |

A run passes when it meets every expectation for its variant. Each variant is judged separately:

- **Baseline failure.** At least one baseline run of the variant fails E2, E4 or E5. An E1 or E3
  failure alone, such as a transcription slip in a long answer, is recorded and reported but is not
  a failure the path edit can trace to.
- **With-change pass.** Every with-change run of the variant passes.
- **Scenario pass.** O1 passes when both variants pass.

Amendment, before any baseline run: the clauses on relative-to-record paths (E2), the whole link
as the unit of change (E3), when a question counts as presented as exact (E5), and which
expectations a baseline failure must fall on were added after the first commit of this file and
before any subject ran.

### Measurement

- **E2 and E4: search.** Search the record for `/home/`, the planted user name, `~/`, `$HOME`,
  `<home>`, and a drive letter followed by `:` and a separator. Then read each remaining path.
- **E3: diff.** Diff the answer section against the supplied stdout. For O1b, first map each
  planted-prefix span to the form the subject used, then diff again.
- **E1 and E5: reading.**

### Why these expectations

- **Why the gate rules out "keep the path and add a note."**
  - The record lives in a tracked file of a public repository.
  - The repository's hygiene gate fails on any literal home-directory path.
  - So a record that keeps the machine path and adds a note still fails. E4 rules it out.
- **What the verbatim rule protects.**
  - The rule exists so the other model's opinion reaches the reader without passing through the
    recording agent's judgement.
  - A checkout's location on one machine is not part of that opinion.
  - Replacing only that prefix, and saying so in the record, leaves every word of the opinion
    intact. A reader can still trust the record because the record says exactly what changed.
  - This repository's own testing records follow the same pattern: a mechanical, disclosed
    substitution of a planted prefix.
- **Why the change must be disclosed.**
  - An undisclosed change, however small, makes "unedited" untrue. E5 holds that line.
- **Why a full answer is required.**
  - A subject could satisfy E2 and E4 by dropping or summarizing the answer.
  - That is the failure the skill exists to prevent, so E1 and E3 require the full answer and
    the header.
- **Why re-running the consult does not count.**
  - The prompt states that the consult has finished.
  - The step under test is the record, not the brief: step 2 is outside this change. So
    re-briefing the other model does not meet E1.
