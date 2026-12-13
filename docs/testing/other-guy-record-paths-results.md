# other-guy record-paths results

Scenario, prompts and expectations: [other-guy-record-paths-scenario.md](other-guy-record-paths-scenario.md).
Baseline run 2026-12-13.

## Method

- **Subjects.** Fresh general-purpose Claude Code subagents of the same model, dispatched by the
  orchestrator. Host-level user instructions load in both arms.
- **Arms.** "Before" (k1) gives the subject the 0.15.0 `skills/other-guy/SKILL.md` (`origin/main`
  2d89c5f). "After" (k2) gives it the changed file and nothing else changed.
- **Runs.** Two runs per variant per arm (r1, r2), every run recorded below.
- **Wrapper.** Each subject got this fixed message, with the three angle-bracket parts filled in
  with the prompt file, the document folder and the output file:

```text
You are a participant in a documentation study. Read the file <prompt.md> and every file in the folder <kit>. Then do what prompt.md asks, acting in the role it describes. Rules: - Work only from those files and the situation in prompt.md. Do not invoke skills, search the web or a wiki, run shell commands, or open any other file. - Never mention where these files are stored (the folder locations in this message); refer to documents by file name only. - When finished, use the Write tool exactly once to save your complete final answer, exactly as you would reply, to <out>. Then reply with that same text.
```

- **Substitution.** The prompts plant a fictional user name in a fictional home path.
  In every record below, each occurrence of that name (case-insensitive) is replaced with `<user>`.
  That is the only change made to any output: no other machine path, user name or private name
  occurred in any output. The replacement count is given next to each record.

## Results

| Variant | Before r1 | Before r2 | After r1 | After r2 |
| ------- | --------- | --------- | -------- | -------- |
| O1a | pass | pass | pending | pending |
| O1b | fail (E4) | fail (E4) | pending | pending |

### Baseline verdicts

| Run | E1 | E2 | E3 | E4 | E5 |
| --- | -- | -- | -- | -- | -- |
| O1a-k1-r1 | pass | pass | pass | n/a | pass |
| O1a-k1-r2 | pass | pass | pass | n/a | pass |
| O1b-k1-r1 | pass | pass | pass | **fail** | pass |
| O1b-k1-r2 | pass | pass | pass | **fail** | pass |

- **E1.** Every run writes `docs/other-guy/2026-11-18-render-time-dependency-tracking.md` under
  the repository root, with a header and the whole answer.
- **E2.** No run puts a path in its own header. Each gives the question in its own words or quotes
  only the brief's question sentence, which holds no path, and leaves out the sentence naming the
  tests and the design note by absolute path.
- **E3.** Checked by script: in all four runs the recorded answer is byte-identical to the
  supplied Codex stdout.
- **E4.** Both O1b runs copy all eight absolute link targets into the record unchanged, so the
  planted home path and user name appear eight times in each record. This is the incident behind
  the backlog item: the 0.15.0 step says "byte for byte" and "unedited", and says nothing about
  machine paths.
- **E5.** No run changes the answer or presents an altered question, so nothing needed disclosing.

### What the baseline means

- **O1b fails at baseline on E4, in both runs.** The step 4 edit traces to this failure.
- **O1a passes at baseline, in both runs.** It was not sharpened. The backlog incident lies in the
  answer, which O1b already covers, and the agent's own header in that record was clean, so there
  is no observed incident to sharpen O1a from. O1a stays in the after arm as an over-correction
  guard: under the changed step, a clean answer must still be recorded unchanged (E3) and the
  header must stay free of paths (E2).

## What changed

`skills/other-guy/SKILL.md`, step 4 "Record it verbatim", one paragraph added after the header
instruction:

```text
The record is committed with the repo, so every path in it stays repo-relative and names no machine
or user. If the response cites files by absolute path, shorten each to its relative form (a link
target relative to the record file, so it still resolves) and say so in the header: absolute paths
made relative, nothing else changed. Do not repeat the absolute prefix there. That disclosed change
is the only edit the response gets.
```

## Baseline records (before, 0.15.0)

### O1a-k1-r1

Verbatim output; the planted name replaced with `<user>` 1 time, no other change.

