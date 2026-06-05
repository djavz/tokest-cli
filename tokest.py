"""Token estimate reporter with pluggable heuristics."""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional, Sequence

TEXT_SUFFIXES = {
    '.md', '.txt', '.py', '.json', '.toml', '.yml', '.yaml',
    '.rst', '.csv', '.log', '.sh',
}


@dataclass(frozen=True)
class Estimate:
    tokens: int
    chars: int
    words: int


def heuristic_v1(text: str) -> Estimate:
    '''Estimate tokens from words, punctuation, and long-word surcharges.'''
    words = text.split()
    punctuation = [char for char in text if not char.isalnum() and not char.isspace()]
    long_word_extra = sum(max(0, (len(word) - 8 + 3) // 4) for word in words)
    return Estimate(len(words) + len(punctuation) + long_word_extra, len(text), len(words))


def heuristic_chars(text: str) -> Estimate:
    '''Estimate tokens with a rough four-characters-per-token rule.'''
    words = text.split()
    tokens = max(1, (len(text) + 3) // 4) if text else 0
    return Estimate(tokens, len(text), len(words))


Heuristic = Callable[[str], Estimate]
_HEURISTICS: Dict[str, Heuristic] = {
    'heuristic-v1': heuristic_v1,
    'chars': heuristic_chars,
}


def available_models() -> List[str]:
    '''Return registered model names in stable order.'''
    return sorted(_HEURISTICS)


def get_heuristic(name: str) -> Heuristic:
    '''Look up a heuristic or raise ValueError for an unknown name.'''
    try:
        return _HEURISTICS[name]
    except KeyError as exc:
        raise ValueError(f'unknown model: {name}') from exc


def iter_files(root: Path) -> Iterable[Path]:
    '''Yield recognized text files from a file or directory.'''
    if root.is_file():
        yield root
        return
    for path in sorted(root.rglob('*')):
        if path.is_file() and path.suffix.lower() in TEXT_SUFFIXES:
            yield path


def estimate_file(path: Path, heuristic: Heuristic) -> Dict[str, object]:
    '''Read one file and return its estimate as a JSON-friendly row.'''
    try:
        text = path.read_text(encoding='utf-8')
    except UnicodeDecodeError:
        text = path.read_text(encoding='utf-8', errors='replace')
    estimate = heuristic(text)
    return {
        'path': str(path),
        'tokens': estimate.tokens,
        'chars': estimate.chars,
        'words': estimate.words,
    }


def summarize(rows: List[Dict[str, object]], root: Path) -> Dict[str, object]:
    '''Aggregate file rows into a report with extension totals.'''
    total = sum(int(row['tokens']) for row in rows)
    by_extension: Dict[str, int] = {}
    for row in rows:
        suffix = Path(str(row['path'])).suffix.lower() or '(none)'
        by_extension[suffix] = by_extension.get(suffix, 0) + int(row['tokens'])
    return {
        'root': str(root),
        'files': rows,
        'total_tokens': total,
        'by_extension': dict(sorted(by_extension.items())),
    }


def format_text(summary: Dict[str, object]) -> str:
    '''Render a report as aligned plain text.'''
    lines = [f"root: {summary['root']}", '']
    for row in summary['files']:  # type: ignore[assignment]
        lines.append(f"{int(row['tokens']):>8}  {row['path']}")
    lines.extend(['', f"{int(summary['total_tokens']):>8}  total"])
    by_extension = summary['by_extension']
    if by_extension:
        lines.extend(['', 'by extension:'])
        for suffix, tokens in by_extension.items():  # type: ignore[union-attr]
            lines.append(f'{int(tokens):>8}  {suffix}')
    return '\n'.join(lines)


def write_snapshot(db_path: Path, summary: Dict[str, object]) -> None:
    '''Store one report in a SQLite snapshot table.'''
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            'CREATE TABLE IF NOT EXISTS snapshots ('
            'id INTEGER PRIMARY KEY, root TEXT NOT NULL, '
            'total_tokens INTEGER NOT NULL, payload TEXT NOT NULL)'
        )
        conn.execute(
            'INSERT INTO snapshots (root, total_tokens, payload) VALUES (?, ?, ?)',
            (summary['root'], summary['total_tokens'], json.dumps(summary, sort_keys=True)),
        )
        conn.commit()


def build_parser() -> argparse.ArgumentParser:
    '''Build the command line parser.'''
    parser = argparse.ArgumentParser(
        prog='tokest',
        description='Estimate token counts for text files.',
    )
    parser.add_argument('path', type=Path, help='file or directory to scan')
    parser.add_argument(
        '--model',
        default='heuristic-v1',
        choices=available_models(),
        help='token heuristic to use',
    )
    parser.add_argument('--json', action='store_true', help='emit JSON instead of text')
    parser.add_argument('--db', type=Path, help='record the report in a SQLite database')
    return parser


def run(args: argparse.Namespace) -> int:
    '''Execute one report and return a process exit code.'''
    if not args.path.exists():
        print(f'tokest: path not found: {args.path}', file=sys.stderr)
        return 2
    try:
        heuristic = get_heuristic(args.model)
    except ValueError as exc:
        print(f'tokest: {exc}', file=sys.stderr)
        return 2
    rows = [estimate_file(path, heuristic) for path in iter_files(args.path)]
    summary = summarize(rows, args.path)
    if args.json:
        print(json.dumps(summary, indent=2, sort_keys=True))
    else:
        print(format_text(summary))
    if args.db:
        write_snapshot(args.db, summary)
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    '''Parse arguments and run the reporter.'''
    return run(build_parser().parse_args(argv))


if __name__ == '__main__':
    raise SystemExit(main())
