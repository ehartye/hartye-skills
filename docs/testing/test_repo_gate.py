"""Tests for scripts/repo_gate.py.

Every fixture that the gate or the yoda scanner would flag (paths, placeholders, invisible
characters, long descriptions, links) is built at runtime, so this file scans clean itself.
"""
import contextlib
import importlib.util
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / 'scripts' / 'repo_gate.py'
spec = importlib.util.spec_from_file_location('repo_gate', SCRIPT)
gate = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = gate
spec.loader.exec_module(gate)

# Runtime-built fixture fragments; none of these appear literally in this file.
COLON = ':'
DOLLAR = '$'
ARG1 = DOLLAR + '1'
ARGS = DOLLAR + 'ARGUMENTS'
HOME_POSIX = '/' + 'home' + '/alice/notes.txt'
HOME_MAC = '/' + 'Users' + '/alice/notes.txt'
HOME_MOUNTS = [prefix + '/c/' + 'Users' + '/alice/notes.txt' for prefix in ('', '/mnt', '/cygdrive')]
HOME_WIN = 'C' + COLON + '\\' + 'Users' + '\\' + 'alice' + '\\notes.txt'
DRIVE = 'D' + COLON + '/data/file.txt'
VAULT = 'notes/my-' + 'vault' + '/page.md'
OBSIDIAN = 'obsidian' + COLON + '//open?file=page'
TAG_A = chr(0xE0041)
ZERO_WIDTH = chr(0x200B)
TERM = 'zebra' + 'corn'
QUOKKA = 'quok' + 'kaz'
ESC_N, ESC_R, ESC_T = '\\' + 'n', '\\' + 'r', '\\' + 't'
BS = '\\'
FILE_URI = 'file' + COLON + '//'

PLUGIN = '{\n  "name": "demo",\n  "version": "1.0.0"\n}\n'
MARKET = ('{\n  "name": "demo-market",\n  "owner": {"name": "alice"},\n  "plugins": [\n    {\n'
          '      "name": "demo",\n      "source": "./",\n      "version": "%s"\n    }\n  ]\n}\n')


def link(label, target):
    return '[' + label + '](' + target + ')'


def skill(name='do-thing', description='Does a thing.', extra_front='', body='# Do thing\n'):
    return f'---\nname: {name}\ndescription: {description}\n{extra_front}---\n{body}'


def set_env(values):
    """Set (or, for None, remove) environment variables; return the previous values to restore."""
    previous = {key: os.environ.get(key) for key in values}
    for key, value in values.items():
        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value
    return previous


def setUpModule():
    """Isolate git from the developer's configuration, global excludes and any enclosing hook."""
    home = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
    config = Path(home.name) / 'gitconfig'
    config.write_bytes(b'')
    values = dict.fromkeys(gate.GIT_LOCATION_ENV)
    values.update({'GIT_CONFIG_GLOBAL': str(config), 'GIT_CONFIG_NOSYSTEM': '1', 'XDG_CONFIG_HOME': home.name})
    previous = set_env(values)
    unittest.addModuleCleanup(home.cleanup)
    unittest.addModuleCleanup(set_env, previous)


def git(root, *args):
    subprocess.run(['git', '-C', str(root), *args], check=True, capture_output=True)


class RepoCase(unittest.TestCase):
    """One fixture repo per test: a clean baseline that each test changes in one place."""

    def make_repo(self, files=None, drop=(), init=True, newline='\n'):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        root = Path(temp.name).resolve()
        if init:
            git(root, 'init', '-q')
        base = {
            '.claude-plugin/plugin.json': PLUGIN,
            '.claude-plugin/marketplace.json': MARKET % '1.0.0',
            'skills/do-thing/SKILL.md': skill(body='# Do thing\n\nSee ' + link('readme', '../../README.md#demo') + '.\n'),
            'README.md': '# Demo\n\nUse ' + link('do-thing', 'skills/do-thing/SKILL.md') + '.\n',
        }
        base.update(files or {})
        for name, content in base.items():
            if name in drop:
                continue
            if newline != '\n' and isinstance(content, str):
                content = content.replace('\n', newline)
            self.write(root, name, content)
        if init:
            git(root, 'add', '-A')
        return root

    def write(self, root, name, content):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content if isinstance(content, bytes) else content.encode('utf-8'))
        return path

    def terms_file(self, text):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        path = Path(temp.name) / 'terms.txt'
        path.write_bytes(text if isinstance(text, bytes) else text.encode('utf-8'))
        return path

    def run_gate(self, root, terms=None):
        argv = ['--root', str(root)] + (['--terms-file', str(terms)] if terms else [])
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = gate.main(argv)
        return code, out.getvalue(), err.getvalue()

    def assertHit(self, root, location, rule, files=None, terms=None):
        """Run the gate and require exit 1 plus a hit line naming file:line and rule."""
        code, out, err = self.run_gate(root, terms)
        self.assertEqual(code, 1, out + err)
        self.assertIn(f'{location}: {rule}', out)
        self.assertIn('FAIL', out)
        return out, err

    def assertClean(self, root, terms=None):
        code, out, err = self.run_gate(root, terms)
        self.assertEqual(code, 0, out + err)
        self.assertIn('PASS: 0 hits', out)
        return out


