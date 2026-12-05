"""Core .env linting logic for envguard (standard library only)."""

from __future__ import annotations

import re
from dataclasses import dataclass

__all__ = ["Finding", "RULES", "lint_file", "lint_text"]

RULES = {
    "E001": "Duplicate key",
    "E002": "Line has no '='",
    "E003": "Spaces around '='",
    "E004": "Empty value",
    "E005": "Unquoted value contains spaces",
    "E006": "Placeholder secret value",
    "E007": "Invalid characters in key",
    "E008": "File does not end with a newline",
    "W001": "Key is not UPPER_SNAKE_CASE",
}

SEVERITY = {
    code: ("warning" if code.startswith("W") else "error") for code in RULES
}

_KEY_RE = re.compile(r"[A-Za-z0-9_]+")
_LOWER_RE = re.compile(r"[a-z]")

# Substrings that mark a key as holding a sensitive value.
SENSITIVE_KEY_MARKERS = (
    "SECRET",
    "TOKEN",
    "KEY",
    "PASSWORD",
    "PASSWD",
    "AUTH",
    "CREDENTIAL",
    "PRIVATE",
)

# Values that are almost certainly placeholders, not real secrets.
# Checked case-insensitively, exact match only.
PLACEHOLDER_VALUES = {
    "changeme",
    "change-me",
    "change_me",
    "password",
    "passw0rd",
    "123456",
    "12345678",
    "123456789",
    "secret",
    "mysecret",
    "my-secret",
    "test123",
    "test",
    "testing",
    "admin",
    "qwerty",
    "letmein",
    "your_password_here",
    "your-secret-here",
    "your_api_key_here",
    "replace_me",
    "replace-me",
    "placeholder",
    "xxx",
    "todo",
    "example",
}


@dataclass(frozen=True)
class Finding:
    """One lint finding: file, line, rule code and a human-readable message."""

    file: str
    line: int
    code: str
    message: str

    @property
    def severity(self) -> str:
        return SEVERITY[self.code]


def _is_sensitive_key(key: str) -> bool:
    upper = key.upper()
    return any(marker in upper for marker in SENSITIVE_KEY_MARKERS)


def _strip_quotes(value: str) -> tuple[str, bool]:
    """Return (unquoted value, was_quoted) for a stripped value string."""
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        return value[1:-1], True
    return value, False


def lint_text(text: str, filename: str = "<stdin>") -> list[Finding]:
    """Lint .env file contents given as a string. Returns a list of findings."""
    findings: list[Finding] = []
    lines = text.splitlines()
    seen: dict[str, int] = {}

    for lineno, raw_line in enumerate(lines, start=1):
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue

        body = stripped
        if body == "export" or body.startswith(("export ", "export\t")):
            body = body[len("export") :].lstrip()

        if "=" not in body:
            findings.append(
                Finding(filename, lineno, "E002", "Line has no '=' (expected KEY=value)")
            )
            continue

        key_part, value_part = body.split("=", 1)

        if key_part != key_part.rstrip() or value_part != value_part.lstrip():
            findings.append(
                Finding(filename, lineno, "E003", "Spaces around '=' (use KEY=value)")
            )

        key = key_part.strip()
        if not key:
            findings.append(Finding(filename, lineno, "E007", "Key is empty"))
            continue
        if not _KEY_RE.fullmatch(key):
            findings.append(
                Finding(
                    filename,
                    lineno,
                    "E007",
                    f"Key {key!r} contains invalid characters "
                    "(only A-Z, 0-9 and _ are allowed)",
                )
            )

        if _LOWER_RE.search(key):
            findings.append(
                Finding(
                    filename,
                    lineno,
                    "W001",
                    f"Key {key!r} is not UPPER_SNAKE_CASE",
                )
            )

        if key in seen:
            findings.append(
                Finding(
                    filename,
                    lineno,
                    "E001",
                    f"Duplicate key {key!r} (first defined on line {seen[key]})",
                )
            )
        else:
            seen[key] = lineno

        value, quoted = _strip_quotes(value_part.strip())

        if value == "":
            findings.append(
                Finding(filename, lineno, "E004", f"Empty value for key {key!r}")
            )
            continue

        if not quoted and any(ch.isspace() for ch in value):
            findings.append(
                Finding(
                    filename,
                    lineno,
                    "E005",
                    f"Value for key {key!r} contains spaces but is not quoted",
                )
            )

        if _is_sensitive_key(key) and value.lower() in PLACEHOLDER_VALUES:
            findings.append(
                Finding(
                    filename,
                    lineno,
                    "E006",
                    f"Value for key {key!r} looks like a placeholder secret "
                    f"({value!r}) — replace it with a real secret",
                )
            )

    if text and not text.endswith("\n"):
        findings.append(
            Finding(
                filename,
                len(lines),
                "E008",
                "File does not end with a newline",
            )
        )

    return findings


def lint_file(path: str) -> list[Finding]:
    """Lint a .env file on disk. Raises OSError if the file cannot be read."""
    with open(path, "rb") as fh:
        raw = fh.read()
    # utf-8-sig silently drops a BOM so it is not mistaken for part of a key.
    text = raw.decode("utf-8-sig", errors="replace")
    return lint_text(text, filename=path)
