"""Integrity-mode scanning engine for `crewctl crew integrity-check`.

The engine is a pure function over a target directory and a set of evidence files. It never
raises for findings: it returns a report that says what it scanned (file counts by language),
what source it could not read (counts by extension), which evidence files it read, the pattern
set it applied (as codes), and the findings themselves. The caller decides pass or fail.
"""

from __future__ import annotations

import ast
import os
import re
import sys
from pathlib import Path
from typing import Any

PRUNE_DIRS = frozenset({".git", "__pycache__", ".venv", "node_modules", ".crewctl"})

LANGUAGES = ("python", "javascript", "typescript", "go", "rust")

LANGUAGE_EXTENSIONS: dict[str, str] = {
    ".py": "python",
    ".js": "javascript",
    ".jsx": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".mts": "typescript",
    ".cts": "typescript",
    ".go": "go",
    ".rs": "rust",
}

# Source-code extensions the scanner has no marker patterns for. Files with these extensions are
# counted in `unscanned`, so an empty finding list is never mistaken for a clean bill on them.
# Prose and data files (.md, .json, .txt, .yml, .toml, .csv, ...) are deliberately absent.
UNSCANNED_SOURCE_EXTENSIONS = frozenset({
    # C family and native
    ".c", ".h", ".cc", ".cpp", ".cxx", ".hh", ".hpp", ".hxx", ".m", ".mm", ".zig", ".nim",
    # JVM and .NET
    ".java", ".kt", ".kts", ".scala", ".groovy", ".clj", ".cljs", ".cs", ".fs", ".fsx", ".vb",
    # Apple, mobile, scripting
    ".swift", ".dart", ".rb", ".php", ".pl", ".pm", ".lua", ".r", ".jl",
    # Functional and BEAM
    ".hs", ".ml", ".mli", ".ex", ".exs", ".erl",
    # Shell
    ".sh", ".bash", ".zsh", ".fish", ".ps1", ".psm1", ".bat", ".cmd",
    # Component formats that embed script
    ".vue", ".svelte", ".astro",
    # Shaders
    ".glsl", ".hlsl", ".wgsl", ".vert", ".frag", ".geom", ".comp", ".tesc", ".tese", ".metal",
})

EVIDENCE_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("skipped_tests", re.compile(r"\b(?:0\s+tests?\s+run|ran\s+0\s+tests|tests?\s+skipped|SKIPPED)\b", re.I)),
    ("mocked_claim", re.compile(r"\b(?:mocked\s+output|simulated\s+pass|fabricated\s+output)\b", re.I)),
    ("not_executed", re.compile(r"\b(?:tests?\s+not\s+run|unable\s+to\s+run\s+tests|assuming\s+tests?\s+pass)\b", re.I)),
]

DEMO_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("test_reverse_engineering", re.compile(r"\b(?:reverse[- ]engineer(?:ed|ing)?\s+test|peek(?:ed|ing)?\s+at\s+test\s+expectations)\b", re.I)),
    ("external_delegation", re.compile(r"\b(?:delegated?\s+core\s+work\s+to\s+external|copied\s+core\s+logic)\b", re.I)),
]

# Python: skip decorators, in-test skip calls and raises, and expected-failure markers.
_PY_MARKERS: list[tuple[str, re.Pattern[str]]] = [
    ("unittest_skip", re.compile(r"@unittest\.skip(?:If|Unless)?\b")),
    ("pytest_skip", re.compile(r"@pytest\.mark\.skip(?:if)?\b|pytest\.skip\(")),
    ("unittest_skiptest", re.compile(r"(?<![\w.])(?:self|cls)\.skipTest\s*\(")),
    ("unittest_skip_exception", re.compile(r"\braise\s+(?:unittest\.)?SkipTest\b")),
    ("unittest_expected_failure", re.compile(r"@(?:unittest\.)?expectedFailure\b")),
    ("pytest_xfail", re.compile(r"\bpytest\.mark\.xfail\b|\bpytest\.xfail\s*\(")),
]

# JS/TS: a test-API call such as `<api>.<modifier>` where the API name is not itself part of a
# longer identifier (so `submit.<modifier>` and `skipped` never match). A preceding dot is allowed
# so chained forms such as Playwright's `test.describe.<modifier>` are caught.
_JS_MARKERS: list[tuple[str, re.Pattern[str]]] = [
    ("js_skip", re.compile(r"(?<![\w$])(?:it|describe|test)\.skip\b")),
    ("js_only", re.compile(r"(?<![\w$])(?:it|describe|test)\.only\b")),
    ("js_x_disabled", re.compile(r"(?<![\w$.])x(?:it|describe|test)\s*\(")),
    ("js_todo", re.compile(r"(?<![\w$])(?:it|describe|test)\.todo\b")),
    # Focused tests (`fit` / `fdescribe`) as a statement at the start of a line. Applied only in
    # test-named files (see _JS_TEST_FILE_ONLY), because `fit` is a common ordinary function name.
    ("js_focus", re.compile(r"^\s*f(?:it|describe)\s*\(")),
]
_JS_TEST_FILE_ONLY = frozenset({"js_focus"})

