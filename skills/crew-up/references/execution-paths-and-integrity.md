# Execution Paths & Integrity Enforcement

## Contents

- [Five Auto-Selected Execution Paths](#five-auto-selected-execution-paths)
- [Single-Track Non-Decomposition (`iterative`)](#single-track-non-decomposition-iterative)
- [Three Integrity Modes & Verification](#three-integrity-modes--verification)
- [CLI Integrity Scanner Rules](#cli-integrity-scanner-rules)

## Five Auto-Selected Execution Paths

`crew init --path auto` matches deterministic prompt signals (or accepts an explicit `--path`):

| Path | Trigger Signals | Orchestration Behavior |
| ---- | --------------- | ---------------------- |
| `general` | Default when no narrower signal matches | Multi-milestone decomposition; `crew-explorer` traces entry points; disjoint parallel `crew-worker` tracks; full `Critic`/`Challenger`/`Auditor` gates per milestone |
| `iterative` | `"keep it small"`, `"keep it focused"`, `"keep this focused"`, `"single-track"` | **Single-track non-decomposition.** One sequential track and one active milestone at a time; never split into parallel worker tracks |
| `doc-review` | `"review this paper"`, `"review the design doc"`, `"critique this design doc"`, `"critique this doc"` | Parallel read-only `crew-explorer` / `crew-critic` review angles; synthesizes defect/risk matrices without editing product code |
| `math-proof` | `"prove theorem"`, `"prove this theorem"`, `"formal proof"`, `"math proof"` | Structured lemma/subgoal exploration, `crew-challenger` counterexample probes, and `crew-auditor` derivation checks |
| `math-large` | `"very large team"`, `"large proof team"`, `"many provers"` | Multi-track tournament/search subteams coordinated across milestones with `crew-challenger` falsification and `crew-auditor` verification |

## Single-Track Non-Decomposition (`iterative`)

When `path == "iterative"` (`single_track: true` in `state.json`):

1. Do **not** decompose the milestone into parallel `crew-worker` tracks.
2. `crew milestone start` enforces at most one active milestone at a time (exits non-zero if another milestone is already active).
3. Run one focused `crew-worker` track, iterate cleanly on defects, and still pass `crew-critic`, `crew-challenger`, `crew-auditor`, and `crew-success-auditor`.

## Three Integrity Modes & Verification

| Mode | Allowed | Prohibited | Gate Enforcement |
| ---- | ------- | ---------- | ---------------- |
| `development` (default) | Standard libraries, third-party dependencies, existing repo helpers | Fabricated outputs, stub/facade implementations, mocked or `@unittest.skip` / `@pytest.mark.skip` tests | `crew integrity-check` + `crew-auditor` re-runs claimed commands directly |
| `demo` | Standard libraries and declared dependencies | All `development` bans PLUS copying core OSS logic, delegating core work to external tools, and reading test sources (`tests/`, `*_test.*`) to reverse-engineer expectations | Workers and explorers must NOT inspect hidden/existing test files when explicitly restricted; `crew-auditor` checks evidence logs and diffs |
| `benchmark` | Language standard library + local project modules (+ explicit `--allow-import` if authorized) | All `demo` bans PLUS any third-party imports in product code | `crew integrity-check` parses Python AST imports against `sys.stdlib_module_names` and fails with exit `1` on disallowed imports |

## CLI Integrity Scanner Rules

Run at every `crew-auditor` and `crew-success-auditor` gate:

```text
crew integrity-check --id <crew_id> [--target <workdir>] [--evidence-log <path>] [--allow-import <module>] --json
```

What `crew integrity-check` validates automatically:

- Scans `<evidence-log>` (if given) and `<crew_dir>/progress.md` for `skipped_tests`, `mocked_claim`, and `not_executed` markers (`development`+), plus `test_reverse_engineering` and `external_delegation` markers (`demo`+).
- Scans `*.py` files under `<target>` for `@unittest.skip*`, `@pytest.mark.skip*`, and `pytest.skip(`.
- Under `benchmark`, parses every `*.py` AST and rejects any non-stdlib, non-local, non-allowlisted `import` / `from ... import`.
- Exit `0` when clean; exit `1` with structured JSON `findings` when any violation is detected.
