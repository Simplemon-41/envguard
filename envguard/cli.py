"""Command-line interface for envguard."""

from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .linter import lint_file

__all__ = ["build_parser", "main"]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="envguard",
        description="Lint .env files for common mistakes and placeholder secrets.",
    )
    parser.add_argument(
        "files",
        nargs="+",
        metavar="FILE",
        help=".env file(s) to lint",
    )
    parser.add_argument(
        "--format",
        choices=["text", "json"],
        default="text",
        help="output format (default: text)",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="only print the summary, not individual findings",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    return parser


def _plural(count: int, singular: str, plural: str | None = None) -> str:
    if count == 1:
        return f"1 {singular}"
    return f"{count} {plural or singular + 's'}"


def _summary_line(files_checked: int, errors: int, warnings: int) -> str:
    checked = _plural(files_checked, "file", "files")
    total = errors + warnings
    if total == 0:
        return f"{checked} checked, no problems found"
    problems = _plural(total, "problem")
    return (
        f"{checked} checked, {problems} "
        f"({_plural(errors, 'error')}, {_plural(warnings, 'warning')})"
    )


def main(argv: list[str] | None = None) -> int:
    """Entry point. Returns 0 when clean, 1 when findings exist, 2 on I/O errors."""
    args = build_parser().parse_args(argv)

    findings = []
    files_checked = 0
    unreadable: list[str] = []
    for path in args.files:
        try:
            findings.extend(lint_file(path))
            files_checked += 1
        except OSError as exc:
            print(f"envguard: cannot read {path}: {exc.strerror or exc}", file=sys.stderr)
            unreadable.append(path)

    if unreadable:
        return 2

    errors = sum(1 for f in findings if f.severity == "error")
    warnings = len(findings) - errors

    if args.format == "json":
        payload = {
            "findings": [
                {
                    "file": f.file,
                    "line": f.line,
                    "code": f.code,
                    "severity": f.severity,
                    "message": f.message,
                }
                for f in findings
            ],
            "summary": {
                "files_checked": files_checked,
                "errors": errors,
                "warnings": warnings,
            },
        }
        print(json.dumps(payload, indent=2))
    else:
        if not args.quiet:
            for f in findings:
                print(f"{f.file}:{f.line}: {f.code} {f.message}")
        print(_summary_line(files_checked, errors, warnings))

    return 1 if findings else 0
