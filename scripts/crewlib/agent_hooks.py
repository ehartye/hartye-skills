"""Cross-platform Claude Code PreToolUse hook runner for synced orchestration agents."""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import sys
from pathlib import Path
from typing import Any

# Support direct execution (`python -B path/to/_crew_hooks/agent_hooks.py --role ...`)
_HERE = Path(__file__).resolve()
for _candidate in (_HERE.parent, _HERE.parent.parent):
    if (_candidate / "crewlib").is_dir() and str(_candidate) not in sys.path:
        sys.path.insert(0, str(_candidate))

from crewlib.store import (  # noqa: E402
    force_utf8_stdio,
    is_contained_path,
    resolve_crewctl_home,
    resolve_state_dir,
)

READ_ONLY_ROLES = frozenset({
    "crew-explorer",
    "crew-critic",
    "crew-auditor",
    "crew-success-auditor",
    "cat-verifier",
    "cat-monitor",
})
ALL_HOOKED_ROLES = READ_ONLY_ROLES | frozenset({"crew-challenger", "cat-narrator"})

_WRITE_TOOLS = frozenset({"Write", "Edit", "MultiEdit", "NotebookEdit"})

_SUBSHELL_RE = re.compile(r"`|\$\(")

_MUTATING_CMDS = frozenset({
    "rm", "mv", "cp", "mkdir", "rmdir", "touch", "chmod", "chown", "chgrp",
    "dd", "truncate", "tee", "ln", "install", "mktemp",
    "set-content", "add-content", "out-file", "remove-item", "move-item",
    "copy-item", "new-item", "clear-content", "rename-item",
})

_MUTATING_GIT_SUBS = frozenset({
    "add", "am", "apply", "bisect", "branch", "checkout", "cherry-pick",
    "clean", "clone", "commit", "fetch", "init", "merge", "mv", "pull",
    "push", "rebase", "reset", "restore", "revert", "rm", "stash", "switch",
    "tag", "worktree",
})

_TEST_RUNNERS = frozenset({
    "pytest", "py.test", "unittest", "ruff", "mypy", "flake8", "black",
    "cargo", "npm", "npx", "pnpm", "yarn", "go", "ctest", "make", "just",
})

_READ_ONLY_CMDS = frozenset({
    "ls", "dir", "cat", "head", "tail", "rg", "grep", "egrep", "fgrep",
    "find", "wc", "sort", "uniq", "cut", "tr", "diff", "cmp",
    "stat", "file", "which", "where", "whereis", "pwd", "echo", "printf",
    "true", "false", "test", "[", "printenv", "uname", "hostname",
    "get-childitem", "get-content", "select-string", "get-item",
    "test-path", "resolve-path", "measure-object",
})

_PYTHON_EXES = frozenset({"python", "python3", "py"})

# Read-only crew roles that may run the repository's read-only gate script, and the one spelling
# they may use. The call is judged on its raw text, never on this hook's tokenizer (on Windows it
# splits touching quoted pieces that bash joins into one word), and that text must be exactly:
#   python[3][.exe] -B [./]scripts/repo_gate.py [--root SAFE] [--terms-file SAFE] [-h|--help]
# Words are separated by exactly one space, options come in this order, SAFE is one or more of
# A-Z a-z 0-9 _ . / : - (no quotes, backslashes, spaces, $ or glob/shell metacharacters), and the
# whole command holds only printable ASCII, spaces and newlines. cat-verifier and cat-monitor are
# not widened.
_REPO_GATE_ROLES = frozenset({"crew-explorer", "crew-critic", "crew-auditor", "crew-success-auditor"})
_REPO_GATE_SCRIPT = "scripts/repo_gate.py"
_REPO_GATE_FORM = (
    "python[3][.exe] -B [./]scripts/repo_gate.py [--root SAFE] [--terms-file SAFE] [-h|--help]"
)
_RG_SAFE = r"[A-Za-z0-9_./:-]+"
_REPO_GATE_RE = re.compile(
    rf"python(?:3)?(?:\.exe)? -B (?:\./)?scripts/repo_gate\.py"
    rf"(?: --root {_RG_SAFE})?(?: --terms-file {_RG_SAFE})?(?: -h| --help)?"
)
_TEST_FILE_RE = re.compile(
    r"^(?:test_[^/\\]+\.[^.]+|[^/\\]+_test\.[^.]+|[^/\\]+\.test\.[^.]+|[^/\\]+\.spec\.[^.]+|test\.[^.]+)$",
    re.IGNORECASE,
)
_DANGEROUS_FIND_FLAGS = frozenset({
    "-delete", "-exec", "-execdir", "-ok", "-okdir", "-fprint", "-fprint0", "-fls", "-fprintf",
})


# Inside double quotes bash treats a backslash as an escape only before these characters.
_DQUOTE_ESCAPABLE = frozenset({"$", "`", '"', "\\", "\n"})


