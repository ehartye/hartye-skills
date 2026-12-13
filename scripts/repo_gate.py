#!/usr/bin/env python3
"""Read-only lint and hygiene gate for this plugin repository.

Usage: python -B scripts/repo_gate.py [--root DIR] [--terms-file PATH]

Scans every tracked and untracked, non-ignored file (git ls-files -co --exclude-standard)
and prints one line per hit as `path:line: rule[: detail]`, then a summary. Line 0 means the
hit concerns the whole file or its path, not one line.

Exit codes: 0 no hits, 1 at least one hit, 2 the scan could not run (bad root, git failure,
missing or unreadable terms file, bad terms line). Python 3.14, standard library only.

Rules:
  private-term      a term from --terms-file in file contents or in a repo-relative path
  home-path         an absolute home-directory path (drive Users folder, /Users/<name>, /home/<name>)
  drive-path        a drive-letter absolute path
  vault-path        a path segment ending in "vault" followed by a separator, or an Obsidian URI
  version-mismatch  plugin.json version differs from its marketplace.json plugins[] entry
  manifest          a manifest is missing or unparseable, or has no matching plugins[] entry
  skill-name        skills/<dir>/SKILL.md frontmatter name is missing or differs from <dir>
  listing-length    description + when_to_use over 1,536 characters, measured as yoda measures it
  placeholder       argument placeholders in a SKILL.md whose frontmatter declares no arguments
  broken-link       a relative Markdown link whose target or #fragment does not resolve
  invisible-char    format/control characters, unusual spaces, variation selectors, tag block
  unreadable        a text file (no NUL byte) that is not valid UTF-8, or cannot be read

Terms file: one term per line. Blank lines are ignored, a line whose first non-space character is
'#' is a comment, '/pattern/flags' is a Python regular expression (flags i, m, s honoured; g, y,
u, d, v accepted and ignored; any other flag is an error), and any other line is a
case-insensitive substring. Matched text is never printed, and every output line is redacted
against the loaded terms.
"""
import argparse
import json
import posixpath
import re
import subprocess
import sys
import unicodedata
from pathlib import Path
from urllib.parse import unquote, urlsplit

LISTING_CAP = 1536
REDACTED = '[redacted]'
RULES = ('private-term', 'home-path', 'drive-path', 'vault-path', 'version-mismatch', 'manifest',
         'skill-name', 'listing-length', 'placeholder', 'broken-link', 'invisible-char', 'unreadable')

# Generic hygiene patterns. Each literal is split so this file never matches its own rules.
_SEP = r'[\\/]'
# A drive letter is one ASCII letter that is not part of a word and not an escape sequence
# (a preceding backslash excludes regex and string escapes such as \w followed by a colon).
_DRIVE = r'(?<![A-Za-z0-9_\\])[A-Za-z]' + ':'
# A real user segment starts with a word character, so <name>, {x}, $VAR, %VAR%, ~ and ... are
# placeholder forms and never hit.
_USER = r'\w'
HOME_PATTERNS = (
    re.compile(_DRIVE + _SEP + '+' + r'(?:users|documents and settings)' + _SEP + '+' + _USER, re.I),
    re.compile(r'(?<![\w.~-])' + _SEP + r'(?:Users|home)' + _SEP + _USER),
    # Drive-mounted Windows profiles as Git Bash, WSL and Cygwin spell them.
    re.compile(r'(?<![\w.~-])' + _SEP + r'(?:(?:mnt|cygdrive)' + _SEP + r')?[A-Za-z]' + _SEP + r'users'
               + _SEP + '+' + _USER, re.I),
)
DRIVE_PATTERN = re.compile(_DRIVE + _SEP)
VAULT_PATTERN = re.compile('vault' + _SEP + '|' + 'obsidian' + ':' + '/' + '{2}', re.I)

PLACEHOLDER_PATTERN = re.compile(r'\$(?:[0-9]|ARGUMENTS(?:\[[0-9]+\])?(?![A-Za-z0-9_]))')
REGEX_FLAGS = {'i': re.I, 'm': re.M, 's': re.S, 'g': 0, 'y': 0, 'u': 0, 'd': 0, 'v': 0}


