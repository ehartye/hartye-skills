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
crew integrity-check --id <crew_id> [--target <workdir>] [--evidence-log <path>] [--allow-import <module>] [--strict] --json
```

What `crew integrity-check` validates automatically:

- Scans `<evidence-log>` (if given) and `<crew_dir>/progress.md` for `skipped_tests`, `mocked_claim`, and `not_executed` markers (`development`+), plus `test_reverse_engineering` and `external_delegation` markers (`demo`+).
- Scans source under `<target>` for test skip and focus markers in four language families:
  - Python: `@unittest.skip*`, `@pytest.mark.skip*`, `pytest.skip(`, `skipTest(`, `raise SkipTest`, `expectedFailure`, `xfail`.
  - JavaScript/TypeScript: `.skip`, `.only` and `.todo` on `it`/`describe`/`test`, `xit`/`xdescribe`/`xtest`, and `fit(`/`fdescribe(` in test files.
  - Go: `t.Skip*`, `b.Skip*` and `.T().Skip*`, in `*_test.go` files only.
  - Rust: `#[ignore]`.
- Under `benchmark`, parses every `*.py` AST and rejects any non-stdlib, non-local, non-allowlisted `import` / `from ... import`.
- Reports its coverage: `scanned` (files per language), `unscanned` (source files per extension it cannot read, such as `.kt`, `.java`, `.swift`, `.cs`, `.sh`), `evidence_files`, `patterns`, and `warnings`. A warning names unscanned source, or a target where no source file was scanned.
- **Non-blocking `unscanned` handling:** `crew integrity-check` reports `unscanned` and `warnings` without failing `ok` by default (use `--strict` only when an explicit strict scan failure is desired). An empty `findings` list is not evidence for code the scanner did not read: whenever `unscanned` is non-empty, `crew-auditor` and `crew-success-auditor` MUST inspect those diffs and test files directly for skip markers, mocks, or integrity violations.
- It is a line scanner. It misses skip helpers defined outside `*_test.go` and wrapped receivers (`x.t.Skip()`), and it also matches markers inside comments and strings.
- Exit `0` when clean; exit `1` with structured JSON `findings` when any violation is detected.