class RequiredFixtureTests(RepoCase):
    """The six R12 verification fixtures, plus the clean baseline."""

    def test_clean_fixture_passes(self):
        out = self.assertClean(self.make_repo())
        self.assertIn('terms loaded: 0 plain, 0 regex', out)
        self.assertIn('files scanned: 4', out)

    def test_clean_fixture_with_crlf_line_endings_passes(self):
        self.assertClean(self.make_repo(newline='\r\n'))

    def test_tag_block_character(self):
        root = self.make_repo({'README.md': '# Demo\n\nhidden' + TAG_A + TAG_A + '\n'})
        out, _ = self.assertHit(root, 'README.md:3', 'invisible-char')
        self.assertIn('U+E0041', out)

    def test_stray_argument_placeholder_in_undeclared_skill(self):
        root = self.make_repo({'skills/do-thing/SKILL.md': skill(body='# Do thing\n\nRun with ' + ARG1 + '.\n')})
        self.assertHit(root, 'skills/do-thing/SKILL.md:7', 'placeholder')

    def test_home_directory_path(self):
        root = self.make_repo({'notes.txt': 'see\n' + HOME_POSIX + '\n'})
        out, err = self.assertHit(root, 'notes.txt:2', 'home-path')
        self.assertNotIn('alice', out + err)

    def test_long_description(self):
        root = self.make_repo({'skills/do-thing/SKILL.md': skill(description='x' * 1600)})
        out, _ = self.assertHit(root, 'skills/do-thing/SKILL.md:3', 'listing-length')
        self.assertIn('1600 > 1536', out)

    def test_mismatched_manifest_versions(self):
        root = self.make_repo({'.claude-plugin/marketplace.json': MARKET % '1.0.1'})
        out, _ = self.assertHit(root, '.claude-plugin/marketplace.json:8', 'version-mismatch')
        self.assertIn('1.0.0 != marketplace.json 1.0.1', out)

    def test_broken_relative_link(self):
        root = self.make_repo({'README.md': '# Demo\n\n' + link('gone', 'docs/missing.md') + '\n'})
        self.assertHit(root, 'README.md:3', 'broken-link')


