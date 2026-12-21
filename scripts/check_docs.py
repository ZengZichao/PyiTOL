#!/usr/bin/env python3
"""Check that Markdown documentation follows the PyiTOL documentation standards.

The rules are described in CONTRIBUTING.md ("Documentation Standards").
The checker uses only the Python standard library and is run in CI as well as
locally:

    python scripts/check_docs.py

Exit status is 0 when no violation is found, 1 otherwise.
"""
from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from collections.abc import Iterator
from pathlib import Path
from urllib.parse import unquote

EXCLUDED_DIRS = {
    '.git',
    '.venv',
    'site',
    'node_modules',
    '__pycache__',
    '.pytest_cache',
    '.mypy_cache',
    '.ruff_cache',
    'PyiTOL-参考软件',
    'PyiTOL-参考文件',
}

# Table cells in these files quote runtime messages verbatim from the source
# code, so the Chinese typography rules do not apply to table rows there.
VERBATIM_TABLE_FILES = {'docs/error_codes.md', 'docs/error_codes_en.md'}

CJK = '\u4e00-\u9fff'
PLACEHOLDER = '\uFFFC'  # stands in for code spans / URLs during typography checks

FENCE_RE = re.compile(r'^(\s*)(`{3,}|~{3,})\s*(\S*)\s*$')
HEADING_RE = re.compile(r'^(#{1,6}) ([^#].*?)\s*$')
LINK_RE = re.compile(r'!?\[[^\]]*\]\(([^)\s]+)\)')
CJK_LATIN_RE = re.compile(f'[{CJK}][A-Za-z0-9]|[A-Za-z0-9][{CJK}]')
CJK_ASCII_PUNCT_RE = re.compile(f'[{CJK}][,;:(]')


