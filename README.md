# envguard

A small, dependency-free linter for `.env` files. It catches the mistakes that
break apps in production — duplicate keys, malformed lines, and placeholder
secrets like `changeme` committed by accident — before they ship.

Written in pure Python (standard library only). No dependencies to install.

## Install

```bash
git clone https://github.com/Simplemon-41/envguard.git
cd envguard
```

That is all. The tool itself needs nothing else. To get the `envguard` command
on your `PATH`:

```bash
pip install -e .
```

## Usage

```bash
# Lint one file (exit code 0 = clean, 1 = findings)
python -m envguard .env

# Lint several files at once
python -m envguard .env .env.local .env.example

# Machine-readable output
python -m envguard --format json .env

# Only the summary line, no individual findings
python -m envguard --quiet .env
```

### Example output

```text
$ python -m envguard example.env
example.env:4: E005 Value for key 'APP_NAME' contains spaces but is not quoted
example.env:6: E003 Spaces around '=' (use KEY=value)
example.env:6: E006 Value for key 'API_KEY' looks like a placeholder secret ('changeme') — replace it with a real secret
example.env:7: E006 Value for key 'SECRET_TOKEN' looks like a placeholder secret ('123456') — replace it with a real secret
example.env:8: E004 Empty value for key 'DEBUG'
example.env:10: W001 Key 'app_port' is not UPPER_SNAKE_CASE
example.env:11: E007 Key 'MY-KEY' contains invalid characters (only A-Z, 0-9 and _ are allowed)
example.env:12: E002 Line has no '=' (expected KEY=value)
example.env:13: E001 Duplicate key 'DATABASE_URL' (first defined on line 5)
example.env:14: E004 Empty value for key 'EMPTY_QUOTED'
example.env:15: E005 Value for key 'WELCOME_MESSAGE' contains spaces but is not quoted
example.env:15: E008 File does not end with a newline
1 file checked, 12 problems (11 errors, 1 warning)
```

Try it yourself: `example.env` is intentionally dirty, `example.env.clean` passes.

## Rules

| Code | Severity | What it checks |
| ---- | -------- | -------------- |
| E001 | error | Duplicate key (a key defined twice or more) |
| E002 | error | Line with no `=` (not a comment or blank line) |
| E003 | error | Spaces around `=` — write `KEY=value` |
| E004 | error | Empty value (`KEY=`, `KEY=""`, `KEY=''`) |
| E005 | error | Value contains spaces but is not quoted |
| E006 | error | Placeholder secret (`changeme`, `password`, `123456`, `secret`, `test123`, …) on a sensitive-looking key |
| E007 | error | Key contains characters other than `A-Z`, `0-9`, `_` |
| E008 | error | File does not end with a newline |
| W001 | warning | Key is not `UPPER_SNAKE_CASE` |

A key counts as sensitive for E006 when its name contains `SECRET`, `TOKEN`,
`KEY`, `PASSWORD`, `PASSWD`, `AUTH`, `CREDENTIAL`, or `PRIVATE`.

The parser understands comment lines (`#`), blank lines, the `export ` prefix,
single- and double-quoted values, and values that contain `=` (it splits on the
first `=` only).

## Exit codes

| Code | Meaning |
| ---- | ------- |
| 0 | No findings (errors or warnings) |
| 1 | One or more findings — including warnings |
| 2 | A file could not be read, or a usage error |

## Development

```bash
python -m venv .venv
.venv/bin/pip install pytest
.venv/bin/python -m pytest -q
```

## Contributing

Issues and pull requests are welcome. Please:

1. Add a failing test for the behaviour you are changing.
2. Keep the tool dependency-free (standard library only).
3. Run `pytest -q` — all tests must pass.

## License

MIT — see [LICENSE](LICENSE).