class TermsTests(RepoCase):
    def test_private_term_hit_never_echoes_the_term(self):
        root = self.make_repo({'notes.txt': 'one\nthe ' + TERM.upper() + ' plan\n'})
        terms = self.terms_file(TERM + '\n')
        out, err = self.assertHit(root, 'notes.txt:2', 'private-term', terms=terms)
        self.assertNotIn(TERM, (out + err).lower())
        self.assertIn('terms loaded: 1 plain, 0 regex', out)

    def test_private_term_in_file_name_and_link_is_redacted(self):
        root = self.make_repo({
            f'notes/{TERM}-plan.md': '# Plan\n',
            'README.md': '# Demo\n\n' + link('x', f'{TERM}-gone.md') + '\n',
        })
        terms = self.terms_file(TERM + '\n')
        out, err = self.assertHit(root, f'notes/{gate.REDACTED}-plan.md:0', 'private-term', terms=terms)
        self.assertIn('README.md:3: broken-link', out)
        self.assertNotIn(TERM, (out + err).lower())

    def test_regex_term_line(self):
        root = self.make_repo({'notes.txt': 'a\nb\nid ZEBBRA42 here\n'})
        terms = self.terms_file('# comment\n\n/zeb+ra\\d+/gi\n')
        out, err = self.assertHit(root, 'notes.txt:3', 'private-term', terms=terms)
        self.assertIn('terms loaded: 0 plain, 1 regex', out)
        self.assertIn('terms-file line 3', out)
        self.assertNotIn('ZEBBRA42', out + err)

    def test_bom_and_crlf_terms_file_still_matches(self):
        root = self.make_repo({'notes.txt': TERM + '\n'})
        terms = self.terms_file(b'\xef\xbb\xbf' + (TERM + '\r\n  # note\r\n\r\n/qu+x/i\r\n').encode())
        out, _ = self.assertHit(root, 'notes.txt:1', 'private-term', terms=terms)
        self.assertIn('terms loaded: 1 plain, 1 regex', out)

    def test_bad_terms_lines_exit_2_without_echoing_content(self):
        root = self.make_repo()
        cases = {
            'unknown regex flag': '# c\n/secretword/iq\n',
            'does not compile': '# c\n/secret(word/\n',
            'matches the empty string': '# c\n/(secretword)?/\n',
        }
        for reason, text in cases.items():
            with self.subTest(reason=reason):
                code, out, err = self.run_gate(root, self.terms_file(text))
                self.assertEqual(code, 2)
                self.assertIn('terms file line 2', err)
                self.assertIn(reason, err)
                self.assertNotIn('secret', out + err)
                self.assertNotIn('Traceback', err)

    def test_missing_terms_file_exits_2(self):
        root = self.make_repo()
        code, out, err = self.run_gate(root, Path(self.terms_file('x\n').parent) / 'absent.txt')
        self.assertEqual(code, 2)
        self.assertIn('terms file not found', err)
        self.assertEqual(out, '')

    def test_term_parsing(self):
        terms = gate.load_terms(self.terms_file('  plain words  \n#x\n/a.c/ms\n/re/yudv\n'))
        self.assertEqual([(n, r) for n, _, r in terms], [(1, False), (3, True), (4, True)])
        self.assertTrue(terms[0][1].search('PLAIN WORDS'))
        self.assertFalse(terms[0][1].search('plain  words'))
        self.assertTrue(terms[1][1].search('a\nc'))
        self.assertFalse(terms[2][1].search('RE'))


class FileSelectionTests(RepoCase):
    def test_untracked_is_scanned_and_ignored_is_not(self):
        root = self.make_repo({'.gitignore': 'private/\n', 'private/n.txt': HOME_POSIX + '\n'})
        self.assertClean(root)
        self.write(root, 'draft/n.txt', HOME_POSIX + '\n')
        self.assertHit(root, 'draft/n.txt:1', 'home-path')

    def test_tracked_missing_binary_and_non_utf8(self):
        root = self.make_repo({'gone.txt': 'x\n', 'img.bin': b'\x89PNG\x00\x01' + HOME_POSIX.encode()})
        git(root, 'add', 'gone.txt')
        (root / 'gone.txt').unlink()
        out = self.assertClean(root)
        self.assertIn('binary 1, missing 1', out)
        self.write(root, 'latin.txt', b'ok\ncaf\xe9\n')
        self.assertHit(root, 'latin.txt:2', 'unreadable')

    def test_tracked_file_is_scanned(self):
        root = self.make_repo({'kept.txt': 'x' + ZERO_WIDTH + '\n'})
        git(root, 'add', 'kept.txt')
        self.assertHit(root, 'kept.txt:1', 'invisible-char')

    def test_extensionless_file_is_scanned_for_invisible_chars(self):
        root = self.make_repo({'NOTES': 'a\nb' + ZERO_WIDTH + '\n'})
        out, _ = self.assertHit(root, 'NOTES:2', 'invisible-char')
        self.assertIn('U+200B', out)