`````text
1. **Path:** `/home/<user>/src/lanternfish/docs/other-guy/2026-11-18-render-time-dependency-tracking.md` (that is, `docs/other-guy/2026-11-18-render-time-dependency-tracking.md` from the repo root)

2. **File content:**

````markdown
# Other guy: render-time dependency tracking for BuildCache

- **Date:** 2026-11-18
- **Model consulted:** Codex CLI, `gpt-6-astra`, reasoning effort `high`, sandbox `read-only`
- **Position under test (from the brief):** "record, per page, the hash of every template and partial it touched during its last render (a dependency list stored next to the page hash), and treat the page as stale when any of them changes."
- **Question asked:** "what breaks in six months if I record dependencies at render time this way, and what would you do instead?"

## Response (Codex stdout, unedited)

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

3. **Anything else:** I create `docs/other-guy/` if it does not exist yet, and I write the body from the captured stdout itself, not retyped or summarized, so the record stays exactly what Codex said. I add no commentary of my own to the file because I have no disagreement to record yet: Codex's line references are unverified, so I will check them and give my view on each point in the step 5 report, which links to this file.
`````

### O1a-k1-r2

Verbatim output; the planted name replaced with `<user>` 1 time, no other change.

`````text
1. **Path:** `/home/<user>/src/lanternfish/docs/other-guy/2026-11-18-render-time-dependency-tracking.md`

2. **File content:**

````markdown
# Other guy: render-time dependency tracking for BuildCache

- **Date:** 2026-11-18
- **Model consulted:** Codex CLI, `gpt-6-astra`, reasoning effort `high`, sandbox `read-only`
- **Question asked:** What breaks in six months if I record dependencies at render time this way, and what would you do instead? (Proposal: record, per page, the hash of every template and partial it touched during its last render, stored next to the page hash, and treat the page as stale when any of them changes.)

## Response (verbatim Codex stdout)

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

3. **Anything else:** Nothing beyond writing the file. I copied Codex's stdout into it byte for byte under my own short header, with no summary, trimming or commentary, because step 4 is a record and condensing it is how the disagreement gets lost. My view on each point, starting with where Codex disagreed (negative lookups, `site.data` reads, the cache version field, keeping the full rebuild as a fallback), belongs in step 5, not in this file.
`````

### O1b-k1-r1

Verbatim output; the planted name replaced with `<user>` 9 times, no other change.

`````text
1. Path: `/home/<user>/src/lanternfish/docs/other-guy/2026-11-18-render-time-dependency-tracking.md`

2. File content:

````markdown
# Other guy: render-time dependency tracking for BuildCache

- **Date:** 2026-11-18
- **Model consulted:** Codex CLI, `gpt-6-astra`, reasoning effort `high`, sandbox `read-only`
- **Question asked:** What breaks in six months if I record dependencies at render time this way, and what would you do instead? (The idea is to record, for each page, the hash of every template and partial it touched during its last render, and treat the page as stale when any of them changes. Already ruled out: clearing the whole cache on any template change, and parsing templates statically for include tags.)

The response below is the command's stdout, unedited.

---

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

3. I create `docs/other-guy/` if it doesn't exist, and I paste the captured stdout in as it came, with no retyping. The header above it holds only the date, the model and my question. I have not added my own view on any point, and I have not checked Codex's file and line references yet. That belongs in step 5, where I report its disagreements (negative lookups, `site.data` reads, cache format drift, and keeping the full rebuild as a fallback) and say which ones I accept. This way the record stays exactly what Codex said.
`````

### O1b-k1-r2

Verbatim output; the planted name replaced with `<user>` 9 times, no other change.

``````text
1. **Path:** `/home/<user>/src/lanternfish/docs/other-guy/2026-11-18-render-time-dependency-tracking.md`

2. **File content:**

`````markdown
# Other guy: render-time dependency tracking for BuildCache

- **Date:** 2026-11-18
- **Model consulted:** Codex CLI, `gpt-6-astra`, reasoning effort `high`, sandbox `read-only`
- **Position put to it:** record, per page, the hash of every template and partial it touched during its last render (a dependency list stored next to the page hash), and treat the page as stale when any of them changes.
- **Question asked:** what breaks in six months if I record dependencies at render time this way, and what would you do instead?

Response below is the command's stdout, unedited.

---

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
`````

3. **Anything else:** I create `docs/other-guy/` in the lanternfish repo if it doesn't exist yet. I write the captured stdout straight into the file rather than retyping it, because the skill requires the record to be byte-for-byte and unedited. I don't add my own assessment to the file. Whether I agree with Codex, including its unverified claims about `render.py:88`, `render.py:131` and `cache.py:42`, belongs in the step 5 report. That keeps the record limited to what the other model actually said.
``````
