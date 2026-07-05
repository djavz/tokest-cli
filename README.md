# tokest-cli

Estimate token counts for a docs tree with a small, pluggable heuristic. The command prints per-file totals and can save a JSON or SQLite snapshot.

## Quick start

```sh
python -m pip install -e .
tokest docs/ --model heuristic-v1
```

Example output:

```text
root: docs

      42  docs/index.md
      18  docs/setup.md
       7  docs/notes.txt

      67  total

by extension:
      60  .md
       7  .txt
```

## How it works

`tokest` walks a file or directory and reads UTF-8 text. Files with other extensions are skipped unless they are recognized text suffixes such as `.md`, `.txt`, `.py`, `.json`, `.toml`, `.yml`, `.rst`, `.csv`, `.log`, or `.sh`.

The default model, `heuristic-v1`, counts words, punctuation marks, and a small surcharge for long words. The `chars` model uses a rough four-characters-per-token rule. Both models are deterministic and need no downloads.

## Options

| Flag | Default | Purpose |
| --- | --- | --- |
| `path` | required | File or directory to scan |
| `--model` | `heuristic-v1` | Heuristic name: `heuristic-v1` or `chars` |
| `--json` | off | Print the report as JSON |
| `--db` | unset | Save the report to a SQLite file |

Exit codes: `0` for a completed scan, `2` when the path does not exist or the model name is unknown.

## JSON output

```sh
tokest docs/ --model chars --json
```

The JSON report contains `root`, `files`, `total_tokens`, and `by_extension`. Each file row includes `path`, `tokens`, `chars`, and `words`.

## Snapshots

```sh
tokest docs/ --db .tokest/history.sqlite3
```

The snapshot table stores the root, total token count, and the full JSON payload for later comparison.

## Project layout

```text
tokest.py
tests/
  test_tokest.py
```

## Development and tests

```sh
python -m unittest discover -s tests -v
python -m py_compile tokest.py
```

The project uses only the Python standard library. Add a new heuristic by writing a function that accepts text and returns an `Estimate`, then register it in `_HEURISTICS`.

## Limitations

This is an estimate, not a tokenizer. Character and word heuristics can differ from model-specific tokenizers, especially for code and non-English text. The scanner follows files recursively and does not skip hidden directories.

## License

MIT. See `LICENSE`.