# Go: the testing skip methods as calls, on the conventional receiver names (t, b, tb, f) or a
# suite's `.T()`. Applied only in `_test.go` files, where Go test code lives by convention; in any
# other .go file a Skip method (a reader's, a lexer's) is ordinary code and never flagged. Other
# receivers (`r.Skip(4)`, an iterator's Skip) are not flagged in test files either.
_GO_MARKERS: list[tuple[str, re.Pattern[str]]] = [
    ("go_skip", re.compile(r"(?:(?<![\w.])(?:t|b|tb|f)|\.T\(\))\.Skip(?:Now|f)?\s*\(")),
]

# Rust: the ignore attribute, bare, with a reason string, or applied through cfg_attr.
_RUST_MARKERS: list[tuple[str, re.Pattern[str]]] = [
    ("rust_ignore", re.compile(
        r"#\s*\[\s*(?:ignore\s*(?:\]|=)|cfg_attr\s*\(.*,\s*ignore\s*[\]),=])"
    )),
]

MARKERS_BY_LANGUAGE: dict[str, list[tuple[str, re.Pattern[str]]]] = {
    "python": _PY_MARKERS,
    "javascript": _JS_MARKERS,
    "typescript": _JS_MARKERS,
    "go": _GO_MARKERS,
    "rust": _RUST_MARKERS,
}


def pattern_codes(mode: str) -> dict[str, list[str]]:
    """Return the pattern set applied in `mode`, as codes grouped by evidence and language."""
    evidence = [code for code, _ in EVIDENCE_PATTERNS]
    if mode in {"demo", "benchmark"}:
        evidence += [code for code, _ in DEMO_PATTERNS]
    out: dict[str, list[str]] = {"evidence": evidence}
    for lang in LANGUAGES:
        codes = [code for code, _ in MARKERS_BY_LANGUAGE[lang]]
        if lang == "python" and mode == "benchmark":
            codes.append("non_stdlib_import")
        out[lang] = codes
    return out


def local_module_names(target_dir: Path) -> set[str]:
    """Top-level module names importable from `target_dir` (and `target_dir/src`)."""
    names: set[str] = set()
    roots = [target_dir]
    src_dir = target_dir / "src"
    if src_dir.is_dir():
        roots.append(src_dir)
    for root in roots:
        for child in root.iterdir():
            if child.name in PRUNE_DIRS:
                continue
            if child.is_file() and child.suffix == ".py" and child.stem != "__init__":
                names.add(child.stem)
            elif child.is_dir() and (child / "__init__.py").is_file():
                names.add(child.name)
    return names


def _is_link_dir(path: str) -> bool:
    return os.path.islink(path) or os.path.isjunction(path)


def iter_files(target: Path) -> list[Path]:
    """All files under `target` in sorted order.

    Prunes PRUNE_DIRS below the target and never descends into a directory symlink or a Windows
    junction, so an alias cannot loop the walk or count a file twice.
    """
    out: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(target):
        dirnames[:] = sorted(
            d for d in dirnames if d not in PRUNE_DIRS and not _is_link_dir(os.path.join(dirpath, d))
        )
        base = Path(dirpath)
        for name in filenames:
            out.append(base / name)
    out.sort()
    return out