def _strip_quotes_splits(cmd: str) -> list[str]:
    """Split shell command on &&, ||, ;, |, & (background), newline outside quotes.

    Quoting follows bash: a backslash outside quotes escapes the next character (so `\\'` is a
    literal quote, not the start of a quoted string); inside double quotes it escapes only
    `$`, backtick, `"`, backslash and newline; inside single quotes it is literal.
    """
    segments: list[str] = []
    cur: list[str] = []
    quote: str | None = None
    i = 0
    n = len(cmd)
    while i < n:
        ch = cmd[i]
        if quote:
            cur.append(ch)
            if ch == "\\" and quote == '"' and i + 1 < n and cmd[i + 1] in _DQUOTE_ESCAPABLE:
                i += 1
                cur.append(cmd[i])
            elif ch == quote:
                quote = None
            i += 1
            continue
        if ch == "\\" and i + 1 < n:
            cur.append(ch)
            cur.append(cmd[i + 1])
            i += 2
            continue
        if ch in ("'", '"'):
            quote = ch
            cur.append(ch)
            i += 1
            continue
        if cmd[i : i + 2] in ("&&", "||"):
            seg = "".join(cur).strip()
            if seg:
                segments.append(seg)
            cur = []
            i += 2
            continue
        if ch in (";", "|", "&", "\n"):
            seg = "".join(cur).strip()
            if seg:
                segments.append(seg)
            cur = []
            i += 1
            continue
        cur.append(ch)
        i += 1
    tail = "".join(cur).strip()
    if tail:
        segments.append(tail)
    return segments


def _has_unquoted_redirection(cmd: str) -> bool:
    """Detect unquoted shell operators that read-only hooks never allow.

    Output redirection (any unquoted `>`, so `>`, `>>`, `2>&1`, `&>` and `>(`), process
    substitution (`<(`), a background `&` (a lone `&`, not `&&`), and command substitution
    (backticks or `$(`, also inside double quotes). Plain input redirection (`<`, `<<`) only
    reads and stays allowed.
    """
    quote: str | None = None
    i = 0
    n = len(cmd)
    buf: list[str] = []
    while i < n:
        ch = cmd[i]
        if quote == "'":
            if ch == "'":
                quote = None
            i += 1
            continue
        if quote == '"':
            if ch == "\\" and i + 1 < n and cmd[i + 1] in _DQUOTE_ESCAPABLE:
                i += 2
                continue
            if ch == "`":
                return True
            if ch == "$" and i + 1 < n and cmd[i + 1] == "(":
                return True
            if ch == '"':
                quote = None
            i += 1
            continue
        # Outside quotes a backslash escapes the next character, quotes included: `\\'` is a
        # literal quote and must not make what follows look quoted.
        if ch == "\\" and i + 1 < n:
            i += 2
            continue
        if ch in ("'", '"'):
            quote = ch
            buf.append(" ")
            i += 1
            continue
        buf.append(ch)
        i += 1
    unquoted = "".join(buf)
    if _SUBSHELL_RE.search(unquoted):
        return True
    if "<(" in unquoted or re.search(r"(?<!&)&(?!&)", unquoted):
        return True
    return ">" in unquoted


def _tokenize(seg: str) -> list[str]:
    try:
        return shlex.split(seg, posix=(os.name != "nt"))
    except ValueError:
        return seg.split()


def _strip_token_quotes(tok: str) -> str:
    if len(tok) >= 2 and ((tok[0] == tok[-1] == '"') or (tok[0] == tok[-1] == "'")):
        return tok[1:-1]
    return tok


def _exe_stem(tok: str) -> str:
    exe = Path(_strip_token_quotes(tok).replace("\\", "/")).name.lower()
    return exe[:-4] if exe.endswith(".exe") else exe


def _parse_python_invocation(clean: list[str]) -> tuple[str, str, int]:
    """Return (kind, target, index) for python invocation tokens starting at index 0.

    kind is one of: 'code', 'module', 'script', 'interactive'.
    """
    i = 1
    while i < len(clean):
        tok = clean[i]
        if tok in {"-W", "-X", "--check-hash-based-pycs"}:
            i += 2
            continue
        if tok.startswith(("-W", "-X", "--check-hash-based-pycs=")):
            i += 1
            continue
        if tok == "--":
            i += 1
            if i < len(clean):
                return "script", clean[i], i
            return "interactive", "", i
        if tok in {"-c", "--command"} or tok.startswith("--command="):
            return "code", tok, i
        if tok.startswith("-") and not tok.startswith("--"):
            flags = tok[1:]
            if "c" in flags:
                return "code", tok, i
            if "m" in flags:
                m_pos = flags.index("m")
                if m_pos + 1 < len(flags):
                    return "module", flags[m_pos + 1 :], i
                mod = clean[i + 1] if i + 1 < len(clean) else ""
                return "module", mod, i + 1
            i += 1
            continue
        if tok.startswith("--"):
            i += 1
            continue
        return "script", tok, i
    return "interactive", "", len(clean)


_CREWCTL_PREFIX_FLAGS = frozenset({"--json", "-h", "--help"})


def _extract_crewctl_call(tokens: list[str]) -> tuple[str, str] | None:
    """Recognize direct crewctl/crewctl.py or `python [flags] crewctl.py ...` only."""
    if not tokens:
        return None
    clean = [_strip_token_quotes(t) for t in tokens]
    first_base = Path(clean[0].replace("\\", "/")).name.lower()
    if first_base.endswith(".exe"):
        first_base = first_base[:-4]

    rest_start = -1
    if first_base in {"crewctl.py", "crewctl"}:
        rest_start = 1
    elif first_base in _PYTHON_EXES:
        kind, target, idx = _parse_python_invocation(clean)
        if kind == "script":
            script_base = Path(target.replace("\\", "/")).name.lower()
            if script_base in {"crewctl.py", "crewctl"}:
                rest_start = idx + 1

    if rest_start < 0:
        return None

    args_only: list[str] = []
    skip_next = False
    for t in clean[rest_start:]:
        if skip_next:
            skip_next = False
            continue
        if t in {"--state-dir", "--lock-timeout"}:
            skip_next = True
            continue
        if t.startswith("--state-dir=") or t.startswith("--lock-timeout="):
            continue
        if t.startswith("-"):
            # Before the subcommand only crewctl's common options are valid. Anything else (an
            # abbreviation such as --state, or an unknown option that might take a value) could
            # shift which word crewctl sees as the subcommand, so the call is not recognized.
            if len(args_only) < 2 and t not in _CREWCTL_PREFIX_FLAGS:
                return "", ""
            continue
        args_only.append(t)
    grp = args_only[0] if len(args_only) >= 1 else ""
    sub = args_only[1] if len(args_only) >= 2 else ""
    return grp, sub