class SetupError(Exception):
    """The scan cannot run; reported on stderr with exit code 2."""


def invisible(char):
    """audit_scan's unicode set plus the whole tag block."""
    cp, category = ord(char), unicodedata.category(char)
    return ((category in {'Cf', 'Cc', 'Cs', 'Zl', 'Zp'} and char not in '\n\r\t')
            or (category == 'Zs' and cp != 32)
            or 0xFE00 <= cp <= 0xFE0F or 0xE0100 <= cp <= 0xE01EF or 0xE0000 <= cp <= 0xE007F)


def line_of(text, offset):
    return text.count('\n', 0, offset) + 1


def column_of(text, offset):
    return offset - (text.rfind('\n', 0, offset) + 1) + 1


# ---------------------------------------------------------------- terms file

def load_terms(path):
    """Return [(terms-file line number, compiled pattern, is_regex)]; raise SetupError on any fault."""
    try:
        raw = Path(path).read_bytes()
    except FileNotFoundError:
        raise SetupError('terms file not found') from None
    except OSError:
        raise SetupError('terms file cannot be read') from None
    try:
        text = raw.decode('utf-8-sig')
    except UnicodeDecodeError:
        raise SetupError('terms file is not valid UTF-8') from None
    terms = []
    for number, line in enumerate(text.split('\n'), 1):
        entry = line.strip()
        if not entry or entry.startswith('#'):
            continue
        match = re.fullmatch(r'/(.*)/([A-Za-z]*)', entry, re.S)
        if match:
            flags = 0
            for flag in match[2]:
                if flag not in REGEX_FLAGS:
                    raise SetupError(f'terms file line {number}: unknown regex flag')
                flags |= REGEX_FLAGS[flag]
            try:
                pattern = re.compile(match[1], flags)
            except (re.error, ValueError, OverflowError, RecursionError):
                raise SetupError(f'terms file line {number}: regex does not compile') from None
            if pattern.search('') is not None:
                raise SetupError(f'terms file line {number}: regex matches the empty string')
            terms.append((number, pattern, True))
        else:
            terms.append((number, re.compile(re.escape(entry), re.I), False))
    return terms


def redact(text, terms):
    for _, pattern, _ in terms:
        text = pattern.sub(lambda m: REDACTED if m.group(0) else '', text)
    return text


def term_hits(text, terms):
    """Yield (offset, terms-file line) once per term per line."""
    for number, pattern, _ in terms:
        seen = set()
        for match in pattern.finditer(text):
            if not match.group(0):
                continue
            line = line_of(text, match.start())
            if line not in seen:
                seen.add(line)
                yield match.start(), number


# ---------------------------------------------------------------- frontmatter

def frontmatter_lines(text):
    """Lines between a line-1 '---' and the next '---' (trailing space and CR trimmed), or None."""
    lines = text.split('\n')
    if not lines or lines[0].rstrip(' \t\r') != '---':
        return None
    body = []
    for index, line in enumerate(lines[1:], 2):
        line = line.rstrip(' \t\r')
        if line == '---':
            return body
        body.append((index, line))
    return None


def frontmatter_value(front, key):
    """(line number, raw inline value, index in front) of a column-0 key, or three Nones."""
    for index, (number, line) in enumerate(front):
        if line.startswith(key + ':'):
            return number, line[len(key) + 1:].strip(), index
    return None, None, None


def plain_scalar(value):
    value = re.sub(r'[ \t]+#.*', '', value, count=1)
    if len(value) >= 2 and value[0] == value[-1] and value[0] in '"\'':
        value = value[1:-1]
    return value.strip()


