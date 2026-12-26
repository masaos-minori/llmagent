#!/usr/bin/env python3
"""tools/check_procedure_mutations.py

Run the mutation checks a procedure document records in its `Validation plan`: apply one
literal replacement to a source file, run the named test targets, and confirm the tests caught
the mutation. Each check restores the file, so a run leaves the working tree as it found it.

Spec: a JSON array of checks, each
`{"name": str, "file": str, "edits": [{"old": str, "new": str}], "tests": [str], "expect": "fail"}`.

Usage:
    python tools/check_procedure_mutations.py SPEC.json [--dry-run]

Exit codes: 0 every mutation was caught, 1 a mutation survived, could not be applied,
or the test runner errored (a pytest exit other than 0/1, reported as `runner_error`),
2 usage or input error (including a spec entry missing `file`, `edits`, or `tests`).
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent


def _apply(path: Path, edits: list[dict[str, str]]) -> str | None:
    """Write the mutated file and return the original text, or None if an edit does not match."""
    original = path.read_text(encoding="utf-8")
    text = original
    for edit in edits:
        old = edit["old"]
        if text.count(old) != 1:
            return None
        text = text.replace(old, edit["new"])
    path.write_text(text, encoding="utf-8")
    return original


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run procedure mutation checks from a JSON spec."
    )
    parser.add_argument("spec", help="JSON file holding the check array")
    parser.add_argument(
        "--dry-run", action="store_true", help="Print each check, run nothing"
    )
    args = parser.parse_args(argv)

    spec_path = Path(args.spec)
    if not spec_path.is_file():
        print(f"environment_error: {spec_path} is not a file", file=sys.stderr)
        return 2
    try:
        checks = json.loads(spec_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        print(
            f"environment_error: {spec_path} is not readable JSON: {e}", file=sys.stderr
        )
        return 2
    if not isinstance(checks, list) or not checks:
        print(
            "environment_error: the spec must be a non-empty JSON array",
            file=sys.stderr,
        )
        return 2

    findings: list[str] = []
    for index, check in enumerate(checks):
        if not isinstance(check, dict):
            print(
                f"environment_error: check {index} is not an object",
                file=sys.stderr,
            )
            return 2
        for key in ("file", "edits", "tests"):
            if key not in check:
                name = check.get("name") or "unnamed"
                print(
                    f"environment_error: {name}: missing required key '{key}'",
                    file=sys.stderr,
                )
                return 2

    for check in checks:
        name = check.get("name") or "unnamed"
        file_path = ROOT_DIR / check["file"]
        if not file_path.is_file():
            findings.append(f"missing_file: {name} -> {check['file']}")
            continue
        original = _apply(file_path, check["edits"])
        if original is None:
            findings.append(
                f"edit_not_applied: {name} (old text does not match uniquely)"
            )
            continue
        try:
            if args.dry_run:
                print(f"{name}: {check['file']} mutated, tests={check['tests']}")
                continue
            result = subprocess.run(
                ["uv", "run", "pytest", "-q", "-p", "no:randomly", *check["tests"]],
                cwd=ROOT_DIR,
                capture_output=True,
                text=True,
            )
            if result.returncode not in (0, 1):
                print(f"{name}: runner_error (exit {result.returncode})")
                findings.append(
                    f"runner_error: {name} (pytest exit {result.returncode})"
                )
                continue
            caught = result.returncode == 1
            print(
                f"{name}: {'caught' if caught else 'survived'} (exit {result.returncode})"
            )
            for line in result.stdout.splitlines():
                if line.startswith("FAILED") or line.startswith("ERROR"):
                    print(f"  {line}")
            if not caught:
                findings.append(f"mutation_survived: {name}")
        finally:
            file_path.write_text(original, encoding="utf-8")

    if findings:
        for finding in findings:
            print(finding)
        return 1
    print("Every mutation check was caught.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