class PathPatternTests(RepoCase):
    def scan(self, text, name='notes.txt'):
        g = gate.Gate(Path('.').resolve(), [])
        g.scan_text(name, Path(name), text)
        return [(line, rule) for _, line, rule, _ in g.hits]

    def test_positive_cases(self):
        cases = {
            HOME_POSIX: 'home-path', HOME_MAC: 'home-path', HOME_WIN: 'home-path',
            HOME_WIN.replace('\\', '\\\\'): 'home-path', HOME_WIN.replace('\\', '/').lower(): 'home-path',
            DRIVE: 'drive-path', DRIVE.replace('/', '\\'): 'drive-path', 'file' + COLON + '///' + DRIVE: 'drive-path',
            HOME_MOUNTS[0]: 'home-path', HOME_MOUNTS[1]: 'home-path', HOME_MOUNTS[2].upper(): 'home-path',
            '{"out": "done' + ESC_N + HOME_WIN.replace('\\', '\\\\') + '"}': 'home-path',
            '"done' + ESC_N + HOME_POSIX + '"': 'home-path', 'a' + ESC_T + HOME_MAC: 'home-path',
            'x' + ESC_N + '\\' + ESC_R + HOME_POSIX: 'home-path',
            FILE_URI + HOME_POSIX: 'home-path', FILE_URI + HOME_MAC: 'home-path',
            FILE_URI + HOME_MOUNTS[1]: 'home-path', '<' + FILE_URI + HOME_POSIX + '>': 'home-path',
            VAULT: 'vault-path', VAULT.replace('/', '\\').upper(): 'vault-path', OBSIDIAN: 'vault-path',
        }
        for text, rule in cases.items():
            with self.subTest(rule=rule, n=len(text)):
                self.assertEqual(self.scan('x\n`' + text + '`\n'), [(2, rule)])

    def test_home_path_wins_over_drive_path(self):
        self.assertEqual(self.scan(HOME_WIN + ' and ' + DRIVE), [(1, 'home-path'), (1, 'drive-path')])

    def test_non_hits(self):
        texts = [
            'https' + COLON + '//example.com/home/alice/page', 'http' + COLON + '//127.0.0.1:8080/',
            'screenshot' + COLON + '\\s*', 'wiki/authored/demo/x.md', 'wiki/authored/demo/backlog/item.md',
            '~/notes/x.md', '~/' + 'home/x', '/home/<name>/x', '/Users/<name>/x', '/home/{user}/x',
            '/home/' + DOLLAR + 'USER/x', '/Users/%USERNAME%/x', '/Users/.../x', 'a/home/alice',
            '/c/' + 'Users' + '/<name>/x', 'docs/c/' + 'Users' + '/alice',
            r'\w' + COLON + r'\s', 'pattern [A-Za-z]' + COLON + '[\\\\/]', 'key' + COLON + '/value',
            'vault-path rule', 'the vault holds notes', ARG1 + ' and ' + ARGS,
            # Relative paths with escaped or doubled separators, and URL or label paths.
            '"src' + BS * 2 + 'home' + BS * 2 + 'index.js"', '"components' + BS * 2 + 'Users' + BS * 2 + 'List.tsx"',
            'a//' + 'home' + '//x', 'GET' + COLON + '/' + 'users/42', 'url' + COLON + '/' + 'users/me',
            'http' + COLON + '//localhost' + COLON + '/' + 'users/1', 'https' + COLON + '//' + 'users/list',
            # A host named home or Users, and file or ssh URIs whose user segment is not real.
            'https' + COLON + '//' + 'home/x', 'http' + COLON + '//' + 'Users/x', '"src' + BS + 'home' + BS + 'x"',
            FILE_URI + '/' + 'home' + '/<name>/x', 'svn+ssh' + COLON + '//host/' + 'home' + '/x',
        ]
        for text in texts:
            with self.subTest(n=texts.index(text)):
                self.assertEqual(self.scan(text + '\n'), [])

    def test_placeholder_only_in_skill_files(self):
        root = self.make_repo({'tool.py': 'x = "' + ARG1 + '"\n', 'app.js': "s.replace(/(a)/, '" + ARG1 + "')\n",
                               'docs/notes.md': 'Use ' + ARGS + '.\n'})
        self.assertClean(root)

    def test_manifest_and_skill_name_rules(self):
        root = self.make_repo(drop=('.claude-plugin/marketplace.json',))
        self.assertHit(root, '.claude-plugin/marketplace.json:0', 'manifest')
        root = self.make_repo({'.claude-plugin/marketplace.json': (MARKET % '1.0.0').replace('"demo"', '"other"')})
        self.assertHit(root, '.claude-plugin/marketplace.json:0', 'manifest')
        root = self.make_repo({'.claude-plugin/plugin.json': '{"name": "demo",\n'})
        self.assertHit(root, '.claude-plugin/plugin.json:0', 'manifest')
        root = self.make_repo({'skills/do-thing/SKILL.md': skill(name='do-other')})
        self.assertHit(root, 'skills/do-thing/SKILL.md:2', 'skill-name')
        root = self.make_repo({'skills/do-thing/SKILL.md': '---\ndescription: d\n---\n'})
        self.assertHit(root, 'skills/do-thing/SKILL.md:1', 'skill-name')
        root = self.make_repo({'skills/do-thing/SKILL.md': skill(name='"do-thing"  # quoted')})
        self.assertClean(root)


