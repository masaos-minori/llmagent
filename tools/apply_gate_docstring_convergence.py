#!/usr/bin/env python3
"""tools/apply_gate_docstring_convergence.py

Converge the module-level posture-gate wrapper docstring in the ten MCP server
modules to the canonical two-part form recorded in Plan
plans/done/20261220-003309_mcpstartrev002_gate-getattr-contract.md (REQ-001):

    Part 1: the gate rule sentence matching the shared helper wording, then the
            shared helper path in backticks on its own line (the row-1 canonical
            block; the first line runs past 88 characters, which ruff permits
            because E501 is ignored in pyproject.toml).
    Blank line.
    Part 2: the wrapper responsibility sentence with the module's label.

The label is read from the wrapper's single `enforce_posture_gate(_security_posture,
logger, "<label>")` call, so the call line itself is never rewritten. A wrapper whose
docstring already matches the canonical block is a no-op; a file with no
`_enforce_posture_gate` wrapper, or whose call has no literal label argument, is
reported as a finding and not edited.

Usage:
    python tools/apply_gate_docstring_convergence.py --dry-run <paths...>
    python tools/apply_gate_docstring_convergence.py --apply <paths...>
"""

from __future__ import annotations

import argparse
import ast
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._atomic_write import add_dry_run_argument, atomic_write_text, print_dry_run

GATE_FUNC = "_enforce_posture_gate"
HELPER_NAME = "enforce_posture_gate"
HELPER_PATH = "shared.security.startup_flow.enforce_posture_gate"


def _canonical_block(label: str, indent: str) -> list[str]:
    """The canonical two-part docstring lines, with the file's docstring indent."""
    return [
        f'{indent}"""Refuse HTTP bind when the posture is not validated; '
        f"the one copy of the gate rule is in",
        f"{indent}`{HELPER_PATH}`.",
        "",
        f'{indent}This wrapper supplies only its posture, logger, and label "{label}".',
        f'{indent}"""',
    ]


def _wrapper_label(func: ast.FunctionDef) -> str | None:
    """The literal label argument of the wrapper's single helper call."""
    for node in ast.walk(func):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id == HELPER_NAME and len(node.args) == 3:
                label = node.args[2]
                if isinstance(label, ast.Constant) and isinstance(label.value, str):
                    return label.value
    return None


def process(path: Path, *, apply: bool) -> str:
    """Apply the canonical block to one file; returns a status line."""
    text = path.read_text(encoding="utf-8")
    try:
        tree = ast.parse(text, path.as_posix())
    except SyntaxError as exc:
        return f"FINDING: {path}: parse error: {exc.msg}"

    wrapper = next(
        (
            node
            for node in tree.body
            if isinstance(node, ast.FunctionDef) and node.name == GATE_FUNC
        ),
        None,
    )
    if wrapper is None:
        return f"FINDING: {path}: no module-level {GATE_FUNC} wrapper"
    label = _wrapper_label(wrapper)
    if label is None:
        return f"FINDING: {path}: wrapper call has no literal label argument"

    docstring = wrapper.body[0]
    if not (
        isinstance(docstring, ast.Expr)
        and isinstance(docstring.value, ast.Constant)
        and isinstance(docstring.value.value, str)
    ):
        return f"FINDING: {path}: wrapper has no docstring"

    if docstring.end_lineno is None:
        return f"FINDING: {path}: docstring end position is unknown"
    indent = " " * docstring.col_offset
    lines = text.splitlines()
    start = docstring.lineno - 1
    end = docstring.end_lineno
    new_block = _canonical_block(label, indent)
    if lines[start:end] == new_block:
        return f"NO-OP: {path}"

    new_lines = lines[:start] + new_block + lines[end:]
    new_text = "\n".join(new_lines) + "\n"
    if apply:
        atomic_write_text(path, new_text)
        return f"OK: {path}"
    print_dry_run(path, text, new_text)
    return f"CHANGE: {path}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Converge gate wrapper docstrings.")
    add_dry_run_argument(parser)
    parser.add_argument(
        "--apply", action="store_true", help="Write the canonical block"
    )
    parser.add_argument("paths", nargs="+", type=Path)
    args = parser.parse_args(argv)
    if not args.apply and not args.dry_run:
        parser.error("pass --apply or --dry-run")

    findings = 0
    for path in args.paths:
        status = process(path, apply=args.apply)
        print(status)
        if status.startswith("FINDING"):
            findings += 1
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
