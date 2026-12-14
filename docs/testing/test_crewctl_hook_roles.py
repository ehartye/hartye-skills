"""Black-box tests: read-only role hooks allow the crewctl reads those roles need, and no writes.

Most cases are judged in-process by `evaluate_hook`, the function the hook script calls, with the
payload round-tripped through JSON. The script itself is still run in a subprocess, the same way a
synced agent's hook runs it, for an allow and a deny per role, for a command with characters
outside ASCII on stdin, for the variable-assignment repros, and for one form per role of each
comment, ANSI-C quoting and assignment-through-expansion repro.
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
GATE = "scripts/repo_gate.py"
ASSIGNMENT_REASON = "forbids shell variable assignments"
REDIRECTION_FIRST_REASON = "forbids a redirection before the command word"
NAMED_FD_REASON = "forbids named file-descriptor redirections"
COMMENT_REASON = "forbids shell comments"
ANSI_C_REASON = "forbids $'...' (ANSI-C) quoting"
ARITHMETIC_REASON = "forbids $[...] arithmetic expansion"
PARAM_REASON = "forbids ${...} expansions other than ${NAME}"
SUBSTITUTION_REASON = "command or process substitution"
CONTINUED_SUBSTITUTION_REASON = "forbids command substitution and $((...)) arithmetic"
TEST_SUBSCRIPT_REASON = "forbids test or [ arguments that hold a [ or an expansion"
CR_REASON = "forbids carriage returns (CR)"


def evaluate(role: str, command: str, cwd: Path) -> tuple[bool, str]:
    """Judge a Bash call in-process, with the payload round-tripped through JSON as the hook gets it."""
    payload = {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(cwd)}
    return evaluate_hook(role, json.loads(json.dumps(payload)))


class HookRoleTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="crewctl-hooks-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()

    def ctl(self, args: str) -> str:
        return f'"{sys.executable}" -B "{CREWCTL}" {args}'

    def run_hook(self, role: str, command: str, *, ascii_json: bool = True) -> subprocess.CompletedProcess[bytes]:
        # ascii_json=False sends characters outside ASCII as raw UTF-8 bytes instead of \u escapes.
        payload = {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(self.root)}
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
        res = self.run_hook(role, command, ascii_json=ascii_json)
        self.assertEqual(res.returncode, 2, f"{role} should deny {command!r}: {res.stdout!r}")
        decision = json.loads(res.stdout.decode("utf-8"))["hookSpecificOutput"]
        self.assertEqual(decision["permissionDecision"], "deny")
        return decision["permissionDecisionReason"]

    def assert_allowed(self, role: str, command: str) -> None:
        self.assertEqual(evaluate(role, command, self.root), (True, ""), f"{role} should allow {command!r}")

    def assert_denied(self, role: str, command: str) -> str:
        allowed, reason = evaluate(role, command, self.root)
        self.assertFalse(allowed, f"{role} should deny {command!r}")
        self.assertTrue(reason, f"{role} denied {command!r} without a reason")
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

    def test_read_only_roles_cannot_disguise_an_own_mutation_as_list(self) -> None:
        disguised = (
            'crew own --id x re""lease --agent worker1 --pa src list',
            'crew own --id x cl""aim --agent list --pa .',
            "crew own --id x cl''aim --agent list --p .",
            "crew own --id x c\\laim --agent list --pa .",
            "crew own --id x $X --agent worker1 --pa src list",
            "crew own --id x ${X} --agent worker1 --pa src list",
        )
        for role in READ_ONLY_CREW_ROLES:
            for args in disguised:
                with self.subTest(role=role, args=args):
                    self.assert_denied(role, self.ctl(args))
            with self.subTest(role=role, args="X=release; ..."):
                self.assert_denied(role, "X=release; " + self.ctl("crew own --id x $X --agent worker1 --pa src list"))

    def test_board_activity_cannot_be_disguised(self) -> None:
        # The allowed subcommand must be the literal word; anything the shell or argparse could
        # turn into another subcommand, or an option that could swallow it, is denied.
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
            "--state-dir $X board activity --id b",
            "--state-dir {s,crew,own,release,--agent,w,--paths} board activity",
            "--state board activity --id b",
            'board activity --id b --root "$HOME"',
        )
        for role in ("cat-monitor", *READ_ONLY_CREW_ROLES, "cat-verifier"):
            for args in disguised:
                with self.subTest(role=role, args=args):
                    self.assert_denied(role, self.ctl(args))
            with self.subTest(role=role, args="X=add; ..."):
                self.assert_denied(role, "X=add; " + self.ctl("board $X --id b --name w --brief x"))

    def test_literal_text_in_allowed_calls_still_works(self) -> None:
        # Quoted text without expansion is fine: brackets and question marks inside quotes, and $
        # inside single quotes, never reach the shell as expansions.
        self.assert_allowed("cat-monitor", self.ctl('board post --id b --from m --text "@coordinator [stall] wa idle?"'))
        self.assert_allowed("cat-monitor", self.ctl("board post --id b --from m --text 'costs $5 {est}'"))
        self.assert_denied("cat-monitor", self.ctl('board post --id b --from m --text "costs $5"'))


    def test_background_ampersand_does_not_smuggle_a_second_command(self) -> None:
        for role in (*READ_ONLY_CREW_ROLES, "cat-monitor"):
            for sep in (" & ", "&", " &"):
                with self.subTest(role=role, sep=sep):
                    self.assert_denied(role, self.ctl("board read --id b") + sep + self.ctl("crew own --id x claim --agent a --paths src"))
            with self.subTest(role=role, cmd="ls & rm"):
                self.assert_denied(role, "ls & rm -rf build")

    def test_process_substitution_and_output_redirection_are_denied(self) -> None:
        # Decision: read-only roles get no output redirection at all (any unquoted `>`, so also
        # `2>&1` and `> /dev/null`), no process substitution and no background `&`. Plain input
        # redirection only reads and stays allowed.
        mutation = self.ctl("crew own --id x claim --agent c --paths docs")
        for role in (*READ_ONLY_CREW_ROLES, "cat-monitor", "cat-verifier"):
            for cmd in (
                self.ctl("board read --id b") + f" <({mutation})",
                self.ctl("board read --id b") + f" >({mutation})",
                self.ctl("board read --id b") + " > notes.md",
                self.ctl("board read --id b") + " >> notes.md",
                self.ctl("board read --id b") + " 2>&1",
                self.ctl("board read --id b") + " > /dev/null",
                self.ctl("board read --id b") + " &> log.txt",
                "cat <(ls) README.md",
                "ls &",
            ):
                with self.subTest(role=role, cmd=cmd):
                    self.assert_denied(role, cmd)
            with self.subTest(role=role, cmd="input redirection"):
                self.assert_allowed(role, "grep -n crew < README.md")

    def test_quoted_ampersand_and_parens_in_post_text_still_pass(self) -> None:
        for text in ("'build & test <(done) > ok'", '"build & test <(done) > ok"', "'a&b'"):
            with self.subTest(text=text):
                self.assert_allowed("cat-monitor", self.ctl(f"board post --id b --from m --text {text}"))
        self.assert_allowed("cat-monitor", self.ctl("board read --id b") + " && " + self.ctl("board activity --id b --json"))


    def test_backslash_escaped_quote_does_not_hide_a_separator(self) -> None:
        mutate = self.ctl("crew own --id x claim --agent a --paths src")
        for role in (*READ_ONLY_CREW_ROLES, "cat-monitor"):
            for esc in ("\\'", '\\"'):
                for sep in (" ; ", " | ", " && ", " || ", "\n"):
                    with self.subTest(role=role, esc=esc, sep=sep):
                        self.assert_denied(role, self.ctl("board read --id b ") + esc + sep + mutate)
            with self.subTest(role=role, cmd="ls \\' ; rm"):
                self.assert_denied(role, "ls \\' ; rm -rf build")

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
        # output redirection, background & or substitution, no shell expansion in its words, no
        # interpreter option or environment prefix that could run other code, and no other script.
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
                    self.assertIn("expansion", self.assert_denied(role, cmd))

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

    def test_variable_assignment_repros_are_denied_by_the_hook_script(self) -> None:
        # A segment that only assigns a variable changes what every later command runs:
        # `PATH=evil; ls` runs evil/ls, and APPDATA makes python load another site-packages'
        # .pth files. Each repro runs through the hook script, with `;` and with a newline.
        repros = (
            ("PATH=evil", "ls"),
            ("PATH=evil", "python -B -m unittest -h"),
            ("APPDATA=appdata", "python -B -m unittest -h"),
            ("PATH=evil", f"python -B {GATE}"),
        )
        for role in READ_ONLY_ROLES:
            for assign, cmd in repros:
                for sep in ("; ", "\n"):
                    command = assign + sep + cmd
                    with self.subTest(role=role, command=command):
                        self.assertIn(ASSIGNMENT_REASON, self.assert_denied_by_script(role, command))

    def test_variable_assignments_are_denied_in_any_form_or_position(self) -> None:
        # Bash reads a leading NAME=value, NAME+=value or NAME[i]=value as an assignment, alone or
        # as a prefix on the command after it, quoted value or not, in any segment.
        drive_state = "C" + ":" + "/x/state"
        forms = (
            "PATH=evil ls",
            "PYTHONPATH=x python -B -m unittest",
            "HOME=x git status",
            "PATH=evil git status",
            f"CREWCTL_STATE_DIR={drive_state} " + self.ctl("board read --id b"),
            "PATH=evil; ls",
            "ls | PATH=evil ls",
            "ls && PATH=evil ls",
            "ls || PATH=evil ls",
            "ls; PATH=evil ls",
            "ls\nPATH=evil ls",
            "ls\nPATH=evil\nls",
            'PATH="a b"; ls',
            "PATH='x' ls",
            'PATH="" ls',
            "PATH= ls",
            "PATH+=x; ls",
            "PATH+=:evil ls",
            "a[0]=x; ls",
            "a[ 1 ]=x ls",
            "path=evil; ls",
            "_x=1 ls",
            "PATH\\\n=evil; ls",
            "  PATH=evil ls",
            "X=release; " + self.ctl("crew own --id x $X --agent worker1 --pa src list"),
            "X=add; " + self.ctl("board $X --id b --name w --brief x"),
            f"PYTHONINSPECT=1 python -B {GATE}",
        )
        for role in READ_ONLY_ROLES:
            for command in forms:
                with self.subTest(role=role, command=command):
                    self.assertIn(ASSIGNMENT_REASON, self.assert_denied(role, command))

    def test_printf_cannot_assign_a_variable(self) -> None:
        # printf is allowed, but `printf -v NAME` and a `%n` directive assign. Its first argument
        # and format are judged as bash passes them, so quoting, escaping, expansion and a
        # redirection before them cannot hide -v or %n. A literal `%%n` and an escaped `\x25n`
        # print text and stay allowed. `$'-v'` and `${nope--v}` are denied before printf is
        # judged, by the whole-command check for ANSI-C quoting and for non-plain `${...}`.
        assigning = (
            "printf -v PATH evil; ls",
            "printf -vPATH evil; ls",
            'printf "-v" PATH evil; ls',
            "printf '-v' PATH evil; ls",
            'printf -"v" PATH evil; ls',
            "printf \\-v PATH evil; ls",
            'printf ""-v PATH evil; ls',
            "printf {-v,PATH,evil}; ls",
            "printf -[v] PATH evil; ls",
            "printf <README.md -v PATH evil; ls",
            "printf < README.md -v PATH evil; ls",
            "ls; printf -v PATH evil",
            # %n stores a character count into the variable its argument names.
            "printf 'aaaa%n' PATH; ls",
            'printf "%n" PATH; ls',
            "printf %n PATH; ls",
            "printf '%5n' PATH; ls",
            "printf '%-0#5.3ln' PATH; ls",
            "printf '%*n' 3 PATH; ls",
            "printf '%%%n' PATH; ls",
            "printf '%s%n' ab PATH; ls",
            "printf -- '%n' PATH; ls",
            "printf -- $x PATH; ls",
            "printf -- <README.md '%n' PATH; ls",
        )
        for role in READ_ONLY_ROLES:
            for command in assigning:
                with self.subTest(role=role, command=command):
                    self.assertIn("printf -v", self.assert_denied(role, command))
            for command, expected in (
                ("printf ${nope--v} PATH evil; ls", PARAM_REASON),
                ("printf $'-v' PATH evil; ls", ANSI_C_REASON),
            ):
                with self.subTest(role=role, command=command):
                    self.assertIn(expected, self.assert_denied(role, command))
            for command in (
                "printf '%s\\n' a",
                "printf -- '-%s' a",
                "printf 'x=%s\\n' a",
                "printf hi",
                "printf '100%%n'",
                "printf '\\x25n' a",
                "printf -- -v",
            ):
                with self.subTest(role=role, command=command):
                    self.assert_allowed(role, command)

    def test_assigning_builtins_and_quoted_words_stay_denied(self) -> None:
        # Builtins that assign, export or run other code are not on the allow-list. A quoted first
        # word is a command name to bash, not an assignment, but one shaped like an assignment is
        # denied with the assignment reason on every tokenizer (the POSIX tokenizer drops its
        # quotes). A redirection before an assignment is denied as a leading redirection.
        for role in READ_ONLY_ROLES:
            for command in ('"PATH=evil"; ls', "'PATH=evil' ls"):
                with self.subTest(role=role, command=command):
                    self.assertIn(ASSIGNMENT_REASON, self.assert_denied(role, command))
            for command in ("<README.md PATH=evil; ls", "< README.md PATH=evil ls"):
                with self.subTest(role=role, command=command):
                    self.assertIn(REDIRECTION_FIRST_REASON, self.assert_denied(role, command))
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

    def test_redirection_before_the_command_word_is_denied(self) -> None:
        # Bash accepts redirections before assignments and the command word, so `<<<x/ls
        # PATH=evil; ls` assigns PATH and `<<<x/ls touch f` runs touch. A segment whose first
        # word is a redirection is denied (the first form also through the hook script);
        # `cmd < file` and pipes into allowed readers still pass.
        forms = (
            "<<<x/ls PATH=evil; ls",
            "<<<x/ls PATH=evil ls",
            "<evil/ls PATH=evil ls",
            "0<<<x/ls PATH=evil ls",
            "git status && <<<x/cat HOME=x git status",
            "<<<x/ls PATH=evil; python -B -m unittest -h",
            f"<<<x/ls APPDATA=appdata; python -B {GATE}",
            "<<<x/printf printf -v PATH evil; ls",
            "<<<x/ls touch f",
            '<<<x/ls python -c "print(1)"',
            "{fd}<README.md cat",
            "  <README.md ls",
        )
        for role in READ_ONLY_ROLES:
            for command in forms:
                with self.subTest(role=role, command=command):
                    self.assertIn(REDIRECTION_FIRST_REASON, self.assert_denied(role, command))
            with self.subTest(role=role, command=forms[0], via="hook script"):
                self.assertIn(REDIRECTION_FIRST_REASON, self.assert_denied_by_script(role, forms[0]))
            for command in (
                "grep -n crew < README.md",
                "grep -n crew <README.md",
                "cat README.md | grep -n crew | head -5",
                "git log --oneline -5 | cat",
                "git status && grep -c x < README.md",
            ):
                with self.subTest(role=role, command=command):
                    self.assert_allowed(role, command)

    def test_named_fd_redirection_is_denied(self) -> None:
        # `{NAME}<file` stores the new file descriptor in NAME: `true {PATH}<<<x` sets PATH=10.
        # Bash removes a backslash-newline before it reads words, so any number of them between
        # `}` and `<` changes nothing. `true {PATH}<<<x; ls` is also run through the hook script
        # per role, and the first line-continuation form for one role. Quoted or escaped braces
        # are text and stay allowed.
        continued = (
            "true {PATH}\\\n<<<x; ls",
            "true {DEMO}\\\n<README.md",
            "true {PATH}\\\n\\\n<<<x; ls",
        )
        forms = (
            *continued,
            "true {PATH}<<<x; ls",
            "echo {PATH}<<<x; ls",
            "printf %s {PATH}<<<x; ls",
            "pwd {PATH}<README.md; ls",
            "test -n x {PATH}<<<x; ls",
            "ls {a[0]}<README.md",
        )
        for role in READ_ONLY_ROLES:
            for command in forms:
                with self.subTest(role=role, command=command):
                    self.assertIn(NAMED_FD_REASON, self.assert_denied(role, command))
            with self.subTest(role=role, command=forms[3], via="hook script"):
                self.assertIn(NAMED_FD_REASON, self.assert_denied_by_script(role, forms[3]))
            with self.subTest(role=role, command="{PATH}<>"):
                self.assert_denied(role, "test -n x {PATH}<>README.md")
            for command in ("echo '{PATH}<x'", 'echo "a}<b"', "echo a\\}<README.md"):
                with self.subTest(role=role, command=command):
                    self.assert_allowed(role, command)
        with self.subTest(role="crew-critic", command=continued[0], via="hook script"):
            self.assertIn(NAMED_FD_REASON, self.assert_denied_by_script("crew-critic", continued[0]))

    def test_command_word_is_judged_as_bash_reads_it(self) -> None:
        # The command word is judged after bash's quote removal. `map\file` is one Windows token
        # ending in `file`, but bash runs the mapfile builtin, which assigns; a word that is an
        # assignment once dequoted (`X\=/ls`, `"X=/crewctl.py"` on the POSIX tokenizer) names
        # a relative file bash would run. All are denied.
        forms = (
            "map\\file -t PATH <<<evil; ls",
            '"X=/crewctl.py" board read --id b',
            "X\\=/ls -la",
            '"X=./ls" -la',
            'X"="./ls -la',
            '"X=/git" status',
            '"X=/python" -B -m unittest',
            "'X=x/python' -B -m unittest",
            "X\\=/python -B -m unittest",
        )
        for role in READ_ONLY_ROLES:
            for command in forms:
                with self.subTest(role=role, command=command):
                    self.assert_denied(role, command)
            # Through the hook script: the B2 form, one N1 form, and the quoted crewctl spelling
            # a synced agent uses, which still passes.
            for command in forms[:2]:
                with self.subTest(role=role, command=command, via="hook script"):
                    self.assert_denied_by_script(role, command)
            with self.subTest(role=role, command="crewctl board read"):
                self.assert_allowed(role, self.ctl("board read --id b"))
                self.assert_allowed_by_script(role, self.ctl("board read --id b"))
        for role in READ_ONLY_CREW_ROLES:
            with self.subTest(role=role, command="repo gate"):
                self.assert_allowed(role, f"python -B {GATE}")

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

    def test_shell_comments_are_denied(self) -> None:
        # Bash ignores an unquoted `#` that starts a word up to the end of the line, so the quote
        # in `ls #'` opens nothing and `rm -rf build` on the next line runs; the splitter would
        # read one quoted segment. Read-only roles get no comments: any unquoted word-start `#`
        # (also after a backslash-newline, `;`, `|`, `<` or `(`) is denied. The newline repro also
        # runs through the hook script per role. `#` inside quotes, escaped, mid-word or after `$`
        # is text, and the documented board post `--text "@parser #7: ..."` stays allowed.
        repro = "ls #'{sep}rm -rf build{sep}ls #'"
        forms = (
            repro.format(sep="\n"),
            repro.format(sep="; "),
            "ls \\\n#'\nrm -rf build\nls #'",
            "#'\nrm -rf build\n'",
            "ls;#'\nrm -rf build\n'",
            "ls|#'\nrm -rf build\n'",
            "git status && #'\nrm -rf build\n'",
            "cat <#x",
            "ls\t# list",
            "echo (#x)",
        )
        for role in READ_ONLY_ROLES:
            for command in forms:
                with self.subTest(role=role, command=command):
                    self.assertIn(COMMENT_REASON, self.assert_denied(role, command))
            with self.subTest(role=role, command=forms[0], via="hook script"):
                self.assertIn(COMMENT_REASON, self.assert_denied_by_script(role, forms[0]))
            for command in (
                "echo '#x' a#b \"#y\"",
                "echo \\#x",
                "echo $#",
                "grep -n '#' README.md",
                "echo {#,a}",
                "git log --format=%h#%s -1",
                self.ctl('board post --id b --from v --text "@parser #7: ..."'),
            ):
                with self.subTest(role=role, command=command):
                    self.assert_allowed(role, command)

    def test_ansi_c_quoting_is_denied(self) -> None:
        # Inside `$'...'` a backslash escapes `'`, so `$'\''` is still open where plain single
        # quotes would close it, and the splitter would hide `rm -rf build` inside a quote. Read-
        # only roles get no unquoted `$'` (also with a backslash-newline after the `$`); the `;`
        # repro also runs through the hook script per role. `$'` inside double quotes, an escaped
        # `\$'` and `$"..."` are not ANSI-C quoting and stay allowed.
        repro = "echo $'\\''{sep}rm -rf build{sep}ls #'"
        forms = (
            repro.format(sep="; "),
            repro.format(sep="\n"),
            "echo $\\\n'\\''; rm -rf build; ls #'",
            "ls; echo $'x'",
            "echo \"a\" $'\\x41'",
        )
        for role in READ_ONLY_ROLES:
            for command in forms:
                with self.subTest(role=role, command=command):
                    self.assertIn(ANSI_C_REASON, self.assert_denied(role, command))
            with self.subTest(role=role, command=forms[0], via="hook script"):
                self.assertIn(ANSI_C_REASON, self.assert_denied_by_script(role, forms[0]))
            for command in ("echo \"$'x'\"", "echo \\$'x'", 'echo $"x"', "echo '$'"):
                with self.subTest(role=role, command=command):
                    self.assert_allowed(role, command)

    def test_assignment_through_expansion_is_denied(self) -> None:
        # Arithmetic and parameter expansion can assign: `$[PATH=0]`, `${a[PATH=0]}` and
        # `${a[i++]}` (subscripts are arithmetic), `${X:=v}` and `${X=v}`, and arithmetic offsets
        # such as `${X:0:i++}`, unquoted or inside double quotes. Read-only roles may expand only
        # `$NAME`, `${NAME}` and `${NAME[N]}` (N digits, @ or *). `$((...))` is denied as command
        # substitution, also with a backslash-newline after the `$` inside double quotes, which
        # bash removes (`"$` + backslash-newline + `((PATH=0))"` assigns, and the same with
        # `(rm -rf build)` runs it). Each repro is checked after `;` and after a newline, and
        # `echo $[PATH=0]; ls` also runs through the hook script per role.
        param = (
            "echo ${a[PATH=0]}",
            "echo ${UNSET_X:=evil}",
            "echo ${UNSET_X=evil}",
            "echo \"${a[PATH=0]}\"",
            "echo ${a[i++]}",
            "echo ${HOME:0:i++}",
            "echo ${HOME:i++}",
            "echo ${!X}",
            "echo $\\\n{X:=v}",
            "echo ${X:-${a[PATH=0]}}",
        )
        arithmetic = ("echo $[PATH=0]", "echo \"$[PATH=0]\"", "echo $\\\n[PATH=0]")
        for role in READ_ONLY_ROLES:
            for sep in ("; ", "\n"):
                for expansion, expected in (
                    *((form, PARAM_REASON) for form in param),
                    *((form, ARITHMETIC_REASON) for form in arithmetic),
                    ("echo $((PATH=0))", SUBSTITUTION_REASON),
                    ("echo $\\\n((PATH=0))", SUBSTITUTION_REASON),
                    ("echo \"$\\\n((PATH=0))\"", CONTINUED_SUBSTITUTION_REASON),
                    ("echo \"$\\\n(rm -rf build)\"", CONTINUED_SUBSTITUTION_REASON),
                    ("echo \"$\\\n\\\n(rm -rf build)\"", CONTINUED_SUBSTITUTION_REASON),
                ):
                    command = expansion + sep + "ls"
                    with self.subTest(role=role, command=command):
                        self.assertIn(expected, self.assert_denied(role, command))
            with self.subTest(role=role, command="echo $[PATH=0]; ls", via="hook script"):
                self.assertIn(ARITHMETIC_REASON, self.assert_denied_by_script(role, "echo $[PATH=0]; ls"))

    def test_test_v_subscripts_are_denied(self) -> None:
        # `test -v 'a[PATH=5]'` and `[ -v 'a[DEMO=7]' ]` evaluate the subscript as arithmetic and
        # assign, quoted or not. Any `test`/`[` argument holding a `[` is denied, judged on the
        # words bash passes, so `"-v"`, `\-v`, `!` and `-a` cannot hide the operand. `[[` is not
        # an allowed command. `test -v 'a[PATH=5]'; ls` also runs through the hook script.
        forms = (
            "test -v 'a[PATH=5]'",
            "[ -v 'a[DEMO=7]' ]",
            "test \"-v\" 'a[X=1]'",
            "test \\-v 'a[X=1]'",
            "test ! -v 'a[X=1]'",
            "[ -n x -a -v 'a[X=1]' ]",
            "test -v a\\[X=1\\]",
            "test -v \"a[X=1]\"",
            "test -v 'HOME[X=1]'",
        )
        for role in READ_ONLY_ROLES:
            for sep in ("; ", "\n"):
                for form in forms:
                    command = form + sep + "ls"
                    with self.subTest(role=role, command=command):
                        self.assertIn(TEST_SUBSCRIPT_REASON, self.assert_denied(role, command))
                command = "[[ -v a[DEMO=7] ]]" + sep + "ls"
                with self.subTest(role=role, command=command):
                    self.assertIn("does not allow Bash command", self.assert_denied(role, command))
            with self.subTest(role=role, command=forms[0], via="hook script"):
                self.assertIn(
                    TEST_SUBSCRIPT_REASON, self.assert_denied_by_script(role, forms[0] + "; ls")
                )
            for command in (
                "test -f README.md",
                "[ -n x ]",
                "test -v HOME",
                "[ -d docs ] && ls docs",
                "test ! -f x",
                "[ ! -d build ]",
                "test -f '*.md'",
                'test -f "x?"',
            ):
                with self.subTest(role=role, command=command):
                    self.assert_allowed(role, command)

    def test_test_arguments_filled_in_by_bash_are_denied(self) -> None:
        # The subscript can reach `test -v` through an expansion: `$_` is the last argument of the
        # previous command, so `echo 'a[PATH=0]'; test -v $_` sets PATH=0, and a glob such as
        # `a?X=1?` matches a file named `a[X=1]`. Any `test`/`[` argument holding `$` or a
        # backtick outside single quotes, an unquoted `*` or `?`, or a leading `~` is denied.
        # The first repro also runs through the hook script per role.
        repros = (
            "echo 'a[PATH=0]'; test -v $_; ls",
            "echo 'a[PATH=0]'; [ -v \"$_\" ]; ls",
            "echo [; test -v a${_}X=1]; ls",
            "grep -c x 'a[DEMO=7]'; test -v ${_}; ls",
            "test -v a?X=1?; ls",
            "test -v ~+; ls",
            "test -v a*; ls",
        )
        for role in READ_ONLY_ROLES:
            for repro in repros:
                for command in (repro, repro.replace("; ", "\n")):
                    with self.subTest(role=role, command=command):
                        self.assertIn(TEST_SUBSCRIPT_REASON, self.assert_denied(role, command))
            with self.subTest(role=role, command=repros[0], via="hook script"):
                self.assertIn(TEST_SUBSCRIPT_REASON, self.assert_denied_by_script(role, repros[0]))

    def test_carriage_returns_are_denied(self) -> None:
        # Git Bash deletes every CR before it parses, even inside single quotes, so a CR after
        # `$` or before `#` hides each form above from this hook: `$` + CR + `[DEMO=5]` is
        # `$[DEMO=5]`. Read-only roles get no CR at all, CRLF line endings included. Each repro
        # is checked alone, after `;` and after a newline; `echo $` + CR + `[DEMO=5]` also runs
        # through the hook script per role.
        repros = (
            "ls \r#'\nrm -rf build\necho '",
            'ls\t\r#"\nrm -rf build\necho "',
            "echo $\r'\\''\nrm -rf build\necho '",
            'echo "$\\\r\n(rm -rf build)"; echo x',
            'echo "$\r(rm -rf build)"',
            "echo $\r(rm -rf build)",
            'echo "$\r((DEMO=5))"',
            "echo $\r[DEMO=5]",
            "echo $\r{DEMO:=5}",
            'echo "$\r{a[DEMO=5]}"',
            "printf \r-v DEMO x",
            "cat <\r(echo P)",
            "ls\r\n",
            "git status\r\nls",
        )
        for role in READ_ONLY_ROLES:
            for repro in repros:
                for command in (repro, repro + "; ls", repro + "\nls"):
                    with self.subTest(role=role, command=command):
                        self.assertIn(CR_REASON, self.assert_denied(role, command))
            with self.subTest(role=role, command=repros[7], via="hook script"):
                self.assertIn(CR_REASON, self.assert_denied_by_script(role, repros[7]))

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
                "echo $\\\n{HOME}",
            ):
                with self.subTest(role=role, command=command):
                    self.assert_allowed(role, command)
        for role in ("crew-auditor", "crew-success-auditor", "cat-verifier"):
            command = 'python -B -m unittest discover -s docs/testing | tail -5; echo "exit=${PIPESTATUS[0]}"'
            with self.subTest(role=role, command=command):
                self.assert_allowed(role, command)


if __name__ == "__main__":
    unittest.main()
