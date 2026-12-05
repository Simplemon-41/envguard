"""Tests for envguard: one test per lint rule, plus CLI behaviour."""

import json
import subprocess
import sys
from pathlib import Path

from envguard.linter import lint_file, lint_text

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def codes(findings):
    return [f.code for f in findings]


def run_cli(*args):
    """Run `python -m envguard ...` from the project root."""
    return subprocess.run(
        [sys.executable, "-m", "envguard", *args],
        capture_output=True,
        text=True,
        cwd=PROJECT_ROOT,
    )


# --- E001: duplicate key -----------------------------------------------------

def test_duplicate_key():
    findings = lint_text("FOO=1\nFOO=2\n")
    assert codes(findings) == ["E001"]
    assert findings[0].line == 2
    assert "line 1" in findings[0].message


def test_duplicate_key_after_other_lines():
    findings = lint_text("A=1\nB=2\nA=3\n")
    assert codes(findings) == ["E001"]
    assert findings[0].line == 3


# --- E002: line without '=' --------------------------------------------------

def test_line_without_equals():
    findings = lint_text("FOO=1\nJUSTAKEY\n")
    assert codes(findings) == ["E002"]
    assert findings[0].line == 2


def test_export_without_equals():
    assert codes(lint_text("export FOO\n")) == ["E002"]


# --- E003: spaces around '=' -------------------------------------------------

def test_spaces_before_equals():
    assert codes(lint_text("FOO =1\n")) == ["E003"]


def test_spaces_after_equals():
    assert codes(lint_text("FOO= 1\n")) == ["E003"]


def test_spaces_both_sides():
    assert codes(lint_text("FOO = 1\n")) == ["E003"]


def test_no_spaces_is_clean():
    assert lint_text("FOO=1\n") == []


# --- E004: empty value -------------------------------------------------------

def test_empty_value_bare():
    assert codes(lint_text("FOO=\n")) == ["E004"]


def test_empty_value_double_quoted():
    assert codes(lint_text('FOO=""\n')) == ["E004"]


def test_empty_value_single_quoted():
    assert codes(lint_text("FOO=''\n")) == ["E004"]


# --- E005: unquoted value with spaces ----------------------------------------

def test_unquoted_value_with_spaces():
    assert codes(lint_text("FOO=hello world\n")) == ["E005"]


def test_double_quoted_value_with_spaces_is_ok():
    assert lint_text('FOO="hello world"\n') == []


def test_single_quoted_value_with_spaces_is_ok():
    assert lint_text("FOO='hello world'\n") == []


# --- E006: placeholder secret ------------------------------------------------

def test_placeholder_on_sensitive_key():
    assert codes(lint_text("API_KEY=changeme\n")) == ["E006"]
    assert codes(lint_text("DB_PASSWORD=password\n")) == ["E006"]
    assert codes(lint_text("SECRET_TOKEN=123456\n")) == ["E006"]
    assert codes(lint_text("AUTH_TOKEN=test123\n")) == ["E006"]


def test_placeholder_check_is_case_insensitive():
    assert codes(lint_text("API_KEY=ChangeMe\n")) == ["E006"]
    assert codes(lint_text("API_KEY=SECRET\n")) == ["E006"]


def test_placeholder_on_non_sensitive_key_is_ok():
    assert lint_text("APP_ENV=secret\n") == []
    assert lint_text("MODE=test\n") == []


def test_strong_value_on_sensitive_key_is_ok():
    assert lint_text("API_KEY=sk-live-9f2c41ab77e04d5a\n") == []
    assert lint_text("DB_PASSWORD=s3cure!R4nd0m\n") == []


def test_quoted_placeholder_still_flagged():
    assert codes(lint_text('API_KEY="changeme"\n')) == ["E006"]


# --- E007: invalid characters in key -----------------------------------------

def test_key_with_hyphen():
    assert codes(lint_text("MY-KEY=1\n")) == ["E007"]


def test_key_with_dot():
    assert codes(lint_text("MY.KEY=1\n")) == ["E007"]


def test_key_with_space():
    assert codes(lint_text("MY KEY=1\n")) == ["E007"]


def test_valid_key_is_ok():
    assert lint_text("MY_KEY_2=1\n") == []


def test_empty_key():
    assert codes(lint_text("=value\n")) == ["E007"]


# --- E008: missing trailing newline ------------------------------------------

def test_missing_trailing_newline():
    findings = lint_text("FOO=1")
    assert codes(findings) == ["E008"]
    assert findings[0].line == 1


def test_trailing_newline_is_ok():
    assert lint_text("FOO=1\n") == []


def test_empty_file_is_ok():
    assert lint_text("") == []


def test_trailing_newline_reported_on_last_line():
    findings = lint_text("FOO=1\nBAR=2")
    assert codes(findings) == ["E008"]
    assert findings[0].line == 2


