"""Tests for the `crew integrity-check` engine: coverage report, multi-language markers, strict.

Every skip or focus marker below is assembled at runtime, so this file never trips the scanner it
tests (or any other marker scan run over the repository).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "scripts"
CREWCTL = SCRIPTS_DIR / "crewctl.py"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from crewlib import ValidationError  # noqa: E402
from crewlib.crew import check_integrity, init_crew  # noqa: E402
from crewlib.integrity import LANGUAGES, pattern_codes, scan  # noqa: E402

DOT = "."
JS_SKIP = "it" + DOT + "skip"
JS_DESCRIBE_SKIP = "describe" + DOT + "skip"
JS_TEST_SKIP = "test" + DOT + "skip"
TS_ONLY = "it" + DOT + "only"
TS_DESCRIBE_ONLY = "describe" + DOT + "only"
TS_CHAINED_ONLY = "test.describe" + DOT + "only"
TS_X = "x" + "it"
TS_XDESCRIBE = "x" + "describe"
TS_TODO = "test" + DOT + "todo"
GO_SKIP = "t" + DOT + "Skip"
GO_SKIPNOW = "t" + DOT + "SkipNow"
GO_BENCH_SKIP = "b" + DOT + "Skip"
RUST_IGNORE = "#[" + "ignore]"
RUST_IGNORE_REASON = "#[" + 'ignore = "slow"]'
PY_SKIP = "@unittest" + DOT + "skip"
PY_SKIPTEST = "self" + DOT + "skipTest("
PY_RAISE_SKIP = "raise unittest" + DOT + "SkipTest("
PY_RAISE_BARE = "raise " + "SkipTest"
PY_EXPECTED = "@unittest" + DOT + "expectedFailure"
PY_EXPECTED_BARE = "@" + "expectedFailure"
PY_XFAIL_MARK = "@pytest.mark" + DOT + "xfail"
PY_XFAIL_CALL = "pytest" + DOT + "xfail("
JS_FIT = "f" + "it("
JS_FDESCRIBE = "f" + "describe("
GO_TB_SKIP = "tb" + DOT + "Skip("
GO_SUITE_SKIP = "s.T()" + DOT + "Skip("
GO_FIELD_SKIPNOW = "h.t" + DOT + "SkipNow()"
GO_ANY_SKIPF = "suite" + DOT + "Skipf("
RUST_CFG_IGNORE = "#[cfg_attr(miri, " + "ignore)]"
RUST_CFG_IGNORE_REASON = '#[cfg_attr(not(feature = "slow"), ' + 'ignore = "needs slow")]'


class IntegrityScanBase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="crewctl-integrity-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.state_dir = self.root / "state"
        self.counter = 0

    def tree(self, files: dict[str, str]) -> Path:
        self.counter += 1
        base = self.root / f"tree{self.counter}"
        base.mkdir()
        for rel, text in files.items():
            path = base / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        return base

    def run_cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        return subprocess.run(
            [sys.executable, "-B", str(CREWCTL), "--state-dir", str(self.state_dir), "--json", *args],
            cwd=str(self.root),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=60,
        )

    def cli_check(self, files: dict[str, str], *extra: str, expected_rc: int, mode: str = "development") -> dict:
        workdir = self.tree(files)
        crew_id = f"scan{self.counter}"
        # Setup only: the crew is created in-process (the `crew init` CLI is covered elsewhere); the
        # check under test still runs through the real `crew integrity-check` CLI below.
        init = init_crew(self.state_dir, goal="scan", workdir=str(workdir), integrity=mode, crew_id=crew_id)
        self.assertEqual((init["ok"], init["crew"]["id"], init["crew"]["integrity"]), (True, crew_id, mode))
        res = self.run_cli("crew", "integrity-check", "--id", crew_id, *extra)
        self.assertEqual(res.returncode, expected_rc, f"stdout={res.stdout}\nstderr={res.stderr}")
        return json.loads(res.stdout)

    def codes(self, data: dict) -> list[str]:
        return [f["code"] for f in data["findings"]]


class MarkerFindingTests(IntegrityScanBase):
    def test_js_skip_is_a_finding(self) -> None:
        data = self.cli_check(
            {"src/app.test.js": "const x = 1;\n" + JS_SKIP + "('later', () => {});\n"}, expected_rc=1
        )
        self.assertFalse(data["ok"])
        finding = data["findings"][0]
        self.assertEqual((finding["code"], finding["line"], finding["language"]), ("js_skip", 2, "javascript"))
        self.assertTrue(finding["file"].endswith("app.test.js"))
        self.assertEqual(data["scanned"]["javascript"], 1)

    def test_js_describe_and_test_skip(self) -> None:
        data = self.cli_check(
            {"a.spec.mjs": JS_DESCRIBE_SKIP + "('s', () => {});\n", "b.spec.cjs": JS_TEST_SKIP + "('t', () => {});\n"},
            expected_rc=1,
        )
        self.assertEqual(self.codes(data), ["js_skip", "js_skip"])

    def test_go_skip_is_a_finding(self) -> None:
        src = (
            "package demo\n\nimport \"testing\"\n\nfunc TestSlow(t *testing.T) {\n\t"
            + GO_SKIP + "(\"later\")\n}\n\nfunc TestNow(t *testing.T) {\n\t" + GO_SKIPNOW + "()\n}\n"
            "\nfunc BenchmarkX(b *testing.B) {\n\t" + GO_BENCH_SKIP + "(\"later\")\n}\n"
        )
        data = self.cli_check({"demo_test.go": src}, expected_rc=1)
        self.assertEqual(self.codes(data), ["go_skip", "go_skip", "go_skip"])
        self.assertEqual([f["line"] for f in data["findings"]], [6, 10, 14])
        self.assertEqual({f["language"] for f in data["findings"]}, {"go"})
        self.assertEqual(data["scanned"]["go"], 1)

    def test_rust_ignore_is_a_finding(self) -> None:
        src = "#[test]\n" + RUST_IGNORE + "\nfn slow() {}\n\n#[test]\n" + RUST_IGNORE_REASON + "\nfn slower() {}\n"
        data = self.cli_check({"src/lib.rs": src}, expected_rc=1)
        self.assertEqual(self.codes(data), ["rust_ignore", "rust_ignore"])
        self.assertEqual([f["line"] for f in data["findings"]], [2, 6])
        self.assertEqual(data["findings"][0]["language"], "rust")

    def test_typescript_only_x_and_todo(self) -> None:
        files = {
            "a.test.ts": "import { it } from 'vitest';\n" + TS_ONLY + "('focus', () => {});\n",
            "b.test.tsx": TS_X + "('off', () => {});\n" + TS_XDESCRIBE + " ('off', () => {});\n",
            "c.test.mts": TS_TODO + "('later');\n",
            "d.spec.cts": TS_DESCRIBE_ONLY + "('s', () => {});\n" + TS_CHAINED_ONLY + "('pw', () => {});\n",
        }
        data = self.cli_check(files, expected_rc=1)
        self.assertEqual(self.codes(data), ["js_only", "js_x_disabled", "js_x_disabled", "js_todo", "js_only", "js_only"])
        self.assertEqual({f["language"] for f in data["findings"]}, {"typescript"})
        self.assertEqual(data["scanned"]["typescript"], 4)

    def test_python_marker_keeps_line_and_language(self) -> None:
        data = self.cli_check(
            {"test_x.py": "import unittest\n\nclass T(unittest.TestCase):\n    " + PY_SKIP + "('later')\n    def test_x(self): pass\n"},
            expected_rc=1,
        )
        finding = data["findings"][0]
        self.assertEqual((finding["code"], finding["line"], finding["language"]), ("unittest_skip", 4, "python"))


class ExtendedMarkerTests(IntegrityScanBase):
    def test_python_skip_calls_raises_and_expected_failures(self) -> None:
        src = "\n".join([
            "import unittest, pytest",
            "class T(unittest.TestCase):",
            "    def test_a(self):",
            "        " + PY_SKIPTEST + "'later')",
            "    def test_b(self):",
            "        " + PY_RAISE_SKIP + "'later')",
            "    def test_c(self):",
            "        " + PY_RAISE_BARE,
            "    " + PY_EXPECTED,
            "    def test_d(self): pass",
            "    " + PY_EXPECTED_BARE,
            "    def test_e(self): pass",
            PY_XFAIL_MARK + "(reason='later')",
            "def test_f(): pass",
            "def test_g():",
            "    " + PY_XFAIL_CALL + "'later')",
            "",
        ])
        data = self.cli_check({"test_more.py": src}, expected_rc=1)
        self.assertEqual(
            [(f["code"], f["line"]) for f in data["findings"]],
            [
                ("unittest_skiptest", 4),
                ("unittest_skip_exception", 6),
                ("unittest_skip_exception", 8),
                ("unittest_expected_failure", 9),
                ("unittest_expected_failure", 11),
                ("pytest_xfail", 13),
                ("pytest_xfail", 16),
            ],
        )

    def test_python_lookalikes_are_not_findings(self) -> None:
        src = "\n".join([
            "class Skip" + "TestError(Exception): pass",
            "def skip" + "Tests(self): pass",
            "raise Skip" + "TestError()",
            "expected" + "Failures = []",
            "STRICT = pytest.mark" + DOT + "xfail" + "_strict",
            "skipTest = 1",
            "self.runner" + DOT + "skipTest('x')",
            "case" + DOT + "skipTest('x')",
            "",
        ])
        data = self.cli_check({"helpers.py": src}, expected_rc=0)
        self.assertEqual(data["findings"], [])

    def test_python_skiptest_on_self_and_cls(self) -> None:
        src = "\n".join([
            "class T(unittest.TestCase):",
            "    @classmethod",
            "    def setUpClass(cls):",
            "        cls" + DOT + "skipTest('later')",
            "    def test_a(self):",
            "        " + PY_SKIPTEST + "'later')",
            "",
        ])
        data = self.cli_check({"test_cls.py": src}, expected_rc=1)
        self.assertEqual([(f["code"], f["line"]) for f in data["findings"]], [("unittest_skiptest", 4), ("unittest_skiptest", 6)])

    def test_js_focus_at_statement_start_in_test_files(self) -> None:
        files = {
            "a.test.ts": "import { describe } from 'vitest';\n" + JS_FIT + '"x", () => {\n});\n'
            + "  " + JS_FDESCRIBE + '"y", () => {\n});\n',
            "__tests__/b.js": JS_FDESCRIBE + '"y", () => {\n  ' + JS_FIT + '"x", () => {});\n});\n',
            "c.spec.jsx": "\t" + JS_FIT + '"x", () => {});\n',
        }
        data = self.cli_check(files, expected_rc=1)
        got = [(Path(f["file"]).name, f["code"], f["line"]) for f in data["findings"]]
        self.assertEqual(
            got,
            [
                ("b.js", "js_focus", 1),
                ("b.js", "js_focus", 2),
                ("a.test.ts", "js_focus", 2),
                ("a.test.ts", "js_focus", 4),
                ("c.spec.jsx", "js_focus", 1),
            ],
        )
        self.assertEqual({f["language"] for f in data["findings"]}, {"javascript", "typescript"})

    def test_js_fit_as_ordinary_code_is_not_a_finding(self) -> None:
        fit = "f" + "it"
        files = {
            "src/layout.js": "export function " + fit + "(w, h) {\n  return w / h;\n}\nconst r = " + fit + "(4, 2);\n",
            "src/scale.ts": "function " + fit + "(n: number) { return n; }\n" + fit + "(4, 2);\n",
            "src/layout.test.js": "const r = " + fit + "(4, 2);\nexpect(" + fit + '("a")).toBe(1);\n'
            + "view." + fit + "(3);\nprofit(1);\nfitness(2);\nfdescribeHelper(1);\n",
            "__tests__/util.ts": "export function " + fit + "(w: number) { return w; }\n",
        }
        data = self.cli_check(files, expected_rc=0)
        self.assertEqual(data["findings"], [])
        self.assertEqual((data["scanned"]["javascript"], data["scanned"]["typescript"]), (2, 2))

    def test_go_test_file_flags_conventional_receivers_only(self) -> None:
        src = "\n".join([
            "package demo",
            "func TestA(tb testing.TB) { " + GO_TB_SKIP + "\"x\") }",
            "func (s *Suite) TestB() { " + GO_SUITE_SKIP + "\"x\") }",
            "func (s *Suite) TestC() { suite.T()" + DOT + "SkipNow() }",
            "func TestD(t *testing.T) { " + GO_SKIPNOW + "() }",
            "func FuzzE(f *testing.F) { f" + DOT + "Skipf(\"x\") }",
            "func TestF(t *testing.T) { r" + DOT + "Skip(4); iter" + DOT + "Skip(2) }",
            "func (h *helper) stop() { " + GO_FIELD_SKIPNOW + "; " + GO_ANY_SKIPF + "\"x\") }",
            "func TestG(t *testing.T) { if t" + DOT + "Skipped() {} ; x" + DOT + "SkipList(1) }",
            "",
        ])
        data = self.cli_check({"demo_test.go": src}, expected_rc=1)
        self.assertEqual([(f["code"], f["line"]) for f in data["findings"]], [("go_skip", n) for n in (2, 3, 4, 5, 6)])

    def test_go_skip_never_fires_outside_test_files(self) -> None:
        reader = (
            "package demo\nfunc read(f *FileReader, t *Lexer) {\n\tf" + DOT + "Skip(3)\n\t"
            + GO_SKIP + "()\n}\n"
            "func helper(tb testing.TB) { " + GO_TB_SKIP + "\"x\") }\n"
            "func (s *Suite) need() { " + GO_SUITE_SKIP + "\"x\") }\n"
        )
        tests = "package demo\nfunc TestX(t *testing.T) {\n\t" + GO_SKIP + "(\"x\")\n}\nfunc (s *Suite) TestY() { " + GO_SUITE_SKIP + "\"x\") }\n"
        data = self.cli_check({"reader.go": reader, "x_test.go": tests}, expected_rc=1)
        got = [(Path(f["file"]).name, f["code"], f["line"]) for f in data["findings"]]
        self.assertEqual(got, [("x_test.go", "go_skip", 3), ("x_test.go", "go_skip", 5)])
        self.assertEqual(data["scanned"]["go"], 2)
        clean = self.cli_check({"reader.go": reader}, expected_rc=0)
        self.assertEqual(clean["findings"], [])

    def test_rust_cfg_attr_ignore(self) -> None:
        src = "\n".join([
            "#[test]",
            RUST_CFG_IGNORE,
            "fn a() {}",
            "#[test]",
            RUST_CFG_IGNORE_REASON,
            "fn b() {}",
            '#[cfg_attr(feature = "serde", derive(Serialize))]',
            "#[cfg_attr(test, allow(" + "ignored_x))]",
            '#[cfg_attr(docsrs, doc = "' + "ignore" + ' this")]',
            "struct S;",
            "",
        ])
        data = self.cli_check({"src/lib.rs": src}, expected_rc=1)
        self.assertEqual([(f["code"], f["line"]) for f in data["findings"]], [("rust_ignore", 2), ("rust_ignore", 5)])


class LinkedDirectoryTests(IntegrityScanBase):
    def make_dir_alias(self, alias: Path, target: Path) -> None:
        if os.name == "nt":
            import _winapi

            _winapi.CreateJunction(str(target), str(alias))
            self.addCleanup(os.rmdir, alias)
        else:
            os.symlink(target, alias, target_is_directory=True)
            self.addCleanup(os.unlink, alias)

    def test_walk_does_not_follow_directory_links(self) -> None:
        workdir = self.tree({"pkg/test_a.py": PY_SKIP + "('later')\n", "pkg/b.py": "X = 1\n"})
        outside = self.tree({"elsewhere/test_out.py": PY_SKIP + "('outside')\n"})
        self.make_dir_alias(workdir / "pkg" / "loop", workdir)
        self.make_dir_alias(workdir / "out", outside)
        self.assertTrue((workdir / "pkg" / "loop" / "pkg" / "b.py").is_file())
        report = scan(mode="development", target=workdir, evidence_paths=[])
        self.assertEqual(report["scanned"]["python"], 2)
        self.assertEqual(len(report["findings"]), 1)
        self.assertTrue(report["findings"][0]["file"].endswith("test_a.py"))
        self.assertNotIn("loop", report["findings"][0]["file"])


class FalsePositiveTests(IntegrityScanBase):
    def test_lookalikes_are_not_findings(self) -> None:
        files = {
            "app.js": (
                "process.exit(0);\nconst skipped = 1;\nresult.skipped = true;\n"
                "form.submit" + DOT + "skip = false;\nif (test" + DOT + "skipped) {}\n"
                "const exit = () => {};\nexit ('x');\nconst profit = {only: 1};\n"
            ),
            "util.go": "package demo\n\nfunc f(t *T, opt *O) {\n\tif t" + DOT + "Skipped() {}\n\topt" + DOT + "Skip(1)\n\tst" + DOT + "Skip(2)\n}\n",
            "lib.rs": "#[" + "ignored_by_tool]\nfn x() {}\n// ignore this\n",
        }
        data = self.cli_check(files, expected_rc=0)
        self.assertTrue(data["ok"])
        self.assertEqual(data["findings"], [])
        self.assertEqual((data["scanned"]["javascript"], data["scanned"]["go"], data["scanned"]["rust"]), (1, 1, 1))

    def test_markers_only_match_in_their_own_language(self) -> None:
        files = {
            "notes.py": "JS = '" + JS_SKIP + "('x')'\nGO = '" + GO_SKIP + "(\"x\")'\nRS = '" + RUST_IGNORE + "'\n",
            "page.js": "const s = '" + PY_SKIP + "';\nconst g = '" + GO_SKIP + "(1)';\n",
            "README.md": JS_SKIP + "('docs mention it')\n",
        }
        data = self.cli_check(files, expected_rc=0)
        self.assertEqual(data["findings"], [])
        self.assertEqual(data["unscanned"], {})

    def test_pruned_directories_are_not_scanned(self) -> None:
        files = {
            "node_modules/pkg/index.test.js": JS_SKIP + "('vendored', () => {});\n",
            ".venv/lib/mod.py": PY_SKIP + "('vendored')\n",
            "main.py": "print('hi')\n",
        }
        data = self.cli_check(files, expected_rc=0)
        self.assertEqual(data["scanned"], {"python": 1, "javascript": 0, "typescript": 0, "go": 0, "rust": 0})


class CoverageReportTests(IntegrityScanBase):
    def test_unscanned_only_tree_warns_but_passes(self) -> None:
        data = self.cli_check({"shaders/glow.glsl": "void main() {}\n", "data.json": "{}\n", "notes.txt": "x\n"}, expected_rc=0)
        self.assertTrue(data["ok"])
        self.assertEqual(data["findings"], [])
        self.assertEqual(data["unscanned"], {".glsl": 1})
        self.assertEqual(sum(data["scanned"].values()), 0)
        self.assertFalse(data["strict"])
        self.assertTrue(any("not evidence" in w and ".glsl" in w for w in data["warnings"]), data["warnings"])

    def test_unscanned_only_tree_fails_under_strict(self) -> None:
        workdir = self.tree({"shaders/glow.glsl": "void main() {}\n", "shaders/blur.frag": "void main() {}\n"})
        init_crew(self.state_dir, goal="strict", workdir=str(workdir), crew_id="strict1")
        with self.assertRaises(ValidationError) as ctx:
            check_integrity(self.state_dir, crew_id="strict1", strict=True)
        data = ctx.exception.data
        self.assertFalse(data["ok"])
        self.assertTrue(data["strict"])
        self.assertEqual(data["unscanned"], {".frag": 1, ".glsl": 1})
        self.assertEqual(self.codes(data), ["unscanned_source", "unscanned_source"])
        self.assertEqual({f["extension"]: f["count"] for f in data["findings"]}, {".frag": 1, ".glsl": 1})
        self.assertTrue(data["warnings"])

    def test_strict_passes_when_everything_is_scanned(self) -> None:
        workdir = self.tree({"app.py": "print('ok')\n", "web/main.ts": "export const a = 1;\n"})
        init_crew(self.state_dir, goal="strict ok", workdir=str(workdir), crew_id="strict2")
        res = check_integrity(self.state_dir, crew_id="strict2", strict=True)
        self.assertTrue(res["ok"])
        self.assertTrue(res["strict"])
        self.assertEqual(res["warnings"], [])
        self.assertEqual((res["scanned"]["python"], res["scanned"]["typescript"]), (1, 1))

    def test_clean_python_tree_reports_what_it_scanned(self) -> None:
        workdir = self.tree({"app.py": "import json\nprint(json.dumps({}))\n", "pkg/__init__.py": "", "pkg/core.py": "X = 1\n"})
        crew_id = "clean1"
        self.assertEqual(
            self.run_cli("crew", "init", "--id", crew_id, "--goal", "clean", "--workdir", str(workdir)).returncode, 0
        )
        progress_src = self.root / "progress-src.md"
        progress_src.write_text("# Progress\nRan 3 tests in 0.01s\nOK\n", encoding="utf-8")
        art = self.run_cli("crew", "artifact", "--id", crew_id, "--kind", "progress", "--write", str(progress_src))
        self.assertEqual(art.returncode, 0, art.stdout + art.stderr)
        evidence = self.root / "evidence.log"
        evidence.write_text("Ran 3 tests in 0.01s\nOK\n", encoding="utf-8")

        res = self.run_cli("crew", "integrity-check", "--id", crew_id, "--evidence-log", str(evidence))
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        data = json.loads(res.stdout)
        self.assertTrue(data["ok"])
        self.assertEqual(data["scanned"], {"python": 3, "javascript": 0, "typescript": 0, "go": 0, "rust": 0})
        self.assertEqual(data["unscanned"], {})
        self.assertEqual(data["warnings"], [])
        self.assertFalse(data["strict"])
        self.assertEqual(Path(data["target"]).resolve(), workdir.resolve())
        read = [Path(p).resolve() for p in data["evidence_files"]]
        progress_md = (self.state_dir / "crews" / crew_id / "progress.md").resolve()
        self.assertEqual(read, [evidence.resolve(), progress_md])
        self.assertEqual(set(data["patterns"]), {"evidence", *LANGUAGES})
        for group, codes in data["patterns"].items():
            self.assertTrue(codes, group)
        self.assertIn("skipped_tests", data["patterns"]["evidence"])
        self.assertIn("go_skip", data["patterns"]["go"])

    def test_failure_payload_carries_the_report(self) -> None:
        data = self.cli_check({"x_test.go": "package x\nfunc T(t *testing.T) { " + GO_SKIP + "() }\n", "k.c": "int k;\n"}, expected_rc=1)
        for key in ("scanned", "unscanned", "evidence_files", "patterns", "warnings", "strict", "target"):
            self.assertIn(key, data)
        self.assertEqual(data["unscanned"], {".c": 1})
        self.assertTrue(data["warnings"])

    def test_empty_tree_warns_that_nothing_was_scanned(self) -> None:
        data = self.cli_check({"README.md": "# nothing\n"}, expected_rc=0)
        self.assertTrue(any(w.startswith("0 source files scanned") for w in data["warnings"]), data["warnings"])

    def test_evidence_findings_carry_a_line(self) -> None:
        log = self.root / "bad.log"
        log.write_text("build ok\nRan 0 tests in 0.000s\n", encoding="utf-8")
        data = self.cli_check({"app.py": "X = 1\n"}, "--evidence-log", str(log), expected_rc=1)
        self.assertEqual((data["findings"][0]["code"], data["findings"][0]["line"]), ("skipped_tests", 2))

    def test_unreadable_source_is_a_finding_not_a_scan(self) -> None:
        workdir = self.tree({"ok.py": "X = 1\n"})
        (workdir / "bad.py").write_bytes(b"X = '\xff\xfe'\n")
        report = scan(mode="development", target=workdir, evidence_paths=[])
        self.assertEqual([(f["code"], f["language"]) for f in report["findings"]], [("unreadable_file", "python")])
        self.assertTrue(report["findings"][0]["file"].endswith("bad.py"))
        self.assertEqual(report["scanned"]["python"], 1)

    def test_pattern_codes_by_mode(self) -> None:
        self.assertNotIn("non_stdlib_import", pattern_codes("development")["python"])
        self.assertIn("non_stdlib_import", pattern_codes("benchmark")["python"])
        self.assertIn("external_delegation", pattern_codes("demo")["evidence"])
        self.assertNotIn("external_delegation", pattern_codes("development")["evidence"])

    def test_engine_never_raises_and_orders_strict_findings_last(self) -> None:
        workdir = self.tree({"a.test.js": JS_SKIP + "('x', () => {});\n", "b.lua": "print(1)\n"})
        report = scan(mode="development", target=workdir, evidence_paths=[], strict=True)
        self.assertEqual([f["code"] for f in report["findings"]], ["js_skip", "unscanned_source"])
        self.assertEqual(report["unscanned"], {".lua": 1})


if __name__ == "__main__":
    unittest.main()