class PlaceholderTests(RepoCase):
    def test_declared_arguments_make_placeholders_intended(self):
        body = '# Do thing\n\nFirst ' + ARG1 + ', all ' + ARGS + ', one ' + ARGS + '[0].\n'
        declared = {
            'argument-hint': 'argument-hint: <file> [mode]\n',
            'arguments list': 'arguments:\n  - file\n',
            'arguments inline': 'arguments: [file]\n',
        }
        for label, front in declared.items():
            with self.subTest(label=label):
                self.assertClean(self.make_repo({'skills/do-thing/SKILL.md': skill(extra_front=front, body=body)}))

    def test_empty_declarations_do_not_count(self):
        body = '# Do thing\n\nAll ' + ARGS + '.\n'
        for front in ('argument-hint: ""\n', 'argument-hint: >\n  multi\n', 'arguments: []\n', 'arguments:\n'):
            with self.subTest(front=front):
                root = self.make_repo({'skills/do-thing/SKILL.md': skill(extra_front=front, body=body)})
                code, out, _ = self.run_gate(root)
                self.assertEqual(code, 1)
                self.assertRegex(out, r'skills/do-thing/SKILL\.md:\d+: placeholder')

    def test_placeholder_inside_fence_is_still_a_hit(self):
        body = '# Do thing\n\n```bash\necho "' + ARG1 + '"\n```\n'
        self.assertHit(self.make_repo({'skills/do-thing/SKILL.md': skill(body=body)}),
                       'skills/do-thing/SKILL.md:8', 'placeholder')


class LinkTests(RepoCase):
    def test_links_in_code_are_not_checked(self):
        bad = link('x', 'gone.md')
        text = '# Demo\n\n```md\n' + bad + '\n```\n\n`' + bad + '` and ``' + bad + '``\n\n~~~\n' + bad + '\n~~~\n'
        self.assertClean(self.make_repo({'README.md': text}))

    def test_fragments(self):
        doc = '# Demo\n\n## Second Part\n\n<a id="custom"></a>\n'
        good = '\n'.join(link('x', 'docs/a.md' + f) for f in ('#second-part', '#custom', '#demo', '')) + '\n'
        self.assertClean(self.make_repo({'docs/a.md': doc, 'README.md': '# Demo\n\n' + good}))
        root = self.make_repo({'docs/a.md': doc, 'README.md': '# Demo\n\n' + link('x', 'docs/a.md#missing') + '\n'})
        out, _ = self.assertHit(root, 'README.md:3', 'broken-link')
        self.assertIn('anchor not found', out)
        root = self.make_repo({'README.md': '# Demo\n\n' + link('x', '#nowhere') + '\n'})
        self.assertHit(root, 'README.md:3', 'broken-link')

    def test_reference_definitions_remote_and_escapes(self):
        text = ('# Demo\n\n[ok]: skills/do-thing/SKILL.md\n[web]: https' + COLON + '//example.com/x\n'
                + link('mail', 'mailto' + COLON + 'a@example.com') + '\n')
        self.assertClean(self.make_repo({'README.md': text}))
        root = self.make_repo({'README.md': '# Demo\n\n[ref]: docs/none.md\n'})
        self.assertHit(root, 'README.md:3', 'broken-link')
        root = self.make_repo({'docs/a.md': '# A\n\n' + link('up', '../../outside.md') + '\n'})
        out, _ = self.assertHit(root, 'docs/a.md:3', 'broken-link')
        self.assertIn('leaves the repository root', out)

    def test_link_must_match_the_file_list_exactly(self):
        root = self.make_repo({'README.md': '# Demo\n\n' + link('x', 'skills/do-thing/skill.md') + '\n'})
        self.assertHit(root, 'README.md:3', 'broken-link')
        root = self.make_repo({'.gitignore': 'local/\n', 'local/notes.md': '# Notes\n',
                               'README.md': '# Demo\n\n' + link('x', 'local/notes.md') + '\n'})
        out, _ = self.assertHit(root, 'README.md:3', 'broken-link')
        self.assertIn('not in the scanned file list', out)
        root = self.make_repo({'README.md': '# Demo\n\n' + link('dir', 'skills/') + ' ' + link('top', './') + '\n'})
        self.assertClean(root)

    def test_hygiene_text_in_link_target_is_withheld(self):
        root = self.make_repo({'README.md': '# Demo\n\n' + link('x', 'file.md#' + HOME_POSIX) + '\n'})
        out, err = self.assertHit(root, 'README.md:3', 'broken-link')
        self.assertIn('(target withheld)', out)
        self.assertNotIn('alice', out + err)


