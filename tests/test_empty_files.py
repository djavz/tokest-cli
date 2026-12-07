import tempfile
import unittest
from pathlib import Path

from tokest import estimate_file, heuristic_v1, iter_files


class EmptyFileTest(unittest.TestCase):
    def test_empty_file_has_zero_tokens(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'empty.md'
            path.write_text('', encoding='utf-8')
            row = estimate_file(path, heuristic_v1)
        self.assertEqual(row['tokens'], 0)
        self.assertEqual(row['words'], 0)

    def test_directory_scan_includes_empty_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'empty.md').write_text('', encoding='utf-8')
            (root / 'skip.bin').write_text('not text', encoding='utf-8')
            names = [path.name for path in iter_files(root)]
        self.assertEqual(names, ['empty.md'])