def listing_length(text):
    """Measure description + when_to_use exactly as yoda's awk does, or return None.

    Port of the Step 2 length command in skills/yoda/SKILL.md, section 2 ("The description is the
    triggering mechanism"). Behaviour kept from the awk: lines split on LF only; each line's
    trailing spaces, tabs and CR trimmed; frontmatter only when line 1 is exactly '---'; a
    column-0 'description:' or 'when_to_use:' starts a value (a repeat resets it) and any other
    column-0 line ends it; continuation lines lose leading whitespace, blank ones are dropped and
    the rest are joined with one space (block scalars too); a block scalar ('>' or '|' after the
    colon) gains one trailing newline unless the indicator text contains '-'; a quoted value loses
    its opening quote and its closing quote with any trailing ' #comment' (awk's leftmost-longest
    gsub); a plain value loses everything from its first whitespace-then-'#'. Characters are
    codepoints. Like the awk, an unclosed frontmatter block yields no total (None).
    """
    lines = text.split('\n')
    if text.endswith('\n'):
        lines.pop()
    values, blocks, key = {}, {}, ''
    for number, line in enumerate(lines, 1):
        line = re.sub(r'[ \t\r]+\Z', '', line)
        if number == 1:
            if line != '---':
                return None
            continue
        if line == '---':
            total = 0
            for name in ('description', 'when_to_use'):
                if name not in values:
                    continue
                value = values[name]
                if blocks[name]:
                    value += '' if '-' in blocks[name] else '\n'
                elif value[:1] in ('"', "'"):
                    # Trailing alternative first: Python alternation is leftmost-first, awk's gsub
                    # is leftmost-longest, and at offset 0 the trailing form is the longer match.
                    value = re.sub(r'["\'][ \t]*(?:#.*)?\Z|\A["\']', '', value, flags=re.S)
                else:
                    value = re.sub(r'[ \t]+#.*', '', value, count=1, flags=re.S)
                total += len(value)
            return total
        match = re.match(r'(description|when_to_use):', line)
        if match:
            key = match[1]
            line = re.sub(r'\A[^:]*:[ \t]*', '', line, count=1)
            values[key] = ''
            blocks[key] = line if re.match(r'[>|]', line) else ''
            if blocks[key]:
                line = ''
        elif re.match(r'[^ \t]', line):
            key = ''
        if not key:
            continue
        line = re.sub(r'\A[ \t]+', '', line)
        if line:
            values[key] = values[key] + (' ' if values[key] else '') + line
    return None


def arguments_declared(front):
    """True when the frontmatter declares `arguments` or a nonempty single-line `argument-hint`."""
    _, hint, _ = frontmatter_value(front, 'argument-hint')
    if hint and hint not in {'""', "''"} and hint[0] not in '#>|':
        return True
    _, value, index = frontmatter_value(front, 'arguments')
    if value is None:
        return False
    value = re.sub(r'(?:\A|[ \t]+)#.*', '', value, count=1).strip()
    if value and value not in {'""', "''", '[]', '{}', '~', 'null'} and value[0] not in '>|':
        return True
    if value and value[0] not in '>|':
        return False
    following = front[index + 1:index + 2]
    return bool(following and following[0][1][:1] in (' ', '\t') and following[0][1].strip())


# ---------------------------------------------------------------- Markdown links (audit_scan port)

def prose(text, inline=True):
    """Mask fenced and inline code, keeping line positions (port of audit_scan.prose)."""
    lines = text.splitlines(keepends=True)
    fence = None
    for i, line in enumerate(lines):
        match = re.match(r'^ {0,3}(`{3,}|~{3,})', line)
        if fence:
            if match and match[1][0] == fence[0] and len(match[1]) >= len(fence):
                fence = None
            lines[i] = '\n' if line.endswith('\n') else ''
        elif match:
            fence = match[1]
            lines[i] = '\n' if line.endswith('\n') else ''
        elif inline:
            lines[i] = re.sub(r'(`+)([^`]*?)\1', lambda m: ' ' * len(m[0]), line)
    return ''.join(lines)


def anchors(text):
    """ATX heading slugs and explicit HTML ids (port of audit_scan.anchors)."""
    result, used = set(), set()
    for line in prose(text, inline=False).splitlines():
        match = re.match(r'^ {0,3}#{1,6}\s+(.+?)(?:\s+#+\s*)?$', line)
        if not match:
            continue
        title = re.sub(r'<[^>]*>', '', match[1]).lower()
        slug = ''.join(c for c in title if c in '-_ ' or unicodedata.category(c)[0] in 'LNM')
        slug = slug.replace(' ', '-')
        candidate, suffix = slug, 0
        while candidate in used:
            suffix += 1
            candidate = f'{slug}-{suffix}'
        used.add(candidate)
        result.add(candidate)
    result.update(re.findall(r'<(?:a|[a-z][a-z0-9]*)\b[^>]*\b(?:id|name)=["\']([^"\']+)["\']', prose(text), re.I))
    return result


