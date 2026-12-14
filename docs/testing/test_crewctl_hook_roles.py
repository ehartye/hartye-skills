"""Black-box tests: read-only role hooks allow the crewctl reads those roles need, and no writes.

Most cases are judged in-process by `evaluate_hook`, the function the hook script calls, with the
payload round-tripped through JSON. The script itself is still run in a subprocess, the same way a
synced agent's hook runs it, for an allow and a deny per role, for a command with characters
outside ASCII on stdin, and for the plain mutations every read-only role is denied.

The hook is a guardrail against a cooperative agent's mistakes, not a security boundary: the
cases pin what each role needs to run and the ordinary ways it could change files by accident.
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
HOOK = REPO_ROOT / "scripts" / "crewlib" / "agent_hooks.py"
CREWCTL = REPO_ROOT / "scripts" / "crewctl.py"

if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
from crewlib import agent_hooks  # noqa: E402
from crewlib.agent_hooks import evaluate_hook  # noqa: E402

READ_ONLY_CREW_ROLES = ("crew-critic", "crew-auditor", "crew-explorer", "crew-success-auditor")
READ_ONLY_ROLES = (*READ_ONLY_CREW_ROLES, "cat-verifier", "cat-monitor")
# Read-only roles that run the project's tests and gates (cat-monitor runs neither).
READ_ONLY_GATE_ROLES = (*READ_ONLY_CREW_ROLES, "cat-verifier")
GATE = "scripts/repo_gate.py"


def bash_payload(command: str, cwd: Path) -> dict:
    return {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(cwd)}


def tool_payload(tool: str, file_path: str, cwd: Path) -> dict:
    return {"tool_name": tool, "tool_input": {"file_path": file_path}, "cwd": str(cwd)}


def evaluate_payload(role: str, payload: dict) -> tuple[bool, str]:
    """Judge a tool call in-process, with the payload round-tripped through JSON as the hook gets it."""
    return evaluate_hook(role, json.loads(json.dumps(payload)))


def evaluate(role: str, command: str, cwd: Path) -> tuple[bool, str]:
    """Judge a Bash call in-process."""
    return evaluate_payload(role, bash_payload(command, cwd))


class HookRoleTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="crewctl-hooks-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()

    def ctl(self, args: str) -> str:
        return f'"{sys.executable}" -B "{CREWCTL}" {args}'

    def run_hook(self, role: str, command: str, *, ascii_json: bool = True) -> subprocess.CompletedProcess[bytes]:
        return self.run_hook_payload(role, bash_payload(command, self.root), ascii_json=ascii_json)

    def run_hook_payload(
        self, role: str, payload: dict, *, ascii_json: bool = True
    ) -> subprocess.CompletedProcess[bytes]:
        # ascii_json=False sends characters outside ASCII as raw UTF-8 bytes instead of \u escapes.
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        return subprocess.run(
            [sys.executable, "-B", str(HOOK), "--role", role],
            cwd=str(self.root),
            env=env,
            input=json.dumps(payload, ensure_ascii=ascii_json).encode("utf-8"),
            capture_output=True,
            timeout=60,
        )

    def assert_allowed_by_script(self, role: str, command: str) -> None:
        res = self.run_hook(role, command)
        self.assertEqual(res.returncode, 0, f"{role} should allow {command!r}: {res.stderr!r}")
        self.assertEqual(res.stdout, b"")

    def assert_denied_by_script(self, role: str, command: str, *, ascii_json: bool = True) -> str:
        return self.assert_payload_denied_by_script(
            role, bash_payload(command, self.root), ascii_json=ascii_json
        )

    def assert_payload_denied_by_script(self, role: str, payload: dict, *, ascii_json: bool = True) -> str:
        res = self.run_hook_payload(role, payload, ascii_json=ascii_json)
        self.assertEqual(res.returncode, 2, f"{role} should deny {payload!r}: {res.stdout!r}")
        decision = json.loads(res.stdout.decode("utf-8"))["hookSpecificOutput"]
        self.assertEqual(decision["permissionDecision"], "deny")
        return decision["permissionDecisionReason"]

    def assert_allowed(self, role: str, command: str) -> None:
        self.assertEqual(evaluate(role, command, self.root), (True, ""), f"{role} should allow {command!r}")

    def assert_denied(self, role: str, command: str) -> str:
        return self.assert_payload_denied(role, bash_payload(command, self.root))

    def assert_payload_denied(self, role: str, payload: dict) -> str:
        allowed, reason = evaluate_payload(role, payload)
        self.assertFalse(allowed, f"{role} should deny {payload!r}")
        self.assertTrue(reason, f"{role} denied {payload!r} without a reason")
        return reason

    def test_hook_script_allows_and_denies_for_every_role(self) -> None:
        # The in-process judge is the module the script runs, and the script maps its verdict to
        # the exit code and JSON a synced agent's hook returns, with the same reason.
        self.assertEqual(Path(agent_hooks.__file__).resolve(), HOOK.resolve())
        mutation = self.ctl("crew own --id x claim --agent a --paths src")
        for role in READ_ONLY_ROLES:
            with self.subTest(role=role):
                self.assert_allowed_by_script(role, self.ctl("board read --id b"))
                self.assert_allowed_by_script(role, "git status && grep -n crew < README.md")
                reason = self.assert_denied_by_script(role, mutation)
                self.assertEqual(reason, self.assert_denied(role, mutation))
        # A gate command carrying a character outside ASCII reaches the script as raw UTF-8 bytes
        # on stdin, and as a JSON escape, and is denied there, not only in-process. Escapes keep
        # this file ASCII.
        for role in READ_ONLY_CREW_ROLES:
            for cmd, ascii_json in (
                (f"python -B {GATE}\u00a0", False),
                (f"\u00a0python -B {GATE}", False),
                (f"python -B {GATE}\u00a0", True),
            ):
                with self.subTest(role=role, cmd=cmd, ascii_json=ascii_json):
                    reason = self.assert_denied_by_script(role, cmd, ascii_json=ascii_json)
                    self.assertIn("printable ASCII", reason)
                    self.assertEqual(reason, self.assert_denied(role, cmd))
            with self.subTest(role=role, cmd="repo gate"):
                self.assert_allowed_by_script(role, f"python -B {GATE}")

    def test_cat_monitor_runs_board_activity_but_no_writes(self) -> None:
        self.assert_allowed("cat-monitor", self.ctl("board activity --id b --json"))
        self.assert_allowed("cat-monitor", self.ctl("--json board activity --id b --stall-minutes 20"))
        for kept in ("board read --id b", "board wait --id b --member m --since 0", "board post --id b --from m --text hi"):
            self.assert_allowed("cat-monitor", self.ctl(kept))
        for write in (
            "board add --id b --name w --brief x",
            "board state --id b --name w --status working",
            "crew own --id c list",
        ):
            reason = self.assert_denied("cat-monitor", self.ctl(write))
            self.assertIn("activity", reason)

    def test_read_only_roles_run_board_activity(self) -> None:
        for role in (*READ_ONLY_CREW_ROLES, "cat-verifier"):
            self.assert_allowed(role, self.ctl("board activity --id b --json"))

    def test_read_only_crew_roles_cannot_run_crew_own_at_all(self) -> None:
        # Back to the 0.15.0 rule: no `crew own` call, list included; ownership is readable via
        # the already-allowed `crew status --json`.
        for role in READ_ONLY_CREW_ROLES:
            self.assert_allowed(role, self.ctl("crew status --id c --json"))
            for call in (
                "crew own --id x list",
                "crew own --id x list --json",
                "crew own --id c list --agent worker-a --json",
                "--json crew own --id c --agent worker-a list",
                "crew own --id c claim --agent a --paths src",
                "crew own --id c --agent a --paths src claim",
                "crew own --id c release --agent a",
                "crew own --id c check --agent a --paths src",
            ):
                with self.subTest(role=role, call=call):
                    self.assert_denied(role, self.ctl(call))

    def test_board_activity_cannot_be_disguised(self) -> None:
        # board activity is allowed as the literal subcommand word only; a quoted, expanded,
        # globbed, braced or shortened spelling of a subcommand is not on the allow-list.
        disguised = (
            "board $X --id b",
            "board ${X} --id b",
            'board ad""d --id b --name w --brief x',
            "board a''dd --id b --name w --brief x",
            "board act --id b",
            "board activit --id b",
            "board activit? --id b",
            "board activit[y] --id b",
            "board {activity,add} --id b --name w --brief x",
        )
        for role in ("cat-monitor", *READ_ONLY_CREW_ROLES, "cat-verifier"):
            for args in disguised:
                with self.subTest(role=role, args=args):
                    self.assert_denied(role, self.ctl(args))
            with self.subTest(role=role, args="X=add; ..."):
                self.assert_denied(role, "X=add; " + self.ctl("board $X --id b --name w --brief x"))

    def test_literal_text_in_allowed_calls_still_works(self) -> None:
        # Quoted text is fine: brackets and question marks inside quotes, and $ inside single
        # quotes, never reach the shell as expansions.
        self.assert_allowed("cat-monitor", self.ctl('board post --id b --from m --text "@coordinator [stall] wa idle?"'))
        self.assert_allowed("cat-monitor", self.ctl("board post --id b --from m --text 'costs $5 {est}'"))

    def test_output_redirection_is_denied(self) -> None:
        # Read-only roles get no output redirection at all (any unquoted `>`, so also `2>&1`,
        # `> /dev/null` and `>(...)`). Input redirection and pipes into allowed readers only read
        # and stay allowed.
        mutation = self.ctl("crew own --id x claim --agent c --paths docs")
        for role in (*READ_ONLY_CREW_ROLES, "cat-monitor", "cat-verifier"):
            for cmd in (
                self.ctl("board read --id b") + f" >({mutation})",
                self.ctl("board read --id b") + " > notes.md",
                self.ctl("board read --id b") + " >> notes.md",
                self.ctl("board read --id b") + " 2>&1",
                self.ctl("board read --id b") + " > /dev/null",
                self.ctl("board read --id b") + " &> log.txt",
            ):
                with self.subTest(role=role, cmd=cmd):
                    self.assert_denied(role, cmd)
            for cmd in (
                "grep -n crew < README.md",
                "grep -n crew <README.md",
                "cat README.md | grep -n crew | head -5",
                "git log --oneline -5 | cat",
                "git status && grep -c x < README.md",
            ):
                with self.subTest(role=role, cmd=cmd):
                    self.assert_allowed(role, cmd)

    def test_quoted_ampersand_and_parens_in_post_text_still_pass(self) -> None:
        for text in ("'build & test <(done) > ok'", '"build & test <(done) > ok"', "'a&b'"):
            with self.subTest(text=text):
                self.assert_allowed("cat-monitor", self.ctl(f"board post --id b --from m --text {text}"))
        self.assert_allowed("cat-monitor", self.ctl("board read --id b") + " && " + self.ctl("board activity --id b --json"))

    def test_backslashes_inside_quotes_still_pass(self) -> None:
        # Inside single quotes a backslash is literal; inside double quotes it escapes only
        # $ ` " \\ and newline. None of these hide a separator, so they stay allowed.
        texts = (
            "'a \\ b'",
            "'ends with a backslash\\'",
            "'escaped \\\" quote and \\\\ slash'",
            '"say \\"hi\\" and don\\\'t \\\\ worry"',
            '"literal \\n and \\d stay"',
        )
        for text in texts:
            with self.subTest(text=text):
                self.assert_allowed("cat-monitor", self.ctl(f"board post --id b --from m --text {text}"))
        # A Windows-style quoted state dir, built at runtime so no drive path sits in this file.
        drive_path = "C" + ":" + "\\".join(("", "Users", "someone", "state dir"))
        for role in ("cat-monitor", *READ_ONLY_CREW_ROLES):
            with self.subTest(role=role, state_dir=drive_path):
                self.assert_allowed(role, self.ctl(f'--state-dir "{drive_path}" board read --id b'))

    def test_read_only_crew_roles_run_the_repo_gate(self) -> None:
        # The repo gate only reads, so the four read-only crew roles may run it, in exactly one
        # spelling: `python[3][.exe] -B [./]scripts/repo_gate.py [--root SAFE] [--terms-file SAFE]
        # [-h|--help]`, single spaces, SAFE = letters, digits and _ . / : -. A drive-letter terms
        # path is built at runtime so none sits in this file.
        drive_terms = "C" + ":" + "/x/terms.txt"
        forms = (
            f"python -B {GATE}",
            f"python -B ./{GATE} --root .",
            f"python -B {GATE} --terms-file {drive_terms}",
            f"python -B {GATE} --root some/dir --terms-file a/b.txt",
            f"python -B {GATE} --root ../other-checkout --terms-file notes/private-terms_1.txt",
            f"python -B {GATE} -h",
            f"python -B {GATE} --help",
            f"python3 -B {GATE} --root .",
            f"python.exe -B {GATE}",
            f"python -B {GATE} ",
            f"git status && python -B {GATE}",
            f"git status\npython -B {GATE}",
        )
        for role in READ_ONLY_CREW_ROLES:
            for cmd in forms:
                with self.subTest(role=role, cmd=cmd):
                    self.assert_allowed(role, cmd)
            with self.subTest(role=role, cmd="audit_scan kept"):
                self.assert_allowed(role, "python -B skills/yoda/scripts/audit_scan.py skills")

    def test_repo_gate_allowance_carries_no_forbidden_command(self) -> None:
        # Every existing deny rule still applies to a repo gate call: no chained mutation, no
        # output redirection or substitution, no interpreter option or environment prefix that
        # could run other code, and no other script. A trailing `&` and words the shell would
        # expand ($, braces, globs) are outside the one allowed spelling, so they are denied too.
        denied = (
            f"python -B {GATE} > out.txt",
            f"python -B {GATE} --terms-file notes/terms.txt 2>&1",
            f"python -B {GATE} && rm x",
            f"python -B {GATE}; touch x",
            f"python -B {GATE} | tee x",
            f"python -B {GATE} &",
            f"python -B {GATE} --root $(pwd)",
            f"echo $(python -B {GATE})",
            f"python -B {GATE} --root `pwd`",
            "python -B scripts/other.py",
            'python -c "import os"',
            f'python -Bc "import os" {GATE}',
            f"python -i {GATE}",
            f"python -B -i {GATE}",
            f"python -B -- {GATE}",
            f"PYTHONINSPECT=1 python -B {GATE}",
            f"python -B {GATE} --fix",
            f"python -B {GATE} extra-arg",
            f"python -B {GATE} --root",
        )
        expanded = (
            f"python -B {GATE} --terms-file $HOME/t.txt",
            f'python -B {GATE} --terms-file "$HOME/t.txt"',
            f"python -B {GATE} --terms-file ${{HOME}}/t.txt",
            f"python -B {GATE} --terms-file notes/*.txt",
            f"python -B {GATE} --root {{a,b}}",
        )
        for role in READ_ONLY_CREW_ROLES:
            for cmd in denied:
                with self.subTest(role=role, cmd=cmd):
                    self.assert_denied(role, cmd)
            for cmd in expanded:
                with self.subTest(role=role, cmd=cmd):
                    self.assertIn("permits the repo gate only as", self.assert_denied(role, cmd))

    def test_only_the_repo_gate_path_is_allowed_not_any_repo_gate_py(self) -> None:
        # The allowance names one file, scripts/repo_gate.py. Any other file with that name is an
        # arbitrary script. The last two commands are words the Windows tokenizer reads as one
        # path ending in /repo_gate.py while bash runs `python -Bc 'print(...)'`; the raw-text
        # rule denies them on every OS.
        drive_gate = "C" + ":" + "/tmp/repo_gate.py"
        for role in READ_ONLY_CREW_ROLES:
            for cmd in (
                "python -B ../../evil/repo_gate.py",
                f"python -B {drive_gate}",
                "python -B /tmp/repo_gate.py",
                "python -B scratch/evil/repo_gate.py",
                "python -B repo_gate.py",
                f'"{sys.executable}" -B "{REPO_ROOT / "scripts" / "repo_gate.py"}"',
                r"""python "-B"c'print("PWNED")#'/repo_gate.py""",
                r"""python -B \-c'print("PWNED")#'/repo_gate.py""",
            ):
                with self.subTest(role=role, cmd=cmd):
                    self.assert_denied(role, cmd)

    def test_repo_gate_is_judged_on_the_words_bash_passes(self) -> None:
        # On Windows this hook's tokenizer splits touching quoted pieces that bash joins into one
        # word, and an unquoted backslash is an escape to bash. The first two commands reach
        # python as `-Bscripts/repo_gate.py--root==...`, which it reads as -B -s -c <code>; the
        # rest open a file other than the gate. All are denied on every OS.
        spliced = (
            r'''python "-B""scripts/repo_gate.py""--root==1 if 0 else print('PWNED-ARBITRARY')"''',
            r"""python '-B''scripts/repo_gate.py''--root==1 if 0 else print("PWNED-ARBITRARY")'""",
            r"python -B scripts\repo_gate.py",
            r"python -B .\scripts\repo_gate.py",
            r"python -B .\scripts/repo_gate.py",
            r"python -B ./scripts\repo_gate.py",
            'python -B "scripts/repo_gate.py""--root" .',
            'python -B "scripts/repo_gate.py"-h',
            "python -B 'scripts/repo_gate.py'--help",
            'python -B "scripts\\repo_gate.py"',
            f'python -B {GATE} --root "a""b"',
            f"python -B {GATE} --root a'b'",
            f'python -B {GATE} --terms-file "notes\\t.txt"',
        )
        for role in READ_ONLY_CREW_ROLES:
            for cmd in spliced:
                with self.subTest(role=role, cmd=cmd):
                    self.assert_denied(role, cmd)

    def test_repo_gate_accepts_one_spelling_only(self) -> None:
        # Quoted values, --opt=V, py, a missing -B, doubled spaces, an unsafe character in a value
        # and options out of order are all denied, so this hook's tokenizer never decides a gate call.
        for role in READ_ONLY_CREW_ROLES:
            for cmd in (
                f"python {GATE}",
                f"py -B {GATE}",
                f"python -B {GATE} --root=.",
                f"python -B {GATE} --terms-file=notes/terms.txt",
                f"python -B {GATE} --terms-file 'notes/terms.txt'",
                f'python -B {GATE} --terms-file "notes/terms.txt"',
                f'python -B "{GATE}"',
                f"python -B '{GATE}'",
                f"python -B  {GATE}",
                f"python  -B {GATE}",
                f"python -B {GATE} --root  .",
                f"python -B {GATE} --terms-file a/b.txt --root .",
                f"python -B {GATE} -h --root .",
                f"python -B {GATE} --root a,b",
                f"python -B {GATE} --root a=b",
                f"python -B {GATE} --root a%b",
                f"python -B {GATE} --root .. --root .",
                f"python -B {GATE} --help -h",
            ):
                with self.subTest(role=role, cmd=cmd):
                    self.assert_denied(role, cmd)

    def test_repo_gate_denies_characters_bash_keeps_inside_a_word(self) -> None:
        # str.strip() drops Unicode spaces and some control characters that bash keeps as part of
        # a word, so `scripts/repo_gate.py` + U+00A0 would open a different file. Any character
        # outside printable ASCII (tab included) denies the gate call; plain spaces around the
        # command and a newline separator only split words. Characters are written as
        # escapes so this file stays clean for the repo gate's invisible-char rule.
        denied = (
            *(f"python -B {GATE}{ch}" for ch in ("\u00a0", "\u3000", "\u2028", "\u0085", "\x0b", "\x0c", "\r", "\t")),
            f"python -B {GATE}\t--root .",
            f"python -B '{GATE}'\u00a0",
            f"python -B ./{GATE}\u3000",
            f"python -B {GATE} --root\u00a0.",
            f"\u00a0python -B {GATE}",
        )
        for role in READ_ONLY_CREW_ROLES:
            for cmd in denied:
                with self.subTest(role=role, cmd=cmd):
                    self.assert_denied(role, cmd)
            for cmd in (f"python -B {GATE} ", f" python -B {GATE}", f"python -B {GATE}\n"):
                with self.subTest(role=role, cmd=cmd):
                    self.assert_allowed(role, cmd)

    def test_repo_gate_allowance_is_not_given_to_cat_roles(self) -> None:
        reason = self.assert_denied("cat-monitor", f"python -B {GATE}")
        self.assertIn("cat-monitor forbids", reason)
        # cat-verifier keeps its earlier python allowance and gains nothing.
        reason = self.assert_denied("cat-verifier", f"python -B {GATE}")
        self.assertIn("audit_scan.py", reason)
        self.assertNotIn("repo_gate", reason)

    def test_equals_signs_in_arguments_stay_allowed(self) -> None:
        # Only a leading word is an assignment; `=` inside an argument is plain text.
        for role in READ_ONLY_ROLES:
            for command in (
                "git log --format=%B -1",
                "grep A=b README.md",
                "ls --color=never",
                "git status && git log --format=%H -1",
            ):
                with self.subTest(role=role, command=command):
                    self.assert_allowed(role, command)
        for role in READ_ONLY_CREW_ROLES:
            with self.subTest(role=role, command="repo gate"):
                self.assert_allowed(role, f"python -B {GATE} --root x --terms-file a/b.txt")
        self.assert_allowed("cat-monitor", self.ctl("board read --id b"))
        self.assert_allowed("cat-monitor", self.ctl("board post --id b --from m --text 'a=b'"))

    def test_plain_variable_reads_stay_allowed(self) -> None:
        # Reading a variable assigns nothing: `$HOME`, `"$HOME"`, `${HOME}` and the documented
        # `${PIPESTATUS[0]}` (crew-success-auditor reads a piped command's exit code from it),
        # and any `$` text inside single quotes.
        for role in READ_ONLY_ROLES:
            for command in (
                "echo $HOME",
                'echo "$HOME"',
                "echo ${HOME}",
                "echo ok; echo ${PIPESTATUS[0]}",
                'ls | cat; echo "exit=${PIPESTATUS[0]}"',
                "echo ${PIPESTATUS[@]}",
                "echo '${X:=v} $[1] ${a[X=1]}'",
            ):
                with self.subTest(role=role, command=command):
                    self.assert_allowed(role, command)
        for role in ("crew-auditor", "crew-success-auditor", "cat-verifier"):
            command = 'python -B -m unittest discover -s docs/testing | tail -5; echo "exit=${PIPESTATUS[0]}"'
            with self.subTest(role=role, command=command):
                self.assert_allowed(role, command)

    def test_builtins_that_assign_are_not_on_the_allow_list(self) -> None:
        # Builtins that assign, export or run other code are not allowed commands.
        for role in READ_ONLY_ROLES:
            for command in (
                "export PATH=evil; ls",
                "declare PATH=evil; ls",
                "declare -x PATH=evil; ls",
                "typeset PATH=evil; ls",
                "readonly PATH=evil; ls",
                "local PATH=evil; ls",
                "env PATH=evil ls",
                "eval PATH=evil; ls",
                "source evil.sh",
                ". evil.sh",
                "set -a; ls",
            ):
                with self.subTest(role=role, command=command):
                    self.assertIn("does not allow Bash command", self.assert_denied(role, command))

    def test_gate_roles_run_env_prefixed_runners_comments_and_defaults(self) -> None:
        # Ordinary commands a gate role needs: an environment prefix on an allowed test runner, a
        # trailing comment, and a ${NAME:-default} read. The first and last also run through the
        # hook script per role.
        commands = (
            "CI=true npm test",
            "NODE_ENV=test npx vitest run",
            "git diff origin/main...HEAD  # review",
            "echo ${HOME:-none}",
        )
        for role in READ_ONLY_GATE_ROLES:
            for command in commands:
                with self.subTest(role=role, command=command):
                    self.assert_allowed(role, command)
            for command in (commands[0], commands[-1]):
                with self.subTest(role=role, command=command, via="hook script"):
                    self.assert_allowed_by_script(role, command)

    def test_read_only_roles_deny_plain_mutations(self) -> None:
        # The ordinary ways to change files are denied to every read-only role: a mutating
        # command, a mutating git subcommand, in-place sed, output redirection, and the Write and
        # Edit tools on a product file. `rm -rf build` and Write also run through the hook script
        # per role.
        product_file = "src/app.py"
        for role in READ_ONLY_ROLES:
            for command in ("rm -rf build", "git commit -am x", "sed -i s/a/b/ f", "echo hi > out.txt"):
                with self.subTest(role=role, command=command):
                    self.assert_denied(role, command)
            for tool in ("Write", "Edit"):
                with self.subTest(role=role, tool=tool):
                    reason = self.assert_payload_denied(role, tool_payload(tool, product_file, self.root))
                    self.assertIn(f"cannot invoke {tool}", reason)
            with self.subTest(role=role, via="hook script"):
                self.assertIn("mutating command 'rm'", self.assert_denied_by_script(role, "rm -rf build"))
                reason = self.assert_payload_denied_by_script(role, tool_payload("Write", product_file, self.root))
                self.assertIn("cannot invoke Write", reason)


if __name__ == "__main__":
    unittest.main()
