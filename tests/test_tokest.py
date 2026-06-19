import io
import json
import sqlite3
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from tokest import (
    available_models,
    estimate_file,
    format_text,
    get_heuristic,
    heuristic_chars,
    heuristic_v1,
    main,
    summarize,
)


class HeuristicTest(unittest.TestCase):
    def test_empty_text_has_zero_tokens(self):
        result = heuristic_v1('')
        self.assertEqual(result.tokens, 0)
        self.assertEqual(result.chars, 0)
        self.assertEqual(result.words, 0)

    def test_words_and_punctuation(self):
        result = heuristic_v1('hello, world!')
        self.assertEqual(result.words, 2)
        self.assertEqual(result.tokens, 4)

    def test_long_word_surcharge(self):
        result = heuristic_v1('internationalization')
        self.assertGreater(result.tokens, 1)

    def test_char_model(self):
        result = heuristic_chars('abcdefgh')
        self.assertEqual(result.tokens, 2)

    def test_models_are_registered(self):
        self.assertEqual(available_models(), ['chars', 'heuristic-v1'])
        self.assertIs(get_heuristic('chars'), heuristic_chars)
        with self.assertRaises(ValueError):
            get_heuristic('missing')


class ReportTest(unittest.TestCase):
    def test_estimate_file_and_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'a.md').write_text('one two three', encoding='utf-8')
            (root / 'b.txt').write_text('four five', encoding='utf-8')
            rows = [estimate_file(path, heuristic_v1) for path in sorted(root.iterdir())]
            summary = summarize(rows, root)
        self.assertEqual(summary['total_tokens'], 5)
        self.assertEqual(summary['by_extension'], {'.md': 3, '.txt': 2})
        self.assertIn('total', format_text(summary))

    def test_cli_text_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'note.md').write_text('alpha beta', encoding='utf-8')
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                code = main([str(root), '--model', 'heuristic-v1'])
        self.assertEqual(code, 0)
        self.assertIn('note.md', buffer.getvalue())
        self.assertIn('total', buffer.getvalue())

    def test_cli_json_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'note.md').write_text('alpha beta', encoding='utf-8')
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                code = main([str(root), '--json'])
        payload = json.loads(buffer.getvalue())
        self.assertEqual(code, 0)
        self.assertEqual(payload['total_tokens'], 2)

    def test_missing_path_returns_two(self):
        buffer = io.StringIO()
        with redirect_stderr(buffer):
            code = main(['/definitely/not/a/real/path'])
        self.assertEqual(code, 2)
        self.assertIn('path not found', buffer.getvalue())

    def test_snapshot_database(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'docs'
            root.mkdir()
            (root / 'a.md').write_text('one two', encoding='utf-8')
            db = Path(tmp) / 'history.sqlite3'
            with redirect_stdout(io.StringIO()):
                code = main([str(root), '--db', str(db)])
            self.assertEqual(code, 0)
            with sqlite3.connect(db) as conn:
                total = conn.execute('SELECT total_tokens FROM snapshots').fetchone()[0]
        self.assertEqual(total, 2)


if __name__ == '__main__':
    unittest.main()