INLINE_LINK = re.compile(r'!?\[[^\]]*\]\(\s*(<[^>\n]+>|(?:[^\s()]|\([^()]*\))+)\s*(?:["\'][^\n]*?["\']\s*)?\)')
REFERENCE_DEF = re.compile(r'^ {0,3}\[[^\]]+\]:\s*(<[^>\n]+>|\S+)', re.M)


def is_hygiene_text(text):
    return any(p.search(text) for p in HOME_PATTERNS) or DRIVE_PATTERN.search(text) or VAULT_PATTERN.search(text)


# ---------------------------------------------------------------- scanner

class Gate:
    def __init__(self, root, terms):
        self.root = root
        self.terms = terms
        self.hits = []
        self.scanned = 0
        self.skipped = {'binary': 0, 'missing': 0, 'symlink': 0, 'not a file': 0}
        self.anchor_cache = {}
        self.listed, self.listed_dirs = set(), {'.'}

    def hit(self, path, line, rule, detail=''):
        self.hits.append((path, line, rule, detail))

    def run(self, files):
        self.listed = set(files)
        for rel in files:
            parent = posixpath.dirname(rel)
            while parent and parent not in self.listed_dirs:
                self.listed_dirs.add(parent)
                parent = posixpath.dirname(parent)
        for rel in files:
            for _, number in term_hits(rel, self.terms):
                self.hit(rel, 0, 'private-term', f'in file path (terms-file line {number})')
            full = self.root / rel
            if full.is_symlink() or full.is_junction():
                self.skipped['symlink'] += 1
                continue
            if not full.exists():
                self.skipped['missing'] += 1
                continue
            if not full.is_file():
                self.skipped['not a file'] += 1
                continue
            try:
                data = full.read_bytes()
            except OSError as exc:
                self.hit(rel, 0, 'unreadable', f'cannot read file ({type(exc).__name__})')
                continue
            if b'\x00' in data:
                self.skipped['binary'] += 1
                continue
            self.scanned += 1
            try:
                text = data.decode('utf-8')
            except UnicodeDecodeError as exc:
                self.hit(rel, data.count(b'\n', 0, exc.start) + 1, 'unreadable', 'not valid UTF-8')
                text = data.decode('utf-8', errors='replace')
            self.scan_text(rel, full, text)
        self.check_manifests(set(files))

    def scan_text(self, rel, full, text):
        for offset, number in term_hits(text, self.terms):
            self.hit(rel, line_of(text, offset), 'private-term',
                     f'column {column_of(text, offset)} (terms-file line {number})')
        home_spans = []
        for pattern in HOME_PATTERNS:
            for match in pattern.finditer(text):
                if not any(a <= match.start() < b or match.start() <= a < match.end() for a, b in home_spans):
                    home_spans.append((match.start(), match.end()))
        for start, _ in sorted(home_spans):
            self.hit(rel, line_of(text, start), 'home-path', f'column {column_of(text, start)}')
        for match in DRIVE_PATTERN.finditer(text):
            if not any(a <= match.start() < b for a, b in home_spans):
                self.hit(rel, line_of(text, match.start()), 'drive-path', f'column {column_of(text, match.start())}')
        for match in VAULT_PATTERN.finditer(text):
            self.hit(rel, line_of(text, match.start()), 'vault-path', f'column {column_of(text, match.start())}')
        self.check_invisible(rel, text)
        name = rel.rsplit('/', 1)[-1]
        if name == 'SKILL.md':
            self.check_skill(rel, text)
        if name.lower().endswith('.md'):
            self.check_links(rel, full, text)

    def check_invisible(self, rel, text):
        found = {}
        for offset, char in enumerate(text):
            if invisible(char):
                line = line_of(text, offset)
                first, count = found.get(line, (char, 0))
                found[line] = (first, count + 1)
        for line, (char, count) in found.items():
            cp = ord(char)
            detail = f'U+{cp:04X} {unicodedata.name(char, "UNNAMED")} ({unicodedata.category(char)})'
            if count > 1:
                detail += f' and {count - 1} more on this line'
            self.hit(rel, line, 'invisible-char', detail)

    def check_skill(self, rel, text):
        front = frontmatter_lines(text)
        parts = rel.split('/')
        if len(parts) == 3 and parts[0] == 'skills':
            line, value, _ = frontmatter_value(front or [], 'name')
            if value is None:
                self.hit(rel, 1, 'skill-name', 'frontmatter name missing')
            elif plain_scalar(value) != parts[1]:
                self.hit(rel, line, 'skill-name', f'frontmatter name differs from directory {parts[1]}')
        total = listing_length(text)
        if total is not None and total > LISTING_CAP:
            line = next((n for key in ('description', 'when_to_use')
                         for n, l in (front or []) if l.startswith(key + ':')), 1)
            self.hit(rel, line, 'listing-length', f'{total} > {LISTING_CAP}')
        if front is not None and arguments_declared(front):
            return
        for match in PLACEHOLDER_PATTERN.finditer(text):
            self.hit(rel, line_of(text, match.start()), 'placeholder',
                     f'{match[0]} with no arguments or argument-hint declared')

    def anchors_of(self, destination):
        if destination not in self.anchor_cache:
            data = destination.read_bytes()
            self.anchor_cache[destination] = anchors(data.decode('utf-8', errors='replace'))
        return self.anchor_cache[destination]

    def check_links(self, rel, full, text):
        body = prose(text)
        targets = [(m.start(), m[1].strip('<>')) for m in INLINE_LINK.finditer(body)]
        targets += [(m.start(), m[1].strip('<>')) for m in REFERENCE_DEF.finditer(body)]
        boundary = self.root
        for offset, target in sorted(targets):
            try:
                url = urlsplit(target)
                if url.scheme or url.netloc:
                    continue  # Remote and scheme URLs are never fetched or checked.
                decoded = unquote(url.path, errors='strict')
                if '\\' in decoded or '\x00' in decoded or decoded.startswith('/'):
                    raise ValueError('absolute, backslash or NUL path is unsupported')
                destination = (full.parent / decoded).resolve() if decoded else full.resolve()
                if not destination.is_relative_to(boundary):
                    raise ValueError('target leaves the repository root')
                if not destination.exists():
                    raise ValueError('target does not exist')
                # Compare the exact spelling with git's file list, so a case-insensitive filesystem
                # or a local ignored file cannot pass a link that a clean checkout would break.
                lexical = posixpath.normpath(posixpath.join(posixpath.dirname(rel), decoded)) if decoded else rel
                if lexical not in self.listed and lexical not in self.listed_dirs:
                    raise ValueError('target is not in the scanned file list (letter case or ignored file)')
                if url.fragment:
                    if destination.suffix.lower() != '.md':
                        raise ValueError('anchor on a non-Markdown target is not checked')
                    if unquote(url.fragment, errors='strict') not in self.anchors_of(destination):
                        raise ValueError('anchor not found in headings or explicit HTML ids')
            except (OSError, ValueError, UnicodeError) as exc:
                shown = '(target withheld)' if is_hygiene_text(target) else target
                self.hit(rel, line_of(body, offset), 'broken-link', f'{shown}: {exc}')

    def check_manifests(self, listed):
        plugin_rel, market_rel = '.claude-plugin/plugin.json', '.claude-plugin/marketplace.json'
        loaded = {}
        for rel in (plugin_rel, market_rel):
            path = self.root / rel
            if rel not in listed or not path.is_file():
                self.hit(rel, 0, 'manifest', 'file missing')
                continue
            try:
                text = path.read_bytes().decode('utf-8')
                loaded[rel] = (text, json.loads(text))
            except (OSError, UnicodeError, ValueError):
                self.hit(rel, 0, 'manifest', 'not valid UTF-8 JSON')
        if len(loaded) != 2:
            return
        plugin, market = loaded[plugin_rel][1], loaded[market_rel][1]
        name = plugin.get('name') if isinstance(plugin, dict) else None
        version = plugin.get('version') if isinstance(plugin, dict) else None
        if not isinstance(name, str) or not isinstance(version, str):
            self.hit(plugin_rel, 0, 'manifest', 'plugin.json needs string name and version')
            return
        entries = market.get('plugins') if isinstance(market, dict) else None
        entry = next((e for e in entries if isinstance(e, dict) and e.get('name') == name), None) \
            if isinstance(entries, list) else None
        if entry is None:
            self.hit(market_rel, 0, 'manifest', 'no plugins[] entry named as in plugin.json')
            return
        if entry.get('version') != version:
            text = loaded[market_rel][0]
            start = text.find(json.dumps(name))
            match = re.compile(r'"version"\s*:').search(text, max(start, 0))
            line = line_of(text, match.start()) if match else 1
            self.hit(market_rel, line, 'version-mismatch',
                     f'plugin.json {version} != marketplace.json {entry.get("version")}')