# --- W001: lowercase key (warning) -------------------------------------------

def test_lowercase_key_warning():
    findings = lint_text("foo=1\n")
    assert codes(findings) == ["W001"]
    assert findings[0].severity == "warning"


def test_mixed_case_key_warning():
    assert codes(lint_text("FooBar=1\n")) == ["W001"]


def test_uppercase_key_is_ok():
    assert lint_text("FOO_BAR=1\n") == []


# --- Parsing edge cases ------------------------------------------------------

def test_comments_and_blank_lines_ignored():
    assert lint_text("# comment\n\n   # indented comment\nFOO=1\n") == []


def test_export_prefix():
    assert lint_text("export FOO=1\n") == []
    assert lint_text("export   FOO=1\n") == []


def test_export_prefix_still_linted():
    assert codes(lint_text("export FOO=hello world\n")) == ["E005"]


def test_value_with_equals_inside():
    assert lint_text("DATABASE_URL=postgres://u:p@h/db?x=1&y=2\n") == []
    assert lint_text("A=B=C\n") == []


def test_quoted_value_with_equals_inside():
    assert lint_text('TOKEN="abc=def"\n') == []


def test_indented_lines():
    assert lint_text("  FOO=1\n") == []


def test_clean_file():
    text = (
        "# comment\n"
        "FOO=1\n"
        "BAR_BAZ=hello\n"
        'QUOTED="a b"\n'
        "DATABASE_URL=postgres://u:p@h/db?x=1&y=2\n"
        "export EXPORTED=yes\n"
    )
    assert lint_text(text) == []


def test_multiple_rules_in_one_file():
    findings = lint_text("FOO=1\nFOO=2\nBAD LINE\n")
    assert codes(findings) == ["E001", "E002"]


def test_lint_file_reads_from_disk(tmp_path):
    path = tmp_path / "sample.env"
    path.write_text("FOO=1\nFOO=2")
    findings = lint_file(str(path))
    assert codes(findings) == ["E001", "E008"]
    assert findings[0].file == str(path)


# --- CLI ---------------------------------------------------------------------

def test_cli_exit_code_clean(tmp_path):
    clean = tmp_path / "clean.env"
    clean.write_text("FOO=1\n")
    result = run_cli(str(clean))
    assert result.returncode == 0
    assert "no problems found" in result.stdout


def test_cli_exit_code_dirty(tmp_path):
    dirty = tmp_path / "dirty.env"
    dirty.write_text("FOO=1\nFOO=2\n")
    result = run_cli(str(dirty))
    assert result.returncode == 1
    assert "E001" in result.stdout
    assert "1 problem" in result.stdout


def test_cli_warning_only_still_exits_1(tmp_path):
    path = tmp_path / "warn.env"
    path.write_text("foo=1\n")
    result = run_cli(str(path))
    assert result.returncode == 1
    assert "W001" in result.stdout
    assert "1 warning" in result.stdout


def test_cli_json_format(tmp_path):
    path = tmp_path / "a.env"
    path.write_text("FOO=1\nFOO=2\n")
    result = run_cli("--format", "json", str(path))
    assert result.returncode == 1
    data = json.loads(result.stdout)
    assert data["findings"][0]["code"] == "E001"
    assert data["findings"][0]["severity"] == "error"
    assert data["summary"] == {"files_checked": 1, "errors": 1, "warnings": 0}


def test_cli_json_format_clean(tmp_path):
    path = tmp_path / "a.env"
    path.write_text("FOO=1\n")
    result = run_cli("--format", "json", str(path))
    assert result.returncode == 0
    data = json.loads(result.stdout)
    assert data["findings"] == []
    assert data["summary"]["errors"] == 0


def test_cli_quiet_only_prints_summary(tmp_path):
    path = tmp_path / "a.env"
    path.write_text("FOO=1\nFOO=2\n")
    result = run_cli("--quiet", str(path))
    assert result.returncode == 1
    assert "E001" not in result.stdout
    assert "1 problem" in result.stdout


def test_cli_missing_file_exits_2():
    result = run_cli("does-not-exist.env")
    assert result.returncode == 2
    assert "cannot read" in result.stderr


def test_cli_multiple_files(tmp_path):
    clean = tmp_path / "clean.env"
    clean.write_text("FOO=1\n")
    dirty = tmp_path / "dirty.env"
    dirty.write_text("BAR\n")
    result = run_cli(str(clean), str(dirty))
    assert result.returncode == 1
    assert "2 files checked" in result.stdout
    assert "E002" in result.stdout


def test_cli_version():
    result = run_cli("--version")
    assert result.returncode == 0
    assert result.stdout.strip().startswith("envguard ")
