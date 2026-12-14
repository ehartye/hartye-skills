"""Regression tests for orchestration parity hygiene and frontmatter safety.

Stdlib-only (no PyYAML) so CI can run these checks directly under Python >= 3.14:
1. Every skills/*/SKILL.md and agents/*.md has valid `---` frontmatter delimiters
   and no unquoted single-line scalar containing `: ` (catching the cat-tale /
   cat-watch YAML mapping-in-scalar bug).
2. All 12 agents/*.md contain zero hook/sync keys or template tokens.
3. scripts/crewlib/agent_hooks.py and scripts/crewlib/agents_sync.py are absent.
4. scripts/crewctl.py --help exposes `{crew,board}` only and `crewctl.py agents`
   fails with exit code 2.
"""

from __future__ import annotations

import re
import subprocess
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CREWCTL = REPO_ROOT / "scripts" / "crewctl.py"

FORBIDDEN_AGENT_TOKENS = (
    "hooks:",
    "PreToolUse",
    "permissionMode:",
    "__CREW_HOOK_RUNNER__",
    "__CREWCTL_CMD__",
)


def _extract_frontmatter(text: str, path: Path) -> list[tuple[int, str]]:
    """Return [(1-based line_no, line)] for YAML frontmatter or raise AssertionError."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise AssertionError(f"{path}: missing opening '---' frontmatter delimiter")
    fm: list[tuple[int, str]] = []
    for idx, line in enumerate(lines[1:], start=2):
        if line.strip() == "---":
            return fm
        fm.append((idx, line))
    raise AssertionError(f"{path}: missing closing '---' frontmatter delimiter")


def _find_unquoted_colon_space_scalars(text: str, path: Path) -> list[str]:
    """Detect unquoted single-line YAML scalar values containing `: `."""
    fm = _extract_frontmatter(text, path)
    errors: list[str] = []
    in_block_scalar = False
    block_indent = 0

    for line_no, line in fm:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue

        indent = len(line) - len(line.lstrip(" "))
        if in_block_scalar:
            if indent > block_indent:
                continue
            in_block_scalar = False

        if stripped.startswith("- "):
            item_val = stripped[2:].strip()
            if item_val and not item_val.startswith(('"', "'", "[", "{")) and ": " in item_val:
                errors.append(f"{path}:{line_no}: unquoted list scalar contains ': ': {line}")
            continue

        match = re.match(r"^([A-Za-z0-9_.-]+)\s*:(.*)$", stripped)
        if not match:
            continue

        key, raw_val = match.group(1), match.group(2).strip()
        if not raw_val:
            continue
        if raw_val[0] in ("|", ">"):
            in_block_scalar = True
            block_indent = indent
            continue
        if raw_val.startswith(('"', "'")):
            quote = raw_val[0]
            if len(raw_val) < 2 or not raw_val.endswith(quote):
                errors.append(f"{path}:{line_no}: unterminated quoted scalar for '{key}'")
            continue
        if raw_val.startswith(("[", "{")):
            continue

        if ": " in raw_val:
            errors.append(
                f"{path}:{line_no}: unquoted scalar for '{key}' contains ': ' "
                f"(quote the value to keep valid YAML): {raw_val}"
            )

    return errors


class OrchestrationParityHygieneTests(unittest.TestCase):
    def test_frontmatter_delimiters_and_quoted_colon_space_scalars(self) -> None:
        skill_files = sorted((REPO_ROOT / "skills").glob("*/SKILL.md"))
        agent_files = sorted((REPO_ROOT / "agents").glob("*.md"))
        self.assertGreater(len(skill_files), 0)
        self.assertEqual(len(agent_files), 12)

        all_errors: list[str] = []
        for md_path in skill_files + agent_files:
            text = md_path.read_text(encoding="utf-8")
            all_errors.extend(_find_unquoted_colon_space_scalars(text, md_path))

        self.assertEqual(all_errors, [], "\n".join(all_errors))

    def test_unquoted_colon_space_detector_catches_regression(self) -> None:
        bad_frontmatter = (
            "---\n"
            "name: cat-watch\n"
            "when_to_use: Use ONLY when named @monitor. Coordinators: do not load.\n"
            "---\n"
        )
        errors = _find_unquoted_colon_space_scalars(bad_frontmatter, Path("synthetic.md"))
        self.assertEqual(len(errors), 1)
        self.assertIn("when_to_use", errors[0])

    def test_agents_have_no_hook_or_sync_tokens(self) -> None:
        agent_files = sorted((REPO_ROOT / "agents").glob("*.md"))
        self.assertEqual(len(agent_files), 12)

        hits: list[str] = []
        for agent_path in agent_files:
            text = agent_path.read_text(encoding="utf-8")
            for token in FORBIDDEN_AGENT_TOKENS:
                if token in text:
                    hits.append(f"{agent_path.name}: contains forbidden token {token!r}")

        self.assertEqual(hits, [], "\n".join(hits))

    def test_removed_hook_and_sync_modules_do_not_exist(self) -> None:
        self.assertFalse((REPO_ROOT / "scripts" / "crewlib" / "agent_hooks.py").exists())
        self.assertFalse((REPO_ROOT / "scripts" / "crewlib" / "agents_sync.py").exists())

    def test_crewctl_cli_surface_excludes_agents_subcommand(self) -> None:
        help_proc = subprocess.run(
            [sys.executable, "-B", str(CREWCTL), "--help"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(help_proc.returncode, 0, help_proc.stderr)
        self.assertIn("{crew,board}", help_proc.stdout)
        self.assertNotIn("{crew,board,agents}", help_proc.stdout)

        agents_proc = subprocess.run(
            [sys.executable, "-B", str(CREWCTL), "agents"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(agents_proc.returncode, 2)
        self.assertIn("invalid choice: 'agents'", agents_proc.stderr)

    def test_read_only_role_tool_scoping(self) -> None:
        def _parse_frontmatter_map(path: Path) -> dict[str, list[str]]:
            fm = _extract_frontmatter(path.read_text(encoding="utf-8"), path)
            out: dict[str, list[str]] = {}
            for _, line in fm:
                m = re.match(r"^(tools|disallowedTools)\s*:\s*(.+)$", line.strip())
                if m:
                    out[m.group(1)] = [item.strip() for item in m.group(2).split(",") if item.strip()]
            return out

        explorer_path = REPO_ROOT / "agents" / "crew-explorer.md"
        explorer_text = explorer_path.read_text(encoding="utf-8")
        explorer_fm = _parse_frontmatter_map(explorer_path)
        self.assertEqual(explorer_fm.get("tools"), ["Read", "Glob", "Grep"])
        self.assertNotIn("Bash", explorer_fm.get("tools", []))
        self.assertTrue({"Write", "Edit", "Bash"}.issubset(set(explorer_fm.get("disallowedTools", []))))
        self.assertNotIn("crewctl", explorer_text)

        for name in (
            "crew-critic.md",
            "crew-auditor.md",
            "crew-success-auditor.md",
            "cat-verifier.md",
            "cat-monitor.md",
        ):
            fm = _parse_frontmatter_map(REPO_ROOT / "agents" / name)
            self.assertIn("Bash", fm.get("tools", []), f"{name} must retain Bash")
            self.assertTrue(
                {"Write", "Edit"}.issubset(set(fm.get("disallowedTools", []))),
                f"{name} must disallow Write and Edit",
            )

        for name in ("crew-worker.md", "crew-challenger.md"):
            fm = _parse_frontmatter_map(REPO_ROOT / "agents" / name)
            self.assertNotIn("Agent", fm.get("tools", []), f"{name} must not expose Agent")
            self.assertNotIn("SendMessage", fm.get("tools", []), f"{name} must not expose SendMessage")

        for name in ("cat-worker.md", "crew-orchestrator.md", "crew-sentinel.md"):
            fm = _parse_frontmatter_map(REPO_ROOT / "agents" / name)
            self.assertIn("Agent", fm.get("tools", []), f"{name} must expose Agent")
            self.assertIn("SendMessage", fm.get("tools", []), f"{name} must expose SendMessage")

    def test_claude_md_and_agents_md_mirror_strict_parity_decision(self) -> None:
        claude_text = (REPO_ROOT / "CLAUDE.md").read_text(encoding="utf-8")
        agents_text = (REPO_ROOT / "AGENTS.md").read_text(encoding="utf-8")

        for label, text in (("CLAUDE.md", claude_text), ("AGENTS.md", agents_text)):
            flat = re.sub(r"\s+", " ", text)
            self.assertIn("### Orchestration Suite Exception", text, label)
            self.assertIn("Deliberate strict parity", flat, label)
            self.assertIn("agent verbiage and guidance", flat, label)
            self.assertIn("skill verbiage, guidance, and references", flat, label)
            self.assertIn("tool access and permissions", flat, label)
            self.assertIn("challenge", flat.lower(), label)

        norm_agents = agents_text.replace(
            "# AGENTS.md — hartye-skills\n\n> Mirrors `CLAUDE.md` for tools that read `AGENTS.md`. Change `CLAUDE.md` first, then copy the change here.\n",
            "# CLAUDE.md — hartye-skills\n",
            1,
        ).replace("project's `AGENTS.md`, not here.", "project's `CLAUDE.md`, not here.", 1)
        self.assertEqual(claude_text, norm_agents)


if __name__ == "__main__":
    unittest.main()