# ---------------------------------------------------------------- entry point

def list_files(root):
    try:
        result = subprocess.run(['git', '-C', str(root), 'ls-files', '-z', '-co', '--exclude-standard'],
                                capture_output=True, check=False)
    except OSError:
        raise SetupError('git could not be run') from None
    if result.returncode != 0:
        raise SetupError(f'git ls-files failed with exit code {result.returncode}')
    names = result.stdout.decode('utf-8', errors='surrogateescape').split('\0')
    return sorted({name.rstrip('/') for name in names if name})


def printable(text):
    """Escape characters a terminal would hide or act on."""
    return ''.join(f'\\u{{{ord(c):04X}}}' if invisible(c) else c for c in text)


def main(argv=None):
    parser = argparse.ArgumentParser(prog='repo_gate.py', allow_abbrev=False,
                                     description='Read-only lint and hygiene gate. Exit 0 clean, 1 hits, 2 setup failure.')
    parser.add_argument('--root', help='repository top level (default: the repository containing this script)')
    parser.add_argument('--terms-file', help='optional private-terms file kept outside the repository')
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return exc.code if isinstance(exc.code, int) else 2
    terms = []

    def say(line, stream=None):
        print(printable(redact(line, terms)), file=stream or sys.stdout)

    try:
        if args.terms_file is not None:
            terms = load_terms(args.terms_file)
        root = Path(args.root) if args.root else Path(__file__).resolve().parents[1]
        try:
            root = root.resolve(strict=True)
        except OSError:
            raise SetupError('root does not exist') from None
        if not root.is_dir():
            raise SetupError('root is not a directory')
        if not (root / '.git').exists():
            raise SetupError('root is not the top level of a git work tree')
        gate = Gate(root, terms)
        gate.run(list_files(root))
    except SetupError as exc:
        say(f'repo_gate: error: {exc}', sys.stderr)
        return 2
    except Exception as exc:  # Fail closed without a traceback; the message is redacted.
        say(f'repo_gate: internal error: {type(exc).__name__}: {exc}', sys.stderr)
        return 2
    counts = dict.fromkeys(RULES, 0)
    for path, line, rule, detail in sorted(gate.hits):
        counts[rule] += 1
        say(f'{path}:{line}: {rule}' + (f': {detail}' if detail else ''))
    skipped = sum(gate.skipped.values())
    say(f'files scanned: {gate.scanned}, skipped: {skipped} ('
        + ', '.join(f'{kind} {n}' for kind, n in gate.skipped.items()) + ')')
    plain = sum(1 for term in terms if not term[2])
    say(f'terms loaded: {plain} plain, {len(terms) - plain} regex')
    say('hits by rule: ' + ', '.join(f'{rule} {n}' for rule, n in counts.items()))
    say(f'FAIL: {len(gate.hits)} hits' if gate.hits else 'PASS: 0 hits')
    return 1 if gate.hits else 0


if __name__ == '__main__':
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    sys.exit(main())