def _is_test_path(file_path: str, cwd: Path) -> bool:
    if not file_path or "%" in file_path or "\x00" in file_path:
        return False
    p = Path(file_path)
    cwd_res = cwd.resolve()
    resolved = (cwd_res / p).resolve() if not p.is_absolute() else p.resolve()

    crews_root = (resolve_state_dir(cwd=cwd_res) / "crews").resolve()
    if resolved.is_relative_to(crews_root):
        rel_crew = resolved.relative_to(crews_root)
        return len(rel_crew.parts) >= 2 and rel_crew.parts[1].lower() == "scratch"

    if not resolved.is_relative_to(cwd_res):
        return False

    rel = resolved.relative_to(cwd_res)
    parts_lower = [part.lower() for part in rel.parts]
    if not parts_lower:
        return False

    # Scratch directories inside cwd
    if len(parts_lower) >= 2 and parts_lower[0] == ".crew" and parts_lower[1] == "scratch":
        return True
    if len(parts_lower) >= 4 and parts_lower[0] == ".crewctl" and parts_lower[1] == "crews" and parts_lower[3] == "scratch":
        return True

    # Test directories
    if any(part in {"tests", "test"} for part in parts_lower[:-1]):
        return True
    if len(parts_lower) >= 2 and parts_lower[0] == "docs" and parts_lower[1] == "testing":
        return True

    return bool(_TEST_FILE_RE.match(resolved.name))


def _is_narrator_allowed_write(file_path: str, cwd: Path) -> bool:
    if not file_path:
        return False
    p = Path(file_path)
    abs_p = (cwd / p).resolve(strict=False) if not p.is_absolute() else p
    state_dir = resolve_state_dir(cwd=cwd)
    boards_root = (state_dir / "boards").resolve(strict=False)
    home_cat_tale = (resolve_crewctl_home() / "cat-tale").resolve(strict=False)

    resolved = is_contained_path(abs_p, [boards_root, home_cat_tale], strict=False, require_abs=True)
    if resolved is None:
        return False

    if resolved.is_relative_to(boards_root):
        try:
            rel = resolved.relative_to(boards_root)
        except ValueError:
            return False
        return len(rel.parts) == 2 and rel.parts[1] in {"view.json", "view.html", "prefs.md"}

    if resolved.is_relative_to(home_cat_tale):
        try:
            rel = resolved.relative_to(home_cat_tale)
        except ValueError:
            return False
        return len(rel.parts) == 1 and rel.parts[0] in {"default_prefs.md", "default_view.html"}

    return False


def _check_git_tokens(tokens: list[str], role: str, *, allow_mutating: bool = False) -> str | None:
    sub = ""
    rest_idx = len(tokens)
    i = 1
    while i < len(tokens):
        t = _strip_token_quotes(tokens[i])
        if t == "-c" or t.startswith("-c") or t == "--config-env" or t.startswith("--config-env="):
            return f"Role {role} forbids git config override {t!r}"
        if t in {"-C", "--git-dir", "--work-tree"}:
            i += 2
            continue
        if t.startswith(("-C", "--git-dir=", "--work-tree=")):
            i += 1
            continue
        if t.startswith("-"):
            i += 1
            continue
        sub = t.lower()
        rest_idx = i + 1
        break

    for arg in tokens[rest_idx:]:
        a = _strip_token_quotes(arg)
        if a == "--output" or a.startswith("--output="):
            return f"Role {role} forbids git --output file writes"

    if sub in _MUTATING_GIT_SUBS:
        return f"Role {role} forbids mutating git subcommand {sub!r}"
    if allow_mutating:
        return None
    if sub in {"status", "diff", "log", "show", "rev-parse", "ls-files", "grep", "blame", "describe"}:
        return None
    return f"Role {role} forbids git subcommand {sub!r}"


def _check_find_flags(tokens: list[str], role: str) -> str | None:
    for raw in tokens[1:]:
        t = _strip_token_quotes(raw).lower()
        if t in _DANGEROUS_FIND_FLAGS or t.startswith(("-exec", "-ok", "-fprint", "-fls")):
            return f"Role {role} forbids mutating find flag {t!r}"
    return None