class RedactionTests(RepoCase):
    """Matched text never reaches the output, whatever the term's context or overlap."""

    def test_anchored_regex_term_in_a_path_is_redacted(self):
        root = self.make_repo({f'docs/{QUOKKA}': 'x\n'})
        out, err = self.assertHit(root, f'docs/{gate.REDACTED}:0', 'private-term',
                                  terms=self.terms_file(f'/{QUOKKA}$/\n'))
        self.assertNotIn(QUOKKA, out + err)

    def test_lookbehind_regex_term_in_a_link_target_is_withheld(self):
        root = self.make_repo({'README.md': '# Demo\n\n' + link('x', QUOKKA + '.md') + '\n'})
        out, err = self.assertHit(root, 'README.md:3', 'broken-link', terms=self.terms_file('/(?<=\\()' + QUOKKA + '/\n'))
        self.assertIn('(target withheld)', out)
        self.assertNotIn(QUOKKA, out + err)

    def test_link_climbing_into_a_profile_directory_is_withheld(self):
        target = '../../../../' + 'Users' + '/bob/x.md'
        root = self.make_repo({'docs/a.md': '# A\n\n' + link('x', target) + '\n'})
        out, err = self.assertHit(root, 'docs/a.md:3', 'broken-link')
        self.assertIn('(target withheld)', out)
        self.assertNotIn('bob', out + err)
        root = self.make_repo({'docs/a.md': '# A\n\n' + link('x', 'home/missing.md') + '\n'})
        out, _ = self.assertHit(root, 'docs/a.md:3', 'broken-link')
        self.assertIn('home/missing.md: target does not exist', out)

    def test_term_matching_only_the_named_path_withholds_the_link_target(self):
        files = {f'docs/{QUOKKA}': 'x\n', 'hush/x.md': '# H\n',
                 'docs/a.md': '# A\n\n' + link('a', QUOKKA + '#part') + '\n' + link('b', '../hush/missing.md') + '\n'}
        root = self.make_repo(files)
        out, err = self.assertHit(root, 'docs/a.md:3', 'broken-link', terms=self.terms_file(f'/{QUOKKA}$/\n/^hush\\//\n'))
        self.assertIn('docs/a.md:4: broken-link: (target withheld)', out)
        self.assertNotIn(QUOKKA, out + err)
        self.assertNotIn('hush', out + err)

    def test_overlapping_terms_are_redacted_as_one_span(self):
        root = self.make_repo({'docs/johnsmithson.md': '# x\n'})
        out, err = self.assertHit(root, f'docs/{gate.REDACTED}.md:0', 'private-term',
                                  terms=self.terms_file('smith\njohnsmithson\n'))
        self.assertNotIn('john', out + err)
        self.assertNotIn('son.md', out + err)
        terms = gate.load_terms(self.terms_file('foobar\nbarbaz\n'))
        self.assertEqual(gate.redact('xfoobarbazx', terms), 'x' + gate.REDACTED + 'x')
        self.assertEqual(gate.redact('foobar barbaz', terms), gate.REDACTED + ' ' + gate.REDACTED)
        adjacent = gate.load_terms(self.terms_file('foo\nbar\n'))
        self.assertEqual(gate.redact('<foobar>', adjacent), '<' + gate.REDACTED + '>')

    def test_unreadable_link_target_detail_names_no_path(self):
        root = self.make_repo({'notes.md/inner.txt': 'x\n', 'README.md': '# Demo\n\n' + link('x', 'notes.md#part') + '\n'})
        out, err = self.assertHit(root, 'README.md:3', 'broken-link')
        self.assertIn('target cannot be checked (', out)
        self.assertNotIn(root.name, out + err)

    def test_values_holding_hygiene_text_are_withheld(self):
        for target in ('%2F' + 'home' + '%2Fbob%2Fx.md', 'C%3A%5C' + 'Users' + '%5Cbob%5Cx.md'):
            with self.subTest(n=len(target)):
                root = self.make_repo({'README.md': '# Demo\n\n' + link('x', target) + '\n'})
                out, err = self.assertHit(root, 'README.md:3', 'broken-link')
                self.assertIn('(target withheld)', out)
                self.assertNotIn('bob', out + err)
        root = self.make_repo({'.claude-plugin/marketplace.json': MARKET % DRIVE})
        out, _ = self.assertHit(root, '.claude-plugin/marketplace.json:8', 'version-mismatch')
        self.assertIn('marketplace.json ' + gate.WITHHELD, out)
        self.assertNotIn('data', out)
        root = self.make_repo({'.claude-plugin/marketplace.json': MARKET % '2.0.0'})
        out, _ = self.assertHit(root, '.claude-plugin/marketplace.json:8', 'version-mismatch',
                                terms=self.terms_file('/(?<="version": ")2/\n'))
        self.assertIn(f'plugin.json {gate.WITHHELD} != marketplace.json {gate.WITHHELD}', out)