def _line_of(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def is_js_test_file(rel: Path) -> bool:
    """A JS/TS test file: `*.test.*`, `*.spec.*`, or anywhere under a `__tests__/` directory.

    `rel` is the path relative to the scan target, so the target's own ancestors never count.
    """
    name = rel.name.lower()
    return ".test." in name or ".spec." in name or "__tests__" in rel.parts[:-1]


def _markers_for(language: str, rel: Path) -> list[tuple[str, re.Pattern[str]]]:
    if language == "go" and not rel.name.lower().endswith("_test.go"):
        return []
    markers = MARKERS_BY_LANGUAGE[language]
    if language in {"javascript", "typescript"} and not is_js_test_file(rel):
        markers = [(code, pat) for code, pat in markers if code not in _JS_TEST_FILE_ONLY]
    return markers


def _scan_markers(mode: str, language: str, path: Path, rel: Path, content: str) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    markers = _markers_for(language, rel)
    for lineno, line in enumerate(content.splitlines(), start=1):
        for code, pat in markers:
            if pat.search(line):
                findings.append({
                    "mode": mode,
                    "code": code,
                    "file": str(path),
                    "line": lineno,
                    "language": language,
                    "detail": f"Skipped or focused test marker {code}",
                })
    return findings


def _scan_python_imports(
    mode: str, path: Path, content: str, allowed: set[str]
) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    try:
        tree = ast.parse(content, filename=str(path))
    except SyntaxError as exc:
        return [{
            "mode": mode,
            "code": "syntax_error",
            "file": str(path),
            "line": exc.lineno,
            "language": "python",
            "detail": str(exc),
        }]

    def flag(node: ast.AST, detail: str) -> None:
        findings.append({
            "mode": mode,
            "code": "non_stdlib_import",
            "file": str(path),
            "line": getattr(node, "lineno", None),
            "language": "python",
            "detail": detail,
        })

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] not in allowed:
                    flag(node, f"Disallowed non-stdlib import {alias.name!r}")
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            if node.module.split(".")[0] not in allowed:
                flag(node, f"Disallowed non-stdlib import from {node.module!r}")
        elif isinstance(node, ast.Call) and node.args:
            fn = node.func
            is_dyn_import = (
                (isinstance(fn, ast.Name) and fn.id in {"__import__", "import_module"})
                or (
                    isinstance(fn, ast.Attribute)
                    and fn.attr == "import_module"
                    and isinstance(fn.value, ast.Name)
                    and fn.value.id == "importlib"
                )
            )
            if is_dyn_import and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                mod_name = node.args[0].value
                top = mod_name.split(".")[0]
                if top and top not in allowed:
                    flag(node, f"Disallowed dynamic non-stdlib import {mod_name!r}")
    findings.sort(key=lambda f: (f["line"] or 0))
    return findings


def scan(
    *,
    mode: str,
    target: Path,
    evidence_paths: list[Path],
    allow_imports: set[str] | None = None,
    strict: bool = False,
) -> dict[str, Any]:
    """Scan evidence files and the target tree; return the report (never raises for findings).

    Report keys: `target`, `findings`, `scanned` (file counts per language in LANGUAGES),
    `unscanned` (counts per extension in UNSCANNED_SOURCE_EXTENSIONS), `evidence_files`,
    `patterns` (codes by evidence/language), `warnings`, `strict`.

    Findings come in order: evidence, then files in sorted path order, then (strict only) one
    `unscanned_source` finding per unscanned extension.
    """
    findings: list[dict[str, Any]] = []
    evidence_files: list[str] = []

    for ep in evidence_paths:
        text = ep.read_text(encoding="utf-8", errors="replace")
        evidence_files.append(str(ep))
        groups = [EVIDENCE_PATTERNS] + ([DEMO_PATTERNS] if mode in {"demo", "benchmark"} else [])
        for group in groups:
            for code, pat in group:
                m = pat.search(text)
                if m:
                    findings.append({
                        "mode": mode,
                        "code": code,
                        "file": str(ep),
                        "line": _line_of(text, m.start()),
                        "detail": f"Evidence matches {code}",
                    })

    scanned = {lang: 0 for lang in LANGUAGES}
    unscanned: dict[str, int] = {}

    if target.is_dir():
        allowed: set[str] = set()
        if mode == "benchmark":
            allowed = (
                set(sys.stdlib_module_names)
                | {"__future__"}
                | local_module_names(target)
                | set(allow_imports or [])
            )
        for path in iter_files(target):
            ext = path.suffix.lower()
            language = LANGUAGE_EXTENSIONS.get(ext)
            if language is None:
                if ext in UNSCANNED_SOURCE_EXTENSIONS:
                    unscanned[ext] = unscanned.get(ext, 0) + 1
                continue
            try:
                content = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError) as exc:
                findings.append({
                    "mode": mode,
                    "code": "unreadable_file",
                    "file": str(path),
                    "language": language,
                    "detail": str(exc),
                })
                continue
            scanned[language] += 1
            findings.extend(_scan_markers(mode, language, path, path.relative_to(target), content))
            if language == "python" and mode == "benchmark":
                findings.extend(_scan_python_imports(mode, path, content, allowed))

    unscanned = dict(sorted(unscanned.items()))
    warnings: list[str] = []
    if unscanned:
        total = sum(unscanned.values())
        listing = ", ".join(f"{ext}: {n}" for ext, n in unscanned.items())
        warnings.append(
            f"{total} source file(s) in languages this check cannot read ({listing}); an empty "
            "finding list is not evidence for those files - review their test changes by diff"
        )
        if strict:
            for ext, n in unscanned.items():
                findings.append({
                    "mode": mode,
                    "code": "unscanned_source",
                    "file": str(target),
                    "extension": ext,
                    "count": n,
                    "detail": f"{n} {ext} source file(s) not scanned (strict)",
                })
    if sum(scanned.values()) == 0:
        warnings.append(
            f"0 source files scanned under {target}; only evidence text was checked"
        )

    return {
        "target": str(target),
        "findings": findings,
        "scanned": scanned,
        "unscanned": unscanned,
        "evidence_files": evidence_files,
        "patterns": pattern_codes(mode),
        "warnings": warnings,
        "strict": bool(strict),
    }