def _has_unquoted_expansion(seg: str) -> bool:
    """True when the shell could rewrite a word of this segment before crewctl parses it.

    Follows bash quoting: nothing expands inside single quotes; `$` still expands inside double
    quotes; outside quotes `$`, brace expansion (`{`/`}`) and globs (`*`, `?`, `[`) can turn one
    word into other words, which could move a crewctl subcommand or option past this hook's
    allow-list. A backslash outside single quotes escapes the next character.
    """
    quote: str | None = None
    i = 0
    n = len(seg)
    while i < n:
        ch = seg[i]
        if quote == "'":
            if ch == "'":
                quote = None
            i += 1
            continue
        if ch == "\\" and i + 1 < n:
            i += 2
            continue
        if quote == '"':
            if ch == "$":
                return True
            if ch == '"':
                quote = None
            i += 1
            continue
        if ch in ("'", '"'):
            quote = ch
        elif ch in "${}*?[":
            return True
        i += 1
    return False


# A shell variable assignment as the leading word of a command: NAME=..., NAME+=... or
# NAME[...]=..., alone or before a command. A leading `NAME[` is matched whatever follows, since
# bash reads a subscript up to its `]` (spaces included) and no allowed command starts that way.
_LEADING_ASSIGNMENT_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(?:\[|\+?=)")


def _starts_with_assignment(seg: str) -> bool:
    """True when bash would read the segment's first word as a variable assignment.

    Judged on raw text: an assignment's name must be unquoted, so a quoted first word
    (`"PATH=evil"`) is a command name and is left to the allow-list. Bash removes a
    backslash-newline before it reads words, so those are dropped first.
    """
    return _LEADING_ASSIGNMENT_RE.match(seg.replace("\\\n", "").lstrip(" \t")) is not None


# A word that is an assignment once bash removes its quoting (`X\=/ls`, `"X=/crewctl.py"` as the
# POSIX tokenizer reads it). Matched on dequoted text, so it also catches command names that
# only look like assignments; none is an allowed command.
_ASSIGNMENT_WORD_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(?:\[.*\])?\+?=.*", re.DOTALL)

# A redirection as the first word of a segment (`<f`, `0<<<x`, `{fd}<f`). Bash allows
# redirections before assignments and the command word, so what follows is no longer the word
# this hook judges. Output forms never get this far (any unquoted `>` or `&` is denied).
_LEADING_REDIRECTION_RE = re.compile(r"(?:[0-9]*|\{[^}]*\})<")


def _starts_with_redirection(seg: str) -> bool:
    return _LEADING_REDIRECTION_RE.match(seg.replace("\\\n", "").lstrip(" \t")) is not None


def _has_named_fd_redirection(seg: str) -> bool:
    """True when an unquoted `}` touches a following `<`: `{NAME}<...` assigns NAME a new fd.

    Bash reads `{NAME}<f`, `{NAME}<<<x` and `{NAME}<>f` as redirections that store the file
    descriptor number in NAME (`true {PATH}<<<x` sets PATH=10). Output and `&` forms are denied
    earlier. Any unquoted `}<` is denied, which also covers brace-expansion words before `<`,
    including when backslash-newline line continuations sit between them.
    """
    quote: str | None = None
    prev = ""
    i = 0
    n = len(seg)
    while i < n:
        ch = seg[i]
        if quote == "'":
            if ch == "'":
                quote = None
            prev = ""
            i += 1
            continue
        if quote == '"':
            if ch == "\\" and i + 1 < n and seg[i + 1] in _DQUOTE_ESCAPABLE:
                i += 2
            else:
                if ch == '"':
                    quote = None
                i += 1
            prev = ""
            continue
        if ch == "\\" and i + 1 < n:
            # Bash removes a backslash-newline before it reads words, so `}` + `\` + newline +
            # `<` is still `}<`: skip the pair and keep prev.
            if seg[i + 1] != "\n":
                prev = ""
            i += 2
            continue
        if ch in ("'", '"'):
            quote = ch
            prev = ""
            i += 1
            continue
        if ch == "<" and prev == "}":
            return True
        prev = ch
        i += 1
    return False


# Characters after which an unquoted `#` starts a word, and so a comment: bash's metacharacters
# (blank, newline and `;&|()<>`). At the start of the command `#` also starts a comment.
_COMMENT_WORD_BREAKS = frozenset(" \t\n;&|()<>")

# The only `${...}` bodies a read-only role may expand: a plain name, optionally with a literal
# subscript (`${HOME}`, `${PIPESTATUS[0]}`, `${a[@]}`). Every other body can run arithmetic
# (`${a[i++]}`, `${X:0:i++}`) or assign (`${X:=v}`, `${X=v}`, `${a[X=1]}`).
_PLAIN_PARAM_BODY_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(?:\[(?:[0-9]+|@|\*)\])?")


def _skip_line_continuations(cmd: str, j: int) -> int:
    """Index of the first character at or after j that is not part of a backslash-newline."""
    while cmd.startswith("\\\n", j):
        j += 2
    return j


def _comment_or_expansion_reason(role: str, command: str) -> str | None:
    """Judge the whole command, before it is split, for forms the splitter cannot follow.

    Walks the command with bash's quoting (single quotes, double quotes, backslash; a
    backslash-newline is removed wherever bash removes it, outside single quotes) and denies at
    the first of:
    - `$'...'` (ANSI-C quoting), unquoted: a backslash escapes `'` inside it, so `$'\\''` stays
      open where plain single quotes close, and every later check would split the command
      differently from bash. Up to the first `$'` the plain quoting model matches bash, so
      stopping there keeps this scan sound. Inside double quotes `$'` is literal text.
    - a `#` that starts a word outside quotes: bash ignores the rest of the line as a comment,
      so a quote after it (`ls #'`) opens nothing, while the splitter would read one.
    - `$[...]` arithmetic, unquoted or inside double quotes, which can assign (`$[PATH=0]`).
    - `${...}` other than `${NAME}` or `${NAME[N]}` (N digits, @ or *), unquoted or inside
      double quotes: `${X:=v}`, `${X=v}`, `${a[PATH=0]}`, `${a[i++]}` and substring offsets
      such as `${X:0:i++}` assign.
    - `$(`, unquoted or inside double quotes: command substitution and `$((...))` arithmetic.
      The plain spelling is denied earlier; this catches a backslash-newline after the `$`
      inside double quotes (`"$` + backslash-newline + `(rm -rf build)"`), which that check
      reads as plain text.
    """
    quote: str | None = None
    at_word_start = True
    i = 0
    n = len(command)
    while i < n:
        ch = command[i]
        if quote == "'":
            if ch == "'":
                quote = None
            i += 1
            continue
        if ch == "\\" and i + 1 < n:
            if command[i + 1] == "\n":
                # Removed by bash before it reads words: the word-start state is unchanged.
                i += 2
                continue
            if quote is None or command[i + 1] in _DQUOTE_ESCAPABLE:
                at_word_start = False
                i += 2
                continue
        if ch == "$":
            j = _skip_line_continuations(command, i + 1)
            nxt = command[j] if j < n else ""
            if nxt == "'" and quote is None:
                return (
                    f"Role {role} forbids $'...' (ANSI-C) quoting; use plain single or double quotes"
                )
            if nxt == "(":
                return (
                    f"Role {role} forbids command substitution and $((...)) arithmetic, also "
                    "with a backslash-newline after the $"
                )
            if nxt == "[":
                return (
                    f"Role {role} forbids $[...] arithmetic expansion, which can assign a shell "
                    "variable"
                )
            if nxt == "{":
                end = command.find("}", j + 1)
                body = command[j + 1 : end].replace("\\\n", "") if end >= 0 else ""
                if end < 0 or not _PLAIN_PARAM_BODY_RE.fullmatch(body):
                    return (
                        f"Role {role} forbids ${{...}} expansions other than ${{NAME}} and "
                        "${NAME[N]} (N digits, @ or *): forms such as ${X:=v}, ${a[X=1]} and "
                        "${a[i++]} assign a shell variable"
                    )
                at_word_start = False
                i = end + 1
                continue
        if quote == '"':
            if ch == '"':
                quote = None
            i += 1
            continue
        if ch == "#" and at_word_start:
            return (
                f"Role {role} forbids shell comments (an unquoted # that starts a word); quote a "
                "literal # or leave the comment out"
            )
        if ch in ("'", '"'):
            quote = ch
        at_word_start = ch in _COMMENT_WORD_BREAKS
        i += 1
    return None


def _word_stem(word: str) -> str:
    """Executable stem of a word already dequoted as bash passes it (no further quote removal)."""
    exe = Path(word.replace("\\", "/")).name.lower()
    return exe[:-4] if exe.endswith(".exe") else exe


def _bash_words(seg: str) -> list[tuple[str, bool]]:
    """Split a segment into words as bash reads them: (text with quoting removed, unsafe).

    unsafe is True when the word holds something bash could rewrite or treat specially before
    the command sees it: `$` or a backtick outside single quotes, or an unquoted brace, glob
    character, redirection or other operator character.
    """
    return [(text, unsafe) for text, unsafe, _ in _bash_words_detail(seg)]


def _bash_words_detail(seg: str) -> list[tuple[str, bool, bool]]:
    """_bash_words plus a third flag, expands: the word's text can come from outside it.

    expands is True for `$` or a backtick outside single quotes, an unquoted glob `*` or `?`,
    and an unquoted `~` that starts the word (`~+` is $PWD). Unlike unsafe it ignores operator
    characters such as the closing `]` of `[ ... ]` or a standalone `!`.
    """
    words: list[tuple[str, bool, bool]] = []
    cur: list[str] = []
    in_word = False
    unsafe = False
    expands = False
    quote: str | None = None
    i = 0
    n = len(seg)
    while i < n:
        ch = seg[i]
        if quote == "'":
            if ch == "'":
                quote = None
            else:
                cur.append(ch)
            i += 1
            continue
        if quote == '"':
            if ch == "\\" and i + 1 < n and seg[i + 1] in _DQUOTE_ESCAPABLE:
                if seg[i + 1] != "\n":
                    cur.append(seg[i + 1])
                i += 2
                continue
            if ch == '"':
                quote = None
            else:
                if ch in "$`":
                    unsafe = True
                    expands = True
                cur.append(ch)
            i += 1
            continue
        if ch == "\\" and i + 1 < n:
            if seg[i + 1] != "\n":
                in_word = True
                cur.append(seg[i + 1])
            i += 2
            continue
        if ch in " \t\n":
            if in_word:
                words.append(("".join(cur), unsafe, expands))
            cur = []
            in_word = False
            unsafe = False
            expands = False
            i += 1
            continue
        if ch == "~" and not in_word:
            expands = True
        in_word = True
        if ch in ("'", '"'):
            quote = ch
        else:
            if ch in "$`{}*?[]<>()&|;!":
                unsafe = True
            if ch in "$`*?":
                expands = True
            cur.append(ch)
        i += 1
    if in_word:
        words.append(("".join(cur), unsafe, expands))
    return words


# A printf `%n` directive (flags, width, precision and length modifiers allowed before the n)
# stores a character count into the variable named by its argument. Judged after `%%` pairs are
# removed, left to right as printf reads them.
_PRINTF_N_RE = re.compile(r"%[^%A-Za-z]*[hlLqjzt]*n")


def _printf_assigns(seg: str) -> bool:
    """True when printf could assign a shell variable instead of only printing.

    Judged on the words bash passes. printf takes options from its first argument: an option word
    other than `--` (`-v`, `-vNAME`, `"-v"`, `\\-v`, `""-v`) is denied. The format (the first
    argument, or the one after `--`) is denied when it holds a `%n` directive, which stores a
    count into the variable its argument names. Either word is also denied when bash could
    rewrite it (`$`, braces, globs) or a redirection comes before it, which hides what printf
    receives.
    """
    words = _bash_words(seg)
    if len(words) < 2:
        return False
    arg, unsafe = words[1]
    if unsafe or (arg.startswith("-") and arg != "--"):
        return True
    if arg == "--":
        if len(words) < 3:
            return False
        arg, unsafe = words[2]
        if unsafe:
            return True
    return _PRINTF_N_RE.search(arg.replace("%%", "")) is not None


def _check_repo_gate_call(role: str, command: str, seg: str) -> str | None:
    """Judge a segment that names repo_gate.py against the one spelling the roles may use.

    See _REPO_GATE_RE. Two checks decide, both on raw text:
    - The whole command, untrimmed, holds only printable ASCII (0x20-0x7E) and newlines. The
      segment arrives trimmed with str.strip(), which also drops Unicode spaces and control
      characters that bash keeps inside a word (`scripts/repo_gate.py` + U+00A0 names another
      file), so the check runs on the command, which contains every character of every segment.
      A newline is the separator bash and this hook both split on; it can sit inside a segment
      only within quotes, which the pattern rejects. Tab and CR are denied.
    - The trimmed segment fullmatches the pattern. After the first check the only characters
      str.strip() can have removed are plain spaces and newlines around the segment; bash reads
      those as word or command separators, never as part of a word, so accepting them changes no
      word bash passes.
    The other reasons below only make a denial clearer.
    """
    if any(not (" " <= ch <= "~" or ch == "\n") for ch in command):
        return (
            f"Role {role} permits {_REPO_GATE_SCRIPT} only in a command of printable ASCII "
            "characters, spaces and newlines"
        )
    if _REPO_GATE_RE.fullmatch(seg):
        return None
    if _has_unquoted_expansion(seg):
        return (
            f"Role {role} forbids shell expansion ($, braces, globs) in {_REPO_GATE_SCRIPT} calls; "
            "write arguments literally"
        )
    return (
        f"Role {role} permits the repo gate only as `{_REPO_GATE_FORM}` from the workdir: single "
        "spaces, options in that order, SAFE = letters, digits and _ . / : - (no quotes)"
    )


def _check_read_only_bash(role: str, command: str) -> str | None:
    if not command.strip():
        return "Empty command is not allowed"
    if "\r" in command:
        # Git Bash deletes every carriage return before it parses, even inside single quotes,
        # so `$` + CR + `[X=1]` is `$[X=1]` and `ls ` + CR + `#'` starts a comment; every check
        # below would read the CR as part of a word. No documented command holds one.
        return (
            f"Role {role} forbids carriage returns (CR) in Bash commands; Git Bash removes them "
            "before it parses, which changes what the command runs (send LF line endings)"
        )
    if _has_unquoted_redirection(command):
        return (
            f"Role {role} forbids output redirection, background &, and command or process "
            "substitution"
        )
    # Comments and $'...' quoting are judged before splitting: the splitter knows neither, so
    # `ls #'` + newline + `rm -rf build` + newline + `ls #'` would look like one quoted segment.
    reason = _comment_or_expansion_reason(role, command)
    if reason:
        return reason

    segments = _strip_quotes_splits(command)
    if not segments:
        return "Empty command is not allowed"

    for seg in segments:
        # A leading assignment changes what the rest of the command, or every later command,
        # runs: `PATH=evil; ls` runs evil/ls, and APPDATA or PYTHONPATH make python load other
        # code. Read-only roles get none, alone or as a prefix (no documented command needs one).
        assignment_reason = (
            f"Role {role} forbids shell variable assignments (NAME=value, NAME+=value, "
            "NAME[i]=value), alone or before a command"
        )
        if _starts_with_redirection(seg):
            return (
                f"Role {role} forbids a redirection before the command word; write `cmd < file`"
            )
        if _starts_with_assignment(seg):
            return assignment_reason
        if _has_named_fd_redirection(seg):
            return (
                f"Role {role} forbids named file-descriptor redirections ({{NAME}}<...), which "
                "assign a shell variable"
            )
        tokens = _tokenize(seg)
        words = _bash_words(seg)
        if not tokens or not words:
            return "Empty command segment is not allowed"
        # The command word is judged as bash reads it. A word that is an assignment once its
        # quoting is removed is denied on every tokenizer, and the platform tokenizer must name
        # the same executable as bash (on Windows `map\file` is one token ending in `file`,
        # while bash runs the mapfile builtin).
        first = words[0][0]
        if _ASSIGNMENT_WORD_RE.fullmatch(first) or _ASSIGNMENT_WORD_RE.fullmatch(
            _strip_token_quotes(tokens[0])
        ):
            return assignment_reason
        if _word_stem(first) != _exe_stem(tokens[0]):
            return (
                f"Role {role} forbids a command word that bash reads as {_word_stem(first)!r} but "
                f"this hook reads as {_exe_stem(tokens[0])!r} (unquoted backslash or quotes inside "
                "the word)"
            )

        crew_call = _extract_crewctl_call(tokens)
        if crew_call is not None:
            if _has_unquoted_expansion(seg):
                return (
                    f"Role {role} forbids shell expansion ($, braces, globs) in crewctl calls; "
                    "write arguments literally (single-quote text that contains $)"
                )
            grp, sub = crew_call
            if role == "cat-monitor":
                if grp != "board" or sub not in {"read", "wait", "post", "activity"}:
                    return f"cat-monitor only allows crewctl board {{read,wait,post,activity}}, got {grp} {sub}"
                continue
            if grp == "board" and sub in {"post", "read", "wait", "state", "snapshot", "activity"}:
                continue
            if grp == "crew" and sub in {"status", "artifact", "integrity-check"}:
                if sub == "artifact" and any(
                    _strip_token_quotes(t).startswith(("--write", "--update-status")) for t in tokens
                ):
                    return f"Role {role} cannot mutate crew artifacts"
                if sub == "integrity-check" and role in {"crew-explorer", "crew-critic"}:
                    return f"Role {role} cannot run integrity-check"
                continue
            return f"Role {role} cannot run crewctl {grp} {sub}"

        exe = _exe_stem(tokens[0])

        if exe in _MUTATING_CMDS:
            return f"Role {role} forbids mutating command {exe!r}"

        if exe == "sed" and any(_strip_token_quotes(t).startswith("-i") for t in tokens[1:]):
            return f"Role {role} forbids in-place sed -i"
        if exe == "perl" and any(_strip_token_quotes(t).startswith("-i") for t in tokens[1:]):
            return f"Role {role} forbids in-place perl -i"

        if exe == "git":
            err = _check_git_tokens(tokens, role)
            if err:
                return err
            continue

        if exe in _PYTHON_EXES:
            if role == "cat-monitor":
                return "cat-monitor forbids test runners and arbitrary python execution"
            clean = [_strip_token_quotes(t) for t in tokens]
            kind, target, _ = _parse_python_invocation(clean)
            if kind == "code":
                return f"Role {role} forbids inline python -c execution"
            if kind == "module" and target in {"unittest", "pytest", "py_compile", "compileall"}:
                continue
            script_base = Path(target.replace("\\", "/")).name if kind == "script" else ""
            if script_base == "audit_scan.py":
                continue
            if role in _REPO_GATE_ROLES:
                if _REPO_GATE_RE.fullmatch(seg) or script_base == "repo_gate.py":
                    err = _check_repo_gate_call(role, command, seg)
                    if err:
                        return err
                    continue
                return f"Role {role} only permits python -m unittest/pytest, audit_scan.py and {_REPO_GATE_SCRIPT}"
            return f"Role {role} only permits python -m unittest/pytest/audit_scan.py"

        if exe in _TEST_RUNNERS:
            if role == "cat-monitor":
                return f"cat-monitor forbids test/build runner {exe!r}"
            if role in {"crew-auditor", "crew-success-auditor", "cat-verifier", "crew-critic", "crew-explorer"}:
                if exe == "cargo" and len(tokens) > 1 and _strip_token_quotes(tokens[1]).lower() not in {"test", "check", "clippy"}:
                    return f"Role {role} only allows cargo test/check/clippy"
                if exe == "npm" and len(tokens) > 1 and _strip_token_quotes(tokens[1]).lower() not in {"test", "run"}:
                    return f"Role {role} only allows npm test/run"
                if exe == "go" and len(tokens) > 1 and _strip_token_quotes(tokens[1]).lower() not in {"test", "vet"}:
                    return f"Role {role} only allows go test/vet"
                continue

        if exe in _READ_ONLY_CMDS:
            if exe == "find":
                err = _check_find_flags(tokens, role)
                if err:
                    return err
            if exe in {"test", "["} and any(
                "[" in word or expands for word, _, expands in _bash_words_detail(seg)[1:]
            ):
                # `test -v 'a[X=1]'` evaluates the subscript as arithmetic, which assigns. Judged
                # on the words bash passes, so quoting or escaping cannot hide the `[`, and an
                # argument bash fills in (`test -v $_` after `echo 'a[PATH=0]'`, a glob such as
                # `a?X=1?`, `~+`) is denied because its text is not known here.
                return (
                    f"Role {role} forbids test or [ arguments that hold a [ or an expansion ($, "
                    "backtick, unquoted * ? or leading ~): test -v 'a[X=1]' evaluates the "
                    "subscript and assigns a shell variable"
                )
            if exe == "printf" and _printf_assigns(seg):
                return (
                    f"Role {role} forbids printf -v and %n (both assign a shell variable), other "
                    "printf options, and expansion or redirection before or in printf's format"
                )
            continue

        return f"Role {role} does not allow Bash command {exe!r}"

    return None


def _check_narrator_bash(command: str) -> str | None:
    if not command.strip():
        return "Empty command is not allowed"
    if _has_unquoted_redirection(command):
        return "cat-narrator forbids output redirection, background &, and command or process substitution"
    segments = _strip_quotes_splits(command)
    if len(segments) != 1:
        return "cat-narrator allows only a single crewctl command without chaining"
    tokens = _tokenize(segments[0])
    crew_call = _extract_crewctl_call(tokens)
    if crew_call is None:
        return "cat-narrator Bash is restricted solely to crewctl board commands"
    grp, sub = crew_call
    if grp != "board" or sub not in {"read", "wait", "view", "narrator-files", "snapshot"}:
        return f"cat-narrator forbids crewctl {grp} {sub}; allowed: board {{read,wait,view,narrator-files,snapshot}}"
    return None


def _check_challenger_bash(command: str, cwd: Path) -> str | None:
    if not command.strip():
        return "Empty command is not allowed"
    if _has_unquoted_redirection(command):
        return "crew-challenger forbids output redirection, background &, and command or process substitution in Bash"
    segments = _strip_quotes_splits(command)
    if not segments:
        return "Empty command is not allowed"
    for seg in segments:
        tokens = _tokenize(seg)
        if not tokens:
            continue
        while tokens and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=.*", tokens[0]):
            tokens = tokens[1:]
        if not tokens:
            continue
        if _extract_crewctl_call(tokens) is not None:
            continue
        exe = _exe_stem(tokens[0])
        if exe == "git":
            err = _check_git_tokens(tokens, "crew-challenger")
            if err:
                return err
            continue
        if exe in _PYTHON_EXES:
            clean = [_strip_token_quotes(t) for t in tokens]
            kind, target, _ = _parse_python_invocation(clean)
            if kind == "code":
                return "crew-challenger forbids inline python -c execution"
            if kind == "module" and target in {"unittest", "pytest", "py_compile", "compileall"}:
                continue
            if kind == "script" and (
                _is_test_path(target, cwd) or Path(target.replace("\\", "/")).name == "audit_scan.py"
            ):
                continue
            return f"crew-challenger forbids running non-test python target {target!r}"
        if exe in _TEST_RUNNERS:
            continue
        if exe in _READ_ONLY_CMDS:
            if exe == "find":
                err = _check_find_flags(tokens, "crew-challenger")
                if err:
                    return err
            continue
        if exe in {"rm", "rmdir", "touch", "mkdir", "mv", "cp"}:
            paths = [_strip_token_quotes(t) for t in tokens[1:] if not _strip_token_quotes(t).startswith("-")]
            if not paths:
                return f"crew-challenger forbids {exe} without explicit test/scratch path"
            for p in paths:
                if not _is_test_path(p, cwd):
                    return f"crew-challenger forbids {exe} on non-test/non-scratch path {p!r}"
            continue
        return f"crew-challenger does not allow Bash command {exe!r}"
    return None


def evaluate_hook(role: str, payload: dict[str, Any]) -> tuple[bool, str]:
    """Return (allowed, reason)."""
    if role not in ALL_HOOKED_ROLES:
        return False, f"Unknown hook role {role!r}"

    tool_name = str(payload.get("tool_name") or "")
    tool_input = payload.get("tool_input") if isinstance(payload.get("tool_input"), dict) else {}
    cwd_raw = payload.get("cwd")
    cwd = Path(str(cwd_raw)).expanduser().resolve() if cwd_raw else Path.cwd().resolve()

    if role in READ_ONLY_ROLES:
        if tool_name in _WRITE_TOOLS:
            return False, f"Role {role} is read-only and cannot invoke {tool_name}"
        if tool_name == "Bash":
            reason = _check_read_only_bash(role, str(tool_input.get("command") or ""))
            return (reason is None, reason or "")
        return True, ""

    if role == "crew-challenger":
        if tool_name in _WRITE_TOOLS:
            target = str(tool_input.get("file_path") or tool_input.get("notebook_path") or "")
            if not _is_test_path(target, cwd):
                return False, f"crew-challenger can only write test or scratch files, blocked: {target!r}"
            return True, ""
        if tool_name == "Bash":
            reason = _check_challenger_bash(str(tool_input.get("command") or ""), cwd)
            return (reason is None, reason or "")
        return True, ""

    if role == "cat-narrator":
        if tool_name in _WRITE_TOOLS:
            target = str(tool_input.get("file_path") or tool_input.get("notebook_path") or "")
            if not _is_narrator_allowed_write(target, cwd):
                return False, f"cat-narrator can only write view.json/view.html/prefs.md or cat-tale defaults, blocked: {target!r}"
            return True, ""
        if tool_name == "Bash":
            reason = _check_narrator_bash(str(tool_input.get("command") or ""))
            return (reason is None, reason or "")
        return True, ""

    return False, f"Unhandled role {role!r}"


def main(argv: list[str] | None = None) -> int:
    # The hook payload on stdin is UTF-8 JSON; decode it and write reasons as UTF-8 whatever the
    # console code page, so non-ASCII paths are judged and reported as given.
    force_utf8_stdio()
    parser = argparse.ArgumentParser(description="PreToolUse hook guard for synced crew/cat agents.")
    parser.add_argument("--role", required=True, choices=sorted(ALL_HOOKED_ROLES))
    args = parser.parse_args(argv)

    raw_stdin = sys.stdin.read()
    try:
        payload = json.loads(raw_stdin) if raw_stdin.strip() else {}
    except json.JSONDecodeError as exc:
        reason = f"Invalid hook JSON on stdin: {exc}"
        out = {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": reason,
            }
        }
        print(json.dumps(out))
        print(reason, file=sys.stderr)
        return 2

    allowed, reason = evaluate_hook(args.role, payload if isinstance(payload, dict) else {})
    if not allowed:
        out = {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": reason,
            }
        }
        print(json.dumps(out))
        print(reason, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