class FailClosedTests(RepoCase):
    def test_terms_files_that_load_nothing_or_hold_control_characters_exit_2(self):
        root = self.make_repo()
        cases = {
            'empty': (b'', 'has no terms'),
            'comments only': (b'# one\n\n  # two\n', 'has no terms'),
            'NUL in a term': (b'# c\nsecret' + b'\x00' + b'word\n', 'line 2: contains a control character'),
            'UTF-16 without BOM': ('secretword\n'.encode('utf-16-le'), 'line 1: contains a control character'),
        }
        for label, (data, message) in cases.items():
            with self.subTest(label=label):
                code, out, err = self.run_gate(root, self.terms_file(data))
                self.assertEqual(code, 2, out + err)
                self.assertIn(message, err)
                self.assertNotIn('secret', out + err)

    def test_lone_cr_terms_file_splits_into_lines(self):
        terms = gate.load_terms(self.terms_file(b'alpha\rbeta\r'))
        self.assertEqual([number for number, _, _ in terms], [1, 2])

    def test_empty_root_exits_2(self):
        code, _, err = self.run_gate('')
        self.assertEqual(code, 2)
        self.assertIn('root is empty', err)

    def test_git_location_environment_is_ignored(self):
        root = self.make_repo({'a-only.txt': HOME_POSIX + '\n'})
        other = self.make_repo({'b-only.txt': DRIVE + '\n'})
        previous = set_env({'GIT_DIR': str(other / '.git'), 'GIT_WORK_TREE': str(other),
                            'GIT_INDEX_FILE': str(other / '.git' / 'index')})
        self.addCleanup(set_env, previous)
        out, _ = self.assertHit(root, 'a-only.txt:1', 'home-path')
        self.assertNotIn('b-only.txt', out)

    def test_closed_output_pipe_exits_quietly(self):
        root = self.make_repo({'many.txt': (DRIVE + '\n') * 40000})
        proc = subprocess.Popen([sys.executable, '-B', str(SCRIPT), '--root', str(root)],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        first = proc.stdout.readline()
        proc.stdout.close()
        err = proc.stderr.read().decode('utf-8', errors='replace')
        proc.stderr.close()
        self.assertEqual(proc.wait(timeout=120), 1, err)
        self.assertIn(b'drive-path', first)
        self.assertNotIn('Traceback', err)

    def test_span_overlap(self):
        merged = gate.merge([(10, 12, 1), (0, 3, 1), (2, 5, 2), (5, 6, 1)])
        self.assertEqual(merged, [[0, 6], [10, 12]])
        expected = {(6, 10): False, (5, 7): True, (12, 20): False, (9, 11): True, (0, 1): True, (3, 4): True}
        for (start, end), hit in expected.items():
            with self.subTest(start=start, end=end):
                self.assertEqual(gate.overlaps(merged, start, end), hit)
        self.assertFalse(gate.overlaps([], 0, 5))

    def test_line_index(self):
        lines = gate.Lines('ab\ncd\n\ne')
        self.assertEqual([lines.line(o) for o in (0, 2, 3, 6, 7)], [1, 1, 2, 3, 4])
        self.assertEqual([lines.column(o) for o in (0, 2, 4, 7)], [1, 3, 2, 1])
        self.assertEqual(lines.offset(2, 2), 4)


# Expected counts come from running the awk in skills/yoda/SKILL.md section 2 on each frontmatter.
LENGTH_CASES = {
    'quoted with comments': ('description: "abc # x"\nwhen_to_use: \'hi\' # comment\n', 9),
    'quote then comment only': ('description: " # x\n', 0),
    'inner quotes': ('description: "a \'b\' #c"\n', 4),
    'plain with comment': ('description: hello world # note\n', 11),
    'multi-line plain': ('description: first line\n  second line\n\n  third # c\nwhen_to_use: a\n', 29),
    'folded': ('description: >\n  alpha beta\n  gamma\n', 17),
    'folded strip': ('description: >-\n  alpha beta\n  gamma\n', 16),
    'literal joins with spaces': ('description: |\n  one\n\n  two\n', 8),
    'keep with dash in comment': ('description: |+ # x-y\n  one\n', 3),
    'trailing space and CR': ('description: abc   \r\nwhen_to_use: "q"  \r\n', 4),
    'repeated key and column-0 comment': ('description: aaaa\ndescription: bb\n# top\n  ignored\n', 2),
    'no space after colon': ('description:abc\n', 3),
    'codepoints': ('description: caf' + chr(0xE9) + ' ' + chr(0x65E5) + chr(0x672C) + ' ' + chr(0x1F642) + '\n', 9),
    'indented comment line is kept': ('description: a\n  # b\n', 1),
    'tab before comment': ('description:\t x\t#y\n', 1),
}


class ListingLengthTests(RepoCase):
    def test_awk_table(self):
        for label, (front, expected) in LENGTH_CASES.items():
            with self.subTest(label=label):
                self.assertEqual(gate.listing_length('---\nname: x\n' + front + '---\nbody\n'), expected)

    def test_no_frontmatter_measures_nothing(self):
        self.assertIsNone(gate.listing_length('description: abc\n'))
        self.assertIsNone(gate.listing_length('---\ndescription: abc\n'))
        self.assertIsNone(gate.listing_length(chr(0xFEFF) + '---\ndescription: abc\n---\n'))

    def test_boundary(self):
        front = 'when_to_use: ' + 'w' * 536 + '\n'
        root = self.make_repo({'skills/do-thing/SKILL.md': skill(description='d' * 1000, extra_front=front)})
        self.assertClean(root)
        root = self.make_repo({'skills/do-thing/SKILL.md': skill(description='d' * 1001, extra_front=front)})
        out, _ = self.assertHit(root, 'skills/do-thing/SKILL.md:3', 'listing-length')
        self.assertIn('1537 > 1536', out)

    def test_folded_block_counts_its_newline(self):
        root = self.make_repo({'skills/do-thing/SKILL.md': skill(description='>\n  ' + 'f' * 1536)})
        out, _ = self.assertHit(root, 'skills/do-thing/SKILL.md:3', 'listing-length')
        self.assertIn('1537 > 1536', out)


class CliTests(RepoCase):
    def cli(self, *args):
        return subprocess.run([sys.executable, '-B', str(SCRIPT), *args], capture_output=True,
                              encoding='utf-8', errors='replace', timeout=120)

    def test_exit_codes_and_output(self):
        root = self.make_repo()
        clean = self.cli('--root', str(root))
        self.assertEqual(clean.returncode, 0, clean.stdout + clean.stderr)
        self.assertIn('PASS: 0 hits', clean.stdout)
        self.write(root, 'notes.txt', DRIVE + '\n')
        hit = self.cli('--root', str(root))
        self.assertEqual(hit.returncode, 1)
        self.assertIn('notes.txt:1: drive-path', hit.stdout)
        self.assertIn('hits by rule: ', hit.stdout)
        missing = self.cli('--root', str(root), '--terms-file', str(root / 'absent.txt'))
        self.assertEqual(missing.returncode, 2)
        bad_root = self.cli('--root', str(root / 'absent'))
        self.assertEqual(bad_root.returncode, 2)
        for run in (missing, bad_root):
            self.assertIn('repo_gate: error:', run.stderr)
            self.assertNotIn('Traceback', run.stderr)

    def test_root_must_be_a_work_tree_top_level(self):
        root = self.make_repo(init=False)
        self.assertEqual(self.run_gate(root)[0], 2)
        git(root, 'init', '-q')
        self.assertEqual(self.run_gate(root / 'skills')[0], 2)

    def test_abbreviated_option_is_a_usage_error(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(gate.main(['--term', 'x']), 2)


if __name__ == '__main__':
    unittest.main()