def rel(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def collect_files(root: Path) -> list[Path]:
    files = []
    for path in sorted(root.rglob('*.md')):
        parts = path.relative_to(root).parts
        if any(part in EXCLUDED_DIRS or part.endswith('.egg-info') for part in parts):
            continue
        files.append(path)
    return files


def gh_slug(title: str) -> str:
    """Approximate GitHub's heading anchor slug (unicode-aware)."""
    text = re.sub(r'`([^`]*)`', r'\1', title).strip().lower()
    out = []
    for ch in text:
        if ch.isalnum() or ch in '-_':
            out.append(ch)
        elif ch == ' ':
            out.append('-')
    return ''.join(out)


def strip_code_spans(line: str) -> str:
    return re.sub(r'`[^`\n]*`', PLACEHOLDER, line)


def parse_markdown(path: Path) -> dict:
    """Parse a Markdown file into the structures used by the checks."""
    text = path.read_text(encoding='utf-8')
    lines = text.splitlines()
    headings: list[tuple[int, int, str]] = []  # (line_no, level, title)
    fences: list[tuple[int, str]] = []  # (line_no, info string)
    in_fence = False
    fence_marker = ''
    fence_line = 0
    fence_info = ''
    fence_errors: list[tuple[int, str]] = []
    for no, line in enumerate(lines, 1):
        match = FENCE_RE.match(line)
        if in_fence:
            if (
                match
                and match.group(2)[0] == fence_marker[0]
                and len(match.group(2)) >= len(fence_marker)
                and not match.group(3)
            ):
                in_fence = False
                continue
            if match:
                fence_errors.append((no, 'nested or malformed closing fence'))
            continue
        if match:
            if not match.group(3):
                fence_errors.append((no, 'code fence has no language tag (use text for output/diagrams)'))
            in_fence = True
            fence_marker = match.group(2)
            fence_line = no
            fence_info = match.group(3)
            fences.append((no, fence_info))
            continue
        hmatch = HEADING_RE.match(line)
        if hmatch:
            headings.append((no, len(hmatch.group(1)), hmatch.group(2).strip()))
            continue
        if re.match(r'^#{1,6}[^ #]', line):
            fence_errors.append((no, 'heading must have a space after the # markers'))
    if in_fence:
        fence_errors.append((fence_line, 'unclosed code fence'))
    return {
        'text': text,
        'lines': lines,
        'headings': headings,
        'fences': fences,
        'fence_errors': fence_errors,
    }


def compute_anchors(headings: list[tuple[int, int, str]]) -> set[str]:
    counts: Counter[str] = Counter()
    anchors: set[str] = set()
    for _, _, title in headings:
        base = gh_slug(title)
        if base in counts:
            counts[base] += 1
            anchors.add(f'{base}-{counts[base]}')
        else:
            counts[base] = 0
            anchors.add(base)
    return anchors


def iter_unfenced(lines: list[str]) -> Iterator[tuple[int, str]]:
    in_fence = False
    for no, line in enumerate(lines, 1):
        if FENCE_RE.match(line):
            if not in_fence:
                in_fence = True
            elif FENCE_RE.match(line) and not FENCE_RE.match(line).group(3):
                in_fence = False
            continue
        if not in_fence:
            yield no, line


def check_file(root: Path, path: Path, parsed: dict, anchors: dict[Path, set[str]]) -> list[str]:
    errors: list[str] = []
    name = rel(path, root)
    text = parsed['text']
    lines = parsed['lines']
    headings = parsed['headings']

    def err(no: int, msg: str) -> None:
        errors.append(f'{name}:{no}: {msg}')

    # --- basic file hygiene ------------------------------------------------
    if '\r' in text:
        err(1, 'CRLF line endings are not allowed; use LF')
    if not text.endswith('\n'):
        err(len(lines), 'file must end with a newline')
    if '\n\n\n' in text:
        err(1, 'multiple consecutive blank lines')
    for no, line in enumerate(lines, 1):
        if line != line.rstrip():
            err(no, 'trailing whitespace')

    # --- code fences -------------------------------------------------------
    for no, msg in parsed['fence_errors']:
        err(no, msg)
    in_fence = False
    for no, line in enumerate(lines, 1):
        if line.startswith('```') or line.startswith('~~~'):
            if not in_fence:
                if no > 1 and lines[no - 2].strip():
                    err(no, 'code fence must be preceded by a blank line')
                in_fence = True
            else:
                in_fence = False
                if no < len(lines) and lines[no].strip():
                    err(no, 'code fence must be followed by a blank line')
        elif not in_fence and '\t' in line:
            err(no, 'tab character outside a code block')

    # --- headings ----------------------------------------------------------
    is_template = name.startswith('.github/')
    if not headings:
        err(1, 'document has no heading')
    else:
        first_no, first_level, _ = headings[0]
        if not is_template:
            if first_level != 1:
                err(first_no, 'first heading must be level 1')
            first_content = next((i for i, line in enumerate(lines, 1) if line.strip()), 0)
            if first_no != first_content:
                err(first_no, 'level-1 heading must be the first non-empty line')
            h1s = [(no, title) for no, lvl, title in headings if lvl == 1]
            if len(h1s) > 1:
                err(h1s[1][0], 'document has more than one level-1 heading')
        prev_level = first_level
        for no, level, _ in headings[1:]:
            if level > prev_level + 1:
                err(no, f'heading level jumps from h{prev_level} to h{level}')
            prev_level = level
    for no, _level, _ in headings:
        if no > 1 and lines[no - 2].strip():
            err(no, 'heading must be preceded by a blank line')
        if no < len(lines) and lines[no].strip():
            err(no, 'heading must be followed by a blank line')
        if line_has_heading_closing_hashes(lines[no - 1]):
            err(no, 'omit closing # sequence in ATX headings')

    # --- lists after paragraphs ------------------------------------------
    in_fence = False
    for i, line in enumerate(lines):
        if line.startswith('```') or line.startswith('~~~'):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if re.match(r'^[-*+] ', line) and i > 0:
            prev = lines[i - 1]
            if prev.strip() and not re.match(r'^([-*+] |\d+\. |\s)', prev):
                err(i + 1, 'list must be preceded by a blank line')

    # --- tables ------------------------------------------------------------
    for no, row, expected in _bad_tables(lines):
        err(no, f'table row has {row} columns; expected {expected}')

    # --- links and anchors -------------------------------------------------
    for no, line in iter_unfenced(lines):
        clean = strip_code_spans(line)
        for match in LINK_RE.finditer(clean):
            target = match.group(1).strip()
            if target.startswith(('http://', 'https://', 'mailto:')):
                continue
            if target.startswith('<') and target.endswith('>'):
                continue
            path_part, _, fragment = target.partition('#')
            path_part = unquote(path_part)
            fragment = unquote(fragment)
            if not path_part:
                if fragment and fragment not in anchors[path]:
                    err(no, f'broken anchor: #{fragment}')
                continue
            resolved = (path.parent / path_part).resolve()
            if not resolved.exists():
                err(no, f'link target does not exist: {target}')
                continue
            if (
                name.startswith('docs/')
                and resolved.suffix == '.md'
                and root.joinpath('docs').resolve() not in resolved.parents
            ):
                err(no, f'link leaves the MkDocs docs/ tree: {target}')
            if fragment and resolved.suffix == '.md':
                target_anchors = anchors.get(resolved)
                if target_anchors is None:
                    continue
                if fragment not in target_anchors:
                    err(no, f'broken anchor: {target}')

    # --- typography --------------------------------------------------------
    for no, line in iter_unfenced(lines):
        if name in VERBATIM_TABLE_FILES and line.startswith('|'):
            continue
        clean = strip_code_spans(line)
        clean = re.sub(r'<https?://[^>]+>', PLACEHOLDER, clean)
        clean = re.sub(r'\(([^)\s]+)\)', '(' + PLACEHOLDER + ')', clean)
        if CJK_LATIN_RE.search(clean):
            err(no, 'missing space between Chinese and Latin letters/digits')
        if CJK_ASCII_PUNCT_RE.search(clean):
            err(no, 'use full-width punctuation in Chinese prose')

    return errors


def line_has_heading_closing_hashes(line: str) -> bool:
    return bool(re.match(r'^#{1,6} .*\s#+\s*$', line))


def _split_row(row: str) -> list[str]:
    row = row.strip()
    if row.startswith('|'):
        row = row[1:]
    if row.endswith('|') and not row.endswith('\\|'):
        row = row[:-1]
    return re.split(r'(?<!\\)\|', row)


def _bad_tables(lines: list[str]) -> Iterator[tuple[int, int, int]]:
    in_fence = False
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith('```') or line.startswith('~~~'):
            in_fence = not in_fence
            i += 1
            continue
        if in_fence or not line.startswith('|'):
            i += 1
            continue
        # Table header row followed by a separator row.
        if i + 1 < len(lines) and re.match(r'^\s*\|[\s:\-|]+\|\s*$', lines[i + 1]):
            columns = len(_split_row(line))
            j = i + 1
            while j < len(lines) and lines[j].startswith('|'):
                current = len(_split_row(lines[j]))
                if current != columns:
                    yield j + 1, current, columns
                j += 1
            i = j
            continue
        i += 1


def check_bilingual(root: Path, pairs: list[tuple[Path, Path]], parsed: dict[Path, dict]) -> list[str]:
    errors: list[str] = []

    def err(path: Path, msg: str) -> None:
        errors.append(f'{rel(path, root)}: {msg}')

    for zh, en in pairs:
        for path in (zh, en):
            if not path.exists():
                err(path, 'missing bilingual twin')
        if not (zh.exists() and en.exists()):
            continue
        zh_lines = parsed[zh]['lines']
        en_lines = parsed[en]['lines']
        expected_zh = f'[English]({en.name}) | 中文'
        expected_en = f'English | [中文]({zh.name})'
        if expected_zh not in zh_lines[:15]:
            err(zh, f'language switcher missing near the top; expected a line "{expected_zh}"')
        if expected_en not in en_lines[:15]:
            err(en, f'language switcher missing near the top; expected a line "{expected_en}"')
        zh_levels = Counter(level for _, level, _ in parsed[zh]['headings'])
        en_levels = Counter(level for _, level, _ in parsed[en]['headings'])
        if zh_levels != en_levels:
            err(zh, f'heading structure differs from {rel(en, root)}: {dict(zh_levels)} vs {dict(en_levels)}')
    return errors


def build_pairs(root: Path) -> list[tuple[Path, Path]]:
    pairs: list[tuple[Path, Path]] = []
    # Repository-root documents and the examples/ and tests/ READMEs:
    # English is the default name, Chinese carries the _CN suffix.
    for directory in (root, root / 'examples', root / 'tests'):
        if not directory.is_dir():
            continue
        for path in sorted(directory.glob('*.md')):
            if path.name.endswith('_CN.md'):
                continue
            pairs.append((path.with_name(path.stem + '_CN.md'), path))
    # MkDocs documentation site: Chinese is the default name, English is _en.
    docs = root / 'docs'
    if docs.is_dir():
        for path in sorted(docs.rglob('*.md')):
            if path.name.endswith('_en.md'):
                continue
            pairs.append((path, path.with_name(path.stem + '_en.md')))
    return pairs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parent.parent, help='repository root')
    args = parser.parse_args(argv)
    root = args.root.resolve()

    files = collect_files(root)
    parsed: dict[Path, dict] = {}
    for path in files:
        try:
            parsed[path] = parse_markdown(path)
        except UnicodeDecodeError as exc:
            print(f'{rel(path, root)}: not valid UTF-8 ({exc})')
            return 1
    anchors = {path: compute_anchors(data['headings']) for path, data in parsed.items()}

    errors: list[str] = []
    for path in files:
        errors.extend(check_file(root, path, parsed[path], anchors))
    errors.extend(check_bilingual(root, build_pairs(root), parsed))

    if errors:
        for message in errors:
            print(message)
        print(f'\n{len(errors)} documentation issue(s) found in {len(files)} files.')
        return 1
    print(f'Documentation checks passed ({len(files)} Markdown files).')
    return 0


if __name__ == '__main__':
    sys.exit(main())
